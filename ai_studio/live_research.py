"""Local integration check on a synthetic research brief. Never publish a project."""

import argparse
import json
import sys
from pathlib import Path

from .bridge import engine
from .models import Brief
from .research import example, verify
from .review import release_ok
from .server import bundle
from .workflow import compose, design, revise_id


def run(lang, author, reviewer, output):
    folder = output / lang
    folder.mkdir(parents=True, exist_ok=False)
    brief = Brief(**example(lang), model=author, reviewer=reviewer, repairs=1)
    job = dict(brief=brief.model_dump(), memory=[], calls=[], synthetic=True)

    def progress(step):
        print(lang, step, len(job["calls"]), file=sys.stderr, flush=True)

    try:
        design(job, progress)
        job["selected"] = job["concepts"][0]
        with engine() as studio:
            compose(job, studio, progress)
            verify(job)
            if job["state"] != "review" or not release_ok(job):
                print(lang, "HOLD", job["review"]["problems"], flush=True)
                return False
            # Emulate the instructor checkpoint only inside this synthetic integration test.
            job["approved"] = revise_id(job)
            job["test_approval"] = "simulated"
            files = bundle(job, studio)
            for name, data in files.items():
                (folder / name).write_bytes(data)
            print(lang, "PASS", len(job["calls"]), job["tests"], flush=True)
            return True
    finally:
        (folder / "run.json").write_text(
            json.dumps(job, ensure_ascii=False, indent=2), encoding="utf-8"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--author", required=True)
    parser.add_argument("--reviewer", required=True)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--lang", choices=("uk", "en", "both"), default="both")
    args = parser.parse_args()
    results = []
    for lang in ("uk", "en") if args.lang == "both" else (args.lang,):
        results.append(run(lang, args.author, args.reviewer, args.output))
    raise SystemExit(0 if all(results) else 1)
