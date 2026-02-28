import os
from dotenv import load_dotenv

load_dotenv()

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")

if not API_BASE_URL:
    raise ValueError("API_BASE_URL environment variable is not set")

# API Constants
API_TIMEOUT_DEFAULT = 10.0
API_TIMEOUT_UPLOAD = 120.0
API_TIMEOUT_STREAM = None  # No timeout for streaming responses

# App Constants
APP_TITLE = "RAG Chat"
APP_ICON = "🤖"
PAGE_LAYOUT = "wide"

# Auth Constants
JWT_EXPIRY_DAYS = 7
PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_LENGTH = 256
OTP_LENGTH = 6

# Chat Constants
DEFAULT_CONTEXT_LIMIT = 5
MIN_CONTEXT_LIMIT = 1
MAX_CONTEXT_LIMIT = 20

