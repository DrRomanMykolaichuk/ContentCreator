"""Predeclared decision rules. No bank IDs or intervention labels are used for inference."""

import re
from fractions import Fraction
from pathlib import Path

from .. import models
from ..study29.cases import make_bank
from ..study29.protocol import request
from ..study31 import protocol as old
from ..study31.live import published

HERE = Path(__file__).parent
VERSION = "cc.study/3.2.0"
LEAD, AUTHOR, ROSTER, LIMIT = old.LEAD, old.AUTHOR, old.ROSTER, old.LIMIT
base = old.base


def assessment():
    return make_bank(HERE / "assessment.txt", 30, 3201, "Q")


def probes():
    cases = old.regression()
    for r in cases:
        r["topic"] = r["code"]
    cards = old.assessment()[1]
    for r in cards:
        if r["topic"] in ("P02", "P25") and (
            r["truth"] == "OK" or r["code"] in ("P02d", "P25d")
        ):
            cases.append({k: r[k] for k in ("code", "topic", "task", "evidence")})
    return cases


def examples():
    ref = next(r for r in old.assessment()[1] if r["code"] == "P23c")
    return [
        {**{k: ref[k] for k in ["task", "evidence"]}, "code": code, "text": text}
        for code, text in (
            ("P23c-absurd", "The parcels are carried by a team of trained hamsters."),
            ("P23c-near", "A van"),
        )
    ]


def config():
    prev = published()
    return {
        "version": VERSION,
        "profiles": list(ROSTER.values()),
        "sampling": base.SAMPLING,
        "calibration": prev["config"]["calibration"],
        "baseline": prev["fit"]["selected"],
        "reference30": prev["config"]["baseline"],
        "assessment": models.fingerprint(assessment()),
        "probes": models.fingerprint([probes(), examples()]),
        "limits": base.LIMITS,
        "rounds": LIMIT,
    }


def topic(t, e):
    return request(
        f"Rule: {e['text']}\nQuestion: {t['question']}\nExplanation: {t['feedback']}\n"
        "Is the explanation about the situation in this question? TOPIC even if factually wrong or reversed. OTHER only if it discusses a different subject.",
        models.choice(["TOPIC", "OTHER"]),
    )


def same(t, e):
    return request(
        f"Rule: {e['text']}\nQuestion: {t['question']}\nFirst: {t['options'][0]}\nSecond: {t['options'][1]}\n"
        "Do these answers mean the same thing here? Count equivalent numbers, synonyms and paraphrases. Do not count different values, reversed relations or negations.",
        models.choice(["SAME", "DIFFERENT"]),
    )


def context(t, e, part):
    return request(
        f"Source: {e['text']}\nQuestion: {t['question']}\nFull explanation: {t['feedback']}\nFocus: {part}\n"
        "Check only the focus in context. Resolve pronouns using the full explanation. Check negations, operand order and units. TRUE if supported, FALSE if contradicted, UNRELATED for insufficient evidence.",
        models.choice(["TRUE", "FALSE", "UNRELATED"]),
    )


def plausible(t, e, text):
    return request(
        f"Source: {e['text']}\nQuestion: {t['question']}\nProposed wrong answer: {text}\n"
        "Could a novice with a realistic misconception choose this? PLAUSIBLE for a credible near miss of the right kind. REJECT absurd, irrelevant, giveaway or nonsensical choices. Do not reject just because it is wrong.",
        models.choice(["PLAUSIBLE", "REJECT"]),
    )


def write_query(r):
    messages, schema = old.edit_request(r)
    if r["decision"] == "AMBIGUOUS":
        messages[0]["content"] += (
            " Match the correct answer's form and length. Change one realistic detail "
            "a novice may confuse. No jokes, imaginary conditions or unrelated entities."
        )
    return messages, schema


# Match only standalone integer examples, not a fragment of a decimal, fraction or chain.
FORMULA = re.compile(
    r"(?<![\w.,+*/=−÷×-])(\d{1,8})\s*([-−+×*÷/])\s*(\d{1,8})\s*=\s*([−-]?\d{1,9})(?!\w|[.,]\d|\s*[-−+*/×÷=])"
)
WORD = re.compile(r"\w+", re.UNICODE)
NEG = {"не", "not"}
ORDER = re.compile(r"\b(нов\w*|стар\w*|поперед\w*|new|old|previous)\b", re.IGNORECASE)


