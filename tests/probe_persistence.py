"""Processo separado para verificar persistência; não chama OpenAI."""

from dataclasses import replace
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from config import load_settings
from fakes import LocalEmbeddings
from search import search_documents

if __name__ == "__main__":
    collection = sys.argv[1]
    if not collection.startswith("test_"):
        raise SystemExit("Somente collections de teste.")
    settings = replace(load_settings(), collection=collection, embedding_model="synthetic-sha256")
    embeddings = LocalEmbeddings(settings.dimensions)
    results = search_documents("fato sintético 1", settings, embeddings=embeddings)
    print(json.dumps({"count": len(results), "first": results[0][0].page_content, "calls": embeddings.query_calls}))
