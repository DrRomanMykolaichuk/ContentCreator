"""Small role-specific contexts, shared source IDs and explicit instructor checkpoints."""

import math
import re
from collections import Counter

from .models import array, ask, choice, fingerprint, identify, obj, string
from .quality import workshop_checks


def chunks(source):
    result = {}
    for n, line in enumerate(source.splitlines(), 1):
        for i in range(0, len(line), 680):
            if part := line[i : i + 680].strip():
                result[f"L{n}.{1 + i // 680}"] = part
    return result


def search(source, query, limit=6):
    """Rank local passages lexically. Keep the input order when scores tie."""

    def terms(s):
        return Counter(w[:6] for w in re.findall(r"[\w./-]{3,}", s.casefold()))

    docs = chunks(source)
    index = {k: terms(s) for k, s in docs.items()}
    freq = Counter(t for v in index.values() for t in v)
    q = terms(query)

    def score(k):
        return sum(
            math.log(1 + len(docs) / freq[t]) * min(2, n)
            for t, n in index[k].items()
            if t in q
        )

    return {k: docs[k] for k in sorted(docs, key=score, reverse=True)[:limit]}


def brief_context(b):
    return {k: b[k] for k in ["idea", "audience", "minutes", "lang", "manual"]}


def design(job, publish):
    b = job["brief"]
    publish("Ollama")
    job["identity"] = identify(b["model"])
    publish("Researcher")
    job["sources"] = search(b["source"], b["idea"])
    if not job["sources"]:
        raise ValueError("Додайте текст джерела.")
    context = {**brief_context(b), "evidence": job["sources"]}
    schema = obj(
        concepts=array(
            obj(
                title=string(110),
                hook=string(230),
                outcome=string(190),
                proof=string(210),
            ),
            3,
        )
    )

    def distinct(v):
        if len({x["title"].casefold().strip() for x in v["concepts"]}) != 3:
            raise ValueError("Use three different titles and approaches.")

    result = ask(
        job,
        "Instructional Designer",
        "Create exactly three different short course concepts: diagnosis, worked example and challenge. Each needs a hook, one observable outcome and evidence of learning on a new case. One short sentence per field. Keep the intended scope. Do not generalize beyond the evidence.",
        context,
        schema,
        publish,
        distinct,
    )
    job["concepts"] = result["concepts"]
    job["state"] = "choice"


def verify_model(job):
    if identify(job["brief"]["model"]) != job["identity"]:
        raise ValueError("Модель змінилася. Створіть новий проєкт для цієї версії.")


def plan(job, studio, publish):
    b = job["brief"]
    concept = job["selected"]
    goal = concept["outcome"]
    table = studio.plan(b, goal)
    job["ranking"] = table["ranks"]
    job["source_note"] = table["problem"]
    extra = table["extra"]
    if extra and extra["lesson"]["code"] in {"P2", "B1", "K1", "B3", "R1"}:
        extra = None
    job["extra"] = extra
    manual = b["manual"] or studio.page.evaluate(
        "g=>evidenceType({goal:g})==='perform'", goal
    )
    core = ["W1", "W2", "W4", "T4", "T1", "V2", "K1", "R1", "B3"]
    if extra:
        core = [c for c in core if c != extra["lesson"]["code"]]
    schema = obj(
        opening=choice(["P2", "B1"]),
        practice=choice(core),
        reason=string(200),
        task=string(240),
    )
    ctx = {
        "concept": concept,
        "audience": b["audience"],
        "source_activity": extra and extra["lesson"]["code"],
        "formats": {
            code: studio.skill(code, b["lang"])["template"]["name"]
            for code in ["P2", "B1"] + core
        },
    }
    result = ask(
        job,
        "Course Architect",
        "Select an opening and a different practice activity that teach the outcome. Use only given formats. Supply a short rationale and a concrete practice task. Avoid repeating the existing source activity.",
        ctx,
        schema,
        publish,
    )
    route = [result["opening"], result["practice"]]
    if extra:
        route.append(extra["lesson"]["code"])
    if b["minutes"] >= 35 and "K1" not in route:
        route.append("K1")
    route += ["K3"] if manual else ["D1", "D1"]
    times = [
        b["minutes"] // len(route) + int(i < b["minutes"] % len(route))
        for i in range(len(route))
    ]
    job["plan"] = {**result, "route": route, "minutes": times, "manual": manual}


def lesson_shell(job, studio, i):
    b = job["brief"]
    c = job["selected"]
    plan = job["plan"]
    code = plan["route"][i]
    skill = studio.skill(code, b["lang"])
    lesson = skill["template"]
    lesson.update(
        audience=b["audience"],
        minutes=plan["minutes"][i],
        goal=c["outcome"],
        mode="score" if code == "D1" else "practice",
        **{"pass": 75},
    )
    return lesson, skill["instructions"]


def block_schema(block):
    attrs = {}
    for k in block:
        if k == "type":
            continue
        if k == "key":
            attrs[k] = choice(["1", "2", "3"])
        elif k == "options":
            attrs[k] = array(string(160), 3)
        elif k == "rows":
            attrs[k] = array(string(180), 3, 5)
        else:
            attrs[k] = string(95 if k == "title" else 650 if k == "body" else 280)
    return obj(**attrs)


