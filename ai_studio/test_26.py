"""Tests run on fabricated votes, isolated temporary storage and a real Chromium."""

import copy
import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from . import models
from .bridge import engine
from .numeric import checks, explanation_audit
from .reliability.check_ui import check as check_forms
from .reliability.run import load
from .review import V25, release_ok, review, revision
from .server import bundle, create_app
from .storage import Store
from .study23.blind import questions
from .study25.cases import samples as previous
from .study26.calibration import calibrate, reference
from .study26.cases import example, samples
from .study26.check_offline import check_capture
from .study26.kit import write_kit
from .study26.protocol import IDENTITIES, arbitrate, blind, repair
from .study26.report import decode, positions, replay
from .study26.run import requests
from .test_studio import HEADERS, ORIGIN, fake_identity, fake_request


class Protocol(unittest.TestCase):
    def test_new_topics_and_immutable_repairs(self):
        previous_bodies = {
            q["body"] for _, _, _, ref in previous() for q in questions(ref)
        }
        bodies = set()
        counts = Counter()
        for topic, kind, job, ref in samples():
            counts[kind] += 1
            if kind == "clean":
                bodies.update(q["body"] for q in questions(ref))
                self.assertFalse(list(checks(job)))
                self.assertTrue(all(x["complete"] for x in explanation_audit(job)))
            else:
                initial = copy.deepcopy(job)
                self.assertEqual(len(list(checks(job))), 2 if kind == "compound" else 1)
                self.assertEqual(repair(job)["course"], ref)
                self.assertEqual(job, initial)
            for assisted in (False, True):
                req = blind(job, assisted)
                self.assertEqual(req, blind(example(int(topic[1:]) - 1), assisted))
                self.assertNotIn("Feedback:", models.dump(req))
        self.assertEqual(
            counts,
            {"clean": 30, "key": 30, "conclusion": 30, "trace": 15, "compound": 15},
        )
        self.assertEqual(len(bodies), 90)
        self.assertFalse(previous_bodies & bodies)

    def test_unrecognized_explanation_has_no_full_proof_or_rewrite(self):
        job = example(0)
        q = questions(job["course"])[0]
        q["feedback"] = "Попередній приклад. " + q["feedback"]
        self.assertFalse(next(explanation_audit(job))["complete"])
        with self.assertRaises(ValueError):
            repair(job)

    def test_blind_order_and_denominators(self):
        self.assertEqual(positions("CAB", 1), ["1", "2", "3"])
        self.assertEqual(positions("XAC"), ["?", "1", "3"])
        jobs = list(requests())
        self.assertEqual(len(jobs), 390)
        self.assertEqual(len({req[:3] for req in jobs}), 390)
        self.assertEqual(sum(r[2] == "compare" for r in jobs), 60)
        self.assertNotEqual(*[x["weights"] for x in IDENTITIES])

    def test_arbiter_is_conservative(self):
        ok = [(True, "OK", True)] * 2
        dispute = [(False, "STEP", False)] * 2
        proofs = ["MATCH", "MATCH"]
        self.assertEqual(arbitrate(True, True, ok, proofs), "fix")
        self.assertEqual(arbitrate(False, False, ok, proofs), "inspect")
        self.assertEqual(arbitrate(False, True, ok[:1], proofs), "inspect")
        self.assertEqual(arbitrate(False, True, dispute, proofs), "inspect")
        change = [ok[0], dispute[0]]
        self.assertEqual(
            arbitrate(False, True, change, ["MATCH", "UNCLEAR"]), "inspect"
        )
        self.assertEqual(arbitrate(False, True, change, proofs), "review")

    def test_synthetic_calibration(self):
        rows = []
        labels = {
            "clean": "pass",
            "false_feedback": "feedback",
            "duplicate_key": "key",
            "third_key": "key",
        }
        for item in reference()["rows"]:
            topic, kind = item["topic"], item["condition"]
            vote = {"decision": labels[kind]}
            rows.append(
                {
                    "code": item["code"],
                    "topic": topic,
                    "condition": kind,
                    "title": item["title"],
                    "expected": labels[kind],
                    "a": vote,
                    "b": vote.copy(),
                }
            )
        answers = {x["topic"]: [1, 1] for x in rows}
        data = {
            "version": "paired-v25",
            "dataset": reference()["dataset"],
            "items": rows,
            "A": {"blind": answers},
            "B": {"blind": copy.deepcopy(answers)},
        }
        self.assertFalse(any(calibrate(data).values()))
        data["B"]["blind"]["H01"][0] = 3
        r = next(x for x in rows if x["condition"] == "false_feedback")
        r["a"]["decision"] = r["b"]["decision"] = "pass"
        self.assertTrue(all(calibrate(data).values()))
        with (
            tempfile.TemporaryDirectory() as home,
            TestClient(create_app(home), base_url=ORIGIN, headers=HEADERS) as client,
        ):
            url = "/api/study26/calibrate"
            self.assertTrue(
                client.post(url, json={"panel": json.dumps(data)}).json()["compatible"]
            )
            self.assertEqual(client.post(url, json={"panel": "{}"}).status_code, 400)
            self.assertEqual(
                client.post("/api/study26/replay", json={"evidence": "{}"}).status_code,
                400,
            )
            self.assertEqual(Store(home).recent(), [])
        data["items"].pop()
        with self.assertRaises(ValueError):
            calibrate(data)

    def test_offline_replay_and_request_binding(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            result = check_capture(folder)
            self.assertEqual(result["study26"]["calls"], 780)
            self.assertEqual(result["study26"]["changes"], 105)
            for model in IDENTITIES:
                effects = result["study26"]["scores"][model["model"]]["paired"]
                self.assertEqual(effects["both_pass"], 90)
                self.assertEqual(effects["new_hold"], 0)
            self.assertEqual(result["study26"]["exact_repairs"], 90)
            self.assertEqual(result["study26"]["scores"]["rules"]["false_holds"], 0)
            archive = folder / "Readers-26.zip"
            write_kit(result, archive)
            check_forms(archive)
            log = load(folder / "evidence.json")
            log["result_hash"] = "altered"
            with self.assertRaises(ValueError):
                replay(log)
            raw = log["records"]
            key = next(iter(raw))
            raw[key]["stats"]["request_hash"] = "bad"
            with self.assertRaises(ValueError):
                decode(raw)
            del raw[key]
            with self.assertRaises(ValueError):
                decode(raw)


class Editor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ctx = engine()
        cls.sdk = cls.ctx.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.ctx.__exit__(None, None, None)

    def fixture(self, dispute):
        job = example(0)
        job.update(
            identity=fake_identity(job["brief"]["model"]),
            reviewer=fake_identity(job["brief"]["reviewer"]),
            plan={"reason": "Test", "route": [l["code"] for l in job["lessons"]]},
        )
        items = questions(job["course"])[1:]
        values = [q["options"].splitlines()[int(q["key"]) - 1] for q in items]

        def reply(model, messages, schema):
            role = (
                messages[0]["content"]
                .split("You are the ")[1]
                .split(" for a practical")[0]
            )
            if role == "Virtual Student / second reading":
                prompt = messages[1]["content"].split("\nDATA\n", 1)[1]
                self.assertEqual(
                    set(json.loads(prompt)), {"question", "references", "options"}
                )
                return json.dumps({"answer": values[0], "reason": "Second"}), {
                    "model": model
                }
            if role.startswith("Virtual Student"):
                first = (
                    values[0]
                    if not dispute
                    else items[0]["options"].splitlines()[int(items[0]["key"]) % 3]
                )
                return json.dumps(
                    {"case_1": first, "case_2": values[1], "reason": "Test"}
                ), {"model": model}
            return fake_request(model, messages, schema)

        with (
            patch.object(models, "request", side_effect=reply),
            patch.object(models, "identify", side_effect=fake_identity),
        ):
            review(job, self.sdk, lambda _: None)
        return job

    def test_second_vote_preserves_dispute(self):
        job = self.fixture(True)
        report = job["review"]
        self.assertTrue(report["second_readings"][0]["matches"])
        self.assertFalse(report["student"][0]["correct"])
        self.assertEqual(report["routing"]["action"], "confirm")
        self.assertFalse(release_ok(job))

    def test_recheck_and_explanation_gate(self):
        job = self.fixture(False)
        self.assertTrue(release_ok(job))
        self.assertNotEqual(revision(job), revision(job, V25))
        job["approved"] = revision(job)
        with self.assertRaises(ValueError):
            bundle(job, self.sdk)
        job.pop("approved")
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = tmp.name
        with TestClient(create_app(home), base_url=ORIGIN, headers=HEADERS) as client:
            Store(home).put(job)
            url = f"/api/projects/{job['id']}/release"
            body = {"confirmed": True, "revision": revision(job)}
            self.assertEqual(client.post(url, json=body).status_code, 409)
            self.assertEqual(
                client.post(
                    url, json=dict(body, explanations_checked=True)
                ).status_code,
                200,
            )
        self.assertEqual(Store(home).get(job["id"])["state"], "ready")
        self.assertTrue(Store(home).file(job["id"], "course-SCORM12.zip"))
        job["review"]["explanations"] = []
        self.assertFalse(release_ok(job))
