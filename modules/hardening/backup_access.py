"""Token-protected, verified SQLite backup downloads."""
import hmac
from tempfile import TemporaryDirectory

from modules.hardening.database import create_backup


MIN_BACKUP_TOKEN_LENGTH = 32


def token_is_valid(provided_token, expected_token):
    """Validate a strong token using constant-time comparison."""
    if not isinstance(provided_token, str):
        return False

    if not isinstance(expected_token, str):
        return False

    if len(expected_token) < MIN_BACKUP_TOKEN_LENGTH:
        return False

    if not provided_token:
        return False

    return hmac.compare_digest(provided_token, expected_token)


def configured_backup_token():
    """Read the backup token from Streamlit Secrets; fail closed."""
    try:
        import streamlit as st
        token = st.secrets.get("BACKUP_ADMIN_TOKEN")
    except Exception:
        return None

    if not isinstance(token, str):
        return None

    if len(token) < MIN_BACKUP_TOKEN_LENGTH:
        return None

    return token


def backup_feature_enabled():
    """Return whether a valid-length administrator token is configured."""
    return configured_backup_token() is not None


def verify_backup_token(provided_token):
    """Verify a submitted token against the configured secret."""
    expected_token = configured_backup_token()
    if expected_token is None:
        return False

    return token_is_valid(provided_token, expected_token)


def create_backup_download(db_path):
    """Create, verify and return a temporary SQLite backup as bytes and filename."""
    with TemporaryDirectory(prefix="intervision-backup-") as temp_dir:
        backup_path = create_backup(db_path, temp_dir)
        payload = backup_path.read_bytes()

        if not payload:
            raise RuntimeError("The verified backup file is empty.")

        return payload, backup_path.name
