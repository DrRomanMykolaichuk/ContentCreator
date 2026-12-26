"""An isolated regression using generated replies. Never write public measurements."""

import io
import os
import subprocess
import sys
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from .. import models
from ..reliability.check_ui import check
from ..reliability.run import load
from .kit import write_kit
from .protocol import IDENTITIES
from .report import pack, replay
from .run import capture


def controlled(model, messages, schema, *, compact=False):
    assert compact
    return models.dump(schema["enum"][0]), {
        "model": model,
        "seconds": 1,
        "input_tokens": 1,
        "output_tokens": 1,
        "finish": "stop",
        "constrained": True,
        "request_hash": models.fingerprint([messages, schema]),
    }


def check_capture(folder):
    ids = {x["model"]: x for x in IDENTITIES}
    with (
        patch.object(models, "identify", side_effect=ids.__getitem__),
        patch.object(models, "request", side_effect=controlled) as calls,
        redirect_stdout(io.StringIO()),
    ):
        capture(folder)
        capture(folder)
        assert calls.call_count == 780
    with patch.object(models, "request", side_effect=AssertionError("network")):
        result = pack(folder)
        assert replay(load(folder / "evidence.json")) == result
    return result


def main():
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        result = check_capture(folder)
        archive = folder / "Readers-26.zip"
        write_kit(result, archive)
        check(archive)
        subprocess.run(
            [sys.executable, "-m", "ai_studio.check_ui"],
            check=True,
            env={**os.environ, "CC_TEST_STUDY26": str(folder / "evidence.json")},
        )


if __name__ == "__main__":
    main()
