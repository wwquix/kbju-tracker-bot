import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from backend.database.db import get_connection, init_db


def main():
    init_db()
    with get_connection() as connection:
        fake_users = connection.execute(
            """
            SELECT id
            FROM users
            WHERE telegram_user_id = ?
               OR username = ?
               OR (first_name = ? AND username = ?)
            """,
            ("fake_user_001", "fake_user", "Test", "fake_user"),
        ).fetchall()
        fake_user_ids = [row["id"] for row in fake_users]

        if not fake_user_ids:
            print("No known fake test users found.")
            return

        placeholders = ",".join("?" for _ in fake_user_ids)
        workout_sessions = connection.execute(
            f"""
            SELECT id
            FROM workout_sessions
            WHERE user_id IN ({placeholders})
               OR (notes = ? AND raw_text LIKE ?)
            """,
            (*fake_user_ids, "Push workout.", "%Bench press%"),
        ).fetchall()
        workout_session_ids = [row["id"] for row in workout_sessions]

        deleted_sets = 0
        deleted_sessions = 0
        if workout_session_ids:
            session_placeholders = ",".join("?" for _ in workout_session_ids)
            deleted_sets = connection.execute(
                f"DELETE FROM exercise_sets WHERE session_id IN ({session_placeholders})",
                workout_session_ids,
            ).rowcount
            deleted_sessions = connection.execute(
                f"DELETE FROM workout_sessions WHERE id IN ({session_placeholders})",
                workout_session_ids,
            ).rowcount

        deleted_daily_logs = connection.execute(
            f"DELETE FROM daily_logs WHERE user_id IN ({placeholders})",
            fake_user_ids,
        ).rowcount
        deleted_exercises = connection.execute(
            f"DELETE FROM exercises WHERE user_id IN ({placeholders})",
            fake_user_ids,
        ).rowcount
        deleted_users = connection.execute(
            f"DELETE FROM users WHERE id IN ({placeholders})",
            fake_user_ids,
        ).rowcount

    print("Cleanup completed for strict fake test data only.")
    print(f"Deleted users: {deleted_users}")
    print(f"Deleted daily logs: {deleted_daily_logs}")
    print(f"Deleted workout sessions: {deleted_sessions}")
    print(f"Deleted exercise sets: {deleted_sets}")
    print(f"Deleted exercises: {deleted_exercises}")


if __name__ == "__main__":
    main()
