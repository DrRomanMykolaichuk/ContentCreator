// Additional bilingual activities. Each implementation also runs as a standalone module.
function checklist({t,s,d,head,table,pick,submit,note,unit,rows,opts,get,draw,complete}){
 const a=get('D'),b=get('B'),cap=d.cap
 const checks=[t('1. Відкиньте час понад межу. Рівність дозволена.','1. Exclude times above the cap. Equality is allowed.'),
 t('2. Порівнюйте якість тільки серед допустимих.','2. Rank quality among eligible options only.'),
 t('3. Перевірте рішення за зміни межі на одиницю.','3. Test the choice one unit below the cap.')]
 if(s.done)return head(t('Пам’ятка для наступного рішення','Checklist for your next decision'))+'<ol>'+checks.map(x=>'<li>'+x.slice(3)+'</li>').join('')+'</ol>'+
 note('D · '+a[1]+' '+unit+' ≤ '+cap+'. '+t('Коли межа зменшується до ','When the cap drops to ')+(cap-1)+', B · '+b[1]+' '+unit+', '+b[2]+'/100.')
 s.read??=[]
 return head(t('Три перевірки перед вибором','Three checks before committing'),t('Позначайте пункти під час перевірки даних.','Tick each rule as you review the data.'))+table(rows)+
 pick('rule',checks.map((x,i)=>[i,x]),s.read,k=>{s.read=s.read.includes(k)?s.read.filter(x=>x!==k):[...s.read,k];draw(false)})+
 (s.read.length===3?'<h3>'+t('Колега обрав D за межі ','A colleague chose D at a cap of ')+(cap-1)+' '+unit+'. '+t('Яка модель має її замінити?','Which model should replace it?')+'</h3>'+
 pick('choose',opts(rows),s.last,k=>{s.first??=k;s.last=k;if(k==='B')complete();else draw(false)})+
 (s.last?note(get(s.last)[1]>cap-1?checks[0]:checks[1],true):''):'')
}

function multiple({t,s,d,head,table,pick,submit,note,unit,rows,opts,get,draw,complete,check}){
 const q=get('B')[2],cap=d.cap
 const correct=rows.filter(a=>a[1]<=cap&&a[2]>=q).map(a=>a[0])
 s.selected??=[]
 const extras=s.selected.filter(k=>!correct.includes(k)),missing=correct.filter(k=>!s.selected.includes(k))
 if(s.done)return head(t('Перетин двох умов','Intersection of constraints'))+table(rows,correct)+
 note(correct.join(' + ')+t(' проходять обидві умови. Одна рівність припадає на якість, друга на час.',' meet both constraints. One ties the quality threshold and the other ties the deadline.'))
 let msg=''
 if(s.bad){
   if(extras.length){const v=get(extras[0]);msg=v[0]+' · '+(v[1]>cap?v[1]+' '+unit+' > '+cap:v[2]+' < '+q)}
   else if(missing.length)msg=t('Пропущено допустимий рядок. Перевірте обидві рівності.','An eligible row is missing. Check both equalities.')
 }
 return head(t('Усі допустимі моделі','All eligible models'),t('Позначте всі моделі, що задовольняють обидві умови.','Select every model satisfying both requirements.'))+
 '<p class="math">t ≤ '+cap+' '+unit+' · q ≥ '+q+'</p>'+table(rows)+
 pick('select',opts(rows),s.selected,k=>{s.selected=s.selected.includes(k)?s.selected.filter(a=>a!==k):s.selected.concat(k);s.bad=false;draw(false)})+
 (msg?note(msg,true):'')+submit('check',check,()=>{s.first??=[...s.selected];if(!missing.length&&!extras.length)complete();else{s.bad=true;draw(false)}},!!s.selected.length)
}

