"""Sidebar component — navigation, user info, health status, and logout."""

import streamlit as st
from api.chat import check_health
from utils.session import is_authenticated, clear_chat_history


@st.cache_data(ttl=30, show_spinner=False)
def _cached_health_check() -> bool:
    """Cache health check result for 30 seconds to avoid hammering the backend."""
    return check_health()["success"]


def render_sidebar():
    """
    Render the sidebar with navigation, user info, and logout.
    Only renders for authenticated users.
    """
    if not is_authenticated():
        return

    with st.sidebar:
        st.markdown(f"### 🤖 RAG Chat")
        st.markdown("---")

        # ── Navigation ────────────────────────────────────────────────
        col_chat, col_docs = st.columns(2)
        with col_chat:
            if st.button("💬 Chat", use_container_width=True):
                st.session_state.current_page = "chat"
                st.rerun()
        with col_docs:
            if st.button("📄 Docs", use_container_width=True):
                st.session_state.current_page = "documents"
                st.rerun()

        st.markdown("---")

        # ── User info ─────────────────────────────────────────────────
        st.caption("Logged in as")
        st.write(f"**{st.session_state.user_email}**")

        # ── Health indicator ──────────────────────────────────────────
        if _cached_health_check():
            st.caption("🟢 Backend online")
        else:
            st.caption("🔴 Backend offline")

        st.markdown("---")

        # ── Logout ────────────────────────────────────────────────────
        if st.button("🚪 Logout", use_container_width=True):
            st.session_state.access_token = None
            st.session_state.user_email = None
            st.session_state.current_page = "login"
            clear_chat_history()
            st.rerun()
