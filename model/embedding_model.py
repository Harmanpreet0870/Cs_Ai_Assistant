"""
Embedding Model — wraps sentence-transformers for encoding text.
"""

from sentence_transformers import SentenceTransformer
from config.settings import EMBEDDING_MODEL


class EmbeddingModel:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._model = None
        return cls._instance

    def load(self):
        if self._model is None:
            self._model = SentenceTransformer(EMBEDDING_MODEL)

    def encode(self, texts: list[str]):
        self.load()
        return self._model.encode(texts, convert_to_numpy=True)
