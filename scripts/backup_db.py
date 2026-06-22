import sqlite3
import sys
from datetime import datetime
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from backend.config import DATABASE_PATH
from backend.database.db import init_db


def create_database_backup():
    init_db()

    backup_dir = DATABASE_PATH.parent / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = backup_dir / f"kbju_{timestamp}.db"

    with sqlite3.connect(DATABASE_PATH) as source_connection:
        with sqlite3.connect(backup_path) as backup_connection:
            source_connection.backup(backup_connection)

    return backup_path


def main():
    backup_path = create_database_backup()
    print(f"Backup created: {backup_path}")


if __name__ == "__main__":
    main()
