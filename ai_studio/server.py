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

from . import models as ollama, research
from .bridge import engine
from .formats import ITEMS, compatible
from .guide import guide
from .knowledge import chunks, extract, provenance
from .models import Brief, ModelName, catalogue, is_cloud, verify_model
from .pilot import PILOT, benchmark
from .decisions import can_resolve, fingerprint_review
from .numeric import apply_verified, checks
from .review import (
    LEGACY,
    PREVIOUS,
    PRIOR,
    V24,
    V25,
    RUBRIC,
    changes,
    release_ok,
    revision,
)
from .storage import Store
from .study27.live import Card, diagnose
from .study28.live import ReviewCard, diagnose as verify_card
from .study29.live import (
    Card as Card29,
    Search as Search29,
    diagnose as diagnose29,
    overview as overview29,
)
from .study30 import live as study30
from .study31 import live as study31
from .study32 import live as study32
from .study33 import live as study33
from .workflow import compose, design, review, revise_id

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
    reviewer: ModelName | None = None
    revision: str
    course: dict
    refs: list[list[str]] | None = None


class Release(BaseModel):
    revision: str
    confirmed: bool


class CourseRelease(Release):
    explanations_checked: bool = False


def needs_step_review(job):
    return any(row["step"] for row in job["review"].get("explanations", []))


class Draft(Release):
    review_hash: str


class Resolution(Draft):
    reason: str = Field(min_length=12, max_length=800)
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class Memory(BaseModel):
    rule: str = Field(min_length=6, max_length=300)
    code: str = "all"
    confirmed: bool
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class Compare(BaseModel):
    models: list[ModelName] = Field(min_length=1, max_length=5)
    cloud: bool = False


def encoded(data):
    return json.dumps(data, ensure_ascii=False, indent=2).encode()


