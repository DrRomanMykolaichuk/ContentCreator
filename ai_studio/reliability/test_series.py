"""Tests use controlled responses only, never an Ollama server or human ratings."""

import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from .. import models
from ..bridge import engine
from ..review import changes
from .cases import CONDITIONS, benchmark
from .kit import build, materials
from .order_probe import combine, isolate, probe, restore_index, rotate
from .replay import replay
from .report import summarize
from .run import series

# Independently read from the textual policy and fixed option order, not solution().
ANSWERS = {
    "printing": ["2", "3"],
    "dispatch": ["1", "2"],
    "mentoring": ["3", "1"],
    "storage": ["2", "1"],
}


def identity(tag):
    return dict(
        model=tag,
        digest=models.fingerprint(tag),
        weights=models.fingerprint([tag]),
        provider="ollama-local",
    )


def dummy():
    tests = list(benchmark())
    return dict(
        config=dict(inputs=models.fingerprint(tests)),
        rows=[
            dict(
                topic=t,
                condition=v,
                blocked=dict(combined=v != "clean"),
                restored=False,
            )
            for t, v, j, o in tests
        ],
    )


class Reliability(unittest.TestCase):
    def test_design(self):
        with engine() as sdk:
            jobs = list(benchmark())
            self.assertEqual(
                {(t, v) for t, v, _, _ in jobs},
                {(t, v) for t in ANSWERS for v in CONDITIONS},
            )
            self.assertEqual(len(jobs), 16)
            for topic, condition, job, ref in jobs:
                keys = [l["blocks"][0]["key"] for l in ref["lessons"][1:]]
                self.assertEqual(keys, ANSWERS[topic])
                diff = changes(ref, job["course"])
                self.assertEqual(len(diff), int(condition != "clean"))
                if diff:
                    self.assertEqual(
                        diff[0]["field"],
                        "feedback" if condition == "false_feedback" else "key",
                    )
                audit = sdk.audit(job["course"])
                self.assertEqual(
                    [e["rule"] for e in audit["blocks"]],
                    ["constant"] if condition == "duplicate_key" else [],
                )

    def test_rotations(self):
        for t, v, _, ref in benchmark():
            if v != "clean":
                continue
            for i in (0, 1):
                question = ref["lessons"][i + 1]["blocks"][0]
                single = isolate(ref, i)["lessons"][1]["blocks"][0]
                original = question["options"].splitlines()
                self.assertEqual(
                    single["options"].splitlines(), original[i:] + original[:i]
                )
                self.assertEqual(restore_index(single["key"], i), ANSWERS[t][i])
                for n in (1, 2):
                    b = rotate(ref, n)["lessons"][i + 1]["blocks"][0]
                    self.assertEqual(restore_index(b["key"], n), question["key"])
                    self.assertEqual(
                        b["options"].splitlines()[int(b["key"]) - 1],
                        original[int(question["key"]) - 1],
                    )
        self.assertEqual(restore_index("unclear", 2), "unclear")

    def test_packets(self):
        data = dummy()
        packets, coord = materials(data)
        a, b = packets
        self.assertEqual(a["order"], b["order"][::-1])
        self.assertEqual(len(set(a["order"])), 16)
        for r in packets:
            payload = json.dumps(r)
            for secret in [
                '"condition"',
                '"blocked"',
                '"answers"',
                '"false_feedback"',
                '"repaired"',
            ]:
                self.assertNotIn(secret, payload)
            for k in r["topics"]:
                self.assertEqual(
                    set(r["tasks"][k]["questions"][0]), {"body", "options"}
                )
            for i in range(0, 16, 4):
                batch = [r["cards"][code]["topic"] for code in r["order"][i : i + 4]]
                self.assertEqual(set(batch), set(ANSWERS))
        self.assertEqual(
            coord["answers"], {t: list(map(int, k)) for t, k in ANSWERS.items()}
        )
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "panel.zip"
            build(data, path)
            with zipfile.ZipFile(path) as z:
                self.assertEqual(len(z.namelist()), 4)
                self.assertIsNone(z.testzip())
        data["rows"].pop()
        with self.assertRaises(ValueError):
            materials(data)

    def test_controlled_pipeline(self):
        tests = list(benchmark())
        expected = {}
        for t, v, j, ref in tests:
            if v != "clean":
                continue
            for i, l in enumerate(ref["lessons"][1:]):
                block = l["blocks"][0]
                expected[block["body"]] = block["options"].splitlines()[
                    int(ANSWERS[t][i]) - 1
                ]
        calls = []

        def reply(tag, turns, schema):
            ctx = json.loads(turns[1]["content"].split("\nDATA\n")[1])
            if "tasks" in ctx:
                self.assertEqual(tag, "llama3.2:3b")
                answers = {
                    key: expected[q["question"]] for key, q in ctx["tasks"].items()
                }
                self.assertNotIn("key", ctx["tasks"]["case_1"])
                output = dict(**answers, reason="test reason")
            elif "question" in ctx:
                self.assertEqual(tag, "gemma4:latest")
                output = dict(answer=expected[ctx["question"]], reason="test reason")
            else:
                self.assertEqual(tag, "llama3.2:3b")
                output = dict(
                    accuracy="PASS",
                    assessment="PASS",
                    design="PASS",
                    lesson="all",
                    advice="test advice",
                )
            calls.append(tag)
            return json.dumps(output), dict(
                model=tag,
                request_hash=models.fingerprint([turns, schema]),
                seconds=0.01,
            )

        with (
            tempfile.TemporaryDirectory() as d,
            patch.object(models, "identify", side_effect=identity),
            patch.object(models, "request", side_effect=reply),
            patch("builtins.print"),
        ):
            folder = Path(d)
            series(folder)
            result = summarize(folder)
            self.assertEqual(result["unique_requests"], len(calls))
            self.assertEqual(result["counts"]["combined"], dict(TP=8, FN=4, TN=4, FP=0))
            self.assertEqual(result["exact_repairs"], 4)
            self.assertEqual(result["paired"]["combined"]["allow_to_block"], 8)
            self.assertEqual(result["initial_expert_hits"], 8)
            self.assertEqual(replay(result)["rows"], result["rows"])
            probe(folder / "order")
            order = combine(folder / "order", result)
            self.assertEqual(len(order["additional_calls"]), 16)
            self.assertEqual(order["stable_correct"], 8)
            self.assertEqual(order["isolated_correct"], 8)
            build(result, folder / "sample.zip", order)
            with zipfile.ZipFile(folder / "sample.zip") as zip_:
                self.assertIsNone(zip_.testzip())
            first = next(iter(result["requests"].values()))
            first["response"] += "!"
            with self.assertRaises(RuntimeError):
                replay(result)
            self.assertEqual(result["eligible_with_differences"], 4)
            series(folder)
            self.assertEqual(result["unique_requests"] + 16, len(calls))
            (folder / "storage-clean-initial.json").unlink()
            with self.assertRaises(FileNotFoundError):
                summarize(folder)
