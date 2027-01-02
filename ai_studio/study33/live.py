"""Stateless single-card review. Only aggregate calibration data is read."""
from ..reliability.run import load
from ..study27.report import budget
from ..study29.cases import retrieve
from ..study29.live import short
from ..study30.live import Live
from ..study31.live import validate_fit
from .protocol import HERE, ROLES, SPECIALISTS, assessment, base, config, old, prior, specialist
from .report import details
from .run import assess, check_fit, revise


def published():
    summary = load(HERE / "summary.json")
    if summary["config"] != config():
        raise ValueError("Перевірте серію 3.3 та налаштування моделей.")
    fit = summary["fit"]
    validate_fit(fit)
    check_fit(fit, summary["config"])
    for role in ROLES:
        item = fit["specialists"][role]
        scores = item["scores"]
        names = [p["model"] for p in SPECIALISTS]
        keys = {"OK", "AMBIGUOUS"} if role == "answers" else {"OK", "FALSE", "WEAK"}
        if set(scores) != set(names) or any(
            set(s) != keys or any(type(v) is not int or not 0 <= v <= 12 for v in s.values())
            for s in scores.values()
        ):
            raise ValueError("Неповне калібрування.")
        best = max(names, key=lambda n: (sum(scores[n].values()), min(scores[n].values())))
        if best != item["model"]:
            raise ValueError("Змінився вибір арбітра.")
    return summary


def overview():
    sources, rows = assessment()
    return {
        "summary": published(),
        "sources": [r["text"] for r in sources],
        "examples": [{"code": r["code"], "task": r["task"]} for r in rows],
    }


def diagnose(card):
    sources = [{"title": str(i), "text": s} for i, s in enumerate(card.sources, 1)]
    ref = retrieve(card.question, sources)
    task = card.model_dump(mode="json", exclude={"mode", "sources"})
    row = {"task": task, "evidence": ref}
    if card.mode == "find" or not ref["unique"]:
        return row
    for _, query in base.questions(task, ref):
        short(query)
    for query in (prior.topic(task, ref), prior.same(task, ref),
                  *(specialist(role, task, ref) for role in ROLES),
                  *(prior.context(task, ref, part) for part in old.atoms(task["feedback"]))):
        short(query)
    summary = published()
    fit = summary["fit"]
    session = Live()
    assess(session, [row], fit, summary["config"])
    if card.mode == "revise":
        revise(session, [row], fit["selected"])
    details(row, fit["selected"])
    return {**row, "selected": fit["selected"], "usage": budget(session.records, session.records)}
