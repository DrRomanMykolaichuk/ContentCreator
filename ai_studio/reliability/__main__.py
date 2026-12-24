"""Run from VS Code. Isolated from instructor projects and learner packages."""

import argparse
import os
import tempfile
import webbrowser
import zipfile
from pathlib import Path

from .kit import build
from .order_probe import combine, probe
from .replay import replay
from .report import summarize
from .run import load, save, series

HERE = Path(__file__).parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["panel", "replay", "live"])
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument(
        "--directory",
        type=Path,
        help="New directory or an interrupted run, used with live only",
    )
    args = parser.parse_args()
    if args.action == "replay":
        result = replay(load(HERE / "results.json"))
        print(
            "Повторено початкові й підсумкові рішення для",
            len(result["rows"]),
            "версій за записами локальних моделей.",
        )
        return
    if args.directory and args.action != "live":
        parser.error("--directory requires live")
    root = (
        Path(os.getenv("CC_HOME", Path.home() / ".contentcreator-ai")) / "review-study"
    )
    root.mkdir(parents=True, exist_ok=True)
    folder = args.directory or Path(
        tempfile.mkdtemp(prefix=args.action + "-", dir=root)
    )
    folder.mkdir(parents=True, exist_ok=True)
    print("Робоча тека", folder.resolve(), flush=True)
    if args.action == "live":
        print(
            "Запускаю парний прогін через Ollama. Перерваний прогін можна продовжити командою",
            flush=True,
        )
        print(
            f'python -m ai_studio.reliability live --directory "{folder.resolve()}"',
            flush=True,
        )
        series(folder / "series")
        result = summarize(folder / "series")
        save(folder / "results.json", result)
        probe(folder / "order")
        order = combine(folder / "order", result)
        save(folder / "order.json", order)
    else:
        result = load(HERE / "results.json")
        order = load(HERE / "order.json")
    archive = folder / "AI-Studio-Review-Panel-UK.zip"
    build(result, archive, order)
    with zipfile.ZipFile(archive) as pack:
        for filename in (
            "Coordinator.html",
            "Reader-A.html",
            "Reader-B.html",
            "START-UK.txt",
        ):
            (folder / filename).write_bytes(pack.read(filename))
    print("Відкрийте", folder / "Coordinator.html")
    print("Кожному експертові передавайте лише його бланк Reader-A або Reader-B.")
    if not args.no_browser:
        webbrowser.open((folder / "Coordinator.html").resolve().as_uri())


if __name__ == "__main__":
    main()
