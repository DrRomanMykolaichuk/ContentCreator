"""Exercise UI on loopback with deterministic model replies, real HTTP and Chromium."""

import os
import zipfile
import tempfile
import threading
import time
from pathlib import Path
from unittest.mock import patch

import uvicorn
from playwright.sync_api import sync_playwright

from .bridge import engine
from .formats import DIRECT
from .server import create_app
from .storage import Store
from .test_24 import fixture
from .test_studio import fake_identity, fake_request


def run():
    port = 18765
    with (
        tempfile.TemporaryDirectory() as tmp,
        patch("ai_studio.models.identify", side_effect=fake_identity),
        patch("ai_studio.models.request", side_effect=fake_request),
        patch("ai_studio.server.catalogue", return_value={"gemma4:latest": {}}),
    ):
        with engine() as studio:
            disputed = fixture(studio, defect=True)
            disputed["brief"]["idea"] = "Контрольна суперечка"
            Store(tmp).put(disputed)
        app = create_app(tmp, port)
        server = uvicorn.Server(
            uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error")
        )
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        try:
            for _ in range(150):
                if server.started:
                    break
                time.sleep(0.05)
            with sync_playwright() as pw:
                browser = pw.chromium.launch(
                    executable_path=os.getenv("CHROMIUM_PATH") or None
                )
                p = browser.new_page(viewport={"width": 1310, "height": 1020})
                errors = []
                p.on("pageerror", lambda e: errors.append(str(e)))
                p.goto(f"http://127.0.0.1:{port}/")
                p.get_by_text("1 лок.", exact=False).wait_for()
                options = p.locator("#focus option").evaluate_all(
                    "xs => xs.map(x => x.value)"
                )
                assert sorted(options) == sorted(["auto", *DIRECT])
                assert p.input_value("[name=reviewer]") == "llama3.2:3b"
                p.select_option("#routing", "budget")
                assert p.locator("[name=reviewer]").is_disabled()
                assert p.locator("#routing-note").is_visible()
                p.select_option("#routing", "manual")
                assert p.locator("[name=reviewer]").is_enabled()
                p.click("#arbitrate")
                assert p.locator("#pilot26").is_visible()
                if trial26 := os.getenv("CC_TEST_STUDY26"):
                    p.set_input_files("#log26", trial26)
                    with p.expect_download(timeout=45000) as archive26:
                        p.locator("#replay26 button").click()
                    with zipfile.ZipFile(archive26.value.path()) as z:
                        assert len(z.namelist()) == 4 and z.testzip() is None
                        assert b'"diagnostics":' not in z.read("Reader-A.html")
                        assert b'"study26":' in z.read("Coordinator.html")
                p.click("#adaptive")
                assert p.locator("#pilot25").is_visible()
                if trial25 := os.getenv("CC_TEST_STUDY25"):
                    p.set_input_files("#log25", trial25)
                    with p.expect_download(timeout=30000) as archive25:
                        p.locator("#replay25 button").click()
                    with zipfile.ZipFile(archive25.value.path()) as z:
                        assert len(z.namelist()) == 4 and z.testzip() is None
                        assert b"adaptive" not in z.read("Reader-A.html")
                p.click("#fresh")
                p.set_input_files(
                    "#file",
                    dict(
                        name="notes.md",
                        mimeType="text/plain",
                        buffer=b"Import local file",
                    ),
                )
                p.get_by_text("notes.md", exact=False).wait_for()
                assert "Import local file" in p.input_value("[name=source]")
                p.fill("[name=model]", "my-author:7b")
                p.select_option("[name=lang]", "en")
                p.click("#researchExample")
                p.locator("#researchHelp").wait_for()
                assert p.input_value("#track") == "research"
                assert p.input_value("[name=model]") == "my-author:7b"
                assert "Trial | 120 | 8 | 20" in p.input_value("[name=source]")
                assert p.is_disabled("#focus") and p.is_checked("[name=manual]")
                p.select_option("#track", "standard")
                assert p.is_enabled("#focus") and not p.is_checked("[name=manual]")
                p.select_option("#track", "auto")
                assert p.is_visible("#researchHelp")
                p.select_option("#focus", "T6")
                assert not p.is_visible("#researchHelp")
                p.click("#example")
                assert p.input_value("[name=model]") == "gemma4:latest"
                assert "compare_groups" in p.input_value("[name=source]")
                if os.getenv("CC_SCREEN"):
                    p.screenshot(
                        path=str(Path(os.environ["CC_SCREEN"]) / "create.png"),
                        full_page=True,
                    )
                p.click("#create button.primary")
                p.locator("#job .panel button").first.wait_for()
                assert p.locator("#job .panel button").count() == 3
                p.locator("#job .panel button").first.click()
                check = p.locator("#job input[type=checkbox]")
                check.wait_for(timeout=40000)
                assert p.locator("#job .primary").is_disabled()
                for label in ["Факти", "Відповідність меті", "Пояснення"]:
                    p.get_by_text(
                        label + " · Без зауважень", exact=False
                    ).first.wait_for()
                p.get_by_text("Друга думка без зміни курсу").click()
                p.get_by_label("Інша локальна модель").fill("phi4-mini:latest")
                with patch(
                    "ai_studio.models.request",
                    side_effect=lambda *args: fake_request(
                        *args, reviewer="phi4-mini:latest"
                    ),
                ):
                    p.get_by_text("Рецензувати іншою моделлю").click()
                    p.get_by_text("Попередня рецензія · llama3.2:3b").wait_for(
                        timeout=40000
                    )
                assert (
                    not check.is_checked() and p.locator("#job .primary").is_disabled()
                )
                check.check()
                assert p.locator("#job .primary").is_enabled()
                for width in (375, 1310):
                    p.set_viewport_size({"width": width, "height": 890})
                    assert p.evaluate(
                        "document.documentElement.scrollWidth<=innerWidth"
                    )
                p.locator("#job .primary").click()
                p.wait_for_selector("#job .actions a", timeout=40000)
                assert p.locator("#job .actions a").count() == 4
                with p.expect_download() as download:
                    p.locator("#job .actions a").first.click()
                assert download.value.path().read_bytes().startswith(b"PK")
                p.get_by_text("Зберегти педагогічне правило", exact=False).click()
                p.locator("#job textarea").first.fill(
                    "Порівняти граничний та типовий випадки."
                )
                p.get_by_text("Підтвердити й зберегти правило").click()
                p.get_by_text("Правило збережено локально").wait_for()
                p.click("#fresh")
                p.get_by_text("Пам’ять між курсами").click()
                p.get_by_text("Видалити правило").click()
                p.locator("#rules button").wait_for(state="detached")
                p.click("#series")
                p.get_by_text("Сліпі відповіді моделей", exact=True).wait_for(
                    timeout=8000
                )
                assert p.locator("#trial progress").count() >= 2
                assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
                assert p.locator("#trial-kit").is_hidden()
                p.set_input_files(
                    "#trial-log",
                    dict(name="bad.json", mimeType="application/json", buffer=b"{}"),
                )
                p.get_by_text("Перевірте файл журналу", exact=False).wait_for()
                if os.getenv("CC_TEST_EVIDENCE"):
                    with p.expect_download(timeout=45000) as expert:
                        p.set_input_files("#trial-log", os.environ["CC_TEST_EVIDENCE"])
                    with zipfile.ZipFile(expert.value.path()) as z:
                        assert "Coordinator.html" in z.namelist()
                        assert len(z.namelist()) == 4 and z.testzip() is None
                p.click("#paired")
                if os.getenv("CC_TEST_COMPARISON"):
                    p.set_input_files("#base-log", os.environ["CC_TEST_EVIDENCE"])
                    p.set_input_files("#new-log", os.environ["CC_TEST_COMPARISON"])
                    with p.expect_download(timeout=80000) as paired:
                        p.click("#paired-form button")
                    with zipfile.ZipFile(paired.value.path()) as z:
                        assert "ДРУГА СЕРІЯ" in z.read("Coordinator.html").decode()
                        assert b"paired24" not in z.read("Reader-A.html")
                        assert b"paired24" not in z.read("Reader-B.html")
                p.get_by_text("Контрольна суперечка", exact=False).first.click()
                p.get_by_text("Відкрити виправлену копію", exact=False).click()
                p.get_by_label("Обґрунтування викладача").fill(
                    "20 плюс 4 дорівнює 24, правильна друга відповідь."
                )
                p.get_by_text("Підтвердити ключ і перейти", exact=False).click()
                p.get_by_text("Викладач підтвердив обчислення").wait_for()
                assert p.locator("#job .primary").is_disabled()
                p.locator("#job input[type=checkbox]").check()
                p.locator("#job .primary").click()
                p.wait_for_selector("#job .actions a", timeout=40000)
                assert not p.is_visible("#alert")
                p.click("#compare")
                p.check("#cloud")
                assert p.is_visible("#remote")
                assert not errors, errors
                print(
                    "UI: pilot, concept, approval, mobile, download and cloud opt-in OK"
                )
                browser.close()
        finally:
            server.should_exit = True
            thread.join(timeout=15)


if __name__ == "__main__":
    run()
