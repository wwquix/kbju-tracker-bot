# Project Plan

## Stage 1: Database Foundation

- Create clean project structure.
- Add SQLite schema for multiple users.
- Add repository functions for users, daily logs, workouts, exercises, and sets.
- Add validation, reporting, and simple progression services.
- Add scripts for initialization, testing, backup, and CSV export.

## Stage 2: Parser

- Parse daily KBJU and weight messages.
- Parse workout messages into sessions, exercises, and sets.
- Keep raw message text in `raw_text` fields.

## Stage 3: Telegram Bot

- Add Telegram handlers.
- Connect handlers to parser, validation, repositories, reports, and progression services.
- Restrict access using configured Telegram user IDs.

## Stage 4: Reports and Progression

- Add weekly and monthly nutrition reports.
- Add workout history summaries.
- Improve deterministic strength progression rules.

## Stage 5: Future Website

- Add registration and personal dashboards.
- Reuse the multi-user database design.
- Keep website logic separate from bot logic.

