"""Run browser, export and authoring checks against a trusted local build or a pinned HTML copy."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import yaml
from lxml import etree
from playwright.sync_api import sync_playwright

from build_site import build

ROOT = Path(__file__).resolve().parents[1]
BASE = os.environ.get("CC_URL", (ROOT / "index.html").as_uri())
IDS = "lecture infographic quiz trainer simulation game explorer sequence spot numeric branch explain transfer glossary matching calculation dialogue stochastic quest conceptmap checklist multiple blanks adaptive allocation lab reflection article pipeline single scenario procedure handbook staticgraphic comparison timeline longread slidedeck audiolecture videolecture explaineranimation interactiveslides interactivevideo interactivebook hotspotmap prerequisitegraph layeredmap yawpanorama shortresponse questionnaire interfacesimulator blockbuilder dynamics matchingpairsgame logicpuzzle projectworktemplate discussionpoll peerreview teamcase knowledgegroup".split()
MOCK = """
window.db=Object.assign({'cmi.core.entry':'ab-initio','cmi.core.lesson_status':'not attempted',
 'cmi.core.lesson_mode':'normal'},STATE);
window.calls=[];
window.API={LMSInitialize:()=>{calls.push('init');return 'true'},LMSGetValue:k=>db[k]||'',
 LMSGetLastError:()=> '0',LMSSetValue:(k,v)=>{if(typeof v!=='string')return 'false';db[k]=v;return 'true'},
 LMSCommit:()=>{calls.push('commit');return 'true'},LMSFinish:()=>{calls.push('end');return 'true'}};
