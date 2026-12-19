"""Validate the content type registry and render the Markdown catalogue (Python 3.9+)."""
import argparse
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "catalog/content-types.json"
TARGET = ROOT / "docs/catalog.md"


def unique(rows, label):
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"Expected a non-empty list of {label}")
    values = [r["id"] for r in rows]
    if len(set(values)) != len(values):
        raise ValueError(f"Repeated {label} identifier")
    return set(values)


def check_strings(row, keys):
    for key in keys.split():
        if not isinstance(row[key], str) or not row[key].strip():
            raise ValueError(f"Missing {key} in {row.get('id', 'registry')}")


def validate(data):
    check_strings(data, "version language status")
    source_ids = unique(data["sources"], "source")
    for src in data["sources"]:
        check_strings(src, "citation url")
        parsed = urlsplit(src["url"])
        if parsed.scheme != "https" or not parsed.hostname:
            raise ValueError(f"Invalid source URL {src['url']}")
    profiles = data["profiles"]
    for profile in profiles.values():
        check_strings(profile, "name guidance")
    classes = data["classes"]
    unique(classes, "class")
    families = [f for c in classes for f in c["families"]]
    unique(families, "family")
    types = [t for f in families for t in f["types"]]
    ids = unique(types, "type")
    if len({t["name"].casefold() for t in types}) != len(types):
        raise ValueError("Repeated type name")
    for category in classes:
        check_strings(category, "id name criterion")
        unique(category["families"], "local family")
    for family in families:
        check_strings(family, "id name criterion")
        unique(family["types"], "local type")
        if not re.fullmatch("[A-Z]+", family["id"]):
            raise ValueError(f"Invalid family {family['id']}")
        if not family["references"] or not set(family["references"]) <= source_ids:
            raise ValueError(f"Invalid references for {family['id']}")
        for t in family["types"]:
            check_strings(t, "id name author_inputs example evidence feedback web profile")
            if not re.fullmatch(family["id"] + "[1-9][0-9]*", t["id"]):
                raise ValueError(f"Invalid type {t['id']}")
            if t["profile"] not in profiles:
                raise ValueError(f"Unknown tracking profile for {t['id']}")
    starter = data["starter"]
    if not starter or len(set(starter)) != len(starter) or not set(starter) <= ids:
        raise ValueError("Invalid starter list")
    return len(classes), len(families), len(types), len(source_ids)


def render(data):
    out = ["# Каталог типів контенту", "", "[Головна](../README.md) · [Правила вибору](design.md) · [Дослідження](research.md) · [JSON](../catalog/content-types.json)", "",
           "Код позначає тип матеріалу. Зірочкою ★ виділено стартовий набір. Приклади синтетичні. Профіль обліку стосується наведеного прикладу. Викладач може змінити його під свою мету.", ""]
    for c in data["classes"]:
        out += [f"- [{c['name']}](#class-{c['id']}) — " + " · ".join(
            f"[{f['id']}](#family-{f['id'].lower()})" for f in c["families"])]
    for c in data["classes"]:
        out += ["", f'<a id="class-{c["id"]}"></a>', "", "## " + c["name"], "", c["criterion"]]
        for f in c["families"]:
            links = ", ".join(f"[{i}](#ref-{i})" for i in f["references"])
            out += ["", f'<a id="family-{f["id"].lower()}"></a>', "", f"### {f['id']} · {f['name']}", "",
                    f"{f['criterion']} Джерела для проєктування — {links}.", ""]
            for t in f["types"]:
                mark = " ★" if t["id"] in data["starter"] else ""
                out += [f'<a id="type-{t["id"].lower()}"></a>', "", f"#### {t['id']} · {t['name']}{mark}", "",
                        "| Поле | Опис |", "|---|---|",
                        f"| Автор готує | {t['author_inputs']} |",
                        f"| Завдання | {t['example']} |",
                        f"| Результат | {t['evidence']} |",
                        f"| Зворотний зв’язок | {t['feedback']} |",
                        f"| Вебреалізація | {t['web']} |",
                        f"| Облік | {data['profiles'][t['profile']]['name']} |", ""]
    out += ["## Джерела", "", "Дослідження обґрунтовують окремі рішення. Групи та коди запропоновано для ContentCreator.", ""]
    for s in data["sources"]:
        label = s["url"].removeprefix("https://doi.org/") if "doi.org/" in s["url"] else urlsplit(s["url"]).hostname
        out += [f'<a id="ref-{s["id"]}"></a>', "", f"{s['id']}. {s['citation']} [{label}]({s['url']})", ""]
    return "\n".join(out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Rebuild docs/catalog.md")
    args = parser.parse_args()
    registry = json.loads(SOURCE.read_text(encoding="utf-8"))
    counts = validate(registry)
    print("Classes: %s, families: %s, types: %s, sources: %s" % counts)
    body = render(registry)
    if args.write:
        TARGET.write_text(body, encoding="utf-8")
    elif not TARGET.exists() or TARGET.read_text(encoding="utf-8") != body:
        raise SystemExit("Catalogue is stale. Run python tools/catalog.py --write")
    print("OK")

