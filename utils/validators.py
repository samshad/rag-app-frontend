import re
import config


def validate_email(email: str) -> tuple[bool, str]:
    """
    Validate email format.
    Returns: (is_valid, error_message)
    """
    if not email or not isinstance(email, str):
        return False, "Email is required"

    email = email.strip()
    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"

    if not re.match(pattern, email):
        return False, "Invalid email format"

    if len(email) > 254:
        return False, "Email is too long"

    return True, ""


def validate_password(password: str) -> tuple[bool, str]:
    """
    Validate password strength.
    Rules: 8-256 characters.
    Returns: (is_valid, error_message)
    """
    if not password or not isinstance(password, str):
        return False, "Password is required"

    if len(password) < config.PASSWORD_MIN_LENGTH:
        return False, f"Password must be at least {config.PASSWORD_MIN_LENGTH} characters"

    if len(password) > config.PASSWORD_MAX_LENGTH:
        return False, f"Password must not exceed {config.PASSWORD_MAX_LENGTH} characters"

    return True, ""


def validate_otp(otp: str) -> tuple[bool, str]:
    """
    Validate OTP format (6 digits).
    Returns: (is_valid, error_message)
    """
    if not otp or not isinstance(otp, str):
        return False, "OTP is required"

    otp = otp.strip()

    if len(otp) != config.OTP_LENGTH:
        return False, f"OTP must be exactly {config.OTP_LENGTH} digits"

    if not otp.isdigit():
        return False, "OTP must contain only digits"

    return True, ""


def validate_pdf_file(filename: str) -> tuple[bool, str]:
    """
    Validate PDF file format by extension.
    Returns: (is_valid, error_message)
    """
    if not filename or not isinstance(filename, str):
        return False, "Filename is required"

    if not filename.lower().endswith(".pdf"):
        return False, "Only PDF files are accepted"

    return True, ""


def parse_error_detail(response, fallback: str = "Request failed") -> str:
    """
    Extract a human-readable error message from a FastAPI error response.

    Handles both shapes:
      - ``{"detail": "some string"}``           → plain string
      - ``{"detail": [{"msg": "...", ...}]}``   → 422 ValidationError array

    Returns *fallback* when the body cannot be parsed.
    """
    try:
        body = response.json()
    except Exception:
        return fallback

    detail = body.get("detail", fallback)

    # Plain string (e.g. 401, 403, 409 custom messages)
    if isinstance(detail, str):
        return detail

    # 422 array of ValidationError objects
    if isinstance(detail, list):
        messages = []
        for err in detail:
            if isinstance(err, dict):
                field = " → ".join(str(p) for p in err.get("loc", []) if p != "body")
                msg = err.get("msg", "")
                messages.append(f"{field}: {msg}" if field else msg)
        return "; ".join(messages) if messages else fallback

    return fallback


