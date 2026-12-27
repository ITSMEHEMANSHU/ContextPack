# Context Pack

Portable, adaptive, zero-trust agentic workflow runner for **RP-3 ("Build Once, Share Forever: Installable Agentic Workflows for Students and Developers")**.

Workflows are packaged as reusable `.rings.json` manifests containing **goal + tool permissions + approval gates** (no hardcoded paths or sorting rules). Context Pack inspects any local folder, asks Gemini for an ordered plan, deterministically validates every step in a Zero-Trust Safety Gateway, executes safe `pathlib`/`shutil` primitives with backup snapshots, and supports **1-Command Undo**.

## Prerequisites
- Python **3.11+**
- A Gemini API key (`GEMINI_API_KEY`) — required only for `python cli.py run`; not needed for `workflows`, `test-unsafe`, `log`, `undo`, `reset-demo`, or `pytest`.

## Setup (Windows PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env   # then set GEMINI_API_KEY
python scripts/setup_demo.py --reset
```

## Setup (macOS / Linux)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then set GEMINI_API_KEY
python scripts/setup_demo.py --reset
```

## 60-Second RP-3 Terminal Demo

```bash
# 1. List portable .rings.json workflow manifests
python cli.py workflows

# 2. Inspect, plan, dry-run validate, and execute on Folder_A
python cli.py run --workflow smart-workspace-organizer --target demo_workspaces/Folder_A

# 3. Trigger a live Zero-Trust Safety Gateway block (no API key needed)
python cli.py test-unsafe --target demo_workspaces/Folder_A

# 4. View the plain-language audit log
python cli.py log

# 5. Restore Folder_A with one command
python cli.py undo

# 6. Run the exact same .rings.json on Folder_B (different layout — proves portability)
python cli.py run --workflow smart-workspace-organizer --target demo_workspaces/Folder_B
```

## Other Commands

```bash
python cli.py                                  # Quick-start help screen
python cli.py run --workflow workflows/lab_submission_prep.rings.json --target demo_workspaces/Folder_B --prompt "Prioritize PDFs and Python scripts"
python cli.py undo --run-id <run_id>           # Undo a specific run
python cli.py log --limit 50                   # Show more audit entries
python cli.py reset-demo                       # Reset Folder_A, Folder_B, and sentinel file
pytest -v                                      # Run unit & safety tests
```
