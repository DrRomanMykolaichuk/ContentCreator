"""Loopback-only HTTP application. The orchestrator, not the model, owns transitions."""

import copy
import io
import json
import threading
import traceback
import zipfile
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, ConfigDict, Field

from .bridge import engine
from .guide import guide
from .models import Brief, ModelName, catalogue, is_cloud
from .pilot import PILOT, benchmark
from .storage import Store
from .workflow import chunks, compose, design, review, revise_id, verify_model

WEB = Path(__file__).parent / "web"
PORT = 8765


class Approval(BaseModel):
    index: int = Field(ge=0, le=2)
    title: str = Field(min_length=1, max_length=150)
    hook: str = Field(min_length=1, max_length=450)
    outcome: str = Field(min_length=1, max_length=450)
    proof: str = Field(min_length=1, max_length=450)
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class Edit(BaseModel):
    revision: str
    course: dict
    refs: list[list[str]] | None = None


class Release(BaseModel):
    revision: str
    confirmed: bool


class Compare(BaseModel):
    models: list[ModelName] = Field(min_length=1, max_length=5)
    cloud: bool = False


def encoded(data):
    return json.dumps(data, ensure_ascii=False, indent=2).encode()


def bundle(job, studio):
    if (
        job.get("approved") != revise_id(job)
        or job["review"]["revision"] != job["approved"]
        or job["review"]["problems"]
    ):
        raise ValueError("Потрібне погодження перевіреної версії.")
    c = job["course"]
    if studio.audit(c)["blocks"]:
        raise ValueError("Studio зупинила експорт.")
    data, report = studio.package(c)
    job["tests"] = report
    files = {
        "course.json": encoded(c),
        "course.html": studio.preview(c).encode(),
        "course-SCORM12.zip": data,
    }
    parts = {
        "assessment": job["review"]["studio"]["keysForReview"],
        "concept": job["selected"],
        "course-plan": job["plan"],
        "review": job["review"],
        "tests": report,
        "sources": {"refs": job["refs"], "passages": chunks(job["brief"]["source"])},
        "experiment": {
            "model": job["identity"],
            "calls": job["calls"],
            "revision": job["approved"],
            "history": job.get("history", []),
        },
    }
    kit = io.BytesIO()
    with zipfile.ZipFile(kit, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(
            "instructor/instructor-guide.pdf", guide(studio.browser, job, report)
        )
        for k, v in files.items():
            z.writestr(k, v)
        for k, v in parts.items():
            z.writestr("instructor/" + k + ".json", encoded(v))
    files["instructor-kit.zip"] = kit.getvalue()
    return files


def run_stage(job, store):
    def publish(label):
        job["step"] = label
        store.put(job)

    files = None
    try:
        action = job["action"]
        if action == "design":
            design(job, publish)
        elif action == "compare":
            job["results"] = []
            for model in job["models"]:
                publish(model)
                try:
                    job["results"].append(benchmark(model, job["cloud"]))
                except (ValueError, KeyError, httpx.HTTPError) as exc:
                    job["results"].append({"model": model, "error": str(exc)[:240]})
            job["state"] = "compared"
            files = {"benchmark.json": encoded(job["results"])}
        else:
            publish("Chromium · Studio")
            with engine() as sdk:
                if action == "release":
                    publish("SCORM 1.2 · ZIP, XSD, LMS")
                    files = bundle(job, sdk)
                    job["state"] = "ready"
                elif action == "compose":
                    compose(job, sdk, publish)
                elif action == "edit":
                    verify_model(job)
                    review(job, sdk, publish)
                else:
                    raise ValueError("Unknown step")
        job["step"] = ""
    except Exception as exc:
        job["state"] = "error"
        if isinstance(exc, httpx.ConnectError):
            job["error"] = "Ollama недоступна. Запустіть Ollama і повторіть етап."
        else:
            job["error"] = f"{type(exc).__name__} · {str(exc)[:650]}"
            traceback.print_exc()
    store.put(job, files)


def valid_edit(job, course):
    """Restrict editing to text in existing blocks. Prevent replacing formats or removing tasks."""
    old = job["course"]

    def skeleton(c):
        clone = copy.deepcopy(c)
        for lesson in clone["lessons"]:
            for block in lesson["blocks"]:
                for k in list(block):
                    if k in (
                        "body",
                        "title",
                        "feedback",
                        "options",
                        "key",
                        "rows",
                    ) and (
                        block["type"] != "lab" or k in ("body", "title", "feedback")
                    ):
                        if (
                            not isinstance(block[k], str)
                            or not block[k].strip()
                            or len(block[k]) > 3000
                        ):
                            return None
                        block[k] = ""
        return clone

    try:
        a = skeleton(course)
        return a is not None and a == skeleton(old)
    except (KeyError, TypeError, AttributeError):
        return False


def create_app(home=None, port=PORT):
    store = Store(home)
    worker = ThreadPoolExecutor(max_workers=1)
    lock = threading.Lock()

    @asynccontextmanager
    async def lifespan(app):
        yield
        worker.shutdown(wait=True)

    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
    host = f"127.0.0.1:{port}"

    @app.middleware("http")
    async def local(request: Request, call_next):
        if (
            request.headers.get("host") != host
            or request.headers.get("origin", "http://" + host) != "http://" + host
        ):
            return Response(status_code=403)
        if request.method != "GET" and request.headers.get("x-cc-studio") != "1":
            return Response(status_code=403)
        if int(request.headers.get("content-length", "0") or 0) > 1200000:
            return Response(status_code=413)
        response = await call_next(request)
        response.headers.update(
            {
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
                "Cross-Origin-Resource-Policy": "same-origin",
                "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'",
            }
        )
        return response

    @app.get("/")
    def index():
        return FileResponse(WEB / "index.html")

    @app.get("/ui/{name}")
    def asset(name: str):
        if name not in ["studio.css", "studio.js"]:
            raise HTTPException(404)
        return FileResponse(WEB / name)

    @app.get("/api/status")
    def status():
        try:
            models = [
                k
                for k, v in catalogue().items()
                if not is_cloud(k) and not v.get("remote_host")
            ]
            return {"models": models, "online": True, "pilot": PILOT}
        except (httpx.HTTPError, KeyError, ValueError):
            return {"models": [], "online": False, "pilot": PILOT}

    @app.get("/api/projects")
    def projects():
        return store.recent()

    def get(id, allowed=()):
        job = store.get(id)
        if not job:
            raise HTTPException(404)
        if allowed and job["state"] not in allowed:
            raise HTTPException(409, "Перевірте поточний етап.")
        return job

    @app.get("/api/projects/{id}")
    def detail(id: str):
        return get(id)

    def enqueue(job, action):
        job.update(action=action, state="busy", step="У черзі", error="")
        store.put(job)
        worker.submit(run_stage, job, store)
        return {"id": job["id"]}

    @app.post("/api/projects")
    def new(b: Brief):
        if is_cloud(b.model):
            raise HTTPException(400, "Для курсу виберіть локальну модель.")
        return enqueue({"brief": b.model_dump(), "calls": []}, "design")

    @app.post("/api/compare")
    def compare(d: Compare):
        if not d.cloud and any(is_cloud(n) for n in d.models):
            raise HTTPException(400, "Потрібен дозвіл на хмарний тест.")
        return enqueue(
            {"models": list(dict.fromkeys(d.models)), "cloud": d.cloud}, "compare"
        )

    @app.post("/api/projects/{id}/choose")
    def choose(id: str, d: Approval):
        with lock:
            job = get(id, ["choice"])
            job.update(selected=d.model_dump(exclude={"index"}), selection=d.index)
            return enqueue(job, "compose")

    @app.post("/api/projects/{id}/edit")
    def update(id: str, d: Edit):
        with lock:
            job = get(id, ["blocked", "review"])
            if revise_id(job) != d.revision:
                raise HTTPException(409, "Версія змінилася.")
            if not valid_edit(job, d.course):
                raise HTTPException(400, "Змініть лише непорожні текстові поля блоків.")
            if d.refs is not None:
                passages = chunks(job["brief"]["source"])
                if len(d.refs) != len(d.course["lessons"]) or any(
                    not 1 <= len(refs) <= 10 or any(r not in passages for r in refs)
                    for refs in d.refs
                ):
                    raise HTTPException(
                        400, "Перевірте ідентифікатори опорних уривків."
                    )
            job.setdefault("history", []).append(
                {
                    "review": job.pop("review"),
                    "course": job["course"],
                    "refs": job["refs"],
                }
            )
            if d.refs is not None:
                job["refs"] = d.refs
            job["course"] = d.course
            job["lessons"] = d.course["lessons"]
            return enqueue(job, "edit")

    @app.post("/api/projects/{id}/release")
    def release(id: str, d: Release):
        with lock:
            job = get(id, ["review"])
            if (
                not d.confirmed
                or d.revision != revise_id(job)
                or d.revision != job["review"]["revision"]
                or job["review"]["problems"]
            ):
                raise HTTPException(409, "Перевірте й погодьте останню версію.")
            job["approved"] = d.revision
            return enqueue(job, "release")

    @app.post("/api/projects/{id}/retry")
    def retry(id: str):
        with lock:
            job = get(id, ["error"])
            return enqueue(job, job["action"])

    @app.get("/api/projects/{id}/preview")
    def preview(id: str):
        job = get(id, ["review", "ready", "blocked"])
        if any(e["rule"] == "schema" for e in job["review"]["studio"]["blocks"]):
            raise HTTPException(409, "Спочатку виправте структуру курсу.")
        with engine() as sdk:
            return Response(
                sdk.preview(job["course"]),
                media_type="application/octet-stream",
                headers={"Content-Disposition": 'attachment; filename="preview.html"'},
            )

    @app.get("/api/projects/{id}/files/{name}")
    def fetch(id: str, name: str):
        get(id, ["ready", "compared"])
        data = store.file(id, name)
        if data is None:
            raise HTTPException(404)
        return Response(
            data,
            media_type="application/octet-stream",
            headers={"Content-Disposition": f'attachment; filename="{name}"'},
        )

    return app
