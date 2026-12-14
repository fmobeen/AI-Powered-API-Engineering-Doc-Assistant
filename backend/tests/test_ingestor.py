import json

import pytest
import yaml

from app.services.ingestor import IngestionError, chunk_markdown, chunk_openapi, parse_document

OPENAPI = {
    "openapi": "3.0.3",
    "info": {"title": "Widget API", "version": "1.0.0"},
    "components": {
        "securitySchemes": {
            "BearerAuth": {"type": "http", "scheme": "bearer"}
        },
        "schemas": {
            "WidgetInput": {
                "type": "object",
                "required": ["name"],
                "properties": {"name": {"type": "string"}},
            }
        },
    },
    "paths": {
        "/widgets": {
            "post": {
                "summary": "Create a widget",
                "security": [{"BearerAuth": []}],
                "parameters": [{"name": "dryRun", "in": "query", "schema": {"type": "boolean"}}],
                "requestBody": {
                    "content": {"application/json": {"schema": {"$ref": "#/components/schemas/WidgetInput"}}}
                },
                "responses": {"201": {"description": "Created"}, "400": {"description": "Invalid input"}},
            }
        }
    },
}


def test_openapi_chunks_keep_endpoint_contract_and_auth() -> None:
    chunks = chunk_openapi(OPENAPI)

    assert len(chunks) == 1
    label, content = chunks[0]
    assert label == "POST /widgets"
    assert '"BearerAuth"' in content
    assert '"requestBody"' in content
    assert '"201"' in content
    assert '"dryRun"' in content
    assert '"WidgetInput"' not in content
    assert '"properties"' in content
    assert '"name"' in content


def test_openapi_json_and_yaml_are_parsed() -> None:
    json_document = json.dumps(OPENAPI).encode()
    name, file_type, chunks, _ = parse_document("api.json", json_document)

    assert (name, file_type) == ("api.json", "openapi")
    assert chunks[0][0] == "POST /widgets"


def test_openapi_yaml_endpoint_chunking() -> None:
    _, file_type, chunks, _ = parse_document("api.yaml", yaml.safe_dump(OPENAPI).encode())

    assert file_type == "openapi"
    assert len(chunks) == 1
    assert chunks[0][0] == "POST /widgets"


def test_markdown_chunks_split_by_h2_and_h3_with_parent_context() -> None:
    chunks = chunk_markdown(
        "# Guide\n\nIntro text\n\n## Authentication\nUse a bearer token.\n"
        "### API keys\nSend the key in X-API-Key.\n\n## Limits\n100 requests per minute."
    )

    assert [label for label, _ in chunks] == [
        "Introduction",
        "Authentication",
        "Authentication > API keys",
        "Limits",
    ]
    assert "Use a bearer token." in chunks[1][1]
    assert "Authentication > API keys" in chunks[2][1]


def test_invalid_openapi_shape_is_rejected() -> None:
    with pytest.raises(IngestionError, match="Invalid OpenAPI/Swagger"):
        chunk_openapi({"info": {"title": "Missing version"}, "paths": {}})
