# KBJU Tracker Bot

Telegram bot for tracking nutrition, body weight, and workouts, with rule-based strength progression suggestions.
<img width="1150" height="537" alt="image" src="https://github.com/user-attachments/assets/e372bddb-134d-41e4-9aa7-2bafc00e0c4d" />
A personal Telegram bot for daily nutrition and training logs. It tracks calories/protein/fat/carbs, body weight, and workout sets, then suggests the next training load using a deterministic double-progression rule — no AI, just a fixed formula based on target reps, sets, and weight step, so every recommendation is explainable.

Key points:

Free-text logging in Russian ("2700 ккал б150 ж80 у330 вес 72.4") is parsed locally and deterministically — no API calls, no AI dependency.
SQLite storage with scripted backups and CSV/XLSX export.
Current stage: core tracking + deterministic progression logic is done. No frontend, Docker, or AI integration yet — intentionally, to keep the logic auditable first.
## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```
<img width="380" height="564" alt="image" src="https://github.com/user-attachments/assets/1a7beb70-6e14-460e-8b75-13935ae596dc" />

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

The test uses `data/test_kbju.db`, recreates it on each run, and does not write fake users or workouts into the real `data/kbju.db`.

To remove old fake rows from earlier local runs:

```bash
python scripts/cleanup_test_data.py
```

The cleanup script only targets strict known test data such as `fake_user_001`, `fake_user`, and the generated `Push workout` test sessions.
<img width="389" height="541" alt="image" src="https://github.com/user-attachments/assets/a7e60374-07cf-4d21-a05c-f8807353ac10" />

## Test Parser

```bash
python scripts/test_parser.py
python scripts/test_workout_parser.py
python scripts/test_progression.py
```

The scripts assert supported free-text daily log parsing, workout parsing, and deterministic progression rules.

## Backup Database

```bash
python scripts/backup_db.py
```

This creates a timestamped SQLite backup in `data/backups/`.

## Export CSV

```bash
python scripts/export_csv.py
```

This exports the main database tables to UTF-8 BOM CSV files in `data/exports/` and also creates `kbju_export_YYYYMMDD_HHMMSS.xlsx` for easier Excel use. Telegram IDs are formatted as text in the XLSX and text-safe in CSV.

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
/workouts
/next
/undo
```

`/whoami` shows your Telegram user ID so you can put it in `ALLOWED_TELEGRAM_USER_IDS`.

## Bot Commands

`/start` registers the Telegram user in SQLite using `telegram_user_id`, `username`, and `first_name`.

`/add calories protein fat carbs body_weight` saves or updates today's daily log for the current Telegram user. The date uses `APP_TIMEZONE`. Body weight supports both dot and comma decimal formats, for example `72.4` and `72,4`.

Normal Telegram text can also save or update today's daily log:

```text
2700 ккал б150 ж80 у330 вес 72.4
кбжу 2600/140/70/310 вес 72,1
вес 72.5 сон 7.5 настроение норм
```

Free-text parsing is deterministic and local. It does not use AI and does not require `OPENAI_API_KEY`.

Normal Telegram text can also save workouts:

```text
жим 80x8 80x8 80x7
жим лежа 80 на 8 8 7
присед 100x8x3
треня: жим 80x8 80x8 80x7, присед 100x8x3
2700 ккал б150 ж80 у330 вес 72.4 треня: жим 80x8 80x8 80x7
```

Workout parsing is deterministic and local. Pull-ups and other bodyweight-only parsed sets are stored with `weight=0` because `exercise_sets.weight` is required by the current schema.

`/today`, `/history`, and `/week` read only the current Telegram user's logs. `/today` also shows today's workouts when present. `/week` uses `backend/services/report_service.py`.

`/workouts` shows the last 5 workout sessions for the current Telegram user.

`/next` shows deterministic double-progression recommendations for recently trained exercises. It uses the latest sets for each exercise, the exercise settings (`target_sets`, `min_reps`, `max_reps`, `weight_step`), and recommends either adding reps, repeating weight, or increasing load.

`/undo` deletes the latest current-user daily log or workout session. It does not delete exercise definitions, backups, exports, logs, or configuration. This MVP does not ask for confirmation; that can be added later.

`/backup` creates a timestamped SQLite backup in `data/backups/` using SQLite's online backup API, then sends the `.db` file to Telegram when possible. This is safer than copying a live database file directly.

`/export` writes CSV files and an Excel workbook to `data/exports/`, then sends the XLSX report to Telegram. For the local MVP, this exports the full local SQLite database. A future multi-user web version should make export per-user.

Errors are logged to `logs/app.log`. Secrets are not printed or logged by the application.

## Future Stages

Next steps should add richer progression history, regression detection across multiple sessions, optional exercise setting controls, and confirmation for destructive commands. AI parsing is still intentionally not implemented.
