# Project Rules

- Keep bot logic separate from database logic.
- Keep parser separate from database logic.
- Keep progression logic separate from Telegram handlers.
- Never hardcode secrets.
- Store `raw_text` for user messages later.
- Use `user_id` everywhere to support a future multi-user website.
- Prefer small safe changes.
- Every feature must have a way to test it.

