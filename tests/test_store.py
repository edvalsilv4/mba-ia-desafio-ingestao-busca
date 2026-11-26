from dataclasses import replace
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text

from config import load_settings
from errors import CompatibilityError
from fakes import LocalEmbeddings
from ingest import ingest_pdf
from store import CheckedEmbeddings, open_store


def test_returned_dimension_checked():
    checked = CheckedEmbeddings(LocalEmbeddings(3), 1536)
    with pytest.raises(CompatibilityError, match="dimensão"):
        checked.embed_query("test")


@pytest.mark.database
def test_ingest_twice_and_preserve_model_contract():
    settings = replace(load_settings(), collection="test_ingest_" + uuid4().hex, embedding_model="synthetic-sha256")
    embeddings = LocalEmbeddings(settings.dimensions)
    first = ingest_pdf(settings, embeddings=embeddings)
    second = ingest_pdf(settings, embeddings=embeddings)
    assert len(first.chunks) == len(second.chunks) == 67
    engine = create_engine(settings.database_url)
    try:
        with engine.connect() as conn:
            count = conn.scalar(text(
                "SELECT count(*) FROM langchain_pg_embedding e JOIN langchain_pg_collection c "
                "ON e.collection_id=c.uuid WHERE c.name=:name"
            ), {"name": settings.collection})
            assert count == 67
        with pytest.raises(CompatibilityError, match="Modelo"):
            with open_store(replace(settings, embedding_model="other-model"), embeddings=embeddings):
                pass
        with pytest.raises(CompatibilityError, match="Dimensão"):
            with open_store(replace(settings, dimensions=768), embeddings=LocalEmbeddings(768)):
                pass
        with pytest.raises(CompatibilityError, match="PDF mudou"):
            with open_store(settings, embeddings=embeddings, document_hash="changed", create=True):
                pass
    finally:
        engine.dispose()
