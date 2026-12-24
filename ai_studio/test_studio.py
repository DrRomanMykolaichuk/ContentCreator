"""Integration tests use controlled model responses and the real Studio player in Chromium."""

import copy
import io
import json
import os
import sys
import tempfile
import time
import unittest
import zipfile
from unittest.mock import patch

from fastapi.testclient import TestClient
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from .models import fingerprint, identify
from .pilot import PILOT
from .quality import workshop_checks
from .server import create_app
from .storage import Store
from .workflow import search

ORIGIN = "http://127.0.0.1:8765"
HEADERS = {"x-cc-studio": "1"}
CHOICE = {
    "title": "Trace a call",
    "hook": "Was the tool called?",
    "outcome": "Diagnose a missing call.",
    "proof": "Locate the first missing record.",
}


def fake_identity(name):
    return dict(
        model=name,
        provider="ollama-local",
        digest=fingerprint(name),
        weights=fingerprint([name]),
    )


def fake_request(model, messages, schema, *, reviewer="llama3.2:3b"):
    role = messages[0]["content"].split("You are the ")[-1].split(" for a practical")[0]
    ctx = json.loads(messages[1]["content"].split("\nDATA\n", 1)[1])
    if role == "Instructional Designer":
        result = {
            "concepts": [{**CHOICE, "title": "Course " + str(i)} for i in range(3)]
        }
    elif role == "Course Architect":
        result = dict(
            opening="B1",
            practice="W2",
            reason="What comes first?",
            task="Match each component to an action.",
        )
    elif role == "Content Author":
        result = {
            "ref": "L1.1",
            "1_text": dict(title="The catalogue", body="Discovery lists tools."),
            "2_single": dict(
                title="Discovery",
                body="What lists tools?",
                options=["tools/list", "init", "call"],
                key="1",
                feedback="Discovery uses the list method.",
            ),
        }
    elif role == "Interaction Designer":
        if "1_form" in schema["properties"]:
            result = {
                "ref": "L1.1",
                "1_form": dict(
                    title="Build a tool",
                    body="Submit the code with evidence.",
                    rows=["Code", "Run", "Explain"],
                ),
            }
        else:
            result = {
                "ref": "L1.1",
                "1_match": dict(
                    title="Match",
                    body="Find each role.",
                    rows=["Client | Sends", "Server | Executes", "Model | Proposes"],
                ),
            }
    elif role == "Assessment Designer":
        result = {
            "cases": [
                dict(
                    question="A call was sent. What confirms success?",
                    answer="The matching server result",
                    wrong=["Catalogue", "Prompt"],
                    why="A returned value is evidence.",
                    ref="L1.1",
                ),
                dict(
                    question="Only a proposal was recorded. Next check?",
                    answer="Client trace",
                    wrong=["Output colour", "Item title"],
                    why="The trace will show dispatch.",
                    ref="L1.1",
                ),
            ]
        }
    elif role.startswith("Virtual Student / "):
        assert model == reviewer
        assert (
            "instructor_preferences" not in ctx
            and "key" not in ctx
            and "feedback" not in ctx
        )
        result = {"reason": "The trace shows the step."}
        if "task" in ctx["tasks"]:
            result["approach"] = "Submit the trace."
        else:
            for k, answer in enumerate(
                ["The matching server result", "Client trace"], 1
            ):
                key = f"case_{k}"
                q = ctx["tasks"][key]
                assert set(q) == {"question", "options"} and answer in q["options"]
                result[key] = answer
    elif role == "Blind recomputation":
        assert set(ctx) == {"question", "options", "evidence"}
        assert model == "gemma4:latest"
        result = dict(answer="Client trace", reason="The trace will show dispatch.")
    elif role.startswith("Specialist / "):
        assert "profiles" not in ctx and "critic" not in ctx
        result = dict(
            verdict="PASS",
            citation="1@" + ctx["lessons"][0]["refs"][0],
            finding="Source agrees.",
            remedy="-",
        )
    elif role == "Independent reviewer":
        assert model == reviewer and not set(ctx) & {
            "profiles",
            "instructor_preferences",
            "calls",
        }
        result = dict(
            accuracy="PASS",
            assessment="PASS",
            design="PASS",
            lesson="all",
            advice="Check transfer.",
        )
    else:
        raise ValueError(role)
    return json.dumps(result), dict(
        model=model, seconds=0, request_hash=fingerprint(messages)
    )


