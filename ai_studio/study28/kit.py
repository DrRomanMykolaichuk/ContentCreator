"""Offline dashboard and exported ledger, one row per card and model."""

import csv
from pathlib import Path

from ..models import dump
from ..reliability.run import save
from .protocol import NAMES, citation

HERE = Path(__file__).parent


def page(result):
    template = (HERE / "report.html").read_text(encoding="utf8")
    script = (HERE / "view.js").read_text(encoding="utf8")
    return template.replace("__VIEW__", script).replace(
        "__REPORT__", dump(result).replace("<", "\\u003c")
    )


def write(result, folder):
    folder.mkdir(parents=True, exist_ok=True)
    save(folder / "summary.json", result["summary"])
    (folder / "Review-28.html").write_text(page(result), encoding="utf8")
    with (folder / "Audit-120.csv").open("w", encoding="utf-8-sig", newline="") as file:
        out = csv.writer(file)
        out.writerow(
            [
                "topic",
                "code",
                "lang",
                "focus",
                "expected",
                "key",
                "majority",
                "used",
                "after_majority",
                *[
                    f"{n}_{k}"
                    for n in NAMES
                    for k in ("verdict", "before_order", "forward", "reversed", "after")
                ],
            ]
        )
        for r in result["rows"]:
            values = []
            for n in NAMES:
                read = r["before"][n]
                values.extend(
                    [
                        read["result"],
                        read["grounded"],
                        *read["codes"][2:4],
                        r["after"][n]["result"] if r["after"] else "",
                    ]
                )
            out.writerow(
                [
                    r["topic"],
                    r["code"],
                    r["lang"],
                    r["task"]["focus"],
                    r["truth"],
                    r["task"]["key"],
                    r["before"]["panel"]["result"],
                    r["before"]["panel"]["used"],
                    r["after"]["panel"]["result"] if r["after"] else "",
                    *values,
                ]
            )
    with (folder / "References.csv").open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:
        out = csv.writer(file)
        out.writerow(
            [
                "code",
                "stage",
                "model",
                "field",
                "code_from_model",
                "checked",
                "source",
                "verbatim",
                "reference_role_matches",
            ]
        )
        for r in result["rows"]:
            for phase, t in [("before", r["task"]), ("after", r["original"])]:
                if not r[phase]:
                    continue
                for n in NAMES:
                    read = r[phase][n]
                    for i, (field, j) in enumerate(
                        [("A", 0), ("B", 1), ("feedback", 4)]
                    ):
                        code = read["codes"][j]
                        src = citation(t, code) or {}
                        out.writerow(
                            [
                                r["code"],
                                phase,
                                n,
                                field,
                                code,
                                read["checked"][i],
                                src.get("source", ""),
                                src.get("quote", ""),
                                src.get("matches", ""),
                            ]
                        )
