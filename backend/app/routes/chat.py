from fastapi import APIRouter, Depends, HTTPException
from google.genai._interactions import APIError as InteractionsAPIError
from google.genai.errors import APIError
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.schemas import ChatQuery, ChatResponse
from app.services.rag_engine import answer_question

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/query", response_model=ChatResponse)
async def query_documents(
    request: ChatQuery, session: AsyncSession = Depends(get_session)
) -> ChatResponse:
    try:
        return await answer_question(session, request.question, request.doc_id)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except (APIError, InteractionsAPIError) as exc:
        raise HTTPException(status_code=502, detail=f"AI service request failed: {exc}") from exc
