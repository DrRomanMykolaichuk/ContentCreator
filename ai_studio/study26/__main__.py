"""Run locally or reconstruct decisions from a private journal."""

import argparse
import os
import webbrowser
from pathlib import Path
from zipfile import ZipFile

from ..reliability.run import load, save
from ..study25.calls import token
from .calibration import POLICY, calibrate
from .kit import write_kit
from .protocol import IDENTITIES
from .report import pack, replay
from .run import capture, requests


def main():
    home = Path(os.environ.get("CC_HOME", Path.home() / ".contentcreator-ai"))
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["run", "replay", "status", "calibrate"])
    parser.add_argument("--directory", type=Path, default=home / "study26")
    parser.add_argument("--panel", type=Path)
    parser.add_argument("--evidence", type=Path)
    parser.add_argument("--open", action="store_true")
    args = parser.parse_args()
    folder = args.directory.expanduser()
    if args.action == "calibrate":
        if not args.panel:
            parser.error("Specify --panel with the private 2.5 summary")
        flags = calibrate(load(args.panel))
        print(flags)
        if flags != POLICY:
            raise SystemExit("Different flags require a separate protocol and series")
        return
    if args.action == "status":
        for identity in IDENTITIES:
            paths = [
                folder / "calls" / (token(identity, *req) + ".json")
                for req in requests()
            ]
            print(identity["model"], sum(p.is_file() for p in paths), "/", len(paths))
        return
    if args.action == "run":
        capture(folder)
        result = pack(folder)
    else:
        result = replay(load(args.evidence or folder / "evidence.json"))
    folder.mkdir(exist_ok=True, parents=True)
    save(folder / "summary.json", result["study26"])
    archive = folder / "Readers-26.zip"
    write_kit(result, archive)
    print(archive.resolve())
    if args.open:
        with ZipFile(archive) as z:
            target = folder / "Coordinator.html"
            target.write_bytes(z.read("Coordinator.html"))
        webbrowser.open(target.resolve().as_uri())


if __name__ == "__main__":
    main()
