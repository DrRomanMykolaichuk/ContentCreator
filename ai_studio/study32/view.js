'use strict'
const $=id=>document.getElementById(id)
const {summary:s,rows,probes,examples}=JSON.parse($('data').textContent)
/*__ELEMENTS__*/
const a=s.scores.panel31,b=s.scores.decision,c=s.paired,r=s.repairs
const versions={baseline_panel:'3.0',panel31:'3.1',without_rules:'3.2 без правил',decision:'3.2'}
const family={arithmetic:'Арифметика',negation:'Заперечення',other:'Інші факти'}
const flags={operator:'змінено операцію',value:'хибний результат',order:'змінено порядок операндів',negation:'змінено заперечення',undefined:'ділення на нуль'}
const ev={SUPPORTED:'підтверджено',REFUTED:'спростовано',UNKNOWN:'недостатньо підстав'}
const stop={candidate:'Кандидат на заміну',cycle:'Повтор тексту',protected:'Зауваження до незмінного поля',fact:'Суперечність у тексті',exhausted:'Цитати вичерпано',limit:'Ліміт вичерпано'}
const quality={PLAUSIBLE:'правдоподібно',REJECT:'відхилено'}
const screens=x=>Object.entries(x.screen).map(([m,v])=>m+' — '+quality[v]).join(' · ')||'Немає оцінок'
const value=(row,k)=>labels[row[k]]||'—'
$('verdict').textContent=(b.accepted?'Усі три умови виконано. ':'Виконано не всі умови. ')+'Точних рішень зі 120 у версії 3.2 — '+b.exact+' ('+pct(b.exact,120)+'), у 3.1 — '+a.exact+' ('+pct(a.exact,120)+'), у 3.0 — '+s.scores.baseline_panel.exact+'.'
$('verdict').classList.toggle('caution',!b.accepted)
for(const [key,title,max,goal,ok] of [
  ['stopped','Зупинено дефектних',90,'від 86',b.stopped>=86],
  ['false_holds','Хибні зупинки',30,'не більше 3',b.false_holds<=3],
  ['diagnosed','Точна причина',90,'від 77',b.diagnosed>=77]]){
  const col=mk('div')
  col.append(mk('strong',title))
  for(const [name,n,cls] of [['3.1',a[key],'old'],['3.2',b[key],'new']]){
    const line=mk('div',null,'bar'),track=mk('div',null,'track'),bar=mk('div',null,cls)
    bar.style.width=(100*n/max)+'%'
    track.append(bar)
    line.append(mk('span',name),track,mk('span',n+' / '+max))
    col.append(line)
  }
  col.append(mk('small',pct(b[key],max)+' · ціль '+goal,ok?'good':'bad'))
  $('chart').append(col)
}
const clean=s.transitions.panel31.OK
const sensitivity=s.exploratory_without_pair
$('sensitivity').textContent='Оцінка еквівалентності змінила '+sensitivity.changed+' рішень. Здобуто точних діагнозів — '+sensitivity.gained+', втрачено — '+sensitivity.lost+'. Без її пріоритету точних рішень було б '+sensitivity.exact+' зі 120, зупинок дефектних карток — '+sensitivity.stopped+' із 90, хибних зупинок — '+sensitivity.false_holds+' із 30.'
$('delta').textContent='Зміна кількості точних рішень — '+sign(c.difference)+'. За групами завдань поліпшення у '+c.more+', без змін у '+c.same+', погіршення у '+c.less+'. Центральні 95% різниць у 10 000 повторних вибірок лежать між '+sign(c.low)+' та '+sign(c.high)+'. Знято хибних зупинок — '+clean.now_clear+', нових — '+clean.now_stopped+'.'
const names=Object.values(versions),methods=Object.keys(versions)
table($('tables'),['Метод','Зупинено / 90','Хибні / 30','Причина / 90','Точних / 120'],methods.map(k=>[versions[k],...['stopped','false_holds','diagnosed','exact'].map(v=>s.scores[k][v])]))
table($('tables'),['Група',...names],[['Українська / 60',s.language.uk],['Англійська / 60',s.language.en],['Перша частина / 15',s.positions['1']],['Друга частина / 15',s.positions['2']]].map(([n,stats])=>[n,...methods.map(k=>stats[k])]))
for(const k of methods){
  $('tables').append(mk('h3',versions[k]+' · діагнози'))
  table($('tables'),['Еталон ↓ / Оцінка →',...Object.values(labels)],Object.entries(s.scores[k].confusion).map(([l,v])=>[labels[l],...Object.keys(labels).map(key=>v[key]||0)]))
}
const was=a.confusion.WEAK,now=b.confusion.WEAK
$('topics').textContent='У 3.1 стороннє пояснення розпізнано на '+(was.WEAK||0)+' картках із 30, у 3.2 — на '+(now.WEAK||0)+'. Помилково названо суперечністю у 3.1 — '+(was.FALSE||0)+', у 3.2 — '+(now.FALSE||0)+'.'
$('hypothesis').textContent=s.hypothesis?'На цій серії плутанина зменшилася, а точність розпізнавання сторонньої теми зросла.':'Гіпотеза щодо розпізнавання сторонньої теми не отримала повної підтримки.'
$('hypothesis').classList.toggle('caution',!s.hypothesis)
$('formal').textContent='Без перевірки арифметики й заперечень точних рішень — '+s.scores.without_rules.exact+' зі 120. Після перевірки — '+b.exact+'.'
table($('families'),['Завдання','3.1','Без правил','3.2'],Object.entries(family).map(([k,n])=>[n,...methods.slice(1).map(m=>s.families[k][m])]),false)
for(const [k,v] of Object.entries(routes)){
  const stat=mk('div',null,'stat')
  stat.append(mk('b',r.routes[k]||0),mk('span',v))
  $('stats').append(stat)
}
table($('attempts'),['Раунд','Спроб','Дві оцінки','Допущено'],r.rounds.map((v,i)=>[i+1,v.attempts,v.independent,v.passed]),false)
$('attempts').append(mk('p','Дострокових відкатів — '+r.early+'. Невикористаних спроб до ліміту — '+r.unused_slots+'.','muted'))
$('screen').append(mk('p','Зіставна довжина і два схвалення правдоподібності — '+r.credible+' з '+r.distractors+' запропонованих альтернатив. Додаткових відмов за цими умовами — '+r.screen_veto+'.'),
  mk('p','Серед додаткових відмов лише через довжину — '+r.veto_length_only+', лише за оцінкою моделей — '+r.veto_judges_only+', з обох причин — '+r.veto_both+'.'),
  mk('p','Оцінено обома моделями — '+r.screened+'. Кількість відмов за моделями · '+Object.entries(r.rejections).map(([k,v])=>k+' — '+v).join(', ')+'.','muted'),
  mk('p','Кандидатів у полі з відомим дефектом — '+r.advanced_right+', в іншому полі — '+r.advanced_wrong+', на правильних картках — '+r.controls_advanced+'.','mini'))
