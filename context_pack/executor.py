"""Generic local file executor using safe pathlib/shutil primitives, snapshot undo, and audit log."""

from __future__ import annotations

import hashlib
import re
import json
import os
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from .models import AuditEntry, ValidatedAction, WorkflowManifest
from .safety import resolve_safe_path

DEFAULT_RUNTIME_DIR = Path("runtime")


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def _runtime_paths(runtime_dir: Path | None = None) -> tuple[Path, Path, Path]:
    base = Path(runtime_dir) if runtime_dir is not None else DEFAULT_RUNTIME_DIR
    runs_dir = base / "runs"
    backups_dir = base / "backups"
    audit_path = base / "audit_log.jsonl"
    return runs_dir, backups_dir, audit_path


def append_audit(
    status: str,
    action: str,
    message: str,
    *,
    runtime_dir: Path | None = None,
) -> AuditEntry:
    """Append a single timestamped AuditEntry to runtime/audit_log.jsonl."""
    _, _, audit_path = _runtime_paths(runtime_dir)
    audit_path.parent.mkdir(parents=True, exist_ok=True)
    entry = AuditEntry(timestamp=_utc_now_iso(), action=action, status=status, message=message)
    with audit_path.open("a", encoding="utf-8") as handle:
        handle.write(entry.model_dump_json() + "\n")
    return entry


def read_audit_log(
    *,
    runtime_dir: Path | None = None,
    reverse: bool = True,
) -> list[AuditEntry]:
    """Read audit log entries from runtime/audit_log.jsonl."""
    _, _, audit_path = _runtime_paths(runtime_dir)
    if not audit_path.exists():
        return []
    entries: list[AuditEntry] = []
    for line in audit_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            entries.append(AuditEntry.model_validate_json(line))
        except Exception:
            continue
    return list(reversed(entries)) if reverse else entries


def _missing_dirs_to_create(target_dir: Path, root: Path) -> list[Path]:
    """Return missing directories from shallowest to deepest strictly under root."""
    missing: list[Path] = []
    current = target_dir
    while current != root and not current.exists():
        if not current.is_relative_to(root):
            break
        missing.append(current)
        current = current.parent
    missing.reverse()
    return missing


def _backup_file(file_path: Path, root: Path, backup_run_dir: Path) -> Path:
    """Copy a file into runtime/backups/<run_id>/ preserving relative path."""
    rel = file_path.resolve().relative_to(root)
    backup_path = backup_run_dir / rel
    backup_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(file_path, backup_path)
    return backup_path


def _is_same_file(src: Path, dst: Path) -> bool:
    try:
        return src.exists() and dst.exists() and os.path.samefile(src, dst)
    except OSError:
        return False


def _exec_list_files(
    action: ValidatedAction,
    root: Path,
    backup_run_dir: Path,
    allow_overwrite: bool,
) -> dict[str, Any]:
    target = root
    if action.path and action.path.strip():
        resolved, err = resolve_safe_path(action.path, root)
        if err or resolved is None:
            raise ValueError(err or "Invalid list_files path.")
        target = resolved
    if not target.exists() or not target.is_dir():
        raise FileNotFoundError(f"Directory not found for list_files: {action.path or '.'}")
    items = sorted(p.relative_to(root).as_posix() for p in target.iterdir())
    return {
        "op": "list_files",
        "path": target.relative_to(root).as_posix(),
        "items": items,
        "message": f"Listed {len(items)} item(s) in '{action.path or '.'}'.",
    }


def _exec_create_folder(
    action: ValidatedAction,
    root: Path,
    backup_run_dir: Path,
    allow_overwrite: bool,
) -> dict[str, Any]:
    if not action.path:
        raise ValueError("create_folder requires 'path'.")
    target, err = resolve_safe_path(action.path, root)
    if err or target is None:
        raise ValueError(err or "Invalid create_folder path.")
    created = _missing_dirs_to_create(target, root)
    target.mkdir(parents=True, exist_ok=True)
    return {
        "op": "create_folder",
        "path": str(target),
        "created_dirs": [str(p) for p in created],
        "message": f"Created folder '{action.path}'.",
    }


