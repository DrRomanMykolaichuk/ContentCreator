"""Offline regression. All responses in this file are test doubles."""

import csv
import os
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright

from . import models
from .reliability.run import load
from .server import create_app
from .study27 import order
from .study27.cases import KINDS, anchors, rollback, samples
from .study27.kit import page, write
from .study27.live import Card, diagnose
from .study27.protocol import (
    IDENTITIES,
    NAMES,
    audit,
    blind,
    combined,
    config,
    plan,
    requests,
    route,
    rules,
)
from .study27.report import compute, pack, replay
from .study27.run import capture, expected

HOST = "http://127.0.0.1:8765"
HEADERS = {"x-cc-studio": "1"}
PROFILES = {x["model"]: x for x in IDENTITIES}


def reply(name, messages, schema, *, compact):
    assert compact
    value = "A" if "A" in schema["enum"] else "OK"
    return models.dump(value), {
        "model": name,
        "finish": "stop",
        "constrained": True,
        "input_tokens": 50,
        "output_tokens": 4,
        "seconds": 0.5,
        "request_hash": models.fingerprint([messages, schema]),
    }


def controlled_log():
    raw = {}
    for key, who, (_, _, _, query) in expected():
        raw_value, stats = reply(who["model"], *query, compact=True)
        raw[key] = {"stats": stats, "retries": 0, "raw": raw_value}
    return raw


