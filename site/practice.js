// Seven additional formats. State stays language-neutral and JSON serialisable.
function explorer({t,s,d,head,table,pick,opts,toggle,check,rows,front,key,note,draw,submit,complete,unit}){
 s.order??='time';s.cap??='all';s.mark??=[]
 const limit=s.cap==='all'?Infinity:+s.cap
 const filtered=rows.filter(a=>a[1]<=limit).sort((a,b)=>s.order==='time'?a[1]-b[1]:b[2]-a[2])
 const target=front(filtered),expected=key(target)
 if(s.done)return head(t('Що змінив фільтр?','What did filtering change?'))+
   note(t('Повний фронт — ','Full front — ')+key(front(rows))+'. '+d.cap+' '+unit+' → '+expected+'.')+
   table(filtered,[...expected])+'<p>'+t('Сортування змінює порядок, фільтр — склад вибірки.','Sorting changes the order. Filtering changes membership.')+'</p>'
 return head(t('Знайдіть фронт у відфільтрованих даних','Find the front after filtering'),
 t('Задайте ліміт ','Set the cap to ')+d.cap+' '+unit+t(' і позначте всі недоміновані рядки.',' and select all nondominated rows.'))+
 '<div class="controls"><div><small>'+t('Сортування','Sort')+'</small>'+
 pick('sort',[['time',t('Час ↑','Time ↑')],['score',t('Якість ↓','Quality ↓')]],s.order,k=>{s.order=k;draw(false)})+
 '</div><div><small>'+t('Ліміт','Limit')+'</small>'+
 pick('filter',[['all',t('Усі','All')],...[d.cap-1,d.cap].map(m=>[m,m+' '+unit])],s.cap,k=>{s.cap=k;s.mark=[];s.bad=false;draw(false)})+'</div></div>'+
 table(filtered,s.mark)+pick('mark',opts(filtered),s.mark,k=>{s.mark=toggle(s.mark,k);s.bad=false;draw(false)})+
 (s.bad?note(s.mark.some(k=>!expected.includes(k))?t('Є зайва точка. Знайдіть швидшу з не меншою якістю.','Extra point. Look for a faster option of at least the same quality.'):t('Ви пропустили компроміс. Прочитайте рядки у порядку зростання часу.','A trade-off is missing. Read the rows in ascending time order.'),true):'')+
 submit('check',check,()=>{const v=s.mark.slice().sort().join('');s.first??=v;if(v===expected)complete();else{s.bad=true;draw(false)}},limit===d.cap&&s.mark.length>0)
}

function sequence({t,s,d,head,pick,submit,note,draw,complete,check,unit}){
 const tasks=[
  t('Визначити напрями критеріїв і часовий ліміт','Define criterion directions and the time cap'),
  t('Порівняти пари й вилучити доміновані варіанти','Compare pairs and remove dominated options'),
  t('Вилучити варіанти понад ','Remove options above ')+d.cap+' '+unit,
  t('Обрати найвищу якість серед решти','Choose the highest remaining quality'),
  t('Пояснити вибір і перевірити інший ліміт','Justify the choice and test a different cap')]
 s.order??=[]
 const seq=s.order.join('')
 const answers=['01234','02134']
 const prefix=answers.some(v=>v.startsWith(seq))
 const list='<ol class="ordering">'+s.order.map(k=>'<li>'+tasks[k]+'</li>').join('')+'</ol>'
 if(s.done)return head(t('Два допустимі порядки','Two valid orders'))+list+
  note(t('Можна спочатку фільтрувати або порівнювати пари. Якщо A домінує над B за часом і якістю, A теж пройде будь-яку верхню межу часу, яку проходить B. Для спільного бюджету потрібна додаткова перевірка.','Filtering and pairwise comparison can swap. If A dominates B in time and quality, A meets every upper time cap that B meets. A shared budget requires another check.'))
 return head(t('Зберіть алгоритм','Build the procedure'),t('Вибирайте кроки по черзі. Спочатку сформулюйте задачу, а до вибору виконайте обидві перевірки.','Choose steps in order. Define the task first and perform both checks before making a choice.'))+list+
 pick('add',[3,1,4,0,2].filter(i=>!s.order.includes(String(i))).map(i=>[i,tasks[i]]),'',k=>{s.order.push(k);s.bad=false;draw()})+
 (s.bad?note(!seq.startsWith('0')?t('Спершу визначте, які значення кращі.','First decide which values are preferable.'):t('Вибір можливий після обох перевірок. Завершіть поясненням.','Decide after both checks. End with a justification.'),true):'')+
 '<div class="picks">'+submit('undo',t('Скасувати крок','Undo last'),()=>{s.order.pop();s.bad=false;draw()},seq.length>0,'secondary')+
 submit('clear',t('Заново','Clear'),()=>{s.order=[];s.bad=false;draw()},seq.length>0,'secondary')+
 submit('check',check,()=>{s.first??=seq;if(prefix)complete();else{s.bad=true;draw()}},seq.length===5)+'</div>'
}