class Flow(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = tmp.name
        for m in [
            patch("ai_studio.models.identify", side_effect=fake_identity),
            patch("ai_studio.models.request", side_effect=fake_request),
        ]:
            m.start()
            self.addCleanup(m.stop)
        self.client = TestClient(create_app(tmp.name), base_url=ORIGIN, headers=HEADERS)
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)

    def post(self, path, data):
        r = self.client.post("/api/" + path, json=data)
        self.assertEqual(r.status_code, 200, r.text)
        url = "/api/projects/" + r.json()["id"]
        for _ in range(550):
            job = self.client.get(url).json()
            if job["state"] != "busy":
                self.assertNotEqual(job["state"], "error", job.get("error"))
                return job
            time.sleep(0.1)
        self.fail("timeout")

    def test_different_reviewer_same_material(self):
        job = self.post("projects", PILOT.model_dump())
        base = "projects/" + job["id"] + "/"
        job = self.post(base + "choose", dict(index=0, **CHOICE))
        version = job["review"]["revision"]
        original = dict(course=job["course"], refs=job["refs"], revision=version)
        for model in [
            job["identity"]["model"],
            job["reviewer"]["model"],
            "gemma4:cloud",
        ]:
            self.assertEqual(
                self.client.post(
                    "/api/" + base + "edit", json=dict(original, reviewer=model)
                ).status_code,
                400,
            )
        other = dict(original, reviewer="phi4-mini:latest")
        changed = copy.deepcopy(other)
        changed["course"]["lessons"][0]["blocks"][0]["title"] = "Modified title"
        self.assertEqual(
            self.client.post("/api/" + base + "edit", json=changed).status_code, 409
        )
        with patch(
            "ai_studio.models.request",
            side_effect=lambda *args: fake_request(*args, reviewer=other["reviewer"]),
        ):
            new = self.post(base + "edit", other)
        self.assertEqual(new["course"], job["course"])
        self.assertEqual(new["history"][-1]["review"], job["review"])
        self.assertEqual(new["review"]["reviewer"]["model"], "phi4-mini:latest")
        self.assertNotEqual(version, new["review"]["revision"])
        self.assertEqual(
            self.client.post(
                "/api/" + base + "release", json=dict(confirmed=True, revision=version)
            ).status_code,
            409,
        )

    def run_flow(self, manual):
        b = PILOT.model_dump()
        b.update(manual=manual, lang="en" if manual else "uk")
        job = self.post("projects", b)
        self.assertEqual(len(job["concepts"]), 3)
        base = "projects/" + job["id"] + "/"
        self.assertEqual(
            self.client.get("/api/" + base + "files/course-SCORM12.zip").status_code,
            409,
        )
        job = self.post(base + "choose", dict(index=0, **CHOICE))
        self.assertEqual(job["state"], "review", job.get("review"))
        self.assertEqual(len(job["ranking"]), 61)
        self.assertIn("T5", job["plan"]["route"])
        self.assertEqual(sum(job["plan"]["minutes"]), 20)
        release = {"revision": job["review"]["revision"], "confirmed": False}
        self.assertEqual(
            self.client.post("/api/" + base + "release", json=release).status_code, 409
        )
        if not manual:
            tamper = copy.deepcopy(job["course"])
            tamper["lessons"].pop()
            self.assertEqual(
                self.client.post(
                    "/api/" + base + "edit",
                    json={"revision": release["revision"], "course": tamper},
                ).status_code,
                400,
            )
            course = job["course"]
            block = course["lessons"][-1]["blocks"][0]
            saved = block["key"]
            block["key"] = str(int(saved) % 3 + 1)
            blocked = self.post(
                base + "edit", dict(revision=release["revision"], course=course)
            )
            self.assertEqual(blocked["state"], "blocked")
            self.assertEqual(
                self.client.post(
                    "/api/" + base + "release",
                    json=dict(confirmed=True, revision=blocked["review"]["revision"]),
                ).status_code,
                409,
            )
            block["key"] = saved
            block["feedback"] = "Check the recorded client request."
            job = self.post(
                base + "edit",
                dict(revision=blocked["review"]["revision"], course=course),
            )
            self.assertEqual(job["state"], "review")
            release["confirmed"] = True
            self.assertEqual(
                self.client.post("/api/" + base + "release", json=release).status_code,
                409,
            )
        final = self.post(
            base + "release", dict(confirmed=True, revision=job["review"]["revision"])
        )
        self.assertEqual(final["state"], "ready")
        self.assertEqual(
            [t["score"] for t in final["tests"]["emulator"]],
            [None] if manual else ["100", "50", "50"],
        )

        def file(name):
            return self.client.get("/api/" + base + "files/" + name).content

        with zipfile.ZipFile(io.BytesIO(file("course-SCORM12.zip"))) as z:
            self.assertNotIn("review.json", z.namelist())
            self.assertEqual(len(z.namelist()), 5)
        with zipfile.ZipFile(io.BytesIO(file("instructor-kit.zip"))) as z:
            self.assertIn("instructor/review.json", z.namelist())
        self.assertEqual(json.loads(file("course.json")), job["course"])

    def test_auto(self):
        self.run_flow(False)

    def test_explicit_repair(self):
        job = self.post("projects", PILOT.model_dump())
        url = "projects/" + job["id"] + "/"
        job = self.post(url + "choose", dict(index=0, **CHOICE))
        key = job["course"]["lessons"][-1]["blocks"][0]["key"]
        block = job["course"]["lessons"][-1]["blocks"][0]
        block["key"] = str(int(key) % 3 + 1)
        block["feedback"] = "Inspect the trace → Client trace"
        updated = self.post(
            url + "edit", dict(course=job["course"], revision=job["review"]["revision"])
        )
        self.assertEqual(updated["state"], "blocked")
        self.assertFalse(updated.get("repairs"))
        rev = updated["review"]["revision"]
        self.assertEqual(
            self.client.post(
                "/api/" + url + "repair", json=dict(revision="stale", confirmed=True)
            ).status_code,
            409,
        )
        fixed = self.post(url + "repair", dict(revision=rev, confirmed=True))
        self.assertEqual(fixed["state"], "review", fixed["review"]["problems"])
        self.assertEqual(fixed["repairs"][-1]["changes"][0]["after"], key)
        self.assertNotEqual(fixed["review"]["revision"], rev)
        self.assertNotIn("approved", fixed)
        self.assertEqual(
            self.client.post(
                "/api/" + url + "memory",
                json=dict(rule="Wait until release.", confirmed=True),
            ).status_code,
            409,
        )

    def test_manual(self):
        self.run_flow(True)

    def test_cloud_boundary(self):
        self.assertRaises(ValueError, identify, "gemma4:cloud", False)
        self.assertEqual(
            self.client.post(
                "/api/projects", json={**PILOT.model_dump(), "model": "gemma4:cloud"}
            ).status_code,
            400,
        )
        self.assertEqual(
            self.client.post(
                "/api/compare", json={"models": ["gemma4:cloud"]}
            ).status_code,
            400,
        )
        self.assertEqual(
            self.client.get("/", headers={"Host": "untrusted.invalid"}).status_code, 403
        )
        self.assertEqual(
            self.client.post(
                "/api/projects",
                headers={"origin": "https://untrusted.invalid"},
                json=PILOT.model_dump(),
            ).status_code,
            403,
        )
        with patch("ai_studio.pilot.request") as fetch:
            fetch.return_value = ("{}", {"seconds": 1})
            job = self.post(
                "compare",
                {"models": ["gemma4:cloud"], "cloud": True, "source": "PRIVATE"},
            )
            self.assertFalse(job["results"][0]["valid"])
            self.assertNotIn("PRIVATE", str(fetch.call_args))

    def test_recovery(self):
        store = Store(self.home)
        job = {"state": "busy", "step": "author", "action": "compose", "lessons": [1]}
        store.put(job)
        restored = Store(self.home).get(job["id"])
        self.assertEqual(restored["state"], "error")
        self.assertEqual(restored["lessons"], [1])

    def test_pilot_defects(self):
        c = {
            "lessons": [
                dict(
                    code="W4",
                    blocks=[
                        dict(
                            body="Проаналізуйте журнал message.tool_calls і tools/call. group_a: 22.5"
                        )
                    ],
                )
            ]
        }
        self.assertEqual(len(workshop_checks(c, PILOT.source)), 2)
        self.assertIn("L5.1", search(PILOT.source, "GroupComparison", 1))


