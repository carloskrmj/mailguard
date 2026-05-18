import asyncio
import hashlib
import logging
import os
import re
from abc import ABC, abstractmethod
from typing import Sequence

import numpy as np

from .cache import FileCache
from .exceptions import EmbeddingError


class EmbeddingProvider(ABC):
    model_name: str

    @abstractmethod
    async def embed_texts(self, texts: Sequence[str], cache_ttl_seconds: int) -> np.ndarray:
        raise NotImplementedError


class OpenAIEmbeddingProvider(EmbeddingProvider):
    def __init__(self, api_key: str, model_name: str, cache: FileCache):
        try:
            from openai import OpenAI
        except Exception as exc:  # pragma: no cover
            raise EmbeddingError("openai package is required for OpenAI embeddings.") from exc
        self.client = OpenAI(api_key=api_key)
        self.model_name = model_name
        self.cache = cache
        self.logger = logging.getLogger(self.__class__.__name__)

    async def embed_texts(self, texts: Sequence[str], cache_ttl_seconds: int) -> np.ndarray:
        if not texts:
            return np.empty((0, 1), dtype=float)

        vectors: list[np.ndarray | None] = [None] * len(texts)
        missing_indices: list[int] = []
        missing_texts: list[str] = []

        for idx, text in enumerate(texts):
            payload = {"model": self.model_name, "text": text}
            key = FileCache.make_key("embedding", payload)
            cached = self.cache.get_pickle(key, ttl_seconds=cache_ttl_seconds)
            if cached is not None:
                vectors[idx] = np.asarray(cached, dtype=float)
            else:
                missing_indices.append(idx)
                missing_texts.append(text if text.strip() else "[EMPTY]")

        if missing_texts:
            batch_size = 64
            for offset in range(0, len(missing_texts), batch_size):
                batch = missing_texts[offset : offset + batch_size]
                batch_indices = missing_indices[offset : offset + batch_size]
                try:
                    response = await asyncio.to_thread(
                        self.client.embeddings.create,
                        model=self.model_name,
                        input=batch,
                    )
                except Exception as exc:
                    raise EmbeddingError(f"OpenAI embeddings request failed: {exc}") from exc
                for local_idx, item in enumerate(response.data):
                    global_idx = batch_indices[local_idx]
                    vector = np.asarray(item.embedding, dtype=float)
                    vectors[global_idx] = vector
                    cache_payload = {"model": self.model_name, "text": texts[global_idx]}
                    cache_key = FileCache.make_key("embedding", cache_payload)
                    self.cache.set_pickle(cache_key, vector.tolist())

        if any(vector is None for vector in vectors):
            raise EmbeddingError("Failed to build embeddings for one or more chunks.")

        return np.vstack([vector for vector in vectors if vector is not None])


class SentenceTransformerEmbeddingProvider(EmbeddingProvider):
    def __init__(self, model_name: str, cache: FileCache):
        os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
        os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
        os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
        try:
            from sentence_transformers import SentenceTransformer
        except Exception as exc:  # pragma: no cover
            raise EmbeddingError(
                "sentence-transformers package is required for local embeddings."
            ) from exc
        self.model_name = model_name
        logging.getLogger("sentence_transformers").setLevel(logging.WARNING)
        logging.getLogger("huggingface_hub").setLevel(logging.WARNING)
        logging.getLogger("httpx").setLevel(logging.WARNING)
        try:
            self.model = SentenceTransformer(model_name)
        except Exception as exc:
            raise EmbeddingError(
                f"Failed to load sentence-transformers model '{model_name}': {exc}"
            ) from exc
        self.cache = cache

    async def embed_texts(self, texts: Sequence[str], cache_ttl_seconds: int) -> np.ndarray:
        if not texts:
            return np.empty((0, 1), dtype=float)

        vectors: list[np.ndarray | None] = [None] * len(texts)
        missing_indices: list[int] = []
        missing_texts: list[str] = []

        for idx, text in enumerate(texts):
            payload = {"model": self.model_name, "text": text}
            key = FileCache.make_key("embedding", payload)
            cached = self.cache.get_pickle(key, ttl_seconds=cache_ttl_seconds)
            if cached is not None:
                vectors[idx] = np.asarray(cached, dtype=float)
            else:
                missing_indices.append(idx)
                missing_texts.append(text if text.strip() else "[EMPTY]")

        if missing_texts:
            encoded = await asyncio.to_thread(
                self.model.encode,
                missing_texts,
                normalize_embeddings=True,
                show_progress_bar=False,
            )
            for local_idx, vector in enumerate(encoded):
                global_idx = missing_indices[local_idx]
                values = np.asarray(vector, dtype=float)
                vectors[global_idx] = values
                cache_payload = {"model": self.model_name, "text": texts[global_idx]}
                cache_key = FileCache.make_key("embedding", cache_payload)
                self.cache.set_pickle(cache_key, values.tolist())

        if any(vector is None for vector in vectors):
            raise EmbeddingError("Failed to build embeddings for one or more chunks.")
        return np.vstack([vector for vector in vectors if vector is not None])


