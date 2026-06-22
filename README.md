# KBJU Tracker Bot

Personal tracker foundation for daily KBJU, body weight, notes, workout sessions, exercise sets, and future strength progression recommendations.

Current stage: database foundation only. There is no Telegram bot, frontend, Docker setup, or AI integration yet.

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Copy `.env.example` to `.env` only when local configuration is needed. Do not commit `.env`.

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

## Future Stages

The Telegram bot will be added later. It will parse user messages, validate values, store structured data in SQLite, and return reports or progression recommendations.

