# KBJU Tracker Bot

Personal tracker foundation for daily KBJU, body weight, notes, workout sessions, exercise sets, and future strength progression recommendations.

Current stage: Stage 2 MVP Telegram bot. There is no frontend, Docker setup, AI integration, free-text parsing, or advanced workout parsing yet.

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Copy `example.env` to `.env` only for local configuration. Do not commit `.env`.

## Initialize Database

```bash
python scripts/init_db.py
```

This creates `data/kbju.db` and applies `backend/database/schema.sql`.

## Test Database

```bash
python scripts/test_database.py
```

The script initializes the database, creates one fake user, inserts one daily log, creates one workout session with one exercise and three sets, then reads the data back.

## Backup Database

```bash
python scripts/backup_db.py
```

This creates a timestamped SQLite backup in `data/backups/`.

## Export CSV

```bash
python scripts/export_csv.py
```

This exports the main database tables to CSV files in `data/exports/`.

## Stage 2 Telegram Bot Setup

1. Install dependencies:

```powershell
pip install -r requirements.txt
```

2. Initialize database:

```powershell
python scripts/init_db.py
```

3. Create local `.env` from `example.env`:

```powershell
Copy-Item .\example.env .\.env
```

4. Edit `.env` locally:

```env
TELEGRAM_BOT_TOKEN=your_bot_token_here
ALLOWED_TELEGRAM_USER_IDS=your_telegram_user_id_here
DATABASE_PATH=data/kbju.db
APP_TIMEZONE=Europe/Minsk
```

Keep real tokens and real Telegram user IDs out of `example.env`. `.env` is ignored by git.

If `ALLOWED_TELEGRAM_USER_IDS` is empty, the MVP allows any Telegram user who can reach the bot. This is convenient for local testing but unsafe for a deployed bot.

5. Run bot:

```powershell
python -m bot.main
```

If `TELEGRAM_BOT_TOKEN` is missing, the bot exits with a clear startup error. Database scripts still work without Telegram configuration.

6. In Telegram, test:

```text
/whoami
/start
/help
/add 2700 150 80 330 72.4
/today
/week
/history
```

`/whoami` shows your Telegram user ID so you can put it in `ALLOWED_TELEGRAM_USER_IDS`.

## Bot Commands

`/start` registers the Telegram user in SQLite using `telegram_user_id`, `username`, and `first_name`.

`/add calories protein fat carbs body_weight` saves or updates today's daily log for the current Telegram user. The date uses `APP_TIMEZONE`. Body weight supports both dot and comma decimal formats, for example `72.4` and `72,4`.

`/today`, `/history`, and `/week` read only the current Telegram user's logs. `/week` uses `backend/services/report_service.py`.

`/backup` creates a timestamped SQLite backup in `data/backups/`. `/export` writes CSV files to `data/exports/`.

Errors are logged to `logs/app.log`. Secrets are not printed or logged by the application.

## Future Stages

Stage 3 should add controlled workout logging and strength progression commands on top of the existing repository and progression service placeholders.
