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
     const suffix=data.paired24&&method!=='rules'?' · '+data.paired24.candidate.reviewer:''
     rows.push({reviewer:slot.toUpperCase(),name:name+suffix,...stat})
     if(data.paired24&&method!=='rules'){
       const base=binaryAgreement(items,r=>r[slot].decision!=='pass',r=>data.diagnostics[r.code].baseline.blocked[method])
       rows.push({reviewer:slot.toUpperCase(),name:name+' · '+data.paired24.baseline.reviewer,...base})
     }
   }
 }
 return rows
}
function displayStudy(){
 if(data.paired24)pairedDashboard()
 const result=data.experiment, scores=result.blind
 const block=node('section')
 block.append(node('div',data.paired24?'ДРУГА СЕРІЯ   /   '+result.reviewer:'AI STUDIO 2.3   /   СИНТЕТИЧНІ ДАНІ','over'),node('h2','Від рецензії до рішення'))
 const stats=node('div',undefined,'stats')
 for(const [label,value] of [['Перевірено версій',nCards],['Перевірено правок',result.proposed],['Правок прийнято',result.accepted],['Потребують розгляду',result.pending]]){
   const box=node('div')
   box.append(node('small',label),node('b',value));stats.append(box)
 }
 block.append(stats,node('p','Кожна з 30 тем має чотири версії. Для кожної версії та її правки '+result.reviewer+' виконувала шість спроб без ключів і чотири рецензії. З еталоном збіглися '+result.exact_proposals+' із '+result.proposed+' пропозицій. Погодження курсу залишається за викладачем.'))
 const cols=[['rules','Правила'],['blind','Сліпа спроба експерта ШІ'],['critics','Чотири рецензії'],['model','Сліпа спроба та рецензії'],['combined','Усі перевірки']]
 block.append(table(['До правок','Зупинено з 90 дефектних','Пропущено з 90','Зупинено з 30 правильних'],cols.map(([key,title])=>{
   const x=result.initial[key];return [title,x.TP,x.FN,x.FP]
 })))
 const flips=result.matched_model_transitions
 const stopped=flips['pass-hold']||0, reversed=flips['hold-pass']||0
 const matched=stopped?'У '+stopped+' із 90 пар модель пропустила правильну версію та зупинила дефектну.':'У жодній із 90 пар модель не пропустила правильну версію з одночасним блокуванням дефектної.'
 block.append(node('p',matched+' Зворотний результат отримано для '+reversed+' пар. Саме блокування ще не доводить, що знайдено помилку.','message warn'))
 const cause=node('details')
 cause.append(node('summary','Що завадило прийняти правильний матеріал'))
 const reasons=[['control_reasons','Контрольні версії'],['recheck_reasons','Виправлені версії']]
 cause.append(table(['Група','Лише сліпа спроба','Лише рецензії','Обидві причини','Без заперечень'],reasons.map(([key,title])=>{
   const r=result[key];return [title,r.blind,r.critics,r.both,r.neither]
 })))
 const roleNames={facts:'Факти',alignment:'Мета',feedback:'Пояснення',critic:'Загальна перевірка'}
 cause.append(table(['Роль','Зупинила з 30 правильних','Зупинила з 90 дефектних','Назвала змінену вправу з 90'],Object.entries(result.code_flags).map(([key,r])=>[roleNames[key],r.controls,r.defective,r.at_changed_lesson])))
 cause.append(node('p','Збіг номера вправи не доводить збігу причини. Відповіді моделі в різних ролях можуть мати спільні помилки.'))
 block.append(cause)
 const repeat=node('details')
 const lanes={expert:'Експерт ШІ',novice:'Початківець',typical:'Практик',shortcut:'Пошук підказок',misconception:'Хибне уявлення',skeptic:'Скептик',...roleNames}
 repeat.append(node('summary','Чи змінювалася відповідь на однаковий запит'))
 repeat.append(node('p','Ураховано групи з двома або більше однаковими запитами в межах однієї теми й ролі. Відмінність хоча б в одній відповіді дає одну нестабільну групу. Стабільна відповідь також може бути помилковою.'))
 repeat.append(table(['Роль','Запитів у групах','Груп','З різними відповідями'],Object.entries(lanes).map(([role,name])=>{
   const stat=result.repeatability[role];return [name,stat.calls,stat.groups,stat.varied]
 })))
 block.append(repeat)
 const headings=['Поріг','Вибір за бюджетом','Арифметика']
 block.append(table(['Тип завдання','Прийнято правильних із 10','Прийнято правок із 30','Відкатів'],result.by_family.map((g,i)=>[headings[i],g.clean_pass,g.accepted,30-g.accepted])))
 app.append(block)
 const models=node('section')
 if(data.paired24)models.append(node('p','Довідково наведено окремі розв’язання з журналу другої серії. Вони не є додатковими голосами у рецензії.','muted'))
 models.append(node('h2','Незалежні розв’язання без ключів'),node('p','Один запит на тему містив практичне й два залікові завдання. Мутації не змінювали видимих запитань.'))
 models.append(table(['Модель','Поріг / 30','Бюджет / 30','Арифметика / 30','Разом / 90','Залік / 60'],Object.entries(scores).map(([name,v])=>[name,...v.family,v.total,v.scored])))
 models.append(node('p','Ці спроби слугують для зіставлення моделей. Роль експерта ШІ в повному циклі отримувала лише залікову пару в окремому запиті.','muted'))
 const contrast=node('details')
 contrast.append(node('summary','Різниця точності порівняно з '+result.reviewer))
 const pct=x=>(100*x).toLocaleString('uk-UA',{maximumFractionDigits:1})
 contrast.append(table(['Модель','Різниця, в. п.','Інтервал 95 %, в. п.'],Object.entries(result.delta_to_reviewer).map(([name,[d,l,h]])=>[name,pct(d),pct(l)+' … '+pct(h)])))
 contrast.append(node('p','2 000 парних бутстреп-вибірок тем у межах трьох груп. Інтервал описує чутливість оцінки до складу цієї синтетичної серії. Однакові шаблони обмежують узагальнення.'))
 models.append(contrast)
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
   if(data.paired24)pairedDetail(view,d)
   view.append(table(['Вправа','Умова та варіанти','Відповідь у матеріалі','Пояснення'],data.cards[code].items.map((q,i)=>[i+1,q.body+'  ·  '+q.options.map((s,j)=>(j+1)+') '+s).join('   '),q.options[q.selected-1],q.feedback])))
   view.append(node('p','Сліпа спроба експерта ШІ · '+d.choice.join(' / ')+'   —   контрольні ключі · '+data.answers[row.topic].join(' / ')))
   view.append(table([data.paired24?'Рецензія · '+result.reviewer:'Рецензія','Початково','Після правки'],Object.entries(names).map(([key,label])=>[label,decode(d.codes[key]),r?decode(r.codes[key]):'—'])))
   for (const x of d.proposed){
     view.append(node('p','Вправа '+x.lesson+' · '+(x.field==='key'?'Ключ':'Пояснення')+' · '+x.before+' → '+x.after,'chosen'))
   }
   if (r)view.append(node('p','Повторна сліпа спроба · '+r.choice.join(' / ')),node('p',d.proposal_matches?'Пропозиція збігається з еталоном.':'Пропозиція відрізняється від еталона.'))
   const probes=node('details')
   probes.append(node('summary','Шість профілів без доступу до ключів'))
   const profiles={expert:'Експерт ШІ',novice:'Початківець',typical:'Практик',shortcut:'Пошук підказок',misconception:'Хибне уявлення',skeptic:'Скептик'}
   probes.append(table(['Профіль','Залікові відповіді','Після правки'], Object.entries(profiles).map(([key,label])=>[label,d.choices[key].join(' / '),r?r.choices[key].join(' / '):'—'])))
   probes.append(node('p','Лише профіль експерта впливає на рішення. Інші п’ять профілів допомагають аналізувати завдання. Усі відповіді належать одній моделі. Номери варіантів наведено в порядку курсу.'))
   view.append(probes)
 }
 pick.onchange=paint
 detail.append(node('h2','Розбір окремого рішення'),pick,view);paint();app.append(detail)
}
