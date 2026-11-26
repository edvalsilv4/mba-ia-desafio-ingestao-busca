"""Configuração única para ingestão e consulta, sem efeitos de rede."""

from dataclasses import dataclass, field
import os
from pathlib import Path

from dotenv import dotenv_values
from sqlalchemy.engine import URL, make_url

from errors import ConfigurationError

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 150
SEARCH_K = 10


@dataclass(frozen=True)
class Settings:
    database_url: URL = field(repr=False)
    api_key: str = field(default="", repr=False)
    allow_paid_calls: bool = False
    embedding_model: str = "text-embedding-3-small"
    chat_model: str = "gpt-4.1-mini-2025-04-14"
    dimensions: int = 1536
    collection: str = "desafio_langchain"
    pdf_path: Path = PROJECT_ROOT / "document.pdf"

    def require_paid_access(self) -> None:
        if not self.allow_paid_calls:
            raise ConfigurationError(
                "Chamadas pagas bloqueadas. Autorize o uso e configure "
                "ALLOW_PAID_API_CALLS=true no .env local."
            )
        if not self.api_key or self.api_key.startswith("SUBSTITUA"):
            raise ConfigurationError("Configure OPENAI_API_KEY no .env local.")

    def contract(self) -> dict:
        return {
            "contract_version": 1,
            "embedding_model": self.embedding_model,
            "dimensions": self.dimensions,
            "chunk_size": CHUNK_SIZE,
            "chunk_overlap": CHUNK_OVERLAP,
            "splitter": "RecursiveCharacterTextSplitter",
        }


def load_settings(root: Path = PROJECT_ROOT) -> Settings:
    # Não herdar tracing de outro projeto nem enviar dados para LangSmith.
    os.environ["LANGCHAIN_TRACING_V2"] = "false"
    os.environ["LANGSMITH_TRACING"] = "false"
    values = {**dotenv_values(root / ".env"), **os.environ}

    def value(key: str, default: str = "") -> str:
        return str(values.get(key) or default).strip()

    try:
        database = value("DATABASE_URL")
        if database:
            url = make_url(database)
            if url.drivername not in ("postgresql", "postgresql+psycopg"):
                raise ValueError("driver")
            url = url.set(drivername="postgresql+psycopg")
        else:
            password = value("POSTGRES_PASSWORD")
            if not password or password.startswith("SUBSTITUA"):
                raise ConfigurationError("Configure uma senha local em POSTGRES_PASSWORD.")
            url = URL.create(
                "postgresql+psycopg", username=value("POSTGRES_USER", "postgres"),
                password=password, host=value("POSTGRES_HOST", "127.0.0.1"),
                port=int(value("POSTGRES_PORT", "5432")), database=value("POSTGRES_DB", "rag"),
            )
        dimensions = int(value("EMBEDDING_DIMENSIONS", "1536"))
        if not 1 <= dimensions <= 3072:
            raise ValueError("dimensions")
        allowed = value("ALLOW_PAID_API_CALLS", "false").lower()
        if allowed not in ("true", "false"):
            raise ValueError("boolean")
        pdf = Path(value("PDF_PATH", "document.pdf"))
        return Settings(
            database_url=url, api_key=value("OPENAI_API_KEY"),
            allow_paid_calls=allowed == "true", dimensions=dimensions,
            embedding_model=value("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small"),
            chat_model=value("OPENAI_CHAT_MODEL", "gpt-4.1-mini-2025-04-14"),
            collection=value("PG_VECTOR_COLLECTION_NAME", "desafio_langchain"),
            pdf_path=(pdf if pdf.is_absolute() else root / pdf).resolve(),
        )
    except (ValueError, TypeError) as error:
        raise ConfigurationError("Configuração inválida de banco, dimensão ou permissão de API.") from error
