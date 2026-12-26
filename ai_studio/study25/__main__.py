"""A reproducible comparison on local Ollama, with a separate offline mode."""

import argparse
import os
import webbrowser
from pathlib import Path
from zipfile import ZipFile

from .. import models
from ..reliability.run import load, save
from .calls import collect, token
from .report import pack, replay, schedule, write_kit
from .router import policy


def run(folder):
    entries = policy()
    for entry in entries:
        identity = entry["identity"]
        if models.identify(identity["model"]) != identity:
            raise ValueError(
                "Ваги або версія моделі відрізняються від калібрування 2.5."
            )
    for entry in entries:
        collect(folder / "calls", entry["identity"], schedule())
    return pack(folder)


def main():
    home = Path(os.getenv("CC_HOME", Path.home() / ".contentcreator-ai"))
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["run", "status", "replay"])
    parser.add_argument("--directory", type=Path, default=home / "study25")
    parser.add_argument("--evidence", type=Path)
    parser.add_argument("--open", action="store_true")
    args = parser.parse_args()
    folder = args.directory.expanduser()
    if args.action == "status":
        for row in policy():
            identity = row["identity"]
            paths = [
                folder / "calls" / (token(identity, *r) + ".json") for r in schedule()
            ]
            print(identity["model"], sum(p.exists() for p in paths), "/", len(paths))
        return
    folder.mkdir(parents=True, exist_ok=True)
    if args.action == "run":
        result = run(folder)
    else:
        result = replay(load(args.evidence or folder / "evidence.json"))
    save(folder / "summary.json", result["study25"])
    archive = folder / "Readers-25.zip"
    write_kit(result, archive)
    print(archive.resolve())
    if args.open:
        with ZipFile(archive) as z:
            target = folder / "Coordinator.html"
            target.write_bytes(z.read("Coordinator.html"))
        webbrowser.open(target.resolve().as_uri())


if __name__ == "__main__":
    main()
