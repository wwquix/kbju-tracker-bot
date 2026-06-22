import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
TEST_DATABASE_PATH = BASE_DIR / "data" / "test_kbju.db"

if TEST_DATABASE_PATH.exists():
    TEST_DATABASE_PATH.unlink()

os.environ["DATABASE_PATH"] = str(TEST_DATABASE_PATH)

sys.path.append(str(BASE_DIR))

from backend.database.db import init_db
from backend.database.repositories import (
    add_exercise_set,
    create_exercise_if_missing,
    create_user,
    create_workout_session,
    get_daily_log,
    get_last_daily_logs,
    get_recent_workouts,
    get_user_by_telegram_id,
    upsert_daily_log,
)
from backend.services.progression_service import recommend_next_for_exercise
from backend.services.report_service import calculate_week_summary
from backend.services.validation_service import validate_daily_log


def main():
    init_db()

    telegram_user_id = "fake_user_001"
    user = get_user_by_telegram_id(telegram_user_id)
    if user:
        user_id = user["id"]
    else:
        user_id = create_user(
            telegram_user_id=telegram_user_id,
            username="fake_user",
            first_name="Test",
        )

    daily_log = {
        "calories": 2500,
        "protein": 170.0,
        "fat": 80.0,
        "carbs": 260.0,
        "body_weight": 82.4,
        "mood": "good",
        "sleep_hours": 7.5,
        "notes": "Normal training day.",
        "raw_text": "2500 kcal, P170 F80 C260, weight 82.4",
    }
    validation = validate_daily_log(daily_log)
    upsert_daily_log(user_id, "2026-06-22", daily_log)

    session_id = create_workout_session(
        user_id=user_id,
        date="2026-06-22",
        notes="Push workout.",
        energy="good",
        raw_text="Bench press 80x12, 80x12, 80x12",
    )
    exercise_id = create_exercise_if_missing(
        user_id=user_id,
        name="Bench Press",
        category="chest",
        target_sets=3,
        min_reps=8,
        max_reps=12,
        weight_step=2.5,
    )

    sets = [
        {"set_number": 1, "weight": 80.0, "reps": 12},
        {"set_number": 2, "weight": 80.0, "reps": 12},
        {"set_number": 3, "weight": 80.0, "reps": 12},
    ]
    for item in sets:
        add_exercise_set(
            session_id=session_id,
            exercise_id=exercise_id,
            set_number=item["set_number"],
            weight=item["weight"],
            reps=item["reps"],
        )

    stored_user = get_user_by_telegram_id(telegram_user_id)
    stored_daily_log = get_daily_log(user_id, "2026-06-22")
    last_daily_logs = get_last_daily_logs(user_id, limit=7)
    recent_workouts = get_recent_workouts(user_id, limit=10)
    week_summary = calculate_week_summary(last_daily_logs)
    progression = recommend_next_for_exercise(
        {"target_sets": 3, "max_reps": 12, "weight_step": 2.5},
        sets,
    )

    print("Database test completed.")
    print()
    print("User:")
    print(stored_user)
    print()
    print("Daily log:")
    print(stored_daily_log)
    print()
    print("Validation:")
    print(validation)
    print()
    print("Recent workouts:")
    for row in recent_workouts:
        print(row)
    print()
    print("Week summary:")
    print(week_summary)
    print()
    print("Progression recommendation:")
    print(progression)


if __name__ == "__main__":
    main()
