"""Blind, task-specific arbitration. The intervention ledger is never a vote."""
import re
from decimal import Decimal
from pathlib import Path

from .. import models
from ..study29.cases import bank, make_bank
from ..study29.protocol import request
from ..study32 import protocol as prior

HERE = Path(__file__).parent
VERSION = "cc.study/3.3.0"
base, old = prior.base, prior.old
LEAD, AUTHOR, ROSTER = prior.LEAD, prior.AUTHOR, prior.ROSTER
# Different weights from both initial reviewers. No arbiter judges any revision.
SPECIALISTS = (base.ARBITERS[1], AUTHOR)
LIMITS = {"exact": 108, "stopped": 88, "false_holds": 2}
ROLES = ("answers", "explanation")


def assessment():
    return make_bank(HERE / "assessment.txt", 30, 3301, "R")


def config():
    cfg = prior.config()
    return {
        "version": VERSION, "sampling": base.SAMPLING,
        "profiles": list(ROSTER.values()), "limits": LIMITS,
        "calibration": models.fingerprint(bank("calibration")),
        "assessment": models.fingerprint(assessment()),
        "baseline": cfg["baseline"], "reference30": cfg["reference30"],
        "rounds": prior.LIMIT, "bootstrap": [3301, 10000],
    }


def specialist(role, task, ref):
    prefix = f"Use only this rule: {ref['text']}\nQuestion: {task['question']}\n"
    if role == "answers":
        a, b = task["options"]
        return request(
            prefix + f"First answer: {a}\nSecond answer: {b}\n"
            "Which answers independently satisfy the rule? Accept equivalent wording. "
            "Reject a changed number, unit, negation or relation. BOTH if both are correct.",
            models.choice(["FIRST", "SECOND", "BOTH", "NEITHER"]),
        )
    if role != "explanation":
        raise ValueError("Unknown referee task")
    return request(
        prefix + f"Explanation: {task['feedback']}\n"
        "Check the entire explanation, including the second clause. "
        "UNRELATED for a different topic. FALSE for any contradiction including "
        "negation, wrong arithmetic or inverted order. TRUE if supported.",
        models.choice(["TRUE", "FALSE", "UNRELATED"]),
    )


def eligible_cases(role, row):
    # One independent observation per distinct calibration input in this role.
    return row["truth"] in (("OK", "AMBIGUOUS") if role == "answers"
                            else ("OK", "FALSE", "WEAK"))


def select(training):
    """Use the separate calibration labels only. Prefer the smaller model on a tie."""
    result = {}
    for role in ROLES:
        scores = {}
        for profile in SPECIALISTS:
            name = profile["model"]
            hits = {}
            for r in training:
                if not eligible_cases(role, r):
                    continue
                label = r["truth"]
                if role == "answers":
                    expected = ("BOTH" if label == "AMBIGUOUS" else
                                {"A": "FIRST", "B": "SECOND"}[r["task"]["key"]])
                else:
                    expected = {"OK": "TRUE", "FALSE": "FALSE", "WEAK": "UNRELATED"}[label]
                hits[label] = hits.get(label, 0) + int(r["blind"][name][role] == expected)
            scores[name] = hits
        result[role] = {
            "scores": scores,
            "model": max(scores, key=lambda n: (sum(scores[n].values()), min(scores[n].values()))),
        }
    return result


# Compare only simple scalar answers in the *same* unit. Do not confuse signs,
# codes, ranges, clock times or different units. No inferred unit conversion.
QUANTITY = re.compile(r"([+−-]?(?:0|[1-9][0-9]{0,11})(?:[.,][0-9]{1,2})?)(?:\s+([^\W\d_]+)|(%))?")


def relation(options):
    a, b = (" ".join(v.split()) for v in options)
    if a == b:
        return "equal"
    x, y = QUANTITY.fullmatch(a), QUANTITY.fullmatch(b)
    if not x or not y or x.groups()[1:] != y.groups()[1:]:
        return "unknown"
    def number(m):
        return Decimal(m[1].replace("−", "-").replace(",", "."))
    return "equal" if number(x) == number(y) else "distinct"


def plan(task, ref, left, right, topic, pair):
    """Return requests before any arbitration. All rules can run on a single card."""
    numeric = relation(task["options"])
    conflicts = [prior.conflict(part, ref) for part in old.atoms(task["feedback"])]
    options = [[v["option0"], v["option1"]] for v in (left, right)]
    grades = [prior.summary_grade(v) for v in (left, right)]
    roles = []
    if options[0] != options[1] or (
        numeric == "unknown" and pair == "SAME" and options[0].count("YES") == 1
    ):
        roles.append("answers")
    if not any(conflicts) and (grades[0] != grades[1] or
                               (topic == "OTHER" and grades[0] != "UNRELATED")):
        roles.append("explanation")
    return {"relation": numeric, "conflicts": conflicts, "options": options,
            "grades": grades, "roles": roles, "referees": {}}


def majority(votes):
    return next((v for v in votes if votes.count(v) >= 2), None)


def decide(task, audit):
    """At most one vote per independent set of weights, never an extra vote for SAME."""
    if set(audit["roles"]) != set(audit["referees"]):
        raise ValueError("Missing or unexpected independent decision")
    options = list(audit["options"])
    grades = list(audit["grades"])
    for role, entry in audit["referees"].items():
        answer = entry["value"]
        if role == "answers":
            options.append({"FIRST": ["YES", "NO"], "SECOND": ["NO", "YES"],
                            "BOTH": ["YES", "YES"], "NEITHER": ["NO", "NO"]}[answer])
        else:
            grades.append(answer)
    k = int(task["key"] == "B")
    if majority([v[k] for v in options]) != "YES":
        return "UNSURE"
    if any(audit["conflicts"]):
        return "FALSE"
    if audit["relation"] == "equal":
        return "AMBIGUOUS"
    if majority([v[1-k] for v in options]) == "YES":
        return "UNSURE" if audit["relation"] == "distinct" else "AMBIGUOUS"
    verdict = majority(grades)
    return {"TRUE": "OK", "FALSE": "FALSE", "UNRELATED": "WEAK"}.get(verdict, "UNSURE")


def whole_card(t, e):
    """Fresh end-to-end check. No edit field, old feedback, key or previous verdict."""
    return request(
        f"Rule: {e['text']}\nQuestion: {t['question']}\nFirst answer: {t['options'][0]}\n"
        f"Second answer: {t['options'][1]}\nExplanation: {t['feedback']}\n"
        "Audit the whole card. If the explanation is off topic, unsupported, or has any "
        "false claim, return BAD_EXPLANATION. Otherwise select every correct answer, "
        "including paraphrases. BOTH if both work. NEITHER if neither works.",
        models.choice(["FIRST", "SECOND", "BOTH", "NEITHER", "BAD_EXPLANATION"]),
    )


def finish(row, judge):
    """Preserve all 3.2 vetoes. The full-card gate can only reject, never approve."""
    prior.finish(row, judge)
    a = row["attempts"][-1]
    if not a["votes"]:
        return
    required = {"A": "FIRST", "B": "SECOND"}[row["task"]["key"]]
    a["full_pass"] = all(a["full"][name] == required for name in (LEAD, judge))
    if a["full_pass"]:
        return
    a["reason"] = ", ".join(filter(None, (a["reason"], "full card")))
    if a["passed"]:
        a["passed"] = False
        if len(row["attempts"]) >= prior.LIMIT:
            a["stop"] = "limit"
        elif a["field"] == "feedback" and not old.available(row["task"], row["evidence"], row["attempts"]):
            a["stop"] = "exhausted"
        else:
            a["stop"] = ""
