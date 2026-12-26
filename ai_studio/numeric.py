"""Narrow, auditable computations. Never execute expressions from a course."""

import re
from fractions import Fraction

from .knowledge import chunks
from .explanation import inspect
from .multistep import reduce_question, bounded
from .specialists import budget_key, explicit_answer

NUMBER = r"[+-]?\d{1,9}(?:[.,]\d{1,6})?"
EXPRESSION = re.compile(rf"({NUMBER})\s*([+−*/×÷-])\s*({NUMBER})\s*[?=]?")
VALUE = re.compile(r"([^=\n]+?)\s*=\s*(\d{1,9})\.\s*(?:Як діяти|Which action)\?")
LIMITS = (
    re.compile(
        r"(.+?) до (\d{1,9}) включно — ([^.]+)\. Понад (\d{1,9}) — ([^.]+)\. Заборонено — ([^.]+)\."
    ),
    re.compile(
        r"(.+?) up to and including (\d{1,9}) — ([^.]+)\. Above (\d{1,9}) — ([^.]+)\. Never choose ([^.]+)\."
    ),
)


def number(s):
    return Fraction(s.replace(",", "."))


def exact_key(block):
    """Simple bounded decimal operations, with no floating-point comparison."""
    if block["type"] != "single":
        return None
    m = EXPRESSION.fullmatch(block["body"].strip())
    if not m:
        return None
    left, op, right = m.groups()
    a, b = number(left), number(right)
    if op in "/÷" and b == 0:
        return None
    value = (
        a + b if op == "+" else a - b if op in "−-" else a * b if op in "×*" else a / b
    )
    options = [x.strip() for x in block["options"].splitlines()]
    if not all(re.fullmatch(NUMBER, x) for x in options):
        return None
    matches = [str(i) for i, x in enumerate(options, 1) if number(x) == value]
    return matches[0] if len(matches) == 1 else None


def limit_key(block, passages):
    """Only a complete, single cited rule with matching units and three named actions."""
    if block["type"] != "single" or len(passages) != 1:
        return None
    match = VALUE.fullmatch(block["body"].strip())
    if not match:
        return None
    unit, amount = match.groups()
    for pattern in LIMITS:
        rule = pattern.fullmatch(passages[0])
        if not rule:
            continue
        label, low, first, high, second, forbidden = rule.groups()
        options = [s.strip() for s in block["options"].splitlines()]
        if (
            label != unit
            or low != high
            or len(options) != 3
            or len(set(options)) != 3
            or set(options) != {first, second, forbidden}
        ):
            return None
        return str(options.index(first if int(amount) <= int(low) else second) + 1)
    return None


def calculations(job):
    docs = chunks(job["brief"]["source"])
    rows = []
    for i, lesson in enumerate(job["course"]["lessons"], 1):
        refs = job["refs"][i - 1]
        passages = [docs[r] for r in refs]
        for j, q in enumerate(lesson["blocks"], 1):
            if q["type"] != "single":
                continue
            reduction = reduce_question(q, passages)
            kind, normalized = reduction or (None, q)
            for method, key in (
                ("expression", exact_key(normalized)),
                ("budget", budget_key(normalized, job["course"]["goal"])),
                ("limit", limit_key(normalized, passages)),
            ):
                if key:
                    rows.append(
                        dict(
                            lesson=i,
                            block=j,
                            method=kind or method,
                            **({"reduced": normalized["body"]} if reduction else {}),
                            expected=key,
                            answer=q["options"].splitlines()[int(key) - 1],
                            refs=refs,
                        )
                    )
                    break
    return rows


def explanation_audit(job):
    docs = chunks(job["brief"]["source"])
    for proof in calculations(job):
        i, j = proof["lesson"], proof["block"]
        q = job["course"]["lessons"][i - 1]["blocks"][j - 1]
        result = inspect(q, proof, [docs[r] for r in proof["refs"]])
        yield dict(lesson=i, block=j, answer=proof["answer"], **result)


def checks(job):
    for row in explanation_audit(job):
        if row["observed"] and row["step"] != row["observed"]:
            yield dict(
                lesson=row["lesson"],
                block=row["block"],
                field="feedback",
                expected=row["step"],
                observed=row["observed"],
                reason="Проміжний розрахунок суперечить умові. Очікується "
                + row["step"],
            )
    proofs = {(x["lesson"], x["block"]): x for x in calculations(job)}
    for i, lesson in enumerate(job["course"]["lessons"], 1):
        for j, q in enumerate(lesson["blocks"], 1):
            if q["type"] != "single":
                continue
            proof = proofs.get((i, j), {})
            expected = proof.get("expected")
            named = explicit_answer(q.get("feedback", ""), q["options"].splitlines())
            if not expected and (
                bounded(q["body"])
                or (
                    EXPRESSION.fullmatch(q["body"].strip())
                    and all(
                        re.fullmatch(NUMBER, x.strip())
                        for x in q["options"].splitlines()
                    )
                )
            ):
                yield dict(
                    lesson=i,
                    block=j,
                    field="ambiguous",
                    expected=None,
                    reason="Немає єдиної обчислюваної відповіді. Перевірте умову й варіанти.",
                )
            if expected and expected != q["key"]:
                yield dict(
                    lesson=i,
                    block=j,
                    field="key",
                    expected=expected,
                    reason="Ключ суперечить незалежному обчисленню.",
                )
            if named and named != (expected or q["key"]):
                yield dict(
                    lesson=i,
                    block=j,
                    field="feedback",
                    expected=expected,
                    reason="Пояснення називає іншу відповідь. Звірте ключ і пояснення.",
                )


def corrected_conclusion(q, key):
    """Replace a unique, explicitly named final answer, never rewrite the premise."""
    options = q["options"].splitlines()
    text = q.get("feedback", "")
    choice = explicit_answer(text, options)
    if not choice or choice == key:
        return None
    old = options[int(choice) - 1]
    end = re.search(re.escape(old) + r"""(?=[»"'”]?[.!]?\s*$)""", text)
    if not end:
        return None
    proposed = text[: end.start()] + options[int(key) - 1] + text[end.end() :]
    return proposed if explicit_answer(proposed, options) == key else None


def apply_verified(course, issues):
    """Mutate a private copy only. Correct single-field conflicts with objective evidence."""
    edits = 0
    for issue in issues:
        if not issue["expected"]:
            continue
        q = course["lessons"][issue["lesson"] - 1]["blocks"][issue["block"] - 1]
        field = issue["field"]
        if field == "feedback" and issue.get("observed"):
            original = q[field]
            if original.startswith(issue["observed"] + ". "):
                q[field] = issue["expected"] + original[len(issue["observed"]) :]
                edits += 1
            continue
        value = (
            issue["expected"]
            if field == "key"
            else corrected_conclusion(q, issue["expected"])
        )
        if value and value != q[field]:
            q[field] = value
            edits += 1
    return edits
