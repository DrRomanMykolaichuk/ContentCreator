'use strict'
const $=id=>document.getElementById(id)
const {summary:s,rows,challenge}=JSON.parse($('data').textContent)
/*__ELEMENTS__*/const a=s.scores.baseline_panel,b=s.scores.decision,c=s.paired,r=s.repairs
$('verdict').textContent=(b.accepted?'Усі три пороги після арбітражу досягнуто.':'Після арбітражу 3.1 виконано не всі умови.')+' Точних рішень серед 120 карток — '+b.exact+' у 3.1 і '+a.exact+' у 3.0.'
$('verdict').classList.toggle('caution',!b.accepted)
for(const [k,title,n,limit,ok] of [['stopped','Зупинено дефектних',90,'від 86',b.stopped>=86],['false_holds','Хибні зупинки · краще менше',30,'до 3',b.false_holds<=3],['diagnosed','Точна причина',90,'від 77',b.diagnosed>=77]]){
  const box=mk('div')
  box.append(mk('strong',title))
  for(const [name,val,colour] of [['3.0',a[k],'old'],['3.1',b[k],'new']]){
    const line=mk('div',null,'bar'),track=mk('div',null,'track'),bar=mk('div',null,colour)
    bar.style.width=(100*val/n)+'%'
    track.append(bar)
    line.append(mk('span',name),track,mk('span',val+' / '+n))
    box.append(line)
  }
  box.append(mk('small',pct(b[k],n)+' · ціль '+limit+' із '+n,ok?'good':'bad'))
  $('chart').append(box)
}
const z=s.disputes,controls=s.transitions.baseline_panel.OK
$('controls').textContent='Контрольні картки · знято хибних зупинок попередньої версії — '+controls.now_clear+', додалося нових — '+controls.now_stopped+'. Хибних зупинок, спільних для обох версій, — '+(b.false_holds-controls.now_stopped)+'.'
$('controls').classList.toggle('caution',b.false_holds>3)
$('veto').textContent='Карток із розбіжностями — '+z.cards+', спірних оцінок — '+z.slots+'. До уточнення Gemma 4 дала '+s.scores.primary.exact+' точних рішень зі 120. Після уточнення виправлено '+z.won+' рішень і втрачено '+z.lost+' точних рішень. Повторний запит до Gemma 4 не дає третього незалежного голосу.'
for(const [k,title] of [['baseline_panel','Спільні рішення 3.0 → 3.1'],['primary','3.1 до та після уточнення']]){
  $('tables').append(mk('h3',title))
  table($('tables'),['Еталон','Нові зупинки','Знято зупинок','Стали точними','Втратили точність'],
    Object.entries(s.transitions[k]).map(([name,v])=>[labels[name],v.now_stopped,v.now_clear,v.now_exact,v.lost_exact]))
}
$('delta').textContent='Зміна кількості точних рішень — '+sign(c.difference)+'. За групами завдань покращення у '+c.more+', без змін у '+c.same+', погіршення у '+c.less+'. Центральні 95% із 10 000 повторних вибірок цілих груп дають різницю від '+sign(c.low)+' до '+sign(c.high)+'.'
for(const [key,name] of Object.entries({baseline:'3.0 · Gemma 4',baseline_panel:'3.0 · спільне',primary:'3.1 · Gemma 4',decision:'3.1 · спільне'})){
  const score=s.scores[key]
  if(!score)continue
  $('tables').append(mk('h3',name+' · '+score.exact+' точних рішень зі 120'))
  table($('tables'),['Еталон ↓ / Висновок →',...Object.values(labels)],Object.entries(score.confusion).map(([truth,row])=>[labels[truth],...Object.keys(labels).map(k=>row[k]||0)]))
  $('tables').append(mk('p','Точних рішень українською '+s.language.uk[key]+'/60, англійською '+s.language.en[key]+'/60. Правильно визначено суперечність у першій частині на '+s.positions['1'][key]+'/15 картках, у другій — на '+s.positions['2'][key]+'/15.','muted'))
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
const stops={protected:'Зауваження до незмінного поля',cycle:'Повтор тексту',limit:'Досягнуто ліміту',exhausted:'Цитати вичерпано',candidate:'Кандидат на заміну'}
const verdicts={SUPPORTED:'Підтверджено',REFUTED:'Спростовано',UNKNOWN:'Недостатньо підстав'}
$('stops').textContent='Достроково припинено '+r.early+' серій з відкатом. Невикористаних спроб до ліміту — '+r.unused_slots+'. Це верхня межа потенційної економії. '+Object.entries(r.stops).map(([k,v])=>stops[k]+' — '+v).join('. ')
$('source').textContent='Редактор вибирає ціле речення з правила або генерує неправильну відповідь. Для речення потрібне підтвердження джерелом, для альтернативи — спростування. Звірку проводить арбітр окремим запитом. Вона відхилила '+r.extra_veto+' технічно коректних спроб із двома схвальними оцінками.'
table($('outcomes'),['Еталон',...Object.values(routes)],Object.entries(s.by_truth).map(([k,v])=>[labels[k],...Object.keys(routes).map(key=>v[key]||0)]))
function findings(node,item){
  const detail=mk('details')
  detail.append(mk('summary','Висновки щодо відповідей і тверджень'))
  for(const [model,list] of Object.entries(item.votes)){
    detail.append(mk('h3',model))
    if(item.whole){
      const full=Object.entries(item.whole[model]).filter(([k])=>k.startsWith('claim')).map(([,v])=>votes[v])
      detail.append(mk('p','3.0 · ціле речення — '+full.join(' / ')))
    }
    for(const [k,value] of Object.entries(list)){
      const text=k.startsWith('option')?item.task.options[+k.slice(6)]:item.parts[+k.slice(5)]
      detail.append(mk('p',text+' — '+votes[value],'muted'))
    }
  }
  for(const [k,v] of Object.entries(item.checks||{})){
    const text=k.startsWith('option')?item.task.options[+k.slice(6)]:item.parts[+k.slice(5)]
    detail.append(mk('p','Повторна оцінка Gemma 4 · '+text+' — '+votes[v]))
  }
  node.append(detail)
}
$('reference').textContent=challenge[0].evidence.text
for(const x of challenge){
  const el=mk('div',null,'block')
  el.append(mk('h3',x.code==='N01a-bad'?'Хибна правка':'Цитата з правила'),mk('p',x.task.feedback))
  for(const name of Object.keys(x.before))el.append(mk('p',name+' · '+labels[x.before[name]]+' → '+labels[x.after[name]],'muted'))
  el.append(mk('p','Точна цитата · '+(x.anchor?'так':'ні')+'. Звірка · '+(verdicts[x.audit]||'—')),mk('strong',x.passed?'Допущено':'Заблоковано',x.passed===x.anchor?'good':'bad'))
  findings(el,x)
  $('challenge').append(el)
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
  evaluation.append(mk('h3','Рішення до редагування'))
  for(const [name,k] of [['3.0 · спільне','baseline_panel'],['3.1 · Gemma 4','primary'],['3.1 · арбітр','independent'],['3.1 · спільне','decision']]){
    evaluation.append(mk('p',name+' · '+(labels[x[k]]||'Немає допуску'),x[k]===x.truth?'good':'bad'))
  }
  if(x.position)evaluation.append(mk('p','Помилкова частина за планом · '+x.position,'muted'))
  grid.append(original,evaluation)
  card.append(grid)
  findings(card,x)
  for(const [i,attempt] of x.attempts.entries()){
    const box=mk('div',null,'attempt')
    box.append(mk('div','Спроба '+(i+1)+' · '+(attempt.field==='feedback'?'Пояснення':'Неключова відповідь'),'kicker'),
      mk('h3',attempt.text||'Порожній текст'),
      mk('p','Технічний контроль · '+(guards[attempt.guard]||attempt.guard)+' / 3.1 · '+(labels[attempt.primary]||'—')+' / Арбітр · '+(labels[attempt.independent]||'—')),
      mk('p','Звірка з правилом · '+(verdicts[attempt.audit]||'пропущено')+' · '+(attempt.verified?'допуск':'без допуску')),
      mk('p',stops[attempt.stop]||'Повторна спроба',attempt.passed?'good':'bad'))
    if(Object.keys(attempt.votes).length)findings(box,attempt)
    card.append(box)
  }
  if(x.route==='candidate'){
    const tip=x.attempts.at(-1).field==='feedback'?'Чи пояснює цитата саме відповідь, чи тільки повторює інший факт із правила?':'Чи правдоподібна хибна альтернатива для слухача? Зіставте її довжину, граматичну форму й зміст із правильною.'
    card.append(mk('p',tip,'muted'))
  }
  let note=routes[x.route]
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
    const before=x.baseline_panel===x.truth,after=x.decision===x.truth
    const mask={'':true,won:!before&&after,lost:before&&!after,miss:x.truth!=='OK'&&x.decision==='OK',risk:x.truth==='OK'&&x.route!=='keep',
      recovered:x.truth==='OK'&&!before&&after,newrisk:x.truth==='OK'&&before&&!after,
      early:x.route==='rollback'&&x.attempts.length<3,disputed:Object.keys(x.checks).length,first:x.position===1,last:x.position===2,
      veto:x.attempts.some(a=>a.double_ok&&!a.verified),retry:x.attempts.length>1}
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
$('cost').textContent=s.usage.calls+' запитів · '+s.usage.retries+' повторів через збій · '+s.assignments+' прив’язок до карток.'
table($('models'),['Модель','Запити','Вхідні токени','Вихідні токени','Секунди'],Object.entries(s.models).map(([n,m])=>[n,m.calls,m.input_tokens,m.output_tokens,m.seconds.toFixed(1)]))
$('signature').textContent='Відбиток журналу · '+s.journal
