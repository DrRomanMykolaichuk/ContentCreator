"""Isolated regression fixtures. No measured results are generated here."""

import csv
import os
import tempfile
import unittest
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from itertools import product
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright

from . import models
from .reliability.run import load
from .server import create_app
from .study27.cases import samples as old
from .study28.cases import LABELS, restore, samples
from .study28.contrast import compare
from .study28.kit import write
from .study28.live import ReviewCard, diagnose
from .study28.protocol import (
    NAMES,
    PROFILES,
    adaptive,
    assess,
    citation,
    config,
    majority,
    plan,
    probes,
    requests,
)
from .study28.report import compute, pack, replay
from .study28.run import capture, expected

PROFILES_BY_NAME = {x["model"]: x for x in PROFILES}
HOST = "http://127.0.0.1:8765"


def correct(task, truth):
    primary = "1" if task["sources"][0]["name"] == task["focus"] else "2"
    other = "2" if primary == "1" else "1"
    a, b = [
        "S" + primary if k == task["key"] or truth == "AMBIGUOUS" else "C" + primary
        for k in "AB"
    ]
    forward = task["key"]
    reverse = "B" if forward == "A" else "A"
    if truth == "AMBIGUOUS":
        forward = reverse = "BOTH"
    return (
        a,
        b,
        forward,
        reverse,
        {"FALSE": "C" + primary, "WEAK": "R" + other}.get(truth, "S" + primary),
    )


def fixture():
    by_query = {}
    for phase, item, task, calls in plan():
        answers = correct(task, item["truth"] if phase == "initial" else "OK")
        for call, value in zip(calls, answers, strict=True):
            key = models.fingerprint(call[-1])
            if key in by_query:
                assert by_query[key] == value
            by_query[key] = value

    def reply(model, messages, schema, *, compact):
        assert compact
        k = models.fingerprint([messages, schema])
        return models.dump(by_query[k]), {
            "model": model,
            "seconds": 0.1,
            "input_tokens": 50,
            "output_tokens": 4,
            "constrained": True,
            "finish": "stop",
            "request_hash": k,
        }

    return reply


def raw_data():
    respond = fixture()
    data = {}
    for k, who, req in expected():
        raw, stats = respond(who["model"], *req[-1], compact=True)
        data[k] = {"stats": stats, "raw": raw, "retries": 0}
    return data


