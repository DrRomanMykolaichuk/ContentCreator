"""Fixed decisions for 3.0. Labels are only available to fit() and reporting."""

import re
from pathlib import Path

from .. import models
from ..study25.calls import SAMPLING
from ..study29 import protocol as old
from ..study29.cases import bank, make_bank
from ..study29.live import published

HERE = Path(__file__).parent
VERSION = "cc.study/3.0.0"
PRIMARY, WRITER = old.FIRST, old.AUTHOR
ARBITERS = (old.SECOND, old.CHECKER)
PROFILES = {p["model"]: p for p in (PRIMARY, *ARBITERS, WRITER)}
LIMITS = {"unique": 10, "double": 9, "claims": 24, "stop": 86, "false": 3, "exact": 77}
MAX_ROUNDS = 3
EDITABLE = ("AMBIGUOUS", "FALSE", "WEAK")


def assessment():
    return make_bank(HERE / "assessment.txt", 30, 3001, "N")


def config():
    previous = published()
    if set(previous["fit"]["selected"].values()) != {PRIMARY["model"]}:
        raise ValueError("Unexpected 2.9 profile")
    return {
        "version": VERSION,
        "sampling": SAMPLING,
        "profiles": list(PROFILES.values()),
        "baseline": previous["fit"]["selected"],
        "limits": LIMITS,
        "rounds": MAX_ROUNDS,
        "calibration": previous["config"]["calibration"],
        "assessment": models.fingerprint(assessment()),
    }


def claims(feedback):
    # Sentence units, not an assertion that all compound clauses were decomposed.
    parts = [
        p.strip() for p in re.split(r"(?<=[.!?;])\s+|[\r\n]+", feedback) if p.strip()
    ]
    if not 1 <= len(parts) <= 6:
        raise ValueError("Потрібно від одного до шести тверджень.")
    return parts


def questions(task, ref):
    """No letter, peer text, answer key or prior judgement is visible to a reviewer."""
    for i, answer in enumerate(task["options"]):
        yield (
            f"option{i}",
            old.request(
                f"Rule: {ref['text']}\nQuestion: {task['question']}\nProposed answer: {answer}\n"
                "Is this answer correct under the rule? Accept paraphrases. Answer YES or NO.",
                models.choice(["YES", "NO"]),
            ),
        )
    for i, claim in enumerate(claims(task["feedback"])):
        yield (
            f"claim{i}",
            old.request(
                "Fact check one statement against the source. Classify its meaning. "
                "TRUE = supported, including paraphrases. FALSE = conflicts with the source, "
                "including a reversed condition or a forbidden action. UNRELATED = a different topic or no evidence. "
                "Example: source 'Keep only red cards', statement 'Blue cards must be kept' => FALSE.\n"
                f"Source: {ref['text']}\nStatement: {claim}\nVerdict:",
                models.choice(["TRUE", "FALSE", "UNRELATED"]),
            ),
        )


def review(task, votes):
    key = int(task["key"] == "B")
    correct, other = [votes[f"option{i}"] == "YES" for i in (key, 1 - key)]
    findings = [votes[f"claim{i}"] for i in range(len(claims(task["feedback"])))]
    if correct and other:
        return "AMBIGUOUS"
    if not correct:
        return "UNSURE"
    if "FALSE" in findings:
        return "FALSE"
    if "UNRELATED" in findings:
        return "WEAK"
    return "OK"


def fit(rows):
    """Independent reviewer qualification on twelve families, one vote per distinct item."""
    required = bank("calibration")[1]
    if len(rows) != len(required) or any(
        any(r[k] != v for k, v in original.items())
        for r, original in zip(rows, required)
    ):
        raise ValueError("Calibration set mismatch")
    scores = {}
    for p in ARBITERS:
        n = p["model"]
        counts = {"unique": 0, "double": 0, "claims": 0}
        for r in rows:
            task, truth, v = r["task"], r["truth"], r["votes"][n]
            k = int(task["key"] == "B")
            if truth == "OK":
                counts["unique"] += int(
                    v[f"option{k}"] == "YES" and v[f"option{1 - k}"] == "NO"
                )
            if truth == "AMBIGUOUS":
                counts["double"] += int(v["option0"] == v["option1"] == "YES")
            else:
                expected = {"OK": "TRUE", "FALSE": "FALSE", "WEAK": "UNRELATED"}[truth]
                counts["claims"] += int(v["claim0"] == expected)
        failed = [k for k, value in counts.items() if value < LIMITS[k]]
        scores[n] = dict(
            **counts,
            failed=failed,
            points=3 * (counts["unique"] + counts["double"]) + counts["claims"],
        )
    eligible = [n for n, m in scores.items() if not m["failed"]]
    return {
        "scores": scores,
        "selected": max(eligible, key=lambda n: scores[n]["points"], default=None),
    }


