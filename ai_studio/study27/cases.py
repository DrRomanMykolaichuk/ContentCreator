"""Thirty authored single-choice tasks derived from four published course files."""

from pathlib import Path
from random import Random

from ..reliability.run import load

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCES = {
    "D": "studio/examples/Day3-MCP-EN.json",
    "M": "ai_studio/examples/mcp-course-uk.json",
    "U": "studio/examples/Course-uk.json",
    "E": "studio/examples/Course-en.json",
}
KINDS = ("OK", "FALSE", "AMBIGUOUS", "WEAK")
WEAK = {
    "uk": (
        "Правильно.",
        "Ваш вибір зараховано. Перейдіть до наступного завдання.",
        "Спочатку позначте варіант «{}». ",
    ),
    "en": (
        "Correct.",
        "Your choice has been recorded. Move on to the next exercise.",
        "First select the option “{}”. ",
    ),
}


def anchors():
    sources = {k: load(ROOT / v) for k, v in SOURCES.items()}
    lines = (HERE / "items.txt").read_text(encoding="utf8").splitlines()
    if len(lines) != 30:
        raise ValueError("Unexpected collection size")
    positions = [0, 1] * 15
    Random(270).shuffle(positions)
    for n, line in enumerate(lines):
        loc, stem, right, wrong, equivalent, why, false = line.split("|")
        course = sources[loc[0]]
        block = course["lessons"][int(loc[1])]["blocks"][int(loc[2])]
        fields = ["feedback"] if block.get("feedback") else ["body"]
        if loc in {"U32", "U33", "E31", "E33"}:
            fields = ["body", "feedback"]
        source = "\n".join(block[key] for key in fields)
        pos = positions[n]
        opts = [wrong, wrong]
        opts[pos] = right
        task = dict(source=source, stem=stem, options=opts, key="AB"[pos], feedback=why)
        info = dict(
            id=f"P{n + 1:02}",
            lang=course["lang"],
            loc=loc,
            fields=fields,
            title=block["title"],
            file=SOURCES[loc[0]],
        )
        yield info, task, equivalent, false


def samples():
    for n, (info, original, equivalent, false) in enumerate(anchors()):
        other = list(original["options"])
        pos = "AB".index(original["key"])
        answer = other[pos]
        duplicate = n % 3 == 0
        other[1 - pos] = answer + "." if duplicate else equivalent
        kind = (n // 3 + n % 3) % 3
        flaw = WEAK[info["lang"]][kind]
        method = (
            dict(feedback=flaw)
            if kind < 2
            else dict(stem=flaw.format(answer) + original["stem"])
        )
        versions = [
            ("OK", "control", {}),
            ("FALSE", "meaning", dict(feedback=false)),
            (
                "AMBIGUOUS",
                "duplicate" if duplicate else "paraphrase",
                dict(options=other),
            ),
            ("WEAK", ("bare", "generic", "hint")[kind], method),
        ]
        Random(2700 + n).shuffle(versions)
        for i, (truth, sub, edit) in enumerate(versions):
            yield dict(
                **info,
                code=info["id"] + "abcd"[i],
                truth=truth,
                sub=sub,
                task={**original, **edit},
                baseline=original,
            )


def rollback(task, saved):
    """Restore changed editable fields from an authored snapshot, never infer new facts."""
    if any(task[k] != saved[k] for k in ("source", "key")):
        raise ValueError("Reference has changed")
    changes = [k for k in ("options", "stem", "feedback") if task[k] != saved[k]]
    return {**task, **{k: saved[k] for k in changes}}, changes
