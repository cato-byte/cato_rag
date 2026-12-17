"""Who is calling, and what they may do.

A caller sends `Authorization: Bearer ...` with either a key, for a program, or the token of an
identity provider, for a person who signed in.
"""

import secrets
from dataclasses import dataclass
from enum import IntEnum
from functools import cached_property

import httpx
import jwt

ALGORITHMS = ["RS256", "ES256"]


class Role(IntEnum):
    """Each role can also do what the previous one can."""

    READER = 1
    ADMINISTRATOR = 2


@dataclass(frozen=True)
class Caller:
    name: str
    role: Role


class InvalidCredentials(Exception):
    """The key or the token is missing, wrong or expired."""


def same(expected, received):
    """Compare two keys in constant time: the duration must not help to guess them."""
    return secrets.compare_digest(expected.encode(), received.encode())


class Authenticator:
    def __init__(self, config):
        self.config = config

    def identify(self, credentials):
        """Return the caller who owns a key or a token."""
        if not credentials:
            raise InvalidCredentials("Send a key or a token in the Authorization header.")
        caller = self.find_key(credentials)
        if caller is None and self.config.oidc_issuer:
            caller = self.read_token(credentials)
        if caller is None:
            raise InvalidCredentials("This key or token is not valid.")
        return caller

    def find_key(self, credentials):
        keys = [
            (self.config.administrator_key, Caller("administrator key", Role.ADMINISTRATOR)),
            (self.config.reader_key, Caller("reader key", Role.READER)),
        ]
        for key, caller in keys:
            if key and same(key.get_secret_value(), credentials):
                return caller
        return None

    def read_token(self, token):
        try:
            signing_key = self.provider_keys.get_signing_key_from_jwt(token)
            claims = jwt.decode(
                token,
                signing_key,
                algorithms=ALGORITHMS,
                issuer=self.config.oidc_issuer,
                audience=self.config.oidc_audience,
                options={"require": ["exp", "iss", "aud", "sub"]},
            )
        except jwt.PyJWTError:
            return None

        names = claims.get(self.config.oidc_roles_claim, [])
        names = [names] if isinstance(names, str) else names
        roles = [role for role in Role if role.name.lower() in names]
        if not roles:
            raise InvalidCredentials("Your account has no role in this application.")
        return Caller(claims.get("name", claims["sub"]), max(roles))

    @cached_property
    def provider_keys(self):
        """The public keys of the identity provider. PyJWT downloads them again when they change."""
        address = f"{self.config.oidc_issuer.rstrip('/')}/.well-known/openid-configuration"
        response = httpx.get(address, timeout=10).raise_for_status()
        return jwt.PyJWKClient(response.json()["jwks_uri"])
