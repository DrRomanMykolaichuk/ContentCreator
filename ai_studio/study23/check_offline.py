"""CI only. Exercise the full protocol with controlled replies in a fresh temp directory."""

import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from .. import models
from ..study24.compare import write_comparison
from ..reliability.check_ui import check
from ..reliability.run import load
from ..test_studio import fake_identity
from .blind import solve
from .pipeline import AUTHOR, REVIEWER, second_pass
from .report import package, replay, write_outputs
from .roles import initial


def controlled(model, messages, schema, *, compact=False):
    # No external calls or recorded responses. Use the first allowed choice in each field.
    result = {key: prop["enum"][0] for key, prop in schema["properties"].items()}
    return models.dump(result), dict(
        model=model,
        request_hash=models.fingerprint([messages, schema]),
        seconds=1,
        input_tokens=1,
        output_tokens=1,
        finish="stop",
        constrained=True,
    )


def run():
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        with (
            patch.object(
                models, "identify", side_effect=lambda name, **kw: fake_identity(name)
            ),
            patch.object(models, "request", side_effect=controlled) as calls,
        ):
            for name in (AUTHOR, REVIEWER):
                solve(folder, name)
            initial(folder, REVIEWER)
            second_pass(folder)
            measured = package(folder)
            assert calls.call_count == 2160
            alternate = folder / "alternate"
            for name in (AUTHOR, REVIEWER):
                solve(alternate, name)
            initial(alternate, AUTHOR)
            second_pass(alternate)
            package(alternate)
            assert calls.call_count == 4320
        evidence = folder / "evidence.json"
        with patch.object(models, "request", side_effect=AssertionError("network")):
            restored = replay(evidence)
        assert restored == measured and len(load(evidence)["records"]) == 2100
        write_outputs(restored, folder / "replay")
        assert (folder / "reviews.json").read_bytes() == (
            folder / "replay" / "reviews.json"
        ).read_bytes()
        check(folder / "replay" / "Readers-23.zip")
        second = alternate / "evidence.json"
        with patch.object(models, "request", side_effect=AssertionError("network")):
            paired = write_comparison(evidence, second, folder / "paired")
        check(paired)
        subprocess.run(
            [sys.executable, "-m", "ai_studio.check_ui"],
            env={
                **os.environ,
                "CC_TEST_EVIDENCE": str(evidence),
                "CC_TEST_COMPARISON": str(second),
            },
            check=True,
        )
    print("Controlled offline fixture only. Temporary test files removed.")


if __name__ == "__main__":
    run()
