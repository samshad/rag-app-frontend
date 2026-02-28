"""Document management API client — upload, list, delete."""

import httpx
import config
from utils.session import clear_auth_session
from utils.validators import parse_error_detail


def upload_pdf(file_bytes: bytes, filename: str, token: str) -> dict:
    """
    Upload a PDF file for ingestion and embedding.

    Returns:
        Normalised dict with IngestResponse data on success:
        ``{"status", "filename", "chunks_processed", "detail"}``.
    """
    headers = {"Authorization": f"Bearer {token}"}

    try:
        response = httpx.post(
            f"{config.API_BASE_URL}/api/v1/documents/ingest",
            files={"file": (filename, file_bytes, "application/pdf")},
            headers=headers,
            timeout=config.API_TIMEOUT_UPLOAD,
        )

        if response.status_code == 401:
            clear_auth_session()
            return {"success": False, "data": None, "error": "Session expired"}

        if response.status_code == 200:
            return {"success": True, "data": response.json(), "error": None}

        return {
            "success": False,
            "data": None,
            "error": parse_error_detail(response, "Upload failed"),
        }

    except httpx.ConnectError:
        return {"success": False, "data": None, "error": "Cannot reach the backend server. Is it running?"}
    except httpx.TimeoutException:
        return {"success": False, "data": None, "error": "Upload timed out. The file may be too large or the server is busy."}
    except Exception as exc:
        return {"success": False, "data": None, "error": f"Unexpected error: {exc}"}


def list_files(token: str) -> dict:
    """
    Get list of uploaded files for the authenticated user.

    The OpenAPI schema for the response is untyped, so we handle both
    common shapes the backend might return:
      - bare list:  ``[{...}, ...]``
      - wrapped:    ``{"files": [{...}, ...]}``
    """
    headers = {"Authorization": f"Bearer {token}"}

    try:
        response = httpx.get(
            f"{config.API_BASE_URL}/api/v1/documents/",
            headers=headers,
            timeout=config.API_TIMEOUT_DEFAULT,
        )

        if response.status_code == 401:
            clear_auth_session()
            return {"success": False, "data": None, "error": "Session expired"}

        response.raise_for_status()
        body = response.json()

        # Normalise: accept both list and {"files": list}
        if isinstance(body, list):
            files = body
        elif isinstance(body, dict):
            files = body.get("files", [])
        else:
            files = []

        return {"success": True, "data": files, "error": None}

    except httpx.ConnectError:
        return {"success": False, "data": None, "error": "Cannot reach the backend server. Is it running?"}
    except Exception as exc:
        return {"success": False, "data": None, "error": f"Unexpected error: {exc}"}


def delete_file(file_id: str, token: str) -> dict:
    """Delete an uploaded file and its associated vector chunks."""
    headers = {"Authorization": f"Bearer {token}"}

    try:
        response = httpx.delete(
            f"{config.API_BASE_URL}/api/v1/documents/{file_id}",
            headers=headers,
            timeout=config.API_TIMEOUT_DEFAULT,
        )

        if response.status_code == 401:
            clear_auth_session()
            return {"success": False, "data": None, "error": "Session expired"}

        if response.status_code == 200:
            return {"success": True, "data": None, "error": None}

        return {
            "success": False,
            "data": None,
            "error": parse_error_detail(response, "Deletion failed"),
        }

    except httpx.ConnectError:
        return {"success": False, "data": None, "error": "Cannot reach the backend server. Is it running?"}
    except Exception as exc:
        return {"success": False, "data": None, "error": f"Unexpected error: {exc}"}
