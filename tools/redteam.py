"""Adversarial, deterministic checks of the lab. No learner data or external LMS."""
import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import sync_playwright

from check_site import BASE, IDS, PATHS, apply, exam_actions


def attempts(pg):
    pg.goto(BASE+'#infographic')
    apply(pg,['whyD','check','whyB','check'])
    assert pg.locator('small').all_text_contents()
    pg.locator('button[data-do=pointB]').focus()
    pg.keyboard.press('Enter')
    assert pg.evaluate('document.activeElement.dataset.do')=='pointB'
    pg.keyboard.press('Tab')
    assert pg.evaluate('document.activeElement.dataset.do')=='pointC'
    pg.goto(BASE+'#trainer')
    pg.wait_for_selector('[data-do=selL]')
    apply(pg,['selP','check'])
    assert '✓' not in pg.inner_text('tr.marked')
    apply(pg,['selP','selK','selL','selM','check','selL','check'])
    assert 'Пропущено' in pg.inner_text('.warn')
    pg.goto(BASE+'#lecture')
    pg.wait_for_selector('[data-do=pick2]')
    apply(pg,'pick2 next pick2 next pick2 next pick2 next pick1 next'.split())
    assert pg.evaluate('session.lecture.first')==[1,1,1,1,0]
    pg.goto(BASE+'#simulation')
    pg.wait_for_selector('[data-do=pred300]')
    apply(pg,['pred300','ms=290','log','ms=300','log'])
    for v in range(70,95):
        apply(pg,[f'floor={v}','log'])
    assert pg.evaluate('session.simulation.log.length')==24
    assert pg.locator('[data-do=apply420]').count()==1
    apply(pg,['clear','apply300','apply420'])
    assert pg.evaluate('session.simulation.done')
    pg.goto(BASE+'#transfer')
    pg.wait_for_selector('button[data-do=keepY]')
    current=pg.evaluate('session.transfer.seed')
    acts=exam_actions(pg)
    apply(pg,acts[:2])
    pg.click('[data-lang=en]')
    assert pg.evaluate('session.transfer.keep.length')==2
    pg.click('[data-lang=uk]')
    apply(pg,acts[2:])
    assert pg.evaluate('session.transfer.score')==100
    apply(pg,['reset'])
    assert current!=pg.evaluate('session.transfer.seed')
    for part in ('high','basis','low','reason'):
        actions=exam_actions(pg)
        step=next(i for i,a in enumerate(actions) if a.startswith(part))
        if part=='basis':
            action=actions[step]
            actions[step]=action[:6]+('time' if action.endswith('both') else 'both')
        elif part=='reason':
            actions[step]='reasonfast'
        else:
            actions[step]=part+('V' if actions[step][-1]!='V' else 'W')
        apply(pg,actions)
        assert pg.evaluate('!session.transfer.passed && session.transfer.score===75'),part
        apply(pg,['reset'])
    print("Focus, stored predictions, missing row, retained proof, language switch and exam 75/100 OK", flush=True)


