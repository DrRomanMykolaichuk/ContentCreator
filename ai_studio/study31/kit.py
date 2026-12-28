"""Read-only, offline evidence ledger. Do not include these exports in public commits."""

from ..models import dump
from ..reliability.run import save
from ..study29.kit import table
from ..study30.kit import offline
from .protocol import HERE, atoms, base


def page(data):
    payload = dump({k: data[k] for k in ("summary", "rows", "challenge")}).replace(
        "<", "\\u003c"
    )
    return offline(HERE, payload)


def task_fields(row):
    t = row["task"]
    return [
        row["code"],
        row["topic"],
        t["lang"],
        row.get("truth"),
        row["evidence"]["text"],
        t["question"],
        *t["options"],
        t["key"],
        t["feedback"],
    ]


def write(data, folder):
    folder.mkdir(parents=True, exist_ok=True)
    save(folder / "summary.json", data["summary"])
    (folder / "Review-31.html").write_text(page(data), encoding="utf8")
    cols = [
        "code",
        "group",
        "lang",
        "truth",
        "source",
        "question",
        "A",
        "B",
        "key",
        "feedback",
    ]
    table(
        folder / "Calibration-48.csv", cols, [task_fields(r) for r in data["training"]]
    )
    table(
        folder / "Paired-120.csv",
        cols
        + [
            "position",
            "initial30",
            "arbiter30",
            "panel30",
            "initial31",
            "arbiter31",
            "panel31",
            "disputes",
            "attempts",
            "route",
            "right_field",
        ],
        [
            task_fields(r)
            + [
                r["position"],
                r["baseline"],
                r["baseline_check"],
                r["baseline_panel"],
                r["primary"],
                r["independent"],
                r["decision"],
                len(r["checks"]),
                len(r["attempts"]),
                r["route"],
                r["right_field"],
            ]
            for r in data["rows"]
        ],
    )
    table(
        folder / "N01a.csv",
        cols + ["anchor", "audit", "passed"],
        [
            task_fields(r) + [r["anchor"], r.get("audit"), r["passed"]]
            for r in data["challenge"]
        ],
    )
    attempts, findings = [], []

    def add(r, phase, item, section, parts):
        task = item["task"]
        units = {
            **{f"option{i}": v for i, v in enumerate(task["options"])},
            **{f"claim{i}": v for i, v in enumerate(parts(task["feedback"]))},
        }
        for model, votes in item[section].items():
            for key, v in votes.items():
                findings.append([r["code"], phase, model, key, units[key], v])

    for r in data["training"]:
        add(r, "calibrate", r, "votes", base.claims)
    for r in data["rows"] + data["challenge"]:
        add(r, "whole", r, "whole", base.claims)
        add(r, "parts", r, "votes", atoms)
        for slot, v in r.get("checks", {}).items():
            value = (
                r["task"]["options"][int(slot[-1])]
                if slot.startswith("option")
                else atoms(r["task"]["feedback"])[int(slot[5:])]
            )
            findings.append(
                [r["code"], "resolve", base.PRIMARY["model"], slot, value, v]
            )
        for i, a in enumerate(r.get("attempts", []), 1):
            t = r["task"]
            original = (
                t["feedback"]
                if a["field"] == "feedback"
                else t["options"][int(t["key"] == "A")]
            )
            attempts.append(
                [
                    r["code"],
                    i,
                    a["field"],
                    original,
                    a["text"],
                    a["guard"],
                    a["primary"],
                    a["independent"],
                    a.get("audit"),
                    a["verified"],
                    a["passed"],
                    a["reason"],
                    a["stop"],
                ]
            )
            if a["votes"]:
                add(r, f"recheck{i}", a, "votes", atoms)
    table(
        folder / "Attempts.csv",
        [
            "code",
            "round",
            "field",
            "original",
            "replacement",
            "guard",
            "primary",
            "arbiter",
            "source_verdict",
            "verified",
            "candidate",
            "reason",
            "stop",
        ],
        attempts,
    )
    table(
        folder / "Findings.csv",
        ["code", "phase", "model", "slot", "text", "vote"],
        findings,
    )
    table(
        folder / "ResponseMap.csv",
        ["stage", "code", "model", "slot", "record_id"],
        data["links"],
    )
