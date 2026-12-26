"""Frozen before inference. No label, repair target or reviewer vote is sent to Ollama."""

from copy import deepcopy
from itertools import product

from .. import models
from ..numeric import apply_verified, checks, explanation_audit
from ..study23.blind import questions
from ..study25.calls import SAMPLING
from ..study25.router import policy
from ..study25.scaffold import simplify
from .calibration import POLICY
from .cases import samples

VERSION = "cc.study/2.6.0"
VERDICTS = ["OK", "KEY", "STEP", "END", "MULTIPLE", "UNCLEAR"]
IDENTITIES = [p["identity"] for p in reversed(policy())]


def config():
    return {
        "protocol": VERSION,
        "inputs": models.fingerprint(list(samples())),
        "policy": POLICY,
        "identities": IDENTITIES,
        "sampling": SAMPLING,
        "acceptance": {"minimum_detection": 0.95, "maximum_false_holds": 0.10},
    }


def blind(job, assisted):
    data = job
    if assisted:
        # The first operation and order change. Keys and feedback remain invisible.
        data = deepcopy(job)
        for index, q in enumerate(questions(data["course"])):
            part = simplify(job, index)
            data["brief"]["source"] = part["brief"]["source"]
            q["body"] = questions(part["course"])[index]["body"]
    lines = [data["brief"]["source"]]
    for i, q in enumerate(questions(data["course"]), 1):
        choices = q["options"].splitlines()
        if assisted:
            choices = choices[1:] + choices[:1]
        lines.append(
            f"{i}. {q['body']} " + " ".join(f"{c}:{v}" for c, v in zip("ABC", choices))
        )
    lines.append(
        "Solve all three. Return three letters in question order. Use X for no unique answer."
    )
    return [{"role": "user", "content": "\n".join(lines)}], models.choice(
        ["".join(a) for a in product("ABCX", repeat=3)]
    )


def audit(job):
    lines = [job["brief"]["source"], job["course"]["goal"]]
    for i, q in enumerate(questions(job["course"]), 1):
        lines.append(f"{i}. {q['body']} " + " | ".join(q["options"].splitlines()))
    lines.append(
        "Audit each proposed key, calculation and final action separately. Include practice."
    )
    if POLICY["double_conclusion"]:
        lines.append(
            "A correct sum does not prove the last sentence. Check it against the rule."
        )
    lines.append(
        "OK if valid, KEY for wrong choice, STEP for bad math, END for false conclusion, MULTIPLE for several, UNCLEAR if unsure."
    )
    for i, q in enumerate(questions(job["course"]), 1):
        answer = q["options"].splitlines()[int(q["key"]) - 1]
        lines.append(f"{i}. Key: {answer}. Feedback: {q['feedback']}")
    return [{"role": "user", "content": "\n".join(lines)}], models.choice(VERDICTS)


def repair(job):
    candidate = deepcopy(job)
    issues = list(checks(candidate))
    if (
        not issues
        or apply_verified(candidate["course"], issues) != len(issues)
        or list(checks(candidate))
    ):
        raise ValueError("Repair is not fully justified")
    return candidate


def schedule():
    seen = {}
    for phase in ("initial", "recheck"):
        for topic, kind, job, _ in samples():
            if phase == "recheck":
                if not list(checks(job)):
                    continue
                job = repair(job)
            stage = VERSION + "/" + phase
            for role, query in [
                ("blind", blind(job, False)),
                ("assisted", blind(job, True)),
            ]:
                if role == "assisted" and not POLICY["second_blind"]:
                    continue
                key = (stage, topic, role)
                if key not in seen:
                    seen[key] = query
                    yield stage, topic, role, query
                elif seen[key] != query:
                    raise ValueError("Visible question changed within a topic")
            # Separate inference for each original and each corrected copy, including duplicates.
            yield stage, topic, kind, audit(job)


def compare(job, result):
    """Second reading with externally computed evidence. Never count it as blind."""
    lines = [
        "Compare the submitted work with verified evidence. Use MATCH only if all three agree."
    ]
    for p, q in zip(result, questions(job["course"]), strict=True):
        key = q["options"].splitlines()[int(q["key"]) - 1]
        lines.append(
            f"Evidence: {p['step']}. Answer: {p['answer']}. Submitted: {key}. {q['feedback']}"
        )
    return [{"role": "user", "content": "\n".join(lines)}], models.choice(
        ["MATCH", "CONFLICT", "UNCLEAR"]
    )


def confirmations():
    # Collect in advance to avoid data-dependent model swaps. Use only on disagreement.
    seen = {}
    for topic, kind, job, _ in samples():
        phase = "initial"
        if list(checks(job)):
            job, phase = repair(job), "recheck"
        key = VERSION + "/" + phase, topic, "compare"
        query = compare(job, list(explanation_audit(job)))
        if key in seen:
            if query != seen[key]:
                raise ValueError("Different repaired texts")
            continue
        seen[key] = query
        yield (*key, query)


def arbitrate(rules, complete, readings, confirmed):
    """Study endpoints only. None grants export or adjudicates a teacher's objection."""
    if rules:
        return "fix"
    if not complete or len(readings) != 2:
        return "inspect"
    if all(b and v == "OK" for b, v, _ in readings):
        return "review"
    if all(v == "OK" and (b or second) for b, v, second in readings):
        return "review"
    # A repeated specific objection always needs investigation. Otherwise require
    # two matching second readings AND a complete proof of every field.
    first, other = (r[1] for r in readings)
    if first == other and first not in ("UNCLEAR", "OK"):
        return "inspect"
    if list(confirmed) == ["MATCH", "MATCH"]:
        return "review"
    return "inspect"
