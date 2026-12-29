"""Linked stock experiments. Models select questions and hints. Source data determines the answer keys."""

import re

from .knowledge import chunks
from .models import ask, choice, obj
from .research_design import HINTS, QUESTIONS

ROUTE = ("T6", "W5", "T7", "E5", "T8", "K5")
TYPES = (
    "promptLab",
    "verifyAI",
    "debugLab",
    "experimentLab",
    "workflowLab",
    "portfolioLab",
)
WEIGHTS = (6, 7, 8, 10, 7, 7)
TRIAL = re.compile(r"^\s*(?:проба|trial)\s*\|", re.I)
CUE = re.compile(
    r"myresearchlab|дослідницьк\w* практикум|research (?:labs?\b|practicum)", re.I
)


def example(lang):
    uk = lang == "uk"
    return dict(
        lang=lang,
        minutes=45,
        track="research",
        focus="auto",
        manual=True,
        idea=(
            "Дослідницький практикум. Перевірити модель запасу води, пояснити збій і підготувати відтворюваний протокол для MyResearchLab."
            if uk
            else "Research lab. Test the water stock model, diagnose a bug and prepare reproducible evidence for MyResearchLab."
        ),
        audience="Дослідники-початківці" if uk else "First-time researchers",
        source=(
            "Синтетичні дані. Вода в резервуарі не поповнюється. S — запас у літрах, r — витрата в літрах за годину, t — час у годинах. Витрата припиняється, коли вода закінчується."
            if uk
            else "Synthetic data. A tank receives no refill. S is stock in litres, r is withdrawal in litres per hour and t is time in hours. Withdrawal stops when the tank is empty."
        )
        + "".join(
            ("\nПроба" if uk else "\nTrial") + f" | 120 | {r} | 20" for r in (8, 5, 0)
        ),
    )


def enabled(brief):
    track = brief.get("track", "standard")
    return track == "research" or (
        track == "auto"
        and brief.get("focus", "auto") == "auto"
        and bool(CUE.search(brief["idea"]))
        and any(TRIAL.match(s) for s in brief["source"].splitlines())
    )


def inputs(brief):
    if brief.get("focus", "auto") != "auto" or brief.get("asset"):
        raise ValueError(
            "Практикум використовує шість вправ. Виберіть автоматичний добір і приберіть медіафайл."
        )
    facts, trials = [], []
    for i, line in enumerate(brief["source"].splitlines(), 1):
        if not line.strip():
            continue
        if not TRIAL.match(line):
            if "|" in line:
                raise ValueError(
                    f"Рядок {i}. Для практикуму залиште опис та рядки Проба | S | r | t."
                )
            facts.append(line.strip())
            continue
        values = [x.strip() for x in line.split("|")[1:]]
        if len(values) != 3 or any(
            not re.fullmatch(r"0|[1-9][0-9]{0,5}", x) or int(x) > 100000 for x in values
        ):
            raise ValueError(
                f"Рядок {i}. Проба | запас | витрата | час. Три цілі числа від 0 до 100 000."
            )
        row = tuple(map(int, values))
        if row in trials:
            raise ValueError(f"Рядок {i}. Цю пробу вже задано.")
        trials.append(row)
    context = "\n".join(facts)
    if not context or len(context) > 900 or not 3 <= len(trials) <= 12:
        raise ValueError(
            "Додайте стислий опис з одиницями до 900 знаків і 3–12 різних рядків Проба | S | r | t."
        )
    if not any(s < r * t for s, r, t in trials):
        raise ValueError(
            "Додайте пробу, де r × t > S. Інакше обидві правки пройдуть усі тести."
        )
    return context, trials


