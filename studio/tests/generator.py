"""Generate from source, check answer keys, round-trip JSON and run the exported SCO."""
from verify import *
from xml.sax.saxutils import escape
from shutil import copyfile

def make_docx(target,lines):
    xml='<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
    for s in lines:xml+='<w:p><w:r><w:t>'+escape(s)+'</w:t></w:r></w:p>'
    xml+='</w:body></w:document>'
    with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:z.writestr('word/document.xml',xml)

def route(browser,tmp,path,lang):
    with zipfile.ZipFile(path) as z:
        assert not z.testzip()
        z.extractall(tmp)
        schema=etree.XMLSchema(etree.parse(str(tmp/'adlcp_rootv1p2.xsd')))
        schema.assertValid(etree.fromstring(z.read('imsmanifest.xml')))
        assert len(etree.fromstring(z.read('imsmanifest.xml')).findall('.//{*}item'))==1
    s=browser.new_page()
    s.add_init_script(MOCK)
    s.goto((tmp/'index.html').as_uri())
    assert s.evaluate('spec.lang')==lang
    s.evaluate(ROUTE,{})
    assert s.evaluate("db['cmi.core.lesson_status']==='passed' && db['cmi.core.score.raw']==='100'")
    assert s.evaluate('db["cmi.suspend_data"].length<=4096')
    s.click('#exit');s.close()
