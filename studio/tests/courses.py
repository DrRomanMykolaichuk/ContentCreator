"""Offline integration tests for editable sequences, grading and skill packages."""
import json, io, os, base64, tempfile, zipfile, subprocess, sys
from pathlib import Path
from verify import ROOT, APP, MOCK, ROUTE, sync_playwright, etree
ZIP="""async files=>{
 const a=new Uint8Array(await archive(files).arrayBuffer());let raw=''
 for(let i=0;i<a.length;i+=32768)raw+=String.fromCharCode(...a.subarray(i,i+32768))
 return btoa(raw)
}"""
def exercise(browser,tmp):
    errors=[]
    def page(lms=False,db=None):
        p=browser.new_page()
        p.set_default_timeout(6000)
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.on('dialog',lambda d:d.accept())
        if lms:p.add_init_script(MOCK+(';\nwindow.db='+json.dumps(db) if db else ''))
        return p
    p=page()
    p.goto(APP+'?course=demo')
    asserts=lambda x:p.evaluate(x)
    def save(sel,filename):
        with p.expect_download() as dl:
            p.click(sel)
            if sel in ('#courseZip','#scorm'):
                p.check('#reviewApprove')
                p.click('#releaseZip')
        dl.value.save_as(tmp/filename)
        return tmp/filename
    assert asserts('course.lessons.length===4')
    for lang in ('uk','en'):
        p.click('#'+lang)
        assert asserts("course.lang")==lang
        project=save('#save','course.json')
        c=json.loads(project.read_bytes())
        assert c['schema']=='cc.course/1' and [d['code'] for d in c['lessons']]==['B1','T1','E1','Q2']
        html=save('#courseHTML','course.html')
        scorm=save('#courseZip','course.zip')
        with zipfile.ZipFile(scorm) as z:
            assert z.testzip() is None
            z.extractall(tmp)
            xml=etree.fromstring(z.read('imsmanifest.xml'))
            etree.XMLSchema(etree.parse(str(tmp/'adlcp_rootv1p2.xsd'))).assertValid(xml)
            assert len(xml.findall('.//{*}item'))==1
        if '--examples' in sys.argv:
            for src,suf in [(project,'.json'),(html,'.html'),(scorm,'-SCORM12.zip')]:
                (ROOT/'examples'/('Course-'+lang+suf)).write_bytes(src.read_bytes())
        offline=page()
        offline.goto(html.as_uri());offline.evaluate(ROUTE,{})
        assert offline.locator('.outline li').count()==4
        offline.close()
        url=(tmp/'index.html').as_uri()
        def launch(data=None):
            if data:data['cmi.core.entry']='resume'
            q=page(True,data);q.goto(url);return q
        s=launch()
        s.evaluate(ROUTE,{'stop':2})
        saved=s.evaluate('db')
        assert json.loads(saved['cmi.suspend_data'])['s']['n']==2
        s.click('#exit');s.close()
        s=launch(saved)
        assert 'T1' in s.inner_text('.unit')
        s.evaluate(ROUTE,{'start':2,'stop':6})
        assert 'Q2' in s.inner_text('.unit')
        s.locator('#run input').first.click();s.click('#check')
        assert s.locator('#next').is_enabled()
        s.click('#exit');saved=s.evaluate('db');s.close()
        s=launch(saved)
        assert not s.locator('#check').count()
        s.click('#next')
        s.evaluate(ROUTE,{'start':7,'expectScore':75})
        db=s.evaluate('db')
        assert db['cmi.core.score.raw']=='75' and db['cmi.core.lesson_status']=='passed'
        assert 'TEST_NOTE' not in db['cmi.suspend_data']
        s.close()
        s=launch();s.evaluate(ROUTE,{'stop':6});s.evaluate(ROUTE,{'start':6,'stop':8,'wrong':True})
        s.evaluate(ROUTE,{'start':8,'expectScore':50})
        assert s.evaluate("db['cmi.core.score.raw']==='50'&&db['cmi.core.lesson_status']==='failed'")
        s.close()
        print(lang,'4 elements, 10 blocks, SCO/HTML, resume, 75% pass and 50% fail OK')
    p.click('#newCourse');p.set_input_files('#file',project)
    p.wait_for_function('course.lessons.length===4')
    def card(i,verb):
        p.locator('.lessonCard').nth(i).locator('[data-act="'+verb+'"]').click()
    card(0,'down');assert asserts('course.lessons[0].code')=='T1'
    card(1,'up');card(1,'copy');assert asserts('course.lessons.length')==5
    card(2,'delete');card(2,'edit')
    p.fill('#m-title','Changed illustration');p.click('#applyEdit')
    assert asserts('course.lessons[2].title')=='Changed illustration'
    card(2,'edit');p.fill('#m-title','Do not save');p.click('#cancelEdit')
    assert asserts("course.lessons[2].title==='Changed illustration'")
    p.click('#fromLibrary');p.click('[data-code="R1"]')
    assert asserts("course.lessons[4].code==='R1'")
    p.locator('.lessonCard input').last.check()
    assert asserts("sequence(course).blocks.filter(b=>b.credit).length===5")
    p.click('#newCourse')
    p.set_input_files('#lessonFiles',[ROOT/'examples/X61-en.json',project]);p.wait_for_function('course.lessons.length===5')
    p.set_input_files('#lessonFiles',[ROOT/'examples/X61-uk.json'])
    p.wait_for_function("document.querySelector('#courseNotice').classList.contains('bad')")
    assert asserts("course.lessons.length===5")
    p.click('#lessonTab');p.click('#en');p.fill('#m-title','Extra lesson');p.click('#join')
    assert asserts("course.lessons.length===6&&course.lessons[5].title==='Extra lesson'")
    p.click('#lessonTab');p.fill('#m-title','Edited outside');p.click('#courseTab')
    assert asserts("course.lessons[5].title==='Extra lesson'")
    for width in [375,768,1366]:
        p.set_viewport_size({'width':width,'height':900})
        assert asserts("document.documentElement.scrollWidth<=innerWidth")
    assert asserts("""()=>{
       const c=exampleCourse('uk'),d=original('R1','uk')
       const test=changes=>checkCourse({...c,...changes}).length>0
       return test({lessons:[]})&&test({lessons:[{...d,lang:'en'}]})&&test({pass:0})&&test({lessons:Array(101).fill(d)})&&test({lessons:Array(100).fill({...d,blocks:Array(6).fill(d.blocks[0])})})&&test({lessons:[{...d,html:'code'}]})
    }""")
    print('Edit, copy, move, remove, add, import, invalid/mixed languages and mobile widths OK')
    for lang in ['uk','en']:
        p.evaluate("""l=>{window.allCourse={...exampleCourse(l),lessons:Object.keys(formats).map(k=>original(k,l))}}""",lang)
        raw=base64.b64decode(p.evaluate('() => ('+ZIP+')(courseOutput(allCourse,"scorm"))'))
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            z.extractall(tmp)
        s=launch()
        s.evaluate(ROUTE,{})
        assert s.evaluate('spec.chapters.length')==61
        assert s.evaluate("db['cmi.core.lesson_status']==='passed' && db['cmi.core.score.raw']==='100'")
        size=s.evaluate("db['cmi.suspend_data'].length")
        print(lang,'61 lesson sequence',s.evaluate('spec.blocks.length'),'blocks',size,'chars in final suspend data')
        s.close()
    p.evaluate("""()=>{window.prac={...exampleCourse('uk'),lessons:[original('B1','uk'),original('R1','uk')]}}""")
    raw=base64.b64decode(p.evaluate('() => ('+ZIP+')(courseOutput(prac,"scorm"))'))
    with zipfile.ZipFile(io.BytesIO(raw)) as z:z.extractall(tmp)
    s=launch();s.evaluate(ROUTE,{})
    assert s.evaluate("db['cmi.core.lesson_status']==='completed'&&!('cmi.core.score.raw' in db)")
    s.close()
    assert not errors,errors
    print('Practice-only course completion without grade OK')
    p.click('#help')
    files=save('#inside button:first-of-type','skills.zip')
    if '--skills' in sys.argv:(ROOT/'studio-skills.zip').write_bytes(files.read_bytes())
    with zipfile.ZipFile(files) as z:z.extractall(tmp/'skills')
    folders=list((tmp/'skills').iterdir())
    assert len(folders)==61
    for f in folders:
        assert (f/'SKILL.md').read_text(encoding='utf8').startswith('---\nname: '+f.name)
        for lang in ['uk','en']:
            ref=f/'references'/(lang+'.json')
            subprocess.run(['node',f/'scripts/check.cjs',ref],check=True,stdout=subprocess.PIPE)
        obj=json.loads(ref.read_bytes());obj['blocks'][0]['title']=''
        (tmp/'invalid.json').write_text(json.dumps(obj))
        invalid=subprocess.run(['node',f/'scripts/check.cjs',tmp/'invalid.json'],capture_output=True)
        assert invalid.returncode!=0
    print('61 Studio skills, 122 valid templates and 61 rejection checks OK')
    assert not errors,errors
if __name__=='__main__':
    with sync_playwright() as pw,tempfile.TemporaryDirectory() as tmp:
        b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None,args=['--disable-gpu'])
        try:exercise(b,Path(tmp))
        finally:b.close()
