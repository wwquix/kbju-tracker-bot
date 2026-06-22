# Data Flow

Current message flow:

```text
Telegram message
-> bot handler
-> daily parser and/or workout parser
-> validation
-> SQLite database
-> reports
-> Telegram reply
```

Strict `/add` commands are parsed by the Telegram handler. Normal non-command text is passed to `backend/services/parser_service.py`, which extracts daily-log fields only: calories, protein, fat, carbs, body weight, sleep hours, mood, notes, and raw text.

Normal non-command text is also passed to `backend/services/workout_parser_service.py`, which extracts known exercises and set patterns. If a message contains both daily nutrition and workout text, both are saved from the same Telegram message.

The validation service returns warnings for suspicious daily values without blocking the save. Repository functions save daily logs, workout sessions, exercises, and exercise sets in SQLite. Report services read structured daily logs and return plain Python data for Telegram replies.

Workout sessions are stored per user. Bodyweight sets use `weight=0` because the current `exercise_sets.weight` column is not nullable.
