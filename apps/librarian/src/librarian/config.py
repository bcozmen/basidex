from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    openai_api_key: str = "EMPTY"

    #LLM service 
    llm_url: str = Field(
        default="http://127.0.0.1:8005/v1",
        validation_alias="LLM_URL",
    )
    llm_max_tokens: int = Field(
        default=60000,
        ge=1,
        validation_alias="LLM_MAX_TOKENS",
    )
    llm_context_window_tokens: int = Field(
        default=65536,
        ge=1,
        validation_alias="LLM_CONTEXT_WINDOW_TOKENS",
    )
    port: int = Field(
        default=8000,
        validation_alias=AliasChoices("LIBRARIAN_API_PORT", "LIBRARIAN_PORT"),
    )
    # Embedding service
    embedding_url: str = Field(
        default="http://127.0.0.1:8006/v1",
        validation_alias="EMBEDDING_URL",
    )

    # Reranker service
    reranker_url: str = Field(
        default="http://127.0.0.1:8007",
        validation_alias="RERANKER_URL",
    )

    # Prefer dedicated read-only env vars when configured; expose a role-neutral API.
    neo4j_uri: str = Field(
        default="bolt://localhost:7688",
        validation_alias="NEO4J_RO_URI",
    )
    neo4j_username: str = Field(
        validation_alias="NEO4J_RO_USERNAME"
    )
    neo4j_password: str = Field(
        validation_alias="NEO4J_RO_PASSWORD"
    )
    neo4j_database: str = Field(
        default="neo4j",
        validation_alias="NEO4J_RO_DATABASE",
    )

    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[4] / ".env.dev",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @property
    def llm_arguments(self) -> dict[str, int]:
        """LLM request arguments passed to ModelManager."""
        return {"max_tokens": self.llm_max_tokens}