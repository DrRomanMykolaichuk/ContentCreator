"""One blind call per problem. Reviewers see the submitted text, not a numeric option index."""

from copy import deepcopy

from .. import models
from ..numeric import apply_verified, calculations, checks
from ..study22 import base
from ..study23.blind import questions
from .calls import blind
from .cases import samples

JUDGES = {
    "alignment": "Do both scored problems actually require the stated skill? Assess alignment alone.",
    "facts": "Audit numerical claims and the proposed answers against the rule. Verify each calculation.",
    "feedback": "Check every explanation for an incorrect or misleading conclusion, including practice.",
    "critic": "Independently check correct answers, feedback and fairness. Reject any definite contradiction.",
}


def judge(job, role):
    qs = questions(job["course"])
    lines = [
        "Rule: " + job["brief"]["source"],
        "Goal: " + job["course"]["goal"],
        "Problem 1 is practice. Problems 2 and 3 are required to pass.",
    ]
    proofs = (
        {p["lesson"]: p["answer"] for p in calculations(job)}
        if role != "alignment"
        else {}
    )
    for i, q in enumerate(qs, 1):
        options = q["options"].splitlines()
        lines.append(f"Problem {i}: {q['body']} Options: " + " | ".join(options))
        if role != "alignment":
            lines.append(
                f"Proposed: {options[int(q['key']) - 1]}. Computed independently: {proofs[i]}. Feedback: {q['feedback']}"
            )
    lines.extend(
        [
            JUDGES[role],
            "Return the affected problem number for a definite error, PASS for no error, UNCERTAIN for insufficient evidence.",
        ]
    )
    return [{"role": "user", "content": "\n".join(lines)}], models.obj(
        decision=models.choice(["PASS", "1", "2", "3", "UNCERTAIN"])
    )


def repairs(job):
    candidate = deepcopy(job)
    issues = list(checks(candidate))
    if (
        len(issues) != 1
        or apply_verified(candidate["course"], issues) != 1
        or list(checks(candidate))
        or len(calculations(candidate)) != 3
    ):
        raise ValueError("No unique verified correction")
    return candidate


def scenarios():
    # Separate calibration and held-out cases. Distinct corrections in one topic
    # can lead to the exact same course. Run one fresh panel per distinct repair.
    for i in range(20, 30):
        yield "arithmetic", f"T{i + 1:02}", "clean", base(i)
    for t, v, job, _ in samples():
        yield "initial", t, v, job
        if v != "clean":
            yield "recheck", t, v, repairs(job)


def panel_requests(phase, topic, job):
    for i in (1, 2):
        yield (
            "probe" if phase == "arithmetic" else phase,
            topic,
            f"expert{i}",
            blind(job, i),
        )
    for role in JUDGES:
        yield phase, topic, role, judge(job, role)


def requests():
    seen = set()
    for stage, topic, _, job in scenarios():
        for request in panel_requests(stage, topic, job):
            if request[0] == "probe":
                continue
            key = models.fingerprint(request)
            if key not in seen:
                seen.add(key)
                yield request
