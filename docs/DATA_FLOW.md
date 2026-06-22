# Data Flow

Future flow:

```text
Telegram message
-> bot handler
-> parser
-> validation
-> SQLite database
-> reports/progression
-> Telegram reply
-> future website dashboard
```

The bot handler should receive messages and pass raw text to a parser. The parser should produce structured daily logs or workout records. The validation service should return warnings for suspicious values without crashing the flow.

Repository functions should save data in SQLite. Report and progression services should read structured data and return plain Python data that can be reused by Telegram replies or a future website dashboard.

