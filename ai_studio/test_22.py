"""Synthetic regressions for AI Studio 2.2. No external models or real ratings."""

import copy
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from .bridge import engine
from .models import fingerprint
from .reliability.cases import benchmark
from .reliability.kit import materials
from .review import (
    LEGACY,
    RUBRIC,
    NeedsInstructor,
    changes,
    proven_key,
    release_ok,
    review,
    revision,
    patch as propose,
)
from .specialists import ROLES, budget_key, contradictions, explicit_answer
from .study22 import audit, base, reword, samples
from .test_21 import sample
from .test_studio import fake_identity


class Evidence(unittest.TestCase):
    def test_budget(self):
        goal = "Обрати дію з найбільшим Q за обмеженого бюджету."
        b = dict(
            type="single",
            body="Бюджет 3. Дії A (3, Q=4), B (5, Q=8), C (1, Q=2). Що вибрати?",
            options="Дія C\nДія A\nДія B",
        )
        self.assertEqual(budget_key(b, goal), "2")
        for other in ["Мінімізувати вартість", "Вибрати дію без обмежень"]:
            self.assertIsNone(budget_key(b, other))
        for variant in [
            b["body"].replace("Q=4", "Q=2"),
            b["body"].replace("3.", "0."),
            "Не вибирайте A. " + b["body"],
        ]:
            self.assertIsNone(budget_key(dict(b, body=variant), goal))
        self.assertIsNone(budget_key(dict(b, options="A\nA\nB"), goal))

    def test_mixed_feedback(self):
        opts = ["Reduce", "Keep", "Increase"]
        self.assertIsNone(explicit_answer("Do not Increase.", opts))
        self.assertIsNone(explicit_answer("Incorrect answer: Keep", opts))
        self.assertEqual(explicit_answer("Correct answer: Keep.", opts), "2")
        self.assertIsNone(explicit_answer("Correct answer: Keep or Reduce.", opts))

    def test_alternative_cues(self):
        for sentence in [
            "You should not select 'Keep'.",
            "Не слід обрати варіант «Keep».",
            "It is incorrect that you should choose Keep.",
            "Do not choose Keep.",
        ]:
            self.assertIsNone(explicit_answer(sentence, ["Keep", "Reduce"]))
        self.assertEqual(
            explicit_answer("You should pick “Reduce”.", ["Keep", "Reduce"]), "2"
        )

    def test_no_feedback_rewrite_without_evidence(self):
        job = base(1)
        reword(job["course"])
        checks = list(contradictions(job["course"], proven_key))
        report = dict(rubric=RUBRIC, targets=[0], checks=checks)
        with patch("ai_studio.review.ask") as ask:
            with self.assertRaises(NeedsInstructor):
                propose(job, report, lambda _: None, [])
            ask.assert_not_called()

    def test_repair_restricted_to_conflicting_field(self):
        job = base(11)
        reword(job["course"])
        checks = list(contradictions(job["course"], proven_key))
        report = dict(
            rubric=RUBRIC, targets=[0], checks=checks, problems=["wrong feedback"]
        )
        target = base(11)["course"]["lessons"][0]["blocks"][1]["feedback"]
        with patch(
            "ai_studio.review.ask", return_value=dict(field="2.feedback", value=target)
        ) as ask:
            result = propose(job, report, lambda _: None, [])
            self.assertEqual(
                ask.call_args.args[4]["properties"]["field"]["enum"], ["2.feedback"]
            )
        self.assertEqual(changes(job["course"], result)[0]["field"], "feedback")
        self.assertEqual(result, base(11)["course"])

    def test_old_controls(self):
        rows = [
            (v, list(contradictions(j["course"], proven_key)))
            for _, v, j, _ in benchmark()
        ]
        self.assertTrue(all(not hits for v, hits in rows if v == "clean"))
        self.assertEqual(
            sum(
                any(h["block"] == 2 and h["field"] == "feedback" for h in hits)
                for v, hits in rows
                if v == "false_feedback"
            ),
            4,
        )

    def test_generated_goal(self):
        folder = Path(__file__).parent / "examples" / "alignment"
        args = json.loads((folder / "settings.json").read_text(encoding="utf8"))
        with engine() as sdk:
            for name in ["A", "B"]:
                raw = (folder / (name + "-source.txt")).read_text(encoding="utf8")
                c = sdk.page.evaluate("a=>sourceCourse(a).course", dict(args, raw=raw))
                r = sdk.audit(c)
                self.assertEqual(r["count"], 2)
                if name == "A":
                    self.assertIn("alignment", [v["rule"] for v in r["blocks"]])
                    self.assertTrue(
                        sdk.page.evaluate(
                            """c=>{
                        try { courseOutput(c,'scorm');return false }catch{return true}
                    }""",
                            c,
                        )
                    )
                else:
                    self.assertFalse(r["blocks"])
                    self.assertEqual(
                        [x["key"] for x in r["keysForReview"]], ["Дія C", "Дія A"]
                    )
                    self.assertEqual(list(contradictions(c, proven_key)), [])
                    for l in c["lessons"][-2:]:
                        b = l["blocks"][0]
                        self.assertEqual(budget_key(b, c["goal"]), b["key"])

    def test_matrix(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            result = audit(folder)
            self.assertEqual(
                result["scores"]["combined"], dict(TP=90, FP=0, TN=30, FN=0)
            )
            self.assertEqual(result["robustness"]["blocked"], 30)
            self.assertEqual(result["robustness"]["false_alarms"], 0)
            with zipfile.ZipFile(folder / "Readers-22.zip") as z:
                self.assertEqual(len(z.namelist()), 4)
                self.assertIsNone(z.testzip())
            jobs = list(samples())
            self.assertEqual(len(jobs), 120)
            for _, v, j, c in jobs:
                self.assertEqual(len(changes(c, j["course"])), int(v != "clean"))
            (a, b), key = materials(result, jobs)
            self.assertEqual(len(set(a["order"])), 120)
            self.assertEqual(len(a["tasks"]), 30)
            self.assertEqual(a["order"], b["order"][::-1])
            self.assertNotIn('"condition"', json.dumps(a))
            self.assertEqual(len(key["answers"]), 30)
            self.assertEqual(result["config"]["inputs"], fingerprint(jobs))

    def run_case(self, *, defect=None, incomplete=False):
        job = sample()
        calls = []

        def response(name, messages, schema):
            role = (
                messages[0]["content"]
                .split(" for a practical")[0]
                .split("You are the ")[1]
            )
            ctx = json.loads(messages[1]["content"].split("\nDATA\n")[1])
            if role.startswith("Specialist / "):
                lane = role.split(" / ")[1]
                self.assertEqual(name, job["reviewer"]["model"])
                self.assertNotIn("critic", ctx)
                self.assertNotIn("profiles", ctx)
                if lane == "alignment":
                    self.assertTrue(
                        all(
                            "key" not in b and "feedback" not in b
                            for l in ctx["lessons"]
                            for b in l["blocks"]
                        )
                    )
                calls.append(lane)
                self.assertNotIn("1@L2.1", schema["properties"]["citation"]["enum"])
                out = dict(
                    verdict="BLOCK" if defect == lane else "PASS",
                    citation="1@L1.1",
                    finding=" " if incomplete else "Test observation",
                    remedy="Review source",
                )
            elif role.startswith("Virtual"):
                out = dict(
                    case_1="Choose one session.",
                    case_2="Choose two sessions.",
                    reason="Rule",
                )
            else:
                self.assertEqual(role, "Independent reviewer")
                out = dict(
                    accuracy="PASS",
                    assessment="PASS",
                    design="PASS",
                    lesson="all",
                    advice="Test",
                )
            return json.dumps(out), dict(model=name)

        with (
            engine() as sdk,
            patch("ai_studio.models.identify", side_effect=fake_identity),
            patch("ai_studio.models.request", side_effect=response),
        ):
            review(job, sdk, lambda _: None)
        self.assertEqual(calls, list(ROLES))
        return job

    def test_blocks_each_specialist(self):
        for role in ROLES:
            self.assertFalse(release_ok(self.run_case(defect=role)))
        bad = self.run_case(incomplete=True)
        self.assertFalse(release_ok(bad))
        self.assertEqual(
            bad["review"]["specialists"]["feedback"]["verdict"], "UNCERTAIN"
        )

    def test_recorded_blind_answers(self):
        data = json.loads(
            (Path(__file__).parent / "examples" / "live-22.json").read_text(
                encoding="utf8"
            )
        )
        jobs = list(samples())
        self.assertEqual(fingerprint(jobs), data["dataset"])
        self.assertEqual(len(data["blind"]), 2)
        for name, result in data["blind"].items():
            self.assertEqual(data["models"][name]["provider"], "ollama-local")
            self.assertEqual(len(result["answers"]), 30)
            counts = [0, 0, 0]
            pairs = 0
            for t, variant, _, course in jobs:
                if variant != "clean":
                    continue
                n = 0
                for answer, lesson in zip(
                    result["answers"][t], course["lessons"][1:], strict=True
                ):
                    q = lesson["blocks"][0]
                    opts = q["options"].splitlines()
                    self.assertIn(answer, [*opts, "unclear"])
                    n += answer == opts[int(q["key"]) - 1]
                pairs += n == 2
                counts[(int(t[1:]) - 1) // 10] += n
            self.assertEqual(result["family_hits"], counts)
            self.assertEqual(result["hits"], sum(counts))
            self.assertEqual(result["both_correct"], pairs)

    def test_shared_blind_mistake_cannot_replace_proven_key(self):
        # T13: both observed models preferred C. Under budget 7, A dominates C.
        job = base(12)
        b = job["course"]["lessons"][1]["blocks"][0]
        opts = b["options"].splitlines()
        self.assertEqual(opts[int(budget_key(b, job["course"]["goal"])) - 1], "Дія A")
        report = dict(
            rubric=RUBRIC,
            targets=[1],
            checks=[],
            student=[dict(option=str(opts.index("Дія C") + 1), correct=False)],
        )
        with patch("ai_studio.review.ask") as ask:
            with self.assertRaises(NeedsInstructor):
                propose(job, report, lambda _: None, [])
            ask.assert_not_called()
        self.assertEqual(job["course"], base(12)["course"])

    def test_stale_release(self):
        j = self.run_case()
        self.assertTrue(release_ok(j))
        invalid = copy.deepcopy(j)
        invalid["review"]["specialists"]["facts"]["excerpt"] = "Unrelated text"
        self.assertFalse(release_ok(invalid))
        for role in ROLES:
            x = copy.deepcopy(j)
            del x["review"]["specialists"][role]
            self.assertFalse(release_ok(x))
        j["review"].update(rubric=LEGACY, revision=revision(j, LEGACY))
        self.assertFalse(release_ok(j))
