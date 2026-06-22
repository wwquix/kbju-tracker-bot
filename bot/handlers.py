import logging
import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from telegram import Update
from telegram.ext import ContextTypes

from backend.config import ALLOWED_TELEGRAM_USER_IDS, APP_TIMEZONE, DATABASE_PATH
from backend.database.repositories import (
    add_exercise_set,
    create_user,
    create_exercise_if_missing,
    create_workout_session,
    delete_daily_log,
    get_daily_log,
    get_last_daily_logs,
    get_last_sets_for_exercise,
    get_latest_user_activity,
    get_recent_exercises_for_user,
    get_recent_workout_session_rows,
    get_workout_rows_by_date,
    get_user_by_telegram_id,
    delete_workout_session,
    upsert_daily_log,
)
from backend.services.parser_service import parse_daily_text
from backend.services.progression_service import recommend_next_for_exercise
from backend.services.report_service import calculate_week_summary
from backend.services.validation_service import validate_daily_log
from backend.services.workout_parser_service import parse_workout_text
from bot.keyboards import main_keyboard
from bot.messages import (
    ACCESS_DENIED,
    ADD_FORMAT_TEXT,
    DATABASE_NOT_READY_TEXT,
    HELP_TEXT,
    INCOMPLETE_KBJU_TEXT,
    PARSE_FAILED_TEXT,
    START_TEXT,
)
from scripts.backup_db import create_database_backup
from scripts.export_csv import export_database_to_csv


logger = logging.getLogger(__name__)


def _telegram_user_id(update):
    return str(update.effective_user.id)


def _is_allowed(update):
    if not ALLOWED_TELEGRAM_USER_IDS:
        return True
    return _telegram_user_id(update) in ALLOWED_TELEGRAM_USER_IDS


async def _deny_if_needed(update):
    if _is_allowed(update):
        return False
    logger.warning("Access denied for telegram_user_id=%s", _telegram_user_id(update))
    await update.message.reply_text(ACCESS_DENIED)
    return True


def _today_text():
    try:
        timezone = ZoneInfo(APP_TIMEZONE)
    except ZoneInfoNotFoundError:
        logger.warning("Invalid APP_TIMEZONE=%s. Falling back to UTC.", APP_TIMEZONE)
        timezone = ZoneInfo("UTC")
    return datetime.now(timezone).date().isoformat()


def _format_number(value, suffix="", digits=1):
    if value is None:
        return "-"
    if isinstance(value, int) or float(value).is_integer():
        return f"{int(value)}{suffix}"
    return f"{value:.{digits}f}{suffix}"


def _format_daily_log(log):
    parts = [
        f"{log['date']}: "
        f"{_format_number(log.get('calories'))} kcal, "
        f"P {_format_number(log.get('protein'), 'g')}, "
        f"F {_format_number(log.get('fat'), 'g')}, "
        f"C {_format_number(log.get('carbs'), 'g')}, "
        f"W {_format_number(log.get('body_weight'), ' kg')}"
    ]
    if log.get("sleep_hours") is not None:
        parts.append(f", sleep {_format_number(log.get('sleep_hours'), 'h')}")
    if log.get("mood"):
        parts.append(f", mood {log['mood']}")
    if log.get("notes"):
        parts.append(f"\nNotes: {log['notes']}")
    return "".join(parts)


def _format_set(row_or_set):
    weight = row_or_set.get("weight")
    reps = row_or_set.get("reps")
    if weight is None or float(weight) == 0:
        return f"{int(reps)} reps"
    return f"{_format_number(float(weight))}×{int(reps)}"


def _group_workout_rows(rows):
    sessions = []
    session_lookup = {}
    for row in rows:
        session_id = row["session_id"]
        if session_id not in session_lookup:
            session_lookup[session_id] = {
                "session_id": session_id,
                "date": row["date"],
                "exercises": {},
            }
            sessions.append(session_lookup[session_id])
        if not row.get("exercise_name"):
            continue
        exercises = session_lookup[session_id]["exercises"]
        exercise_key = row["exercise_name"]
        exercises.setdefault(exercise_key, []).append(row)
    return sessions


