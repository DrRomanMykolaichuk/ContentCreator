"""Separate evidence, alignment and feedback reviews. No prior verdict in any prompt."""

import re
from decimal import Decimal

from . import research
from .knowledge import chunks
from .study26.calibration import POLICY
from .models import ask, choice, dump, obj, string

ROLES = {
    "facts": (
        "Перевірка фактів",
        "Compare factual claims and worked examples with the cited evidence. "
        "Identify invented facts or changed limits. Explicitly hypothetical inputs are allowed.",
    ),
    "alignment": (
        "Відповідність меті",
        "Compare the outcome and proof with what the learner actually does. "
        "Could a learner pass without demonstrating the target skill? Reject vocabulary "
        "matching as sole evidence of solving a quantitative decision. For external "
        "assessment look for a relevant work product or performance.",
    ),
    "feedback": (
        "Пояснення відповідей",
        "Verify the explanation of every practice and scored item against the question, "
        "evidence and correct option. Check boundary cases. A correct key cannot excuse "
        "false practice feedback. Ignore purely reflective prompts.",
    ),
}


def submitted(block):
    """A one-based option index is not an answer value. Keep the stored key private."""
    if block.get("type") != "single" or "key" not in block:
        return block
    options = block["options"].splitlines()
    key = block["key"]
    if key not in {str(i) for i in range(1, len(options) + 1)}:
        raise ValueError("Хибний номер варіанта відповіді.")
    return {k: v for k, v in block.items() if k != "key"} | {
        "submitted_answer": options[int(key) - 1]
    }


def computed_answers(job):
    from .numeric import calculations

    return [{k: p[k] for k in ("lesson", "block", "answer")} for p in calculations(job)]


def specialists(job, evidence, publish, *, roles=tuple(ROLES), current=True):
    course = job["course"]
    results = {}
    legal = {str(i + 1): refs for i, refs in enumerate(job["refs"])}
    citations = {f"{i}@{ref}": (i, ref) for i, refs in legal.items() for ref in refs}
    schema = obj(
        verdict=choice(["PASS", "BLOCK", "UNCERTAIN"]),
        citation=choice(citations),
        finding=string(220),
        remedy=string(180),
    )
    for role in roles:
        _, task = ROLES[role]
        lessons = []
        for i, lesson in enumerate(course["lessons"], 1):
            blocks = []
            for b in lesson["blocks"]:
                omit = {"media", "image", "starter"}
                if role == "alignment":
                    omit.update(("key", "feedback"))
                block = {k: v for k, v in b.items() if k not in omit}
                if research.enabled(job["brief"]):
                    block = research.reviewer_view(
                        block, hide_answers=role == "alignment"
                    )
                blocks.append(submitted(block) if current else block)
            lessons.append(
                dict(
                    lesson=str(i),
                    refs=legal[str(i)],
                    mode=lesson["mode"],
                    blocks=blocks,
                )
            )
        data = dict(
            evidence=evidence,
            outcome=course["goal"],
            proof=job["selected"]["proof"],
            lessons=lessons,
        )
        if research.enabled(job["brief"]):
            research.review_context(data, job["brief"], blind=role == "alignment")
        if "panel" in job and role != "alignment":
            data["computed_answers"] = computed_answers(job)
        if len(dump(data).encode()) > 22000:
            raise OverflowError("Завеликий контекст рецензування. Скоротіть матеріал.")
        instruction = (
            "For single choice, submitted_answer is the proposed option text. Give one concise observation and corrective action. "
            if current
            else "Keys are one-based. Give one concise, specific observation and corrective action. "
        )
        if research.enabled(job["brief"]):
            instruction = research.REVIEW_NOTE + {
                "facts": "Compare demands, shortfalls and remaining stock with reference_trials. Check the verdict on each claim. ",
                "alignment": "Check whether the learner must predict, test, explain and submit evidence for the selected outcome. ",
                "feedback": "Check explanations against reference_trials and the meaning of each exercise. ",
            }[role]
        if role == "feedback" and POLICY["double_conclusion"]:
            instruction += (
                "Check intermediate arithmetic and the last action separately. "
                "Recompute the action from the stated rule even when the sum is correct. "
            )
        result = ask(
            job,
            "Specialist / " + role,
            task
            + " Select one relevant lesson@source pair from the citation enum. "
            + instruction
            + "Use PASS for no conflict, BLOCK for a demonstrated defect, UNCERTAIN for insufficient "
            "evidence. For PASS give a brief supporting fact and use '-' as remedy.",
            data,
            schema,
            publish,
            reviewer=role,
        )
        result["lesson"], result["ref"] = citations[result.pop("citation")]
        # Never invent a substitute citation when the reviewer omitted a finding or remedy.
        if not result["finding"].strip() or (
            result["verdict"] != "PASS" and result["remedy"].strip() in ("", "-")
        ):
            result.update(
                verdict="UNCERTAIN",
                finding=result["finding"].strip()
                or "Рецензент не надав обґрунтування.",
                remedy="Висновок неповний. Звірте вправу з її джерелом та повторіть перевірку.",
            )
        results[role] = {**result, "excerpt": evidence[result["ref"]]}
    return results


