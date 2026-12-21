"""Exploratory follow-up. Compare the expert's choices after rotating options as a unit."""

import argparse
import time
from copy import deepcopy
from pathlib import Path

from .. import models
from ..knowledge import chunks
from ..models import fingerprint
from ..review import profile
from .cases import benchmark
from .report import paired, score
from .run import load, save


def rotate(course, n):
    result = deepcopy(course)
    for lesson in result["lessons"]:
        if lesson["mode"] != "score":
            continue
        b = lesson["blocks"][0]
        opts = b["options"].splitlines()
        b["key"] = str((int(b["key"]) - 1 - n) % len(opts) + 1)
        b["options"] = "\n".join(opts[n:] + opts[:n])
    return result


def restore_index(v, n):
    return v if v == "unclear" else str(1 + (int(v) - 1 + n) % 3)


def isolate(course, index):
    # The real profile rotates its second question by one. Preserve that visible
    # order when we remove the other item. The remaining JSON field is case_1.
    rotated = rotate(course, index)
    rotated["lessons"] = [rotated["lessons"][0], rotated["lessons"][index + 1]]
    return rotated


def probe(folder):
    folder.mkdir(exist_ok=True, parents=True)
    for t, v, job, control in benchmark():
        if v != "clean":
            continue
        job["reviewer"] = models.identify(job["brief"]["reviewer"])
        for offset in (1, 2, "single0", "single1"):
            path = folder / f"{t}-{offset}.json"
            if path.exists():
                continue
            job["calls"] = []
            rotated = (
                rotate(control, offset)
                if isinstance(offset, int)
                else isolate(control, int(offset[-1]))
            )
            answer = profile(
                job,
                rotated,
                chunks(job["brief"]["source"]),
                "expert",
                lambda step: print(
                    time.strftime("%H:%M:%S"), t, offset, step, flush=True
                ),
            )
            if job["reviewer"] != models.identify(job["brief"]["reviewer"]):
                raise ValueError("Reviewer changed")
            save(
                path,
                dict(
                    topic=t,
                    model=job["reviewer"],
                    offset=offset,
                    input=fingerprint(rotated),
                    answers=answer,
                    calls=job["calls"],
                ),
            )


def counterfactual(samples, results):
    # Replay the initial decision only. Re-use the measured Studio and critic flags.
    # No repair or subsequent model response is inferred.
    isolated = {(x["topic"], x["number"]): x["isolated"] for x in samples}
    table = {(r["topic"], r["condition"]): r for r in results["rows"]}
    rows = []
    for topic, variant, job, _ in benchmark():
        flags = table[topic, variant]["blocked"]
        differs = any(
            isolated[topic, n] != lesson["blocks"][0]["key"]
            for n, lesson in enumerate(job["lessons"][1:], 1)
        )
        rows.append(
            dict(
                topic=topic,
                condition=variant,
                blocked={
                    **flags,
                    "blind": differs,
                    "combined": bool(differs or flags["rules"] or flags["critic"]),
                },
            )
        )
    return dict(
        counts=score(rows, "combined"),
        paired=paired(rows)["combined"],
        description="Recomputed initial gate with isolated expert choices. Repairs not simulated.",
    )


def combine(folder, results):
    samples = []
    calls = []
    for t, v, job, c in benchmark():
        if v != "clean":
            continue
        base = next(
            r for r in results["rows"] if r["topic"] == t and r["condition"] == "clean"
        )
        orders = [base["choice"]]
        for n in [1, 2]:
            r = load(folder / f"{t}-{n}.json")
            if (
                r["topic"] != t
                or r["offset"] != n
                or r["input"] != fingerprint(rotate(c, n))
                or r["model"] != results["config"]["models"]["reviewer"]
            ):
                raise ValueError("Incompatible series")
            orders.append(
                [restore_index(a["option"], n) for a in r["answers"]["answers"]]
            )
            calls.append(r)
        for number, choices in enumerate(zip(*orders, strict=True), 1):
            key = c["lessons"][number]["blocks"][0]["key"]
            i = number - 1
            record = load(folder / f"{t}-single{i}.json")
            if (
                record["topic"] != t
                or record["offset"] != f"single{i}"
                or record["input"] != fingerprint(isolate(c, i))
                or record["model"] != results["config"]["models"]["reviewer"]
            ):
                raise ValueError("Incompatible isolated item")
            calls.append(record)
            isolated = restore_index(record["answers"]["answers"][0]["option"], i)
            samples.append(
                dict(
                    topic=t,
                    number=number,
                    labels=list(choices),
                    isolated=isolated,
                    expected=key,
                    stable=len(set(choices)) == 1 and "unclear" not in choices,
                    correct=sum(v == key for v in choices),
                )
            )
    return dict(
        design="exploratory, offset 0 from paired-v1, two additional permutations and two isolated items per topic",
        input_series=results["config"]["inputs"],
        isolated_gate=counterfactual(samples, results),
        isolated_correct=sum(x["isolated"] == x["expected"] for x in samples),
        stable_count=sum(x["stable"] for x in samples),
        stable_correct=sum(x["correct"] == 3 for x in samples),
        majority_correct=sum(x["correct"] >= 2 for x in samples),
        items=samples,
        additional_calls=calls,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument("--results", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.results:
        if not args.out:
            parser.error("Set --out to the combined probe report.")
        save(args.out, combine(args.directory, load(args.results)))
    else:
        probe(args.directory)
