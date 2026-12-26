"""One local diagnostic, independent of the project's authoring and release workflow."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints

from .. import models
from .protocol import IDENTITIES, audit, blind, question, route
from .report import budget, checked

Text = Annotated[
    str, StringConstraints(min_length=1, max_length=900, strip_whitespace=True)
]


class Card(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source: Text
    stem: Text
    options: tuple[Text, Text]
    key: Literal["A", "B"]
    feedback: Text


def diagnose(card):
    task = card.model_dump(mode="json")
    records = {}
    votes = {}

    def consult(name):
        profile = next(p for p in IDENTITIES if p["model"] == name)
        if models.identify(name) != profile:
            raise ValueError("Ваги моделі відрізняються від профілю 2.7.")
        # Reserve the rest of the 1536-token window for the fixed prompt, chat template and reply.
        if len((question(task) + task["feedback"]).encode("utf-8")) > 1180:
            raise ValueError(
                "Скоротіть фрагмент джерела або текст завдання для локального контексту."
            )
        decisions = []
        for fn in (blind, audit):
            query = fn(task)
            raw, stats = models.request(name, *query, compact=True)
            entry = {"raw": raw, "stats": stats, "retries": 0}
            decisions.append(checked(entry, profile, query))
            records[name, fn.__name__] = entry
        if models.identify(name) != profile:
            raise ValueError("Ваги змінилися під час перевірки.")
        votes[name] = decisions
        return decisions

    label, stage = route(task, consult)
    return {
        "label": label,
        "stage": stage,
        "votes": votes,
        "usage": budget(records, records),
    }
