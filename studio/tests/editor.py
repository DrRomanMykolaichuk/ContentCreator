"""Test the author interface through the same controls as a user."""
import json, zipfile
from lxml import etree

def exercise(p,tmp,root):
    p.on('dialog',lambda d:d.accept())
    p.set_default_timeout(6000)
    def download(control,name):
        path=tmp/name
        with p.expect_download() as item:
            p.click(control)
            if control in ('#courseZip','#scorm'):
                p.check('#reviewApprove')
                p.click('#releaseZip')
        item.value.save_as(path)
        return path
    def openfile(path):
        p.set_input_files('#file',path)
        p.wait_for_function("document.querySelector('#notice').textContent.length>0")
    p.click('#en')
    assert p.input_value('#m-title')=='Choosing an AI model'
    p.click('#uk')
    p.click('#choose')
    assert p.locator('.grid button').count()==61
    p.fill('#filter','R1')
    p.click('[data-code="R1"]')
    title='Дві доби <&> </script><script>window.LEAK=1</script>'
    for k,v in {'m-title':title,'m-goal':'Перевести кількість діб у години.','m-audience':'Слухачі','b-title':'Обчисліть тривалість','b-body':'Скільки годин у двох добах по 24 години?','b-options':'24\n36\n48','b-key':'4','b-feedback':'2 × 24 = 48'}.items():
        p.fill('#'+k,v)
    p.wait_for_selector('#errors')
    assert all(p.is_disabled('#'+x) for x in ['html','scorm','custom'])
    p.fill('#b-key','3')
    p.wait_for_selector('#errors',state='hidden')
    frame=p.frame_locator('#view')
    frame.locator('#next').wait_for()
    assert frame.locator('h1').text_content()==title
    assert not frame.locator('html').evaluate("el=>!!el.ownerDocument.defaultView.LEAK")
    frame.locator('input[value="3"]').click()
    frame.locator('#check').click()
    assert '2 × 24' in frame.locator('#msg').text_content()
    html=download('#html','test.html').read_text(encoding='utf8')
    scorm=download('#scorm','test.zip')
    with zipfile.ZipFile(scorm) as z:
        assert not z.testzip()
        manifest=etree.fromstring(z.read('imsmanifest.xml'))
        assert manifest.find('.//{*}title').text==title
        pack=z.read('index.html').decode()
    for text in [html,pack]:
        assert 'Вибір моделі ШІ' not in text and '2 × 24 = 48' in text and '<script>window.LEAK' not in text
    file=download('#save','test.json')
    d=json.loads(file.read_text(encoding='utf8'))
    assert d['title']==title and d['blocks'][0]['key']=='3'
    p.click('#dup')
    p.click('#up')
    p.click('#down')
    p.click('#remove')
    p.click('#add')
    assert p.locator('.grid button').count()==41
    p.click('[data-code="reflect"]')
    assert p.locator('#steps button').count()==2
    openfile(file)
    p.wait_for_function('doc.blocks.length===1&&!dirty')
    p.click('#ai')
    p.fill('#source','SYNTHETIC-SOURCE')
    assert 'SYNTHETIC-SOURCE' in p.input_value('#prompt')
    p.fill('#answer','{}')
    p.click('#inside .primary')
    assert p.locator('#inside .bad').inner_text()
    d['title']='Дві доби'
    p.fill('#answer',json.dumps(d,ensure_ascii=False))
    p.click('#inside .primary')
    assert p.input_value('#m-title')==d['title'] and p.evaluate('dirty')
    p.click('#demo')
    assert p.evaluate("doc.code==='X61'&&doc.blocks.length===3")
    p.click('#en')
    assert p.evaluate("doc.lang==='en'")
    p.click('#uk')
    p.click('#custom')
    assert p.input_value('#own-code')=='X61'
    p.fill('#own-name','Перенесення SQL')
    template=download('#inside .primary','new.json')
    assert json.loads(template.read_text(encoding='utf8'))['schema']=='cc.template/1'
    p.reload()
    p.click('#choose')
    assert p.locator('.grid button').count()==62
    p.click('[data-code="X61"]')
    p.locator('#steps button').last.click()
    p.click('#add')
    p.click('[data-code="text"]')
    p.fill('#b-title','Післямова')
    p.fill('#b-body','Перед підсумовуванням даних перевіряйте унікальність ідентифікаторів рахунків.')
    p.click('#custom')
    assert p.input_value('#own-code')=='X62'
    p.fill('#own-name','Перенесення і висновок')
    next_template=download('#inside .primary','extra.json')
    assert len(json.loads(next_template.read_text(encoding='utf8'))['blocks'])==4
    p.reload()
    p.click('#choose')
    assert p.locator('.grid button').count()==63
    p.click('[data-code="X62"]')
    assert p.evaluate('doc.blocks[3].title')=='Післямова'
    p.click('#help')
    p.locator('#inside .actions button').nth(1).click()
    p.click('#close')
    p.click('#help')
    p.locator('#inside .actions button').last.click()
    p.click('#close')
    p.reload()
    openfile(template)
    assert p.evaluate("doc.code==='X61'&&presetsSaved[0].name==='Перенесення SQL'")
    p.click('#choose')
    p.check('#inside input[type=checkbox]')
    p.click('[data-code="B1"]')
    assert p.evaluate("doc.title===library.demo.uk.title&&doc.code==='B1'")
    assert p.is_visible('#stale') and '1, 2' in p.inner_text('#stale')
    for width in (375,768,1390):
        p.set_viewport_size({'width':width,'height':875})
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'),width
    invalid=p.evaluate("""()=>{
        const d=original('R1','uk'),s=examples('uk'),v=b=>inspect({...d,blocks:[b]}).length
        return [
          v({...s.single,key:'0'}),v({...s.single,options:'a\\nA'}),v({...s.numeric,key:'abc'}),
          v({...s.graph,rows:'A | 2\\nB | 1'}),v({...s.budget,limit:'0'}),v({...s.audio,times:'0'}),
          v({...s.hotspots,image:'https://example.invalid/tracking.png'}),v({...s.pause,at:'9999'}),
          v({...s.text,type:'unknown'}),v({...s.single,javascript:'1'}),v({...s.single,key:'1e0'}),
          inspect({...d,mode:'score',blocks:[s.reflect]}).length,
          inspect({...d,blocks:Array(41).fill(s.text)}).length, inspect({...d,pass:101}).length
        ]}""")
    assert all(invalid),invalid
    p.evaluate('dirty=false')
    p.reload()
    p.evaluate('''()=>{
        for(const l of ['uk','en'])for(const code of Object.keys(formats)){
          swap(original(code,l))
          if(!$('stale').hidden||$('html').disabled)throw Error('Warning for unchanged sample: '+code)
          for(let i=0;i<doc.blocks.length;i++){
            step=i;editFields()
            const b=doc.blocks[i]
            for(let key of Object.keys(b))if(!['type','image','media'].includes(key)){
              if($('b-'+key).value!==b[key])throw Error(code+' '+key)
            }
          }
          promptPopup()
          if(!$('prompt').value.includes(doc.name))throw Error('Prompt missing for '+code)
          hide()
        }
        return true
    }''')
