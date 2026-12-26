'use strict'
const $=id=>document.getElementById(id)
const {summary:s,rows}=JSON.parse($('raw').textContent)
const names=s.config.profiles.map(p=>p.model)
const methods={panel:'Спільне рішення'}
for(const n of names)methods[n]=n
const labels={OK:'Без зауважень',FALSE:'Змістова суперечність',AMBIGUOUS:'Обидва правильні',WEAK:'Стороннє пояснення',UNSURE:'Невизначено'}
const types={OK:'Контроль',FALSE:'Хибне пояснення',AMBIGUOUS:'Друга правильна відповідь',WEAK:'Пояснення про іншу тему'}
const assertions={S:'Підтверджено',C:'Суперечить джерелу',R:'Інша тема',U:'Бракує підтвердження'}
const choices={A:'A',B:'B',BOTH:'обидва',NONE:'жоден',U:'невідомо'}
const back={A:'B',B:'A'}
const controls=Object.fromEntries(rows.filter(r=>r.truth==='OK').map(r=>[r.topic,r]))
const fmt=(n,d=0)=>n.toLocaleString('uk-UA',{minimumFractionDigits:d,maximumFractionDigits:d})
function add(root,tag,text,cls=''){
  const node=document.createElement(tag)
  node.className=cls
  if(text!=null)node.textContent=text
  root.append(node)
  return node
}
function row(root,cells,cls='',tag='td'){
  const tr=add(root,'tr',null,cls)
  for(const label of cells)add(tr,tag,label)
  return tr
}
function options(id,items){for(const [k,v] of Object.entries(items))$(id).add(new Option(v,k))}
options('method',methods)
options('kind',types)
let current,subset
function render(){
  current=$('method').value
  const m=s.scores[current],before=s.without_order[current]
  $('notice').textContent=(m.accepted?'Обидві цілі виконано. ':'Не всі цілі досягнуто. ')+'Для приймання потрібно зупинити від 86 із 90 змінених і до 3 із 30 правильних версій.'
  $('notice').className='alert'+(m.accepted?'':' bad')
  $('kpis').replaceChildren()
  for(const [label,n,base,detail] of [['Зупинено змінених',m.stopped,90,'з них невизначених '+m.uncertain],['Хибні зупинки',m.false_holds,30,'з них невизначених '+m.uncertain_clean],['Точна причина',m.diagnosed,90,'серед змінених версій'],['Пройшли повторно',m.after_pass,90,'після відновлення']]){
    const box=add($('kpis'),'div',null,'tile')
    add(box,'strong',label)
    add(add(box,'div',n,'num'),'span',' / '+base)
    add(box,'small',fmt(100*n/base,1)+'% · '+detail)
  }
  $('results').replaceChildren()
  for(const [id,label] of Object.entries(methods)){
    const v=s.scores[id]
    row($('results'),[label,v.stopped,v.false_holds,v.diagnosed,v.exact,v.uncertain+v.uncertain_clean,v.new],id===current?'active':'')
  }
  $('dist').replaceChildren()
  for(const k of ['FALSE','AMBIGUOUS','WEAK']){
    const g=m.confusion[k],exact=g[k]||0,miss=g.OK||0,u=g.UNSURE||0,other=30-exact-miss-u
    const line=add($('dist'),'div',null,'line metric')
    add(line,'span',types[k]);add(line,'b',exact+' / 30 точно')
    const bar=add($('dist'),'div',null,'track')
    for(const [n,cls] of [[exact,''],[other,'other'],[u,'unsure']])add(bar,'span',null,cls).style.width=(n/30*100)+'%'
    add($('dist'),'small','Інша причина '+other+' · Невизначено '+u+' · Пропущено '+miss)
  }
  $('pairing').textContent='Зупинено обидва тексти у '+m.both_hold+' парах, обидва пройшли у '+m.both_pass+'. Нова зупинка виникла у '+m.new+' парах, зникла у '+m.lost+'.'
  $('gate').replaceChildren()
  for(const [k,v] of [['stopped','Зупинено з 90'],['false_holds','Хибні з 30'],['diagnosed','Точна причина з 90'],['after_pass','Відновлені пройшли з 90']])row($('gate'),[v,before[k],m[k]])
  $('recovery').textContent='У '+m.end_to_end+' з 90 випадків змінену версію зупинено, а відновлений текст пройшов. Усі три відновлені копії пройшли для '+m.all_copies+' з 30 завдань.'
  $('mode').textContent='Фільтр результатів · '+methods[current]
  filter()
}
function filter(){
  const kind=$('kind').value,state=$('state').value,t=$('find').value.trim().toLowerCase()
  subset=rows.filter(r=>{
    const d=r.before[current],y=d.result,control=r.truth==='OK'
    return (!kind||kind===r.truth)&&(!t||[r.code,r.task.focus,r.task.question,...r.task.options,r.task.feedback,...r.task.sources.map(z=>z.text)].join(' ').toLowerCase().includes(t))&&(!state||{
      hit:y===r.truth,miss:!control&&y==='OK',blocked:control&&y!=='OK',
      unknown:y==='UNSURE',wrong:!control&&y!==r.truth&&y!=='OK'&&y!=='UNSURE',
      gate:d.grounded!==d.result,new:!control&&controls[r.topic].before[current].result==='OK'&&y!=='OK'
    }[state])
  })
  $('count').textContent=subset.length+' / 120'
  $('row').replaceChildren()
  for(const r of subset)$('row').add(new Option(r.code+' · '+r.task.focus+' · '+types[r.truth],r.code))
  detail()
}
function evidence(root,r,stage,name){
  const m=r[stage][name],t=stage==='before'?r.task:r.original
  const [a,b,x,y,f]=m.codes
  const intro=add(root,'div',null,'labels')
  add(intro,'span','Перший вибір · '+choices[x])
  add(intro,'span','Після перестановки · '+choices[y])
  add(intro,'span','За змістом у вихідному порядку · '+choices[back[y]||y])
  const good=r.truth==='AMBIGUOUS'&&stage==='before'?x==='BOTH'&&y==='BOTH':m.both_correct
  add(intro,'span',good?'Двічі правильно':'Вибір принаймні в одному порядку не збігся з еталоном',good?'':'bad')
  for(const [i,code] of [a,b,f].entries()){
    const el=add(root,'div',null,'rule')
    const ref=code==='U'?null:t.sources[Number(code[1])-1]
    add(el,'div',['A','B','Пояснення'][i]+' · '+assertions[code[0]]+' · '+code,'crumb')
    add(el,'strong',i===2?t.feedback:t.options[i])
    if(ref){
      const quote=add(el,'blockquote',ref.text,'citation'+(m.checked[i]==='U'?' bad':''))
      add(quote,'div',ref.name+' · '+r.files[Number(code[1])-1],'caption')
      if(m.checked[i]==='U')add(el,'p','Цитату відхилено. Роль вибраного фрагмента не відповідає вердикту.')
    }else add(el,'p','Модель не вибрала фрагмент. Твердження залишено без підтвердження.')
  }
  add(root,'small','Джерела відтворено за номерами. Код S означає підтримку, C — суперечність, R — іншу тему, U — невизначеність. Цитата може бути витлумачена помилково.')
}
function detail(){
  const i=$('row').selectedIndex,r=subset[i],target=$('item')
  target.replaceChildren()
  $('prev').disabled=i<1;$('next').disabled=i<0||i>=subset.length-1
  if(!r){add(target,'p','Змініть або скиньте фільтри.');return}
  const t=r.task,y=r.before[current].result
  add(target,'div',r.code+' · '+r.lang.toUpperCase()+' · '+t.focus,'kicker')
  add(target,'h3',t.question)
  const group=add(target,'div',null,'two')
  for(const [j,v] of t.options.entries())add(group,'div','AB'[j]+' · '+v,'cardlet'+(v===r.original.options[j]?'':' edit'))
  add(target,'div','Ключ '+t.key+' · '+t.feedback,'cardlet'+(t.feedback===r.original.feedback?'':' edit'))
  if(r.truth!=='OK')add(target,'p','Оригінал · '+(r.truth==='AMBIGUOUS'?r.original.options.join(' / '):r.original.feedback))
  const source=add(target,'details')
  add(source,'summary','Обидва фрагменти завдання')
  for(const [j,ref] of t.sources.entries())add(source,'blockquote',(j+1)+' · '+ref.name+' · '+ref.text,'citation')
  add(target,'div','Еталон · '+types[r.truth]+' / '+methods[current]+' · '+labels[y],'alert'+(y===r.truth?'':' bad'))
  const table=add(add(target,'div',null,'scroll'),'table')
  row(table,['Процедура','За джерелами','З перевіркою порядку','Після відновлення'],'','th')
  for(const [k,label] of Object.entries(methods))row(table,[label,labels[r.before[k].grounded],labels[r.before[k].result],r.after?labels[r.after[k].result]:'—'],k===current?'active':'')
  add(target,'h2','Що бачила модель')
  const line=add(target,'div',null,'line')
  const readers=add(line,'select');readers.setAttribute('aria-label','Модель для цитат');readers.id='reader'
  for(const n of names)readers.add(new Option(n,n))
  if(current!=='panel')readers.value=current
  const stages=add(line,'select');stages.setAttribute('aria-label','Етап перевірки');stages.id='phase'
  stages.add(new Option('Початкова версія','before'))
  if(r.after)stages.add(new Option('Після відновлення','after'))
  const view=add(target,'div');view.id='proof'
  readers.onchange=stages.onchange=()=>{view.replaceChildren();evidence(view,r,stages.value,readers.value)}
  readers.onchange()
}
$('totals').textContent=fmt(s.measured.calls)+' викликів Ollama · '+fmt(s.measured.input_tokens+s.measured.output_tokens)+' токенів'
for(const n of names){
  const c=s.checks[n],v=s.per_model[n]
  row($('grounding'),[n,c.stable_correct,c.same_letter,c.both,c.with_ref,c.linked,c.exact_codes])
  row($('cost'),[n,fmt(v.calls),fmt(v.input_tokens),fmt(v.output_tokens),fmt(v.seconds,1)])
}
const cost=s.cost.initial
$('speed').textContent='Фактично виконано всі виклики. Для первинної перевірки скорочений маршрут використав би '+fmt(cost.adaptive.calls)+' із '+fmt(cost.panel.calls)+' викликів за тим самим журналом. Повторно використані запити пораховано один раз. Сума часу відповідей не враховує підготовку даних.'
$('signature').textContent=s.config.version+' · Набір '+s.config.inputs.slice(0,12)+' · Запити '+s.config.schedule.slice(0,12)
$('method').onchange=render
for(const k of ['kind','state','find'])$(k).oninput=filter
$('row').onchange=detail
$('prev').onclick=()=>{$('row').selectedIndex--;detail()}
$('next').onclick=()=>{$('row').selectedIndex++;detail()}
$('reset').onclick=()=>{for(const k of ['kind','state','find'])$(k).value='';filter()}
render()
