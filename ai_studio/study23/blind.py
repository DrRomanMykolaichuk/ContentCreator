"""A second solver sees only the source, three prompts and the options."""

from pydantic import TypeAdapter

from .. import models
from ..reliability.run import load, save
from ..study22 import samples


def questions(course):
    return [
        next(b for b in l["blocks"] if b["type"] == "single") for l in course["lessons"]
    ]


def stimulus(job):
    return dict(
        rule=job["brief"]["source"],
        tasks=[
            dict(question=b["body"], options=b["options"].splitlines())
            for b in questions(job["course"])
        ],
    )


def unique_inputs():
    rows = {}
    for t, _, j, _ in samples():
        data = stimulus(j)
        if rows.setdefault(t, (data, j["brief"]["lang"])) != (data, j["brief"]["lang"]):
            raise ValueError("A variant changed a visible prompt")
    return rows


def solve(folder, model, cloud=False):
    model = TypeAdapter(models.ModelName).validate_python(model)
    if models.is_cloud(model) and not cloud:
        raise ValueError("Cloud use requires an explicit option and synthetic inputs.")
    identity = models.identify(model, allow_cloud=cloud)
    rows = unique_inputs()
    folder.mkdir(exist_ok=True, parents=True)
    path = folder / ("solver-" + identity["model"].replace(":", "-") + ".json")
    config = dict(
        version="cc.solver/2.3", identity=identity, inputs=models.fingerprint(rows)
    )
    out = load(path) if path.exists() else dict(config=config, answers={})
    if out["config"] != config:
        raise ValueError("Model, protocol or examples changed. Use a new folder.")
    for t, (data, lang) in rows.items():
        if t in out["answers"]:
            continue
        if models.identify(model, allow_cloud=cloud) != identity:
            raise ValueError("Weights changed")
        job = dict(identity=identity, brief=dict(lang=lang), calls=[])
        fields = {
            f"q{i}": models.choice(b["options"] + ["unclear"])
            for i, b in enumerate(data["tasks"], 1)
        }
        result = models.ask(
            job,
            "Blind solver",
            "Solve the three independent tasks in order using the rule. Return each exact option text. If no unique answer is justified use unclear.",
            data,
            models.obj(**fields),
            lambda role: print(t, model, role, flush=True),
        )
        out["answers"][t] = dict(
            input_hash=models.fingerprint(data),
            answers=[result[k] for k in fields],
            calls=job["calls"],
        )
        save(path, out)
    return out
