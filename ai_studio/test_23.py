"""Controlled regressions, separate from the real, versioned Ollama series."""

import copy
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from . import models
from .bridge import engine
from .numeric import apply_verified, calculations, checks, exact_key, limit_key
from .review import PREVIOUS, STUDY, release_ok, review, revision
from .study22 import base, samples
from .study23.blind import questions, solve, unique_inputs
from .study23.pipeline import AUTHOR, REVIEWER, coded, reader
from .study23.report import paired_interval, repeatability
from .study23.roles import LANES, prompt
from .test_studio import fake_identity


class Numeric(unittest.TestCase):
    def test_decimal(self):
        b = dict(type="single", body="0,1 + 0,2?", options="0.1\n0.30\n0.3001")
        self.assertEqual(exact_key(b), "2")
        for question in ["6 × 0.05", "-3 ÷ -10", "3 * 0,1", "6 / 20 =", "4 − 3.7"]:
            self.assertEqual(exact_key(dict(b, body=question)), "2")
        for question in ["0 / 0", "1 / 3", "0.3 ** 1", "3/10 or 3", "1" * 10000 + "+2"]:
            self.assertIsNone(exact_key(dict(b, body=question)))
        self.assertIsNone(exact_key(dict(b, options="0.3\n0.30\n3")))

    def test_missing_or_duplicate_answer(self):
        j = base(20)
        q = questions(j["course"])[1]
        for body, options in [
            ("3/0", "1\n2\n3"),
            ("1+2", "3\n3.0\n4"),
            ("2*4", "1\n2\n3"),
        ]:
            q.update(body=body, options=options)
            self.assertIn("ambiguous", [r["field"] for r in checks(j)])

    def test_boundary_and_mismatched_source(self):
        for i in (0, 1):
            j = base(i)
            rule = j["brief"]["source"]
            for q in questions(j["course"]):
                self.assertEqual(limit_key(q, [rule]), q["key"])
                self.assertIsNone(limit_key(q, [rule, rule]))
                self.assertIsNone(limit_key(q, ["Other " + rule]))
                self.assertIsNone(limit_key(q, [rule + " Exception."]))
            self.assertIsNone(limit_key(q, [rule.replace(str(9 + 3 * i), "17", 1)]))

    def test_all_matched_controls(self):
        for _, variant, job, reference in samples():
            findings = list(checks(job))
            self.assertEqual(len(calculations(job)), 3)
            self.assertEqual(len(findings), int(variant != "clean"))
            candidate = copy.deepcopy(job["course"])
            self.assertEqual(apply_verified(candidate, findings), len(findings))
            self.assertEqual(candidate, reference)
            self.assertEqual((job["course"] == reference), variant == "clean")


