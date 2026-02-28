"""API client package for FastAPI RAG backend."""

from api.auth import request_otp, register, login, request_reset_otp, reset_password
from api.documents import upload_pdf, list_files, delete_file
from api.chat import stream_completions, vector_search, check_health

__all__ = [
    "request_otp",
    "register",
    "login",
    "request_reset_otp",
    "reset_password",
    "upload_pdf",
    "list_files",
    "delete_file",
    "stream_completions",
    "vector_search",
    "check_health",
]