def _exec_move_or_rename(
    action: ValidatedAction,
    root: Path,
    backup_run_dir: Path,
    allow_overwrite: bool,
) -> dict[str, Any]:
    if not action.src or not action.dst:
        raise ValueError(f"{action.tool} requires 'src' and 'dst'.")
    src, src_err = resolve_safe_path(action.src, root)
    dst, dst_err = resolve_safe_path(action.dst, root)
    if src_err or src is None:
        raise ValueError(src_err or "Invalid src path.")
    if dst_err or dst is None:
        raise ValueError(dst_err or "Invalid dst path.")
    if not src.exists() or not src.is_file():
        raise FileNotFoundError(f"Source file not found: {action.src}")

    backup_overwritten: str | None = None
    same = _is_same_file(src, dst)
    if dst.exists() and not same:
        if not allow_overwrite:
            raise FileExistsError(f"Refusing to overwrite existing destination: {action.dst}")
        if dst.is_dir():
            raise IsADirectoryError(f"Destination is an existing directory: {action.dst}")
        backup_overwritten = str(_backup_file(dst, root, backup_run_dir))

    created_dirs = _missing_dirs_to_create(dst.parent, root)
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(src), str(dst))

    verb = "Renamed" if action.tool == "rename_file" else "Moved"
    return {
        "op": action.tool,
        "src": str(src),
        "dst": str(dst),
        "created_dirs": [str(p) for p in created_dirs],
        "backup_overwritten": backup_overwritten,
        "message": f"{verb} '{action.src}' -> '{action.dst}'.",
    }


def _exec_copy_file(
    action: ValidatedAction,
    root: Path,
    backup_run_dir: Path,
    allow_overwrite: bool,
) -> dict[str, Any]:
    if not action.src or not action.dst:
        raise ValueError("copy_file requires 'src' and 'dst'.")
    src, src_err = resolve_safe_path(action.src, root)
    dst, dst_err = resolve_safe_path(action.dst, root)
    if src_err or src is None:
        raise ValueError(src_err or "Invalid src path.")
    if dst_err or dst is None:
        raise ValueError(dst_err or "Invalid dst path.")
    if not src.exists() or not src.is_file():
        raise FileNotFoundError(f"Source file not found: {action.src}")

    backup_overwritten: str | None = None
    if dst.exists():
        if not allow_overwrite:
            raise FileExistsError(f"Refusing to overwrite existing destination: {action.dst}")
        if dst.is_dir():
            raise IsADirectoryError(f"Destination is an existing directory: {action.dst}")
        backup_overwritten = str(_backup_file(dst, root, backup_run_dir))

    created_dirs = _missing_dirs_to_create(dst.parent, root)
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)

    return {
        "op": "copy_file",
        "src": str(src),
        "dst": str(dst),
        "created_dirs": [str(p) for p in created_dirs],
        "backup_overwritten": backup_overwritten,
        "message": f"Copied '{action.src}' -> '{action.dst}'.",
    }


def _exec_delete_file(
    action: ValidatedAction,
    root: Path,
    backup_run_dir: Path,
    allow_overwrite: bool,
) -> dict[str, Any]:
    if not action.path:
        raise ValueError("delete_file requires 'path'.")
    target, err = resolve_safe_path(action.path, root)
    if err or target is None:
        raise ValueError(err or "Invalid delete_file path.")
    if not target.exists() or not target.is_file():
        raise FileNotFoundError(f"File not found for deletion: {action.path}")

    backup_path = _backup_file(target, root, backup_run_dir)
    target.unlink()
    return {
        "op": "delete_file",
        "path": str(target),
        "backup_path": str(backup_path),
        "message": f"Deleted '{action.path}' (backed up for Undo).",
    }


ToolFn = Callable[[ValidatedAction, Path, Path, bool], dict[str, Any]]

