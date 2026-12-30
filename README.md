# ContextPack

**Team Excalibur · Incursion 2027 · Round 2 · RP-3**

A student has two versions of a lab report, a Java file in a course folder and a screenshot buried under Week 4. **LabPack** finds the candidates, asks the student to pick the report, and prepares a folder of verified copies. Another student can import the workflow settings and repeat the task on their own files.

[Project details and results](docs/PROJECT.md) · [Four-minute demo plan](docs/DEMO.md) · [Additional terminal workflows](docs/CLI.md)

## Run the web demo on Windows

Use Git, Python 3.11 and Chrome or Edge. Open PowerShell in a folder where you want a fresh checkout. If you already have the submission branch open, skip the first two commands. The React build is included. Offline mode needs no API key or Node installation. Installing dependencies initially requires network access or a local package cache.

```powershell
git clone --branch Manthan --single-branch https://github.com/ITSMEHEMANSHU/ContextPack.git
Set-Location ContextPack
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn context_pack.api:app --host 127.0.0.1 --port 8000
```

Open [ContextPack](http://127.0.0.1:8000/). Leave the terminal running. Stop it with Ctrl+C. If port 8000 is busy, change the command and the browser URL to the same free port. Keep the server on loopback with one worker. This is a local, single-user prototype.

## Try the revised report scenario

1. Select workspace **B**, **Offline**, standard output names and the revised report preference. Leave the blocked deletion checkbox off.
2. Choose **Review permissions**. Read the access request and choose **Allow access** for this synthetic workspace.
3. Select `Lab04_report_v2.pdf`. Inspect the three proposed copies. Choose **Approve plan**.
4. Look for **Submission verified**. Inspect `runtime/lab_samples/B/Ready/DEMO017_DSA_L04`. It should contain exactly `Lab04.java`, `report.pdf` and `output.png`. The PDF should match the v2 source byte for byte.
5. Repeat with the same choices. Identical copies are skipped. Choose the other report to see a separate replacement prompt. Cancel to keep the previous copy.

The prototype checks file identity. Students still review the content and submit their own work.

## Test reuse, consent and recovery

| Try this | Expected result |
| --- | --- |
| In A, select **Lab number prefix** and **Original draft**. Export the workflow. Import the JSON in a fresh browser profile and select B. | The preference carries over. Review the suggestion, choose a report and grant access again. Look for `DEMO017_DSA_L04_Labelled` with `Lab04_report.pdf` and `Lab04_output.png`. |
| Choose **Missing** on a fresh copy. | The missing PNG stops the run. Copy the example PNG from `lab_samples/A/Downloads` to `runtime/lab_samples/Missing/Downloads`, then rescan and approve again. |
| Choose **Conflict** with standard names. | The existing report requires a separate replacement decision. Decline to preserve it. |
| Enable **Test a blocked deletion instead**. | The policy refuses the request. Check History. |
| Select **Custom** in Chrome or Edge. Use a synthetic folder with Lab04 Java, PDF and PNG files. | Review the matched names before copying to the local server. The original folder stays unchanged. |

The exported `Lab04.contextpack.json` contains seven validated settings. Recipients need a compatible ContextPack installation. This is a team-defined recipe format. Native Rings integration has not been verified.

Custom mode accepts up to 24 matching files and 12 MiB combined. Use synthetic data only. Each selection creates a new working copy under `runtime/custom`. Staged files and local logs remain after cancellation. Keep `runtime/`, `.venv/` and `.env` out of Git.

## Optional Gemini suggestions

Create a local `.env` using `.env.example` only if needed. Set `GEMINI_API_KEY` privately. Never show the key in a recording. Select Gemini AI and review the listed relative filenames, destination names and synthetic preference before consenting. The model receives metadata, without file contents. Python checks suggestions against allowed candidates. The user chooses the report and approves the plan. If the request fails, start a new run offline.

## Tests and source

Run these in a second PowerShell terminal at the project root.

```powershell
.\.venv\Scripts\python.exe -m pytest -q -rs
.\.venv\Scripts\python.exe cli.py labpack A --block
```

The second command should report a blocked deletion. Automated AI tests simulate model responses. A symbolic-link test may skip on Windows without the required privilege.

| Component | Responsibility |
| --- | --- |
| `frontend/app.jsx` | React screens, permission prompts and workflow sharing |
| `context_pack/api.py` | FastAPI routes, pending decisions, history and results |
| `context_pack/workspace.py` and `recipe.py` | Validate staged inputs and imported settings |
| `context_pack/labpack.py` and `planner.py` | Find candidates, request optional suggestions and pause for user decisions |
| `context_pack/safety.py` and `executor.py` | Check allowed operations, execute copies, log activity and support terminal recovery |
| `benchmark.py` | Time synthetic trials and validate output against the requested revised report |

To rebuild the frontend after edits, run `npm install` and `npm run build` inside `frontend`. See [third-party notices](frontend/LICENSES.txt).
