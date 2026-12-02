"""Apply the reviewed INTERVISION hardening integration to the matching source tree.

Run from repository root. Creates timestamped .pre_hardening backups. Refuses to
modify files if expected source fragments are missing or already changed.
"""
from __future__ import annotations
import argparse
from datetime import datetime
from pathlib import Path
import sys

REPLACEMENTS = {
    "app.py": [
        ("from modules.evaluator import evaluate_answer\n", "from modules.evaluator import evaluate_answer\nfrom modules.hardening.security import authenticate_with_throttle, enforce_session\nfrom modules.hardening.ai_controls import evaluate_for_user\nfrom modules.hardening.org_access import (list_org_members, list_org_rubrics, list_org_assessments,\n    list_org_evaluations, save_org_rubric, save_org_assessment)\n"),
        ("    st.caption(\"A universal platform for structured answer assessment and interview practice.\")\n", "    st.caption(\"A universal platform for structured answer assessment and interview practice.\")\n    if st.session_state.get(\"_auth_notice\"):\n        st.warning(st.session_state.pop(\"_auth_notice\"))\n"),
        ("            user = authenticate(DATABASE_PATH, login_email, login_password)\n            if user:\n", "            user, login_error = authenticate_with_throttle(DATABASE_PATH, login_email, login_password, authenticate)\n            if user:\n"),
        ("                st.error(\"Email or password is incorrect.\")\n", "                st.error(login_error or \"Email or password is incorrect.\")\n"),
        ("current_user = st.session_state.user\n", "current_user = st.session_state.user\nif not enforce_session(st, DATABASE_PATH, get_user):\n    st.stop()\n"),
        ("custom_rubrics = list_custom_rubrics(DATABASE_PATH, active_org[\"id\"]) if active_org else []", "custom_rubrics = list_org_rubrics(DATABASE_PATH, active_org[\"id\"], current_user[\"id\"], list_custom_rubrics) if active_org else []"),
        ("saved_assessments = list_organization_assessments(DATABASE_PATH, active_org[\"id\"]) if active_org else []", "saved_assessments = list_org_assessments(DATABASE_PATH, active_org[\"id\"], current_user[\"id\"], list_organization_assessments) if active_org else []"),
        ("                result = evaluate_submission(prompt=prompt, response_text=response_text,\n", "                result = evaluate_for_user(DATABASE_PATH, current_user[\"id\"], evaluate_submission, prompt=prompt, response_text=response_text,\n"),
        ("            member_rows=organization_members(DATABASE_PATH,org_choice['id'])", "            member_rows=list_org_members(DATABASE_PATH,org_choice['id'],current_user['id'],organization_members)"),
        ("            shared_snapshot=list_evaluations(DATABASE_PATH,org_id=org_choice['id'],limit=300)", "            shared_snapshot=list_org_evaluations(DATABASE_PATH,org_choice['id'],current_user['id'],list_evaluations,limit=300)"),
        ("                            save_custom_rubric(DATABASE_PATH,org_choice['id'],current_user['id'],rubric_name,weights,rubric_guidance)", "                            save_org_rubric(DATABASE_PATH,org_choice['id'],current_user['id'],save_custom_rubric,rubric_name,weights,rubric_guidance)"),
        ("                    save_organization_assessment(DATABASE_PATH,org_choice['id'],current_user['id'],assessment_title,assessment_type,assessment_prompt,assessment_reference)", "                    save_org_assessment(DATABASE_PATH,org_choice['id'],current_user['id'],save_organization_assessment,assessment_title,assessment_type,assessment_prompt,assessment_reference)"),
        ("            assessment_rows=list_organization_assessments(DATABASE_PATH,org_choice['id'])", "            assessment_rows=list_org_assessments(DATABASE_PATH,org_choice['id'],current_user['id'],list_organization_assessments)"),
        ("            org_rows=list_evaluations(DATABASE_PATH,org_id=org_choice['id'],limit=300)", "            org_rows=list_org_evaluations(DATABASE_PATH,org_choice['id'],current_user['id'],list_evaluations,limit=300)"),
    ],
    ".gitignore": [
        ("*.pre_*_backup\n", "*.pre_*_backup\n*.pre_hardening_*.bak\n"),
    ],
    "api/auth.py": [
        ("    if not token:\n        raise HTTPException(status_code=503, detail=\"API authentication is not configured\")\n", "    if not token or len(token) < 32:\n        raise HTTPException(status_code=503, detail=\"API authentication is not configured securely\")\n"),
    ],
    "modules/evaluation_service.py": [
        ("from modules.audit import record_event\n", "from modules.audit import record_event\nfrom modules.hardening.ai_controls import evaluate_for_user\n"),
        ("    result = get_provider(provider)(prompt=prompt, response_text=response_text, evaluation_type=evaluation_type,\n", "    result = evaluate_for_user(db_path, user[\"id\"], get_provider(provider), prompt=prompt, response_text=response_text, evaluation_type=evaluation_type,\n"),
    ],
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    root = Path.cwd()
    planned = {}
    for relative, edits in REPLACEMENTS.items():
        path = root / relative
        if not path.is_file():
            raise SystemExit(f"Required file missing: {relative}. Run from INTERVISION repository root.")
        original = path.read_text(encoding="utf-8")
        updated = original
        for old, new in edits:
            count = updated.count(old)
            if count != 1:
                raise SystemExit(f"Refusing to patch {relative}: expected exactly one occurrence, found {count}: {old[:100]!r}")
            updated = updated.replace(old, new, 1)
        planned[path] = (original, updated)
    for path, (_, updated) in planned.items():
        print(f"[READY] {path.relative_to(root)} ({len(updated)} characters)")
    if args.dry_run:
        print("Dry run only. No files changed.")
        return
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    for path, (original, updated) in planned.items():
        backup = path.with_name(path.name + f".pre_hardening_{stamp}.bak")
        backup.write_text(original, encoding="utf-8")
        temp = path.with_suffix(path.suffix + ".hardening.tmp")
        temp.write_text(updated, encoding="utf-8")
        temp.replace(path)
        print(f"[PATCHED] {path.relative_to(root)} | backup: {backup.name}")
    print("Integration applied. Run the test suite before pushing or deploying.")

if __name__ == "__main__":
    main()
