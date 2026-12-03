"""Create a verified SQLite online backup."""
from config.settings import DATABASE_PATH
from modules.hardening.database import create_backup


def backup():
    if not DATABASE_PATH.exists():
        raise SystemExit("Database does not exist yet.")

    target = create_backup(DATABASE_PATH)
    print(target)
    return target


if __name__ == "__main__":
    backup()
