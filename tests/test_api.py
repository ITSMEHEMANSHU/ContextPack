import pytest
from fastapi.testclient import TestClient
from context_pack import api
from context_pack.labpack import DEST


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "RUNTIME", tmp_path)
    monkeypatch.setattr(api, "waiting", {})
    with TestClient(api.app, base_url="http://127.0.0.1:8000") as c:
        yield c


def answer(client, state, value):
    response = client.post("/reply", json={"token":state["token"], "answer":value})
    assert response.status_code == 200
    return response.json()


def start(client, layout="B", **kw):
    state = client.post("/runs", json={"layout":layout, **kw}).json()
    assert state["question"]["kind"] == "scope"
    return answer(client, state, "y")


def test_repeat(client):
    assert client.get("/health").json()["status"] == "ok"
    first = start(client)
    preview = answer(client, first, "2")
    assert len(preview["question"]["changes"]) == 3
    assert answer(client, preview, "y")["status"] == "COMPLETE"
    again = answer(client, start(client), "2")
    assert again["status"] == "COMPLETE"
    assert sum("UNCHANGED" in line for line in again["messages"]) == 3
    assert client.get("/history").json()[0]["status"] == "COMPLETE"
    changed = answer(client, start(client), "1")
    assert len(changed["question"]["changes"]) == 1
    approval = answer(client, changed, "y")
    assert approval["question"]["target"].endswith("report.pdf")
    assert answer(client, approval, " REPLACE ")["status"] == "COMPLETE"


def test_decline_and_replay(client):
    state = answer(client, start(client, "Conflict"), "y")
    assert answer(client, state, "n")["status"] == "CANCEL"
    assert not (api.RUNTIME / "lab_samples/Conflict" / DEST / "Lab04.java").exists()
    assert client.post("/reply", json={"token":state["token"],"answer":"REPLACE"}).status_code == 409


def test_block_and_missing(client):
    assert start(client, block=True)["status"] == "BLOCKED"
    assert start(client, "Missing")["status"] == "MISSING"
    assert answer(client, start(client, ai=True), "n")["status"] == "CANCEL"


def test_limits(client):
    assert client.post("/runs", json={"layout":"../"}).status_code == 422
    assert client.post("/runs", json={"root":"C:/"}).status_code == 422
    assert client.post("/runs", json={}, headers={"Origin":"https://example.org"}).status_code == 403


def test_allowed_hosts_default_to_localhost_and_accept_exact_deployment_host(monkeypatch):
    monkeypatch.delenv("CONTEXT_PACK_ALLOWED_HOSTS", raising=False)
    assert api._configured_allowed_hosts() == ["127.0.0.1", "localhost"]
    monkeypatch.setenv("CONTEXT_PACK_ALLOWED_HOSTS", "contextpack-46kf.onrender.com")
    assert api._configured_allowed_hosts() == [
        "127.0.0.1", "localhost", "contextpack-46kf.onrender.com"
    ]


@pytest.mark.parametrize("bad_hosts", ["", "*.onrender.com", "https://contextpack.onrender.com", "contextpack.onrender.com:443"])
def test_allowed_hosts_reject_invalid_entries(monkeypatch, bad_hosts):
    monkeypatch.setenv("CONTEXT_PACK_ALLOWED_HOSTS", bad_hosts)
    with pytest.raises(RuntimeError, match="CONTEXT_PACK_ALLOWED_HOSTS"):
        api._configured_allowed_hosts()


def test_stale_preview(client):
    plan = start(client, "A")
    (api.RUNTIME / "lab_samples/A/Downloads/Lab04_report.pdf").write_bytes(b"changed")
    assert answer(client, plan, "y")["status"] == "STOP"