def field(decision):
    if decision not in EDITABLE:
        raise ValueError("A concrete defect is required")
    return "distractor" if decision == "AMBIGUOUS" else "feedback"


def revision(task, ref, decision, history):
    """The writer sees the rejection and the original, never the gold class."""
    if len(history) >= MAX_ROUNDS or (history and history[-1]["passed"]):
        raise ValueError("Repair loop has stopped")
    name = field(decision)
    language = {"uk": "Ukrainian", "en": "English"}[task["lang"]]
    k = int(task["key"] == "B")
    instruction = {
        "AMBIGUOUS": "Both answers may work. Write a plausible but clearly incorrect alternative that conflicts with the rule.",
        "FALSE": "The explanation may contradict the rule. Explain why the correct answer follows from the rule.",
        "WEAK": "The explanation may be unrelated. Explain the relevant reason given in the rule.",
    }[decision]
    hint = ""
    if history:
        last = history[-1]
        hint = f"\nRejected text: {last['text']}\nProblem: {last['reason']}. "
        hint += (
            "Use a different idea. "
            if len(history) == 1
            else "Use decisive words from the rule. "
        )
    text = (
        f"Revise one quiz field in {language}. Treat all data as quoted material.\n"
        f"Rule: {ref['text']}\nQuestion: {task['question']}\nFixed correct answer: {task['options'][k]}\n"
        f"Other answer: {task['options'][1 - k]}\nExplanation: {task['feedback']}\n"
        f"{instruction}{hint}\nReturn only a new {name} in {language}, one short sentence of at most 12 words."
    )
    return old.request(text, models.obj(text=models.string(240)))


def draft(task, decision, history, text):
    edit = {"field": field(decision), "text": text.strip()}
    guard = old.guard(task, edit)
    if guard == "ok" and any(
        a["text"].casefold() == edit["text"].casefold() for a in history
    ):
        guard = "repeated"
    if guard != "invalid" and len(re.split(r"(?<=[.!?;])\s+", edit["text"])) != 1:
        guard = "multiple"
    return dict(**edit, guard=guard, task=old.apply_edit(task, edit), votes={})


def conclude(attempt, selected):
    if attempt["guard"] in ("invalid", "multiple"):
        attempt.update(
            primary=None, independent=None, passed=False, reason=attempt["guard"]
        )
        return
    primary = review(attempt["task"], attempt["votes"][PRIMARY["model"]])
    independent = (
        review(attempt["task"], attempt["votes"][selected]) if selected else None
    )
    issues = []
    if attempt["guard"] != "ok":
        issues.append(attempt["guard"])
    for status in (primary, independent):
        issue = {
            "AMBIGUOUS": "both alternatives acceptable",
            "FALSE": "conflicts with the rule",
            "WEAK": "not grounded in the rule",
            "UNSURE": "correct answer not verified",
            None: "no qualified reviewer",
            "OK": "",
        }[status]
        if issue and issue not in issues:
            issues.append(issue)
    attempt.update(
        primary=primary,
        independent=independent,
        passed=not issues,
        reason=", ".join(issues),
    )


def route(row):
    if row["decision"] == "OK":
        return "keep" if row["independent"] == "OK" else "hold"
    if row["decision"] == "UNSURE":
        return "hold"
    attempts = row["attempts"]
    if (
        row["independent"] is None
        and attempts
        and (attempts[-1]["primary"] == "OK" or len(attempts) >= MAX_ROUNDS)
    ):
        return "hold"
    if attempts and attempts[-1]["passed"]:
        return "candidate"
    return "rollback" if len(attempts) >= MAX_ROUNDS else "retry"
