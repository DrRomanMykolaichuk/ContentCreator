"""Paired interventions on independent material from the format authoring guides."""

from pathlib import Path
from random import Random

from ..reliability.run import load

HERE = Path(__file__).resolve().parent
SITE = HERE.parents[1] / "site"
LABELS = ("OK", "FALSE", "AMBIGUOUS", "WEAK")


def samples():
    bank = {}
    for path in sorted(SITE.glob("*author.json")):
        for name, parts in load(path).items():
            if name in bank:
                raise ValueError("Duplicate guide")
            bank[name] = (path.name, parts)
    rng = Random(280)
    keys = [0, 1] * 15
    order = [0, 1] * 15
    rng.shuffle(keys)
    rng.shuffle(order)
    lines = (HERE / "items.txt").read_text(encoding="utf8").splitlines()
    if len(lines) != 30:
        raise ValueError("Expected 30 new tasks")
    used = set()
    for i, line in enumerate(lines):
        lang, target, other, q, answer, wrong, equivalent, why, false, unrelated = (
            line.split("|")
        )
        if target == other or {target, other} & used:
            raise ValueError("Reused source")
        used.update((target, other))
        refs = [target, other]
        if order[i]:
            refs.reverse()
        sources = [{"name": k, "text": bank[k][1][int(lang == "en")]} for k in refs]
        options = [answer, wrong]
        if keys[i]:
            options.reverse()
        key = "AB"[keys[i]]
        baseline = {
            "sources": sources,
            "focus": target,
            "question": q,
            "options": options,
            "key": key,
            "feedback": why,
        }
        ambiguous = options.copy()
        ambiguous[1 - keys[i]] = equivalent
        edits = [
            ("OK", {}),
            ("FALSE", {"feedback": false}),
            ("AMBIGUOUS", {"options": ambiguous}),
            ("WEAK", {"feedback": unrelated}),
        ]
        rng.shuffle(edits)
        for j, (truth, change) in enumerate(edits):
            topic = f"V{i + 1:02d}"
            yield {
                "topic": topic,
                "code": topic + "abcd"[j],
                "lang": lang,
                "truth": truth,
                "files": [bank[k][0] for k in refs],
                "task": {**baseline, **change},
                "original": baseline,
            }


def restore(task, original):
    changed = [field for field in task if task[field] != original[field]]
    if len(changed) > 1 or not set(changed) <= {"options", "feedback"}:
        raise ValueError("Not a recoverable single-field edit")
    return {**task, **{k: original[k] for k in changed}}, changed
