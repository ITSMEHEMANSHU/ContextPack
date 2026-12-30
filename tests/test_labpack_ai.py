import os
from shutil import copytree
from unittest.mock import patch

import pytest

from context_pack.labpack import BASE, DEST, candidates, run
from context_pack.models import PlannedAction


@pytest.fixture
def demo(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-only")
    root = tmp_path / "B"
    copytree(BASE / "lab_samples/B", root)
    steps = [PlannedAction(id=name, tool="copy_file", src=paths[-1], dst=f"{DEST}/{name}")
             for name, paths in candidates(root).items()]
    with patch("context_pack.planner.generate_plan", return_value=steps) as model:
        yield root, steps, model


def play(root, replies):
    answers = iter(replies)
    return run(root, root.parent / "log", lambda _: next(answers), lambda _: None,
               ai=True, preference="Prefer the revised report")


def test_user_overrides_ai(demo):
    root, _, model = demo
    assert play(root, "yy1y") == "COMPLETE"
    sent = model.call_args.args[1]["choices"]
    assert sent == {f"{DEST}/{k}": v for k, v in candidates(root).items()}
    assert model.call_args.kwargs["user_instruction"] == "Prefer the revised report"
    assert (root / DEST / "report.pdf").read_bytes() == (root / "Downloads/Lab04_report.pdf").read_bytes()


@pytest.mark.parametrize("replies", ["n", "yn"])
def test_consent_required(demo, replies):
    root, _, model = demo
    assert play(root, replies) == "CANCEL"
    model.assert_not_called()
    assert not (root / DEST).exists()


@pytest.mark.parametrize("bad", ["invented", "delete", "outside", "duplicate", "missing", "timeout"])
def test_reject_invalid(demo, bad):
    root, steps, model = demo
    if bad == "invented":
        steps[0].src = "Course/Code/Lab04_imaginary.java"
    elif bad == "delete":
        steps[0].tool = "delete_file"
    elif bad == "outside":
        steps[0].dst = "../Outside/keep.txt"
    elif bad == "duplicate":
        steps.append(steps[0])
    elif bad == "missing":
        steps.pop()
    else:
        model.side_effect = TimeoutError("sensitive-test-value")
    assert play(root, "yy") == "STOP"
    assert not (root / DEST).exists()
    assert "sensitive-test-value" not in (root.parent / "log/audit_log.jsonl").read_text()


def test_no_key(demo, monkeypatch):
    root, _, model = demo
    monkeypatch.setenv("GEMINI_API_KEY", "")
    assert play(root, "yy") == "STOP"
    model.assert_not_called()
