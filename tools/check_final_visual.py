import json, os, sys
from pathlib import Path
from tempfile import TemporaryDirectory
from lxml import etree
from playwright.sync_api import sync_playwright
root = Path(sys.argv[1] if len(sys.argv)>1 else '.').resolve()
sys.path.insert(0,str(root/'tools'))
from check_site import MOCK
def a(pg,key): return pg.locator('[data-do="'+key+'"]')
def act(pg,*keys):
    for key in keys: a(pg,key).click()
def angle(pg,v,key=None):
    field=pg.locator('#yaw')
    if key: field.press(key)
    else: field.evaluate('(e,v)=>{e.value=v;e.dispatchEvent(new Event("input",{bubbles:true}))}',v)
def flow(pg,k):
    if k=='hotspotmap':
        assert a(pg,'hotspot-finish').is_disabled()
        a(pg,'regionD').click(); assert '300' in pg.locator('.notice').first.inner_text()
        a(pg,'stationD').press('Enter')
        assert '1 / 5' in pg.locator('.notice').last.inner_text()
        act(pg,'stationA','stationB','stationC','stationE','hotspot-finish')
    elif k=='prerequisitegraph':
        assert a(pg,'vertexrank').is_disabled()
        act(pg,'vertexmetrics','vertexlimit','vertexscreen')
        assert a(pg,'vertexmemo').is_disabled()
        act(pg,'vertexrank','vertexmemo','predmetrics','predscreen','predlimit','pred-check')
        assert a(pg,'graph-finish').is_disabled() and pg.locator('.warn').count()==1
        act(pg,'predlimit','pred-check','graph-finish')
    elif k=='layeredmap':
        view=pg.locator('.activity svg')
        before=view.get_attribute('viewBox')
        act(pg,'layerlatency')
        assert len(view.locator('text').all_text_contents())==5
        act(pg,'layerquality'); assert '92/100' in view.text_content()
        act(pg,'mappinD','map-zoomin')
        assert view.get_attribute('viewBox')!=before
        act(pg,'map-zoomout');assert view.get_attribute('viewBox')==before
        act(pg,'map-finish')
    else:
        view=pg.locator('#yaw-view')
        initial=view.inner_html()
        angle(pg,1);assert view.inner_html()!=initial
        angle(pg,359);assert view.inner_html()!=initial
        a(pg,'yaw-right').press('Enter');assert pg.locator('#yaw').input_value()=='14'
        act(pg,'yaw-stationA','yaw-inspect','yaw-inspect')
        assert '1/5' in pg.locator('.notice').inner_text()
        act(pg,'yaw-stationB','yaw-inspect','yaw-stationC','yaw-inspect','yaw-stationD','yaw-inspect','yaw-stationE','yaw-inspect','yaw-finish')
    assert pg.locator('.finish').count()==1 and '/100' not in pg.locator('.finish').inner_text()
    assert pg.evaluate('document.documentElement.scrollWidth<=innerWidth'),pg.url
with sync_playwright() as p,TemporaryDirectory() as td:
    b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/tmp/chromium'))
    for l in ('uk','en'):
        for k in ('hotspotmap','prerequisitegraph','layeredmap','yawpanorama'):
            page=b.new_page(viewport={'width':320,'height':900})
            errors=[]
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto((root/'index.html').as_uri()+'?lang='+l+'#'+k)
            data=page.evaluate('([k,l])=>{const i=ids.indexOf(k);return [exported(i,l),pack(i,l),Object.keys(skillFiles(i))]}',[k,l])
            assert f'create-{k}/SKILL.md' in data[2]
            flow(page,k);assert not errors,errors;page.close()
            loc=Path(td)/(k+'-'+l);loc.mkdir();(loc/'offline.html').write_text(data[0])
            page=b.new_page();page.goto((loc/'offline.html').as_uri());flow(page,k);page.close()
            for n,v in data[1].items():(loc/n).write_text(v)
            etree.XMLSchema(etree.parse(str(loc/'adlcp_rootv1p2.xsd'))).assertValid(etree.parse(str(loc/'imsmanifest.xml')))
            sco=b.new_page()
            sco.add_init_script(MOCK.replace('STATE','{}'))
            sco.goto((loc/'index.html').as_uri())
            if k=='yawpanorama':
                angle(sco,123);sco.click('#exit');state=sco.evaluate('db');sco.close();state['cmi.core.entry']='resume'
                sco=b.new_page();sco.add_init_script(MOCK.replace('STATE',json.dumps(state)));sco.goto((loc/'index.html').as_uri())
                assert sco.locator('#yaw').input_value()=='123'
                angle(sco,0)
            flow(sco,k)
            assert sco.evaluate("db['cmi.core.lesson_status']")=='completed' and not sco.evaluate("db['cmi.core.score.raw']")
            sco.close()
            print(l,k,'site/offline/mock SCO/manifest/skill OK',flush=True)
    b.close()