def enumerate_cases(pg):
    data=pg.evaluate("""()=>{
     function start(fn,state){
       const root=document.createElement('section')
       let s
       runModule(root,'uk',fn,state||null,x=>s=x)
       const hit=k=>{
         const el=root.querySelector('button[data-do="'+k+'"]')
         if(!el||el.disabled)throw Error(k+' '+root.innerText)
         el.click()
       }
       const slide=(name,v)=>{
         const el=root.querySelector('#'+name)
         el.value=v
         el.dispatchEvent(new Event('input',{bubbles:true}))
       }
       return {root,s,hit,slide}
     }
     let trials=0,passes=0,rejected80=0
     for(let a=1;a<=3;a++)for(let b=1;b<=5;b++)for(let c=1;c<=3;c++)
     for(let d=1;d<=3;d++)for(let e=1;e<=3;e++){
       const {root,s,hit}=start(quiz)
       const answers=[a,b,c,d,e]
       for(const k of answers){
         hit('pick'+k)
         if(root.querySelector('button[data-do=rx0]'))hit('rx0')
         hit('next')
       }
       const expected=answers.filter((x,i)=>x===[2,3,1,3,1][i]).length*20
       if(!s.done||s.score!==expected||s.passed!==(expected>=80&&e===1))throw Error('quiz '+answers)
       trials++;passes+=+s.passed
       if(expected===80&&!s.passed)rejected80++
     }
     const grid=[],{root,hit,slide}=start(simulation)
     hit('pred300')
     for(let m=120;m<=450;m+=10)for(let q=70;q<=100;q++){
       slide('ms',m);slide('floor',q)
       const choice=root.querySelector('.live .notice').textContent.match(/— ([A-E]) /)
       grid.push([m,q,choice?choice[1]:null])
     }
     const games=[]
     for(const discount of [false,true]){
       const paths={}
       function play(path){
         const {s,root,hit}=start(game,{n:0,done:false,score:null,discount})
         for(const k of path){hit('select'+k);hit('play')}
         if(path.length===4){
           const m=[...root.querySelectorAll('.metrics strong')].map(x=>x.textContent)
           paths[path]=[+m[1],+m[2]]
           return
         }
         const legal=root.querySelectorAll('button[data-do^=select]:enabled')
         if(!legal.length)throw Error('dead end '+path)
         for(const el of legal)play(path+el.dataset.do.slice(-1))
       }
       play('');games.push(paths)
     }
     const firstGame=start(game)
     for(const k of 'AAAA'){firstGame.hit('select'+k);firstGame.hit('play')}
     if(firstGame.root.querySelector('[data-do=end]')||!firstGame.root.innerText.includes('9'))throw Error('premature reveal')
     firstGame.hit('forecastyes')
     for(const k of 'CBDD'){firstGame.hit('select'+k);firstGame.hit('play')}
     firstGame.hit('end')
     if(!firstGame.s.done||!firstGame.root.innerHTML.includes('348'))throw Error('discount')
     const changes=[]
     for(const [k,r,j,v] of [['lecture',2,2,90],['infographic',2,2,90],['quiz',2,2,90],['trainer',4,1,130],['simulation',3,2,89],['game',0,3,2]]){
       const set=k==='trainer'?spec.trainer:spec.rows
       const old=set[r][j];set[r][j]=v
       let blocked=false
       try{exported(ids.indexOf(k),'uk')}catch(e){blocked=e.message.includes('Spec')}
       if(!blocked)throw Error('stale export '+k)
       if(k==='game'&&(!model(spec).plans().all.length||!start(game).root.querySelector('h2')))throw Error('price change')
       if(k==='infographic'){
         const a=start(infographic);a.hit('whynone');a.hit('check');a.hit('pointC')
         if(a.root.innerHTML.includes('undefined'))throw Error('missing point')
       }
       set[r][j]=old
       changes.push(k)
     }
     if(model({...spec,budget:0}).plans().all.length)throw Error('infeasible budget')
     const orders=[]
     function order(seq){
       if(seq.length<5){for(const k of '01234')if(!seq.includes(k))order(seq+k);return}
       const {s,hit}=start(sequence)
       for(const k of seq)hit('add'+k)
       hit('check')
       if(s.done)orders.push(seq)
     }
     order('')
     for(const [k,v] of Object.entries({A:'E',B:'E',C:'E',D:'B',E:'A'})){
       const {s,hit}=start(branch)
       hit('start'+k);hit('choose'+v);hit('end')
       if(!s.done)throw Error('branch '+k)
     }
     for(const v of ['','0','15x','14.98','14.99','15','15,01','15.02']){
       const {s,hit,slide}=start(numeric)
       slide('value',v);hit('check')
       if(s.done!==['14.99','15','15,01'].includes(v))throw Error('numeric '+v)
     }
     return {trials,passes,rejected80,grid,games,changes,orders}
    }""")
    assert (data['trials'],data['passes'],data['rejected80'])==(405,11,2)
    assert data['orders']==['01234','02134'] and len(data['changes'])==6
    print("405 answer vectors, 11 pass, two 80/100 failures. 120 orderings, five openings, eight numeric cases, six blocked mutations OK")
    rows=dict(A=(120,75,1),B=(180,84,2),C=(240,80,2),D=(300,92,4),E=(420,96,6))
    assert len(data['grid'])==1054
    for cap,quality,chosen in data['grid']:
        expected=max(((y,k) for k,(x,y,_) in rows.items() if x<=cap and y>=quality),default=(0,None))[1]
        assert chosen==expected,(cap,quality,chosen,expected)
    print("1,054 grid points agree with reference")
    for paths,price in zip(data['games'],[2,1]):
        rows['C']=(240,80,price)
        expected={}
        for path in itertools.product(rows,repeat=4):
            selected=[rows[k] for k in path]
            if sum(x[2] for x in selected)<=11 and all(x[0]<=l for x,l in zip(selected,[420,180,300,420])):
                expected[''.join(path)]=sum(x[1] for x in selected)
        best=max(expected.values())
        assert paths=={k:[v,best] for k,v in expected.items()}
        print("C cost",price,"· all",len(paths),"legal paths agree · optimum",best,[k for k,v in expected.items() if v==best])