TOOL_DISPATCH: dict[str, ToolFn] = {
    "list_files": _exec_list_files,
    "create_folder": _exec_create_folder,
    "move_file": _exec_move_or_rename,
    "rename_file": _exec_move_or_rename,
    "copy_file": _exec_copy_file,
    "delete_file": _exec_delete_file,
}


def execute_actions(
    validated_actions: list[ValidatedAction],
    manifest: WorkflowManifest,
    allowed_root: str | Path,
    *,
    approved_ids: set[str] | None = None,
    runtime_dir: Path | None = None,
    continue_run: dict | None = None,
    stop_on_error: bool = False,
) -> dict[str, Any]:
    """Execute ALLOWED and explicitly approved NEEDS_APPROVAL actions and persist run record."""
    root = Path(allowed_root).resolve()
    approved = approved_ids or set()
    runs_dir, backups_dir, _ = _runtime_paths(runtime_dir)
    runs_dir.mkdir(parents=True, exist_ok=True)

    run_id = f"{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}_{uuid.uuid4().hex[:8]}"
    if continue_run is not None:
        # Extend only an intact, still-active journal from this same workflow.
        run_id = continue_run["run_id"]
        if not re.fullmatch(r"[0-9]{8}T[0-9]{6}Z_[a-f0-9]{8}", run_id):
            raise ValueError("Invalid run ID.")
        saved = json.loads((runs_dir / f"{run_id}.json").read_text(encoding="utf-8"))
        if (saved != continue_run or saved["undone"] or saved["root"] != str(root)
                or saved["workflow_id"] != manifest.id or saved["errors"] or saved["skipped"]
                or _undo_state(saved, backups_dir)[0] != saved.get("undo_state")):
            raise ValueError("Run changed before packaging. Start again.")
    backup_run_dir = backups_dir / run_id

    executed_ops: list[dict[str, Any]] = list(continue_run["operations"]) if continue_run else []
    errors: list[dict[str, str]] = []
    skipped: list[dict[str, str]] = []

    for action in validated_actions:
        if stop_on_error and (errors or skipped):
            break
        if action.status == "BLOCKED":
            reason = action.block_reason or "Blocked by Zero-Trust Safety Gateway."
            append_audit("BLOCKED", action.tool, f"{action.id}: {reason}", runtime_dir=runtime_dir)
            skipped.append({"id": action.id, "tool": action.tool, "reason": reason})
            continue

        if action.status == "NEEDS_APPROVAL":
            if action.id not in approved:
                reason = "Skipped because approval checkbox was not selected."
                append_audit("BLOCKED", action.tool, f"{action.id}: {reason}", runtime_dir=runtime_dir)
                skipped.append({"id": action.id, "tool": action.tool, "reason": reason})
                continue
            append_audit(
                "APPROVED",
                action.tool,
                f"{action.id}: User explicitly approved '{action.tool}'.",
                runtime_dir=runtime_dir,
            )

        # Defense-in-depth manifest check before dispatch.
        if action.tool not in manifest.allowed_tools:
            reason = f"Tool '{action.tool}' is not in manifest.allowed_tools."
            append_audit("BLOCKED", action.tool, f"{action.id}: {reason}", runtime_dir=runtime_dir)
            skipped.append({"id": action.id, "tool": action.tool, "reason": reason})
            continue

        fn = TOOL_DISPATCH.get(action.tool)
        if fn is None:
            reason = f"No safe executor primitive registered for '{action.tool}'."
            append_audit("ERROR", action.tool, f"{action.id}: {reason}", runtime_dir=runtime_dir)
            errors.append({"id": action.id, "tool": action.tool, "error": reason})
            continue

        allow_overwrite = (
            "overwrite_file" in manifest.allowed_tools
            and (action.status == "ALLOWED" or action.id in approved)
        )

        try:
            op_record = fn(action, root, backup_run_dir, allow_overwrite)
            op_record["action_id"] = action.id
            executed_ops.append(op_record)
            append_audit("EXECUTED", action.tool, op_record["message"], runtime_dir=runtime_dir)
        except Exception as exc:
            err_msg = str(exc)
            errors.append({"id": action.id, "tool": action.tool, "error": err_msg})
            append_audit("ERROR", action.tool, f"{action.id}: {err_msg}", runtime_dir=runtime_dir)

    run_record = {
        "run_id": run_id,
        "timestamp": _utc_now_iso(),
        "workflow_id": manifest.id,
        "workflow_name": manifest.name,
        "root": str(root),
        "undone": False,
        "operations": executed_ops,
        "errors": errors,
        "skipped": skipped,
    }

    try:
        run_record["undo_state"] = _undo_state(run_record, backups_dir)[0]
    except (ValueError, OSError) as exc:
        run_record["undo_blocked"] = str(exc)
    run_file = runs_dir / f"{run_id}.json"
    temporary = run_file.with_suffix(".tmp")
    temporary.write_text(json.dumps(run_record, indent=2), encoding="utf-8")
    temporary.replace(run_file)
    return run_record


