"""Offline browser regression tests. Run after build.py. The LMS interface is a test double."""
import io, json, os, base64, zipfile, sqlite3, tempfile, sys
from pathlib import Path
from lxml import etree
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
APP=(ROOT/"studio.html").as_uri()
ROUTE=(ROOT/"tests/path.js").read_text(encoding="utf-8")
MOCK="""window.calls=[];window.db={'cmi.core.entry':'ab-initio','cmi.core.lesson_mode':'normal','cmi.core.lesson_status':'not attempted'}
window.API={LMSInitialize:()=>{calls.push('init');return 'true'},LMSGetValue:k=>db[k]||'',LMSGetLastError:()=> '0',
LMSSetValue:(k,v)=>{db[k]=v;return 'true'},LMSCommit:()=>{calls.push('commit');return 'true'},LMSFinish:()=>{calls.push('end');return 'true'}}"""
GENERATE="""async ([code,lang])=>{
 const d=code==='X61'?{...library.demo[lang],schema:'cc.lesson/1'}:original(code,lang)
 const files=produce(d,'scorm'),bytes=new Uint8Array(await archive(files).arrayBuffer())
 let raw=''
 for(let i=0;i<bytes.length;i+=32768)raw+=String.fromCharCode(...bytes.subarray(i,i+32768))
 return [produce(d,'html'),btoa(raw),d.mode,d.blocks.map(b=>b.type)]
}"""
def sql():
    with sqlite3.connect(':memory:') as db:
        db.executescript('CREATE TABLE orders(id TEXT PRIMARY KEY,total INT); CREATE TABLE items(order_id TEXT);')
        results=[]
        for sample in [[('1',100,3),('2',50,1)],[('1',60,2),('2',60,3)],[('A',80,2),('B',80,1),('C',40,3),('D',10,0)]]:
            db.executescript('DELETE FROM orders; DELETE FROM items;')
            for id,total,count in sample:
                db.execute('INSERT INTO orders VALUES(?,?)',(id,total))
                db.executemany('INSERT INTO items VALUES(?)',[(id,)]*count)
            a,b=db.execute('SELECT SUM(o.total),SUM(DISTINCT o.total) FROM orders o JOIN items i ON i.order_id=o.id').fetchone()
            c,=db.execute('SELECT SUM(total) FROM orders o WHERE EXISTS(SELECT 1 FROM items i WHERE i.order_id=o.id)').fetchone()
            results.append((a,b,c))
        assert results==[(350,150,150),(300,60,120),(360,120,200)],results
        print("SQL examples verified",results)
def run(folder):
    errors=[]
    def page(extra=''):
        p=browser.new_page()
        p.set_default_timeout(5000)
        p.on('pageerror',lambda e: errors.append(str(e)))
        if extra:p.add_init_script(MOCK+extra)
        return p
    studio=page()
    studio.goto(APP)
    codes=studio.evaluate('Object.keys(formats)')
    assert len(codes)==60
    assert not studio.evaluate("[...new Set(Object.values(examples('uk')).flatMap(b=>Object.keys(b)))].filter(k=>k!=='type'&&!labels[k])")
    web,sco=page(),page(';')
    seen=set()
    for lang in ['uk','en']:
        for code in codes+['X61']:
            html,raw,mode,blocks=studio.evaluate(GENERATE,[code,lang])
            seen.update(blocks)
            data=base64.b64decode(raw)
            if code=='X61' and '--examples' in sys.argv:
                path=ROOT/'examples'
                (path/f'X61-{lang}.html').write_bytes(html.encode())
                (path/f'X61-{lang}-SCORM12.zip').write_bytes(data)
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                assert not z.testzip()
                assert set(z.namelist())=={'imsmanifest.xml','index.html','adlcp_rootv1p2.xsd','imscp_rootv1p1p2.xsd','ims_xml.xsd'},z.namelist()
                z.extractall(folder)
                schema=etree.XMLSchema(etree.parse(str(folder/'adlcp_rootv1p2.xsd')))
                schema.assertValid(etree.fromstring(z.read('imsmanifest.xml')))
            (folder/'lesson.html').write_bytes(html.encode())
            for p,f in [(web,'lesson.html'),(sco,'index.html')]:
                p.goto((folder/f).as_uri())
                assert not errors,(lang,code,errors)
                assert p.evaluate('spec.lang')==lang
                p.evaluate(ROUTE,{})
                assert not errors,(lang,code,errors)
            db=sco.evaluate('db')
            assert db['cmi.core.lesson_status']==('passed' if mode=='score' else 'completed'),db
            assert db.get('cmi.core.score.raw')==('100' if mode=='score' else None),db
            assert 'TEST_NOTE' not in db['cmi.suspend_data']
            sco.evaluate("document.getElementById('exit').click()")
            assert sco.evaluate("calls[0]==='init'&&calls.at(-1)==='end'&&calls.includes('commit')")
            if code=='Q2':
                sco.reload()
                sco.evaluate(ROUTE,{'wrong':True})
                assert sco.evaluate("db['cmi.core.lesson_status']==='failed'&&db['cmi.core.score.raw']==='0'")
        print(lang,'61 HTML + 61 SCORM 1.2, ZIP, XSD, mock LMS and failure checks passed',flush=True)
    assert len(seen)==40,len(seen)
    print('Covered',len(seen),'block types')
    sco.reload()
    sco.evaluate(ROUTE,{'stop':2})
    sco.evaluate("document.getElementById('exit').click()")
    state=sco.evaluate('db')
    assert state['cmi.core.exit']=='suspend' and 'TEST_NOTE' not in state['cmi.suspend_data']
    reopened=page(';window.db='+json.dumps(state)+";db['cmi.core.entry']='resume';")
    reopened.goto(sco.url)
    reopened.evaluate("document.getElementById('exit').click()")
    assert reopened.evaluate('calls.at(-1)')=='end'
    assert reopened.evaluate("db['cmi.suspend_data']")==state['cmi.suspend_data']
    resume=page(';window.db='+json.dumps(state)+";db['cmi.core.entry']='resume';")
    resume.goto(sco.url)
    resume.evaluate(ROUTE,{'start':2})
    state=resume.evaluate('db')
    assert state['cmi.core.lesson_status']=='passed'
    review=page(';window.db='+json.dumps(state)+";db['cmi.core.lesson_mode']='review';")
    review.goto(sco.url)
    assert not review.locator("#next").count()
    review.evaluate("document.getElementById('exit').click()")
    assert review.evaluate('calls')==['init','end']
    assert not errors,errors
    print('SCORM resume and review passed')
    if (ROOT/'tests/editor.py').is_file():
        from editor import exercise
        exercise(studio,folder,ROOT)
        assert not errors,errors
        print('Authoring, saving, reopening, preview, validation, template reuse and mobile layout passed')
if __name__=='__main__':
    sql()
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None,args=['--disable-gpu'])
        try:run(Path(tmp))
        finally:browser.close()