def _format_workout_exercises(exercises):
    lines = []
    for exercise in exercises:
        sets_text = ", ".join(_format_set(item) for item in exercise["sets"])
        lines.append(f"{exercise['name']}: {sets_text}")
    return lines


def _format_workout_rows(rows, include_dates=False):
    sessions = _group_workout_rows(rows)
    lines = []
    for session in sessions:
        if include_dates:
            lines.append(f"{session['date']}:")
        for exercise_name, sets in session["exercises"].items():
            sets_text = ", ".join(_format_set(item) for item in sets)
            lines.append(f"{exercise_name}: {sets_text}")
    return lines


def _format_weight_for_next(weight):
    if weight is None:
        return "-"
    if float(weight) == 0:
        return "bodyweight"
    return f"{_format_number(float(weight), ' kg')}"


def _format_last_sets_for_next(recommendation):
    weight = recommendation.get("last_weight")
    reps = [
        value
        for value in str(recommendation.get("last_reps_text") or "").split("/")
        if value
    ]
    if not reps:
        return "-"
    if weight is None or float(weight) == 0:
        return ", ".join(f"{rep} reps" for rep in reps)
    return ", ".join(f"{_format_number(float(weight))}×{rep}" for rep in reps)


def _format_recommendation(recommendation):
    return [
        recommendation.get("exercise_name") or recommendation.get("normalized_name") or "Exercise",
        f"Last: {_format_last_sets_for_next(recommendation)}",
        f"Next: {_format_weight_for_next(recommendation.get('recommended_weight'))}",
        f"Target: {recommendation.get('target_reps_text') or '-'}",
        f"Reason: {recommendation.get('reason') or '-'}",
    ]


def _parse_add_args(args):
    if len(args) != 5:
        raise ValueError("wrong_argument_count")

    normalized = [item.replace(",", ".") for item in args]
    calories = int(normalized[0])
    return {
        "calories": calories,
        "protein": float(normalized[1]),
        "fat": float(normalized[2]),
        "carbs": float(normalized[3]),
        "body_weight": float(normalized[4]),
    }


def _has_useful_daily_fields(data):
    useful_keys = (
        "calories",
        "protein",
        "fat",
        "carbs",
        "body_weight",
        "sleep_hours",
        "mood",
    )
    return any(data.get(key) is not None for key in useful_keys)


def _merge_with_existing_log(data, existing_log):
    if not existing_log:
        return data

    merged_data = dict(data)
    for key in (
        "calories",
        "protein",
        "fat",
        "carbs",
        "body_weight",
        "sleep_hours",
        "mood",
    ):
        if merged_data.get(key) is None:
            merged_data[key] = existing_log.get(key)
    return merged_data


def _save_workout(user_id, date, workout_data):
    session_id = create_workout_session(
        user_id=user_id,
        date=date,
        notes=workout_data.get("notes"),
        raw_text=workout_data.get("raw_text"),
    )
    for exercise in workout_data["exercises"]:
        exercise_id = create_exercise_if_missing(
            user_id=user_id,
            name=exercise["name"],
            normalized_name=exercise["normalized_name"],
        )
        for item in exercise["sets"]:
            add_exercise_set(
                session_id=session_id,
                exercise_id=exercise_id,
                set_number=item["set_number"],
                weight=item["weight"],
                reps=item["reps"],
            )
    return session_id


def _get_or_create_user(update):
    telegram_user = update.effective_user
    telegram_id = str(telegram_user.id)
    user = get_user_by_telegram_id(telegram_id)
    if user:
        return user

    user_id = create_user(
        telegram_user_id=telegram_id,
        username=telegram_user.username,
        first_name=telegram_user.first_name,
    )
    return {
        "id": user_id,
        "telegram_user_id": telegram_id,
        "username": telegram_user.username,
        "first_name": telegram_user.first_name,
    }


