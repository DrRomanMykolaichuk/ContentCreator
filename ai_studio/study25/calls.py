"""Bound local calls. Reuse only exact prompts within the same experimental stage."""

import time
from pathlib import Path

from .. import models
from ..reliability.run import load, save
from ..study22 import base
from ..study23.blind import questions

PROTOCOL = "cc.study/2.5.1"
SAMPLING = {
    "temperature": 0,
    "num_ctx": 1536,
    "num_thread": 7,
    "num_predict": 96,
    "seed": 42,
}


def blind(job, index):
    """Never include keys, proposed solutions, feedback or the mutation code."""
    q = questions(job["course"])[index]
    options = q["options"].splitlines()
    rule = job["brief"]["source"]
    text = (
        "Solve this single problem independently. Use the supplied rule. "
        "Calculate before selecting. Return the exact option text, or unclear if no unique choice.\n"
        f"Rule: {rule}\nProblem: {q['body']}\nOptions: " + " | ".join(options)
    )
    return [{"role": "user", "content": text}], models.obj(
        answer=models.choice(options + ["unclear"])
    )


def calibration():
    for i in range(30):
        for index in (1, 2):
            yield "probe", f"T{i + 1:02}", f"expert{index}", blind(base(i), index)


def token(identity, phase, topic, role, query):
    return models.fingerprint(
        [PROTOCOL, SAMPLING, identity, phase, topic, role, *query]
    )


def validate(row, identity, query):
    stats = row["stats"]
    if (
        stats["model"] != identity["model"]
        or stats["request_hash"] != models.fingerprint(list(query))
        or stats["finish"] != "stop"
        or stats["constrained"] is not True
        or not 0 < stats["input_tokens"] < 1440
        or not 0 < stats["output_tokens"] <= 96
        or not 0 <= row["retries"] <= 2
        or not 0 <= stats["seconds"] < 1200
    ):
        raise ValueError("Incomplete or mismatched local response")
    return models.parse(row["raw"], query[1])


def collect(folder: Path, identity, requests):
    if identity["provider"] != "ollama-local" or not identity["weights"]:
        raise ValueError("Only local weights")
    folder.mkdir(exist_ok=True, parents=True)
    previous = None
    for phase, topic, role, query in requests:
        if (folder.parent / "STOP").exists():
            raise InterruptedError("Paused between calls")
        key = token(identity, phase, topic, role, query)
        path = folder / (key + ".json")
        if path.exists():
            validate(load(path), identity, query)
            continue
        if previous != (phase, topic):
            if models.identify(identity["model"]) != identity:
                raise ValueError("Changed weights")
            previous = phase, topic
            print(
                time.strftime("%H:%M:%S"), identity["model"], phase, topic, flush=True
            )
        for attempt in range(3):
            try:
                raw, stats = models.request(identity["model"], *query, compact=True)
                row = {"stats": stats, "raw": raw, "retries": attempt}
                validate(row, identity, query)
                break
            except ValueError:
                if attempt == 2:
                    raise
                time.sleep(attempt + 1)
        if models.identify(identity["model"]) != identity:
            raise ValueError("Changed weights")
        save(path, row)
