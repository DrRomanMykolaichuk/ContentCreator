"""Exploratory second presentation. This result never changes the release decision."""

import argparse
from copy import deepcopy
from pathlib import Path

from .. import models
from ..multistep import reduce_question
from ..reliability.run import load, save
from ..study22 import base
from ..study23.blind import questions
from .calls import blind, collect, token, validate
from .cases import FAMILIES, TITLES, example
from .report import replay
from .router import policy

PHASE = "first-step/1"


def simplify(job, index):
    """Reduce only the first operation without consulting keys, answers or feedback."""
    reduced = deepcopy(job)
    q = questions(reduced["course"])[index]
    method, item = reduce_question(q, [job["brief"]["source"]])
    q["body"] = item["body"]
    if method == "net":
        # The new budget is already net of the reserve. Do not subtract twice.
        reduced["brief"]["source"] = base(10 + int(job["brief"]["lang"] == "en"))[
            "brief"
        ]["source"]
    elif method == "group":
        reduced["brief"]["source"] = (
            "Multiply the two numbers."
            if job["brief"]["lang"] == "en"
            else "Перемножте два числа."
        )
    return reduced


def tasks():
    for i in range(len(TITLES)):
        for index in (1, 2):
            yield (
                PHASE,
                f"H{i + 1:02}",
                f"expert{index}",
                blind(simplify(example(i), index), index),
            )


def compare(evidence, second):
    replay(evidence)
    seen = set()
    stats = {}
    for entry in policy():
        identity = entry["identity"]
        by_family = {}
        for offset, f in enumerate(FAMILIES):
            counts = {
                "before": 0,
                "after": 0,
                "questions": 0,
                "both": 0,
                "gained": 0,
                "lost": 0,
                "neither": 0,
            }
            for i in range(offset * 4, offset * 4 + 4):
                job = example(i)
                values = [[], []]
                for j, q in enumerate(questions(job["course"])[1:], 1):
                    truth = q["options"].splitlines()[int(q["key"]) - 1]
                    for k, (phase, source, records) in enumerate(
                        [
                            ("initial", job, evidence["records"]),
                            (PHASE, simplify(job, j), second),
                        ]
                    ):
                        query = blind(source, j)
                        key = token(
                            identity, phase, f"H{i + 1:02}", f"expert{j}", query
                        )
                        if k == 1:
                            seen.add(key)
                        answer = validate(records[key], identity, query)["answer"]
                        values[k].append(answer == truth)
                old, new = map(all, values)
                counts["before"] += sum(values[0])
                counts["after"] += sum(values[1])
                counts["questions"] += 2
                counts[
                    "both"
                    if old and new
                    else "lost"
                    if old
                    else "gained"
                    if new
                    else "neither"
                ] += 1
            by_family[f] = counts
        stats[identity["model"]] = by_family
    if set(second) != seen:
        raise ValueError("Unmatched first-step responses")
    return {
        "probe": PHASE,
        "valid": len(seen),
        "scores": stats,
        "retries": sum(x["retries"] for x in second.values()),
    }


def run(folder):
    calls = folder / "assisted"
    folder.mkdir(parents=True, exist_ok=True)
    records = {}
    for entry in policy():
        identity = entry["identity"]
        if models.identify(identity["model"]) != identity:
            raise ValueError("Changed weights")
        collect(calls, identity, tasks())
        for req in tasks():
            key = token(identity, *req)
            records[key] = load(calls / (key + ".json"))
    result = compare(load(folder / "evidence.json"), records)
    log = {"records": records, "summary": result}
    save(folder / "first-step.json", dict(**log, checksum=models.fingerprint(log)))
    return result


def check(folder):
    log = load(folder / "first-step.json")
    if log.pop("checksum") != models.fingerprint(log):
        raise ValueError("Changed first-step evidence")
    summary = compare(load(folder / "evidence.json"), log["records"])
    if summary != log["summary"]:
        raise ValueError("Changed diagnostic")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["run", "replay"])
    parser.add_argument("--directory", type=Path, required=True)
    args = parser.parse_args()
    print((run if args.action == "run" else check)(args.directory))
