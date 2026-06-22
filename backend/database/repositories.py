from datetime import datetime, timezone

from backend.database.db import get_connection


def utc_now_text():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def row_to_dict(row):
    return dict(row) if row else None


def create_user(telegram_user_id=None, username=None, first_name=None):
    created_at = utc_now_text()

    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO users (telegram_user_id, username, first_name, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (telegram_user_id, username, first_name, created_at),
        )
        return cursor.lastrowid


def get_user_by_telegram_id(telegram_user_id):
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT *
            FROM users
            WHERE telegram_user_id = ?
            """,
            (telegram_user_id,),
        ).fetchone()
        return row_to_dict(row)


def upsert_daily_log(user_id, date, data):
    now = utc_now_text()

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO daily_logs (
                user_id, date, calories, protein, fat, carbs, body_weight,
                mood, sleep_hours, notes, raw_text, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id, date) DO UPDATE SET
                calories = excluded.calories,
                protein = excluded.protein,
                fat = excluded.fat,
                carbs = excluded.carbs,
                body_weight = excluded.body_weight,
                mood = excluded.mood,
                sleep_hours = excluded.sleep_hours,
                notes = excluded.notes,
                raw_text = excluded.raw_text,
                updated_at = excluded.updated_at
            """,
            (
                user_id,
                date,
                data.get("calories"),
                data.get("protein"),
                data.get("fat"),
                data.get("carbs"),
                data.get("body_weight"),
                data.get("mood"),
                data.get("sleep_hours"),
                data.get("notes"),
                data.get("raw_text"),
                now,
                now,
            ),
        )


def get_daily_log(user_id, date):
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT *
            FROM daily_logs
            WHERE user_id = ? AND date = ?
            """,
            (user_id, date),
        ).fetchone()
        return row_to_dict(row)


def get_last_daily_logs(user_id, limit=7):
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT *
            FROM daily_logs
            WHERE user_id = ?
            ORDER BY date DESC
            LIMIT ?
            """,
            (user_id, limit),
        ).fetchall()
        return [dict(row) for row in rows]


def create_workout_session(user_id, date, notes=None, energy=None, raw_text=None):
    created_at = utc_now_text()

    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO workout_sessions (
                user_id, date, notes, energy, raw_text, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (user_id, date, notes, energy, raw_text, created_at),
        )
        return cursor.lastrowid


def create_exercise_if_missing(
    user_id,
    name,
    normalized_name=None,
    category=None,
    target_sets=3,
    min_reps=8,
    max_reps=12,
    weight_step=2.5,
):
    normalized_name = normalized_name or name.strip().lower()
    created_at = utc_now_text()

    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT *
            FROM exercises
            WHERE user_id IS ? AND normalized_name = ?
            """,
            (user_id, normalized_name),
        ).fetchone()

        if row:
            return row["id"]

        cursor = connection.execute(
            """
            INSERT INTO exercises (
                user_id, name, normalized_name, category, target_sets,
                min_reps, max_reps, weight_step, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                name,
                normalized_name,
                category,
                target_sets,
                min_reps,
                max_reps,
                weight_step,
                created_at,
            ),
        )
        return cursor.lastrowid


def add_exercise_set(
    session_id,
    exercise_id,
    set_number,
    weight,
    reps,
    rir=None,
    rpe=None,
    technique=None,
    pain=None,
):
    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO exercise_sets (
                session_id, exercise_id, set_number, weight, reps,
                rir, rpe, technique, pain
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                session_id,
                exercise_id,
                set_number,
                weight,
                reps,
                rir,
                rpe,
                technique,
                pain,
            ),
        )
        return cursor.lastrowid


def get_recent_workouts(user_id, limit=5):
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                ws.id AS session_id,
                ws.date,
                ws.notes,
                ws.energy,
                e.name AS exercise_name,
                es.set_number,
                es.weight,
                es.reps,
                es.rir,
                es.rpe,
                es.technique,
                es.pain
            FROM workout_sessions ws
            LEFT JOIN exercise_sets es ON es.session_id = ws.id
            LEFT JOIN exercises e ON e.id = es.exercise_id
            WHERE ws.user_id = ?
            ORDER BY ws.date DESC, ws.id DESC, es.set_number ASC
            LIMIT ?
            """,
            (user_id, limit),
        ).fetchall()
        return [dict(row) for row in rows]


def get_workout_rows_by_date(user_id, date):
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                ws.id AS session_id,
                ws.date,
                ws.notes,
                ws.raw_text,
                e.name AS exercise_name,
                e.normalized_name,
                es.set_number,
                es.weight,
                es.reps
            FROM workout_sessions ws
            LEFT JOIN exercise_sets es ON es.session_id = ws.id
            LEFT JOIN exercises e ON e.id = es.exercise_id
            WHERE ws.user_id = ? AND ws.date = ?
            ORDER BY ws.id DESC, es.id ASC
            """,
            (user_id, date),
        ).fetchall()
        return [dict(row) for row in rows]


