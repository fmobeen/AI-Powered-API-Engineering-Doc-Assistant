import hashlib
import os
from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_session
from app.models import Document
from app.schemas import DocumentOut, SeedResponse
from app.services.ingestor import IngestionError, index_document

router = APIRouter(prefix="/docs", tags=["documents"])
SAMPLE_DIR = Path(
    os.getenv("SAMPLE_DOCS_DIR", str(Path(__file__).resolve().parents[3] / "sample_docs"))
)


async def _ingest(session: AsyncSession, filename: str, data: bytes) -> Document:
    if len(data) > get_settings().max_upload_bytes:
        raise HTTPException(status_code=413, detail="Uploaded file exceeds the configured size limit.")
    try:
        return await index_document(session, filename, data)
    except IngestionError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/upload", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...), session: AsyncSession = Depends(get_session)
) -> Document:
    if not file.filename:
        raise HTTPException(status_code=400, detail="A filename is required.")
    data = await file.read(get_settings().max_upload_bytes + 1)
    return await _ingest(session, file.filename, data)


@router.post("/seed", response_model=SeedResponse)
async def seed_documents(session: AsyncSession = Depends(get_session)) -> SeedResponse:
    indexed: list[Document] = []
    for filename in ("sample-api.yaml", "authentication-and-rate-limiting.md"):
        path = SAMPLE_DIR / filename
        if not path.is_file():
            raise HTTPException(status_code=500, detail=f"Sample document is missing: {filename}")
        data = path.read_bytes()
        existing = (
            await session.execute(
                select(Document).where(Document.content_hash == hashlib.sha256(data).hexdigest())
            )
        ).scalar_one_or_none()
        indexed.append(existing or await _ingest(session, filename, data))
    return SeedResponse(indexed=indexed)


@router.get("", response_model=list[DocumentOut])
async def list_documents(session: AsyncSession = Depends(get_session)) -> list[Document]:
    result = await session.execute(select(Document).order_by(Document.created_at.desc()))
    return list(result.scalars().all())


@router.delete("/{doc_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(doc_id: UUID, session: AsyncSession = Depends(get_session)) -> None:
    document = await session.get(Document, doc_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found.")
    await session.delete(document)
    await session.commit()
