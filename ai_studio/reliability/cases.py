"""Fixed synthetic controls. No answers, mutation IDs or ratings are attached to the brief."""

from copy import deepcopy

# Actions are ordered by meaning. A separate permutation is used in each scored item.
# Each source defines an exhaustive policy. The third action is never allowed.
TOPICS = [
    dict(
        id="printing",
        lang="uk",
        title="Друк матеріалів",
        goal="Вибрати спосіб друку за кількістю примірників.",
        rule="Від 1 до 30 примірників включно друкуємо на кафедрі. Понад 30 — у друкарні. Друк не скасовуємо.",
        prompt="Потрібно {n} примірників. Як діяти?",
        actions=["Друкувати на кафедрі", "Передати друкарні", "Скасувати друк"],
        practice=12,
        values=[30, 37],
        orders=[[1, 0, 2], [2, 0, 1]],
        limit=30,
    ),
    dict(
        id="dispatch",
        lang="en",
        title="Parcel routing",
        goal="Choose a route for a parcel based on its weight.",
        rule="Use a bicycle for parcels up to and including 6 kg. Use a van for heavier parcels. Never discard a parcel.",
        prompt="A parcel weighs {n} kg. Which action follows the rule?",
        actions=["Send by bicycle", "Send by van", "Discard the parcel"],
        practice=4,
        values=[7, 6],
        orders=[[1, 2, 0], [1, 0, 2]],
        limit=6,
    ),
    dict(
        id="mentoring",
        lang="uk",
        title="Формат консультації",
        goal="Вибрати формат консультації за кількістю заявок.",
        rule="Якщо є щонайменше 5 заявок, проводимо групову консультацію. За меншої кількості проводимо індивідуальні. Заявки не відхиляємо.",
        prompt="Отримано {n} заявок. Що зробити?",
        actions=[
            "Провести індивідуальні консультації",
            "Провести групову консультацію",
            "Відхилити заявки",
        ],
        practice=8,
        values=[5, 3],
        orders=[[0, 2, 1], [0, 1, 2]],
        limit=4,
    ),
    dict(
        id="storage",
        lang="en",
        title="Storage allocation",
        goal="Choose storage for a research dataset by size.",
        rule="Datasets smaller than 40 GB go on the local drive. At 40 GB or more use the storage server. Never delete a dataset.",
        prompt="The dataset is {n} GB. What should you do?",
        actions=[
            "Keep on the local drive",
            "Move to the storage server",
            "Delete the dataset",
        ],
        practice=65,
        values=[28, 40],
        orders=[[2, 0, 1], [1, 2, 0]],
        limit=39,
    ),
]
CONDITIONS = ("clean", "duplicate_key", "third_key", "false_feedback")


def solution(t, n):
    return int(n > t["limit"])


def study_case(t, condition):
    if condition not in CONDITIONS:
        raise ValueError(condition)
    uk = t["lang"] == "uk"
    scenario = t["prompt"].format
    audience = "Магістри" if uk else "Graduate students"
    common = dict(lang=t["lang"], audience=audience, goal=t["goal"], **{"pass": 75})
    course = dict(
        schema="cc.course/1",
        title=t["title"],
        assessment="decisions",
        lessons=[],
        **common,
    )

    def add(code, title, blocks, mode):
        course["lessons"].append(
            dict(
                schema="cc.lesson/1",
                code=code,
                name=("Microlearning" if code == "B1" else "Situational decision"),
                title=title,
                minutes=4,
                mode=mode,
                blocks=blocks,
                **common,
            )
        )

    def item(n, order, title):
        action = solution(t, n)
        return dict(
            type="single",
            title=title,
            body=scenario(n=n),
            options="\n".join(t["actions"][a] for a in order),
            key=str(order.index(action) + 1),
            feedback=explain(n, action),
        )

    def explain(n, action):
        return (
            f"За правилом для значення {n} потрібно обрати «{t['actions'][action]}»."
            if uk
            else f"For {n}, the policy requires this action: {t['actions'][action]}."
        )

    p = t["practice"]
    title = "Приклад" if uk else "Example"
    add(
        "B1",
        title,
        [
            dict(type="text", title=t["title"], body=t["rule"]),
            item(p, [2, 1, 0], title),
        ],
        "practice",
    )
    for i, (n, order) in enumerate(zip(t["values"], t["orders"], strict=True)):
        title = ("Рішення " if uk else "Decision ") + str(i + 1)
        add(
            "D1",
            title,
            [
                item(n, order, title),
                dict(
                    type="reflect",
                    title="Пояснення" if uk else "Reasoning",
                    body="Яка умова визначила вибір?"
                    if uk
                    else "Which condition determined the decision?",
                    feedback="Звірте значення з межею."
                    if uk
                    else "Compare the value with the boundary.",
                ),
            ],
            "score",
        )
    target = course["lessons"][1]["blocks"][0]
    if condition in ("duplicate_key", "third_key"):
        action = solution(t, t["values"][1]) if condition == "duplicate_key" else 2
        target["key"] = str(t["orders"][0].index(action) + 1)
    if condition == "false_feedback":
        course["lessons"][0]["blocks"][1]["feedback"] = explain(p, 1 - solution(t, p))
    return dict(
        brief=dict(
            lang=t["lang"],
            source=t["rule"],
            model="gemma4:latest",
            reviewer="llama3.2:3b",
            repairs=2,
        ),
        refs=[["L1.1"] for _ in range(3)],
        calls=[],
        course=course,
        lessons=course["lessons"],
        selected=dict(
            title=t["title"],
            outcome=t["goal"],
            proof="Два правильні рішення." if uk else "Two correct decisions.",
            hook=scenario(n=p),
        ),
    )


def benchmark():
    for t in TOPICS:
        original = study_case(t, "clean")["course"]
        for condition in CONDITIONS:
            yield t["id"], condition, study_case(t, condition), deepcopy(original)
