# 🤖 RAG Chat - Streamlit Frontend

Production-grade **Streamlit** frontend for a [FastAPI + Ollama + pgvector] Retrieval-Augmented Generation system.

---

## Prerequisites

- **Python 3.10+**
- **Running backend** - the FastAPI RAG API: `https://github.com/samshad/fastapi-ollama-rag`
- *(Optional)* **Docker** for containerised deployment

## Quick Start

```bash
# 1 - Clone & configure
git clone <repo-url> && cd Rag-App-Frontend
cp .env.example .env          # edit API_BASE_URL

# 2 - Install
pip install -r requirements.txt

# 3 - Run
streamlit run app.py
```

Open **http://localhost:8501**.

## Docker

```bash
# Build & run (backend on host machine)
docker compose up --build

# Custom backend URL
API_BASE_URL=http://my-api:8000 docker compose up --build
```

The container runs as a non-root user, includes health checks, resource limits, and log rotation out of the box.

---

## Features

| Area | Details |
|---|---|
| **Authentication** | OAuth2 login · multi-step OTP registration · password reset with OTP |
| **Documents** | PDF upload with progress · file list with timestamps · delete with confirmation |
| **Chat** | Real-time token streaming via `st.write_stream` · adjustable context chunks (1-20) · LLM error detection |
| **UI/UX** | Dark theme · sidebar nav · session expiry handling · empty-state guidance · no raw stack traces |

## Architecture

```
app.py                          ← entry point, st.set_page_config, routing
config.py                       ← env-based settings (API_BASE_URL, timeouts, limits)

api/
  auth.py                       ← request_otp, register, login, request_reset_otp, reset_password
  documents.py                  ← upload_pdf, list_files, delete_file
  chat.py                       ← stream_completions, vector_search, check_health

components/
  sidebar.py                    ← navigation, user info, cached health indicator, logout
  auth_forms.py                 ← login page, register (2-step), password reset (2-step)
  document_manager.py           ← upload section + file list with delete confirmation
  chat_interface.py             ← chat messages + streaming with LLM error marker detection

utils/
  session.py                    ← session state init, auth helpers, clear/reset functions
  validators.py                 ← email, password, OTP, PDF validators + parse_error_detail
```

## Backend API Contract

All endpoints are prefixed with `/api/v1`. Auth endpoints are public; document and chat endpoints require `Authorization: Bearer <token>`.

| Method | Endpoint | Auth | Notes |
|---|---|---|---|
| `POST` | `/auth/request-otp` | ❌ | Always 200 (anti-enumeration) |
| `POST` | `/auth/register` | ❌ | 201 on success · 400 bad OTP / already registered |
| `POST` | `/auth/login` | ❌ | `x-www-form-urlencoded` · returns `{access_token, token_type}` |
| `POST` | `/auth/request-reset-otp` | ❌ | Always 200 (anti-enumeration) |
| `POST` | `/auth/reset-password` | ❌ | 200 on success · 400 bad OTP |
| `POST` | `/documents/ingest` | ✅ | `multipart/form-data` · returns `IngestResponse` |
| `GET` | `/documents/` | ✅ | Returns `{files: [{id, filename, file_hash, created_at}]}` |
| `DELETE` | `/documents/{file_id}` | ✅ | Deletes file + vector chunks (atomic) |
| `POST` | `/chat/completions` | ✅ | Streams `text/plain` tokens |
| `POST` | `/chat/search` | ✅ | Returns `[{text, metadata, similarity_score}]` |
| `GET` | `/health` | ❌ | `{status, project_name, database_version}` |

## Error Handling

| Scenario | Behaviour |
|---|---|
| **401 on any request** | Session cleared → redirect to login with "Session expired" banner |
| **422 validation error** | `detail` array parsed into `field: message` strings |
| **400 business error** | `detail` string shown directly |
| **500 server error** | Friendly "Processing failed" message |
| **Network unreachable** | "Cannot reach the backend server" message |
| **LLM dies mid-stream** | Error marker detected, partial response preserved, error shown |
| **Upload timeout** | 120 s limit with "file may be too large" message |

## Configuration

| Env Variable | Default | Description |
|---|---|---|
| `API_BASE_URL` | `http://localhost:8000` | Backend API base URL |
| `STREAMLIT_PORT` | `8510` | Host port (Docker only) |

Internal constants in `config.py`:

| Constant | Value | Purpose |
|---|---|---|
| `API_TIMEOUT_DEFAULT` | 10 s | Auth, list, delete, search calls |
| `API_TIMEOUT_UPLOAD` | 120 s | PDF ingestion (embedding is slow) |
| `API_TIMEOUT_STREAM` | `None` | Chat streaming — no timeout |
| `DEFAULT_CONTEXT_LIMIT` | 5 | Default chunks per query |
| `MIN_CONTEXT_LIMIT` | 1 | Slider minimum |
| `MAX_CONTEXT_LIMIT` | 20 | Slider maximum |

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend framework | Streamlit ≥ 1.35 |
| HTTP client | httpx (sync + streaming) |
| Configuration | python-dotenv |
| Container | Docker multi-stage, non-root, healthcheck |

## License

This project is licensed under the [MIT License](LICENSE).
