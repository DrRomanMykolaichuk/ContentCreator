"""Offline evidence for the author. The repository only needs the public summary."""
from ..models import dump
from ..reliability.run import save
from ..study29.kit import table
from ..study30.kit import offline
from ..study31.kit import task_fields
from .protocol import HERE, LEAD
from .report import METHODS


def page(data):
    payload = dump({"summary": data["summary"], "rows": data["rows"]})
    return offline(HERE, payload.replace("<", "\\u003c"))


def write(data, folder):
    folder.mkdir(parents=True, exist_ok=True)
    save(folder / "summary.json", data["summary"])
    save(folder / "Requests.json", data["queries"])
    (folder / "Review-33.html").write_text(page(data), encoding="utf8")
    common = ["code", "group", "lang", "truth", "source", "question", "A", "B", "key", "feedback"]
    table(folder / "Calibration-48.csv", common + ["reviewers", "referees"], [
        task_fields(r) + [dump(r["votes"]), dump(r["blind"])] for r in data["training"]
    ])
    decisions, attempts, findings = [], [], []
    for r in data["rows"]:
        x = r["audit33"]
        decisions.append(task_fields(r) + [
            r["position"], *(r[m] for m in METHODS), x["relation"],
            dump(x["referees"]), dump(x["conflicts"]), len(r["attempts"]),
            r["route"], r["right_field"],
        ])
        findings.append([
            r["code"], dump(r["whole"]), dump(r["votes"]), dump(r["checks"]),
            dump(r["review"]), dump(x),
        ])
        for i, a in enumerate(r["attempts"], 1):
            attempts.append([
                r["code"], i, a["field"], a["text"], a["guard"], dump(a["votes"]),
                a.get("audit"), dump(a["screen"]), a["shape"], dump(a["conflicts"]),
                a["full"].get(LEAD), a["full"].get(data["judge"]), a["full_pass"],
                a["passed"], a["stop"], a["reason"],
            ])
    table(folder / "Paired-120.csv", common + [
        "changed_part", "3.0", "3.1", "3.2", "3.3", "relation", "referees",
        "conflicts", "attempts", "route", "right_field",
    ], decisions)
    table(folder / "Attempts.csv", [
        "code", "round", "field", "text", "guard", "votes", "source", "screen",
        "length_ok", "conflicts", "full_primary", "full_independent", "full_pass",
        "candidate", "stop", "reason",
    ], attempts)
    table(folder / "Findings.csv", [
        "code", "whole", "parts", "checks", "context32", "arbitration33",
    ], findings)
    table(folder / "ResponseMap.csv", ["stage", "code", "model", "slot", "request"], data["links"])
