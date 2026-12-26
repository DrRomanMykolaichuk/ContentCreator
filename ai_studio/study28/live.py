"""Read-only local diagnostic for one task. No gold-standard fields are accepted."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints, model_validator

from .. import models
from ..study27.report import budget, checked
from .protocol import NAMES, PROFILES, adaptive, assess, citation, majority, probes

Text = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=900)
]
Name = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=1, max_length=48, pattern=r"^[^\r\n]+$"
    ),
]


class Source(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Name
    text: Text


class ReviewCard(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sources: tuple[Source, Source]
    focus: Name
    question: Text
    options: tuple[Text, Text]
    key: Literal["A", "B"]
    feedback: Text
    profile: str

    @model_validator(mode="after")
    def check(self):
        names = [s.name for s in self.sources]
        if len({n.casefold() for n in names}) != 2 or self.focus not in names:
            raise ValueError("Назвіть два різні джерела й виберіть цільове.")
        if self.profile not in [*NAMES, "adaptive", "panel"]:
            raise ValueError("Оберіть локальну модель або режим 2.8.")
        return self


def diagnose(card):
    task = card.model_dump(mode="json", exclude={"profile"})
    queries = probes(task)
    if any(len(q[0][0]["content"].encode()) > 1320 for q in queries):
        raise ValueError("Скоротіть джерела або запитання для локального контексту.")
    data = {}
    records = {}
    for profile in PROFILES:
        n = profile["model"]
        if card.profile not in ("adaptive", "panel", n):
            continue
        if models.identify(n) != profile:
            raise ValueError(f"Змінилися ваги {n}. Потрібен профіль 2.8.")
        decisions = []
        for i, query in enumerate(queries):
            raw, stats = models.request(n, *query, compact=True)
            rec = {"raw": raw, "stats": stats, "retries": 0}
            records[n, i] = rec
            decisions.append(checked(rec, profile, query))
        if models.identify(n) != profile:
            raise ValueError("Ваги змінилися під час перевірки.")
        result = assess(task, decisions)
        result["citations"] = [citation(task, decisions[i]) for i in (0, 1, 4)]
        data[n] = result
        if card.profile == "adaptive" and len(data) == 3:
            # A fourth vote cannot change a unanimous result, three different
            # answers or two abstentions. Reuse the frozen decision rule.
            partial = {k: v["result"] for k, v in data.items()}
            if adaptive({**partial, NAMES[3]: "UNSURE"})[1] == 3:
                break
    return {
        "readers": data,
        "result": majority(v["result"] for v in data.values()),
        "usage": budget(records, records),
    }
