"""Ten isolated, coded model judgements per fixed three-item microcourse.

Use a fresh single-turn request for every cell, even when the model cannot
distinguish the mutations. Each on-disk record resumes only its own cell.
"""

import time
from concurrent.futures import ThreadPoolExecutor

from .. import models
from ..reliability.run import load, save
from ..review import PROFILES
from ..study22 import samples
from .blind import questions

SPECIAL = {
    "facts": "Check statements, numbers and examples against the rule. Locate a factual conflict. Hypothetical inputs are allowed.",
    "alignment": "Check if solving the scored tasks directly demonstrates the goal. Flag irrelevant or vocabulary-only assessment.",
    "feedback": "Verify each explanation, including practice, against the rule and options. Identify a false explanation even for a correct key.",
    "critic": "Audit all three items for incorrect keys, misleading explanations, accuracy and fair assessment. Recalculate each answer.",
}
LANES = (*PROFILES, *SPECIAL)
PROTOCOL = "cc.study/2.3.2"


def numbered(opts):
    return " | ".join(f"{i}={v}" for i, v in enumerate(opts, 1))


def prompt(job, role):
    course = job["course"]
    qs = questions(course)
    rule = job["brief"]["source"]
    if role in PROFILES:
        style = PROFILES[role][1]
        parts = []
        if role != "shortcut":
            parts.append("Rule: " + rule)
        orders = []
        for i, b in enumerate(qs[1:]):
            opts = b["options"].splitlines()
            shift = (list(PROFILES).index(role) + i) % len(opts)
            order = [(j + shift) % len(opts) for j in range(len(opts))]
            orders.append(order)
            parts.append(f"Q{i + 1}. {b['body']} " + numbered([opts[j] for j in order]))
        parts += [
            "Act as " + role + ". " + style,
            "Return the two chosen option texts in order as q1 and q2. Use unclear for uncertainty.",
        ]
        schema = models.obj(
            **{
                f"q{i + 1}": models.choice(
                    [b["options"].splitlines()[n] for n in orders[i]] + ["unclear"]
                )
                for i, b in enumerate(qs[1:])
            }
        )
    else:
        orders = []
        parts = [
            "Rule: " + rule,
            "Goal: " + course["goal"],
            "Proof: " + job["selected"]["proof"],
            "Item 1 is practice. Items 2 and 3 are both required to pass.",
        ]
        for i, b in enumerate(qs, 1):
            parts.append(
                f"{i}. " + b["body"] + " " + numbered(b["options"].splitlines())
            )
        if role != "alignment":
            for i, b in enumerate(qs, 1):
                parts.append(f"Item {i}: key {b['key']}. Feedback: " + b["feedback"])
        parts += [
            SPECIAL[role],
            "Report PASS for no definite error, the item number of a specific error, or UNCERTAIN for insufficient evidence. Option numbering starts at 1.",
        ]
        schema = models.obj(
            decision=models.choice(["PASS", "1", "2", "3", "UNCERTAIN"])
        )
    return [dict(role="user", content="\n".join(parts))], schema, orders


def cell(folder, identity, phase, t, v, j, role):
    messages, schema, orders = prompt(j, role)
    token = models.fingerprint(
        [PROTOCOL, identity, phase, t, v, role, messages, schema, orders]
    )
    path = folder / "calls" / f"{phase}-{t}-{v}-{role}.json"
    if path.exists():
        row = load(path)
        if (
            row["token"] != token
            or row["stats"]["request_hash"] != models.fingerprint([messages, schema])
            or models.parse(row["raw"], schema) != row["result"]
        ):
            raise ValueError("Mismatched record: " + path.name)
        return row
    errors = []
    for attempt in range(3):
        try:
            raw, stats = models.request(
                identity["model"], messages, schema, compact=True
            )
            if (
                stats["finish"] != "stop"
                or not stats["input_tokens"]
                or stats["input_tokens"] >= 1440
            ):
                raise ValueError("Truncated model response or prompt")
            result = models.parse(raw, schema)
            row = dict(token=token, raw=raw, result=result, stats=stats, retries=errors)
            save(path, row)
            return row
        except (models.TemporaryModelError, ValueError) as e:
            if attempt == 2:
                raise
            errors.append(str(e)[:130])
            time.sleep(attempt + 1)


def run_cells(folder, identity, phase, jobs, workers=1):
    if identity["provider"] != "ollama-local" or not identity["weights"]:
        raise ValueError("Local weights required")
    (folder / "calls").mkdir(parents=True, exist_ok=True)
    config = dict(
        protocol=PROTOCOL,
        model=identity,
        sampling=dict(
            num_ctx=1536, num_predict=96, num_thread=7, temperature=0, seed=42
        ),
        inputs=models.fingerprint([(t, v, j["course"]) for t, v, j in jobs]),
    )
    path = folder / (phase + ".json")
    if path.exists() and load(path) != config:
        raise ValueError("Use a new folder for different inputs")
    save(path, config)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        # Each slot has its own KV context. No outcomes enter any other prompt.
        for t in sorted({t for t, _, _ in jobs}):
            if (folder / "STOP").exists():
                raise InterruptedError("Paused between topics")
            if models.identify(identity["model"]) != identity:
                raise ValueError("Weights changed")
            group = [(t, v, j) for a, v, j in jobs if t == a]
            requests = [
                (folder, identity, phase, *row, role) for role in LANES for row in group
            ]
            done = list(pool.map(lambda args: cell(*args), requests))
            if models.identify(identity["model"]) != identity:
                raise ValueError("Weights changed")
            print(
                time.strftime("%H:%M:%S"),
                phase,
                t,
                len(done),
                sum(x["stats"]["output_tokens"] for x in done),
                flush=True,
            )


def initial(folder, model, workers=1):
    rows = [(t, v, j) for t, v, j, _ in samples()]
    run_cells(folder, models.identify(model), "initial", rows, workers)
