"""Run python benchmark.py for an offline rehearsal, then --measure for a study."""
import argparse
import csv
import os
from pathlib import Path
from shutil import copytree
from statistics import median
from time import perf_counter
from uuid import uuid4

from context_pack import labpack as lab

BASE = Path(__file__).resolve().parent
TASK = """Prepare DSA Lab 04. Use the revised report (v2). Leave sources unchanged.
Copy these files into the pre-created Ready/DEMO017_DSA_L04 folder:
  Lab04.java          -> Lab04.java
  Lab04_report_v2.pdf -> report.pdf
  Lab04_output.png    -> output.png
Ignore Lab03.java and the earlier PDF. Include exactly three files."""
FIELDS = ["round", "mode", "status", "seconds", "prompts", "reported_actions", "check"]


def inputs(root):
    files = {}
    for folder in ("Course", "Downloads"):
        if not (root / folder).is_dir():
            raise ValueError("Missing source folder")
        def visit(path):
            if lab.linked(path):
                raise ValueError("Linked input")
            if path.is_dir():
                for child in path.iterdir():
                    visit(child)
            elif path.is_file():
                files[path.relative_to(root)] = path.read_bytes()
        visit(root / folder)
    return files


def verify(root, before):
    if inputs(root) != before:
        return "originals changed"
    folder = root / lab.DEST
    if lab.linked(root / "Ready") or lab.linked(folder) or not folder.is_dir():
        return "invalid destination"
    expected = {"Lab04.java": "Lab04.java", "report.pdf": "Lab04_report_v2.pdf",
                "output.png": "Lab04_output.png"}
    if {p.name for p in folder.iterdir()} != set(expected):
        return "missing, extra or misnamed file"
    for name, source in expected.items():
        path = folder / name
        data = [v for k, v in before.items() if k.name == source]
        if lab.linked(path) or not path.is_file() or len(data) != 1 or path.read_bytes() != data[0]:
            return "incorrect " + name
    return "verified"


def schedule(modes):
    for i in range(3):
        for mode in modes[i % len(modes):] + modes[:i % len(modes)]:
            yield i + 1, mode


def trial(session, number, mode):
    folder = session / f"round-{number}-{mode}"
    root = folder / "workspace"
    sample = BASE / "lab_samples/B"
    inputs(sample)
    copytree(sample, root)
    # Move only synthetic inputs. Every method in a round sees the same layout.
    if number == 2:
        (root / "Course/Code").rename(root / "Course/Programs")
    if number == 3:
        (root / "Course/Evidence").rename(root / "Course/Results")
    (root / lab.DEST).mkdir(parents=True)
    before = inputs(root)
    print(f"\nRound {number} | {mode}\n{TASK}\nWorkspace: {root}")
    if mode == "manual":
        print("Use File Explorer. Copy, then rename the copies. Return here when finished.")
        if os.name == "nt":
            os.startfile(str(root))
    else:
        print("Answer LabPack prompts. Review permissions and select the revised report.")
    input("Press Enter to start timing. ")
    prompts = 0

    def ask(message):
        nonlocal prompts
        prompts += 1
        return input(message)

    start = perf_counter()
    try:
        status = "COMPLETE"
        if mode != "manual":
            status = lab.run(root, folder / "activity", ask=ask, ai=mode == "gemini",
                             preference="Prefer the revised v2 report." if mode == "gemini" else None)
        if status == "COMPLETE":
            if input("Press Enter when done, or type X to cancel. ").strip():
                status = "CANCEL"
    except (KeyboardInterrupt, EOFError):
        status = "INTERRUPTED"
    except Exception as exc:
        status = "ERROR-" + type(exc).__name__
    seconds = round(perf_counter() - start, 3)
    try:
        check = verify(root, before)
    except (OSError, ValueError):
        check = "could not verify"
    if status == "COMPLETE":
        status = "PASS" if check == "verified" else "FAIL"
    print(f"{status} | {seconds}s | {check}")
    return dict(round=number, mode=mode, seconds=seconds, status=status, check=check,
                prompts=prompts, reported_actions="")


def report(session, rows, modes, practice):
    with (session / "attempts.csv").open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    title = "PRACTICE ONLY" if practice else "Single-operator study"
    lines = [f"# LabPack | {title}", "", "Synthetic Lab 04, Windows CLI. Same input set per round.",
             "Times include decisions and final Enter. Setup and independent checks excluded.",
             "Prompts count app questions. Actions are optional self-reports, never inferred.",
             "See attempts.csv for every attempt including failures. Small sample, possible learning effects.", ""]
    times = {}
    for mode in modes:
        group = [r for r in rows if r["mode"] == mode]
        passed = [r["seconds"] for r in group if r["status"] == "PASS"]
        line = f"- {mode} | {len(passed)}/{len(group)} passed"
        if passed:
            line += f" | median successful time {median(passed):.3f} s"
        if len(passed) == 3:
            times[mode] = median(passed)
        lines.append(line)
    if not practice:
        for mode in modes[1:]:
            baseline = times.get("manual", 0)
            if baseline and mode in times:
                change = 100 * (baseline - times[mode]) / baseline
                lines.append(f"- {mode} vs manual | {abs(change):.1f}% "
                             + ("less time" if change > 0 else "more time" if change < 0 else "difference"))
            else:
                lines.append(f"- {mode} comparison withheld until both methods pass 3/3.")
    text = "\n".join(lines)
    (session / "summary.md").write_text(text + "\n", encoding="utf-8")
    print(text, "\nResults:", session)
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--measure", action="store_true", help="Three rounds instead of one rehearsal")
    parser.add_argument("--gemini", action="store_true", help="Include optional Gemini with per-run approval")
    args = parser.parse_args()
    modes = ["manual", "offline"] + (["gemini"] if args.gemini else [])
    parent = BASE / "runtime/benchmarks"
    if lab.linked(parent.parent) or lab.linked(parent):
        raise ValueError("Choose a non-linked runtime.")
    session = parent / (("study-" if args.measure else "practice-") + uuid4().hex[:8])
    session.mkdir(parents=True)
    print("Results:", session)
    print("Optional actions: count clicks, shortcuts and submitted answers. Count double-click as one.")
    print("Exclude timer controls. Leave blank if unsure. No keyboard or mouse monitoring.")
    rows = []
    for number, mode in schedule(modes):
        if not args.measure and number > 1:
            break
        row = trial(session, number, mode)
        rows.append(row)
        report(session, rows, modes, not args.measure)
        if row["status"] == "INTERRUPTED":
            break
        count = input("Optional action count (Enter to skip): ").strip()
        if count.isascii() and count.isdecimal() and len(count) <= 5:
            row["reported_actions"] = int(count)
            report(session, rows, modes, not args.measure)


if __name__ == "__main__":
    main()
