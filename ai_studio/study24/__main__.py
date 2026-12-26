"""Local experiment and private paired replay. No cloud requests in this command."""

import argparse
import os
import subprocess
import sys
import webbrowser
import zipfile
from pathlib import Path

from ..study23.pipeline import AUTHOR
from .compare import write_comparison


def main():
    home = Path(os.getenv("CC_HOME", Path.home() / ".contentcreator-ai"))
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["run", "compare", "status"])
    parser.add_argument("--directory", type=Path, default=home / "study24")
    parser.add_argument(
        "--baseline", type=Path, default=home / "study23" / "evidence.json"
    )
    parser.add_argument("--candidate", type=Path)
    parser.add_argument("--model", default=AUTHOR)
    parser.add_argument("--workers", type=int, choices=range(1, 9), default=1)
    parser.add_argument("--open", action="store_true")
    args = parser.parse_args()
    folder = args.directory.expanduser()
    if args.action in ("run", "status"):
        subprocess.run(
            [
                sys.executable,
                "-m",
                "ai_studio.study23",
                args.action,
                "--directory",
                str(folder),
                "--model",
                args.model,
                "--workers",
                str(args.workers),
            ],
            check=True,
        )
        if args.action == "status":
            return
    candidate = args.candidate or folder / "evidence.json"
    if not args.baseline.is_file() or not candidate.is_file():
        if args.action == "run":
            print("Готово. Для зіставлення окремо вкажіть журнал базової серії.")
            return
        parser.error("Вкажіть два приватні журнали через --baseline та --candidate.")
    archive = write_comparison(args.baseline, candidate, folder)
    print(archive.resolve())
    if args.open:
        with zipfile.ZipFile(archive) as z:
            path = folder / "Coordinator.html"
            path.write_bytes(z.read("Coordinator.html"))
        webbrowser.open(path.resolve().as_uri())


if __name__ == "__main__":
    main()
