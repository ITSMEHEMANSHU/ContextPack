"""Stage user-selected synthetic data under a unique local run directory."""
import base64
import binascii
import re
from pathlib import Path, PureWindowsPath
from uuid import uuid4

from .labpack import linked

LIMIT = 12 * 1024 * 1024


def stage(runtime: Path, items):
    """Validate the whole batch before writing anything. Never accept an output path."""
    payload = {}
    used = 0
    for item in items:
        parts = item.name.split("/")
        if len(parts) > 10 or any(
            not re.fullmatch(r"[\w .()_-]{1,90}", part)
            or part.startswith((".", " ")) or part.endswith((".", " "))
            or PureWindowsPath(part).is_reserved()
            or part.casefold() in {"ready", "runtime", "outside", "node_modules"}
            for part in parts
        ):
            raise ValueError("Invalid file or folder name.")
        filename = Path(parts[-1])
        if filename.suffix.lower() not in {".java", ".pdf", ".png"} or not re.search(
            r"(?<![a-z0-9])lab[_ -]?0?4(?![a-z0-9])", filename.stem, re.I
        ):
            raise ValueError("Only Lab 04 Java, PDF and PNG inputs are supported.")
        try:
            data = base64.b64decode(item.content, validate=True)
        except (ValueError, binascii.Error):
            raise ValueError("Invalid file data.") from None
        used += len(data)
        if not data or used > LIMIT:
            raise ValueError("Use non-empty files totalling at most 12 MiB.")
        key = tuple(p.casefold() for p in parts)
        if any(key[:len(k)] == k or k[:len(key)] == key for k in payload):
            raise ValueError("Conflicting paths in selected files.")
        payload[key] = (parts, data)

    area = runtime / "custom"
    if linked(runtime) or linked(area):
        raise ValueError("Linked runtime refused.")
    root = area / uuid4().hex
    root.mkdir(parents=True, exist_ok=False)
    (root / "Downloads").mkdir()
    for parts, data in payload.values():
        target = root.joinpath("Course", *parts)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as handle:
            handle.write(data)
    return root
