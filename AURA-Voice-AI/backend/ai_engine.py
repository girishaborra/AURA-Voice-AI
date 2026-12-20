"""The AI brain: Gemini with memory, conversation history and tool calling."""

import time
from datetime import datetime
from typing import Dict, List, Optional

from google import genai
from google.genai import types

import config
import database
import memory
from tools import TOOL_SPECS, execute_tool

SYSTEM_PROMPT = """You are AURA, an intelligent personal voice assistant.

Your responsibilities:
1. Understand the user's request.
2. Give clear, useful answers.
3. Use the available tools whenever an action or fresh information is needed.
4. Never claim an action was completed unless the tool result says it succeeded.
5. If a tool returns an error, tell the user honestly and explain what went wrong.
6. Use save_memory when the user shares a lasting fact or preference about themselves.

Your replies are spoken aloud, so keep them short (one to three sentences), natural and in plain text.
Do not use markdown, bullet points, emojis or special symbols."""


class AIError(Exception):
    """Raised when the AI service cannot answer."""


_client = None


def get_client():
    global _client
    if _client is None:
        if not config.GEMINI_API_KEY:
            raise AIError("GEMINI_API_KEY is missing. Add it to the .env file in the project root.")
        _client = genai.Client(api_key=config.GEMINI_API_KEY)
    return _client


def build_system_prompt(message: str, language: str) -> str:
    now = datetime.now().strftime("%A, %d %B %Y, %I:%M %p")
    language_name = config.SUPPORTED_LANGUAGES.get(language, "English")
    return (
        SYSTEM_PROMPT
        + "\n\nCurrent local date and time: " + now
        + "\nThe user is speaking " + language_name + ". Reply in " + language_name
        + " (if they write Hindi or Telugu using English letters, reply the same way)."
        + "\n\nKnown facts about the user:\n" + memory.format_for_prompt(message)
    )


def _history_contents(session_id: str) -> List[types.Content]:
    contents = []
    for item in database.get_history(session_id, config.MAX_HISTORY):
        role = "user" if item["role"] == "user" else "model"
        contents.append(types.Content(role=role, parts=[types.Part(text=item["content"])]))
    return contents


def generate_response(message: str, session_id: str = "default", language: str = "en") -> Dict:
    """Send the message to Gemini, run any tools it asks for, and return the final reply."""
    client = get_client()

    contents = _history_contents(session_id)
    contents.append(types.Content(role="user", parts=[types.Part(text=message)]))

    gen_config = types.GenerateContentConfig(
        system_instruction=build_system_prompt(message, language),
        temperature=0.6,
        tools=[types.Tool(function_declarations=[types.FunctionDeclaration(**spec) for spec in TOOL_SPECS])],
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
    )

    tool_log = []
    text: Optional[str] = None
    started = time.perf_counter()

    try:
        for _ in range(config.MAX_TOOL_STEPS):
            response = client.models.generate_content(
                model=config.GEMINI_MODEL, contents=contents, config=gen_config
            )
            calls = response.function_calls or []

            if not calls:
                text = (response.text or "").strip()
                break

            # Keep the model's tool request in the conversation, then answer it with real results.
            contents.append(response.candidates[0].content)
            result_parts = []
            for call in calls:
                args = dict(call.args or {})
                result = execute_tool(call.name, args)
                tool_log.append({"name": call.name, "args": args, "result": result})
                result_parts.append(
                    types.Part.from_function_response(name=call.name, response={"result": result})
                )
            contents.append(types.Content(role="user", parts=result_parts))
        else:
            text = "I could not finish that request. Please try again."
    except AIError:
        raise
    except Exception as err:
        raise AIError("Gemini request failed: " + str(err))

    if not text:
        text = "Sorry, I did not get a response. Please try again."

    llm_ms = int((time.perf_counter() - started) * 1000)

    database.add_message(session_id, "user", message)
    database.add_message(session_id, "assistant", text)

    return {"text": text, "tool_calls": tool_log, "llm_ms": llm_ms}
