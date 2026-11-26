"""Ingestão do PDF original. Executar: python src/ingest.py."""

from dataclasses import dataclass
import hashlib
from pathlib import Path
import sys
from uuid import NAMESPACE_URL, uuid5

from langchain_community.document_loaders import PyPDFLoader
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from openai import OpenAIError

from config import CHUNK_OVERLAP, CHUNK_SIZE, Settings, load_settings
from errors import AppError, DocumentError, provider_error
from store import open_store


@dataclass(frozen=True)
class PreparedPDF:
    pages: int
    chunks: list[Document]
    sha256: str


def prepare_pdf(path: Path) -> PreparedPDF:
    if not path.is_file():
        raise DocumentError("PDF não encontrado. Confira PDF_PATH.")
    try:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        pages = PyPDFLoader(str(path)).load()
    except Exception as error:
        raise DocumentError("Não foi possível ler o PDF. Confira formato, permissão e criptografia.") from error
    if not pages or not any(page.page_content.strip() for page in pages):
        raise DocumentError("PDF vazio ou sem texto extraível. OCR não faz parte deste desafio.")
    if any(not page.page_content.strip() for page in pages):
        raise DocumentError("Há página sem texto extraível. Revise o documento antes de ingerir parcialmente.")
    # Evitar persistir caminho absoluto pessoal ou metadados arbitrários do PDF.
    for index, page in enumerate(pages):
        page.metadata = {"source": path.name, "page": index, "document_sha256": digest}
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP, length_function=len,
        add_start_index=True, is_separator_regex=False,
    )
    chunks = splitter.split_documents(pages)
    if not chunks:
        raise DocumentError("O PDF não gerou chunks de texto.")
    for index, chunk in enumerate(chunks):
        chunk.metadata["chunk_index"] = index
    return PreparedPDF(len(pages), chunks, digest)


def chunk_ids(settings: Settings, prepared: PreparedPDF) -> list[str]:
    return [str(uuid5(NAMESPACE_URL, "|".join((
        settings.collection, settings.embedding_model, str(settings.dimensions),
        prepared.sha256, str(doc.metadata["page"]), str(index),
        hashlib.sha256(doc.page_content.encode()).hexdigest(),
    )))) for index, doc in enumerate(prepared.chunks)]


def ingest_pdf(settings: Settings, *, embeddings: Embeddings | None = None) -> PreparedPDF:
    prepared = prepare_pdf(settings.pdf_path)
    try:
        with open_store(settings, embeddings=embeddings, document_hash=prepared.sha256, create=True) as store:
            assert store is not None
            store.add_documents(prepared.chunks, ids=chunk_ids(settings, prepared))
    except OpenAIError as error:
        raise provider_error(error) from error
    return prepared


def main() -> int:
    try:
        result = ingest_pdf(load_settings())
        print(f"Ingestão concluída: {result.pages} páginas, {len(result.chunks)} chunks.")
        return 0
    except AppError as error:
        print(f"ERRO: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Ingestão interrompida. Reexecute para completar os mesmos IDs.", file=sys.stderr)
        return 130
    except Exception:
        print("ERRO: Falha inesperada na ingestão. Confira configuração e versões.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
