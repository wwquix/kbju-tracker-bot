ACCESS_DENIED = "Access denied. Use /whoami to check your Telegram user ID."

START_TEXT = (
    "KBJU Tracker Bot MVP\n\n"
    "I can save daily calories, protein, fat, carbs, and body weight in SQLite. "
    "This MVP supports only the strict /add format for now.\n\n"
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
    "/backup - create database backup\n"
    "/export - export CSV files\n\n"
    "Examples:\n"
    "/add 2700 150 80 330 72.4\n"
    "/today\n"
    "/week\n"
    "/history\n"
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
