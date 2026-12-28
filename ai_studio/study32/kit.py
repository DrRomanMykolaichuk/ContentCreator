"""The private ledger contains complete decisions. Only summary.json is published."""

from ..models import dump
from ..reliability.run import save
from ..study29.kit import table
from ..study30.kit import offline
from ..study31.kit import task_fields
from .protocol import HERE, LEAD, base, old


def page(data):
    payload = dump({k: data[k] for k in ("summary", "rows", "probes", "examples")})
    return offline(HERE, payload.replace("<", "\\u003c"))


def write(data, folder):
    folder.mkdir(parents=True, exist_ok=True)
    save(folder / "summary.json", data["summary"])
    (folder / "Review-32.html").write_text(page(data), encoding="utf8")
    common = [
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
        folder / "Calibration-48.csv",
        common,
        [task_fields(r) for r in data["training"]],
    )
    judge = data["judge"]
    columns = [
        "family",
        "position",
        "panel30",
        "panel31",
        "topic",
        "off_topic",
        "pair",
        "conflicts",
        "without_rules",
        "panel32",
        "exploratory_without_pair",
        "attempts",
        "route",
        "right_field",
    ]

    def decisions(r):
        x = r["review"]
        return task_fields(r) + [
            r.get("family"),
            r.get("position"),
            r["baseline_panel"],
            r["panel31"],
            x["topic"],
            x["off_topic"],
            x["pair"],
            dump(x["conflicts"]),
            r["without_rules"],
            r["decision"],
            r["without_pair"],
            len(r["attempts"]),
            r.get("route"),
            r.get("right_field"),
        ]

    for key, name in [("rows", "Paired-120"), ("probes", "Regression-6")]:
        table(
            folder / (name + ".csv"),
            common + columns,
            [decisions(r) for r in data[key]],
        )
    table(
        folder / "Plausibility-2.csv",
        ["code", "text", "shape", "lead", "reviewer", "credible"],
        [
            [
                r["code"],
                r["text"],
                r["shape"],
                r["screen"][LEAD],
                r["screen"].get(judge),
                r["credible"],
            ]
            for r in data["examples"]
        ],
    )
    attempts, findings = [], []

    def add(r, phase, item, answers, parts):
        t = item["task"]
        units = {
            **{f"option{i}": x for i, x in enumerate(t["options"])},
            **{f"claim{i}": x for i, x in enumerate(parts)},
        }
        for model, votes in answers.items():
            for k, v in votes.items():
                findings.append([r["code"], phase, model, k, units[k], v])

    for r in data["training"]:
        add(r, "calibrate", r, r["votes"], base.claims(r["task"]["feedback"]))
    for r in data["rows"] + data["probes"]:
        t = r["task"]
        add(r, "whole", r, r["whole"], base.claims(t["feedback"]))
        add(r, "parts", r, r["votes"], r["parts"])
        add(r, "resolve", r, {LEAD: r["checks"]}, r["parts"])
        add(r, "context", r, {LEAD: r["review"]["context"]}, r["parts"])
        for i, a in enumerate(r["attempts"], 1):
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
                    dump(a["conflicts"]),
                    a["shape"],
                    a["screen"].get(LEAD),
                    a["screen"].get(judge),
                    a["credible"],
                    a["screen_veto"],
                    a["passed"],
                    a["reason"],
                    a["stop"],
                ]
            )
            if a["votes"]:
                add(r, f"recheck{i}", a, a["votes"], old.atoms(a["task"]["feedback"]))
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
            "audit",
            "verified",
            "conflicts",
            "shape",
            "screen_lead",
            "screen_reviewer",
            "credible",
            "screen_veto",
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