function spot({t,s,d,rows,head,table,pick,opts,note,draw,complete,best,unit,math}){
 const cap=d.cap-1,v=best(rows,cap),wrong=best(rows,d.cap),k=wrong[0]
 const lines=[
  t('Потрібна максимальна якість за часу ≤ ','Maximise quality with time ≤ ')+cap+' '+unit+'.',
  t('Для перевірки ліміту округлюємо ','For the cap check, round ')+cap+t(' до ',' up to ')+d.cap+'.',
  t('Після округлення обираємо ','After rounding we select ')+k+' ('+wrong[2]+').']
 if(s.done)return head(t('Виправлений висновок','Corrected conclusion'))+
  note(k+' · '+wrong[1]+' > '+cap+' '+unit+'. '+v[0]+' · '+v[1]+' ≤ '+cap+' '+unit+' · '+v[2]+'/100.')+table(rows,[v[0]],cap)
 if(!s.n)return head(t('Знайдіть першу помилку аналітика','Find the analyst’s first mistake'),t('Ліміт жорсткий. Позначте перший необґрунтований крок.','The cap is strict. Select the first unjustified step.'))+
  table()+pick('line',lines.map((x,i)=>[i,(i+1)+'. '+x]),s.line,k=>{s.first??=k;s.line=k;if(k==='1')s.n=1;draw()})+
  (s.line!=null?note(s.line==='0'?t('Початкова мета відповідає умові.','The initial goal matches the brief.'):t('Це наслідок. На якому кроці змінили умову?','That is a consequence. Where did the rule change?'),true):'')
 return head(t('Тепер виправте рішення','Now fix the decision'),t('Не округлюйте. Яка модель найкраща за ліміту ','No rounding. Which model is best within ')+cap+' '+unit+'?')+table()+
  pick('fix',opts(rows),s.choice,k=>{s.choice=k;if(k===v[0])complete();else draw(false)})+
  (s.choice?note(math.get(s.choice)[1]>cap?t('Час перевищує ліміт.','Time exceeds the cap.'):t('Серед допустимих є краща якість.','An eligible option scores higher.'),true):'')
}

