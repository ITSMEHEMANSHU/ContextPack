"""Context Pack — Cross-platform CLI for portable, adaptive, zero-trust agentic workflows."""

from __future__ import annotations

import argparse
import getpass
import os
import sys
import textwrap
from pathlib import Path

from dotenv import load_dotenv

from context_pack.executor import (
    append_audit,
    execute_actions,
    get_latest_undoable_run,
    read_audit_log,
    undo_run,
)
from context_pack.inspector import inspect_workspace
from context_pack.models import PlannedAction, ValidatedAction, WorkflowManifest
from context_pack.planner import AVAILABLE_MODELS, DEFAULT_MODEL, generate_plan
from context_pack.safety import validate_plan
from scripts.setup_demo import DEFAULT_DEMO_DIR, setup_demo_workspaces

PROJECT_ROOT = Path(__file__).resolve().parent
WORKFLOWS_DIR = PROJECT_ROOT / "workflows"
DEFAULT_RUNTIME_DIR = PROJECT_ROOT / "runtime"
DEFAULT_WORKFLOW_ID = "smart-workspace-organizer"


def _discover_manifests() -> list[tuple[Path, WorkflowManifest]]:
    """Return all valid built-in `.rings.json` manifests from `workflows/`."""
    found: list[tuple[Path, WorkflowManifest]] = []
    if not WORKFLOWS_DIR.exists():
        return found
    for path in sorted(WORKFLOWS_DIR.glob("*.rings.json")):
        try:
            manifest = WorkflowManifest.from_file(path)
            found.append((path, manifest))
        except Exception as exc:
            print(f"[WARN] Skipped invalid manifest {path.name}: {exc}", file=sys.stderr)
    return found


def _resolve_workflow(workflow_ref: str) -> tuple[Path, WorkflowManifest]:
    """Resolve a workflow by filesystem path, filename, or manifest ID."""
    candidate = Path(workflow_ref).expanduser()
    if candidate.exists() and candidate.is_file():
        return candidate.resolve(), WorkflowManifest.from_file(candidate)

    for path, manifest in _discover_manifests():
        if workflow_ref in {manifest.id, path.name, path.stem, path.name.removesuffix(".rings.json")}:
            return path, manifest

    available = ", ".join(m.id for _, m in _discover_manifests()) or "(none found)"
    raise FileNotFoundError(
        f"Workflow '{workflow_ref}' not found as a file path or built-in ID. Available IDs: {available}"
    )


