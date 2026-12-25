"""Two-pass live reviews and offline, request-bound reproduction on the same inputs."""

import copy

from .. import models
from ..bridge import engine
from ..reliability.run import load
from ..review import PROFILES, STUDY, changes, findings, patch, review
from ..study22 import samples
from .blind import questions, stimulus, unique_inputs
from .roles import LANES, PROTOCOL, SPECIAL, prompt, run_cells

AUTHOR = "gemma4:latest"
REVIEWER = "llama3.2:3b"
COMPARISON = "phi4-mini:latest"


def partner(reviewer):
    """Keep the source model separate even when Gemma is assigned to review."""
    return REVIEWER if reviewer == AUTHOR else AUTHOR


def read_solvers(folder):
    files = sorted(folder.glob("solver-*.json"))
    output = {}
    for f in files:
        x = load(f)
        name = x["config"]["identity"]["model"]
        if name in output:
            raise ValueError("Duplicate model")
        output[name] = x
    return output


def validate_solvers(solvers, reviewer):
    rows = unique_inputs()
    for name, data in solvers.items():
        spec = data["config"]
        if (
            spec["version"] != "cc.solver/2.3"
            or spec["identity"]["model"] != name
            or spec["inputs"] != models.fingerprint(rows)
            or set(rows) != set(data["answers"])
        ):
            raise ValueError("Incompatible or incomplete solver data")
        for t, (inputs, lang) in rows.items():
            row = data["answers"][t]
            if (
                row["input_hash"] != models.fingerprint(inputs)
                or len(row["answers"]) != 3
            ):
                raise ValueError("Unexpected solver record")
            if any(
                a not in q["options"] + ["unclear"]
                for a, q in zip(row["answers"], inputs["tasks"], strict=True)
            ):
                raise ValueError("Invalid solver answer")
            if (
                not row["calls"]
                or not row["calls"][-1]["valid"]
                or any(
                    c["model"] != name or c["digest"] != spec["identity"]["digest"]
                    for c in row["calls"]
                )
            ):
                raise ValueError("Unverified solver call")
    if solvers[reviewer["model"]]["config"]["identity"] != reviewer:
        raise ValueError("Reviewer changed")
    models.assert_pair(solvers[partner(reviewer["model"])]["config"]["identity"], reviewer)


def reader(folder, records, *, offline=False, repeats=None):
    """Never generate an answer here. A missing or incompatible record is an error."""

    def response(identity, phase, t, v, j, role):
        messages, schema, orders = prompt(j, role)
        token = models.fingerprint(
            [PROTOCOL, identity, phase, t, v, role, messages, schema, orders]
        )
        key = f"{phase}-{t}-{v}-{role}"
        if offline:
            if key not in records:
                raise ValueError("Missing evidence " + key)
            record = records[key]
        else:
            log = load(folder / "calls" / (key + ".json"))
            stats = log["stats"]
            if (
                stats["request_hash"] != models.fingerprint([messages, schema])
                or stats["model"] != identity["model"]
                or stats["finish"] != "stop"
                or stats["constrained"] is not True
                or log["result"] != models.parse(log["raw"], schema)
            ):
                raise ValueError("Invalid response " + key)
            record = [
                log["token"],
                log["result"],
                stats["seconds"],
                stats["input_tokens"],
                stats["output_tokens"],
                len(log["retries"]),
            ]
            records[key] = record
        if (
            record[0] != token
            or len(record) != 6
            or min(record[2:5]) <= 0
            or record[3] >= 1440
        ):
            raise ValueError("Stale or truncated cell " + key)
        parsed = models.parse(models.dump(record[1]), schema)
        if repeats is not None:
            # Exclude phase and condition. Only identical presented inputs count.
            group = (role, t, models.fingerprint([identity, messages, schema]))
            repeats.setdefault(group, []).append(models.fingerprint(parsed))
        return parsed

    return response


def coded(response, t, v, phase, job):
    outputs = {
        role: response(job["reviewer"], phase, t, v, job, role) for role in LANES
    }
    profiles = {}
    graded = questions(job["course"])[1:]
    for role in PROFILES:
        answers = []
        for i, q in enumerate(graded, 1):
            sel = outputs[role][f"q{i}"]
            opts = q["options"].splitlines()
            pos = str(opts.index(sel) + 1) if sel in opts else "unclear"
            answers.append(dict(option=pos, correct=pos == q["key"]))
        profiles[role] = dict(answers=answers, reason=models.dump(outputs[role]))
    codes = {role: outputs[role]["decision"] for role in SPECIAL}
    return dict(profiles=profiles, coded=codes, critic=dict(verdict=codes["critic"]))


def setup(source, solvers, reviewer):
    job = copy.deepcopy(source)
    name = partner(reviewer["model"])
    job.update(identity=solvers[name]["config"]["identity"], reviewer=reviewer)
    job["brief"].update(model=name, reviewer=reviewer["model"])
    return job


