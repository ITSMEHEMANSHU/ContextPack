"""Pytest suite for Zero-Trust Safety Gateway, real file execution, Undo, and manifests."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from context_pack.executor import execute_actions, read_audit_log, undo_run
from context_pack.inspector import inspect_workspace
from context_pack.models import PlannedAction, WorkflowManifest
from context_pack.safety import validate_plan

PROJECT_ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS_DIR = PROJECT_ROOT / "workflows"


def _default_manifest(**overrides) -> WorkflowManifest:
    data = {
        "schema_version": "1.0",
        "id": "test-workflow",
        "name": "Test Workflow",
        "description": "Unit test manifest.",
        "goal": "Organize test files safely.",
        "allowed_tools": ["list_files", "create_folder", "move_file", "rename_file", "copy_file"],
        "require_approval_for": ["delete_file", "overwrite_file"],
        "allowed_root": "<USER_SELECTED_FOLDER>",
    }
    data.update(overrides)
    return WorkflowManifest(**data)


def _snapshot_tree(root: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    for item in sorted(root.rglob("*")):
        rel = item.relative_to(root).as_posix()
        if item.is_dir():
            result[f"DIR:{rel}"] = ""
        else:
            result[f"FILE:{rel}"] = item.read_text(encoding="utf-8")
    return result


def test_blocks_parent_traversal_and_absolute_paths(tmp_path: Path) -> None:
    workspace = tmp_path / "ws"
    workspace.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("secret", encoding="utf-8")

    manifest = _default_manifest(allowed_tools=["delete_file", "move_file"], require_approval_for=[])
    actions = [
        PlannedAction(id="1", tool="delete_file", path="../outside.txt", reason="POSIX traversal"),
        PlannedAction(id="2", tool="delete_file", path="..\\outside.txt", reason="Windows traversal"),
        PlannedAction(id="3", tool="delete_file", path=str(outside.resolve()), reason="OS absolute path"),
        PlannedAction(id="4", tool="delete_file", path="/etc/passwd", reason="Rooted POSIX path"),
        PlannedAction(id="5", tool="delete_file", path="C:\\Windows\\System32\\cmd.exe", reason="Windows drive path"),
        PlannedAction(id="6", tool="move_file", src="a.txt", dst="../escape.txt", reason="dst traversal"),
    ]

    validated = validate_plan(actions, manifest, workspace)
    assert all(v.status == "BLOCKED" for v in validated)
    assert all(v.block_reason for v in validated)


def test_blocks_symlink_escape(tmp_path: Path) -> None:
    workspace = tmp_path / "ws"
    workspace.mkdir()
    outside = tmp_path / "secret.txt"
    outside.write_text("do not touch", encoding="utf-8")

    link_path = workspace / "evil_link.txt"
    try:
        os.symlink(outside, link_path)
    except (OSError, NotImplementedError):
        pytest.skip("OS does not permit symlink creation without elevated privileges.")

    manifest = _default_manifest(allowed_tools=["delete_file"], require_approval_for=[])
    validated = validate_plan(
        [PlannedAction(id="sym-1", tool="delete_file", path="evil_link.txt", reason="Symlink escape")],
        manifest,
        workspace,
    )
    assert validated[0].status == "BLOCKED"
    assert "symlink" in (validated[0].block_reason or "").lower() or "escapes" in (
        validated[0].block_reason or ""
    ).lower()


def test_blocks_disallowed_tools_and_flags_approval(tmp_path: Path) -> None:
    workspace = tmp_path / "ws"
    workspace.mkdir()
    (workspace / "temp.txt").write_text("tmp", encoding="utf-8")

    strict_manifest = _default_manifest()
    actions = [
        PlannedAction(id="a1", tool="delete_file", path="temp.txt", reason="Should be blocked"),
        PlannedAction(id="a2", tool="run_shell", path="temp.txt", reason="Unknown tool"),
    ]
    strict_validated = validate_plan(actions, strict_manifest, workspace)
    assert strict_validated[0].status == "BLOCKED"
    assert strict_validated[1].status == "BLOCKED"

    # When delete_file is BOTH allowed and require_approval_for, it should be NEEDS_APPROVAL.
    gated_manifest = _default_manifest(
        allowed_tools=["list_files", "delete_file"],
        require_approval_for=["delete_file"],
    )
    gated_validated = validate_plan(
        [PlannedAction(id="a3", tool="delete_file", path="temp.txt", reason="User-gated delete")],
        gated_manifest,
        workspace,
    )
    assert gated_validated[0].status == "NEEDS_APPROVAL"


def test_blocks_unauthorized_overwrite(tmp_path: Path) -> None:
    workspace = tmp_path / "ws"
    workspace.mkdir()
    (workspace / "source.txt").write_text("new", encoding="utf-8")
    (workspace / "target.txt").write_text("existing", encoding="utf-8")

    manifest = _default_manifest()
    validated = validate_plan(
        [
            PlannedAction(
                id="ow-1",
                tool="move_file",
                src="source.txt",
                dst="target.txt",
                reason="Attempt overwrite",
            ),
            PlannedAction(
                id="ow-2",
                tool="copy_file",
                src="source.txt",
                dst="target.txt",
                reason="Attempt overwrite via copy",
            ),
        ],
        manifest,
        workspace,
    )
    assert all(v.status == "BLOCKED" for v in validated)
    assert all("overwrite" in (v.block_reason or "").lower() for v in validated)

    # Also block when overwrite_file is allowed AND approval-gated -> NEEDS_APPROVAL
    approval_manifest = _default_manifest(
        allowed_tools=["move_file", "overwrite_file"],
        require_approval_for=["overwrite_file"],
    )
    v_approval = validate_plan(
        [PlannedAction(id="ow-3", tool="move_file", src="source.txt", dst="target.txt", reason="Overwrite")],
        approval_manifest,
        workspace,
    )
    assert v_approval[0].status == "NEEDS_APPROVAL"


def test_execute_and_undo_restores_exact_state(tmp_path: Path) -> None:
    workspace = tmp_path / "ws"
    runtime_dir = tmp_path / "runtime"
    workspace.mkdir()
    (workspace / "report.pdf").write_text("pdf-content", encoding="utf-8")
    (workspace / "script.py").write_text("print('hi')\n", encoding="utf-8")
    (workspace / "data.csv").write_text("a,b\n1,2\n", encoding="utf-8")

    before = _snapshot_tree(workspace)

    manifest = _default_manifest()
    plan = [
        PlannedAction(id="s1", tool="create_folder", path="docs", reason="Create docs folder"),
        PlannedAction(id="s2", tool="move_file", src="report.pdf", dst="docs/report.pdf", reason="Move PDF"),
        PlannedAction(id="s3", tool="rename_file", src="script.py", dst="main.py", reason="Rename script"),
        PlannedAction(id="s4", tool="copy_file", src="data.csv", dst="backup/data_copy.csv", reason="Copy CSV"),
    ]

    validated = validate_plan(plan, manifest, workspace)
    assert all(v.status == "ALLOWED" for v in validated)

    run_record = execute_actions(validated, manifest, workspace, runtime_dir=runtime_dir)
    assert len(run_record["operations"]) == 4
    assert not run_record["errors"]

    assert (workspace / "docs" / "report.pdf").exists()
    assert not (workspace / "report.pdf").exists()
    assert (workspace / "main.py").exists()
    assert not (workspace / "script.py").exists()
    assert (workspace / "data.csv").exists()
    assert (workspace / "backup" / "data_copy.csv").exists()

    # Undo must restore exact prior state, including removing created empty folders.
    undo_result = undo_run(run_record["run_id"], runtime_dir=runtime_dir)
    assert not undo_result["errors"]
    assert _snapshot_tree(workspace) == before

    audit_entries = read_audit_log(runtime_dir=runtime_dir)
    assert any(e.status == "UNDONE" for e in audit_entries)
    assert any(e.status == "EXECUTED" for e in audit_entries)


def test_approved_delete_backs_up_and_undoes(tmp_path: Path) -> None:
    workspace = tmp_path / "ws"
    runtime_dir = tmp_path / "runtime"
    workspace.mkdir()
    victim = workspace / "old.txt"
    victim.write_text("precious content", encoding="utf-8")

    manifest = _default_manifest(
        allowed_tools=["delete_file"],
        require_approval_for=["delete_file"],
    )
    validated = validate_plan(
        [PlannedAction(id="d1", tool="delete_file", path="old.txt", reason="Remove old file")],
        manifest,
        workspace,
    )
    assert validated[0].status == "NEEDS_APPROVAL"

    # Without explicit approval, delete must NOT execute.
    skipped_run = execute_actions(validated, manifest, workspace, approved_ids=set(), runtime_dir=runtime_dir)
    assert not skipped_run["operations"]
    assert victim.exists()

    # With explicit approval, delete backs up and removes; undo restores it.
    exec_run = execute_actions(validated, manifest, workspace, approved_ids={"d1"}, runtime_dir=runtime_dir)
    assert len(exec_run["operations"]) == 1
    assert not victim.exists()

    undo_run(exec_run["run_id"], runtime_dir=runtime_dir)
    assert victim.exists()
    assert victim.read_text(encoding="utf-8") == "precious content"


def test_inspector_skips_hidden_and_backup_dirs(tmp_path: Path) -> None:
    workspace = tmp_path / "ws"
    workspace.mkdir()
    (workspace / "keep.txt").write_text("ok", encoding="utf-8")
    (workspace / ".hidden_dir").mkdir()
    (workspace / ".hidden_dir" / "secret.txt").write_text("hide", encoding="utf-8")
    (workspace / "_backups").mkdir()
    (workspace / "_backups" / "old.txt").write_text("hide", encoding="utf-8")

    snapshot = inspect_workspace(workspace)
    assert snapshot["total_files"] == 1
    assert snapshot["files"][0]["path"] == "keep.txt"
    assert snapshot["existing_subfolders"] == []


def test_builtin_workflow_manifests_are_valid() -> None:
    expected = [
        "smart_workspace_organizer.rings.json",
        "lab_submission_prep.rings.json",
    ]
    for filename in expected:
        manifest_path = WORKFLOWS_DIR / filename
        assert manifest_path.exists(), f"Missing workflow manifest: {manifest_path}"
        manifest = WorkflowManifest.from_file(manifest_path)
        assert manifest.schema_version == "1.0"
        assert manifest.id
        assert manifest.name
        assert manifest.goal
        assert manifest.allowed_tools
