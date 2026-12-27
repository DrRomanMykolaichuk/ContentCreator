"""Paired policy. Inference receives the question and retrieved rule only."""

import re
from pathlib import Path

from .. import models
from ..study29.cases import make_bank
from ..study29.protocol import guard, request
from ..study30 import protocol as base
from ..study30.live import published

HERE = Path(__file__).parent
VERSION = "cc.study/3.1.0"
LEAD = base.PRIMARY["model"]
AUTHOR = base.WRITER
ROSTER = base.PROFILES
LIMIT = base.MAX_ROUNDS
CLAUSE = re.compile(
    r",\s+(?:тому що|адже|проте|однак|але|тому|бо|а|і|й|while|whereas|because|but|yet|and|so)\s+",
    re.IGNORECASE,
)
KNOWN = "Номер наступного рядка зберігати заборонено, бо читання відновлюється з збереженого."


def assessment():
    return make_bank(HERE / "assessment.txt", 30, 3101, "P")


def regression():
    reference = next(r for r in base.assessment()[1] if r["code"] == "N01a")
    control = reference["evidence"]["text"].split(". ", 1)[1]
    return [
        {
            "code": code,
            "topic": "N01",
            "task": {**reference["task"], "feedback": text},
            "evidence": reference["evidence"],
        }
        for code, text in (("N01a-bad", KNOWN), ("N01a-source", control))
    ]


def config():
    previous = published()
    return {
        "version": VERSION,
        "profiles": list(ROSTER.values()),
        "sampling": base.SAMPLING,
        "calibration": previous["config"]["calibration"],
        "baseline": previous["fit"]["selected"],
        "assessment": models.fingerprint(assessment()),
        "challenge": models.fingerprint(regression()),
        "limits": base.LIMITS,
        "rounds": LIMIT,
    }


def atoms(text):
    """Split explicit clause boundaries, never silently drop a tail or split a list."""
    units = []
    for sentence in base.claims(text):
        pieces = CLAUSE.split(sentence)
        if any(not part.strip() for part in pieces):
            raise ValueError("Порожня частина пояснення.")
        units.extend(part.strip() for part in pieces)
    if len(units) > 10:
        raise ValueError("Скоротіть пояснення до десяти частин.")
    return units


def probe_atoms(task, ref):
    for i, part in enumerate(atoms(task["feedback"])):
        query = dict(base.questions({**task, "feedback": part}, ref))["claim0"]
        yield f"claim{i}", query


def reconsider(task, ref, key):
    start = f"Apply this source literally. Pay attention to negation, quantifiers and order.\nSource: {ref['text']}\n"
    if key.startswith("option"):
        answer = task["options"][int(key[-1])]
        return request(
            start + f"Question: {task['question']}\nAnswer to check: {answer}\n"
            "Is this specific answer supported? YES if justified, NO for the opposite or unsupported answer.",
            models.choice(["YES", "NO"]),
        )
    part = atoms(task["feedback"])[int(key[5:])]
    return request(
        start + f"Check only this claim: {part}\n"
        "Choose TRUE for a fact justified by the source, FALSE for an incompatible statement, "
        "UNRELATED for a different subject or insufficient evidence.",
        models.choice(["TRUE", "FALSE", "UNRELATED"]),
    )


def decision(t, v):
    yes = [letter for i, letter in enumerate("AB") if v[f"option{i}"] == "YES"]
    if len(yes) == 2:
        return "AMBIGUOUS"
    if yes != [t["key"]]:
        return "UNSURE"
    values = [v[f"claim{i}"] for i in range(len(atoms(t["feedback"])))]
    if "FALSE" in values:
        return "FALSE"
    if "UNRELATED" in values:
        return "WEAK"
    return "OK" if set(values) == {"TRUE"} else "UNSURE"


def arbitrate(task, left, right, checks):
    if right is None:
        return "UNSURE"
    votes = {}
    for key, a in left.items():
        b = right[key]
        if a == b:
            votes[key] = a
        else:
            vote = checks[key]
            votes[key] = vote if vote in (a, b) else "UNSURE"
    return decision(task, votes)


def sentences(ref):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", ref["text"]) if s.strip()]


def available(t, ref, history):
    seen = {a["text"].casefold() for a in history}
    return [
        s
        for s in sentences(ref)
        if len(s) <= 240
        and s.casefold() not in seen
        and guard(t, {"field": "feedback", "text": s}) == "ok"
    ]


