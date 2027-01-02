"""Post-trial check of the full-card prompt on the separate 48 calibration cards."""
import argparse
from collections import Counter
from pathlib import Path

from ..models import fingerprint
from ..reliability.run import load, save
from ..study27.report import budget
from ..study29.cases import bank
from .protocol import LEAD, ROSTER, config, whole_card
from .run import Session


def run(session):
    _, rows = bank("calibration")
    results = {}
    for name in (LEAD, config()["baseline"]):
        table = Counter()
        for r in rows:
            task = r["task"]
            response = session.ask(ROSTER[name], "diagnostic", {"code": r["code"]},
                                   "card", whole_card(task, r["evidence"]))
            correct = {"A": "FIRST", "B": "SECOND"}[task["key"]]
            expected = {"OK": correct, "AMBIGUOUS": "BOTH"}.get(r["truth"], "BAD_EXPLANATION")
            table[expected, response] += 1
        results[name] = {
            "exact": sum(n for (x, y), n in table.items() if x == y),
            "controls": sum(table[v, v] for v in ("FIRST", "SECOND")),
            "confusion": {
                x: {b: n for (a, b), n in table.items() if a == x}
                for x in ("FIRST", "SECOND", "BOTH", "BAD_EXPLANATION")
            },
        }
    if set(session.index) != set(session.records) or len(session.index) != 96:
        raise ValueError("Expected 96 diagnostic responses")
    return {"judges": results, "usage": budget(session.index, session.records),
            "journal": fingerprint(session.records)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["run", "replay"])
    p.add_argument("--directory", type=Path, required=True)
    args = p.parse_args()
    file = args.directory / "diagnostic-evidence.json"
    if args.action == "run":
        session = Session(folder=args.directory / "diagnostic")
        run(session)
        save(file, session.records)
    diagnostic = run(Session(records=load(file)))
    save(args.directory / "diagnostic.json", diagnostic)
    print(diagnostic)


if __name__ == "__main__":
    main()