class GroundedTest(unittest.TestCase):
    def test_new_material(self):
        tasks = list(samples())
        self.assertEqual(
            config()["inputs"],
            "3bcdadeae1a7b1b2abf4742bc42d2605092aef8939a46643b089c05d5f7b3e57",
        )
        self.assertEqual(
            config()["schedule"],
            "6487bce955d0d5c5cef2f142eadff2b3c3dbef8d3ccb42ac1862242e4ce9cf4a",
        )
        self.assertEqual(len({r["code"] for r in tasks}), 120)
        self.assertEqual(len({r["task"]["focus"] for r in tasks}), 30)
        self.assertEqual(
            len({f["text"] for r in tasks for f in r["task"]["sources"]}), 60
        )
        self.assertEqual(Counter(r["lang"] for r in tasks), {"uk": 60, "en": 60})
        self.assertEqual(Counter(r["truth"] for r in tasks), {k: 30 for k in LABELS})
        self.assertEqual(Counter(r["task"]["key"] for r in tasks), {"A": 60, "B": 60})
        self.assertFalse(
            {r["task"]["question"] for r in tasks} & {r["task"]["stem"] for r in old()}
        )
        self.assertFalse(
            {s["text"] for r in tasks for s in r["task"]["sources"]}
            & {r["task"]["source"] for r in old()}
        )
        for row in tasks:
            task = row["task"]
            digest = models.fingerprint(task)
            t, edits = restore(task, row["original"])
            self.assertEqual(len(edits), int(row["truth"] != "OK"))
            self.assertEqual(t, row["original"])
            self.assertEqual(digest, models.fingerprint(task))
            with self.assertRaises(ValueError):
                restore({**task, "question": "new"}, row["original"])

    def test_blind_source_and_schedule(self):
        self.assertEqual(len({p["weights"] for p in PROFILES}), 4)
        self.assertEqual(
            Counter(j[0].split("/")[-1] for j in requests()),
            {"initial": 330, "recheck": 210},
        )
        self.assertEqual(len({key for key, *_ in expected()}), 2160)
        for phase, item, t, calls in plan():
            visible = [x[-1] for x in calls]
            self.assertEqual(visible, list(probes(t)))
            self.assertEqual(visible, list(probes({**t, "key": "hidden"})))
            self.assertEqual(
                visible[0],
                probes(
                    {**t, "options": [t["options"][0], "hidden"], "feedback": "hidden"}
                )[0],
            )
            self.assertEqual(
                visible[1],
                probes(
                    {**t, "options": ["hidden", t["options"][1]], "feedback": "hidden"}
                )[1],
            )
            self.assertEqual(
                visible[2], probes({**t, "options": t["options"][::-1]})[3]
            )
            self.assertEqual(
                visible[4], probes({**t, "options": ["hidden", "also hidden"]})[4]
            )
            self.assertNotIn(item["code"], models.dump(visible))

    def test_order_disagreement_and_missing_citation(self):
        t = next(r["task"] for r in samples() if r["truth"] == "OK")
        a, b, x, y, f = correct(t, "OK")
        self.assertEqual(assess(t, [a, b, x, y, f])["result"], "OK")
        conflict = assess(t, [a, b, x, x, f])
        self.assertEqual((conflict["grounded"], conflict["result"]), ("OK", "UNSURE"))
        for code in ("U", "S" + str(3 - int(f[1]))):
            self.assertEqual(assess(t, [a, b, x, y, code])["result"], "UNSURE")
        self.assertEqual(citation(t, f)["quote"], t["sources"][int(f[1]) - 1]["text"])
        self.assertIsNone(citation(t, "U"))
        with self.assertRaises(ValueError):
            citation(t, "S3")

    def test_shortcut_equivalent_for_every_vote_combination(self):
        for values in product([*LABELS, "UNSURE"], repeat=4):
            v = dict(zip(NAMES, values, strict=True))
            outcome, n = adaptive(v)
            self.assertEqual(outcome, majority(values))
            if n == 3:
                self.assertTrue(
                    all(
                        majority([*values[:3], z]) == outcome
                        for z in [*LABELS, "UNSURE"]
                    )
                )

    def test_known_counts_and_costs(self):
        result = compute(raw_data())
        s = result["summary"]
        self.assertEqual(s["measured"]["calls"], 2160)
        self.assertEqual(s["cost"]["initial"]["adaptive"]["calls"], 990)
        self.assertEqual(s["cost"]["recheck"]["adaptive"]["calls"], 630)
        for score in s["scores"].values():
            self.assertEqual(score["exact"], 120)
            self.assertEqual(score["end_to_end"], 90)
            self.assertEqual(score["new"], 90)
            self.assertEqual(score["false_holds"], 0)
            self.assertTrue(score["accepted"])
        for checks in s["checks"].values():
            self.assertEqual(checks["stable_correct"], 30)
            self.assertEqual(checks["both"], 30)
            self.assertEqual(checks["exact_codes"], 360)

    def test_public_measurements(self):
        summary = load(Path(__file__).parent / "study28" / "summary.json")
        self.assertEqual(summary["config"], config())
        self.assertNotIn("records", summary)
        self.assertEqual(summary["measured"]["calls"], 2160)
        self.assertEqual(summary["restored"], 90)
        for stage, total in [("initial", 1320), ("recheck", 840)]:
            cost = summary["cost"][stage]
            self.assertEqual(cost["panel"]["calls"], total)
            self.assertLessEqual(cost["adaptive"]["calls"], total)
            self.assertGreaterEqual(cost["adaptive"]["calls"], total * 3 // 4)
            self.assertTrue(all(cost[n]["calls"] == total // 4 for n in NAMES))
        for step in ("scores", "without_order"):
            self.assertEqual(set(summary[step]), {*NAMES, "panel"})
            for score in summary[step].values():
                table = score["confusion"]
                self.assertEqual(set(table), set(LABELS))
                for row in table.values():
                    self.assertEqual(sum(row.values()), 30)
                exact = sum(table[k].get(k, 0) for k in LABELS)
                self.assertEqual(exact, score["exact"])
                self.assertEqual(exact - table["OK"].get("OK", 0), score["diagnosed"])
                self.assertEqual(30 - table["OK"].get("OK", 0), score["false_holds"])
                self.assertEqual(score["stopped"], score["new"] + score["both_hold"])
                self.assertEqual(
                    score["accepted"],
                    score["false_holds"] <= 3 and score["stopped"] >= 86,
                )
        for name in NAMES:
            counts = summary["checks"][name]
            self.assertLessEqual(counts["exact_codes"], counts["linked"])
            self.assertLessEqual(counts["linked"], counts["with_ref"])
            self.assertLessEqual(counts["with_ref"], 360)
            self.assertEqual(
                sum(counts[k] for k in ("same_content", "same_letter", "other")), 30
            )

    def test_paired_contrasts(self):
        rows = [
            {
                "code": r["code"],
                "topic": r["topic"],
                "expected": r["truth"],
                **{
                    n + "_verdict": "UNSURE" if i == 0 else r["truth"]
                    for i, n in enumerate(NAMES)
                },
            }
            for r in samples()
        ]
        first, _, same, _ = compare(reversed(rows))
        self.assertEqual((first["more"], first["low"], first["high"]), (30, 120, 120))
        self.assertEqual((same["same"], same["difference"], same["high"]), (30, 0, 0))
        for bad in [rows[:-1], rows + rows[:1], [{**rows[0], "expected": "unknown"}]]:
            with self.assertRaises(ValueError):
                compare(bad)

    def test_bad_records(self):
        data = raw_data()
        k = next(iter(data))
        entry = data.pop(k)
        with self.assertRaises(ValueError):
            compute(data)
        data[k] = entry
        entry["raw"] = '"S3"'
        with self.assertRaises(ValueError):
            compute(data)
        entry["raw"] = '"S1"'
        entry["stats"]["request_hash"] = "foreign"
        with self.assertRaises(ValueError):
            compute(data)

    def test_capture_resume_api_and_export(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            redirect_stdout(StringIO()),
            patch.object(models, "identify", side_effect=PROFILES_BY_NAME.__getitem__),
            patch.object(models, "request", side_effect=fixture()) as model,
        ):
            folder = Path(tmp)
            (folder / "STOP").touch()
            with self.assertRaises(InterruptedError):
                capture(folder)
            (folder / "STOP").unlink()
            capture(folder)
            capture(folder)
            self.assertEqual(model.call_count, 2160)
            model.side_effect = AssertionError("No model calls on replay")
            extra = folder / "calls" / "foreign.json"
            extra.write_text("{}", encoding="utf8")
            with self.assertRaises(ValueError):
                pack(folder)
            extra.unlink()
            result = pack(folder)
            log = load(folder / "evidence.json")
            self.assertEqual(result, replay(log))
            write(result, folder)
            for name, n in [("Audit-120.csv", 120), ("References.csv", 2520)]:
                with (folder / name).open(encoding="utf-8-sig") as file:
                    rows = list(csv.DictReader(file))
                self.assertEqual(len(rows), n)
                self.assertTrue(all(None not in r for r in rows))
            with TestClient(
                create_app(tmp), base_url=HOST, headers={"x-cc-studio": "1"}
            ) as client:
                report = client.get("/api/study28").json()
                self.assertEqual(len(report["examples"]), 30)
                api = "/api/study28/replay"
                self.assertEqual(
                    client.post(api, json={"evidence": models.dump(log)}).content,
                    (folder / "Review-28.html").read_bytes(),
                )
                log["records"].clear()
                self.assertEqual(
                    client.post(api, json={"evidence": models.dump(log)}).status_code,
                    400,
                )

    def test_web_local_diagnostic_and_validation(self):
        task = next(r["task"] for r in samples() if r["truth"] == "OK")
        with (
            tempfile.TemporaryDirectory() as tmp,
            TestClient(
                create_app(tmp), base_url=HOST, headers={"x-cc-studio": "1"}
            ) as client,
            patch.object(models, "identify", side_effect=PROFILES_BY_NAME.__getitem__),
            patch.object(models, "request", side_effect=fixture()) as model,
        ):
            api = "/api/study28/diagnose"
            for name, n in ((NAMES[1], 5), ("adaptive", 15), ("panel", 20)):
                reply = client.post(api, json={**task, "profile": name})
                self.assertEqual(reply.status_code, 200)
                self.assertEqual(reply.json()["result"], "OK")
                self.assertEqual(reply.json()["usage"]["calls"], n)
                for reading in reply.json()["readers"].values():
                    self.assertEqual(len(reading["citations"]), 3)
            model.side_effect = AssertionError("No model calls for invalid requests")
            for issue in [
                {"profile": "cloud:cloud"},
                {"focus": "missing"},
                {"gold": 1},
                {"options": ["one"]},
            ]:
                self.assertEqual(
                    client.post(
                        api, json={**task, "profile": "panel", **issue}
                    ).status_code,
                    422,
                )
            with self.assertRaises(ValueError):
                diagnose(
                    ReviewCard(
                        **{
                            **task,
                            "sources": [
                                task["sources"][0],
                                {"name": "extra", "text": "є" * 895},
                            ],
                            "focus": task["sources"][0]["name"],
                        },
                        profile=NAMES[1],
                    )
                )

    def test_private_dashboard(self):
        with tempfile.TemporaryDirectory() as home, sync_playwright() as pw:
            result = compute(raw_data())
            result["rows"][0]["task"]["sources"][0]["text"] = (
                "</script><script>window.bad=1</script>"
            )
            write(result, Path(home))
            browser = pw.chromium.launch(
                executable_path=os.getenv("CHROMIUM_PATH") or None
            )
            try:
                p = browser.new_page()
                errors = []
                p.on("pageerror", lambda e: errors.append(str(e)))
                p.goto((Path(home) / "Review-28.html").as_uri())
                self.assertFalse(p.evaluate("window.bad"))
                self.assertEqual(p.locator("#row option").count(), 120)
                p.select_option("#state", "new")
                self.assertEqual(p.locator("#row option").count(), 90)
                p.select_option("#kind", "WEAK")
                p.select_option("#phase", "after")
                self.assertEqual(p.locator("#proof blockquote").count(), 3)
                p.select_option("#state", "miss")
                self.assertEqual(p.locator("#row option").count(), 0)
                p.click("#reset")
                p.click("#next")
                self.assertEqual(p.eval_on_selector("#row", "x=>x.selectedIndex"), 1)
                for width in (375, 1280):
                    p.set_viewport_size({"width": width, "height": 840})
                    self.assertTrue(
                        p.evaluate("document.documentElement.scrollWidth<=innerWidth")
                    )
                self.assertFalse(errors)
            finally:
                browser.close()
