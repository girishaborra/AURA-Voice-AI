"""Tool registry.

The LLM can only call tools listed here, with arguments that are validated before running.
It can never run arbitrary Python code or shell commands.
"""

from datetime import datetime
from typing import Any, Dict

import memory

from . import reminders, task_manager, web_search


def get_time() -> dict:
    return {"time": datetime.now().strftime("%I:%M %p")}


def get_date() -> dict:
    return {"date": datetime.now().strftime("%A, %d %B %Y")}


def save_memory(fact: str) -> dict:
    fact = fact.strip()
    if not fact:
        return {"error": "Nothing to remember."}
    memory_id = memory.save_memory(fact)
    return {"status": "saved", "id": memory_id, "fact": fact}


def _string(description: str) -> dict:
    return {"type": "STRING", "description": description}


# name -> (function, required string arguments)
TOOLS = {
    "get_time": (get_time, []),
    "get_date": (get_date, []),
    "web_search": (lambda query: web_search.web_search(query), ["query"]),
    "set_reminder": (lambda text, remind_at: reminders.set_reminder(text, remind_at), ["text", "remind_at"]),
    "list_reminders": (reminders.list_reminders, []),
    "add_task": (lambda title: task_manager.add_task(title), ["title"]),
    "list_tasks": (task_manager.list_tasks, []),
    "complete_task": (lambda title: task_manager.complete_task(title), ["title"]),
    "save_memory": (lambda fact: save_memory(fact), ["fact"]),
}

# Descriptions shown to the LLM so it can decide which tool fits a request.
TOOL_SPECS = [
    {"name": "get_time", "description": "Get the current local time."},
    {"name": "get_date", "description": "Get today's date and weekday."},
    {
        "name": "web_search",
        "description": "Search the web for current information, news or facts you do not know.",
        "parameters": {
            "type": "OBJECT",
            "properties": {"query": _string("The search query.")},
            "required": ["query"],
        },
    },
    {
        "name": "set_reminder",
        "description": "Create a reminder that will be announced at the given time.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "text": _string("What to remind the user about."),
                "remind_at": _string("Local date and time in 24-hour format: YYYY-MM-DD HH:MM."),
            },
            "required": ["text", "remind_at"],
        },
    },
    {"name": "list_reminders", "description": "List the user's upcoming reminders."},
    {
        "name": "add_task",
        "description": "Add a task to the user's to-do list.",
        "parameters": {
            "type": "OBJECT",
            "properties": {"title": _string("Short task description.")},
            "required": ["title"],
        },
    },
    {"name": "list_tasks", "description": "List the user's pending tasks."},
    {
        "name": "complete_task",
        "description": "Mark a pending task as done. Matches by words in the task title.",
        "parameters": {
            "type": "OBJECT",
            "properties": {"title": _string("Words from the task title.")},
            "required": ["title"],
        },
    },
    {
        "name": "save_memory",
        "description": "Save a lasting fact or preference about the user (for example what they are learning or their preferred language).",
        "parameters": {
            "type": "OBJECT",
            "properties": {"fact": _string("The fact to remember, written as a short sentence.")},
            "required": ["fact"],
        },
    },
]


def execute_tool(name: str, args: Dict[str, Any]) -> dict:
    """Run a whitelisted tool after validating its arguments."""
    if name not in TOOLS:
        return {"error": "Unknown tool: " + str(name)}

    func, required = TOOLS[name]
    clean = {}
    for key in required:
        value = args.get(key)
        if not isinstance(value, str) or not value.strip():
            return {"error": "Missing or invalid argument: " + key}
        clean[key] = value

    try:
        return func(**clean)
    except Exception as err:  # a failing tool must not crash the conversation
        return {"error": "Tool failed: " + str(err)}
