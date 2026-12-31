"""Adaptive LLM planner powered by the google-genai SDK."""

from __future__ import annotations

import json
import os
from typing import Any

from dotenv import load_dotenv
from pydantic import ValidationError

from .models import PlanResponse, PlannedAction, WorkflowManifest

DEFAULT_MODEL = "gemini-3.5-flash-lite"
AVAILABLE_MODELS = ("gemini-3.5-flash-lite", "gemini-4-hydrogen")

TOOL_CATALOG: dict[str, dict[str, str]] = {
    "list_files": {
        "description": "Inspect files in the workspace root or a relative subfolder.",
        "args": "path (optional relative POSIX path; omit for workspace root)",
    },
    "create_folder": {
        "description": "Create a new subfolder inside the workspace root.",
        "args": "path (required relative POSIX path)",
    },
    "move_file": {
        "description": "Move an existing file to a new relative destination path.",
        "args": "src (required relative POSIX file path), dst (required relative POSIX file path including filename)",
    },
    "rename_file": {
        "description": "Rename an existing file in place or to a new relative path.",
        "args": "src (required relative POSIX file path), dst (required relative POSIX file path including filename)",
    },
    "copy_file": {
        "description": "Copy an existing file to a new relative destination path without removing the original.",
        "args": "src (required relative POSIX file path), dst (required relative POSIX file path including filename)",
    },
    "delete_file": {
        "description": "Delete a file inside the workspace root (only permitted if explicitly allowed and approved).",
        "args": "path (required relative POSIX file path)",
    },
    "overwrite_file": {
        "description": "Capability flag permitting replacement of an existing destination file.",
        "args": "Not called directly; governs move_file, rename_file, and copy_file when dst already exists.",
    },
}

SYSTEM_INSTRUCTION = (
    "You are the Context Pack workflow planner. "
    "Output ONLY valid JSON matching the schema "
    '{"actions": [{"id": "step-1", "tool": "...", "src": null, "dst": null, "path": null, "reason": "..."}]}. '
    "Use ONLY POSIX-style relative paths inside the workspace root (never absolute paths, never '..'). "
    "Include a concise, plain-English reason for every action. "
    "Emit actions in logical execution order (e.g., create_folder before moving or copying files into it). "
    "Do not invent tools outside the provided manifest tool definitions."
)


def _build_tool_definitions(manifest: WorkflowManifest) -> dict[str, Any]:
    """Return tool definitions scoped strictly to the loaded manifest."""
    allowed = list(dict.fromkeys(manifest.allowed_tools))
    approval_gated = list(dict.fromkeys(manifest.require_approval_for))
    referenced = list(dict.fromkeys(allowed + approval_gated))

    return {
        "allowed_tools": allowed,
        "require_approval_for": approval_gated,
        "tools": {name: TOOL_CATALOG.get(name, {"description": "Manifest-declared tool.", "args": ""}) for name in referenced},
    }


def _strip_json_fences(raw_text: str) -> str:
    """Strip accidental markdown code fences if a model wraps its JSON response."""
    text = raw_text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    return text


def generate_plan(
    manifest: WorkflowManifest,
    snapshot: dict[str, Any],
    *,
    user_instruction: str | None = None,
    api_key: str | None = None,
    model: str = DEFAULT_MODEL,
) -> list[PlannedAction]:
    """Generate an ordered list of PlannedAction steps from Gemini."""
    load_dotenv()
    resolved_key = (api_key or os.getenv("GEMINI_API_KEY") or "").strip()
    if not resolved_key or resolved_key == "your_key_here":
        raise ValueError(
            "GEMINI_API_KEY is missing. Enter your Gemini API key in the sidebar or set GEMINI_API_KEY in .env."
        )

    goal_block = manifest.goal.strip()
    if user_instruction and user_instruction.strip():
        goal_block = f"{goal_block}\n\nAdditional user instruction: {user_instruction.strip()}"

    tool_definitions = _build_tool_definitions(manifest)

    prompt = (
        "1. WORKFLOW GOAL & INSTRUCTION:\n"
        f"{goal_block}\n\n"
        "2. LIVE FOLDER SNAPSHOT (JSON):\n"
        f"{json.dumps(snapshot, indent=2)}\n\n"
        "3. MANIFEST TOOL DEFINITIONS (JSON):\n"
        f"{json.dumps(tool_definitions, indent=2)}\n\n"
        "Return ONLY the ordered JSON object {\"actions\": [...]} using relative paths inside the workspace root "
        "and a plain-English reason per step."
    )

    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=resolved_key)
        response = client.models.generate_content(
            model=model,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                response_mime_type="application/json",
            ),
        )
    except Exception as exc:
        raise RuntimeError(f"Gemini planning request failed ({model}): {exc}") from exc

    raw_text = getattr(response, "text", None)
    if not raw_text or not raw_text.strip():
        raise RuntimeError(f"Gemini model ({model}) returned an empty response.")

    cleaned = _strip_json_fences(raw_text)
    try:
        parsed = PlanResponse.model_validate_json(cleaned)
    except ValidationError as exc:
        raise RuntimeError(
            f"Planner response failed Pydantic validation: {exc}\nRaw output: {cleaned[:600]}"
        ) from exc

    return parsed.actions
