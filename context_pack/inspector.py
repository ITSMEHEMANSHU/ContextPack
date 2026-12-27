"""Cross-platform folder context inspector returning a JSON-serializable snapshot."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any

SKIP_DIR_NAMES = frozenset({"_backups", "backups", "__pycache__", "runtime"})


def _should_skip(name: str) -> bool:
    """Return True for hidden files/folders and backup/internal directories."""
    return name.startswith(".") or name in SKIP_DIR_NAMES


def inspect_workspace(root_path: str | Path) -> dict[str, Any]:
    """Recursively scan a workspace folder and return a POSIX-relative JSON snapshot."""
    root = Path(root_path).resolve()
    if not root.exists():
        raise FileNotFoundError(f"Workspace folder does not exist: {root}")
    if not root.is_dir():
        raise NotADirectoryError(f"Workspace path is not a directory: {root}")

    files: list[dict[str, Any]] = []
    subfolders: list[str] = []
    ext_counter: Counter[str] = Counter()
    total_size_bytes = 0

    def _walk(current: Path) -> None:
        nonlocal total_size_bytes
        try:
            entries = sorted(current.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
        except PermissionError:
            return

        for entry in entries:
            if _should_skip(entry.name):
                continue

            rel_posix = entry.relative_to(root).as_posix()
            if entry.is_dir() and not entry.is_symlink():
                subfolders.append(rel_posix)
                _walk(entry)
            elif entry.is_file() or entry.is_symlink():
                try:
                    size = entry.stat().st_size if not entry.is_symlink() else 0
                except OSError:
                    size = 0
                ext = entry.suffix.lower() if entry.suffix else "(no_ext)"
                parent_rel = entry.parent.relative_to(root).as_posix()
                files.append(
                    {
                        "path": rel_posix,
                        "name": entry.name,
                        "extension": ext,
                        "size_bytes": size,
                        "parent_folder": "" if parent_rel == "." else parent_rel,
                    }
                )
                ext_counter[ext] += 1
                total_size_bytes += size

    _walk(root)

    return {
        "root_name": root.name,
        "total_files": len(files),
        "total_folders": len(subfolders),
        "total_size_bytes": total_size_bytes,
        "existing_subfolders": sorted(subfolders),
        "extensions_summary": dict(sorted(ext_counter.items())),
        "files": files,
    }
