'use strict'
const $=id=>document.getElementById(id)
const {summary:s,rows}=JSON.parse($('data').textContent)
/*__ELEMENTS__*/
const methods={baseline_panel:'3.0',panel31:'3.1',panel32:'3.2',decision:'3.3'}
const words={...votes,FIRST:'лише A',SECOND:'лише B',BOTH:'обидві',NEITHER:'жодна',BAD_EXPLANATION:'помилка пояснення',SUPPORTED:'підтверджено',REFUTED:'спростовано',UNKNOWN:'недостатньо підстав'}
const flags={order:'порядок операндів',operator:'зміна операції',value:'числовий результат',negation:'заперечення',undefined:'ділення на нуль'}
const reasons={...guards,unanchored:'текст поза джерелом','implausible response':'слабка альтернатива','fact conflict':'фактична суперечність','full card':'вето за цілою карткою'}
const explain=reason=>reason.split(', ').map(x=>x.startsWith('source ')?'звірка з джерелом — '+words[x.slice(7)]:reasons[x]||labels[x]||x).join(', ')
const roles={answers:'Відповіді',explanation:'Пояснення'}
const score=s.scores.decision,rep=s.repairs
const order=Object.keys(methods)
for(const key of order){
  const x=s.scores[key],bar=mk('div',null,'bar'),track=mk('div',null,'track')
  const fill=mk('div',null,key==='decision'?'new':'old')
  fill.style.width=x.exact/1.2+'%'
  track.append(fill)
  bar.append(mk('span',methods[key]),track,mk('b',x.exact+' · '+pct(x.exact,120)))
  $('methods').append(bar)
}
const lim=s.config.limits
table($('criteria'),['Критерій','Ціль','Факт'],[
 ['Точні рішення','≥ '+lim.exact,score.exact+'/120'],
 ['Зупинені дефекти','≥ '+lim.stopped,score.stopped+'/90'],
 ['Хибні зупинки','≤ '+lim.false_holds,score.false_holds+'/30']
],false)
$('reportState').append(mk('p',score.accepted?'Виконано всі три умови на цьому наборі.':'Не всі умови виконано. Режим залишається експериментальним.',score.accepted?'note':'note caution'))
table($('scores'),['Версія','Зупинено / 90','Хибні / 30','Точна причина / 90','Разом точних / 120','Невизначено'],
 order.map(k=>{const a=s.scores[k];return [methods[k],a.stopped,a.false_holds,a.diagnosed,a.exact,a.unsure]}))
const parts={...labels,uk:'Українська',en:'Англійська',arithmetic:'Арифметика',negation:'Заперечення',other:'Інша зміна факту'}
table($('strata'),['Точні рішення','Карток',...Object.values(methods)],
 [s.by_truth,s.language,s.subtypes].flatMap((group,i)=>Object.entries(group).map(([k,v])=>[parts[k],[30,60,10][i],...order.map(m=>v[m])])))
table($('pairs'),['Порівняння','Різниця','Межі 95%','Краще','Однаково','Гірше'],
 order.slice(0,-1).map(k=>{const c=s.paired[k];return ['3.3 − '+methods[k],sign(c.difference),sign(c.low)+' … '+sign(c.high),c.more,c.same,c.less]}))
$('roles').append(mk('p','Карток із додатковим арбітражем — '+s.arbitration.cards+' зі 120. Одну картку можна передати на обидві перевірки.'))
table($('roles'),['Роль','Додаткова модель','Точних на калібруванні','Карток'],Object.entries(roles).map(([k,label])=>{
 const f=s.fit.specialists[k]
 return [label,f.model,Object.values(f.scores[f.model]).reduce((x,y)=>x+y,0)+' / '+(k==='answers'?24:36),s.arbitration.tasks[k]]
}))
table($('roles'),['Роль','Точних голосів на серії','Залежних рішень','З них точних'],Object.entries(roles).map(([k,label])=>{
 const f=s.arbitration.sensitivity[k]
 return [label,f.role_correct+' / '+s.arbitration.tasks[k],f.pivotal,f.pivotal_exact]
}))
$('roles').append(mk('p','Додатковий аналіз. Рішення вважаємо залежним від голосу, якщо заміна лише цього голосу на іншу допустиму відповідь могла змінити діагноз. Точність голосу оцінюємо за окремим завданням арбітра.'))
const routesText=Object.entries(routes).map(([k,l])=>l+' · '+(rep.routes[k]||0))
$('rounds').append(mk('p',routesText.join('   /   ')),mk('p','Для '+rep.edited+' карток зроблено '+rep.written+' спроб. Цілу картку повторно перевірено '+rep.full_checked+' разів. Додаткових відмов після всіх інших перевірок — '+rep.full_veto+'.'))
table($('rounds'),['Раунд','Спроб','Два рецензенти','Кандидатів'],rep.rounds.map((a,i)=>[i+1,a.attempts,a.independent,a.passed]))
const outcomes=['FIRST','SECOND','BOTH','NEITHER','BAD_EXPLANATION']
table($('rounds'),['Уся картка',...outcomes.map(v=>words[v])],
 Object.entries(rep.full_votes).map(([name,values])=>[name,...outcomes.map(v=>values[v]||0)]))