def bundle(job, studio):
    if (
        not release_ok(job)
        or job.get("approved") != revise_id(job)
        or (
            needs_step_review(job)
            and job.get("explanations_approved") != job["approved"]
        )
        or job["review"]["revision"] != job["approved"]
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
        "repairs": job.get("repairs", []),
        "retrieval": job.get("index"),
        "provenance": provenance(job["brief"]["source"]),
        "tests": report,
        "sources": {"refs": job["refs"], "passages": chunks(job["brief"]["source"])},
        "experiment": {
            "model": job["identity"],
            "reviewer": job["reviewer"],
            "memory_ids": [m["id"] for m in job.get("memory", [])],
            "calls": job["calls"],
            "revision": job["approved"],
            "explanations_approved": job.get("explanations_approved"),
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
            design(job, publish, store)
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
                    compose(job, sdk, publish, store)
                elif action in ("edit", "repair"):
                    verify_model(job)
                    review(job, sdk, publish, repair=action == "repair")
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
                    if k not in ("type", "image", "media", "starter") and (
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


def verified_draft(job):
    """Rebuild only the last proven correction. Never load edited text from the browser."""
    attempts = job.get("repairs")
    if not attempts or job["review"].get("rubric") != RUBRIC:
        return None
    last = attempts[-1]
    after = last.get("after")
    if (
        not after
        or last.get("accepted") is not False
        or last["original"] != job["review"]
        or job["review"]["revision"] != revise_id(job)
        or after.get("rubric") != RUBRIC
        or after.get("checks") != []
        or after.get("studio", {}).get("blocks") != []
        or not after.get("problems")
    ):
        return None
    proposal = copy.deepcopy(job["course"])
    if not apply_verified(proposal, list(checks(job))):
        return None
    shadow = {**job, "course": proposal}
    if (
        changes(job["course"], proposal) != last.get("changes")
        or after["revision"] != revise_id(shadow)
        or list(checks(shadow))
    ):
        return None
    return {"review": after, "course": proposal}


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
        if int(request.headers.get("content-length", "0") or 0) > 12000000:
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

    evidence = store.home / "study23" / "evidence.json"
    overview = Path(__file__).parent / "study23" / "summary.json"

    def local_diagnosis(diagnose_card, card):
        try:
            return diagnose_card(card)
        except httpx.HTTPError as exc:
            raise HTTPException(
                503, "Перевірте доступність Ollama та локальних моделей."
            ) from exc
        except (KeyError, TypeError, ValueError) as exc:
            raise HTTPException(400, str(exc)[:280]) from exc

    def review_download(log, version, replay, page):
        try:
            report = page(replay(json.loads(log["evidence"])))
        except (
            ValueError,
            TypeError,
            KeyError,
            IndexError,
            AttributeError,
            OverflowError,
            RecursionError,
        ) as exc:
            raise HTTPException(
                400, f"Перевірте цілісність журналу та відповідність протоколу {version}."
            ) from exc
        number = version.replace(".", "")
        return Response(
            report,
            media_type="text/html",
            headers={"Content-Disposition": f'attachment; filename="Review-{number}.html"'},
        )

    @app.get("/api/study33")
    def arbitrated_overview():
        return study33.overview()

    @app.post("/api/study33/diagnose")
    def arbitrated_card(card: Card29 | Search29):
        return local_diagnosis(study33.diagnose, card)

    @app.post("/api/study33/replay")
    def replay_arbitrated(log: dict):
        from .study33.kit import page
        from .study33.report import replay

        return review_download(log, "3.3", replay, page)

    @app.get("/api/study32")
    def contextual_overview():
        return study32.overview()

    @app.post("/api/study32/diagnose")
    def contextual_card(card: Card29 | Search29):
        return local_diagnosis(study32.diagnose, card)

    @app.post("/api/study32/replay")
    def replay_contextual(log: dict):
        from .study32.kit import page
        from .study32.report import replay

        return review_download(log, "3.2", replay, page)

    @app.get("/api/study31")
    def grounded_overview():
        return study31.overview()

    @app.post("/api/study31/diagnose")
    def grounded_card(card: Card29 | Search29):
        return local_diagnosis(study31.diagnose, card)

    @app.post("/api/study31/replay")
    def replay_grounded(log: dict):
        from .study31.kit import page
        from .study31.report import replay

        return review_download(log, "3.1", replay, page)

    @app.get("/api/study30")
    def adaptive_overview():
        return study30.overview()

    @app.post("/api/study30/diagnose")
    def adaptive_card(card: Card29 | Search29):
        return local_diagnosis(study30.diagnose, card)

    @app.post("/api/study30/replay")
    def replay_adaptive(log: dict):
        from .study30.kit import page
        from .study30.report import replay

        return review_download(log, "3.0", replay, page)

    @app.get("/api/study29")
    def specialist_overview():
        return overview29()

    @app.post("/api/study29/diagnose")
    def specialist_card(card: Card29 | Search29):
        return local_diagnosis(diagnose29, card)

    @app.post("/api/study29/replay")
    def replay_specialists(log: dict):
        from .study29.kit import page
        from .study29.report import replay

        return review_download(log, "2.9", replay, page)

    @app.get("/api/study28")
    def evidence_overview():
        from .study28.cases import HERE, samples
        from .study28.protocol import NAMES

        path = HERE / "summary.json"
        return {
            "summary": json.loads(path.read_text(encoding="utf8"))
            if path.is_file()
            else {},
            "names": NAMES,
            "examples": [
                {"id": r["topic"], "task": r["task"]}
                for r in samples()
                if r["truth"] == "OK"
            ],
        }

    @app.post("/api/study28/diagnose")
    def local_evidence(card: ReviewCard):
        try:
            return verify_card(card)
        except httpx.HTTPError as exc:
            raise HTTPException(
                503, "Перевірте локальну Ollama та наявність потрібних моделей."
            ) from exc
        except (ValueError, KeyError, TypeError) as exc:
            raise HTTPException(400, str(exc)[:280]) from exc

    @app.post("/api/study28/replay")
    def replay_evidence(log: dict):
        from .study28.report import replay
        from .study28.kit import page

        try:
            report = page(replay(json.loads(log["evidence"])))
        except (
            ValueError,
            TypeError,
            KeyError,
            IndexError,
            AttributeError,
            OverflowError,
            RecursionError,
        ) as exc:
            raise HTTPException(
                400, "Потрібен повний незмінений журнал серії 2.8."
            ) from exc
        return Response(
            report,
            media_type="text/html",
            headers={"Content-Disposition": 'attachment; filename="Review-28.html"'},
        )

    @app.get("/api/study27")
    def pedagogy():
        from .study27.cases import anchors

        path = Path(__file__).parent / "study27" / "summary.json"
        return {
            "summary": json.loads(path.read_text(encoding="utf8"))
            if path.is_file()
            else {},
            "examples": [
                dict(title=info["id"] + " · " + info["title"], task=task)
                for info, task, _, _ in anchors()
            ],
        }

    @app.post("/api/study27/diagnose")
    def inspect_card(card: Card):
        try:
            return diagnose(card)
        except httpx.HTTPError as exc:
            raise HTTPException(
                503, "Локальна Ollama недоступна. Перевірте службу й моделі."
            ) from exc
        except (ValueError, KeyError, TypeError) as exc:
            raise HTTPException(400, str(exc)[:280]) from exc

    @app.post("/api/study27/replay")
    def replay_pedagogy(log: dict):
        from .study27.report import replay
        from .study27.kit import page

        try:
            report = page(replay(json.loads(log["evidence"])))
        except (
            ValueError,
            TypeError,
            KeyError,
            IndexError,
            AttributeError,
            OverflowError,
            RecursionError,
        ) as exc:
            raise HTTPException(
                400, "Потрібен повний незмінений журнал серії 2.7."
            ) from exc
        return Response(
            report,
            media_type="text/html",
            headers={"Content-Disposition": 'attachment; filename="Review-27.html"'},
        )

    @app.get("/api/study26")
    def arbitration_overview():
        path = Path(__file__).parent / "study26" / "summary.json"
        return json.loads(path.read_text(encoding="utf8")) if path.is_file() else {}

    @app.post("/api/study26/calibrate")
    def prior_calibration(log: dict):
        from .study26.calibration import assessment

        try:
            return assessment(json.loads(log["panel"]))
        except (ValueError, TypeError, IndexError, KeyError, AttributeError) as exc:
            raise HTTPException(
                400, "Потрібне зведення обох експертів серії 2.5."
            ) from exc

    @app.post("/api/study26/replay")
    def arbitration_panel(log: dict):
        from .study26.report import replay
        from .study26.kit import write_kit

        try:
            result = replay(json.loads(log["evidence"]))
        except (ValueError, TypeError, IndexError, KeyError, AttributeError) as exc:
            raise HTTPException(
                400, "Потрібен цілісний журнал експерименту 2.6."
            ) from exc
        archive = io.BytesIO()
        write_kit(result, archive)
        return Response(
            archive.getvalue(),
            media_type="application/zip",
            headers={"Content-Disposition": 'attachment; filename="Readers-26.zip"'},
        )

    @app.get("/api/study25")
    def adaptive_overview():
        path = Path(__file__).parent / "study25" / "summary.json"
        return json.loads(path.read_text(encoding="utf8")) if path.is_file() else {}

    @app.post("/api/study25/replay")
    def adaptive_panel(log: dict):
        from .study25.report import replay, write_kit

        try:
            result = replay(json.loads(log["evidence"]))
        except (ValueError, TypeError, IndexError, KeyError, AttributeError) as exc:
            raise HTTPException(
                400, "Потрібен цілісний журнал експерименту 2.5."
            ) from exc
        archive = io.BytesIO()
        write_kit(result, archive)
        return Response(
            archive.getvalue(),
            media_type="application/zip",
            headers={"Content-Disposition": 'attachment; filename="Readers-25.zip"'},
        )

    @app.get("/api/study24")
    def paired_overview():
        path = Path(__file__).parent / "study24" / "summary.json"
        return json.loads(path.read_text(encoding="utf8")) if path.is_file() else {}

    @app.post("/api/study24/compare")
    def paired_panel(logs: dict):
        from .study24.compare import compare_logs

        try:
            return reader_zip(
                compare_logs(
                    json.loads(logs["baseline"]), json.loads(logs["candidate"])
                )
            )
        except (ValueError, TypeError, IndexError, KeyError, AttributeError) as exc:
            raise HTTPException(
                400,
                "Потрібні цілі журнали однієї серії з різними локальними рецензентами.",
            ) from exc

    @app.get("/api/study23")
    def trial():
        from .study23.report import measured

        if evidence.is_file():
            return dict(measured(evidence)["summary"], local=True)
        return dict(json.loads(overview.read_text(encoding="utf8")), local=False)

    @app.get("/api/study23/panel")
    def readers():
        from .study23.report import replay

        if not evidence.is_file():
            raise HTTPException(404, "Локальний журнал відсутній.")
        return reader_zip(replay(evidence))

    @app.post("/api/study23/replay")
    def replay_local(log: dict):
        from .study23.report import replay_data

        try:
            return reader_zip(replay_data(log))
        except (ValueError, TypeError, IndexError, KeyError, AttributeError) as exc:
            raise HTTPException(400, "Пошкоджений або несумісний журнал.") from exc

    def reader_zip(trial_result):

        from .study22 import samples
        from .reliability.kit import build

        result = io.BytesIO()
        build(trial_result, result, samples=list(samples()))
        version = "2.4" if trial_result.get("paired24") else "2.3"
        return Response(
            result.getvalue(),
            media_type="application/zip",
            headers={
                "Content-Disposition": f'attachment; filename="AI-Studio-{version}-Expert-Panel-UK.zip"'
            },
        )

    @app.post("/api/extract")
    async def import_text(request: Request, name: str):
        raw = bytearray()
        async for part in request.stream():
            if len(raw) + len(part) > 12000000:
                raise HTTPException(413)
            raw.extend(part)
        try:
            return extract(Path(name).name[:180], bytes(raw))
        except ValueError as e:
            raise HTTPException(400, str(e)[:240]) from e
        except Exception as e:
            raise HTTPException(400, "Не вдалося прочитати документ або архів.") from e

    formats = [{"code": item["code"], "names": item["names"]} for item in ITEMS]

    @app.get("/api/research-example/{lang}")
    def research_example(lang: str):
        if lang not in ("uk", "en"):
            raise HTTPException(400, "Мова має бути uk або en.")
        return research.example(lang)

    @app.get("/api/status")
    def status():
        try:
            models = [
                k
                for k, v in catalogue().items()
                if not is_cloud(k) and not v.get("remote_host")
            ]
            return {
                "models": models,
                "online": True,
                "pilot": PILOT,
                "formats": formats,
            }
        except (httpx.HTTPError, KeyError, ValueError):
            return {"models": [], "online": False, "pilot": PILOT, "formats": formats}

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
        job = get(id)
        if job.get("review") and job["state"] == "blocked":
            job["review_hash"] = fingerprint_review(job["review"])
            draft = verified_draft(job)
            if draft is not None:
                job["draft_hash"] = fingerprint_review(draft["review"])
        return job

    def enqueue(job, action):
        job.update(action=action, state="busy", step="У черзі", error="")
        store.put(job)
        worker.submit(run_stage, job, store)
        return {"id": job["id"]}

    @app.post("/api/projects")
    def new(b: Brief):
        if is_cloud(b.model) or is_cloud(b.reviewer):
            raise HTTPException(400, "Для курсу виберіть локальну модель.")
        if b.routing == "manual" and b.model == b.reviewer:
            raise HTTPException(400, "Потрібні різні моделі.")
        brief = b.model_dump()
        try:
            if research.enabled(brief):
                research.inputs(brief)
                brief["manual"] = True
            allowed = compatible(brief)
            if b.focus != "auto" and b.focus not in allowed:
                raise ValueError("Перевірте формат, медіа або рядок Lab.")
        except ValueError as e:
            raise HTTPException(400, str(e)) from e
        memory = store.memories(b.lang)[:24] if b.use_memory else []
        return enqueue({"brief": brief, "calls": [], "memory": memory}, "design")

    @app.get("/api/memory")
    def memory():
        return store.memories()

    @app.post("/api/projects/{id}/memory")
    def remember(id: str, d: Memory):
        job = get(id, ["ready"])
        if (
            not d.confirmed
            or not release_ok(job)
            or d.code not in ["all", *[x["code"] for x in job["course"]["lessons"]]]
        ):
            raise HTTPException(409, "Підтвердьте правило для випущеного курсу.")
        return {"id": store.remember(job, d.code, d.rule)}

    @app.post("/api/memory/{key}/forget")
    def forget(key: str):
        if not store.forget(key):
            raise HTTPException(404)
        return {"removed": True}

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
            if "reviewer" not in job:
                raise HTTPException(409, "Відкрийте джерело в новому проєкті 2.9.")
            job.update(selected=d.model_dump(exclude={"index"}), selection=d.index)
            return enqueue(job, "compose")

    @app.post("/api/projects/{id}/edit")
    def update(id: str, d: Edit):
        with lock:
            job = get(id, ["blocked", "review"])
            if not job.get("reviewer"):
                raise HTTPException(
                    409, "Створіть новий проєкт 2.9 з незалежним рецензентом."
                )
            prior = job.get("review", {})
            historic = prior.get("rubric") in (
                LEGACY,
                PREVIOUS,
                PRIOR,
                V24,
                V25,
            ) and d.revision == prior.get("revision") == revision(job, prior["rubric"])
            if revise_id(job) != d.revision and not historic:
                raise HTTPException(409, "Версія змінилася.")
            if not valid_edit(job, d.course):
                raise HTTPException(400, "Змініть лише непорожні текстові поля блоків.")
            if research.enabled(job["brief"]):
                try:
                    research.verify(
                        {
                            **job,
                            "course": d.course,
                            "refs": d.refs if d.refs is not None else job["refs"],
                        }
                    )
                except ValueError as exc:
                    raise HTTPException(400, str(exc)) from exc
            elif d.refs is not None:
                passages = chunks(job["brief"]["source"])
                if len(d.refs) != len(d.course["lessons"]) or any(
                    not 1 <= len(refs) <= 10 or any(r not in passages for r in refs)
                    for refs in d.refs
                ):
                    raise HTTPException(
                        400, "Перевірте ідентифікатори опорних уривків."
                    )
            alternate = None
            if d.reviewer is not None:
                if d.course != job["course"] or (
                    d.refs is not None and d.refs != job["refs"]
                ):
                    raise HTTPException(
                        409,
                        "Спочатку збережіть зміни. Для порівняння потрібен незмінений курс.",
                    )
                if is_cloud(d.reviewer):
                    raise HTTPException(
                        400, "Для матеріалів курсу потрібна локальна модель."
                    )
                try:
                    alternate = ollama.identify(d.reviewer)
                    ollama.assert_pair(job["identity"], alternate)
                    ollama.assert_pair(job["reviewer"], alternate)
                    for person in job.get("panel", {}).get("roles", {}).values():
                        ollama.assert_pair(person, alternate)
                except (ValueError, KeyError, httpx.HTTPError) as exc:
                    raise HTTPException(
                        400,
                        "Виберіть іншу локальну модель з відмінними від автора й попереднього рецензента вагами.",
                    ) from exc
            job.setdefault("history", []).append(
                {
                    "review": job.pop("review"),
                    "course": job["course"],
                    "refs": job["refs"],
                }
            )
            if alternate:
                job.pop("panel", None)
                job["brief"]["routing"] = "manual"
                job["brief"]["reviewer"] = alternate["model"]
                job["reviewer"] = alternate
                job.pop("approved", None)
            if d.refs is not None:
                job["refs"] = d.refs
            job["course"] = d.course
            job["lessons"] = d.course["lessons"]
            return enqueue(job, "edit")

    @app.post("/api/projects/{id}/repair")
    def repair(id: str, d: Release):
        with lock:
            job = get(id, ["blocked"])
            if (
                not d.confirmed
                or not job["brief"].get("repairs")
                or d.revision != revise_id(job)
            ):
                raise HTTPException(409, "Перевірте версію і ліміт правок.")
            return enqueue(job, "repair")

    @app.post("/api/projects/{id}/draft")
    def reopen_draft(id: str, d: Draft):
        with lock:
            job = get(id, ["blocked"])
            draft = verified_draft(job)
            if (
                not d.confirmed
                or d.revision != revise_id(job)
                or draft is None
                or d.review_hash != fingerprint_review(draft["review"])
            ):
                raise HTTPException(409, "Немає перевіреної правки для цієї версії.")
            job.setdefault("history", []).append(
                {
                    "review": job["review"],
                    "course": job["course"],
                    "refs": job["refs"],
                }
            )
            job.update(draft, state="blocked")
            job["lessons"] = job["course"]["lessons"]
            job.pop("approved", None)
            store.put(job)
            return {"id": id}

    @app.post("/api/projects/{id}/resolve")
    def resolve(id: str, d: Resolution):
        with lock:
            job = get(id, ["blocked"])
            report = job["review"]
            if (
                not d.confirmed
                or d.revision != revise_id(job)
                or d.revision != report.get("revision")
                or d.review_hash != fingerprint_review(report)
                or not can_resolve(job, report)
            ):
                raise HTTPException(409, "Звірте обчислення та актуальну рецензію.")
            report["resolution"] = d.model_dump()
            if not release_ok(job):
                raise HTTPException(409, "Залишилися невирішені зауваження.")
            job.pop("approved", None)
            job["state"] = "review"
            store.put(job)
            return {"id": id}

    @app.post("/api/projects/{id}/release")
    def release(id: str, d: CourseRelease):
        with lock:
            job = get(id, ["review"])
            if (
                not d.confirmed
                or not release_ok(job)
                or (needs_step_review(job) and not d.explanations_checked)
                or d.revision != revise_id(job)
                or d.revision != job["review"]["revision"]
            ):
                raise HTTPException(409, "Перевірте й погодьте останню версію.")
            job["approved"] = d.revision
            job["explanations_approved"] = (
                d.revision if d.explanations_checked else None
            )
            return enqueue(job, "release")

    @app.post("/api/projects/{id}/retry")
    def retry(id: str):
        with lock:
            job = get(id, ["error"])
            if "brief" in job and "reviewer" not in job["brief"]:
                raise HTTPException(409, "Відкрийте джерело в новому проєкті 2.9.")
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
