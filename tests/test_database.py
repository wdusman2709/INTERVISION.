from pathlib import Path

from modules import database


def test_database_constraints_and_answer_dimensions(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DATABASE_PATH", Path(tmp_path) / "test.db")
    database.initialize_database()

    connection = database.get_connection()
    columns = {row["name"] for row in connection.execute("PRAGMA table_info(answers)")}
    assert {"depth", "concept_coverage", "evaluation_status"}.issubset(columns)
    try:
        connection.execute("INSERT INTO interviews(candidate_id) VALUES (999)")
    except Exception as exc:
        assert "FOREIGN KEY" in str(exc).upper()
    else:
        raise AssertionError("Foreign key constraint was not enforced")
    finally:
        connection.close()

    candidate_id = database.create_candidate("Test Candidate", "Test", "Python", "0", "Python Developer")
    interview_id = database.create_interview(candidate_id, "Easy", "Technical", 1)
    database.save_answer(
        interview_id, "Question", "Answer", "Technical", 86, 90, 85, 80, 90,
        "Feedback", ["Strength"], ["Improvement"], depth=75,
        concept_coverage=70, evaluation_status="completed",
    )
    connection = database.get_connection()
    row = connection.execute(
        "SELECT score, depth, concept_coverage, evaluation_status FROM answers"
    ).fetchone()
    connection.close()
    assert row["score"] == 86
    assert row["depth"] == 75
    assert row["concept_coverage"] == 70
    assert row["evaluation_status"] == "completed"
