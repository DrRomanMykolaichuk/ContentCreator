"""Local, self-contained HTML, de-identified intervention ledger and free-text edits."""

import csv

from ..models import dump
from ..reliability.run import save
from .cases import HERE
from .protocol import NAMES
from .report import METHODS


def page(result):
    template = (HERE / "report.html").read_text(encoding="utf8")
    js = (HERE / "view.js").read_text(encoding="utf8")
    return template.replace("__SCRIPT__", js).replace(
        "__RESULT__", dump(result).replace("<", "\\u003c")
    )


def safe(value):
    if isinstance(value, str) and value.lstrip().startswith(
        ("=", "+", "-", "@", "\t", "\r")
    ):
        return "'" + value
    return value


def table(file, columns, rows):
    with file.open("w", encoding="utf-8-sig", newline="") as stream:
        out = csv.writer(stream)
        out.writerow(columns)
        for row in rows:
            if len(row) != len(columns):
                raise ValueError("Incomplete row")
            out.writerow([safe(v) for v in row])


def write(result, folder):
    folder.mkdir(parents=True, exist_ok=True)
    save(folder / "summary.json", result["summary"])
    (folder / "Review-29.html").write_text(page(result), encoding="utf8")
    audit, edits, probes = [], [], []
    for r in result["rows"]:
        t, e, a, b = r["task"], r["evidence"], r["independent"], r["second"]
        audit.append(
            [
                r["code"],
                r["topic"],
                t["lang"],
                r["truth"],
                r["target"],
                e["title"],
                e["margin"],
                t["key"],
                *[r["predictions"][n] for n in METHODS],
                a["forward"],
                a["reverse"],
                b["forward"],
                b["reverse"],
            ]
        )
        old = (
            t["feedback"]
            if r["edit"]["field"] == "feedback"
            else t["options"][int(t["key"] == "A")]
        )
        edits.append(
            [
                r["code"],
                r["truth"],
                r["decision"],
                r["edit"]["field"],
                old,
                r["edit"]["text"],
                r["right_field"],
                *[
                    r["result"][k]
                    for k in (
                        "guard",
                        "primary",
                        "independent",
                        "stable",
                        "passed",
                        "route",
                    )
                ],
            ]
        )
        for phase, name, v in [
            *[("initial", n, r["readings"][n]) for n in NAMES],
            ("initial", "selected", r["before"]),
            ("initial", "independent", a),
            ("repeat", "selected", r["after"]),
            ("repeat", "independent", b),
        ]:
            probes.append(
                [r["code"], phase, name, v["a"], v["b"], v["facts"], v["focus"]]
            )
    table(
        folder / "Audit-120.csv",
        [
            "code",
            "topic",
            "lang",
            "expected",
            "target",
            "retrieved",
            "margin",
            "key",
            *METHODS,
            "forward",
            "reverse",
            "edited_forward",
            "edited_reverse",
        ],
        audit,
    )
    table(
        folder / "Revisions-120.csv",
        [
            "code",
            "expected",
            "diagnosis",
            "field",
            "old",
            "generated",
            "right_field",
            "guard",
            "primary",
            "independent",
            "stable",
            "passed",
            "route",
        ],
        edits,
    )
    table(
        folder / "Probes.csv",
        [
            "code",
            "phase",
            "method",
            "a_supported",
            "b_supported",
            "contradiction",
            "on_topic",
        ],
        probes,
    )
    table(
        folder / "Calibration-48.csv",
        [
            "code",
            "expected",
            "model",
            "a_supported",
            "b_supported",
            "contradiction",
            "on_topic",
        ],
        (
            [
                r["code"],
                r["truth"],
                n,
                *[r["readings"][n][k] for k in ("a", "b", "facts", "focus")],
            ]
            for r in result["training"]
            for n in NAMES
        ),
    )
