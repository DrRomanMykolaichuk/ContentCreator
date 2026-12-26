"""Reconstruct all decisions from request-bound raw JSON. Never export a course."""

from collections import Counter
from itertools import chain
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from .. import models
from ..bridge import engine
from ..decisions import route
from ..numeric import calculations, checks
from ..reliability.kit import materials, page
from ..reliability.run import load, save
from ..review import changes
from ..study22 import base
from ..study23.blind import questions
from .calls import PROTOCOL, SAMPLING, calibration, token, validate
from .cases import FAMILIES, samples
from .panel import JUDGES, panel_requests, requests, scenarios
from .router import choose, policy


def specification():
    return {
        "protocol": PROTOCOL,
        "sampling": SAMPLING,
        "inputs": models.fingerprint(list(samples())),
        "policy": policy(),
    }


def schedule():
    return chain(calibration(), requests())


def decode(records, entries):
    answers = {}
    seen = set()
    for entry in entries:
        identity = entry["identity"]
        for req in schedule():
            key = token(identity, *req)
            if key not in records:
                raise ValueError("Missing response " + key)
            answers[key] = validate(records[key], identity, req[-1])
            seen.add(key)
    if seen != set(records):
        raise ValueError("Unexpected responses")
    return answers


def evaluate(job, outputs, blocks):
    qs = questions(job["course"])[1:]
    choice = []
    for i, q in enumerate(qs, 1):
        selected = outputs[f"expert{i}"]["answer"]
        options = q["options"].splitlines()
        choice.append(
            str(options.index(selected) + 1) if selected in options else "unclear"
        )
    blind = choice != [q["key"] for q in qs]
    codes = {role: outputs[role]["decision"] for role in JUDGES}
    objection = any(v != "PASS" for v in codes.values())
    hard = bool(blocks or list(checks(job)))
    proofs = calculations(job)
    action = route(
        blocked=hard,
        insufficient="unclear" in choice or "UNCERTAIN" in codes.values(),
        disputed=blind,
        objection=objection,
        proven=len(proofs) == 3,
    )
    return {
        "choice": choice,
        "codes": codes,
        "route": action,
        "blocked": {
            "blind": blind,
            "critics": objection,
            "rules": hard,
            "combined": hard or blind or objection,
        },
    }


def summarize(rows):
    good = [x for x in rows if x["condition"] == "clean"]
    bad = [x for x in rows if x["condition"] != "clean"]
    # Three independently repaired versions converge to one unique document per topic.
    distinct = {x["topic"]: x["recheck"] for x in bad}
    if len(distinct) * 3 != len(bad) or any(
        x["recheck"] != distinct[x["topic"]] for x in bad
    ):
        raise ValueError(
            "Corrected versions no longer share a single decision per topic"
        )
    return {
        "clean": sum(x["eligible"] for x in good),
        "blocked": sum(x["blocked"]["combined"] for x in bad),
        "rules": sum(x["blocked"]["rules"] for x in bad),
        "missed_without_rules": sum(
            not (x["blocked"]["blind"] or x["blocked"]["critics"]) for x in bad
        ),
        "blind_both": sum(not x["blocked"]["blind"] for x in good),
        "exact": sum(x["exact"] for x in bad),
        "corrected": sum(x["eligible"] for x in bad),
        "distinct_passed": sum(not x["blocked"]["combined"] for x in distinct.values()),
        "pending": sum(not x["eligible"] for x in rows),
        "routes": dict(Counter((x["recheck"] or x)["route"] for x in rows)),
    }


