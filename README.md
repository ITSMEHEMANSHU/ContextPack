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

## Local web interface

Run from the repository root with installed requirements and one worker:

    python -m uvicorn context_pack.api:app --host 127.0.0.1 --port 8000

Open http://127.0.0.1:8000/ for the React app. /docs remains available.
Use only the bundled synthetic data. Select scenario B, review access, choose a PDF
and approve the preview. Identical outputs are skipped. Conflict demonstrates
replacement approval. Missing can be rescanned after adding the synthetic PNG to
runtime/lab_samples/Missing/Downloads. The checkbox tests a blocked delete.
Optional Gemini requests need a local .env and explicit consent. No API key is
required for offline mode. History shows local events from all runs.
Only use this single-user demo on loopback. Keep the development server private.

The built UI is included. To rebuild after editing frontend/app.jsx, run npm install
and npm run build inside frontend. Third-party licenses are in frontend/LICENSES.txt.

## Share a LabPack workflow

1. In setup, select Lab number prefix and Original draft. Export workflow.
2. Give Lab04.contextpack.json to another ContextPack user. The recipient needs the
   same app release and their own synthetic workspace. The file is a ContextPack v1
   recipe, not an official Rings package or a standalone installer.
3. In another browser profile, select Import workflow and choose the file. Review the
   settings, choose a different workspace and grant permissions. AI stays off until
   the recipient chooses it. No credentials, custom prompts or sample data are exported.
4. In B, check the workflow suggestion. Choose the report yourself. Approve the preview.
   The labelled variant writes to Ready/DEMO017_DSA_L04_Labelled separately from
   standard output. Both variants keep the Java name consistent with its class.
5. To test missing-input recovery, select Missing and run offline. Copy the sample PNG
   from runtime/lab_samples/A/Downloads into runtime/lab_samples/Missing/Downloads,
   click Rescan and grant permission again.

The browser remembers the last settings for this origin. Imports must match the
allowlisted recipe schema. ContextPack cannot execute scripts or extra actions from it.

## Choose a synthetic folder

Use Chrome or Edge, choose Custom in Workspace and select one folder containing
Lab04.java, a Lab04 PDF and a Lab04 PNG. The files can be in different subfolders.
Use invented inputs only. Never select a home directory, real coursework or secrets.
The browser asks for access. Review the matched filenames and click Copy selected
files locally to send only those copies to the loopback server. No absolute source
path is required. Keep the server bound to 127.0.0.1.

Up to 24 matching files, 12 MiB combined. Use short names with letters, numbers,
spaces, dots, underscores, parentheses or hyphens. Avoid hidden or reserved names.
Each selection gets a fresh runtime/custom workspace. Staged copies and logs remain
local after cancellation. Only approve the final preview to create output files.
If any files are missing, add them to your source sample and select it again.
The app matches Lab 04 filenames and file types. It does not review academic content.