function blanks({t,s,d,head,table,get,pick,submit,note,unit,draw,complete,check}){
 const a=get('B'),b=get('D'),c=get('C')
 const fields=[[t('Кого обійшла B?','Which model did B beat?'),['A','C','D'],'C'],
  [t('На скільки швидша B?','How much faster is B?'),[c[1]-a[1],b[1]-a[1],b[1]],String(c[1]-a[1])],
  [t('Приріст якості в балах','Quality gain in points'),[a[2]-c[2],b[2]-c[2],a[2]],String(a[2]-c[2])]]
 s.filled??={}
 const sentence='B '+t('домінує над ','dominates ')+(s.filled[0]||'___')+t(', бо працює швидше на ',', saving ')+(s.filled[1]||'___')+' '+unit+t(' і має на ',' and gaining ')+(s.filled[2]||'___')+t(' б. вищу якість.',' quality points.')
 if(s.done)return head(t('Точне порівняння','A precise comparison'))+note(sentence)+table([a,c])
 return head(t('Заповніть три пропуски','Fill the three gaps'))+table([get('A'),a,c,b])+'<p class="math">'+sentence+'</p>'+
 fields.map(([name,values],i)=>'<fieldset><legend>'+name+'</legend>'+
 pick('fill'+i,[...new Set(values)].sort((x,y)=>String(x).localeCompare(String(y))).map(v=>[v,v]),s.filled[i],k=>{s.filled[i]=k;s.wrong=null;draw(false)})+'</fieldset>').join('')+
 (s.wrong!=null?note([t('Домінування: не гірше за обома показниками й краще хоча б за одним. У цій парі B краща за обома.','Dominance means no worse on either measure and better on at least one. In this pair, B improves both.'),t('Від повільнішого часу відніміть швидший.','Subtract the faster time from the slower one.'),t('Від якості B відніміть якість C.','Subtract C quality from B quality.')][s.wrong],true):'')+
 submit('check',check,()=>{s.first??={...s.filled};s.wrong=fields.findIndex((f,i)=>s.filled[i]!==f[2]);if(s.wrong<0)complete();else draw()},fields.every((_,i)=>s.filled[i]))
}


function adaptive({t,s,d,head,pick,table,rows,opts,get,unit,draw,note,complete}){
 const cap=d.cap,a=get('D'),b=get('B')
 if(s.done)return head(t('Ваш шлях','Your route'))+
 note(t('Перша відповідь — ','First response — ')+s.first+'. '+(s.route==='direct'?t('Ви одразу перейшли до перенесення.','You went straight to transfer.'):s.route==='limit'?t('Ви перевірили межу часу.','You checked the deadline.'):t('Ви порівняли якість допустимих.','You compared eligible quality values.')))+
 note('D · '+a[2]+'/100 @ '+cap+' '+unit+'. '+t('За меншої межі найкраща B.','Under the tighter cap, B wins.'))
 if(!s.first)return head(t('Діагностичне питання','Diagnostic item'),t('Максимізуйте якість за часу до ','Maximise quality at or below ')+cap+' '+unit+'.')+
 table(rows)+pick('start',opts(rows),null,k=>{s.first=k;s.route=k==='D'?'direct':get(k)[1]>cap?'limit':'quality';s.ready=k==='D';draw()})
 if(!s.ready){
   const limit=s.route==='limit'
   return head(limit?t('Корекція обмеження','Recheck feasibility'):t('Корекція критерію','Recheck the objective'),
   limit?t('Яка з цих двох моделей не перевищує ліміт?','Which of these two meets the deadline?'):t('Яка допустима модель має вищу якість?','Which eligible model scores higher?'))+
   '<p>t ≤ '+cap+' '+unit+'</p>'+table(limit?[get('E'),a]:[b,a])+
   pick('fix',opts(limit?[get('E'),a]:[b,a]),s.retry,k=>{s.retry=k;s.ready=k==='D';draw()})+
   (s.retry?note(limit?t('Рівність дозволена.','Equality is allowed.'):t('Більше балів краще.','Higher points are better.'),true):'')
 }
 return head(t('Новий ліміт','New cap'),t('Якість максимальна за часу до ','Which model maximises quality within ')+(cap-1)+' '+unit+'?')+
 table(rows)+pick('again',opts(rows),s.last,k=>{s.last=k;if(k==='B')complete();else draw(false)})+
 (s.last?note(get(s.last)[1]>=cap?t('Перевірте нову межу.','Check the new cap.'):t('Є краща допустима модель.','A better eligible model exists.'),true):'')
}

