"""Capture, resume and replay the 2.8 series."""

import argparse
import os
import webbrowser
from collections import Counter
from pathlib import Path

from ..reliability.run import load
from .kit import write
from .protocol import NAMES
from .report import pack, replay
from .run import capture, expected


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("action", choices=["status", "run", "replay", "report"])
    home = Path(os.getenv("CC_HOME", Path.home() / ".contentcreator-ai"))
    cli.add_argument("--directory", type=Path, default=home / "study28")
    cli.add_argument("--evidence", type=Path)
    cli.add_argument("--open", action="store_true")
    args = cli.parse_args()
    folder = args.directory.expanduser()
    if args.action == "status":
        required = Counter()
        present = Counter()
        for key, model, _ in expected():
            name = model["model"]
            required[name] += 1
            present[name] += (folder / "calls" / (key + ".json")).is_file()
        for n in NAMES:
            print(n, present[n], "/", required[n])
        return
    if args.action == "run":
        capture(folder)
    if args.action == "replay":
        result = replay(load(args.evidence or folder / "evidence.json"))
    else:
        result = pack(folder)
    write(result, folder)
    path = (folder / "Review-28.html").resolve()
    print(path)
    if args.open:
        webbrowser.open(path.as_uri())


if __name__ == "__main__":
    main()
