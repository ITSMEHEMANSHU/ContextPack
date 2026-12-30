"""Single-user, loopback-only demo. Use one Uvicorn worker."""
from threading import Lock
from time import monotonic
from typing import Literal
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .recipe import LabRecipe
from .executor import read_audit_log
from .labpack import BASE, prepare_samples, workflow

app = FastAPI(title="ContextPack | LabPack", version="0.2")
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
RUNTIME = BASE / "runtime"
lock = Lock()
waiting = {}


@app.middleware("http")
async def local_only(request: Request, call_next):
    if request.url.path == "/workspace" and request.method == "POST":
        size = request.headers.get("content-length", "")
        if not size.isdigit() or len(size) > 9 or int(size) > 17 * 1024 * 1024:
            return JSONResponse({"detail": "Folder request too large"}, status_code=413)
    origin = request.headers.get("origin")
    if origin and origin != str(request.base_url).rstrip("/"):
        return JSONResponse({"detail": "Use the local origin"}, status_code=403)
    if request.method == "POST" and not request.headers.get("content-type","").startswith("application/json"):
        return JSONResponse({"detail": "JSON required"}, status_code=415)
    return await call_next(request)


class Start(BaseModel):
    model_config = ConfigDict(extra="forbid")
    layout: Literal["A", "B", "Missing", "Conflict"] = "B"
    ai: bool = False
    preference: str | None = Field(default=None, max_length=250)
    block: bool = False
    recipe: LabRecipe | None = None


class Reply(BaseModel):
    model_config = ConfigDict(extra="forbid")
    token: str = Field(min_length=32, max_length=32)
    answer: str = Field(max_length=40)


def expire():
    for key, (until, flow, _) in list(waiting.items()):
        if until <= monotonic():
            waiting.pop(key)
            flow.close()


def advance(flow, messages, answer=None):
    try:
        question = next(flow) if answer is None else flow.send(answer)
    except StopIteration as result:
        return {"status": result.value, "messages": messages}
    token = uuid4().hex
    waiting[token] = (monotonic() + 600, flow, messages)
    return {"status": "WAITING", "token": token, "question": question,
            "messages": messages.copy()}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/workflows/validate")
def validate_recipe(recipe: LabRecipe):
    """Return only known declarative fields. Import never starts a run."""
    return recipe


@app.post("/runs")
def start(body: Start):
    """Start a synthetic workflow. Reply to each question via POST /reply."""
    if (body.block and body.ai) or (body.preference and not body.ai):
        raise HTTPException(422, "Check AI, block and preference options")
    with lock:
        expire()
        if len(waiting) >= 12:
            raise HTTPException(429, "Finish pending runs or wait ten minutes")
        samples = prepare_samples(RUNTIME)
        messages = []
        flow = workflow(samples / body.layout, RUNTIME, messages.append, body.block,
                        ai=body.ai, preference=body.preference, recipe=body.recipe)
        return advance(flow, messages)


@app.post("/reply")
def reply(body: Reply):
    """Use the latest single-use token. Answer y, a number, REPLACE or blank to cancel."""
    with lock:
        expire()
        state = waiting.pop(body.token, None)
        if state is None:
            raise HTTPException(409, "Question expired or already answered")
        _, flow, messages = state
        return advance(flow, messages, body.answer)


@app.get("/history")
def history():
    with lock:
        return read_audit_log(runtime_dir=RUNTIME)[:50]

from fastapi.responses import FileResponse
from .labpack import DEST, ROLES, linked

UI = BASE / "frontend"


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(UI / "index.html", headers={"Cache-Control": "no-store"})


@app.get("/assets/{asset}", include_in_schema=False)
def asset_file(asset: Literal["app.js", "style.css"]):
    return FileResponse(UI / asset, headers={"Cache-Control": "no-store"})


@app.get("/result/{layout}/{name}")
def result_file(layout: str, name: str,
                naming: Literal["standard", "labelled"] = "standard"):
    allowed = ROLES.values() if naming == "standard" else ("Lab04.java", "Lab04_report.pdf", "Lab04_output.png")
    dest = DEST + ("_Labelled" if naming == "labelled" else "")
    if name not in allowed:
        raise HTTPException(404, "Unknown file")
    import re
    if layout in {"A", "B", "Missing", "Conflict"}:
        area = "lab_samples"
    elif re.fullmatch(r"[0-9a-f]{32}", layout):
        area = "custom"
    else:
        raise HTTPException(404, "Unknown workspace")
    path = RUNTIME
    for part in ["", area, layout, *dest.split("/"), name]:
        path = path / part
        if linked(path):
            raise HTTPException(403, "Linked paths refused")
    if not path.is_file():
        raise HTTPException(404, "File not available")
    return FileResponse(path, filename=name, media_type="application/octet-stream",
                        headers={"Cache-Control":"no-store","X-Content-Type-Options":"nosniff"})

from .workspace import stage


class SelectedFile(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=180)
    content: str = Field(min_length=1, max_length=16777216)


class FolderSelection(BaseModel):
    model_config = ConfigDict(extra="forbid")
    consent: Literal["stage-synthetic-files"]
    files: list[SelectedFile] = Field(min_length=1, max_length=24)
    recipe: LabRecipe
    ai: bool = False
    preference: str | None = Field(default=None, max_length=250)


@app.post("/workspace")
def selected_folder(body: FolderSelection):
    """Only stage explicitly selected copies. The workflow still requires scope approval."""
    with lock:
        expire()
        if len(waiting) >= 12:
            raise HTTPException(429, "Too many pending runs")
        try:
            root = stage(RUNTIME, body.files)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from None
        except OSError:
            raise HTTPException(422, "Could not stage files. Use shorter names and check disk space.") from None
        messages = []
        flow = workflow(root, RUNTIME, messages.append, ai=body.ai,
                        preference=body.preference, recipe=body.recipe)
        return {**advance(flow, messages), "workspace": root.name}
