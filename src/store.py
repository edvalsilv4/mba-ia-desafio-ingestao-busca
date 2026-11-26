"""PGVector e contrato persistido para impedir mistura de modelos/documentos."""

from contextlib import contextmanager
from collections.abc import Iterator
import math

from langchain_core.embeddings import Embeddings
from langchain_openai import OpenAIEmbeddings
from langchain_postgres import PGVector
from langchain_postgres.vectorstores import DistanceStrategy
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from config import Settings
from errors import CompatibilityError, DatabaseError


class CheckedEmbeddings(Embeddings):
    """Validar o retorno antes de enviar vetores incompatíveis ao PostgreSQL."""

    def __init__(self, delegate: Embeddings, dimensions: int):
        self.delegate = delegate
        self.dimensions = dimensions

    def check(self, vector: list[float]) -> list[float]:
        if len(vector) != self.dimensions or not all(math.isfinite(v) for v in vector):
            raise CompatibilityError("O modelo retornou embedding com dimensão ou valores incompatíveis.")
        return vector

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        vectors = self.delegate.embed_documents(texts)
        if len(vectors) != len(texts):
            raise CompatibilityError("O modelo retornou quantidade de embeddings incompatível.")
        return [self.check(vector) for vector in vectors]

    def embed_query(self, text: str) -> list[float]:
        return self.check(self.delegate.embed_query(text))


def make_embeddings(settings: Settings) -> OpenAIEmbeddings:
    settings.require_paid_access()
    return OpenAIEmbeddings(
        api_key=settings.api_key, model=settings.embedding_model,
        dimensions=settings.dimensions, base_url="https://api.openai.com/v1",
        request_timeout=45, max_retries=0, chunk_size=32,
    )


@contextmanager
def open_store(
    settings: Settings, *, embeddings: Embeddings | None = None,
    document_hash: str | None = None, create: bool = False,
) -> Iterator[PGVector | None]:
    engine = create_engine(
        settings.database_url, connect_args={"connect_timeout": 5},
        pool_pre_ping=True, hide_parameters=True,
    )
    expected = settings.contract()
    try:
        with engine.connect() as connection:
            if not connection.scalar(text("SELECT 1 FROM pg_extension WHERE extname='vector'")):
                raise DatabaseError("Extensão vector ausente. Execute o bootstrap do Docker Compose.")
            dimension = connection.scalar(text(
                "SELECT format_type(atttypid, atttypmod) FROM pg_attribute "
                "WHERE attrelid=to_regclass('public.langchain_pg_embedding') "
                "AND attname='embedding' AND NOT attisdropped"
            ))
            if dimension is not None and dimension != f"vector({settings.dimensions})":
                raise CompatibilityError(
                    "Dimensão da tabela incompatível. Use outro banco isolado; não exclua volumes."
                )
            has_collections = connection.scalar(text("SELECT to_regclass('public.langchain_pg_collection')"))
            row = None
            if has_collections:
                row = connection.execute(text(
                    "SELECT uuid, cmetadata FROM langchain_pg_collection WHERE name=:name"
                ), {"name": settings.collection}).mappings().first()
            if row is not None:
                metadata = row["cmetadata"] or {}
                if not isinstance(metadata, dict):
                    raise CompatibilityError("Metadados da collection inválidos.")
                if any(metadata.get(k) != v for k, v in expected.items()):
                    raise CompatibilityError("Modelo ou configuração da collection incompatível com a ingestão.")
                if document_hash and metadata.get("document_sha256") != document_hash:
                    raise CompatibilityError("O PDF mudou. Escolha outra collection; os dados anteriores foram preservados.")
                count = connection.scalar(text(
                    "SELECT count(*) FROM langchain_pg_embedding WHERE collection_id=:id"
                ), {"id": row["uuid"]})
                if not create and not count:
                    yield None
                    return
            elif not create:
                yield None
                return
        if create and not document_hash:
            raise CompatibilityError("A ingestão exige identificação SHA-256 do PDF.")
        metadata = {**expected, "document_sha256": document_hash}
        vector_store = PGVector(
            embeddings=CheckedEmbeddings(
                embeddings if embeddings is not None else make_embeddings(settings), settings.dimensions,
            ),
            connection=engine, collection_name=settings.collection,
            collection_metadata=metadata, embedding_length=settings.dimensions,
            distance_strategy=DistanceStrategy.COSINE, use_jsonb=True,
            create_extension=False, pre_delete_collection=False,
        )
        yield vector_store
    except SQLAlchemyError as error:
        raise DatabaseError("Falha no PostgreSQL. Confira serviço, credenciais e configuração do banco.") from error
    finally:
        engine.dispose()