def schedule(total):
    # Largest remainders distribute whole minutes without losing the requested duration.
    minutes = [total * w // sum(WEIGHTS) for w in WEIGHTS]
    order = sorted(
        range(len(minutes)), key=lambda i: -(total * WEIGHTS[i] % sum(WEIGHTS))
    )
    for i in order[: total - sum(minutes)]:
        minutes[i] += 1
    return minutes


def data_rows(brief):
    _, trials = inputs(brief)
    uk = brief["lang"] == "uk"
    header = (
        "Проба | Залишок" if uk else "Trial | Remaining"
    ) + " | return S - r*t | return abs(S - r*t) | return max(0, S - r*t)"
    traces = [header]
    for s, r, t in trials:
        raw = s - r * t
        traces.append(
            f"S={s}, r={r}, t={t} | {max(0,raw)} | {raw} | {abs(raw)} | {max(0,raw)}"
        )
    s, r, t = next(row for row in trials if row[0] < row[1] * row[2])
    deficit = r * t - s
    case = f"S={s}, r={r}, t={t}"
    claims = (
        [
            f"{case}. Попит становить {r*t}. | YES | {r} × {t} = {r*t}.",
            f"{case}. У запасі залишилося {deficit}. | NO | {deficit} — дефіцит. Залишок дорівнює нулю.",
            "Незалежна лабораторія підтвердила результати цих проб. | UNKNOWN | Таблиця вхідних даних не містить протоколу незалежних вимірювань.",
        ]
        if uk
        else [
            f"{case}. Demand is {r*t}. | YES | {r} × {t} = {r*t}.",
            f"{case}. Remaining stock is {deficit}. | NO | {deficit} is the shortfall. Remaining stock is zero.",
            "An independent laboratory confirmed these trial results. | UNKNOWN | The input table contains no independent measurement record.",
        ]
    )
    return {
        "W5": "\n".join(claims),
        "T7": "\n".join(traces),
        "E5": "\n".join(f"{s} | {r} | {t}" for s, r, t in trials),
    }


def plan(job, publish):
    brief = job["brief"]
    context, trials = inputs(brief)
    en = brief["lang"] == "en"
    options = {k: choice(q[en] for q in QUESTIONS[k]) for k in ROUTE}
    result = ask(
        job,
        "Course Architect",
        "For each stage select the question that best aligns with the approved outcome, trials and evidence. Pick a rationale.",
        dict(
            concept=job["selected"],
            audience=brief["audience"],
            source=context,
            trials=trials,
        ),
        obj(
            reason=choice(
                [
                    "Контрприклад перевіряє пояснення ШІ та обидві правки.",
                    "Прогноз і повторні проби дають матеріал для захисту портфоліо.",
                ]
                if not en
                else [
                    "A counterexample tests the AI explanation and both patches.",
                    "Prediction and repeated trials provide evidence for the portfolio.",
                ]
            ),
            **options,
        ),
        publish,
    )
    job["extra"] = None
    job["plan"] = dict(
        track="research",
        route=list(ROUTE),
        minutes=schedule(brief["minutes"]),
        manual=True,
        reason=result.pop("reason"),
        questions=result,
        task=job["selected"]["proof"],
    )


# Stable evidence requirements, with individual hints authored for this course.
SLOTS = {
    "T6": (
        ("task", "Завдання", "Task"),
        ("assumptions", "Припущення", "Assumptions"),
        ("independent_check", "Незалежна перевірка", "Independent check"),
        ("output", "Формат відповіді", "Output"),
    ),
    "T8": (
        ("prediction", "Записати прогноз", "Record prediction"),
        ("failure", "Відтворити помилку", "Reproduce failure"),
        ("patch", "Внести правку", "Apply fix"),
        ("retest", "Повторити проби", "Repeat the trials"),
        ("publish", "Передати протокол", "Share the record"),
    ),
    "K5": (
        ("assumptions", "Модель та одиниці", "Model and units"),
        ("ai_decision", "Перевірка ШІ", "AI verification"),
        ("reproduce", "Відтворення та CSV", "Reproduction and CSV"),
        ("evidence", "Доказ правки", "Evidence of change"),
        ("limits", "Обмеження", "Limitations"),
    ),
}


def author(job, studio, lesson, publish, rules):
    b, code = job["brief"], lesson["code"]
    uk = b["lang"] == "uk"
    context, trials = inputs(b)
    s, r, t = trials[0]
    block = lesson["blocks"][0]
    question = job["plan"]["questions"][code]
    block["title"] = question
    lesson["title"] = lesson["name"]
    if code == "E5":
        lesson["goal"] = (
            "Порівняйте прогноз із результатами всіх проб."
            if uk
            else "Compare the prediction with all trial results."
        )
    block["body"] = (
        context
        + "\n"
        + {
            "T6": f"S={s}, r={r}, t={t}. "
            + (
                "Складіть запит із власним способом перевірки."
                if uk
                else "Write a prompt with an independent test."
            ),
            "W5": (
                "Перевірте три твердження змодельованої відповіді за умовою та таблицею проб."
                if uk
                else "Check three simulated claims against the problem and the trial inputs."
            ),
            "T7": (
                "Порівняйте дві правки за контрольними пробами."
                if uk
                else "Compare two patches on the test cases."
            ),
            "E5": (
                "Запишіть прогноз, виконайте всі проби та збережіть CSV."
                if uk
                else "Predict first, run all trials and save the CSV."
            ),
            "T8": (
                "Упорядкуйте етапи від прогнозу до передавання протоколу."
                if uk
                else "Order the steps from prediction to sharing the record."
            ),
            "K5": (
                "Підготуйте MyResearchLab.md. Позначте, що перевірили в симуляції, а що виконали самостійно."
                if uk
                else "Prepare MyResearchLab.md. Distinguish simulation from work you performed separately."
            ),
        }[code]
    )
    if code == "T6":
        block["feedback"] = (
            "Звірте умови й одиниці. Перевірте відповідь окремим розрахунком."
            if uk
            else "Check assumptions and units. Verify with an independent calculation."
        )
    if code in SLOTS:
        slots = SLOTS[code]
        starter = [row.split("|", 1)[1].strip() for row in block["rows"].splitlines()]
        if code == "T8":
            starter = (
                [
                    "Прогноз для першої проби",
                    "Протокол розбіжності",
                    "Опис правки та її мети",
                    "Порівняння до і після",
                    "Посилання на протокол",
                ]
                if uk
                else [
                    "First trial prediction",
                    "Failure record",
                    "Change and its purpose",
                    "Before/after comparison",
                    "Link to the protocol",
                ]
            )
        options = {
            key: choice([a, alt[not uk]])
            for (key, _, _), a, alt in zip(slots, starter, HINTS[code], strict=True)
        }
        hints = ask(
            job,
            "Interaction Designer",
            "Select the best scaffold per field for this learner. T8 needs a concrete artifact for each step. K5 needs verifiable evidence.",
            dict(
                stage=code,
                question=question,
                source=context,
                goal=job["selected"]["outcome"],
                audience=b["audience"],
                instructor_preferences=rules,
            ),
            obj(**options),
            publish,
        )
        block["rows"] = "\n".join(
            f"{slot[1 if uk else 2]} | {hints[slot[0]].strip()}" for slot in slots
        )
    else:
        publish(code + " · перевірка даних")
        computed = data_rows(b)
        block["rows"] = computed[code]
        if code == "W5":
            block["body"] += "\nS, r, t\n" + computed["E5"].replace(" | ", ", ")
        if code == "E5":
            block["feedback"] = (
                "Зіставте прогноз і залишок з попитом. Перевірте межу r × t = S."
                if uk
                else "Compare demand and remaining stock with the prediction. Check the boundary r × t = S."
            )
    studio.validate(lesson)
    return lesson, list(chunks(b["source"]))


def verify(job):
    """Recompute the linked rows after any edit or proposed repair, and on release."""
    route = job.get("plan") or {}
    if enabled(job["brief"]) != (route.get("track") == "research"):
        raise ValueError("Маршрут практикуму не відповідає задуму.")
    if route.get("track") != "research":
        return
    course = job["course"]
    units = course["lessons"]
    if (
        tuple(route["route"]) != ROUTE
        or route["minutes"] != schedule(job["brief"]["minutes"])
        or not route["manual"]
        or course["assessment"] != "external"
        or tuple(u["code"] for u in units) != ROUTE
        or [u["minutes"] for u in units] != schedule(job["brief"]["minutes"])
        or len(job["refs"]) != len(ROUTE)
    ):
        raise ValueError(
            "Порушено послідовність, тривалість або режим дослідницького практикуму."
        )
    if len(
        {u["blocks"][0]["title"].strip().casefold() for u in units if u["blocks"]}
    ) != len(ROUTE):
        raise ValueError("Сформулюйте окреме запитання для кожного з шести етапів.")
    expected = data_rows(job["brief"])
    refs = set(chunks(job["brief"]["source"]))
    for lesson, kind, ids in zip(units, TYPES, job["refs"], strict=True):
        code = lesson["code"]
        blocks = lesson["blocks"]
        if (
            lesson["mode"] != "practice"
            or len(blocks) != 1
            or blocks[0]["type"] != kind
            or len(ids) != len(refs)
            or set(ids) != refs
            or (code in expected and blocks[0]["rows"] != expected[code])
        ):
            raise ValueError(f"{code} · перевірте зв’язок вправи з даними джерела.")


def reviewer_view(block, *, hide_answers=False):
    """Separate claims to critique and deliberately faulty traces from author assertions."""
    block = block.copy()
    kind = block["type"]
    if kind == "verifyAI":
        rows = [line.split(" | ") for line in block.pop("rows").splitlines()]
        block["simulated_claims"] = [
            (
                {"claim": text}
                if hide_answers
                else dict(claim=text, expected_verdict=verdict, explanation=why)
            )
            for text, verdict, why in rows
        ]
    if kind == "debugLab":
        header, *traces = block.pop("rows").splitlines()
        _, _, bug, a, b = header.split(" | ")
        block.update(intentionally_faulty=bug, candidates=[a, b])
        if not hide_answers:
            block["trace_columns"] = [
                "input",
                "expected",
                "faulty",
                "candidate_A",
                "candidate_B",
            ]
            block["comparisons"] = [line.split(" | ") for line in traces]
    return block


REVIEW_NOTE = (
    " Audit a practical workshop with external assessment of a portfolio and CSV. "
    "Shared premise means the exact source description appears before the task. "
    "Check the source is consistent with the no-inflow model. "
    "W5 is a simulated answer to critique, NO marks "
    "a deliberately false claim, UNKNOWN marks missing evidence. T7 is a simulation, its table "
    "shows expected, faulty, patch A, patch B outputs. E5 computes max(0,S-r*t). "
    "K5 requests a learner portfolio, not proof of external execution. "
)


def review_context(data, brief, *, blind=False):
    """Keep evidence once. Retain every edit and any deviation from the shared statement."""
    context, trials = inputs(brief)
    for lesson in data["lessons"]:
        for b in lesson["blocks"]:
            if b["body"].startswith(context + "\n"):
                b["body"] = b["body"][len(context) + 1 :]
                b["shared_premise"] = True
    data["model"] = (
        "No inflow. S initial stock, r demand rate, t duration. Stop withdrawal at zero."
    )
    if not blind:
        # Recompute from the source, independently of the authored traces and claims.
        data["reference_trials"] = []
        for s, r, t in trials:
            demand = r * t
            used = min(demand, s)
            data["reference_trials"].append(
                dict(
                    S=s,
                    r=r,
                    t=t,
                    demand=demand,
                    used=used,
                    remaining=s - used,
                    shortfall=demand - used,
                )
            )