class Trial(unittest.TestCase):
    def test_alternate_local_reviewer(self):
        from .study23 import __main__ as cli

        with (
            tempfile.TemporaryDirectory() as tmp,
            patch("sys.argv", ["tool", "run", "--directory", tmp, "--model", "phi4-mini:latest"]),
            patch.object(models, "identify", side_effect=fake_identity),
            patch.object(cli, "solve") as solve_local,
            patch.object(cli, "initial") as initial,
            patch.object(cli, "second_pass") as recheck,
            patch.object(cli, "package", return_value={"summary": {"initial": {}}}),
            patch("builtins.print"),
            patch("sys.stderr", new_callable=io.StringIO),
        ):
            cli.main()
            initial.assert_called_once_with(Path(tmp), "phi4-mini:latest")
            recheck.assert_called_once_with(Path(tmp))
            self.assertEqual(
                [c.args[1] for c in solve_local.call_args_list],
                [AUTHOR, "phi4-mini:latest"],
            )
            cli.save(Path(tmp) / "initial.json", {"model": fake_identity(REVIEWER)})
            with self.assertRaises(SystemExit):
                cli.main()
            self.assertEqual(solve_local.call_count, 2)
            with patch("sys.argv", ["tool", "run", "--model", "gemma4:cloud"]):
                with self.assertRaises(SystemExit):
                    cli.main()
            self.assertEqual(solve_local.call_count, 2)

    def test_visibility(self):
        self.assertEqual(len(unique_inputs()), 30)
        self.assertEqual(len(LANES), 10)
        cases = list(samples())[:4]
        for role in LANES:
            calls = [models.dump(prompt(job, role)) for _, _, job, _ in cases]
            if role in ("facts", "critic", "feedback"):
                self.assertEqual(len(set(calls)), 4)
            else:
                self.assertEqual(len(set(calls)), 1)
                self.assertNotIn("Feedback:", calls[0])
                self.assertNotIn(" key ", calls[0])
            for v in ["T01", "false_feedback", "duplicate_key", "third_key"]:
                self.assertTrue(all(v not in msg for msg in calls))

    def test_no_cloud_by_default(self):
        with (
            tempfile.TemporaryDirectory() as d,
            patch("ai_studio.models.identify") as identify,
        ):
            with self.assertRaises(ValueError):
                solve(Path(d), "gemma4:cloud")
            identify.assert_not_called()

    def test_missing_or_changed_record(self):
        with (
            tempfile.TemporaryDirectory() as d,
            patch("ai_studio.models.request") as request,
        ):
            for records in [
                {},
                {"initial-T01-clean-expert": ["wrong", {}, 1, 1, 1, 0]},
            ]:
                with self.assertRaises(ValueError):
                    reader(Path(d), records, offline=True)(
                        fake_identity(REVIEWER),
                        "initial",
                        "T01",
                        "clean",
                        base(0),
                        "expert",
                    )
            request.assert_not_called()

    def test_repeatability_only_identical_input(self):
        stats = repeatability({
            ("facts", "T01", "same"): ["a", "a", "b", "a"],
            ("facts", "T01", "different"): ["b"],
            ("facts", "T02", "another"): ["b", "b"],
            ("expert", "T01", "same"): ["x", "x"],
        })
        self.assertEqual(stats["facts"], {"groups": 2, "calls": 6, "varied": 1})
        self.assertEqual(stats["expert"], {"groups": 1, "calls": 2, "varied": 0})
        self.assertEqual(stats["critic"]["groups"], 0)

    def test_paired_interval(self):
        self.assertEqual(paired_interval([1] * 30), [1.0, 1.0, 1.0])
        self.assertEqual(
            paired_interval([1] * 10 + [0] * 10 + [-1] * 10), [0.0, 0.0, 0.0]
        )

    def test_pinned_version(self):
        job = base(0)
        job.update(identity=fake_identity(AUTHOR), reviewer=fake_identity(REVIEWER))
        self.assertNotEqual(revision(job), revision(job, PREVIOUS))
        self.assertNotEqual(revision(job), revision(job, STUDY))

    def test_recheck_failure_rolls_back_and_study_never_releases(self):
        with engine() as sdk:
            for fail in (False, True):
                t, v, job, reference = list(samples())[1]
                original = copy.deepcopy(job["course"])
                job.update(
                    identity=fake_identity(AUTHOR), reviewer=fake_identity(REVIEWER)
                )

                def scripted(identity, phase, topic, variant, j, role):
                    if role in ("critic", "alignment", "feedback", "facts"):
                        return dict(
                            decision="UNCERTAIN"
                            if fail and role == "feedback"
                            else "PASS"
                        )
                    return {
                        f"q{i}": q["options"].splitlines()[int(q["key"]) - 1]
                        for i, q in enumerate(questions(reference)[1:], 1)
                    }

                phases = []

                def panel(j):
                    phase = "initial" if not phases else "recheck"
                    phases.append(phase)
                    return coded(scripted, t, v, phase, j)

                review(job, sdk, lambda _: None, True, _rubric=STUDY, _panel=panel)
                self.assertEqual(phases, ["initial", "recheck"])
                self.assertEqual(job["repairs"][0]["accepted"], not fail)
                self.assertEqual(job["course"], original if fail else reference)
                self.assertFalse(release_ok(job))