def author(job, studio, i, publish, correction=""):
    b = job["brief"]
    concept = job["selected"]
    lesson, instructions = lesson_shell(job, studio, i)
    code = lesson["code"]
    plan = job["plan"]
    docs = search(b["source"], concept["outcome"] + " " + plan["task"], 5)
    schema = obj(
        ref=choice(docs),
        **{
            f"{j + 1}_{v['type']}": block_schema(v)
            for j, v in enumerate(lesson["blocks"])
        },
    )
    context = {
        "concept": concept,
        "purpose": plan["task"],
        "source": docs,
        "skill": instructions[:520],
        "earlier": [l["title"] for l in job.get("lessons", [])[:i]],
        "revision": correction,
    }
    task = (
        "Fill this lesson, no placeholders. Choose a supporting ref. Use concise concrete examples and explanatory feedback. "
        "Each choice has exactly one correct answer, key 1..3. No labels on options. For rows use one item per string, correct order. For match use unique term | meaning pairs. "
        "For a project worksheet require a real submitted product and state the rubric."
    )
    if "tools/call" in b["source"]:
        task += " Include actual traces in error exercises, e.g. message.tool_calls: name(args). Use group labels, not numeric averages as arguments. Avoid unsupported signatures. Missing records alone do not prove execution failure."

    def make(data):
        blocks = []
        for j, original in enumerate(lesson["blocks"]):
            v = data[f"{j + 1}_{original['type']}"]
            block = {"type": original["type"]}
            for k, x in v.items():
                if isinstance(x, list):
                    if any("\n" in s or "\r" in s for s in x):
                        raise ValueError("One line per item")
                    x = "\n".join(x)
                block[k] = x.strip()
            blocks.append(block)
        unit = {**lesson, "title": blocks[0]["title"], "blocks": blocks}
        studio.validate(unit)
        caught = workshop_checks({"lessons": [unit]}, b["source"])
        if caught:
            raise ValueError(" ".join(caught))
        return unit

    role = "Content Author" if code in ["B1", "P2"] else "Interaction Designer"
    result = ask(job, role, task, context, schema, publish, make)
    return make(result), [result["ref"]]


def assess(job, studio, publish, correction=""):
    b = job["brief"]
    goal = job["selected"]
    docs = search(b["source"], goal["proof"] + " " + goal["outcome"], 5)
    schema = obj(
        cases=array(
            obj(
                question=string(350),
                answer=string(140),
                wrong=array(string(140), 2),
                why=string(220),
                ref=choice(docs),
            ),
            2,
        )
    )
    ctx = {
        "target": goal,
        "evidence": docs,
        "avoid": [l["title"] for l in job["lessons"]],
        "fix": correction,
    }

    def check(x):
        a, z = x["cases"]
        if a["question"] == z["question"] or a["answer"] == z["answer"]:
            raise ValueError("Change the second situation and its correct action.")
        for case in x["cases"]:
            opts = [case["answer"]] + case["wrong"]
            if len({v.strip().lower() for v in opts}) != 3 or any(
                "\n" in v or "\r" in v for v in opts
            ):
                raise ValueError("Three distinct one-line choices required.")

    pair = ask(
        job,
        "Assessment Designer",
        "Write two short independent, self-contained, new decisions. Change a decisive condition so the correct actions differ. Give ONE defensible answer and two plausible incorrect actions per question. No option letters. Explain why. Cite one source ID per case. Keep each option under 12 words.",
        ctx,
        schema,
        publish,
        check,
    )["cases"]
    units = []
    uk = b["lang"] == "uk"
    for n, c in enumerate(pair):
        lesson, _ = lesson_shell(job, studio, len(job["plan"]["route"]) - 2 + n)
        title = ("Ситуація " if uk else "Case ") + str(n + 1)
        # Keep key positions different, without making the first listed answer a rule.
        pos = (int(fingerprint(pair)[:6], 16) + n) % 3
        opts = c["wrong"][:]
        opts.insert(pos, c["answer"])
        lesson.update(
            title=title,
            blocks=[
                dict(
                    type="single",
                    title=title,
                    body=c["question"],
                    options="\n".join(opts),
                    key=str(pos + 1),
                    feedback=c["why"],
                ),
                dict(
                    type="reflect",
                    title="Доказ" if uk else "Evidence",
                    body=c["question"]
                    + (
                        "\nЯка деталь визначила ваше рішення?"
                        if uk
                        else "\nWhat detail determined your decision?"
                    ),
                    feedback="Зіставте умову, дію й наслідок."
                    if uk
                    else "Link the condition, action and consequence.",
                ),
            ],
        )
        studio.validate(lesson)
        units.append((lesson, [c["ref"]]))
    return units


def revise_id(job):
    return fingerprint(
        {
            "course": job["course"],
            "refs": job["refs"],
            "concept": job["selected"],
            "source": job["brief"]["source"],
        }
    )


