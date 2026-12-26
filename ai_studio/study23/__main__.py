"""Run the synthetic panel, inspect results, or verify a prior run without Ollama."""

import argparse
import os
import webbrowser
import zipfile
from pathlib import Path

from pydantic import TypeAdapter

from .. import models
from ..reliability.run import load, save
from .blind import solve
from .pipeline import COMPARISON, REVIEWER, partner, read_solvers, second_pass
from .report import package, replay, solver_scores, write_outputs
from .roles import initial


def show(folder):
    with zipfile.ZipFile(folder / "Readers-23.zip") as archive:
        path = folder / "Coordinator.html"
        path.write_bytes(archive.read("Coordinator.html"))
    print(path.resolve(), flush=True)
    webbrowser.open(path.resolve().as_uri())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "action", choices=["run", "blind", "cloud", "report", "replay", "status"]
    )
    parser.add_argument(
        "--directory",
        type=Path,
        default=Path(os.getenv("CC_HOME", Path.home() / ".contentcreator-ai"))
        / "study23",
    )
    parser.add_argument("--evidence", type=Path)
    parser.add_argument("--model")
    parser.add_argument("--workers", type=int, choices=range(1, 9), default=1)
    parser.add_argument("--allow-cloud", action="store_true")
    parser.add_argument("--open", action="store_true")
    args = parser.parse_args()
    folder = args.directory.expanduser()
    if args.action == "replay":
        # Avoid replacing a live series with the bundled run.
        path = args.evidence or folder / "evidence.json"
        if not path.is_file():
            parser.error(
                f"Додайте приватний журнал {path} або виберіть повний локальний цикл."
            )
        result = replay(path)
        folder = folder / "replay"
        write_outputs(result, folder)
    elif args.action == "status":
        for phase, total in [("initial", 1200), ("recheck", 900)]:
            print(
                phase, len(list((folder / "calls").glob(phase + "-*.json"))), "/", total
            )
        for name, data in read_solvers(folder).items():
            print(name, len(data["answers"]), "/ 30")
        return
    elif args.action in ("blind", "cloud"):
        if args.action == "cloud":
            name = args.model or "gemma4:cloud"
            if not args.allow_cloud or not models.is_cloud(name):
                parser.error(
                    "Select a cloud tag and --allow-cloud. Only the built-in synthetic questions are sent."
                )
        else:
            name = args.model or COMPARISON
            if models.is_cloud(name):
                parser.error("Use the explicit cloud action.")
        solve(folder, name, cloud=args.action == "cloud")
        series = {
            k: v for k, v in read_solvers(folder).items() if len(v["answers"]) == 30
        }
        comparison = solver_scores(series)
        save(folder / "comparison.json", comparison)
        for model, x in comparison.items():
            print(model, x["total"], "/ 90")
        return
    else:
        if args.action == "run":
            # Separate processes per project are unnecessary. One model fits at a time.
            reviewer = TypeAdapter(models.ModelName).validate_python(
                args.model or REVIEWER
            )
            if models.is_cloud(reviewer):
                parser.error("A full review requires a local model.")
            identity = models.identify(reviewer)
            author = partner(identity["model"])
            models.assert_pair(models.identify(author), identity)
            config = folder / "initial.json"
            if config.exists() and load(config)["model"] != identity:
                parser.error("Choose a new directory for another reviewer.")
            for model in (author, reviewer):
                solve(folder, model)
            settings = {"workers": args.workers} if args.workers > 1 else {}
            initial(folder, reviewer, **settings)
            second_pass(folder, **settings)
        result = package(folder)
    print(folder.resolve())
    print(result["summary"]["initial"])
    if args.open:
        show(folder)


if __name__ == "__main__":
    main()
