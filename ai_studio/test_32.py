"""Controlled responses for regression tests. Never used to collect study results."""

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
from .server import create_app
from .study25.calls import token
from .study29.cases import LABELS, bank
from .study32 import live
from .study32.kit import page, write
from .study32.protocol import (
    LEAD,
    ROSTER,
    VERSION,
    assessment,
    base,
    combine,
    config,
    conflict,
    context,
    examples,
    formula,
    old,
    plausible,
    probes,
    same,
    shape,
    topic,
    word_order,
)
from .study32.report import annotate, pair_sensitivity, replay
from .study32.run import Session, assess, execute, revise
from .test_30 import BASE, fake, ideal

JUDGE = base.ARBITERS[0]["model"]


def answer(name, stage, r, k):
    label = r.get("truth", "OK")
    good = ideal({**r, "truth": label})
    if stage == "calibrate":
        return good[k]
    if stage == "topic":
        return "OTHER" if label == "WEAK" else "TOPIC"
    if stage == "pair":
        return "SAME" if label == "AMBIGUOUS" else "DIFFERENT"
    if stage in ("initial", "parts", "context"):
        # Deliberately miss all changed negations and equations.
        if k.startswith("option"):
            return good[k]
        if label == "WEAK":
            return "UNRELATED" if stage == "initial" else "FALSE"
        if (
            label == "FALSE"
            and (int(r["topic"][1:]) - 1) % 15 >= 10
            and (stage == "initial" or int(k[-1]) == int(r["topic"][1:]) % 2)
        ):
            return "FALSE"
        return "TRUE"
    if stage.startswith("write"):
        if r["decision"] != "AMBIGUOUS":
            return {"sentence": "1"}
        return {
            "text": ("Заміна " if r["task"]["lang"] == "uk" else "Replacement ")
            + stage[-1]
        }
    if stage.startswith("recheck"):
        return ideal({**r, "truth": "OK"}).get(k, "TRUE")
    if stage.startswith("source"):
        return "REFUTED" if r["decision"] == "AMBIGUOUS" else "SUPPORTED"
    if stage.startswith("screen"):
        return "REJECT" if stage == "screen1" and name == JUDGE else "PLAUSIBLE"
    if stage == "contrast":
        return "REJECT" if r["code"].endswith("absurd") else "PLAUSIBLE"
    raise AssertionError(stage)


class Fixture(Session):
    def ask(self, p, stage, r, k, query):
        unit = r["topic"] if stage in self.shared else r["code"]
        key = token(p, VERSION + "/" + stage, unit, k, query)
        record = fake(p["model"], query, answer(p["model"], stage, r, k))
        if self.records.setdefault(key, record) != record:
            raise AssertionError("Inconsistent test fixture")
        return super().ask(p, stage, r, k, query)


class ContextTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        run = Fixture(records={})
        execute(run)
        cls.log = {"config": config(), "records": run.records}
        cls.data = replay(cls.log)

    def test_disjoint_balanced_bank(self):
        rows = self.data["rows"]
        previous = {
            r["task"]["question"]
            for r in [
                *old.assessment()[1],
                *base.assessment()[1],
                *bank("assessment")[1],
                *bank("calibration")[1],
            ]
        }
        self.assertEqual(len({r["code"] for r in rows}), 120)
        self.assertEqual(Counter(r["truth"] for r in rows), dict.fromkeys(LABELS, 30))
        self.assertEqual(Counter(r["position"] for r in rows), {None: 90, 1: 15, 2: 15})
        for group in ("uk", "en"):
            self.assertEqual(
                Counter(r["family"] for r in rows if r["task"]["lang"] == group),
                {"arithmetic": 20, "negation": 20, "other": 20},
            )
        for r in rows:
            self.assertNotIn(r["task"]["question"], previous)
            self.assertEqual(r["target"], r["evidence"]["title"])
            self.assertEqual(len(r["parts"]), 2)
            if r["position"]:
                control = next(
                    x for x in rows if x["topic"] == r["topic"] and x["truth"] == "OK"
                )
                self.assertEqual(
                    [i for i in (1, 2) if r["parts"][i - 1] != control["parts"][i - 1]],
                    [r["position"]],
                )
            self.assertEqual(
                any(r["review"]["conflicts"]),
                r["truth"] == "FALSE" and r["family"] != "other",
            )

    def test_no_key_or_label_or_peer_in_prompt(self):
        r = assessment()[1][0]
        t, e = r["task"], r["evidence"]
        alternate = {**t, "key": "B" if t["key"] == "A" else "A"}
        for method, args in [
            (topic, ()),
            (same, ()),
            (plausible, ("text",)),
            (context, ("part",)),
        ]:
            q = method(t, e, *args)
            self.assertEqual(q, method(alternate, e, *args))
            self.assertNotIn(r["code"], str(q))
            self.assertNotIn(JUDGE, str(q))
        self.assertIn(t["feedback"], str(context(t, e, "part")))
        self.assertNotIn(t["options"][0], str(plausible(t, e, "text")))
        for r in self.data["rows"]:
            self.assertEqual(r["review"]["off_topic"], r["truth"] == "WEAK")
            self.assertEqual(
                len(r["review"]["context"]), 0 if r["truth"] == "WEAK" else 2
            )

    def test_arithmetic_exact_rational_and_boundaries(self):
        e = {"text": "The rate is 24 ÷ 6 = 4."}
        for request, expected in [
            ("It is 6 / 24 = 4", "order"),
            ("24 × 6 = 144", "operator"),
            ("24 / 6 = 5", "value"),
            ("24 / 6 = 4", ""),
            ("8 / 2 = 5", ""),
            ("24.5 / 6 = 4", ""),
            ("24 / 6 = 4.9", ""),
            ("7 + 24 / 6 = 8", ""),
        ]:
            self.assertEqual(conflict(request, e), expected, request)
        self.assertEqual(conflict("3 * 8 = 24", {"text": "8 × 3 = 24."}), "")
        self.assertEqual(conflict("1 ÷ 3 = 0", {"text": "Ratio 1 ÷ 3 = 1."}), "value")
        self.assertEqual(
            conflict("7 / 0 = 0", {"text": "Ratio 7 / 0 = 1."}), "undefined"
        )
        self.assertIsNone(formula("2 + 3 = 5 and 6 + 3 = 9"))
        self.assertIsNone(formula("__import__('os')"))

    def test_negation_and_operand_order(self):
        self.assertEqual(
            conflict("The box is open", {"text": "The box is not open."}), "negation"
        )
        self.assertEqual(
            conflict("Стан не збережено", {"text": "Стан успішно збережено."}), ""
        )
        self.assertEqual(
            conflict("Вікно не має рамки", {"text": "Вікно має рамки."}), "negation"
        )
        self.assertEqual(
            word_order("subtract old from new"), word_order("new minus previous")
        )
        self.assertIsNone(word_order("new and old"))
        d = next(x for x in probes() if x["code"] == "P02d")
        self.assertEqual(
            conflict(old.atoms(d["task"]["feedback"])[0], d["evidence"]), "order"
        )

    def test_decision_precedence_and_abstention(self):
        t = {"key": "A"}
        both = {"option0": "YES", "option1": "NO", "claim0": "TRUE"}
        gate = {
            "context": {"claim0": "TRUE"},
            "off_topic": False,
            "pair": "DIFFERENT",
            "conflicts": [""],
        }
        self.assertEqual(combine(t, both, None, {}, gate), "UNSURE")
        self.assertEqual(combine(t, both, both, {}, gate), "OK")
        self.assertEqual(
            combine(t, both, both, {}, {**gate, "pair": "SAME"}), "AMBIGUOUS"
        )
        self.assertEqual(
            combine(t, both, both, {}, {**gate, "conflicts": ["negation"]}), "FALSE"
        )
        self.assertEqual(
            combine(t, both, both, {}, {**gate, "off_topic": True, "context": {}}),
            "WEAK",
        )
        other = {**both, "claim0": "FALSE"}
        self.assertEqual(
            combine(t, both, other, {}, {**gate, "context": {"claim0": "UNRELATED"}}),
            "UNSURE",
        )
        r = assessment()[1][0]
        session = Fixture(records={})
        with self.assertRaises(ValueError):
            assess(session, [r], LEAD, JUDGE, JUDGE)
        assess(session, [r], None, JUDGE, JUDGE)
        revise(session, [r], None)
        self.assertEqual((r["route"], r["attempts"]), ("hold", []))

    def test_exploratory_pair_check_cannot_change_the_route(self):
        r = deepcopy(next(x for x in self.data["rows"] if x["truth"] == "OK"))
        r["review"]["pair"] = "SAME"
        r["decision"] = "AMBIGUOUS"
        before = deepcopy(r)
        annotate(r, JUDGE)
        self.assertEqual(r["without_pair"], "OK")
        self.assertEqual(
            r, {**before, "without_pair": "OK", "without_rules": "AMBIGUOUS"}
        )
        self.assertEqual(
            pair_sensitivity([r]),
            {
                "changed": 1,
                "gained": 0,
                "lost": 1,
                "exact": 1,
                "stopped": 0,
                "false_holds": 0,
            },
        )

    def test_credibility_can_veto_two_ok_and_request_a_new_text(self):
        bad, near = examples()
        self.assertFalse(shape(bad["task"], bad["text"]))
        self.assertTrue(shape(near["task"], near["text"]))
        s = self.data["summary"]
        self.assertEqual(s["repairs"]["screen_veto"], 30)
        self.assertEqual(s["repairs"]["routes"], {"keep": 30, "candidate": 90})
        self.assertEqual(s["paired"]["difference"], 50)
        self.assertEqual(s["scores"]["without_rules"]["exact"], 100)
        self.assertEqual(s["scores"]["decision"]["exact"], 120)
        self.assertTrue(s["hypothesis"])
        for r in self.data["rows"]:
            if r["truth"] == "AMBIGUOUS":
                first, again = r["attempts"]
                self.assertTrue(
                    first["screen_veto"] and first["double_ok"] and first["verified"]
                )
                self.assertFalse(first["passed"])
                self.assertTrue(again["passed"] and again["credible"])
                self.assertNotEqual(again["text"], first["text"])
            t = r["task"]
            for a in r["attempts"]:
                k = int(t["key"] == "B")
                self.assertEqual(t["options"][k], a["task"]["options"][k])
                for key in ("question", "key", "lang"):
                    self.assertEqual(t[key], a["task"][key])

    def test_replay_contract(self):
        keys = self.log["records"]
        for kind in ("config", "extra", "missing", "binding", "model", "votes"):
            log = deepcopy(self.log)
            k = next(row[-1] for row in self.data["links"] if row[0] == "screen1")
            record = log["records"][k]
            if kind == "config":
                log["config"]["probes"] = "changed"
            if kind == "extra":
                log["records"]["other"] = record
            if kind == "missing":
                del log["records"][k]
            if kind == "binding":
                record["stats"]["request_hash"] = "bad"
            if kind == "model":
                record["stats"]["model"] = "other"
            if kind == "votes":
                record["raw"] = '"TRUE"'
            with self.assertRaises(ValueError):
                replay(log)
        s = self.data["summary"]
        self.assertEqual(s["usage"]["calls"], len(keys))
        self.assertEqual(s["assignments"], len(self.data["links"]))
        self.assertGreater(s["assignments"], len(keys))
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            write(self.data, path)
            self.assertEqual(
                (path / "Review-32.html").read_text(encoding="utf8"), page(self.data)
            )
            for stem, count in [
                ("Paired-120", 120),
                ("Calibration-48", 48),
                ("Attempts", 120),
                ("Regression-6", 6),
                ("Plausibility-2", 2),
                ("ResponseMap", s["assignments"]),
            ]:
                with (path / (stem + ".csv")).open(encoding="utf-8-sig") as f:
                    self.assertEqual(len(list(csv.DictReader(f))), count)

    def test_local_replay_and_single_case(self):
        sources, rows = assessment()
        r = next(r for r in rows if r["truth"] == "FALSE")
        request = {
            **r["task"],
            "sources": [e["text"] for e in sources],
            "mode": "revise",
        }
        records = {
            (v["stats"]["model"], v["stats"]["request_hash"]): v
            for v in self.log["records"].values()
        }

        def local(name, messages, schema, *, compact):
            v = records[name, models.fingerprint([messages, schema])]
            return v["raw"], v["stats"]

        with (
            tempfile.TemporaryDirectory() as tmp,
            TestClient(
                create_app(tmp), base_url=BASE, headers={"x-cc-studio": "1"}
            ) as client,
            patch.object(live, "published", return_value=self.data["summary"]),
            patch.object(models, "identify", side_effect=ROSTER.__getitem__) as ids,
            patch.object(models, "request", side_effect=local) as calls,
        ):
            path = "/api/study32/diagnose"
            self.assertEqual(
                client.post(path, json={**request, "truth": "OK"}).status_code, 422
            )
            self.assertEqual(
                client.post(
                    path, json=request, headers={"origin": "http://foreign"}
                ).status_code,
                403,
            )
            self.assertFalse(
                client.post(path, json={**request, "sources": ["same", "same"]}).json()[
                    "evidence"
                ]["unique"]
            )
            examples = client.get("/api/study32").json()["examples"]
            self.assertEqual(len(examples), 120)
            self.assertEqual(set(examples[0]), {"code", "task"})
            self.assertEqual(
                client.post("/api/study32/replay", json={"evidence": "{}"}).status_code,
                400,
            )
            self.assertEqual(
                client.post(
                    "/api/study32/replay", json={"evidence": models.dump(self.log)}
                ).content,
                page(self.data).encode(),
            )
            out = client.post(path, json={**request, "mode": "find"}).json()
            self.assertEqual(set(out), {"task", "evidence"})
            ids.assert_not_called()
            calls.assert_not_called()
            out = client.post(path, json=request).json()
            self.assertEqual(out["decision"], "FALSE")
            self.assertEqual(out["route"], "candidate")
            self.assertEqual(out["usage"]["calls"], calls.call_count)
            self.assertNotIn("truth", out)
            self.assertEqual(client.get("/api/projects").json(), [])

    def test_browser_dashboard_and_editor(self):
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
                    path.endswith("/study32/diagnose")
                    and req.post_data_json["mode"] == "revise"
                ):
                    r = next(x for x in self.data["rows"] if x["truth"] == "AMBIGUOUS")
                    route.fulfill(
                        json={
                            **r,
                            "usage": {"calls": 1, "seconds": 1},
                            "selected": JUDGE,
                        }
                    )
                else:
                    res = client.request(
                        req.method,
                        path,
                        content=req.post_data,
                        headers={"content-type": "application/json"},
                    )
                    route.fulfill(
                        status=res.status_code,
                        body=res.content,
                        content_type=res.headers.get("content-type", "text/plain"),
                    )

            browser = pw.chromium.launch(
                executable_path=os.getenv("CHROMIUM_PATH") or None,
                args=["--disable-gpu"],
            )
            tab = browser.new_page()
            tab.set_default_timeout(12000)
            errors = []
            tab.on("pageerror", lambda ex: errors.append(str(ex)))

            def responsive():
                for w in (360, 768, 1280):
                    tab.set_viewport_size({"width": w, "height": 850})
                    self.assertTrue(
                        tab.evaluate(
                            "document.documentElement.scrollWidth<=innerWidth"
                        ),
                        w,
                    )

            data = deepcopy(self.data)
            data["rows"][0]["task"]["question"] = "</script><img src=x>"
            path = Path(home) / "local.html"
            path.write_text(page(data), encoding="utf8")
            tab.goto(path.as_uri())
            self.assertEqual(tab.locator("img").count(), 0)
            self.assertIn("</script>", tab.locator("#card").inner_text())
            self.assertEqual(tab.locator("#pick option").count(), 120)
            self.assertEqual(tab.locator("#probes > details").count(), 6)
            for key, count in [
                ("topic", 30),
                ("rule", 20),
                ("arithmetic", 10),
                ("negation", 10),
                ("changed", 20),
                ("screen", 30),
            ]:
                tab.select_option("#diff", key)
                self.assertEqual(tab.locator("#pick option").count(), count)
            responsive()
            tab.fill("#search", "unknown_8899")
            self.assertTrue(tab.is_disabled("#next"))
            tab.click("#reset")
            tab.click("#next")
            self.assertEqual(tab.locator("#pick").input_value(), "Q01b")
            tab.route(BASE + "/**", serve)
            tab.goto(BASE)
            tab.click("#special32")
            tab.wait_for_selector("#example32 option:nth-child(121)", state="attached")
            tab.click("#card32 .primary")
            tab.wait_for_selector("#output32 blockquote")
            tab.select_option("#mode32", "revise")
            tab.click("#card32 .primary")
            tab.wait_for_selector("#output32 .info")
            self.assertIn("Спроба 2", tab.locator("#output32").inner_text())
            self.assertIn("правдоподібно", tab.locator("#output32").inner_text())
            responsive()
            tab.click("#clear32")
            self.assertFalse(tab.locator("#question32").input_value())
            tab.click("#special31")
            self.assertFalse(tab.is_visible("#pilot32"))
            self.assertEqual(errors, [])
            browser.close()

    def test_published_aggregates(self):
        s = live.published()
        self.assertEqual(s["config"], config())
        self.assertEqual(set(s["models"]), set(ROSTER))
        self.assertFalse(set(s) & {"records", "rows", "training", "links"})
        for section in ("models", "stages"):
            for key in ("calls", "input_tokens", "output_tokens", "retries"):
                self.assertEqual(
                    sum(x[key] for x in s[section].values()), s["usage"][key]
                )
        for name, sc in s["scores"].items():
            matrix = sc["confusion"]
            self.assertEqual(set(matrix), set(LABELS))
            self.assertTrue(all(sum(x.values()) == 30 for x in matrix.values()))
            self.assertEqual(sc["exact"], sum(matrix[k].get(k, 0) for k in matrix))
            self.assertEqual(sc["false_holds"], 30 - matrix["OK"].get("OK", 0))
            self.assertEqual(
                sc["stopped"],
                90 - sum(x.get("OK", 0) for k, x in matrix.items() if k != "OK"),
            )
            self.assertEqual(sc["diagnosed"], sc["exact"] - matrix["OK"].get("OK", 0))
            self.assertEqual(
                sc["accepted"],
                sc["stopped"] >= 86
                and sc["false_holds"] <= 3
                and sc["diagnosed"] >= 77,
            )
            self.assertEqual(sc["exact"], sum(v[name] for v in s["language"].values()))
            for kind in ("positions", "families"):
                self.assertEqual(
                    matrix["FALSE"].get("FALSE", 0),
                    sum(v[name] for v in s[kind].values()),
                )
            if name != "decision":
                loss = sum(
                    v["now_exact"] - v["lost_exact"]
                    for v in s["transitions"][name].values()
                )
                self.assertEqual(loss, s["scores"]["decision"]["exact"] - sc["exact"])
        self.assertEqual(
            s["paired"]["difference"],
            s["scores"]["decision"]["exact"] - s["scores"]["panel31"]["exact"],
        )
        self.assertEqual(sum(s["paired"][k] for k in ("more", "less", "same")), 30)
        self.assertEqual(len(s["probes"]), 6)
        alt = s["exploratory_without_pair"]
        self.assertEqual(
            alt["exact"] + alt["gained"] - alt["lost"], s["scores"]["decision"]["exact"]
        )
        self.assertLessEqual(alt["gained"] + alt["lost"], alt["changed"])
        r = s["repairs"]
        self.assertEqual(sum(r["routes"].values()), 120)
        self.assertEqual(
            sum(x["passed"] for x in r["rounds"]), r["routes"].get("candidate", 0)
        )
        self.assertEqual(sum(x["attempts"] for x in r["rounds"]), r["written"])
        self.assertEqual(sum(r["stops"].values()), r["routes"].get("rollback", 0))
        self.assertLessEqual(r["screen_veto"] + r["credible"], r["distractors"])
        self.assertEqual(
            r["veto_length_only"] + r["veto_judges_only"] + r["veto_both"],
            r["screen_veto"],
        )
        self.assertTrue(all(v <= r["screened"] for v in r["rejections"].values()))
        self.assertLessEqual(r["credible"], r["screened"])
        self.assertLessEqual(r["accepted_fields"].get("distractor", 0), r["credible"])
