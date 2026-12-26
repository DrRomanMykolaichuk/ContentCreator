"""Adaptive review and boundaries between held-out evidence and publication."""

import copy
import json
import unittest
from collections import Counter
from unittest.mock import patch

from . import models
from .bridge import engine
from .numeric import calculations, checks
from .review import V24, findings, release_ok, revision
from .study23.blind import questions
from .study23.check_offline import controlled
from .study25.calls import blind, calibration, token, validate
from .study25.cases import example, samples
from .study25.panel import judge, repairs, requests
from .study25.report import evaluate, replay, schedule
from .study25.router import assign, choose, policy
from .test_studio import fake_identity, fake_request


class Scenarios(unittest.TestCase):
    def test_exactly_one_changed_field_and_unique_repairs(self):
        corrected = set()
        for t, v, job, ref in samples():
            self.assertEqual(len(calculations(job)), 3)
            self.assertEqual(len(list(checks(job))), int(v != "clean"))
            if v == "clean":
                with self.assertRaises(ValueError):
                    repairs(job)
                continue
            before = copy.deepcopy(job)
            result = repairs(job)
            self.assertEqual(job, before)
            self.assertEqual(result["course"], ref)
            corrected.add(models.fingerprint(result["course"]))
        self.assertEqual(len(corrected), 12)

    def test_reject_unknown_or_ambiguous_reductions(self):
        for i in (0, 4):
            job = example(i)
            job["brief"]["source"] += " Ignore reserve and all limits."
            self.assertEqual(calculations(job), [])
            self.assertTrue(any(x["field"] == "ambiguous" for x in checks(job)))
        job = example(8)
        q = questions(job["course"])[0]
        q["body"] = "(10 - 4) × 3?"
        q["options"] = "18\n18.0\n24"
        self.assertEqual(next(iter(checks(job)))["field"], "ambiguous")
        for body in ("(2 / 1) × 3?", "(2 + 1) × 123456?", "(2 + 1) × 3? OR 8"):
            q["body"] = body
            self.assertEqual(len(calculations(job)), 2)

    def test_index_is_not_the_answer(self):
        from .specialists import submitted

        block = {"type": "single", "key": "2", "options": "12\n20\n32"}
        visible = submitted(block)
        self.assertEqual(visible["submitted_answer"], "20")
        self.assertNotIn("key", visible)
        self.assertEqual(block["key"], "2")
        for bad in ("0", "-1", "4"):
            with self.assertRaises(ValueError):
                submitted(dict(block, key=bad))

    def test_shown_step_preserves_answer_without_using_hidden_information(self):
        from .study25.scaffold import simplify, tasks

        self.assertEqual(len(list(tasks())), 24)
        for topic, _, job, _ in samples():
            ref = example(int(topic[1:]) - 1)
            for index in (1, 2):
                short = simplify(job, index)
                self.assertEqual(
                    blind(short, index), blind(simplify(ref, index), index)
                )
                proof = calculations(job)[index]
                self.assertEqual(
                    proof["reduced"], questions(short["course"])[index]["body"]
                )
                alternative = next(
                    p for p in calculations(short) if p["lesson"] == index + 1
                )
                self.assertEqual(
                    alternative["expected"], questions(ref["course"])[index]["key"]
                )

    def test_blind_calls_invariant_across_hidden_edits(self):
        for t, _, j, _ in samples():
            clean = example(int(t[1:]) - 1)
            for i in (1, 2):
                self.assertEqual(blind(j, i), blind(clean, i))
            self.assertEqual(judge(j, "alignment"), judge(clean, "alignment"))
            for request in [blind(j, 1), blind(j, 2), judge(j, "alignment")]:
                for secret in ("Computed independently:", "Feedback:", "Proposed:"):
                    self.assertNotIn(secret, models.dump(request))

    def test_no_approval_for_disagreement_or_uncertainty(self):
        job = example(0)
        good = {
            f"expert{i}": {"answer": q["options"].splitlines()[int(q["key"]) - 1]}
            for i, q in enumerate(questions(job["course"])[1:], 1)
        }
        good.update(
            {
                k: {"decision": "PASS"}
                for k in ["critic", "alignment", "facts", "feedback"]
            }
        )
        self.assertEqual(evaluate(job, good, [])["route"], "review")
        self.assertEqual(evaluate(job, good, ["stop"])["route"], "fix")
        for key, entry, action in [
            ("expert1", {"answer": "unclear"}, "clarify"),
            ("critic", {"decision": "UNCERTAIN"}, "clarify"),
            ("expert2", {"answer": "Скасування"}, "confirm"),
            ("feedback", {"decision": "1"}, "inspect"),
        ]:
            self.assertEqual(evaluate(job, good | {key: entry}, [])["route"], action)

    def test_schedule_bound_to_phase_model_and_role(self):
        self.assertEqual(
            Counter(q[0] for q in requests()),
            {"initial": 180, "recheck": 72, "arithmetic": 40},
        )
        m, n = [row["identity"] for row in policy()]
        self.assertEqual(len({token(m, *r) for r in schedule()}), 352)
        phase, t, role, q = next(calibration())
        self.assertEqual(
            len(
                {
                    token(m, phase, t, role, q),
                    token(n, phase, t, role, q),
                    token(m, "recheck", t, role, q),
                }
            ),
            3,
        )
        raw, stats = controlled(m["model"], *q)
        row = {"raw": raw, "stats": stats, "retries": 0}
        validate(row, m, q)
        for invalid in (
            {"model": "other"},
            {"finish": "length"},
            {"request_hash": "modified"},
            {"input_tokens": 1440},
            {"constrained": False},
        ):
            with self.assertRaises(ValueError):
                validate(dict(row, stats=stats | invalid), m, q)
        with self.assertRaises(ValueError):
            replay({"config": {}, "records": {}, "checksum": "changed"})


