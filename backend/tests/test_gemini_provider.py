from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.services import ingestor


@pytest.mark.asyncio
async def test_embeddings_use_configured_gemini_model_and_dimensions(monkeypatch) -> None:
    embed_content = AsyncMock(
        return_value=SimpleNamespace(
            embeddings=[
                SimpleNamespace(values=[0.1, 0.2]),
                SimpleNamespace(values=[0.3, 0.4]),
            ]
        )
    )
    client = SimpleNamespace(
        aio=SimpleNamespace(models=SimpleNamespace(embed_content=embed_content))
    )
    monkeypatch.setattr(ingestor, "_client", lambda: client)
    monkeypatch.setattr(
        ingestor,
        "get_settings",
        lambda: SimpleNamespace(
            embedding_model="gemini-embedding-001",
            embedding_dimensions=2,
        ),
    )

    vectors = await ingestor.embed_texts(["first", "second"])

    assert vectors == [[0.1, 0.2], [0.3, 0.4]]
    embed_content.assert_awaited_once()
    call = embed_content.await_args.kwargs
    assert call["model"] == "gemini-embedding-001"
    assert call["contents"] == ["first", "second"]
    assert call["config"].output_dimensionality == 2


@pytest.mark.asyncio
async def test_embeddings_reject_unexpected_dimensions(monkeypatch) -> None:
    client = SimpleNamespace(
        aio=SimpleNamespace(
            models=SimpleNamespace(
                embed_content=AsyncMock(
                    return_value=SimpleNamespace(
                        embeddings=[SimpleNamespace(values=[0.1])]
                    )
                )
            )
        )
    )
    monkeypatch.setattr(ingestor, "_client", lambda: client)
    monkeypatch.setattr(
        ingestor,
        "get_settings",
        lambda: SimpleNamespace(
            embedding_model="gemini-embedding-001",
            embedding_dimensions=2,
        ),
    )

    with pytest.raises(RuntimeError, match="dimensions"):
        await ingestor.embed_texts(["text"])