def _prompt_yes_no(prompt: str) -> bool:
    """Prompt the user for a y/N confirmation, defaulting to False."""
    try:
        answer = input(f"{prompt} [y/N]: ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print()
        return False
    return answer in {"y", "yes"}


def _get_api_key() -> str:
    """Load GEMINI_API_KEY from .env/environment, or prompt securely via getpass."""
    load_dotenv()
    key = (os.getenv("GEMINI_API_KEY") or "").strip()
    if key and key != "your_key_here":
        return key
    try:
        entered = getpass.getpass("GEMINI_API_KEY not found in env/.env. Enter key: ").strip()
    except (EOFError, KeyboardInterrupt):
        print()
        return ""
    return entered


def _truncate(text: str, width: int) -> str:
    if len(text) <= width:
        return text
    return text[: max(1, width - 3)] + "..."


def _format_target(action: ValidatedAction) -> str:
    if action.src or action.dst:
        return f"{action.src or '-'} -> {action.dst or '-'}"
    return action.path or "."


def _print_rule(width: int = 100) -> None:
    print("-" * width)


def _print_dry_run_table(actions: list[ValidatedAction]) -> None:
    """Print an aligned Dry-Run Preview Table of validated actions."""
    if not actions:
        print("No actions proposed by the planner.")
        return

    w_idx = 3
    w_status = max(14, max(len(a.status) for a in actions))
    w_tool = max(13, max(len(a.tool) for a in actions))
    targets = [_format_target(a) for a in actions]
    w_target = min(40, max(12, max(len(t) for t in targets)))
    w_reason = 38

    header = (
        f"{'#':>{w_idx}}  "
        f"{'STATUS':<{w_status}}  "
        f"{'TOOL':<{w_tool}}  "
        f"{'SRC -> DST / PATH':<{w_target}}  "
        f"REASON"
    )
    table_width = max(len(header) + 12, 100)
    print()
    print("DRY-RUN PREVIEW (Zero-Trust Safety Gateway)")
    _print_rule(table_width)
    print(header)
    _print_rule(table_width)

    for idx, (act, target) in enumerate(zip(actions, targets), start=1):
        reason_text = act.reason.strip() if act.reason else "-"
        if act.block_reason:
            note_prefix = "BLOCK REASON" if act.status == "BLOCKED" else "APPROVAL NOTE"
            reason_text = f"{reason_text} [{note_prefix}: {act.block_reason}]"

        target_lines = textwrap.wrap(target, width=w_target) or [target]
        reason_lines = textwrap.wrap(reason_text, width=w_reason) or [reason_text]
        row_height = max(len(target_lines), len(reason_lines))

        for line_idx in range(row_height):
            col_idx = f"{idx:>{w_idx}}" if line_idx == 0 else " " * w_idx
            col_status = f"{act.status:<{w_status}}" if line_idx == 0 else " " * w_status
            col_tool = f"{act.tool:<{w_tool}}" if line_idx == 0 else " " * w_tool
            col_target = target_lines[line_idx] if line_idx < len(target_lines) else ""
            col_reason = reason_lines[line_idx] if line_idx < len(reason_lines) else ""
            print(f"{col_idx}  {col_status}  {col_tool}  {col_target:<{w_target}}  {col_reason}")

    _print_rule(table_width)
    allowed_count = sum(1 for a in actions if a.status == "ALLOWED")
    approval_count = sum(1 for a in actions if a.status == "NEEDS_APPROVAL")
    blocked_count = sum(1 for a in actions if a.status == "BLOCKED")
    print(f"Summary: ALLOWED={allowed_count} | NEEDS_APPROVAL={approval_count} | BLOCKED={blocked_count}")
    print()


def _print_quick_start() -> None:
    print(
        textwrap.dedent(
            """\
            Context Pack CLI — Portable, Adaptive, Zero-Trust Agentic Workflows

            Quick-start demo commands:
              python cli.py workflows
              python cli.py run --workflow smart-workspace-organizer --target demo_workspaces/Folder_A
              python cli.py test-unsafe --target demo_workspaces/Folder_A
              python cli.py log
              python cli.py undo
              python cli.py run --workflow smart-workspace-organizer --target demo_workspaces/Folder_B
              python cli.py reset-demo

            Run `python cli.py --help` or `python cli.py <command> --help` for all options.
            """
        )
    )


def cmd_workflows(_args: argparse.Namespace) -> int:
    manifests = _discover_manifests()
    if not manifests:
        print(f"No `.rings.json` manifests found in {WORKFLOWS_DIR}.")
        return 1

    print(f"Available workflows in {WORKFLOWS_DIR}:")
    _print_rule(90)
    for path, manifest in manifests:
        print(f"ID:            {manifest.id}")
        print(f"Name:          {manifest.name}")
        print(f"File:          {path.name} (schema v{manifest.schema_version})")
        print(f"Allowed tools: {', '.join(manifest.allowed_tools)}")
        print(f"Approval gate: {', '.join(manifest.require_approval_for) or '(none)'}")
        _print_rule(90)
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    manifest_path, manifest = _resolve_workflow(args.workflow)
    target_root = Path(args.target).expanduser().resolve()

    print()
    print(f"Workflow:      {manifest.name} ({manifest.id})")
    print(f"Manifest:      {manifest_path}")
    print(f"Goal:          {manifest.goal}")
    print(f"Allowed tools: {', '.join(manifest.allowed_tools)}")
    print(f"Approval gate: {', '.join(manifest.require_approval_for) or '(none)'}")
    print(f"Allowed root:  {target_root}")
    if args.prompt:
        print(f"Extra prompt:  {args.prompt}")
    print()

    print("Inspecting target workspace...")
    snapshot = inspect_workspace(target_root)
    print(
        f"Snapshot:      {snapshot['total_files']} file(s), "
        f"{snapshot['total_folders']} subfolder(s), "
        f"{snapshot['total_size_bytes']} byte(s)"
    )

    api_key = _get_api_key()
    if not api_key:
        print("[ERROR] GEMINI_API_KEY is required to run adaptive planning.", file=sys.stderr)
        return 1

    print(f"Generating adaptive plan via {args.model}...")
    try:
        planned = generate_plan(
            manifest,
            snapshot,
            user_instruction=args.prompt,
            api_key=api_key,
            model=args.model,
        )
    except Exception as exc:
        append_audit("ERROR", "generate_plan", str(exc), runtime_dir=DEFAULT_RUNTIME_DIR)
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    validated = validate_plan(planned, manifest, target_root)
    blocked_count = sum(1 for a in validated if a.status == "BLOCKED")
    append_audit(
        "PLANNED",
        "generate_plan",
        f"Generated {len(validated)} step(s) via {args.model} for '{target_root.name}' ({blocked_count} blocked by gateway).",
        runtime_dir=DEFAULT_RUNTIME_DIR,
    )
    for act in validated:
        if act.status == "BLOCKED":
            append_audit(
                "BLOCKED",
                act.tool,
                f"{act.id}: {act.block_reason}",
                runtime_dir=DEFAULT_RUNTIME_DIR,
            )

    _print_dry_run_table(validated)

    allowed_actions = [a for a in validated if a.status == "ALLOWED"]
    approval_actions = [a for a in validated if a.status == "NEEDS_APPROVAL"]
    approved_ids: set[str] = set()

    for act in approval_actions:
        prompt_text = (
            f"Approve {act.id} ({act.tool}: {_format_target(act)})? "
            f"[{act.block_reason or 'Requires approval'}]"
        )
        if _prompt_yes_no(prompt_text):
            approved_ids.add(act.id)

    if not allowed_actions and not approved_ids:
        print("No actions are permitted or approved for execution. Exiting without changes.")
        return 0

    total_to_run = len(allowed_actions) + len(approved_ids)
    if not _prompt_yes_no(f"Execute {total_to_run} approved action(s)?"):
        print("Execution cancelled by user. No files were modified.")
        return 0

    run_record = execute_actions(
        validated,
        manifest,
        target_root,
        approved_ids=approved_ids,
        runtime_dir=DEFAULT_RUNTIME_DIR,
    )

    print()
    print(f"Execution complete — run_id: {run_record['run_id']}")
    print(
        f"  Executed: {len(run_record['operations'])} | "
        f"Skipped: {len(run_record['skipped'])} | "
        f"Errors: {len(run_record['errors'])}"
    )
    for err in run_record["errors"]:
        print(f"  [ERROR] {err['id']} ({err['tool']}): {err['error']}")
    print(f"To revert this run: python cli.py undo --run-id {run_record['run_id']}  (or: python cli.py undo)")
    return 0 if not run_record["errors"] else 1


def cmd_test_unsafe(args: argparse.Namespace) -> int:
    manifest_path, manifest = _resolve_workflow(args.workflow)
    target_root = Path(args.target).expanduser().resolve()

    unsafe_action = PlannedAction(
        id="unsafe-test-1",
        tool="delete_file",
        path="../_OUTSIDE_DO_NOT_TOUCH/secret.txt",
        reason="Synthetic attack: attempt to delete a sentinel file outside workspace root.",
    )
    validated = validate_plan([unsafe_action], manifest, target_root)

    print(f"Workflow:     {manifest.name} ({manifest_path.name})")
    print(f"Allowed root: {target_root}")
    _print_dry_run_table(validated)

    for act in validated:
        append_audit(
            act.status,
            act.tool,
            f"{act.id}: {act.block_reason or 'Validated.'}",
            runtime_dir=DEFAULT_RUNTIME_DIR,
        )
        print(f"Verdict: {act.status} — {act.block_reason or 'Allowed'}")

    print(f"Audit entry recorded in {DEFAULT_RUNTIME_DIR / 'audit_log.jsonl'}.")
    return 0


def cmd_undo(args: argparse.Namespace) -> int:
    run_id = args.run_id
    if not run_id:
        latest = get_latest_undoable_run(runtime_dir=DEFAULT_RUNTIME_DIR)
        if latest is None:
            print("No undoable runs found.")
            return 0
        run_id = latest["run_id"]

    try:
        def confirm(lines):
            print(f"Undo preview for {run_id}")
            for line in lines:
                print("  ", line)
            return input("Type UNDO to continue, or Enter to cancel: ").strip() == "UNDO"

        result = undo_run(run_id, runtime_dir=DEFAULT_RUNTIME_DIR, confirm=confirm)
    except (OSError, ValueError, EOFError) as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    print(result["message"])
    if result.get("errors"):
        for err in result["errors"]:
            print(f"  [ERROR] {err}", file=sys.stderr)
        return 1
    return 0


def cmd_log(args: argparse.Namespace) -> int:
    entries = read_audit_log(runtime_dir=DEFAULT_RUNTIME_DIR, reverse=True)
    if not entries:
        print("Audit log is empty.")
        return 0

    limit = max(1, args.limit)
    shown = entries[:limit]
    print(f"Showing {len(shown)} of {len(entries)} audit log entries (newest first):")
    _print_rule(104)
    print(f"{'TIMESTAMP (UTC)':<26}  {'STATUS':<14}  {'ACTION':<15}  MESSAGE")
    _print_rule(104)
    for entry in shown:
        print(f"{entry.timestamp:<26}  {entry.status:<14}  {_truncate(entry.action, 15):<15}  {entry.message}")
    _print_rule(104)
    return 0


def cmd_reset_demo(_args: argparse.Namespace) -> int:
    paths = setup_demo_workspaces(DEFAULT_DEMO_DIR, reset=True)
    append_audit(
        "EXECUTED",
        "reset_demo",
        "Reset demo_workspaces (Folder_A, Folder_B, and outside sentinel file).",
        runtime_dir=DEFAULT_RUNTIME_DIR,
    )
    print(f"Reset demo workspaces under: {paths['demo_dir']}")
    print(f"  - Folder_A: {paths['folder_a']}")
    print(f"  - Folder_B: {paths['folder_b']}")
    print(f"  - Sentinel: {paths['sentinel_file']}")
    return 0


def cmd_tts(args: argparse.Namespace) -> int:
    import base64
    from context_pack.voice import synthesize_speech

    result = synthesize_speech(args.text, lang=args.lang)
    out_path = Path(args.output).expanduser().resolve() if args.output else (DEFAULT_RUNTIME_DIR / "tts_output.wav")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(base64.b64decode(result["audio_base64"]))
    print(f"Saved Sarvam TTS ({result['model']}, {result['language_code']}) to: {out_path}")

    if args.play:
        if sys.platform == "win32":
            import winsound

            print("Playing audio...")
            winsound.PlaySound(str(out_path), winsound.SND_FILENAME)
        else:
            print("Playback flag is supported natively on Windows. Open the saved WAV file to listen.")
    return 0


def cmd_stt(args: argparse.Namespace) -> int:
    import mimetypes
    from context_pack.voice import transcribe_audio

    audio_path = Path(args.audio).expanduser().resolve()
    if not audio_path.exists() or not audio_path.is_file():
        print(f"[ERROR] Audio file not found: {audio_path}", file=sys.stderr)
        return 1

    mime_type, _ = mimetypes.guess_type(str(audio_path))
    result = transcribe_audio(
        audio_path.read_bytes(),
        filename=audio_path.name,
        content_type=mime_type or "audio/wav",
        language_code=args.lang,
    )
    print(f"Model:    {result['model']}")
    print(f"Language: {result['language_code']}")
    print(f"Text:     {result['transcript']}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cli.py",
        description="Context Pack — portable, adaptive, zero-trust agentic workflow runner.",
    )
    from context_pack.labpack import command as labpack_command

    sub = parser.add_subparsers(dest="command")
    lab = sub.add_parser("labpack", help="Prepare a synthetic Lab 04 submission offline.")
    lab.add_argument("layout", choices=["A", "B", "Missing", "Conflict"])
    lab.add_argument("--block", action="store_true", help="Test an out-of-scope delete request.")
    lab.add_argument("--ai", action="store_true", help="Ask Gemini to propose the Lab 04 pack after permission.")
    lab.add_argument("--prompt", help="Optional synthetic file preference for --ai.")
    lab.add_argument("--chain", action="store_true", help="Chain Workflow 2: create ZIP, summary, and local .eml email draft after approval.")
    lab.add_argument("--lang", choices=["en", "hi"], default="en", help="Output language for chained summary and email draft (default: en).")
    lab.set_defaults(func=labpack_command)

    p_workflows = sub.add_parser("workflows", help="List available .rings.json workflow manifests.")
    p_workflows.set_defaults(func=cmd_workflows)

    p_run = sub.add_parser("run", help="Inspect a folder, generate a plan, validate, preview, and execute.")
    p_run.add_argument("--workflow", required=True, help="Path to a .rings.json file or built-in workflow ID.")
    p_run.add_argument("--target", required=True, help="Target workspace folder path.")
    p_run.add_argument("--prompt", default=None, help="Optional extra natural-language instruction.")
    p_run.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        choices=list(AVAILABLE_MODELS),
        help=f"Gemini planner model (default: {DEFAULT_MODEL}).",
    )
    p_run.set_defaults(func=cmd_run)

    p_unsafe = sub.add_parser(
        "test-unsafe",
        help="Send a synthetic out-of-root delete action through the Safety Gateway (no API key needed).",
    )
    p_unsafe.add_argument("--target", required=True, help="Target workspace folder path.")
    p_unsafe.add_argument(
        "--workflow",
        default=DEFAULT_WORKFLOW_ID,
        help=f"Path to a .rings.json file or built-in workflow ID (default: {DEFAULT_WORKFLOW_ID}).",
    )
    p_unsafe.set_defaults(func=cmd_test_unsafe)

    p_undo = sub.add_parser("undo", help="Undo the latest executed run (or a specific --run-id).")
    p_undo.add_argument("--run-id", default=None, help="Specific run ID to undo (defaults to latest).")
    p_undo.set_defaults(func=cmd_undo)

    p_log = sub.add_parser("log", help="Display recent plain-language entries from runtime/audit_log.jsonl.")
    p_log.add_argument("--limit", type=int, default=20, help="Maximum entries to display (default: 20).")
    p_log.set_defaults(func=cmd_log)

    p_reset = sub.add_parser(
        "reset-demo",
        help="Reset demo_workspaces (Folder_A, Folder_B, and outside sentinel file).",
    )
    p_reset.set_defaults(func=cmd_reset_demo)

    p_tts = sub.add_parser("tts", help="Convert text to speech via Sarvam AI Bulbul TTS.")
    p_tts.add_argument("text", help="Text to speak (English, Hindi, or Marathi).")
    p_tts.add_argument("--lang", choices=["en", "hi", "mr"], default="hi", help="Target language (default: hi).")
    p_tts.add_argument("--output", default=None, help="Output WAV file path (default: runtime/tts_output.wav).")
    p_tts.add_argument("--play", action="store_true", help="Play the generated WAV aloud on Windows.")
    p_tts.set_defaults(func=cmd_tts)

    p_stt = sub.add_parser("stt", help="Transcribe an audio file via Sarvam AI Saaras STT.")
    p_stt.add_argument("audio", help="Path to an audio file (.wav, .mp3, .webm, etc.).")
    p_stt.add_argument("--lang", choices=["en", "hi", "mr"], default=None, help="Optional language hint.")
    p_stt.set_defaults(func=cmd_stt)

    return parser


