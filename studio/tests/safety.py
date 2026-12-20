"""SCORM release checks. The UI and programmatic exporter must reject each critical defect."""
from verify import *
from collections import Counter
from matrix_helpers import package_and_play

def fail_closed(p):
    results=p.evaluate("""()=>{
      const good=sourceCourse({lang:'en',raw:'# Synthetic seats\\nRoom | seats\\nA | 10\\nB | 20\\nC | 28',goal:'Choose the smallest room that fits a new group.'}).course
      const problems={}
      const challenge=(name,rule,mutate)=>{
        const c=structuredClone(good)
        delete c.assessment
        mutate(c)
        const r=redTeam(c)
        if(!r.blocks.some(x=>x.rule===rule))throw Error(name+JSON.stringify(r.blocks))
        let blocked=false
        try{courseOutput(c,'scorm')}catch(e){blocked=true}
        if(!blocked)throw Error(name+' produced an unsafe export')
        problems[name]=r.blocks.map(x=>x.rule)
      }
      challenge('threshold','compensation',c=>c.pass=50)
      challenge('clone','duplicate',c=>c.lessons[c.lessons.length-1]=structuredClone(c.lessons.at(-2)))
      challenge('missing','transfer',c=>c.lessons.pop())
      challenge('one answer','constant',c=>{
        const a=c.lessons.at(-2).blocks[0],b=c.lessons.at(-1).blocks[0]
        b.key=String(lines(b.options).indexOf(lines(a.options)[+a.key-1])+1)
      })
      challenge('wrong threshold key','constraint',c=>c.lessons.at(-1).blocks[0].key=''+(+c.lessons.at(-1).blocks[0].key%3+1))
      challenge('visible key','disclosed',c=>c.lessons.at(-1).blocks[0].body+='\\nCorrect answer: B')
      challenge('already rehearsed','rehearsal',c=>{const copy=structuredClone(c.lessons.at(-1));copy.mode='practice';c.lessons.unshift(copy)})
      challenge('performance','performance',c=>c.goal='Implement a new Python function.')
      challenge('math','sum',c=>Object.assign(c.lessons.at(-1).blocks[0],{body:'2 + 3?',options:'4\\n5\\n6',key:'1'}))
      challenge('feedback','conflict',c=>{let x=c.lessons.at(-1).blocks[0];x.options='First\\nSecond\\nThird';x.key='1';x.feedback='Second'})
      challenge('locked pair','pair',c=>{c.assessment='decisions';c.lessons[0].mode='score'})
      challenge('practice guard','external',c=>c.assessment='external')
      if(redTeam(good).blocks.length)throw Error('valid pair')
      const text='# Synthetic course\\n1. Open the draft.\\n2. Correct the entries.\\n3. Save the draft.'
      const old=sourceCourse({lang:'en',raw:text,policy:'standard',goal:'Apply the rules to a new case.'}).course
      if(!redTeam(old).blocks.some(x=>x.rule==='replay'))throw Error('old replay route')
      const task=sourceCourse({lang:'en',raw:text,goal:'Write a function in Python.'}).course
      if(task.assessment!=='external'||redTeam(task).count!==0)throw Error('practical evidence')
      return problems
    }""")
    print('Critical control failures blocked',len(results),'plus legacy replay and manual performance routing')

def ui(b,folder,base):
    errors=[]
    p=b.new_page();p.set_default_timeout(7500)
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.on('dialog',lambda d:d.accept())
    downloads=[]
    p.on('download',lambda d:downloads.append(d.suggested_filename))
    def download(sel):
        with p.expect_download() as item:p.click(sel)
        return item.value.path().read_bytes()
    for lang in ['uk','en']:
        p.goto(base+'?lang='+lang+'&course=source')
        p.wait_for_selector('#generate')
        if base==APP:fail_closed(p)
        p.click('#generate')
        assert p.locator('.rankList p').count()==61
        assert p.locator('.pathway .scored').count()==2
        assert 'D1' in p.inner_text('.pathway')
        for width in [375,1280]:
            p.set_viewport_size({'width':width,'height':850})
            assert p.evaluate("document.getElementById('popup').scrollWidth<=document.getElementById('popup').clientWidth+1")
        plan=download('#savePlan')
        assert len(json.loads(plan)['ranking'])==61
        p.click('#acceptCourse')
        course=download('#save')
        obj=json.loads(course)
        assert obj['assessment']=='decisions' and obj['lessons'][-1]['code']=='D1'
        html=download('#courseHTML')
        before=len(downloads);p.click('#courseZip')
        assert p.is_visible('#reviewState') and p.is_disabled('#releaseZip') and before==len(downloads)
        report=json.loads(download('#reviewJSON'));assert not report['blocks'] and report['needed']==2
        p.check('#reviewApprove')
        sco=download('#releaseZip')
        if '--examples' in sys.argv:
            for suffix,blob in [('.json',course),('.html',html),('-SCORM12.zip',sco),('-plan.json',plan)]:
                (ROOT/'examples'/('MCP-'+lang+suffix)).write_bytes(blob)
        package_and_play(b,folder,sco,True)
        (folder/'import.json').write_bytes(course)
        p.set_input_files('#file',folder/'import.json')
        p.locator('#courseDetails').evaluate('x=>x.open=true')
        p.fill('#course-pass','50')
        before=len(downloads);p.click('#courseZip')
        assert p.locator('.reviewStop').count()==1 and not p.locator('#releaseZip').count() and len(downloads)==before
        p.click('#close')
        p.fill('#course-pass','75')
        p.click('#courseZip')
        assert p.is_disabled('#releaseZip')
        p.click('#close')
        p.click('#sourceTab')
        p.get_by_text('Приклад із правилом' if lang=='uk' else 'Rule example',exact=True).click()
        p.click('#generate')
        assert p.locator('.pathway .scored').count()==2,p.inner_text('#generationFeedback')
        p.click('#acceptCourse')
        p.click('#courseZip');p.check('#reviewApprove')
        package_and_play(b,folder,download('#releaseZip'),True)
        print(lang,'default MCP and rule UI, plan, JSON import, review, threshold, export and pass/fail OK')
    assert not errors,errors
    p.close()

if __name__=='__main__':
 with sync_playwright() as pw,tempfile.TemporaryDirectory() as tmp:
    b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None,args=['--disable-gpu'])
    try:ui(b,Path(tmp),os.getenv('STUDIO_URL',APP))
    finally:b.close()
