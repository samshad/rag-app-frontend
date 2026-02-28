"""Document management component — upload, list, and delete PDFs."""

import streamlit as st
from datetime import datetime
from api.documents import upload_pdf, list_files, delete_file
from utils.validators import validate_pdf_file


def render_document_manager():
    """Render the document management page with upload and file list."""
    st.markdown("## 📄 Document Management")

    # ── Upload section ────────────────────────────────────────────────
    st.subheader("Upload PDF")
    st.caption("Upload PDF documents to be indexed and searchable in chat.")

    uploaded_file = st.file_uploader(
        "Choose a PDF file",
        type=["pdf"],
        accept_multiple_files=False,
    )

    if uploaded_file is not None:
        is_valid, error = validate_pdf_file(uploaded_file.name)
        if not is_valid:
            st.error(error)
        elif st.button("📤 Upload & Process", use_container_width=False):
            with st.spinner("⏳ Uploading and processing PDF… This may take a minute."):
                result = upload_pdf(
                    uploaded_file.getvalue(),
                    uploaded_file.name,
                    st.session_state.access_token,
                )
            if result["success"]:
                data = result["data"]
                if data.get("status") == "skipped":
                    st.warning(
                        f"⚠️ **{data['filename']}** is already in your document library."
                    )
                    if data.get("detail"):
                        st.info(data["detail"])
                else:
                    st.success(
                        f"✅ **{data['filename']}** uploaded — "
                        f"{data.get('chunks_processed', '?')} chunks processed."
                    )
                    st.rerun()
            else:
                st.error(f"❌ Upload failed: {result['error']}")

    st.markdown("---")

    # ── File list section ─────────────────────────────────────────────
    st.subheader("Your Documents")

    if st.button("🔄 Refresh"):
        st.rerun()

    with st.spinner("Loading files…"):
        result = list_files(st.session_state.access_token)

    if not result["success"]:
        st.error(f"❌ Failed to load files: {result['error']}")
        return

    files = result["data"]

    if not files:
        st.info("📭 No documents uploaded yet. Upload your first PDF to get started!")
        return

    st.write(f"**{len(files)} document(s)**")

    # Initialise deletion state once
    if "confirm_delete_id" not in st.session_state:
        st.session_state.confirm_delete_id = None

    for file_info in files:
        file_id = file_info["id"]
        filename = file_info["filename"]

        # Format date
        try:
            created = datetime.fromisoformat(
                file_info["created_at"].replace("Z", "+00:00")
            )
            date_str = created.strftime("%Y-%m-%d %H:%M")
        except Exception:
            date_str = file_info.get("created_at", "—")

        col_name, col_date, col_action = st.columns([3, 2, 1])
        with col_name:
            st.write(f"📄 **{filename}**")
        with col_date:
            st.caption(f"Uploaded: {date_str}")
        with col_action:
            # Toggle confirmation via session state
            if st.session_state.confirm_delete_id == file_id:
                if st.button("✅ Confirm", key=f"confirm_{file_id}", use_container_width=True):
                    with st.spinner("Deleting…"):
                        del_result = delete_file(file_id, st.session_state.access_token)
                    if del_result["success"]:
                        st.session_state.confirm_delete_id = None
                        st.toast(f"Deleted {filename}")
                        st.rerun()
                    else:
                        st.error(f"Failed: {del_result['error']}")
                if st.button("Cancel", key=f"cancel_{file_id}", use_container_width=True):
                    st.session_state.confirm_delete_id = None
                    st.rerun()
            else:
                if st.button("🗑️", key=f"delete_{file_id}", use_container_width=True):
                    st.session_state.confirm_delete_id = file_id
                    st.rerun()

        st.divider()
