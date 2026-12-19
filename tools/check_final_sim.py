"""Focused ContentCreator T3/T4/E3 controls and an independent transition oracle."""
from itertools import permutations
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from playwright.sync_api import sync_playwright

BASE = os.environ.get('CC_URL', Path('index.html').resolve().as_uri())
CH = os.environ.get('CHROMIUM_PATH') or None

def hit(page, *keys):
    for k in keys:
        page.locator('[data-do="'+k+'"]').click()

def state(page, name):
    return page.evaluate('(name) => session[name]', name)

def run(browser, lang, width):
    page=browser.new_page(viewport={'width':width,'height':800})
    errors=[]
    counter=0
    page.on('pageerror', lambda e: errors.append(str(e)))
    def go(name):
        nonlocal counter
        counter+=1
        sep='&' if '?' in BASE else '?'
        page.goto(f'{BASE}{sep}lang={lang}&case={counter}#{name}')
        page.locator('#run h2').wait_for()
        assert page.evaluate('document.body.scrollWidth<=innerWidth'),(lang,name,width)
    go('interfacesimulator')
    assert page.locator('[data-do=ipublish]').count()==0
    hit(page,'icap300','isave','imodelD','ivalidate')
    assert state(page,'interfacesimulator')['bad']=='cap'
    assert page.locator('[data-do=ipublish]').count()==0
    hit(page,'iedit','icap299','isave','imodelD','ivalidate')
    assert state(page,'interfacesimulator')['bad']=='model'
    hit(page,'imodelB','ivalidate','ipublish')
    assert state(page,'interfacesimulator')['done'] and state(page,'interfacesimulator')['score'] is None

    for order in permutations(['filter','rank','choose']):
        go('blockbuilder')
        assert page.locator('[data-do=btest]').is_disabled()
        hit(page,*['block'+x for x in order],'btest')
        observed=state(page,'blockbuilder')
        if order==('filter','rank','choose'):
            assert observed['preview'] and observed['output']==['D','B']
            hit(page,'bfinish')
            assert state(page,'blockbuilder')['done']
        else:
            assert observed['bad'] and not observed['preview']
            assert page.locator('[data-do=bfinish]').count()==0
            hit(page,'bundo')
            assert len(state(page,'blockbuilder')['program'])==2
            assert page.locator('[data-do=btest]').is_disabled()

    go('dynamics')
    page.locator('[data-do=dpredictsteady]').focus()
    page.keyboard.press('Enter')
    assert state(page,'dynamics')['pred']=='steady'
    hit(page,*['dstep']*4)
    assert page.locator('[data-do=dstep]').is_disabled()
    assert page.locator('[data-do=dcheck]').count()==0
    hit(page,'dpolicyresponsive',*['dstep']*4)
    obs=state(page,'dynamics')
    assert obs['logs']=={
      'steady':[[1,5,2,3],[2,0,2,1],[3,5,2,4],[4,0,2,2]],
      'responsive':[[1,5,4,1],[2,0,1,0],[3,5,4,1],[4,0,1,0]]
    }
    hit(page,'djudgesteady','dcheck')
    assert not state(page,'dynamics')['done'] and state(page,'dynamics')['bad']
    hit(page,'djudgeresponsive','dcheck')
    assert state(page,'dynamics')['done'] and page.locator('#run table').count()==2
    assert not errors,errors
    page.close()

def check_exports(browser):
    paths={
      'interfacesimulator':'icap299 isave imodelB ivalidate ipublish',
      'blockbuilder':'blockfilter blockrank blockchoose btest bfinish',
      'dynamics':'dpredictsteady dstep dstep dstep dstep dpolicyresponsive dstep dstep dstep dstep djudgeresponsive dcheck',
    }
    mock="""window.db={};window.API={LMSInitialize:()=>'true',LMSFinish:()=>'true',
    LMSCommit:()=>'true',LMSGetLastError:()=>'0',LMSGetValue:k=>db[k]||'',
    LMSSetValue:(k,v)=>{db[k]=v;return 'true'}};"""
    with TemporaryDirectory() as temp:
        tmp=Path(temp)
        original=browser.new_page(accept_downloads=True)
        for lang in ('uk','en'):
            for name, path in paths.items():
                original.goto(BASE+'?lang='+lang+'#'+name)
                html=original.evaluate("n=>exported(ids.indexOf(n), lang)",name)
                local=tmp/f'{name}-{lang}.html'
                local.write_text(html,encoding='utf-8')
                with original.expect_download() as result:
                    original.locator('[data-file=scorm]').click()
                folder=tmp/f'{name}-{lang}'
                with ZipFile(result.value.path()) as z:
                    assert z.testzip() is None
                    z.extractall(folder)
                for file, sco in [(local,False),(folder/'index.html',True)]:
                    page=browser.new_page()
                    if sco: page.add_init_script(mock)
                    page.goto(file.as_uri())
                    hit(page,*path.split())
                    assert page.locator('#run .finish').count()==1, (name,lang,sco)
                    if sco:
                        assert page.evaluate("db['cmi.core.lesson_status']")=='completed'
                        assert page.evaluate("db['cmi.core.score.raw']") is None
                    page.close()
        original.close()


if __name__=='__main__':
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=CH)
        run(browser,'uk',320)
        run(browser,'en',1280)
        check_exports(browser)
        browser.close()
    print('Standalone and SCORM API completion: 12 bilingual routes.')
    print('T3 wrong cap and choice block publish; T4 all six permutations and undo; E3 independently solved eight steps and wrong verdict; UK/EN Chromium.')
