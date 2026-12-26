"""Self-contained report and inspectable tabular export. No external scripts."""

import csv
from pathlib import Path

from ..models import dump
from ..reliability.run import save
from .protocol import NAMES

HERE = Path(__file__).parent


def page(result):
    text = (HERE / "report.html").read_text(encoding="utf8")
    return text.replace("__REPORT__", dump(result).replace("<", "\\u003c"))


def write(result, folder):
    folder.mkdir(exist_ok=True, parents=True)
    save(folder / "summary.json", result["summary"])
    (folder / "Review-27.html").write_text(page(result), encoding="utf8")
    with (folder / "Audit-120.csv").open("w", encoding="utf-8-sig", newline="") as file:
        out = csv.writer(file)
        fields = ["rules", *NAMES, "panel", "adaptive"]
        out.writerow(
            [
                "topic",
                "code",
                "material",
                "lang",
                "expected",
                "condition",
                "key",
                "route",
                *["blind_" + s for s in NAMES],
                *fields,
                "changed",
                "recheck_route",
                *["recheck_" + s for s in fields],
            ]
        )
        for row in result["rows"]:
            a = row["first"]
            b = row["again"]
            out.writerow(
                [
                    row["id"],
                    row["code"],
                    row["loc"],
                    row["lang"],
                    row["truth"],
                    row["sub"],
                    row["task"]["key"],
                    a["stage"],
                    *[a["votes"][n][0] for n in NAMES],
                    *[a["labels"][n] for n in fields],
                    ",".join(
                        k for k in row["task"] if row["task"][k] != row["baseline"][k]
                    ),
                    b["stage"] if b else "",
                    *[b["labels"][n] if b else "" for n in fields],
                ]
            )
