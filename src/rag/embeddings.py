"""
Embedding Model Abstraction (Lớp 04 RAG).

Hỗ trợ:
- `HashTfidfEmbedder`: Embedder cục bộ 0 phụ thuộc (Feature Hashing + L2 norm),
  cho phép benchmark Vector Search và Hybrid Search offline mà không cần gọi API.
- `OpenAICompatibleEmbedder`: Adapter sẵn sàng gọi API embedding thật khi triển khai production.
"""

from __future__ import annotations

import hashlib
import math
import re
from typing import Protocol

from openai import AsyncOpenAI

_TOKEN_RE = re.compile(r"[a-z0-9_]+", re.IGNORECASE)


def tokenize(text: str) -> list[str]:
    """Tách từ chuẩn hóa chữ thường cho cả BM25 và Feature Hashing."""
    return _TOKEN_RE.findall(text.lower())


class Embedder(Protocol):
    """Interface chung cho mọi Embedding Model."""

    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


class HashTfidfEmbedder:
    """
    Embedder cục bộ dùng Feature Hashing trên unigram + bigram + char-ngrams.
    Không phụ thuộc thư viện ngoài, kết quả ổn định (deterministic) để chạy unit test & benchmark offline.
    """

    def __init__(self, dim: int = 512) -> None:
        self.dim = dim

    def _featurize(self, text: str) -> list[float]:
        vec = [0.0] * self.dim
        tokens = tokenize(text)
        if not tokens:
            return vec

        features: list[tuple[str, float]] = []
        for tok in tokens:
            features.append((f"w:{tok}", 1.0))
            if len(tok) >= 4:
                for i in range(len(tok) - 3):
                    features.append((f"c:{tok[i:i+4]}", 0.35))
        for i in range(len(tokens) - 1):
            features.append((f"b:{tokens[i]}_{tokens[i+1]}", 0.8))

        for feat, weight in features:
            digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
            idx = int.from_bytes(digest[:4], "little") % self.dim
            sign = 1.0 if (digest[4] & 1) == 0 else -1.0
            vec[idx] += sign * weight

        norm = math.sqrt(sum(v * v for v in vec))
        if norm > 0:
            vec = [v / norm for v in vec]
        return vec

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._featurize(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._featurize(text)


class OpenAICompatibleEmbedder:
    """Adapter gọi endpoint `/embeddings` chuẩn OpenAI-compatible (dùng khi chạy live)."""

    def __init__(self, api_key: str, model: str, base_url: str | None = None) -> None:
        self.model = model
        self._client = AsyncOpenAI(api_key=api_key, base_url=base_url)

    async def aembed_documents(self, texts: list[str]) -> list[list[float]]:
        resp = await self._client.embeddings.create(model=self.model, input=texts)
        return [item.embedding for item in resp.data]

    async def aembed_query(self, text: str) -> list[float]:
        vecs = await self.aembed_documents([text])
        return vecs[0]
