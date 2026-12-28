"""Isolated test fixtures. No Ollama inference or measured responses are used here."""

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
from .study31 import live
from .study31.kit import page, write
from .study31.protocol import (
    LEAD,
    ROSTER,
    VERSION,
    arbitrate,
    assessment,
    atoms,
    available,
    base,
    certify,
    config,
    decision,
    edit_request,
    finish,
    probe_atoms,
    proposal,
    reconsider,
    regression,
    route,
    source_query,
)
from .study31.report import replay
from .study31.run import Session, execute, initial, revise
from .test_30 import BASE, fake, ideal

JUDGE = base.ARBITERS[0]["model"]


def response(profile, stage, row, slot):
    if stage.startswith("challenge"):
        # A model can approve a known false paraphrase even after a split.
        if slot == "audit":
            return "SUPPORTED"
        return ideal({**row, "truth": "OK"}).get(slot, "TRUE")
    t = row["task"]
    if stage.startswith("write"):
        if row["decision"] == "AMBIGUOUS":
            return {
                "text": "Тестова заміна" if t["lang"] == "uk" else "Dummy wrong answer"
            }
        return {"sentence": "1"}
    if stage.startswith("recheck"):
        return ideal({**row, "truth": "OK"}).get(slot, "TRUE")
    if stage.startswith("source"):
        if row["truth"] == "AMBIGUOUS":
            return "UNKNOWN"
        if row["truth"] == "WEAK" and stage == "source1":
            return "REFUTED"
        return "SUPPORTED"
    if stage == "parts":
        if row["truth"] == "WEAK":
            return "UNRELATED"
        if row["truth"] == "FALSE" and int(slot[-1]) == int(row["topic"][1:]) % 2:
            return "FALSE"
        if row["topic"] == "P01" and slot == "claim0" and profile["model"] == JUDGE:
            return "FALSE"
        return "TRUE"
    if stage == "resolve":
        return "TRUE"
    return ideal(row)[slot]


class Fixture(Session):
    def ask(self, p, stage, row, slot, query):
        unit = row["topic"] if stage in self.shared else row["code"]
        k = token(p, VERSION + "/" + stage, unit, slot, query)
        entry = fake(p["model"], query, response(p, stage, row, slot))
        if self.records.setdefault(k, entry) != entry:
            raise AssertionError("Fixture reused dissimilar prompts")
        return super().ask(p, stage, row, slot, query)


class GroundedTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        s = Fixture(records={})
        execute(s)
        cls.log = {"config": config(), "records": s.records}
        cls.data = replay(cls.log)

    def test_bank_and_positions(self):
        previous = {
            r["task"]["question"]
            for r in [
                *base.assessment()[1],
                *bank("calibration")[1],
                *bank("assessment")[1],
            ]
        }
        rows = self.data["rows"]
        self.assertEqual(len({r["code"] for r in rows}), 120)
        self.assertEqual(Counter(r["truth"] for r in rows), {k: 30 for k in LABELS})
        self.assertEqual(Counter(r["position"] for r in rows), {None: 90, 1: 15, 2: 15})
        self.assertEqual(Counter(r["task"]["lang"] for r in rows), {"uk": 60, "en": 60})
        self.assertEqual(Counter(r["task"]["key"] for r in rows), {"A": 60, "B": 60})
        for r in rows:
            self.assertNotIn(r["task"]["question"], previous)
            self.assertEqual(r["evidence"]["title"], r["target"])
            self.assertTrue(r["evidence"]["unique"])
            self.assertEqual(len(r["parts"]), 2)
            self.assertEqual(len(base.claims(r["task"]["feedback"])), 1)
        self.assertEqual(next(r["position"] for r in rows if r["code"] == "P02d"), 1)

    def test_clauses_and_independent_questions(self):
        self.assertEqual(
            atoms("Код збережено, бо папка існує. Звіт відсутній."),
            ["Код збережено", "папка існує.", "Звіт відсутній."],
        )
        self.assertEqual(
            atoms("Use red, green or blue, but avoid pink."),
            ["Use red, green or blue", "avoid pink."],
        )
        with self.assertRaises(ValueError):
            atoms(", and ".join(["X"] * 11))
        r = regression()[0]
        t, e = r["task"], r["evidence"]
        q = dict(probe_atoms(t, e))
        self.assertEqual(set(q), {"claim0", "claim1"})
        self.assertNotIn("з збереженого.", str(q["claim0"]))
        self.assertIn("з збереженого.", str(q["claim1"]))
        other = {
            **t,
            "key": "A" if t["key"] == "B" else "B",
            "options": ["private1", "private2"],
        }
        self.assertEqual(q, dict(probe_atoms(other, e)))
        self.assertEqual(reconsider(t, e, "claim1"), reconsider(other, e, "claim1"))
        check = source_query(t, e, "feedback", "Example")
        self.assertEqual(check, source_query(other, e, "feedback", "Example"))
        self.assertNotIn(r["code"], str(check))

    def test_disputes_conservative_and_no_judge(self):
        r = next(r for r in self.data["rows"] if r["code"] == "P01c")
        t = r["task"]
        a, b = r["votes"][LEAD], r["votes"][JUDGE]
        self.assertEqual(r["checks"], {"claim0": "TRUE"})
        self.assertEqual(arbitrate(t, a, b, r["checks"]), "OK")
        self.assertEqual(arbitrate(t, a, b, {"claim0": "FALSE"}), "FALSE")
        self.assertEqual(arbitrate(t, a, b, {"claim0": "UNRELATED"}), "UNSURE")
        self.assertEqual(arbitrate(t, a, None, {}), "UNSURE")
        self.assertEqual(decision(t, {**a, "claim1": "FALSE"}), "FALSE")
        item = assessment()[1][0]
        s = Fixture(records={})
        for name in (LEAD, base.WRITER["model"]):
            with self.assertRaises(ValueError):
                initial(s, [item], name, JUDGE)
        initial(s, [item], None, JUDGE)
        revise(s, [item], None)
        self.assertEqual((item["route"], item["attempts"]), ("hold", []))

    def test_anchor_and_independent_veto(self):
        bad, good = self.data["challenge"]
        for r in (bad, good):
            self.assertEqual(set(r["after"].values()), {"OK"})
            self.assertEqual(r["audit"], "SUPPORTED")
        self.assertFalse(bad["passed"])
        self.assertTrue(good["passed"])
        ref = good["evidence"]
        self.assertFalse(certify(ref, "feedback", good["task"]["feedback"], "UNKNOWN"))
        self.assertTrue(certify(ref, "distractor", "x", "REFUTED"))
        self.assertFalse(certify(ref, "distractor", "x", "SUPPORTED"))
        self.assertFalse(certify(ref, "distractor", "x", "UNKNOWN"))
        self.assertEqual(self.data["summary"]["repairs"]["extra_veto"], 60)

    def test_stop_and_immutability(self):
        for r in self.data["rows"]:
            expected = {
                "OK": ("keep", 0),
                "FALSE": ("candidate", 1),
                "WEAK": ("candidate", 2),
                "AMBIGUOUS": ("rollback", 2),
            }
            self.assertEqual((r["route"], len(r["attempts"])), expected[r["truth"]])
            t = r["task"]
            k = int(t["key"] == "B")
            for a in r["attempts"]:
                self.assertEqual(a["task"]["options"][k], t["options"][k])
                for key in ("key", "question", "lang"):
                    self.assertEqual(a["task"][key], t[key])
                if a["passed"]:
                    self.assertTrue(a["verified"] and a["double_ok"])
            if r["truth"] == "AMBIGUOUS":
                self.assertEqual(r["attempts"][-1]["stop"], "cycle")
            with self.assertRaises(ValueError):
                edit_request(r)
        r = deepcopy(next(r for r in self.data["rows"] if r["truth"] == "WEAK"))
        r["attempts"][-1]["audit"] = "UNKNOWN"
        finish(r, JUDGE)
        self.assertEqual(r["attempts"][-1]["stop"], "exhausted")
        self.assertFalse(available(r["task"], r["evidence"], r["attempts"]))
        r["attempts"].pop()
        a = r["attempts"][0]
        a["votes"][JUDGE]["option" + str(int(r["task"]["key"] == "B"))] = "NO"
        finish(r, JUDGE)
        self.assertEqual(a["stop"], "protected")
        self.assertEqual(route(r), "rollback")
        self.assertEqual(self.data["summary"]["repairs"]["unused_slots"], 30)

    def test_hard_limit_and_no_quotes(self):
        r = deepcopy(next(r for r in self.data["rows"] if r["truth"] == "AMBIGUOUS"))
        r["attempts"] = []
        for i in range(3):
            self.assertEqual(route(r), "retry")
            a = proposal(r, {"text": "<invalid>"})
            r["attempts"].append(a)
            finish(r, JUDGE)
        self.assertEqual(a["stop"], "limit")
        self.assertEqual(route(r), "rollback")
        with self.assertRaises(ValueError):
            edit_request(r)
        r.update(
            decision="FALSE", attempts=[], evidence={"text": r["task"]["feedback"]}
        )
        self.assertEqual(route(r), "hold")

    def test_strict_replay_and_exports(self):
        for kind in ("config", "missing", "extra", "binding", "tokens", "verdict"):
            log = deepcopy(self.log)
            key = next(v[-1] for v in self.data["links"] if v[0] == "source1")
            target = log["records"][key]
            if kind == "config":
                log["config"]["rounds"] = 4
            elif kind == "missing":
                log["records"].pop(key)
            elif kind == "extra":
                log["records"]["unexpected"] = target
            elif kind == "binding":
                target["stats"]["request_hash"] = "unrelated"
            elif kind == "tokens":
                target["stats"]["input_tokens"] = True
            else:
                target["raw"] = '"YES"'
            with self.assertRaises(ValueError):
                replay(log)
        with tempfile.TemporaryDirectory() as temp:
            write(self.data, Path(temp))
            for name, count in [
                ("Calibration-48", 48),
                ("Paired-120", 120),
                ("Attempts", 150),
                ("N01a", 2),
                ("ResponseMap", len(self.data["links"])),
            ]:
                with (Path(temp) / (name + ".csv")).open(
                    encoding="utf-8-sig"
                ) as stream:
                    self.assertEqual(len(list(csv.DictReader(stream))), count)

    def test_transitions_distinguish_new_holds_from_old_ones(self):
        from .study31.report import changes

        rows = [
            {"truth": "OK", "primary": a, "decision": b}
            for a, b in [
                ("OK", "FALSE"),
                ("UNSURE", "OK"),
                ("UNSURE", "FALSE"),
                ("OK", "OK"),
            ]
        ]
        self.assertEqual(
            changes(rows, "primary")["OK"],
            {"now_clear": 1, "now_stopped": 1, "now_exact": 1, "lost_exact": 1},
        )

    def test_card_api_replay_and_project_isolation(self):
        sources, rows = assessment()
        r = next(r for r in rows if r["truth"] == "FALSE")
        request = {
            **r["task"],
            "sources": [v["text"] for v in sources],
            "mode": "revise",
        }
        lookup = {
            (v["stats"]["model"], v["stats"]["request_hash"]): v
            for v in self.log["records"].values()
        }

        def answer(name, messages, schema, *, compact):
            entry = lookup[name, models.fingerprint([messages, schema])]
            return entry["raw"], entry["stats"]

        with (
            tempfile.TemporaryDirectory() as tmp,
            TestClient(
                create_app(tmp), base_url=BASE, headers={"x-cc-studio": "1"}
            ) as client,
            patch.object(live, "published", return_value=self.data["summary"]),
            patch.object(models, "identify", side_effect=ROSTER.__getitem__) as ids,
            patch.object(models, "request", side_effect=answer) as calls,
        ):
            url = "/api/study31/diagnose"
            overview = client.get("/api/study31").json()
            self.assertEqual(len(overview["examples"]), 120)
            self.assertEqual(set(overview["examples"][0]), {"code", "task"})
            self.assertEqual(
                client.post(url, json={**request, "truth": "OK"}).status_code, 422
            )
            self.assertEqual(
                client.post(
                    url, json=request, headers={"origin": "http://foreign"}
                ).status_code,
                403,
            )
            self.assertFalse(
                client.post(url, json={**request, "sources": ["same", "same"]}).json()[
                    "evidence"
                ]["unique"]
            )
            self.assertIn(
                "evidence", client.post(url, json={**request, "mode": "find"}).json()
            )
            self.assertEqual(
                client.post("/api/study31/replay", json={"evidence": "{}"}).status_code,
                400,
            )
            self.assertEqual(
                client.post(
                    "/api/study31/replay", json={"evidence": models.dump(self.log)}
                ).content,
                page(self.data).encode(),
            )
            calls.assert_not_called()
            ids.assert_not_called()
            outcome = client.post(url, json=request).json()
            self.assertEqual(outcome["usage"]["calls"], calls.call_count)
            self.assertEqual(outcome["route"], "candidate")
            self.assertTrue(outcome["attempts"][0]["verified"])
            self.assertNotIn("truth", outcome)
            ids.side_effect = None
            ids.return_value = {}
            self.assertEqual(client.post(url, json=request).status_code, 400)
            self.assertEqual(client.get("/api/projects").json(), [])

    def test_browser_offline_and_studio(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            TestClient(
                create_app(tmp), base_url=BASE, headers={"x-cc-studio": "1"}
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
                    path.endswith("study31/diagnose")
                    and req.post_data_json["mode"] == "revise"
                ):
                    r = next(x for x in self.data["rows"] if x["truth"] == "WEAK")
                    route.fulfill(
                        json={
                            **r,
                            "usage": {"calls": 25, "seconds": 1},
                            "selected": JUDGE,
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
            errors = []
            tab.on("pageerror", lambda e: errors.append(str(e)))
            tab.set_default_timeout(10000)

            def responsive():
                for width in (360, 768, 1260):
                    tab.set_viewport_size({"width": width, "height": 850})
                    self.assertTrue(
                        tab.evaluate(
                            "document.documentElement.scrollWidth<=innerWidth"
                        ),
                        width,
                    )

            path = Path(tmp) / "report.html"
            data = deepcopy(self.data)
            data["rows"][0]["task"]["question"] = "</script><img src=x>"
            path.write_text(page(data), encoding="utf8")
            tab.goto(path.as_uri())
            self.assertEqual(tab.locator("#pick option").count(), 120)
            self.assertEqual(tab.locator("#challenge .block").count(), 2)
            self.assertEqual(tab.locator("img").count(), 0)
            self.assertIn("</script>", tab.locator("#card").inner_text())
            responsive()
            for filter_, count in [
                ("first", 15),
                ("last", 15),
                ("early", 30),
                ("veto", 60),
            ]:
                tab.select_option("#diff", filter_)
                self.assertEqual(tab.locator("#pick option").count(), count)
            tab.fill("#search", "no_such_card_8be1")
            self.assertTrue(tab.is_disabled("#next"))
            tab.click("#reset")
            tab.click("#next")
            self.assertEqual(tab.locator("#pick").input_value(), "P01b")
            tab.route(BASE + "/**", serve)
            tab.goto(BASE)
            tab.click("#special31")
            tab.wait_for_selector("#example31 option:nth-child(121)", state="attached")
            tab.click("#card31 .primary")
            tab.wait_for_selector("#output31 blockquote")
            tab.select_option("#mode31", "revise")
            tab.click("#card31 .primary")
            tab.wait_for_selector("#output31 .info")
            self.assertIn("Спроба 2", tab.locator("#output31").inner_text())
            self.assertIn("спростовано", tab.locator("#output31").inner_text())
            responsive()
            tab.click("#clear31")
            self.assertFalse(tab.locator("#question31").input_value())
            tab.click("#special30")
            self.assertFalse(tab.is_visible("#pilot31"))
            self.assertEqual(errors, [])
            browser.close()

    def test_published_totals_and_protocol(self):
        s = live.published()
        self.assertNotIn("records", s)
        self.assertNotIn("rows", s)
        self.assertEqual(set(s["models"]), set(ROSTER))
        self.assertEqual(s["config"], config())
        self.assertEqual(s["retrieved"], 30)
        for axis in ("models", "stages"):
            for stat in ("calls", "retries", "input_tokens", "output_tokens"):
                self.assertEqual(
                    s["usage"][stat], sum(v[stat] for v in s[axis].values())
                )
        for name, m in s["scores"].items():
            c = m["confusion"]
            self.assertEqual(set(c), set(LABELS))
            self.assertTrue(all(sum(v.values()) == 30 for v in c.values()))
            self.assertEqual(
                m["stopped"],
                90 - sum(v.get("OK", 0) for k, v in c.items() if k != "OK"),
            )
            self.assertEqual(m["false_holds"], 30 - c["OK"].get("OK", 0))
            self.assertEqual(m["exact"], sum(c[k].get(k, 0) for k in c))
            self.assertEqual(m["diagnosed"], m["exact"] - c["OK"].get("OK", 0))
            self.assertEqual(
                m["accepted"],
                m["stopped"] >= 86 and m["false_holds"] <= 3 and m["diagnosed"] >= 77,
            )
            self.assertEqual(m["exact"], sum(x[name] for x in s["language"].values()))
            self.assertEqual(
                c["FALSE"].get("FALSE", 0),
                sum(x[name] for x in s["positions"].values()),
            )
        final = s["scores"]["decision"]
        for stage, transition in s["transitions"].items():
            delta = sum(v["now_exact"] - v["lost_exact"] for v in transition.values())
            self.assertEqual(final["exact"] - s["scores"][stage]["exact"], delta)
            self.assertEqual(
                final["false_holds"] - s["scores"][stage]["false_holds"],
                transition["OK"]["now_stopped"] - transition["OK"]["now_clear"],
            )
        self.assertEqual(
            s["paired"]["difference"],
            final["exact"] - s["scores"]["baseline_panel"]["exact"],
        )
        r = s["repairs"]
        self.assertEqual(sum(r["routes"].values()), 120)
        self.assertEqual(sum(x["attempts"] for x in r["rounds"]), r["written"])
        self.assertEqual(
            sum(x["passed"] for x in r["rounds"]), r["routes"].get("candidate", 0)
        )
        self.assertEqual(sum(r["stops"].values()), r["routes"].get("rollback", 0))
        self.assertLessEqual(r["early"], r["unused_slots"])
        self.assertLessEqual(r["unused_slots"], 2 * r["early"])
        self.assertFalse(s["challenge"]["N01a-bad"]["passed"])
