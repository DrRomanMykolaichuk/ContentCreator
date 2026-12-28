"""Blind attempts, independent audit and fail-closed, bounded repairs."""

import copy
import re

from . import research
from .knowledge import chunks
from .decisions import classify, resolved
from .models import (
    ask,
    assert_pair,
    check_panel,
    choice,
    dump,
    fingerprint,
    obj,
    string,
    verify_model,
)
from .quality import workshop_checks
from .specialists import ROLES, passed, specialists, submitted, computed_answers
from .numeric import (
    apply_verified,
    calculations,
    checks as numeric_checks,
    explanation_audit,
)
from .second_reading import retry_disputes

PROFILES = {
    "expert": (
        "Експерт",
        "Solve each task precisely from the stated facts. Check boundary conditions.",
    ),
    "novice": (
        "Початківець",
        "Use only the learner-facing wording. Identify unexplained prerequisites.",
    ),
    "typical": (
        "Практик",
        "Apply the worked example to each new case. State the rule you used.",
    ),
    "shortcut": (
        "Пошук підказок",
        "Guess from wording, length or position alone. Identify any clue. Do not use subject knowledge.",
    ),
    "misconception": (
        "Хибне уявлення",
        "Consider a plausible mistaken assumption, such as reversing a boundary. Show how it could lead to a wrong choice.",
    ),
    "skeptic": (
        "Скептик",
        "Look for another defensible choice. Answer unclear if the evidence permits multiple answers.",
    ),
}
LEGACY = "cc.review/2.1"
PREVIOUS = "cc.review/2.2"
PRIOR = "cc.review/2.3"
V24 = "cc.review/2.4"
V25 = "cc.review/2.5"
RUBRIC = "cc.review/2.6"
STUDY = "cc.review/2.3-coded"


def revision(job, rubric=RUBRIC):
    return fingerprint(
        {k: job[k] for k in ("course", "refs", "selected", "identity", "reviewer")}
        | {"source": job["brief"]["source"], "rubric": rubric}
        | ({"panel": job["panel"]} if "panel" in job else {})
        | (
            {"research": job.get("plan"), "track": job["brief"]["track"]}
            if research.enabled(job["brief"])
            else {}
        )
    )


def visible(b):
    return {k: v for k, v in b.items() if k not in ("image", "media")}


def release_ok(job):
    """Only the current rubric can authorize a release, including restored projects."""
    if not _decision(job, RUBRIC):
        return False
    try:
        research.verify(job)
        return (
            job["review"].get("calculations") == calculations(job)
            and job["review"].get("explanations") == list(explanation_audit(job))
            and not list(numeric_checks(job))
        )
    except (IndexError, KeyError, ValueError, TypeError):
        return False


def _decision(job, rubric):
    r = job.get("review", {})
    if not job.get("reviewer") or not job.get("identity"):
        return False

    try:
        check_panel(job)
        if r.get("panel") != job.get("panel"):
            return False
        assert_pair(job["identity"], job["reviewer"])
    except (KeyError, ValueError, TypeError, AttributeError):
        return False
    expected = [
        l["blocks"][0]["key"] for l in job["course"]["lessons"] if l["mode"] == "score"
    ]
    profiles = r.get("profiles", {})
    if set(profiles) != set(PROFILES):
        return False
    adjudicated = rubric == RUBRIC and resolved(job, r)
    for role, p in profiles.items():
        answers = p.get("answers", [])
        if len(answers) != len(expected) or not p.get("reason"):
            return False
        if not expected and not p.get("approach"):
            return False
        if (
            role == "expert"
            and not adjudicated
            and [a.get("option") for a in answers] != expected
        ):
            return False
    if rubric == STUDY:
        return (
            r.get("rubric") == STUDY
            and r.get("revision") == revision(job, STUDY)
            and r.get("author") == job["identity"]
            and r.get("reviewer") == job["reviewer"]
            and r.get("problems") == []
            and r.get("checks") == []
            and r.get("studio", {}).get("blocks") == []
            and r.get("coded") == dict.fromkeys([*ROLES, "critic"], "PASS")
            and r.get("calculations") == calculations(job)
            and not list(numeric_checks(job))
        )
    if not all(
        r.get("critic", {}).get(k) == "PASS"
        for k in ("accuracy", "assessment", "design", "verdict")
    ):
        return False
    return (
        r.get("rubric") == rubric
        and (rubric == LEGACY or passed(r, job))
        and r.get("revision") == revision(job, rubric)
        and r.get("reviewer") == job["reviewer"]
        and r.get("author") == job["identity"]
        and (r.get("problems") == [] or adjudicated)
        and r.get("studio", {}).get("blocks") == []
    )


