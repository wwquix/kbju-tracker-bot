ACCESS_DENIED = "Access denied. Use /whoami to check your Telegram user ID."

START_TEXT = (
    "KBJU Tracker Bot MVP\n\n"
    "I can save daily calories, protein, fat, carbs, and body weight in SQLite. "
    "You can use strict /add or a simple free-text daily log.\n\n"
    "Use /help for command examples."
)

HELP_TEXT = (
    "Commands:\n"
    "/start - register and show intro\n"
    "/whoami - show your Telegram user ID\n"
    "/help - show this help\n"
    "/add calories protein fat carbs body_weight - save today's KBJU\n"
    "/today - show today's log\n"
    "/history - show last 7 logs\n"
    "/week - show weekly summary\n"
    "/workouts - show last 5 workouts\n"
    "/next - show next workout progression recommendations\n"
    "/undo - delete your latest daily log or workout\n"
    "/backup - create and send database backup\n"
    "/export - export and send CSV files\n\n"
    "Examples:\n"
    "/add 2700 150 80 330 72.4\n"
    "2700 ккал б150 ж80 у330 вес 72.4\n"
    "кбжу 2600/140/70/310 вес 72,1\n"
    "вес 72.5 сон 7.5 настроение норм\n"
    "жим 80x8 80x8 80x7\n"
    "жим лежа 80 на 8 8 7\n"
    "присед 100x8x3\n"
    "треня: жим 80x8 80x8 80x7, присед 100x8x3\n"
    "2700 ккал б150 ж80 у330 вес 72.4 треня: жим 80x8 80x8 80x7\n"
    "/today\n"
    "/week\n"
    "/history\n"
    "/undo\n"
    "/backup\n"
    "/export\n"
    "/whoami"
)

ADD_FORMAT_TEXT = (
    "Use this exact format:\n"
    "/add calories protein fat carbs body_weight\n\n"
    "Example:\n"
    "/add 2700 150 80 330 72.4"
)

DATABASE_NOT_READY_TEXT = (
    "Database is not ready. Run this from the project root:\n"
    "python scripts/init_db.py"
)

PARSE_FAILED_TEXT = (
    "I could not find daily log fields, so nothing was saved.\n\n"
    "Examples:\n"
    "2700 ккал б150 ж80 у330 вес 72.4\n"
    "кбжу 2600/140/70/310 вес 72,1\n"
    "вес 72.5 сон 7.5 настроение норм\n"
    "/add 2700 150 80 330 72.4"
)

INCOMPLETE_KBJU_TEXT = (
    "Не смог точно распознать все КБЖУ. "
    "Используй формат: 1500 ккал б150 ж55 у250"
)
