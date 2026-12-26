"""Exploratory check after noticing a response-position imbalance.

Use a fresh, unchanged retest and a reversal, alternating their order.
This diagnostic cannot alter the primary analysis or its acceptance criteria.
"""

from collections import Counter

from .. import models
from ..reliability.run import load
from ..study25.calls import collect, token
from .protocol import IDENTITIES, VERSION, blind, plan
from .report import budget, checked

FLIP = {"A": "B", "B": "A"}


def questions():
    for phase, item, task, original, _ in plan():
        if phase == "initial" and item["truth"] == "OK":
            reversed_task = {
                **task,
                "options": task["options"][::-1],
                "key": FLIP[task["key"]],
            }
            yield item["id"], task["key"], original, blind(reversed_task)


def requests():
    for i, (topic, _, original, reversed_query) in enumerate(questions()):
        calls = [("repeat", original[-1]), ("reverse", reversed_query)]
        if i % 2:
            calls.reverse()
        for role, q in calls:
            yield VERSION + "/position", topic, role, q


def capture(folder, who):
    if who not in IDENTITIES or models.identify(who["model"]) != who:
        raise ValueError("Unexpected local weights")
    collect(folder / "order", who, requests())


def analyze(first, records):
    answers = {}
    costs = {}
    for identity in IDENTITIES:
        used = set()
        name = identity["model"]
        for req in requests():
            k = token(identity, *req)
            answers[name, req[1], req[2]] = checked(records[k], identity, req[-1])
            used.add(k)
        costs[name] = budget(used, records)
    if len(records) != len(answers):
        raise ValueError("Unexpected position probes")
    scores = {}
    for identity in IDENTITIES:
        name = identity["model"]
        c = Counter(
            {
                k: 0
                for k in (
                    "first",
                    "repeat",
                    "reversed",
                    "unchanged",
                    "same_answer",
                    "same_slot",
                    "unresolved",
                    "both_correct",
                )
            }
        )
        for topic, key, original, _ in questions():
            base = checked(first[token(identity, *original)], identity, original[-1])
            a = answers[name, topic, "repeat"]
            b = answers[name, topic, "reverse"]
            c["first"] += base == key
            c["repeat"] += a == key
            c["reversed"] += b == FLIP[key]
            c["unchanged"] += a == base
            c["both_correct"] += a == key and b == FLIP[key]
            if a in FLIP and b in FLIP:
                c["same_slot" if a == b else "same_answer"] += 1
            else:
                c["unresolved"] += 1
        scores[name] = dict(c)
    return {"scores": scores, "per_model": costs, "measured": budget(records, records)}


def records(folder):
    return {
        k: load(folder / "order" / (k + ".json"))
        for who in IDENTITIES
        for req in requests()
        for k in [token(who, *req)]
    }
