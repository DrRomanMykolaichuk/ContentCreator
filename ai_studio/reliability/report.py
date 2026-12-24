"""Audit the run, compare the decision rules and score changes against held-out controls."""

import argparse
from collections import Counter
from pathlib import Path

from ..models import fingerprint
from ..review import LEGACY, PROFILES, changes, revision
from .cases import benchmark
from .run import load, save

METHODS = ("rules", "blind", "critic", "combined")


def flags(report):
    if set(report.get("profiles", {})) != set(PROFILES) or not report.get("critic"):
        raise ValueError("Missing independent review")
    if len(report["student"]) != 2:
        raise ValueError("Missing expert answer")
    return dict(
        rules=bool(report["studio"]["blocks"]),
        blind=any(not a["correct"] for a in report["student"]),
        critic=report["critic"]["verdict"] == "BLOCK",
        combined=bool(report["problems"]),
    )


def score(rows, method):
    cells = Counter()
    for row in rows:
        actual = row["condition"] != "clean"
        predicted = row["blocked"][method]
        cells[("T" if predicted == actual else "F") + ("P" if predicted else "N")] += 1
    return {k: cells[k] for k in ("TP", "FN", "FP", "TN")}


def paired(rows):
    # Change in gating relative to the matching clean version, not merely a BLOCK on a defective variant.
    controls = {r["topic"]: r for r in rows if r["condition"] == "clean"}
    result = {}
    for method in METHODS:
        counts = Counter()
        for r in rows:
            if r["condition"] == "clean":
                continue
            first = controls[r["topic"]]["blocked"][method]
            second = r["blocked"][method]
            counts[
                ("block" if first else "allow")
                + "_to_"
                + ("block" if second else "allow")
            ] += 1
        result[method] = {
            k: counts[k]
            for k in (
                "allow_to_block",
                "block_to_allow",
                "block_to_block",
                "allow_to_allow",
            )
        }
    return result


def describe(rows):
    # Descriptive variability only. Samples within each topic are dependent.
    topics = sorted({r["topic"] for r in rows})
    return {t: score([r for r in rows if r["topic"] != t], "combined") for t in topics}


def summarize(folder):
    cfg = load(folder / "config.json")
    examples = list(benchmark())
    if cfg["inputs"] != fingerprint(examples):
        raise ValueError("Inputs changed")
    rows = []
    calls = {}
    transient = []
    for t, v, job, reference in examples:
        before, after = [
            load(folder / f"{t}-{v}-{phase}.json") for phase in ("initial", "final")
        ]
        expected = revision({**job, **cfg["models"]}, LEGACY)
        if (
            before["review"]["revision"] != expected
            or before["edits"]
            or before["differences"] != changes(reference, job["course"])
        ):
            raise ValueError("Initial revision mismatch")
        if (v == "clean") != (not before["differences"]):
            raise ValueError("Invalid control")
        if len(before["differences"]) > 1:
            raise ValueError("Multiple mutations")
        if after["attempts"]:
            if after["attempts"][0]["original"] != before["review"]:
                raise ValueError("Inconsistent initial replay")
        elif before["review"] != after["review"]:
            raise ValueError("Unexpected variation")
        for part, phase in ((before, "initial"), (after, "final")):
            if (part["topic"], part["variant"], part["phase"]) != (t, v, phase):
                raise ValueError("Mixed sample")
            if part["eligible"] == flags(part["review"])["combined"]:
                raise ValueError("Inconsistent gate")
            for entry in part["calls"]:
                uid = entry.get("record")
                if not uid:
                    transient.append(entry)
                    continue
                raw = load(folder / "requests" / f"{uid}.json")
                if (
                    raw["fingerprint"] != uid
                    or raw["stats"]["request_hash"] != entry["request_hash"]
                ):
                    raise ValueError("Changed evidence")
                calls.setdefault(
                    uid,
                    dict(
                        role=entry["role"],
                        model=entry["model"],
                        hash=entry["request_hash"],
                        valid=entry["valid"],
                        seconds=entry["seconds"],
                        response_hash=fingerprint(raw["raw"]),
                        response=raw["raw"],
                    ),
                )
        corrected = (
            bool(after["edits"]) and not after["differences"] and after["eligible"]
        )
        attempts = [
            dict(
                accepted=x["accepted"],
                changes=x["changes"],
                rejected=x.get("rejected", []),
            )
            for x in after["attempts"]
        ]
        initial = before["review"]
        rows.append(
            dict(
                topic=t,
                condition=v,
                revision=expected,
                blocked=flags(initial),
                defect=before["differences"],
                choice=[a["option"] for a in initial["student"]],
                expert_reason=initial["profiles"]["expert"]["reason"],
                critic=initial["critic"],
                problems=initial["problems"],
                attempts=attempts,
                edits=after["edits"],
                differences=after["differences"],
                eligible=after["eligible"],
                restored=corrected,
                final_revision=after["review"]["revision"],
                final_problems=after["review"]["problems"],
                records={
                    x["phase"]: [q["record"] for q in x["calls"] if "record" in q]
                    for x in (before, after)
                },
            )
        )
    return dict(
        config=cfg,
        unique_requests=len(calls),
        api_seconds=round(sum(x["seconds"] for x in calls.values()), 3),
        unrecorded_errors=transient,
        counts={k: score(rows, k) for k in METHODS},
        paired=paired(rows),
        omit_one_topic=describe(rows),
        initial_expert_hits=sum(
            int(a["option"] == b["blocks"][0]["key"])
            for t, v, _, ref in examples
            if v == "clean"
            for a, b in zip(
                load(folder / f"{t}-clean-initial.json")["review"]["student"],
                ref["lessons"][1:],
                strict=True,
            )
        ),
        accepted_changes=sum(bool(x["edits"]) for x in rows),
        exact_repairs=sum(x["restored"] for x in rows),
        clean_changed=sum(bool(x["edits"]) and x["condition"] == "clean" for x in rows),
        eligible_with_differences=sum(
            bool(x["differences"]) and x["eligible"] for x in rows
        ),
        rows=rows,
        requests=calls,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    data = summarize(args.directory)
    save(args.output, data)
    print({k: v for k, v in data.items() if k not in ("config", "rows", "requests")})
