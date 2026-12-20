"""Reminder tools. The frontend polls /reminders/due and speaks reminders when they are due."""

from datetime import datetime, timedelta

import database


def set_reminder(text: str, remind_at: str) -> dict:
    text = text.strip()
    if not text:
        return {"error": "Reminder text is empty."}
    try:
        when = datetime.strptime(remind_at.strip(), "%Y-%m-%d %H:%M")
    except ValueError:
        return {"error": "remind_at must look like 2026-12-07 17:00 (24-hour local time)."}
    if when < datetime.now() - timedelta(minutes=1):
        return {"error": "That time is already in the past."}

    reminder_id = database.add_reminder(text, when.isoformat(timespec="seconds"))
    return {
        "status": "saved",
        "id": reminder_id,
        "text": text,
        "remind_at": when.strftime("%d %b %Y, %I:%M %p"),
    }


def list_reminders() -> dict:
    items = database.list_reminders()
    return {"reminders": [{"id": r["id"], "text": r["text"], "remind_at": r["remind_at"]} for r in items]}