function numeric({t,s,head,table,get,unit,esc,input,save,note,submit,draw,complete,check,root}){
 const a=get('B'),b=get('D'),change=b[2]-a[2],extra=b[1]-a[1],value=extra/change
 const label=unit+t(' на бал',' per point')
 const fmt=x=>Number(x.toFixed(2)).toString().replace('.',t(',','.'))
 if(s.done)return head(t('Ціна одного бала','Time per additional point'))+
   note('('+b[1]+' − '+a[1]+') / ('+b[2]+' − '+a[2]+') = '+fmt(value)+' '+label+'.')+
   '<p>'+t('Це середній обмін для переходу B → D. Між точками немає гарантованої проміжної моделі.','This is the average trade-off for B → D. Intermediate options are not guaranteed.')+'</p>'
 input(el=>{s.value=el.value.slice(0,12);save()})
 return head(t('Скільки часу коштує один бал?','How much extra time per point?'),
 t('Перейдіть від B до D. Поділіть додатковий час на приріст якості. Допуск ±0,01.','Move from B to D. Divide extra time by quality gained. Tolerance ±0.01.'))+
 table([a,b])+'<label>'+label+'<input id="value" type="text" inputmode="decimal" maxlength="12" value="'+esc(s.value||'')+'"></label>'+
 (s.bad?note([t('Введіть число без одиниць.','Enter a number only.'),t('Це різниця часу. Поділіть її на приріст якості.','This is the time difference. Divide by the quality gain.'),t('Одиниці обернені. Час має бути в чисельнику.','Units are reversed. Put time in the numerator.'),t('Використайте різниці обох стовпців.','Use differences in both columns.')][s.bad-1],true):'')+
 submit('check',check,()=>{
  const raw=root.querySelector('#value').value.trim().replace(',','.')
  const x=/^(?:\d+\.?\d*|\.\d+)$/.test(raw)?Number(raw):NaN
  if(Number.isFinite(x))s.first??=x
  if(Math.abs(x-value)<=0.01+Number.EPSILON*Math.max(1,Math.abs(value)))complete()
  else{s.bad=!Number.isFinite(x)?1:x===extra?2:Math.abs(x-1/value)<.011?3:4;draw();root.querySelector('#value').focus()}
 })
}

function branch({t,s,d,rows,head,pick,opts,table,note,draw,complete,best,get,unit,submit}){
 const firstCap=d.cap,initial=best(rows,firstCap),a=get(s.route)
 const late=a?.[1]>firstCap,weak=a?.[2]<initial[2]
 const mode=late?0:weak?1:2
 const cap=[d.rows[0][1],d.slider[1],d.cap-1][mode],winner=best(rows,cap)
 const consequence=[
 t('Запит не вклався в час. Система переходить на резервний канал.','Timeout. Requests now use the fallback channel.'),
 t('Запит вчасний, але якість можна підвищити. Для повторної перевірки доступно більше часу.','On time, but quality could improve. The review queue allows extra time.'),
 t('Першу перевірку пройдено. Пік навантаження скорочує ліміт.','First check passed. Peak load shortens the cap.')][mode]
 if(!a)return head(t('Старт сесії','Start of the session'),t('Потрібна найвища якість за ліміту ','Aim for maximum quality within ')+firstCap+' '+unit+'. '+t('Ваш вибір вплине на наступний запит.','Your choice changes the next request.'))+
  table()+pick('start',opts(rows),'',k=>{s.route=k;s.n=1;draw()})
 const b=get(s.second)
 if(s.done)return head(t('Наслідки двох рішень','Consequences of both decisions'),a[0]+' → '+b[0])+note(consequence,mode!==2)+
  table(rows,[initial[0],winner[0]])+note(firstCap+' '+unit+' → '+initial[0]+', '+cap+' '+unit+' → '+winner[0]+'. '+t('Спробуйте інший перший хід і порівняйте умови.','Try another opening move and compare the constraints.'))
 return head(t('Другий запит','Second request'),a[0]+' · '+a[1]+' '+unit+'. '+consequence)+
 '<p>'+t('Новий ліміт — ','New cap — ')+cap+' '+unit+'.</p>'+table()+
 pick('choose',opts(rows),s.second,k=>{s.second=k;s.attempted??=k;draw(false)})+
 (b?b===winner?submit('end',t('Розібрати рішення','Review decisions'),()=>complete()):note(b[1]>cap?t('Ще один тайм-аут. Перевірте час.','Another timeout. Check the time.'):t('Існує кращий допустимий варіант.','A better feasible option exists.'),true):'')
}