def profile(job, course, docs, profile_id, publish):
    label, style = PROFILES[profile_id]
    graded = [l["blocks"][0] for l in course["lessons"] if l["mode"] == "score"]
    fields = {}
    prompts = {}
    if graded:
        for j, b in enumerate(graded):
            k = f"case_{j + 1}"
            opts = b["options"].splitlines()
            # Rotate by profile, never by stored key. Match by exact text after inference.
            shift = (list(PROFILES).index(profile_id) + j) % len(opts)
            opts = opts[shift:] + opts[:shift]
            prompts[k] = {"question": b["body"], "options": opts}
            fields[k] = choice(opts + ["unclear"])
    else:
        # No model scores an external performance.
        prompts["task"] = [
            {"title": b["title"], "body": b["body"]}
            for b in course["lessons"][-1]["blocks"]
        ]
        if research.enabled(job["brief"]):
            # Give profiles the investigation and the public claims, never the verdicts or traces.
            prompts["stages"] = [l["blocks"][0]["title"] for l in course["lessons"]]
            prompts["claims"] = [
                line.split("|")[0].strip()
                for line in course["lessons"][1]["blocks"][0]["rows"].splitlines()
            ]
        fields["approach"] = string(190)
    if graded and profile_id == "expert" and "panel" in job:
        # Each blind problem gets a new context and only its own cited passages.
        answers = []
        cited = [
            refs
            for lesson, refs in zip(course["lessons"], job["refs"], strict=True)
            if lesson["mode"] == "score"
        ]
        for q, refs, task in zip(graded, cited, prompts.values(), strict=True):
            result = ask(
                job,
                "Virtual Student / expert",
                style
                + " Solve only the problem as written. First state the calculation in a single short line. Then select the exact option text matching your result. Use unclear if no unique choice.",
                {"task": task, "references": {r: docs[r] for r in refs}},
                obj(reason=string(190), answer=choice(task["options"] + ["unclear"])),
                publish,
                reviewer="expert",
            )
            opts = q["options"].splitlines()
            value = result["answer"]
            pos = str(opts.index(value) + 1) if value in opts else "unclear"
            answers.append(
                dict(option=pos, correct=pos == q["key"], reason=result["reason"])
            )
        return dict(
            name=label,
            answers=answers,
            reason=" / ".join(a["reason"] for a in answers),
            approach="",
        )
    context = {"tasks": prompts}
    if profile_id in ["expert", "skeptic"]:
        context["references"] = docs
    if profile_id in ["typical", "novice", "misconception"]:
        context["practice"] = [
            l["blocks"][0]["body"][:350]
            for l in course["lessons"]
            if l["mode"] == "practice"
        ]
    schema = obj(**fields, reason=string(190))
    result = ask(
        job,
        "Virtual Student / " + profile_id,
        style
        + " Select one exact option per case or describe your approach to the practical task. Explain briefly.",
        context,
        schema,
        publish,
        reviewer="expert",
    )
    answers = []
    for j, b in enumerate(graded):
        value = result[f"case_{j + 1}"]
        opts = b["options"].splitlines()
        position = str(opts.index(value) + 1) if value in opts else "unclear"
        answers.append(
            dict(option=position, correct=position == b["key"], reason=result["reason"])
        )
    return {
        "name": label,
        "answers": answers,
        "reason": result["reason"],
        "approach": result.get("approach", ""),
    }


