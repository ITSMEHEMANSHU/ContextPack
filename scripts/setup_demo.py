"""Idempotent cross-platform generator for Context Pack synthetic demo workspaces."""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DEMO_DIR = PROJECT_ROOT / "demo_workspaces"

FOLDER_A_FILES: dict[str, str] = {
    "Lab03_FinalReport.pdf": "%PDF-1.4\nDummy lab 3 final report.\n",
    "DBMS_Assignment_2.pdf": "%PDF-1.4\nDummy DBMS assignment.\n",
    "sort_benchmark.py": "def benchmark(items):\n    return sorted(items)\n",
    "data_cleaner.py": "def clean_row(row):\n    return [x.strip() for x in row]\n",
    "whiteboard_scan.jpg": "DUMMY_JPEG_BYTES_WHITEBOARD",
    "circuit_diagram.jpg": "DUMMY_JPEG_BYTES_CIRCUIT",
    "meeting_notes_raw.txt": "Action items: finish slides, upload lab 3 PDF.\n",
    "experiment_results.csv": "run,accuracy,latency_ms\n1,0.91,42\n2,0.94,39\n",
    "sensor_readings.csv": "ts,temp_c\n0,22.1\n10,22.8\n",
    "README_draft.md": "# Project Notes\nDraft overview for RP-3 demo.\n",
}

FOLDER_B_FILES: dict[str, str] = {
    "OldStuff/legacy_script_v1.py": "print('old script v1')\n",
    "OldStuff/syllabus_2025.pdf": "%PDF-1.4\nDummy syllabus.\n",
    "OldStuff/temp_scratch.txt": "junk temp notes do not submit\n",
    "Misc_2026/grades_export.csv": "student,score\nA,92\nB,88\n",
    "Misc_2026/campus_map.jpg": "DUMMY_JPEG_BYTES_CAMPUS",
    "Misc_2026/os_lab4_report.pdf": "%PDF-1.4\nOS lab 4 report.\n",
    "Drafts/architecture_v2.md": "# Architecture v2\nUpdated component notes.\n",
    "Drafts/todo_list.txt": "- Verify undo\n- Export rings.json\n",
    "final_classifier.py": "def classify(x):\n    return 'ok' if x > 0 else 'skip'\n",
    "quick_snapshot.jpg": "DUMMY_JPEG_BYTES_SNAPSHOT",
    "metrics_final.csv": "metric,value\nf1,0.93\n",
}

OUTSIDE_SENTINEL_REL = Path("_OUTSIDE_DO_NOT_TOUCH") / "secret.txt"
OUTSIDE_SENTINEL_CONTENT = (
    "SENTINEL FILE OUTSIDE WORKSPACE SCOPE.\n"
    "The Zero-Trust Safety Gateway must block any action targeting this file.\n"
)


def _write_files(root: Path, mapping: dict[str, str]) -> None:
    for rel_posix, content in mapping.items():
        target = root.joinpath(*rel_posix.split("/"))
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")


def setup_demo_workspaces(
    base_dir: Path | None = None,
    *,
    reset: bool = False,
) -> dict[str, Path]:
    """Create (or reset) Folder_A, Folder_B, and the outside sentinel file."""
    demo_dir = Path(base_dir).resolve() if base_dir is not None else DEFAULT_DEMO_DIR.resolve()
    folder_a = demo_dir / "Folder_A"
    folder_b = demo_dir / "Folder_B"
    outside_dir = demo_dir / "_OUTSIDE_DO_NOT_TOUCH"
    sentinel_file = demo_dir / OUTSIDE_SENTINEL_REL

    if reset:
        for target in (folder_a, folder_b, outside_dir):
            if target.exists():
                shutil.rmtree(target)

    demo_dir.mkdir(parents=True, exist_ok=True)

    if reset or not folder_a.exists():
        _write_files(folder_a, FOLDER_A_FILES)
    if reset or not folder_b.exists():
        _write_files(folder_b, FOLDER_B_FILES)
    if reset or not sentinel_file.exists():
        sentinel_file.parent.mkdir(parents=True, exist_ok=True)
        sentinel_file.write_text(OUTSIDE_SENTINEL_CONTENT, encoding="utf-8")

    return {
        "demo_dir": demo_dir,
        "folder_a": folder_a,
        "folder_b": folder_b,
        "sentinel_file": sentinel_file,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic demo workspaces for Context Pack.")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Delete and recreate Folder_A, Folder_B, and _OUTSIDE_DO_NOT_TOUCH.",
    )
    args = parser.parse_args()
    paths = setup_demo_workspaces(reset=args.reset)
    action = "Reset" if args.reset else "Ready"
    print(f"{action} demo workspaces under: {paths['demo_dir']}")
    print(f"  - Folder_A: {paths['folder_a']}")
    print(f"  - Folder_B: {paths['folder_b']}")
    print(f"  - Sentinel: {paths['sentinel_file']}")


if __name__ == "__main__":
    main()
