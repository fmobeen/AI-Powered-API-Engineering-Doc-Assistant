import hashlib
import json
import re
from pathlib import PurePath
from typing import Any

import yaml
from google import genai
from google.genai import types
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models import Document, DocumentChunk

HTTP_METHODS = {"get", "post", "put", "patch", "delete", "options", "head", "trace"}


class OpenAPIInfo(BaseModel):
    model_config = ConfigDict(extra="allow")
    title: str
    version: str


class OpenAPISpec(BaseModel):
    model_config = ConfigDict(extra="allow")
    info: OpenAPIInfo
    paths: dict[str, dict[str, Any]]
    openapi: str | None = None
    swagger: str | None = None
    components: dict[str, Any] | None = None
    security: list[dict[str, list[str]]] | None = None
    servers: list[dict[str, Any]] | None = None


class IngestionError(ValueError):
    pass


def _client() -> genai.Client:
    settings = get_settings()
    if not settings.google_api_key:
        raise RuntimeError("Configure GOOGLE_API_KEY before indexing documents.")
    return genai.Client(api_key=settings.google_api_key)


def _json_text(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True)


def _resolve_local_refs(value: Any, root: dict[str, Any], active: frozenset[str] = frozenset()) -> Any:
    if isinstance(value, list):
        return [_resolve_local_refs(item, root, active) for item in value]
    if not isinstance(value, dict):
        return value

    reference = value.get("$ref")
    if isinstance(reference, str) and reference.startswith("#/") and reference not in active:
        target: Any = root
        try:
            for segment in reference[2:].split("/"):
                target = target[segment.replace("~1", "/").replace("~0", "~")]
        except (KeyError, TypeError):
            target = None
        if target is not None:
            resolved = _resolve_local_refs(target, root, active | {reference})
            siblings = {key: item for key, item in value.items() if key != "$ref"}
            if siblings and isinstance(resolved, dict):
                resolved = {**resolved, **siblings}
            return resolved
    return {
        key: _resolve_local_refs(item, root, active)
        for key, item in value.items()
    }


def chunk_openapi(raw: dict[str, Any]) -> list[tuple[str, str]]:
    try:
        spec = OpenAPISpec.model_validate(raw)
    except ValidationError as exc:
        raise IngestionError(f"Invalid OpenAPI/Swagger document: {exc}") from exc

    scheme_definitions = (
        (spec.components or {}).get("securitySchemes")
        or raw.get("securityDefinitions")
        or {}
    )
    chunks: list[tuple[str, str]] = []
    for path, path_item in spec.paths.items():
        path_parameters = path_item.get("parameters", [])
        for method, operation in path_item.items():
            if method.lower() not in HTTP_METHODS or not isinstance(operation, dict):
                continue
            operation_parameters = operation.get("parameters", [])
            security = operation.get("security", spec.security)
            security_detail = {
                "requirements": security or [],
                "schemes": {
                    name: scheme_definitions.get(name, {})
                    for requirement in security or []
                    for name in requirement
                },
            }
            details = {
                "api": {
                    "title": spec.info.title,
                    "version": spec.info.version,
                    "servers": spec.servers or raw.get("servers", []),
                    "host": raw.get("host"),
                    "basePath": raw.get("basePath"),
                    "schemes": raw.get("schemes"),
                },
                "method": method.upper(),
                "path": path,
                "summary": operation.get("summary") or operation.get("operationId") or "",
                "description": operation.get("description", ""),
                "security": security_detail,
                "parameters": _resolve_local_refs(
                    [*path_parameters, *operation_parameters], raw
                ),
                "requestBody": _resolve_local_refs(
                    operation.get("requestBody") or operation.get("consumes") or None, raw
                ),
                "responses": _resolve_local_refs(operation.get("responses", {}), raw),
            }
            if not any((details["summary"], details["description"], details["responses"],
                        details["parameters"], details["requestBody"])):
                continue
            label = f"{method.upper()} {path}"
            chunks.append((label, _json_text(details)))

    if not chunks:
        raise IngestionError("The OpenAPI document contains no endpoint operations to index.")
    return chunks


def chunk_markdown(text: str) -> list[tuple[str, str]]:
    chunks: list[tuple[str, str]] = []
    headings: list[tuple[int, str]] = []
    body: list[str] = []

    def flush() -> None:
        content = "\n".join(body).strip()
        if content:
            label = " > ".join(title for _, title in headings) or "Introduction"
            chunks.append((label, f"{label}\n\n{content}" if label != "Introduction" else content))
        body.clear()

    for line in text.splitlines():
        match = re.match(r"^(#{2,3})[ \t]+(.+?)\s*#*\s*$", line)
        if match:
            flush()
            level, title = len(match.group(1)), match.group(2).strip()
            headings = [(depth, heading) for depth, heading in headings if depth < level]
            headings.append((level, title))
        else:
            body.append(line)
    flush()
    return chunks


def parse_document(filename: str, data: bytes) -> tuple[str, str, list[tuple[str, str]], str]:
    name = PurePath(filename).name
    suffix = PurePath(name).suffix.lower()
    if suffix not in {".yaml", ".yml", ".json", ".md"}:
        raise IngestionError("Unsupported file type. Upload .yaml, .yml, .json, or .md files.")
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise IngestionError("Documents must be valid UTF-8 text.") from exc
    if not text.strip():
        raise IngestionError("The uploaded document is empty.")

    if suffix == ".md":
        chunks = chunk_markdown(text)
        file_type = "markdown"
    else:
        try:
            raw = json.loads(text) if suffix == ".json" else yaml.safe_load(text)
        except (json.JSONDecodeError, yaml.YAMLError) as exc:
            raise IngestionError(f"Could not parse document: {exc}") from exc
        if not isinstance(raw, dict):
            raise IngestionError("OpenAPI/Swagger document must have a YAML or JSON object at its root.")
        chunks = chunk_openapi(raw)
        file_type = "openapi"
    if not chunks:
        raise IngestionError("No indexable content was found in the document.")
    return name, file_type, chunks, hashlib.sha256(data).hexdigest()


async def embed_texts(texts: list[str]) -> list[list[float]]:
    settings = get_settings()
    client = _client()
    response = await client.aio.models.embed_content(
        model=settings.embedding_model,
        contents=texts,
        config=types.EmbedContentConfig(
            output_dimensionality=settings.embedding_dimensions,
        ),
    )
    if not response.embeddings:
        raise RuntimeError("The Gemini embedding service returned no vectors.")
    vectors = [embedding.values for embedding in response.embeddings if embedding.values]
    if len(vectors) != len(texts):
        raise RuntimeError("The embedding service returned an unexpected number of vectors.")
    if any(len(vector) != settings.embedding_dimensions for vector in vectors):
        raise RuntimeError(
            "Embedding dimensions do not match EMBEDDING_DIMENSIONS; configure the model and database dimension consistently."
        )
    return vectors


async def index_document(session: AsyncSession, filename: str, data: bytes) -> Document:
    name, file_type, chunks, content_hash = parse_document(filename, data)
    vectors = await embed_texts([content for _, content in chunks])
    document = Document(
        name=name,
        file_type=file_type,
        content_hash=content_hash,
        chunk_count=len(chunks),
        chunks=[
            DocumentChunk(content=content, label=label, embedding=vector)
            for (label, content), vector in zip(chunks, vectors, strict=True)
        ],
    )
    session.add(document)
    await session.commit()
    await session.refresh(document)
    return document
