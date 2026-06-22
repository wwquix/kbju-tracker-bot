import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from backend.database.db import init_db


def main():
    db_path = init_db()
    print(f"Database initialized successfully: {db_path}")


if __name__ == "__main__":
    main()
