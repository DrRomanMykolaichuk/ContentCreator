"""Release boundaries for adjudication. All model replies here are test doubles."""

import copy
import json
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from .bridge import engine
from .decisions import can_resolve
from .review import review, release_ok, revision
from .server import create_app, verified_draft
from .storage import Store
from .study22 import base
from .study23.pipeline import AUTHOR, REVIEWER, partner
from .test_studio import fake_identity, fake_request, HEADERS, ORIGIN


def fixture(studio, *, defect=False, verdict="PASS", uncertain=False):
    job = base(20)
    job.update(
        identity=fake_identity(AUTHOR),
        reviewer=fake_identity(REVIEWER),
        step="",
        action="edit",
        plan={"reason": "Test", "route": [l["code"] for l in job["lessons"]]},
    )
    if defect:
        job["course"]["lessons"][1]["blocks"][0]["key"] = "1"

    def answer(model, messages, schema):
        role = (
            messages[0]["content"].split("You are the ")[1].split(" for a practical")[0]
        )
        if role.startswith("Virtual Student"):
            result = dict(
                case_1="unclear" if uncertain else "23", case_2="16", reason="Test"
            )
        elif role == "Specialist / facts":
            result = dict(
                verdict=verdict, citation="1@L1.1", finding="Test", remedy="Check fact"
            )
        else:
            return fake_request(model, messages, schema)
        return json.dumps(result), dict(model=model)

    with (
        patch("ai_studio.models.identify", side_effect=fake_identity),
        patch("ai_studio.models.request", side_effect=answer),
    ):
        review(job, studio, lambda _: None, repair=defect)
    return job


class Adjudication(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ctx = engine()
        cls.sdk = cls.ctx.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.ctx.__exit__(None, None, None)

    def test_independent_pair(self):
        self.assertEqual(partner(AUTHOR), REVIEWER)
        self.assertEqual(partner(REVIEWER), AUTHOR)

    def test_proven_key_only(self):
        for params, route in [
            ({}, "confirm"),
            ({"uncertain": True}, "clarify"),
            ({"verdict": "UNCERTAIN"}, "clarify"),
            ({"verdict": "BLOCK"}, "inspect"),
            ({"defect": True}, "fix"),
        ]:
            with self.subTest(params=params):
                job = fixture(self.sdk, **params)
                self.assertFalse(release_ok(job))
                report = job["review"]
                self.assertEqual(report["routing"]["action"], route)
                self.assertEqual(can_resolve(job, report), route == "confirm")

    def test_cannot_restore_edited_or_non_numeric_candidate(self):
        job = fixture(self.sdk, defect=True)
        self.assertIsNotNone(verified_draft(job))
        job["repairs"][-1]["changes"][0]["after"] = "3"
        self.assertIsNone(verified_draft(job))

    def test_resolution_is_separate_from_release(self):
        with (
            tempfile.TemporaryDirectory() as home,
            TestClient(create_app(home), base_url=ORIGIN, headers=HEADERS) as client,
        ):
            j = fixture(self.sdk, defect=True)
            Store(home).put(j)
            path = "/api/projects/" + j["id"]
            draft = client.get(path).json()
            req = dict(
                confirmed=True, revision=revision(j), review_hash=draft["draft_hash"]
            )
            self.assertEqual(client.post(path + "/draft", json=req).status_code, 200)
            self.assertEqual(client.post(path + "/draft", json=req).status_code, 409)
            job = client.get(path).json()
            self.assertEqual(job["state"], "blocked")
            self.assertEqual(job["history"][-1]["course"], j["course"])
            self.assertFalse(release_ok(job))
            self.assertEqual(job["course"], base(20)["course"])
            note = dict(
                revision=revision(job),
                review_hash=job["review_hash"],
                confirmed=True,
                reason="20 plus 4 equals 24. The second option is correct.",
            )
            for override, expected in [
                (dict(confirmed=False), 409),
                (dict(review_hash="old"), 409),
                (dict(revision=req["revision"]), 409),
                (dict(reason="   "), 422),
            ]:
                r = client.post(path + "/resolve", json={**note, **override})
                self.assertEqual(r.status_code, expected)
            self.assertEqual(client.post(path + "/resolve", json=note).status_code, 200)
            done = client.get(path).json()
            self.assertEqual(done["state"], "review")
            self.assertNotIn("approved", done)
            self.assertTrue(release_ok(done))
            self.assertEqual(done["review"]["problems"], job["review"]["problems"])
            self.assertEqual(client.post(path + "/resolve", json=note).status_code, 409)
            for key in ["critic", "routing", "resolution", "specialists"]:
                invalid = copy.deepcopy(done)
                invalid["review"].pop(key)
                self.assertFalse(release_ok(invalid))
            done["course"]["lessons"][1]["blocks"][0]["key"] = "1"
            self.assertFalse(release_ok(done))


class Paired(unittest.TestCase):
    def test_same_reviewer_or_unmatched_config_is_rejected(self):
        from .study24.compare import compare

        a = dict(
            config=dict(
                reviewer=fake_identity(AUTHOR), inputs="A", protocol="p", sampling={}
            )
        )
        with self.assertRaises(ValueError):
            compare(a, a)
        b = copy.deepcopy(a)
        b["config"].update(reviewer=fake_identity(REVIEWER), inputs="B")
        with self.assertRaisesRegex(ValueError, "inputs"):
            compare(a, b)
        b["config"].update(inputs="A", sampling={"temperature": 1})
        with self.assertRaisesRegex(ValueError, "sampling"):
            compare(a, b)
        b["config"].update(sampling={}, protocol="p2")
        with self.assertRaisesRegex(ValueError, "protocol"):
            compare(a, b)

    def test_topic_pairs_and_opposite_transitions(self):
        from .study22 import samples
        from .study24.compare import contrast

        a = {(t, v): {"eligible": False} for t, v, _, _ in samples()}
        b = copy.deepcopy(a)
        a["T01", "clean"]["eligible"] = True
        b["T02", "clean"]["eligible"] = True
        matched = contrast(a, b, rechecks=False)
        self.assertEqual((matched["gained"], matched["lost"]), (1, 1))
        self.assertEqual(matched["interval"][0], 0)
        for key in b:
            if key[1] != "clean":
                b[key]["eligible"] = True
        second = contrast(a, b, rechecks=True)
        self.assertEqual(second["gained"], 90)
        self.assertEqual(second["interval"], [1, 1, 1])
