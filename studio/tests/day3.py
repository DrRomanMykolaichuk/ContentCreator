"""Run the English workshop in a browser, including a simulated SCORM 1.2 LMS."""
import json
import os
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

from verify import ROOT, APP, MOCK, ROUTE, sync_playwright, etree

BASE = ROOT / 'examples' / 'Day3-MCP-EN'
REFERENCE = '''from schemas import GroupComparison

@mcp.tool(structured_output=True)
def compare_groups(group_a: str, group_b: str) -> GroupComparison:
    """Compare two groups, first minus second."""
    try:
        return functions.compare_groups(group_a, group_b)
    except ValueError as error:
        raise ToolError(str(error)) from None'''


def run(browser, tmp):
    errors = []

    def page(url, db=None):
        tab = browser.new_page()
        tab.set_default_timeout(6000)
        tab.on('pageerror', lambda err: errors.append(str(err)))
        if db is not None:
            extra = '' if not db else ';window.db=' + json.dumps({**db, 'cmi.core.entry': 'resume'})
            tab.add_init_script(MOCK + extra)
        tab.goto(url)
        return tab

    for lang in ['uk', 'en']:
        editor = page(APP + '?lang=' + lang + '&format=T5')
        assert editor.evaluate("doc.code==='T5' && !inspect(doc).length")
        editor.fill('#b-rows', 'A | 10\nB | 10')
        editor.wait_for_selector('#errors')
        assert editor.is_disabled('#html')
        editor.close()
    editor = page(APP + '?lang=en&course=day3')
    def sample_confirm(dialog):
        if dialog.type == 'confirm' and dialog.message == 'Check remaining sample content in lessons 4. Export?':
            dialog.accept()
        else:
            errors.append(dialog.message)
            dialog.dismiss()
    editor.on('dialog', sample_confirm)
    assert editor.evaluate('course') == json.loads(BASE.with_suffix('.json').read_bytes())
    assert editor.locator('.lessonCard').count() == 6
    for control, suffix in [('courseHTML', '.html'), ('courseZip', '-SCORM12.zip')]:
        with editor.expect_download() as dl:
            editor.click('#' + control)
            if control=='courseZip':
                editor.check('#reviewApprove')
                editor.click('#releaseZip')
        data = dl.value.path().read_bytes()
        target = Path(str(BASE) + suffix)
        if '--write' in sys.argv:
            target.write_bytes(data)
        assert target.read_bytes() == data, 'Regenerate Day 3 from the editor'
    editor.close()
    p = page(BASE.with_suffix('.html').as_uri())
    p.click('.lab-open')
    p.click('dialog .lab-check')
    assert 'Line 1' in p.inner_text('dialog .lab-report')
    p.fill('dialog textarea', REFERENCE.replace('(group_a, group_b)', '(group_b, group_a)'))
    p.click('dialog .lab-check')
    p.locator('dialog .lab-call').first.click()
    assert 'CHECK' in p.inner_text('dialog .lab-log')
    p.click('.close-lab')
    p.evaluate(ROUTE, {'stop': 4})
    assert p.is_disabled('#next')
    for width in [375, 1280]:
        p.set_viewport_size({'width': width, 'height': 850})
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    p.fill('.cc-lab textarea', REFERENCE)
    p.click('.lab-check')
    assert p.locator('.lab-tools code').count() == 3
    for i, expected in enumerate(['+14.2', '-14.2', 'REJECTED']):
        p.locator('.lab-call').nth(i).click()
        assert expected in p.inner_text('.lab-log')
        assert p.is_disabled('#next') == (i < 2)
    p.fill('.cc-lab textarea', REFERENCE + '\nprint(123)')
    assert p.is_disabled('#next') and p.locator('.lab-tools code').count() == 2
    p.click('.lab-check')
    assert p.locator('.lab-call').first.is_disabled()
    p.evaluate(ROUTE, {'start': 4})
    p.close()

    with ZipFile(str(BASE) + '-SCORM12.zip') as z:
        assert not z.testzip()
        assert set(z.namelist()) == {'imsmanifest.xml', 'index.html', 'adlcp_rootv1p2.xsd',
                                    'imscp_rootv1p1p2.xsd', 'ims_xml.xsd'}
        z.extractall(tmp)
        root = etree.fromstring(z.read('imsmanifest.xml'))
        etree.XMLSchema(etree.parse(str(tmp / 'adlcp_rootv1p2.xsd'))).assertValid(root)
        assert len(root.findall('.//{*}item')) == 1
    url = (tmp / 'index.html').as_uri()
    for n in range(5):
        p = page(url, {})
        assert not p.locator('.lab-open').count()
        p.evaluate(ROUTE, {'stop': 4})
        p.click('#exit')
        state = p.evaluate('db')
        assert state['cmi.core.exit'] == 'suspend'
        p.close()
        p = page(url, state)
        p.evaluate(ROUTE, {'start': 4, 'stop': 6})
        for i, key in enumerate([1, 3, 2, 4]):
            pick = key if i < n else (key % 4) + 1
            p.click('input[value="%d"]' % pick)
            p.click('#check')
            if i == 0:
                p.click('#exit')
                state = p.evaluate('db')
                p.close()
                p = page(url, state)
                assert p.locator('#check').count() == 0
            p.click('#next')
        p.click('#exit')
        state = p.evaluate('db')
        assert state['cmi.core.score.raw'] == str(25 * n)
        assert state['cmi.core.lesson_status'] == ('passed' if n == 4 else 'failed')
        assert 'def compare_groups' not in state['cmi.suspend_data']
        assert p.evaluate("calls.at(-1)==='end'")
        p.close()
    assert not errors, errors
    print('Day 3 browser, T5, ZIP, manifest, resume and 5 scores OK')


if __name__ == '__main__':
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
        browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None,
                                     args=['--disable-gpu'])
        try:
            run(browser, Path(tmp))
        finally:
            browser.close()
