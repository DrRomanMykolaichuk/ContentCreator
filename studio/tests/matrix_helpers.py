"""Exercise both decisions, including cases where other exercises are answered correctly."""
from verify import *
def package_and_play(browser,folder,sco,scored):
    with zipfile.ZipFile(io.BytesIO(sco)) as z:
        assert not z.testzip()
        z.extractall(folder)
        schema=etree.XMLSchema(etree.parse(str(folder/'adlcp_rootv1p2.xsd')))
        schema.assertValid(etree.fromstring(z.read('imsmanifest.xml')))
    page=browser.new_page()
    page.add_init_script(MOCK)
    for wrong in ([0,1,2] if scored else [0]):
        page.goto((folder/'index.html').as_uri()+'?wrong='+str(wrong))
        credit=page.evaluate('spec.blocks.flatMap((b,i)=>b.credit?[i]:[])')
        assert len(credit)==(2 if scored else 0)
        if wrong:
            i=credit[wrong-1]
            page.evaluate(ROUTE,{'stop':i})
            page.evaluate(ROUTE,{'start':i,'stop':i+1,'wrong':True})
            page.evaluate(ROUTE,{'start':i+1,'expectScore':50})
        else:page.evaluate(ROUTE,{})
        page.click('#exit')
        db=page.evaluate('db')
        assert db['cmi.core.lesson_status']==(('failed' if wrong else 'passed') if scored else 'completed')
        assert db.get('cmi.core.score.raw')==(('50' if wrong else '100') if scored else None)
        assert page.evaluate("calls.includes('commit')&&calls.at(-1)==='end'")
    page.close()