def critique(job, course, docs, publish, *, current=True):
    # Older evidence is bound to the original one-based prompt and context.
    instruction = (
        "Check facts against evidence, proposed answers and fairness. For single choice, submitted_answer is the proposed option text."
        if current
        else "Check facts against evidence, correctness of one-based keys and fairness."
    )
    items = [
        {
            "number": i + 1,
            "code": l["code"],
            "mode": l["mode"],
            "blocks": [
                (
                    research.reviewer_view(b)
                    if research.enabled(job["brief"])
                    else submitted(visible(b)) if current else visible(b)
                )
                for b in l["blocks"]
            ],
        }
        for i, l in enumerate(course["lessons"])
    ]
    data = {
        "goal": course["goal"],
        "proof": job["selected"]["proof"],
        "evidence": docs,
        "lessons": items,
    }
    if research.enabled(job["brief"]):
        research.review_context(data, job["brief"])
    if "panel" in job:
        data["computed_answers"] = computed_answers(job)
    if len(dump(data).encode()) > 22000:
        raise OverflowError(
            "Контекст рецензента перевищено. Скоротіть блоки або кількість опорних фрагментів."
        )
    schema = obj(
        accuracy=choice(["PASS", "BLOCK"]),
        assessment=choice(["PASS", "BLOCK"]),
        design=choice(["PASS", "BLOCK"]),
        lesson=choice([str(x["number"]) for x in items] + ["all"]),
        advice=string(320),
    )
    if research.enabled(job["brief"]):
        instruction = "Check the evidence, correctness of answers and fairness." + research.REVIEW_NOTE
    verdict = ask(
        job,
        "Independent reviewer",
        instruction
        + " BLOCK a criterion only for a definite error and identify the lesson, exact conflict and a fix. PASS otherwise. Practice does not award points. The player hides keys and feedback until submission. T5 is a simulation with three built-in tests. Give one short specific comment.",
        data,
        schema,
        publish,
        reviewer=True,
    )
    verdict["verdict"] = (
        "BLOCK"
        if "BLOCK" in [verdict[k] for k in ("accuracy", "assessment", "design")]
        else "PASS"
    )
    return verdict


