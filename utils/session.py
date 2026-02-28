import streamlit as st


def initialize_session_state():
    """
    Initialize all required session state variables on first run.
    Called once per session in app.py.
    """
    defaults = {
        "access_token": None,
        "user_email": None,
        "current_page": "login",
        "messages": [],
        "otp_sent": False,
        "register_email": None,
        "upload_status": None,
        "auth_error": None,
        "show_session_expired": False,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def is_authenticated() -> bool:
    """Check if user is currently authenticated."""
    return st.session_state.access_token is not None


def clear_auth_session():
    """Clear authentication from session state."""
    st.session_state.access_token = None
    st.session_state.user_email = None
    st.session_state.current_page = "login"
    st.session_state.show_session_expired = True


def set_authenticated(email: str, token: str):
    """Set authentication in session state."""
    st.session_state.user_email = email
    st.session_state.access_token = token
    st.session_state.current_page = "chat"
    st.session_state.show_session_expired = False


def clear_auth_error():
    """Clear auth error message."""
    st.session_state.auth_error = None


def set_auth_error(error: str):
    """Set auth error message."""
    st.session_state.auth_error = error


def clear_chat_history():
    """Clear chat message history."""
    st.session_state.messages = []


def reset_registration_flow():
    """Reset registration form state."""
    st.session_state.otp_sent = False
    st.session_state.register_email = None

