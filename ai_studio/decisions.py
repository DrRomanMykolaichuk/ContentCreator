"""Distinguish a rule failure, a request for more evidence and a proven key dispute."""

from .models import fingerprint
from .numeric import calculations, checks
from .specialists import passed


def route(*, blocked, insufficient, objection, disputed, proven):
    """Classify the required action, without changing any reviewer vote."""
    if blocked:
        return "fix"
    if insufficient:
        return "clarify"
    if objection or (disputed and not proven):
        return "inspect"
    return "confirm" if disputed else "review"


def classify(job, report):
    """Only an isolated, independently computable blind disagreement can be resolved."""
    disputed = []
    graded = [
        (n, lesson["blocks"][0])
        for n, lesson in enumerate(job["course"]["lessons"], 1)
        if lesson["mode"] == "score" and lesson["blocks"]
    ]
    actual = report.get("profiles", {}).get("expert", {}).get("answers", [])
    answers = {
        row["lesson"]: row
        for row in report.get("calculations", [])
        if row["block"] == 1
    }
    for (number, question), answer in zip(graded, actual):
        if answer.get("option") != question.get("key"):
            proof = answers.get(number, {})
            disputed.append(
                dict(
                    lesson=number,
                    selected=answer.get("option"),
                    expected=question.get("key"),
                    answer=proof.get("answer"),
                    method=proof.get("method"),
                    proven=bool(proof and proof["expected"] == question.get("key")),
                )
            )
    findings = list(report.get("specialists", {}).values())
    certain = any(x.get("expected") for x in report.get("checks", []))
    hard = bool(certain or report.get("studio", {}).get("blocks"))
    incomplete = (
        not report.get("critic")
        or len(findings) != 3
        or len(actual) != len(graded)
        or any(x.get("verdict") == "UNCERTAIN" for x in findings)
        or any(x["selected"] == "unclear" for x in disputed)
        or bool(report.get("checks"))
    )
    opinion = (
        any(x.get("verdict") != "PASS" for x in findings)
        or report.get("critic", {}).get("verdict") != "PASS"
        or len(report["problems"]) != len(disputed)
    )
    action = route(
        blocked=hard,
        insufficient=incomplete,
        objection=opinion,
        disputed=bool(disputed),
        proven=all(x["proven"] for x in disputed),
    )
    return {"action": action, "disputes": disputed}


def fingerprint_review(report):
    return fingerprint({k: v for k, v in report.items() if k != "resolution"})


def can_resolve(job, report):
    """Recompute proofs. An unknown, missing, moved or unrelated issue is never waived."""
    if (
        report.get("rubric") != "cc.review/2.4"
        or report.get("routing", {}).get("action") != "confirm"
        or report.get("routing") != classify(job, report)
        or report.get("calculations") != calculations(job)
        or list(checks(job))
        or not passed(report, job)
        or report.get("studio", {}).get("blocks") != []
        or not all(
            report.get("critic", {}).get(k) == "PASS"
            for k in ("accuracy", "assessment", "design", "verdict")
        )
    ):
        return False
    expert = report["profiles"]["expert"]["answers"]
    if report.get("student") != expert:
        return False
    expected = []
    graded = [
        (i, row["blocks"][0])
        for i, row in enumerate(job["course"]["lessons"], 1)
        if row["mode"] == "score"
    ]
    for (number, q), answer in zip(graded, expert, strict=True):
        position = answer["option"]
        if position not in {
            str(i + 1) for i, _ in enumerate(q["options"].splitlines())
        }:
            return False
        if position != q["key"]:
            expected.append(
                f"#{number} · Незалежна відповідь {position}. {answer['reason']}"
            )
    return bool(expected) and report["problems"] == expected


def resolved(job, report):
    note = report.get("resolution", {})
    return (
        note.get("confirmed") is True
        and note.get("revision") == report.get("revision")
        and isinstance(note.get("reason"), str)
        and 12 <= len(note["reason"].strip()) <= 800
        and note.get("review_hash") == fingerprint_review(report)
        and can_resolve(job, report)
    )
