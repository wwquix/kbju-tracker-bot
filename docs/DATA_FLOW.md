# Data Flow

Current daily log flow:

```text
Telegram message
-> bot handler
-> parser
-> validation
-> SQLite database
-> reports
-> Telegram reply
```

Strict `/add` commands are parsed by the Telegram handler. Normal non-command text is passed to `backend/services/parser_service.py`, which extracts daily-log fields only: calories, protein, fat, carbs, body weight, sleep hours, mood, notes, and raw text.

The validation service returns warnings for suspicious values without blocking the save. Repository functions save data in SQLite. Report services read structured daily logs and return plain Python data for Telegram replies.

Workout parsing is not part of Stage 3. Workout words such as `жим`, `присед`, `тяга`, or `треня` are left in notes or ignored safely until Stage 4.
