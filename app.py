"""
RAG Chat — Streamlit Frontend
Entry point with page routing.
"""

import streamlit as st

# ── MUST be the very first Streamlit command ──────────────────────────────
st.set_page_config(
    page_title="RAG Chat",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="auto",
)

from utils.session import initialize_session_state, is_authenticated
from components.sidebar import render_sidebar
from components.auth_forms import (
    render_login_page,
    render_register_page,
    render_password_reset_page,
)
from components.document_manager import render_document_manager
from components.chat_interface import render_chat_interface


# ── Custom CSS ────────────────────────────────────────────────────────────
_CUSTOM_CSS = """
<style>
    /* Hide Streamlit branding but keep sidebar toggle visible */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    .stDeployButton {display: none;}
    [data-testid="stStatusWidget"] {display: none;}
</style>
"""


def main():
    """Main application entry point with page routing."""
    initialize_session_state()
    st.markdown(_CUSTOM_CSS, unsafe_allow_html=True)

    # Session-expired banner (shown once after a 401 redirect)
    if st.session_state.show_session_expired:
        st.warning("⚠️ Your session has expired. Please log in again.")
        st.session_state.show_session_expired = False

    # ── Page routing ──────────────────────────────────────────────────
    if not is_authenticated():
        if st.session_state.current_page == "register":
            render_register_page()
        elif st.session_state.current_page == "reset_password":
            render_password_reset_page()
        else:
            render_login_page()
    else:
        render_sidebar()
        if st.session_state.current_page == "documents":
            render_document_manager()
        else:
            st.session_state.current_page = "chat"
            render_chat_interface()


if __name__ == "__main__":
    main()

