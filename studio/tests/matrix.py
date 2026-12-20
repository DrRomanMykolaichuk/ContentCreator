"""All 61 routes in both languages. This verifies reachability and execution, not teaching effectiveness."""
from verify import *
with sync_playwright() as pw,tempfile.TemporaryDirectory() as tmp:
    b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None,args=['--disable-gpu'])
    p=b.new_page()
    p.goto(APP)
    student=b.new_page()
    student.add_init_script(MOCK)
    errors=[]
    for page in (p,student):
        page.on('pageerror',lambda e:errors.append(str(e)))
    script=Path(__file__).with_suffix('.js').read_text(encoding='utf8')
    tests=[]
    pack='--plan' not in sys.argv
    for lang in ['uk','en']:
        for code in p.evaluate('Object.keys(formats)'):
            try:
                d=p.evaluate(script,[lang,code,pack])
                assert code==d['primary'] and code in d['used'] and not d['blocks'],str({k:v for k,v in d.items() if k!='zip'})
                if pack:
                    with zipfile.ZipFile(io.BytesIO(base64.b64decode(d.pop('zip')))) as z:
                        assert not z.testzip()
                        z.extractall(tmp)
                        schema=etree.XMLSchema(etree.parse(str(Path(tmp)/'adlcp_rootv1p2.xsd')))
                        manifest=etree.fromstring(z.read('imsmanifest.xml'))
                        schema.assertValid(manifest)
                        assert len(manifest.findall('.//{*}item'))==1
                    student.goto((Path(tmp)/'index.html').as_uri()+'?'+lang+code)
                    student.evaluate(ROUTE,{})
                    student.click('#exit')
                    expected='passed' if d['scored'] else 'completed'
                    assert student.evaluate("db['cmi.core.lesson_status']")==expected
                    assert student.evaluate("calls.includes('commit')&&calls.at(-1)==='end'&&db['cmi.suspend_data'].length<=4096")
                tests.append(d)
            except Exception as e:
                print(lang,code,str(e).splitlines()[0][:230],flush=True)
        print(lang,len(tests),'cumulative OK',flush=True)
    assert not errors,errors
    assert len(tests)==122
    if '--record' in sys.argv:
        (ROOT/'tests/matrix-results.json').write_text(json.dumps(tests,ensure_ascii=False,indent=1)+'\n',encoding='utf8')
    b.close()
