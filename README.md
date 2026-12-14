# Devdocs AI — API & Engineering Doc Assistant

A full-stack retrieval-augmented generation (RAG) workspace for asking grounded questions about API specifications and engineering documentation. OpenAPI operations are indexed as endpoint-sized contracts; Markdown is indexed by heading sections. Answers include source citations and cosine-similarity scores.

## Architecture

```text
React + TypeScript + Vite + Tailwind
          │ same-origin /api proxy
          ▼
FastAPI ── Google Gemini embeddings + chat generation
   │
   ├── OpenAPI endpoint / Markdown section chunker
   └── SQLAlchemy async → PostgreSQL 16 + pgvector
```

- **Ingestion:** Upload `.yaml`, `.yml`, `.json`, or `.md` files. OpenAPI documents are Pydantic-validated and split per HTTP operation, preserving parameters, security scheme references, request bodies, and responses together. Markdown is split at `##` and `###` headings, with parent headings retained for context.
- **Retrieval:** Query embeddings are compared with stored vectors using pgvector cosine distance. The highest-ranked chunks are filtered by a configurable confidence threshold and provided to the model as untrusted reference material.
- **Grounding:** The system prompt directs the model to answer only from retrieved documentation. Low-confidence or empty retrievals return `Not found in indexed documentation` without calling the chat model.
- **Storage:** PostgreSQL stores document metadata, source labels, chunk text, and vectors. Deleting a document cascades to its chunks.

## Start the application

Requirements: Docker Engine/Desktop with the Docker Compose plugin.

1. Copy `.env.example` to `.env`.
2. Create a Gemini API key in [Google AI Studio](https://aistudio.google.com/apikey) and set `GOOGLE_API_KEY` in `.env`. The default chat model is `gemini-3.5-flash-lite`; embeddings use `gemini-embedding-001` at 1536 dimensions. Check Google AI Studio for current free-tier model availability, quotas, and regional restrictions.
3. Start the stack:

   ```bash
   docker compose up --build
   ```

4. Open [http://localhost:8080](http://localhost:8080). Select **Load sample API docs** in the sidebar, then try a starter prompt.

PostgreSQL data persists in the `postgres_data` named volume. Stop the services with `docker compose down`; this keeps the data. To intentionally remove indexed data, use `docker compose down -v`. If you previously indexed documents using OpenAI embeddings, remove the old volume and re-seed/re-upload documents: vectors from different embedding models cannot be mixed, even if they have the same number of dimensions.

### Local development

The backend expects a PostgreSQL database with the pgvector extension. From the repository root:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

In another terminal:

```bash
cd frontend
npm install
npm run dev
```

The Vite development server proxies `/api` requests to `http://localhost:8000`. The sample files live in `sample_docs/` at the repository root.

## Configuration

| Variable | Default | Description |
| --- | --- | --- |
| `DATABASE_URL` | local PostgreSQL URL | Async SQLAlchemy connection string |
| `GOOGLE_API_KEY` | empty | Gemini API key from Google AI Studio |
| `CHAT_MODEL` | `gemini-3.5-flash-lite` | Gemini chat generation model |
| `EMBEDDING_MODEL` | `gemini-embedding-001` | Gemini embedding model |
| `EMBEDDING_DIMENSIONS` | `1536` | Must match embedding output and pgvector column |
| `TOP_K` | `5` | Maximum retrieved chunks |
| `CONFIDENCE_THRESHOLD` | `0.35` | Minimum cosine similarity in the `[0, 1]` range |
| `MAX_UPLOAD_BYTES` | `10485760` | Maximum upload size (10 MiB) |
| `CORS_ORIGINS` | `http://localhost:5173` | Comma-separated allowed browser origins |
| `POSTGRES_PASSWORD` | compose development default | PostgreSQL password; set a unique value outside local development |

## API

- `POST /api/docs/upload` — multipart upload (`file`)
- `POST /api/docs/seed` — index the bundled API and Markdown examples
- `GET /api/docs` — list indexed documents
- `DELETE /api/docs/{doc_id}` — delete a document and its chunks
- `POST /api/chat/query` — JSON body: `{"question":"How do I authenticate requests?","doc_id":null}`
- `GET /health` — container health check

The chat response contains `answer`, `grounded`, and `citations`. Each citation includes the document name, endpoint path or Markdown heading, a short chunk preview, and a similarity score.

### Sample questions

- How do I authenticate requests?
- Show a sample POST request body and error codes.
- What are the API rate limits and which headers should I read?
- Which response codes can I receive when creating a workspace?
- What fields are required when creating a task?

## Tests

The focused ingestion unit tests do not require a database or API credentials:

```bash
cd backend
pytest -q
```

Frontend production build:

```bash
cd frontend
npm install
npm run build
```

## Production notes

Set strong database credentials, use TLS and a managed PostgreSQL deployment for remote environments, and restrict `CORS_ORIGINS`. The included Compose setup is a deployable local stack, not a substitute for production secret management, network policy, authentication/authorization, database migrations, or operational monitoring. The API intentionally does not expose a user login system; protect it behind an authenticated gateway before making it available to untrusted users.