def edit_request(r):
    t, ref, label, history = r["task"], r["evidence"], r["decision"], r["attempts"]
    if (
        label not in base.EDITABLE
        or len(history) >= LIMIT
        or (history and history[-1]["stop"])
    ):
        raise ValueError("No further attempt allowed")
    if label == "AMBIGUOUS":
        return base.revision(t, ref, label, history)
    choices = available(t, ref, history)
    if not choices:
        raise ValueError("No complete unused source sentence")
    answer = t["options"][int(t["key"] == "B")]
    prompt = (
        f"Select the single complete sentence from the source that best justifies the answer. "
        f"Keep wording unchanged.\nSource: {ref['text']}\nQuestion: {t['question']}\nAnswer: {answer}\n"
    )
    if history:
        prompt += (
            f"Previous sentence rejected: {history[-1]['reason']}. Choose another.\n"
        )
    prompt += "Candidates:\n" + "\n".join(
        f"{i + 1}. {s}" for i, s in enumerate(choices)
    )
    return request(
        prompt,
        models.obj(sentence=models.choice([str(i + 1) for i in range(len(choices))])),
    )


def proposal(r, value):
    label = r["decision"]
    if label == "AMBIGUOUS":
        text = value["text"]
    else:
        text = available(r["task"], r["evidence"], r["attempts"])[
            int(value["sentence"]) - 1
        ]
    a = base.draft(r["task"], label, r["attempts"], text)
    if a["field"] == "feedback" and text not in sentences(r["evidence"]):
        a["guard"] = "unanchored"
    return a


def source_query(t, ref, field, text):
    """The independent judge gets neither key, gold, prior diagnosis nor desired verdict."""
    item = "Proposed answer" if field == "distractor" else "Proposed explanation"
    return request(
        f"Judge one text against the original source. Use no outside facts.\n"
        f"Source: {ref['text']}\nQuestion: {t['question']}\n{item}: {text}\n"
        "Return SUPPORTED if relevant and fully justified, REFUTED if contradicted by the source, "
        "or UNKNOWN for irrelevant material or insufficient evidence.",
        models.choice(["SUPPORTED", "REFUTED", "UNKNOWN"]),
    )


def certify(ref, field, text, verdict):
    if field == "feedback":
        return text in sentences(ref) and verdict == "SUPPORTED"
    return field == "distractor" and verdict == "REFUTED"


def finish(r, judge):
    """No veto override after editing. Never retry a failure on a protected field."""
    a = r["attempts"][-1]
    reasons = []
    blocked = False
    if a["guard"] != "ok":
        reasons.append(a["guard"])
    if a["guard"] not in ("invalid", "multiple", "unanchored"):
        for name in (LEAD, judge):
            v = a["votes"][name]
            key = int(a["task"]["key"] == "B")
            label = decision(a["task"], v)
            if label != "OK":
                reasons.append(label)
            blocked |= v[f"option{key}"] != "YES"
            if a["field"] == "feedback":
                blocked |= v[f"option{1 - key}"] != "NO"
            else:
                blocked |= any(
                    val != "TRUE" for k, val in v.items() if k.startswith("claim")
                )
        if not certify(r["evidence"], a["field"], a["text"], a["audit"]):
            reasons.append("source " + a["audit"])
    stop = ""
    if not reasons:
        stop = "candidate"
    elif blocked:
        stop = "protected"
    elif a["guard"] == "repeated":
        stop = "cycle"
    elif len(r["attempts"]) >= LIMIT:
        stop = "limit"
    elif a["field"] == "feedback" and not available(
        r["task"], r["evidence"], r["attempts"]
    ):
        stop = "exhausted"
    a.update(
        stop=stop, passed=stop == "candidate", reason=", ".join(dict.fromkeys(reasons))
    )


def route(r):
    if r["decision"] == "OK":
        return "keep"
    if r["decision"] not in base.EDITABLE:
        return "hold"
    if not r["attempts"]:
        if r["decision"] != "AMBIGUOUS" and not available(r["task"], r["evidence"], []):
            return "hold"
        return "retry"
    stop = r["attempts"][-1]["stop"]
    return "candidate" if stop == "candidate" else "rollback" if stop else "retry"
