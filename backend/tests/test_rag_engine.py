from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.services import rag_engine


@pytest.mark.asyncio
async def test_answer_uses_gemini_interactions_with_stateless_grounded_prompt(
    monkeypatch,
) -> None:
    document_id = uuid4()
    document = SimpleNamespace(id=document_id, name="api.yaml")
    chunk = SimpleNamespace(
        id=uuid4(),
        content='{"method":"GET","path":"/auth","summary":"Authenticate"}',
        label="GET /auth",
    )
    session = SimpleNamespace(
        execute=AsyncMock(return_value=SimpleNamespace(all=lambda: [(chunk, document, 0.1)]))
    )
    create_interaction = AsyncMock(
        return_value=SimpleNamespace(output_text="Use a bearer token.")
    )
    client = SimpleNamespace(
        aio=SimpleNamespace(
            interactions=SimpleNamespace(create=create_interaction)
        )
    )
    monkeypatch.setattr(rag_engine, "embed_texts", AsyncMock(return_value=[[0.1, 0.2]]))
    monkeypatch.setattr(rag_engine, "get_settings", lambda: SimpleNamespace(
        chat_model="gemini-3.5-flash-lite",
        top_k=5,
        confidence_threshold=0.35,
    ))
    monkeypatch.setattr(rag_engine, "_client", lambda: client)

    response = await rag_engine.answer_question(session, "How do I authenticate?")

    assert response.answer == "Use a bearer token."
    assert response.citations[0].document_id == document_id
    create_interaction.assert_awaited_once()
    request = create_interaction.await_args.kwargs
    assert request["model"] == "gemini-3.5-flash-lite"
    assert "Authenticate" in request["input"]
    assert "only using the supplied retrieved documentation" in request["system_instruction"]
    assert request["generation_config"] == {"temperature": 0}
    assert request["store"] is False