table($('outcomes'),['Еталон',...Object.values(routes)],Object.entries(s.by_truth).map(([k,v])=>[labels[k],...Object.keys(routes).map(key=>v[key]||0)]))
function findings(node,x,initial){
  const box=mk('details')
  box.append(mk('summary',initial?'Вихідні голоси 3.0 та 3.1':'Голоси після зміни'))
  for(const [model,list] of Object.entries(x.votes)){
    box.append(mk('h3',model))
    if(initial)box.append(mk('p','Ціле речення · '+votes[x.whole[model].claim0]))
    for(const [slot,v] of Object.entries(list)){
      const text=slot.startsWith('option')?x.task.options[+slot.slice(6)]:x.parts[+slot.slice(5)]
      box.append(mk('p',text+' — '+votes[v],'muted'))
    }
  }
  for(const [slot,v] of Object.entries(x.checks||{})){
    const item=slot.startsWith('option')?x.task.options[+slot.slice(6)]:x.parts[+slot.slice(5)]
    box.append(mk('p','Уточнення Gemma 4 · '+item+' — '+votes[v]))
  }
  node.append(box)
}
function inspect(node,x){
  const t=x.task,w=x.review
  node.append(mk('h3',t.question),mk('div',x.evidence.text,'rule'))
  const grid=mk('div',null,'grid'),left=mk('div',null,'block'),right=mk('div',null,'block')
  for(const [i,option] of t.options.entries()){
    const key='AB'[i]
    left.append(mk('p',key+' · '+option+(t.key===key?' (ключ)':'')))
  }
  left.append(mk('p',t.feedback,'muted'))
  for(const k of methods)right.append(mk('p',versions[k]+' · '+value(x,k),x.truth?(x[k]===x.truth?'good':'bad'):''))
  if(x.decision!==x.without_pair)right.append(mk('p','Додатковий аналіз без пріоритету еквівалентності · '+value(x,'without_pair'),'mini'))
  grid.append(left,right)
  node.append(grid,mk('p','3.2 · '+(w.off_topic?'стороння тема, контекстні запити пропущено':'пояснення пройшло тематичну перевірку')+' · '+(w.pair==='SAME'?'альтернативи визнано еквівалентними':'альтернативи визнано різними'),'headline'))
  for(const [i,text] of x.parts.entries()){
    const code=w.conflicts[i],reply=w.context['claim'+i]
    if(reply)node.append(mk('p',text+' — '+votes[reply]+(code?' · правило — '+flags[code]:''),code?'bad':'muted'))
  }
  findings(node,x,true)
}
function render(x){
  const card=$('card')
  card.replaceChildren()
  if(!x)return
  const title=x.code+' · '+x.task.lang.toUpperCase()+' · Еталон — '+labels[x.truth]+(x.position?' · '+family[x.family]+', частина '+x.position:'')
  card.append(mk('hr'),mk('div',title,'kicker'))
  inspect(card,x)
  for(const [i,v] of x.attempts.entries()){
    const box=mk('div',null,'attempt')
    box.append(mk('div','Спроба '+(i+1)+' · '+(v.field==='feedback'?'Пояснення':'Хибна альтернатива'),'kicker'),mk('h3',v.text||'Порожня відповідь'),
      mk('p','Технічний контроль · '+(guards[v.guard]||v.guard)+'. Рецензент · '+value(v,'primary')+'. Арбітр · '+value(v,'independent')+'. Звірка з джерелом · '+(ev[v.audit]||'пропущено')+'.'))
    if(v.field==='distractor')box.append(mk('p','Довжина · '+(v.shape?'зіставна':'неприйнятна')+'. '+screens(v),v.credible?'muted':'bad'))
    box.append(mk('p',stop[v.stop]||'Потрібна наступна спроба',v.passed?'good':'bad'))
    if(v.parts.length)findings(box,v,false)
    card.append(box)
  }
  let note=routes[x.route]
  if(x.truth==='OK'&&x.route!=='keep')note+=' · правильну картку зупинено'
  if(x.truth!=='OK'&&x.route==='keep')note+=' · пропущено відомий дефект'
  if(x.right_field===false)note+=' · змінено інше поле'
  card.append(mk('div',note,'note'+(note===routes[x.route]?'':' caution')))
}
let list=[]
function pick(){
  const i=$('pick').selectedIndex
  $('prev').disabled=i<1
  $('next').disabled=i<0||i>=list.length-1
  $('pick').disabled=i<0
  $('count').textContent=list.length?'Картка '+(i+1)+' з '+list.length+' · усього 120':'За цими умовами карток немає'
  render(list[i])
}
function filter(){
  const truth=$('truth').value,route=$('route').value,q=$('search').value.trim().toLowerCase()
  list=rows.filter(x=>{
    const before=x.panel31===x.truth,after=x.decision===x.truth
    const mask={'':true,won:!before&&after,lost:before&&!after,miss:x.truth!=='OK'&&x.decision==='OK',risk:x.truth==='OK'&&x.route!=='keep',
      early:x.route==='rollback'&&x.attempts.length<3,topic:x.review.off_topic,rule:x.review.conflicts.some(Boolean),changed:x.decision!==x.without_rules,
      override:x.decision!==x.without_pair,
      screen:x.attempts.some(a=>a.screen_veto),[x.family]:x.truth==='FALSE'}
    return (!truth||truth===x.truth)&&(!route||route===x.route)&&mask[$('diff').value]&&
      [x.code,x.task.question,x.task.feedback,...x.task.options,x.evidence.text,...x.attempts.map(a=>a.text)].join(' ').toLowerCase().includes(q)
  })
  $('pick').replaceChildren(...list.map(x=>new Option(x.code+' · '+x.target+' · '+labels[x.truth],x.code)))
  pick()
}
for(const id of ['truth','route','diff','search'])$(id).oninput=filter
$('reset').onclick=()=>{for(const id of ['truth','route','diff','search'])$(id).value='';filter()}
$('prev').onclick=()=>{$('pick').selectedIndex--;pick()}
$('next').onclick=()=>{$('pick').selectedIndex++;pick()}
$('pick').onchange=pick
filter()
for(const x of probes){
  const el=mk('details')
  el.append(mk('summary',x.code+' · 3.1 — '+value(x,'panel31')+' → 3.2 — '+value(x,'decision')))
  inspect(el,x)
  $('probes').append(el)
}
for(const x of examples){
  const el=mk('div',null,'block')
  el.append(mk('h3',x.code),mk('p',x.text),mk('p',screens(x),'muted'),mk('p','Довжина · '+(x.shape?'зіставна':'неприйнятна')),mk('strong',x.credible?'Допущено':'Заблоковано'))
  $('examples').append(el)
}
$('fit').textContent='Калібрування на 48 окремих картках. Арбітр серії — '+(s.judge||'немає допуску')+'.'
table($('calibration'),['Модель','Одна відповідь / 12','Дві / 12','Твердження / 36'],Object.entries(s.fit.scores).map(([name,m])=>[name,m.unique,m.double,m.claims]).concat([['Мінімум',10,9,24]]))
$('cost').textContent=s.usage.calls+' запитів · '+s.assignments+' прив’язок до карток · '+s.usage.retries+' повторів після збою.'
table($('models'),['Модель','Запити','Вхідні токени','Вихідні токени','Секунди'],Object.entries(s.models).map(([n,m])=>[n,m.calls,m.input_tokens,m.output_tokens,m.seconds.toFixed(1)]))
$('signature').textContent='Відбиток журналу · '+s.journal
