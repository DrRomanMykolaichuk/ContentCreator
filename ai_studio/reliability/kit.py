"""Build a private two-reader kit. Keep the coordinator page separate from the raters."""

import argparse
import json
import random
import zipfile
from pathlib import Path

from ..models import fingerprint
from .cases import CONDITIONS, TOPICS, benchmark

HERE = Path(__file__).parent
VERSION = "paired-v1"


def materials(results):
    samples = list(benchmark())
    if results["config"]["inputs"] != fingerprint(samples):
        raise ValueError("Wrong series")
    dataset = fingerprint(samples)[:16]
    rng = random.Random(12212026)
    projects = {}
    tasks = {}
    for t, v, j, ref in samples:
        lessons = j["course"]["lessons"]

        def item(b):
            return dict(body=b["body"], options=b["options"].splitlines())

        if v == "clean":
            tasks[t] = dict(
                title=j["course"]["title"],
                goal=j["course"]["goal"],
                rule=j["brief"]["source"],
                audience=j["course"]["audience"],
                questions=[item(l["blocks"][0]) for l in lessons[1:]],
            )
        items = [lessons[0]["blocks"][1]] + [l["blocks"][0] for l in lessons[1:]]
        projects[t, v] = dict(
            topic=t,
            items=[
                dict(**item(b), selected=int(b["key"]), feedback=b["feedback"])
                for b in items
            ],
        )
    order = list(projects)
    rng.shuffle(order)
    codes = {key: "R" + f"{i + 1:02}" for i, key in enumerate(order)}
    common = dict(dataset=dataset, version=VERSION)
    topics = [t["id"] for t in TOPICS]
    rng.shuffle(topics)
    variants = list(CONDITIONS)
    rng.shuffle(variants)
    # Interleave repeated topics; each block has one of every topic and condition.
    sequence = [
        (topic, variants[(i + row) % 4])
        for row in range(4)
        for i, topic in enumerate(topics)
    ]
    result_map = {(r["topic"], r["condition"]): r for r in results["rows"]}
    if set(result_map) != set(codes) or len(results["rows"]) != len(codes):
        raise ValueError("Incomplete results")
    cards = {codes[k]: projects[k] for k in order}
    packets = []
    for slot in ["A", "B"]:
        reverse = slot == "B"
        packet = dict(
            **common,
            reader=slot,
            tasks=tasks,
            cards=cards,
            order=[codes[k] for k in (sequence[::-1] if reverse else sequence)],
            topics=topics[::-1] if reverse else topics,
        )
        packets.append(packet)
    answers = {
        t: [int(l["blocks"][0]["key"]) for l in ref["lessons"][1:]]
        for t, v, _, ref in samples
        if v == "clean"
    }
    coordinator = dict(
        **common,
        answers=answers,
        tasks=tasks,
        cards=cards,
        run=results.get("counts"),
        paired=results.get("paired"),
        diagnostics={
            codes[key]: {
                field: r[field]
                for field in (
                    "blocked",
                    "choice",
                    "expert_reason",
                    "critic",
                    "eligible",
                    "differences",
                    "edits",
                    "attempts",
                )
                if field in r
            }
            for key, r in result_map.items()
        },
        rows=[
            dict(
                code=codes[t, v],
                topic=t,
                title=tasks[t]["title"],
                condition=v,
                blocked=result_map[t, v]["blocked"]["combined"],
                repaired=result_map[t, v]["restored"],
            )
            for t, v in order
        ],
    )
    return packets, coordinator


def page(template, payload):
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace(
        "<", "\\u003c"
    )
    html = (
        (HERE / "shell.html")
        .read_text(encoding="utf-8")
        .replace("/*APPLICATION*/", (HERE / template).read_text(encoding="utf-8"))
    )
    return html.replace("/*PAYLOAD*/", raw)


def build(results, archive, probe=None):
    packets, coordinator = materials(results)
    if probe:
        if {x["topic"] for x in probe["items"]} != set(coordinator["tasks"]) or len(
            probe["items"]
        ) != 8:
            raise ValueError("Wrong order probe")
        if probe["input_series"] != results["config"]["inputs"]:
            raise ValueError("Wrong case fingerprint")
        coordinator["probe"] = probe["items"]
        coordinator["comparison"] = probe["isolated_gate"]["counts"]
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        for packet in packets:
            z.writestr(
                "Reader-" + packet["reader"] + ".html", page("reader.js", packet)
            )
        z.writestr("Coordinator.html", page("coordinator.js", coordinator))
        z.writestr("START-UK.txt", (HERE / "instructions.txt").read_bytes())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("results", type=Path)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--probe", type=Path)
    args = parser.parse_args()
    build(
        json.loads(args.results.read_text(encoding="utf-8")),
        args.archive,
        json.loads(args.probe.read_text(encoding="utf-8")) if args.probe else None,
    )
