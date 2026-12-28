"""Research labs in real Chromium. All simulations and exports are offline."""
import argparse
import base64
import json
import os
import tempfile
import zipfile
from pathlib import Path

from lxml import etree
from playwright.sync_api import sync_playwright

from verify import APP, MOCK, ROUTE

PACK = """async () => {
 const bytes=new Uint8Array(await archive(courseOutput(course,'scorm')).arrayBuffer())
 let raw=''
 for(let i=0;i<bytes.length;i+=32768)raw+=String.fromCharCode(...bytes.subarray(i,i+32768))
 return btoa(raw)
}"""

# A key alone is not sufficient. Malformed inputs must not reach the player.
REJECT = r"""() => {
 const bad={
  T6:'Task | first\ntask | next',
  T7:'Input | Expected | Original | A | B\n1 | 2 | 3 | 2 | 2\n2 | 3 | 4 | 3 | 3',
  E5:'1 | 2 | 3\n4 | 5 | 6\n4 | 5 | 6',
  T8:'one | proof\ntwo | proof',
  W5:'True | YES | fact\nMissing | MAYBE | uncertain',
  K5:'proof only\nno second column'
 }
 for(const [code,rows] of Object.entries(bad)){
  const lesson=original(code,'en')
  lesson.blocks[0].rows=rows
  if(!inspect(lesson).length||!redTeam(lesson).blocks.length)return code
  try{produce(lesson,'scorm');return code}catch{}
 }
 return ''
}"""


def exercise(page, lang):
    def action(name):
        return page.locator('[data-action="' + name + '"]')

    def locked():
        assert page.is_disabled('#next')

    def advance():
        assert page.is_enabled('#next')
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        page.click('#next')

    def fill():
        for field in page.locator('#run textarea:not([readonly])').all():
            field.fill('Note <script>window.injected=1</script>')

    locked()
    action('build').click()
    locked()
    fill()
    for assistant in ['ChatGPT', 'Claude']:
        page.select_option('#run select', assistant)
        locked()
        action('build').click()
        assert 'Note <script>' in page.input_value('#run textarea[readonly]')
        assert page.is_enabled('#next')
    advance()
    locked()
    fill()
    fields = page.locator('#run select').all()
    for field in fields:
        field.select_option('YES')
    action('check').click()
    locked()
    for f, verdict in zip(fields, ('YES', 'NO', 'UNKNOWN'), strict=True):
        f.select_option(verdict)
    action('check').click()
    advance()
    locked()
    fill()
    assert page.is_disabled('#run select')
    action('reproduce').click()
    assert '-40' in page.inner_text('.traces')
    page.select_option('#run select', '3')
    action('check').click()
    locked()
    assert page.locator('.traces .no').count() == 1
    page.select_option('#run select', '4')
    action('check').click()
    assert page.locator('.traces .yes').count() == 3
    advance()
    locked()
    trials = action('trial').all()
    trials[0].click()
    assert not trials[0].is_disabled()
    fill()
    for trial in trials:
        trial.click()
        assert trial.is_disabled()
    assert page.locator('meter').evaluate_all('els=>els.map(x=>x.value)') == [0, 20, 120]
    action('check').click()
    assert page.is_enabled('#next')
    page.click('.research details summary')
    params = page.locator('.research input').all()
    for field, value in zip(params, ('90', '6', '-1'), strict=True):
        field.fill(value)
    action('extra').click()
    assert page.locator('meter').count() == 3
    params[-1].fill('14')
    action('extra').click()
    locked()
    action('extra').click()
    assert page.locator('meter').count() == 4
    action('check').click()
    with page.expect_download() as csv:
        action('csv').click()
    values = csv.value.path().read_text().splitlines()
    assert values == ['S,r,t,R', '120,8,20,0', '120,5,20,20', '120,0,20,120', '90,6,14,6']
    advance()
    locked()
    fill()
    page.locator('button.option').first.click()
    action('check').click()
    locked()
    action('undo').click()
    page.evaluate(ROUTE, {'start': 4, 'stop': 5})
    locked()
    fill()
    action('build').click()
    with page.expect_download() as md:
        action('markdown').click()
    text = md.value.path().read_text()
    assert '90,6,14,6' in text and 'Claude' in text and 'return max' in text
    assert '# MyResearchLab' in text and '    Note <script>' in text
    assert not page.evaluate('window.injected')
    assert page.locator('#run script').count() == 0
    advance()
    assert not page.locator('#next').count()
    assert page.evaluate('spec.lang') == lang


