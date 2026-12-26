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


def materials(results, samples=None, *, paired26=False):
    extended = samples is not None
    samples = list(benchmark()) if samples is None else samples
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
    common = dict(dataset=dataset, version="paired-v2" if extended else VERSION)
    topics = list(tasks) if extended else [t["id"] for t in TOPICS]
    rng.shuffle(topics)
    variants = list(CONDITIONS)
    rng.shuffle(variants)
    # Interleave topics. Each topic rotates through every condition once.
    sequence = [
        (topic, variants[(i + row) % len(variants)])
        for row in range(len(variants))
        for i, topic in enumerate(topics)
    ]
    if paired26:
        # Balance positions without assuming the same fourth condition in every topic.
        rows = {t: [v for a, v in projects if a == t] for t in topics}
        if not all(len(variants)==4 for variants in rows.values()):
            raise ValueError("Expected four matched variants per topic")
        for variants in rows.values():
            rng.shuffle(variants)
        sequence = [(t,rows[t][i]) for i in range(4) for t in topics]
        common["version"] = "paired-v26"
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
        experiment=results.get("summary"),
        paired24=results.get("paired24"),
        run=results.get("counts"),
        paired=results.get("paired"),
        diagnostics={
            codes[key]: {
                field: r[field]
                for field in (
                    "blocked",
                    "choice",
                    "choices",
                    "proposal_matches",
                    "expert_reason",
                    "critic",
                    "eligible",
                    "differences",
                    "edits",
                    "codes",
                    "decision",
                    "recheck",
                    "proposed",
                    "route",
                    "comparisons",
                    "baseline",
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
    script = (HERE / template).read_text(encoding="utf-8")
    if template == "coordinator.js" and payload.get("experiment"):
        script += "\n" + (HERE.parent / "study23" / "dashboard.js").read_text(
            encoding="utf8"
        )
    if template == "coordinator.js" and payload.get("paired24"):
        script += "\n" + (HERE.parent / "study24" / "dashboard.js").read_text(
            encoding="utf8"
        )
    if template == "coordinator.js" and payload.get("study25"):
        script += "\n" + (HERE.parent/"study25"/"dashboard.js").read_text(encoding="utf8")
    if template == "coordinator.js" and payload.get("study26"):
        script += "\n" + (HERE.parent/"study26"/"dashboard.js").read_text(encoding="utf8")
    html = (
        (HERE / "shell.html")
        .read_text(encoding="utf-8")
        .replace("/*APPLICATION*/", script)
    )
    return html.replace("/*PAYLOAD*/", raw)


def build(results, archive, probe=None, *, samples=None):
    packets, coordinator = materials(results, samples)
    instructions = (HERE / "instructions.txt").read_text(encoding="utf8")
    if samples is not None:
        instructions = (
            instructions.replace("2.1", "2.2")
            .replace("8 завдань", "60 завдань")
            .replace("16 версій", "120 версій")
            .replace("чотири теми", "тридцять тем")
            .replace(
                "блокування AI Studio до виправлень",
                "блокування програмними правилами 2.2 без моделей",
            )
            + "\nПлануйте кілька сеансів. Робіть перерви після кожних 10 тем або 30 версій. "
            "Зберігайте чернетку перед перервою. Не передавайте відповіді через відкритий репозиторій.\n"
        )
    if coordinator["experiment"]:
        instructions = instructions.replace("2.2", "2.3").replace(
            "програмними правилами 2.3 без моделей",
            "у повному циклі 2.3 та зіставлення з рішеннями моделей",
        )
    if coordinator.get("paired24"):
        instructions = instructions.replace("2.3", "2.4") + (
            "\nПанель зіставляє дві перевірені серії. Імпортуйте підсумкові файли "
            "обох експертів для розрахунку узгодженості з кожною моделлю.\n"
        )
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
        z.writestr("START-UK.txt", instructions.encode("utf8"))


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
