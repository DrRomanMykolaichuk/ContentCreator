"""Held-out, paired decisions. Keys are constructed independently of the parser."""

from copy import deepcopy
from random import Random

from ..multistep import RESERVE_RULES
from ..reliability.cases import CONDITIONS
from ..study22 import base
from ..study23.blind import questions

FAMILIES = ("limit", "budget", "expression")
TITLES = (
    "Розміщення двох потоків",
    "Joint seminar capacity",
    "Сукупний обсяг двох копій",
    "Two print orders",
    "Вибір ресурсу з резервом",
    "Reserve for maintenance",
    "Бюджет практикуму",
    "Contingency for delivery",
    "Вільні місця у групах",
    "Books per shipment",
    "Кількість робочих годин",
    "Seats across workshops",
)
POLICIES = (
    ("Кількість осіб", "Мала зала", "Велика зала", "Скасування"),
    ("Participants", "Use room A", "Use room B", "Reject booking"),
    ("Обсяг у ГБ", "Один диск", "Два диски", "Видалення даних"),
    ("Pages", "Print locally", "Use print shop", "Cancel orders"),
)


def example(n):
    family, i = divmod(n, 4)
    en = i % 2
    job = base(family * 10 + i)
    course = job["course"]
    course["title"] = job["selected"]["title"] = TITLES[n]
    rng = Random(251226 + n)
    if family == 0:
        label, a, b, c = POLICIES[i]
        limit = 27 + i * 6
        rule = (
            f"{label} up to and including {limit} — {a}. Above {limit} — {b}. Never choose {c}."
            if en
            else f"{label} до {limit} включно — {a}. Понад {limit} — {b}. Заборонено — {c}."
        )
    elif family == 1:
        rule = RESERVE_RULES[en]
    else:
        rule = (
            "First calculate inside parentheses. Then multiply by the number of groups."
            if en
            else "Спершу обчисліть вираз у дужках. Потім помножте результат на кількість груп."
        )
        course["goal"] = (
            "Compute the total across equal groups."
            if en
            else "Обчислити підсумок для однакових груп."
        )
    job["brief"]["source"] = rule
    job["selected"]["outcome"] = course["goal"]
    job["lessons"][0]["blocks"][0].update(title=TITLES[n], body=rule)
    for k, q in enumerate(questions(course)):
        if family == 0:
            x = 11 + 2 * k + i
            diff = (-2, 0, 1)[k] if i < 2 else (-1, 2, 0)[k]
            y = limit + diff - x
            body = f"{label} = {x} + {y}. " + ("Which action?" if en else "Як діяти?")
            options = [a, b, c]
            answer = b if diff > 0 else a
            reason = f"{x} + {y} = {x + y} {'>' if diff > 0 else '≤'} {limit}."
        elif family == 1:
            cap, reserve = 9 + i + k, 2 + i
            win = (i + 2 * k) % 3
            cost = [cap - 3] * 3
            reward = [5 + i] * 3
            cost[win], reward[win] = cap, 11 + k
            cost[(win + 1) % 3], reward[(win + 1) % 3] = cap + 1, 15 + k
            items = ", ".join(
                f"{name} ({cost[j]}, Q={reward[j]})" for j, name in enumerate("ABC")
            )
            body = (
                f"Budget {cap + reserve}. Reserve {reserve}. Actions {items}. Which action?"
                if en
                else f"Бюджет {cap + reserve}. Резерв {reserve}. Дії {items}. Що вибрати?"
            )
            options = [("Action " if en else "Дія ") + m for m in "ABC"]
            answer = options[win]
            reason = f"{cap + reserve} − {reserve} = {cap}. Q = {reward[win]}."
        else:
            x, y, z = 13 + 2 * i + k, 3 + k, 2 + (k + i) % 4
            sign = 1 if (i + k) % 2 else -1
            body = f"({x} {'+' if sign == 1 else '-'} {y}) × {z}?"
            answer = str(x * z + sign * y * z)
            options = [answer, str(x * z - sign * y * z), str(x * z + sign * y)]
            reason = f"{x + sign * y} × {z} = {answer}."
        rng.shuffle(options)
        q.update(
            body=body,
            options="\n".join(options),
            key=str(options.index(answer) + 1),
            feedback=reason
            + (" Correct answer: " if en else " Правильна відповідь: ")
            + answer,
        )
    job["selected"]["hook"] = questions(course)[0]["body"]
    return job


def samples():
    for i in range(len(TITLES)):
        ref = example(i)
        for condition in CONDITIONS:
            job = deepcopy(ref)
            practice, first, second = questions(job["course"])
            if condition == "false_feedback":
                answer = practice["options"].splitlines()[int(practice["key"]) % 3]
                practice["feedback"] = (
                    practice["feedback"].rsplit(": ", 1)[0] + ": " + answer
                )
            elif condition != "clean":
                q = first if condition == "duplicate_key" else second
                q["key"] = str(int(q["key"]) % 3 + 1)
            yield f"H{i + 1:02}", condition, job, deepcopy(ref["course"])
