import hashlib
import math

from langchain_core.embeddings import Embeddings


class LocalEmbeddings(Embeddings):
    """Vetores sintéticos determinísticos; não representam semântica."""

    def __init__(self, dimensions=1536):
        self.dimensions = dimensions
        self.query_calls = 0
        self.document_calls = 0

    def vector(self, text):
        digest = hashlib.sha256(text.encode()).digest()
        values = [float(digest[i % len(digest)] + 1) for i in range(self.dimensions)]
        norm = math.sqrt(sum(v * v for v in values))
        return [v / norm for v in values]

    def embed_documents(self, texts):
        self.document_calls += 1
        return [self.vector(text) for text in texts]

    def embed_query(self, text):
        self.query_calls += 1
        return self.vector(text)
