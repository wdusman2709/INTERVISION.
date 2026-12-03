"""Administrator-token-protected database backup page."""
import time

import streamlit as st

from modules.hardening.backup_access import (
    backup_authorization_expired,
    backup_session_is_complete,
    backup_feature_enabled,
    verify_backup_token,
    create_backup_download,
)


def _clear_backup_access():
    for key in (
        "database_backup_authorized",
        "database_backup_authorized_at",
        "database_backup_bytes",
        "database_backup_filename",
    ):
        st.session_state.pop(key, None)


def render(current_user, database_path):
    # The application login remains required by the main app.
    if not backup_feature_enabled():
        _clear_backup_access()
        st.error(
            "Database backup is disabled because its administrator "
            "token is not configured securely."
        )
        return

    if st.session_state.get("database_backup_authorized", False):
        authorized_at = st.session_state.get(
            "database_backup_authorized_at"
        )
        if backup_authorization_expired(authorized_at):
            _clear_backup_access()
            st.warning(
                "Backup access expired. Verify your administrator token again."
            )
        else:
            payload = st.session_state.get("database_backup_bytes")
            filename = st.session_state.get("database_backup_filename")
            if not backup_session_is_complete(payload, filename):
                _clear_backup_access()
                st.warning(
                    "The backup session is incomplete. "
                    "Verify your administrator token again."
                )

    st.title("Database Backup")
    st.caption(
        "Create and download a verified snapshot of the INTERVISION database."
    )
    st.warning(
        "This file contains sensitive application data, including account "
        "records, password hashes and evaluation history. Store it securely "
        "and never share it publicly."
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
                _clear_backup_access()
                st.error("Access denied. The administrator token is invalid.")
            else:
                try:
                    with st.spinner(
                        "Creating and verifying the database snapshot..."
                    ):
                        payload, filename = create_backup_download(
                            database_path
                        )

                    st.session_state["database_backup_bytes"] = payload
                    st.session_state["database_backup_filename"] = filename
                    st.session_state["database_backup_authorized_at"] = (
                        time.time()
                    )
                    st.session_state["database_backup_authorized"] = True
                    st.success(
                        "Backup created and integrity-checked successfully."
                    )
                except Exception as exc:
                    _clear_backup_access()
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
            _clear_backup_access()
            st.rerun()