def findings(job, studio, publish, rubric=RUBRIC, panel=None):
    if rubric == STUDY:
        if panel is None:
            raise ValueError("Missing coded panel")
        assert_pair(job["identity"], job["reviewer"])
    else:
        verify_model(job)
    course = job["course"]
    rev = revision(job, rubric)
    report = {
        "rubric": rubric,
        "revision": rev,
        "reviewer": job["reviewer"],
        "author": job["identity"],
        "profiles": {},
        "problems": [],
        "targets": [],
    }

    if "panel" in job:
        report["panel"] = copy.deepcopy(job["panel"])

    def issue(message, index=None):
        report["problems"].append(message)
        if index is not None and index not in report["targets"]:
            report["targets"].append(index)

    publish("Studio · аудит")
    audit = studio.audit(course)
    report["studio"] = audit
    try:
        research.verify(job)
    except ValueError as exc:
        issue(str(exc))
        return report
    docs = chunks(job["brief"]["source"])
    ids = {k for refs in job["refs"] for k in refs}
    if (
        not ids
        or not ids.issubset(docs)
        or len(job["refs"]) != len(course["lessons"])
        or not all(job["refs"])
    ):
        issue("Перевірте посилання на джерела.")
        return report
    graded = [i for i, l in enumerate(course["lessons"]) if l["mode"] == "score"]
    for row in audit["blocks"]:
        loc = re.match(r"^(\d+)\.", row["msg"])
        issue(row["msg"], int(loc[1]) - 1 if loc else None)
    if any(
        x["rule"] in ("schema", "pair", "external", "compensation", "performance")
        for x in audit["blocks"]
    ):
        return report
    for i, l in enumerate(course["lessons"]):
        for m in workshop_checks({"lessons": [l]}, job["brief"]["source"]):
            issue(f"#{i + 1} {m}", i)
    evidence = {k: docs[k] for k in sorted(ids)}
    if len(dump(evidence).encode()) > 13500:
        issue("Скоротіть набір опорних фрагментів для рецензента.")
        return report
    if rubric in (RUBRIC, STUDY):
        report["calculations"] = calculations(job)
        checks = report["checks"] = list(numeric_checks(job))
        for item in checks:
            issue(
                f"#{item['lesson']}.{item['block']} · {item['reason']}",
                item["lesson"] - 1,
            )
    if rubric == STUDY:
        # The controlled trial has one cited rule and three bounded decisions.
        # Coded panels never authorize publication via release_ok.
        report.update(panel(job))
        report["student"] = report["profiles"]["expert"]["answers"]
        for i, a in zip(graded, report["student"], strict=True):
            if not a["correct"]:
                issue(f"#{i + 1} · blind: {a['option']}", i)
        for role, answer in report["coded"].items():
            if answer != "PASS":
                issue(
                    f"{role} · {answer}", int(answer) - 1 if answer.isdigit() else None
                )
        return report
    # Only exact, unmodified input can reuse a completed blind attempt after an interruption.
    cache = job.setdefault("attempts", {}).setdefault(rev, {})
    for role in PROFILES:
        if role not in cache:
            cache[role] = profile(job, course, evidence, role, publish)
        report["profiles"][role] = cache[role]
    report["student"] = report["profiles"]["expert"]["answers"]
    for i, a in zip(graded, report["student"], strict=True):
        if not a["correct"]:
            issue(f"#{i + 1} · Незалежна відповідь {a['option']}. {a['reason']}", i)
    if rubric == RUBRIC:
        report["explanations"] = list(explanation_audit(job))
        report["second_readings"] = retry_disputes(job, report, docs, publish)
    try:
        report["critic"] = critic = critique(
            job, course, evidence, publish, current=rubric == RUBRIC
        )
        if rubric == RUBRIC:
            report["specialists"] = specialists(job, evidence, publish)
            for role, row in report["specialists"].items():
                if row["verdict"] != "PASS":
                    issue(
                        f"{ROLES[role][0]} · #{row['lesson']} · {row['ref']} · "
                        f"{row['finding']} {row['remedy']}",
                        int(row["lesson"]) - 1,
                    )
    except OverflowError as exc:
        issue(str(exc))
        report["targets"] = []
        return report
    if critic["verdict"] == "BLOCK":
        i = int(critic["lesson"]) - 1 if critic["lesson"] != "all" else None
        issue(critic["advice"], i)
    verify_model(job)
    return report


def proven_key(block):
    """Only use a deterministic answer where the complete question is an arithmetic expression."""
    if block["type"] != "single":
        return None
    m = re.fullmatch(r"\s*(-?\d+)\s*([+−-])\s*(-?\d+)\s*[?=]?\s*", block["body"])
    if not m:
        return None
    answer = int(m[1]) + (int(m[3]) if m[2] == "+" else -int(m[3]))
    opts = block["options"].splitlines()
    if opts.count(str(answer)) != 1:
        return None
    return str(opts.index(str(answer)) + 1)


def changes(before, after):
    return [
        dict(lesson=i + 1, block=j + 1, field=k, before=b[k], after=z[k])
        for i, (old, new) in enumerate(
            zip(before["lessons"], after["lessons"], strict=True)
        )
        for j, (b, z) in enumerate(zip(old["blocks"], new["blocks"], strict=True))
        for k in b
        if b[k] != z[k]
    ]


def key_evidence(report, index):
    """Require a separate, rule-based contradiction before applying model consensus."""
    for problem in report["studio"]["blocks"]:
        if (
            problem["rule"] == "constant"
            and sum(not a["correct"] for a in report.get("student", [])) == 1
        ):
            return "constant"
        if problem["rule"] in {
            "sum",
            "constraint",
            "explanation",
            "conflict",
            "key",
        } and problem["msg"].startswith(f"{index + 1}.1 "):
            return problem["rule"]
    return None