class Protocol(unittest.IsolatedAsyncioTestCase):
    async def test_stdio(self):
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "ai_studio.mcp_server"],
            env={
                k: os.environ[k]
                for k in ["CHROMIUM_PATH", "PLAYWRIGHT_BROWSERS_PATH"]
                if k in os.environ
            },
        )
        async with (
            stdio_client(params) as (read, write),
            ClientSession(read, write) as client,
        ):
            await client.initialize()
            self.assertEqual(len((await client.list_tools()).tools), 5)
            result = await client.call_tool("list_formats", {})
            self.assertEqual(len(result.structuredContent["result"]), 61)
            result = await client.call_tool(
                "search_knowledge", {"source": "first\nneedle", "query": "needle"}
            )
            self.assertFalse(result.isError)
            self.assertIn("needle", str(result.structuredContent or result.content))
            skill = await client.call_tool("get_skill", {"code": "P2", "lang": "uk"})
            self.assertFalse(skill.isError, str(skill))
            unit = skill.structuredContent or json.loads(skill.content[0].text)
            self.assertEqual(unit["template"]["code"], "P2")
            validation = await client.call_tool(
                "validate_lesson", {"lesson": unit["template"]}
            )
            self.assertFalse(validation.isError)
            self.assertTrue(
                (
                    validation.structuredContent
                    or json.loads(validation.content[0].text)
                )["matches"]
            )
            lesson = unit["template"]
            course = {
                k: lesson[k] for k in ("lang", "audience", "pass", "goal", "title")
            }
            course.update(schema="cc.course/1", lessons=[lesson])
            audit = await client.call_tool("run_red_team", {"course": course})
            self.assertFalse(audit.isError)
            self.assertEqual(
                (audit.structuredContent or json.loads(audit.content[0].text))[
                    "blocks"
                ],
                [],
            )


if __name__ == "__main__":
    unittest.main()
