"""Task manager tools."""

import database


def add_task(title: str) -> dict:
    title = title.strip()
    if not title:
        return {"error": "Task title is empty."}
    task_id = database.add_task(title)
    return {"status": "saved", "id": task_id, "title": title}


def list_tasks() -> dict:
    tasks = database.list_tasks(include_done=False)
    return {"pending_tasks": [{"id": t["id"], "title": t["title"]} for t in tasks]}


def complete_task(title: str) -> dict:
    done_title = database.complete_task_by_title(title.strip())
    if done_title is None:
        return {"error": "No pending task matches '" + title + "'."}
    return {"status": "completed", "title": done_title}
