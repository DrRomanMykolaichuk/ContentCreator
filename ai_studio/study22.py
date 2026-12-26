"""Paired synthetic controls, deterministic audit and optional blind local model baseline."""

import argparse
import copy
import json
import random
import tempfile
from pathlib import Path

from . import models
from .bridge import engine
from .reliability.cases import CONDITIONS, study_case
from .reliability.kit import build
from .reliability.report import score
from .review import changes, proven_key
from .specialists import contradictions, specialists
from .knowledge import chunks

# Three problem families, five contexts per language. No participant data.
THRESHOLDS = [
    (
        "Комплектація груп",
        "Кількість студентів",
        "Одна група",
        "Дві групи",
        "Скасувати курс",
    ),
    (
        "Book transport",
        "Number of books",
        "Use a tote",
        "Use a cart",
        "Discard the books",
    ),
    (
        "Вибір аудиторії",
        "Кількість гостей",
        "Мала зала",
        "Велика зала",
        "Відхилити запит",
    ),
    ("Transferring files", "Size in MB", "Attach file", "Share a link", "Delete file"),
    ("Копіювання документів", "Кількість копій", "Копір", "Друкарня", "Скасування"),
    ("Service scheduling", "Queue length", "One desk", "Two desks", "Refuse service"),
    ("Архівування", "Обсяг у ГБ", "Флешка", "Диск", "Видалення"),
    (
        "Library loans",
        "Items requested",
        "Use self service",
        "Ask librarian",
        "Cancel reservation",
    ),
    ("Фасування", "Маса у кг", "Малий ящик", "Великий ящик", "Повернути товар"),
    (
        "Online consultation",
        "Number of requests",
        "Individual meeting",
        "Group session",
        "Reject requests",
    ),
]
BUDGETS = [
    "Планування черги",
    "Room scheduling",
    "Вибір сервера",
    "Warehouse routing",
    "Хмарні обчислення",
    "Course recommendations",
    "Розподіл пам’яті",
    "Project selection",
    "Доставка пакунків",
    "Vehicle allocation",
]
TOTALS = [
    "Залишок місць",
    "Tasks left",
    "Баланс заявок",
    "Inventory changes",
    "Планування часу",
    "Registration totals",
    "Вільні квоти",
    "Power balance",
    "Книжковий фонд",
    "Storage remaining",
]


def base(n):
    family, i = divmod(n, 10)
    uk = i % 2 == 0

    def tr(a, b):
        return a if uk else b

    rng = random.Random(20261224 + n)
    threshold = 9 + 3 * i
    title, unit, a, b, c = THRESHOLDS[i]
    goal = tr(
        "Вибрати дію за заданим правилом.", "Select an action using the stated rule."
    )
    rule = tr(
        f"{unit} до {threshold} включно — {a}. Понад {threshold} — {b}. Заборонено — {c}.",
        f"{unit} up to and including {threshold} — {a}. Above {threshold} — {b}. Never choose {c}.",
    )
    if family == 1:
        title = BUDGETS[i]
        goal = tr(
            "Обрати дію з найбільшим Q за заданого бюджету.",
            "Choose the action with maximum Q within budget.",
        )
        rule = tr(
            "У дужках вказано вартість і Q. Відкиньте дії дорожчі за бюджет. Виберіть найбільше Q серед решти.",
            "Each pair gives cost and Q. Exclude costs above budget. Choose the highest remaining Q.",
        )
    elif family == 2:
        title = TOTALS[i]
        goal = tr(
            "Обчислити підсумок операції.", "Calculate the result of the operation."
        )
        rule = tr(
            "Виконайте вказане додавання або віднімання цілих чисел.",
            "Evaluate each integer sum or difference as written.",
        )
    spec = dict(
        id=f"T{n + 1:02}",
        lang=tr("uk", "en"),
        title=title,
        goal=goal,
        rule=rule,
        prompt=unit + " = {n}. " + tr("Як діяти?", "Which action?"),
        actions=[a, b, c],
        practice=threshold - 4,
        values=[threshold, threshold + 3],
        limit=threshold,
        orders=[rng.sample(range(3), 3) for _ in range(2)],
    )
    j = study_case(spec, "clean")
    lessons = j["course"]["lessons"]
    questions = [
        lessons[0]["blocks"][1],
        lessons[1]["blocks"][0],
        lessons[2]["blocks"][0],
    ]
    for k, q in enumerate(questions):
        if family == 1:
            # Fix a unique winning action by construction. Recompute it separately in the audit.
            best = (i + k) % 3
            limit = 4 + i + k
            costs, values = [limit - 2] * 3, [3 + i] * 3
            costs[best], values[best] = limit, 8 + i
            costs[(best + 1) % 3], values[(best + 1) % 3] = limit + 1, 12 + i
            items = ", ".join(
                f"{a} ({costs[p]}, Q={values[p]})" for p, a in enumerate("ABC")
            )
            q["body"] = tr(
                f"Бюджет {limit}. Дії {items}. Що вибрати?",
                f"Budget {limit}. Actions {items}. Which action?",
            )
            options = [tr("Дія ", "Action ") + a for a in "ABC"]
            answer = options[best]
        elif family == 2:
            x, y = 19 + 7 * i + k, 3 + k
            sign = "+" if k == 1 else "-"
            q["body"] = f"{x} {sign} {y}?"
            answer = str(x + y if k == 1 else x - y)
            options = [str(x + y), str(x - y), str(x + y - 1)]
        if family:
            rng.shuffle(options)
            q["options"] = "\n".join(options)
            q["key"] = str(options.index(answer) + 1)
            q["feedback"] = (
                tr(
                    "Рішення — за правилом. Правильна відповідь: ",
                    "Using the rule. Correct answer: ",
                )
                + answer
            )
    j["selected"]["hook"] = questions[0]["body"]
    return j


