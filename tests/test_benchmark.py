from shutil import copyfile
import pytest
import benchmark as b


def simulate(monkeypatch, tmp_path, mode, *, wrong=False):
    def answer(prompt):
        if prompt.startswith("Press Enter to start") and mode == "manual":
            root = next(tmp_path.glob("round-*/workspace"))
            for name, target in [("Lab04.java", "Lab04.java"), ("Lab04_report_v2.pdf", "report.pdf"),
                                 ("Lab04_output.png", "output.png")]:
                copyfile(next(root.rglob(name)), root / b.lab.DEST / target)
        if prompt.startswith("Choose"):
            return "1" if wrong else "2"
        return "" if prompt.startswith("Press") else "y"
    monkeypatch.setattr(b.os, "startfile", lambda _: None, raising=False)
    monkeypatch.setattr("builtins.input", answer)
    monkeypatch.setattr(b.lab, "recommend", lambda *args: {})
    return b.trial(tmp_path, 1, mode)


@pytest.mark.parametrize("mode", ["manual", "offline", "gemini"])
def test_success(monkeypatch, tmp_path, mode):
    row = simulate(monkeypatch, tmp_path, mode)
    assert row["status"] == "PASS"
    assert row["prompts"] == {"manual": 0, "offline": 3, "gemini": 4}[mode]


def test_wrong_report(monkeypatch, tmp_path):
    row = simulate(monkeypatch, tmp_path, "offline", wrong=True)
    assert row["status"] == "FAIL" and row["check"] == "incorrect report.pdf"


def test_extra_file_and_changed_source(monkeypatch, tmp_path):
    simulate(monkeypatch, tmp_path, "manual")
    root = next(tmp_path.glob("round-*/workspace"))
    before = b.inputs(root)
    (root / b.lab.DEST / "extra.txt").write_text("unexpected")
    assert "extra" in b.verify(root, before)
    (root / "Downloads/Lab04_report.pdf").write_text("edit")
    assert b.verify(root, before) == "originals changed"


def test_report(tmp_path):
    modes = ["manual", "offline", "gemini"]
    rows = [dict(round=i, mode=m, seconds=20 if m == "manual" else 10, status="PASS")
            for i, m in b.schedule(modes)]
    assert len(rows) == 9
    assert "%" not in b.report(tmp_path, rows, modes, True)
    rows[-1]["status"] = "STOP"
    result = b.report(tmp_path, rows, modes, False)
    assert "withheld" in result and "50.0% less time" in result
    assert "STOP" in (tmp_path / "attempts.csv").read_text()
