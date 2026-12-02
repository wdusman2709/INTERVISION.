
"""End-to-end render test using Streamlit's AppTest."""
import importlib
from pathlib import Path

import pytest

st_testing = pytest.importorskip("streamlit.testing.v1")

from config.navigation import page_keys


# Resolve the application path relative to this test file.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
APP_PATH = PROJECT_ROOT / "app.py"


@pytest.fixture()
def app(tmp_path, monkeypatch):
    monkeypatch.setenv("INTERVISION_DATA_DIR", str(tmp_path))

    import config.settings
    import modules.database

    importlib.reload(config.settings)
    importlib.reload(modules.database)

    from database.seed import initialize_all
    from modules.accounts import create_user, get_user

    initialize_all(config.settings.DATABASE_PATH)

    uid = create_user(
        config.settings.DATABASE_PATH,
        "t@example.com",
        "Test User",
        "a secure password 123",
    )

    user = get_user(config.settings.DATABASE_PATH, uid)
    return user


@pytest.mark.parametrize("page", page_keys())
def test_every_page_renders_without_exception(app, page):
    at = st_testing.AppTest.from_file(str(APP_PATH), default_timeout=30)

    at.session_state["user"] = app
    at.session_state["page"] = page

    at.run()

    assert not at.exception, [e.value for e in at.exception]