function explain({t,s,d,head,table,input,save,root,esc,submit,pick,toggle,draw,note,complete,best,rows,unit}){
 const caps=[d.cap,d.cap-1],w=caps.map(c=>best(rows,c))
 const criteria=[t('Названо обидва рішення','Both decisions named'),t('Наведено величини й одиниці','Values and units cited'),t('Пояснено, чому вибір змінюється','Explained why the choice changes')]
 const q=t('Як зміниться вибір?','How does the choice change?'),brief=caps.join(' → ')+' '+unit+'. '+t('Поясніть вибір колезі. Наведіть хоча б два числа. Використовуйте лише синтетичні дані.','Explain to a colleague. Include at least two numbers. Use synthetic data only.')
 const answer='<blockquote>'+esc(s.text||'')+'</blockquote>'
 if(!s.n){
   input(el=>{s.text=el.value.slice(0,360);save()})
   return head(q,brief)+table()+'<label>'+t('Власне пояснення · до 360 символів','Your explanation · up to 360 characters')+
    '<textarea id="reply" maxlength="360" rows="5">'+esc(s.text||'')+'</textarea></label>'+
    (s.invalid?note(t('Напишіть щонайменше 20 символів і вкажіть два числа. Зміст оціните ви або викладач.','Use at least 20 characters and two numbers. You or your teacher will judge the reasoning.'),true):'')+
    submit('review',t('Зіставити зі зразком','Compare with a model answer'),()=>{
      s.text=root.querySelector('#reply').value.trim().slice(0,360);s.invalid=s.text.length<20||(s.text.match(/\d+/g)||[]).length<2
      if(!s.invalid){s.n=1;s.rubric=[]}draw()
    })
 }
 const ref=w.map((a,i)=>caps[i]+' '+unit+' → '+a[0]+' ('+a[1]+' '+unit+', '+a[2]+'/100)').join('. ')+'. '+w[0][1]+' > '+caps[1]+'.'
 return head(t('Зіставте аргументи','Compare the reasoning'),brief)+answer+note(ref)+
  '<p>'+t('Позначте критерії, виконані у вашій першій відповіді. Самооцінка не є автоматичною оцінкою змісту.','Mark the criteria your first response met. This is self-review. Content is not automatically graded.')+'</p>'+
  pick('criterion',criteria.map((a,i)=>[i,a]),s.rubric,k=>{s.rubric=toggle(s.rubric,k);draw(false)},s.done)+
  (s.done?note(t('Самооцінка — ','Self-review — ')+s.rubric.length+'/3. '+(s.rubric.length===3?t('Попросіть колегу перевірити аргумент.','Ask a peer to check your reasoning.'):t('Наступного разу додайте пропущені елементи.','Include the missing elements next time.'))):
   submit('end',t('Зберегти самооцінку','Record self-review'),()=>complete()))
}