def run(browser,tmp,base,ollama=False):
    errors=[]
    p=browser.new_page()
    p.set_default_timeout(12000)
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.on('dialog',lambda dialog:dialog.accept())
    def export(selector,name):
        with p.expect_download() as item:
            p.click(selector)
            if selector in ('#courseZip','#scorm'):
                p.check('#reviewApprove')
                p.click('#releaseZip')
        item.value.save_as(tmp/name)
        return tmp/name
    for lang in ('uk','en'):
        p.goto(base+'?course=source&lang='+lang)
        p.wait_for_selector('#src-text')
        raw=p.input_value('#src-text')
        assert 'tools/list' in raw
        p.select_option('#src-evidence','standard')
        if ollama:p.check('#src-ai')
        p.click('#generate')
        p.wait_for_function("!document.getElementById('acceptCourse').hidden || document.getElementById('generationFeedback').textContent",timeout=155000)
        assert p.is_visible('#acceptCourse'),p.locator('#generationFeedback').text_content()
        plan=export('#savePlan','plan.json')
        meta=json.loads(plan.read_bytes())
        assert meta['route']=='steps'
        assert [l['code'] for l in meta['elements']]==(['B2','V2','T1','D1','W1','D1'] if ollama else ['B2','V2','T1','W1','D1'])
        assert all(v['lines'] and v['skill']=='cc-studio-'+v['code'].lower() for v in meta['elements'])
        p.click('#acceptCourse')
        course=export('#save','new.json')
        d=json.loads(course.read_bytes())
        assert sum(x['minutes'] for x in d['lessons'])==20
        assert d['lang']==lang and d['schema']=='cc.course/1'
        assert d['lessons'][-2]['blocks'][0]['rows'].splitlines()==[s.split('. ',1)[1] for s in raw.splitlines() if s and s[0].isdigit()]
        case=d['lessons'][-1]['blocks'][0]
        assert '@mcp.tool()' in case['options'].splitlines()[int(case['key'])-1]
        if ollama:
            gen=d['lessons'][3]
            a,b=gen['blocks']
            assert gen['mode']=='practice' and 'tools/list' in a['options'].splitlines()[int(a['key'])-1]
            assert '?' in b['body'] and a['body'].split('\n')[0].endswith(('.','!'))
            print('Ollama case',lang,a['body'].split('\n')[0],b['body'])
        assert '300 мс' not in str(d) and 'Choosing an AI model' not in str(d)
        html=export('#courseHTML','new.html')
        s=browser.new_page();s.goto(html.as_uri());s.evaluate(ROUTE,{});s.close()
        sco=export('#courseZip','new.zip')
        route(browser,tmp,sco,lang)
        if '--examples' in sys.argv and not ollama:
            for f,suf in [(course,'.json'),(html,'.html'),(sco,'-SCORM12.zip'),(plan,'-plan.json')]:
                copyfile(f,ROOT/'examples'/('MCP-'+lang+suf))
            (ROOT/'examples'/('MCP-'+lang+'-source.md')).write_text(raw+'\n',encoding='utf8')
        p.click('#newCourse')
        p.set_input_files('#file',course)
        p.wait_for_selector('.lessonCard')
        assert p.locator('.lessonCard').count()==len(d['lessons'])
        print(lang,'MCP plan, project, HTML, ZIP/XSD, mock LMS, independent step order and case key OK')
        if ollama:continue
        p.click('#sourceTab')
        for width in [375,1360]:
            p.set_viewport_size({'width':width,'height':940})
            assert p.evaluate('document.getElementById("popup").scrollWidth<=document.getElementById("popup").clientWidth+1')
        p.fill('#src-text','')
        p.click('#generate')
        assert not p.is_visible('#acceptCourse') and p.inner_text('#generationFeedback')
        p.fill('#src-text','One very short sentence.')
        p.click('#generate')
        assert not p.is_visible('#acceptCourse')
        p.click('#close')
        assert p.locator('.lessonCard').count()==len(d['lessons'])
        p.click('#sourceTab')
        p.fill('#src-minutes','17')
        p.fill('#src-pass','67')
        datasets=[
          ('table.md','# Sensor\nCity | kWh\nNorth | 2.5\nSouth | 4.1\nWest | 7.7\n','data'),
          ('notes.txt','# Descriptive statistics\nThe sample mean is calculated using the sum of all observations. Another useful statistic is the median value. Extreme values can affect arithmetic averages. A sorted collection locates the middle observations.','text'),
          ('terms.docx','# Web\nHTML — structures the content.\nCSS — styles the elements.\nJavaScript — handles user events.','terms'),
          ('steps.txt','# Review\n1. Open the assignment.\n2. Compare results with the rubric.\n3. Record conclusions.','steps')]
        if lang=='uk':
            datasets=[
              ('table.md','# Витрати\nПункт | кВт·год\nПівніч | 2,5\nПівдень | 4,1\nЗахід | 7,7\n','data'),
              ('notes.txt','# Вибірка\nСереднє обчислюється через суму значень. Медіана характеризує середину впорядкованого ряду. Екстремальні значення впливають на середнє. Сортування допомагає визначити серединні спостереження.','text'),
              ('terms.docx','# Веб\nHTML — задає структуру документа.\nCSS — визначає стиль елементів.\nJavaScript — обробляє дії користувача.','terms'),
              ('steps.txt','# Рецензування\n1. Відкрийте завдання.\n2. Зіставте рішення з рубрикою.\n3. Запишіть висновок.','steps')]
        for file,data,kind in datasets:
            path=tmp/file
            if file.endswith('.docx'):make_docx(path,data.splitlines())
            else:path.write_text(data,encoding='utf8')
            p.set_input_files('#src-file',path)
            p.wait_for_function("s=>document.getElementById('src-text').value.includes(s)",arg=data.splitlines()[0])
            p.click('#generate')
            assert p.is_visible('#acceptCourse'),p.inner_text('#generationFeedback')
            assert json.loads(export('#savePlan','p.json').read_bytes())['route']==kind
            p.click('#acceptCourse')
            d=json.loads(export('#save','d.json').read_bytes())
            assert sum(v['minutes'] for v in d['lessons'])==17 and d['pass']==67
            if kind=='data':assert d['lessons'][-1]['blocks'][0]['key']=='5.2'
            if kind=='terms':assert d['lessons'][-1]['blocks'][0]['rows']=='CSS'
            assert 'count_rows' not in str(d)
            route(browser,tmp,export('#courseZip','g.zip'),lang)
            p.click('#sourceTab')
        p.click('#close')
        print(lang,'DOCX, TXT, Markdown, four routes, independent numeric and terminology keys, short source rejection OK')
    assert not errors,errors
    p.close()
if __name__=='__main__':
    with sync_playwright() as pw,tempfile.TemporaryDirectory() as tmp:
        b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None,args=['--disable-gpu'])
        try:run(b,Path(tmp),os.getenv('STUDIO_URL',APP),'--ollama' in sys.argv)
        finally:b.close()
