"""Deterministic fixtures exercise wiring and invariants, never the measured journal."""
import csv
import json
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
from .server import create_app
from .study25.calls import token
from .study29.cases import LABELS, bank
from .study33 import diagnostic, live
from .study33.kit import page, write
from .study33.protocol import (
    LEAD, ROLES, ROSTER, SPECIALISTS, VERSION, assessment, base, config, decide,
    old, plan, prior, relation, specialist, whole_card,
)
from .study33.report import METHODS, replay
from .study33.run import Session, check_fit, execute
from .test_30 import BASE, fake, ideal

JUDGE = base.ARBITERS[0]["model"]


class Fixture(Session):
    """Use only inside tests. Production inference never sees the test labels."""
    def __init__(self):
        super().__init__(records={})
        self.labels = {r["code"]: r["truth"] for r in assessment()[1]}

    def ask(self, p, stage, r, k, query):
        if r["code"].startswith("R") and {"truth", "target"} & r.keys():
            raise AssertionError("Label leak")
        label = self.labels.get(r["code"], r.get("truth"))
        t = r["task"]
        good = ideal({"task": t, "truth": label})
        name = p["model"]
        right = "FIRST" if t["key"] == "A" else "SECOND"
        if stage == "calibrate":
            val = good[k]
        elif stage in ("qualify", "referee"):
            val = ("BOTH" if label == "AMBIGUOUS" else right) if k == "answers" else good["claim0"]
            if stage == "qualify" and k == "explanation" and p == SPECIALISTS[0]:
                val = "UNRELATED"
        elif stage in ("initial", "resolve"):
            val = good[k]
            if name == JUDGE and k == "claim0" and label == "WEAK":
                val = "TRUE"
        elif stage == "parts":
            val = "TRUE"
        elif stage == "topic":
            val = "OTHER" if label == "WEAK" else "TOPIC"
        elif stage == "pair":
            val = "SAME"  # Reproduce an overconfident similarity check.
        elif stage == "context":
            val = good["claim0"]
        elif stage.startswith("write"):
            val = {"sentence": "1"} if label != "AMBIGUOUS" else {
                "text": ("Інше " if t["lang"] == "uk" else "Other ") + stage[-1]
            }
        elif stage.startswith("screen"):
            val = "PLAUSIBLE"
        elif stage.startswith("source"):
            val = "REFUTED" if label == "AMBIGUOUS" else "SUPPORTED"
        elif stage.startswith("recheck"):
            val = ideal({"task": t, "truth": "OK"}).get(k, "TRUE")
        elif stage.startswith("full"):
            val = ("BAD_EXPLANATION" if label == "AMBIGUOUS" and stage == "full1"
                   and name == JUDGE else right)
        else:
            raise AssertionError(stage)
        unit = r["topic"] if stage in self.shared else r["code"]
        key = token(p, VERSION + "/" + stage, unit, k, query)
        record = fake(name, query, val)
        if self.records.setdefault(key, record) != record:
            raise AssertionError("Inconsistent test fixture")
        return super().ask(p, stage, r, k, query)


class ArbitrationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        session = Fixture()
        execute(session)
        cls.log = {"config": config(), "records": session.records}
        cls.data = replay(cls.log)

    def test_fresh_balanced_cases_and_retrieval(self):
        rows = self.data["rows"]
        previous = {r["task"]["question"] for group in (
            bank("calibration"), bank("assessment"), base.assessment(), old.assessment(),
            prior.assessment()) for r in group[1]}
        self.assertEqual(len({r["code"] for r in rows}), 120)
        self.assertEqual(Counter(r["position"] for r in rows), {1: 15, 2: 15, None: 90})
        self.assertEqual(Counter(r["task"]["key"] for r in rows), {"A": 60, "B": 60})
        self.assertEqual(Counter(r["task"]["lang"] for r in rows), {"uk": 60, "en": 60})
        for group in {r["topic"] for r in rows}:
            family = [r for r in rows if r["topic"] == group]
            self.assertCountEqual([r["truth"] for r in family], LABELS)
            control = next(r for r in family if r["truth"] == "OK")
            for r in family:
                self.assertNotIn(r["task"]["question"], previous)
                self.assertTrue(r["evidence"]["unique"])
                self.assertEqual(r["target"], r["evidence"]["title"])
                self.assertEqual(len(r["parts"]), 2)
                if r["position"]:
                    self.assertEqual([i + 1 for i, (x, y) in enumerate(zip(
                        r["parts"], control["parts"])) if x != y], [r["position"]])

    def test_numeric_units_and_equivalence(self):
        for a, b, expected in [
            ("11 l", "7 l", "distinct"), ("−2", "2", "distinct"),
            ("1,50", "1.5", "equal"), ("10%", "0.1", "unknown"),
            ("1 kg", "1000 g", "unknown"), ("03", "3", "unknown"),
            ("1:00", "60", "unknown"), ("2 m", "2 M", "unknown"),
            ("blue", "blue", "equal"), ("at noon", "at midday", "unknown"),
        ]:
            self.assertEqual(relation([a, b]), expected)
        r = assessment()[1][0]
        a = {"option0": "YES", "option1": "NO", "claim0": "TRUE"}
        t = {**r["task"], "key": "A", "options": ["11 l", "7 l"], "feedback": "An example."}
        x = plan(t, r["evidence"], a, a, "TOPIC", "SAME")
        self.assertEqual(decide(t, x), "OK")
        double = {**a, "option1": "YES"}
        self.assertEqual(decide(t, plan(t, r["evidence"], double, double, "TOPIC", "SAME")), "UNSURE")
        x = plan(t, r["evidence"], a, double, "TOPIC", "SAME")
        with self.assertRaises(ValueError):
            decide(t, x)
        x["referees"]["answers"] = {"value": "FIRST"}
        self.assertEqual(decide(t, x), "OK")
        x["conflicts"] = ["order"]
        self.assertEqual(decide(t, x), "FALSE")

    def test_independent_tasks_and_blind_prompts(self):
        fit = self.data["fit"]
        for role, model in zip(ROLES, SPECIALISTS, strict=True):
            self.assertEqual(fit["specialists"][role]["model"], model["model"])
        bad = deepcopy(fit)
        bad["specialists"]["answers"]["model"] = LEAD
        with self.assertRaises(ValueError):
            check_fit(bad, config())
        r = self.data["rows"][0]
        t, e = r["task"], r["evidence"]
        other = {**t, "key": "B" if t["key"] == "A" else "A"}
        self.assertEqual(whole_card(t, e), whole_card(other, e))
        for role in ROLES:
            self.assertEqual(specialist(role, t, e), specialist(role, other, e))
        q = specialist("answers", t, e)[0][0]["content"]
        self.assertNotIn(t["feedback"], q)
        self.assertNotIn(r["code"], q)
        t = {**t, "feedback": "Clear.", "key": "A"}
        a = {"option0": "YES", "option1": "NO", "claim0": "TRUE"}
        x = plan(t, e, a, {**a, "claim0": "FALSE"}, "TOPIC", "DIFFERENT")
        self.assertEqual(x["roles"], ["explanation"])
        x["referees"]["explanation"] = {"value": "UNRELATED"}
        self.assertEqual(decide(t, x), "UNSURE")
        x["referees"]["explanation"] = {"value": "FALSE"}
        self.assertEqual(decide(t, x), "FALSE")

    def test_calibration_validation(self):
        with patch.object(live, "load", return_value=self.data["summary"]):
            self.assertEqual(live.published()["fit"], self.data["fit"])
        for failure in ("over", "substitution"):
            broken = deepcopy(self.data["summary"])
            role = broken["fit"]["specialists"]["answers"]
            if failure == "over":
                role["scores"][role["model"]]["OK"] = 13
            else:
                role["model"] = SPECIALISTS[1]["model"]
            with patch.object(live, "load", return_value=broken), self.assertRaises(ValueError):
                live.published()

    def test_published_accounting(self):
        s = live.published()
        for method in METHODS:
            scores = s["scores"][method]
            self.assertEqual(sum(sum(v.values()) for v in scores["confusion"].values()), 120)
            self.assertEqual(scores["exact"], scores["diagnosed"] + 30 - scores["false_holds"])
            self.assertEqual(scores["exact"], sum(v[method] for v in s["language"].values()))
        usage = s["usage"]
        for k in ("calls", "input_tokens", "output_tokens"):
            for group in ("models", "stages"):
                self.assertEqual(usage[k], sum(v[k] for v in s[group].values()))
        repairs = s["repairs"]
        self.assertEqual(sum(repairs["routes"].values()), 120)
        self.assertEqual(set(repairs["full_votes"]), {LEAD, JUDGE})
        for votes in repairs["full_votes"].values():
            self.assertEqual(sum(votes.values()), repairs["full_checked"])
        self.assertEqual(sum(r["attempts"] for r in repairs["rounds"]), repairs["written"])
        self.assertEqual(repairs["auto_applied"], 0)

    def test_separate_diagnostic(self):
        class Constant(Session):
            def ask(self, p, stage, r, k, query):
                key = token(p, VERSION + "/" + stage, r["code"], k, query)
                self.records[key] = fake(p["model"], query, "BOTH")
                return super().ask(p, stage, r, k, query)

        session = Constant(records={})
        result = diagnostic.run(session)
        self.assertEqual(result["usage"]["calls"], 96)
        for judge in result["judges"].values():
            self.assertEqual((judge["exact"], judge["controls"]), (12, 0))
        self.assertEqual(result, diagnostic.run(Session(records=session.records)))
        session.records.popitem()
        with self.assertRaises(ValueError):
            diagnostic.run(Session(records=session.records))

    def test_full_veto_and_protected_fields(self):
        summary = self.data["summary"]
        self.assertEqual(set(summary["scores"]), set(METHODS))
        analysis = summary["arbitration"]["sensitivity"]
        self.assertEqual(analysis["answers"]["pivotal"], 0)
        self.assertEqual(analysis["explanation"], {
            "role_correct": 30, "pivotal": 30, "pivotal_exact": 30,
        })
        self.assertEqual(summary["repairs"]["full_veto"], 30)
        self.assertEqual(summary["repairs"]["auto_applied"], 0)
        for r in self.data["rows"]:
            if r["truth"] == "AMBIGUOUS":
                self.assertEqual(len(r["attempts"]), 2)
                self.assertFalse(r["attempts"][0]["passed"])
                self.assertTrue(r["attempts"][1]["passed"])
            for a in r["attempts"]:
                if a["votes"]:
                    self.assertEqual(set(a["full"]), {LEAD, JUDGE})
                if a["passed"]:
                    self.assertTrue(a["full_pass"])
                    self.assertTrue(a["double_ok"] and a["verified"])
                idx = int(r["task"]["key"] == "B")
                self.assertEqual(a["task"]["options"][idx], r["task"]["options"][idx])
                for field in ("key", "lang", "question"):
                    self.assertEqual(a["task"][field], r["task"][field])

    def test_journal_and_exports(self):
        key = next(iter(self.log["records"]))
        for mode in ("missing", "extra", "request", "profile"):
            bad = deepcopy(self.log)
            if mode == "missing":
                del bad["records"][key]
            elif mode == "extra":
                bad["records"]["unexpected"] = bad["records"][key]
            elif mode == "request":
                bad["records"][key]["stats"]["request_hash"] = "invalid"
            else:
                bad["config"]["limits"]["exact"] = 1
            with self.assertRaises(ValueError):
                replay(bad)
        with tempfile.TemporaryDirectory() as home:
            write(self.data, Path(home))
            queries = json.loads((Path(home) / "Requests.json").read_text(encoding="utf8"))
            self.assertEqual(queries.keys(), self.log["records"].keys())
            for key, query in queries.items():
                self.assertEqual(models.fingerprint(query), self.log["records"][key]["stats"]["request_hash"])
            for name, size in [("Calibration-48", 48), ("Paired-120", 120),
                               ("ResponseMap", len(self.data["links"]))]:
                with (Path(home) / (name+".csv")).open(encoding="utf-8-sig") as f:
                    self.assertEqual(len(list(csv.reader(f))), size + 1)
            self.assertEqual((Path(home) / "Review-33.html").read_text(encoding="utf8"), page(self.data))

    def test_api_replay_and_qualified_route(self):
        row = next(r for r in self.data["rows"] if r["truth"] == "AMBIGUOUS")
        sources = [s["text"] for s in assessment()[0]]
        card = {**row["task"], "sources": sources, "mode": "revise"}
        # Look up controlled answers by model AND request, including schema.
        records = {
            (v["stats"]["model"], v["stats"]["request_hash"]): v
            for v in self.log["records"].values()
        }

        def answer(name, messages, schema, *, compact):
            self.assertTrue(compact)
            v = records[name, models.fingerprint([messages, schema])]
            return v["raw"], v["stats"]

        with tempfile.TemporaryDirectory() as tmp, TestClient(
            create_app(tmp), base_url=BASE, headers={"x-cc-studio": "1"}
        ) as client, patch.object(live, "published", return_value=self.data["summary"]), patch.object(
            models, "identify", side_effect=ROSTER.__getitem__
        ), patch.object(models, "request", side_effect=answer) as calls:
            examples = client.get("/api/study33").json()["examples"]
            self.assertEqual(len(examples), 120)
            self.assertTrue(all(set(x) == {"code", "task"} for x in examples))
            api = "/api/study33/diagnose"
            self.assertEqual(client.post(api, json={**card, "truth": "WEAK"}).status_code, 422)
            self.assertFalse(client.post(api, json={**card, "sources": ["x", "x"]}).json()["evidence"]["unique"])
            self.assertEqual(client.post("/api/study33/replay", json={"evidence": "{}"}).status_code, 400)
            self.assertEqual(client.post("/api/study33/replay", json={
                "evidence": models.dump(self.log)
            }).content, page(self.data).encode("utf8"))
            calls.assert_not_called()
            response = client.post(api, json=card)
            self.assertEqual(response.status_code, 200, response.text[:300])
            out = response.json()
            self.assertEqual(out["route"], "candidate")
            self.assertEqual(out["decision"], row["decision"])
            self.assertEqual(out["usage"]["calls"], calls.call_count)
            self.assertNotIn("truth", out)
            self.assertEqual(client.get("/api/projects").json(), [])

    def test_browser_report_and_live_ui(self):
        errors = []
        with tempfile.TemporaryDirectory() as tmp, TestClient(
            create_app(tmp), base_url=BASE, headers={"x-cc-studio": "1"}
        ) as client, patch.object(live, "published", return_value=self.data["summary"]), patch.object(
            models, "catalogue", return_value={}
        ), patch.object(models, "request", side_effect=AssertionError), sync_playwright() as pw:
            def serve(route):
                req = route.request
                path = req.url[len(BASE):]
                if path.endswith("/study33/diagnose") and req.post_data_json["mode"] == "revise":
                    r = next(x for x in self.data["rows"] if x["truth"] == "AMBIGUOUS")
                    route.fulfill(json={**r, "usage": {"calls": 1, "seconds": 1}, "selected": JUDGE})
                    return
                response = client.request(req.method, path, content=req.post_data,
                                          headers={"content-type": "application/json"})
                route.fulfill(status=response.status_code, body=response.content,
                              content_type=response.headers.get("content-type", "text/plain"))

            browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH") or None,
                                         args=["--disable-gpu"])
            tab = browser.new_page()
            tab.set_default_timeout(15000)
            tab.on("pageerror", lambda e: errors.append(str(e)))

            def layouts():
                for w in (360, 768, 1280):
                    tab.set_viewport_size({"width": w, "height": 850})
                    self.assertTrue(tab.evaluate("document.documentElement.scrollWidth<=innerWidth"), w)

            data = deepcopy(self.data)
            data["rows"][0]["task"]["question"] = "</script><img src=x>"
            local = Path(tmp) / "report.html"
            local.write_text(page(data), encoding="utf8")
            tab.goto(local.as_uri())
            self.assertEqual(tab.locator("img").count(), 0)
            self.assertIn("</script>", tab.inner_text("#record"))
            self.assertEqual(tab.locator("#case option").count(), 120)
            tab.select_option("#subset", "veto")
            self.assertEqual(tab.locator("#case option").count(), 30)
            tab.click("#next")
            self.assertIn("Спроба 2", tab.inner_text("#record"))
            layouts()
            tab.select_option("#truth", "OK")
            self.assertTrue(tab.is_disabled("#next"))
            tab.click("#reset")
            self.assertEqual(tab.locator("#case option").count(), 120)
            tab.route("**/*", serve)
            tab.goto(BASE)
            tab.click("#special33")
            tab.wait_for_selector("#overview33 b")
            self.assertEqual(tab.locator("#example33 option").count(), 121)
            tab.click("#card33 button.primary")
            tab.wait_for_selector("#output33 blockquote")
            tab.select_option("#mode33", "revise")
            tab.click("#card33 button.primary")
            tab.wait_for_selector("#output33 .cols29")
            self.assertIn("Ціла картка", tab.inner_text("#output33"))
            explanation = tab.locator("#output33 > details").first
            explanation.locator("summary").click()
            self.assertIn("Ціле речення", explanation.inner_text())
            self.assertIn(JUDGE, explanation.inner_text())
            layouts()
            tab.click("#special32")
            self.assertTrue(tab.is_hidden("#pilot33"))
            self.assertFalse(errors, errors)
            browser.close()