def compute(records):
    config = specification()
    entries = config["policy"]
    identities = {e["identity"]["model"]: e["identity"] for e in entries}
    if len(identities) != 2:
        raise ValueError("Two distinct reviewers required")
    models.assert_pair(*identities.values())
    answers = decode(records, entries)
    assignments = {f: choose(entries, f) for f in FAMILIES}
    schemes = {
        name: {f: dict.fromkeys(["expert", *JUDGES], name) for f in FAMILIES}
        for name in identities
    }
    schemes["adaptive"] = assignments
    decisions = {k: {} for k in schemes}
    refs = {(t, v): c for t, v, _, c in samples()}
    audited = {}
    proposals = {}
    originals = {(t, v): j["course"] for t, v, j, _ in samples()}
    with engine() as studio:
        for phase, t, v, job in scenarios():
            family = (
                "expression"
                if phase == "arithmetic"
                else FAMILIES[(int(t[1:]) - 1) // 4]
            )
            course_hash = models.fingerprint(job["course"])
            if phase == "recheck":
                proposals[t, v] = changes(originals[t, v], job["course"])
                if len(proposals[t, v]) != 1:
                    raise ValueError("Expected one corrected field")
            if course_hash not in audited:
                audited[course_hash] = studio.audit(job["course"])["blocks"]
            for name, scheme in schemes.items():
                outputs = {}
                for stage, _, role, query in panel_requests(phase, t, job):
                    lane = "expert" if role.startswith("expert") else role
                    model = identities[scheme[family][lane]]
                    outputs[role] = answers[token(model, stage, t, role, query)]
                result = evaluate(job, outputs, audited[course_hash])
                if phase != "arithmetic":
                    result["exact"] = job["course"] == refs[t, v]
                decisions[name][phase, t, v] = result
    scores = {}
    by_scheme = {}
    for name, results in decisions.items():
        rows = []
        for t, v, _, _ in samples():
            initial = results["initial", t, v]
            recheck = results.get(("recheck", t, v))
            final = recheck or initial
            passed = not final["blocked"]["combined"]
            if passed and not final["exact"]:
                raise ValueError("Invalid accepted version")
            rows.append(
                dict(
                    **{k: x for k, x in initial.items() if k != "exact"},
                    topic=t,
                    condition=v,
                    eligible=passed,
                    exact=final["exact"],
                    proposed=proposals.get((t, v), []),
                    recheck=recheck,
                    restored=bool(recheck and passed),
                )
            )
        by_scheme[name] = rows
        old = [r for (s, _, _), r in results.items() if s == "arithmetic"]
        scores[name] = dict(
            **summarize(rows),
            arithmetic_controls=sum(not x["blocked"]["combined"] for x in old),
            arithmetic_blind=sum(not x["blocked"]["blind"] for x in old),
            families={
                family: summarize(rows[i * 16 : i * 16 + 16])
                for i, family in enumerate(FAMILIES)
            },
        )
    # Pair unique topics, not the three identical repaired copies.
    contrasts = {}
    for name in identities:
        tables = {}
        for outcome, condition in (("control", "clean"), ("repair", "duplicate_key")):
            pairs = [
                (a["eligible"], b["eligible"])
                for a, b in zip(by_scheme["adaptive"], by_scheme[name], strict=True)
                if a["condition"] == condition
            ]
            tables[outcome] = {
                "both": sum(a and b for a, b in pairs),
                "only_adaptive": sum(a and not b for a, b in pairs),
                "only_fixed": sum(b and not a for a, b in pairs),
                "neither": sum(not a and not b for a, b in pairs),
            }
        contrasts[name] = tables
    probes = {}
    for name, identity in identities.items():
        hits = []
        for phase, t, role, query in calibration():
            selected = answers[token(identity, phase, t, role, query)]["answer"]
            q = questions(base(int(t[1:]) - 1)["course"])[int(role[-1])]
            hits.append(selected == q["options"].splitlines()[int(q["key"]) - 1])
        probes[name] = {
            "correct": sum(hits),
            "both": sum(a and b for a, b in zip(hits[::2], hits[1::2], strict=True)),
        }
    counts = dict(Counter(req[0] for req in schedule()))
    summary = {
        "protocol": PROTOCOL,
        "valid": len(records),
        "retries": sum(x["retries"] for x in records.values()),
        "per_model": counts,
        "assignments": assignments,
        "contrasts": contrasts,
        "probes": probes,
        "scores": scores,
    }
    rows = by_scheme["adaptive"]
    for i, r in enumerate(rows):
        r["comparisons"] = {
            name: by_scheme[name][i]["blocked"]["combined"] for name in identities
        }
    return {"config": config, "rows": rows, "study25": summary}


def pack(folder):
    files = folder / "calls"
    records = {}
    for entry in policy():
        for req in schedule():
            key = token(entry["identity"], *req)
            records[key] = load(files / (key + ".json"))
    result = compute(records)
    log = {
        "records": records,
        "config": result["config"],
        "result_hash": models.fingerprint(result),
    }
    save(folder / "evidence.json", dict(**log, checksum=models.fingerprint(log)))
    return result


def replay(log):
    log = dict(log)
    if (
        log.pop("checksum") != models.fingerprint(log)
        or log["config"] != specification()
    ):
        raise ValueError("Changed evidence or configuration")
    result = compute(log["records"])
    if models.fingerprint(result) != log["result_hash"]:
        raise ValueError("Changed decision")
    return result


def write_kit(result, archive):
    packets, coordinator = materials(result, samples=list(samples()))
    coordinator["study25"] = result["study25"]
    for packet in [*packets, coordinator]:
        packet["version"] = "paired-v25"
    instructions = Path(__file__).with_name("START-UK.txt").read_text(encoding="utf8")
    with ZipFile(archive, "w", ZIP_DEFLATED) as z:
        for packet in packets:
            z.writestr(
                "Reader-" + packet["reader"] + ".html", page("reader.js", packet)
            )
        z.writestr("Coordinator.html", page("coordinator.js", coordinator))
        z.writestr("START-UK.txt", instructions)
