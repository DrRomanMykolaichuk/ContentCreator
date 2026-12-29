"""Bilingual teaching choices for the fixed stock model. No unconstrained model text in keys."""

from .models import ask, choice, obj


def concepts(job, context, publish):
    uk = job["brief"]["lang"] == "uk"
    titles = {
        "diagnosis": (
            "Де виникає хибний запас?",
            "Where does phantom stock come from?",
        ),
        "experiment": ("Коли закінчується запас?", "When does stock run out?"),
        "replication": (
            "Чи повторить колега ваш результат?",
            "Can a colleague reproduce the result?",
        ),
    }
    outcomes = {
        "diagnosis": (
            "Знайти пробу, яка розрізняє дві правки, і пояснити збій.",
            "Identify the trial that distinguishes two patches and explain the failure.",
        ),
        "experiment": (
            "Зіставити прогноз і результати проб та пояснити межу моделі.",
            "Compare predictions with trial results and explain the boundary.",
        ),
        "replication": (
            "Відтворити дослід за протоколом та обґрунтувати рішення щодо відповіді ШІ.",
            "Reproduce the experiment and justify a decision on the AI response.",
        ),
    }
    hooks = {
        "diagnosis": [
            (
                "Яка відповідь ШІ виглядає правильною лише до спорожнення?",
                "Which AI answer looks correct only before depletion?",
            ),
            ("Чи досить прибрати знак мінус?", "Is removing the minus sign enough?"),
        ],
        "experiment": [
            ("Що буде за нульової витрати?", "What happens at zero withdrawal?"),
            (
                "Яка проба переведе модель через межу спорожнення?",
                "Which trial crosses the depletion boundary?",
            ),
        ],
        "replication": [
            (
                "Якого доказу бракує в самій відповіді ШІ?",
                "What evidence is missing from an AI response alone?",
            ),
            (
                "Як відрізнити репетицію від реального запуску?",
                "How can a rehearsal be distinguished from an actual run?",
            ),
        ],
    }
    proofs = {
        "diagnosis": (
            "Протокол збою, правка та порівняння результатів до й після.",
            "Failure record, patch and before/after comparison.",
        ),
        "experiment": (
            "Прогноз, таблиця CSV і пояснення граничного випадку.",
            "Prediction, CSV and boundary case explanation.",
        ),
        "replication": (
            "MyResearchLab.md з умовами, свідченнями, обмеженнями та CSV.",
            "MyResearchLab.md with conditions, evidence, limitations and CSV.",
        ),
    }
    choices = {k: [q[not uk] for q in variants] for k, variants in hooks.items()}
    result = ask(
        job,
        "Instructional Designer",
        "Recommend the best first concept for the goal and audience. Choose one opening question for each of three distinct approaches.",
        context,
        obj(first=choice(titles), **{k: choice(v) for k, v in choices.items()}),
        publish,
    )
    order = sorted(titles, key=lambda k: k != result["first"])
    return [
        dict(
            title=titles[k][not uk],
            hook=result[k],
            outcome=outcomes[k][not uk],
            proof=proofs[k][not uk],
        )
        for k in order
    ]


# Each option requires a different action. The model selects one per stage.
QUESTIONS = {
    "T6": (
        (
            "Як поставити запитання, не підказавши відповідь?",
            "How do you ask without giving away the answer?",
        ),
        (
            "Який незалежний тест варто закласти в запит?",
            "Which independent test belongs in your prompt?",
        ),
    ),
    "W5": (
        (
            "Що можна встановити за наведеними даними?",
            "What can the given data establish?",
        ),
        (
            "Яке твердження потребує додаткових доказів?",
            "Which claim needs additional evidence?",
        ),
    ),
    "T7": (
        ("Який тест виявляє помилку в правці?", "Which test exposes the faulty patch?"),
        (
            "Чому додатне число ще не гарантує правильності?",
            "Why can a positive value still be wrong?",
        ),
    ),
    "E5": (
        ("Коли залишок дорівнює нулю?", "When does remaining stock reach zero?"),
        (
            "Яка проба найкраще перевірить ваш прогноз?",
            "Which trial best tests your prediction?",
        ),
    ),
    "T8": (
        (
            "Які кроки потрібні для повторення досліду?",
            "Which steps reproduce the experiment?",
        ),
        (
            "Який результат потрібен на кожному наступному етапі?",
            "What output does each next stage need?",
        ),
    ),
    "K5": (
        (
            "Чим підтвердите свої висновки?",
            "How will you substantiate your conclusions?",
        ),
        (
            "Що має отримати колега, щоб перевірити вашу роботу?",
            "What does a colleague need to verify your work?",
        ),
    ),
}

# A second set of prompts, alongside the starter in the corresponding Studio skill.
HINTS = {
    "T6": [
        ("Яку величину потрібно знайти?", "What quantity is needed?"),
        ("Коли припиняється витрата?", "When does withdrawal stop?"),
        ("Який випадок ви перевірите без ШІ?", "Which case can you check without AI?"),
        ("Які колонки потрібні для перевірки?", "Which columns support a check?"),
    ],
    "T8": [
        ("Записане очікування до запуску", "Prediction before running"),
        ("Вхід, що відтворює розбіжність", "Input reproducing the discrepancy"),
        ("Рядок коду зі зміною", "Changed line of code"),
        ("CSV з повторними пробами", "CSV with repeated trials"),
        ("Файл MyResearchLab.md та таблиця", "MyResearchLab.md and the table"),
    ],
    "K5": [
        (
            "Яке припущення дозволяє застосувати формулу?",
            "Which assumption permits this formula?",
        ),
        (
            "Який факт визначив ваш висновок про тезу ШІ?",
            "Which fact determined your verdict on the AI claim?",
        ),
        (
            "Вкажіть значення S, r, t, результат і рядок CSV.",
            "Report S, r, t, the result and the CSV row.",
        ),
        (
            "Наведіть контрприклад до відхиленої правки.",
            "Give a counterexample to the rejected patch.",
        ),
        (
            "Що зміниться за наявності поповнення?",
            "What changes if stock is replenished?",
        ),
    ],
}
