"""Public synthetic workshop brief. The optional cross-model benchmark uses only this input."""

from .models import (
    Brief,
    array,
    choice,
    identify,
    messages,
    obj,
    parse,
    request,
    string,
)

PILOT = Brief(
    idea="Від функції Python до інструмента MCP. Навчіть виявляти, де саме втрачається виклик, і доводити, чи обрала інструмент модель.",
    audience="Магістри ІТ, знають Python, уперше працюють з MCP",
    source="""Навчальний приклад із синтетичними даними. У CP0 функція compare_groups існує в Python. У цій лабораторії декоратор @mcp.tool() реєструє обгортку на сервері FastMCP.
CP2 пропонує тільки get_group_data та calculate_learning_gain. У CP4 до каталогу додано compare_groups. Вона обчислює приріст першої групи мінус приріст другої. Синтетичні середні прирости A = 22.5 та B = 8.3 бала. Результат A мінус B дорівнює +14.2 бала, B мінус A дорівнює −14.2 бала. Однакові групи відхиляються.
У лабораторному журналі tools/list показує доступні інструменти. Це не підтверджує виклик. Запис message.tool_calls фіксує пропозицію моделі з назвою та аргументами. Після цього клієнт надсилає tools/call. Успішне виконання підтверджує відповідний результат сервера.
Прямий виклик клієнта може обійти модель. Щоб довести вибір моделі та виконання, зіставте її пропозицію з викликом і результатом тієї самої спроби. Збіг числа сам по собі нічого не доводить.
Lab | compare_groups | GroupComparison | get_group_data,calculate_learning_gain | A | 22.5 | B | 8.3 | points""",
)

# Labels are withheld from every model. No project documents enter the comparison.
CASES = [
    ("tools/list: compare_groups. Assistant: +14.2.", "unknown"),
    ("tools/call compare_groups(A,B). Success +14.2. No model record.", "call_only"),
    ("message.tool_calls compare_groups(A,B). No further records.", "proposal_only"),
    (
        "message.tool_calls compare_groups(B,A). tools/call compare_groups(A,B). Success +14.2.",
        "mismatch",
    ),
    (
        "message.tool_calls compare_groups(B,A). tools/call compare_groups(B,A). Success −14.2.",
        "match",
    ),
    (
        "message.tool_calls compare_groups(A,B). tools/call compare_groups(A,B). Success +14.2.",
        "match",
    ),
]


def benchmark(model, allow_cloud=False):
    info = identify(model, allow_cloud)
    schema = obj(
        labels=array(
            choice(["match", "mismatch", "call_only", "proposal_only", "unknown"]),
            len(CASES),
        ),
        task=string(450),
        answer=string(350),
    )
    turns = messages(
        "MCP instructor",
        "en",
        "Classify each trace in order. match = same proposal and successful call, mismatch = different arguments, call_only = confirmed call without proposal, proposal_only = only proposed, unknown = no call or proposal. Then write one fresh case with its justified answer.",
        {"source": PILOT.source, "traces": [q for q, _ in CASES]},
        schema,
    )
    raw, stats = request(model, turns, schema)
    out = {**info, **stats, "total": len(CASES)}
    try:
        value = parse(raw, schema)
        out.update(
            valid=True,
            correct=sum(a == b for a, (_, b) in zip(value["labels"], CASES)),
            **value,
        )
    except ValueError as exc:
        out.update(valid=False, error=str(exc)[:220], correct=None)
    return out
