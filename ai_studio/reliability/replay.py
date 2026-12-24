"""Reconstruct every model input and re-run the 2.1 decision code without Ollama."""

import argparse
import io
import tempfile
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from .. import models
from .report import summarize
from .run import load, series


def replay(data):
    # Network requests are replaced only in this offline replay.
    identities = {v["model"]: v for v in data["config"]["models"].values()}

    def answer(model, messages, schema):
        request_hash = models.fingerprint([messages, schema])
        uid = models.fingerprint(
            [identities[model], messages, schema, data["config"]["sampling"]]
        )
        row = data["requests"][uid]
        if (
            request_hash != row["hash"]
            or row["model"] != model
            or models.fingerprint(row["response"]) != row["response_hash"]
        ):
            raise ValueError("Response or request changed")
        return row["response"], dict(
            model=model, request_hash=request_hash, seconds=row["seconds"]
        )

    with (
        tempfile.TemporaryDirectory() as temp,
        patch.object(models, "identify", side_effect=lambda model: identities[model]),
        patch.object(models, "request", side_effect=answer),
        redirect_stdout(io.StringIO()),
    ):
        folder = Path(temp)
        series(folder)
        rebuilt = summarize(folder)
    # Temporary HTTP failures are not model answers. Preserve them as separate diagnostics.
    if any(rebuilt[k] != v for k, v in data.items() if k != "unrecorded_errors"):
        raise ValueError("Recorded decisions did not reproduce")
    return rebuilt


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("log", type=Path)
    args = p.parse_args()
    result = replay(load(args.log))
    print(
        len(result["rows"]),
        "initial and final decisions reproduced from",
        result["unique_requests"],
        "recorded responses.",
    )
