# Additional terminal workflows

Use synthetic data only. For Windows, follow the [README](../README.md) and activate the virtual environment. The generic organizer uses team-defined .rings.json manifests and requires Gemini for the run command. Initialize its synthetic folders with python scripts/setup_demo.py --reset only in a fresh demo workspace. Reset can discard demo changes. LabPack works without this step.

Undo is terminal-only. Check the preview and run ID before typing UNDO. Press Enter to cancel. Changed outputs, changed backups and records without a verified snapshot block automatic undo.

## Setup (macOS / Linux)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then set GEMINI_API_KEY
python scripts/setup_demo.py --reset
```

## Generic organizer demo

```bash
# 1. List portable .rings.json workflow manifests
python cli.py workflows

# 2. Inspect, plan, dry-run validate, and execute on Folder_A
python cli.py run --workflow smart-workspace-organizer --target demo_workspaces/Folder_A

# 3. Trigger a live Zero-Trust Safety Gateway block (no API key needed)
python cli.py test-unsafe --target demo_workspaces/Folder_A

# 4. View the plain-language audit log
python cli.py log

# 5. Review the latest run ID and preview before typing UNDO
python cli.py undo

# 6. Run the exact same .rings.json on Folder_B (different layout — proves portability)
python cli.py run --workflow smart-workspace-organizer --target demo_workspaces/Folder_B
```

## Other Commands

```bash
python cli.py                                  # Interactive workflow menu
python cli.py run --workflow workflows/lab_submission_prep.rings.json --target demo_workspaces/Folder_B --prompt "Prioritize PDFs and Python scripts"
python cli.py undo --run-id <run_id>           # Undo a specific run
python cli.py log --limit 50                   # Show more audit entries
python cli.py reset-demo                       # Reset Folder_A, Folder_B, and sentinel file
pytest -v                                      # Run unit & safety tests
```

## LabPack offline demo

With dependencies installed, run `python cli.py labpack B`. Approve the folder scope,
choose the revised report (2), and approve the preview. Inspect the three verified
copies under `runtime/lab_samples/B/Ready/DEMO017_DSA_L04`. Source samples stay clean.
Run `python cli.py log` to inspect decisions. No model or API key is used by this demo.
Matching uses Lab 04 filenames and file types. Use synthetic data only.

- A handles one file per role.
- Missing pauses for a screenshot. Add it under runtime/lab_samples/Missing/Downloads and rerun.
- Conflict requires typing REPLACE before overwriting the old report.
- `python cli.py labpack A --block` checks a forbidden delete against the safety policy.

### Optional Gemini recommendations

Set GEMINI_API_KEY in a local, untracked .env file. Optionally set GEMINI_MODEL.
Use synthetic samples and preferences only. Provider usage may incur charges.

    python cli.py labpack B --ai --prompt "Prefer the revised PDF"
    python cli.py labpack B --ai --prompt "Prefer the original draft"

Inspect the candidates before consenting. Gemini receives the listed relative names,
expected destinations and preference, never document bytes. Check whether the suggestion
changes. Pick a report yourself and approve the preview. Existing outputs need separate
REPLACE approvals. A rejected model plan stops before copying. Omit --ai and --prompt
for the offline demo. The automated recommendation tests use simulated responses.
