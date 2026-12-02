from modules.database import initialize_database
from modules.accounts import initialize_accounts
from modules.evaluation_repository import initialize_evaluation_storage
from modules.audit import initialize_audit
from modules.assessments import initialize_assessments
from database.migrate import apply_migrations
from pathlib import Path
from config.settings import DATABASE_PATH

def initialize_all(db_path=DATABASE_PATH):
    """Create/upgrade every table. Safe to run on an existing database (additive only)."""
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    if Path(db_path) == Path(DATABASE_PATH):
        initialize_database()   # legacy interview tables live in the app database
    initialize_accounts(db_path); initialize_evaluation_storage(db_path)
    initialize_audit(db_path); initialize_assessments(db_path)
    return apply_migrations(db_path)

def seed():
    return initialize_all()

if __name__ == "__main__":
    seed(); print(f"Database ready: {DATABASE_PATH}")
