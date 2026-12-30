"""Zero-Trust Safety Gateway: deterministic pre-execution validation."""

from __future__ import annotations

import os
import re
from pathlib import Path

from .models import PlannedAction, ValidatedAction, WorkflowManifest

KNOWN_TOOLS = frozenset(
    {"list_files", "create_folder", "move_file", "rename_file", "copy_file", "delete_file"}
)
_WINDOWS_DRIVE_RE = re.compile(r"^[a-zA-Z]:")


def _normalize_raw_path(raw: str) -> str:
    return raw.strip().replace("\\", "/")


def _is_absolute_any_os(raw: str) -> bool:
    """Detect absolute or rooted paths on Windows, macOS, and Linux."""
    normalized = _normalize_raw_path(raw)
    return (
        Path(raw).is_absolute()
        or normalized.startswith("/")
        or bool(_WINDOWS_DRIVE_RE.match(normalized))
    )


def resolve_safe_path(raw_path: str, allowed_root: Path) -> tuple[Path | None, str | None]:
    """Resolve a relative path within allowed_root, blocking escapes on all OSes."""
    canonical_root = allowed_root.resolve()
    if "\x00" in raw_path:
        return None, "Path contains a null byte."

    normalized = _normalize_raw_path(raw_path)
    if not normalized:
        return None, "Path is empty."

    if _is_absolute_any_os(raw_path):
        return None, f"Absolute path blocked outside workspace root: {raw_path}"

    parts = [part for part in normalized.split("/") if part]
    if ".." in parts:
        return None, f"Parent directory traversal ('..') is blocked: {raw_path}"

    candidate = canonical_root.joinpath(*parts) if parts else canonical_root

    try:
        resolved = candidate.resolve(strict=False)
    except OSError as exc:
        return None, f"Path could not be safely resolved ({raw_path}): {exc}"

    if not resolved.is_relative_to(canonical_root):
        return (
            None,
            f"Path escapes allowed workspace root (including symlink check): {raw_path}",
        )

    # Extra explicit symlink guard for leaf/parent symlinks pointing outside root.
    current = canonical_root
    for part in parts:
        current = current / part
        if current.is_symlink():
            try:
                target_resolved = current.resolve(strict=False)
            except OSError as exc:
                return None, f"Symlink target could not be resolved ({raw_path}): {exc}"
            if not target_resolved.is_relative_to(canonical_root):
                return None, f"Symlink escape blocked outside workspace root: {raw_path}"

    return resolved, None


def _is_same_existing_file(src: Path, dst: Path) -> bool:
    """Return True if src and dst refer to the exact same existing filesystem object."""
    try:
        return src.exists() and dst.exists() and os.path.samefile(src, dst)
    except OSError:
        return False


def validate_action(
    action: PlannedAction,
    manifest: WorkflowManifest,
    allowed_root: str | Path,
    planned_targets: set[Path] | None = None,
) -> ValidatedAction:
    """Deterministically validate a single PlannedAction against root scope and manifest."""
    canonical_root = Path(allowed_root).resolve()
    allowed_set = set(manifest.allowed_tools)
    approval_set = set(manifest.require_approval_for)
    base = action.model_dump()

    def _blocked(reason: str) -> ValidatedAction:
        return ValidatedAction(**base, status="BLOCKED", block_reason=reason)

    def _needs_approval(reason: str) -> ValidatedAction:
        return ValidatedAction(**base, status="NEEDS_APPROVAL", block_reason=reason)

    def _allowed() -> ValidatedAction:
        return ValidatedAction(**base, status="ALLOWED", block_reason=None)

    # 1. Canonical path checks first so unsafe targets are always surfaced clearly.
    resolved_path: Path | None = None
    resolved_src: Path | None = None
    resolved_dst: Path | None = None

    if action.tool in {"list_files", "create_folder", "delete_file"}:
        if action.path is None or not action.path.strip():
            if action.tool == "list_files":
                resolved_path = canonical_root
            else:
                return _blocked(f"Tool '{action.tool}' requires a 'path' argument.")
        else:
            resolved_path, err = resolve_safe_path(action.path, canonical_root)
            if err:
                return _blocked(err)
            if action.tool == "delete_file" and resolved_path == canonical_root:
                return _blocked("Deleting the workspace root itself is not allowed.")

    elif action.tool in {"move_file", "rename_file", "copy_file"}:
        if not action.src or not action.src.strip():
            return _blocked(f"Tool '{action.tool}' requires a 'src' argument.")
        if not action.dst or not action.dst.strip():
            return _blocked(f"Tool '{action.tool}' requires a 'dst' argument.")

        resolved_src, src_err = resolve_safe_path(action.src, canonical_root)
        if src_err:
            return _blocked(src_err)

        resolved_dst, dst_err = resolve_safe_path(action.dst, canonical_root)
        if dst_err:
            return _blocked(dst_err)

        if resolved_src == canonical_root or resolved_dst == canonical_root:
            return _blocked(f"Tool '{action.tool}' cannot target the workspace root directory itself.")
    else:
        # Still inspect any supplied path fields for traversal / escape before rejecting unknown tool.
        for field_name, raw_val in (("path", action.path), ("src", action.src), ("dst", action.dst)):
            if raw_val:
                _, err = resolve_safe_path(raw_val, canonical_root)
                if err:
                    return _blocked(f"{err} (and tool '{action.tool}' is not permitted)")
        return _blocked(f"Unknown or unsupported tool '{action.tool}'.")

    # 2. Tool allowlist & approval-gate checks.
    if action.tool not in KNOWN_TOOLS:
        return _blocked(f"Unknown or unsupported tool '{action.tool}'.")

    is_allowed = action.tool in allowed_set
    requires_approval = action.tool in approval_set

    if not is_allowed:
        if requires_approval:
            return _blocked(
                f"Tool '{action.tool}' is not in allowed_tools and is gated by require_approval_for."
            )
        return _blocked(f"Tool '{action.tool}' is not permitted by this workflow's allowed_tools.")

    # 3. Overwrite guard for file-writing operations.
    if action.tool in {"move_file", "rename_file", "copy_file"} and resolved_src and resolved_dst:
        dst_exists_on_disk = resolved_dst.exists() and not _is_same_existing_file(
            resolved_src, resolved_dst
        )
        dst_exists_in_plan = bool(planned_targets and resolved_dst in planned_targets)

        if dst_exists_on_disk or dst_exists_in_plan:
            overwrite_allowed = "overwrite_file" in allowed_set
            overwrite_needs_approval = "overwrite_file" in approval_set
            if not overwrite_allowed:
                return _blocked(
                    f"Destination '{action.dst}' already exists and overwrite_file is not allowed."
                )
            if overwrite_needs_approval:
                if planned_targets is not None:
                    planned_targets.add(resolved_dst)
                return _needs_approval(
                    f"Destination '{action.dst}' already exists; overwriting requires explicit approval."
                )

        if planned_targets is not None:
            planned_targets.add(resolved_dst)

    if requires_approval:
        return _needs_approval(
            f"Tool '{action.tool}' requires explicit user approval before execution."
        )

    return _allowed()


def validate_plan(
    actions: list[PlannedAction],
    manifest: WorkflowManifest,
    allowed_root: str | Path,
) -> list[ValidatedAction]:
    """Validate an ordered plan of actions deterministically."""
    planned_targets: set[Path] = set()
    return [validate_action(action, manifest, allowed_root, planned_targets) for action in actions]
