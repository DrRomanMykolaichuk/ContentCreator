import json, os, sys
from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright
from lxml import etree
root=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(root/'tools'))
from check_site import MOCK
ids=['discussionpoll','peerreview','teamcase','knowledgegroup']
def a(pg,k): return pg.locator('[data-do="'+k+'"]')
def flow(pg,key):
    def act(*seq):
        for name in seq: a(pg,name).click()
    def fill(k,value): pg.locator('#group-'+k).fill(value)
    if key=='discussionpoll':
        assert a(pg,'poll-first').is_disabled()
        act('vote-onekeep','poll-first','vote-tworaise')
        assert a(pg,'poll-finish').is_disabled()
        fill('reason','<img src=x> 92/100')
        assert pg.locator('#group-reason').evaluate('(e)=>e===document.activeElement')
        act('poll-finish')
        assert '<img src=x>' in pg.locator('#group-card').input_value()
        assert pg.locator('.activity img').count()==0
        assert '→' in pg.locator('#group-card').input_value()
    if key=='peerreview':
        act('review-claimno','review-capno','review-check')
        assert pg.locator('.warn').count()==1
        act('review-claimyes','review-check')
        fill('comment','E is beyond cap')
        assert a(pg,'review-finish').is_disabled()
        fill('revision','Recommend D at the cap.')
        act('review-finish')
        assert 'Recommend D' in pg.locator('#group-card').input_value()
    if key=='teamcase':
        act('case-rolerisk')
        assert pg.locator('details li').count()==2
        fill('evidence','Only 299 ms remain.')
        assert a(pg,'case-finish').is_disabled()
        fill('proposal','B if cap drops')
        act('case-finish')
        assert 'B if cap drops' in pg.locator('#group-card').input_value()
    if key=='knowledgegroup':
        act('map-edgewrong','map-evidenceD','map-check')
        assert pg.locator('.warn').count()==1
        act('map-edgefeasible','map-evidenceB','map-check')
        assert pg.locator('.warn').count()==1
        act('map-evidenceD','map-check')
        assert a(pg,'map-finish').is_disabled()
        fill('log','D now excluded. B feasible.')
        act('map-finish')
        assert 'D now excluded.' in pg.locator('#group-card').input_value()
    assert '/100' not in pg.locator('.finish').inner_text()
    assert pg.evaluate('document.documentElement.scrollWidth<=innerWidth')
with sync_playwright() as p, TemporaryDirectory() as tmp:
    b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or '/tmp/chromium')
    for lang in ('uk','en'):
        for key in ids:
            page=b.new_page(viewport={'width':320,'height':900})
            errors=[]; page.on('pageerror',lambda e: errors.append(str(e)))
            page.goto((root/'index.html').as_uri()+'?lang='+lang+'#'+key)
            assets=page.evaluate('([k,l])=>{const n=ids.indexOf(k);return {html:exported(n,l),scorm:pack(n,l),skill:Object.keys(skillFiles(n))}}',[key,lang])
            assert any(v.startswith('create-'+key+'/SKILL') for v in assets['skill'])
            flow(page,key); assert not errors,errors;page.close()
            folder=Path(tmp)/(lang+key); folder.mkdir()
            html=folder/'offline.html';html.write_text(assets['html'])
            page=b.new_page(viewport={'width':320,'height':900});page.goto(html.as_uri());flow(page,key);page.close()
            for n,v in assets['scorm'].items():(folder/n).write_text(v)
            etree.XMLSchema(etree.parse(str(folder/'adlcp_rootv1p2.xsd'))).assertValid(etree.parse(str(folder/'imsmanifest.xml')))
            page=b.new_page(viewport={'width':320,'height':900})
            addr=(folder/'index.html').as_uri()
            page.add_init_script(MOCK.replace('STATE','{}'));page.goto(addr)
            if key=='teamcase':
                a(page,'case-rolequality').click();page.locator('#group-evidence').fill('90')
                page.click('#exit'); state=page.evaluate('db');page.close()
                state['cmi.core.entry']='resume'
                page=b.new_page(viewport={'width':320,'height':900})
                page.add_init_script(MOCK.replace('STATE',json.dumps(state)));page.goto(addr)
                assert page.locator('#group-evidence').input_value()=='90'
                page.locator('#group-proposal').fill('Check E vs D');a(page,'case-finish').click()
            else: flow(page,key)
            assert page.evaluate("db['cmi.core.lesson_status']")=='completed'
            assert not page.evaluate("db['cmi.core.score.raw']")
            page.close()
            print(lang,key,'site, offline, mock SCORM and manifest passed',flush=True)
    neutral=b.new_page(viewport={'width':320,'height':900})
    base=(root/'index.html').as_uri()+'?lang=en#'
    neutral.goto(base+'discussionpoll')
    for name in ('vote-onekeep','poll-first','vote-twokeep'): a(neutral,name).click()
    neutral.locator('#group-reason').fill('Evidence supports keeping the cap')
    a(neutral,'poll-finish').click()
    lines=neutral.locator('#group-card').input_value().splitlines()
    assert lines[1]=='Keep the cap → Keep the cap'
    neutral.close()
    third=b.new_page(viewport={'width':320,'height':900})
    third.goto(base+'teamcase')
    a(third,'case-rolecapacity').click()
    third.locator('#group-evidence').fill('The service caps latency.')
    third.locator('#group-proposal').fill('Keep D unless the cap drops.')
    a(third,'case-finish').click()
    assert 'Service engineer' in third.locator('#group-card').input_value()
    third.close()
    print('Unchanged vote and third team role passed',flush=True)
    b.close()
