"""Exercise the seven Studio activities inside the gallery, including offline use."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from playwright.sync_api import sync_playwright

from build_site import build, root

INDEX = root / 'index.html'
LABS = {'T5', 'T6', 'T7', 'T8', 'E5', 'W5', 'K5'}
SOLUTION = '''from schemas import GroupComparison
@mcp.tool(structured_output=True)
def compare_groups(group_a: str, group_b: str) -> GroupComparison:
    """Compare first minus second."""
    try:
        return functions.compare_groups(group_a, group_b)
    except ValueError as error:
        raise ToolError(str(error)) from None'''


def download(page, kind):
    with page.expect_download() as event:
        page.locator(f'[data-file="{kind}"]').click()
    return event.value.path()


class GalleryTest(unittest.TestCase):
    def exercise(self, page, code, lesson):
        root = page.locator('#run')
        finish = root.locator('#next')
        self.assertTrue(finish.is_disabled())
        if code == 'T5':
            root.locator('textarea').fill(SOLUTION)
            root.locator('.lab-check').click()
            for call in root.locator('.lab-call').all():
                call.click()
        else:
            for field in root.locator('textarea:visible:not([readonly])').all():
                field.fill('Test note')
            if code == 'T6':
                page.go_back()
                page.locator('[data-code="T6"]:visible').click()
                self.assertEqual(root.locator('textarea').first.input_value(), 'Test note')
            if code == 'W5':
                self.assertEqual(root.locator('select').count(), 3)
                for i, value in enumerate(['YES', 'NO', 'UNKNOWN']):
                    root.locator('select').nth(i).select_option(value)
            if code == 'T7':
                root.locator('[data-action="reproduce"]').click()
                root.locator('select').select_option('4')
            if code == 'T8':
                for row in lesson['blocks'][0]['rows'].splitlines():
                    root.get_by_role('button', name=row.split('|')[0].strip(), exact=True).click()
            if code == 'E5':
                for trial in root.locator('[data-action="trial"]').all():
                    trial.click()
                self.assertEqual(root.locator('meter').evaluate_all('a=>a.map(x=>x.value)'), [0, 20, 120])
            action = 'build' if code in {'T6', 'K5'} else 'check'
            root.locator(f'[data-action="{action}"]').click()
        self.assertTrue(finish.is_enabled(), code)
        finish.click()
        self.assertEqual(root.locator('h2').first.inner_text(),
                         'Завершено' if lesson['lang'] == 'uk' else 'Completed')

    def check_gallery(self, browser, lang, width, online):
        page = browser.new_page(offline=not online, viewport={'width': width, 'height': 850})
        page.set_default_timeout(5000)
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        url = INDEX.as_uri()
        if online:
            url = 'https://gallery.test/index.html'
            page.route('**/*', lambda route: route.fulfill(path=INDEX)
                       if route.request.url.startswith(url) else route.abort())
        page.goto(url + '?lang=' + lang)
        self.assertEqual(page.locator('.card:visible').count(), 67)
        page.locator('.hero a[href="#labs"]').click()
        page.wait_for_url('**#labs')
        page.wait_for_selector('[data-track="5"][aria-pressed="true"]')
        codes = page.locator('.card:visible').evaluate_all('a=>a.map(x=>x.dataset.code)')
        self.assertCountEqual(codes, LABS)
        for code in codes:
            page.locator(f'[data-code="{code}"]:visible').click()
            page.wait_for_selector('#run #next')
            self.assertTrue(page.evaluate('document.body.scrollWidth <= innerWidth'), code)
            self.assertEqual(page.locator(f'.sheet a[href$="format={code}"]').count(), int(online))
            with ZipFile(download(page, 'skill')) as archive:
                self.assertIsNone(archive.testzip())
                lesson = json.loads(archive.read(f'cc-studio-{code.lower()}/references/{lang}.json'))
                self.assertEqual((lesson['code'], lesson['lang']), (code, lang))
            with ZipFile(download(page, 'scorm')) as archive:
                self.assertIsNone(archive.testzip())
                self.assertIn('imsmanifest.xml', archive.namelist())
                self.assertIn(lesson['title'], archive.read('index.html').decode())
            with TemporaryDirectory() as tmp:
                html = Path(tmp) / 'lesson.html'
                html.write_bytes(download(page, 'html').read_bytes())
                standalone = browser.new_page(offline=True)
                standalone.goto(html.as_uri())
                self.assertEqual(standalone.locator('#run h2').first.inner_text(timeout=5000),
                                 lesson['blocks'][0]['title'])
                standalone.close()
            self.exercise(page, code, lesson)
            page.go_back()
            page.wait_for_selector('[data-track="5"][aria-pressed="true"]')
        self.assertEqual(page.locator('.card:visible .done').count(), 7)
        page.locator('[data-track="0"]').click()
        self.assertEqual(page.locator('.card:visible').count(), 67)
        page.locator('[data-track="1"]').click()
        page.locator('.card:visible').first.click()
        page.wait_for_selector('#run')
        page.go_back()
        page.wait_for_selector('[data-track="1"][aria-pressed="true"]')
        page.locator('#nav a[href="#formats"]').click()
        self.assertEqual(page.locator('.card:visible').count(), 67)
        page.locator('#nav a[href="#catalog"]').click()
        page.wait_for_selector('#groups li')
        self.assertEqual(page.locator('#groups li a[href^="#"]').count(), 67)
        self.assertEqual(page.locator('#groups a[href^="studio.html"]').count(), 7 if online else 0)
        page.locator('#groups a[href="#promptlab"]').click()
        page.locator('.sheet a[href^="#create/"]').click()
        page.wait_for_selector('#format')
        self.assertEqual(page.locator('#format option').count(), 67)
        self.assertIn(page.locator('#format option:checked').inner_text(), page.input_value('#prompt'))
        other = 'en' if lang == 'uk' else 'uk'
        page.locator(f'[data-lang="{other}"]').click()
        self.assertEqual(page.locator('html').get_attribute('lang'), other)
        self.assertEqual(page.locator('#format option').count(), 67)
        self.assertFalse(errors, errors)
        page.close()

    def test_gallery(self):
        self.assertEqual(build(), INDEX.read_text(encoding='utf-8'), 'Rebuild index.html')
        with sync_playwright() as driver:
            browser = driver.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None)
            try:
                for lang, width, online in [('uk', 320, False), ('en', 1280, True)]:
                    with self.subTest(lang=lang):
                        self.check_gallery(browser, lang, width, online)
            finally:
                browser.close()
