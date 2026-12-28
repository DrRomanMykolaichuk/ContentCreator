function sourceCourse(input){
 const args={title:'',audience:'',goal:'',focus:'auto',policy:'auto',minutes:20,pass:75,...input}
 const {lang,minutes,pass,policy}=args,t=draftText(lang)
 if(!Number.isInteger(minutes)||minutes<5||minutes>90||!Number.isInteger(pass)||pass<1||pass>100)throw Error(t('Тривалість 5–90 хв, поріг 1–100 %.','Use 5–90 minutes and a 1–100% pass mark.'))
 if(typeof args.raw!=='string'||args.raw.length>120000)throw Error(t('Введіть до 120 000 знаків.','Use up to 120,000 characters.'))
 args.audience=args.audience.trim()||t('Дорослі слухачі','Adult learners')
 const ctx=readBrief(args),{src,caps,standalone}=ctx
 ctx.pair=decisionPair(ctx,args)
 if(src.cases.length===1&&ctx.pair.length>=2)ctx.pair=[{...src.cases[0],method:'author',evidence:[src.cases[0]]},ctx.pair[1]]
 const editorial=!ctx.pair.length&&src.core.length>=3
 if(editorial){
  ctx.pair=[0,1].map(i=>{
    const fact=src.core[i],question=t('Ви редагуєте конспект. У джерелі сказано','You are editing notes. The source states')+' «'+fact.s+'»\n'+(i?t('Автор хоче додати, що це єдина можлива причина будь-якого результату. Як діяти?','The writer wants to add that this is the only possible cause of every outcome. How should you respond?'):t('Автор залишає твердження дослівно, разом із його обмеженнями. Як діяти?','The writer retains the exact claim and its qualifications. How should you respond?'))
    const keep=t('Зберегти редакцію як підтверджену наведеним уривком','Accept the wording as supported by the quoted passage'),ask=t('Попросити додаткове обґрунтування узагальнення','Request support for the generalisation')
    return {q:question,method:'editorial',evidence:[fact],choices:[i?ask:keep,i?keep:ask,t('Вилучити посилання на джерело','Remove the attribution')],why:i?t('Уривок сам по собі не обґрунтовує універсальну причинність.','The passage alone does not establish universal causation.'):t('Зміст і межі твердження збережено.','The wording and scope are unchanged.')}
  })
 }
 caps.cases=ctx.pair.length>=2
 const ranking=rankFormats(ctx,args),top=ranking.find(x=>x.allowed)
 if(!top)throw Error(t('Бракує сумісних даних. Перевірте структуру, параметри та вкладення.','No compatible source. Check the structure, parameters and attachment.'))
 const rows=ctx.rows
 const declared=args.goal.trim()
 const special=args.preference&&args.preference!=='auto'?ranking.find(x=>x.code===args.preference):null
 if(special&&!special.allowed)throw Error(special.code+' · '+special.reason+' · '+special.need)
 const lead=special||top
 const pick=lead.weight>=5||special||standalone?lead.code:''
 const proj={schema:'cc.course/1',lang,title:args.title.trim()||src.heading,audience:args.audience,goal:declared||t('Пояснити основні положення та перевірити їх на прикладі.','Explain the central claims and check an example.'),pass,lessons:[]}
 const result={course:proj,map:[],kind:'structured',selectedBy:special?'author':lead.weight>=65?'goal':'structure',src,ranking,primary:pick,notes:[],policy}
 const add=({unit,meta},index=proj.lessons.length)=>{
   proj.lessons.splice(index,0,unit);result.map.splice(index,0,meta)
 }
 const inherited=['B2','V2','T1','W1','A2','A3','R2','R1','R4','F1','K1','M1','W3']
 let focus=args.focus
 const route={B2:'terms',F1:'terms',W2:'terms',R4:'terms',K2:'terms',G4:'terms',B5:'terms',M1:'text',W3:'text'}
 if(focus==='auto'){
  if(route[pick])focus=route[pick]
  else if(['steps','longSteps'].includes(lead.need)&&pick)focus='steps'
  else if(['data','chart'].includes(lead.need)&&pick)focus='data'
  else if(src.terms.length&&/понят|термін|concept|term\b/.test(norm(declared)))focus='terms'
  else if(src.numbers.length&&/повільн|найшвид|містк|сервер.*час|поріг|вимір|обчисл|значен|числ|slowest|fastest|time|capacit|measur|calculat|number/.test(norm(declared)))focus='data'
 }
 if(!standalone&&(caps.steps||caps.data||caps.terms||caps.blanks)){
   const raw=ctx.raw.split('\n').map(l=>/^\s*\|?\s*(ситуація|case)\s*\|/i.test(l)?'':l).join('\n')
   const backup=baseCourse({...args,raw,focus:focus==='text'&&!caps.blanks?'auto':focus,minutes:Math.max(minutes,pick==='F1'?20:['K1','T1'].includes(pick)?30:5)})
   result.kind=backup.kind
   if(!declared)proj.goal=backup.course.goal
   backup.course.lessons.forEach((unit,i)=>add({unit,meta:backup.map[i]}))
 }
 const known=c=>proj.lessons.some(l=>l.code===c)
 const include=(c,at)=>{
   if(!known(c))add(draftFormat(ctx,args,c),at)
 }
 if(pick&&!known(pick)&&pick!=='D1'){
    if(pick==='M1')add(assemble(ctx,args,'M1',[{type:'slides',title:proj.title,body:proj.goal,rows:src.core.map((x,i)=>(i+1)+' | '+x.s).join('\n')}],proj.goal,src.core),0)
    else if(pick==='K1')add(assemble(ctx,args,'K1',[{type:'reflect',title:proj.title,body:proj.goal,feedback:src.core[0].s}],proj.goal,src.core))
    else if(!inherited.includes(pick))include(pick,/^[BVM]/.test(pick)?0:Math.max(0,proj.lessons.findIndex(l=>l.mode==='score')<0?proj.lessons.length:proj.lessons.findIndex(l=>l.mode==='score')))
 }
 if(!proj.lessons.length&&caps.read)include('B1',0)
 if(!standalone&&minutes>=30&&/досвідч|expert|advanced|experienced/.test(norm(args.audience))&&caps.read&&pick!=='G2')include('G2')
 if(minutes>=50&&caps.read){include('K3');if(minutes>=70)include('G2')}
 const tier=Object.hasOwn(researchFormats,pick)?'perform':evidenceType(proj)
 if(policy==='pair'&&['D2','D4'].includes(pick))throw Error(t('D2 і D4 вже показують розв’язки. Для незалежного заліку виберіть D1.','D2 and D4 rehearse the cases. Select D1 for an independent assessment.'))
 const autoPair=policy==='auto'&&tier!=='perform'&&!editorial&&caps.cases&&minutes>=10&&!['D2','D4'].includes(pick)
 const assess=policy==='pair'||autoPair
 if(policy==='pair'&&(!caps.cases||editorial||minutes<10))throw Error(t('Для заліку додайте правило, дані, процедуру, поняття або дві ситуації. Потрібно від 10 хв.','For a decision assessment provide a rule, data, steps, terms or two cases. Allow at least 10 minutes.'))
 const practiceOnly=policy==='external'||policy==='auto'&&(tier==='perform'||['D2','D4'].includes(pick)||tier==='apply'&&(!assess||editorial))
 if(assess||practiceOnly)proj.lessons.forEach(l=>l.mode='practice')
 const caseSet=policy==='standard'?ctx.pair.filter(v=>v.method==='author'):ctx.pair
 if(assess&&ctx.pair.length>2)result.notes.push(t('У залік увійшли перші дві ситуації.','Only the first two cases count.'))
 if(assess&&!declared){
  const actions={boundary:t('Застосувати правило на межі та після її перевищення.','Apply a rule at and above its boundary.'),mcp:t('Діагностувати збій виявлення або виклику інструмента MCP.','Diagnose a discovery or invocation problem in MCP.'),constraint:t('Обрати граничний допустимий варіант за заданої умови.','Choose a feasible boundary option under a constraint.'),classification:t('Виявити дві помилки в підписах до понять.','Detect swapped concept labels.'),repair:t('Виправити порушення порядку в журналі дій.','Correct the sequence in an action log.')}
  proj.goal=actions[ctx.pair.find(v=>actions[v.method])?.method]||t('Прийняти рішення у двох ситуаціях і пояснити підстави.','Decide in two situations and explain the evidence.')
 }
 if(ctx.extras.rule){
   const [label,val,yes,no]=ctx.parts('rule')[0]
   const text=label+' ≤ '+val+' → '+yes+'\n'+label+' > '+val+' → '+no
   const details=t('Застосуйте правило до значення на межі та поза нею.','Apply the rule on and beyond the boundary.')
   add(assemble(ctx,args,'P2',[{type:'predict',title:proj.title,body:text+'\n'+details,feedback:t('Рівність належить першій умові.','Equality satisfies the first condition.')},{type:'text',title:label,body:text},makeChoice(label,label+' = '+Number((Number(val.replace(',','.'))+2).toFixed(6))+'?', [no,yes],text)],details,ctx.extras.rule),0)
 }
 if(!['D2','D4'].includes(pick)||policy==='pair'){
   const active=caseSet.slice(0,minutes<10?1:assess?2:3)
   active.forEach((v,i)=>{
    const why=t('Оберіть дію та наведіть підставу.','Choose an action and explain your evidence.')
    const item=assemble(ctx,args,'D1',[makeChoice(t('Рішення ','Decision ')+(i+1),v.q,v.choices,v.why,i),{type:'reflect',title:t('Обґрунтування','Justification'),body:v.q+'\n'+t('Яка умова вирішальна? Чому альтернатива слабша?','Which condition matters? Why reject the alternative?'),feedback:t('Зіставте умову, дію та наслідок. Викладач перевіряє пояснення окремо.','Check condition, action and consequence. Justification needs instructor review.')}],why,v.evidence,assess||policy==='standard'&&v.method==='author')
    item.meta.method=v.method;item.unit.title+=' · '+(i+1)
    if(i===1){
      const prev=proj.lessons.at(-1)?.blocks[0],b=item.unit.blocks[0]
      if(prev?.key===b.key){const a=lines(b.options);a.push(a.shift());b.options=a.join('\n');b.key=String((+b.key+a.length-2)%a.length+1)}
    }
    add(item)
   })
 }
 if(!proj.lessons.length)throw Error(t('Додайте матеріал для тренування.','Provide material for practice.'))
 if(!result.primary||!known(result.primary))result.primary=proj.lessons[0].code
 if(standalone&&!declared&&!assess&&ctx.extras.lab)result.notes.push(t('Перевірте код у Python окремо.','Verify execution separately in Python.'))
 if(standalone&&!declared&&!assess)proj.goal=proj.lessons[0].goal
 if(editorial&&policy!=='standard')result.notes.push(t('Ситуації перевіряють роботу з доказами. Для фахового рішення задайте правило або дві власні ситуації.','Editorial practice checks evidence. Supply a rule or two cases for domain decisions.'))
 if(caps.steps)result.notes.push(t('Переконайтеся, що нумерація задає обов’язкову послідовність.','Verify that numbering denotes a required sequence.'))
 if(ctx.file&&!proj.lessons.some(l=>l.blocks.some(b=>b.media||b.image)))result.notes.push(t('Файл не використано. Перевірте розмітку й обраний формат.','Attachment unused. Check annotations and the selected format.'))
 if(practiceOnly)result.notes.push(t('Потрібна оцінка викладача. Автоматичний бал вимкнено.','Instructor assessment required. Automatic scoring is off.'))
 if(assess&&pass<=50)result.notes.push(t('Для двох обов’язкових рішень установіть поріг вище 50 %.','Set a pass mark over 50% to require both decisions.'))
 if(assess)proj.assessment='decisions'
 if(practiceOnly)proj.assessment='external'
 planTime(result,minutes)
 const errors=checkCourse(proj,lang);if(errors.length)throw Error(errors.join('\n'))
 return result
}