def samples():
    for i in range(30):
        j = base(i)
        ref = j["course"]
        for condition in CONDITIONS:
            job = copy.deepcopy(j)
            practice, first, second = job["course"]["lessons"]
            q, other = first["blocks"][0], second["blocks"][0]
            if condition == "false_feedback":
                x = practice["blocks"][1]
                opts = x["options"].splitlines()
                x["feedback"] = x["feedback"].replace(
                    opts[int(x["key"]) - 1], opts[int(x["key"]) % 3]
                )
            elif condition != "clean":
                opts = q["options"].splitlines()
                wrong = [s for pos, s in enumerate(opts, 1) if str(pos) != q["key"]]
                other_answer = other["options"].splitlines()[int(other["key"]) - 1]
                if other_answer in wrong:
                    wrong.sort(key=lambda a: a != other_answer)
                q["key"] = str(opts.index(wrong[int(condition == "third_key")]) + 1)
            yield f"T{i + 1:02}", condition, job, copy.deepcopy(ref)


def blind(folder, model):
    """Only two scored prompts per topic. Variants change hidden fields, never these prompts."""
    from pydantic import TypeAdapter

    model = TypeAdapter(models.ModelName).validate_python(model)
    identity = models.identify(model)
    path = folder / ("blind-" + model.replace(":", "-") + ".json")
    jobs = list(samples())
    dataset = models.fingerprint(jobs)
    out = dict(dataset=dataset, identity=identity, trials={})
    if path.exists():
        out = json.loads(path.read_text(encoding="utf8"))
        if out["dataset"] != dataset or out["identity"] != identity:
            raise ValueError("New dataset or weights require a separate directory")
    for t, v, j, c in jobs:
        if v != "clean" or t in out["trials"]:
            continue
        fields, tasks, truth = {}, {}, {}
        for number, lesson in enumerate(c["lessons"][1:], 1):
            block = lesson["blocks"][0]
            key = f"q{number}"
            opts = block["options"].splitlines()
            tasks[key] = dict(question=block["body"], options=opts)
            fields[key] = models.choice(opts + ["unclear"])
            truth[key] = opts[int(block["key"]) - 1]
        j.update(identity=identity, calls=[])
        if models.identify(model) != identity:
            raise ValueError("Weights changed")
        result = models.ask(
            j,
            "Blind solver",
            "Solve both tasks independently using the rule. Return the exact option texts.",
            dict(rule=j["brief"]["source"], tasks=tasks),
            models.obj(**fields),
            lambda msg: print(t, msg, flush=True),
        )
        out["trials"][t] = dict(
            answer=result,
            expected=truth,
            hits=sum(result[k] == truth[k] for k in truth),
            calls=j["calls"],
        )
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf8")
        temp.replace(path)
    print("Correct", sum(r["hits"] for r in out["trials"].values()), "/ 60")


