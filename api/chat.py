"""Chat and streaming API client for the RAG backend."""

import httpx
from typing import Generator
import config
from utils.session import clear_auth_session
from utils.validators import parse_error_detail


def stream_completions(
    query: str,
    token: str,
    limit: int = config.DEFAULT_CONTEXT_LIMIT,
) -> Generator[str, None, None]:
    """
    Stream chat completions from the RAG backend.

    Tokens arrive as raw text chunks (not SSE or JSON lines).
    Uses synchronous httpx streaming — compatible with ``st.write_stream``.

    Args:
        query: User's question.
        token: JWT access token.
        limit: Number of context chunks to retrieve (1-20).

    Yields:
        Individual token strings as they arrive from the LLM.
    """
    headers = {"Authorization": f"Bearer {token}"}

    with httpx.stream(
        "POST",
        f"{config.API_BASE_URL}/api/v1/chat/completions",
        json={"query": query, "limit": limit},
        headers=headers,
        timeout=config.API_TIMEOUT_STREAM,
    ) as response:
        if response.status_code == 401:
            clear_auth_session()
            return
        response.raise_for_status()
        for chunk in response.iter_text():
            if chunk:
                yield chunk


def vector_search(
    query: str,
    token: str,
    limit: int = config.DEFAULT_CONTEXT_LIMIT,
) -> dict:
    """
    Perform vector similarity search on indexed documents.

    Args:
        query: Search query.
        token: JWT access token.
        limit: Number of results to return (1-20).

    Returns:
        Normalised result dict ``{"success": bool, "data": ..., "error": str | None}``.
    """
    headers = {"Authorization": f"Bearer {token}"}

    try:
        response = httpx.post(
            f"{config.API_BASE_URL}/api/v1/chat/search",
            json={"query": query, "limit": limit},
            headers=headers,
            timeout=config.API_TIMEOUT_DEFAULT,
        )

        if response.status_code == 401:
            clear_auth_session()
            return {"success": False, "data": None, "error": "Session expired"}

        response.raise_for_status()
        return {"success": True, "data": response.json(), "error": None}

    except httpx.ConnectError:
        return {
            "success": False,
            "data": None,
            "error": "Cannot reach the backend server. Is it running?",
        }
    except httpx.HTTPStatusError as exc:
        return {
            "success": False,
            "data": None,
            "error": parse_error_detail(exc.response, "Request failed"),
        }
    except Exception as exc:
        return {
            "success": False,
            "data": None,
            "error": f"Unexpected error: {exc}",
        }


def check_health() -> dict:
    """
    Check backend health status.

    Returns:
        Normalised result dict.
    """
    try:
        response = httpx.get(
            f"{config.API_BASE_URL}/health",
            timeout=5.0,
        )
        response.raise_for_status()
        return {"success": True, "data": response.json(), "error": None}
    except Exception:
        return {"success": False, "data": None, "error": "Backend unreachable"}
