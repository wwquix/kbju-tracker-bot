import csv
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from backend.config import DATABASE_PATH
from backend.database.db import get_connection, init_db


TABLES = [
    "users",
    "daily_logs",
    "workout_sessions",
    "exercises",
    "exercise_sets",
]

SELECT_STATEMENTS = {
    "users": "SELECT * FROM users",
    "daily_logs": "SELECT * FROM daily_logs",
    "workout_sessions": "SELECT * FROM workout_sessions",
    "exercises": "SELECT * FROM exercises",
    "exercise_sets": "SELECT * FROM exercise_sets",
}

COLUMN_STATEMENTS = {
    "users": "PRAGMA table_info(users)",
    "daily_logs": "PRAGMA table_info(daily_logs)",
    "workout_sessions": "PRAGMA table_info(workout_sessions)",
    "exercises": "PRAGMA table_info(exercises)",
    "exercise_sets": "PRAGMA table_info(exercise_sets)",
}


def export_table(connection, table_name, export_dir):
    rows = connection.execute(SELECT_STATEMENTS[table_name]).fetchall()
    csv_path = export_dir / f"{table_name}.csv"

    if rows:
        fieldnames = rows[0].keys()
    else:
        columns = connection.execute(COLUMN_STATEMENTS[table_name]).fetchall()
        fieldnames = [column["name"] for column in columns]

    with csv_path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(dict(row))

    return csv_path


def export_database_to_csv():
    init_db()

    export_dir = DATABASE_PATH.parent / "exports"
    export_dir.mkdir(parents=True, exist_ok=True)

    with get_connection() as connection:
        exported_files = [
            export_table(connection, table_name, export_dir)
            for table_name in TABLES
        ]

    return export_dir, exported_files


def main():
    _, exported_files = export_database_to_csv()
    print("CSV export completed:")
    for path in exported_files:
        print(path)


if __name__ == "__main__":
    main()