def run(browser, folder, lang, output):
    editor = browser.new_page()
    errors = []
    editor.on("pageerror", lambda e: errors.append(str(e)))
    editor.goto(APP + '?course=research&lang=' + lang)
    editor.set_default_timeout(5000)
    assert editor.locator('.lessonCard').count() == 6
    editor.click('#' + ('uk' if lang == 'en' else 'en'))
    assert editor.evaluate('course.lang') != lang
    editor.click('#' + lang)
    assert editor.evaluate(REJECT) == ''
    assert not editor.evaluate('redTeam(course).blocks')
    project = editor.evaluate('course')
    assert [l['code'] for l in project['lessons']] == ['T6', 'W5', 'T7', 'E5', 'T8', 'K5']
    assert project['lang'] == lang
    response = editor.evaluate("courseOutput(course,'html')")
    path = folder / 'course.html'
    path.write_text(response, encoding='utf-8')
    zpath = folder / 'course.zip'
    zpath.write_bytes(base64.b64decode(editor.evaluate(PACK)))
    with zipfile.ZipFile(zpath) as z:
        assert not z.testzip()
        z.extractall(folder)
    schema = etree.XMLSchema(etree.parse(str(folder / 'adlcp_rootv1p2.xsd')))
    schema.assertValid(etree.parse(str(folder / 'imsmanifest.xml')))
    editor.close()
    web = browser.new_page(viewport={'width': 360, 'height': 780})
    web.set_default_timeout(5000)
    web.on("pageerror", lambda e: errors.append(str(e)))
    remote = []
    web.on("request", lambda req: remote.append(req.url) if req.url.startswith('http') else None)
    web.goto(path.as_uri())
    exercise(web, lang)
    assert not remote, remote
    web.close()
    for saved in [False, True]:
        sco = browser.new_page()
        sco.on("pageerror", lambda e: errors.append(str(e)))
        sco.add_init_script(MOCK + (';window.db=' + json.dumps(state) + ";db['cmi.core.entry']='resume'" if saved else ''))
        sco.goto((folder / 'index.html').as_uri())
        sco.evaluate(ROUTE, {'start': 3} if saved else {'stop': 3})
        sco.click('#exit')
        state = sco.evaluate('db')
        assert 'TEST_NOTE' not in state['cmi.suspend_data']
        assert 'cmi.core.score.raw' not in state
        if not saved:
            assert state['cmi.core.exit'] == 'suspend'
            assert json.loads(state['cmi.suspend_data'])['s']['n'] == 3
        else:
            assert state['cmi.core.lesson_status'] == 'completed'
        sco.close()
    assert not errors, errors
    if output:
        output.mkdir(parents=True, exist_ok=True)
        base = output / ('ContentCreator-Research-Labs-' + lang.upper())
        base.with_suffix('.html').write_bytes(path.read_bytes())
        base.with_suffix('.json').write_text(json.dumps(project, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        (output / (base.name+'-SCORM12.zip')).write_bytes(zpath.read_bytes())
    print(lang, 'six labs, invalid data, retries, CSV, Markdown, offline, 360px, XSD and LMS resume OK')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
        browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None, args=['--disable-gpu'])
        for language in ('uk', 'en'):
            run(browser, Path(tmp), language, args.output)
        browser.close()
