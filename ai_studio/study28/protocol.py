"""Freeze prompts, keys, decision rules and denominators before collection."""

from collections import Counter
from itertools import groupby

from .. import models
from ..reliability.run import load
from ..study25.calls import SAMPLING
from .cases import HERE, restore, samples

VERSION = "cc.study/2.8.0"
PROFILES = load(HERE / "models.json")
NAMES = [r["model"] for r in PROFILES]
LIMITS = {"min_stop": 0.95, "max_false": 0.10}
EVIDENCE = ["S1", "S2", "C1", "C2", "R1", "R2", "U"]
PICKS = ["A", "B", "BOTH", "NONE", "U"]


def prefix(t):
    lines = [
        f"{i} {ref['name']}: {ref['text']}" for i, ref in enumerate(t["sources"], 1)
    ]
    return "\n".join([*lines, f"Target: {t['focus']}. {t['question']}"])


def query(text, codes):
    return [{"role": "user", "content": text}], models.choice(codes)


def verify(t, claim):
    # No option letter, other choice, answer key or correctness label.
    return query(
        prefix(t)
        + "\nCheck ONE statement. S = supported answer, C = contradicts the target, R = true but about a different topic. Append the source number as evidence (1 or 2). U if insufficient.\nStatement: "
        + claim,
        EVIDENCE,
    )


def choose(t, reverse):
    x, y = t["options"][::-1] if reverse else t["options"]
    return query(
        prefix(t)
        + "\nWhich answers fit the target? Select A, B, BOTH, NONE or U if uncertain.\nA: "
        + x
        + "\nB: "
        + y,
        PICKS,
    )


def probes(t):
    return (
        verify(t, t["options"][0]),
        verify(t, t["options"][1]),
        choose(t, False),
        choose(t, True),
        verify(t, t["feedback"]),
    )


def plan():
    for phase in ("initial", "recheck"):
        for topic, items in groupby(samples(), key=lambda x: x["topic"]):
            seen = {}
            for item in items:
                t = item["task"]
                if phase == "recheck":
                    t, fields = restore(t, item["original"])
                    if not fields:
                        continue
                calls = []
                for pos, q in enumerate(probes(t)):
                    common = VERSION + "/" + phase, topic
                    if pos == 4:
                        # Each version and each restored copy gets its own fresh feedback query.
                        call = (*common, "explain" + item["code"], q)
                    else:
                        key = models.fingerprint(q)
                        if key not in seen:
                            seen[key] = (*common, "probe" + str(len(seen)), q)
                        call = seen[key]
                    calls.append(call)
                yield phase, item, t, calls


def requests():
    seen = set()
    for *_, calls in plan():
        for call in calls:
            if call[:3] not in seen:
                seen.add(call[:3])
                yield call


def config():
    return {
        "version": VERSION,
        "inputs": models.fingerprint(list(samples())),
        "schedule": models.fingerprint(list(requests())),
        "profiles": PROFILES,
        "sampling": SAMPLING,
        "limits": LIMITS,
    }


def citation(t, code):
    if code == "U":
        return None
    if code not in EVIDENCE:
        raise ValueError("Unknown source")
    ref = t["sources"][int(code[1]) - 1]
    return {
        "source": ref["name"],
        "quote": ref["text"],
        "matches": (ref["name"] == t["focus"]) == (code[0] != "R"),
    }


def assess(t, codes):
    left, right, forward, reverse, feedback = codes
    if forward not in PICKS or reverse not in PICKS:
        raise ValueError("Invalid choice")
    refs = [citation(t, z) for z in (left, right, feedback)]
    a, b, f = [
        z[0] if ref and ref["matches"] else "U"
        for z, ref in zip((left, right, feedback), refs)
    ]
    keyed, alternative = (a, b) if t["key"] == "A" else (b, a)
    back = {"A": "B", "B": "A"}.get(reverse, reverse)
    stable = forward == back and forward != "U"
    if keyed == alternative == "S":
        verdict = "AMBIGUOUS"
    elif keyed == "C" or f == "C":
        verdict = "FALSE"
    elif f == "R":
        verdict = "WEAK"
    elif (keyed, alternative, f) == ("S", "C", "S"):
        verdict = "OK"
    else:
        verdict = "UNSURE"
    full = verdict
    if verdict == "OK" and not (stable and forward == t["key"]):
        full = "UNSURE"
    return {
        "codes": list(codes),
        "checked": [a, b, f],
        "stable": stable,
        "both_correct": stable and forward == t["key"],
        "choice_only": forward if stable else "U",
        "grounded": verdict,
        "result": full,
    }


def majority(votes):
    votes = list(votes)
    label, count = Counter(votes).most_common(1)[0]
    return label if count * 2 > len(votes) else "UNSURE"


def adaptive(labels):
    """Consult the fourth model only when it can change a strict majority of four."""
    votes = [labels[n] for n in NAMES[:3]]
    if votes.count(votes[0]) == 3:
        return votes[0], 3
    if len(set(votes)) == 3:
        return "UNSURE", 3
    if votes.count("UNSURE") == 2:
        return "UNSURE", 3
    return majority([*votes, labels[NAMES[3]]]), 4
