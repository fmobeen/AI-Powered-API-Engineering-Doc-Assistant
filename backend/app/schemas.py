from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    file_type: str
    chunk_count: int
    created_at: datetime


class Citation(BaseModel):
    document_id: UUID
    document_name: str
    label: str
    preview: str
    similarity: float = Field(ge=0.0, le=1.0)


class ChatQuery(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    doc_id: UUID | None = None


class ChatResponse(BaseModel):
    answer: str
    citations: list[Citation]
    grounded: bool


class SeedResponse(BaseModel):
    indexed: list[DocumentOut]
