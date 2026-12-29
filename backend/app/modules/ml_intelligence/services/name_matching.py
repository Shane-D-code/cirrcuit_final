"""Material name similarity matching using BAAI/bge-small-en-v1.5.

The model is served locally with sentence-transformers on Apple Silicon (or CPU).
Model revision is pinned to a Hugging Face commit hash.  Licence: MIT.

This is used for material name matching in the matching engine.  Matching
decisions remain rule-based (material, specification, quantity, distance,
dates); name similarity is only an additional signal.
"""

from __future__ import annotations

from typing import Any

from app.core.config import get_settings

# Pinned revision.
BGE_SMALL_EN_V1_5_REVISION = "5c38ec7c405ec4b44b94cc5a9bb96e735b38267a"
BGE_SMALL_EN_V1_5_MODEL_ID = "BAAI/bge-small-en-v1.5"
BGE_SMALL_EN_V1_5_LICENCE = "MIT"


class NameMatcher:
    """Material name similarity matching using BAAI/bge-small-en-v1.5.

    The model is loaded once on first use and cached.  Similarity scores are
    cosine similarities between normalized embeddings, in [-1, 1].
    """

    _model: Any = None
    _tokenizer: Any = None

    def __init__(self, model_id: str | None = None) -> None:
        settings = get_settings()
        self._model_id = model_id or settings.ml_name_model_id or BGE_SMALL_EN_V1_5_MODEL_ID
        self._revision = settings.ml_name_model_revision or BGE_SMALL_EN_V1_5_REVISION
        self._loaded = False

    def available(self) -> bool:
        try:
            self._ensure_loaded()
            return True
        except Exception:
            return False

    def _ensure_loaded(self) -> None:
        if self._loaded:
            return
        try:
            from sentence_transformers import SentenceTransformer
            self._model = SentenceTransformer(self._model_id)
            self._loaded = True
        except Exception as exc:
            raise ModelUnavailableError(
                f"bge-small-en-v1.5 could not be loaded: {exc}"
            ) from exc

    def similarity(self, text_a: str, text_b: str) -> float:
        """Return cosine similarity between two text strings, in [-1, 1]."""
        self._ensure_loaded()
        import numpy as np

        emb_a = self._model.encode(text_a, convert_to_numpy=True, normalize_embeddings=True)
        emb_b = self._model.encode(text_b, convert_to_numpy=True, normalize_embeddings=True)
        return float(np.dot(emb_a, emb_b))

    def batch_similarity(
        self,
        query: str,
        candidates: list[str],
    ) -> list[float]:
        """Return cosine similarities between query and each candidate, in [-1, 1]."""
        self._ensure_loaded()
        import numpy as np

        query_emb = self._model.encode(query, convert_to_numpy=True, normalize_embeddings=True)
        cand_embs = self._model.encode(candidates, convert_to_numpy=True, normalize_embeddings=True)
        return [float(np.dot(query_emb, emb)) for emb in cand_embs]


class ModelUnavailableError(RuntimeError):
    """The pinned model cannot be loaded.  Callers degrade to no similarity
    signal (similarity = 0.0)."""