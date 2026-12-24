"""Real local Ollama diagnostics with synthetic public fixtures. No changes to user projects."""

import argparse
import io
import json
import sys
import tempfile
import zipfile
from pathlib import Path

from docx import Document

from .bridge import engine
from .knowledge import extract, project_search, provenance
from .models import identify
from .pilot import PILOT
from .review import release_ok, review, revision
from .server import bundle
from .storage import Store
from .workflow import author

EXAMPLES = Path(__file__).parent / "examples"


def imports(studio):
    page = studio.browser.new_page()
    page.set_content("<p>The database transaction is undone using rollback.</p>")
    pdf = page.pdf()
    page.close()
    doc = Document()
    doc.add_paragraph("Introductory sample")
    doc.add_table(rows=1, cols=1).cell(
        0, 0
    ).text = "Annex: The course enrollment deadline is Friday."
    docx = io.BytesIO()
    doc.save(docx)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as z:
        z.writestr("demo/readme.md", "A turtle swims in the ocean.")
        z.writestr("demo/pricing.py", "def shipping_fee(weight): return weight * 4")
        z.writestr("demo/.env", "synthetic ignored file")
    sources = [
        extract(name, raw)
        for name, raw in [
            ("guide.pdf", pdf),
            ("agenda.docx", docx.getvalue()),
            ("repo.zip", buffer.getvalue()),
        ]
    ]
    assert [p["included"] for p in sources] == [1, 2, 2] and sources[-1]["skipped"] == 1
    return "\n".join(p["text"] for p in sources)


def rag(studio):
    source = imports(studio)
    qs = [
        "Як скасувати зміни в базі даних?",
        "Коли завершується запис на курс?",
        "Where is the shipping fee computed from the parcel weight?",
    ]
    job = dict(
        state="test", brief=dict(source=source, retrieval="embeddinggemma:latest")
    )
    with tempfile.TemporaryDirectory() as tmp:
        store = Store(tmp)
        store.put(job)
        first = project_search(job, store, qs)
        assert first == project_search(job, store, qs)
    results = []
    for q, match, expected in zip(
        qs, first, ["rollback", "Friday", "shipping_fee"], strict=True
    ):
        key = next(iter(match))
        results.append(
            dict(
                query=q,
                top=match[key],
                source=provenance(source)[key],
                hit=expected in match[key],
            )
        )
    return dict(index=job["index"], results=results)


def course(case):
    if case == "mcp":
        c = json.loads((EXAMPLES / "mcp-course-uk.json").read_text(encoding="utf8"))
        selected = dict(
            title=c["title"],
            outcome=c["goal"],
            proof="Визначте першу розбіжність між запитом, пропозицією, викликом і результатом.",
            hook=PILOT.idea,
        )
        job = dict(
            course=c,
            brief=PILOT.model_dump(),
            refs=[
                ["L3.1"],
                ["L3.1", "L4.1"],
                ["L2.1", "L5.1"],
                ["L3.1", "L4.1"],
                ["L2.1", "L3.1", "L4.1"],
            ],
            selected=selected,
            plan=dict(route=[l["code"] for l in c["lessons"]]),
        )
    else:
        job = json.loads((EXAMPLES / "registration-21.json").read_text(encoding="utf8"))
        if case == "wrong-key":
            job["course"]["lessons"][2]["blocks"][0]["key"] = "1"
    job.update(
        lessons=job["course"]["lessons"],
        calls=[],
        identity=identify(job["brief"]["model"]),
        reviewer=identify(job["brief"]["reviewer"]),
    )
    return job


