"""Workflow 2 (chained): verify outputs, build a ZIP archive, and draft a local .eml email.

Never sends emails automatically. Saves a safe RFC 822 draft with `X-Unsent: 1`
inside the verified submission folder so the user can review and send manually.
"""

from __future__ import annotations

import hashlib
import zipfile
from datetime import datetime, timezone
from email.message import EmailMessage
from pathlib import Path
from typing import Any

from .executor import append_audit

SUMMARY_NAME = "submission_summary.txt"
EMAIL_DRAFT_NAME = "submission_draft.eml"


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _zip_name_for_dest(dest: str) -> str:
    return f"{Path(dest).name}.zip"


def _build_summary_text(
    folder_name: str,
    zip_name: str,
    entries: list[dict[str, Any]],
    timestamp: str,
    lang: str,
) -> str:
    if lang == "hi":
        lines = [
            f"ContextPack सबमिशन सारांश — {folder_name}",
            f"सत्यापन समय (UTC): {timestamp}",
            f"ZIP पैकेज: {zip_name}",
            "स्थिति: सभी 3 फ़ाइलें सत्यापित और ZIP में सुरक्षित हैं।",
            "",
            "शामिल फ़ाइलें:",
        ]
        for item in entries:
            lines.append(
                f"  - {item['name']} ({item['size_bytes']} बाइट्स) | SHA-256: {item['sha256'][:16]}..."
            )
        lines.extend(
            [
                "",
                "नोट: यह ईमेल केवल ड्राफ्ट (.eml) के रूप में सहेजा गया है। इसे स्वतः नहीं भेजा गया है।",
            ]
        )
        return "\n".join(lines) + "\n"

    lines = [
        f"ContextPack Submission Summary — {folder_name}",
        f"Verified at (UTC): {timestamp}",
        f"ZIP Archive: {zip_name}",
        "Status: All 3 required files verified and packaged.",
        "",
        "Included files:",
    ]
    for item in entries:
        lines.append(
            f"  - {item['name']} ({item['size_bytes']} bytes) | SHA-256: {item['sha256'][:16]}..."
        )
    lines.extend(
        [
            "",
            "Note: Email saved locally as a draft (.eml). Nothing was sent automatically.",
        ]
    )
    return "\n".join(lines) + "\n"


def _build_email_draft(
    folder_name: str,
    zip_name: str,
    zip_bytes: bytes,
    entries: list[dict[str, Any]],
    lang: str,
    recipient: str,
) -> bytes:
    msg = EmailMessage()
    msg["To"] = recipient
    msg["X-Unsent"] = "1"

    file_list = "\n".join(f"- {item['name']} ({item['size_bytes']} bytes)" for item in entries)
    if lang == "hi":
        msg["Subject"] = f"सबमिशन: {folder_name} (सत्यापित पैकेज)"
        body = (
            "नमस्ते,\n\n"
            f"कृपया {folder_name} के लिए सत्यापित असाइनमेंट सबमिशन संलग्न ZIP फ़ाइल ({zip_name}) में प्राप्त करें।\n\n"
            "शामिल फ़ाइलें:\n"
            f"{file_list}\n\n"
            "धन्यवाद।"
        )
    else:
        msg["Subject"] = f"Submission: {folder_name} (Verified Package)"
        body = (
            "Hello,\n\n"
            f"Please find the verified assignment submission for {folder_name} attached as {zip_name}.\n\n"
            "Included files:\n"
            f"{file_list}\n\n"
            "Best regards,"
        )

    msg.set_content(body, charset="utf-8")
    msg.add_attachment(
        zip_bytes,
        maintype="application",
        subtype="zip",
        filename=zip_name,
    )
    return msg.as_bytes()


def package_submission(
    root: Path,
    dest: str,
    roles: dict[str, str],
    *,
    lang: str = "en",
    recipient: str = "instructor@example.edu",
    runtime: Path | None = None,
) -> dict[str, Any]:
    """Bundle verified LabPack outputs into a ZIP, summary TXT, and local .eml email draft."""
    target_dir = (root / dest).resolve()
    canonical_root = root.resolve()
    if not target_dir.is_relative_to(canonical_root):
        raise ValueError("Chained packager refused out-of-scope destination.")
    if not target_dir.exists() or not target_dir.is_dir():
        raise FileNotFoundError(f"Verified submission folder not found: {dest}")

    folder_name = target_dir.name
    zip_name = _zip_name_for_dest(dest)
    required_names = list(roles.values())

    entries: list[dict[str, Any]] = []
    file_bytes_map: dict[str, bytes] = {}
    for name in required_names:
        file_path = target_dir / name
        if file_path.is_symlink() or not file_path.is_file():
            raise FileNotFoundError(f"Missing or invalid required submission file: {name}")
        data = file_path.read_bytes()
        file_bytes_map[name] = data
        entries.append(
            {
                "name": name,
                "size_bytes": len(data),
                "sha256": _sha256_bytes(data),
            }
        )

    zip_path = target_dir / zip_name
    with zipfile.ZipFile(zip_path, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, data in file_bytes_map.items():
            zf.writestr(name, data)

    # Verify ZIP integrity against original file bytes.
    with zipfile.ZipFile(zip_path, mode="r") as zf:
        zip_names = set(zf.namelist())
        if zip_names != set(required_names):
            raise ValueError("ZIP verification failed: unexpected archive contents.")
        for name, expected_bytes in file_bytes_map.items():
            if zf.read(name) != expected_bytes:
                raise ValueError(f"ZIP verification failed: byte mismatch for {name}.")

    timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    summary_text = _build_summary_text(folder_name, zip_name, entries, timestamp, lang)
    summary_path = target_dir / SUMMARY_NAME
    summary_path.write_text(summary_text, encoding="utf-8")

    zip_bytes = zip_path.read_bytes()
    eml_bytes = _build_email_draft(folder_name, zip_name, zip_bytes, entries, lang, recipient)
    eml_path = target_dir / EMAIL_DRAFT_NAME
    eml_path.write_bytes(eml_bytes)

    if runtime is not None:
        append_audit(
            "CHAINED",
            "packager",
            f"Created verified {zip_name}, {SUMMARY_NAME}, and draft {EMAIL_DRAFT_NAME} (lang={lang}).",
            runtime_dir=runtime,
        )

    return {
        "zip_name": zip_name,
        "zip_size_bytes": len(zip_bytes),
        "eml_name": EMAIL_DRAFT_NAME,
        "summary_name": SUMMARY_NAME,
        "summary_text": summary_text,
        "lang": lang,
        "files": entries,
    }
