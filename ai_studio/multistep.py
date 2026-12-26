"""Reduce three bounded two-step decisions to independent single-step checks."""

import re

RESERVE_RULES = (
    "Відніміть резерв від бюджету. У дужках вказано вартість і Q. Оберіть найбільше Q серед дій, вартість яких не перевищує залишок.",
    "Subtract the reserve from the budget. Each pair gives cost and Q. Choose the highest Q among actions costing at most the remaining budget.",
)
TOTAL = re.compile(r"([^=\n]+?) = (\d{1,8}) \+ (\d{1,8})\. (Як діяти|Which action)\?")
NET = re.compile(r"(Бюджет|Budget) (\d{1,9})\. (Резерв|Reserve) (\d{1,9})\. (.+)")
GROUP = re.compile(r"\((\d{1,4}) ([-+]) (\d{1,4})\) × (\d{1,4})\?")


def bounded(body):
    return any(pattern.fullmatch(body.strip()) for pattern in (NET, GROUP, TOTAL))


def reduce_question(q, passages):
    """Return method + equivalent question or None. Never infer an unstated reserve."""
    body = q["body"].strip()
    if match := GROUP.fullmatch(body):
        x, op, y, z = match.groups()
        units = int(x) + int(y) * (1 if op == "+" else -1)
        return "group", dict(q, body=f"{units} × {z}?")
    if match := TOTAL.fullmatch(body):
        label, a, b, prompt = match.groups()
        return "total", dict(q, body=f"{label} = {int(a) + int(b)}. {prompt}?")
    if match := NET.fullmatch(body):
        budget, n, reserve, cost, rest = match.groups()
        lang = int(budget == "Budget")
        if (
            passages == [RESERVE_RULES[lang]]
            and reserve == ("Резерв", "Reserve")[lang]
            and int(cost) <= int(n)
        ):
            return "net", dict(q, body=f"{budget} {int(n) - int(cost)}. {rest}")
    return None
