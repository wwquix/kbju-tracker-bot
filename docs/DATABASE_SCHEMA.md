# Database Schema

## users

Stores one row per person. `telegram_user_id` is optional for now but will link Telegram accounts later. The internal `id` is used by all other tables.

## daily_logs

Stores one daily nutrition and body tracking entry per user and date. It supports calories, protein, fat, carbs, body weight, mood, sleep, notes, and the original raw message text. `UNIQUE(user_id, date)` keeps one daily log per user per day.

## workout_sessions

Stores one workout event for a user on a date. It can include notes, energy, and raw message text.

## exercises

Stores exercise definitions per user. It includes a display name, normalized name, optional category, and simple progression settings such as target sets, rep range, and weight step.

## exercise_sets

Stores individual sets inside a workout session. Each set links to a session and an exercise, with set number, weight, reps, optional RIR, optional RPE, technique notes, and pain notes.

## progression_recommendations

Stores future strength progression recommendations for a user and exercise on a date. This allows recommendations to be audited and shown later in reports or dashboards.

