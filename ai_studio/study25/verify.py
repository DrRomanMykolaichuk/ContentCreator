"""Reproduce pre-selection and pair the old arithmetic controls without fitting on new topics."""

import argparse
from pathlib import Path

from ..reliability.run import load
from ..study23.report import replay as replay_old
from .calls import calibration, token, validate
from .panel import panel_requests, scenarios
from .report import replay
from .router import policy, profile


def verify(paths, records):
    entries = policy()
    previous = [replay_old(p) for p in paths]
    by_name = {s["config"]["reviewer"]["model"]: s for s in previous}
    if set(by_name) != {e["identity"]["model"] for e in entries}:
        raise ValueError("Both calibration models required")
    report = {}
    for entry in entries:
        model = entry["identity"]
        old = by_name[model["model"]]
        if old["config"]["reviewer"] != model:
            raise ValueError("Changed weights")

        def read(req, model=model):
            return validate(records[token(model, *req)], model, req[-1])

        probes = {}
        for req in calibration():
            probes.setdefault(req[1], []).append(read(req)["answer"])
        if profile(old["rows"], probes) != entry["scores"]:
            raise ValueError("Calibration differs from frozen choices")
        before = {r["topic"]: r for r in old["rows"] if r["condition"] == "clean"}
        transitions = {"both": 0, "gained": 0, "lost": 0, "neither": 0}
        counts = {"old": 0, "blind_only": 0, "judges_only": 0, "new": 0}
        for phase, t, _, job in scenarios():
            if phase != "arithmetic":
                continue
            previous_flags = before[t]["blocked"]
            if previous_flags["rules"]:
                raise ValueError("Arithmetic control did not pass the rule check")
            old_expert = not previous_flags["blind"]
            old_judges = not previous_flags["critics"]
            graded = [l["blocks"][0] for l in job["course"]["lessons"][1:]]
            new_expert = probes[t] == [
                q["options"].splitlines()[int(q["key"]) - 1] for q in graded
            ]
            new_judges = all(
                read(req)["decision"] == "PASS"
                for req in panel_requests(phase, t, job)
                if req[0] != "probe"
            )
            before_ok = old_expert and old_judges
            now_ok = new_expert and new_judges
            counts["old"] += before_ok
            counts["blind_only"] += new_expert and old_judges
            counts["judges_only"] += old_expert and new_judges
            counts["new"] += now_ok
            transitions[
                "both"
                if before_ok and now_ok
                else "lost"
                if before_ok
                else "gained"
                if now_ok
                else "neither"
            ] += 1
        report[model["model"]] = {"counts": counts, "transitions": transitions}
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("evidence", type=Path)
    parser.add_argument("previous", type=Path, nargs=2)
    args = parser.parse_args()
    log = load(args.evidence)
    replay(log)
    print(verify(args.previous, log["records"]))