function allocation({t,s,d,rows,head,note,table,pick,opts,submit,get,unit,draw,check,complete}){
 const maxA=d.cap,maxB=get('B')[1],budget=get('D')[3]+get('A')[3]
 const pairs=rows.flatMap(a=>rows.map(b=>[a,b])).filter(([a,b])=>a[1]<=maxA&&b[1]<=maxB&&a[3]+b[3]<=budget)
 const best=Math.max(...pairs.map(([a,b])=>a[2]+b[2]))
 const a=s.a&&get(s.a),b=s.b&&get(s.b),price=a&&b?a[3]+b[3]:0,value=a&&b?a[2]+b[2]:0
 const limits=t('Сумарний бюджет — ','Combined budget — ')+budget+t(' кредитів. Максимізуйте суму балів двох сервісів. Модель можна повторити, кожен запуск оплачується.',' credits. Maximise the sum of two quality scores. Reusing a model is allowed. Pay for each run.')
 const stats='<div class="inventory"><span>'+t('Витрачено','Spent')+' <b>'+price+' / '+budget+'</b></span><span>'+t('Бали','Points')+' <b>'+value+'</b></span></div>'
 if(s.done)return head(t('Ресурси розподілено','Resources allocated'))+stats+
 note(s.a+' + '+s.b+' → '+best+'. '+t('Перевірено допустимих пар — ','Feasible pairs checked — ')+pairs.length+'. '+
 t('Вищий бал у першому сервісі може позбавити другий ресурсів.','A higher score on the first service can leave the second underfunded.'))
 function choose(id,label,cap){
  return '<h3>'+label+' · ≤ '+cap+' '+unit+'</h3>'+pick(id,opts(rows),s[id],k=>{s[id]=k;s.bad=0;draw(false)})
 }
 return head(t('Два сервіси, один бюджет','Two services, one budget'),limits)+table(rows,[],Infinity,true)+
 choose('a',t('Рецензування','Review'),maxA)+choose('b',t('Пошук','Search'),maxB)+
 (a&&b?stats:'')+
 (s.bad?note([null,t('Перевищено час одного із сервісів.','One service violates its time limit.'),t('Не вистачає кредитів. Знизьте вартість одного запуску.','Over budget. Reduce the cost of one run.'),t('Допустимо. Перенесіть частину бюджету з першого сервісу на другий або покращте дешевшу модель.','Feasible. Rebalance spend or improve the cheaper choice.')][s.bad],true):'')+
 submit('check',check,()=>{s.first??=s.a+s.b;s.bad=a[1]>maxA||b[1]>maxB?1:price>budget?2:value<best?3:0;if(!s.bad)complete();else draw(false)},!!(a&&b))
}


function lab({t,s,d,head,table,rows,best,get,pick,note,draw,submit,unit,complete,esc}){
 const caps=[d.cap-1,d.cap,get('E')[1]],q=get('B')[2]
 const hypo=t('Гіпотеза. За незмінної нижньої межі якості підвищення ліміту часу на одну одиницю змінює результат вибору.','Hypothesis. Holding the quality floor fixed, raising the time cap by one unit changes the outcome.')
 const options=[[1,t('Підтримую','Support')],[2,t('Сумніваюся','Doubt')]]
 if(!s.pred)return head(t('Лабораторна робота','Virtual laboratory'),hypo)+table(rows)+pick('predict',options,null,k=>{s.pred=k;draw()})
 s.samples??=[]
 const log='<table><thead><tr><th>'+unit+'</th><th>q ≥</th><th>'+t('Переможець','Winner')+'</th></tr></thead><tbody>'+
 s.samples.map(([c,f,k])=>'<tr><td>'+esc(c)+'</td><td>'+esc(f)+'</td><td>'+esc(k)+'</td></tr>').join('')+'</tbody></table>'
 const pair=caps.slice(0,2).map(cap=>s.samples.find(([c,f])=>c===cap&&f===q))
 const proof=pair.every(Boolean)
 const changed=proof&&pair[0][2]!==pair[1][2]
 const observation=proof?pair.map(trial=>esc(trial[2])).join(' → ')+' · '+caps[0]+' → '+caps[1]+' '+unit:''
 const claim=changed?t('Змінився результат','The outcome changed'):t('Результат не змінився','The outcome stayed the same')
 if(s.done&&proof)return head(t('Висновок за даними','Data-backed conclusion'),hypo)+log+
 note(t('Початкова позиція — ','Initial view — ')+options[+s.pred-1][1]+'. '+claim+': '+observation+'. '+
 (changed?t('Ці проби підтримують гіпотезу.','These trials support the hypothesis.'):
 t('Ці проби не підтримують гіпотезу.','These trials do not support the hypothesis.'))+' '+
 t('Зміна двох параметрів разом не ізолює ефект часу.','Changing two parameters at once does not isolate the effect of time.'))
 return head(t('Зберіть докази','Collect evidence'),hypo)+
 '<p>'+t('Базова якість — ','Baseline quality — ')+q+t('. Порівняйте два сусідні ліміти часу за незмінної якості.','. Compare the two adjacent time caps at this fixed quality.')+'</p>'+
 '<h3>'+unit+'</h3>'+pick('cap',caps.map(n=>[n,n]),s.cap,k=>{s.cap=k;draw(false)})+
 '<h3>q ≥</h3>'+pick('floor',[q,get('D')[2]].map(n=>[n,n]),s.floor,k=>{s.floor=k;draw(false)})+
 submit('record',t('Зафіксувати пробу','Record trial'),()=>{s.repeat=s.samples.some(([c,f])=>c===+s.cap&&f===+s.floor)
 if(!s.repeat)s.samples.push([+s.cap,+s.floor,best(rows,+s.cap,+s.floor)?.[0]||'—']);draw(false)},!!(s.cap&&s.floor))+
 (s.repeat?note(t('Ця проба вже записана.','This trial is already in the log.'),true):'')+log+
 (proof?'<h3>'+t('Оберіть висновок','Choose the conclusion')+'</h3>'+pick('result',[[1,claim+': '+observation],[2,t('Переможця змінила нижня межа якості','The quality floor caused the change')],[3,t('Час завжди гарантує якість','More time always guarantees better quality')]],s.last,k=>{s.last=k;if(k==='1')complete();else draw(false)})+
 (s.last?note(t('Порівняйте умови саме двох контрольованих проб.','Compare the conditions of the two controlled trials.'),true):''):
 note(t('Потрібна пара спостережень з фіксованою якістю. Риска означає відсутність рішення.','You need two observations at baseline quality. A dash means no solution.')))
}