def rebuild_trial(pg,tmp):
    """Nearby domain. A controlled, hand-authored change, not an independent LLM run."""
    pg.goto(BASE+'#create')
    with pg.expect_download() as dl:
        pg.click('[data-file=all]')
    with ZipFile(dl.value.path()) as z:
        z.extractall(tmp)
    for key in IDS:
        src=tmp/('create-'+key)
        def build():
            return subprocess.run(['node','scripts/build.cjs'],cwd=src,env=dict(os.environ,PYTHON=sys.executable),
                                  capture_output=True,text=True)
        def write(p,data):
            p.write_text(json.dumps(data,ensure_ascii=False),encoding='utf8')
        spec_file=src/'assets/spec.json'
        conf=src/'assets/format.json'
        data=json.loads(spec_file.read_text(encoding='utf8'))
        meta=json.loads(conf.read_text(encoding='utf8'))
        data['topic']=['Класифікація статей для архіву','Classifying articles for an archive']
        meta['id']='archive-'+key
        meta['desc']=[a+'. '+b for a,b in zip(data['topic'],meta['desc'])]
        write(conf,meta)
        data['rows'][1][2]=85
        write(spec_file,data)
        assert build().returncode!=0 and not (src/'dist').exists()
        data['expected']['games']=[347,349]
        data['expected']['extension'][1]=7060
        write(spec_file,data)
        rebuilt=build()
        assert rebuilt.returncode==0,rebuilt.stderr
        for lang in ['uk','en']:
            base=src/'dist'/('archive-'+key+'-'+lang)
            with ZipFile(str(base)+'-SCORM12.zip') as z:
                z.extractall(src/'preview')
            for file in [base.with_suffix('.html'),src/'preview/index.html']:
                pg.goto(file.as_uri())
                assert data['topic'][lang=='en'] in pg.inner_text('body')
                acts=exam_actions(pg) if key=='transfer' else PATHS[key].replace('15,0','17.14').replace('69,6','70,6').replace('fill24','fill25').replace('floor84','floor85').split()
                apply(pg,acts)
                assert pg.locator('.finish').count() and 'undefined' not in pg.inner_text('#run'),key
                if key=='game':assert '347' in pg.inner_text('.metrics')
    print(f"{len(IDS)} stale keys blocked, {len(IDS)} corrected builds, {len(IDS)*4} adapted HTML/SCO routes completed")


if __name__=='__main__':
    with sync_playwright() as p, TemporaryDirectory() as work:
        browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None)
        pg=browser.new_page()
        pg.set_default_timeout(5500)
        errors=[]
        pg.on('pageerror',lambda e:errors.append(str(e)))
        attempts(pg)
        enumerate_cases(pg)
        rebuild_trial(pg,Path(work))
        assert not errors,errors
        browser.close()

