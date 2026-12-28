"""2.1 fault injection and provenance checks. Never need a live model or network."""

import copy
import io
import json
import tempfile
import unittest
import zipfile
from unittest.mock import patch

from .bridge import engine
from .formats import compatible, lab
from .knowledge import extract, project_search, provenance
from .live_21 import EXAMPLES, imports
from .models import TemporaryModelError, ask, assert_pair, obj, string
from .pilot import PILOT
from .review import proven_key, release_ok, review, revision
from .storage import Store
from .test_studio import fake_identity
from .workflow import preferences


def sample():
    job = json.loads((EXAMPLES / "registration-21.json").read_text(encoding="utf8"))
    job.update(
        identity=fake_identity(job["brief"]["model"]),
        reviewer=fake_identity(job["brief"]["reviewer"]),
        calls=[],
        approved="invalid",
    )
    job["lessons"] = job["course"]["lessons"]
    return job


class Controls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ctx = engine()
        cls.sdk = cls.ctx.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.ctx.__exit__(None, None, None)

    def test_sources(self):
        text = imports(self.sdk)
        with tempfile.TemporaryDirectory() as d:
            store = Store(d)
            j = dict(brief=dict(source=text), state="test")
            store.put(j)
            key = next(iter(project_search(j, store, ["enrollment deadline"])[0]))
            self.assertIn("agenda.docx", provenance(text)[key])
            j["brief"]["source"] = "Different text"
            with self.assertRaises(ValueError):
                project_search(j, store, ["enrollment"])

    def test_repository(self):
        def repo(name):
            data = io.BytesIO()
            with zipfile.ZipFile(data, "w") as z:
                z.writestr(name, "Synthetic lesson")
                z.writestr("app/config.py", 'API_KEY = "private"')
                z.writestr("app/.git/example.md", "hidden")
                z.writestr("assets/x.png", b"abc")
            return extract("project.zip", data.getvalue())

        result = repo("src/main.py")
        self.assertEqual(result["skipped"], 3)
        self.assertNotIn("private", result["text"])
        with self.assertRaises(ValueError):
            repo("../src/main.py")
        with self.assertRaises(ValueError):
            extract("source.md", b" ")

    def test_media(self):
        allowed = compatible(PILOT.model_dump())
        self.assertEqual(len(allowed), 61)
        self.assertTrue({"T6", "T7", "T8", "E5", "W5", "K5"} <= allowed)
        self.assertEqual(lab(PILOT.source)["L5.1"]["rows"], "A | 22.5\nB | 8.3")
        self.assertNotIn("T5", compatible(dict(source="sample")))
        with self.assertRaises(ValueError):
            compatible(dict(source="ok", asset="data:text/html;base64,QQ=="))

    def test_pair(self):
        a, b = fake_identity("a"), fake_identity("b")
        assert_pair(a, b)
        for impostor in [
            a,
            dict(b, weights=None),
            dict(b, digest=a["digest"]),
            dict(b, weights=a["weights"]),
            dict(b, provider="ollama-cloud"),
        ]:
            with self.assertRaises(ValueError):
                assert_pair(a, impostor)

    def test_memory(self):
        with tempfile.TemporaryDirectory() as d:
            s = Store(d)
            job = dict(id="origin", brief=dict(lang="uk"))
            key = s.remember(job, "D1", "New boundary case.")
            self.assertFalse(s.memories("en"))
            memory = Store(d).memories("uk")
            self.assertEqual(
                preferences(dict(memory=memory), "D1"), ["New boundary case."]
            )
            self.assertFalse(preferences(dict(memory=memory), "B3"))
            self.assertTrue(s.forget(key))
            self.assertFalse(s.memories())

    def test_local_retry_is_bounded(self):
        job = sample()
        with (
            patch(
                "ai_studio.models.request",
                side_effect=[TemporaryModelError("HTTP 500"), ('{"x":"valid"}', {})],
            ) as call,
            patch("ai_studio.models.time.sleep"),
        ):
            result = ask(
                job,
                "tester",
                "check",
                {},
                obj(x=string()),
                lambda s: None,
                reviewer=True,
            )
            self.assertEqual(result["x"], "valid")
            self.assertEqual(call.call_args_list[0], call.call_args_list[1])
            self.assertEqual([x["valid"] for x in job["calls"]], [False, True])
        with (
            patch(
                "ai_studio.models.request", side_effect=TemporaryModelError("HTTP 500")
            ) as call,
            patch("ai_studio.models.time.sleep"),
        ):
            with self.assertRaises(TemporaryModelError):
                ask(job, "tester", "check", {}, obj(x=string()), lambda s: None)
            self.assertEqual(call.call_count, 2)

    def test_lab_values_and_queue_math(self):
        from .formats import anchor_lab, materialize

        block = dict(
            body="Як зміниться знак?",
            rows="A | 22.5\nB | 8.3",
            tool="compare_groups",
            unit="points",
        )
        anchor_lab(block, "uk")
        self.assertIn("compare_groups(B, A)", block["body"])
        self.assertIn("-14.2", block["feedback"])
        self.assertIn("+14.2", block["feedback"])
        with self.assertRaises(ValueError):
            anchor_lab(dict(block, body="GroupA, GroupB?"), "uk")
        template = self.sdk.skill("E3", "en")["template"]
        data = {
            str(i + 1) + "_" + b["type"]: {
                k: v for k, v in b.items() if k not in ("type", "feedback")
            }
            for i, b in enumerate(template["blocks"])
        }
        data["1_queue"].update(initial="4", incoming="7", limit="12")
        output = materialize(template, data)
        self.assertIn("4 → 0 → 0", output["blocks"][1]["feedback"])

    def test_arithmetic(self):
        b = dict(type="single", body="2 + 3?", options="5\n6\n7")
        self.assertEqual(proven_key(b), "1")
        self.assertIsNone(proven_key(dict(b, body="What is the opposite of 2 + 3?")))
        self.assertIsNone(proven_key(dict(b, options="5\n6\n5")))

    def simulate(self, outcome="correct", limit=2):
        job = sample()
        original = copy.deepcopy(job["course"])
        job["brief"]["repairs"] = limit
        if outcome != "false-consensus":
            job["lessons"][2]["blocks"][0]["key"] = "1"
        claim = (
            "Cancel all sessions."
            if outcome == "false-consensus"
            else "Choose one session."
        )
        before = copy.deepcopy(job["course"])
        reviews = 0

        def request(model, messages, schema):
            nonlocal reviews
            role = (
                messages[0]["content"]
                .split(" for a practical")[0]
                .split("You are the ")[1]
            )
            ctx = json.loads(messages[1]["content"].split("\nDATA\n")[1])
            if role.startswith("Virtual"):
                self.assertEqual(model, job["reviewer"]["model"])
                for q in ctx["tasks"].values():
                    self.assertEqual(set(q), {"question", "options"})
                result = dict(
                    case_1=claim,
                    case_2="Choose two sessions.",
                    reason="Boundary",
                )
            elif role == "Blind recomputation":
                self.assertEqual(model, job["identity"]["model"])
                self.assertEqual(set(ctx), {"question", "evidence", "options"})
                result = dict(
                    answer="Choose two sessions." if outcome == "disagree" else claim,
                    reason="Rule",
                )
            elif role.startswith("Specialist / "):
                assert "profiles" not in ctx and "critic" not in ctx
                result = dict(
                    verdict="PASS",
                    citation="1@" + ctx["lessons"][0]["refs"][0],
                    finding="Source agrees.",
                    remedy="-",
                )
            else:
                self.assertEqual(role, "Independent reviewer")
                self.assertEqual(model, job["reviewer"]["model"])
                self.assertNotIn("profiles", ctx)
                reviews += 1
                if reviews > 1 and outcome == "crash":
                    raise RuntimeError("offline")
                fail = reviews > 1 and outcome == "worse"
                result = dict(
                    accuracy="BLOCK" if fail else "PASS",
                    assessment="PASS",
                    design="PASS",
                    lesson="3",
                    advice="A conflict" if fail else "Check transfer",
                )
            return json.dumps(result), dict(model=model)

        with (
            patch("ai_studio.models.identify", side_effect=fake_identity),
            patch("ai_studio.models.request", side_effect=request),
        ):
            if outcome == "crash":
                with self.assertRaises(RuntimeError):
                    review(job, self.sdk, lambda r: None, True)
            else:
                review(job, self.sdk, lambda r: None, True)
        self.assertNotIn("approved", job)
        if outcome == "correct" and limit:
            self.assertEqual(reviews, 2)
            self.assertEqual(job["course"], original)
            self.assertEqual(job["state"], "review")
            self.assertEqual(len(job["repairs"][0]["changes"]), 1)
            self.assertTrue(job["repairs"][0]["accepted"])
            self.assertEqual(len(job["review"]["profiles"]), 6)
            self.assertTrue(release_ok(job))
        else:
            self.assertFalse(release_ok(job))
            self.assertEqual(job["course"], before)
            self.assertLessEqual(len(job.get("repairs", [])), limit)
        return job

    def test_repair(self):
        job = self.simulate()
        for where in ["profiles", "source", "expert", "verdict", "reviewer"]:
            edited = copy.deepcopy(job)
            if where == "profiles":
                edited["review"]["profiles"].pop("novice")
            if where == "source":
                edited["brief"]["source"] += "!"
            if where == "expert":
                edited["review"]["profiles"]["expert"]["answers"][0]["option"] = "1"
            if where == "verdict":
                edited["review"]["critic"]["accuracy"] = "BLOCK"
            if where == "reviewer":
                edited["reviewer"]["weights"] = "changed"
            self.assertFalse(release_ok(edited))
        self.assertEqual(job["review"]["revision"], revision(job))

    def test_disagreement(self):
        self.simulate("disagree")

    def test_consensus_alone_cannot_change_key(self):
        job = self.simulate("false-consensus")
        self.assertFalse(job["review"]["studio"]["blocks"])
        self.assertIn("Дві моделі", job["repairs"][0]["rejected"][0])
        self.assertEqual(len(job["repairs"]), 1)

    def test_rollback(self):
        self.simulate("worse")

    def test_interruption(self):
        self.simulate("crash")

    def test_optout(self):
        self.simulate(limit=0)