for(const [name,values] of Object.entries(rep.full_votes)){
 if(rep.full_checked && !values.FIRST && !values.SECOND){
  $('rounds').append(mk('p',name+' жодного разу не вибрала єдиної відповіді. Це блокує всі пропозиції. Перевірте цей режим на завданнях із відомим ключем.','note caution'))
 }
}
$('usage').textContent='Викликів Ollama — '+s.usage.calls+' · Прив’язок — '+s.assignments+' · Токенів на вході / виході — '+s.usage.input_tokens+' / '+s.usage.output_tokens
$('journal').textContent='SHA-256 журналу · '+s.journal
const filters=['language','truth','route','subset']
for(const [key,value] of Object.entries(labels))if(key!=='UNSURE')$('truth').add(new Option(value,key))
for(const [key,value] of Object.entries(routes))$('route').add(new Option(value,key))
const tests={
 wrong:r=>r.truth!==r.decision,miss:r=>r.truth!=='OK'&&r.decision==='OK',
 blocked:r=>r.truth==='OK'&&r.decision!=='OK',changed:r=>r.panel32!==r.decision,
 arb:r=>r.audit33.roles.length,veto:r=>r.attempts.some(a=>a.reason==='full card')
}
const list=$('case'),record=$('record')
let visible=[]
function render(){
  const i=list.selectedIndex,r=visible[i]
  $('prev').disabled=i<=0
  $('next').disabled=i<0||i>=visible.length-1
  record.replaceChildren()
  if(!r){record.append(mk('p','Немає таких карток. Змініть або скиньте фільтри.'));return}
  const t=r.task,x=r.audit33
  record.append(mk('span',r.code+' · '+t.lang.toUpperCase()+' · '+routes[r.route],'pill'),mk('h3',t.question),mk('p',r.evidence.text,'rule'))
  const answers=mk('div',null,'options')
  t.options.forEach((v,j)=>answers.append(mk('div','AB'[j]+' · '+v+(t.key==='AB'[j]?'  ✓ ключ':''),'block')))
  record.append(answers,mk('p',t.feedback),mk('p','Еталон · '+labels[r.truth]+(r.position?' · змінено частину '+r.position:''),'kicker'))
  table(record,Object.values(methods),[order.map(k=>labels[r[k]])])
  const refs=Object.entries(x.referees).map(([k,v])=>roles[k]+' · '+v.model+' → '+words[v.value])
  if(!refs.length)refs.push('Додаткове рішення не потрібне.')
  record.append(mk('h3','Незалежний арбітраж'),...refs.map(v=>mk('p',v)))
  const formal=x.conflicts.filter(Boolean).map(c=>flags[c])
  if(formal.length)record.append(mk('p','Формальна суперечність · '+formal.join(', '),'note caution'))
  const evidence=mk('details')
  evidence.append(mk('summary','Голоси за відповідями й поясненням'))
  table(evidence,['Модель','A','B','Речення'],Object.entries(r.whole).map(([name,v])=>[name,words[v.option0],words[v.option1],Object.entries(v).filter(([k])=>k.startsWith('claim')).map(([,q])=>words[q]).join(', ')]))
  evidence.append(mk('p','Оцінка схожості у 3.2 · '+(r.review.pair==='SAME'?'однакові':'різні')+'. У 3.3 вона не додає голосу.'))
  record.append(evidence)
  for(const [j,a] of r.attempts.entries()){
    const block=mk('div',null,'attempt')
    block.append(mk('h3','Спроба '+(j+1)+' · '+(a.field==='feedback'?'пояснення':'неключова відповідь')),
      mk('p',a.text,'rule'),mk('p',a.passed?'Кандидат, без автоматичної заміни':'Відхилено · '+explain(a.reason),a.passed?'good':'bad'))
    if(a.full_pass!==null){
      table(block,['Повне читання','Висновок'],Object.entries(a.full).map(([m,v])=>[m,words[v]]))
      block.append(mk('p','Звірка з джерелом · '+words[a.audit]+'. Обидві повні перевірки пройдено · '+(a.full_pass?'так':'ні')+'.'))
    }
    record.append(block)
  }
}
function filter(){
 const [lang,truth,route,subset]=filters.map(k=>$(k).value)
 visible=rows.filter(r=>(!lang||r.task.lang===lang)&&(!truth||r.truth===truth)&&(!route||r.route===route)&&(!subset||tests[subset](r)))
 list.replaceChildren(...visible.map(r=>new Option(r.code+' · '+r.task.question,r.code)))
 list.disabled=!visible.length
 $('matched').textContent='Карток · '+visible.length+' / '+rows.length
 render()
}
for(const id of filters)$(id).onchange=filter
$('reset').onclick=()=>{for(const k of filters)$(k).value='';filter()}
$('prev').onclick=()=>{list.selectedIndex--;render()}
$('next').onclick=()=>{list.selectedIndex++;render()}
list.onchange=render
filter()
