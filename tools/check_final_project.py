import itertools,json,os,sys
from tempfile import TemporaryDirectory
from pathlib import Path
from playwright.sync_api import sync_playwright
from lxml import etree
base=Path(sys.argv[1] if len(sys.argv)>1 else '.').resolve()
sys.path.insert(0,str(base/'tools'))
from check_site import MOCK
S=base/'site'
code=(S/'model.js').read_text()+(S/'engine.js').read_text()+(S/'content-final-project.js').read_text()
spec=json.loads((S/'spec.json').read_text())
assert [s for s in itertools.permutations('BRC') if s.index('R')==s.index('B')+1 and s[0]!='C']==[tuple('BRC')]
entries={'matchingpairsgame':'matchingPairsGame','logicpuzzle':'logicPuzzle','projectworktemplate':'projectWorkTemplate'}
def action(pg,id):return pg.locator('[data-do="'+id+'"]')
def status(pg):return pg.evaluate("window.db?.['cmi.core.lesson_status']")
with sync_playwright() as p, TemporaryDirectory() as tmp:
 b=p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH','/tmp/chromium'))
 for l in ('uk','en'):
  generator=b.new_page()
  generator.evaluate("(source)=>{(0, eval)(source)}",(S/'export.js').read_text())
  for id,entry in entries.items():
   cfg={'id':id,'entry':entry,'code':id,'names':[entry]*2,'desc':[entry]*2,'outcomes':[entry]*2}
   scenarios=[False,True]
   for sco in scenarios:
    target=Path(tmp)/f'{l}-{id}-{int(sco)}.html'
    txt=generator.evaluate('([cfg,l,spec,code,css,sco])=>renderDoc(cfg,l,spec,code,css,sco)',[cfg,l,spec,code,(S/'style.css').read_text(),sco])
    target.write_text(txt)
    pg=b.new_page(viewport={'width':320,'height':850},accept_downloads=True)
    if sco: pg.add_init_script(MOCK.replace('STATE','{}'))
    errors=[];pg.on('pageerror',lambda error:errors.append(str(error)))
    pg.goto(target.as_uri())
    if id=='matchingpairsgame':
     assert pg.locator('[data-do^=pair-card]').count()==8
     deck=pg.evaluate("JSON.parse(db['cmi.suspend_data']).s.deck") if sco else None
     if deck is None:
      pg2=b.new_page();pg2.add_init_script(MOCK.replace('STATE','{}'))
      other=next(Path(tmp).glob(f'{l}-{id}-1.html'),None)
      pg.evaluate('()=>{let state; runModule(document.querySelector("#run"),document.documentElement.lang,matchingPairsGame,null,s=>{window.sample=s});}')
      deck=pg.evaluate('window.sample.deck')
      pg2.close()
     assert sorted(deck)==list(range(8))
     cards=[action(pg,'pair-card'+str(i)) for i in range(8)]
     cards[0].focus();assert pg.evaluate('document.activeElement.dataset.do')=='pair-card0';pg.keyboard.press('Enter')
     idx=next(i for i in range(1,8) if deck[i]%4!=deck[0]%4)
     cards[idx].click();assert pg.locator('.notice.warn').count()==1
     pg.keyboard.press('Enter') # Explicit mismatch recovery receives focus.
     assert cards[0].is_enabled()
     for pair in range(4):
      a,c=(deck.index(pair),deck.index(pair+4))
      cards[a].click();cards[c].click()
      parity=(17+pair)%2
      action(pg,'pair-reason'+str(1-parity)).click()
      assert pg.locator('.notice.warn').count()==1
      action(pg,'pair-reason'+str(parity)).click()
      assert cards[a].is_disabled() and cards[c].is_disabled()
     assert action(pg,'pair-finish').is_enabled();action(pg,'pair-finish').click()
     if not sco:
      action(pg,'reset').click();assert pg.evaluate('window.sample.deck')!=deck
    elif id=='logicpuzzle':
     slots=pg.locator('[data-puzzle-slot]')
     action(pg,'logic-check').click();assert pg.locator('.notice.warn').count()
     for order,expected in [('CBR',[True,False]),('BCR',[False,True]),('BRC',[True,True])]:
      for i,key in enumerate(order):slots.nth(i).select_option(key)
      if sco:assert pg.evaluate("JSON.parse(db['cmi.suspend_data']).s.order")==list(order)
      action(pg,'logic-check').click()
      actual=pg.locator('[data-puzzle-feedback] strong').all_inner_texts()
      assert [x.startswith(('Satisfied','Виконано')) for x in actual]==expected
    else:
     action(pg,'project-finish').click();assert pg.locator('.notice.warn').count()
     inputs=pg.locator('textarea')
     for i in range(4):inputs.nth(i).fill('Проєкт <test attr="restricted"> & №'+str(i))
     if sco:
      state=pg.evaluate("({ ...db, 'cmi.core.entry':'resume' })")
      pg.close()
      pg=b.new_page(viewport={'width':320,'height':850},accept_downloads=True)
      pg.add_init_script(MOCK.replace('STATE',json.dumps(state)))
      pg.goto(target.as_uri())
      assert pg.locator('textarea').first.input_value()=='Проєкт <test attr="restricted"> & №0'
     with pg.expect_download() as dl:action(pg,'project-export').click()
     assert 'Проєкт <test attr="restricted"> & №0' in dl.value.path().read_text()
     action(pg,'project-finish').click()
     assert pg.locator('textarea[readonly]').count()==4
    if id!='matchingpairsgame' or sco:
     assert pg.locator('.finish').count()==1 and '/100' not in pg.locator('.finish').inner_text()
    if sco:assert status(pg)=='completed' and not pg.evaluate("db['cmi.core.score.raw']")
    assert pg.evaluate('document.documentElement.scrollWidth<=innerWidth'),(id,l,sco)
    assert not errors,errors
    print(l,id,'SCORM' if sco else 'offline', 'OK', flush=True)
    pg.close()
  generator.close()
 b.close()
