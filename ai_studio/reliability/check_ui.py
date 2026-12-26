"""Exercise draft, locked first pass, reversed reader ordering and adjudication offline."""

import argparse
import json
import os
import tempfile
import zipfile
from pathlib import Path

from playwright.sync_api import sync_playwright

from .kit import build
from .test_series import dummy


def check(archive=None):
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        folder = Path(tmp)
        if not archive:
            archive = folder / "test.zip"
            build(dummy(), archive)
        with zipfile.ZipFile(archive) as z:
            for filename in ("Reader-A.html", "Reader-B.html", "Coordinator.html"):
                (folder / filename).write_bytes(z.read(filename))
        browser = pw.chromium.launch(
            executable_path=os.environ.get("CHROMIUM_PATH") or None
        )
        errors = []
        page = browser.new_page()
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("dialog", lambda d: d.accept())

        def click(text):
            page.get_by_role("button", name=text, exact=True).click(timeout=4000)

        def download(text):
            with page.expect_download(timeout=4000) as info:
                click(text)
            target = folder / info.value.suggested_filename
            info.value.save_as(target)
            return target

        def check_width():
            for width in (375, 1240):
                page.set_viewport_size(dict(width=width, height=860))
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")

        for reader in ("A", "B"):
            page.goto((folder / f"Reader-{reader}.html").as_uri())
            v26 = page.evaluate("paired26")
            n = page.evaluate("data.order.length")
            topics = page.evaluate("data.topics.length")
            assert (topics, n) in [(4, 16), (30, 120), (12, 48)]
            check_width()
            click("Почати")
            click("Далі →")
            assert "обидва" in page.locator("#notice").inner_text()
            page.locator("input[name=q0]").first.check()
            draft = download("Зберегти чернетку")
            page.reload()
            page.locator("input[type=file]").set_input_files(draft)
            page.locator("input[name=q0]").first.wait_for(timeout=3000)
            assert page.locator("input[name=q0]").first.is_checked()
            for i in range(topics):
                page.locator("input[name=q0]").first.check()
                page.locator("input[name=q1]").last.check()
                click("Далі →" if i < topics - 1 else "Зафіксувати відповіді")
            check_width()
            assert page.get_by_role("button", name="Назад").is_disabled()
            for i in range(n):
                if v26:
                    if i == 0:
                        click("Далі →")
                        assert "висновків" in page.locator("#notice").inner_text()
                    page.locator("input[type=checkbox]").check()
                if i == 0:
                    page.locator("input[value=key]").check()
                    click("Далі →")
                    assert "зауваження" in page.locator("#notice").inner_text()
                    page.locator("#note").fill("<b>Контроль</b>")
                else:
                    page.locator("input[value=pass]").check()
                click("Далі →" if i < n - 1 else "Перевірити повноту")
            result = download("Завантажити результат")
            assert len(json.loads(result.read_text(encoding="utf-8"))["ratings"]) == n
        page.goto((folder / "Coordinator.html").as_uri())
        check_width()
        if page.locator("select").count():
            assert page.locator("select option").count() == n
            for index in range(n):
                page.locator("select").select_option(index=index)
            assert page.locator("table").count() >= 3
            if n == 48:
                page.get_by_text("Хто перевіряв кожен тип завдань").click()
                assert page.locator("table").count() >= 5
                check_width()
        if not v26 and n == 120 and page.locator("select").count():
            page.get_by_text("Шість профілів без доступу до ключів").click()
            page.get_by_role("cell", name="Пошук підказок", exact=True).wait_for(
                timeout=3000
            )
            page.get_by_text("Що завадило прийняти правильний матеріал").click()
            page.get_by_text("Чи змінювалася відповідь на однаковий запит").click()
            check_width()
        prefix = "Studio-26-" if v26 else "Studio-25-" if n == 48 else "Studio-"
        widgets = page.locator("input[type=file]")
        widgets.first.set_input_files(folder / (prefix + "B-ratings.json"))
        page.locator("#notice").wait_for(state="visible", timeout=3000)
        for i, slot in enumerate(["A", "B"]):
            widgets.nth(i).set_input_files(folder / f"{prefix}{slot}-ratings.json")
            page.get_by_text(f"Готово · {topics * 2} рішень та {n} висновків").nth(
                i
            ).wait_for(timeout=3000)
        check_width()
        report = json.loads(download("Зберегти зведення").read_text(encoding="utf-8"))
        assert report["agree"] == n - 2 and abs(report["kappa"] + 1 / (n - 1)) < 1e-6
        assert len(report["items"]) == n and not errors, errors
        if n == 48:
            assert len(report["humanVsSystem"]) == 8
            assert all(x["n"] == 48 for x in report["humanVsSystem"])
            assert report["study25"]["valid"] == 704
        if v26:
            assert len(report["humanVsSystem"]) == 10
            assert report["study26"]["calls"] == 780
            assert all(row[k]["checked"] for row in report["items"] for k in ["a","b"])
        if page.evaluate("!!data.experiment"):
            comparisons = report["humanVsSystem"]
            count = 10 if page.evaluate("!!data.paired24") else 6
            assert len(comparisons) == count and all(x["n"] == 120 for x in comparisons)
            if count == 10:
                assert report["paired24"]["baseline"] != report["paired24"]["candidate"]
                assert len({x["name"] for x in comparisons}) == 5
            assert {x["reviewer"] for x in comparisons} == {"A", "B"}
            assert all(0 <= x["same"] <= 120 for x in comparisons)
            assert page.locator("select option").count() == 120
            assert page.evaluate(
                "binaryAgreement([{x:true}],r=>r.x,r=>r.x).kappa===null"
            )
            assert page.evaluate(
                "binaryAgreement([{x:true},{x:false}],r=>r.x,r=>!r.x).kappa===-1"
            )
        assert page.locator("details b").count() == 0
        assert page.evaluate('performance.getEntriesByType("resource").length') == 0
        browser.close()
        print(
            f"Two test readers, resume, {n} decisions each, rejection of wrong slot, kappa, screen widths and JSON export OK."
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", nargs="?", type=Path)
    check(parser.parse_args().archive)
