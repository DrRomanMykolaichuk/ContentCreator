"""Independent, bounded verification of worked steps and the named final action."""

import re

from .multistep import GROUP, NET, TOTAL
from .specialists import BUDGET, explicit_answer

# Only this exact worked-example language is safe for automatic replacement.
UNIT = r"-?\d{1,10}"
PATTERNS = {
    "total": rf"{UNIT} \+ {UNIT} = {UNIT} [≤>] {UNIT}",
    "net": rf"{UNIT} − {UNIT} = {UNIT}\. Q = {UNIT}",
    "group": rf"{UNIT} × {UNIT} = {UNIT}",
}
MARKER = re.compile(r"\. (?:Correct answer|Правильна відповідь): ")


def worked_step(question, proof, passages):
    """Rebuild a derivation from the question and its proof, never from its key."""
    body = question["body"].strip()
    method = proof["method"]
    if method == "total":
        label, x, y, _ = TOTAL.fullmatch(body).groups()
        threshold = re.match(
            r"(?: до | up to and including )(\d+) ", passages[0][len(label) :]
        )
        if not threshold:
            return None
        limit = int(threshold[1])
        total = int(x) + int(y)
        return f"{x} + {y} = {total} {'≤' if total <= limit else '>'} {limit}"
    if method == "net":
        _, budget, _, reserve, _ = NET.fullmatch(body).groups()
        _, *parts = BUDGET.fullmatch(proof["reduced"]).groups()
        label = proof["answer"].strip().upper().split()[-1]
        scores = {a.upper(): q for a, q in zip(parts[::3], parts[2::3])}
        if label in scores and scores[label].isdigit():
            return f"{budget} − {reserve} = {int(budget) - int(reserve)}. Q = {scores[label]}"
    if method == "group":
        a, op, b, factor = GROUP.fullmatch(body).groups()
        units = int(a) + (int(b) if op == "+" else -int(b))
        return f"{units} × {factor} = {units * int(factor)}"
    return None


def inspect(question, proof, passages):
    """Unrecognized prose is left to reviewers. Never claim a complete proof for it."""
    text = question.get("feedback", "")
    options = question["options"].splitlines()
    named = explicit_answer(text, options)
    expected = worked_step(question, proof, passages)
    split = MARKER.split(text)
    observed = None
    if (
        expected
        and len(split) == 2
        and re.fullmatch(PATTERNS[proof["method"]], split[0])
    ):
        observed = split[0]
    return {
        "step": expected,
        "observed": observed,
        "conclusion": named,
        "complete": bool(
            observed
            and observed == expected
            and named == proof["expected"]
            and split[1] == proof["answer"]
            and question["key"] == named
        ),
    }
