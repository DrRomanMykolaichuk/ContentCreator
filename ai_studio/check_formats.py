"""All direct authoring contracts with controlled responses, real player and SCORM."""

import json
from unittest.mock import patch

from .bridge import engine
from .formats import DIRECT, MEDIA, compatible
from .workflow import author

IMAGE = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
LAB = "Lab | compare_groups | GroupComparison | get_group_data,calculate_learning_gain | A | 22.0 | B | 7.8 | points"


def fixture(template, schema):
    out = {"ref": "L1.1"}
    for i, b in enumerate(template["blocks"], 1):
        name = f"{i}_{b['type']}"
        props = schema["properties"][name]["properties"]
        fields = {
            k: b[k].splitlines() if p["type"] == "array" else b[k]
            for k, p in props.items()
        }
        if "options" in fields:
            opts = fields["options"]
            if len(opts) != 3:
                chosen = [int(s) - 1 for s in fields.get("key", "1").split(",")]
                fields["options"] = (
                    [opts[n] for n in chosen]
                    + [v for n, v in enumerate(opts) if n not in chosen]
                    + ["Other"]
                )[:3]
                if "key" in fields:
                    fields["key"] = ",".join(str(k + 1) for k in range(len(chosen)))
        if b["type"] == "lab":
            fields["body"] = (
                "Як порядок впливає на знак?"
                if template["lang"] == "uk"
                else "How does argument order affect the sign?"
            )
        out[name] = fields
    return out


def run():
    with engine() as sdk:
        assert len(DIRECT) == 61
        for lang in ["uk", "en"]:
            lessons = []
            for code in sorted(DIRECT):
                unit = sdk.skill(code, lang)["template"]
                asset = next(
                    (b["media"] for b in unit["blocks"] if "media" in b),
                    IMAGE if MEDIA.get(code) == "image" else "",
                )
                brief = dict(source=LAB, lang=lang, audience="IT", asset=asset)
                assert code in compatible(brief)
                job = dict(
                    brief=brief,
                    calls=[],
                    identity=dict(model="fixture", digest="fixture"),
                    selected=dict(outcome="Review an example."),
                    plan=dict(task="Example", route=[code], minutes=[5], manual=True),
                    retrieved={"practice": {"L1.1": LAB}},
                )

                def controlled(model, messages, schema):
                    return json.dumps(fixture(unit, schema)), {}

                try:
                    with patch("ai_studio.models.request", side_effect=controlled):
                        lesson, refs = author(job, sdk, 0, lambda s: None)
                    assert lesson["code"] == code and refs == ["L1.1"]
                    lessons.append(lesson)
                except ValueError as exc:
                    print(lang, code, str(exc)[:250])
            print(lang, len(lessons), "controlled authoring contracts")
            assert len(lessons) == len(DIRECT)
            for i in range(0, len(lessons), 8):
                c = dict(
                    schema="cc.course/1",
                    lessons=lessons[i : i + 8],
                    title="Formats",
                    lang=lang,
                    goal="Review an example.",
                    audience="IT",
                    assessment="external",
                    **{"pass": 75},
                )
                assert not sdk.audit(c)["blocks"], sdk.audit(c)["blocks"]
                _, report = sdk.package(c)
                assert report["emulator"][0]["status"] == "completed"
            print(lang, "SCORM batches passed")


if __name__ == "__main__":
    run()
