'use strict'
const $=id=>document.getElementById(id)
const {summary:s,rows}=JSON.parse($('data').textContent)
const labels={OK:'Без дефекту',FALSE:'Суперечність',AMBIGUOUS:'Дві правильні',WEAK:'Інша тема',UNSURE:'Невизначено'}
const routes={keep:'Збережено',hold:'На уточнення',candidate:'Кандидат на заміну',rollback:'Відкат'}
const guards={ok:'Пройдено',invalid:'Некоректний текст',multiple:'Кілька речень',repeated:'Повтор попередньої спроби',language:'Мова',copy:'Повтор оригіналу',duplicate:'Однакові альтернативи'}
const votes={TRUE:'Підтверджено',FALSE:'Суперечність',UNRELATED:'Немає підстав',YES:'Так',NO:'Ні'}
const mk=(tag,text,cls)=>{
  const n=document.createElement(tag)
  if(text!=null)n.textContent=text
  if(cls)n.className=cls
  return n
}
const pct=(n,d)=>(100*n/d).toLocaleString('uk-UA',{maximumFractionDigits:1})+'%'
const sign=n=>(n>0?'+':'')+n
function table(parent,head,body,wide=true){
  const frame=mk('div',null,wide?'viewport':''),t=mk('table')
  for(const [i,line] of [head,...body].entries()){
    const tr=mk('tr')
    for(const value of line)tr.append(mk(i?'td':'th',value))
    t.append(tr)
  }
  frame.append(t)
  parent.append(frame)
}
const a=s.scores.baseline,b=s.scores.decision,c=s.paired,r=s.repairs
$('verdict').textContent=(b.accepted?'Усі три пороги первинної перевірки досягнуто.':'Первинна перевірка 3.0 не виконала всіх трьох умов.')+' Точних рішень серед 120 карток — '+b.exact+' у 3.0 і '+a.exact+' у 2.9.'
$('verdict').classList.toggle('caution',!b.accepted)
for(const [k,title,n,limit,ok] of [['stopped','Зупинено дефектних',90,'від 86',b.stopped>=86],['false_holds','Хибні зупинки',30,'до 3',b.false_holds<=3],['diagnosed','Точна причина',90,'від 77',b.diagnosed>=77]]){
  const box=mk('div')
  box.append(mk('strong',title))
  for(const [name,val,colour] of [['2.9',a[k],'old'],['3.0',b[k],'new']]){
    const line=mk('div',null,'bar'),track=mk('div',null,'track'),bar=mk('div',null,colour)
    bar.style.width=(100*val/n)+'%'
    track.append(bar)
    line.append(mk('span',name),track,mk('span',val+' / '+n))
    box.append(line)
  }
  box.append(mk('small',pct(b[k],n)+' · ціль '+limit+' із '+n,ok?'good':'bad'))
  $('chart').append(box)
}
const panel=s.scores.panel
$('veto').classList.toggle('caution',!panel.accepted)
$('veto').textContent=(s.fit.selected?'Після арбітражу':'Допущеного арбітра немає')+' · зупинено '+panel.stopped+' із 90 дефектних і '+panel.false_holds+' із 30 контрольних карток. '+(panel.accepted?'Усі три пороги виконано.':'Спільне рішення не виконує всіх трьох умов.')
$('delta').textContent='Зміна кількості точних рішень — '+sign(c.difference)+'. За групами завдань покращення у '+c.more+', без змін у '+c.same+', погіршення у '+c.less+'. Центральні 95% із 10 000 повторних вибірок цілих груп дають різницю від '+sign(c.low)+' до '+sign(c.high)+'.'
for(const [key,name] of Object.entries({baseline:'2.9',decision:'3.0',independent:'Арбітр',panel:'3.0 з правом зупинки арбітром'})){
  const score=s.scores[key]
  if(!score)continue
  $('tables').append(mk('h3',name+' · '+score.exact+' точних рішень зі 120'))
  table($('tables'),['Еталон ↓ / Висновок →',...Object.values(labels)],Object.entries(score.confusion).map(([truth,row])=>[labels[truth],...Object.keys(labels).map(k=>row[k]||0)]))
  for(const [lang,methods] of Object.entries(s.languages)){
    const matrix=methods[key],hits=Object.entries(matrix).reduce((n,[t,row])=>n+(row[t]||0),0)
    $('tables').append(mk('p',(lang==='uk'?'Українська':'Англійська')+' · точних '+hits+'/60, хибних зупинок '+(15-(matrix.OK.OK||0))+'/15','muted'))
  }
}
$('arbiter').textContent=s.fit.selected?'Арбітром обрано '+s.fit.selected+'.':'Жоден кандидат не пройшов відбір. Заміни заблоковано.'
for(const [name,item] of Object.entries(s.fit.scores)){
  const el=mk('p')
  el.append(mk('strong',name+' · '+(item.failed.length?'відхилено':'допущено'),item.failed.length?'bad':'good'),mk('br'),
    mk('span','Єдина '+item.unique+'/12 · Обидві '+item.double+'/12 · Твердження '+item.claims+'/36','muted'))
  $('qualify').append(el)
}
table($('attempts'),['Спроба','Правок','Дві оцінки','Допуск'],r.rounds.map((v,i)=>[i+1,v.attempts,v.independent,v.passed]),false)
$('attempts').append(mk('small','Дві оцінки означають, що спробу перевірили обидві моделі.'))
$('target').textContent='Карток з правками — '+r.edited+', пропозицій — '+r.written+'. Серед допущених у потрібному полі '+r.advanced_right+', в іншому '+r.advanced_wrong+', на контролях '+r.controls_advanced+'.'
for(const [k,v] of Object.entries(routes)){
  const stat=mk('div',null,'stat')
  stat.append(mk('b',r.routes[k]||0),mk('span',v))
  $('stats').append(stat)
}
for(const [id,opts] of [['truth',labels],['route',routes]]){
  $(id).add(new Option('Усі',''))
  for(const [k,v] of Object.entries(opts))if(rows.some(x=>x[id]===k))$(id).add(new Option(v,k))
}
function findings(node,item){
  const detail=mk('details')
  detail.append(mk('summary','Висновки щодо відповідей і тверджень'))
  for(const [model,list] of Object.entries(item.votes)){
    detail.append(mk('strong',model))
    const pieces=item.task.feedback.split(/(?<=[.!?;])\s+|[\r\n]+/u).filter(v=>v.trim())
    for(const [k,value] of Object.entries(list)){
      const text=k.startsWith('option')?item.task.options[+k.slice(6)]:pieces[+k.slice(5)]
      detail.append(mk('p',text+' — '+votes[value],'muted'))
    }
  }
  node.append(detail)
}
function render(x){
  const card=$('card')
  card.replaceChildren()
  if(!x)return
  const t=x.task
  card.append(mk('hr'),mk('div',x.code+' · '+t.lang.toUpperCase()+' · Еталон — '+labels[x.truth],'kicker'),mk('h2',t.question),mk('div',x.evidence.text,'rule'))
  const grid=mk('div',null,'grid')
  const original=mk('div',null,'block'),evaluation=mk('div',null,'block')
  original.append(mk('h3','Початковий текст'))
  for(const [i,opt] of t.options.entries()){
    const letter='AB'[i]
    original.append(mk('p',letter+' · '+opt+(t.key===letter?' (ключ)':'')))
  }
  original.append(mk('p','Пояснення · '+t.feedback,'muted'))
  evaluation.append(mk('h3','Первинне рецензування'))
  for(const [name,k] of [['2.9','baseline'],['3.0','decision'],['Арбітр','independent']]){
    evaluation.append(mk('p',name+' · '+(labels[x[k]]||'Немає допуску'),x[k]===x.truth?'good':'bad'))
  }
  grid.append(original,evaluation)
  card.append(grid)
  findings(card,x)
  for(const [i,attempt] of x.attempts.entries()){
    const box=mk('div',null,'attempt')
    box.append(mk('div','Спроба '+(i+1)+' · '+(attempt.field==='feedback'?'Пояснення':'Неключова відповідь'),'kicker'),
      mk('h3',attempt.text||'Порожній текст'),
      mk('p','Технічний контроль · '+guards[attempt.guard]+' / 3.0 · '+(labels[attempt.primary]||'—')+' / Арбітр · '+(labels[attempt.independent]||'—')),
      mk('p',attempt.passed?'Два позитивні висновки й технічний допуск':'Спробу відхилено',attempt.passed?'good':'bad'))
    if(Object.keys(attempt.votes).length)findings(box,attempt)
    card.append(box)
  }
  let note=routes[x.route]
  if(x.decision==='OK'&&x.panel==='UNSURE')note+=x.truth==='OK'?' · додаткова зупинка контрольної картки':' · помилку пропустив первинний рецензент'
  if(x.truth==='OK'&&x.attempts.length)note+=' · зауваження до контрольної версії'
  if(x.right_field===false)note+=' · змінено інше поле, вихідна помилка лишилася'
  if(x.truth!=='OK'&&x.route==='keep')note+=' · пропущено внесений дефект'
  card.append(mk('div',note,'note'+((x.truth!=='OK'&&x.route==='keep')||x.right_field===false||x.truth==='OK'&&x.route!=='keep'?' caution':'')))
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
    const before=x.baseline===x.truth,after=x.decision===x.truth
    const mask={'':true,won:!before&&after,lost:before&&!after,miss:x.truth!=='OK'&&x.decision==='OK',risk:x.truth==='OK'&&x.attempts.length,veto:x.decision==='OK'&&x.panel==='UNSURE',retry:x.attempts.length>1}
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
$('cost').textContent=s.usage.calls+' запитів · '+s.usage.retries+' повторних спроб · '+s.assignments+' прив’язок до карток.'
table($('models'),['Модель','Запити','Вхідні токени','Вихідні токени','Секунди'],Object.entries(s.models).map(([n,m])=>[n,m.calls,m.input_tokens,m.output_tokens,m.seconds.toFixed(1)]))
$('signature').textContent='Відбиток журналу · '+s.journal
