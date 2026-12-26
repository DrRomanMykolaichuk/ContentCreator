const topicCount=Object.keys(data.tasks).length
const nCards=data.rows.length
const nQuestions=topicCount*2
const systemLabel=paired26?'AI Studio 2.6':data.study25?'AI Studio 2.5':data.paired24?'AI Studio 2.4':data.experiment?'AI Studio 2.3':data.version==='paired-v2'?'Програмні правила 2.2':'Studio 2.1'
document.querySelector('#slot').textContent='Координатор · '+data.dataset.slice(0,6)
const inputs={}
const labels={clean:'Контроль',duplicate_key:'Повтор дії',third_key:'Третя дія',false_feedback:'Пояснення'}
if(data.study25)Object.assign(labels,{duplicate_key:'Ключ заліку 1',third_key:'Ключ заліку 2'})
const roles=['A','B']
if(paired26)Object.assign(labels,decisions)
const expected=t=>paired26?(t==='clean'?'pass':t):t==='clean'?'pass':t==='false_feedback'?'feedback':'key'
function accept(slot,x){
 if(!x||x.reader!==slot||x.complete!==true||!equalKeys(x.ratings,data.rows.map(r=>r.code))||
    !equalKeys(x.blind,Object.keys(data.answers))||!Object.values(x.blind).every(validBlind)||
    !Object.values(x.ratings).every(validRating))throw Error('Incomplete panel')
 inputs[slot]=x
 render()
}
function binaryAgreement(rows,left,right){
 const n=rows.length, a=rows.filter(left).length, b=rows.filter(right).length
 const same=rows.filter(row=>left(row)===right(row)).length
 const chance=(a*b+(n-a)*(n-b))/(n*n)
 return {n,same,kappa:chance===1?null:(same/n-chance)/(1-chance)}
}
function evaluate(){
 const items=data.rows.map(row=>{
   const a=inputs.A.ratings[row.code],b=inputs.B.ratings[row.code]
   return {...row,a,b,expected:expected(row.condition)}
 })
 const agree=items.filter(r=>r.a.decision===r.b.decision).length
 const n=items.length
 const tally=(k,v)=>items.filter(r=>r[k].decision===v).length
 const chance=Object.keys(decisions).reduce((s,v)=>s+tally('a',v)*tally('b',v),0)/(n*n)
 const kappa=chance===1?null:(agree/n-chance)/(1-chance)
 const count=(blocked)=>({
   defectsBlocked:items.filter(r=>r.condition!=='clean'&&blocked(r)).length,
   defectsMissed:items.filter(r=>r.condition!=='clean'&&!blocked(r)).length,
   cleanBlocked:items.filter(r=>r.condition==='clean'&&blocked(r)).length,
   cleanPassed:items.filter(r=>r.condition==='clean'&&!blocked(r)).length
 })
 const human=slot=>{
   const blind=inputs[slot].blind
   const correct=Object.entries(blind).reduce((s,[key,arr])=>s+arr.filter((v,i)=>v===data.answers[key][i]).length,0)
   const prop=slot.toLowerCase()
   return {...count(r=>r[prop].decision!=='pass'),correct,blind,
            precise:items.filter(r=>r[prop].decision===r.expected).length}
 }
 return {version:data.version,dataset:data.dataset,agree,kappa,items,...(paired26?{humanVsSystem:agreement26(items),study26:data.study26}:data.study25?{humanVsSystem:agreement25(items),study25:data.study25}:data.experiment?{humanVsSystem:agreementWithPeople(items)}:{}),...(data.paired24?{paired24:data.paired24}:{}),A:human('A'),B:human('B'),studio:count(r=>r.blocked)}
}
function table(headers,rows){
 const box=node('div',undefined,'table')
 const t=node('table')
 for(const [i,row] of [headers,...rows].entries()){
   const tr=node('tr')
   for(const v of row)tr.append(node(i?'td':'th',v))
   t.append(tr)
 }
 box.append(t);return box
}
function render(){
 app.replaceChildren(node('div','АНАЛІЗ • ДО АВТОМАТИЧНИХ ПРАВОК','over'),node('h1','Зіставлення незалежних оцінок'),node('p','Відкрийте два підсумкові JSON з цієї серії. Координатор бачить контрольну розмітку. Не передавайте цю сторінку рецензентам до завершення роботи.'))
 const showResultsFirst=data.experiment&&(!inputs.A||!inputs.B)
 if(showResultsFirst){
   const go=node('a','Перейти до оцінок експертів A і B ↓')
   go.href='#human-files'
   go.style.color='var(--teal)'
   app.replaceChildren(node('div',data.paired24?'AI STUDIO 2.4   /   ЗВІТ КООРДИНАТОРА':'AI STUDIO 2.3   /   ЗВІТ КООРДИНАТОРА','over'),node('h1','Рецензування 120 версій'),go)
   displayStudy()
   const intro=node('h2','Незалежна експертиза')
   intro.id='human-files'
   app.append(intro,node('p','Відкрийте два підсумкові файли JSON. Координатор бачить контрольну розмітку. Передайте рецензентам лише їхні окремі бланки.'))
 }
 if(data.study25&&(!inputs.A||!inputs.B)){
    const go=node('a','Перейти до бланків A і B ↓')
    go.href='#reader-results'
    go.style.color='var(--teal)'
    app.replaceChildren(node('div','AI STUDIO 2.5  /  ПАНЕЛЬ КООРДИНАТОРА','over'),
      node('h1','Перевірка 48 версій мікрокурсів'),
      node('p','Тут видно еталони та висновки моделей. Передайте кожному рецензенту тільки його власний бланк.'),go)
    display25()
    const heading=node('h2','Висновки експертів A і B')
    heading.id='reader-results'
    app.append(heading,node('p','Для цієї серії потрібні окремі бланки на 48 версій.'))
 }
 if(paired26&&(!inputs.A||!inputs.B)){
   app.replaceChildren(node('div','AI STUDIO 2.6　/　КООРДИНАТОР','over'),node('h1','Рецензування 120 версій'))
   const go=node('a','Перейти до бланків A і B ↓')
   go.href='#experts';app.append(go)
   display26()
   const h=node('h2','Незалежна експертиза')
   h.id='experts'
   app.append(h,node('p','Передайте кожному рецензенту тільки його бланк. Завантажте обидва підсумкові JSON цієї серії.'))
 }
 const panels=node('div',undefined,'grid')
 for(const slot of roles){
   const card=node('section')
   card.append(node('h2','Рецензент '+slot),node('p',inputs[slot]?'Готово · '+nQuestions+' рішень та '+nCards+' висновків':'Очікую підсумковий файл','muted'),pick('Вибрати JSON '+slot,x=>accept(slot,x)))
   panels.append(card)
 }
 app.append(panels)
 if(!inputs.A||!inputs.B){
    if(showResultsFirst)return
    if(data.run)dashboard()
    else if(data.version==='paired-v2')app.append(node('p','30 тем, 120 версій. Після імпорту обох файлів з’являться значення κ Коена та порівняння з програмними правилами. Оцінок людей ще немає.'))
    return
 }
 const r=evaluate()
 const stats=node('div',undefined,'stats')
 const values=[['Збіг категорій',r.agree+' / '+nCards],['κ Коена',r.kappa===null?'невизначена':r.kappa.toFixed(3)],['Власні рішення A',r.A.correct+' / '+nQuestions],['Власні рішення B',r.B.correct+' / '+nQuestions]]
 for(const [label,value] of values){
    const box=node('div')
    box.append(node('small',label),node('b',value))
    stats.append(box)
 }
 const section=node('section')
 section.append(node('h2','Результати · тем '+topicCount),stats,node('p','Збіг та κ обчислено для '+Object.keys(decisions).length+' категорій оцінок A і B. Якщо обидва рецензенти повсякчас обирають одну й ту саму категорію, κ не визначена.','muted'))
 section.append(table(['Учасник','Заблоковано з '+(nCards-topicCount)+' дефектних','Пропущено дефектів','Заблоковано з '+topicCount+' правильних','Тип збігся'],['A','B','studio'].map(key=>[key==='studio'?systemLabel:key,r[key].defectsBlocked,r[key].defectsMissed,r[key].cleanBlocked,key==='studio'?'—':r[key].precise+' / '+nCards])))
 section.append(node('p','Будь-яке зауваження або брак даних означає паузу в погодженні. Блокування може мати іншу причину. Збіг типу означає однакову категорію в оцінці й еталоні. Спостереження в межах теми залежні.','muted'))
 if(r.humanVsSystem){
   section.append(node('h3','Рецензент і система · допуск або зупинка до правок'),table(['Експерт','Перевірка','Збіг','κ Коена'],r.humanVsSystem.map(x=>[x.reviewer,x.name,x.same+' / '+x.n,x.kappa===null?'невизначена':x.kappa.toFixed(3)])))
 }
 app.append(section,controls(btn('Зберегти зведення',()=>download(paired26?'Studio-26-panel-summary.json':data.study25?'Studio-25-panel-summary.json':'Studio-panel-summary.json',r),'main')))
 if(data.experiment)displayStudy()
 if(data.study25)display25()
 if(paired26)display26()
 const issues=node('section')
 issues.append(node('h2','Що перевірити разом'),node('p','Розгорніть рядок, щоб прочитати зауваження і порівняти рішення. Програмну розмітку теж можна оскаржити.'))
 const sorted=[...r.items].sort((x,y)=>Number(x.a.decision===x.b.decision)-Number(y.a.decision===y.b.decision))
 for(const row of sorted){
    const d=node('details',undefined,'list')
    const discrepancy=row.a.decision!==row.b.decision||row.a.decision!==row.expected||row.blocked===(row.condition==='clean')
    d.append(node('summary',row.code+' · '+row.title+' · '+labels[row.condition]+(discrepancy?' · Розбіжність':'')))
    for(const slot of roles){
      const entry=row[slot.toLowerCase()]
      d.append(node('strong',slot+' · '+decisions[entry.decision]),node('p',entry.note||'Без коментаря'))
    }
    d.append(node('p',systemLabel+' · '+(row.blocked?'заблоковано':'без блокування')+(row.repaired?' · Правку прийнято після повторної перевірки':'')))
    issues.append(d)
 }
 const list=Object.keys(data.answers).map(k=>[r.items.find(x=>x.topic===k).title,data.answers[k].join(' / '),r.A.blind[k].join(' / '),r.B.blind[k].join(' / ')])
 app.append(issues,node('h2','Рішення до перегляду ключів'),table(['Тема','Контроль','A','B'],list),node('p','0 означає «Неможливо визначити». Файли A і B позначають версії бланків. Незалежність і особи рецензентів технічно не перевіряються.','muted'))
}
render()

