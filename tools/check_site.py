"""Browser smoke tests for the bilingual site and actual client-generated downloads.
Run after build_site.py. Needs Playwright with Chromium, PyYAML and lxml.
"""
import json
import os
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import yaml
from lxml import etree
from playwright.sync_api import sync_playwright

BASE = (Path(__file__).resolve().parents[1] / "index.html").as_uri()
IDS = "lecture infographic quiz trainer simulation game".split()
MOCK = """
window.db=Object.assign({'cmi.core.entry':'ab-initio','cmi.core.lesson_status':'not attempted',
 'cmi.core.lesson_mode':'normal'},STATE);
window.calls=[];
window.API={LMSInitialize:()=>{calls.push('init');return 'true'},LMSGetValue:k=>db[k]||'',
 LMSGetLastError:()=> '0',LMSSetValue:(k,v)=>{if(typeof v!=='string')return 'false';db[k]=v;return 'true'},
 LMSCommit:()=>{calls.push('commit');return 'true'},LMSFinish:()=>{calls.push('end');return 'true'}};
"""


def click(pg, name):
    pg.locator(f'[data-do="{name}"]').first.click()


def slide(pg, name, val):
    pg.locator('#'+name).evaluate("(el,v)=>{el.value=v;el.dispatchEvent(new Event('input',{bubbles:true}))}",str(val))


def exercise(pg, key):
    def act(name):
        click(pg, name)
    if key == 'lecture':
        for i in [1,1,2]:
            act('pick'+str(i))
            act('next')
    elif key == 'infographic':
        for k in 'BCDE':
            pg.locator(f'button[data-do=point{k}]').click()
        act('end')
    elif key == 'quiz':
        for k in '23131':
            act('pick'+k)
            if pg.locator('[data-do=fix0]').count():
                act('fix0')
            act('next')
    elif key == 'trainer':
        act('selP')
        act('check')
        assert pg.locator('.warn').count()
        act('selP')
        for stage in ['KLM','LM','M']:
            for k in stage:
                act('sel'+k)
            act('check')
    elif key == 'simulation':
        slide(pg,'floor',92)
        for ms in [290,300]:
            slide(pg,'ms',ms)
            act('log')
        act('end')
    else:
        for k in 'BBBD':
            act('select'+k)
            act('play')
        assert '344' in pg.locator('.metrics').inner_text()
    assert pg.locator('.finish').is_visible(), key
    assert pg.evaluate('document.body.scrollWidth<=innerWidth'), key


def tests(tmp, browser):
    errors = []
    def page(width=1100, data=None):
        pg=browser.new_page(viewport={'width':width,'height':890})
        pg.set_default_timeout(2300)
        pg.on("pageerror", lambda error:errors.append(str(error)))
        if data is not None:
            pg.add_init_script(MOCK.replace("STATE",json.dumps(data)))
        return pg
    for lang in ('uk','en'):
        pg=page(360 if lang=='uk' else 1280)
        prefix=BASE+'?lang='+lang
        pg.goto(prefix)
        assert pg.locator('.card').count()==6
        slide(pg,'limit',420)
        assert pg.locator('.livebadge').inner_text().startswith('E')
        for dest in ['#catalog','#create','#about','#formats']:
            pg.goto(prefix+dest)
            pg.wait_for_function('()=>document.documentElement.lang===new URL(location).searchParams.get("lang")')
            assert pg.evaluate('document.body.scrollWidth<=innerWidth'), dest
            if dest=='#catalog':
                assert pg.locator('#groups li').count()==60
                pg.select_option('#only','demo')
                assert pg.locator('#groups li').count()==6
            if dest=='#create':
                pg.fill('#topic','Example topic')
                pg.select_option('#format','5')
                pg.wait_for_url('**#create/game')
                assert 'Example topic' in pg.input_value('#prompt')
        for key in IDS:
            pg.goto(prefix+'#'+key)
            pg.wait_for_selector('#run h2')
            assert pg.evaluate('document.body.scrollWidth<=innerWidth'),key
            files={}
            for kind in ['html','scorm','skill']:
                with pg.expect_download() as dl:
                    pg.click(f'[data-file={kind}]')
                obj=dl.value
                path=tmp/obj.suggested_filename
                obj.save_as(path)
                files[kind]=path
            directory=tmp/(key+'-'+lang)
            with ZipFile(files['scorm']) as z:
                assert not z.testzip()
                z.extractall(directory)
                assert 'imsmanifest.xml' in z.namelist()
                schema=etree.XMLSchema(etree.parse(str(directory/'adlcp_rootv1p2.xsd')))
                schema.assertValid(etree.parse(str(directory/'imsmanifest.xml')))
            with ZipFile(files['skill']) as z:
                assert not z.testzip()
                folder='create-'+key+'/'
                meta=yaml.safe_load(z.read(folder+'SKILL.md').decode().split('---')[1])
                assert meta['name']=='create-'+key and meta['description']
                assert z.read(folder+'assets/index.html')==files['html'].read_bytes()
                assert z.read(folder+'assets/scorm/index.html')==(directory/'index.html').read_bytes()
            exercise(pg,key)
            offline=page(390)
            offline.goto(files['html'].as_uri())
            exercise(offline,key)
            click(offline,'reset')
            assert not offline.locator('.finish').count()
            offline.close()
            sco=page(880,{})
            sco_url=(directory/'index.html').as_uri()
            sco.goto(sco_url)
            assert sco.evaluate("db['cmi.core.lesson_status']")=='incomplete',key
            exercise(sco,key)
            sco.click('#exit')
            db=sco.evaluate('db')
            assert sco.evaluate('calls.at(-1)')=='end'
            assert db['cmi.core.lesson_status']==('passed' if key=='quiz' else 'completed'), db
            if key=='quiz':
                assert db['cmi.core.score.raw']=='100'
            assert len(db['cmi.suspend_data'])<4096
            assert re.match(r'^\d{4}:\d\d:\d\d\.\d\d$',db['cmi.core.session_time'])
            sco.close()
            print(lang,key,'HTML + SCORM + skill OK',flush=True)
        pg.goto(prefix+'#formats')
        pg.wait_for_selector('.done')
        assert pg.locator('.done').count()==6
        pg.close()
    pg=page(320)
    for dest in ['',*IDS,'catalog','create','about']:
        pg.goto(BASE+'#'+dest)
        pg.wait_for_timeout(60)
        assert pg.evaluate("document.body.scrollWidth<=innerWidth"),dest
    pg.close()
    pg=page(840,{})
    url=(tmp/'quiz-uk'/'index.html').as_uri()
    pg.goto(url)
    click(pg,'pick1')
    pg.click('#exit')
    db=pg.evaluate('db')
    assert db['cmi.core.exit']=='suspend'
    pg.close()
    db['cmi.core.entry']='resume'
    pg=page(840,db)
    pg.goto(url)
    assert pg.locator('[data-do=fix0]').count()
    click(pg,'fix0')
    click(pg,'next')
    for k in '1222':
        click(pg,'pick'+k)
        if pg.locator('[data-do=fix0]').count():
            click(pg,'fix0')
        click(pg,'next')
    assert pg.evaluate("db['cmi.core.lesson_status']")=='failed'
    pg.close()
    assert not errors,errors
    print('Small screen, quiz resume and failure checks OK')


if __name__ == '__main__':
    with TemporaryDirectory() as tmp, sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None)
        tests(Path(tmp),browser)
        browser.close()