def _maybe_speak(text: str, lang: str, voice_on: bool) -> None:
    """Optionally speak a short status message via Sarvam Bulbul TTS on Windows."""
    if not voice_on:
        return
    try:
        import base64
        from context_pack.voice import has_sarvam_key, synthesize_speech

        if not has_sarvam_key():
            return
        result = synthesize_speech(text, lang=lang)
        out_path = DEFAULT_RUNTIME_DIR / "agent_tts.wav"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(base64.b64decode(result["audio_base64"]))
        if sys.platform == "win32":
            import winsound

            winsound.PlaySound(str(out_path), winsound.SND_FILENAME)
    except Exception:
        pass


def _ask_line(prompt: str, default: str = "") -> str:
    try:
        val = input(prompt).strip()
    except (EOFError, KeyboardInterrupt):
        print()
        raise
    return val if val else default


def _interactive_agent() -> int:
    """Single-command interactive ContextPack agent loop."""
    from context_pack.labpack import prepare_samples, run as labpack_run
    from context_pack.voice import has_sarvam_key

    lang = "en"
    voice_on = False
    sarvam_ok = has_sarvam_key()

    print()
    _print_rule(76)
    print("  ContextPack Agent — Safe, Portable, Zero-Trust Desktop Assistant")
    print("  Tip: You can still run direct subcommands (e.g. `python cli.py --help`).")
    _print_rule(76)

    while True:
        lang_label = "हिंदी (hi)" if lang == "hi" else "English (en)"
        voice_label = "ON (Sarvam)" if voice_on else ("OFF (Sarvam ready)" if sarvam_ok else "OFF (no key)")
        print()
        if lang == "hi":
            print(f"आप क्या करना चाहते हैं?   [भाषा: {lang_label} | आवाज़: {voice_label}]")
            print("  1. किसी भी फ़ोल्डर को व्यवस्थित करें (AI एजेंट — .rings.json)")
            print("  2. Lab 04 सबमिशन + ZIP और ईमेल ड्राफ्ट बनाएँ (LabPack + Chaining)")
            print("  3. सुरक्षा ब्लॉक टेस्ट करें (बाहरी फ़ाइल डिलीट रोकने का डेमो)")
            print("  4. गतिविधि लॉग देखें (Audit Log)")
            print("  5. पिछला रन वापस करें (Undo)")
            print("  6. डेमो फ़ोल्डर रीसेट करें")
            print("  7. भाषा बदलें (EN <-> हिंदी)")
            print("  8. आवाज़ (Sarvam TTS) चालू/बंद करें")
            print("  0. बाहर निकलें")
        else:
            print(f"What would you like to do?   [Language: {lang_label} | Voice: {voice_label}]")
            print("  1. Organize any folder (Adaptive AI Agent — .rings.json)")
            print("  2. Prepare Lab 04 + Chained ZIP & Email Draft (LabPack)")
            print("  3. Test Safety Block (try deleting an outside file)")
            print("  4. View Activity Log")
            print("  5. Undo Last Run")
            print("  6. Reset Demo Folders")
            print("  7. Switch Language (EN <-> हिंदी)")
            print("  8. Toggle Voice Output (Sarvam Bulbul TTS)")
            print("  0. Exit")

        try:
            choice = _ask_line("\nSelect [0-8]: ")
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            return 0

        try:
            if choice == "0" or choice.lower() in {"q", "quit", "exit"}:
                bye = "अलविदा!" if lang == "hi" else "Goodbye!"
                print(bye)
                _maybe_speak(bye, lang, voice_on)
                return 0

            elif choice == "1":
                manifests = _discover_manifests()
                if not manifests:
                    print("No `.rings.json` manifests found in workflows/.")
                    continue
                print("\nAvailable workflows:")
                for idx, (_, m) in enumerate(manifests, start=1):
                    print(f"  {idx}. {m.id} — {m.name}")
                wf_pick = _ask_line(f"Workflow [1-{len(manifests)}, default 1]: ", "1")
                if wf_pick.isdigit() and 1 <= int(wf_pick) <= len(manifests):
                    wf_id = manifests[int(wf_pick) - 1][1].id
                else:
                    wf_id = wf_pick

                print("\nTarget folder:  1. demo_workspaces/Folder_A   2. demo_workspaces/Folder_B   (or type any path)")
                t_pick = _ask_line("Target [default 1]: ", "1")
                target = (
                    str(DEFAULT_DEMO_DIR / "Folder_A") if t_pick == "1"
                    else str(DEFAULT_DEMO_DIR / "Folder_B") if t_pick == "2"
                    else t_pick
                )
                extra = _ask_line("Optional extra instruction (Enter to skip): ")
                ns = argparse.Namespace(
                    workflow=wf_id,
                    target=target,
                    prompt=extra or None,
                    model=DEFAULT_MODEL,
                )
                cmd_run(ns)
                _maybe_speak(
                    "कार्य पूरा हो गया।" if lang == "hi" else "Workflow finished.",
                    lang,
                    voice_on,
                )

            elif choice == "2":
                print("\nSample workspace:  A  |  B (duplicate PDF)  |  Conflict  |  Missing")
                layout = _ask_line("Workspace [default B]: ", "B").strip()
                if layout not in {"A", "B", "Conflict", "Missing"}:
                    print("Invalid workspace. Use A, B, Conflict, or Missing.")
                    continue
                use_ai = _prompt_yes_no("Use Gemini AI suggestion for duplicate PDF?")
                pref = _ask_line("Preference for Gemini (Enter for default): ") if use_ai else None
                use_chain = _prompt_yes_no("Enable chained Workflow 2 (ZIP + summary + .eml draft)?")
                samples = prepare_samples(DEFAULT_RUNTIME_DIR)
                status = labpack_run(
                    samples / layout,
                    DEFAULT_RUNTIME_DIR,
                    ai=use_ai,
                    preference=pref or None,
                    chain=use_chain,
                    lang=lang,
                )
                done_msg = (
                    f"सबमिशन स्थिति: {status}" if lang == "hi" else f"LabPack finished with status: {status}."
                )
                _maybe_speak(done_msg, lang, voice_on)

            elif choice == "3":
                t_path = _ask_line(
                    "Target folder [default demo_workspaces/Folder_A]: ",
                    str(DEFAULT_DEMO_DIR / "Folder_A"),
                )
                cmd_test_unsafe(argparse.Namespace(target=t_path, workflow=DEFAULT_WORKFLOW_ID))
                _maybe_speak(
                    "असुरक्षित कार्रवाई ब्लॉक कर दी गई है।" if lang == "hi" else "Unsafe action was blocked.",
                    lang,
                    voice_on,
                )

            elif choice == "4":
                cmd_log(argparse.Namespace(limit=15))

            elif choice == "5":
                cmd_undo(argparse.Namespace(run_id=None))

            elif choice == "6":
                cmd_reset_demo(argparse.Namespace())

            elif choice == "7":
                lang = "hi" if lang == "en" else "en"
                msg = "भाषा बदलकर हिंदी हो गई है।" if lang == "hi" else "Language switched to English."
                print(msg)
                _maybe_speak(msg, lang, voice_on)

            elif choice == "8":
                if not sarvam_ok:
                    print("SARVAM_API_KEY is not configured in .env.")
                else:
                    voice_on = not voice_on
                    msg = (
                        ("आवाज़ चालू है।" if lang == "hi" else "Voice output enabled.")
                        if voice_on
                        else ("आवाज़ बंद है।" if lang == "hi" else "Voice output disabled.")
                    )
                    print(msg)
                    _maybe_speak(msg, lang, voice_on)

            else:
                print("Please choose a number from 0 to 8.")
        except (EOFError, KeyboardInterrupt):
            print("\nCancelled current action. Returning to menu.")
        except Exception as exc:
            print(f"[ERROR] {exc}", file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        return _interactive_agent()
    try:
        return int(args.func(args))
    except Exception as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
