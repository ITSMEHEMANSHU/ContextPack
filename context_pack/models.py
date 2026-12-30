"""Pydantic v2 data models for Context Pack manifests, plans, safety checks, and audit logs."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

ActionStatus = Literal["ALLOWED", "NEEDS_APPROVAL", "BLOCKED"]


class WorkflowManifest(BaseModel):
    """Portable `.rings.json` workflow manifest specification."""

    schema_version: str = "1.0"
    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    description: str
    goal: str = Field(min_length=1)
    allowed_tools: list[str] = Field(default_factory=list)
    require_approval_for: list[str] = Field(default_factory=list)
    allowed_root: str = "<USER_SELECTED_FOLDER>"

    @classmethod
    def from_file(cls, path: str | Path) -> WorkflowManifest:
        """Load and validate a workflow manifest from a JSON file."""
        return cls.model_validate_json(Path(path).read_text(encoding="utf-8"))

    def to_json_bytes(self) -> bytes:
        """Serialize the manifest as UTF-8 pretty JSON bytes."""
        return (self.model_dump_json(indent=2) + "\n").encode("utf-8")


class PlannedAction(BaseModel):
    """Single tool call proposed by the planner before safety validation."""

    id: str = Field(min_length=1)
    tool: str = Field(min_length=1)
    src: str | None = None
    dst: str | None = None
    path: str | None = None
    reason: str = ""


class PlanResponse(BaseModel):
    """Structured JSON wrapper returned by the LLM planner."""

    actions: list[PlannedAction] = Field(default_factory=list)


class ValidatedAction(PlannedAction):
    """Planned action annotated with the Zero-Trust Safety Gateway verdict."""

    status: ActionStatus
    block_reason: str | None = None


class AuditEntry(BaseModel):
    """Single timestamped plain-language audit log entry."""

    timestamp: str
    action: str
    status: str
    message: str
