# Frontend Integration Specification

**System:** FastAPI-Ollama-RAG Backend API
**Version:** 0.1.0
**Last Updated:** 2026-02-28
**Base URL:** `{BACKEND_HOST}/api/v1`
**Health Endpoint:** `GET {BACKEND_HOST}/health`

---

## Table of Contents

1. [Overview](#1-overview)
2. [Authentication Architecture](#2-authentication-architecture)
3. [API Endpoints — Full Reference](#3-api-endpoints--full-reference)
   - 3.1 [Request OTP](#31-post-authrequest-otp)
   - 3.2 [Register](#32-post-authregister)
   - 3.3 [Login](#33-post-authlogin)
   - 3.4 [Request Password Reset OTP](#34-post-authrequest-reset-otp)
   - 3.5 [Reset Password](#35-post-authreset-password)
   - 3.6 [Ingest Document](#36-post-documentsingest)
   - 3.7 [List Documents](#37-get-documents)
   - 3.8 [Delete Document](#38-delete-documentsfile_id)
   - 3.9 [Vector Search](#39-post-chatsearch)
   - 3.10 [Chat Completions (Streaming)](#310-post-chatcompletions)
   - 3.11 [Health Check](#311-get-health)
4. [Pydantic Models & Validation Rules](#4-pydantic-models--validation-rules)
5. [Error Handling Contract](#5-error-handling-contract)
6. [Authentication Flow — Step by Step](#6-authentication-flow--step-by-step)
7. [Token Management](#7-token-management)
8. [File Upload Specifications](#8-file-upload-specifications)
9. [Streaming Response Handling](#9-streaming-response-handling)
10. [UI/UX Recommendations](#10-uiux-recommendations)
11. [Edge Cases & Defensive Programming](#11-edge-cases--defensive-programming)
12. [Database Schema Reference](#12-database-schema-reference)

---

## 1. Overview

This backend is a **multi-tenant Retrieval-Augmented Generation (RAG)** system. Each user has fully isolated data — their uploaded documents, vector embeddings, and chat context are never shared with other users.

**Core Capabilities:**
- Email-based OTP registration & password reset
- JWT Bearer token authentication (OAuth2 Password flow)
- PDF document upload → text extraction → semantic chunking → vector embedding → storage
- Semantic vector search across user's own documents
- Streaming LLM chat completions grounded in user's documents (RAG)

**Tech Stack (for context):**
- FastAPI + asyncpg + Neon Postgres (pgvector)
- Ollama (local LLM for embeddings + generation)
- bcrypt password hashing, PyJWT tokens

---

## 2. Authentication Architecture

| Property | Value |
|---|---|
| **Scheme** | OAuth2 Password Bearer |
| **Token Type** | JWT (HS256) |
| **Token Expiry** | 7 days (10,080 minutes) |
| **Token Location** | `Authorization: Bearer <token>` header |
| **Login Content-Type** | `application/x-www-form-urlencoded` (OAuth2 spec) |
| **All other endpoints** | `application/json` |

### Protected vs Public Endpoints

| Endpoint | Auth Required |
|---|---|
| `POST /auth/request-otp` | ❌ No |
| `POST /auth/register` | ❌ No |
| `POST /auth/login` | ❌ No |
| `POST /auth/request-reset-otp` | ❌ No |
| `POST /auth/reset-password` | ❌ No |
| `GET /health` | ❌ No (but requires DB connection) |
| `POST /documents/ingest` | ✅ Yes |
| `GET /documents/` | ✅ Yes |
| `DELETE /documents/{file_id}` | ✅ Yes |
| `POST /chat/search` | ✅ Yes |
| `POST /chat/completions` | ✅ Yes |

---

## 3. API Endpoints — Full Reference

### 3.1 `POST /auth/request-otp`

**Purpose:** Initiates registration by sending a 6-digit OTP to the user's email.

**Content-Type:** `application/json`

**Request Body:**
```json
{
  "email": "user@example.com"
}
```

**Validation Rules:**
| Field | Type | Required | Constraints |
|---|---|---|---|
| `email` | string | ✅ | Must be a valid email format (RFC 5322) |

**Success Response:** `200 OK`
```json
{
  "message": "If the email is valid and unregistered, an OTP has been sent."
}
```

**Key Behaviors:**
- ⚠️ **Always returns 200** regardless of whether the email exists or not (anti-enumeration).
- If the email is already registered, no OTP is sent but response is still 200.
- OTP is **6 digits**, valid for **10 minutes**.
- If SMTP is not configured, OTP is logged server-side (dev mode).

**Possible Errors:**
| Code | Condition |
|---|---|
| `422` | Invalid email format / missing field |

---

### 3.2 `POST /auth/register`

**Purpose:** Completes registration by verifying OTP and creating the user account.

**Content-Type:** `application/json`

**Request Body:**
```json
{
  "email": "user@example.com",
  "otp": "482913",
  "password": "secureP@ss123"
}
```

**Validation Rules:**
| Field | Type | Required | Min Length | Max Length | Notes |
|---|---|---|---|---|---|
| `email` | string (email) | ✅ | — | — | Valid RFC 5322 email |
| `otp` | string | ✅ | 6 | 6 | Exactly 6 characters (digits) |
| `password` | string | ✅ | 8 | 256 | — |

**Success Response:** `201 Created`
```json
{
  "message": "User registered successfully. You may now log in."
}
```

**Possible Errors:**
| Code | Detail | Condition |
|---|---|---|
| `400` | `"Invalid or expired verification code."` | Wrong OTP, expired OTP (>10 min), or no OTP exists |
| `400` | `"User already registered."` | Email already has an account |
| `422` | Pydantic validation error | Missing fields, OTP not exactly 6 chars, password < 8 or > 256 chars |

**Frontend Notes:**
- OTP field should be masked or formatted as 6-digit input.
- Show clear error if OTP is expired — prompt user to request a new one.
- After successful registration, redirect to login page.

---

### 3.3 `POST /auth/login`

**Purpose:** Authenticates user and returns a JWT token.

**⚠️ Content-Type:** `application/x-www-form-urlencoded` (NOT JSON — this is OAuth2 spec)

**Request Body (form-encoded):**
```
username=user@example.com&password=secureP@ss123
```

| Field | Type | Required | Notes |
|---|---|---|---|
| `username` | string | ✅ | This is the user's **email** (OAuth2 calls it "username") |
| `password` | string | ✅ | Plain text password |
| `grant_type` | string | ❌ | If provided, must be `"password"` |
| `scope` | string | ❌ | Defaults to `""` |
| `client_id` | string | ❌ | Not used |
| `client_secret` | string | ❌ | Not used |

**Success Response:** `200 OK`
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

**Possible Errors:**
| Code | Detail | Condition |
|---|---|---|
| `401` | `"Incorrect email or password"` | Invalid credentials (includes `WWW-Authenticate: Bearer` header) |
| `422` | Validation error | Missing username or password |

**Frontend Implementation Notes:**
- **Critical:** Must send as `application/x-www-form-urlencoded`, not JSON.
- Use `FormData` or URL-encoded body.
- Store the returned `access_token` securely (httpOnly cookie preferred, or secure localStorage).
- The `token_type` will always be `"bearer"`.

**Example (JavaScript fetch):**
```javascript
const response = await fetch(`${BASE_URL}/auth/login`, {
  method: 'POST',
  headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
  body: new URLSearchParams({
    username: email,  // NOTE: field name is "username", value is email
    password: password
  })
});
```

**Example (Python requests/httpx):**
```python
response = await client.post(
    f"{BASE_URL}/auth/login",
    data={"username": email, "password": password}  # form data, not json
)
```

---

### 3.4 `POST /auth/request-reset-otp`

**Purpose:** Sends a password reset OTP to a registered user's email.

**Content-Type:** `application/json`

**Request Body:**
```json
{
  "email": "user@example.com"
}
```

**Validation Rules:**
| Field | Type | Required | Constraints |
|---|---|---|---|
| `email` | string | ✅ | Valid email format |

**Success Response:** `200 OK`
```json
{
  "message": "If the email is registered, a password reset OTP has been sent."
}
```

**Key Behaviors:**
- ⚠️ **Always returns 200** regardless of whether the email exists (anti-enumeration).
- If the email is NOT registered, no OTP is sent.
- OTP is **6 digits**, valid for **10 minutes**.

**Possible Errors:**
| Code | Condition |
|---|---|
| `422` | Invalid email format |

---

### 3.5 `POST /auth/reset-password`

**Purpose:** Verifies OTP and sets a new password.

**Content-Type:** `application/json`

**Request Body:**
```json
{
  "email": "user@example.com",
  "otp": "738291",
  "new_password": "newSecureP@ss456"
}
```

**Validation Rules:**
| Field | Type | Required | Min Length | Max Length |
|---|---|---|---|---|
| `email` | string (email) | ✅ | — | — |
| `otp` | string | ✅ | 6 | 6 |
| `new_password` | string | ✅ | 8 | 256 |

**Success Response:** `200 OK`
```json
{
  "message": "Password has been reset successfully. You may now log in."
}
```

**Possible Errors:**
| Code | Detail | Condition |
|---|---|---|
| `400` | `"Invalid or expired verification code."` | Wrong/expired OTP |
| `422` | Validation error | Field constraints violated |

**Frontend Notes:**
- After success, redirect to login page.
- OTP expires after 10 minutes — show a "Resend OTP" button with a cooldown timer.

---

### 3.6 `POST /documents/ingest`

**Purpose:** Uploads a PDF, extracts text, chunks it, generates embeddings, and stores in vector DB.

**🔒 Requires Authentication**

**Content-Type:** `multipart/form-data`

**Request:**
| Field | Type | Required | Constraints |
|---|---|---|---|
| `file` | binary (file upload) | ✅ | Must be `application/pdf` content type |

**Success Response:** `200 OK`
```json
{
  "status": "success",
  "filename": "research-paper.pdf",
  "chunks_processed": 42,
  "detail": null
}
```

**Duplicate File Response:** `200 OK`
```json
{
  "status": "skipped",
  "filename": "research-paper.pdf",
  "chunks_processed": 0,
  "detail": "File already exists in your account."
}
```

**Response Schema (`IngestResponse`):**
| Field | Type | Nullable | Description |
|---|---|---|---|
| `status` | string | No | `"success"` or `"skipped"` |
| `filename` | string | No | Original filename |
| `chunks_processed` | integer | No | Number of chunks created (0 if skipped) |
| `detail` | string | Yes | Human-readable detail message |

**Possible Errors:**
| Code | Detail | Condition |
|---|---|---|
| `400` | `"Only application/pdf is supported."` | Non-PDF file uploaded |
| `401` | `"Could not validate credentials"` | Missing/invalid/expired token |
| `422` | `"Document yielded no extractable text."` | PDF has no parseable text (scanned image, etc.) |
| `500` | `"Internal server error during document ingestion."` | Embedding service down, DB error, etc. |

**Frontend Implementation Notes:**
- Use `FormData` with the file appended.
- Show a progress indicator — ingestion can take **10-60+ seconds** depending on document size.
- File deduplication is per-user (same file can exist in different user accounts).
- Deduplication is based on SHA-256 hash of file content, not filename.

**Example (JavaScript):**
```javascript
const formData = new FormData();
formData.append('file', fileInput.files[0]);

const response = await fetch(`${BASE_URL}/documents/ingest`, {
  method: 'POST',
  headers: { 'Authorization': `Bearer ${token}` },
  // Do NOT set Content-Type header — browser sets it with boundary
  body: formData
});
```

**Example (Python/Streamlit):**
```python
import httpx

files = {"file": (filename, file_bytes, "application/pdf")}
response = await client.post(
    f"{BASE_URL}/documents/ingest",
    files=files,
    headers={"Authorization": f"Bearer {token}"}
)
```

---

### 3.7 `GET /documents/`

**Purpose:** Returns all PDF files uploaded by the authenticated user.

**🔒 Requires Authentication**

**Request:** No body required.

**Success Response:** `200 OK`
```json
{
  "files": [
    {
      "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
      "filename": "research-paper.pdf",
      "file_hash": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
      "created_at": "2026-02-28T10:30:00+00:00"
    },
    {
      "id": "f9e8d7c6-b5a4-3210-fedc-ba0987654321",
      "filename": "quarterly-report.pdf",
      "file_hash": "abc123def456...",
      "created_at": "2026-02-27T15:45:00+00:00"
    }
  ]
}
```

**File Object Schema:**
| Field | Type | Description |
|---|---|---|
| `id` | string (UUID) | Unique file identifier — use this for delete operations |
| `filename` | string | Original upload filename |
| `file_hash` | string | SHA-256 hash of file content |
| `created_at` | string (ISO 8601) | Upload timestamp |

**Possible Errors:**
| Code | Condition |
|---|---|
| `401` | Missing/invalid/expired token |

**Frontend Notes:**
- Files are returned sorted by `created_at` descending (newest first).
- The `id` field is what you pass to the delete endpoint.
- Empty list `"files": []` when user has no uploads.

---

### 3.8 `DELETE /documents/{file_id}`

**Purpose:** Deletes a file and ALL its associated vector chunks from the database.

**🔒 Requires Authentication**

**Path Parameters:**
| Parameter | Type | Required | Description |
|---|---|---|---|
| `file_id` | string (UUID) | ✅ | The file `id` from the list endpoint |

**Success Response:** `200 OK`
```json
{
  "message": "File and associated vector chunks deleted successfully."
}
```

**Possible Errors:**
| Code | Condition |
|---|---|
| `401` | Missing/invalid/expired token |
| `422` | Invalid file_id format |

**Frontend Notes:**
- ⚠️ This is a **destructive, irreversible** operation. Show a confirmation dialog.
- The backend uses a transaction — either everything is deleted or nothing (atomic).
- If `file_id` doesn't belong to the user, the operation silently succeeds (no rows affected) — this is by design to prevent information leakage.
- After deletion, refresh the file list.

---

### 3.9 `POST /chat/search`

**Purpose:** Raw semantic vector search — returns matching document chunks with similarity scores.

**🔒 Requires Authentication**

**Content-Type:** `application/json`

**Request Body:**
```json
{
  "query": "What are the key findings about neural networks?",
  "limit": 5
}
```

**Validation Rules:**
| Field | Type | Required | Default | Notes |
|---|---|---|---|---|
| `query` | string | ✅ | — | The search query text |
| `limit` | integer | ❌ | `5` | Number of results to return |

**Success Response:** `200 OK`
```json
[
  {
    "text": "The study found that transformer architectures outperform...",
    "metadata": {
      "file_hash": "abc123...",
      "filename": "research-paper.pdf",
      "page_count": 15,
      "source": "research-paper.pdf"
    },
    "similarity_score": 0.9234
  },
  {
    "text": "Neural network performance scales logarithmically with...",
    "metadata": {
      "file_hash": "abc123...",
      "filename": "research-paper.pdf"
    },
    "similarity_score": 0.8567
  }
]
```

**SearchResult Schema:**
| Field | Type | Description |
|---|---|---|
| `text` | string | The matched chunk text |
| `metadata` | object | Document metadata (file_hash, filename, page_count, etc.) |
| `similarity_score` | float | Cosine similarity: `1.0` = exact match, `0.0` = no similarity |

**Possible Errors:**
| Code | Condition |
|---|---|
| `401` | Missing/invalid/expired token |
| `422` | Missing query field |
| `500` | Embedding service (Ollama) unavailable |

**Frontend Notes:**
- Results are multi-tenant isolated — users only see their own documents.
- Results are ordered by similarity (highest first).
- Empty array `[]` returned if no documents exist or no matches found.
- Useful for a "debug" or "source viewer" panel showing raw retrieval results.

---

### 3.10 `POST /chat/completions`

**Purpose:** End-to-end RAG chat — retrieves relevant chunks and streams an LLM-generated response.

**🔒 Requires Authentication**

**Content-Type:** `application/json`

**Request Body:**
```json
{
  "query": "Summarize the main conclusions from the uploaded paper",
  "limit": 5
}
```

**Validation Rules:**
| Field | Type | Required | Default |
|---|---|---|---|
| `query` | string | ✅ | — |
| `limit` | integer | ❌ | `5` |

**⚠️ Response: `200 OK` — Streaming `text/plain`**

This endpoint returns a **streaming response**. The response body is NOT JSON — it's a continuous stream of plain text tokens.

**Response Headers:**
```
Content-Type: text/plain
Transfer-Encoding: chunked
```

**Stream Content:**
The response streams token-by-token as the LLM generates them. Each chunk is a small piece of text (often a word or sub-word).

**Error During Stream:**
If the LLM connection fails mid-stream, the following text is appended:
```
\n\n[Error: Connection to LLM generation service failed!!!]
```

**Possible Errors (before streaming starts):**
| Code | Condition |
|---|---|
| `401` | Missing/invalid/expired token |
| `422` | Missing query field |
| `500` | Embedding service unavailable |

**Frontend Implementation — Streaming:**

```javascript
// JavaScript — ReadableStream
const response = await fetch(`${BASE_URL}/chat/completions`, {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${token}`
  },
  body: JSON.stringify({ query: userMessage, limit: 5 })
});

const reader = response.body.getReader();
const decoder = new TextDecoder();
let fullText = '';

while (true) {
  const { done, value } = await reader.read();
  if (done) break;
  const chunk = decoder.decode(value, { stream: true });
  fullText += chunk;
  updateUI(fullText);  // Update UI progressively
}
```

```python
# Python (httpx) — Streaming
async with httpx.AsyncClient(timeout=None) as client:
    async with client.stream(
        "POST",
        f"{BASE_URL}/chat/completions",
        json={"query": user_message, "limit": 5},
        headers={"Authorization": f"Bearer {token}"}
    ) as response:
        async for chunk in response.aiter_text():
            display(chunk)  # Append to UI progressively
```

```python
# Python (requests) — Streaming
import requests

response = requests.post(
    f"{BASE_URL}/chat/completions",
    json={"query": user_message, "limit": 5},
    headers={"Authorization": f"Bearer {token}"},
    stream=True
)
for chunk in response.iter_content(decode_unicode=True):
    if chunk:
        display(chunk)
```

**Frontend Notes:**
- **Must handle streaming** — do not `await response.json()`.
- Set a generous timeout or no timeout — LLM generation can take 30+ seconds.
- Show a typing indicator / skeleton while waiting for the first token.
- Render tokens progressively (character-by-character or chunk-by-chunk).
- Consider Markdown rendering for the response (LLM may output formatted text).
- The LLM is instructed to only answer from provided context — if no relevant documents exist, it will state it doesn't know.

---

### 3.11 `GET /health`

**Purpose:** System health check — verifies the API and database connection are operational.

**Auth Required:** ❌ No

**Success Response:** `200 OK`
```json
{
  "status": "healthy",
  "project_name": "FastAPI-Ollama-RAG",
  "database_version": "PostgreSQL 16.1 on x86_64-pc-linux-gnu..."
}
```

**Frontend Notes:**
- Use this to check backend availability on app startup.
- If this fails, show a "Service Unavailable" message.

---

## 4. Pydantic Models & Validation Rules

### 4.1 `OTPRequest`
```
{
  email: string (EmailStr) — REQUIRED
}
```
- `email`: Must be valid RFC 5322 email format.

### 4.2 `RegisterRequest`
```
{
  email:    string (EmailStr) — REQUIRED
  otp:      string            — REQUIRED, exactly 6 characters
  password: string            — REQUIRED, 8–256 characters
}
```

### 4.3 `PasswordResetRequest`
```
{
  email:        string (EmailStr) — REQUIRED
  otp:          string            — REQUIRED, exactly 6 characters
  new_password: string            — REQUIRED, 8–256 characters
}
```

### 4.4 `ChatRequest`
```
{
  query: string  — REQUIRED
  limit: integer — OPTIONAL, default 5
}
```

### 4.5 `TokenResponse`
```
{
  access_token: string — JWT token
  token_type:   string — always "bearer"
}
```

### 4.6 `IngestResponse`
```
{
  status:           string  — "success" | "skipped"
  filename:         string
  chunks_processed: integer
  detail:           string | null
}
```

### 4.7 `SearchResult`
```
{
  text:             string
  metadata:         object (dict)
  similarity_score: float  — range [0.0, 1.0]
}
```

### 4.8 Login Form (OAuth2PasswordRequestForm)
```
{
  username: string — REQUIRED (this is the user's email)
  password: string — REQUIRED
}
```
⚠️ Sent as `application/x-www-form-urlencoded`, NOT JSON.

---

## 5. Error Handling Contract

### 5.1 Standard Validation Error (422)

When Pydantic validation fails, the backend returns:
```json
{
  "detail": [
    {
      "loc": ["body", "email"],
      "msg": "Value error, value is not a valid email address...",
      "type": "value_error",
      "input": "not-an-email",
      "ctx": {}
    }
  ]
}
```

**`detail` is an array** of validation errors. Each item contains:
| Field | Type | Description |
|---|---|---|
| `loc` | array[string\|int] | Path to the invalid field (e.g., `["body", "password"]`) |
| `msg` | string | Human-readable error message |
| `type` | string | Error type identifier |
| `input` | any | The invalid input value |
| `ctx` | object | Additional context |

**Frontend Parsing:** Loop through `detail` array and map each `loc` to the corresponding form field for inline error display.

### 5.2 Business Logic Errors (400)

Single string detail:
```json
{
  "detail": "Invalid or expired verification code."
}
```

### 5.3 Authentication Errors (401)

```json
{
  "detail": "Could not validate credentials"
}
```
or
```json
{
  "detail": "Token has expired. Please log in again."
}
```
or
```json
{
  "detail": "Incorrect email or password"
}
```

**Important:** 401 responses include the header `WWW-Authenticate: Bearer`.

### 5.4 Server Errors (500)

```json
{
  "detail": "Internal server error during document ingestion."
}
```

### 5.5 Error Response Type Detection

```
if response.status == 422:
    errors = response.json()["detail"]  # LIST of validation errors
elif response.status in (400, 401, 500):
    error = response.json()["detail"]   # STRING error message
```

---

## 6. Authentication Flow — Step by Step

### 6.1 Registration Flow

```
┌─────────────┐     ┌──────────────┐     ┌──────────────┐     ┌─────────────┐
│  Email Form  │────>│  Request OTP │────>│  OTP + Pass  │────>│   Success   │
│  (enter email)│    │  POST /auth/ │     │   Form       │     │  Redirect   │
│              │     │  request-otp │     │  POST /auth/ │     │  to Login   │
│              │     │              │     │  register    │     │             │
└─────────────┘     └──────────────┘     └──────────────┘     └─────────────┘
                           │                     │
                           ▼                     ▼
                    Always 200 OK         400 = Bad OTP
                    (check email)         422 = Bad input
                                          400 = Already exists
```

**Step-by-step:**
1. User enters email → call `POST /auth/request-otp`
2. Show "Check your email for a 6-digit code" message
3. User enters OTP + password → call `POST /auth/register`
4. On `201` → show success, redirect to login
5. On `400` with "Invalid or expired" → show "OTP expired, request a new one"
6. On `400` with "User already registered" → show "Account already exists, go to login"

### 6.2 Login Flow

```
┌─────────────┐     ┌──────────────┐     ┌──────────────┐
│  Login Form  │────>│  POST /auth/ │────>│  Store Token │
│  email + pwd │     │  login       │     │  Redirect to │
│              │     │  (form-data) │     │  Dashboard   │
└─────────────┘     └──────────────┘     └──────────────┘
                           │
                           ▼
                    401 = Bad creds
```

### 6.3 Password Reset Flow

```
┌─────────────┐     ┌──────────────────┐     ┌──────────────────┐     ┌─────────────┐
│  Email Form  │────>│  Request Reset   │────>│  OTP + New Pass  │────>│   Success   │
│              │     │  POST /auth/     │     │  POST /auth/     │     │  → Login    │
│              │     │  request-reset-  │     │  reset-password  │     │             │
│              │     │  otp             │     │                  │     │             │
└─────────────┘     └──────────────────┘     └──────────────────┘     └─────────────┘
```

---

## 7. Token Management

### 7.1 Storage

Store the JWT `access_token` returned from login. Options (choose one):

| Method | Security | Notes |
|---|---|---|
| `sessionStorage` | Medium | Cleared on tab close; not shared across tabs |
| `localStorage` | Low | Persists indefinitely; XSS vulnerable |
| Streamlit `st.session_state` | Medium | Ideal for Streamlit apps |
| httpOnly cookie | High | Requires backend proxy; best for SPAs |

### 7.2 Attaching to Requests

All protected endpoints require:
```
Authorization: Bearer eyJhbGciOiJIUzI1NiIs...
```

### 7.3 Token Expiry Handling

The JWT expires after **7 days**. When expired:
- Backend returns `401` with `"Token has expired. Please log in again."`
- Frontend must:
  1. Clear stored token
  2. Redirect to login page
  3. Optionally show "Session expired" message

### 7.4 Token Validation Failures

| 401 Detail | Meaning | Frontend Action |
|---|---|---|
| `"Token has expired. Please log in again."` | JWT expired | Clear token → login |
| `"Could not validate credentials"` | Malformed JWT, invalid signature, or user deleted | Clear token → login |

### 7.5 Global Auth Interceptor (Recommended)

Implement a response interceptor that catches all 401 responses and automatically redirects to login. Example:

```python
# Streamlit helper
def api_request(method, url, **kwargs):
    headers = kwargs.pop("headers", {})
    token = st.session_state.get("token")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    response = requests.request(method, url, headers=headers, **kwargs)

    if response.status_code == 401:
        st.session_state.pop("token", None)
        st.error("Session expired. Please log in again.")
        st.rerun()

    return response
```

---

## 8. File Upload Specifications

### 8.1 Constraints

| Property | Value |
|---|---|
| **Allowed MIME type** | `application/pdf` only |
| **Dedup method** | SHA-256 of file bytes (per-user) |
| **Max file size** | No backend limit enforced (consider frontend limit) |

### 8.2 Upload Implementation

```python
# Streamlit example
uploaded_file = st.file_uploader("Upload PDF", type=["pdf"])
if uploaded_file:
    files = {"file": (uploaded_file.name, uploaded_file.getvalue(), "application/pdf")}
    response = requests.post(
        f"{BASE_URL}/documents/ingest",
        files=files,
        headers={"Authorization": f"Bearer {token}"}
    )
```

### 8.3 Processing Time Expectations

| Document Size | Approx. Time |
|---|---|
| 1-5 pages | 5-15 seconds |
| 10-20 pages | 15-45 seconds |
| 50+ pages | 1-3 minutes |

The bottleneck is embedding generation (one Ollama call per chunk). Show appropriate loading states.

### 8.4 Post-Upload Actions

- On `"status": "success"` → refresh file list, show chunk count
- On `"status": "skipped"` → inform user file already exists
- On `400` → show "Only PDF files are supported"
- On `422` → show "Could not extract text from this PDF"
- On `500` → show "Processing failed, please try again"

---

## 9. Streaming Response Handling

### 9.1 Architecture

The `/chat/completions` endpoint uses HTTP chunked transfer encoding. The LLM (Ollama) generates tokens one at a time, and each token is immediately flushed to the client.

### 9.2 Streamlit Implementation

```python
import requests
import streamlit as st

def stream_chat(query: str, token: str, limit: int = 5):
    """Streams RAG response and displays progressively in Streamlit."""
    response = requests.post(
        f"{BASE_URL}/chat/completions",
        json={"query": query, "limit": limit},
        headers={"Authorization": f"Bearer {token}"},
        stream=True,
        timeout=None  # LLM can take a while
    )

    if response.status_code != 200:
        st.error(f"Error: {response.json().get('detail', 'Unknown error')}")
        return

    placeholder = st.empty()
    full_response = ""

    for chunk in response.iter_content(decode_unicode=True):
        if chunk:
            full_response += chunk
            placeholder.markdown(full_response + "▌")  # Typing cursor

    placeholder.markdown(full_response)  # Final render without cursor
    return full_response
```

### 9.3 Error Detection in Stream

Check if the streamed text ends with the error marker:
```python
if full_response.endswith("[Error: Connection to LLM generation service failed!!!]"):
    st.error("The AI service encountered an error. Please try again.")
```

---

## 10. UI/UX Recommendations

### 10.1 Pages / Views

| Page | Route | Description |
|---|---|---|
| **Login** | `/login` | Email + password form |
| **Register** | `/register` | Step 1: Email → Step 2: OTP + Password |
| **Forgot Password** | `/reset-password` | Step 1: Email → Step 2: OTP + New Password |
| **Dashboard / Chat** | `/` | Main RAG chat interface (protected) |
| **Documents** | `/documents` | Upload, list, delete PDFs (protected) |
| **Search** | `/search` | Raw vector search for debugging/exploration (optional) |

### 10.2 Form Validation (Client-Side)

Implement these **before** hitting the API to reduce unnecessary calls:

| Field | Rule | Error Message |
|---|---|---|
| Email | Valid email regex | "Please enter a valid email address" |
| OTP | Exactly 6 digits | "OTP must be exactly 6 digits" |
| Password | 8–256 characters | "Password must be between 8 and 256 characters" |
| Password (confirm) | Matches password field | "Passwords do not match" |
| PDF file | `.pdf` extension + `application/pdf` type | "Only PDF files are accepted" |
| Chat query | Non-empty string | "Please enter a question" |

### 10.3 Loading States

| Action | Expected Duration | UI Treatment |
|---|---|---|
| Request OTP | 1-5s | Spinner + disable button |
| Register | 1-3s | Spinner + disable button |
| Login | 1-2s | Spinner + disable button |
| Upload PDF | 5s–3min | Progress bar + "Processing..." message |
| Chat query | 2-30s+ | Typing indicator → streaming text |
| Vector search | 2-10s | Skeleton/spinner |
| Delete file | 1-2s | Confirm dialog → spinner → refresh list |

### 10.4 Chat Interface Design

- **Message history:** Maintain in frontend state (backend is stateless, no conversation history is stored).
- **Context display:** Optionally show source chunks (use `/chat/search` alongside `/chat/completions`).
- **Empty state:** "Upload a PDF document to start chatting with your knowledge base."
- **No results state:** LLM will respond with "I don't have enough context to answer" — handle gracefully.

---

## 11. Edge Cases & Defensive Programming

### 11.1 Authentication Edge Cases

| Scenario | Expected Behavior | Frontend Handling |
|---|---|---|
| OTP requested for already-registered email | 200 OK, no OTP sent | Show generic "check your email" |
| OTP expired (>10 min) | 400 on register/reset | "Code expired. Request a new one." |
| Multiple OTP requests | Latest OTP is valid | No special handling needed |
| Register with already-used OTP | 400 "Invalid or expired" | Prompt to request new OTP |
| Register email that already exists | 400 "User already registered" | Show link to login page |
| Login with unregistered email | 401 | Show generic "Invalid credentials" |
| Login with wrong password | 401 | Show generic "Invalid credentials" |
| Token expired mid-session | 401 on next API call | Auto-redirect to login |
| User deleted from DB but token still valid | 401 | Clear token, redirect to login |
| Reset password for non-existent email | 200 OK, no OTP sent | Show generic "check your email" |

### 11.2 Document Edge Cases

| Scenario | Expected Behavior | Frontend Handling |
|---|---|---|
| Upload non-PDF file | 400 | "Only PDF files are supported" |
| Upload scanned PDF (image only, no text) | 422 "no extractable text" | "Could not extract text. Is this a scanned document?" |
| Upload same file twice | 200, `status: "skipped"` | "This file has already been uploaded" |
| Upload same file as different user | 200, `status: "success"` | Normal success (isolation is per-user) |
| Delete file that doesn't exist | 200 (silent no-op) | Refresh file list |
| Delete another user's file | 200 (silent no-op, user_id mismatch) | Refresh file list |
| Ollama service down during upload | 500 | "Processing failed. Please try again later." |
| Very large PDF (100+ pages) | Long processing time | Show extended progress messaging |
| Empty PDF (0 pages) | 422 "no extractable text" | Show appropriate error |

### 11.3 Chat Edge Cases

| Scenario | Expected Behavior | Frontend Handling |
|---|---|---|
| Chat with no documents uploaded | Empty context → LLM says "I don't know" | Prompt user to upload documents first |
| Very long query | Processed normally | Consider client-side char limit (UX) |
| Ollama down during embedding | 500 | "AI service unavailable. Try again later." |
| Ollama down during generation | Stream includes error marker | Detect error text, show friendly message |
| Empty query string | 422 validation error | Client-side: disable send button if empty |
| `limit` set to 0 | Returns empty context → LLM has no info | Consider enforcing min limit of 1 |
| Network disconnect during stream | Partial response | Show partial text + "Connection lost" message |

### 11.4 General Edge Cases

| Scenario | Frontend Handling |
|---|---|
| Backend completely unreachable | Check `/health` on startup; show "Service unavailable" |
| Slow network | Set appropriate timeouts; show loading indicators |
| Concurrent requests | Disable action buttons during pending requests |
| Browser back/forward during auth | Check token validity on route change |

---

## 12. Database Schema Reference

> For frontend team context only. You do not interact with the DB directly.

### 12.1 `users`
| Column | Type | Notes |
|---|---|---|
| `id` | UUID (PK) | Auto-generated |
| `email` | TEXT (UNIQUE) | User's email |
| `hashed_password` | TEXT | bcrypt hash |
| `is_verified` | BOOLEAN | Always `TRUE` after registration |
| `created_at` | TIMESTAMPTZ | Auto-generated |

### 12.2 `otps`
| Column | Type | Notes |
|---|---|---|
| `id` | UUID (PK) | Auto-generated |
| `email` | TEXT | Linked to user email |
| `code` | VARCHAR(6) | 6-digit OTP |
| `expires_at` | TIMESTAMPTZ | 10 minutes from creation |
| `created_at` | TIMESTAMPTZ | Auto-generated |

### 12.3 `files`
| Column | Type | Notes |
|---|---|---|
| `id` | UUID (PK) | Auto-generated — this is the `file_id` for delete |
| `user_id` | UUID (FK→users) | Owner |
| `filename` | TEXT | Original filename |
| `file_hash` | TEXT | SHA-256 of file content |
| `created_at` | TIMESTAMPTZ | Auto-generated |

Constraint: `UNIQUE(user_id, file_hash)` — same file can't be uploaded twice by same user.

### 12.4 `documents` (vector chunks)
| Column | Type | Notes |
|---|---|---|
| `id` | UUID (PK) | Auto-generated |
| `content` | TEXT | Chunk text |
| `metadata` | JSONB | `{file_hash, filename, page_count, source}` |
| `embedding` | VECTOR(1024) | mxbai-embed-large embedding |
| `user_id` | UUID (FK→users) | Owner — enables multi-tenant isolation |
| `file_id` | UUID (FK→files) | Parent file — enables cascade delete |
| `created_at` | TIMESTAMPTZ | Auto-generated |

---

## Appendix A: Complete OpenAPI Spec

The full machine-readable OpenAPI 3.1.0 spec is available at:
- **Runtime:** `GET {BACKEND_HOST}/openapi.json`
- **File:** `openapi.json` in the repository root

Use this to auto-generate API clients (e.g., `openapi-generator`, `orval`, `swagger-codegen`).

---

## Appendix B: Quick Reference — All Endpoints

| Method | Path | Auth | Content-Type | Status Codes |
|---|---|---|---|---|
| `POST` | `/api/v1/auth/request-otp` | ❌ | `application/json` | 200, 422 |
| `POST` | `/api/v1/auth/register` | ❌ | `application/json` | 201, 400, 422 |
| `POST` | `/api/v1/auth/login` | ❌ | `x-www-form-urlencoded` | 200, 401, 422 |
| `POST` | `/api/v1/auth/request-reset-otp` | ❌ | `application/json` | 200, 422 |
| `POST` | `/api/v1/auth/reset-password` | ❌ | `application/json` | 200, 400, 422 |
| `POST` | `/api/v1/documents/ingest` | ✅ | `multipart/form-data` | 200, 400, 401, 422, 500 |
| `GET` | `/api/v1/documents/` | ✅ | — | 200, 401 |
| `DELETE` | `/api/v1/documents/{file_id}` | ✅ | — | 200, 401, 422 |
| `POST` | `/api/v1/chat/search` | ✅ | `application/json` | 200, 401, 422, 500 |
| `POST` | `/api/v1/chat/completions` | ✅ | `application/json` | 200 (stream), 401, 422, 500 |
| `GET` | `/health` | ❌ | — | 200 |

---

*Document generated for frontend team integration. For questions, refer to the OpenAPI spec or contact the backend team.*

