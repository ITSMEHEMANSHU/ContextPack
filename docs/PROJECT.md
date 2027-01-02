# ContextPack | Round 2 project details

## Submission description

ContextPack lets students share a repeatable computer task while keeping their own files and permissions local. Its first student workflow, LabPack, prepares a DSA Lab 04 submission from scattered Java, PDF and PNG files. Students choose between competing reports, preview changes and approve copies. They can use offline rules or request Gemini recommendations. The app checks the resulting files against the originals and records decisions locally. A classmate can import the naming and report preferences, choose a different folder layout and approve a new run.

## Technical implementation

React and Lucide provide the interface. Python 3.11, FastAPI and Uvicorn run locally. Pydantic validates the recipe. The workflow pauses at approval gates. Python validates proposed actions before executing them. Gemini is optional. Local JSON records and a JSON Lines activity log support review. Tests use pytest.

## What we verified on 30 December 2026

One operator used the Windows CLI on synthetic DSA Lab 04 inputs. The task required the revised PDF, correct filenames and unchanged sources. Each automated trial included decisions and final confirmation. Setup and independent verification were outside the timer.

| Method | Round 1 | Round 2 | Round 3 | Median successful time | Passed |
| --- | ---: | ---: | ---: | ---: | ---: |
| Offline | 9.131 s | 6.820 s | 4.993 s | 6.820 s | 3/3 |
| Gemini-assisted | 19.354 s | 17.295 s | 13.869 s | 17.295 s | 3/3 |
| Manual | 1.868 s, pass | 2.635 s, fail | 0.726 s, fail | Withheld | 1/3 |

All 18 automated output files matched the requested originals. The last two manual destination folders were empty. The manual timings do not establish a usable baseline. No time-saving percentage or general accuracy claim follows from this small trial. These are terminal measurements. Browser speed was not measured.

Workflow sharing was exercised with separate browser sessions, workspaces and local servers on one laptop. A physical second-device check and an independent manual comparison are pending.

## Reproduce the benchmark

Run `python benchmark.py` in an activated environment for practice. Use `python benchmark.py --measure --gemini` for three rounds per method with separate consent for Gemini. Use `--measure` alone to omit Gemini. Start timing before doing any file work. Press Enter to finish only after checking the destination. Retain failed attempts. Results appear under `runtime/benchmarks/` in `attempts.csv` and `summary.md`. Keep practice data separate.

## Scope

LabPack currently targets a fixed lab and three file types. It does not grade code, read PDF meaning, or upload work to a college portal. A shared service would require isolated user workspaces, persistent session state and concurrency controls. The current application is for single-user local demos.

## Optional second workflow

After the user approves packaging, LabPack rechecks the selected inputs and creates a verified ZIP, a summary and a local email draft. The browser supports English and Hindi controls, optional speech input for a preference and playback of prompts. These additions were not part of the original timing study. Workflow sharing still transfers only the seven recipe fields. No email is sent.
