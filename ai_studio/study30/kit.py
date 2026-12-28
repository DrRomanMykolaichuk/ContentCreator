"""Offline study report, machine-readable results and bound call inventory."""

from ..models import dump
from ..reliability.run import save
from ..study29.kit import table
from .protocol import HERE, claims


def page(result):
    data = dump({"summary": result["summary"], "rows": result["rows"]}).replace(
        "<", "\\u003c"
    )
    return offline(HERE, data)


def offline(folder, data):
    """Bundle shared styles and DOM helpers while preserving the 3.0 report bytes."""
    template = (folder / "report.html").read_text(encoding="utf8")
    css = (HERE / "report.css").read_text(encoding="utf8")
    helpers = (HERE / "elements.js").read_text(encoding="utf8")
    script = (folder / "view.js").read_text(encoding="utf8")
    script = script.replace("/*__ELEMENTS__*/", helpers)
    return (
        template.replace("__CSS__", css)
        .replace("__SCRIPT__", script)
        .replace("__RESULT__", data)
    )


def write(result, folder):
    folder.mkdir(parents=True, exist_ok=True)
    save(folder / "summary.json", result["summary"])
    audit, edits, votes = [], [], []

    def log(r, stage, item):
        task = item["task"]
        units = {
            **{f"option{i}": v for i, v in enumerate(task["options"])},
            **{f"claim{i}": v for i, v in enumerate(claims(task["feedback"]))},
        }
        for name, answers in item["votes"].items():
            for slot, answer in answers.items():
                votes.append([r["code"], stage, name, slot, units[slot], answer])

    for r in result["training"]:
        log(r, "calibrate", r)
    table(
        folder / "Calibration-48.csv",
        [
            "code",
            "group",
            "language",
            "target",
            "question",
            "A",
            "B",
            "key",
            "feedback",
        ],
        [
            [
                r["code"],
                r["topic"],
                r["task"]["lang"],
                r["truth"],
                r["task"]["question"],
                *r["task"]["options"],
                r["task"]["key"],
                r["task"]["feedback"],
            ]
            for r in result["training"]
        ],
    )
    for r in result["rows"]:
        task = r["task"]
        audit.append(
            [
                r["code"],
                r["topic"],
                task["lang"],
                r["truth"],
                r["target"],
                r["evidence"]["title"],
                task["question"],
                *task["options"],
                task["key"],
                task["feedback"],
                r["baseline"],
                r["decision"],
                r["independent"],
                r["panel"],
                len(r["attempts"]),
                r["route"],
                r["right_field"],
            ]
        )
        log(r, "initial", r)
        for i, a in enumerate(r["attempts"], 1):
            original = (
                task["feedback"]
                if a["field"] == "feedback"
                else task["options"][int(task["key"] == "A")]
            )
            edits.append(
                [
                    r["code"],
                    i,
                    r["truth"],
                    r["decision"],
                    a["field"],
                    original,
                    a["text"],
                    a["guard"],
                    a["primary"],
                    a["independent"],
                    a["passed"],
                    a["reason"],
                    r["right_field"],
                ]
            )
            if a["votes"]:
                log(r, f"recheck{i}", a)

    table(
        folder / "Paired-120.csv",
        [
            "code",
            "group",
            "language",
            "target",
            "rule",
            "retrieved",
            "question",
            "A",
            "B",
            "key",
            "feedback",
            "2.9",
            "3.0",
            "independent",
            "panel",
            "attempts",
            "route",
            "right_field",
        ],
        audit,
    )
    table(
        folder / "Attempts.csv",
        [
            "code",
            "iteration",
            "target",
            "diagnosis",
            "field",
            "original",
            "suggested",
            "guard",
            "primary",
            "independent",
            "candidate",
            "reason",
            "right_field",
        ],
        edits,
    )
    table(
        folder / "Findings.csv",
        ["code", "phase", "model", "slot", "text", "vote"],
        votes,
    )
    table(
        folder / "ResponseMap.csv",
        ["stage", "code", "model", "slot", "record_id"],
        result["links"],
    )
    (folder / "Review-30.html").write_text(page(result), encoding="utf8")
