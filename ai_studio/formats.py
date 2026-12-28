"""Author all Studio contracts using typed values, then validate the actual player fields."""

import base64
import json
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path

from .models import array, choice, obj, string

ITEMS = json.loads(
    (Path(__file__).resolve().parents[1] / "studio/web/items.json").read_text(
        encoding="utf8"
    )
)
DIRECT = {row["code"] for row in ITEMS}
MEDIA = {
    "M2": "audio",
    "M3": "video",
    "P4": "video",
    "A1": "image",
    "A5": "image",
    "A6": "image",
}
ROWS = {
    "promptLab": "section | hint, include task, context, constraints and independent check",
    "debugLab": "header: case | reference | original code | patch A | patch B. Then at least two rows of input | expected | original output | A output | B output. Original fails, exactly one patch passes every row. Code is displayed only.",
    "workflowLab": "ordered step | concrete output, three or more dependent steps",
    "experimentLab": "stock | rate | time, three or more distinct nonnegative integer triples up to 100000. Remaining stock = max(0, stock - rate * time). Include units in body.",
    "verifyAI": "claim | YES or NO or UNKNOWN | rationale, use at least two different verdicts and include source evidence in body",
    "portfolioLab": "criterion | required evidence, include reproducibility and limitations",
    "flow": "ordered stage labels",
    "form": "worksheet prompts",
    "list": "facts or steps",
    "order": "distinct steps in correct order",
    "check": "actionable checks",
    "code": "distinct code fragments in correct order",
    "match": "term | definition; unique on both sides",
    "memory": "name | fact, all cells unique",
    "terms": "term | definition",
    "gap": "text with ___ | correct | incorrect",
    "interface": "setting | correct | incorrect",
    "timeline": "time | event",
    "slides": "heading | text",
    "motion": "frame | explanation",
    "chart": "label | nonnegative number",
    "bars": "label | nonnegative number",
    "table": "header first, then equally many columns separated by |",
    "explore": "header first, then equally many columns separated by |",
    "short": "accepted alternative answers",
    "branch": "route | situation | correct choice copied from choices | consequence",
    "links": "term | relation | unique target",
    "graph": "label | - or comma separated one-based numbers of earlier prerequisites",
    "hotspots": "x percent | y percent | label | explanation",
    "map": "x percent | y percent | label | explanation | layer",
    "tour": "degrees 0 to 359 | label | explanation",
    "budget": "item | positive cost | score, two choices must fit limit",
    "slider": "item | nonnegative integer cost | score, at least one score >= floor and affordable at start",
    "lab": "two rows of group identifier | numeric mean (use different means)",
}
NOTES = {
    "lab": "Generate a short title and a single reflection question in body about why argument order changes the sign. No data, calls, code, parameters or instructions in body. The application supplies all actual steps and expected values.",
    "pause": "Write a transcript matched to the supplied cue lines. times are seconds starting at 0, at must be a positive cue timestamp.",
    "audio": "Use transcript and times from the supplied cues, times in seconds, first is 0.",
    "video": "Use transcript and times from the supplied cues, times in seconds, first is 0.",
    "numeric": "key and tolerance are decimal strings. Recalculate independently.",
    "multi": "Three options. Two correct, key like 1,3.",
    "chance": "prob is integer percent; trials is 1..10000.",
    "queue": "Copy initial and incoming as decimal digits. Limit is the maximum selectable capacity. Write short prompts to compare two capacities. The queue after each step is max(0, previous + incoming - selected capacity).",
    "budget": "Copy the source budget as limit. Allow two moves, including a repeated choice. Put the price before the benefit. Use short instructions.",
}


def asset_kind(asset):
    if not asset:
        return ""
    match = re.fullmatch(
        r"data:(image/(?:png|jpeg|webp)|audio/(?:mpeg|ogg|mp4|wav|x-wav)|video/(?:mp4|webm|ogg));base64,([\w+/=]+)",
        asset,
        re.ASCII,
    )
    if not match:
        raise ValueError("Неприпустимий формат медіа.")
    body = base64.b64decode(match[2], validate=True)
    if len(body) < 12 or len(body) > 5_000_000:
        raise ValueError("Медіа до 5 МБ.")
    return match[1].split("/")[0]


def lab(source):
    rows = [
        (f"L{i}.1", [x.strip() for x in line.split("|")[1:]])
        for i, line in enumerate(source.splitlines(), 1)
        if re.match(r"(?i)^\s*(Lab|Лабораторія)\s*\|", line)
    ]
    if len(rows) != 1 or len(rows[0][1]) != 8:
        return {}
    key, values = rows[0]
    tool, schema, catalog, a, x, b, y, unit = values
    return {
        key: dict(
            tool=tool,
            schemaName=schema,
            catalog="\n".join(v.strip() for v in catalog.split(",")),
            rows=f"{a} | {x}\n{b} | {y}",
            unit=unit,
        )
    }


def compatible(b):
    kind = asset_kind(b.get("asset"))
    return {
        c
        for c in DIRECT
        if (c not in MEDIA or MEDIA[c] == kind) and (c != "T5" or lab(b["source"]))
    }


