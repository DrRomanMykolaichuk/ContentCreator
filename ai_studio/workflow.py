"""Small role-specific contexts, shared source IDs and explicit instructor checkpoints."""

from . import formats, models, research, research_design
from .knowledge import index, project_search, retrieve
from .models import (
    array,
    ask,
    assert_pair,
    choice,
    fingerprint,
    obj,
    string,
    verify_model,
)
from .quality import workshop_checks
from .review import review, revision


def revise_id(job):
    return revision(job)


def preferences(job, code="all"):
    return [m["rule"] for m in job.get("memory", []) if m["code"] in ("all", code)][:4]


def search(source, query, limit=6):
    return retrieve(index(source, "tfidf"), source, [query], limit)[0]


def brief_context(b):
    return {k: b[k] for k in ["idea", "audience", "minutes", "lang", "manual"]}


def design(job, publish, store=None):
    b = job["brief"]
    if research.enabled(b):
        research.inputs(b)
    publish("Ollama")
    job["identity"] = models.identify(b["model"])
    if b.get("routing", "manual") != "manual":
        from .study25.router import assign

        job["panel"] = assign(job["identity"], b["routing"])
        job["reviewer"] = job["panel"]["roles"]["critic"]
        b["reviewer"] = job["reviewer"]["model"]
    else:
        job["reviewer"] = models.identify(b["reviewer"])
    assert_pair(job["identity"], job["reviewer"])
    publish("Researcher")
    job["sources"] = project_search(job, store, [b["idea"]])[0]
    if not job["sources"]:
        raise ValueError("Додайте текст джерела.")
    context = {
        **brief_context(b),
        "evidence": job["sources"],
        "instructor_preferences": preferences(job),
    }
    if research.enabled(b):
        context["workshop"] = (
            "The route is prompt, verify AI claims, debug simulated traces, run nonnegative stock trials, "
            "reproduce the workflow and submit a Markdown portfolio plus CSV. No automatic grade."
        )
        job["concepts"] = research_design.concepts(job, context, publish)
        job["state"] = "choice"
        return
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


def plan(job, studio, publish):
    b = job["brief"]
    concept = job["selected"]
    goal = concept["outcome"]
    table = studio.plan(b, goal)
    job["ranking"] = table["ranks"]
    job["source_note"] = table["problem"]
    if research.enabled(b):
        research.plan(job, publish)
        return
    extra = table["extra"]
    if extra and extra["lesson"]["code"] in {"P2", "B1", "K1", "B3", "R1"}:
        extra = None
    job["extra"] = extra
    manual = b["manual"] or studio.page.evaluate(
        "g=>evidenceType({goal:g})==='perform'", goal
    )
    allowed = formats.compatible(b)
    requested = b.get("focus", "auto")
    if requested != "auto":
        if requested not in allowed:
            raise ValueError("Для формату потрібне сумісне медіа або рядок Lab.")
        core = [requested]
        extra = None
        job["extra"] = None
    else:
        core = sorted(allowed - {"B1", "P2", "D1", "K3"})
    if extra:
        core = [c for c in core if c != extra["lesson"]["code"]]
    schema = obj(
        opening=choice([v for v in ["P2", "B1"] if v != requested]),
        practice=choice(core),
        reason=string(200),
        task=string(240),
    )
    ctx = {
        "concept": concept,
        "audience": b["audience"],
        "source_activity": extra and extra["lesson"]["code"],
        "formats": {
            x["code"]: x["names"][int(b["lang"] == "en")]
            for x in formats.ITEMS
            if x["code"] in ["P2", "B1"] + core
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
        goal=lesson["goal"] if plan.get("track") == "research" else c["outcome"],
        mode=(
            "score"
            if code == "D1" and not plan["manual"] and i >= len(plan["route"]) - 2
            else "practice"
        ),
        **{"pass": 75},
    )
    return lesson, skill["instructions"]


def author(job, studio, i, publish, correction=""):
    b = job["brief"]
    concept = job["selected"]
    lesson, instructions = lesson_shell(job, studio, i)
    code = lesson["code"]
    plan = job["plan"]
    if plan.get("track") == "research":
        return research.author(job, studio, lesson, publish, preferences(job, code))
    docs = job["retrieved"]["practice"]
    if code == "T5":
        docs = {k: v for k, v in formats.lab(b["source"]).items()}
        if not docs:
            raise ValueError("Додайте один коректний рядок Lab.")
    schema = formats.contract(lesson, docs)
    context = {
        "concept": concept,
        "purpose": plan["task"],
        "source": docs,
        "skill": instructions[:520],
        "earlier": [l["title"] for l in job.get("lessons", [])[:i]],
        "revision": correction,
        "instructor_preferences": preferences(job, code),
    }
    task = (
        "Fill this lesson, no placeholders. Choose a supporting ref. Use concise concrete examples and explanatory feedback. "
        "For single choice provide 3 options with one correct answer, key 1..3. No labels on options. For rows use one item per string, correct order. For match use unique term | meaning pairs. "
        "For a project worksheet require a real submitted product and state the rubric."
    )
    task += " " + formats.instructions(lesson)
    if "tools/call" in b["source"]:
        task += " Include actual traces in error exercises, e.g. message.tool_calls: name(args). Use group labels, not numeric averages as arguments. Avoid unsupported signatures. Missing records alone do not prove execution failure."

    def make(data):
        unit = formats.materialize(lesson, data, b.get("asset", ""), b["source"])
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
    docs = job["retrieved"]["assessment"]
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
        "instructor_preferences": preferences(job, "D1"),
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


def compose(job, studio, publish, store=None):
    verify_model(job)
    if "retrieved" not in job:
        c = job["selected"]
        practice, test = project_search(
            job,
            store,
            [c["outcome"] + " " + c["hook"], c["proof"] + " " + c["outcome"]],
        )
        job["retrieved"] = dict(practice=practice, assessment=test)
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
        if code == "D1" and not p["manual"] and i >= len(p["route"]) - 2:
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
