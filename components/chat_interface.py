"""Chat interface component with streaming RAG responses."""

import streamlit as st
import httpx
from api.chat import stream_completions
from utils.session import clear_auth_session
import config

# Marker the backend appends when Ollama dies mid-stream (spec §9.3)
_LLM_ERROR_MARKER = "[Error: Connection to LLM generation service failed!!!]"


def render_chat_interface():
    """Render the chat interface with streaming support."""
    st.markdown("## 💬 RAG Chat")
    st.caption("Ask questions about your uploaded PDFs. The AI retrieves relevant context before answering.")

    # ── Controls row ──────────────────────────────────────────────────
    col_clear, col_spacer, col_slider = st.columns([1, 2, 1])
    with col_clear:
        if st.button("🗑️ Clear Chat", use_container_width=True):
            st.session_state.messages = []
            st.rerun()
    with col_slider:
        context_limit = st.slider(
            "Context Chunks",
            min_value=config.MIN_CONTEXT_LIMIT,
            max_value=config.MAX_CONTEXT_LIMIT,
            value=config.DEFAULT_CONTEXT_LIMIT,
            help="Number of document chunks to retrieve as context (higher = more context, slower)",
        )

    st.markdown("---")

    # ── Message history ───────────────────────────────────────────────
    if not st.session_state.messages:
        st.info(
            "📝 Upload a PDF on the **Docs** page, then come back here to ask questions about it."
        )

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # ── Chat input ────────────────────────────────────────────────────
    if user_input := st.chat_input("Ask a question about your documents…"):
        # Display and store the user message immediately
        st.session_state.messages.append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.markdown(user_input)

        # Stream the assistant response
        with st.chat_message("assistant"):
            try:
                full_response = st.write_stream(
                    stream_completions(
                        user_input,
                        st.session_state.access_token,
                        context_limit,
                    )
                )

                # Detect LLM error marker injected by backend (spec §9.3)
                if isinstance(full_response, str) and _LLM_ERROR_MARKER in full_response:
                    clean = full_response.replace(_LLM_ERROR_MARKER, "").rstrip()
                    if clean:
                        st.session_state.messages.append(
                            {"role": "assistant", "content": clean}
                        )
                    st.error("⚠️ The AI service encountered an error. Please try again.")
                else:
                    st.session_state.messages.append(
                        {"role": "assistant", "content": full_response}
                    )

            except httpx.ConnectError:
                st.error("❌ Cannot reach the backend server. Is it running?")
            except httpx.HTTPStatusError as exc:
                if exc.response.status_code == 401:
                    clear_auth_session()
                    st.warning("Session expired. Please log in again.")
                    st.rerun()
                else:
                    st.error(f"❌ Server error ({exc.response.status_code})")
            except Exception as exc:
                st.error(f"❌ {exc}")
