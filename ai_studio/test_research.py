"""The six-stage research route, controlled authoring and real SCORM player."""

import io
import json
import tempfile
import time
import unittest
import zipfile
from copy import deepcopy
from unittest.mock import patch

from fastapi.testclient import TestClient

from . import research
from .models import Brief, fingerprint
from .review import release_ok
from .server import create_app
from .test_studio import HEADERS, ORIGIN, fake_identity, fake_request


def responses(model, messages, schema):
    fields = schema["properties"]
    if all("enum" in spec for spec in fields.values()):
        return json.dumps({k: spec["enum"][-1] for k, spec in fields.items()}), dict(
            model=model, seconds=0, request_hash=fingerprint(messages)
        )
    if "approach" in fields:
        context = json.loads(messages[1]["content"].split("\nDATA\n", 1)[1])
        assert len(set(context["tasks"]["stages"])) == 6
        assert len(context["tasks"]["claims"]) == 3
        assert all(
            x not in str(context) for x in [" | YES", " | NO", "return abs", "feedback"]
        )
    return fake_request(model, messages, schema)


class Research(unittest.TestCase):
    def test_schedule_and_scope(self):
        self.assertEqual(research.schedule(45), [6, 7, 8, 10, 7, 7])
        for t in range(10, 91):
            minutes = research.schedule(t)
            self.assertEqual(sum(minutes), t)
            self.assertGreater(min(minutes), 0)
        for lang in ["uk", "en"]:
            b = Brief(**research.example(lang)).model_dump()
            self.assertTrue(research.enabled(b))
            b["track"] = "auto"
            self.assertTrue(research.enabled(b))
            self.assertFalse(research.enabled({**b, "focus": "T6"}))
            self.assertFalse(research.enabled({**b, "track": "standard"}))
            self.assertFalse(
                research.enabled({**b, "idea": "Build an ordinary course."})
            )
            self.assertFalse(research.enabled({**b, "source": "No structured inputs."}))

    def test_trial_contract(self):
        b = research.example("uk")
        for bad in ("-1", "8.5", "8 | 9", "01234", "100001", "5", "6", "8e9", ""):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                research.inputs(
                    {**b, "source": b["source"].replace("| 8 |", f"| {bad} |")}
                )
        with self.assertRaises(ValueError):
            research.inputs({**b, "focus": "E5"})
        changed = b["source"].replace("120", "90").replace("20", "14")
        data = research.data_rows({**b, "source": changed})
        self.assertIn("S=90, r=8, t=14 | 0 | -22 | 22 | 0", data["T7"])
        self.assertIn("22 — дефіцит", data["W5"])
        self.assertIn("90 | 5 | 14", data["E5"])
        self.assertNotIn("120", str(data))

    def test_blind_view_separates_claims_and_patch_outputs(self):
        for lang in ("uk", "en"):
            rows = research.data_rows(research.example(lang))
            claims = dict(type="verifyAI", rows=rows["W5"])
            debug = dict(type="debugLab", rows=rows["T7"])
            key = research.reviewer_view(claims)["simulated_claims"]
            self.assertEqual(
                [v["expected_verdict"] for v in key], ["YES", "NO", "UNKNOWN"]
            )
            blind = research.reviewer_view(claims, hide_answers=True)
            self.assertEqual(
                blind["simulated_claims"], [{"claim": c["claim"]} for c in key]
            )
            self.assertNotIn("rows", blind)
            self.assertEqual(
                research.reviewer_view(debug)["comparisons"][0][1:],
                ["0", "-40", "40", "0"],
            )
            self.assertEqual(
                set(research.reviewer_view(debug, hide_answers=True)),
                {"type", "intentionally_faulty", "candidates"},
            )
            self.assertEqual(claims["rows"], rows["W5"])

    def test_review_context_independent_reference(self):
        brief = research.example("uk")
        common, _ = research.inputs(brief)
        blocks = [{"body": common + "\nTask"}, {"body": "Edited\nTask"}]
        data = {"lessons": [{"blocks": blocks}]}
        blind = deepcopy(data)
        research.review_context(blind, brief, blind=True)
        self.assertNotIn("reference_trials", blind)
        research.review_context(data, brief)
        self.assertEqual(
            blocks, [{"body": "Task", "shared_premise": True}, {"body": "Edited\nTask"}]
        )
        self.assertEqual(
            [
                (row["used"], row["remaining"], row["shortfall"])
                for row in data["reference_trials"]
            ],
            [(120, 0, 40), (100, 20, 0), (0, 120, 0)],
        )

    def test_api_to_package(self):
        with tempfile.TemporaryDirectory() as tmp, patch(
            "ai_studio.models.identify", side_effect=fake_identity
        ), patch(
            "ai_studio.models.request", side_effect=responses
        ) as model, TestClient(
            create_app(tmp), base_url=ORIGIN, headers=HEADERS
        ) as client:

            def submit(path, payload):
                res = client.post(path, json=payload)
                self.assertEqual(res.status_code, 200, res.text)
                url = "/api/projects/" + res.json()["id"]
                for _ in range(500):
                    state = client.get(url).json()
                    if state["state"] != "busy":
                        self.assertNotEqual(state["state"], "error", state.get("error"))
                        return state
                    time.sleep(0.1)
                self.fail("Project did not settle")

            example = client.get("/api/research-example/uk").json()
            self.assertEqual(
                client.post(
                    "/api/projects", json={**example, "focus": "T8"}
                ).status_code,
                400,
            )
            self.assertEqual(
                client.post(
                    "/api/projects",
                    json={
                        **example,
                        "source": example["source"].replace("| 8 |", "| 6 |"),
                    },
                ).status_code,
                400,
            )
            model.assert_not_called()
            for lang in ("uk", "en"):
                payload = client.get("/api/research-example/" + lang).json()
                payload.update(minutes=49, manual=False)
                if lang == "en":
                    payload.update(
                        track="auto", source=payload["source"].replace("120", "100")
                    )
                job = submit("/api/projects", payload)
                self.assertEqual(len(set(c["outcome"] for c in job["concepts"])), 3)
                url = "/api/projects/" + job["id"] + "/"
                job = submit(url + "choose", dict(index=0, **job["concepts"][0]))
                self.assertEqual(job["state"], "review", job["review"].get("problems"))
                self.assertEqual(job["plan"]["route"], list(research.ROUTE))
                self.assertEqual(job["course"]["assessment"], "external")
                self.assertEqual(
                    sum(u["minutes"] for u in job["course"]["lessons"]), 49
                )
                self.assertEqual(len(job["review"]["profiles"]), 6)
                self.assertEqual(len(job["review"]["specialists"]), 3)
                self.assertEqual(job["refs"], [["L1.1", "L2.1", "L3.1", "L4.1"]] * 6)
                version = job["review"]["revision"]
                self.assertTrue(release_ok(job))
                changed = deepcopy(job)
                changed["plan"]["reason"] += " *"
                self.assertFalse(release_ok(changed))
                changed = deepcopy(job)
                changed["brief"]["track"] = "standard"
                self.assertFalse(release_ok(changed))
                altered_refs = deepcopy(job["refs"])
                altered_refs[3].pop()
                self.assertEqual(
                    client.post(
                        url + "edit",
                        json=dict(
                            revision=version, course=job["course"], refs=altered_refs
                        ),
                    ).status_code,
                    400,
                )
                self.assertEqual(
                    client.post(
                        url + "release", json=dict(revision=version, confirmed=False)
                    ).status_code,
                    409,
                )
                for i in (1, 2, 3):
                    altered = deepcopy(job["course"])
                    block = altered["lessons"][i]["blocks"][0]
                    block["rows"] = block["rows"].replace(
                        "120" if lang == "uk" else "100", "105"
                    )
                    self.assertEqual(
                        client.post(
                            url + "edit", json=dict(revision=version, course=altered)
                        ).status_code,
                        400,
                    )
                altered = deepcopy(job["course"])
                altered["lessons"][2]["blocks"][0]["title"] = altered["lessons"][0][
                    "blocks"
                ][0]["title"]
                self.assertEqual(
                    client.post(
                        url + "edit", json=dict(revision=version, course=altered)
                    ).status_code,
                    400,
                )
                altered = deepcopy(job["course"])
                altered["lessons"][0]["blocks"][0]["title"] += " *"
                edited = submit(
                    url + "edit",
                    dict(revision=version, course=altered, refs=job["refs"]),
                )
                self.assertNotEqual(edited["review"]["revision"], version)
                self.assertEqual(
                    client.post(
                        url + "release", json=dict(revision=version, confirmed=True)
                    ).status_code,
                    409,
                )
                final = submit(
                    url + "release",
                    dict(revision=edited["review"]["revision"], confirmed=True),
                )
                self.assertEqual(final["state"], "ready")
                self.assertEqual(
                    final["tests"]["emulator"],
                    [dict(wrong_case=0, status="completed", score=None, resumed=True)],
                )
                with zipfile.ZipFile(
                    io.BytesIO(client.get(url + "files/instructor-kit.zip").content)
                ) as z:
                    self.assertTrue(
                        z.read("instructor/instructor-guide.pdf").startswith(b"%PDF")
                    )
                    self.assertEqual(json.loads(z.read("course.json")), altered)
                    self.assertIn(b"MyResearchLab.md", z.read("course.html"))
                    self.assertEqual(
                        json.loads(z.read("instructor/course-plan.json"))["track"],
                        "research",
                    )