def passed(report, job):
    rows = report.get("specialists", {})
    if set(rows) != set(ROLES) or report.get("checks") != []:
        return False
    evidence = chunks(job["brief"]["source"])
    for row in rows.values():
        lesson = row.get("lesson")
        if not isinstance(lesson, str) or lesson not in {
            str(i + 1) for i in range(len(job["refs"]))
        }:
            return False
        if (
            row.get("verdict") != "PASS"
            or row.get("ref") not in job["refs"][int(lesson) - 1]
            or not row.get("finding", "").strip()
            or not row.get("excerpt")
            or row["excerpt"] != evidence.get(row["ref"])
        ):
            return False
    return True


# This grammar is intentionally narrow. Do not infer objectives from arbitrary numbers.
NUM = r"-?\d{1,9}(?:[.,]\d{1,6})?"
CANDIDATE = rf"([A-Z])\s*\((\d{{1,9}}),\s*Q\s*=\s*({NUM})\)"
BUDGET = re.compile(
    rf"(?:(?:Новий запит|New request)\.\s*)?(?:Бюджет|Budget)\s*[:=]?\s*(\d{{1,9}})\.\s*"
    rf"(?:Дії|Actions)\s+{CANDIDATE},\s*{CANDIDATE},\s*{CANDIDATE}\.\s*"
    r"(?:Що вибрати|Which action)\?",
    re.I,
)


def budget_key(block, goal):
    """Solve only an unambiguous, explicitly requested max-Q-under-budget task."""
    if (
        block["type"] != "single"
        or not re.search(r"бюджет|budget", goal, re.I)
        or not re.search(
            r"(?:найбільш|максимальн|maximum|highest|maximise|maximize)\S*\s+Q\b",
            goal,
            re.I,
        )
        or re.search(r"мінім|minimum|lowest|\bnot\b|\bне\b", goal, re.I)
    ):
        return None
    match = BUDGET.fullmatch(block["body"].strip())
    if not match:
        return None
    limit, *parts = match.groups()
    actions = {
        a.upper(): (int(c), Decimal(q.replace(",", ".")))
        for a, c, q in zip(parts[::3], parts[1::3], parts[2::3])
    }
    options = [
        re.sub(r"^(Дія|Action)\s+", "", s.strip(), flags=re.I).upper()
        for s in block["options"].splitlines()
    ]
    if len(options) != 3 or len(set(options)) != 3 or set(options) != set(actions):
        return None
    feasible = [(q, a) for a, (cost, q) in actions.items() if cost <= int(limit)]
    if not feasible:
        return None
    best = max(feasible)[0]
    winners = [a for q, a in feasible if q == best]
    return str(options.index(winners[0]) + 1) if len(winners) == 1 else None


def explicit_answer(feedback, options):
    """Only a clearly labelled final choice, never a bare mention of a distractor."""
    m = re.search(
        r"(?:→|\bcorrect answer\s*[:=]|\bправильна відповідь\s*[:=]|"
        r"requires this action:|потрібно обрати|рішення\s*[:=]|decision\s*[:=]|"
        r"\bshould\s+(?:select|choose|pick)(?:\s+(?:the\s+)?option)?|"
        r"\bслід\s+(?:вибрати|обрати)(?:\s+варіант)?)\s*"
        r"""[«"'“]?([^»"”\n]+?)[»"'”]?[.!]?\s*$""",
        feedback,
        re.I,
    )
    if m and re.search(
        r"\b(?:не|ніколи|помилково|not|never|incorrectly|wrong|false|incorrect|avoid)\b",
        re.split(r"[.!?\n]", feedback[: m.start()])[-1],
        re.I,
    ):
        return None
    if not m:
        return None
    selected = m[1].strip().casefold().rstrip(".!")
    matches = [
        str(i)
        for i, opt in enumerate(options, 1)
        if opt.strip().casefold().rstrip(".!") == selected
    ]
    return matches[0] if len(matches) == 1 else None


def contradictions(course, arithmetic):
    for i, lesson in enumerate(course["lessons"], 1):
        for j, b in enumerate(lesson["blocks"], 1):
            if b["type"] != "single":
                continue
            expected = arithmetic(b) or budget_key(b, course["goal"])
            named = explicit_answer(b.get("feedback", ""), b["options"].splitlines())
            if expected and expected != b["key"]:
                yield dict(
                    lesson=i,
                    block=j,
                    field="key",
                    expected=expected,
                    reason="Ключ суперечить незалежному обчисленню.",
                )
            if named and named != (expected or b["key"]):
                yield dict(
                    lesson=i,
                    block=j,
                    field="feedback",
                    expected=expected,
                    reason="Пояснення називає іншу відповідь. Звірте ключ і пояснення.",
                )
