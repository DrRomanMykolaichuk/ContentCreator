"""Pedagogical/interaction checks for B4, B5, V1, V3, V4 and P1."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import sync_playwright

from check_site import BASE, MOCK

LABELS = {
    'uk': ['Покрокова інструкція', 'Електронний посібник',
           'Статична інфографіка', 'Порівняльна таблиця', 'Шкала часу',
           'Інтерактивний лонгрид'],
    'en': ['Step-by-step guide', 'Electronic handbook', 'Static infographic',
           'Comparison table', 'Timeline', 'Interactive longread'],
}
CODES = dict(zip(('procedure', 'handbook', 'staticgraphic', 'comparison', 'timeline', 'longread'),
                 ('B4', 'B5', 'V1', 'V3', 'V4', 'P1')))


def action(page, key):
    return page.locator(f'[data-do="{key}"]')


def check_route(page, key):
    if key == 'procedure':
        assert action(page, 'procedure-finish').count() == 0
        action(page, 'procedure-next').press('Enter')
        assert 'A, B, C, D.' in page.locator('#procedure-step + p').inner_text()
        action(page, 'procedure-back').click()
        assert '300' in page.locator('#procedure-step + p').inner_text()
        action(page, 'procedure-next').click()
        action(page, 'procedure-next').click()
        assert 'D (92' in page.locator('#procedure-step + p').inner_text()
        action(page, 'procedure-finish').click()
    elif key == 'handbook':
        assert action(page, 'handbook-finish').is_disabled()
        action(page, 'chapter2').press('Enter')
        assert 'D: 300' in page.locator('blockquote').inner_text()
        action(page, 'chapter2').click()
        assert '2 / 3' in page.locator('.notice').inner_text()
        action(page, 'chapter1').click()
        assert '3 / 3' in page.locator('.notice').inner_text()
        action(page, 'handbook-finish').click()
    elif key == 'staticgraphic':
        assert page.get_by_role('img').count() == 1
        assert 'D · 92/100' in page.locator('figcaption').inner_text()
        assert 'A, B, C, D' in page.locator('figcaption').inner_text()
        assert page.locator('figure svg text').all_text_contents()[-1] == 'D · 92/100'
        action(page, 'graphic-finish').click()
    elif key == 'comparison':
        assert page.get_by_role('columnheader').count() == 4
        assert page.locator('table tbody tr').count() == 5
        values = page.locator('dd').all_inner_texts()
        assert values[0].startswith('E · 96') and values[1].startswith('A · 1')
        assert values[2].startswith('D · 92'), values
        action(page, 'comparison-finish').click()
    elif key == 'timeline':
        assert [line.split()[0] for line in page.locator('ol.sheet h3').all_inner_texts()] == [
            '09:00', '11:00', '14:00'
        ]
        rows = page.locator('ol.sheet p').all_inner_texts()
        assert [row.split(' (')[0].split()[-1] for row in rows] == ['D', 'B', 'E']
        action(page, 'timeline-finish').click()
    elif key == 'longread':
        assert action(page, 'long-reveal').is_disabled()
        assert action(page, 'transferB').count() == 0
        action(page, 'predictionE').press('Enter')
        action(page, 'long-reveal').click()
        assert 'E.' in page.locator('.notice').first.inner_text()
        action(page, 'transferD').click()
        action(page, 'long-check').click()
        assert page.locator('.warn').count() >= 1 and not page.locator('.finish').count()
        action(page, 'transferB').click()
        action(page, 'long-check').click()
        assert 'D → B' in page.locator('.notice').last.inner_text()
    assert page.locator('.finish').count() == 1 and '/100' not in page.locator('.finish').inner_text()


def test(browser, tmp):
    for lang, names in LABELS.items():
        for key, name in zip(CODES, names):
            errors = []
            site = browser.new_page(viewport={'width': 320, 'height': 900})
            site.on('pageerror', lambda e: errors.append(str(e)))
            site.goto(BASE + '?lang=' + lang + '#' + key)
            site.locator('.pagehead h1').wait_for()
            assert site.locator('.pagehead h1').inner_text() == name
            assert CODES[key] in site.locator('.pagehead .eyebrow').inner_text()
            assert site.evaluate("document.documentElement.scrollWidth <= innerWidth"), (lang, key)
            files = {}
            for export in ('html', 'scorm', 'skill'):
                with site.expect_download() as dl:
                    site.locator(f'[data-file="{export}"]').click()
                file = tmp / dl.value.suggested_filename
                dl.value.save_as(file)
                files[export] = file
            check_route(site, key)
            site.close()
            if lang == 'uk':
                with ZipFile(files['skill']) as z:
                    parent = 'create-' + key
                    spec = json.loads(z.read(parent + '/assets/format.json'))
                    assert spec['code'] == CODES[key] and spec['names'] == [LABELS['uk'][list(CODES).index(key)], LABELS['en'][list(CODES).index(key)]]
                    assert f'{parent}/examples/en/scorm/imsmanifest.xml' in z.namelist()
            standalone = browser.new_page(viewport={'width': 1280, 'height': 900})
            standalone.on('pageerror', lambda e: errors.append(str(e)))
            standalone.goto(files['html'].as_uri())
            check_route(standalone, key)
            standalone.close()
            variant = tmp / (key + '-' + lang)
            with ZipFile(files['scorm']) as z:
                z.extractall(variant)
            sco = browser.new_page()
            sco.on('pageerror', lambda e: errors.append(str(e)))
            sco.add_init_script(MOCK.replace('STATE', '{}'))
            sco.goto((variant / 'index.html').as_uri())
            check_route(sco, key)
            sco.click('#exit')
            db = sco.evaluate('db')
            assert db['cmi.core.lesson_status'] == 'completed', db
            assert 'cmi.core.score.raw' not in db, db
            sco.close()
            assert not errors, errors
            print(lang, CODES[key], 'page / standalone / mock SCORM / package / negative paths OK', flush=True)


if __name__ == '__main__':
    with sync_playwright() as p, TemporaryDirectory() as tmp:
        browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None)
        test(browser, Path(tmp))
        browser.close()
