import logging
import re
import sys
from pathlib import Path

from backend.config import TELEGRAM_BOT_TOKEN


LOG_PATH = Path(__file__).resolve().parent.parent / "logs" / "app.log"
NOISY_LOGGERS = (
    "httpx",
    "httpcore",
    "telegram",
    "telegram.ext",
)
TELEGRAM_API_TOKEN_PATTERN = re.compile(r"(api\.telegram\.org/bot)[^\s\"/]+")
TELEGRAM_BOT_TOKEN_PATTERN = re.compile(r"(bot)[0-9]+:[A-Za-z0-9_-]+")


class TokenRedactionFilter(logging.Filter):
    def filter(self, record):
        if TELEGRAM_BOT_TOKEN:
            record.msg = str(record.msg).replace(TELEGRAM_BOT_TOKEN, "[REDACTED_TELEGRAM_TOKEN]")
            if record.args:
                record.args = tuple(
                    str(item).replace(TELEGRAM_BOT_TOKEN, "[REDACTED_TELEGRAM_TOKEN]")
                    for item in record.args
                )
        return True


def configure_logging():
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    sanitize_existing_log()
    redaction_filter = TokenRedactionFilter()
    file_handler = logging.FileHandler(LOG_PATH, encoding="utf-8")
    console_handler = logging.StreamHandler()
    file_handler.addFilter(redaction_filter)
    console_handler.addFilter(redaction_filter)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[file_handler, console_handler],
    )
    logging.getLogger().addFilter(redaction_filter)
    for logger_name in NOISY_LOGGERS:
        logging.getLogger(logger_name).setLevel(logging.WARNING)


def sanitize_existing_log():
    if not LOG_PATH.exists():
        return

    log_text = LOG_PATH.read_text(encoding="utf-8", errors="replace")
    sanitized_text = TELEGRAM_API_TOKEN_PATTERN.sub(
        r"\1[REDACTED_TELEGRAM_TOKEN]",
        log_text,
    )
    sanitized_text = TELEGRAM_BOT_TOKEN_PATTERN.sub(
        r"\1[REDACTED_TELEGRAM_TOKEN]",
        sanitized_text,
    )
    if TELEGRAM_BOT_TOKEN:
        sanitized_text = sanitized_text.replace(TELEGRAM_BOT_TOKEN, "[REDACTED_TELEGRAM_TOKEN]")

    if sanitized_text != log_text:
        LOG_PATH.write_text(sanitized_text, encoding="utf-8")


def build_application():
    if not TELEGRAM_BOT_TOKEN:
        raise RuntimeError(
            "TELEGRAM_BOT_TOKEN is missing. Copy example.env to .env and set TELEGRAM_BOT_TOKEN."
        )

    from telegram.ext import Application, CommandHandler, MessageHandler, filters

    from bot import handlers

    application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    application.add_handler(CommandHandler("start", handlers.start))
    application.add_handler(CommandHandler("whoami", handlers.whoami))
    application.add_handler(CommandHandler("help", handlers.help_command))
    application.add_handler(CommandHandler("add", handlers.add))
    application.add_handler(CommandHandler("today", handlers.today))
    application.add_handler(CommandHandler("history", handlers.history))
    application.add_handler(CommandHandler("week", handlers.week))
    application.add_handler(CommandHandler("workouts", handlers.workouts))
    application.add_handler(CommandHandler("next", handlers.next_command))
    application.add_handler(CommandHandler("undo", handlers.undo))
    application.add_handler(CommandHandler("backup", handlers.backup))
    application.add_handler(CommandHandler("export", handlers.export))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handlers.daily_text))
    return application


def main():
    configure_logging()

    try:
        application = build_application()
    except RuntimeError as error:
        print(error, file=sys.stderr)
        raise SystemExit(1) from error

    logging.getLogger(__name__).info("Starting Telegram bot.")
    application.run_polling()


if __name__ == "__main__":
    main()
