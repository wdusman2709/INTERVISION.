"""Restore a verified SQLite backup. Requires explicit --confirm."""
import argparse
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from config.settings import DATABASE_PATH
from modules.hardening.database import restore_backup


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("backup_file")
    parser.add_argument("--confirm", action="store_true", help="Confirm replacement of the live database")
    args = parser.parse_args()
    result = restore_backup(DATABASE_PATH, args.backup_file, confirm=args.confirm)
    print(result)

if __name__ == "__main__":
    main()
