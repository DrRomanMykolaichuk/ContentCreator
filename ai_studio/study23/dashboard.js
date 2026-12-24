// Single-file coordinator. Human ratings never enter the versioned evidence.
function binaryAgreement(rows,left,right){
 const n=rows.length, a=rows.filter(left).length, b=rows.filter(right).length
 const same=rows.filter(row=>left(row)===right(row)).length
 const chance=(a*b+(n-a)*(n-b))/(n*n)
 return {n,same,kappa:chance===1?null:(same/n-chance)/(1-chance)}
}
function agreementWithPeople(items){
 const rows=[]
 for (const slot of ['a','b']) {
   for (const [method,name] of [['model','Модель'],['rules','Правила'],['combined','Повна перевірка']]){
     const stat=binaryAgreement(items,r=>r[slot].decision!=='pass',r=>data.diagnostics[r.code].blocked[method])
     rows.push({reviewer:slot.toUpperCase(),name,...stat})
   }
 }
 return rows
}
function displayStudy(){
 const result=data.experiment, scores=result.blind
 const block=node('section')
 block.append(node('div','AI STUDIO 2.3   /   СИНТЕТИЧНІ ДАНІ','over'),node('h2','Від рецензії до рішення'))
 const stats=node('div',undefined,'stats')
 for(const [label,value] of [['Перевірено версій',nCards],['Перевірено правок',result.proposed],['Правок прийнято',result.accepted],['Рішень викладачу',result.pending]]){
   const box=node('div')
   box.append(node('small',label),node('b',value));stats.append(box)
 }
 block.append(stats,node('p','У кожній із 30 тем було чотири варіанти. Для кожної версії та її правки модель виконувала шість спроб без ключів і чотири рецензії. Погодження курсу залишається за викладачем.'))
 const cols=[['rules','Правила'],['blind','Сліпа спроба експерта ШІ'],['critics','Чотири рецензії'],['model','Сліпа спроба та рецензії'],['combined','Усі перевірки']]
 block.append(table(['До правок','Зупинено з 90 дефектних','Пропущено з 90','Зупинено з 30 правильних'],cols.map(([key,title])=>{
   const x=result.initial[key];return [title,x.TP,x.FN,x.FP]
 })))
 block.append(node('p','Зупинка не завжди означає, що рецензент назвав справжню помилку. Порівняйте її з рішенням на правильній версії тієї ж теми.','message warn'))
 const headings=['Поріг','Вибір за бюджетом','Арифметика']
 block.append(table(['Тип завдання','Прийнято правильних із 10','Прийнято правок із 30','Відкатів'],result.by_family.map((g,i)=>[headings[i],g.clean_pass,g.accepted,30-g.accepted])))
 app.append(block)
 const models=node('section')
 models.append(node('h2','Незалежні розв’язання без ключів'),node('p','Один запит на тему містив практичне й два залікові завдання. Мутації не змінювали видимих запитань.'))
 models.append(table(['Модель','Поріг / 30','Бюджет / 30','Арифметика / 30','Разом / 90','Залік / 60'],Object.entries(scores).map(([name,v])=>[name,...v.family,v.total,v.scored])))
 models.append(node('p','Ці спроби слугують для зіставлення моделей. Роль експерта ШІ в повному циклі отримувала лише залікову пару в окремому запиті.','muted'))
 app.append(models)
 const detail=node('section'), pick=node('select'), view=node('div')
 const states={pass:'Допуск до розгляду',hold:'Потрібне рішення викладача',restored:'Виправлено та перевірено',rollback:'Відкат правки'}
 const names={facts:'Факти',alignment:'Відповідність меті',feedback:'Пояснення',critic:'Загальна рецензія'}
 const decode=v=>v==='PASS'?'Без зауважень':v==='UNCERTAIN'?'Бракує даних':'Зауваження до вправи '+v
 pick.setAttribute('aria-label','Тема та версія')
 const ordered=[...data.rows].sort((a,b)=>a.topic.localeCompare(b.topic)||Object.keys(labels).indexOf(a.condition)-Object.keys(labels).indexOf(b.condition))
 for(const row of ordered){
   const option=node('option',row.topic+' · '+row.title+' · '+labels[row.condition])
   option.value=row.code;pick.append(option)
 }
 function paint(){
   const code=pick.value, row=data.rows.find(r=>r.code===code), d=data.diagnostics[code], r=d.recheck
   const task=data.tasks[row.topic]
   view.replaceChildren(node('p',states[d.decision]+' · '+code,'message'+(d.eligible?'':' warn')),node('p',task.rule,'source'))
   view.append(table(['Вправа','Варіант','Відповідь у матеріалі','Пояснення'],data.cards[code].items.map((q,i)=>[i+1,q.body,q.options[q.selected-1],q.feedback])))
   view.append(node('p','Сліпа спроба експерта ШІ · '+d.choice.join(' / ')+'   —   контрольні ключі · '+data.answers[row.topic].join(' / ')))
   view.append(table(['Рецензія','Початково','Після правки'],Object.entries(names).map(([key,label])=>[label,decode(d.codes[key]),r?decode(r.codes[key]):'—'])))
   for (const x of d.proposed){
     view.append(node('p','Вправа '+x.lesson+' · '+(x.field==='key'?'Ключ':'Пояснення')+' · '+x.before+' → '+x.after,'chosen'))
   }
   if (r)view.append(node('p','Повторна сліпа спроба · '+r.choice.join(' / ')))
 }
 pick.onchange=paint
 detail.append(node('h2','Розбір окремого рішення'),pick,view);paint();app.append(detail)
}
