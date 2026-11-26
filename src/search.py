"""Busca vetorial única: PGVector já converte a pergunta em embedding."""

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from openai import OpenAIError

from config import SEARCH_K, Settings
from errors import provider_error
from store import open_store


def search_documents(
    question: str, settings: Settings, *, embeddings: Embeddings | None = None,
) -> list[tuple[Document, float]]:
    if not question.strip():
        return []
    try:
        with open_store(settings, embeddings=embeddings) as vector_store:
            if vector_store is None:
                return []
            # Score é distância de cosseno: menor é mais próximo. Sem limiar arbitrário.
            return vector_store.similarity_search_with_score(question, k=SEARCH_K)
    except OpenAIError as error:
        raise provider_error(error) from error