def changeset(studio, rows, solvers, reviewer, response):
    for t, v, source, _ in rows:
        job = setup(source, solvers, reviewer)
        findings_initial = findings(
            job,
            studio,
            lambda _: None,
            STUDY,
            lambda changed: coded(response, t, v, "initial", changed),
        )
        if not findings_initial.get("coded"):
            raise ValueError("Incomplete evaluation")
        if any(x["expected"] for x in findings_initial["checks"]):
            candidate = patch(job, findings_initial, lambda _: None, [])
            if (
                len(changes(job["course"], candidate)) != 1
                or studio.audit(candidate)["blocks"]
            ):
                raise ValueError("Out-of-scope edit or unsafe candidate")
            job.update(course=candidate, lessons=candidate["lessons"])
            yield t, v, job


def second_pass(folder, workers=1):
    spec = load(folder / "initial.json")
    reviewer = spec["model"]
    solvers = {
        k: v
        for k, v in read_solvers(folder).items()
        if k in (partner(reviewer["model"]), reviewer["model"])
    }
    validate_solvers(solvers, reviewer)
    with engine() as studio:
        candidates = list(
            changeset(studio, list(samples()), solvers, reviewer, reader(folder, {}))
        )
    if len(candidates) != 90:
        raise ValueError("Unexpected number of eligible repairs")
    # Identical repaired versions are re-evaluated separately for every mutation.
    run_cells(folder, reviewer, "recheck", candidates, workers)


def evaluate(studio, source, reference, t, v, solvers, reviewer, response):
    job = setup(source, solvers, reviewer)
    phases = []

    def panel(current):
        phase = "recheck" if phases else "initial"
        phases.append(phase)
        return coded(response, t, v, phase, current)

    review(job, studio, lambda _: None, True, _rubric=STUDY, _panel=panel)
    attempts = job.get("repairs", [])
    initial = attempts[0]["original"] if attempts else job["review"]
    candidate = attempts[0].get("after") if attempts else None
    if len(phases) != 1 + int(candidate is not None) or len(attempts) > 1:
        raise ValueError("Incomplete review")
    edits = changes(source["course"], job["course"])
    changed = bool(edits)
    if changed and (not candidate or not attempts[0]["accepted"]):
        raise ValueError("Unreviewed edit")
    differences = changes(reference, job["course"])
    if job["state"] == "blocked" and changed:
        raise ValueError("Rollback failed")

    def status(report):
        rules = bool(report["studio"]["blocks"] or report["checks"])
        blind = any(not a["correct"] for a in report["student"])
        critics = any(r != "PASS" for r in report["coded"].values())
        return dict(
            rules=rules,
            blind=blind,
            critics=critics,
            model=blind or critics,
            combined=bool(report["problems"]),
        )

    def choices_by_profile(report):
        return {
            role: [entry["option"] for entry in profile["answers"]]
            for role, profile in report["profiles"].items()
        }

    expected = questions(reference)
    author = solvers[partner(reviewer["model"])]["answers"][t]
    if author["input_hash"] != models.fingerprint(stimulus(job)):
        raise ValueError("Changed visible question")
    selected = [a["option"] for a in initial["student"]]
    return dict(
        topic=t,
        condition=v,
        blocked=status(initial),
        choice=selected,
        choices=choices_by_profile(initial),
        author_correct=[
            a == q["options"].splitlines()[int(q["key"]) - 1]
            for q, a in zip(expected, author["answers"], strict=True)
        ],
        codes=initial["coded"],
        checks=[x["field"] for x in initial["checks"]],
        rules=[r["rule"] for r in initial["studio"]["blocks"]],
        recheck=dict(
            blocked=status(candidate),
            codes=candidate["coded"],
            choices=choices_by_profile(candidate),
            choice=[a["option"] for a in candidate["student"]],
        )
        if candidate
        else None,
        proposed=attempts[0]["changes"] if candidate else [],
        proposal_matches=(
            attempts[0]["changes"] == changes(source["course"], reference)
            if candidate
            else None
        ),
        decision="restored"
        if changed and not differences
        else "rollback"
        if candidate
        else "hold"
        if job["state"] == "blocked"
        else "pass",
        eligible=job["state"] == "review",
        restored=changed and not differences,
        edits=edits,
        differences=differences,
    )


def assess(config, solvers, records, folder=None, *, repeats=None):
    rows = list(samples())
    if config["protocol"] != PROTOCOL or config["inputs"] != models.fingerprint(rows):
        raise ValueError("Changed cohort or protocol")
    validate_solvers(solvers, config["reviewer"])
    response = reader(folder, records, offline=folder is None, repeats=repeats)
    with engine() as sdk:
        results = [
            evaluate(sdk, j, c, t, v, solvers, config["reviewer"], response)
            for t, v, j, c in rows
        ]
    if (
        len(records) != 2100
        or len(results) != 120
        or sum(r["recheck"] is not None for r in results) != 90
        or any(r["eligible"] and r["differences"] for r in results)
    ):
        raise ValueError("Missing evidence or defective released version")
    return results