function reflection({t,s,d,head,table,rows,pick,opts,get,unit,esc,save,draw,input,complete,note,submit}){
 const cap=d.cap,a=get('D'),b=get('B')
 const cue=t('Застосуйте правило до свого наступного вибору. Пишіть без особистих відомостей. У LMS текст зберігається.','Apply the rule to your next decision. Omit personal details. The LMS stores your draft.')
 const prompts=[t('Що визначило ваш початковий вибір?','What drove your original decision?'),t('Яке спостереження змусило вас переглянути чи підтвердити рішення?','Which observation changed or confirmed your choice?'),t('Що ви перевірите наступного разу?','What will you check next time?')]
 s.notes??=['','','']
 const evidence='D · '+a[1]+' '+unit+', '+a[2]+'/100 → B · '+b[1]+' '+unit+', '+b[2]+'/100. '+t('За межі ','At ')+(cap-1)+' '+unit+t(' D недопустима.',' D is infeasible.')
 if(s.done)return head(t('Ваш журнал','Your journal'),t('Початковий вибір — ','Initial choice — ')+s.choice)+note(evidence)+
 prompts.map((q,i)=>'<h3>'+q+'</h3><blockquote>'+esc(s.notes[i])+'</blockquote>').join('')+
 note(t('Збережено для самоаналізу. Зміст потребує обговорення.','Recorded for reflection. Discuss the content with a peer.'))
 if(!s.choice)return head(t('Перед рішенням','Before deciding'),t('Виберіть найвищу якість за часу до ','Maximise quality within ')+cap+' '+unit+'.')+table(rows)+
 pick('choose',opts(rows),null,k=>{s.choice=k;draw()})
 const i=s.n
 input(el=>{s.notes[i]=el.value.slice(0,130);save()})
 return head(t('Рефлексія','Reflection')+' · '+(i+1)+'/3',cue)+'<p>'+t('Ваш вибір — ','Your choice — ')+s.choice+'</p>'+
 (i>0?note(evidence):table(rows))+
 '<label>'+prompts[i]+'<textarea id="entry" rows="3" maxlength="130">'+esc(s.notes[i])+'</textarea></label>'+
 (s.bad?note(t('Додайте змістовний запис. Потрібно хоча б 8 знаків.','Add a note of at least eight characters.'),true):'')+
 submit('save',i===2?t('Завершити запис','Finish journal'):t('Записати та продовжити','Save and continue'),()=>{
 if(s.notes[i].trim().length<8){s.bad=true;draw(false);return}
 s.bad=false;if(i===2)complete();else{s.n++;draw()}})
}

