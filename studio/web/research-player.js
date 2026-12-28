// Standalone in HTML and SCO. Learner writing stays in memory, outside suspend_data.
function researchPlayer({b,box,t,r,node,p,label,btn,shuffle,group,err,note,record,previous}){
 const k=b.type
 box.classList.add('research')
 const action=(name,text,fn)=>{
  const x=btn(text,fn,'check')
  x.dataset.action=name
  return x
 }
 function save(text,file,type='text/plain'){
  const a=node('a')
  a.href=URL.createObjectURL(new Blob([text],{type:type+';charset=utf-8'}))
  a.download=file
  document.body.append(a)
  a.click()
  a.remove()
  setTimeout(()=>URL.revokeObjectURL(a.href),15000)
 }
 function entry(title,hint,host=box){
  const input=node('textarea')
  input.rows=2
  input.placeholder=hint
  input.maxLength=1800
  host.append(label(title,input))
  input.oninput=reset
  return input
 }
 function filled(inputs){
  const missing=inputs.find(x=>!x.value.trim())
  if(!missing)return true
  err(t('Заповніть позначене поле власними словами.','Complete the highlighted field in your own words.'))
  missing.focus()
  return false
 }
 const tools=group(),result=node('div',null,'labResult')
 const exportNote=action('save',t('Зберегти запис','Save record'),()=>save(log,'research-'+k+'.txt'))
 let log=''
 function reset(){
  log=''
  record('')
  exportNote.hidden=true
  result.replaceChildren()
  note(t('Після змін повторіть перевірку.','Check again after editing.'))
 }
 function done(text,feedback=b.feedback){
  log=text
  record(text)
  exportNote.hidden=false
  note(feedback)
 }
 box.append(p(t('Практика без бала. Записи зберігаються в цій вкладці до перезавантаження. Завантажте їх перед виходом.','Ungraded practice. Notes last until reload. Download them before leaving.'),'meta'))
 if(k==='promptLab'||k==='portfolioLab'){
  const prompt=k==='promptLab',route=node('select')
  const routes=prompt?['ChatGPT','Claude',t('Репетиція без ШІ','Offline rehearsal')]:
    [t('Репетиція','Rehearsal'),t('Виконано поза Studio · самоопис','External work · self-reported')]
  for(const text of routes)route.add(new Option(text,text))
  if(prompt)route.selectedIndex=2
  route.onchange=reset
  box.append(label(prompt?t('Помічник','Assistant'):t('Статус роботи','Work status'),route))
  box.append(p(t('Використовуйте лише навчальні дані. Ця сторінка нічого не надсилає до ШІ чи GitHub.','Use training data only. Nothing is sent to an AI service or GitHub.'),'meta'))
  if(!prompt){
   const recap=node('details')
   recap.append(node('summary',t('Записи поточного сеансу','Notes from this session')+' · '+previous.length))
   recap.append(p(previous.join('\n\n')||t('Попередніх записів немає. Додайте власні свідчення нижче.','No prior notes. Enter your evidence below.')))
   box.append(recap)
  }
  const inputs=r.map(([title,hint])=>entry(title,hint))
  tools.append(action('build',prompt?t('Зібрати запит','Build prompt'):t('Підготувати портфоліо','Prepare portfolio'),()=>{
   if(!filled(inputs))return
   const pairs=inputs.map((x,i)=>r[i][0]+'\n'+x.value.trim())
   const instruction=t('Перевір моє міркування. Явно відокрем припущення від обчислень. Не приписуй собі невиконаних запусків.','Check my reasoning. Separate assumptions from calculations. Never claim to have run code without doing so.')
   const text=prompt?[instruction,b.body,...pairs].join('\n\n'):[b.title,route.value,...pairs,...previous].join('\n\n')
   const view=node('textarea')
   view.readOnly=true
   view.rows=9
   view.value=text
   result.replaceChildren(label(prompt?t('Запит для копіювання','Prompt to copy'):t('Попередній перегляд','Preview'),view))
   if(prompt){
    result.append(p(route.selectedIndex===2?t('Репетиція. Порівняйте свій запит із наступною вправою або перевірте модель самостійно.','Rehearsal. Compare your prompt with the next exercise or check the model yourself.'):
     t('Вставте запит у новий чат ','Paste your prompt into a new chat in ')+route.value+t('. Звірте числа перед використанням відповіді.','. Check the numbers before using the response.')))
    result.append(action('copy',t('Копіювати запит','Copy prompt'),async()=>{
     view.select()
     try{await navigator.clipboard.writeText(text);note(t('Запит скопійовано.','Prompt copied.'))}
     catch{note(t('Текст виділено. Натисніть Ctrl+C або ⌘C.','Text selected. Press Ctrl+C or ⌘C.'))}
    }))
   }else{
    // Indent all untrusted text as Markdown code, including pasted HTML/links.
    const code=s=>s.split(/\r\n?|\n/).map(v=>'    '+v).join('\n')
    const md=['# MyResearchLab',code(b.title+'\n'+route.value),...pairs.map(code),...previous.map(code)].join('\n\n')+'\n'
    result.append(action('markdown',t('Зберегти Markdown','Save Markdown'),()=>save(md,'MyResearchLab.md','text/markdown')))
   }
   done(prompt?route.value+'\n'+text:text)
  }))
 }else if(k==='verifyAI'){
  const titles={YES:t('Підтверджено','Supported'),NO:t('Спростовано','Contradicted'),UNKNOWN:t('Бракує даних','Insufficient evidence')}
  const fields=r.map(([text],i)=>{
   const select=node('select')
   select.add(new Option(t('Оберіть висновок','Choose a verdict'),''))
   for(const [v,name] of Object.entries(titles))select.add(new Option(name,v))
   select.onchange=reset
   box.append(label((i+1)+' · '+text,select))
   return select
  })
  const reason=entry(t('Ваша перевірка','Your evidence'),t('Наведіть розрахунок або факт, на який спираєтеся.','Cite a calculation or a supporting fact.'))
  tools.append(action('check',t('Звірити з джерелом','Compare with evidence'),()=>{
   result.replaceChildren()
   if(!filled([...fields,reason]))return
   const rows=r.map(([text,key,why],i)=>{
    const ok=fields[i].value===key
    result.append(p((ok?'✓ ':'× ')+(i+1)+' · '+why,ok?'yes':'no'))
    return ok
   })
   if(rows.every(Boolean))done(r.map(([q,key,why])=>q+' — '+titles[key]+'\n'+why).join('\n')+'\n'+reason.value)
   else err(t('Перевірте позначені твердження. Чи є в умові підстава для висновку?','Recheck the marked claims. Does the source support the inference?'))
  }))
 }else if(k==='debugLab'){
  const [header,...tests]=r
  const initial=node('pre',header[2],'trace')
  const patches=node('select')
  patches.add(new Option(t('Оберіть правку','Select a patch'),''))
  for(const i of shuffle([3,4]))patches.add(new Option(header[i],i))
  const trace=node('div',null,'traces')
  function show(i){
    trace.replaceChildren()
    for(const row of tests){
     const ok=row[i]===row[1]
     trace.append(p((ok?'✓ ':'× ')+row[0]+' · '+row[i]+' / '+row[1],ok?'yes':'no'))
    }
  }
  const start=action('reproduce',t('Відтворити збій','Reproduce failure'),()=>{
   show(2)
   start.disabled=true
   patches.disabled=false
   note(t('Знайдіть тест із розбіжністю та оберіть виправлення.','Locate the failing case and choose a patch.'))
  })
  patches.disabled=true
  patches.onchange=()=>{reset();show(2)}
  box.append(p(t('Симуляція за таблицею автора. Код тут не виконується. Показано фактичне й очікуване значення.','Simulation using author-supplied traces. Code is not executed. Actual / expected values are shown.')),initial,start,trace,label(t('Заміна рядка','Replacement line'),patches))
  const reason=entry(t('Причина збою','Cause of failure'),t('Який тест розрізняє дві правки?','Which case separates the patches?'))
  tools.append(action('check',t('Перевірити правку','Test patch'),()=>{
   if(patches.disabled||!patches.value)return err(t('Відтворіть збій і оберіть правку.','Reproduce the failure and select a patch.'))
   const i=+patches.value
   show(i)
   if(tests.some(x=>x[1]!==x[i]))return err(t('Залишилися розбіжності. Звірте вхідні значення в рядках ×.','Some tests still fail. Compare inputs in rows marked ×.'))
   if(filled([reason]))done([t('Симуляція','Simulation'),header[2]+' → '+header[i],...tests.map(x=>x[0]+' · '+x[2]+' → '+x[i]),reason.value].join('\n'))
  }))
 }else if(k==='workflowLab'){
  const choices=node('div'),steps=node('ol'),order=[]
  const bank=shuffle(r.map((_,i)=>i))
  const undo=action('undo',t('Скасувати крок','Undo last step'),()=>{order.pop();draw()})
  function draw(){
   record('')
   result.replaceChildren()
   exportNote.hidden=true
   choices.replaceChildren(...bank.filter(i=>!order.includes(i)).map(i=>btn(r[i][0],()=>{order.push(i);draw()},'option')))
   steps.replaceChildren(...order.map(i=>node('li',r[i][0])))
   undo.disabled=!order.length
  }
  box.append(p(t('Додавайте етапи в порядку виконання.','Add the stages in execution order.')),choices,steps,undo)
  draw()
  const plan=entry(t('Контрольна точка','Checkpoint'),t('Що ви перевірите перед переходом до наступного етапу?','What will you check before advancing?'))
  tools.append(action('check',t('Перевірити маршрут','Check sequence'),()=>{
   const i=r.findIndex((_,index)=>order[index]!==index)
   if(i>=0)return err(t('Перегляньте крок ','Review step ')+(i+1)+t('. Потрібний результат — ','. Required output — ')+r[i][1])
   if(!filled([plan]))return
   const text=r.map(([q,a],i)=>(i+1)+'. '+q+' → '+a).join('\n')
   result.replaceChildren(p(text))
   done(text+'\n'+plan.value)
  }))
 }else if(k==='experimentLab'){
  const predictions=entry(t('Ваш прогноз до обчислення','Your prediction before computing'),t('Який параметр змінюєте? Що має відбутися?','What will you vary and what should happen?'))
  box.append(node('pre','R = max(0, S − r × t)','trace'))
  const table=node('div',null,'traces'),trials=new Map(),choices=group()
  const csv=action('csv',t('Завантажити CSV','Download CSV'),()=>save(['S,r,t,R',...trials.values()].join('\r\n')+'\r\n','trials.csv','text/csv'))
  csv.disabled=true
  function run(data){
   if(!filled([predictions]))return
   predictions.readOnly=true
   const [stock,rate,time]=data.map(Number),key=data.join(',')
   if(trials.has(key))return err(t('Цю пробу вже виконано. Виберіть інші параметри.','Already run. Try different parameters.'))
   if(trials.size>=r.length+20)return err(t('Додано всі 20 додаткових проб.','The 20 extra trials have been used.'))
   reset()
   const value=Math.max(0,stock-rate*time)
   trials.set(key,key+','+value)
   const bar=node('meter')
   const max=Math.max(1,stock,...r.map(v=>+v[0]),...Array.from(table.querySelectorAll('meter'),x=>x.max))
   for(const other of table.querySelectorAll('meter'))other.max=max
   bar.max=max
   bar.value=value
   bar.setAttribute('aria-label',t('Залишок','Remaining')+' '+value)
   const row=node('div',null,'trial')
   row.append(p(stock+' − '+rate+' × '+time+' → '+value),bar)
   table.append(row)
   csv.disabled=false
   extra.hidden=trials.size<r.length
   note(t('Виконано проб — ','Trials completed — ')+trials.size)
  }
  r.forEach(row=>{
   const runTrial=action('trial','S '+row[0]+' · r '+row[1]+' · t '+row[2],()=>{
    run(row)
    runTrial.disabled=trials.has(row.join(','))
   })
   choices.append(runTrial)
  })
  const extra=node('details')
  extra.hidden=true
  extra.append(node('summary',t('Перевірити власну умову','Try another condition')))
  const params=[t('Запас S','Stock S'),t('Витрата r','Rate r'),t('Час t','Time t')].map((title,i)=>{
   const field=node('input')
   field.type='number';field.min='0';field.max='100000';field.value=r[0][i]
   extra.append(label(title,field))
   return field
  })
  extra.append(action('extra',t('Обчислити','Calculate'),()=>{
   if(params.some(x=>!x.value||!x.validity.valid))return err(t('Введіть три цілі числа від 0 до 100 000.','Enter three integers from 0 to 100,000.'))
   run(params.map(x=>String(Number(x.value))))
  }))
  box.append(choices,table,extra,csv)
  const summary=entry(t('Висновок','Conclusion'),t('Зіставте результати з прогнозом і поясніть розбіжності.','Compare the results with your prediction and explain discrepancies.'))
  tools.append(action('check',t('Завершити серію','Finish series'),()=>{
   if(trials.size<r.length)return err(t('Виконайте всі заплановані проби.','Run every planned trial.'))
   if(filled([summary]))done([predictions.value,'S,r,t,R',...trials.values(),summary.value].join('\n'))
  }))
 }
 exportNote.hidden=true
 tools.append(exportNote)
 box.append(tools,result)
}
