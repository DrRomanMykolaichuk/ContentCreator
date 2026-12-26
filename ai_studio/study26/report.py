"""Replay the paired experiment without contacting Ollama. No human scores here."""

from collections import Counter

from .. import models
from ..bridge import engine
from ..numeric import checks, explanation_audit
from ..reliability.run import save
from ..review import changes
from ..study23.blind import questions
from ..study25.calls import token, validate
from .cases import FAMILIES, samples
from .protocol import IDENTITIES, VERSION, arbitrate, config, repair
from .run import records, requests

TARGET = {
    "clean": "OK",
    "key": "KEY",
    "trace": "STEP",
    "conclusion": "END",
    "compound": "MULTIPLE",
}
NAMES = tuple(x["model"] for x in IDENTITIES)


def decode(log):
    answers = {}
    used = set()
    for identity in IDENTITIES:
        for req in requests():
            stage, topic, role, query = req
            key = token(identity, *req)
            if key not in log or key in used:
                raise ValueError("Incomplete or duplicate call " + key)
            used.add(key)
            answers[identity["model"], stage, topic, role] = validate(
                log[key], identity, query
            )
    if used != set(log):
        raise ValueError("Foreign records")
    return answers


def positions(code, shift=0):
    """Recover original one-based indices after the second presentation's rotation."""
    return [str(("ABC".index(c) + shift) % 3 + 1) if c != "X" else "?" for c in code]


def evaluate(job, topic, variant, phase, answers, studio):
    blocks = studio.audit(job["course"])["blocks"]
    issues = list(checks(job))
    proofs = list(explanation_audit(job))
    complete = len(proofs) == 3 and all(p["complete"] for p in proofs)
    keys = [q["key"] for q in questions(job["course"])]
    panel = {}
    readings = []
    confirmations = []
    for name in NAMES:

        def get(role, name=name):
            return answers[name, VERSION + "/" + phase, topic, role]

        blind = positions(get("blind"))
        assisted = positions(get("assisted"), 1)
        verdict = get(variant)
        # Only exact worked answers are eligible for external-evidence comparison.
        confirmed = get("compare") if complete and not blocks and not issues else None
        panel[name] = {
            "blind": blind,
            "assisted": assisted,
            "verdict": verdict,
            "comparison": confirmed,
        }
        readings.append((blind == keys, verdict, assisted == keys))
        confirmations.append(confirmed)
    hard = bool(issues or blocks)
    action = arbitrate(hard, complete, readings, confirmations)
    strict = hard or not all(b and v == "OK" for b, v, _ in readings)
    # A separate ablation retains both first readings and the assisted retry only.
    retry = arbitrate(hard, complete, readings, []) != "review"
    return {
        "route": action,
        "blocked": {
            "rules": hard,
            "strict": strict,
            "retry": retry,
            "combined": action != "review",
        },
        "codes": panel,
        "keys": keys,
        "checks": issues,
        "proofs": proofs,
        "studio": blocks,
        "comparisons": {n: p["verdict"] != "OK" for n, p in panel.items()},
    }


def counts(rows, stop):
    clean = [r for r in rows if r["condition"] == "clean"]
    bad = [r for r in rows if r["condition"] != "clean"]
    return {
        "stopped": sum(stop(r) for r in bad),
        "false_holds": sum(stop(r) for r in clean),
        "ready_after": sum(not stop(r["recheck"]) for r in bad),
    }


def paired_effects(rows, name):
    """Contrast each mutation against the same topic, not unrelated controls."""
    baseline = {
        r["topic"]: r["codes"][name]["verdict"]
        for r in rows
        if r["condition"] == "clean"
    }
    pairs = [
        (baseline[r["topic"]], r["codes"][name]["verdict"])
        for r in rows
        if r["condition"] != "clean"
    ]
    return {
        "same_category": sum(a == b for a, b in pairs),
        "both_pass": sum(a == b == "OK" for a, b in pairs),
        "both_hold": sum(a != "OK" and b != "OK" for a, b in pairs),
        "new_hold": sum(a == "OK" and b != "OK" for a, b in pairs),
        "lost_hold": sum(a != "OK" and b == "OK" for a, b in pairs),
    }


