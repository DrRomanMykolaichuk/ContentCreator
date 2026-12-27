"""Controlled fixtures only. No simulated log is included with the measured study."""

import csv
import os
import tempfile
import unittest
from collections import Counter
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright

from . import models
from .reliability.run import save
from .server import create_app
from .study25.calls import token
from .study29.cases import LABELS, bank
from .study30 import live
from .study30.kit import page, write
from .study30.protocol import (
    ARBITERS,
    PRIMARY,
    PROFILES,
    VERSION,
    WRITER,
    assessment,
    claims,
    conclude,
    config,
    draft,
    fit,
    questions,
    review,
    revision,
    route,
)
from .study30.report import pack, replay
from .study30.run import Session, evaluate, execute

BASE = "http://127.0.0.1:8765"


def ideal(row):
    t = row["task"]
    return {
        "option0": "YES" if row["truth"] == "AMBIGUOUS" or t["key"] == "A" else "NO",
        "option1": "YES" if row["truth"] == "AMBIGUOUS" or t["key"] == "B" else "NO",
        "claim0": {"FALSE": "FALSE", "WEAK": "UNRELATED"}.get(row["truth"], "TRUE"),
    }


def fake(name, query, value):
    return {
        "raw": models.dump(value),
        "stats": {
            "model": name,
            "seconds": 0.2,
            "input_tokens": 50,
            "output_tokens": 3,
            "finish": "stop",
            "constrained": True,
            "request_hash": models.fingerprint(list(query)),
        },
        "retries": 0,
    }


def response(p, stage, r, slot):
    good = ideal(r)
    if stage == "baseline":
        return {
            "a": good["option0"],
            "b": good["option1"],
            "facts": "YES" if r["truth"] == "FALSE" else "NO",
            "focus": "NO" if r["truth"] == "WEAK" else "YES",
        }[slot]
    if stage.startswith("write"):
        return {
            "text": (
                "Тестова заміна " if r["task"]["lang"] == "uk" else "Test replacement "
            )
            + stage[-1]
        }
    if stage.startswith("recheck"):
        good = ideal({**r, "truth": "OK"})
        if r["truth"] == "AMBIGUOUS" or (
            r["truth"] == "WEAK" and stage == "recheck1" and p == ARBITERS[0]
        ):
            good["claim0"] = "FALSE"
    return good[slot]


class Fixture(Session):
    def ask(self, p, stage, row, slot, query):
        unit = (
            row["topic"]
            if stage in ("calibrate", "initial", "baseline")
            else row["code"]
        )
        k = token(p, VERSION + "/" + stage, unit, slot, query)
        value = response(p, stage, row, slot)
        rec = fake(p["model"], query, value)
        if k in self.records and rec != self.records[k]:
            raise AssertionError("Inconsistent experiment fixture")
        self.records[k] = rec
        return super().ask(p, stage, row, slot, query)


class AdaptiveTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        session = Fixture(records={})
        execute(session)
        cls.log = {"config": config(), "records": session.records}
        cls.data = replay(cls.log)

    def test_matching_without_old_items(self):
        _, rows = assessment()
        self.assertEqual(Counter(r["truth"] for r in rows), {k: 30 for k in LABELS})
        self.assertEqual(Counter(r["task"]["lang"] for r in rows), {"uk": 60, "en": 60})
        self.assertEqual(Counter(r["task"]["key"] for r in rows), {"A": 60, "B": 60})
        other = {
            r["task"]["question"]
            for split in ["calibration", "assessment"]
            for r in bank(split)[1]
        }
        for r in rows:
            self.assertNotIn(r["task"]["question"], other)
            self.assertEqual(r["evidence"]["title"], r["target"])
            self.assertTrue(r["evidence"]["unique"])
        for i in range(0, 120, 4):
            group = rows[i : i + 4]
            control = next(r["task"] for r in group if r["truth"] == "OK")
            for r in group:
                self.assertEqual(
                    sum(control[k] != v for k, v in r["task"].items()),
                    int(r["truth"] != "OK"),
                )

    def test_semantic_isolation_and_contradiction(self):
        source = {"text": "Only violet squares count."}
        t = {
            "question": "Which shape counts?",
            "options": ["violet square", "red circle"],
            "key": "A",
            "feedback": "Violet is required. Red circles are also accepted.",
        }
        q = dict(questions(t, source))
        self.assertNotIn("red circle", str(q["option0"]))
        self.assertNotIn("Violet is required", str(q["claim1"]))
        self.assertNotIn("Red circles", str(q["claim0"]))
        self.assertEqual(q, dict(questions({**t, "key": "B"}, source)))
        swapped = dict(questions({**t, "options": t["options"][::-1]}, source))
        self.assertEqual(q["option1"], swapped["option0"])
        votes = {"option0": "YES", "option1": "NO", "claim0": "TRUE", "claim1": "FALSE"}
        self.assertEqual(review(t, votes), "FALSE")
        self.assertEqual(review(t, {**votes, "claim1": "UNRELATED"}), "WEAK")
        self.assertEqual(review(t, {**votes, "option0": "NO"}), "UNSURE")
        self.assertEqual(review(t, {**votes, "option1": "YES"}), "AMBIGUOUS")
        with self.assertRaises(ValueError):
            claims("claim. " * 7)

    def test_arbiter_exclusion_and_no_fallback(self):
        rows = deepcopy(self.data["training"])
        self.assertEqual(fit(rows)["selected"], ARBITERS[0]["model"])
        for r in rows:
            r["votes"][ARBITERS[0]["model"]]["claim0"] = "UNRELATED"
        self.assertEqual(fit(rows)["selected"], ARBITERS[1]["model"])
        for r in rows:
            r["votes"][ARBITERS[1]["model"]]["option0"] = "NO"
        self.assertIsNone(fit(rows)["selected"])
        with self.assertRaises(ValueError):
            fit(assessment()[1])
        for p in (PRIMARY, WRITER):
            with self.assertRaises(ValueError):
                evaluate(None, [], p["model"], True)
        case = next(r for r in assessment()[1] if r["truth"] == "FALSE")
        evaluate(Fixture(records={}), [case], None, True)
        self.assertEqual(case["route"], "hold")
        self.assertFalse(case["attempts"][0]["passed"])
        self.assertEqual(set(case["votes"]), {PRIMARY["model"]})

    def test_retry_includes_failure_not_key_or_peer_votes(self):
        r = next(r for r in self.data["rows"] if r["truth"] == "WEAK")
        t = r["task"]
        q = revision(t, r["evidence"], "WEAK", r["attempts"][:1])
        self.assertIn("conflicts with the rule", str(q))
        self.assertIn(r["attempts"][0]["text"], str(q))
        self.assertNotIn(r["code"], str(q))
        self.assertNotIn("mistral:7b", str(q))
        self.assertEqual(len(r["attempts"]), 2)
        self.assertEqual(route(r), "candidate")
        self.assertEqual(r["attempts"][-1]["task"]["options"], t["options"])
        with self.assertRaises(ValueError):
            revision(t, r["evidence"], "WEAK", r["attempts"])

    def test_rejection_never_overwrites(self):
        for r in self.data["rows"]:
            expected = {
                "OK": ("keep", 0),
                "FALSE": ("candidate", 1),
                "WEAK": ("candidate", 2),
                "AMBIGUOUS": ("rollback", 3),
            }
            self.assertEqual((r["route"], len(r["attempts"])), expected[r["truth"]])
            t = r["task"]
            for a in r["attempts"]:
                k = int(t["key"] == "B")
                self.assertEqual(a["task"]["options"][k], t["options"][k])
                for key in ("key", "question", "lang"):
                    self.assertEqual(a["task"][key], t[key])
            if r["route"] == "rollback":
                with self.assertRaises(ValueError):
                    revision(t, r["evidence"], r["truth"], r["attempts"])
        self.assertEqual(self.data["summary"]["repairs"]["advanced_right"], 60)
        self.assertEqual(self.data["summary"]["paired"]["difference"], 0)
        self.assertTrue(self.data["summary"]["scores"]["decision"]["accepted"])

    def test_technical_guards(self):
        t = assessment()[1][0]["task"]
        for value, kind in [
            ("<script>", "invalid"),
            ("Нове. Друге.", "multiple"),
            ("English", "language"),
            (t["feedback"], "copy"),
            ("Повтор", "repeated"),
        ]:
            a = draft(t, "FALSE", [{"text": "Повтор"}], value)
            self.assertEqual(a["guard"], kind)
            if kind in ("multiple", "invalid"):
                conclude(a, ARBITERS[0]["model"])
                self.assertFalse(a["passed"])

    def test_replay_rejects_unrelated_or_missing_data(self):
        for kind in ("config", "missing", "extra", "stats", "hash"):
            log = deepcopy(self.log)
            key = next(iter(log["records"]))
            row = log["records"][key]
            if kind == "config":
                log["config"]["rounds"] = 8
            elif kind == "missing":
                log["records"].pop(key)
            elif kind == "extra":
                log["records"]["foreign"] = row
            elif kind == "hash":
                row["stats"]["request_hash"] = "other"
            else:
                row["stats"]["input_tokens"] = True
            with self.assertRaises(ValueError):
                replay(log)

    def test_offline_exports_and_isolation(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            write(self.data, folder)
            for name, n in [
                ("Calibration-48", 48),
                ("Paired-120", 120),
                ("Attempts", 180),
                ("ResponseMap", len(self.data["links"])),
            ]:
                with (folder / (name + ".csv")).open(encoding="utf-8-sig") as f:
                    self.assertEqual(len(list(csv.DictReader(f))), n)
            save(folder / "config.json", {})
            with self.assertRaises(ValueError):
                Session(folder=folder)
            save(folder / "config.json", config())
            save(folder / "selection.json", self.data["fit"])
            (folder / "calls").mkdir()
            for key, value in self.log["records"].items():
                save(folder / "calls" / (key + ".json"), value)
            with patch.object(models, "request", side_effect=AssertionError):
                self.assertEqual(pack(folder)["summary"], self.data["summary"])
            save(folder / "selection.json", {})
            with self.assertRaises(ValueError):
                pack(folder)

    def test_service_and_replay(self):
        sources, rows = assessment()
        r = next(r for r in rows if r["truth"] == "FALSE")
        request = {
            **r["task"],
            "sources": [v["text"] for v in sources],
            "mode": "revise",
        }

        def answer(name, messages, schema, *, compact):
            h = models.fingerprint([messages, schema])
            z = next(
                v
                for v in self.log["records"].values()
                if v["stats"]["request_hash"] == h and v["stats"]["model"] == name
            )
            return z["raw"], z["stats"]

        with (
            tempfile.TemporaryDirectory() as home,
            TestClient(
                create_app(home), base_url=BASE, headers={"x-cc-studio": "1"}
            ) as client,
            patch.object(live, "published", return_value=self.data["summary"]),
            patch.object(models, "identify", side_effect=PROFILES.__getitem__) as check,
            patch.object(models, "request", side_effect=answer) as ask,
        ):
            url = "/api/study30/diagnose"
            self.assertEqual(len(client.get("/api/study30").json()["examples"]), 120)
            self.assertTrue(
                client.post(
                    url,
                    json={
                        "mode": "find",
                        "question": request["question"],
                        "sources": request["sources"],
                    },
                ).json()["evidence"]["unique"]
            )
            self.assertFalse(
                client.post(url, json={**request, "sources": ["same", "same"]}).json()[
                    "evidence"
                ]["unique"]
            )
            self.assertEqual(
                client.post(url, json={**request, "truth": "FALSE"}).status_code, 422
            )
            self.assertEqual(
                client.post(
                    url, json=request, headers={"origin": "http://foreign"}
                ).status_code,
                403,
            )
            ask.assert_not_called()
            check.assert_not_called()
            self.assertEqual(
                client.post(url, json=request).json()["route"], "candidate"
            )
            self.assertEqual(ask.call_count, 17)
            check.side_effect = None
            check.return_value = {}
            self.assertEqual(client.post(url, json=request).status_code, 400)
            self.assertEqual(client.get("/api/projects").json(), [])
            replay_url = "/api/study30/replay"
            self.assertEqual(
                client.post(replay_url, json={"evidence": "{}"}).status_code, 400
            )
            self.assertEqual(
                client.post(
                    replay_url, json={"evidence": models.dump(self.log)}
                ).content,
                page(self.data).encode(),
            )

    def test_dashboard(self):
        with tempfile.TemporaryDirectory() as home, sync_playwright() as pw:
            browser = pw.chromium.launch(
                executable_path=os.getenv("CHROMIUM_PATH") or None,
                args=["--disable-gpu"],
            )
            target = Path(home) / "report.html"
            data = deepcopy(self.data)
            data["rows"][0]["task"]["question"] = (
                "</script><img src=x onerror=alert(1)>"
            )
            target.write_text(page(data), encoding="utf8")
            tab = browser.new_page()
            errors = []
            tab.on("pageerror", lambda error: errors.append(str(error)))
            tab.goto(target.as_uri())
            self.assertEqual(tab.locator("#pick option").count(), 120)
            self.assertEqual(tab.locator("img").count(), 0)
            self.assertIn("</script>", tab.locator("#card").inner_text())
            for width in (360, 768, 1240):
                tab.set_viewport_size({"width": width, "height": 800})
                self.assertTrue(
                    tab.evaluate("document.documentElement.scrollWidth<=innerWidth")
                )
            tab.select_option("#route", "rollback")
            self.assertEqual(tab.locator("#pick option").count(), 30)
            self.assertEqual(tab.locator(".attempt").count(), 3)
            tab.fill("#search", "not found anywhere")
            self.assertTrue(tab.locator("#next").is_disabled())
            tab.click("#reset")
            tab.click("#next")
            self.assertEqual(tab.locator("#pick").input_value(), "N01b")
            self.assertEqual(errors, [])
            browser.close()

    def test_browser_and_previous_screen(self):
        with (
            tempfile.TemporaryDirectory() as home,
            TestClient(
                create_app(home), base_url=BASE, headers={"x-cc-studio": "1"}
            ) as client,
            patch.object(live, "published", return_value=self.data["summary"]),
            patch.object(models, "catalogue", return_value={}),
            patch.object(models, "request", side_effect=AssertionError),
            sync_playwright() as pw,
        ):

            def serve(route):
                req = route.request
                path = req.url[len(BASE) :]
                if (
                    req.method == "POST"
                    and path.endswith("study30/diagnose")
                    and req.post_data_json["mode"] == "revise"
                ):
                    r = next(x for x in self.data["rows"] if x["truth"] == "WEAK")
                    route.fulfill(
                        json={
                            **r,
                            "usage": {"calls": 24, "seconds": 1},
                            "selected": ARBITERS[0]["model"],
                        }
                    )
                    return
                result = client.request(
                    req.method,
                    path,
                    content=req.post_data,
                    headers={"content-type": "application/json"},
                )
                route.fulfill(
                    status=result.status_code,
                    body=result.content,
                    content_type=result.headers.get("content-type", "text/plain"),
                )

            browser = pw.chromium.launch(
                executable_path=os.getenv("CHROMIUM_PATH") or None,
                args=["--disable-gpu"],
            )
            tab = browser.new_page()
            tab.set_default_timeout(12000)
            errors = []
            tab.on("pageerror", lambda exc: errors.append(str(exc)))
            tab.route(BASE + "/**", serve)
            tab.goto(BASE)
            for version in ("29", "30"):
                tab.click("#special" + version)
                tab.wait_for_selector(
                    "#example" + version + " option:nth-child(121)", state="attached"
                )
                tab.click("#card" + version + " .primary")
                tab.wait_for_selector("#output" + version + " blockquote")
                self.assertTrue(tab.locator("#output" + version).inner_text().strip())
                tab.click("#clear" + version)
                self.assertFalse(tab.locator("#question" + version).input_value())
            chosen = next(x["code"] for x in self.data["rows"] if x["truth"] == "WEAK")
            tab.select_option("#example30", chosen)
            tab.select_option("#mode30", "revise")
            tab.click("#card30 .primary")
            tab.wait_for_selector("#output30 .info")
            self.assertIn("Спроба 2", tab.locator("#output30").inner_text())
            for width in (360, 768, 1280):
                tab.set_viewport_size({"width": width, "height": 850})
                self.assertTrue(
                    tab.evaluate("document.documentElement.scrollWidth<=innerWidth")
                )
            tab.fill("#why30", "Нове твердження")
            self.assertEqual(tab.locator("#output30").inner_text(), "")
            self.assertEqual(errors, [])
            browser.close()

    def test_published_aggregates(self):
        summary = live.published()
        self.assertEqual(summary["config"], config())
        self.assertEqual(set(summary["models"]), set(PROFILES))
        self.assertNotIn("records", summary)
        self.assertNotIn("rows", summary)
        for source in ("models", "stages"):
            for counter in ("input_tokens", "output_tokens", "calls", "retries"):
                self.assertEqual(
                    summary["usage"][counter],
                    sum(item[counter] for item in summary[source].values()),
                )
        for score in summary["scores"].values():
            c = score["confusion"]
            self.assertEqual(set(c), set(LABELS))
            self.assertTrue(all(sum(v.values()) == 30 for v in c.values()))
            self.assertEqual(score["exact"], sum(c[k].get(k, 0) for k in c))
            self.assertEqual(
                score["stopped"],
                90 - sum(v.get("OK", 0) for k, v in c.items() if k != "OK"),
            )
            self.assertEqual(score["diagnosed"], score["exact"] - c["OK"].get("OK", 0))
            self.assertEqual(score["false_holds"], 30 - c["OK"].get("OK", 0))
            self.assertEqual(
                score["accepted"],
                score["stopped"] >= 86
                and score["diagnosed"] >= 77
                and score["false_holds"] <= 3,
            )
        r = summary["repairs"]
        self.assertEqual(sum(r["routes"].values()), 120)
        self.assertEqual(sum(v["attempts"] for v in r["rounds"]), r["written"])
        self.assertEqual(
            sum(v["passed"] for v in r["rounds"]), r["routes"].get("candidate", 0)
        )
        self.assertEqual(
            sum(
                r[k] for k in ["controls_advanced", "advanced_right", "advanced_wrong"]
            ),
            r["routes"].get("candidate", 0),
        )
        if summary["fit"]["selected"] is None:
            self.assertEqual(r["routes"].get("candidate", 0), 0)
