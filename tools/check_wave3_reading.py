import json, os, sys
from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright
from lxml import etree
root=Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path.cwd()
sys.path.insert(0,str(root/'tools'))
from check_site import MOCK
base=(root/'index.html').as_uri()
keys=['slidedeck','explaineranimation','interactiveslides','interactivebook']
def a(pg,k): return pg.locator('[data-do="'+k+'"]')
def flow(pg,k):
    def act(*actions):
        for action in actions: a(pg,action).click()
    if k=='slidedeck':
        act('deck-next'); assert pg.locator('tbody tr').count()==2
        act('deck-back','deck-next','deck-next'); assert pg.locator('tr.marked').count()==4
        act('deck-next'); assert 'D: 92/100, 300 ' in pg.locator('blockquote').inner_text()
        act('deck-finish')
    if k=='explaineranimation':
        assert pg.evaluate('document.getAnimations().length')==0
        pg.emulate_media(reduced_motion='reduce')
        act('motion-play'); assert pg.evaluate('document.getAnimations().length')==0
        pg.emulate_media(reduced_motion='no-preference')
        act('motion-play'); assert pg.evaluate('document.getAnimations().length==5')
        act('motion-next'); assert 'E ×' in pg.locator('svg.plot').text_content()
        act('motion-next'); assert 'D ★' in pg.locator('svg.plot').text_content()
        assert 'D: 300' in pg.locator('details li').nth(3).text_content()
        act('motion-finish')
    if k=='interactiveslides':
        assert a(pg,'islides-record').is_disabled() and pg.locator('.notice').count()==0
        act('slide-modelE','islides-record'); assert 'E.' in pg.locator('.notice').inner_text() and 'D.' in pg.locator('.notice').inner_text()
        act('islides-next','slide-modelB','islides-record','islides-next')
        assert 'E;' in pg.locator('.activity ol').inner_text()
        act('islides-finish')
    if k=='interactivebook':
        act('book-chapter2','book-modelD','book-check'); assert pg.locator('.warn').count()==1
        act('book-modelB','book-check'); assert a(pg,'book-finish').is_disabled()
        act('book-chapter1','book-save','book-chapter0','book-return')
        assert 'D.' in pg.locator('article').inner_text()
        act('book-finish')
    assert pg.locator('.finish').count()==1 and '/100' not in pg.locator('.finish').inner_text()
    assert pg.evaluate('document.documentElement.scrollWidth<=innerWidth'),(k,pg.url)
with sync_playwright() as p, TemporaryDirectory() as tmp:
    b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or '/tmp/chromium')
    for l in ('uk','en'):
        for k in keys:
            s=b.new_page(viewport={'width':320,'height':890})
            s.goto(base+'?lang='+l+'#'+k)
            outputs=s.evaluate('([key,lang])=>{const n=ids.indexOf(key);return {html:exported(n,lang),scorm:pack(n,lang),skill:Object.keys(skillFiles(n))}}',[k,l])
            assert any(x.startswith('create-'+k+'/SKILL') for x in outputs['skill'])
            flow(s,k);s.close()
            name=Path(tmp)/(k+l); name.mkdir()
            html=name/'offline.html';html.write_text(outputs['html'])
            stand=b.new_page();stand.goto(html.as_uri());flow(stand,k);stand.close()
            for n, data in outputs['scorm'].items(): (name/n).write_text(data)
            etree.XMLSchema(etree.parse(str(name/'adlcp_rootv1p2.xsd'))).assertValid(etree.parse(str(name/'imsmanifest.xml')))
            sc=b.new_page();sc.add_init_script(MOCK.replace('STATE','{}'));sc.goto((name/'index.html').as_uri())
            if k=='interactivebook':
                a(sc,'book-chapter1').click();a(sc,'book-save').click();a(sc,'book-chapter0').click();sc.click('#exit')
                state=sc.evaluate('db');sc.close();state['cmi.core.entry']='resume'
                sc=b.new_page();sc.add_init_script(MOCK.replace('STATE',json.dumps(state)));sc.goto((name/'index.html').as_uri())
                a(sc,'book-return').click();assert 'D.' in sc.locator('article').inner_text()
                a(sc,'book-chapter0').click()
                # The focused flow's incomplete-chapters fixture assumes chapter 2 was not yet visited.
                a(sc,'book-chapter2').click();a(sc,'book-modelB').click();a(sc,'book-check').click();a(sc,'book-finish').click()
            else: flow(sc,k)
            assert sc.evaluate("db['cmi.core.lesson_status']")=='completed' and not sc.evaluate("db['cmi.core.score.raw']")
            sc.close();print(l,k,'site/offline/mock SCO/manifest/skill OK',flush=True)
    b.close()
