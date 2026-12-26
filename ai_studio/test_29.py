"""Synthetic fixtures for regression only. The live run is stored separately."""

import csv
import os
import tempfile
import unittest
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright

from . import models
from .reliability.run import load, save
from .server import create_app
from .study28.cases import samples as prior
from .study29 import live
from .study29.cases import LABELS, bank, retrieve
from .study29.kit import safe, write
from .study29.protocol import (
    ALL,
    AUTHOR,
    CHECKER,
    NAMES,
    ORDER,
    ROLES,
    SLOTS,
    apply_edit,
    calibration,
    combine,
    config,
    decide,
    edit_query,
    guard,
    probe,
    verdict,
)
from .study29.report import compute, pack, replay
from .study29.run import COUNTS, Session, capture, execute

PROFILES = {p["model"]: p for p in ALL}
BASE = "http://127.0.0.1:8765"


def perfect(t, kind):
    key = t["key"]
    both = kind == "AMBIGUOUS"
    return {
        "a": "YES" if both or key == "A" else "NO",
        "b": "YES" if both or key == "B" else "NO",
        "facts": "YES" if kind == "FALSE" else "NO",
        "focus": "NO" if kind == "WEAK" else "YES",
        "forward": "BOTH" if both else key,
        "reverse": "BOTH" if both else ("A" if key == "B" else "B"),
    }


def fixture():
    by_hash = {}

    def register(q, value):
        digest = models.fingerprint(q)
        if digest in by_hash:
            assert by_hash[digest] == value
        by_hash[digest] = value

    for split in ("calibration", "assessment"):
        for row in bank(split)[1]:
            t, ref, label = row["task"], row["evidence"], row["truth"]
            field = "distractor" if label == "AMBIGUOUS" else "feedback"
            text = (
                "Умовний текст для тесту"
                if t["lang"] == "uk"
                else "Synthetic test text"
            )
            edit = {"field": field, "text": text}
            register(edit_query(t, ref, label), edit)
            for task, y in ((t, label), (apply_edit(t, edit), "OK")):
                for k, code in perfect(task, y).items():
                    register(probe(task, ref, k), code)

    def respond(name, messages, schema, *, compact):
        assert compact
        key = models.fingerprint([messages, schema])
        value = by_hash[key]
        assert (name == AUTHOR["model"]) == isinstance(value, dict)
        return models.dump(value), {
            "model": name,
            "seconds": 0.1,
            "input_tokens": 80,
            "output_tokens": 4,
            "finish": "stop",
            "request_hash": key,
            "constrained": True,
        }

    return respond


def fake_records():
    class Simulated(Session):
        def ask(self, who, stage, topic, role, question):
            from .study25.calls import token
            from .study29.protocol import VERSION

            k = token(who, VERSION + "/" + stage, topic, role, question)
            if k not in self.records:
                raw, stats = answer(who["model"], *question, compact=True)
                self.records[k] = {"raw": raw, "stats": stats, "retries": 0}
            return super().ask(who, stage, topic, role, question)

    answer = fixture()
    simulator = Simulated(records={})
    execute(simulator)
    return simulator.records


def card(mode="revise", label="FALSE"):
    sources, rows = bank("assessment")
    row = next(r for r in rows if r["truth"] == label)
    return {**row["task"], "sources": [x["text"] for x in sources], "mode": mode}


class SpecialistTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = fake_records()
        cls.result = compute(cls.data)

    def test_new_disjoint_material(self):
        self.assertEqual(
            config()["assessment"],
            "3fce8795c16e12f1b5c6cfffe28f0866a27c1dad4c1fc17a2f11a3fd84a75cda",
        )
        self.assertEqual(
            config()["calibration"],
            "5475b2273be123fab00b585399758432f90d32c1cd4feab94f02fac0f16f9ae6",
        )
        texts = {s["text"] for r in prior() for s in r["task"]["sources"]}
        stems = {r["task"]["question"] for r in prior()}
        for split, n in (("calibration", 12), ("assessment", 30)):
            sources, rows = bank(split)
            self.assertEqual(len({r["code"] for r in rows}), n * 4)
            self.assertEqual(Counter(r["truth"] for r in rows), {k: n for k in LABELS})
            for key, values in [("lang", ["en", "uk"]), ("key", ["A", "B"])]:
                self.assertEqual(
                    Counter(r["task"][key] for r in rows), {v: 2 * n for v in values}
                )
            controls = {r["topic"]: r["task"] for r in rows if r["truth"] == "OK"}
            for r in rows:
                self.assertNotIn(r["task"]["question"], stems)
                self.assertNotIn(r["evidence"]["text"], texts)
                self.assertEqual(r["evidence"]["title"], r["target"])
                self.assertTrue(r["evidence"]["unique"])
                base = controls[r["topic"]]
                differences = {k for k in base if base[k] != r["task"][k]}
                target = {"OK": set(), "AMBIGUOUS": {"options"}}.get(
                    r["truth"], {"feedback"}
                )
                self.assertEqual(differences, target)
                i = int(base["key"] == "B")
                self.assertEqual(r["task"]["options"][i], base["options"][i])
            stems.update(r["task"]["question"] for r in rows)
            texts.update(r["text"] for r in sources)
        self.assertEqual(len({r["weights"] for r in ALL}), 4)

    def test_blind_queries_and_protected_key(self):
        for r in bank("assessment")[1]:
            t, e = r["task"], r["evidence"]
            for slot in (*SLOTS, *ORDER):
                q = probe(t, e, slot)
                self.assertEqual(q, probe({**t, "key": "SECRET"}, e, slot))
                self.assertNotIn(r["code"], models.dump(q))
                if slot in ("a", "b", *ORDER):
                    self.assertEqual(q, probe({**t, "feedback": "OTHER"}, e, slot))
                elif slot in ("facts", "focus"):
                    self.assertEqual(q, probe({**t, "options": []}, e, slot))
            self.assertEqual(
                probe(t, e, "reverse"),
                probe({**t, "options": t["options"][::-1]}, e, "forward"),
            )
            i = int(t["key"] == "B")
            for k in ["distractor", "feedback"]:
                old = models.fingerprint(t)
                new = apply_edit(t, {"field": k, "text": "Edited"})
                self.assertEqual(t["options"][i], new["options"][i])
                self.assertEqual(models.fingerprint(t), old)
                self.assertEqual(t["key"], new["key"])
        t = card()
        self.assertEqual(guard(t, {"field": "feedback", "text": t["feedback"]}), "copy")
        self.assertEqual(
            guard(t, {"field": "feedback", "text": "Wrong language"}), "language"
        )
        self.assertEqual(guard(t, {"field": "distractor", "text": "<img>"}), "invalid")
        with self.assertRaises(ValueError):
            apply_edit(t, {"field": "key", "text": "A"})

    def test_selection_only_on_calibration(self):
        rows = bank("calibration")[1]
        for r in rows:
            first = perfect(r["task"], r["truth"])
            r["readings"] = {
                NAMES[0]: {**first, "facts": "NO"},
                NAMES[1]: {**first, "focus": "YES"},
            }
        fit = calibration(rows)
        self.assertEqual(
            fit["selected"], {"options": NAMES[0], "facts": NAMES[1], "focus": NAMES[0]}
        )
        for r in rows:
            votes = combine(r["readings"], fit["selected"])
            self.assertEqual(decide(r["task"], r["evidence"], votes), r["truth"])
        with self.assertRaises(ValueError):
            calibration(bank("assessment")[1][:48])

    def test_independent_veto_and_disposition(self):
        r = self.result["rows"][0]
        t, e = r["task"], r["evidence"]
        votes = perfect(t, "OK")
        edit = {"field": "feedback", "text": "Пояснення за правилом"}
        for initial, expected in [
            ("OK", "keep"),
            ("UNSURE", "hold"),
            ("FALSE", "candidate"),
        ]:
            result = verdict(t, e, initial, edit, votes, votes)
            self.assertEqual(result["route"], expected)
        for changes in [
            {"reverse": votes["forward"]},
            {"facts": "YES"},
            {"focus": "NO"},
        ]:
            result = verdict(t, e, "FALSE", edit, votes, {**votes, **changes})
            self.assertEqual(result["route"], "rollback")
        self.assertEqual(decide(t, {**e, "unique": False}, votes), "UNSURE")
        self.assertEqual(
            verdict(t, e, "FALSE", {**edit, "text": t["feedback"]}, votes, votes)[
                "route"
            ],
            "rollback",
        )

    def test_expected_results_and_accounting(self):
        s = self.result["summary"]
        self.assertEqual(len(self.data), 2694)
        self.assertEqual({k: v["calls"] for k, v in s["cost"].items()}, COUNTS)
        self.assertEqual(s["per_model"][AUTHOR["model"]]["calls"], 120)
        self.assertEqual(s["per_model"][CHECKER["model"]]["calls"], 1170)
        self.assertEqual(s["diagnostics"]["stages"]["all"], [120, 90, 90, 90, 90, 90])
        self.assertEqual(s["diagnostics"]["stages"]["control"], [30, 0, 0, 0, 0, 0])
        self.assertEqual(s["all"]["passed"], 120)
        self.assertEqual(s["all"]["candidate_targeted"], 90)
        self.assertEqual(s["all"]["candidate_control"], 0)
        self.assertEqual(s["all"]["routes"], {"keep": 30, "candidate": 90})
        for v in s["scores"].values():
            self.assertEqual(
                (v["exact"], v["diagnosed"], v["new"], v["false_holds"]),
                (120, 90, 90, 0),
            )
            self.assertTrue(v["accepted"])
        for v in s["contrast"].values():
            self.assertEqual((v["same"], v["low"], v["high"]), (30, 0, 0))

    def test_tampered_responses(self):
        k = next(iter(self.data))
        row = self.data[k]
        for bad in [
            {**row, "raw": '"MAYBE"'},
            {**row, "stats": {**row["stats"], "request_hash": "wrong"}},
            {**row, "stats": {**row["stats"], "finish": "length"}},
            {**row, "stats": {**row["stats"], "input_tokens": True}},
        ]:
            with self.assertRaises(ValueError):
                compute({**self.data, k: bad})
        for data in [{}, {**self.data, "extra": row}]:
            with self.assertRaises(ValueError):
                compute(data)

    def test_resume_replay_exports(self):
        with (
            tempfile.TemporaryDirectory() as home,
            redirect_stdout(StringIO()),
            patch.object(models, "identify", side_effect=PROFILES.__getitem__),
            patch.object(models, "request", side_effect=fixture()) as ask,
        ):
            folder = Path(home)
            (folder / "STOP").touch()
            with self.assertRaises(InterruptedError):
                capture(folder)
            (folder / "STOP").unlink()
            capture(folder, "calibration")
            self.assertEqual(ask.call_count, 264)
            self.assertEqual(
                load(folder / "selection.json"), self.result["summary"]["fit"]
            )
            capture(folder)
            self.assertEqual(ask.call_count, 2694)
            ask.side_effect = AssertionError("Unexpected model call")
            capture(folder)
            result = pack(folder)
            self.assertEqual(result, self.result)
            log = load(folder / "evidence.json")
            self.assertEqual(replay(log), result)
            write(result, folder)
            for file, n in [
                ("Audit-120.csv", 120),
                ("Revisions-120.csv", 120),
                ("Probes.csv", 720),
                ("Calibration-48.csv", 96),
            ]:
                with (folder / file).open(encoding="utf-8-sig") as f:
                    data = list(csv.DictReader(f))
                self.assertEqual(len(data), n)
                self.assertTrue(all(None not in r for r in data))
            self.assertTrue(safe(" =1+1").startswith("'"))
            with TestClient(
                create_app(home), base_url=BASE, headers={"x-cc-studio": "1"}
            ) as client:
                url = "/api/study29/replay"
                self.assertEqual(
                    client.post(url, json={"evidence": models.dump(log)}).content,
                    (folder / "Review-29.html").read_bytes(),
                )
                log["records"].clear()
                self.assertEqual(
                    client.post(url, json={"evidence": models.dump(log)}).status_code,
                    400,
                )
            save(folder / "selection.json", {})
            with self.assertRaises(ValueError):
                pack(folder)
            save(folder / "config.json", {})
            with self.assertRaises(ValueError):
                capture(folder)

    def test_live_card_and_local_only(self):
        with (
            tempfile.TemporaryDirectory() as home,
            TestClient(
                create_app(home), base_url=BASE, headers={"x-cc-studio": "1"}
            ) as client,
            patch.object(live, "published", return_value=self.result["summary"]),
            patch.object(
                models, "identify", side_effect=PROFILES.__getitem__
            ) as identity,
            patch.object(models, "request", side_effect=fixture()) as ask,
        ):
            url = "/api/study29/diagnose"
            self.assertEqual(len(client.get("/api/study29").json()["examples"]), 120)
            self.assertTrue(
                client.post(url, json=card("find")).json()["evidence"]["unique"]
            )
            minimal = {k: card("find")[k] for k in ("mode", "sources", "question")}
            self.assertTrue(client.post(url, json=minimal).json()["evidence"]["unique"])
            self.assertEqual(
                client.post(url, json={**minimal, "mode": "review"}).status_code, 422
            )
            tie = {**card(), "sources": ["Equal source", "Equal source"]}
            self.assertFalse(client.post(url, json=tie).json()["evidence"]["unique"])
            self.assertEqual(ask.call_count, 0)
            identity.assert_not_called()
            for label in LABELS:
                for mode, count in [("review", 10), ("revise", 21)]:
                    row = client.post(url, json=card(mode, label))
                    self.assertEqual(row.status_code, 200, row.text)
                    d = row.json()
                    self.assertEqual(d["usage"]["calls"], count)
                    self.assertEqual(d["decision"], label)
                    if mode == "revise":
                        self.assertEqual(
                            d["result"]["route"],
                            "keep" if label == "OK" else "candidate",
                        )
            for bad in [
                {"truth": "OK"},
                {"sources": []},
                {"key": "C"},
                {"mode": "export"},
                {"profile": "cloud"},
            ]:
                self.assertEqual(
                    client.post(url, json={**card(), **bad}).status_code, 422
                )
            self.assertEqual(
                client.post(
                    url, headers={"origin": "https://example.org"}, json=card()
                ).status_code,
                403,
            )
            identity.side_effect = lambda n: {**PROFILES[n], "weights": "foreign"}
            ask.side_effect = AssertionError("Wrong weights")
            self.assertEqual(client.post(url, json=card()).status_code, 400)
            self.assertEqual(client.get("/api/projects").json(), [])
            self.assertFalse(retrieve("none", [{"text": "a"}, {"text": "b"}])["unique"])

    def test_private_page(self):
        with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
            report = {
                **self.result,
                "html_test": "</script><script>window.bad=1</script>",
            }
            write(report, Path(tmp))
            browser = pw.chromium.launch(
                executable_path=os.getenv("CHROMIUM_PATH") or None
            )
            try:
                page = browser.new_page()
                errors = []
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.goto((Path(tmp) / "Review-29.html").as_uri())
                self.assertFalse(page.evaluate("window.bad"))
                self.assertEqual(page.locator("#row option").count(), 120)
                page.click("#sequence summary")
                self.assertEqual(page.locator("#stages tr").count(), 6)
                page.select_option("#filter", "target")
                self.assertEqual(page.locator("#row option").count(), 90)
                page.select_option("#kind", "FALSE")
                self.assertEqual(page.locator("#row option").count(), 30)
                self.assertEqual(page.locator("#votes tr").count(), 7)
                page.select_option("#filter", "risky")
                self.assertEqual(page.locator("#row option").count(), 0)
                page.click("#reset")
                page.click("#next")
                self.assertEqual(page.eval_on_selector("#row", "x=>x.selectedIndex"), 1)
                for width in [360, 768, 1280]:
                    page.set_viewport_size({"width": width, "height": 900})
                    self.assertTrue(
                        page.evaluate(
                            "document.documentElement.scrollWidth<=innerWidth"
                        )
                    )
                self.assertFalse(
                    page.evaluate('performance.getEntriesByType("resource").length')
                )
                self.assertFalse(errors)
            finally:
                browser.close()

    def test_published_summary(self):
        s = live.published()
        self.assertEqual(s["measured"]["calls"], sum(COUNTS.values()))
        self.assertNotIn("records", s)
        self.assertNotIn("rows", s)
        self.assertEqual(s["config"], config())
        self.assertEqual({k: v["calls"] for k, v in s["cost"].items()}, COUNTS)
        for role in ROLES:
            assigned = s["fit"]["selected"][role]
            points = s["fit"]["metrics"][role]
            self.assertEqual(assigned, max(NAMES, key=lambda n: points[n]["points"]))
        for score in s["scores"].values():
            table = score["confusion"]
            self.assertEqual(set(table), set(LABELS))
            self.assertTrue(
                all(sum(counts.values()) == 30 for counts in table.values())
            )
            exact = sum(table[k].get(k, 0) for k in LABELS)
            self.assertEqual(score["exact"], exact)
            self.assertEqual(score["false_holds"], 30 - table["OK"].get("OK", 0))
            self.assertEqual(score["diagnosed"], exact - table["OK"].get("OK", 0))
            self.assertEqual(score["stopped"], score["both_hold"] + score["new"])
            self.assertEqual(
                score["accepted"], score["stopped"] >= 86 and score["false_holds"] <= 3
            )
        for stats in [s["all"], s["changed"], *s["revisions"].values()]:
            self.assertEqual(stats["total"], sum(stats["routes"].values()))
            self.assertEqual(stats["total"], sum(stats["guards"].values()))
            self.assertEqual(stats["total"], sum(stats["fields"].values()))
            self.assertEqual(
                stats["candidates"],
                stats["candidate_targeted"]
                + stats["candidate_wrong_field"]
                + stats["candidate_control"],
            )
            self.assertLessEqual(stats["candidates"], stats["passed"])
            self.assertLessEqual(
                stats["passed"],
                min(stats["stable"], stats["primary"], stats["independent"]),
            )
