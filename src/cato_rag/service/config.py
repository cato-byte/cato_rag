"""Settings, read from environment variables that start with CATO_RAG_."""

from pathlib import Path
from typing import Literal

from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Config(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="CATO_RAG_", env_ignore_empty=True)

    # PostgreSQL. With an identity, the password is a short-lived token instead.
    database_url: str = "postgresql://postgres@localhost:5432/postgres"
    database_password: SecretStr | None = None
    database_identity: Literal["azure"] | None = None

    # Model of the first index, created when the database is empty.
    default_model: str = "multilingual-e5-small"
    max_file_megabytes: int = 20

    # Sign in with a key...
    administrator_key: SecretStr | None = None
    reader_key: SecretStr | None = None
    # ...or with a token from an identity provider.
    oidc_issuer: str | None = None
    oidc_audience: str | None = None
    oidc_roles_claim: str = "roles"

    # Any server compatible with the OpenAI API. Without it, the service only searches.
    llm_url: str | None = None
    llm_model: str | None = None
    llm_key: SecretStr | None = None

    # The built web interface: see web/.
    web_folder: Path | None = None

    @model_validator(mode="after")
    def check(self):
        if not (self.administrator_key or self.oidc_issuer):
            raise ValueError("Set CATO_RAG_ADMINISTRATOR_KEY or CATO_RAG_OIDC_ISSUER.")
        if self.oidc_issuer and not self.oidc_audience:
            raise ValueError("CATO_RAG_OIDC_ISSUER also needs CATO_RAG_OIDC_AUDIENCE.")
        if self.llm_url and not self.llm_model:
            raise ValueError("CATO_RAG_LLM_URL also needs CATO_RAG_LLM_MODEL.")
        return self
