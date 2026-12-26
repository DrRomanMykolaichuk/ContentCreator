"""CPU-only CI. Generate temporary controlled data and exercise both interfaces."""

import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from .. import models
from ..reliability.check_ui import check
from ..reliability.run import load
from ..study23.check_offline import controlled
from .__main__ import run
from .report import replay, write_kit
from .router import policy


def main():
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        ids = {e["identity"]["model"]: e["identity"] for e in policy()}
        with (
            patch.object(models, "identify", side_effect=ids.__getitem__),
            patch.object(models, "request", side_effect=controlled) as calls,
        ):
            result = run(folder)
            assert calls.call_count == 704
        log = folder / "evidence.json"
        with patch.object(models, "request", side_effect=AssertionError("network")):
            assert replay(load(log)) == result
        archive = folder / "Readers-25.zip"
        write_kit(result, archive)
        check(archive)
        subprocess.run(
            [sys.executable, "-m", "ai_studio.check_ui"],
            env={**os.environ, "CC_TEST_STUDY25": str(log)},
            check=True,
        )


if __name__ == "__main__":
    main()