def test_frontend_and_outputs(client):
    assert client.get("/").status_code == 200
    assert client.get("/assets/app.js").status_code == 200
    assert client.get("/assets/style.css").status_code == 200
    assert client.get("/assets/.env").status_code == 422
    assert client.get("/result/A/report.pdf").status_code == 404
    assert answer(client, start(client, "A"), "y")["status"] == "COMPLETE"
    assert client.get("/result/A/.env").status_code == 404
    for name in ("Lab04.java", "report.pdf", "output.png"):
        response = client.get("/result/A/" + name)
        assert response.content == (api.RUNTIME / "lab_samples/A" / DEST / name).read_bytes()

RECIPE = {"format":"contextpack/labpack-v1","task":"DSA-L04","inputs":"java+pdf+png",
          "access":"read-samples+copy-to-ready","conflicts":"ask-before-replace",
          "naming":"labelled","report":"original"}


def test_portable_recipe(client, tmp_path):
    recipe = client.post("/workflows/validate", json=RECIPE).json()
    assert recipe == RECIPE
    assert not list(tmp_path.iterdir())
    for layout in ("A", "B"):
        state = start(client, layout, recipe=recipe)
        if layout == "B":
            assert state["question"]["suggested"].endswith("Lab04_report.pdf")
            state = answer(client, state, "1")
        assert answer(client, state, "y")["status"] == "COMPLETE"
        response = client.get(f"/result/{layout}/Lab04_report.pdf?naming=labelled")
        assert response.status_code == 200
        assert response.content == (tmp_path/"lab_samples"/layout/"Downloads/Lab04_report.pdf").read_bytes()


@pytest.mark.parametrize("bad", [{"format":"v2"},{"access":"delete"},{"naming":"../outside"},
                                  {"api_key":"test"},{"path":"C:/Users"},{"conflicts":"overwrite"}])
def test_bad_recipe(client, bad):
    recipe = {**RECIPE, **bad}
    assert client.post("/workflows/validate", json=recipe).status_code == 422
    assert client.post("/runs", json={"recipe": recipe}).status_code == 422


def test_restore_screenshot_and_rescan(client, tmp_path):
    assert start(client,"Missing")["status"] == "MISSING"
    samples = tmp_path/"lab_samples"
    (samples/"Missing/Downloads/Lab04_output.png").write_bytes(
        (samples/"A/Downloads/Lab04_output.png").read_bytes())
    assert answer(client,start(client,"Missing"),"y")["status"] == "COMPLETE"

def folder_body(names):
    return {"recipe":RECIPE,"consent":"stage-synthetic-files",
            "files":[{"name":n,"content":"YWJj"} for n in names]}


def test_directory_import(client, tmp_path):
    body = folder_body(["Code/Lab04.java","Files/Reports/Lab04.pdf","Misc/Lab04.png"])
    info = client.post("/workspace",json=body).json()
    assert info["question"]["kind"] == "scope"
    output = tmp_path/"custom"/info["workspace"]/"Ready"
    assert not output.exists()
    assert answer(client,info,"n")["status"] == "CANCEL"
    assert not output.exists()
    fresh = client.post("/workspace",json=body).json()
    assert fresh["workspace"] != info["workspace"]
    plan = answer(client,fresh,"y")
    assert plan["question"]["kind"] == "preview"
    assert answer(client,plan,"y")["status"] == "COMPLETE"
    assert client.get("/result/"+fresh["workspace"]+"/Lab04_output.png?naming=labelled").content == b"abc"


@pytest.mark.parametrize("name",["../Lab04.java","Lab04.exe","Lab03.java","CON/Lab04.pdf",
                                "Ready/Lab04.pdf","A/Lab04.pdf","C:/Lab04.pdf","/Lab04.png"])
def test_directory_rejection(client,tmp_path,name):
    assert client.post("/workspace",json=folder_body(["a/Lab04.pdf",name])).status_code == 422
    assert not (tmp_path/"custom").exists()


def test_directory_no_consent(client):
    body = folder_body(["Lab04.java"])
    del body["consent"]
    assert client.post("/workspace",json=body).status_code == 422
