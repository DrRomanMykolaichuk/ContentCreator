"""E2 changed-data regression in offline HTML and extracted SCORM 1.2."""
import json
import os
from io import BytesIO
from zipfile import ZipFile

from playwright.sync_api import sync_playwright

from check_site import BASE, MOCK, apply


def check(browser):
    source = browser.new_page()
    source.goto(BASE)
    errors = []
    page = browser.new_page(viewport={"width": 360, "height": 800})
    page.on("pageerror", lambda error: errors.append(str(error)))
    for language, statement in (("uk", "Змінився результат"), ("en", "The outcome changed")):
        for variant, edit in (("default", None), ("new winner", ("C", 2, 90)), ("no change", ("D", 1, 301))):
            files = source.evaluate("""async ([lang,edit])=>{
                const i=ids.indexOf('lab'), data=JSON.parse(JSON.stringify(spec))
                if(edit)data.rows.find(row=>row[0]===edit[0])[edit[1]]=edit[2]
                // Global validation intentionally enforces B and D for the other demo
                // modules. These are isolated E2 fixtures, not whole-site packages.
                const html=edit?renderDoc(definition(i),lang,data,runtimeFor(i),theme(),false):exported(i,lang)
                const zip=archive(edit?makePackage(definition(i),lang,data,runtimeFor(i),theme(),schemas):pack(i,lang))
                return {html,zip:[...new Uint8Array(await zip.arrayBuffer())],rows:data.rows}
            }""", [language, edit])
            winners = []
            for cap in (299, 300):
                eligible = [row for row in files["rows"] if row[1] <= cap and row[2] >= 84]
                winners.append(max(eligible, key=lambda row: (row[2], -row[1]))[0])
            assert winners == {"default": ["B", "D"], "new winner": ["C", "D"], "no change": ["B", "B"]}[variant]
            transition = " → ".join(winners)
            with ZipFile(BytesIO(bytes(files["zip"]))) as package:
                sco = package.read("index.html").decode()
            for artifact, html in (("HTML", files["html"]), ("SCORM", sco)):
                if artifact == "SCORM":
                    html = html.replace("<script>", "<script>"+MOCK.replace("STATE", json.dumps({}))+
                                        "</script><script>", 1)
                page.goto("about:blank")
                page.set_content(html)
                apply(page, "predict2 cap299 floor92 record record cap300 floor84 record".split())
                assert page.locator("#run tbody tr").count() == 2
                assert not page.locator("[data-do=result1]").count()
                apply(page, "cap299 record".split())
                log = page.locator("#run tbody tr").all_text_contents()
                assert log == ["29992—", "30084"+winners[1], "29984"+winners[0]], log
                option = page.locator("[data-do=result1]").inner_text()
                assert transition in option, (language, variant, artifact, log, option)
                apply(page, ["result2"])
                assert not page.locator("[data-result=done]").count()
                apply(page, ["result1"])
                output = page.locator("#run .notice").inner_text()
                assert transition in output, (language, variant, artifact, log, output)
                assert (statement in output) == (winners[0] != winners[1]), output
                assert page.locator("[data-result=done]").count() == 1
                if artifact == "SCORM":
                    assert page.evaluate("db['cmi.core.lesson_status']") == "completed"
    assert not errors, errors


if __name__ == "__main__":
    with sync_playwright() as p:
        with p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH") or None) as browser:
            check(browser)
    print("E2: 12 bilingual HTML/SCORM routes match independently computed observations")