"""
PATHS = {
    # Final rollout paths
    'hotspotmap': 'stationA stationB stationC stationD stationE hotspot-finish',
    'prerequisitegraph': 'vertexlimit vertexmetrics vertexscreen vertexrank vertexmemo predmetrics predscreen pred-check graph-finish',
    'layeredmap': 'layerquality mappinD map-zoomin map-finish',
    'yawpanorama': 'yaw-stationA yaw-inspect yaw-stationB yaw-inspect yaw-stationC yaw-inspect yaw-stationD yaw-inspect yaw-stationE yaw-inspect yaw-finish',
    'shortresponse': 'typed-response=PARETO-DOMINANCE typed-check',
    'questionnaire': 'survey0-clear survey-finish',
    'interfacesimulator': 'icap299 isave imodelB ivalidate ipublish',
    'blockbuilder': 'blockfilter blockrank blockchoose btest bfinish',
    'dynamics': 'dpredictsteady dstep dstep dstep dstep dpolicyresponsive dstep dstep dstep dstep djudgeresponsive dcheck',
    'matchingpairsgame': 'pair-card0 pair-card3 pair-reason1 pair-card7 pair-card6 pair-reason0 pair-card1 pair-card2 pair-reason1 pair-card5 pair-card4 pair-reason0 pair-finish',
    'logicpuzzle': 'logic-slot0=B logic-slot1=R logic-slot2=C logic-check',
    'projectworktemplate': 'project-goal=sample project-evidence=sample project-criteria=sample project-handoff=sample project-finish',
    'discussionpoll': 'vote-onekeep poll-first vote-tworaise group-reason=sample poll-finish',
    'peerreview': 'review-claimyes review-capno review-check group-comment=sample group-revision=sample review-finish',
    'teamcase': 'case-rolequality group-evidence=sample group-proposal=sample case-finish',
    'knowledgegroup': 'map-edgefeasible map-evidenceD map-check group-log=sample map-finish',

 'slidedeck': 'deck-next deck-next deck-next deck-finish',
 'audiolecture': 'audio-finish',
 'videolecture': 'video-finish',
 'explaineranimation': 'motion-next motion-next motion-finish',
 'interactiveslides': 'slide-modelD islides-record islides-next slide-modelB islides-record islides-next islides-finish',
 'interactivevideo': 'p4-text media-predictB p4-reveal media-transferB media-transferD media-transfernone',
 'interactivebook': 'book-chapter1 book-chapter2 book-modelB book-check book-finish',

 'procedure':'procedure-next procedure-next procedure-finish',
 'handbook':'chapter2 chapter1 handbook-finish',
 'staticgraphic':'graphic-finish',
 'comparison':'comparison-finish',
 'timeline':'timeline-finish',
 'longread':'predictionD long-reveal transferB long-check',
 'article':'read applyA',
 'pipeline':'stage1 inspect',
 'single':'choiceD submit',
 'scenario':'modelB reason0 send',
 'checklist':'rule0 rule1 rule2 chooseB',
 'multiple':'selectD selectB check',
 'blanks':'fill0C fill160 fill24 check',
 'adaptive':'startE fixD againB',
 'allocation':'aB bB check',
 'lab':'predict2 cap299 floor84 record cap300 record result1',
 'reflection':'chooseD entry=sample save entry=sample save entry=sample save',
 'glossary':'term0 related answer1',
 'matching':'pair0D pair1A pair2E pair3B check',
 'calculation':'utility=69,6 check utility=68 check selectB',
 'dialogue':'ask0 ask1 ask2 choiceB propose',
 'stochastic':'predB run size200 run seed43 run risk=25 check',
 'quest':'gate300 gateD gateB',
 'conceptmap':'from0 rel0 to1 add from1 rel1 to3 add from2 rel2 to3 add check',
 'lecture': 'pick1 next pick1 next pick1 next pick3 next pick4 next',
 'infographic': 'whyB check pointA pointB pointC pointD pointE end',
 'quiz': 'pick2 next pick3 next pick1 next pick3 next pick1 next',
 'trainer': 'selP check selP selK selL selM check selL selM check selM check',
 'simulation': 'pred300 ms=290 log ms=300 log apply420',
 'game': 'selectB play selectB play selectB play selectD play end',
 'explorer': 'filter300 markA sortscore markB markD check',
 'sequence': 'add0 add1 add2 add3 add4 check',
 'spot': 'line1 fixB',
 'numeric': 'value=15,0 check',
 'branch': 'startE chooseA end',
 'explain': 'reply=sample review criterion0 criterion1 criterion2 end'
}
SAMPLE = 'D @ 300, B @ 299. <b>300 > 299</b> & 180 ≤ 299.'


def exam_actions(page, wrong=False):
    """Solve from visible rows, including dominance witnesses, independently of JS keys."""
    rows = page.locator('#run tbody tr').evaluate_all('(rs)=>rs.map(r=>[...r.cells].map(c=>c.textContent))')
    data = {k:(int(x), int(y)) for k,x,y in rows}
    dom = {k:[j for j,(u,v) in data.items() if u<=x and v>=y and (u,v)!=(x,y)]
           for k,(x,y) in data.items()}
    acts = ['keep'+k for k in data if not dom[k]]
    for k, winners in dom.items():
        if winners:
            j=winners[0]
            a,b=data[k],data[j]
            relation='time' if a[1]==b[1] else 'quality' if a[0]==b[0] else 'both'
            acts += ['by'+k+j,'basis'+k+relation]
    limits=[int(re.search(r'\d+',line).group()) for line in page.locator('#run h3+p').all_inner_texts()[-2:]]
    for field,cap in zip(('high','low'),limits):
        acts.append(field+max((y,-x,k) for k,(x,y) in data.items() if x<=cap)[2])
    return acts+['reasonfast' if wrong else 'reasonlimit','submit']


def apply(pg, actions):
    for action in actions:
        if '=' in action:
            name,val=action.split('=')
            pg.locator('#'+name).evaluate("""(e,value)=>{e.value=value;
              e.dispatchEvent(new Event('input',{bubbles:true}))}""",SAMPLE if val=='sample' else val)
        else:
            pg.evaluate("""a=>{
              const btn=document.querySelector('button[data-do="'+a+'"]')
              if(!btn||btn.disabled)throw Error('Unavailable '+a+' '+document.getElementById('run').innerText)
              btn.focus();btn.click()
            }""", action)


def run_test(tmp, browser):
    errors=[]
    def page(width=1100, state=None):
        pg=browser.new_page(viewport={'width':width,'height':890},offline=BASE.startswith('file:'))
        pg.set_default_timeout(4800)
        pg.on('pageerror',lambda e:errors.append(str(e)))
        if state is not None:
            pg.add_init_script(MOCK.replace('STATE',json.dumps(state)))
        return pg
    def verify(pg, key):
        assert pg.locator('.finish').count()==1,(key,pg.inner_text('#run'))
        assert pg.evaluate("document.body.scrollWidth<=innerWidth"),key
        assert 'undefined' not in pg.inner_text('#run')
        if key in ('quiz','transfer'):
            assert '100/100' in pg.inner_text('.finish')
        if key=='game':
            assert '344' in pg.inner_text('.metrics')
        if key=='explain':
            assert pg.inner_text('blockquote')==SAMPLE
    def get_file(pg,sel):
        with pg.expect_download() as dl:
            pg.locator('[data-file='+sel+']').click()
        obj=dl.value
        path=tmp/obj.suggested_filename
        obj.save_as(path)
        return path
    def go(pg,url,key):
        pg.goto(url+'#'+key)
        pg.wait_for_function("k=>document.querySelector('#run') && document.querySelector('.pagehead h1').textContent===tr(names[ids.indexOf(k)])",arg=key)
        assert pg.evaluate("document.body.scrollWidth<=innerWidth"), key
    for lang in ['uk','en']:
        pg=page(320 if lang=='uk' else 1280)
        base=BASE+('?lang=' if '?' not in BASE else '&lang=')+lang
        pg.goto(base)
        assert pg.evaluate("ids")==IDS
        wanted = {item["id"] for group in json.loads((ROOT / "catalog/content-types.json").read_text())["classes"] for family in group["families"] for item in family["types"]}
        studio = json.loads((ROOT / 'studio/web/items.json').read_text(encoding='utf-8'))
        assert len(wanted) == 67 and {row['code'] for row in studio} == wanted
        assert set(pg.evaluate("codes")) == wanted - {row["code"] for row in studio if "profile" in row}
        assert pg.evaluate("codes.length===new Set(codes).size && ids.length===new Set(ids).size")
        assert pg.locator('.card').count()==len(IDS)
        apply(pg,['limit=420'])
        assert pg.inner_text('.livebadge').startswith('E')
        assert pg.evaluate("paths.flat().length===ids.length && new Set(paths.flat()).size===ids.length && !paths.flat().includes(-1)")
        for n,count in [(1,21),(2,18),(3,9),(4,12),(0,len(IDS))]:
            pg.locator(f'[data-track="{n}"]').click()
            assert pg.locator('.card:visible').count()==count
        pg.goto(base+'#catalog')
        pg.wait_for_selector('#groups li')
        expected = len(IDS) if BASE.startswith('file:') else len(wanted)
        assert pg.locator('#groups li').count()==expected
        pg.select_option('#only','demo')
        assert pg.locator('#groups li').count()==expected
        pg.goto(base+'#about')
        pg.wait_for_selector('.activity ol')
        assert pg.evaluate("document.body.scrollWidth<=innerWidth")
        pg.goto(base+'#create')
        pg.fill('#topic','New topic')
        pg.fill('#time','-7')
        assert pg.is_disabled('#copy') and not pg.input_value('#prompt')
        pg.fill('#time','7')
        pg.select_option('#format','5')
        pg.wait_for_url('**#create/game')
        assert 'New topic' in pg.input_value('#prompt')
        if lang=='uk':
            skills=tmp/'skills'
            with ZipFile(get_file(pg,'all')) as z:
                assert not z.testzip()
                assert len([k for k in z.namelist() if k.endswith('/SKILL.md')])==len(IDS)
                z.extractall(skills)
        for key in IDS:
            go(pg,base,key)
            files={typ:get_file(pg,typ) for typ in ('html','scorm','skill')}
            directory=tmp/(key+'-'+lang)
            with ZipFile(files['scorm']) as z:
                assert not z.testzip()
                z.extractall(directory)
                schema=etree.XMLSchema(etree.parse(str(directory/'adlcp_rootv1p2.xsd')))
                schema.assertValid(etree.parse(str(directory/'imsmanifest.xml')))
            folder='create-'+key
            src=skills/folder
            with ZipFile(files['skill']) as z:
                assert not z.testzip()
                meta=yaml.safe_load(z.read(folder+'/SKILL.md').decode().split('---')[1])
                assert meta['name']==folder and meta['description']
                assert all(z.read(n)==(skills/n).read_bytes() for n in z.namelist())
            if lang=='uk':
                subprocess.run(['node','scripts/build.cjs'],cwd=src,check=True,
                               env=dict(os.environ,PYTHON=sys.executable),stdout=subprocess.PIPE)
            assert files['html'].read_bytes()==(src/'examples'/lang/'index.html').read_bytes()==(src/'dist'/f'{key}-{lang}.html').read_bytes()
            with ZipFile(src/'dist'/f'{key}-{lang}-SCORM12.zip') as z:
                for name in z.namelist():
                    assert (directory/name).read_bytes()==z.read(name)==(src/'examples'/lang/'scorm'/name).read_bytes()
            for mode in ('site','html','scorm'):
                if mode=='site':target=pg
                elif mode=='html':
                    target=page(360)
                    target.goto(files['html'].as_uri())
                else:
                    target=page(875,{})
                    uri=(directory/'index.html').as_uri()
                    target.goto(uri)
                    assert target.evaluate("db['cmi.core.lesson_status']")=='incomplete'
                acts=exam_actions(target) if key=='transfer' else PATHS[key].split()
                # Static references may have only a completion action; suspend before it.
                # R4 deliberately never saves typed text. Pause before typing;
                # its focused test verifies that the actual text is not persisted.
                checkpoint = 0 if key == 'shortresponse' else min(1, len(acts)-1)
                apply(target,acts[:checkpoint])
                if mode=='scorm':
                    target.click('#exit')
                    state=target.evaluate('db')
                    assert state['cmi.core.exit']=='suspend'
                    assert target.evaluate('calls.at(-1)')=='end'
                    target.close()
                    state['cmi.core.entry']='resume'
                    target=page(875,state)
                    target.goto(uri)
                    assert target.evaluate("db['cmi.suspend_data']")==state['cmi.suspend_data'],key
                apply(target,acts[checkpoint:])
                verify(target,key)
                if mode=='html':
                    apply(target,['reset'])
                    assert not target.locator('.finish').count()
                    target.close()
                if mode=='scorm':
                    target.click('#exit')
                    result=target.evaluate('db')
                    assert result['cmi.core.lesson_status']==('passed' if key in ['quiz','transfer'] else 'completed'),result
                    assert len(result['cmi.suspend_data'].encode())<4096
                    assert re.fullmatch(r'\d{4}:\d\d:\d\d\.\d\d', result['cmi.core.session_time'])
                    assert result.get('cmi.core.score.raw')==('100' if key in ('quiz','transfer') else None)
                    target.close()
                    review=page(880,result)
                    review.goto(uri)
                    verify(review,key)
                    review.click('#exit')
                    assert review.evaluate('db')==result
                    review.close()
            print(lang,key,'site / offline / SCORM / resume / review / author rebuild OK',flush=True)
        pg.goto(base+'#formats')
        pg.wait_for_selector('.done')
        assert pg.locator('.done').count()==len(IDS)
        pg.close()
        for key in ['quiz','transfer']:
            target=page(400,{})
            target.goto((tmp/(key+'-'+lang)/'index.html').as_uri())
            actions='pick2 next pick3 next pick1 next pick3 next pick2 rx0 next'.split() if key=='quiz' else exam_actions(target,True)
            apply(target,actions)
            rec=target.evaluate('db')
            assert rec['cmi.core.lesson_status']=='failed' and rec['cmi.core.score.raw']==('80' if key=='quiz' else '75'),rec
            target.close()
        print(lang,'80 with failed transfer item and 75 in independent test both fail',flush=True)
    assert not errors,errors
    print(f'All {len(IDS)*2} language variants and {len(IDS)} bilingual skill builds agree.')


if __name__=='__main__':
    assert build()==(ROOT/'index.html').read_text(encoding='utf-8'), 'Regenerate index.html'
    with TemporaryDirectory() as tmp, sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None)
        run_test(Path(tmp),browser)
        browser.close()
