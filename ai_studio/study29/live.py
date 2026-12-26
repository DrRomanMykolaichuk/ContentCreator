"""Run an isolated quiz revision. No access to course state, labels or previous answers."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from .. import models
from ..reliability.run import load
from ..study27.report import budget, checked
from .cases import HERE, bank, retrieve
from .protocol import (
    AUTHOR,
    CHECKER,
    NAMES,
    ORDER,
    READERS,
    ROLES,
    SLOTS,
    apply_edit,
    config,
    decide,
    edit_query,
    probe,
    verdict,
)

Line = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=1, max_length=460, pattern=r"^[^\r\n]+$"
    ),
]


class Search(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: Line
    sources: list[Line] = Field(min_length=2, max_length=60)
    mode: Literal["find"]


class Card(BaseModel):
    model_config = ConfigDict(extra="forbid")
    lang: Literal["uk", "en"]
    question: Line
    options: tuple[Line, Line]
    key: Literal["A", "B"]
    feedback: Line
    sources: list[Line] = Field(min_length=2, max_length=60)
    mode: Literal["find", "review", "revise"]


def published():
    data = load(HERE / "summary.json")
    if data["config"] != config():
        raise ValueError("Профіль 2.9 не відповідає поточній версії завдань.")
    return data


def overview():
    sources, rows = bank("assessment")
    return {
        "summary": published(),
        "sources": [r["text"] for r in sources],
        "examples": [{"code": r["code"], "task": r["task"]} for r in rows],
    }


def short(query):
    if len(query[0][0]["content"].encode("utf8")) > 1360:
        raise ValueError(
            "Скоротіть фрагмент, запитання та відповіді для локального контексту."
        )
    return query


def diagnose(card):
    task = card.model_dump(mode="json", exclude={"mode", "sources"})
    sources = [{"title": str(i), "text": t} for i, t in enumerate(card.sources, 1)]
    ref = retrieve(card.question, sources)
    result = {"evidence": ref, "task": task}
    if not ref["unique"] or card.mode == "find":
        return result
    selected = published()["fit"]["selected"]
    if set(selected) != set(ROLES) or not set(selected.values()) <= set(NAMES):
        raise ValueError("Профіль рецензентів не відповідає протоколу.")
    records = {}

    def verify(who):
        if models.identify(who["model"]) != who:
            raise ValueError(f"Потрібні локальні ваги {who['model']} з профілю 2.9.")

    def ask(who, question):
        verify(who)
        raw, stats = models.request(who["model"], *short(question), compact=True)
        row = {"raw": raw, "stats": stats, "retries": 0}
        verify(who)
        records[len(records)] = row
        return checked(row, who, question)

    def review(t):
        votes = {}
        for who in READERS:
            for slot, role in SLOTS.items():
                if selected[role] == who["model"]:
                    votes[slot] = ask(who, probe(t, ref, slot))
        independent = {
            slot: ask(CHECKER, probe(t, ref, slot)) for slot in (*SLOTS, *ORDER)
        }
        return votes, independent

    for slot in (*SLOTS, *ORDER):
        short(probe(task, ref, slot))
    if card.mode == "revise":
        short(edit_query(task, ref, "UNSURE"))
        verify(AUTHOR)
    verify(CHECKER)
    for who in READERS:
        if who["model"] in selected.values():
            verify(who)
    a, b = review(task)
    decision = decide(task, ref, a)
    result.update(
        before=a,
        independent=b,
        decision=decision,
        check=decide(task, ref, b),
        selected=selected,
    )
    if card.mode == "revise":
        edit = ask(AUTHOR, edit_query(task, ref, decision))
        copy = apply_edit(task, edit)
        after, second = review(copy)
        result.update(
            edit=edit,
            changed=copy,
            after=after,
            second=second,
            result=verdict(task, ref, decision, edit, after, second),
        )
    result["usage"] = budget(records, records)
    return result