def get_recent_workout_session_rows(user_id, limit=5):
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                ws.id AS session_id,
                ws.date,
                ws.notes,
                ws.raw_text,
                e.name AS exercise_name,
                e.normalized_name,
                es.set_number,
                es.weight,
                es.reps
            FROM (
                SELECT *
                FROM workout_sessions
                WHERE user_id = ?
                ORDER BY date DESC, id DESC
                LIMIT ?
            ) ws
            LEFT JOIN exercise_sets es ON es.session_id = ws.id
            LEFT JOIN exercises e ON e.id = es.exercise_id
            ORDER BY ws.date DESC, ws.id DESC, es.id ASC
            """,
            (user_id, limit),
        ).fetchall()
        return [dict(row) for row in rows]


def get_recent_exercises_for_user(user_id, limit=10):
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                e.id,
                e.name,
                e.normalized_name,
                e.target_sets,
                e.min_reps,
                e.max_reps,
                e.weight_step,
                MAX(ws.date || ':' || printf('%010d', ws.id)) AS last_seen
            FROM exercises e
            JOIN exercise_sets es ON es.exercise_id = e.id
            JOIN workout_sessions ws ON ws.id = es.session_id
            WHERE ws.user_id = ?
            GROUP BY e.id
            ORDER BY last_seen DESC
            LIMIT ?
            """,
            (user_id, limit),
        ).fetchall()
        return [dict(row) for row in rows]


def get_last_sets_for_exercise(user_id, exercise_id):
    with get_connection() as connection:
        session_row = connection.execute(
            """
            SELECT ws.id
            FROM workout_sessions ws
            JOIN exercise_sets es ON es.session_id = ws.id
            WHERE ws.user_id = ? AND es.exercise_id = ?
            ORDER BY ws.date DESC, ws.id DESC
            LIMIT 1
            """,
            (user_id, exercise_id),
        ).fetchone()
        if not session_row:
            return []

        rows = connection.execute(
            """
            SELECT
                es.set_number,
                es.weight,
                es.reps,
                es.rir,
                es.rpe,
                es.technique,
                es.pain
            FROM exercise_sets es
            WHERE es.session_id = ? AND es.exercise_id = ?
            ORDER BY es.set_number ASC, es.id ASC
            """,
            (session_row["id"], exercise_id),
        ).fetchall()
        return [dict(row) for row in rows]


def get_recent_sets_for_exercise(user_id, exercise_id, limit_sessions=3):
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                ws.id AS session_id,
                ws.date,
                es.set_number,
                es.weight,
                es.reps,
                es.rir,
                es.rpe,
                es.technique,
                es.pain
            FROM (
                SELECT DISTINCT ws.id, ws.date
                FROM workout_sessions ws
                JOIN exercise_sets es ON es.session_id = ws.id
                WHERE ws.user_id = ? AND es.exercise_id = ?
                ORDER BY ws.date DESC, ws.id DESC
                LIMIT ?
            ) ws
            JOIN exercise_sets es ON es.session_id = ws.id
            WHERE es.exercise_id = ?
            ORDER BY ws.date DESC, ws.id DESC, es.set_number ASC, es.id ASC
            """,
            (user_id, exercise_id, limit_sessions, exercise_id),
        ).fetchall()
        return [dict(row) for row in rows]


def get_latest_user_activity(user_id):
    with get_connection() as connection:
        daily_row = connection.execute(
            """
            SELECT id, date, created_at, updated_at
            FROM daily_logs
            WHERE user_id = ?
            ORDER BY datetime(COALESCE(updated_at, created_at)) DESC, id DESC
            LIMIT 1
            """,
            (user_id,),
        ).fetchone()
        workout_row = connection.execute(
            """
            SELECT id, date, created_at
            FROM workout_sessions
            WHERE user_id = ?
            ORDER BY datetime(created_at) DESC, id DESC
            LIMIT 1
            """,
            (user_id,),
        ).fetchone()

    candidates = []
    if daily_row:
        daily = dict(daily_row)
        candidates.append(
            {
                "type": "daily_log",
                "id": daily["id"],
                "date": daily["date"],
                "timestamp": daily.get("updated_at") or daily.get("created_at"),
            }
        )
    if workout_row:
        workout = dict(workout_row)
        candidates.append(
            {
                "type": "workout_session",
                "id": workout["id"],
                "date": workout["date"],
                "timestamp": workout.get("created_at"),
            }
        )
    if not candidates:
        return None

    return sorted(candidates, key=lambda item: (item["timestamp"] or "", item["id"]), reverse=True)[0]


def delete_daily_log(user_id, daily_log_id):
    with get_connection() as connection:
        cursor = connection.execute(
            """
            DELETE FROM daily_logs
            WHERE user_id = ? AND id = ?
            """,
            (user_id, daily_log_id),
        )
        return cursor.rowcount


def delete_exercise_sets_for_session(session_id):
    with get_connection() as connection:
        cursor = connection.execute(
            """
            DELETE FROM exercise_sets
            WHERE session_id = ?
            """,
            (session_id,),
        )
        return cursor.rowcount


def delete_workout_session(user_id, session_id):
    with get_connection() as connection:
        connection.execute(
            """
            DELETE FROM exercise_sets
            WHERE session_id IN (
                SELECT id FROM workout_sessions WHERE user_id = ? AND id = ?
            )
            """,
            (user_id, session_id),
        )
        cursor = connection.execute(
            """
            DELETE FROM workout_sessions
            WHERE user_id = ? AND id = ?
            """,
            (user_id, session_id),
        )
        return cursor.rowcount
