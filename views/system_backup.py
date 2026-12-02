"""Administrator-token-protected database backup page."""
import streamlit as st

from modules.hardening.backup_access import (
    backup_feature_enabled,
    verify_backup_token,
    create_backup_download,
)


def render(current_user, database_path):
    # The application login remains required by the main app.
    if not backup_feature_enabled():
        st.error("Database backup is disabled because its administrator token is not configured securely.")
        return

    st.title("Database Backup")
    st.caption("Create and download a verified snapshot of the INTERVISION database.")

    st.warning(
        "This file contains sensitive application data, including account records, "
        "password hashes and evaluation history. Store it securely and never share it publicly."
    )

    if not st.session_state.get("database_backup_authorized", False):
        with st.form("backup_access_form", clear_on_submit=True):
            token = st.text_input(
                "Backup administrator token",
                type="password",
                help="Enter the token configured in Streamlit Cloud Secrets.",
            )
            submitted = st.form_submit_button(
                "Verify token and create backup",
                type="primary",
            )

        if submitted:
            if not verify_backup_token(token):
                st.session_state.pop("database_backup_bytes", None)
                st.session_state.pop("database_backup_filename", None)
                st.error("Access denied. The administrator token is invalid.")
            else:
                try:
                    with st.spinner("Creating and verifying the database snapshot..."):
                        payload, filename = create_backup_download(database_path)

                    st.session_state["database_backup_bytes"] = payload
                    st.session_state["database_backup_filename"] = filename
                    st.session_state["database_backup_authorized"] = True
                    st.success("Backup created and integrity-checked successfully.")
                except Exception as exc:
                    st.session_state.pop("database_backup_bytes", None)
                    st.session_state.pop("database_backup_filename", None)
                    st.error("The backup could not be created or verified.")
                    st.caption(f"Error type: {type(exc).__name__}")

    if st.session_state.get("database_backup_authorized", False):
        payload = st.session_state.get("database_backup_bytes")
        filename = st.session_state.get("database_backup_filename")

        if payload and filename:
            st.success("Your verified backup is ready.")
            st.download_button(
                "Download database backup",
                data=payload,
                file_name=filename,
                mime="application/vnd.sqlite3",
                type="primary",
            )

        if st.button("Lock backup access", type="secondary"):
            st.session_state.pop("database_backup_authorized", None)
            st.session_state.pop("database_backup_bytes", None)
            st.session_state.pop("database_backup_filename", None)
            st.rerun()
