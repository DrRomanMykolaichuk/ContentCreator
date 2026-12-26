// All values originate from the locally replayed panel. No remote assets.
function agreement25(items){
 const result=[]
 for(const slot of ['a','b']){
   for(const name of [...Object.keys(data.study25.scores),'rules']){
     const blocked=r=>{
       const d=data.diagnostics[r.code]
       return name==='rules'?d.blocked.rules:name==='adaptive'?d.blocked.combined:d.comparisons[name]
     }
     const stat=binaryAgreement(items,r=>r[slot].decision!=='pass',blocked)
     result.push({reviewer:slot.toUpperCase(),name:label25(name),...stat})
   }
 }
 return result
}
function label25(name){
 return ({adaptive:'Адаптивний добір',rules:'Програмна перевірка','gemma4:latest':'Gemma 4','llama3.2:3b':'Llama 3.2 3B'})[name]||name
}
function display25(){
 const report=data.study25, adaptive=report.scores.adaptive
 const head=node('section'), stats=node('div',undefined,'stats')
 const heading=(label,number)=>{
   const block=node('div')
   block.append(node('small',label),node('b',number))
   stats.append(block)
 }
 heading('Допущено контрольних',adaptive.clean+' / 12')
 heading('Дефекти зупинено',adaptive.blocked+' / 36')
 heading('Допущено після правки',adaptive.corrected+' / 36')
 heading('На розгляді',adaptive.pending+' / 48')
 head.append(node('div','AI STUDIO 2.5  /  ПІЛОТ НА 12 НОВИХ ТЕМАХ','over'),
   node('h2','Адаптивний добір рецензентів'),stats,
   node('p','Пройти перевірку означає отримати допуск до рішення викладача. Для трьох правок однієї теми отримано однаковий текст. Із 12 унікальних виправлених текстів пройшли '+adaptive.distinct_passed+'.','source'))
 const names=Object.keys(report.scores)
 head.append(node('h3','Ті самі 48 версій за трьох способів добору'),
   table(['Рецензування','Обидві відповіді правильні з 12','Пройшли контролі з 12','Зупинено дефекти з 36','Пройшли правки з 36'],names.map(k=>{
     const v=report.scores[k]
     return [label25(k),v.blind_both,v.clean,v.blocked,v.corrected]
   })),
   node('p','Кожна процедура включає обчислення, сліпий вибір і чотири висновки. Адаптивну оцінку відтворено з тих самих відповідей за наперед визначеним розподілом ролей.','muted'))
 const families={limit:'Сума та поріг',budget:'Бюджет і резерв',expression:'Дужки й добуток'}
 const roles={expert:'Сліпе рішення',facts:'Факти',alignment:'Відповідність меті',feedback:'Пояснення',critic:'Рецензія'}
 const routes={fix:'Виправити',inspect:'Розглянути зауваження',clarify:'Уточнити',confirm:'Звірити ключ',review:'Передати на погодження'}
 head.append(node('h3','Завдання у два кроки'),table(['Тип','Пройшли з 4','Дефекти з 12 зупинено','Унікальні правки пройшли з 4'],Object.entries(families).map(([id,title])=>{
    const f=adaptive.families[id]
    return [title,f.clean,f.blocked,f.distinct_passed]
 })))
 const pairs=node('details')
 const paired=[]
 for(const [name,stages] of Object.entries(report.contrasts)){
   for(const [stage,counts] of Object.entries(stages)){
      paired.push([label25(name),stage==='control'?'Контроль':'Правка',counts.both,counts.only_adaptive,counts.only_fixed,counts.neither])
   }
 }
 pairs.append(node('summary','Де адаптивний добір змінив рішення'),
   node('p','У кожному рядку зіставлено 12 тих самих тем. Кожна тема дає один результат для контролю та один для унікального виправленого тексту.'),
   table(['Фіксована модель','Версія','Пройшла обидві перевірки','Лише адаптивну','Лише фіксовану','Жодну'],paired))
 head.append(pairs)
 const allocation=node('details')
 allocation.append(node('summary','Хто перевіряв кожен тип завдань'),table(['Роль',...Object.values(families)],Object.entries(roles).map(([id,title])=>[title,...Object.keys(families).map(f=>label25(report.assignments[f][id]))])),
  node('p','Окремий тест на попередніх 30 темах слугував для добору експерта. Результати нового тесту не змінювали розподілу ролей.'))
 head.append(allocation)
 const detail=node('section'), pick=node('select'), view=node('div')
 pick.setAttribute('aria-label','Переглянути версію')
 const rows=[...data.rows].sort((a,b)=>a.topic.localeCompare(b.topic)||Object.keys(labels).indexOf(a.condition)-Object.keys(labels).indexOf(b.condition))
 for(const row of rows)pick.add(new Option(row.code+' · '+row.title+' · '+labels[row.condition],row.code))
 function paint(){
    const code=pick.value,row=rows.find(r=>r.code===code),d=data.diagnostics[code],task=data.tasks[row.topic]
    const key=data.answers[row.topic],items=data.cards[code].items
    const final=d.recheck||d
    const source=node('div',undefined,'source')
    source.append(node('strong','Правило'),node('div',task.rule))
    view.replaceChildren(node('p',row.code+' · '+row.title+' · '+labels[row.condition],'muted'),source,node('h3','Подана версія'))
    for(const [i,item] of items.entries()){
       const accordion=node('details')
       accordion.open=row.condition==='false_feedback'?i===0:row.condition==='third_key'?i===2:i===1
       accordion.append(node('summary',(i?'Залік '+i:'Практика')+' · '+item.body))
       const list=node('ol')
       item.options.forEach((s,j)=>list.append(node('li',s+(j+1===item.selected?' · поданий ключ':''))))
       accordion.append(list,node('p',item.feedback))
       view.append(accordion)
    }
    for(const change of d.proposed){
       const label=change.field==='feedback'?'Висновок у поясненні':'Ключ заліку '+(change.lesson-1)
       view.append(node('h3','Правка на копії'),node('p',label+' · '+change.before+' → '+change.after,'chosen'))
    }
    view.append(table(['Залік','Еталон','Подано','Сліпий вибір','Після правки · сліпий вибір'],[0,1].map(i=>[i+1,key[i],items[i+1].selected,d.choice[i],d.recheck?.choice[i]??'—'])))
    const verdict=x=>x==='PASS'?'Без зауважень':x==='UNCERTAIN'?'Брак даних':['','Практика','Залік 1','Залік 2'][Number(x)]
    view.append(table(['Перевірка','Спочатку','Після правки'],Object.keys(d.codes).map(k=>[roles[k],verdict(d.codes[k]),d.recheck?verdict(d.recheck.codes[k]):'—'])))
    view.append(node('p','Перше рішення · '+routes[d.route]+'\nПідсумок · '+routes[final.route],'message'+(d.eligible?'':' warn')))
 }
 pick.onchange=paint
 detail.append(node('h2','Розбір версії'),pick,view)
 paint()
 app.append(head,detail)
}
