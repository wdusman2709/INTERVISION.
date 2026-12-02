import sqlite3
from pathlib import Path


# ============================================================
# DATABASE CONFIGURATION
# ============================================================

from config.settings import BASE_DIR, DATABASE_PATH  # single source of truth (env-overridable)


# ============================================================
# DATABASE CONNECTION
# ============================================================

def get_connection():
    """Create and return a database connection."""

    DATABASE_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    connection = sqlite3.connect(
        DATABASE_PATH,
        check_same_thread=False,
    )

    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 5000")

    return connection


# ============================================================
# INITIALIZE DATABASE
# ============================================================

def initialize_database():
    """Create all required database tables."""

    connection = get_connection()
    cursor = connection.cursor()

    # --------------------------------------------------------
    # Candidates
    # --------------------------------------------------------

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS candidates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            education TEXT,
            skills TEXT,
            experience TEXT,
            job_role TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    # Add owner scoping without disturbing existing candidate/interview records.
    candidate_columns = {row[1] for row in cursor.execute("PRAGMA table_info(candidates)")}
    if "owner_id" not in candidate_columns:
        cursor.execute("ALTER TABLE candidates ADD COLUMN owner_id TEXT")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_candidates_owner ON candidates(owner_id)")

    # --------------------------------------------------------
    # Interviews
    # --------------------------------------------------------

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS interviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            candidate_id INTEGER NOT NULL,
            difficulty TEXT,
            interview_type TEXT,
            number_of_questions INTEGER,
            average_score REAL,
            highest_score REAL,
            lowest_score REAL,
            completed_questions INTEGER,
            total_questions INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (candidate_id)
                REFERENCES candidates(id)
        )
        """
    )

    # --------------------------------------------------------
    # Answers
    # --------------------------------------------------------

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS answers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            interview_id INTEGER NOT NULL,
            question TEXT,
            answer TEXT,
            category TEXT,
            score REAL,
            relevance REAL,
            correctness REAL,
            completeness REAL,
            clarity REAL,
            depth REAL,
            concept_coverage REAL,
            evaluation_status TEXT NOT NULL DEFAULT 'completed',
            feedback TEXT,
            strengths TEXT,
            weaknesses TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (interview_id)
                REFERENCES interviews(id)
        )
        """
    )

    # Lightweight forward-only schema migration for existing SQLite files.
    existing_columns = {row[1] for row in cursor.execute("PRAGMA table_info(answers)").fetchall()}
    for column, definition in {
        "depth": "REAL",
        "concept_coverage": "REAL",
        "evaluation_status": "TEXT NOT NULL DEFAULT 'completed'",
    }.items():
        if column not in existing_columns:
            cursor.execute(f"ALTER TABLE answers ADD COLUMN {column} {definition}")

    connection.commit()
    connection.close()


# ============================================================
# CANDIDATE FUNCTIONS
# ============================================================

def create_candidate(
    name,
    education,
    skills,
    experience,
    job_role,
    owner_id=None,
):
    """Create a candidate and return the candidate ID."""

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        INSERT INTO candidates
        (
            name,
            education,
            skills,
            experience,
            job_role,
            owner_id
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            name,
            education,
            skills,
            experience,
            job_role,
            str(owner_id) if owner_id is not None else None,
        ),
    )

    candidate_id = cursor.lastrowid

    connection.commit()
    connection.close()

    return candidate_id


# ============================================================
# INTERVIEW FUNCTIONS
# ============================================================

def create_interview(
    candidate_id,
    difficulty,
    interview_type,
    number_of_questions,
):
    """Create a new interview and return its ID."""

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        INSERT INTO interviews
        (
            candidate_id,
            difficulty,
            interview_type,
            number_of_questions,
            average_score,
            highest_score,
            lowest_score,
            completed_questions,
            total_questions
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            candidate_id,
            difficulty,
            interview_type,
            number_of_questions,
            0,
            0,
            0,
            0,
            number_of_questions,
        ),
    )

    interview_id = cursor.lastrowid

    connection.commit()
    connection.close()

    return interview_id


# ============================================================
# ANSWER FUNCTIONS
# ============================================================

def save_answer(
    interview_id,
    question,
    answer,
    category,
    score,
    relevance,
    correctness,
    completeness,
    clarity,
    feedback,
    strengths,
    weaknesses,
    depth=None,
    concept_coverage=None,
    evaluation_status="completed",
):
    """Save a successfully evaluated answer (scores are stored on 0-100 scale)."""

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        INSERT INTO answers
        (
            interview_id,
            question,
            answer,
            category,
            score,
            relevance,
            correctness,
            completeness,
            clarity,
            depth,
            concept_coverage,
            evaluation_status,
            feedback,
            strengths,
            weaknesses
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            interview_id,
            question,
            answer,
            category,
            score,
            relevance,
            correctness,
            completeness,
            clarity,
            depth,
            concept_coverage,
            evaluation_status,
            feedback,
            "\n".join(strengths)
            if isinstance(strengths, list)
            else str(strengths),
            "\n".join(weaknesses)
            if isinstance(weaknesses, list)
            else str(weaknesses),
        ),
    )

    connection.commit()
    connection.close()


# ============================================================
# INTERVIEW SUMMARY
# ============================================================

def update_interview_summary(
    interview_id,
    scores,
):
    """Update interview statistics."""

    if not scores:
        return

    numeric_scores = [
        float(score)
        for score in scores
    ]

    average_score = (
        sum(numeric_scores)
        / len(numeric_scores)
    )

    highest_score = max(numeric_scores)
    lowest_score = min(numeric_scores)

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        UPDATE interviews
        SET
            average_score = ?,
            highest_score = ?,
            lowest_score = ?,
            completed_questions = ?
        WHERE id = ?
        """,
        (
            average_score,
            highest_score,
            lowest_score,
            len(numeric_scores),
            interview_id,
        ),
    )

    connection.commit()
    connection.close()