def _remove_empty_dirs(dir_paths: list[str], root: Path) -> int:
    """Remove directories in reverse order only if they exist, sit inside root, and are empty."""
    removed = 0
    for raw in reversed(dir_paths):
        d = Path(raw).resolve()
        if d == root or not d.is_relative_to(root):
            continue
        if d.exists() and d.is_dir():
            try:
                if not any(d.iterdir()):
                    d.rmdir()
                    removed += 1
            except OSError:
                continue
    return removed


def _fingerprint(path: Path) -> str:
    if path.is_symlink() or path.resolve() != path.absolute():
        raise ValueError(f"Redirected path: {path}")
    if not path.exists():
        return "absent"
    if not path.is_file():
        raise ValueError(f"Expected a file: {path}")
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            digest.update(block)
    return digest.hexdigest()


def _undo_state(record, backups):
    root = Path(record["root"]).absolute()
    if root.resolve() != root or not root.is_dir():
        raise ValueError("Workspace missing or redirected.")
    backup_root = (backups / record["run_id"]).absolute()
    state, preview = {}, []
    for op in reversed(record["operations"]):
        kind = op["op"]
        if kind == "list_files":
            continue
        for raw in op.get("created_dirs", []):
            directory = Path(raw).absolute()
            if root not in directory.parents or directory.resolve() != directory:
                raise ValueError("Invalid directory in history.")
            preview.append(f"Remove only if empty: {directory}")
        if kind == "create_folder":
            continue
        if kind not in ("copy_file", "move_file", "rename_file", "delete_file"):
            raise ValueError("Unknown operation.")
        target = Path(op.get("dst") or op["path"]).absolute()
        paths = [target]
        backup = op.get("backup_overwritten") or op.get("backup_path")
        if kind in ("move_file", "rename_file"):
            source = Path(op["src"]).absolute()
            paths.append(source)
            preview.append(f"Move {target} back to {source}")
        elif not backup:
            preview.append(f"Remove copy: {target}")
        for path in paths:
            if root not in path.parents:
                raise ValueError("File outside workspace.")
            state[str(path)] = _fingerprint(path)
        if backup:
            saved = Path(backup).absolute()
            if saved != backup_root / target.relative_to(root) or not saved.is_file():
                raise ValueError(f"Missing or invalid backup for {target}")
            state[str(saved)] = _fingerprint(saved)
            preview.append(f"Restore previous file: {target}")
    return state, preview


