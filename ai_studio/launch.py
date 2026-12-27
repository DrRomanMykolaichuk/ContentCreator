"""VS Code entry point. Isolate dependencies from existing workshop environments."""

import os
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENV = ROOT / ".venv-ai"
PYTHON = ENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def main():
    if sys.version_info < (3, 10):
        raise SystemExit("Python 3.10+ required")
    if not PYTHON.exists():
        venv.create(ENV, with_pip=True)
    flag = ENV / "cc-ai-installed"
    requirements = ROOT / "ai_studio/requirements.txt"
    signature = (
        requirements.read_bytes() + (ROOT / "studio/requirements.txt").read_bytes()
    )
    if not flag.exists() or flag.read_bytes() != signature:
        subprocess.run(
            [PYTHON, "-m", "pip", "install", "-r", requirements], cwd=ROOT, check=True
        )
        if not os.getenv("CHROMIUM_PATH"):
            subprocess.run(
                [PYTHON, "-m", "playwright", "install", "chromium", "--only-shell"],
                cwd=ROOT,
                check=True,
            )
        flag.write_bytes(signature)
    command = ["ai_studio", *sys.argv[1:]]
    if sys.argv[1:2] == ["--diagnostic"]:
        command = ["ai_studio.live_21", *sys.argv[2:], "--summary"]
    elif sys.argv[1:2] == ["--study30"]:
        command = ["ai_studio.study30", sys.argv[2], "--open"]
    elif sys.argv[1:2] == ["--study29"]:
        command = ["ai_studio.study29", sys.argv[2], "--open"]
    elif sys.argv[1:2] == ["--study28"]:
        command = ["ai_studio.study28", sys.argv[2], "--open"]
    elif sys.argv[1:2] == ["--study27"]:
        command = ["ai_studio.study27", sys.argv[2], "--open"]
    elif sys.argv[1:2] == ["--study26"]:
        command = ["ai_studio.study26", sys.argv[2], "--open"]
    elif sys.argv[1:2] == ["--study25"]:
        command = ["ai_studio.study25", sys.argv[2], "--open"]
    elif sys.argv[1:2] == ["--study24"]:
        command = ["ai_studio.study24", sys.argv[2], "--open"]
    elif sys.argv[1:2] == ["--study23"]:
        action = sys.argv[2]
        options = {
            "replay": ["--open"],
            "cloud": ["--allow-cloud"],
            "report": ["--open"],
        }
        command = ["ai_studio.study23", action, *options.get(action, [])]
    elif sys.argv[1:2] == ["--study22"]:
        folder = (
            Path(os.getenv("CC_HOME", Path.home() / ".contentcreator-ai")) / "study22"
        )
        args = sys.argv[2:]
        if args == ["blind-gemma"]:
            args = ["blind", "--model", "gemma4:latest"]
        command = ["ai_studio.study22", *args, "--directory", str(folder)]
    elif sys.argv[1:2] == ["--reliability"]:
        command = ["ai_studio.reliability", *sys.argv[2:]]
    subprocess.run([PYTHON, "-X", "utf8", "-m", *command], cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
