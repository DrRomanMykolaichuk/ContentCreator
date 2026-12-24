"""Run the frozen 2.1 reviewer against paired synthetic controls, with no project write."""

import argparse
import copy
import json
import time
from pathlib import Path
from unittest.mock import patch

from .. import models
from ..bridge import engine
from ..review import LEGACY, _decision, changes, review
from .cases import benchmark


def save(path, data):
    temp = path.with_suffix(".tmp")
    temp.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    temp.replace(path)


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def series(folder):
    folder.mkdir(parents=True, exist_ok=True)
    originals = list(benchmark())
    job = originals[0][2]
    tags = {
        "identity": models.identify(job["brief"]["model"]),
        "reviewer": models.identify(job["brief"]["reviewer"]),
    }
    models.assert_pair(tags["identity"], tags["reviewer"])
    identity = {v["model"]: v for v in tags.values()}
    config = dict(
        models=tags,
        inputs=models.fingerprint(originals),
        sampling=dict(seed=42, temperature=0, num_ctx=8192),
        version="paired-v1",
    )
    if (folder / "config.json").exists() and config != load(folder / "config.json"):
        raise ValueError("Use a new directory for a different corpus or models.")
    save(folder / "config.json", config)
    cache = folder / "requests"
    cache.mkdir(exist_ok=True)
    request = models.request

    def recorded(model, messages, schema):
        # Match the complete input, role, model weights and inference parameters.
        fingerprint = models.fingerprint(
            [identity[model], messages, schema, config["sampling"]]
        )
        path = cache / (fingerprint + ".json")
        reused = path.exists()
        if reused:
            row = load(path)
            if row["fingerprint"] != fingerprint or row["stats"][
                "request_hash"
            ] != models.fingerprint([messages, schema]):
                raise ValueError("Invalid request cache")
        else:
            print(
                time.strftime("%H:%M:%S"),
                model,
                messages[0]["content"].split(" for a practical")[0],
                flush=True,
            )
            raw, stats = request(model, messages, schema)
            row = dict(fingerprint=fingerprint, raw=raw, stats=stats)
            save(path, row)
        return row["raw"], dict(row["stats"], reused=reused, record=fingerprint)

    # First collect all blind/critic verdicts, then perform bounded repairs.
    # A re-run uses only byte-identical, deterministic model inputs from this series.
    with engine() as sdk, patch.object(models, "request", recorded):
        for phase in ["initial", "final"]:
            for topic, variant, source, reference in originals:
                path = folder / f"{topic}-{variant}-{phase}.json"
                if path.exists():
                    continue
                print(phase, topic, variant, flush=True)
                curr = copy.deepcopy(source)
                curr.update(tags)
                try:
                    review(
                        curr,
                        sdk,
                        lambda label: None,
                        repair=phase == "final",
                        _rubric=LEGACY,
                    )
                    row = dict(
                        topic=topic,
                        variant=variant,
                        phase=phase,
                        eligible=_decision(curr, LEGACY),
                        state=curr["state"],
                        review=curr["review"],
                        calls=curr["calls"],
                        edits=changes(source["course"], curr["course"]),
                        differences=changes(reference, curr["course"]),
                        attempts=curr.get("repairs", []),
                    )
                    save(path, row)
                except Exception as exc:
                    print(
                        "ERROR",
                        topic,
                        variant,
                        phase,
                        type(exc).__name__,
                        str(exc)[:180],
                        flush=True,
                    )
                    save(
                        folder / (path.stem + ".error.json"),
                        dict(error=str(exc), calls=curr["calls"]),
                    )
        missing = [
            f"{t}-{v}-{p}"
            for t, v, _, _ in originals
            for p in ("initial", "final")
            if not (folder / f"{t}-{v}-{p}.json").exists()
        ]
        if missing:
            raise RuntimeError("Incomplete: " + str(missing))
    print("Done", len(list(cache.glob("*.json"))), "unique local model calls.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    series(parser.parse_args().directory)