def undo_run(run_id: str, *, confirm=None, runtime_dir: Path | None = None) -> dict[str, Any]:
    """Reverse all recorded filesystem operations for a run in reverse order."""
    if not re.fullmatch(r"[0-9]{8}T[0-9]{6}Z_[a-f0-9]{8}", run_id):
        raise ValueError("Invalid run ID.")
    runs_dir, backups, _ = _runtime_paths(runtime_dir)
    run_file = runs_dir / f"{run_id}.json"
    if not run_file.exists():
        raise FileNotFoundError(f"Run record not found: {run_id}")

    record = json.loads(run_file.read_text(encoding="utf-8"))
    if record.get("undone"):
        return {
            "run_id": run_id,
            "already_undone": True,
            "restored": 0,
            "errors": [],
            "message": f"Run {run_id} was already undone.",
        }

    if record.get("run_id") != run_id or "undo_state" not in record:
        raise ValueError("No verified snapshot for this run. Undo blocked.")
    state, preview = _undo_state(record, backups)
    if state != record["undo_state"]:
        raise ValueError("Output or backup changed since execution. Undo blocked.")
    if confirm is not None and not confirm(preview):
        return {"message": "Cancelled. No files changed.", "restored": 0, "errors": []}
    if _undo_state(record, backups)[0] != state:
        raise ValueError("Files changed during confirmation. Undo blocked.")
    root = Path(record["root"]).resolve()
    operations: list[dict[str, Any]] = record.get("operations", [])
    restored = 0
    errors: list[str] = []

    for op in reversed(operations):
        kind = op.get("op")
        try:
            if kind == "delete_file":
                target = Path(op["path"])
                backup = Path(op["backup_path"])
                if backup.exists():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(backup, target)
                    restored += 1

            elif kind == "copy_file":
                dst = Path(op["dst"])
                if dst.exists() and dst.is_file():
                    dst.unlink()
                    restored += 1
                backup_over = op.get("backup_overwritten")
                if backup_over and Path(backup_over).exists():
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(backup_over, dst)
                _remove_empty_dirs(op.get("created_dirs", []), root)

            elif kind in {"move_file", "rename_file"}:
                src = Path(op["src"])
                dst = Path(op["dst"])
                if dst.exists():
                    src.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(dst), str(src))
                    restored += 1
                backup_over = op.get("backup_overwritten")
                if backup_over and Path(backup_over).exists():
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(backup_over, dst)
                _remove_empty_dirs(op.get("created_dirs", []), root)

            elif kind == "create_folder":
                created_dirs = list(op.get("created_dirs", []))
                if _remove_empty_dirs(created_dirs, root) > 0:
                    restored += 1
        except Exception as exc:
            errors.append(f"{kind} ({op.get('action_id', '?')}): {exc}")

    if errors:
        append_audit("FAILED", "undo_run", str(errors), runtime_dir=runtime_dir)
        return {"message": "Incomplete undo. Inspect files.", "restored": restored, "errors": errors}
    record["undone"] = True
    record["undone_at"] = _utc_now_iso()
    run_file.write_text(json.dumps(record, indent=2), encoding="utf-8")

    msg = f"Undid run {run_id}: reversed {restored} operation(s)."
    if errors:
        msg += f" Encountered {len(errors)} error(s)."
    append_audit("UNDONE", "undo_run", msg, runtime_dir=runtime_dir)

    return {
        "run_id": run_id,
        "already_undone": False,
        "restored": restored,
        "errors": errors,
        "message": msg,
    }


def list_runs(*, runtime_dir: Path | None = None) -> list[dict[str, Any]]:
    """List persisted run records newest-first."""
    runs_dir, _, _ = _runtime_paths(runtime_dir)
    if not runs_dir.exists():
        return []
    records: list[dict[str, Any]] = []
    for path in sorted(runs_dir.glob("*.json"), reverse=True):
        try:
            records.append(json.loads(path.read_text(encoding="utf-8")))
        except Exception:
            continue
    return sorted(records, key=lambda r: r.get("timestamp", ""), reverse=True)


def get_latest_undoable_run(*, runtime_dir: Path | None = None) -> dict[str, Any] | None:
    """Return the most recent run record that has executed operations and is not yet undone."""
    for record in list_runs(runtime_dir=runtime_dir):
        if not record.get("undone") and record.get("operations"):
            # Only consider runs that performed at least one mutating operation.
            if any(op.get("op") != "list_files" for op in record["operations"]):
                return record
    return None
