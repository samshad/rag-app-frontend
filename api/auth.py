"""Authentication API client — login, register, OTP, password reset."""

import httpx
import config
from utils.validators import parse_error_detail


def request_otp(email: str) -> dict:
    """Request OTP for registration."""
    try:
        response = httpx.post(
            f"{config.API_BASE_URL}/api/v1/auth/request-otp",
            json={"email": email},
            timeout=config.API_TIMEOUT_DEFAULT,
        )
        if response.status_code == 200:
            return {"success": True, "data": None, "error": None}
        return {"success": False, "data": None, "error": parse_error_detail(response, "Failed to send OTP")}
    except httpx.ConnectError:
        return {"success": False, "data": None, "error": "Cannot reach the backend server. Is it running?"}
    except Exception as exc:
        return {"success": False, "data": None, "error": f"Unexpected error: {exc}"}


def register(email: str, otp: str, password: str) -> dict:
    """Register a new user with OTP verification."""
    try:
        response = httpx.post(
            f"{config.API_BASE_URL}/api/v1/auth/register",
            json={"email": email, "otp": otp, "password": password},
            timeout=config.API_TIMEOUT_DEFAULT,
        )
        if response.status_code == 201:
            return {"success": True, "data": None, "error": None}
        return {"success": False, "data": None, "error": parse_error_detail(response, "Registration failed")}
    except httpx.ConnectError:
        return {"success": False, "data": None, "error": "Cannot reach the backend server. Is it running?"}
    except Exception as exc:
        return {"success": False, "data": None, "error": f"Unexpected error: {exc}"}


def login(email: str, password: str) -> dict:
    """Login with email and password (OAuth2 form-encoded)."""
    try:
        response = httpx.post(
            f"{config.API_BASE_URL}/api/v1/auth/login",
            data={"username": email, "password": password},
            timeout=config.API_TIMEOUT_DEFAULT,
        )
        if response.status_code == 200:
            return {"success": True, "data": response.json(), "error": None}
        if response.status_code == 401:
            return {"success": False, "data": None, "error": "Invalid email or password"}
        return {"success": False, "data": None, "error": parse_error_detail(response, "Login failed")}
    except httpx.ConnectError:
        return {"success": False, "data": None, "error": "Cannot reach the backend server. Is it running?"}
    except Exception as exc:
        return {"success": False, "data": None, "error": f"Unexpected error: {exc}"}


def request_reset_otp(email: str) -> dict:
    """Request OTP for password reset."""
    try:
        response = httpx.post(
            f"{config.API_BASE_URL}/api/v1/auth/request-reset-otp",
            json={"email": email},
            timeout=config.API_TIMEOUT_DEFAULT,
        )
        if response.status_code == 200:
            return {"success": True, "data": None, "error": None}
        return {"success": False, "data": None, "error": parse_error_detail(response, "Failed to send reset OTP")}
    except httpx.ConnectError:
        return {"success": False, "data": None, "error": "Cannot reach the backend server. Is it running?"}
    except Exception as exc:
        return {"success": False, "data": None, "error": f"Unexpected error: {exc}"}


def reset_password(email: str, otp: str, new_password: str) -> dict:
    """Reset password with OTP verification."""
    try:
        response = httpx.post(
            f"{config.API_BASE_URL}/api/v1/auth/reset-password",
            json={"email": email, "otp": otp, "new_password": new_password},
            timeout=config.API_TIMEOUT_DEFAULT,
        )
        if response.status_code == 200:
            return {"success": True, "data": None, "error": None}
        return {"success": False, "data": None, "error": parse_error_detail(response, "Password reset failed")}
    except httpx.ConnectError:
        return {"success": False, "data": None, "error": "Cannot reach the backend server. Is it running?"}
    except Exception as exc:
        return {"success": False, "data": None, "error": f"Unexpected error: {exc}"}
