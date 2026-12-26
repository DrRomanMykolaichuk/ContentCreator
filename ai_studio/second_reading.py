"""Second presentation for supported, disputed scored answers in the editor."""

from .models import ask, choice, obj, string
from .study26.calibration import POLICY


def retry_disputes(job, report, docs, publish):
    """Diagnostic only. Never mutate a vote, a key or an instructor decision."""
    if not POLICY["second_blind"] or report["checks"] or report["studio"]["blocks"]:
        return []
    complete = {
        x["lesson"] for x in report["explanations"] if x["block"] == 1 and x["complete"]
    }
    proofs = {
        x["lesson"]: x
        for x in report["calculations"]
        if x["block"] == 1 and x.get("reduced")
    }
    graded = [
        (i, lesson["blocks"][0])
        for i, lesson in enumerate(job["course"]["lessons"], 1)
        if lesson["mode"] == "score"
    ]
    results = []
    for (i, q), attempt in zip(graded, report["student"], strict=True):
        if i not in complete or i not in proofs or attempt["correct"]:
            continue
        proof = proofs[i]
        refs = [docs[k] for k in proof["refs"]]
        if proof["method"] == "net":
            refs = [
                "The budget already excludes the reserve. Choose the highest Q among actions costing at most this budget."
            ]
        elif proof["method"] == "group":
            refs = ["Multiply the two numbers."]
        opts = q["options"].splitlines()
        rotated = opts[1:] + opts[:1]
        answer = ask(
            job,
            "Virtual Student / second reading",
            "Solve this reduced problem independently. Select the exact option text or unclear. Explain your calculation.",
            {"question": proof["reduced"], "options": rotated, "references": refs},
            obj(reason=string(190), answer=choice(rotated + ["unclear"])),
            publish,
            reviewer="expert",
        )
        value = answer["answer"]
        results.append(
            {
                "lesson": i,
                "body": proof["reduced"],
                "initial": attempt["option"],
                "option": str(opts.index(value) + 1) if value in opts else "unclear",
                "reason": answer["reason"],
                "matches": value == proof["answer"],
            }
        )
    return results