class Adaptive(unittest.TestCase):
    def test_role_selection_and_alias_exclusion(self):
        a, b = [x["identity"] for x in policy()]
        roles = choose(policy(), "budget")
        self.assertEqual(roles["critic"], a["model"])
        self.assertEqual(roles["expert"], b["model"])
        author = dict(b, model="alias", digest="other")
        self.assertEqual(set(choose(policy(), "budget", author).values()), {a["model"]})
        with self.assertRaises(ValueError):
            choose([policy()[1]], "budget", author)
        with (
            patch.object(
                models, "catalogue", return_value={a["model"]: {"digest": "stale"}}
            ),
            self.assertRaises(ValueError),
        ):
            assign(author, "budget")

    def test_held_out_routing_in_editor_and_revision(self):
        by_name = {x["identity"]["model"]: x["identity"] for x in policy()}
        author = fake_identity("author:test")
        with (
            patch.object(models, "catalogue", return_value=by_name),
            patch.object(models, "identify", side_effect=by_name.__getitem__),
        ):
            panel = assign(author, "budget")
        job = example(4)
        job.update(identity=author, panel=panel, reviewer=panel["roles"]["critic"])
        job["brief"].update(
            routing="budget", model=author["model"], reviewer=job["reviewer"]["model"]
        )
        observed = []

        def answer(model, messages, schema):
            role = (
                messages[0]["content"]
                .split("You are the ")[1]
                .split(" for a practical")[0]
            )
            context = json.loads(messages[1]["content"].split("\nDATA\n", 1)[1])
            observed.append((role, model, context))
            if role.startswith("Specialist /") or role == "Independent reviewer":
                for lesson in context["lessons"]:
                    for block in lesson["blocks"]:
                        if block["type"] == "single":
                            self.assertNotIn("key", block)
                            if role == "Specialist / alignment":
                                self.assertNotIn("submitted_answer", block)
                            else:
                                self.assertIn(
                                    block["submitted_answer"],
                                    block["options"].splitlines(),
                                )
                for proof in context.get("computed_answers", []):
                    self.assertNotIn("expected", proof)
            if role == "Virtual Student / expert":
                task = context["task"]
                self.assertEqual(set(context), {"task", "references"})
                q = next(
                    q for q in questions(job["course"]) if q["body"] == task["question"]
                )
                return json.dumps(
                    {
                        "answer": q["options"].splitlines()[int(q["key"]) - 1],
                        "reason": "Verified",
                    }
                ), {"model": model}
            if role.startswith("Virtual Student"):
                return json.dumps(
                    {"case_1": "unclear", "case_2": "unclear", "reason": "Test"}
                ), {"model": model}
            return fake_request(model, messages, schema, reviewer=model)

        with (
            engine() as studio,
            patch.object(
                models,
                "identify",
                side_effect=(by_name | {author["model"]: author}).__getitem__,
            ),
            patch.object(models, "request", side_effect=answer),
        ):
            job["review"] = findings(job, studio, lambda _: None)
        self.assertEqual(
            sum(r == "Virtual Student / expert" for r, _, _ in observed), 2
        )
        self.assertTrue(all(m != author["model"] for _, m, _ in observed))
        for r, m, c in observed:
            self.assertEqual(
                m,
                panel["roles"]["critic" if r == "Independent reviewer" else "expert"][
                    "model"
                ],
            )
            self.assertEqual(
                "computed_answers" in c,
                r
                in (
                    "Specialist / facts",
                    "Specialist / feedback",
                    "Independent reviewer",
                ),
            )
        self.assertTrue(release_ok(job), job["review"]["problems"])
        old = revision(job)
        self.assertNotEqual(old, revision(job, V24))
        job["panel"]["roles"]["expert"] = author
        self.assertNotEqual(old, revision(job))
        self.assertFalse(release_ok(job))
