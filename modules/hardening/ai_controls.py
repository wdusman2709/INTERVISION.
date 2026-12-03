"""Per-user AI usage limits and safe provider error presentation."""
from __future__ import annotations
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from .observability import timed_operation

DAILY_EVALUATION_LIMIT = 30
MAX_PROMPT_CHARS = 15_000
MAX_RESPONSE_CHARS = 30_000
MAX_REFERENCE_CHARS = 20_000


def _connect(db_path):
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=10)
    conn.execute("PRAGMA busy_timeout=10000")
    return conn


def initialize_ai_usage(db_path):
    with _connect(db_path) as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS ai_daily_usage (
            user_id TEXT NOT NULL, usage_date TEXT NOT NULL,
            evaluations INTEGER NOT NULL DEFAULT 0,
            updated_at TEXT NOT NULL,
            PRIMARY KEY(user_id, usage_date)
        )""")


def current_usage(db_path, user_id, day=None):
    initialize_ai_usage(db_path)
    day = day or datetime.now(timezone.utc).date().isoformat()
    with _connect(db_path) as conn:
        row = conn.execute("SELECT evaluations FROM ai_daily_usage WHERE user_id=? AND usage_date=?", (str(user_id), day)).fetchone()
    return int(row[0]) if row else 0


def _reserve(db_path, user_id, limit):
    initialize_ai_usage(db_path)
    day = datetime.now(timezone.utc).date().isoformat()
    now = datetime.now(timezone.utc).isoformat()
    with _connect(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT evaluations FROM ai_daily_usage WHERE user_id=? AND usage_date=?", (str(user_id), day)).fetchone()
        used = int(row[0]) if row else 0
        if used >= limit:
            return False, used
        conn.execute("""INSERT INTO ai_daily_usage(user_id,usage_date,evaluations,updated_at) VALUES(?,?,1,?)
          ON CONFLICT(user_id,usage_date) DO UPDATE SET evaluations=evaluations+1,updated_at=excluded.updated_at""", (str(user_id), day, now))
        return True, used + 1


def evaluate_for_user(db_path, user_id, evaluator, *, daily_limit=DAILY_EVALUATION_LIMIT, **kwargs):
    prompt = str(kwargs.get("prompt", ""))
    response = str(kwargs.get("response_text", ""))
    reference = str(kwargs.get("reference_answer", ""))
    if not prompt.strip() or not response.strip():
        return {"status": "failed", "error": "Enter both a task and a submission."}
    if len(prompt) > MAX_PROMPT_CHARS:
        return {"status": "failed", "error": f"The task is too long (maximum {MAX_PROMPT_CHARS:,} characters)."}
    if len(response) > MAX_RESPONSE_CHARS:
        return {"status": "failed", "error": f"The submission is too long (maximum {MAX_RESPONSE_CHARS:,} characters)."}
    if len(reference) > MAX_REFERENCE_CHARS:
        return {"status": "failed", "error": f"The reference material is too long (maximum {MAX_REFERENCE_CHARS:,} characters)."}
    reserved, used = _reserve(db_path, user_id, daily_limit)
    if not reserved:
        return {"status": "failed", "error": f"Daily AI evaluation limit reached ({daily_limit} per user). Please try again tomorrow."}
    try:
        with timed_operation("ai_evaluation"):
            result = evaluator(**kwargs)
    except Exception:
        # Provider internals and secrets should never be echoed to the end user.
        return {"status": "failed", "error": "The AI service is temporarily unavailable. Please try again later."}
    if not isinstance(result, dict):
        return {"status": "failed", "error": "The AI service returned an invalid response."}
    if result.get("status") != "completed":
        return {"status": "failed", "error": "The AI evaluation could not be completed. Please check provider configuration or try again later."}
    return result
