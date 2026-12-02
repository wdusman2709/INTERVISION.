import ast, sqlite3
from pathlib import Path
from config.navigation import page_keys, split_navigation, active_nav_key
from database.migrate import apply_migrations
from database.seed import initialize_all
from modules.coding_engine import inspect_python
from modules.search import search_workspace
from modules.evaluation_repository import save_evaluation, initialize_evaluation_storage

ROOT = Path(__file__).resolve().parents[1]

def test_no_streamlit_auto_multipage_folder():
    assert not (ROOT / "pages").exists(), "A 'pages/' folder makes Streamlit add duplicate sidebar entries"

def test_every_nav_key_is_routed_in_app():
    src = (ROOT / "app.py").read_text()
    for key in page_keys():
        assert f'page == "{key}"' in src, f"nav key {key} has no route"

def test_every_routed_view_has_render():
    for f in (ROOT / "views").glob("*.py"):
        if f.name != "__init__.py":
            assert any(isinstance(n, ast.FunctionDef) and n.name == "render" for n in ast.parse(f.read_text()).body), f.name

def test_navigation_split_and_aliases():
    main, secondary = split_navigation()
    assert secondary[0][0] == "organization" and len(main) + len(secondary) == len(page_keys())
    assert active_nav_key("interview") == "profile"

def test_css_files_are_real_and_responsive():
    for n in ("theme", "components", "dashboard", "responsive"):
        assert (ROOT / "assets" / "styles" / f"{n}.css").stat().st_size > 200
    assert "@media" in (ROOT / "assets" / "styles" / "responsive.css").read_text()

def test_migrations_run_once(tmp_path):
    db = tmp_path / "m.db"; initialize_all(db)
    assert apply_migrations(db) == []
    with sqlite3.connect(db) as c:
        assert c.execute("SELECT count(*) FROM schema_migrations").fetchone()[0] >= 2

def test_coding_inspection_flags_risky_calls_without_running():
    r = inspect_python("import os\nos.system('echo hi')\neval('1')")
    assert r["valid"] and len(r["warnings"]) == 2 and r["imports"] == ["os"]
    assert not inspect_python("def x(:")["valid"] and not inspect_python("  ")["valid"]

def test_search_is_scoped_and_escapes_wildcards(tmp_path):
    db = tmp_path / "s.db"; initialize_evaluation_storage(db)
    res = {"status": "completed", "evaluation_type": "general", "rubric_version": "2", "overall_score": 80}
    save_evaluation(db, owner_id=1, prompt="Explain recursion", response_text="x", result=res)
    save_evaluation(db, owner_id=2, prompt="Explain recursion deeply", response_text="x", result=res)
    assert len(search_workspace(db, 1, "recursion")) == 1
    assert search_workspace(db, 1, "%%") == [] and search_workspace(db, 1, "a") == []