def exercises(sdk, only=None):
    examples = [
        (
            "T5",
            "uk",
            PILOT.source,
            "Зареєструйте compare_groups і перевірте обидва порядки аргументів та однакові групи.",
        ),
        (
            "E3",
            "en",
            "Synthetic workload. At the start, four requests wait. Seven new requests arrive per period. The maximum service rate is twelve requests per period.",
            "Predict queue length using initial 4, incoming 7 and limit 12.",
        ),
        (
            "D3",
            "en",
            "Synthetic budget of 5 units. Workshop A costs 1 with benefit 75. B costs 2 with benefit 84. D costs 4 with benefit 92.",
            "Maximise total benefit with two moves subject to a budget of 5.",
        ),
    ]
    author_id = identify("gemma4:latest")
    results = []
    for code, lang, source, task in examples:
        if only and code != only:
            continue
        job = dict(
            identity=author_id,
            calls=[],
            brief=dict(source=source, lang=lang, audience="IT"),
            selected=dict(outcome=task),
            plan=dict(task=task, manual=True, route=[code], minutes=[5]),
            retrieved=dict(practice={"L1.1": source}),
        )
        result = dict(code=code, calls=job["calls"], source=source, goal=task)
        try:
            lesson, refs = author(
                job, sdk, 0, lambda step: print(code, step, file=sys.stderr, flush=True)
            )
            result.update(lesson=lesson, refs=refs)
        except ValueError as e:
            result["error"] = str(e)
        results.append(result)
    return dict(author=author_id, items=results)


def show_summary(case, data):
    print("AI Studio 2.2 · тестовий запуск ·", case)
    if case == "rag":
        for entry in data["results"]:
            print("✓" if entry["hit"] else "×", entry["source"], entry["top"])
        return
    if case == "exercises":
        for entry in data["items"]:
            print(entry["code"], entry.get("error") or entry["lesson"]["title"])
        return
    r = data["review"]
    print("Автор", data["identity"]["model"], "· рецензент", data["reviewer"]["model"])
    print(
        "Завершено симуляцій",
        len(r["profiles"]),
        "· рецензія",
        r.get("critic", {}).get("verdict", "—"),
    )
    for item in data.get("repairs") or []:
        print(
            "Спроба",
            item["round"],
            "·",
            "прийнято" if item["accepted"] else "відхилено",
        )
        for delta in item["changes"]:
            print(
                "  Вправа",
                delta["lesson"],
                delta["field"],
                delta["before"],
                "→",
                delta["after"],
            )
        for issue in item.get("rejected", []):
            print(" ", issue)
    for issue in r["problems"]:
        print("•", issue)
    if data["tests"]:
        print(
            "Погодження змодельовано лише в тесті. Бали емулятора LMS",
            [item["score"] for item in data["tests"]["emulator"]],
        )
    else:
        print("Експорт заблоковано. Потрібна перевірка викладача.")
    print(
        "Контрольні ключі",
        "1, 3" if case == "mcp" else "2, 3",
        "· фактичні",
        ", ".join(data["final_keys"]),
    )
    print("Користувацькі проєкти не змінювалися.")


def run():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "case", choices=["mcp", "wrong-key", "original", "exercises", "rag"]
    )
    parser.add_argument("--summary", action="store_true")
    parser.add_argument(
        "--package-dir",
        type=Path,
        help="Save an isolated, checked synthetic SCORM package for Moodle testing.",
    )
    args = parser.parse_args()
    if args.package_dir and args.case in {"rag", "exercises"}:
        parser.error("--package-dir requires a course")
    with engine() as sdk:
        if args.case == "rag":
            result = rag(sdk)
        elif args.case == "exercises":
            result = exercises(sdk)
        else:
            job = course(args.case)
            review(
                job, sdk, lambda step: print(step, file=sys.stderr, flush=True), True
            )
            if release_ok(job):
                job["approved"] = revision(job)
                files = bundle(job, sdk)
                if args.package_dir:
                    args.package_dir.mkdir(parents=True, exist_ok=True)
                    path = args.package_dir / ("test-" + args.case + "-SCORM12.zip")
                    with path.open("xb") as output:
                        output.write(files["course-SCORM12.zip"])
                    print("Synthetic SCORM ·", path.resolve(), file=sys.stderr)
            result = {
                k: job.get(k)
                for k in (
                    "state",
                    "identity",
                    "reviewer",
                    "review",
                    "repairs",
                    "tests",
                    "calls",
                )
            }
            result["simulated_approval"] = "tests" in job
            result["final_keys"] = [
                l["blocks"][0]["key"]
                for l in job["course"]["lessons"]
                if l["mode"] == "score"
            ]
        if args.summary:
            show_summary(args.case, result)
            return
        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    run()