def compose(job, studio, publish):
    verify_model(job)
    if "plan" not in job:
        plan(job, studio, publish)
    b = job["brief"]
    c = job["selected"]
    p = job["plan"]
    units = job.setdefault("lessons", [])
    refs = job.setdefault("refs", [])
    for i, code in enumerate(p["route"]):
        if i < len(units):
            continue
        if code == "D1":
            for unit, ref in assess(job, studio, publish):
                units.append(unit)
                refs.append(ref)
        elif i == 2 and job["extra"]:
            activity = job["extra"]
            unit = {
                **activity["lesson"],
                "minutes": p["minutes"][i],
                "mode": "practice",
            }
            units.append(unit)
            refs.append([f"L{n}.1" for n in activity["lines"]])
        else:
            unit, ref = author(job, studio, i, publish)
            units.append(unit)
            refs.append(ref)
    job["course"] = {
        "schema": "cc.course/1",
        "lang": b["lang"],
        "audience": b["audience"],
        "goal": c["outcome"],
        "title": c["title"],
        "lessons": units,
        "pass": 75,
        "assessment": "external" if p["manual"] else "decisions",
    }
    review(job, studio, publish, repair=True)


def review(job, studio, publish, repair=False):
    """The solver does not see keys. A mismatch blocks release even when the critic agrees."""
    c = job["course"]
    publish("Studio 1.3 · Red Team")
    findings = studio.audit(c)
    previous = job.get("review", {})
    job["review"] = {"studio": findings, "revision": revise_id(job)}
    current = job["review"]
    problems = [row["msg"] for row in findings["blocks"]]
    if not problems:
        problems.extend(workshop_checks(c, job["brief"]["source"]))
        docs = chunks(job["brief"]["source"])
        ids = {k for keys in job["refs"] for k in keys}
        evidence = {k: docs[k] for k in sorted(ids) if k in docs}
        if not evidence or set(evidence) != ids:
            problems.append("Перевірте посилання на джерело.")
        scored = [l["blocks"][0] for l in c["lessons"] if l["mode"] == "score"]
        if scored:
            questions = [{k: q[k] for k in ("body", "options")} for q in scored]
            schema = obj(
                solutions=array(
                    obj(option=choice(["1", "2", "3", "unclear"]), reason=string(180)),
                    2,
                )
            )
            if (
                previous.get("revision") == current["revision"]
                and previous.get("student")
                and not previous.get("critic")
            ):
                attempt = {"solutions": previous["student"]}
            else:
                attempt = ask(
                    job,
                    "Virtual Student",
                    "Solve each question from the source independently. Use one-based option numbers in original order or unclear if ambiguous. Briefly justify.",
                    {"evidence": evidence, "questions": questions},
                    schema,
                    publish,
                )
            current["student"] = attempt["solutions"]
            for i, (q, answer) in enumerate(zip(scored, current["student"])):
                if q["key"] != answer["option"]:
                    problems.append(
                        f"D1 #{i + 1}: {answer['reason']} (key {q['key']}, blind choice {answer['option']})"
                    )
        # The critic gets a fresh context, including feedback but no student response.
        summary = [dict(code=x["code"], blocks=x["blocks"]) for x in c["lessons"]]
        critic = ask(
            job,
            "Subject Expert & Pedagogical Red Team",
            "Check factual accuracy, unique keys, answer leakage, transfer and competition between plausible alternatives. Assess accuracy (contradiction with supplied facts), assessment (wrong or ambiguous keys) and design (answer leakage or impossible task). Use BLOCK for definite defects and identify the affected lesson, precise error and correction in advice. Use PASS for a sound criterion. Do not copy the evidence into the report. Do not demand a real runtime for a labelled simulation. For T5 the player presents buttons for both group orders and a same-group test, and shows code hints. The learner sees feedback only after answering. Give one short recommendation.",
            {
                "goal": c["goal"],
                "proof": job["selected"]["proof"],
                "evidence": evidence,
                "lessons": summary,
            },
            obj(
                accuracy=choice(["PASS", "BLOCK"]),
                assessment=choice(["PASS", "BLOCK"]),
                design=choice(["PASS", "BLOCK"]),
                advice=string(400),
            ),
            publish,
        )
        current["critic"] = critic
        blocked = [
            key
            for key in ("accuracy", "assessment", "design")
            if critic[key] == "BLOCK"
        ]
        if blocked:
            problems.append(", ".join(blocked) + " · " + critic["advice"])
    current["problems"] = problems
    if (
        problems
        and repair
        and not job["plan"]["manual"]
        and not findings["blocks"]
        and current.get("student")
        and any(
            q["option"] != l["blocks"][0]["key"]
            for q, l in zip(current["student"], c["lessons"][-2:])
        )
    ):
        job.setdefault("history", []).append(
            {"review": current, "cases": c["lessons"][-2:], "refs": job["refs"][-2:]}
        )
        replacements = assess(
            job,
            studio,
            publish,
            "Rewrite both test items to remove ambiguity. " + str(problems)[:560],
        )
        c["lessons"][-2:] = [v for v, _ in replacements]
        job["refs"][-2:] = [r for _, r in replacements]
        return review(job, studio, publish, False)
    job["state"] = "blocked" if problems else "review"
