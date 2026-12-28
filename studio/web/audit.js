// Run against the exact editable revision at each ZIP export, including imports.
function redTeam(project,lang=project.lang){
 const t=(u,e)=>lang==='uk'?u:e,blocks=[],warnings=[],observations=[],keysForReview=[]
 const single=project.schema!=='cc.course/1'
 const c=single?{schema:'cc.course/1',title:project.title,goal:project.goal,pass:project.pass,lang:project.lang,audience:project.audience,lessons:[project]}:project
 const stop=(rule,msg)=>blocks.push({rule,msg}),warn=(rule,msg)=>warnings.push({rule,msg})
 const seen=new Set(),visible=new Set(),forms=[],d1=[],decisions=[]
 const clean=s=>norm(s).replace(/[\s.!?…]+$/gu,'')
 const tier=evidenceType(c)
 const errors=single?inspect(project,lang):checkCourse(project,lang)
 if(errors.length)errors.forEach(e=>stop('schema',e))
 let count=0,copiable=0,reflections=0,minutes=0
 if(!errors.length)for(const [j,l] of c.lessons.entries()){
   minutes+=l.minutes
   for(const [i,b] of l.blocks.entries()){
     const k=b.type,graded=l.mode==='score'&&gradeTypes.includes(k),id=(j+1)+'.'+(i+1)+' '+l.code+' · '
     const r=b.rows?cells(b.rows):[],s=clean(b.body),options=b.options?lines(b.options):[]
     if(k==='reflect'||k==='form')reflections++
     if(Object.hasOwn(researchTags,k))reflections++
     if(k==='debugLab')warn('trace',id+t('У таблиці наведено контрольні результати. Фактичний запуск коду оцініть окремо.','This table contains supplied traces. Verify a real code run separately.'))
     if(k==='lab')warn('simulation',id+t('Симуляція не підтверджує виконання Python. Попросіть реальний запуск.','Simulation cannot establish Python execution. Request a live run.'))
     if(k==='order'&&lines(b.rows).length>l.minutes*5)warn('pace',id+t('Перевірте час на картку.','Check time per card.'))
     if(graded){
       count++
       const selected=options.length?keys(b.key).map(n=>options[n-1]):[]
       const key=selected.join(' / ')||(['short','order','code'].includes(k)?lines(b.rows).join(' → '):k==='chart'?r[+b.key-1].join(' · '):b.key||r.map(x=>['gap'].includes(k)?x[1]:x.at(-1)).join(' / '))
       const sig=k+' '+s+' '+(options.length?options.map(clean).sort().join():b.rows||'')
       if(seen.has(sig))warn('repeat',id+t('Завдання дублює попереднє.','Repeated assessment item.'))
       seen.add(sig)
       const caseItem=l.code==='D1'&&k==='single'
       if(caseItem){
         if(!b.feedback?.trim()||clean(b.feedback)===clean(key))stop('rationale',id+t('Додайте пояснення рішення.','Explain the decision.'))
         if(options.length<3)stop('alternatives',id+t('Потрібні дві різні альтернативи до ключа.','Supply two alternatives to the key.'))
         if(d1.includes(s))stop('duplicate',id+t('Ситуації повторюються. Змініть вирішальну умову.','Duplicate case. Vary the deciding condition.'))
         if(visible.has(s))stop('rehearsal',id+t('Оцінювана ситуація вже траплялася у практиці.','Scored case was already rehearsed.'))
         d1.push(s);decisions.push(key)
         if(/^(?:відповідь|ключ|answer|correct answer)\s*[:=]/im.test(b.body)||/(?:правильна відповідь|correct answer)\s*[:=]/i.test(b.body))stop('disclosed',id+t('Вилучіть підказку з ключем.','Remove the answer cue.'))
         const sum=b.body.match(/(?:^|\s)(\d+)\s*([+−-])\s*(\d+)\s*[?=.]?\s*$/)
         if(sum&&/^-?\d+$/.test(key)&&Number(key)!==(+sum[1]+(sum[2]==='+'?1:-1)*Number(sum[3])))stop('sum',id+t('Ключ суперечить арифметичній дії.','Key contradicts the arithmetic expression.'))
         const cx=clean(b.feedback)
         const named=options.filter(o=>o.length>=4&&cx.endsWith(' '+clean(o)))
         if(named.length===1&&named[0]!==key&&/(?:дорівнює|equals|правильна відповідь|correct answer|висновок|conclusion)/.test(cx))stop('explanation',id+t('Пояснення підказує інший варіант.','The rationale indicates a different option.'))
         const m=b.body.match(/X = (\d+) · Y = (\d+) · Z = (\d+)\n(.+?) (\d+) [^\n]+[.]$/)
         if(m&&/^(Оберіть най|Choose the (smallest|greatest))/.test(m[4])){
           const lower=/найменше|smallest/.test(m[4]),lim=+m[5]
           const valid=m.slice(1,4).map((x,i)=>({x:+x,k:'XYZ'[i]})).filter(o=>lower?o.x>=lim:o.x<=lim).sort((a,b)=>lower?a.x-b.x:b.x-a.x)
           if(valid[0]?.k!==key)stop('constraint',id+t('Ключ суперечить числовій межі.','Key conflicts with the numeric constraint.'))
         }
       }
       const shown=visible.has(s)||(['order','code'].includes(k)&&visible.has(clean(b.rows)))||
       (k==='single'&&selected.some(x=>visible.has(clean(b.body.replace('___',x)))||visible.has(clean(b.body.split('\n').at(-1)))))||
       (k==='gap'&&r.every(a=>visible.has(clean(a[0].replace('___',a[1])))))||
       (k==='numeric'&&(b.body.match(/ = [0-9.]+/g)||[]).length===2&&/абсолютна різниця|absolute difference/i.test(b.body))
       if(shown)copiable++
       if(k==='numeric'){
         const nums=Array.from(b.body.matchAll(/ = ([0-9.]+)/g),m=>+m[1])
         if(nums.length===2&&/абсолютна різниця|absolute difference/i.test(b.body)&&Math.abs(+b.key-Number(Math.abs(nums[0]-nums[1]).toFixed(4)))>Number(b.tolerance))stop('arithmetic',id+t('Перерахуйте різницю.','Recalculate the difference.'))
       }
       if(k==='single'&&options.some(v=>clean(v)===clean(b.feedback))&&clean(b.feedback)!==clean(key))stop('conflict',id+t('Пояснення дослівно вказує на іншу дію.','Feedback names a different option.'))
       if(k==='single'&&selected.length&&b.feedback?.includes('→')){
         const conclusion=clean(b.feedback.split('→').at(-1))
         if(options.some(v=>clean(v)===conclusion)&&conclusion!==clean(key))stop('key',id+t('Ключ не відповідає поясненню.','Key contradicts the explanation.'))
       }
       keysForReview.push({id,prompt:b.question||b.body,key,feedback:b.feedback||''})
       forms.push(l.code)
     }else{
       visible.add(s)
       if(b.rows)visible.add(clean(b.rows))
       if(k==='terms')r.forEach(x=>visible.add(clean(x[1])))
       if(k==='slides')r.forEach(x=>{
          visible.add(clean(x[1]))
          if(typeof Intl.Segmenter==='function')for(const u of new Intl.Segmenter(c.lang,{granularity:'sentence'}).segment(x[1]))visible.add(clean(u.segment))
       })
     }
   }
 }
 const required=Math.ceil(count*c.pass/100),needed=Math.max(0,required-(count-d1.length))
 if(!errors.length){
   const locked=c.assessment==='decisions'
   // A choice of two labels is not evidence of selecting a feasible action.
   const action=/обрати|вибрати|розподілити|максимізувати|choose|select|allocat|maximi[sz]e/i.test(c.goal)
   const quantitative=/бюджет|вартіст|обмежен|q[- ‑–]?(знач|value)|budget|cost|constraint|capacity/i.test(c.goal)
   if(count&&action&&quantitative){
     for(const item of keysForReview){
       if(/Які два підписи переплутано|Which two labels were switched|Ви редагуєте конспект|You are editing notes/i.test(item.prompt)){
         stop('alignment',item.id+t('Завдання перевіряє підписи або редактуру. Для вибору дії за обмеженням додайте дві ситуації з даними або виберіть перевірку викладачем.','This checks labelling or editing. Supply two decisions with constraints and data, or select instructor assessment.'))
       }
     }
   }
   if(locked&&(count!==2||d1.length!==2||required!==2))stop('pair',t('Залиште оцінюваними лише два різні D1. Поріг має бути понад 50 %.','Score only two distinct D1 decisions. Set the pass mark above 50%.'))
   if(c.assessment==='external'&&count)stop('external',t('Ручна перевірка потребує режиму практики для всіх елементів.','Instructor review requires all lessons to be practice.'))
   if(count&&d1.length&&needed<d1.length)stop('compensation',t('Помилку в D1 можна компенсувати іншими балами. Змініть поріг або склад заліку.','Other points can offset a wrong case. Adjust scoring or the pass mark.'))
   if(count&&tier==='perform'&&!single)stop('performance',t('Мета потребує виконання. Перейдіть до практики й перевірте роботу окремо.','Performance outcome. Use practice with instructor review.'))
   if(count&&tier==='apply'&&!single&&d1.length<2&&!(forms.filter(x=>x==='Q2').length>=2&&copiable<count))
      stop('transfer',t('Мета передбачає рішення. Потрібні дві нові ситуації, підсумкове завдання Q2 або зовнішня оцінка.','Decision outcome. Supply two new cases, a Q2 assessment or instructor review.'))
   if(d1.length>1&&new Set(decisions.map(clean)).size===1)stop('constant',t('Одна й та сама дія дає всі бали за ситуації. Змініть один кейс.','The same action solves every case. Revise a case.'))
   if(count&&copiable>=required){
      const msg=t('Повторення або просте віднімання може дати залік. Перевірте новизну завдань.','Repetition or simple subtraction may pass. Review item novelty.')
      if(tier!=='recall'||locked)stop('replay',msg);else warn('replay',msg)
   }
   if(count===1)warn('single',t('Весь бал визначається одним блоком.','A single block determines the score.'))
   if(!count)warn('ungraded',t('LMS отримає завершення без бала. Підготуйте окрему перевірку.','LMS receives completion without a grade. Arrange separate review.'))
   if(reflections)warn('writing',t('Зміст письмових відповідей не оцінюється автоматично.','Written explanations are not graded automatically.'))
   if(c.lessons.some(l=>l.code==='W1'))warn('order',t('Підтвердьте, що порядок обов’язковий.','Confirm the sequence is mandatory.'))
   observations.push(t('Оцінювані блоки','Scored blocks')+' · '+count+'　'+t('Потрібно','Required')+' · '+required+'　D1 · '+needed+'/'+d1.length)
   observations.push(t('Ознаки повторення або підстановки чисел','Replay or value substitution cues')+' · '+copiable+'/'+count)
 }
 return {schema:'cc.review/1',version:'1.3',title:c.title,goal:c.goal,tier,minutes,count,required,copiable,cases:d1.length,needed,blocks,warnings,observations,keysForReview}
}
function requireReview(project){
 const result=redTeam(project)
 if(result.blocks.length)throw Error(result.blocks.map(x=>x.msg).join('\n'))
 return result
}
function reviewPanel(project,save){
 const report=redTeam(project,ui),blocked=report.blocks.length>0,snapshot=JSON.stringify(project)
 const box=popup(tr('Педагогічний ред-тім','Pedagogical red team'))
 $('popup').classList.add('auditDialog')
 $('popup').addEventListener('close',()=>$('popup').classList.remove('auditDialog'),{once:true})
 const state=el('section',null,blocked?'reviewStop':'reviewOk');state.id='reviewState'
 state.append(el('b',blocked?tr('Експорт зупинено','Export blocked'):tr('Автоматичні перевірки пройдено','Automated checks passed')),el('p',report.goal))
 for(const s of report.observations)state.append(el('div',s))
 box.append(state)
 for(const list of [report.blocks,report.warnings])for(const x of list)box.append(el('p',x.msg,list===report.blocks?'bad':'muted'))
 if(report.keysForReview.length){
  const keys=el('details');keys.open=true
  keys.append(el('summary',tr('Завдання, ключі й пояснення','Tasks, keys and explanations')))
  for(const q of report.keysForReview)keys.append(el('p',q.id+q.prompt),el('b',q.key),el('p',q.feedback,'muted'))
  box.append(keys)
 }
 const actions=el('div',null,'actions')
 const back=click(tr('До редагування','Back to editing'),hide),json=click(tr('Звіт JSON','Review JSON'),()=>projectFile(report,'CC-review'))
 json.id='reviewJSON';actions.append(back,json)
 if(!blocked&&save){
   const check=el('input');check.type='checkbox';check.id='reviewApprove'
   const row=field(tr('Звірив мету, факти, ключі й новизну завдань. Письмові відповіді перевірю окремо.','I reviewed the outcome, facts, keys and novelty. I will review written responses separately.'),check)
   row.className='toggle';box.append(row)
   const go=click(tr('Завантажити SCORM','Download SCORM'),()=>{
     if(!check.checked)return
     if(snapshot!==JSON.stringify(project)||(project!==course&&project!==doc))return box.prepend(el('p',tr('Проєкт змінився. Повторіть перевірку.','Project changed. Run the review again.'),'bad'))
     try{requireReview(project);save();hide()}catch(e){box.prepend(el('p',e.message,'bad'))}
   },'primary')
   go.id='releaseZip';go.disabled=true;check.onchange=()=>go.disabled=!check.checked;actions.append(go)
 }
 box.append(actions)
}