class HashingEmbeddingProvider(EmbeddingProvider):
    """Lightweight deterministic fallback embedding provider."""

    def __init__(self, dims: int = 384):
        self.model_name = f"hashing-{dims}"
        self.dims = dims

    async def embed_texts(self, texts: Sequence[str], cache_ttl_seconds: int) -> np.ndarray:
        if not texts:
            return np.empty((0, 1), dtype=float)
        vectors = [self._embed_single(text if text.strip() else "[EMPTY]") for text in texts]
        return np.vstack(vectors)

    def _embed_single(self, text: str) -> np.ndarray:
        vector = np.zeros(self.dims, dtype=float)
        for token in re.findall(r"\w+", text.lower()):
            digest = hashlib.sha1(token.encode("utf-8")).hexdigest()
            value = int(digest, 16)
            index = value % self.dims
            sign = -1.0 if ((value >> 1) & 1) else 1.0
            vector[index] += sign
        norm = np.linalg.norm(vector)
        if norm > 0:
            vector /= norm
        return vector


def build_embedding_provider(
    openai_api_key: str | None,
    requested_model: str,
    cache: FileCache,
) -> EmbeddingProvider:
    logger = logging.getLogger("EmbeddingFactory")
    if requested_model.lower().startswith("hashing"):
        dims = 384
        try:
            parts = requested_model.split("-", 1)
            if len(parts) == 2 and parts[1].isdigit():
                dims = int(parts[1])
        except Exception:
            dims = 384
        logger.info("Using deterministic hashing embedding model: %s", requested_model)
        return HashingEmbeddingProvider(dims=dims)

    if openai_api_key:
        logger.info("Using OpenAI embedding model: %s", requested_model)
        return OpenAIEmbeddingProvider(
            api_key=openai_api_key,
            model_name=requested_model,
            cache=cache,
        )

    fallback_model = (
        requested_model
        if "/" in requested_model or requested_model.startswith("all-")
        else "sentence-transformers/all-MiniLM-L6-v2"
    )
    logger.info("OPENAI_API_KEY not found. Using local embeddings model: %s", fallback_model)
    try:
        return SentenceTransformerEmbeddingProvider(
            model_name=fallback_model,
            cache=cache,
        )
    except Exception:
        logger.warning(
            "sentence-transformers is unavailable. Falling back to deterministic hashing embeddings."
        )
        return HashingEmbeddingProvider(dims=384)


def cosine_similarity_matrix(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    if a.size == 0 or b.size == 0:
        return np.empty((a.shape[0], b.shape[0]))
    a_norm = np.linalg.norm(a, axis=1, keepdims=True)
    b_norm = np.linalg.norm(b, axis=1, keepdims=True)
    a_norm[a_norm == 0] = 1e-12
    b_norm[b_norm == 0] = 1e-12
    return (a / a_norm) @ (b / b_norm).T
