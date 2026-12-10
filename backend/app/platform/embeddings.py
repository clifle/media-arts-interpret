"""Embeddings + semantic retrieval over the artwork dataset.

- Embedding provider is swappable: `openai` (text-embedding-3-small) or `fake`
  (deterministic local hashing embeddings, no API key — for local dev/tests).
  Controlled by AI_PROVIDER / OPENAI_API_KEY env.
- Vector store is swappable: Qdrant (if QDRANT_ENABLED=true) or an in-memory
  cosine store (default), so retrieval works with zero external services.

Each artwork is turned into one or more text chunks (title, description,
statements, people, metadata) and embedded; retrieval returns the owning
artwork id + the matched chunk.
"""

from __future__ import annotations

import hashlib
import math
import os
from dataclasses import dataclass, field
from typing import Optional

from app.models import Artwork, Dataset

EMBED_DIM = int(os.getenv("EMBEDDING_DIM", "1536"))


# --- embedding providers -------------------------------------------------

class FakeEmbedder:
    """Deterministic hashing embeddings: no network, stable across runs."""

    dim = EMBED_DIM

    def embed(self, texts: list[str]) -> list[list[float]]:
        out = []
        for t in texts:
            vec = [0.0] * self.dim
            for token in t.lower().split():
                h = int(hashlib.md5(token.encode()).hexdigest(), 16)
                idx = h % self.dim
                vec[idx] += 1.0
            norm = math.sqrt(sum(x * x for x in vec)) or 1.0
            out.append([x / norm for x in vec])
        return out


class OpenAIEmbedder:
    def __init__(self) -> None:
        from openai import OpenAI  # type: ignore

        self.client = OpenAI()
        self.model = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
        self.dim = EMBED_DIM

    def embed(self, texts: list[str]) -> list[list[float]]:
        resp = self.client.embeddings.create(model=self.model, input=texts)
        return [d.embedding for d in resp.data]


def get_embedder():
    provider = os.getenv("AI_PROVIDER", "fake").lower()
    if provider == "openai" and os.getenv("OPENAI_API_KEY"):
        return OpenAIEmbedder()
    return FakeEmbedder()


# --- chunking ------------------------------------------------------------

@dataclass
class Chunk:
    id: str
    artwork_id: str
    kind: str          # title | description | statement | people | metadata
    text: str
    vector: Optional[list[float]] = None


def artwork_chunks(art: Artwork) -> list[Chunk]:
    chunks: list[Chunk] = []

    def add(kind: str, text: str) -> None:
        if text and text.strip():
            chunks.append(Chunk(id=f"{art.id}:{kind}:{len(chunks)}",
                                artwork_id=art.id, kind=kind, text=text.strip()))

    add("title", art.title)
    add("description", art.short_description or "")
    for s in art.statements:
        add(f"statement:{s.type.value}", s.text)
    people = ", ".join(f"{p.name} ({p.role.value})" for p in art.people)
    add("people", people)
    meta = " | ".join(
        x for x in [
            f"date {art.creation_date.raw}" if art.creation_date and art.creation_date.raw else "",
            f"country {art.country}" if art.country else "",
            f"version {art.version}" if art.version else "",
            f"technique {art.extra.get('technique_tags','')}" if art.extra.get("technique_tags") else "",
        ] if x
    )
    add("metadata", meta)
    return chunks


# --- vector stores -------------------------------------------------------

def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(x * x for x in b)) or 1.0
    return dot / (na * nb)


@dataclass
class SearchHit:
    artwork_id: str
    kind: str
    text: str
    score: float


class InMemoryStore:
    def __init__(self) -> None:
        self.chunks: list[Chunk] = []

    def add(self, chunks: list[Chunk]) -> None:
        self.chunks.extend(chunks)

    def search(self, query_vec: list[float], top_k: int = 8) -> list[SearchHit]:
        scored = [
            SearchHit(c.artwork_id, c.kind, c.text, _cosine(query_vec, c.vector or []))
            for c in self.chunks if c.vector
        ]
        scored.sort(key=lambda h: h.score, reverse=True)
        return scored[:top_k]


class QdrantStore:
    def __init__(self, dim: int) -> None:
        from qdrant_client import QdrantClient  # type: ignore
        from qdrant_client.models import Distance, VectorParams  # type: ignore

        self.collection = os.getenv("QDRANT_COLLECTION", "media_art")
        self.client = QdrantClient(url=os.getenv("QDRANT_URL", "http://localhost:6333"))
        self.client.recreate_collection(
            self.collection,
            vectors_config=VectorParams(size=dim, distance=Distance.COSINE),
        )
        self._id = 0

    def add(self, chunks: list[Chunk]) -> None:
        from qdrant_client.models import PointStruct  # type: ignore

        points = []
        for c in chunks:
            if not c.vector:
                continue
            points.append(PointStruct(
                id=self._id, vector=c.vector,
                payload={"artwork_id": c.artwork_id, "kind": c.kind, "text": c.text},
            ))
            self._id += 1
        if points:
            self.client.upsert(self.collection, points=points)

    def search(self, query_vec: list[float], top_k: int = 8) -> list[SearchHit]:
        res = self.client.search(self.collection, query_vector=query_vec, limit=top_k)
        return [SearchHit(p.payload["artwork_id"], p.payload["kind"],
                          p.payload["text"], p.score) for p in res]


def get_store(dim: int):
    if os.getenv("QDRANT_ENABLED", "false").lower() == "true":
        try:
            return QdrantStore(dim)
        except Exception as e:  # noqa: BLE001
            print(f"Qdrant unavailable ({e}); using in-memory store.")
    return InMemoryStore()


# --- index + search facade ----------------------------------------------

class RetrievalIndex:
    def __init__(self) -> None:
        self.embedder = get_embedder()
        self.store = get_store(self.embedder.dim)

    def build(self, dataset: Dataset) -> "RetrievalIndex":
        all_chunks: list[Chunk] = []
        for art in dataset.artworks:
            all_chunks.extend(artwork_chunks(art))
        vectors = self.embedder.embed([c.text for c in all_chunks])
        for c, v in zip(all_chunks, vectors):
            c.vector = v
        self.store.add(all_chunks)
        self._count = len(all_chunks)
        return self

    def search(self, query: str, top_k: int = 8) -> list[SearchHit]:
        qv = self.embedder.embed([query])[0]
        return self.store.search(qv, top_k=top_k)


if __name__ == "__main__":
    from app.platform.dataset import load_dataset

    idx = RetrievalIndex().build(load_dataset())
    print(f"indexed {idx._count} chunks with {type(idx.embedder).__name__} "
          f"+ {type(idx.store).__name__}")
    for q in ["robots that question genetic engineering", "net art about biodiversity",
              "interactive sound installation Spain"]:
        print(f"\nQ: {q}")
        for h in idx.search(q, top_k=4):
            print(f"  {h.score:.3f} [{h.kind}] {h.artwork_id} :: {h.text[:60]}")
