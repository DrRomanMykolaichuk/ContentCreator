"""Capture or replay a complete specialist experiment."""

import argparse
import os
import webbrowser
from pathlib import Path

from ..reliability.run import load
from .kit import write
from .report import pack, replay
from .run import COUNTS, capture


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "action", choices=["run", "calibrate", "status", "report", "replay"]
    )
    home = Path(os.getenv("CC_HOME", Path.home() / ".contentcreator-ai"))
    cli.add_argument("--directory", type=Path, default=home / "study29")
    cli.add_argument("--evidence", type=Path)
    cli.add_argument("--open", action="store_true")
    args = cli.parse_args()
    folder = args.directory.expanduser()
    if args.action == "status":
        print(len(list((folder / "calls").glob("*.json"))), "/", sum(COUNTS.values()))
        if (folder / "selection.json").is_file():
            print(load(folder / "selection.json")["selected"])
        return
    if args.action == "calibrate":
        print(capture(folder, "calibration"))
        return
    if args.action == "run":
        capture(folder)
    if args.action == "replay":
        result = replay(
            load(
                args.evidence.expanduser()
                if args.evidence
                else folder / "evidence.json"
            )
        )
    else:
        result = pack(folder)
    write(result, folder)
    path = (folder / "Review-29.html").resolve()
    print(path)
    if args.open:
        webbrowser.open(path.as_uri())


if __name__ == "__main__":
    main()
