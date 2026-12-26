"""Run both reviewers, resume at a verified call, or replay offline."""

import argparse
import os
import webbrowser
from pathlib import Path

from ..reliability.run import load
from .kit import write
from .report import pack, replay
from .run import capture, expected


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("action", choices=["run", "replay", "status", "order"])
    home = Path(os.getenv("CC_HOME", Path.home() / ".contentcreator-ai"))
    cli.add_argument("--directory", type=Path, default=home / "study27")
    cli.add_argument("--evidence", type=Path)
    cli.add_argument("--open", action="store_true")
    args = cli.parse_args()
    folder = args.directory.expanduser()
    if args.action == "status":
        paths = [folder / "calls" / (key + ".json") for key, *_ in expected()]
        print("Recorded", sum(p.is_file() for p in paths), "/", len(paths))
        return
    if args.action == "run":
        capture(folder)
        result = pack(
            folder,
            (folder / "order").exists()
            and len(list((folder / "order").glob("*.json"))) == 120,
        )
    elif args.action == "order":
        from . import order
        from .protocol import IDENTITIES
        from .report import compute

        compute({k: load(folder / "calls" / (k + ".json")) for k, _, _ in expected()})
        for identity in IDENTITIES:
            order.capture(folder, identity)
        result = pack(folder, True)
    else:
        result = replay(load(args.evidence or folder / "evidence.json"))
    write(result, folder)
    report = (folder / "Review-27.html").resolve()
    print(report)
    if args.open:
        webbrowser.open(report.as_uri())


if __name__ == "__main__":
    main()
