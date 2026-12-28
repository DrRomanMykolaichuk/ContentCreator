"""Calibrate, run, resume or reconstruct AI Studio 3.1 locally."""

import argparse
import os
import webbrowser
from pathlib import Path

from ..reliability.run import load
from .kit import write
from .report import pack, replay
from .run import Session, execute


def main():
    cli("31", __doc__, Session, execute, pack, replay, write)


def cli(number, description, session_type, run, collect, rebuild, export):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument(
        "action", choices=["calibrate", "run", "status", "report", "replay"]
    )
    home = Path(os.environ.get("CC_HOME", Path.home() / ".contentcreator-ai"))
    parser.add_argument("--directory", type=Path, default=home / ("study" + number))
    parser.add_argument("--evidence", type=Path)
    parser.add_argument("--open", action="store_true")
    args = parser.parse_args()
    folder = args.directory.expanduser()
    if args.evidence and args.action != "replay":
        parser.error("--evidence is for replay only")
    if args.action == "status":
        print("Completed responses", len(list((folder / "calls").glob("*.json"))))
        if (folder / "selection.json").is_file():
            print(load(folder / "selection.json"))
        return
    if args.action == "calibrate":
        print(run(session_type(folder=folder), calibration_only=True))
        return
    if args.action == "run":
        run(session_type(folder=folder))
    if args.action == "replay":
        result = rebuild(
            load(
                args.evidence.expanduser()
                if args.evidence
                else folder / "evidence.json"
            )
        )
    else:
        result = collect(folder)
    export(result, folder)
    path = (folder / f"Review-{number}.html").resolve()
    print(path)
    if args.open:
        webbrowser.open(path.as_uri())


if __name__ == "__main__":
    main()
