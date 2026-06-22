import csv
import sys
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.utils import get_column_letter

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

SHEET_NAMES = {
    "users": "Users",
    "daily_logs": "Daily Logs",
    "workout_sessions": "Workout Sessions",
    "exercises": "Exercises",
    "exercise_sets": "Exercise Sets",
}

TEXT_COLUMNS = {"telegram_user_id"}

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


def _get_fieldnames(connection, table_name, rows):
    if rows:
        return rows[0].keys()
    columns = connection.execute(COLUMN_STATEMENTS[table_name]).fetchall()
    return [column["name"] for column in columns]


def _csv_value(fieldname, value):
    if value is None:
        return ""
    if fieldname in TEXT_COLUMNS:
        return f"\t{value}"
    return value


def _xlsx_value(fieldname, value):
    if value is None:
        return None
    if fieldname in TEXT_COLUMNS:
        return str(value)
    return value


def _read_table(connection, table_name):
    rows = connection.execute(SELECT_STATEMENTS[table_name]).fetchall()
    fieldnames = list(_get_fieldnames(connection, table_name, rows))
    return fieldnames, [dict(row) for row in rows]


def export_table_to_csv(fieldnames, rows, table_name, export_dir):
    csv_path = export_dir / f"{table_name}.csv"
    with csv_path.open("w", newline="", encoding="utf-8-sig") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    fieldname: _csv_value(fieldname, row.get(fieldname))
                    for fieldname in fieldnames
                }
            )
    return csv_path


def _autosize_columns(worksheet):
    for column_cells in worksheet.columns:
        max_length = 0
        column_letter = get_column_letter(column_cells[0].column)
        for cell in column_cells:
            value = "" if cell.value is None else str(cell.value)
            max_length = max(max_length, len(value))
        worksheet.column_dimensions[column_letter].width = min(max(max_length + 2, 10), 42)


def export_tables_to_xlsx(tables_data, export_dir):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    xlsx_path = export_dir / f"kbju_export_{timestamp}.xlsx"

    workbook = Workbook()
    default_sheet = workbook.active
    workbook.remove(default_sheet)

    for table_name in TABLES:
        fieldnames, rows = tables_data[table_name]
        worksheet = workbook.create_sheet(SHEET_NAMES[table_name])
        worksheet.append(fieldnames)
        worksheet.freeze_panes = "A2"
        for row in rows:
            worksheet.append(
                [
                    _xlsx_value(fieldname, row.get(fieldname))
                    for fieldname in fieldnames
                ]
            )
        for index, fieldname in enumerate(fieldnames, start=1):
            if fieldname in TEXT_COLUMNS:
                column_letter = get_column_letter(index)
                for cell in worksheet[column_letter]:
                    cell.number_format = "@"
        _autosize_columns(worksheet)

    workbook.save(xlsx_path)
    return xlsx_path


def export_database_to_csv():
    init_db()

    export_dir = DATABASE_PATH.parent / "exports"
    export_dir.mkdir(parents=True, exist_ok=True)

    with get_connection() as connection:
        tables_data = {
            table_name: _read_table(connection, table_name)
            for table_name in TABLES
        }

    exported_files = [
        export_table_to_csv(fieldnames, rows, table_name, export_dir)
        for table_name, (fieldnames, rows) in tables_data.items()
    ]
    xlsx_path = export_tables_to_xlsx(tables_data, export_dir)

    return export_dir, exported_files, xlsx_path


def main():
    _, exported_files, xlsx_path = export_database_to_csv()
    print("CSV export completed:")
    for path in exported_files:
        print(path)
    print("XLSX export completed:")
    print(xlsx_path)


if __name__ == "__main__":
    main()