def summarize(rows, log):
    controls = [r for r in rows if r["condition"] == "clean"]
    bad = [r for r in rows if r["condition"] != "clean"]
    scores = {
        k: counts(rows, lambda r, k=k: r["blocked"][k])
        for k in ("rules", "strict", "retry", "combined")
    }
    for name in NAMES:
        scores[name] = counts(rows, lambda r, name=name: r["comparisons"][name])
        scores[name].update(
            paired=paired_effects(rows, name),
            exact_category=sum(
                r["codes"][name]["verdict"] == TARGET[r["condition"]] for r in rows
            ),
            blind=sum(
                sum(a == b for a, b in zip(r["keys"], r["codes"][name]["blind"]))
                for r in controls
            ),
            assisted=sum(
                sum(a == b for a, b in zip(r["keys"], r["codes"][name]["assisted"]))
                for r in controls
            ),
        )
    spec = config()
    limits = spec["acceptance"]
    main = scores["combined"]
    by_family = {}
    for index, family in enumerate(FAMILIES):
        group = [r for r in rows if (int(r["topic"][1:]) - 1) // 10 == index]
        by_family[family] = counts(group, lambda r: r["blocked"]["combined"])
    # A matched transition is a within-topic contrast, not 120 independent trials.
    transitions = Counter()
    for row in controls:
        transition = "".join(
            "1" if row["blocked"][k] else "0" for k in ("strict", "retry", "combined")
        )
        transitions[transition] += 1
    return {
        "protocol": VERSION,
        "inputs": spec["inputs"],
        "identities": IDENTITIES,
        "transitions": dict(transitions),
        "calls": len(log),
        "retries": sum(row["retries"] for row in log.values()),
        "seconds": {
            name: round(
                sum(
                    row["stats"]["seconds"]
                    for row in log.values()
                    if row["stats"]["model"] == name
                ),
                2,
            )
            for name in NAMES
        },
        "cases": dict(Counter(r["condition"] for r in rows)),
        "families": by_family,
        "scores": scores,
        "exact_repairs": sum(r["exact"] for r in bad),
        "all_three_ready": sum(
            all(r["restored"] for r in bad if r["topic"] == c["topic"])
            for c in controls
        ),
        "changes": sum(len(r["proposed"]) for r in bad),
        "acceptance": limits,
        "accepted": main["stopped"] / len(bad) >= limits["minimum_detection"]
        and main["false_holds"] / len(controls) <= limits["maximum_false_holds"],
    }


def compute(log):
    answers = decode(log)
    rows = []
    with engine() as studio:
        for topic, kind, job, reference in samples():
            initial = evaluate(job, topic, kind, "initial", answers, studio)
            recheck, proposed = None, []
            final = job
            if initial["checks"]:
                final = repair(job)
                proposed = changes(job["course"], final["course"])
                recheck = evaluate(final, topic, kind, "recheck", answers, studio)
            # Consult ground truth only after the initial and repeat judgments.
            exact = final["course"] == reference
            eligible = not (recheck or initial)["blocked"]["combined"]
            if eligible and not exact:
                raise ValueError("Unresolved defect was admitted")
            rows.append(
                dict(
                    topic=topic,
                    condition=kind,
                    **initial,
                    proposed=proposed,
                    recheck=recheck,
                    eligible=eligible,
                    exact=exact,
                    restored=bool(recheck and eligible),
                )
            )
    return {"config": config(), "rows": rows, "study26": summarize(rows, log)}


def pack(folder):
    raw = records(folder)
    result = compute(raw)
    obj = {
        "config": config(),
        "records": raw,
        "result_hash": models.fingerprint(result),
    }
    save(folder / "evidence.json", dict(**obj, checksum=models.fingerprint(obj)))
    return result


def replay(evidence):
    data = dict(evidence)
    if data.pop("checksum") != models.fingerprint(data) or data["config"] != config():
        raise ValueError("Changed experiment or evidence")
    result = compute(data["records"])
    if models.fingerprint(result) != data["result_hash"]:
        raise ValueError("Inconsistent result")
    return result