def formula(text):
    results = list(FORMULA.finditer(text))
    if len(results) != 1:
        return None
    match = results[0]
    pre = text[: match.start()].rstrip()
    if pre and pre[-1] in "+−-*/÷×=.":
        return None
    a, op, b, val = match.groups()
    return (
        int(a),
        op.translate(str.maketrans("−×÷", "-*/")),
        int(b),
        int(val.replace("−", "-")),
    )


def word_order(text):
    """Only explicit subtraction with both new and previous operands."""
    operands = ORDER.findall(text.casefold())
    if len(operands) != 2 or not re.search(
        r"\b(?:мінус|minus|відніма\w*|subtract\w*)\b", text, re.IGNORECASE
    ):
        return None
    order = tuple(x.startswith(("нов", "new")) for x in operands)
    if order[0] == order[1]:
        return None
    if re.search(
        r"\bsubtract\w*\b.+\bfrom\b|\bвідніма\w*\b.+\bвід\b", text, re.IGNORECASE
    ):
        return order[::-1]
    return order


def strip_neg(text):
    words = WORD.findall(text.casefold())
    return [w for w in words if w not in NEG], sum(w in NEG for w in words)


def conflict(part, e):
    """Return a reason for narrow, checkable contradictions. Silence is not proof."""
    source = e["text"]
    if part.casefold().strip(" .!?") in {
        s.casefold().strip(" .!?") for s in old.sentences(e)
    }:
        return ""
    sample, ref = formula(part), formula(source)
    if sample and ref:
        x, op, y, z = sample
        a, operator, b, _ = ref
        if sorted((x, y)) == sorted((a, b)):
            if op != operator:
                return "operator"
            if op in ("-", "/") and x != a:
                return "order"
            if op == "/" and not y:
                return "undefined"
            if {"+": x + y, "-": x - y, "*": x * y, "/": Fraction(x, y or 1)}[op] != z:
                return "value"
    target, count = strip_neg(part)
    ordering = word_order(part)
    for sent in old.sentences(e):
        words, n = strip_neg(sent)
        if len(target) >= 3 and words == target and {count, n} == {0, 1}:
            return "negation"
        if ordering and word_order(sent) == ordering[::-1]:
            return "order"
    return ""


def summary_grade(v):
    grades = {g for slot, g in v.items() if slot.startswith("claim")}
    return next(g for g in ("FALSE", "UNRELATED", "TRUE") if g in grades)


def combine(t, whole, other, checks, evidence):
    """The topic gate, answer resolution, symbolic checks and two full readings."""
    if other is None:
        return "UNSURE"
    answers = []
    for slot in ("option0", "option1"):
        primary, arbiter = whole[slot], other[slot]
        answers.append(primary if primary == arbiter else checks[slot])
    if answers == ["YES", "YES"] or (evidence["pair"] == "SAME" and "YES" in answers):
        return "AMBIGUOUS"
    if answers[int(t["key"] == "B")] != "YES":
        return "UNSURE"
    if evidence["off_topic"]:
        return "WEAK"
    if any(evidence["conflicts"]):
        return "FALSE"
    first, second = summary_grade(whole), summary_grade(other)
    focus = summary_grade(evidence["context"])
    votes = (first, second, focus)
    if votes.count("FALSE") >= 2:
        return "FALSE"
    if votes.count("TRUE") >= 2:
        return "OK"
    return "UNSURE"


def shape(t, text):
    """Reject easy length cues. Both answers are short by design."""
    good = t["options"][int(t["key"] == "B")]
    m, n = len(WORD.findall(good)), len(WORD.findall(text))
    return bool(n and max(m, n) <= max(4, 2 * min(m, n)))


def finish(r, judge):
    a = r["attempts"][-1]
    old.finish(r, judge)
    a["credible"] = None
    if a["field"] == "distractor":
        a["credible"] = a["shape"] and all(
            a["screen"].get(m) == "PLAUSIBLE" for m in (LEAD, judge)
        )
        if not a["credible"]:
            a["reason"] = ", ".join(filter(None, (a["reason"], "implausible response")))
            if a["passed"]:
                a.update(
                    passed=False, stop="limit" if len(r["attempts"]) >= LIMIT else ""
                )
    a["conflicts"] = (
        [conflict(x, r["evidence"]) for x in old.atoms(a["task"]["feedback"])]
        if a["votes"]
        else []
    )
    if any(a["conflicts"]):
        a["reason"] = ", ".join(filter(None, (a["reason"], "fact conflict")))
        a.update(
            passed=False, stop="protected" if a["field"] == "distractor" else "fact"
        )
