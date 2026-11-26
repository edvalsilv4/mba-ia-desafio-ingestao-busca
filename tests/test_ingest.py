from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import pytest
from langchain_core.documents import Document
from sqlalchemy.engine import make_url

from config import CHUNK_OVERLAP, CHUNK_SIZE, PROJECT_ROOT, Settings, load_settings
from errors import ConfigurationError, DocumentError
from ingest import chunk_ids, prepare_pdf
from store import make_embeddings


def test_original_pdf_and_chunk_contract():
    prepared = prepare_pdf(PROJECT_ROOT / "document.pdf")
    assert prepared.pages == 34
    assert prepared.sha256 == "487adc82839c525365caa5feef4c7de01be10d3375ee43c9a2dfd24331274ca8"
    assert CHUNK_SIZE == 1000 and CHUNK_OVERLAP == 150
    assert all(0 < len(c.page_content) <= 1000 for c in prepared.chunks)
    assert any("SuperTechIABrazil R$ 10.000.000,00 2025" in c.page_content for c in prepared.chunks)
    assert all(c.metadata["source"] == "document.pdf" for c in prepared.chunks)
    assert all(0 <= c.metadata["page"] < 34 for c in prepared.chunks)
    assert all(c.metadata["start_index"] >= 0 for c in prepared.chunks)


def test_character_overlap_on_controlled_text(tmp_path):
    path = tmp_path / "synthetic.pdf"
    path.write_bytes(b"synthetic test file")
    text = "a" * 2300
    with patch("ingest.PyPDFLoader") as loader:
        loader.return_value.load.return_value = [Document(page_content=text)]
        result = prepare_pdf(path)
    assert [c.metadata["start_index"] for c in result.chunks] == [0, 850, 1700]
    assert [len(c.page_content) for c in result.chunks] == [1000, 1000, 600]


def test_ids_stable_and_scoped_to_collection():
    settings = Settings(make_url("postgresql+psycopg://localhost/test"))
    prepared = prepare_pdf(PROJECT_ROOT / "document.pdf")
    first = chunk_ids(settings, prepared)
    assert first == chunk_ids(settings, prepared)
    assert len(set(first)) == len(prepared.chunks)
    assert not set(first) & set(chunk_ids(replace(settings, collection="another"), prepared))


def test_pdf_missing(tmp_path):
    with pytest.raises(DocumentError, match="não encontrado"):
        prepare_pdf(tmp_path / "absent.pdf")


@pytest.mark.parametrize("pages", [[], [Document(page_content="   ")], [Document(page_content="ok"), Document(page_content="")]])
def test_pdf_without_extractable_text(tmp_path, pages):
    path = tmp_path / "empty.pdf"
    path.write_bytes(b"synthetic")
    with patch("ingest.PyPDFLoader") as loader:
        loader.return_value.load.return_value = pages
        with pytest.raises(DocumentError):
            prepare_pdf(path)


def test_invalid_pdf(tmp_path):
    path = tmp_path / "invalid.pdf"
    path.write_bytes(b"%PDF-invalid")
    with pytest.raises(DocumentError, match="ler o PDF"):
        prepare_pdf(path)


def test_config_paths_and_safe_repr(tmp_path):
    (tmp_path / ".env").write_text("POSTGRES_PASSWORD=synthetic-password\nOPENAI_API_KEY=synthetic-key\n")
    settings = load_settings(tmp_path)
    assert settings.pdf_path == tmp_path / "document.pdf"
    assert "synthetic" not in repr(settings)
    assert settings.database_url.password == "synthetic-password"


def test_paid_calls_disabled_before_client_construction():
    settings = Settings(make_url("postgresql+psycopg://localhost/test"), api_key="synthetic")
    with patch("store.OpenAIEmbeddings") as factory:
        with pytest.raises(ConfigurationError, match="bloqueadas"):
            make_embeddings(settings)
        factory.assert_not_called()


def test_api_key_required_after_permission():
    settings = Settings(make_url("postgresql+psycopg://localhost/test"), allow_paid_calls=True)
    with pytest.raises(ConfigurationError, match="OPENAI_API_KEY"):
        make_embeddings(settings)