class NeedsInstructor(ValueError):
    """Unresolved disagreement. No more attempts for this version."""


def patch(job, report, publish, feedback):
    """Keep content outside the cited lesson frozen. Never apply executable or structural patches."""
    proposal = copy.deepcopy(job["course"])
    docs = chunks(job["brief"]["source"])
    scored = [j for j, l in enumerate(proposal["lessons"]) if l["mode"] == "score"]
    blind = dict(zip(scored, report.get("student", [])))
    if any(x["field"] == "ambiguous" for x in report.get("checks", [])):
        raise NeedsInstructor("Для цієї умови потрібне рішення викладача.")
    if report["rubric"] in (RUBRIC, STUDY) and report.get("calculations"):
        if apply_verified(proposal, report.get("checks", [])):
            return proposal
        if report["rubric"] == STUDY:
            raise NeedsInstructor(
                "Немає обчислюваної суперечності. Збережено оригінал."
            )
    if any(
        row["verdict"] == "UNCERTAIN" for row in report.get("specialists", {}).values()
    ):
        raise NeedsInstructor(
            "Бракує доказів. Уточніть джерело чи завдання перед повторною перевіркою."
        )
    for i in report["targets"]:
        if not 0 <= i < len(proposal["lessons"]):
            raise ValueError("Unknown lesson")
        lesson = proposal["lessons"][i]
        if len(lesson["blocks"]) == 0:
            continue
        b = lesson["blocks"][0]
        if report["rubric"] == LEGACY:
            key = proven_key(b)
        else:
            key = next(
                (
                    r["expected"]
                    for r in calculations(job)
                    if r["lesson"] == i + 1 and r["block"] == 1
                ),
                None,
            )
        if key and key != b["key"]:
            b["key"] = key
            continue
        if (
            report["rubric"] == RUBRIC
            and i not in blind
            and any(
                c["lesson"] == i + 1 and c["field"] == "feedback" and not c["expected"]
                for c in report["checks"]
            )
        ):
            raise NeedsInstructor(
                "Ключ і пояснення суперечать одне одному. Для цієї практичної вправи немає незалежного обчислення. Звірте їх із джерелом."
            )
        if i in blind and not blind[i]["correct"]:
            if report["rubric"] == RUBRIC and key:
                raise NeedsInstructor(
                    "Сліпа відповідь суперечить обчисленню. Викладач має перевірити умову та ключ."
                )
            # No prior answer, hints, model comments or old key enter the second solution.
            options = b["options"].splitlines()
            if blind[i]["option"] == "unclear":
                raise NeedsInstructor(
                    "Немає однозначної відповіді. Змініть умову вручну."
                )
            values = options[::-1]
            ctx = {
                "question": b["body"],
                "options": values,
                "evidence": {k: docs[k] for k in job["refs"][i]},
            }
            recomputed = ask(
                job,
                "Blind recomputation",
                "Solve this task using only the supplied facts. Select the exact answer text, or unclear for ambiguous cases. Explain briefly.",
                ctx,
                obj(answer=choice(values + ["unclear"]), reason=string(160)),
                publish,
            )
            if (
                recomputed["answer"] == "unclear"
                or str(options.index(recomputed["answer"]) + 1) != blind[i]["option"]
            ):
                raise NeedsInstructor(
                    "Моделі не погодилися щодо ключа. Потрібне рішення викладача."
                )
            if not key_evidence(report, i):
                raise NeedsInstructor(
                    "Дві моделі пропонують іншу відповідь, але правила Studio не виявили суперечності в ключі. Оригінал збережено. Звірте умову з джерелом."
                )
            b["key"] = blind[i]["option"]
            continue
        fields = {}
        restricted = {
            f"{c['block']}.{c['field']}"
            for c in report.get("checks", [])
            if c["lesson"] == i + 1
        }
        feedback_only = report.get("specialists", {}).get("feedback", {})
        for j, block in enumerate(lesson["blocks"]):
            for k in (
                "title",
                "body",
                "feedback",
                "key",
                "options",
                "rows",
                "question",
            ):
                if restricted and f"{j + 1}.{k}" not in restricted:
                    continue
                if (
                    feedback_only.get("verdict") == "BLOCK"
                    and feedback_only["lesson"] == str(i + 1)
                    and k != "feedback"
                ):
                    continue
                if report["rubric"] == RUBRIC and (
                    k == "key" or (lesson["mode"] == "score" and k != "feedback")
                ):
                    continue
                if lesson["mode"] == "score" and k in ("key", "options"):
                    continue
                if (
                    research.enabled(job["brief"])
                    and lesson["code"] in ("W5", "T7", "E5")
                    and k == "rows"
                ):
                    continue
                if k in block and not (block["type"] == "lab" and k == "rows"):
                    fields[f"{j + 1}.{k}"] = block[k]
        if not fields:
            continue
        schema = obj(field=choice(fields), value=string(1200), why=string(180))
        related = {k: docs[k] for k in job["refs"][i]}
        ctx = {
            "lesson": [visible(x) for x in lesson["blocks"]],
            "evidence": related,
            "issues": report["problems"],
            "last_rejection": feedback,
        }

        def validate(v):
            if fields[v["field"]].strip() == v["value"].strip():
                raise ValueError("No change")

        result = ask(
            job,
            "Repair author",
            "Fix only the single field responsible for the problem. Return the complete corrected value. Key is one-based. Recompute from evidence. Do not change the question to match a wrong answer. Leave unrelated text untouched.",
            ctx,
            schema,
            publish,
            validate,
        )
        idx, k = result["field"].split(".")
        target = lesson["blocks"][int(idx) - 1]
        # A blind disagreement is never a licence to rewrite the test to suit a model.
        if (
            lesson["mode"] == "score"
            and k in ("body", "options", "title")
            and report["critic"]["verdict"] == "PASS"
        ):
            raise ValueError("Зміна умови через саму розбіжність заборонена.")
        target[k] = result["value"].strip()
    return proposal


