# ContextPack | Solo demo script

**Team Excalibur · Incursion 2027 · RP-3**

One narrator, about 4 minutes 20 seconds including clicks. Read the paragraphs aloud. Italic lines are silent recording cues.

## Before recording

Use fresh synthetic workspaces. Open two browser profiles, ideally on two laptops. On one server both profiles share working files, so keep the first on A and the second on B. Start Uvicorn in each checkout you use. Keep keys, personal paths and notifications out of frame. Have a sample PNG ready for Missing. Record short inserts separately and cut out waits. Test speech and Gemini before filming. If unavailable, show the controls, type the preference and run Offline. Only show successful live results you actually capture.

## 0:00–0:25 | The problem

*Show B's two PDF names, Lab03 beside Lab04, and the screenshot nested under Week4.*

Which report would you submit? Both say Lab 04, but only one is revised. The screenshot is buried three folders deep.

I'm Manthan from Team Excalibur. We built ContextPack so students can share a workflow even when their files are organized differently.

## 0:25–1:00 | Build once

*In the first profile, use A, Offline, Lab number prefix and Revised PDF. Turn off Workflow 2. Export, then allow access and approve the preview. Show the recipe beside the result.*

Our first workflow, LabPack, prepares a DSA lab submission. I'll choose lab numbers in the output names and give preference to the revised report.

Here's the JSON recipe I'll share. It contains the rules. My assignment, API keys and approvals stay out of it.

In workspace A, there's one match for each requirement. I'll approve these three copies.

## 1:00–1:45 | Reuse in a different workspace

*In the other profile, import the recipe. Use B and enable Workflow 2. Show Custom with synthetic files in a brief insert. Toggle Hindi, then return to English. Show Speak and Listen if available.*

I'll import the same recipe in a fresh session. The naming preference carries over. Access still requires a new decision.

I can review files from a custom folder or use workspace B. Here the screenshot has moved, and two reports match.

I can switch between English and Hindi, listen to prompts, or speak a preference for Gemini. Here's what I'd say.

Prefer the revised report.

*If recording voice, pause after the previous sentence and stop the microphone. Show the transcript or typed preference. For the offline path, select Offline before starting.*

## 1:45–2:20 | Make the decision

*Review permissions. If using Gemini, pause on the metadata request before consenting. Select v2 yourself. Show the preview and approve.*

The offline rules work without an AI key. If I request a Gemini recommendation, I can review the relative filenames and preference before sharing them. The documents stay local.

I'll select version two myself. The preview shows exactly where each file will go. LabPack ignores Lab 03, preserves the Java filename and checks each copy against the original, byte for byte.

## 2:20–3:00 | Chain the workflows

*Approve Create ZIP & email draft. Open the ZIP, summary and draft. Keep the sample address visible. Do not send.*

I could stop with a verified folder. Instead, I'll approve a second workflow.

ContextPack checks the files again before packaging. The ZIP contains the Java program, revised report and screenshot. The summary records their sizes and fingerprints. And here's an unsent email draft with that same ZIP attached.

I still need to review my work, choose the recipient and send it myself. The app checks the copies. It doesn't grade my assignment.

## 3:00–3:50 | Show what happens when things change

*Use short cuts. Repeat B with v2 and skip packaging. Pick the original on another run, approve replacement and archive, then skip. Show Ready and PreviousPackages. Open History. Run undo before another write.*

If I repeat the same selection, LabPack skips identical copies. Now I'll switch reports. The old ZIP would contain the wrong PDF, so ContextPack asks before replacing the report and archiving the previous package.

I'll skip packaging this time. Ready contains only the three current files. The previous package is preserved separately.

History records my choices. In the terminal, I'll preview undo, check the paths and confirm. The previous report and its matching package are back together.

## 3:50–4:25 | Failure cases and close

*Show Missing, add the PNG and rescan. Cut to the blocked deletion test. Finish on the exported recipe and the two workspace layouts.*

If a screenshot is missing, LabPack pauses. I'll add the missing file and rescan.

This final test tries to delete a file outside the workspace. The safety check blocks it before it runs.

One recipe worked across two folder layouts. Each student chose their files and approved their own changes. That's ContextPack. Share the workflow. Keep control of your files.

---

## Recording controls

- In the terminal running the app, leave Uvicorn open. Use a second PowerShell terminal in the same project folder.
- In a standard checkout, run `.\.venv\Scripts\python.exe cli.py undo`. In Manthan's prepared publish checkout, use `..\..\Manthan\.venv\Scripts\python.exe cli.py undo`. Verify the run and paths before typing `UNDO`.
- For Missing, after the first warning, run `Copy-Item .\lab_samples\A\Downloads\Lab04_output.png .\runtime\lab_samples\Missing\Downloads\` and choose Rescan.
- For the blocked test, use A, Offline and **Test a blocked deletion instead**. Show the rejection and unchanged sentinel.
- Avoid claims of automatic email delivery, arbitrary workflow chaining, academic grading or measured time savings.