function dashboard(){
 const gate=data.run.combined
 const head=node('section')
 head.append(node('div','AI STUDIO 2.1 / КОНТРОЛЬНИЙ ПРОГІН','over'),node('h2','Що сталося з 16 версіями'),node('p','Нижче наведено лише результати програми. Порівняння з людьми з’явиться після імпорту обох файлів.','muted'))
 const stats=node('div',undefined,'stats')
 const repaired=data.rows.filter(r=>r.repaired).length
 const points=[
    ['Заблоковано дефектних',gate.TP+' / 12'],
    ['Пропущено дефектів',gate.FN+' / 12'],
    ['Зупинено правильних',gate.FP+' / 4'],
    ['Точно відновлено',repaired+' / 12']]
 for(const [title,value] of points){
    const tile=node('div')
    tile.append(node('small',title),node('b',value))
    stats.append(tile)
 }
 head.append(stats,node('p','«Заблоковано» означає будь-яку причину зупинки. Точне відновлення вимагає збігу всіх полів із контрольною версією та успішної повторної перевірки.'))
 const checks={rules:'Правила Studio',blind:'Сліпе рішення',critic:'Рецензія',combined:'Разом'}
 head.append(table(['Перевірка','Заблоковано дефектних','Дефекти пропущено','Зупинено правильних','Правильні допущено'],Object.entries(checks).map(([k,label])=>{
    const s=data.run[k]
    return [label,s.TP,s.FN,s.FP,s.TN]
 })))
 const p=data.paired.combined
 head.append(node('p','У '+p.allow_to_block+' з 12 пар заміна одного поля змінила початковий допуск на блокування. У '+p.block_to_allow+' парах дефект, навпаки, зняв блокування. Правила погодження не змінювали під час експерименту.','source'))
 app.append(head)
 const section=node('section')
 section.append(node('h2','Перегляд конкретного випадку'))
 const label=node('label','Виберіть код бланка, тему й умову')
 const select=node('select')
 label.append(select)
 const target=node('div')
 const options=[...data.rows].sort((a,b)=>a.topic.localeCompare(b.topic)||Object.keys(labels).indexOf(a.condition)-Object.keys(labels).indexOf(b.condition))
 for(const x of options)select.add(new Option(x.code+' · '+x.title+' · '+labels[x.condition],x.code))
 const example=options.find(x=>x.condition!=='clean'&&!x.blocked)
 if(example)select.value=example.code
 function view(){
    const code=select.value, row=data.rows.find(x=>x.code===code), d=data.diagnostics[code], task=data.tasks[row.topic]
    const src=node('div',undefined,'source')
    src.append(node('strong','Джерело'),node('div',task.rule))
    target.replaceChildren(src,node('h3','Пропозиція на перевірку'))
    const body=data.cards[code].items
    for(const [i,q] of body.entries()){
       const det=node('details')
       det.open=(row.condition==='false_feedback'?i===0:i===1)
       det.append(node('summary',(i?'Залік '+i:'Практика')+' · '+q.body))
       const ol=node('ol')
       q.options.forEach((v,j)=>ol.append(node('li',v+(j+1===q.selected?' · запропоновано':''))))
       det.append(ol,node('p',q.feedback))
       target.append(det)
    }
    target.append(table(['Завдання','Контроль','Поданий ключ','Сліпий вибір'],[0,1].map(i=>[i+1,data.answers[row.topic][i],body[i+1].selected,d.choice[i]])))
    target.append(node('p','Пояснення моделі · '+d.expert_reason),node('h3','Початкове рішення'))
    target.append(table(['Етап','Результат'],Object.entries(checks).map(([key,name])=>[name,d.blocked[key]?'Блокування':'Без блокування'])))
    target.append(node('p','Коментар рецензента · '+d.critic.advice))
    for(const attempt of d.attempts){
       for(const note of attempt.rejected)target.append(node('p',note,'message warn'))
       for(const diff of attempt.changes)target.append(node('p',(attempt.accepted?'Застосовано':'Відхилено')+' · '+diff.field+' · '+diff.before+' → '+diff.after))
    }
    const note=d.eligible?'Можна передати викладачеві на погодження.':'Залишено заблокованим.'
    target.append(node('p',note+' '+(d.differences.length?'Є відмінність від контрольної версії.':'Зміст збігається з контрольною версією.'),'message'+(d.eligible===!!d.differences.length?' warn':'')))
 }
 select.onchange=view
 section.append(label,target);view();app.append(section)
 if(data.probe){
    const block=node('section')
    block.append(node('h2','Чутливість до перестановки'),node('p','Це окремий дослід. Ми змістили варіанти на одну та дві позиції. Усі вибори вже повернено до нумерації вихідного завдання. В останньому стовпці модель одержувала по одному завданню зі збереженням початкового порядку варіантів.'))
    block.append(table(['Тема','№','Ключ','Початково','Зсув 1','Зсув 2','Окремо'],data.probe.map(x=>[data.tasks[x.topic].title,x.number,x.expected,...x.labels,x.isolated])))
    const c=data.comparison
    block.append(node('p','Якби для початкової перевірки взяли окремі відповіді, за тих самих рішень правил і рецензента було б пропущено '+c.FN+' дефектних версій із 12 та заблоковано '+c.FP+' правильних із 4. Це розрахунок на тих самих прикладах без повторного циклу виправлень.','source'))
    app.append(block)
 }
}
