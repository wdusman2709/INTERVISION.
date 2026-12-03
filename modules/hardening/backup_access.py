"""Token-protected, verified SQLite backup downloads."""
import hmac
import time
from tempfile import TemporaryDirectory

from modules.hardening.database import create_backup


MIN_BACKUP_TOKEN_LENGTH = 32
BACKUP_AUTH_TTL_SECONDS = 600


def backup_authorization_expired(authorized_at, *, now=None):
    """Return True when backup-page authorization is missing or expired."""
    if isinstance(authorized_at, bool) or not isinstance(
        authorized_at, (int, float)
    ):
        return True

    current_time = time.time() if now is None else now

    if isinstance(current_time, bool) or not isinstance(
        current_time, (int, float)
    ):
        return True

    # Expire if the clock moves backwards as well.
    if current_time < authorized_at:
        return True

    return current_time - authorized_at >= BACKUP_AUTH_TTL_SECONDS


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


def backup_session_is_complete(payload, filename):
    """Return True only when a non-empty backup and filename are available."""
    return (
        isinstance(payload, bytes)
        and bool(payload)
        and isinstance(filename, str)
        and bool(filename.strip())
    )
