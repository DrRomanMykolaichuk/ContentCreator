"""Counterexamples for the seven additional ungraded activities."""
import os
from playwright.sync_api import sync_playwright
from check_site import BASE, apply


def exercise(pg):
    def enter(name, first):
        pg.goto(BASE+'#'+name)
        pg.wait_for_selector('[data-do='+first+']')

    def steps(actions):
        apply(pg, actions.split())

    def check(expression):
        assert pg.evaluate('Boolean('+expression+')'), expression

    enter('glossary','term0')
    steps('lookup=zzzz')
    assert not pg.locator('[data-do^=term]:visible').count()
    steps('lookup= term0 term0')
    assert not pg.locator('[data-do=answer1]').count()
    steps('related answer2 answer1')
    check("session.glossary.first==='2' && session.glossary.done")

    enter('matching','pair0D')
    steps('pair0E pair1A pair2B pair3D check')
    check('session.matching.wrong && !session.matching.done')
    steps('pair3B pair2E pair0D check')
    check("session.matching.first==='EABD' && session.matching.done")

    enter('calculation','check')
    steps('utility=14.4 check')
    check('session.calculation.bad===2')
    steps('utility=69.58 check utility=69.59 check utility=68,01 check selectD')
    check('session.calculation.misses===3 && !session.calculation.done')
    steps('selectB')
    check('session.calculation.done')

    enter('dialogue','ask0')
    steps('choiceB propose ask2 ask1 propose ask0 choiceD propose')
    check('session.dialogue.before===0 && session.dialogue.message===4 && !session.dialogue.done')
    steps('choiceA propose')
    check('session.dialogue.message===5')
    steps('choiceB propose')
    check('session.dialogue.done')

    enter('stochastic','predD')
    steps('predD run run')
    check('session.stochastic.dup && session.stochastic.series.length===1')
    steps('size200 run')
    assert not pg.locator('#risk').count()
    steps('seed43 run size20 run seed89 run size200 run risk=75 check')
    check('session.stochastic.bad && !session.stochastic.done')
    series=pg.evaluate('session.stochastic.series')
    assert len(series)==6 and len({(a,b) for a,b,_,_ in series})==6
    for seed,n,count,frequency in series:
        x=seed
        late=0
        for _ in range(n):
            x=(1664525*x+1013904223)%2**32
            late+=int(x<2**30)
        assert (count,frequency)==(late,100*late/n)
    steps('risk=25 check')
    check('session.stochastic.done')
    steps("reset predB run")
    check("session.stochastic.series.length===1 && session.stochastic.series[0][0]===17")

    enter('quest','gate180')
    steps('gate180 hint gate300 gateE gateD gateD')
    check('session.quest.n===2 && session.quest.hints.length===1 && !session.quest.done')
    steps('gateB')
    check("session.quest.items.join(',')==='300,D,B' && session.quest.done")

    enter('conceptmap','from0')
    steps('from0 rel0 to0 add')
    check('session.conceptmap.error===1 && !session.conceptmap.edges.length')
    steps('from1 rel0 to0 add from2 rel0 to3 add')
    check('session.conceptmap.error===1 && session.conceptmap.edges.length===1')
    steps('rel2 add from1 rel1 to3 add check')
    check('session.conceptmap.error===2 && !session.conceptmap.done')
    steps('remove0 from0 rel0 to1 add check')
    check("session.conceptmap.done && session.conceptmap.edges.join(',')==='223,113,001'")
    print('Seven negative and recovery paths, six independent frequency checks OK.')


if __name__=='__main__':
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None)
        pg=browser.new_page(viewport={'width':360,'height':800})
        pg.set_default_timeout(6500)
        errors=[]
        pg.on('pageerror', lambda e:errors.append(str(e)))
        exercise(pg)
        assert not errors,errors
        browser.close()
