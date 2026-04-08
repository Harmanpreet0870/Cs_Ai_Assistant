"""
Search Engine — loads knowledge.json, encodes questions,
and finds best match via cosine similarity.

FIX: Instead of embedding only the question, we now embed a combined string of
     question + topic + short answer. This widens the semantic surface so that
     differently-worded queries (e.g. "explain deadlock", "deadlock in OS",
     "what causes deadlock") all match correctly.
"""

import json
import numpy as np
from config.settings import KNOWLEDGE_FILE, SIMILARITY_THRESHOLD
from model.embedding_model import EmbeddingModel
from model.similarity import cosine_similarity


class SearchEngine:
    def __init__(self):
        self.embedder = EmbeddingModel()
        self.entries = []
        self.question_embeddings = None

    def load(self):
        """Load dataset and pre-compute embeddings for all entries."""
        with open(KNOWLEDGE_FILE, "r", encoding="utf-8") as f:
            self.entries = json.load(f)

        # FIX: Combine question + topic + short answer into one embedding string.
        # Previously only the question was embedded, so paraphrased queries
        # scored low even when the topic was an exact match.
        texts = [
            f"{e['question']} {e.get('topic', '')} {e.get('answer_short', '')}"
            for e in self.entries
        ]
        self.question_embeddings = self.embedder.encode(texts)

    def search(self, query: str) -> dict | None:
        """
        Find the best matching entry for the query.
        Returns dict with keys: entry, score, is_local
        or None if no match above threshold.
        """
        if self.question_embeddings is None:
            self.load()

        query_vec = self.embedder.encode([query])[0]
        best_score = -1.0
        best_idx = -1

        for i, emb in enumerate(self.question_embeddings):
            score = cosine_similarity(query_vec, emb)
            if score > best_score:
                best_score = score
                best_idx = i

        if best_score >= SIMILARITY_THRESHOLD:
            return {
                "entry": self.entries[best_idx],
                "score": best_score,
                "is_local": True,
            }

        return None  # below threshold → dataset fallback needed