// Construct each extra lesson from its bilingual Studio skill contract and current source.
function assemble(ctx,args,code,blocks,why,evidence,score=false){
 const skill=courseSkill(code,args.lang),ref=skill.template
 if(blocks.length!==ref.blocks.length||blocks.some((b,j)=>b.type!==ref.blocks[j].type||!sameKeys(b,ref.blocks[j])))throw Error('Skill contract · '+code)
 const unit={...ref,title:ref.name+' · '+(args.title||ctx.src.heading).slice(0,70),audience:args.audience,goal:why,pass:args.pass,mode:score?'score':'practice',blocks}
 const errors=inspect(unit,args.lang)
 if(errors.length)throw Error(code+' · '+errors[0])
 const evidenceLines=[...new Set(evidence.map(x=>x.n))].sort((a,b)=>a-b)
 if(!evidenceLines.length)throw Error('Missing source · '+code)
 return {unit,meta:{code,skill:skill.folder,why,lines:evidenceLines,weight:Math.max(1,Math.min(3,Math.round(ref.minutes/3)))}}
}
function draftFormat(ctx,args,code){
 const {src,parts,file,pair}=ctx,{numbers,steps,terms,core,blanks,unit}=src,t=draftText(args.lang)
 const b=(type,title,body,rest={})=>({type,title,body,...rest})
 const rows=(type,title,body,a)=>b(type,title,body,{rows:a.map(x=>Array.isArray(x)?x.join(' | '):x).join('\n')})
 const explain=(title,body,feedback,type='reflect')=>b(type,title,body,{feedback})
 const txt=(title,body)=>b('text',title,body)
 const need=studioRoutes[code][0],theme=(args.title||src.heading).slice(0,110)
 if(Object.hasOwn(researchFormats,code)){
   const type=researchFormats[code],tag=researchTags[type],title=library.items.find(x=>x.code===code).names[+(args.lang==='en')]
   const lead=ctx.raw.split('\n').map((s,i)=>({s:s.trim(),n:i+1})).filter(x=>x.s)
   const text=lead.map(x=>x.s.replace(/^#+\s*/, '')).join('\n')||theme
   const advice={
    promptLab:t('Звірте результат із власним контрольним прикладом.','Check the response against an independent example.'),
    debugLab:t('Поясніть першу розбіжність. Підтвердьте результат окремим запуском коду.','Explain the first discrepancy. Verify with a separate code run.'),
    workflowLab:t('Який результат кожного кроку потрібен для наступного?','Which output does each following step need?'),
    experimentLab:t('Порівняйте проби. Розрізняйте залишок і дефіцит.','Compare trials. Distinguish remaining stock from a shortfall.'),
    verifyAI:t('Яких даних бракує для остаточного висновку?','What evidence is still missing?'),
    portfolioLab:t('Звірте висновки з доказами. Перегляньте файл перед передаванням.','Check evidence for each conclusion. Review before sharing.')
   }
   const task={...rows(type,title,text,parts(tag)),feedback:advice[type]}
   return assemble(ctx,args,code,[task],args.goal.trim()||title,[...ctx.extras[tag],...lead])
 }
 const facts=core.length?core.map(x=>x.s):numbers.map(x=>x.label+' = '+x.value+' '+unit)
 const base=core.length?core:numbers
 const reading=facts.join('\n'),lead=t('Що випливає з матеріалу?','What follows from the source?')
 const glossary=terms.map(x=>[x.left,x.right]),order=steps.map(x=>x.s)
 const hints=t('Перевірте твердження, доказ і межу висновку.','Check the claim, evidence and scope of the conclusion.')
 const data=numbers.map(x=>[x.label,String(x.value)]),table=[[src.header,unit],...data],display=table.map(x=>x.join(' · ')).join('\n')
 const list=items=>items.join('\n')
 const single=(j=0)=>{
   if(terms.length){
     const term=terms[j%terms.length]
     return makeChoice(t('Визначте поняття','Identify the concept'),term.right,[term.left,...terms.map(x=>x.left).filter(x=>x!==term.left).slice(0,3)],term.left+' — '+term.right,j)
   }
   if(numbers.length){
     const z=numbers[j%numbers.length]
     return makeChoice(t('Прочитайте дані','Read the data'),display+'\n'+t('Яке значення має ','What is the value for ')+z.label+'?', [z.value,...numbers.map(x=>x.value)].map(String).slice(0,6).concat(String(numbers.find(x=>x.value!==z.value).value)),z.label+' = '+z.value+' '+unit,j)
   }
   if(blanks.length){
     const x=blanks[j%blanks.length]
     if(blanks.length>=2)return makeChoice(t('Відновіть фрагмент','Restore the excerpt'),x.mask,[x.key,...blanks.slice(0,3).map(y=>y.key)],x.s,j)
   }
   const index=j%facts.length
   return makeChoice(t('Звірте порядок','Check the order'),t('Який фрагмент має номер ','Which excerpt has number ')+(index+1)+'?',[facts[index],...facts.slice(0,3)],facts[index],j)
 }
 const multi=()=>{
   const a=facts.slice(0,3)
   return makeChoice(t('Оберіть два фрагменти','Select two excerpts'),t('Які два фрагменти з наведених з’являються першими у джерелі?','Which two of these excerpts occur first in the source?'),a,a.slice(0,2).join('\n'),1,'multi',2)
 }
 const numeric=(j=0)=>{
   const a=numbers[j],z=numbers.at(-1),diff=String(+Math.abs(z.value-a.value).toFixed(4))
   return b('numeric',t('Модуль різниці','Absolute difference'),display+'\n'+t('Обчисліть модуль різниці для ','Find the absolute difference for ')+a.label+' / '+z.label+'.',{key:diff,unit,tolerance:'0',feedback:'|'+z.value+' − '+a.value+'| = '+diff+' '+unit})
 }
 const title=library.items.find(x=>x.code===code).names[+(args.lang==='en')]
 let why=title+' · '+theme,evidence=base,blocks
 const pack=(bs,ev=base,objective=why)=>{blocks=bs;evidence=ev;why=objective}
 const reasoning=t('На яке свідчення ви спираєтеся? Яка умова змінить висновок?','Which evidence supports your answer? What condition would change it?')
 const goal=t('Зіставте твердження з його підставою.','Match a claim to its evidence.')
 const chunk=Math.ceil(facts.length/2)
 const read1=txt(theme,list(facts.slice(0,chunk))),read2=txt(t('Звірте висновок','Check the conclusion'),list(facts.slice(chunk)))
 const predict=()=>explain(t('Ваш прогноз','Your prediction'),facts[0]+'\n'+t('Що, на вашу думку, буде далі?','What do you expect next?'),facts[1],'predict')
 const slides=(a,type='slides')=>rows(type,title,theme,a.map((s,j)=>[t('Теза ','Claim ')+(j+1),s]))
 const vote=(phase)=>b('survey',phase,t('Який фрагмент варто перевірити першим?','Which excerpt should be checked first?'),{options:list(facts.slice(0,3))})
 const actions=t('Твердження\nДоказ із джерела\nКонтрприклад','Claim\nSource evidence\nCounterexample').split('\n')
 const caseQ=(i=0,type='single')=>{
   const a=pair[i];return makeChoice(t('Оберіть дію','Choose an action'),a.q,a.choices,a.why,i,type)
 }
 const branch=(records,choices,prompt)=>b('branch',title,prompt,{rows:records.map(row=>row.map(ccCell).join(' | ')).join('\n'),choices:list(choices)})
 const evalStep=i=>makeChoice(t('Наступна дія','Next action'),t('Що безпосередньо після цієї дії?','What immediately follows this action?')+'\n'+order[i],[order[i+1],...order.filter((x,j)=>j!==i&&j!==i+1).slice(0,2)],order[i]+' → '+order[i+1],i,'gate')
 const by=k=>ctx.extras[k]||[]
 if(code==='B1')pack([txt(theme,reading),single() ],base,goal)
 if(code==='B3')pack([rows('check',title,t('Перевірте кожне твердження.','Check each statement.'),facts),single()])
 if(code==='B4')pack([rows('list',theme,title,order),rows('check',t('Самоперевірка','Self-check'),t('Виконайте дії та позначте виконані.','Perform and tick each action.'),order)],steps)
 if(code==='B5')pack([txt(theme,reading),rows('list',title,goal,facts),rows('terms',title,theme,glossary),multi()],[...base,...terms])
 if(code==='V1')pack([rows('bars',title,unit,data),txt(t('Межі даних','Data limits'),display+'\n'+t('Яких даних бракує для пояснення відмінностей?','What additional data would explain the differences?'))],numbers)
 if(code==='V3')pack([rows('table',title,theme,table),single()],[...numbers,...terms])
 if(code==='V4')pack([rows('timeline',title,theme,parts('event')),explain(lead,t('Яка подія передувала останній? Чи достатньо цього для висновку про причину?','Which event preceded the last? Does that establish causation?'),parts('event').at(-2).join(' · ')+'\n'+hints)],by('event'))
 if(code==='M4')pack([slides(facts,'motion'),single()])
 if(['M2','M3','P4'].includes(code)){
   const cues=parts('cue'),s=cues.map(x=>x[1]),media={media:file,transcript:list(s),times:list(cues.map(x=>x[0]))}
   const q=makeChoice(t('Звірте початок','Recall the opening'),t('Який фрагмент був першим?','Which excerpt came first?'),s.slice(0,3),s[0],1)
   const m=makeChoice(t('Оберіть дві репліки','Choose two lines'),t('Які дві репліки з цих трьох пролунали першими?','Which two of these three lines came first?'),s.slice(0,3),list(s.slice(0,2)),1,'multi',2)
   if(code==='P4')pack([{...q,type:'pause',question:q.body,body:theme,...media,at:cues[1][0]}],by('cue'))
   else pack([b(code==='M2'?'audio':'video',title,theme,media),code==='M2'?q:m],by('cue'))
 }
 if(code==='P1')pack([read1,predict(),read2,multi()])
 if(code==='P2')pack([predict(),txt(theme,reading),single()])
 if(code==='P3')pack([slides(facts.slice(0,chunk)),predict(),slides(facts.slice(chunk)),multi()])
 if(code==='P5')pack([txt(theme,display),single(),txt(t('Порівняйте записи','Compare entries'),display+'\n'+reasoning),numeric()],[...numbers,...terms])
 if(['A1','A5','A6'].includes(code)){
  const k={A1:'point',A5:'layer',A6:'view'}[code],a=parts(k),offset=k==='view'?1:2
  const scene={...rows(({point:'hotspots',layer:'map',view:'tour'})[k],title,t('Дослідіть усі позначки.','Explore every marker.'),a),image:file}
  const labels=a.slice(0,3).map(z=>z[offset]),descs=a.slice(0,3).map(z=>z[offset+1])
  if(code==='A6')pack([scene,b('short',t('Назвіть об’єкт','Name the object'),descs[0],{rows:labels[0],feedback:labels[0]+' — '+descs[0]})],by(k))
  else pack([scene,makeChoice(title,descs.slice(0,code==='A1'?1:2).join('\n'),labels,descs.map((d,i)=>labels[i]+' — '+d).join('\n'),1,code==='A1'?'single':'multi',code==='A1'?1:2)],by(k))
 }
 if(code==='A4'||code==='F3'){
  const o=b('order',title,t('Відновіть порядок інструкції.','Restore the documented sequence.'),{rows:list(order),feedback:order.join(' → ')})
  if(code==='A4')pack([rows('graph',title,t('Простежте залежності.','Trace the dependencies.'),order.map((s,i)=>[s,i?String(i):'-'])),o],steps)
  else{ o.body=t('Скористайтесь обмеженнями.','Use the constraints.')+'\n'+order.slice(1).map((s,i)=>order[i]+' → '+s).reverse().join('\n');pack([o],steps) }
 }
 if(code==='R3')pack([multi()])
 if(code==='Q1')pack([single(),multi()])
 if(code==='Q2'){
  const x=Math.max(2,Math.round(numbers[0].value)),y=x+3,z=x+9
  const label=t('Нова синтетична вибірка','New synthetic sample')+' · '+unit+'\nL = '+x+' · M = '+y+' · N = '+z+'\n'
  const ask=(limit,choices,i)=>makeChoice(title,label+t('Яке найбільше значення не перевищує ','Which is the largest value not exceeding ')+limit+'?',choices,choices[0]+' ≤ '+limit,i)
  pack([ask(y,['M','N','L'],0),b('numeric',title,label+t('Який запас у L за межі ','What is the margin for L at a cap of ')+y+'?',{key:String(y-x),unit,tolerance:'0',feedback:y+' − '+x+' = '+(y-x)}),ask(y-1,['L','M','N'],1),makeChoice(title,label+t('За якої межі всі варіанти недоступні?','At which cap are all options unavailable?'),[x-1,x,z].map(String),String(x-1)+' < '+x,2)],numbers)
 }
 if(code==='Q3')pack([vote(title)])
 if(code==='Q4'){
  const a=numbers.slice(0,3).sort((x,y)=>x.value-y.value),labels=a.map(v=>v.label),n=numbers.find(v=>v.value!==numbers[0].value)
  const d=[numbers[0],n].sort((a,b)=>a.value-b.value)
  pack([branch([ [t('Мінімум','Minimum'),t('Який запис менший?','Which entry is smaller?'),d[0].label,d[0].label+' = '+d[0].value],[t('Максимум','Maximum'),t('Який запис більший?','Which entry is larger?'),d[1].label,d[1].label+' = '+d[1].value]],d.map(x=>x.label),d.map(x=>x.label+' = '+x.value).join('\n')),numeric()],numbers)
 }
 if(code==='W2')pack([rows('match',title,t('Зіставте поняття з ознаками.','Match concepts and features.'),glossary)],terms)
 if(code==='W4'){
  const trace=[order[0],order[2],order[1]]
  pack([makeChoice(title,t('У якому рядку перше відхилення від інструкції?','Which line first deviates from the instructions?')+'\n'+trace.map((z,i)=>(i+1)+'. '+z).join('\n'),['2','1','3'],order.slice(0,3).join(' → '))],steps)
 }
 if(code==='T2')pack([numeric(),numeric(1)],numbers)
 if(code==='T3'){
  const a=parts('setting'),[label,key,other]=a.at(-1)
  pack([rows('interface',title,a.map(x=>x[0]+' → '+x[1]).join('\n'),a),makeChoice(t('Звірте налаштування','Check the setting'),label,[key,other],label+' → '+key,0,'gate')],by('setting'))
 }
 if(code==='T4')pack([b('code',title,t('Відновіть послідовність фрагментів коду.','Restore the sequence of code fragments.'),{rows:list(parts('code').flat()),feedback:list(parts('code').flat())})],by('code'))
 if(code==='T5'){
  const [tool,schemaName,catalog,a,x,z,y,u]=parts('lab')[0]
  const starter='from schemas import ___\n\n@___\ndef '+tool+'(group_a: ___, group_b: ___) -> ___:\n    """___"""\n    try:\n        return functions.___(___, ___)\n    except ValueError as error:\n        raise ToolError(str(error)) from None'
  pack([b('lab',title,t('Зареєструйте функцію порівняння синтетичних груп і перевірте три виклики.','Register the synthetic group comparison function and test three calls.'),{tool,schemaName,catalog:catalog.split(',').map(s=>s.trim()).join('\n'),starter,unit:u,rows:a+' | '+x+'\n'+z+' | '+y,feedback:t('Поясніть знак різниці та відмову для однакових груп.','Explain the signed difference and rejection of matching groups.')})],by('lab'))
 }
 if(code==='D2'||code==='D4'){
   const z=pair[0],dialog=code==='D4'
   const a=z.choices.map((s,i)=>[s,dialog?t('Клієнт просить підставу. Що покажете?','The client asks for evidence. What would you show?'):t('Звірте наслідок із правилом. Яке рішення залишите?','Check the consequence against the rule. Which decision will you keep?'),z.choices[0],(i?t('Перегляньте початковий вибір. ','Reconsider your initial choice. '):t('Вибір узгоджено. ','Choice confirmed. '))+z.why])
   if(dialog)a.forEach(v=>v[1]=t('Клієнт просить остаточну рекомендацію. Що запропонуєте?','The client wants a final recommendation. What will you propose?'))
   pack([branch(a,z.choices.slice().reverse(),z.q),caseQ(1)],pair.flatMap(x=>x.evidence))
 }
 if(['D3','E1','E2','F4'].includes(code)){
   const [start,floor,u]=parts('limit')[0],opts=parts('option'),ev=[...by('option'),...by('limit')]
   const slider=b('slider',title,t('Виконайте дві проби з різними межами витрат. Знайдіть найбільший допустимий бал.','Try two different cost caps. Find the highest feasible score.'),{rows:list(opts.map(x=>x.join(' | '))),unit:u,floor,start})
   const lab=t('Зіставте обидві проби. Чи змінився найкращий варіант?','Compare your trials. Did the best option change?')
   if(code==='E1')pack([slider,explain(lead,lab,hints)],ev)
   if(code==='E2')pack([explain(t('Гіпотеза','Hypothesis'),slider.rows+'\n'+t('Що зміниться зі збільшенням ліміту?','What changes if the cap increases?'),t('Перевірте припущення у двох пробах.','Test your prediction twice.'),'predict'),slider,rows('form',title,lab,[t('Початкова межа і результат','Initial cap and outcome'),t('Змінена межа і результат','Changed cap and outcome'),t('Висновок','Conclusion')])],ev)
   if(code==='D3'||code==='F4')pack([b('budget',title,(code==='F4'?t('Гра на два ходи. ','Two-turn game. '):'')+t('Максимізуйте сумарний бал за два вибори. Повтори дозволені. Бюджет ','Maximise the total score over two choices. Repeats allowed. Budget ')+start+' '+u,{limit:start,rows:slider.rows})],ev)
 }
 if(code==='E3'){
  const [initial,incoming,limit]=parts('queue')[0]
  pack([b('queue',title,t('Змініть потужність і порівняйте два кроки.','Change the capacity and compare two steps.'),{initial,incoming,limit}),explain(lead,t('Коли черга зростає?','When does the queue grow?'),t('Порівняйте надходження і фактичне обслуговування.','Compare arrivals with completed work.'))],by('queue'))
 }
 if(code==='E4'){
  const [prob,trials]=parts('chance')[0]
  pack([b('chance',title,t('Повторіть експеримент двічі.','Repeat the experiment twice.'),{prob,trials}),explain(lead,t('Чому частки можуть відрізнятися?','Why might observed rates differ?'),t('Очікувана кількість подій за серію — ','Expected count per run · ')+Number(prob)*Number(trials)/100)],by('chance'))
 }
 if(code==='F2')pack([evalStep(0),evalStep(1)],steps)
 const links=()=>rows('links',title,t('Відновіть змістові зв’язки.','Reconstruct the links.'),glossary.map(([l,r])=>[l,t('означає','means'),r]))
 if(code==='K2')pack([links()],terms)
 if(code==='K3')pack([rows('form',title,reading+'\n'+t('Сплануйте застосування до власної задачі.','Plan an application to your own task.'),[t('Продукт','Deliverable'),t('Кроки реалізації','Implementation steps'),t('Критерій успіху','Success criterion'),t('Граничний тест','Boundary test')])])
 if(code==='K4')pack([explain(title,facts[0]+'\n'+reasoning,hints),txt(theme,reading),rows('form',title,t('Перегляньте свою відповідь.','Revisit your answer.'),[t('Що змінилося','What changed'),t('Підстава для зміни','Evidence for the change')])])
 if(code==='G1')pack([vote(t('До обговорення','Before discussion')),explain(title,reading+'\n'+t('Обговоріть із колегою поза програвачем. Який аргумент найпереконливіший?','Discuss outside the player. Which argument is most convincing?'),hints),vote(t('Після обговорення','After discussion'))])
 if(code==='G2')pack([rows('form',title,reading+'\n'+t('Перевірте висновок колеги за цим матеріалом.','Check a peer’s conclusion against this material.'),actions),explain(title,t('Погодьте одну зміну поза програвачем. Яку саме?','Agree on a revision outside the player. What changed?'),hints)])
 if(code==='G3')pack([rows('list',title,reading,[t('Автор висуває тезу','Author proposes a claim'),t('Аналітик знаходить доказ','Analyst finds evidence'),t('Рецензент шукає виняток','Reviewer seeks an exception')]),rows('form',title,t('Обговоріть і зафіксуйте спільне рішення.','Discuss and record your joint decision.'),actions)])
 if(code==='G4')pack([links(),rows('form',title,t('Порівняйте схеми поза програвачем.','Compare maps outside the player.'),[t('Початковий зв’язок','Original link'),t('Спільне виправлення','Joint revision'),t('Підстава','Evidence')])],terms)
 if(!blocks)throw Error('No builder · '+code)
 return assemble(ctx,args,code,blocks,why,evidence)
}