def block_schema(b, code):
    kind = b["type"]
    attrs = {}
    for k in b:
        if (kind == "lab" and k not in ("title", "body")) or (
            code == "E3" and kind == "reflect" and k in ("body", "feedback")
        ):
            continue
        if k in ["type", "image", "media", "starter"]:
            continue
        if kind == "lab" and k == "body":
            attrs[k] = string(160)
        elif kind == "queue" and k in ("initial", "incoming", "limit"):
            attrs[k] = dict(type="string", pattern="^[0-9]{1,5}$")
        elif k == "key" and kind == "multi":
            attrs[k] = choice(["1,2", "1,3", "2,3"])
        elif k == "key" and kind not in ("numeric", "chart"):
            attrs[k] = choice(["1", "2", "3"])
        elif k == "options":
            attrs[k] = array(string(180), 3)
        elif k == "rows":
            attrs[k] = array(
                string(380),
                2
                if kind == "lab"
                else 3
                if kind in ("table", "explore", "workflowLab", "experimentLab", "debugLab")
                else 1
                if kind == "short"
                else 2,
                2 if kind == "lab" else 6,
            )
        elif k in ("transcript", "times", "catalog", "choices"):
            attrs[k] = array(string(320), 1 if k == "catalog" else 2, 8)
        else:
            attrs[k] = string(
                95
                if k == "title"
                else 650
                if k == "body"
                else 280
                if k in ("feedback", "question")
                else 48
            )
    return obj(**attrs)


def contract(unit, refs):
    return obj(
        ref=choice(refs),
        **{
            f"{j + 1}_{b['type']}": block_schema(b, unit["code"])
            for j, b in enumerate(unit["blocks"])
        },
    )


def instructions(unit):
    notes = []
    for b in unit["blocks"]:
        t = b["type"]
        if "rows" in b and t != "lab":
            notes.append(t + " rows: " + ROWS[t])
        if t in NOTES:
            notes.append(NOTES[t])
    return " ".join(notes)


def anchor_lab(block, lang):
    # Use the exact group labels and decimal data from the instructor, never model-invented objects.
    (a, x), (b, y) = (
        [v.strip() for v in row.split("|")] for row in block["rows"].splitlines()
    )
    try:
        if not all(re.fullmatch(r"[+-]?\d{1,16}(?:\.\d{1,4})?", v) for v in (x, y)):
            raise InvalidOperation
        diff = Decimal(x) - Decimal(y)
    except InvalidOperation as e:
        raise ValueError("Перевірте середні значення у рядку Lab.") from e
    reflection = block["body"].strip()
    if re.search(r"[{}]|Group[A-Z]\b|\w+\(.*\)", reflection) or not reflection.endswith(
        "?"
    ):
        raise ValueError(
            "Write only one short reflection question ending with a question mark. No code or group objects."
        )
    tool = block["tool"]
    calls = f"{tool}({a}, {b}), {tool}({b}, {a}), {tool}({a}, {a})"
    signed = f"{a} − {b} = {diff:+f} {block['unit']}, {b} − {a} = {-diff:+f} {block['unit']}."
    if lang == "uk":
        block["body"] = (
            f"Заповніть пропуски в обгортці й перевірте в симуляторі три виклики. Аргументи є мітками груп.\n{calls}.\n{reflection}"
        )
        block["feedback"] = signed + " Однакові групи потрібно відхилити."
    else:
        block["body"] = (
            f"Complete the wrapper and test three calls in the simulator. Use group labels as arguments.\n{calls}.\n{reflection}"
        )
        block["feedback"] = signed + " Reject identical groups."


def materialize(unit, values, asset="", source=""):
    result = []
    for j, original in enumerate(unit["blocks"]):
        kind = original["type"]
        fields = values[f"{j + 1}_{kind}"]
        block = {"type": kind}
        for k, x in fields.items():
            if isinstance(x, list):
                if any("\n" in s or "\r" in s or not s.strip() for s in x):
                    raise ValueError("One non-empty line per item")
                x = "\n".join(x)
            if re.search(
                r"(?i)\[(?:insert |provide feedback|placeholder|вставте |додайте текст)",
                x,
            ):
                raise ValueError("Complete the text. Remove editorial placeholders.")
            block[k] = x.strip()
        for k in ("image", "media"):
            if k in original:
                if MEDIA[unit["code"]] != asset_kind(asset):
                    raise ValueError("Додайте потрібний медіафайл.")
                block[k] = asset
        if kind == "lab":
            block.update(lab(source)[values["ref"]])
            anchor_lab(block, unit["lang"])
            block["starter"] = original["starter"].replace(
                "compare_groups", block["tool"]
            )
        if unit["code"] == "E3" and kind == "reflect":
            queue = result[0]
            n, arrivals, cap = (int(queue[k]) for k in ("initial", "incoming", "limit"))
            first = max(0, n + arrivals - cap)
            second = max(0, first + arrivals - cap)
            values_at_cap = f"{n} → {first} → {second}"
            queue["body"] += (
                f" Для перших двох кроків встановіть потужність {cap}."
                if unit["lang"] == "uk"
                else f" Set capacity to {cap} for the first two steps."
            )
            block["body"] = (
                f"Якою буде довжина черги після двох кроків із потужністю {cap}, якщо спочатку в ній {n} запитів і на кожному кроці надходить {arrivals}? Поясніть обидва переходи."
                if unit["lang"] == "uk"
                else f"Start with {n} requests. With {arrivals} arrivals per step and capacity {cap}, how many requests remain after two steps? Explain both transitions."
            )
            block["feedback"] = (
                f"На кожному кроці додайте {arrivals}, відніміть вибрану потужність і замініть від’ємний результат нулем. За потужності {cap} на обох кроках маємо {values_at_cap}."
                if unit["lang"] == "uk"
                else f"Add {arrivals} and subtract the selected capacity at every step. Clamp the result at zero. With capacity {cap} on both steps the queue follows {values_at_cap}."
            )
        if set(block) != set(original):
            raise ValueError("Unexpected block fields.")
        if kind == "multi" and len(block["key"].split(",")) != 2:
            raise ValueError("Select two answers")
        result.append(block)
    return {**unit, "title": result[0]["title"], "blocks": result}
