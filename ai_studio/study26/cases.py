"""Thirty unseen topics, four matched versions each. No model wrote these courses."""

from copy import deepcopy
from random import Random

from ..multistep import RESERVE_RULES
from ..study22 import base
from ..study23.blind import questions

LIMITS = (
    ("Колекція мінералів", "Зразки", "Одна вітрина", "Дві вітрини", "Списання"),
    ("Catering", "Meals", "Use a tray", "Use a trolley", "Skip lunch"),
    ("Монтаж світлин", "Світлини", "Один стенд", "Два стенди", "Відмова"),
    ("Repair lab", "Devices", "One bench", "Two benches", "Discard devices"),
    ("Зберігання карт", "Карти", "Папка", "Тубус", "Утилізація"),
    ("Seed bank", "Packets", "Small bin", "Large bin", "Disposal"),
    ("Прокат велосипедів", "Велосипеди", "Одна стійка", "Дві стійки", "Закриття"),
    ("Parcel sorting", "Parcels", "One belt", "Two belts", "Reject parcels"),
    ("Екскурсія музеєм", "Відвідувачі", "Один гід", "Два гіди", "Скасування"),
    ("Event recording", "Clips", "One volume", "Two volumes", "Erase footage"),
)
TITLES = (
    *(r[0] for r in LIMITS),
    "Грантовий резерв",
    "Printing allowance",
    "Фонд перекладів",
    "Training credits",
    "Бюджет гуртка",
    "Exhibit funding",
    "Ресурс лабораторії",
    "Library acquisitions",
    "Ліміт проєктування",
    "Workshop supplies",
    "Комплекти для практики",
    "Spare badges",
    "Саджанці в рядах",
    "Tiles per display",
    "Випуски журналу",
    "Sheets per folder",
    "Роздаткові картки",
    "Boxes in storage",
    "Фрагменти лекцій",
    "Samples per rack",
)
FAMILIES = ("limit", "budget", "expression")


def example(n):
    family, i = divmod(n, 10)
    en = i % 2
    rng = Random(261226 + n)
    job = base(n)
    course = job["course"]
    course["title"] = job["selected"]["title"] = TITLES[n]
    if family == 0:
        _, label, low, high, banned = LIMITS[i]
        threshold = 43 + 4 * i
        rule = (
            f"{label} up to and including {threshold} — {low}. Above {threshold} — {high}. Never choose {banned}."
            if en
            else f"{label} до {threshold} включно — {low}. Понад {threshold} — {high}. Заборонено — {banned}."
        )
    elif family == 1:
        rule = RESERVE_RULES[en]
    else:
        rule = (
            "Evaluate parentheses before multiplying by the number of sets."
            if en
            else "Обчисліть значення в дужках і помножте на кількість наборів."
        )
        course["goal"] = (
            "Find the total for equal sets."
            if en
            else "Обчислити сумарну кількість в однакових наборах."
        )
    job["brief"]["source"] = rule
    job["selected"]["outcome"] = course["goal"]
    job["lessons"][0]["blocks"][0].update(title=TITLES[n], body=rule)
    for k, q in enumerate(questions(course)):
        if family == 0:
            total = threshold + ((-3, 0, 1) if i % 2 else (0, 2, -1))[k]
            x = 17 + i + 3 * k
            y = total - x
            body = f"{label} = {x} + {y}. " + ("Which action?" if en else "Як діяти?")
            options = [low, high, banned]
            answer = low if total <= threshold else high
            trace = (
                f"{x} + {y} = {total} {'≤' if total <= threshold else '>'} {threshold}"
            )
        elif family == 1:
            cap, reserve = 22 + 3 * i + k, 5 + k
            win = (2 * i + k) % 3
            pairs = [(cap - 5, 9 + i)] * 3
            pairs[win] = (cap - k, 21 + k + i)
            pairs[(win + 1) % 3] = (cap + 1, 36 + i)
            items = ", ".join(
                f"{c} ({cost}, Q={score})" for c, (cost, score) in zip("ABC", pairs)
            )
            body = (
                f"Budget {cap + reserve}. Reserve {reserve}. Actions {items}. Which action?"
                if en
                else f"Бюджет {cap + reserve}. Резерв {reserve}. Дії {items}. Що вибрати?"
            )
            options = [("Action " if en else "Дія ") + letter for letter in "ABC"]
            answer = options[win]
            trace = f"{cap + reserve} − {reserve} = {cap}. Q = {pairs[win][1]}"
        else:
            x, y, z = 31 + i * 3 + k, 6 + k, 2 + (i + 2 * k) % 5
            sign = 1 if (k + i) % 2 else -1
            body = f"({x} {'+' if sign == 1 else '-'} {y}) × {z}?"
            answer = str(x * z + sign * y * z)
            options = [answer, str(x * z - sign * y * z), str(x * z + sign * y)]
            trace = f"{x + sign * y} × {z} = {answer}"
        rng.shuffle(options)
        marker = ". Correct answer: " if en else ". Правильна відповідь: "
        q.update(
            body=body,
            options="\n".join(options),
            key=str(1 + options.index(answer)),
            feedback=trace + marker + answer,
        )
    job["selected"]["hook"] = questions(course)[0]["body"]
    return job


def samples():
    for n in range(30):
        ref = example(n)
        # Each family contains equal numbers of single trace and compound defects.
        extra = "compound" if (n // 2 + n) % 2 else "trace"
        for condition in ("clean", "key", "conclusion", extra):
            job = deepcopy(ref)
            qs = questions(job["course"])
            if condition in ("key", "compound"):
                q = qs[1 + n % 2]
                q["key"] = str(int(q["key"]) % 3 + 1)
            if condition in ("conclusion", "compound"):
                q = qs[0 if condition == "compound" else n % 3]
                wrong = q["options"].splitlines()[int(q["key"]) % 3]
                q["feedback"] = q["feedback"].rsplit(": ", 1)[0] + ": " + wrong
            if condition == "trace":
                q = qs[(n + 1) % 3]
                prefix, rest = q["feedback"].split(" = ", 1)
                # Corrupt the first computation, leaving the final choice unchanged.
                if n < 20:
                    value = rest.split()[0].rstrip(".")
                    rest = str(int(value) + 1) + rest[len(value) :]
                else:
                    units, scale = prefix.split(" × ")
                    prefix = f"{int(units) + 1} × {scale}"
                q["feedback"] = prefix + " = " + rest
            yield f"N{n + 1:02}", condition, job, ref["course"]