def review(job, studio, publish, repair=False, *, _rubric=RUBRIC, _panel=None):
    job.pop("approved", None)
    job.pop("review", None)
    first = findings(job, studio, publish, _rubric, _panel)
    job["review"] = first
    if _rubric == RUBRIC:
        first["routing"] = classify(job, first)
    limit = job["brief"].get("repairs", 2) if repair else 0
    feedback = []
    for round_id in range(1, limit + 1):
        if not first["problems"] or not first["targets"] or not first.get("critic"):
            break
        log = {"round": round_id, "original": first, "accepted": False, "changes": []}
        job.setdefault("repairs", []).append(log)
        try:
            candidate = patch(job, first, publish, feedback)
            log["changes"] = changes(job["course"], candidate)
            if not log["changes"]:
                log["rejected"] = ["Виправлення не змінило вправу."]
                break
            validation = studio.audit(candidate)
            if validation["blocks"]:
                raise ValueError(str(validation["blocks"])[:400])
        except ValueError as exc:
            feedback = [str(exc)]
            log["rejected"] = feedback
            if isinstance(exc, NeedsInstructor):
                break
            continue
        shadow = {**job, "course": candidate, "lessons": candidate["lessons"]}
        try:
            result = findings(shadow, studio, publish, _rubric, _panel)
        except Exception:
            log["rejected"] = [
                "Повторну рецензію перервано. Збережено початкову версію."
            ]
            raise
        if _rubric == RUBRIC:
            result["routing"] = classify(shadow, result)
        log["after"] = result
        if _decision({**shadow, "review": result}, _rubric):
            job.update(course=candidate, lessons=candidate["lessons"], review=result)
            log["accepted"] = True
            break
        feedback = log["rejected"] = result["problems"]
        # A deterministic edit would produce exactly the same candidate again.
        if _rubric == STUDY or any(c.get("expected") for c in first.get("checks", [])):
            break
    job["state"] = "review" if _decision(job, _rubric) else "blocked"