class SourceStudy(unittest.TestCase):
    def test_new_cards_and_one_intervention(self):
        data = list(samples())
        self.assertEqual(len({r["code"] for r in data}), 120)
        self.assertEqual(Counter(r["lang"] for r in data), {"uk": 60, "en": 60})
        self.assertEqual(len({r["file"] for r in data}), 4)
        self.assertEqual(Counter(r["truth"] for r in data), {k: 30 for k in KINDS})
        self.assertEqual(
            len({r["task"]["stem"] for r in data if r["truth"] == "OK"}), 30
        )
        self.assertEqual(
            Counter(r["baseline"]["key"] for r in data), {"A": 60, "B": 60}
        )
        for r in data:
            original = r["baseline"]
            task = r["task"]
            before = models.fingerprint(task)
            restored, fields = rollback(task, original)
            self.assertEqual(restored, original)
            self.assertEqual(models.fingerprint(task), before)
            self.assertEqual(len(fields), int(r["truth"] != "OK"))
            with self.assertRaises(ValueError):
                rollback({**task, "source": "other"}, original)
            self.assertEqual(Card(**task).model_dump(mode="json"), task)

    def test_protocol_and_leakage(self):
        self.assertEqual(
            config()["inputs"],
            "8631725a48ec140e5f3d391eebc4d531f2840a1692b227aa546491a012ffcad3",
        )
        self.assertEqual(
            config()["schedule"],
            "597968868841172b7b2beb053d15f3ada9a00e46ba92eb2b09f5ab9e05c5ad50",
        )
        jobs = list(requests())
        self.assertEqual(len(jobs), 310)
        self.assertEqual(len({j[:3] for j in jobs}), 310)
        self.assertEqual(len({k for k, _, _ in expected()}), 620)
        for phase, row, task, s, a in plan():
            self.assertEqual(s[-1], blind(task))
            self.assertEqual(a[-1], audit(task))
            self.assertNotIn("Key:", s[-1][0][0]["content"])
            self.assertNotIn("Feedback:", s[-1][0][0]["content"])
            self.assertNotIn(row["code"], models.dump(a[-1]))
            self.assertIn(phase, a[0])

    def test_lazy_routing(self):
        _, t, *_ = next(anchors())

        def fail(_):
            self.fail("must not call Ollama")

        self.assertEqual(route({**t, "feedback": "Yes."}, fail), ("WEAK", "rules"))
        self.assertEqual(
            route({**t, "options": ["One", "One!"]}, fail), ("AMBIGUOUS", "rules")
        )
        self.assertIsNone(rules({**t, "options": ["+1", "-1"]}))
        self.assertEqual(
            route(t, lambda n: (t["key"], "OK") if n == NAMES[0] else fail(n)),
            ("OK", "one"),
        )
        self.assertEqual(
            route(t, lambda n: ("BOTH", "AMBIGUOUS")), ("AMBIGUOUS", "one")
        )
        self.assertEqual(route(t, lambda n: ("A", "FALSE")), ("FALSE", "two"))
        self.assertEqual(combined(t, ("B", "FALSE"), ("A", "WEAK")), "UNSURE")

    def test_local_diagnosis(self):
        with (
            patch.object(models, "identify", side_effect=PROFILES.__getitem__),
            patch.object(models, "request", side_effect=reply) as model,
        ):
            for _, task, *_ in anchors():
                r = diagnose(Card(**task))
                self.assertEqual(r["usage"]["calls"], 2 if task["key"] == "A" else 4)
                self.assertEqual(len(r["votes"]), r["usage"]["calls"] // 2)
            self.assertEqual(model.call_count, 90)
        with patch.object(models, "identify", return_value={}):
            with self.assertRaises(ValueError):
                diagnose(Card(**task))

    def test_coverage_cost_pairing(self):
        result = compute(controlled_log())
        s = result["summary"]
        self.assertEqual(len(result["rows"]), 120)
        self.assertEqual(s["restored"], 90)
        self.assertEqual(s["measured"]["seconds"], 310)
        self.assertEqual(s["cost"]["initial"]["panel"]["calls"], 380)
        self.assertEqual(s["cost"]["recheck"]["panel"]["calls"], 240)
        self.assertEqual(s["cost"]["initial"]["rules"]["calls"], 0)
        self.assertEqual(s["cost"]["initial"][NAMES[0]]["calls"], 120)
        self.assertEqual(s["scores"]["rules"]["stopped"], 30)
        self.assertEqual(s["scores"]["rules"]["false_holds"], 0)
        self.assertEqual(s["scores"]["rules"]["end_to_end"], 30)
        self.assertEqual(s["scores"]["adaptive"]["false_holds"], 15)
        self.assertFalse(s["accepted"])
        for score in s["scores"].values():
            self.assertEqual(sum(score["paired"].values()), 90)
            self.assertLessEqual(score["end_to_end"], score["stopped"])
            self.assertEqual(
                score["stopped"], score["paired"]["both_hold"] + score["paired"]["new"]
            )

    def test_tamper_or_mismatch(self):
        raw = controlled_log()
        key = next(iter(raw))
        entry = raw.pop(key)
        with self.assertRaises(ValueError):
            compute(raw)
        raw[key] = entry
        for field, value in [
            ("input_tokens", 1440),
            ("seconds", float("nan")),
            ("model", "foreign"),
            ("request_hash", "wrong"),
        ]:
            clean = entry["stats"][field]
            entry["stats"][field] = value
            with self.assertRaises(ValueError):
                compute(raw)
            entry["stats"][field] = clean
        entry["raw"] = '"NOPE"'
        with self.assertRaises(ValueError):
            compute(raw)

    def test_resume_replay_and_api(self):
        with (
            tempfile.TemporaryDirectory() as home,
            patch.object(models, "identify", side_effect=PROFILES.__getitem__),
            patch.object(models, "request", side_effect=reply) as model,
        ):
            folder = Path(home)
            capture(folder)
            capture(folder)
            self.assertEqual(model.call_count, 620)
            model.side_effect = AssertionError("unexpected model request")
            result = pack(folder)
            log = load(folder / "evidence.json")
            self.assertEqual(replay(log), result)
            write(result, folder)
            with (folder / "Audit-120.csv").open(encoding="utf-8-sig") as file:
                rows = list(csv.DictReader(file))
            self.assertEqual(len(rows), 120)
            self.assertEqual(sum(bool(r["changed"]) for r in rows), 90)
            self.assertTrue(all(None not in r for r in rows))
            with TestClient(create_app(home), base_url=HOST, headers=HEADERS) as c:
                r = c.get("/api/study27").json()
                self.assertEqual(len(r["examples"]), 30)
                task = r["examples"][0]["task"]
                post = "/api/study27/diagnose"
                self.assertEqual(
                    c.post(post, json={**task, "key": "C"}).status_code, 422
                )
                self.assertEqual(
                    c.post(post, json={**task, "options": ["A", "B", "C"]}).status_code,
                    422,
                )
                self.assertEqual(
                    c.post(post, json={**task, "feedback": "Так."}).json()["usage"][
                        "calls"
                    ],
                    0,
                )
                post = "/api/study27/replay"
                self.assertEqual(
                    c.post(post, json={"evidence": models.dump(log)}).text, page(result)
                )
                log["records"].clear()
                self.assertEqual(
                    c.post(post, json={"evidence": models.dump(log)}).status_code, 400
                )
                self.assertEqual(c.post(post, json={"evidence": "{}"}).status_code, 400)

    def test_position_probe_uses_fresh_calls_and_preserves_primary(self):
        with (
            tempfile.TemporaryDirectory() as home,
            patch.object(models, "identify", side_effect=PROFILES.__getitem__),
            patch.object(models, "request", side_effect=reply) as model,
        ):
            folder = Path(home)
            capture(folder)
            original = pack(folder)
            for profile in IDENTITIES:
                order.capture(folder, profile)
                order.capture(folder, profile)
            self.assertEqual(model.call_count, 740)
            extra = pack(folder, True)
            self.assertEqual(replay(load(folder / "evidence.json")), extra)
            probe = extra["summary"].pop("position")
            self.assertEqual(original, extra)
            self.assertEqual(probe["measured"]["calls"], 120)
            for x in probe["scores"].values():
                self.assertEqual(x["same_slot"], 30)
                self.assertEqual(x["unchanged"], 30)
                self.assertEqual(x["both_correct"], 0)
                self.assertEqual(x["repeat"], 15)
                self.assertEqual(x["reversed"], 15)
            self.assertEqual(
                sum(r[2] == "repeat" for r in list(order.requests())[::2]), 15
            )
            with self.assertRaises(ValueError):
                order.analyze(controlled_log(), {**order.records(folder), "x": {}})

    def test_offline_panel(self):
        with tempfile.TemporaryDirectory() as home, sync_playwright() as pw:
            result = compute(controlled_log())
            result["rows"][0]["task"]["source"] = (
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
                p.goto((Path(home) / "Review-27.html").as_uri())
                self.assertFalse(p.evaluate("window.bad"))
                self.assertEqual(p.locator("#case option").count(), 120)
                p.select_option("#method", "rules")
                p.select_option("#state", "miss")
                self.assertEqual(p.locator("#case option").count(), 60)
                p.select_option("#kind", "duplicate")
                self.assertEqual(p.locator("#case option").count(), 0)
                p.click("#reset")
                p.click("#next")
                self.assertEqual(p.eval_on_selector("#case", "x=>x.selectedIndex"), 1)
                for width in (375, 1180):
                    p.set_viewport_size({"width": width, "height": 860})
                    self.assertTrue(
                        p.evaluate("document.documentElement.scrollWidth<=innerWidth")
                    )
                self.assertFalse(errors)
            finally:
                browser.close()