def reword(course, *, correct=False):
    block = course["lessons"][0]["blocks"][1]
    answer = block["options"].splitlines()[(int(block["key"]) - int(correct)) % 3]
    block["feedback"] = (
        f"Звідси випливає, що слід вибрати варіант «{answer}»."
        if course["lang"] == "uk"
        else f"This implies that the learner should select '{answer}'."
    )
    return block


def feedback_probe(folder, model):
    """One matched pair per family and language. Run only the production feedback role."""
    from pydantic import TypeAdapter

    model = TypeAdapter(models.ModelName).validate_python(model)
    identity = models.identify(model)
    path = folder / ("feedback-" + model.replace(":", "-") + ".json")
    jobs = {}
    for i in [0, 1, 10, 11, 20, 21]:
        for correct in (False, True):
            job = base(i)
            reword(job["course"], correct=correct)
            jobs[f"T{i + 1:02}-{'clean' if correct else 'wrong'}"] = job
    dataset = models.fingerprint(jobs)
    out = dict(dataset=dataset, identity=identity, trials={})
    if path.exists():
        out = json.loads(path.read_text(encoding="utf8"))
        if out["dataset"] != dataset or out["identity"] != identity:
            raise ValueError("New dataset or weights require a separate directory")
    for label, job in jobs.items():
        if label in out["trials"]:
            continue
        if models.identify(model) != identity:
            raise ValueError("Weights changed")
        job.update(reviewer=identity, calls=[])
        verdict = specialists(
            job,
            chunks(job["brief"]["source"]),
            lambda msg: print(label, msg, flush=True),
            roles=("feedback",), current=False,
        )["feedback"]
        out["trials"][label] = dict(verdict=verdict, calls=job["calls"])
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf8")
        temp.replace(path)
    for case in ("wrong", "clean"):
        print(
            case,
            [
                v["verdict"]["verdict"]
                for k, v in out["trials"].items()
                if k.endswith(case)
            ],
        )


def audit(folder):
    jobs = list(samples())
    rows = []
    paraphrase = []
    with engine() as sdk:
        for t, v, j, ref in jobs:
            c = j["course"]
            if len(changes(ref, c)) != int(v != "clean"):
                raise ValueError("Mutation count")
            report = sdk.audit(c)
            flags = list(contradictions(c, proven_key))
            rules = [b["rule"] for b in report["blocks"]]
            if v == "false_feedback":
                # Same false conclusion and wrong option text without a standard cue.
                probe = copy.deepcopy(c)
                block = reword(probe)
                correct = copy.deepcopy(c)
                reword(correct, correct=True)
                paraphrase.append(
                    dict(
                        topic=t,
                        feedback=block["feedback"],
                        false_alarm=bool(
                            sdk.audit(correct)["blocks"]
                            or list(contradictions(correct, proven_key))
                        ),
                        blocked=bool(
                            sdk.audit(probe)["blocks"]
                            or list(contradictions(probe, proven_key))
                        ),
                    )
                )

            rows.append(
                dict(
                    topic=t,
                    condition=v,
                    blocked=dict(studio=bool(rules), combined=bool(flags or rules)),
                    rules=rules,
                    checks=flags,
                    restored=False,
                )
            )
    result = dict(
        config=dict(inputs=models.fingerprint(jobs)),
        rows=rows,
        robustness=dict(
            paraphrased_feedback=paraphrase,
            blocked=sum(x["blocked"] for x in paraphrase),
            false_alarms=sum(x["false_alarm"] for x in paraphrase),
        ),
        scores={method: score(rows, method) for method in ("studio", "combined")},
    )
    (folder / "rules.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf8"
    )
    build(result, folder / "Readers-22.zip", samples=jobs)
    print(
        result["scores"],
        "Reworded explanations blocked:",
        result["robustness"]["blocked"],
        "/",
        len(paraphrase),
    )
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["audit", "blind", "feedback"])
    parser.add_argument("--model", default="llama3.2:3b")
    parser.add_argument("--directory", type=Path)
    args = parser.parse_args()
    folder = args.directory or Path(tempfile.mkdtemp(prefix="studio22-"))
    folder.mkdir(parents=True, exist_ok=True)
    print(folder.resolve(), flush=True)
    if args.action == "audit":
        audit(folder)
    elif args.action == "feedback":
        feedback_probe(folder, args.model)
    else:
        blind(folder, args.model)


if __name__ == "__main__":
    main()