function transfer({t,s,d,math,key,front,dom,best,unit,head,table,opts,pick,toggle,note,draw,submit,complete}){
 // No item-level feedback until the whole answer is committed.
 s.seed??=Math.floor(Math.random()*100000)
 s.keep??=[];s.by??={};s.basis??={}
 const seed=s.seed,delta=seed%31,values=d.exam,letters=values.map(a=>a[0]).sort()
 const sorted=values.map((a,i)=>[letters[(i+seed)%values.length],a[1]+delta,a[2]-(seed%4)])
 const r=sorted.slice().sort((a,b)=>a[0].localeCompare(b[0]))
 const caps=d.examCaps.map(v=>v+delta),w=caps.map(v=>best(r,v))
 const removed=r.filter(a=>!s.keep.includes(a[0]))
 const actual=front(r),out=r.filter(a=>!actual.includes(a))
 const basis=(b,a)=>b[1]===a[1]?'quality':b[2]===a[2]?'time':'both'
 const cause=[['time',t('Швидша, якість рівна','Faster, equal quality')],['both',t('Краща за обома','Better on both')],['quality',t('Вища якість, час рівний','Higher quality, equal time')]]
 const grounds=[['quality',t('Змінилась якість моделей','Model quality changed')],['limit',t('Попередня модель вийшла за ліміт. Обрано найвищу допустиму якість.','The previous model exceeds the new cap. The highest feasible quality wins.')],['fast',t('Завжди потрібна найшвидша модель','Always choose the fastest model')]]
 const labels=[t('Повний фронт','Complete front'),t('Доказ кожного вилучення','Justify every exclusion'),t('Початковий ліміт','Initial cap'),t('Новий ліміт та причина','New cap and reason')]
 const prop=(j,txt)=>'<h3>'+(j+1)+' · '+labels[j]+'</h3><p>'+txt+'</p>'
 if(s.done){
   const lines=out.map(a=>{const b=math.witnesses(a,r)[0];return b[0]+' → '+a[0]+' · '+b[1]+' ≤ '+a[1]+', '+b[2]+' ≥ '+a[2]}).join('<br>')
   const solutions=[key(actual),lines,caps[0]+' '+unit+' → '+w[0][0],w[0][1]+' > '+caps[1]+' '+unit+' → '+w[1][0]+' ('+w[1][2]+'/100)']
   const user=[s.keep.slice().sort().join(''),removed.map(([k])=>s.by[k]+' → '+k+' · '+cause.find(a=>a[0]===s.basis[k])[1]).join('<br>'),s.high,s.low+' · '+grounds.find(a=>a[0]===s.why)[1]]
   return head(t('Самостійна спроба','Independent attempt'),s.score/25+' / 4 · '+(s.passed?t('Усі дії підтверджено.','All four criteria met.'):t('Розберіть помилки. Наступна спроба матиме інші дані.','Review your mistakes. Your next attempt uses different data.')))+table(r)+
    labels.map((x,i)=>note('<strong>'+(s.checks[i]?'✓ ':'× ')+x+'</strong><br>'+t('Ви обрали — ','You chose — ')+user[i]+'<br>'+t('Еталон — ','Reference — ')+solutions[i],!s.checks[i])).join('')
 }
 function select(field,k){s[field]=k;draw(false)}
 function submitExam(){
    const first=key(actual)===s.keep.slice().sort().join('')
    const witness=out.every(a=>{
      const b=math.get(s.by[a[0]],r)
      return b&&dom(b,a)&&s.basis[a[0]]===basis(b,a)
    })&&removed.every(a=>dom(math.get(s.by[a[0]],r),a))
    s.checks=[first,witness,s.high===w[0][0],s.low===w[1][0]&&s.why==='limit']
    const hits=s.checks.filter(Boolean).length
    complete(hits*25,hits===d.transferRequired)
 }
 const valid=s.keep.length&&removed.every(([k])=>s.by[k]&&s.basis[k])&&s.high&&s.low&&s.why
 return head(t('Рішення без підказок','Decide without hints'),t('Максимізуйте якість за обмеження часу. Подайте всі чотири відповіді разом. Залік — 4 із 4.','Maximise quality under a time cap. Submit all four parts together. Pass mark — 4 out of 4.'))+table(r)+
  prop(0,t('Позначте всі недоміновані моделі до обмеження часу.','Select all nondominated models before applying the time cap.'))+
  pick('keep',opts(r),s.keep,k=>{s.keep=toggle(s.keep,k);delete s.by[k];delete s.basis[k];draw(false)})+
  prop(1,t('Для кожної вилученої моделі вкажіть, хто її домінує і за якою ознакою.','For each excluded model, identify a dominating model and explain why.'))+
  (s.keep.length?removed.map(([k])=>'<fieldset><legend>'+t('Вилучаємо ','Excluding ')+k+'</legend>'+
   pick('by'+k,opts(r.filter(a=>a[0]!==k)),s.by[k],v=>{s.by[k]=v;draw(false)})+
   pick('basis'+k,cause,s.basis[k],v=>{s.basis[k]=v;draw(false)})+'</fieldset>').join(''):'')+
  prop(2,t('Оберіть модель за ліміту ','Choose a model for ')+caps[0]+' '+unit+'.')+pick('high',opts(r),s.high,k=>select('high',k))+
  prop(3,t('Яку модель оберете за ліміту ','Which model would you choose for ')+caps[1]+' '+unit+t(' і чому?',' and why?'))+
  pick('low',opts(r),s.low,k=>select('low',k))+pick('reason',grounds,s.why,k=>select('why',k))+
  submit('submit',t('Подати всі відповіді','Submit all answers'),submitExam,!!valid)
}