def _is_database_error(error):
    message = str(error).lower()
    return "no such table" in message or "unable to open database file" in message


async def _handle_error(update, error):
    if isinstance(error, sqlite3.Error) and _is_database_error(error):
        await update.message.reply_text(DATABASE_NOT_READY_TEXT)
        return

    logger.exception("Command failed: %s", error)
    await update.message.reply_text("Something went wrong. Check logs/app.log for details.")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if await _deny_if_needed(update):
        return

    try:
        logger.info("Command /start from telegram_user_id=%s", _telegram_user_id(update))
        _get_or_create_user(update)
        await update.message.reply_text(START_TEXT, reply_markup=main_keyboard())
    except Exception as error:
        await _handle_error(update, error)


async def whoami(update: Update, context: ContextTypes.DEFAULT_TYPE):
    logger.info("Command /whoami from telegram_user_id=%s", _telegram_user_id(update))
    await update.message.reply_text(f"Your Telegram user ID: {_telegram_user_id(update)}")


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if await _deny_if_needed(update):
        return
    logger.info("Command /help from telegram_user_id=%s", _telegram_user_id(update))
    await update.message.reply_text(HELP_TEXT, reply_markup=main_keyboard())


async def add(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if await _deny_if_needed(update):
        return

    try:
        data = _parse_add_args(context.args)
    except (ValueError, TypeError):
        await update.message.reply_text(ADD_FORMAT_TEXT)
        return

    try:
        logger.info("Command /add from telegram_user_id=%s", _telegram_user_id(update))
        user = _get_or_create_user(update)
        data["raw_text"] = update.message.text
        validation = validate_daily_log(data)
        today = _today_text()

        upsert_daily_log(user["id"], today, data)
        saved_log = get_daily_log(user["id"], today)
        logger.info(
            "Saved daily log for telegram_user_id=%s date=%s calories=%s",
            _telegram_user_id(update),
            today,
            data["calories"],
        )

        lines = ["Saved today's KBJU:", _format_daily_log(saved_log)]
        warnings = validation.get("warnings", [])
        if warnings:
            lines.append("")
            lines.append("Warnings:")
            lines.extend(f"- {warning}" for warning in warnings)

        await update.message.reply_text("\n".join(lines))
    except Exception as error:
        await _handle_error(update, error)


async def daily_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if await _deny_if_needed(update):
        return

    parse_result = parse_daily_text(update.message.text)
    parsed_data = parse_result["data"]
    workout_data = parse_workout_text(update.message.text)
    has_daily_log = _has_useful_daily_fields(parsed_data)
    has_workout = workout_data["has_workout"]
    if not has_daily_log and not has_workout:
        await update.message.reply_text(PARSE_FAILED_TEXT)
        return
    if "incomplete_kbju" in parse_result["errors"]:
        await update.message.reply_text(INCOMPLETE_KBJU_TEXT)
        return

    try:
        user = _get_or_create_user(update)
        today = _today_text()
        lines = []

        if has_daily_log:
            logger.info("Free-text daily log from telegram_user_id=%s", _telegram_user_id(update))
            existing_log = get_daily_log(user["id"], today)
            parsed_data = _merge_with_existing_log(parsed_data, existing_log)
            validation = validate_daily_log(parsed_data)

            upsert_daily_log(user["id"], today, parsed_data)
            saved_log = get_daily_log(user["id"], today)
            logger.info(
                "Saved parsed daily log for telegram_user_id=%s date=%s fields=%s",
                _telegram_user_id(update),
                today,
                ",".join(key for key, value in parsed_data.items() if value is not None and key != "raw_text"),
            )

            lines.extend(["Saved daily log:", _format_daily_log(saved_log)])
            warnings = validation.get("warnings", [])
            if warnings:
                lines.append("")
                lines.append("Warnings:")
                lines.extend(f"- {warning}" for warning in warnings)

        if has_workout:
            _save_workout(user["id"], today, workout_data)
            logger.info(
                "Saved workout for telegram_user_id=%s date=%s exercises=%s",
                _telegram_user_id(update),
                today,
                ",".join(exercise["normalized_name"] for exercise in workout_data["exercises"]),
            )
            if lines:
                lines.append("")
            lines.append("Saved workout:")
            lines.extend(_format_workout_exercises(workout_data["exercises"]))

        await update.message.reply_text("\n".join(lines))
    except Exception as error:
        await _handle_error(update, error)


async def today(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if await _deny_if_needed(update):
        return

    try:
        logger.info("Command /today from telegram_user_id=%s", _telegram_user_id(update))
        user = _get_or_create_user(update)
        today_text = _today_text()
        log = get_daily_log(user["id"], today_text)
        workout_rows = get_workout_rows_by_date(user["id"], today_text)
        if not log and not workout_rows:
            await update.message.reply_text("No entry for today yet.")
            return
        lines = ["Today:"]
        if log:
            lines.append(_format_daily_log(log))
        if workout_rows:
            if log:
                lines.append("")
            lines.append("Workout:")
            lines.extend(_format_workout_rows(workout_rows))
        await update.message.reply_text("\n".join(lines))
    except Exception as error:
        await _handle_error(update, error)


async def history(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if await _deny_if_needed(update):
        return

    try:
        logger.info("Command /history from telegram_user_id=%s", _telegram_user_id(update))
        user = _get_or_create_user(update)
        logs = get_last_daily_logs(user["id"], limit=7)
        if not logs:
            await update.message.reply_text("No daily logs yet.")
            return

        lines = ["Last 7 logs:"]
        lines.extend(_format_daily_log(log) for log in logs)
        await update.message.reply_text("\n".join(lines))
    except Exception as error:
        await _handle_error(update, error)


async def week(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if await _deny_if_needed(update):
        return

    try:
        logger.info("Command /week from telegram_user_id=%s", _telegram_user_id(update))
        user = _get_or_create_user(update)
        logs = get_last_daily_logs(user["id"], limit=7)
        if not logs:
            await update.message.reply_text("No logs yet. Add one with /add first.")
            return

        summary = calculate_week_summary(logs)
        lines = [
            "Weekly summary:",
            f"Average calories: {_format_number(summary['average_calories'])} kcal",
            f"Average protein: {_format_number(summary['average_protein'], 'g')}",
            f"Average fat: {_format_number(summary['average_fat'], 'g')}",
            f"Average carbs: {_format_number(summary['average_carbs'], 'g')}",
            f"Average body weight: {_format_number(summary['average_body_weight'], ' kg')}",
            f"Body weight change: {_format_number(summary['body_weight_change'], ' kg')}",
        ]
        await update.message.reply_text("\n".join(lines))
    except Exception as error:
        await _handle_error(update, error)


async def workouts(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if await _deny_if_needed(update):
        return

    try:
        logger.info("Command /workouts from telegram_user_id=%s", _telegram_user_id(update))
        user = _get_or_create_user(update)
        rows = get_recent_workout_session_rows(user["id"], limit=5)
        if not rows:
            await update.message.reply_text("No workouts yet.")
            return
        lines = ["Last workouts:"]
        lines.extend(_format_workout_rows(rows, include_dates=True))
        await update.message.reply_text("\n".join(lines))
    except Exception as error:
        await _handle_error(update, error)


async def next_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if await _deny_if_needed(update):
        return

    try:
        logger.info("Command /next from telegram_user_id=%s", _telegram_user_id(update))
        user = _get_or_create_user(update)
        exercises = get_recent_exercises_for_user(user["id"], limit=10)
        if not exercises:
            await update.message.reply_text(
                "No workout data yet. Send something like: жим 50x10 50x9 50x8"
            )
            return

        lines = ["Next workout recommendations:"]
        for exercise in exercises:
            recent_sets = get_last_sets_for_exercise(user["id"], exercise["id"])
            recommendation = recommend_next_for_exercise(
                {
                    "exercise_name": exercise["name"],
                    "normalized_name": exercise["normalized_name"],
                    "target_sets": exercise.get("target_sets"),
                    "min_reps": exercise.get("min_reps"),
                    "max_reps": exercise.get("max_reps"),
                    "weight_step": exercise.get("weight_step"),
                },
                recent_sets,
            )
            lines.append("")
            lines.extend(_format_recommendation(recommendation))

        await update.message.reply_text("\n".join(lines))
    except Exception as error:
        await _handle_error(update, error)


async def undo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if await _deny_if_needed(update):
        return

    try:
        logger.info("Command /undo from telegram_user_id=%s", _telegram_user_id(update))
        user = _get_or_create_user(update)
        latest_activity = get_latest_user_activity(user["id"])
        if not latest_activity:
            await update.message.reply_text("Nothing to undo.")
            return

        if latest_activity["type"] == "workout_session":
            deleted_count = delete_workout_session(user["id"], latest_activity["id"])
            if deleted_count:
                await update.message.reply_text(
                    f"Deleted latest workout from {latest_activity['date']}."
                )
                return
        if latest_activity["type"] == "daily_log":
            deleted_count = delete_daily_log(user["id"], latest_activity["id"])
            if deleted_count:
                await update.message.reply_text(
                    f"Deleted latest daily log from {latest_activity['date']}."
                )
                return

        await update.message.reply_text("Nothing to undo.")
    except Exception as error:
        await _handle_error(update, error)


async def backup(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if await _deny_if_needed(update):
        return

    try:
        logger.info("Command /backup from telegram_user_id=%s", _telegram_user_id(update))
        if not DATABASE_PATH.exists():
            await update.message.reply_text(DATABASE_NOT_READY_TEXT)
            return
        backup_path = create_database_backup()
        await update.message.reply_text("Backup created. Sending file...")
        try:
            with backup_path.open("rb") as backup_file:
                await update.message.reply_document(
                    document=backup_file,
                    filename=backup_path.name,
                    caption="SQLite database backup",
                )
        except Exception as send_error:
            logger.exception("Failed to send backup file: %s", send_error)
            await update.message.reply_text(f"Backup created locally:\n{backup_path}")
    except Exception as error:
        await _handle_error(update, error)


async def export(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if await _deny_if_needed(update):
        return

    try:
        logger.info("Command /export from telegram_user_id=%s", _telegram_user_id(update))
        if not DATABASE_PATH.exists():
            await update.message.reply_text(DATABASE_NOT_READY_TEXT)
            return
        export_dir, exported_files, xlsx_path = export_database_to_csv()
        safe_files = [
            path
            for path in exported_files
            if path.exists() and path.parent == export_dir and path.suffix.lower() == ".csv"
        ]
        if not xlsx_path.exists():
            await update.message.reply_text("Excel export failed: no XLSX file was generated.")
            return
        if not safe_files:
            await update.message.reply_text("CSV export failed: no files were generated.")
            return

        await update.message.reply_text("Export completed. Sending Excel report...")
        try:
            with xlsx_path.open("rb") as xlsx_file:
                await update.message.reply_document(
                    document=xlsx_file,
                    filename=xlsx_path.name,
                    caption="Excel export. Raw CSV files are saved locally.",
                )
        except Exception as send_error:
            logger.exception("Failed to send XLSX export: %s", send_error)
            await update.message.reply_text(f"Export created locally:\n{export_dir}")
    except Exception as error:
        await _handle_error(update, error)
