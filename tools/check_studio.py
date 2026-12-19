"""Counterexamples and independent search for the third set of seven activities."""
import os,itertools
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from playwright.sync_api import sync_playwright
from check_site import BASE,apply,IDS


def bilingual_dominance_hint(browser):
    # Check the learner-facing correction and layout at both viewport sizes in each language.
    expected = {
        'uk': 'Домінування: не гірше за обома показниками й краще хоча б за одним. У цій парі B краща за обома.',
        'en': 'Dominance means no worse on either measure and better on at least one. In this pair, B improves both.',
    }
    for language, hint in expected.items():
        separator = '&' if '?' in BASE else '?'
        for width in (320, 1280):
            pg = browser.new_page(viewport={'width': width, 'height': 800})
            try:
                pg.goto(f'{BASE}{separator}lang={language}#blanks')
                pg.wait_for_selector('[data-do=fill0A]')
                assert pg.locator('html').get_attribute('lang') == language
                apply(pg, 'fill0A fill1120 fill212 check'.split())
                assert pg.locator('#run .warn').inner_text() == hint, (language, width)
                assert pg.evaluate('document.body.scrollWidth <= innerWidth'), (language, width)
                # Independent fixture: equal times allow dominance; an exact tie does not.
                assert pg.evaluate('''() => {
                    const d = model(spec).dom;
                    return d(['X', 180, 85], ['Y', 180, 84]) &&
                           !d(['Y', 180, 84], ['X', 180, 85]) &&
                           !d(['X', 180, 85], ['Z', 180, 85]);
                }'''), (language, width)
            finally:
                pg.close()
    print('W3 dominance hint and layout OK in both languages on narrow and wide viewports')

def controls(pg):
    def enter(name,first):
        pg.goto(BASE+'#'+name)
        pg.wait_for_selector('[data-do='+first+']')
    def do(path):
        apply(pg,path.split())
    def truth(s):
        assert pg.evaluate('Boolean('+s+')'),s
    enter('checklist','rule0')
    do('rule0 rule1 rule2 rule0')
    assert not pg.locator('[data-do=chooseB]').count()
    do('rule0 chooseD chooseA chooseB')
    truth('session.checklist.done && session.checklist.first==="D"')
    enter('blanks','fill0C')
    do('fill0A fill1120 fill212 check')
    truth('session.blanks.wrong===0')
    do('fill0C check')
    truth('session.blanks.wrong===1')
    do('fill160 check')
    truth('session.blanks.wrong===2')
    do('fill24 check')
    truth('session.blanks.done')
    enter('lab','predict1')
    do('predict1 cap299 floor92 record record cap300 floor84 record')
    truth('session.lab.samples.length===2 && !session.lab.samples[0][2].match(/[A-E]/)')
    assert not pg.locator('[data-do=result1]').count()
    do('cap299 record result3')
    truth('!session.lab.done')
    do('result1')
    truth('session.lab.done')
    enter('reflection','chooseD')
    do('chooseC entry=a save')
    truth('session.reflection.n===0 && session.reflection.bad')
    do('entry=sample save entry=sample save entry=sample save')
    truth("session.reflection.done && session.reflection.score===null")
    assert len(pg.locator('blockquote').all_text_contents())==3
    assert not pg.locator('blockquote b').count()
    print('Checklist, three gap diagnostics, controlled trials and escaped reflections OK')

def enumeration(pg):
    data=pg.evaluate("""()=>{
      function make(fn){
        const root=document.createElement('div')
        let state
        runModule(root,'uk',fn,null,s=>state=s)
        const hit=key=>{
          const el=root.querySelector('[data-do="'+key+'"]')
          if(!el||el.disabled)throw Error('Missing '+key)
          el.click()
        }
        return {state,hit,root}
      }
      let selections=[],pairs=[],routes=[]
      for(let n=0;n<32;n++){
        const {hit,state,root}=make(multiple)
        for(let i=4;i>=0;i--)if(n&(1<<i))hit('select'+'ABCDE'[i])
        if(n)hit('check')
        else if(!root.querySelector('[data-do=check]').disabled)throw Error('empty')
        if(state.done)selections.push(n)
      }
      for(let a of 'ABCDE')for(let b of 'ABCDE'){
        const {state,hit}=make(allocation)
        hit('a'+a);hit('b'+b);hit('check')
        pairs.push([a,b,state.done,state.bad])
      }
      for(let a of 'ABCDE'){
        const {state,hit}=make(adaptive)
        hit('start'+a)
        if(state.route!=='direct'){
          hit('fix'+a.replace(/[AC]/,'B'))
          if(state.ready)throw Error('premature progression')
          hit('fixD')
        }
        hit('againD')
        if(state.done)throw Error('incorrect retry')
        hit('againB')
        routes.push([a,state.route,state.done])
      }
      return {selections,pairs,routes}
    }""")
    rows=dict(A=(120,75,1),B=(180,84,2),C=(240,80,2),D=(300,92,4),E=(420,96,6))
    eligible=[k for k,(x,y,_) in rows.items() if x<=300 and y>=84]
    assert data['selections']==[sum(1<<list(rows).index(k) for k in eligible)]
    pairdata={(a,b):(x[1]+y[1],1 if x[0]>300 or y[0]>180 else 2 if x[2]+y[2]>5 else 0)
             for (a,x),(b,y) in itertools.product(rows.items(),repeat=2)}
    best=max(v for v,bad in pairdata.values() if not bad)
    assert len(data['pairs'])==len(pairdata)
    for a,b,done,kind in data['pairs']:
        v,bad=pairdata[a,b]
        expected=bad or (3 if v<best else 0)
        assert kind==expected and done==(expected==0),(a,b)
    assert data['routes']==[[k,'direct' if k=='D' else 'limit' if k=='E' else 'quality',True] for k in rows]
    print('32 response sets, 25 budget pairs, optimum',best,'and five diagnostic openings OK')

if __name__=='__main__':
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None)
        pg=browser.new_page(viewport={'width':360,'height':800})
        pg.set_default_timeout(10000)
        errors=[]
        pg.on('pageerror',lambda e:errors.append(str(e)))
        bilingual_dominance_hint(browser)
        controls(pg)
        enumeration(pg)
        assert not errors,errors
        browser.close()
