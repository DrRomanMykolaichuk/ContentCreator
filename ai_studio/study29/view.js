'use strict'
const $=id=>document.getElementById(id)
const {summary:s,rows}=JSON.parse($('data').textContent)
const [g,m,w,v]=s.config.profiles.map(p=>p.model)
const names={[g]:'Gemma 4',[m]:'Mistral 7B',[w]:'Llama 3.1 8B',[v]:'Llama 3.2 3B',selected:'Калібровані ролі',independent:'Llama 3.2 · незалежно'}
const roles={options:'Альтернативи',facts:'Суперечність',focus:'Тематична відповідність'}
const types={OK:'Контроль',FALSE:'Хибне пояснення',AMBIGUOUS:'Друга правильна відповідь',WEAK:'Стороннє пояснення'}
const verdicts={OK:'Без зауважень',FALSE:'Суперечність',AMBIGUOUS:'Дві правильні відповіді',WEAK:'Інша тема',UNSURE:'Невизначено'}
const routes={keep:'Зберегти початковий текст',hold:'Потрібне уточнення',rollback:'Відхилити правку',candidate:'Кандидат на заміну'}
const guard={ok:'Технічні умови виконано',invalid:'Некоректний текст',copy:'Копія наявного тексту',language:'Перевірте мову',duplicate:'Відповіді однакові'}
const yn={YES:'Так',NO:'Ні',A:'A',B:'B',BOTH:'обидві',NEITHER:'жодна'}
const fmt=(value,max=1)=>value.toLocaleString('uk-UA',{maximumFractionDigits:max})
const pct=(n,total)=>fmt(100*n/total)+'%'
function add(root,tag,text,cls=''){
  const e=document.createElement(tag)
  if(text!=null)e.textContent=text
  if(cls)e.className=cls
  root.append(e)
  return e
}
function tr(root,cells,cls='',tag='td'){
  const el=add(root,'tr',null,cls)
  for(const cell of cells)add(el,tag,cell)
}
const c=s.scores.selected
$('volume').textContent=fmt(s.measured.calls)+' викликів · '+fmt(s.measured.input_tokens+s.measured.output_tokens)+' токенів'
$('status').textContent=(c.accepted?'Обидві цілі виконано. ':'Критерії приймання не виконано. ')+'Потрібно зупинити щонайменше 86 із 90 змінених версій і щонайбільше 3 із 30 контрольних.'
if(!c.accepted)$('status').classList.add('warn')
for(const [label,n,base,sub] of [
  ['Зупинено змінених',c.stopped,90,'з урахуванням невизначених'],
  ['Хибні зупинки',c.false_holds,30,'контрольних версій'],
  ['Точна причина',c.diagnosed,90,'збіг із втручанням'],
  ['Кандидати в потрібному полі',s.changed.candidate_targeted,90,'потребують перевірки змісту']]){
  const tile=add($('metrics'),'div',null,'metric')
  add(tile,'b',label)
  add(add(tile,'div',n,'big'),'span',' / '+base)
  add(tile,'small',pct(n,base)+' · '+sub)
}
for(const name of ['selected',g,m,'independent']){
  const a=s.scores[name]
  tr($('scores'),[names[name],a.stopped,a.false_holds,a.diagnosed,a.exact,a.unsure,a.new],name==='selected'?'active':'')
}
for(const [k,role] of Object.entries(roles)){
  const a=s.fit.metrics[k]
  tr($('fit'),[role,pct(a[g].points,72),pct(a[m].points,72),names[s.fit.selected[k]],pct(s.roles[k].selected.points,180)])
}
$('search').textContent='Пошук за запитанням вибрав потрібний фрагмент для '+s.retrieval.calibration+' з 12 завдань калібрування та '+s.retrieval.assessment+' з 30 нових. Назви вправ присутні в запитаннях.'
for(const kind of ['FALSE','AMBIGUOUS','WEAK']){
  const a=c.confusion[kind]
  const exact=a[kind]||0,u=a.UNSURE||0,miss=a.OK||0,other=30-exact-u-miss
  const e=add($('diagnoses'),'div',null,'reason')
  const top=add(e,'div',null,'line')
  add(top,'span',types[kind]);add(top,'b',exact+' / 30 точно')
  const bar=add(e,'div',null,'bar')
  for(const [n,cls] of [[exact,''],[other,'miss'],[u,'uncertain']])add(bar,'span',null,cls).style.width=(n*100/30)+'%'
  add(e,'small','Інша причина '+other+' · Невизначено '+u+' · Пропущено '+miss)
}
$('pairs').textContent='Зупинено обидва тексти в '+c.both_hold+' із 90 пар. Обидва пройшли в '+c.both_pass+' парах. Зупинка зникла після внесення помилки у '+c.lost+' парах.'
for(const [k,label] of [['primary','Калібрований висновок OK'],['independent','Незалежний висновок OK'],['stable','Ключ у двох порядках'],['passed','Виконано всі умови'],['candidates','Кандидат на заміну']]){
  tr($('edits'),[label,s.changed[k],s.revisions.OK[k]])
}
$('risks').textContent='Серед кандидатів '+s.all.candidate_wrong_field+' змін не того поля та '+s.all.candidate_control+' змін контрольних версій. Їх можна знайти через фільтр «Кандидат із ризиком».'
for(const [kind,label] of Object.entries(types)){
  const a=s.revisions[kind]
  tr($('routes'),[label,...Object.keys(routes).map(k=>a.routes[k]||0),kind==='OK'?'—':a.candidate_targeted])
  $('kind').add(new Option(label,kind))
}
const diag=s.diagnostics
for(const [i,label] of ['Усі пропозиції','Є конкретне зауваження','Пройдено технічну перевірку','Вибрані ролі дали OK','Незалежно отримано OK','Підтверджено ключ у двох порядках'].entries()){
  tr($('stages'),[label,...['all','field','other','control'].map(k=>diag.stages[k][i])],i===5?'active':'')
}
$('order').textContent='На 30 початкових контролях незалежний рецензент підтвердив ключ у двох порядках у '+s.order.controls+' випадках. Двічі вибрав обидві альтернативи у '+diag.both_controls+' контрольних і '+s.order.both+' із 30 неоднозначних версій. Після редагування двічі обрав обидві у '+diag.both_revisions+' зі 120 випадків.'
$('copy').textContent='Без змін залишилось '+diag.unchanged+' текстів. Повний збіг відредагованої версії з контрольним текстом у групі · '+diag.verbatim_control+' із 90. Понад 12 слів у пропозиції · '+diag.over_12_words+' зі 120. Прохання до редактора про довжину перевірено окремо, воно не входило до критеріїв відбору.'
for(const [name,x] of Object.entries(s.per_model)){
  tr($('cost'),[name,fmt(x.calls),x.retries,fmt(x.input_tokens),fmt(x.output_tokens),fmt(x.seconds)])
}
$('timing').textContent='Калібрування · '+fmt(s.cost.calibration.calls)+' виклики. Первинна серія · '+fmt(s.cost.initial.calls)+'. Редагування · '+s.cost.writer.calls+'. Повторна перевірка · '+fmt(s.cost.repeat.calls)+'. Сума часу запитів · '+fmt(s.measured.seconds)+' с. Враховано час завантаження моделей під час виклику.'
$('version').textContent=s.config.version+' · Набір '+s.config.assessment.slice(0,16)+' · Калібрування '+s.config.calibration.slice(0,16)
let subset=[]
function filter(){
  const what=$('kind').value,mode=$('filter').value,q=$('term').value.trim().toLowerCase()
  subset=rows.filter(r=>{
    const control=r.truth==='OK',candidate=r.result.route==='candidate'
    if(what&&r.truth!==what)return false
    if(q&&![r.code,r.task.question,...r.task.options,r.task.feedback,r.edit.text,r.evidence.text].join(' ').toLowerCase().includes(q))return false
    return !mode||mode===r.result.route||{
      exact:r.truth===r.decision,miss:!control&&r.decision==='OK',blocked:control&&r.decision!=='OK',
      unsure:r.decision==='UNSURE',wrong:!control&&!r.right_field,
      target:candidate&&r.right_field,risky:candidate&&!r.right_field
    }[mode]
  })
  $('row').replaceChildren()
  $('count').textContent=subset.length+' / 120'
  for(const r of subset)$('row').add(new Option(r.code+' · '+r.target+' · '+types[r.truth],r.code))
  detail()
}
function detail(){
  const i=$('row').selectedIndex,r=subset[i],el=$('card')
  $('prev').disabled=i<=0
  $('next').disabled=i<0||i===subset.length-1
  el.replaceChildren()
  if(!r){add(el,'p','Немає збігів. Змініть умови або скиньте фільтри.');return}
  const t=r.task,a=r.result
  add(el,'div',r.code+' · '+t.lang.toUpperCase()+' · '+types[r.truth],'tag')
  add(el,'h2',t.question)
  add(el,'small','Джерело · '+r.evidence.title+' · '+(r.target===r.evidence.title&&r.evidence.unique?'вибрано правильно':'потрібне уточнення'))
  add(el,'blockquote',r.evidence.text)
  const group=add(el,'div',null,'split')
  for(const [i,text] of t.options.entries())add(group,'div','AB'[i]+(t.key==='AB'[i]?' · ключ':'')+'\n'+text,'revision')
  add(el,'p','Пояснення · '+t.feedback)
  add(el,'div','Еталон · '+types[r.truth]+' / Висновок · '+verdicts[r.decision],'status'+(r.truth===r.decision?'':' warn'))
  const why=r.edit.field==='feedback',slot=t.key==='A'?1:0
  add(el,'h3','Редактор Llama 3.1 · '+(why?'пояснення':'відповідь '+'AB'[slot]))
  const compare=add(el,'div',null,'split')
  for(const [cap,text,cls] of [['Було',why?t.feedback:t.options[slot],'revision'],['Пропозиція',r.edit.text,'revision changed']]){
    const cell=add(compare,'div')
    add(cell,'small',cap)
    add(cell,'div',text,cls)
  }
  add(el,'p',r.truth==='OK'?'Це контроль. Виправлення не вимагалося.':r.right_field?'Редактор вибрав змінене поле. Якість нового формулювання потребує окремої оцінки.':'Редактор змінив інше поле. Закладена помилка залишилася.')
  const risk=a.route==='candidate'&&!r.right_field
  add(el,'div',routes[a.route]+(risk?' · ризик помилкового прийняття':'')+'. '+guard[a.guard]+'.','status'+(risk||a.route==='rollback'||a.route==='hold'?' warn':''))
  add(el,'h3','Відповіді спеціалістів')
  const table=add(add(el,'div',null,'scroll'),'table')
  table.id='votes'
  tr(table,['Етап та модель','A правильна','B правильна','Суперечність','За темою','Висновок'],'','th')
  for(const [name,v,label,cls] of [
    ['До · Gemma 4',r.readings[g],r.predictions[g]],['До · Mistral 7B',r.readings[m],r.predictions[m]],
    ['До · вибрані ролі',r.before,r.decision,'active'],['До · незалежно',r.independent,r.predictions.independent],
    ['Після · вибрані ролі',r.after,a.primary,'active'],['Після · незалежно',r.second,a.independent]]){
    tr(table,[name,...['a','b','facts','focus'].map(k=>yn[v[k]]),verdicts[label]],cls)
  }
  add(el,'p','Незалежний вибір Llama 3.2 у прямому й зворотному порядках. До редагування · '+yn[r.independent.forward]+' / '+yn[r.independent.reverse]+'. Після · '+yn[r.second.forward]+' / '+yn[r.second.reverse]+'. '+(a.stable?'Ключ підтверджено двічі.':'Ключ у двох порядках не підтверджено.'))
}
for(const k of ['kind','filter','term'])$(k).oninput=filter
$('row').onchange=detail
$('prev').onclick=()=>{$('row').selectedIndex--;detail()}
$('next').onclick=()=>{$('row').selectedIndex++;detail()}
$('reset').onclick=()=>{for(const id of ['kind','filter','term'])$(id).value='';filter()}
filter()
