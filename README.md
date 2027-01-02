# ContextPack

**Team Excalibur · Incursion 2027 · Round 2 · RP-3**

ContextPack lets students share the steps for preparing a lab submission while keeping their assignments on their own computers. Its first workflow, **LabPack**, finds a Java program, a PDF report and a screenshot for DSA Lab 04. When two reports match, the student decides which one to use. LabPack previews the changes, makes approved copies and checks them against the originals.

**Try it offline first.** The browser interface is included. You need neither a Gemini key nor a Node.js installation to run the offline demo. Use the bundled synthetic files while learning. This prototype prepares a folder for review. It does not grade assignments or upload them to a college portal.

[Quick start](#quick-start) · [First run](#first-run) · [Share a workflow](#share-a-workflow) · [Test the features](#test-the-features) · [Code guide](#code-guide) · [Troubleshooting](#troubleshooting)

[Project details and results](docs/PROJECT.md) · [Solo video script and recording cues](docs/DEMO.md) · [Additional terminal commands](docs/CLI.md)

## Quick start

Use **Git, Python 3.11 and Chrome or Edge**. Start in the parent folder where you want a new copy. The team demo is on the case-sensitive **Manthan** branch. If you already have this checkout, open a terminal in the folder containing `cli.py` and skip cloning.

```sh
git clone --branch Manthan --single-branch https://github.com/ITSMEHEMANSHU/ContextPack.git
cd ContextPack
```

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn context_pack.api:app --host 127.0.0.1 --port 8000
```

### macOS or Linux

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn context_pack.api:app --host 127.0.0.1 --port 8000
```

Open **[the app](http://127.0.0.1:8000/)**. Leave the terminal open. [Health](http://127.0.0.1:8000/health) should return `{"status":"ok"}`. [API docs](http://127.0.0.1:8000/docs) show the available requests. Stop the server with Ctrl+C. On subsequent visits, run just the Uvicorn command.

Installing dependencies initially needs internet access or cached packages. Keep this single-user demo on loopback with **one worker**. Your teammate starts a separate server on their own computer.

### Public prototype hosting

The app remains restricted to loopback unless configured otherwise. For a hosted prototype, set `CONTEXT_PACK_ALLOWED_HOSTS` in the hosting dashboard to the exact public hostname, without `https://` or a port (for example, `contextpack-46kf.onrender.com`). The local hostnames remain allowed, and wildcard hosts are rejected. Keep the service to one worker and use synthetic demo files only.

### Verify the installation

From the repository root, run this check in a second terminal. It uses temporary folders and a local test client, so you can run it before starting Uvicorn.

| Platform | Command |
| --- | --- |
| Windows PowerShell | `.\.venv\Scripts\python.exe -m pytest -q tests/test_api.py::test_repeat` |
| macOS or Linux | `.venv/bin/python -m pytest -q tests/test_api.py::test_repeat` |

Expect **1 passed**. This checks health, prepares three files, repeats the same request without copying again and replaces only the report after approval. Run the full suite with the same command minus `tests/test_api.py::test_repeat`.

## First run

Use **B · Revised report** to see how ContextPack handles a choice that a simple file copy cannot resolve.

1. Select **Standard** output names, **Revised PDF**, workspace **B** and **Offline**. For a three-file first run, uncheck **Chain Workflow 2** (on by default in the browser). Leave **Test a blocked deletion instead** unchecked.
2. Choose **Review permissions**. Read which folders LabPack can inspect and where it can write. Select **Allow access**.
3. Choose `Lab04_report_v2.pdf` from the two candidates. The suggestion is optional. You decide what goes into the final folder.
4. Check the preview against the table below. Select **Approve plan**.
5. Look for **Submission verified**. Open the three result links or inspect the destination in File Explorer.

| Source under `runtime/lab_samples/B/` | File under `Ready/DEMO017_DSA_L04/` | Why |
| --- | --- | --- |
| `Course/Code/Lab04.java` | `Lab04.java` | Lab03 is ignored. Keeping the Java filename preserves the class name. |
| `Downloads/Lab04_report_v2.pdf` | `report.pdf` | You chose the revised copy over the original draft. |
| `Course/Evidence/Week4/Lab04_output.png` | `output.png` | The search descends into subfolders. |

**What “verified” means:** the destination bytes match the selected source bytes. A PDF with the wrong academic content could still pass. Open the files before submitting.

## Package a submission

Repeat B with **Chain Workflow 2** checked and the same PDF. Even if the files already match, a separate question lets you **Skip** or **Create ZIP & email draft**. This is a fixed two-step workflow. No API key is needed for packaging.

| Download | What to inspect |
| --- | --- |
| `DEMO017_DSA_L04.zip` | Exactly the Java, PDF and PNG files. Labelled output adds `_Labelled` to the archive name. |
| `submission_summary.txt` | UTC time, file sizes and abbreviated SHA-256 fingerprints. |
| `submission_draft.eml` | Unsent message with the ZIP attached. Open in a mail client, replace the example recipient and review the contents. The app sends nothing. |

**Compose in Gmail** opens a new message in your browser with a suggested subject and body. Download the ZIP, enter the recipient and attach the ZIP yourself before sending. This link sends the subject and message text to Gmail when opened. It cannot attach local files. The .eml option uses your computer's default mail application.

Changing a selected file can make the last package obsolete. Approve **Archive previous files** to move the old ZIP, draft and summary to `PreviousPackages/<id>/` inside the workspace before the new copies are made. Declining cancels the change. Skipping packaging after a change leaves only the current files in Ready. Repackaging unchanged files asks before backing up and replacing existing outputs.

LabPack checks inputs and outputs again after packaging approval. If they changed, start again. The executor records the archive moves, copies and new package together for undo. Packaging alone gets its own run. Later edits can block undo. Review the preview before confirming. Downloads saved elsewhere are independent copies.

### Voice and language

Use the language button to switch between English and Hindi. It also sets the summary and draft language. Some prompts and log entries remain in English. Language, packaging, AI and approvals stay local to each user and are separate from exported recipe settings.

**Speak** fills the Gemini preference field. Stop recording and review the transcript before continuing. The browser converts recordings to 16 kHz mono WAV. Stop after speaking or wait for the 25-second limit. On a provider error the existing preference stays intact. Select **Browser microphone** and speak again, or focus the text area and use Windows + H. Dictation updates the editable text only. The report dropdown is a separate recipe setting.

**Listen** reads the current workflow panel, including instructions, choices and available actions. It excludes the sidebar and collapsed details. Choose **Stop** to interrupt. With Sarvam configured, review the confirmation before sharing visible text for playback. Neither control authorizes file changes. With a local `SARVAM_API_KEY`, audio or spoken text goes to Sarvam AI. Without a key the app tries browser speech features, which may use an external provider. Use synthetic data and allow microphone access only for the demo. Gemini suggestions need a separate `GEMINI_API_KEY` and consent. Restart the server after editing `.env`. Never put secrets in Git or a recording.

## Share a workflow

**Sender:** select **Lab number prefix** and **Original draft**, then **Export workflow**. Share only `Lab04.contextpack.json`. This example shows all seven settings.

```json
{
  "format": "contextpack/labpack-v1",
  "task": "DSA-L04",
  "inputs": "java+pdf+png",
  "access": "read-samples+copy-to-ready",
  "conflicts": "ask-before-replace",
  "naming": "labelled",
  "report": "original"
}
```

**Recipient:** start the same release, choose **Import workflow** and select that JSON file. Verify the settings. Choose workspace B, grant access and select the original draft. With the labelled setting, expect `Lab04.java`, `Lab04_report.pdf` and `Lab04_output.png` in `Ready/DEMO017_DSA_L04_Labelled/`.

Only naming and report preference vary in this version. The other fields describe the supported task and permissions. The app validates the recipe, rejects unknown fields and leaves AI off on import. It remembers settings in this browser. Files, credentials, custom prompts, machine paths and prior approvals do not travel with the recipe.

**Two formats exist in this repository.** The web app imports the LabPack recipe above. The separate general-purpose CLI reads the team's [`.rings.json` manifests](workflows/). They are not interchangeable. Native Rings integration has not been verified.

## Test the features

Leave Workflow 2 unchecked for this table unless testing packaging. Use **New run** between scenarios. Bundled folders are copied into `runtime/lab_samples/` on first use. Later runs reuse those copies, so a completed scenario can look different on the next attempt.

| Scenario | What to do | What to watch for |
| --- | --- | --- |
| A · Standard submission | Pick Offline and approve the plan. | One match per role. Three verified copies. |
| B · Revised report | Run the first example twice with the same answers. | The second run skips identical copies. No changes need approval. |
| Different PDF | In B, keep the output naming setting and choose the other PDF. | Only the changed report requires replacement approval. |
| Cancel access | Click **Cancel** at the initial folder access question. | The workflow stops before inspection. This early cancellation may leave no history entry. |
| Blocked deletion | Select A, tick **Test a blocked deletion instead** and allow the scope. | The built-in test proposes `../Outside/keep.txt`. The validator rejects the parent directory step. No delete operation runs. |
| Missing screenshot | Select **Missing**. After the warning, add the sample PNG as shown below and click **Rescan**. | No partial pack is made for missing inputs. Grant access again and approve the complete plan. |
| Conflict | Use **Conflict** with standard names. Approve the plan, then cancel the replacement. Repeat and choose **Replace file**. | Cancelling preserves the previous report. Approval backs it up before replacement. |
| History | Open **History** after a completed run. | Inspect recent local decisions, skipped files and execution events. |
| Invalid import | Add an extra property to a test copy of the recipe and import it. | Validation rejects unsupported fields. Keep the original recipe for reuse. |

For **Missing**, run this in a second PowerShell terminal from the repository root after the warning.

```powershell
Copy-Item .\lab_samples\A\Downloads\Lab04_output.png .\runtime\lab_samples\Missing\Downloads\
```

### Custom folders

Choose **Custom** and select a synthetic folder in Chrome or Edge. For example, put `Lab04.java` under `Programs/Java`, one Lab04 PDF each under `Drafts` and `Final`, and `Lab04_output.png` under `Results/Week 4`. Include `Lab03.java` to check that the browser excludes it.

Review the matched filenames before **Copy selected files locally**. This sends the chosen copies to your local server under `runtime/custom/<workspace-id>/Course/`. LabPack then asks for workflow access. Each selection gets a fresh workspace. Cancellation after staging leaves those local copies and any logs in place. If a source file is missing, add it to the sample folder and select the folder again.

Limit the selection to 24 matching files and 12 MiB combined. Keep names short and avoid hidden or reserved folder names such as `Ready`, `Outside` and `runtime`. Never select your home directory, private coursework or secrets.

### Optional Gemini suggestions

1. Create a local `.env` from [`.env.example`](.env.example) only if you do not already have one. Set `GEMINI_API_KEY` privately. LabPack also accepts `GEMINI_MODEL` for a model available to your account.
2. In B, choose **Gemini AI** and enter “Prefer the original draft even if a revised version exists.” Review and approve folder access.
3. At **Share filenames with Gemini?**, review the relative candidate names and preference. The request includes expected destinations and task instructions. File contents stay local. Filenames can still reveal private information.
4. Consent only for synthetic data. Check the suggestion and make your own choice. Repeat with a different instruction to compare. A failed or invalid recommendation stops the run. Select Offline for a new attempt.

In offline mode the recipe can highlight a known draft or v2 filename. Gemini adds interpretation of a written preference. Neither method proves which document is newer or better.

## Terminal guide

Use a second PowerShell terminal at the project root. Set `$py` once for this terminal. On macOS or Linux replace `& $py` with `.venv/bin/python`.

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py cli.py labpack B
```

For the first run, answer `y` to allow access, choose the number next to the revised PDF and answer `y` to approve the plan. A changed file prompts for `REPLACE`. The browser and CLI share the bundled working copies, so previously completed runs may skip those questions.

| PowerShell command | Purpose |
| --- | --- |
| `& $py cli.py` | Open the interactive menu, including language and voice settings. |
| `& $py cli.py labpack B --chain --lang hi` | Request packaging with a Hindi summary and draft. Use `en` for English. |
| `& $py cli.py stt --help` and `& $py cli.py tts --help` | Inspect the Sarvam audio file commands. |
| `& $py cli.py labpack B --ai --prompt "Prefer the original draft"` | Ask for a suggestion after a separate metadata consent step. |
| `& $py cli.py labpack A --block` | Allow the scope and check for `BLOCKED`. |
| `& $py cli.py log --limit 20` | Read recent local activity. |
| `& $py cli.py workflows` | List the general CLI manifests and permissions. |
| `& $py cli.py --help` | Inspect all subcommands. |
| `& $py -m pytest -q -rs` | Run the [automated tests](tests/) and show any skip reasons. |
| `& $py benchmark.py` | Practice manual and offline preparation on fresh synthetic folders. |

### Undo a run

Recovery is terminal-only. When replacing files, a separate archive prompt may also request `REPLACE`. Check the run ID, affected paths and operation list before confirming. Close any editors that might save changes during recovery.

```powershell
Get-ChildItem .\runtime\runs\*.json | Sort-Object LastWriteTime -Descending | Select-Object -First 5 BaseName, LastWriteTime
& $py cli.py undo
```

The default selects the latest eligible run. To target a specific run, use `& $py cli.py undo --run-id YOUR_RUN_ID` with the listed base name. **Press Enter to cancel.** Type `UNDO` only to reverse the displayed operations. New copies can be removed and previous files restored. The tool checks snapshots before and after confirmation. Changed outputs, changed backups or older records without a usable snapshot can block recovery. Keep independent backups of anything important. If execution or undo reports partial changes, inspect the files before retrying.

### Measure a run

Use `& $py benchmark.py --measure` for three rounds per method. Add `--gemini` to include a third method with separate approval. For manual trials, start the timer before copying anything and finish only after checking the three names. Optional action counts are self-reported. Results live in `runtime/benchmarks/<session>/attempts.csv` and `summary.md`.

In one synthetic Windows CLI study, three offline and three Gemini-assisted runs produced 18 matching output files. Two manual trials had empty destinations, so there is no reliable time-saving percentage. [See timings and limitations](docs/PROJECT.md). Sharing was exercised across two local servers and browser sessions on one laptop. Independent testing on a second computer remains pending.

## Code guide

To follow a click in the debugger, start at `start` in the React app, follow `POST /runs` into the API and step into `workflow`. Python pauses at each `yield` while the browser displays a question. A reply resumes that same run. This is why access, PDF choice and replacement approval can appear on separate screens.

```mermaid
flowchart TD
    A[React interface] --> B[FastAPI]
    B --> C[LabPack workflow]
    D[LabPack terminal command] --> C
    C --> E[Find matching files]
    E --> F{AI requested and approved?}
    F -->|Yes| G[Validate Gemini suggestions]
    F -->|Offline| H[Resolve file choices]
    G --> H
    H --> I[Check paths and permissions]
    I --> J[Preview changes and collect approvals]
    J --> K[Recheck inputs and copy]
    K --> L[Verify output and log result]
```

The diagram shows a successful run. A denied decision, missing input, rejected suggestion or blocked path stops the workflow before copying. A file operation can still fail during execution.

<details>
<summary><strong>Browser and API · where buttons and decisions go</strong></summary>

[frontend/app.jsx](frontend/app.jsx) contains the React screen and its event handlers. [frontend/index.html](frontend/index.html) loads the compiled app. [style.css](frontend/style.css) controls the layout.

| Function | Job |
| --- | --- |
| `App`, `instruction`, `update` | Render the current step, translate the report preference into text and save recipe settings locally. |
| `check`, `restore` | Poll server health every 15 seconds and reload saved settings when the interface opens. |
| `request`, `send` | Exchange JSON with FastAPI and update the screen with a question, result or error. |
| `chooseFolder`, `fileContent`, `stageFolder` | Filter browser selections, encode approved files for transfer and create a local working copy. |
| `importFile`, `exportFile` | Validate and load settings or download the shareable JSON. |
| `start`, `reply`, `history`, `reset` | Start a run, answer its current question, view events or return to setup. Resetting the screen leaves files in place. |

[context_pack/api.py](context_pack/api.py) connects the screen to the Python workflow.

| Route or helper | Responsibility |
| --- | --- |
| `local_only` | Check request origin when supplied, JSON content type and folder request size. Host checks restrict accepted hostnames. |
| `GET /`, `GET /assets/{asset}`, `GET /health` | `home`, `asset_file` and `health` serve the interface, compiled assets and readiness response. |
| `POST /workflows/validate` | `validate_recipe` accepts a strictly typed LabRecipe. |
| `POST /runs` | `start` validates Start options and begins a bundled scenario. |
| `POST /workspace` | `selected_folder` accepts FolderSelection and SelectedFile data, stages the selection and begins a custom run. |
| `POST /reply` | `reply` consumes a single-use token and answer. `advance` drives the generator. `expire` clears stale questions. Pending questions live in memory for ten minutes. |
| `GET /voice/status`, `POST /voice/stt`, `POST /voice/tts` | [voice.py](context_pack/voice.py) checks configuration, transcribes multipart audio and synthesizes speech. Status reports key presence only. |
| `GET /history` | `history` returns the 50 most recent local events across runs. |
| `GET /result/{layout}/{name}` | `result_file` checks the requested workspace and filename before returning a result. |

</details>

<details>
<summary><strong>Discovery, recipes and AI · how a candidate becomes a suggestion</strong></summary>

| Source | Functions and responsibilities |
| --- | --- |
| [labpack.py](context_pack/labpack.py) | `command` handles CLI options. `prepare_samples` initializes the working folders. `run` supplies terminal answers to the shared `workflow` generator. |
| [labpack.py](context_pack/labpack.py) | `linked` checks for links and reparse points. `candidates` recursively matches the lab number and file types. `snapshot` records input and output contents so unexpected changes can stop a run. |
| [labpack.py](context_pack/labpack.py) | `recommend` requests one copy mapping for each required destination. It rejects unknown candidates, duplicate destinations, missing assignments and unsupported operations. `workflow` collects choices, checks the plan again and verifies copied bytes. |
| [packager.py](context_pack/packager.py) | `build_package` compares the three inputs with the approved bytes, checks every ZIP entry and builds a summary and draft in memory. `maybe_chain` in LabPack stages these bytes and publishes through the executor. |
| [recipe.py](context_pack/recipe.py) | `LabRecipe.destination` selects the output folder. `roles` maps each extension to an output filename. |
| [workspace.py](context_pack/workspace.py) | `stage` checks relative names, types, sizes and duplicates, then saves accepted data in a unique local directory. |
| [planner.py](context_pack/planner.py) | `_build_tool_definitions` describes permitted tools. `generate_plan` requests structured Gemini output. `_strip_json_fences` removes Markdown wrappers before parsing. |
| [models.py](context_pack/models.py) | `WorkflowManifest.from_file` validates a JSON manifest and `to_json_bytes` serializes it as UTF-8. Pydantic data types describe the workflow policy (WorkflowManifest), proposed steps (PlannedAction and PlanResponse), checked steps (ValidatedAction) and history entries (AuditEntry). |

</details>

<details>
<summary><strong>Safety, execution and recovery · how files change</strong></summary>

[safety.py](context_pack/safety.py) checks operations proposed to this engine. It does not isolate other applications or commands on the computer.

| Functions | Job |
| --- | --- |
| `_normalize_raw_path`, `_is_absolute_any_os`, `resolve_safe_path` | Normalize the path, reject absolute paths and parent steps, and check whether the resolved destination stays inside the workspace. |
| `_is_same_existing_file`, `validate_action`, `validate_plan` | Identify the same underlying file, classify individual operations using workflow permissions (`_blocked` rejects a step, `_needs_approval` flags a decision and `_allowed` accepts a step) and validate the list of steps. |

[executor.py](context_pack/executor.py) implements file operations shared by the workflows. LabPack permits copies and separately approved replacements. The general runner has additional operations subject to its manifest.

| Functions | Job |
| --- | --- |
| `execute_actions`, `_is_same_file`, `_missing_dirs_to_create`, `_backup_file` | Process approved steps, identify shared targets, track new directories and save files that will be overwritten. |
| `_exec_list_files`, `_exec_create_folder`, `_exec_move_or_rename`, `_exec_copy_file`, `_exec_delete_file` | Implement the corresponding operations for permitted plans. The blocked-deletion demo never calls the delete handler. |
| `_utc_now_iso`, `_runtime_paths`, `append_audit`, `read_audit_log` | Timestamp events, locate run records and backups, and write or read `runtime/audit_log.jsonl`. |
| `_fingerprint`, `_undo_state`, `undo_run`, `_remove_empty_dirs` | Check SHA-256 fingerprints for recovery, prepare the preview, reverse recorded operations and clean up eligible empty directories. |
| `list_runs`, `get_latest_undoable_run` | Read saved run records and select the newest eligible run. |

</details>

<details>
<summary><strong>General CLI, sample setup and benchmarks</strong></summary>

| Source | Functions and responsibilities |
| --- | --- |
| [cli.py](cli.py) | `main` and `build_parser` route commands. `_discover_manifests`, `_resolve_workflow` and `cmd_workflows` find, select and list manifest files. |
| [cli.py](cli.py) | `cmd_run` drives the general Gemini planner. `_get_api_key` handles credentials and `_prompt_yes_no` asks for decisions. `cmd_test_unsafe`, `cmd_undo`, `cmd_log` and `cmd_reset_demo` implement the other terminal commands. |
| [cli.py](cli.py) | `_truncate`, `_format_target`, `_print_rule`, `_print_dry_run_table` and `_print_quick_start` format the terminal preview and help. |
| [inspector.py](context_pack/inspector.py) | `inspect_workspace` walks the general CLI target and returns relative paths, sizes, extensions and folder counts. `_walk` visits nested folders. `_should_skip` filters hidden and internal entries. LabPack uses its own narrower search. |
| [setup_demo.py](scripts/setup_demo.py) | `main`, `setup_demo_workspaces` and `_write_files` prepare the general runner's synthetic Folder_A and Folder_B. A reset can discard demo changes. No reset is required for LabPack. |
| [benchmark.py](benchmark.py) | `main` selects practice or measurement. `schedule` rotates the order. `trial` prepares a fresh workspace and times the task. `inputs` captures source contents. `verify` checks filenames, bytes and originals. `report` writes the CSV and Markdown results. |

</details>

### Trace a run through the API

Open [the interactive API docs](http://127.0.0.1:8000/docs) while the server is running. To practice cancelling without writing a submission, use **Try it out** on each endpoint below.

1. Send `{"layout":"B","ai":false}` to `POST /runs`. Expect `WAITING` and a `scope` question. Copy the returned token.
2. Send `{"token":"PASTE_TOKEN_HERE","answer":""}` to `POST /reply` with that token. Expect `CANCEL`. Replaying the token returns HTTP 409.
3. For a complete example, follow [test_repeat](tests/test_api.py). Each `WAITING` response supplies a fresh token. A fresh B run uses `y` for access, `2` for the revised PDF and `y` for the preview. Always read the current question because existing output can change this sequence.

## Troubleshooting

| Symptom | Next check |
| --- | --- |
| Cloned successfully but the web app is missing | Run `git branch --show-current`. Confirm you have the Manthan checkout and can see `frontend/app.js`. |
| Form data requires python-multipart | Rerun the requirements installation in the same virtual environment as Uvicorn. The voice route needs this dependency even in offline mode. |
| Python or a package is missing | Check `python --version`. On Windows try `py -3.11 -m venv .venv`. Run the install and server commands with the same virtual environment. |
| Browser cannot connect | Keep Uvicorn running. If port 8000 is busy, change the port in both the launch command and URL. |
| HTTP 429 when starting a run | The server allows 12 pending questions. Finish open runs or wait ten minutes for stale questions to expire. |
| Old question or HTTP 409 | A previous answer, server restart or timeout can invalidate the token. Start a new run and review the current files. |
| Missing or Conflict behaves differently on a repeat | Working copies persist. Check `runtime/lab_samples/`. For a clean demonstration, use a separate checkout. |
| Custom folder rejected | Review filenames, depth, reserved names, file count and total size. Use a small synthetic folder. |
| Gemini request fails | Check the key, account model access, network and quota privately. Use Offline to continue. |
| Undo blocked | Check the listed run, outputs and backup files. Preserve later edits. Do not alter the run record to force recovery. |

## Contributing

Keep `.env`, `.venv/`, `runtime/` and `frontend/node_modules/` out of Git. Review `git status --short` before committing. For frontend changes, edit [app.jsx](frontend/app.jsx), then run `npm install` and `npm run build` inside `frontend/`. Review the regenerated `app.js` and [third-party notices](frontend/LICENSES.txt). Return to the project root for Python tests.

The tests cover workflow decisions, safety, recovery, the API and benchmark validation. AI tests simulate responses. A Windows symbolic-link test may skip if the account cannot create links. Before a team demo, check offline B, repeat it, then test a recipe import in a fresh browser profile.
