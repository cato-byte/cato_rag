from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from cato_rag.service.api import create_app
from cato_rag.service.auth import Authenticator, InvalidCredentials, Role
from cato_rag.service.config import Config

from .conftest import ADMINISTRATOR, READER

KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
ISSUER = "https://identity.test"

# Every route, with the role that it needs. A new route must be added here.
ROUTES = {
    ("GET", "/api/health"): None,
    ("GET", "/api/me"): Role.READER,
    ("GET", "/api/collections"): Role.READER,
    ("GET", "/api/collections/{collection}/documents"): Role.READER,
    ("PUT", "/api/collections/{collection}/documents/{name}"): Role.ADMINISTRATOR,
    ("DELETE", "/api/collections/{collection}/documents/{name}"): Role.ADMINISTRATOR,
    ("POST", "/api/collections/{collection}/search"): Role.READER,
    ("POST", "/api/collections/{collection}/ask"): Role.READER,
    ("POST", "/api/collections/{collection}/evaluation"): Role.ADMINISTRATOR,
    ("GET", "/api/models"): Role.READER,
    ("GET", "/api/indexes"): Role.READER,
    ("PUT", "/api/indexes/{model}"): Role.ADMINISTRATOR,
    ("POST", "/api/indexes/{model}/activate"): Role.ADMINISTRATOR,
    ("DELETE", "/api/indexes/{model}"): Role.ADMINISTRATOR,
}


def test_every_route_checks_the_role(config):
    with TestClient(create_app(config, work=False)) as client:
        paths = client.get("/openapi.json").json()["paths"]
        found = {(method.upper(), path) for path, methods in paths.items() for method in methods}
        assert found == ROUTES.keys()

        for (method, path), role in ROUTES.items():
            url = path.format(collection="test", name="a.txt", model="unknown")
            anonymous = client.request(method, url).status_code
            reader = client.request(method, url, headers=READER).status_code
            administrator = client.request(method, url, headers=ADMINISTRATOR).status_code
            assert (anonymous == 401) == (role is not None), path
            assert (reader == 403) == (role is Role.ADMINISTRATOR), path
            assert administrator not in (401, 403), path


# ---------- Tokens of an identity provider ----------


@pytest.fixture
def authenticator():
    authenticator = Authenticator(Config(oidc_issuer=ISSUER, oidc_audience="cato-rag"))
    keys = SimpleNamespace(get_signing_key_from_jwt=lambda token: KEY.public_key())
    authenticator.provider_keys = keys
    return authenticator


def make_token(key=KEY, minutes=5, **claims):
    claims = {
        "iss": ISSUER,
        "aud": "cato-rag",
        "sub": "123",
        "exp": datetime.now(UTC) + timedelta(minutes=minutes),
        "roles": ["reader"],
    } | claims
    return jwt.encode(claims, key, algorithm="RS256")


def test_reads_the_role_of_a_token(authenticator):
    assert authenticator.identify(make_token(name="Ada")).name == "Ada"
    both = make_token(roles=["reader", "administrator"])
    assert authenticator.identify(both).role is Role.ADMINISTRATOR


@pytest.mark.parametrize(
    "token",
    [
        None,
        "not a token",
        make_token(minutes=-5),
        make_token(aud="another application"),
        make_token(iss="https://attacker.test"),
        make_token(roles=[]),
        make_token(roles=["unknown"]),
        make_token(key=rsa.generate_private_key(public_exponent=65537, key_size=2048)),
        jwt.encode({"sub": "123", "roles": ["administrator"]}, None, algorithm="none"),
    ],
)
def test_refuses_bad_tokens(authenticator, token):
    with pytest.raises(InvalidCredentials):
        authenticator.identify(token)


def test_the_service_refuses_to_start_without_sign_in():
    with pytest.raises(ValueError, match="ADMINISTRATOR_KEY"):
        Config()
