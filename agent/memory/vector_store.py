from __future__ import annotations

from pydantic import BaseModel, Field


class MemoryDocument(BaseModel):
    id: str
    text: str
    metadata: dict[str, str] = Field(default_factory=dict)


class InMemoryVectorStore(BaseModel):
    """Lightweight semantic-memory placeholder with lexical retrieval."""

    documents: list[MemoryDocument] = Field(default_factory=list)

    def add(self, document: MemoryDocument) -> None:
        self.documents.append(document)

    def search(self, query: str, limit: int = 5) -> list[MemoryDocument]:
        terms = {term.lower() for term in query.split()}

        def score(document: MemoryDocument) -> int:
            text = document.text.lower()
            return sum(1 for term in terms if term in text)

        ranked = sorted(self.documents, key=score, reverse=True)
        return [document for document in ranked[:limit] if score(document) > 0]


__all__ = ["InMemoryVectorStore", "MemoryDocument"]
