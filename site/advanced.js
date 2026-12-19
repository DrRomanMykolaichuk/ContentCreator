// Seven further formats. Each entry point is also compiled in isolation in its own bilingual skill.
function glossary({t,s,d,head,note,submit,pick,input,save,esc,get,front,rows,unit,root,draw,complete}){
 const terms=[
  [t('Критерій','Criterion'),t('Показник, для якого задано кращий напрям. Якість максимізуємо, затримку мінімізуємо.','A measure with a preferred direction. Maximise quality and minimise latency.'),t('Швидкість відповіді можна оцінити через час. Сам час ще не задає ліміту.','Response time measures latency. A measurement alone sets no deadline.'),1,'metric показник'],
  [t('Обмеження','Constraint'),t('Умова, яка відсіює недопустимі варіанти.','A rule that removes infeasible choices.'),t('За ліміту ','At a cap of ')+d.cap+' '+unit+' · D '+get('D')[1]+' ≤ '+d.cap+', E '+get('E')[1]+' > '+d.cap+'.',3,'cap limit ліміт'],
  [t('Домінування','Dominance'),t('Один варіант не гірший за всіма критеріями й строго кращий хоча б за одним.','One option is no worse on every criterion and strictly better on at least one.'),'B → C · '+get('B')[1]+' ≤ '+get('C')[1]+' '+unit+', '+get('B')[2]+' ≥ '+get('C')[2]+'.',3,'pareto кращий'],
  [t('Фронт Парето','Pareto front'),t('Множина всіх недомінованих варіантів у заданому наборі.','All nondominated options in the given set.'),front(rows).map(a=>a[0]).join(', ')+'. '+t('Належність до фронту ще не гарантує допустимості за новим лімітом.','Front membership alone does not guarantee feasibility under a new cap.'),2,'frontier множина'],
  [t('Компроміс','Trade-off'),t('Виграш за одним критерієм ціною втрати за іншим.','A gain on one metric at the expense of another.'),'B → D · +'+(get('D')[2]-get('B')[2])+t(' балів, +',' points, +')+(get('D')[1]-get('B')[1])+' '+unit+'.',0,'обмін tradeoff']]
 s.seen??=[];s.query??=''
 if(s.done)return head(t('Відмінність знайдено','Distinction identified'))+note(t('Обмеження визначає допустимість. Домінування порівнює альтернативи.','A constraint determines feasibility. Dominance compares alternatives.'))+
   '<dl>'+terms.map(a=>'<dt>'+a[0]+'</dt><dd>'+a[1]+'</dd>').join('')+'</dl>'
 const visit=k=>{s.current=+k;if(!s.seen.includes(k))s.seen.push(k);s.query='';draw(false)}
 const visible=()=>{const q=s.query.trim().toLowerCase();let n=0
  root.querySelectorAll('button[data-do^="term"]').forEach((button,i)=>{button.hidden=!(terms[i][0]+' '+terms[i][4]).toLowerCase().includes(q);n+=+!button.hidden})
  root.querySelector('#found').textContent=t('Знайдено — ','Matches — ')+n}
 input(el=>{s.query=el.value.slice(0,32);visible();save()})
 queueMicrotask(()=>{if(root.querySelector('#found'))visible()})
 const item=terms[s.current]
 return head(t('Словник рішення','Decision glossary'),t('Відкрийте щонайменше два поняття. Потім назвіть правило, яке застосовано в ситуації.','Open at least two terms. Then name the rule used in the scenario.'))+
 '<label>'+t('Знайти термін','Find a term')+'<input type="text" maxlength="32" value="'+esc(s.query)+'" id="lookup"></label><small id="found" role="status"></small>'+
 pick('term',terms.map((a,i)=>[i,a[0]]),s.current,visit)+
 (item?'<dl class="entry"><dt>'+item[0]+'</dt><dd>'+item[1]+'</dd><dd>'+item[2]+'</dd></dl>'+submit('related',t('Пов’язане поняття · ','Related term · ')+terms[item[3]][0],()=>visit(String(item[3])),true,'secondary'):'')+
 (s.seen.length>=2?'<h3>'+t('E відхилено лише через перевищення ліміту. Яке правило спрацювало?','E is rejected solely because it missed the deadline. Which rule applies?')+'</h3>'+
  pick('answer',[[2,terms[2][0]],[1,terms[1][0]],[4,terms[4][0]]],s.answer,k=>{s.first??=k;s.answer=k;if(k==='1')complete();else draw(false)})+
  (s.answer?note(t('Тут перевіряють одну модель за зовнішньою вимогою.','One model is being checked against an external requirement.'),true):''):'')
}

function matching({t,s,d,rows,get,best,head,table,opts,draw,submit,pick,check,note,unit,complete}){
 const caps=['D','A','E','B'].map(k=>get(k)[1])
 const keys=caps.map(cap=>best(rows,cap)[0])
 s.matches??={}
 if(s.done)return head(t('Чотири пари','Four matches'))+
  '<ul>'+caps.map((c,i)=>'<li>'+c+' '+unit+' → <strong>'+keys[i]+'</strong> · '+get(keys[i])[2]+'/100</li>').join('')+'</ul>'+
  note(t('C не виграє за жодного з цих лімітів. B дає вищу якість і відповідає швидше.','C wins at none of these caps. B scores higher and responds faster.'))
 const values=caps.map((_,i)=>s.matches[i]),bad=keys.findIndex((k,i)=>k!==values[i])
 let feedback=''
 if(s.wrong&&bad>=0){
   const a=get(values[bad])
   feedback=caps[bad]+' '+unit+' · '+(a[1]>caps[bad]?t('Обрано надто повільну модель.','The selected model is too slow.'):t('Вища якість ще вкладається в час.','A higher score still fits the cap.'))
 }
 return head(t('Чотири ліміти, п’ять моделей','Four caps, five models'),t('Для кожного ліміту оберіть найвищу доступну якість. Одна модель залишиться без пари.','Match each cap to the highest feasible quality. One model will remain unmatched.'))+table()+
  caps.map((c,i)=>'<fieldset><legend>≤ '+c+' '+unit+'</legend>'+pick('pair'+i,opts(rows),s.matches[i],k=>{s.matches[i]=k;s.wrong=false;draw(false)})+'</fieldset>').join('')+
  (feedback?note(feedback,true):'')+
  submit('check',check,()=>{s.first??=values.join('');if(bad<0)complete();else{s.wrong=true;draw(false)}},values.every(Boolean))
}

function calculation({t,s,d,head,table,get,steps,unit,esc,root,input,save,note,submit,pick,check,draw,complete}){
 const pair=[get('B'),get('D')],rate=d.extension.penalty
 const value=a=>a[2]-rate*a[1]/100
 const scores=pair.map(value),winner=pair[+(scores[1]>scores[0])][0]
 const formula=a=>a[0]+' · '+a[2]+' − '+rate+' × '+a[1]+' / 100 = '+Number(value(a).toFixed(3))
 const brief=t('За кожні 100 ','For every 100 ')+unit+t(' затримки відніміть ',' of latency subtract ')+rate+t(' балів пропорційно часу. Допуск ±0,01.',' points, prorated. Tolerance ±0.01.')
 s.first??=[];s.misses??=0
 if(s.done)return head(t('Перевірка функції корисності','Checking the utility function'))+
  note(pair.map(formula).join('<br>')+'<br>'+t('Вибір — ','Winner — ')+winner)+
  '<p>'+t('За нульового штрафу виграє D. Вага часу змінює порядок, навіть коли обидві моделі допустимі. Виправлень — ','D wins at zero penalty. The time weight can reverse the ranking even when both fit. Corrections — ')+s.misses+'.</p>'
 const intro=steps(s.n,3)+head(t('Оцініть час у балах','Price latency in points'),brief)+
  '<div class="math">U = q − '+rate+' × t / 100</div>'+table(pair)+pair.slice(0,s.n).map(a=>note(formula(a))).join('')
 if(s.n===2)return intro+'<h3>'+t('У кого більша корисність U?','Which has higher utility U?')+'</h3>'+
   pick('select',[['B','B'],['D','D']],s.last,k=>{s.last=k;s.first[2]??=k;if(k===winner)complete();else{s.misses++;draw(false)}})+
   (s.last?note(t('Порівняйте значення U після обох відрахувань.','Compare U after both deductions.'),true):'')
 const a=pair[s.n]
 input(el=>{s.draft=el.value.slice(0,16);save()})
 return intro+'<label>'+t('Ваша корисність для ','Your utility for ')+a[0]+'<input type="text" id="utility" maxlength="16" inputmode="decimal" value="'+esc(s.draft||'')+'"></label>'+
  (s.bad?note(s.bad===1?t('Введіть число.','Enter a number.'):s.bad===2?t('Ви записали штраф. Відніміть його від якості.','That is the penalty. Subtract it from quality.'):t('Поділіть час на 100 перед множенням на вагу.','Divide time by 100 before applying the weight.'),true):'')+
  submit('check',check,()=>{
   const raw=root.querySelector('#utility').value.trim().replace(',','.')
   const v=/^-?(?:\d+\.?\d*|\.\d+)$/.test(raw)?Number(raw):NaN
   if(Number.isFinite(v))s.first[s.n]??=v
   if(Math.abs(v-value(a))<=.010000001){s.n++;s.bad=0;s.draft='';draw();return}
   s.misses++;s.bad=!Number.isFinite(v)?1:Math.abs(v-(a[2]-value(a)))<.01?2:3;draw();root.querySelector('#utility').focus()
  })
}

function dialogue({t,s,d,head,table,unit,pick,rows,best,opts,get,note,draw,submit,complete}){
 const limit=d.cap,money=d.extension.credit
 const valid=rows.filter(a=>a[3]<=money)
 const choice=best(valid,limit)
 const script=[
  [t('Який граничний час відповіді?','What is the deadline?'),t('На перевірку маємо до ','We have up to ')+limit+' '+unit+'.'],
  [t('Скільки кредитів є на запит?','How many credits per request?'),t('На один запит доступно кредитів — ','Credits available per request — ')+money+'.'],
  [t('Що оптимізуємо в межах цих умов?','What should we optimise within those constraints?'),t('Найвищу якість. Ліміти порушувати не можна.','Highest quality. Both constraints are mandatory.')],
  [t('Яка назва навчальної групи?','What is the class called?'),t('Група «Пілот». Це не впливає на технічні вимоги.','Pilot group. That does not affect the requirements.')]]
 s.asked??=[]
 const missing=['0','1','2'].filter(k=>!s.asked.includes(k))
 const convo='<div class="conversation"><p>'+t('Координатор · Порадьте модель для перевірки робіт.','Coordinator · Recommend a model for grading.')+'</p>'+
  s.asked.map(k=>'<p>'+script[k][0]+'</p><p>'+script[k][1]+'</p>').join('')+'</div>'
 if(s.done)return head(t('Погоджене рішення','Agreed decision'))+convo+
   note(choice[0]+' · '+choice[1]+' '+unit+' ≤ '+limit+', '+choice[3]+' ≤ '+money+', '+choice[2]+'/100. '+t('Уточнень до першої рекомендації — ','Questions before the first recommendation — ')+s.before+'.')
 return head(t('Ви консультуєте координатора','Advise the coordinator'),t('Уточніть вимоги. Потім запропонуйте одну модель.','Elicit the requirements, then recommend one model.'))+convo+
  pick('ask',script.map((a,i)=>[i,a[0]]).filter(([i])=>!s.asked.includes(String(i))),'',k=>{s.asked.push(k);s.message=null;draw()})+
  table(rows,[],Infinity,true)+pick('choice',opts(rows),s.choice,k=>{s.choice=k;s.message=null;draw(false)})+
  (s.message?note([t('Ви ще не уточнили час.','Ask about the deadline.'),t('А як щодо бюджету?','What about the budget?'),t('За яким критерієм обирати?','What is the objective?'),t('Рекомендація перевищує ліміт часу або вартість.','This exceeds a time or spending limit.'),t('Можна отримати вищу якість у тих самих межах.','A higher quality is possible within the constraints.')][s.message-1],true):'')+
  submit('propose',t('Надати рекомендацію','Recommend'),()=>{
    s.before??=s.asked.length;s.first??=s.choice
    const a=get(s.choice)
    if(missing.length)s.message=Number(missing[0])+1
    else if(a===choice){complete();return}
    else s.message=(a[1]>limit||a[3]>money)?4:5
    draw(false)
  },!!s.choice)
}

function stochastic({t,s,d,rows,head,table,pick,submit,note,draw,complete,get,unit,root,input,save,esc,check}){
 const {delay,probability,seeds}=d.extension
 const limit=d.cap,data=[get('B'),get('D')]
 const explain=t('Модель навантаження є синтетичною. Для кожного запиту з імовірністю ','Synthetic load model. Each request has a ')+probability+t('% додається ','% chance of an extra ')+delay+' '+unit+t('. Інших змін немає. Ліміт — ','. No other changes. Cap — ')+limit+' '+unit+'.'
 const run=(seed,n)=>{
   let x=seed,count=0
   for(let i=0;i<n;i++){
     x=(Math.imul(1664525,x)+1013904223)>>>0
     if(data[1][1]+(x/4294967296<probability/100?delay:0)>limit)count++
   }
   return [seed,n,count,100*count/n]
 }
 if(!s.pred)return head(t('Яка модель надійніше вкладається у час?','Which model will meet the deadline more often?'),explain)+table(data)+
   pick('pred',[['B','B'],['D','D'],['tie',t('Однаково','Equal')]],null,k=>{s.pred=k;draw()})
 s.series??=[];s.loadSeed??=String(seeds[0]);s.size??='20'
 const ready=s.series.some(([a,n])=>n===20&&s.series.some(([b,m])=>b===a&&m===200))&&new Set(s.series.map(a=>a[0])).size>=2
 const log='<table><thead><tr><th>Seed</th><th>n</th><th>'+t('Запізнення','Late')+'</th><th>%</th></tr></thead><tbody>'+
  s.series.map(([k,n,c,f])=>'<tr><td>'+k+'</td><td>'+n+'</td><td>'+c+'</td><td><strong>'+f+'</strong><i class="freq" style="width:'+f+'%"></i></td></tr>').join('')+'</tbody></table>'
 if(s.done)return head(t('Ризик і частота','Risk and frequency'))+log+note(t('Ваш прогноз — ','Your prediction — ')+(s.pred==='tie'?t('однаково','equal'):s.pred)+'. B · '+data[0][1]+' + '+delay+' ≤ '+limit+'. D · '+data[1][1]+' + '+delay+' > '+limit+'. '+t('Для B ризик запізнення 0%, для D — ','Late risk is 0% for B and ')+probability+t('% за моделлю. Довша серія не обов’язково ближча до істинної ймовірності.','% for D in this model. A longer run need not be closer to the true probability.'))
 input(el=>{s.value=el.value.slice(0,6);save()})
 return head(t('Частота перевищень для D','Deadline misses for D'),explain)+
 '<p>'+t('Порівняйте 20 і 200 запитів з одним seed. Перші 20 запитів у них спільні. Потім змініть seed та повторіть серію.','Compare 20 and 200 requests at one seed. They share the first 20 draws. Then change the seed and run again.')+'</p>'+
 '<div class="controls"><div><small>Seed</small>'+pick('seed',seeds.map(k=>[k,k]),s.loadSeed,k=>{s.loadSeed=k;draw(false)})+'</div><div><small>'+t('Запити','Requests')+'</small>'+pick('size',[[20,20],[200,200]],s.size,k=>{s.size=k;draw(false)})+'</div></div>'+
 submit('run',t('Виконати серію','Run trials'),()=>{
  s.dup=s.series.some(([a,n])=>a===+s.loadSeed&&n===+s.size)
  if(!s.dup)s.series.push(run(+s.loadSeed,+s.size))
  draw(false)
 })+(s.dup?note(t('Ця серія відтворюється без змін. Оберіть іншу комбінацію.','Repeating this seed and size gives the same series. Choose another combination.')):'')+log+
 (ready?'<label>'+t('Яка теоретична ймовірність запізнення D у відсотках? Вкажіть число без знака %.','What is the theoretical probability of D being late? Enter a percentage without the % sign.')+
  '<input type="text" inputmode="decimal" id="risk" maxlength="6" value="'+esc(s.value||'')+'"></label>'+
  (s.bad?note(t('З’ясуйте, за якої саме події D перевищує ліміт. Частота серії може відрізнятися від параметра моделі.','Which event makes D late? The observed frequency may differ from the model parameter.'),true):'')+
  submit('check',check,()=>{const raw=root.querySelector('#risk').value.trim().replace(',','.')
   if(/^\d+(\.\d+)?$/.test(raw)&&+raw===probability)complete()
   else{s.bad=true;draw(false)}
  }):'')
}

function quest({t,s,d,head,draw,complete,steps,table,rows,note,pick,submit,opts,best,unit,get}){
 const {credit}=d.extension,cap=d.cap,base=best(rows,cap),paid=best(rows.filter(a=>a[3]<=credit),cap)
 const target=get('B')[2],lost=rows.filter(a=>a[2]<target).map(a=>a[0]).join(', ')
 const missions=[
   [t('1 · Відновіть часовий ліміт','1 · Recover the deadline'),t('Зі звіту відомо, що D пройшла рівно на межі. Знайдіть ліміт.','The log says D finished just on the deadline. What was the cap?'),[get('B')[1],cap,get('E')[1]].map(n=>[n,n+' '+unit]),String(cap),t('Подивіться на час D.','Read the time for D.')],
   [t('2 · Пройдіть контроль якості','2 · Pass quality control'),t('Мінімум дорівнює ','The minimum quality is ')+target+t('. Яка допустима за часом модель має найвищу якість?','. Which eligible model has the highest quality?'),opts(rows),base[0],t('Порівняйте тільки рядки, що проходять обидві умови.','Compare only rows meeting both conditions.')],
   [t('3 · Відкрийте резервний канал','3 · Unlock the fallback'),t('Основний план надто дорогий. Залиште попередні обмеження. Новий бюджет — ','The main plan is too expensive. Keep the previous constraints. New budget — ')+credit+t(' кредити. Який найкращий варіант залишився?',' credits. What is the best remaining choice?'),opts(rows),paid[0],t('Не знижуйте поріг якості. Ціна має бути в межах бюджету.','Keep the quality floor. Stay within the new budget.')]
 ]
 s.items??=[];s.hints??=[];s.first??=[]
 const inventory='<div class="inventory">'+[t('Час','Time'),t('Основна','Primary'),t('Резерв','Fallback')].map((k,i)=>'<span>'+k+' · <b>'+(s.items[i]||'—')+'</b></span>').join('')+'</div>'
 if(s.done)return head(t('Сервіс відновлено','Service restored'))+inventory+
  note(t('Якість нижче порога — ','Below the quality floor — ')+lost+'. '+base[0]+' · '+base[3]+' > '+credit+'. '+paid[0]+' · '+paid[3]+' ≤ '+credit+'.')+
  '<p>'+t('Станції з підказками — ','Stations with hints — ')+s.hints.length+'/3. '+t('Перші спроби — ','First attempts — ')+s.first.join(' → ')+'.</p>'
 const [title,q,o,k,hint]=missions[s.n]
 return steps(s.n,3)+head(title,q)+inventory+table(rows,[],Infinity,s.n===2)+
  pick('gate',o,s.choice,v=>{s.first[s.n]??=v
    if(v!==k){s.choice=v;draw(false);return}
    s.items.push(v);s.choice=null;s.n++;if(s.n===missions.length)complete();else draw()
  })+
  (s.choice?note(t('Станція поки закрита. Перевірте поточну умову та вже отримані значення.','Station locked. Check your current condition and previous clues.'),true):'')+
  (s.hints.includes(s.n)?note(hint):submit('hint',t('Підказка','Hint'),()=>{s.hints.push(s.n);draw()},true,'secondary'))
}

function conceptmap({t,s,head,pick,note,submit,draw,complete,check}){
 const labels=[t('Ліміт','Cap'),t('Допустимі','Eligible'),t('Якість','Quality'),t('Вибір','Choice')]
 const verbs=[t('відбирає','filters'),t('дають варіанти для','supply options for'),t('визначає рейтинг для','ranks options for')]
 const allowed=['001','113','223']
 s.edges??=[]
 const xy=[[76,30],[76,139],[340,30],[340,139]]
 const sentence=k=>labels[+k[0]]+' → '+verbs[+k[1]]+' → '+labels[+k[2]]
 const diagram=()=>{
   const line=k=>{
    const [x,y]=xy[+k[0]],[u,v]=xy[+k[2]],dx=u-x,dy=v-y
    const margin=Math.min(dx?67/Math.abs(dx):1,dy?23/Math.abs(dy):1)
    return '<line x1="'+(x+dx*margin)+'" y1="'+(y+dy*margin)+'" x2="'+(u-dx*margin)+'" y2="'+(v-dy*margin)+'" stroke="#304be0" marker-end="url(#arr)" stroke-width="2.5"/>'
   }
   return '<svg class="concept" viewBox="0 0 416 170" aria-hidden="true"><defs><marker id="arr" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto"><path d="M0 0L6 3L0 6Z" fill="#304be0"/></marker></defs>'+
    s.edges.map(line).join('')+xy.map(([x,y],i)=>'<rect x="'+(x-64)+'" y="'+(y-20)+'" width="128" height="40" rx="10" fill="'+(i===3?'#deff86':'#e4ebff')+'"/><text text-anchor="middle" x="'+x+'" y="'+(y+5)+'">'+labels[i]+'</text>').join('')+'</svg>'+
    '<ol>'+s.edges.map((k,i)=>'<li>'+sentence(k)+(s.done?'':' '+submit('remove'+i,t('Вилучити','Remove'),()=>{s.edges.splice(i,1);s.error=null;draw()},true,'link'))+'</li>').join('')+'</ol>'
 }
 if(s.done)return head(t('Від умови до рішення','From constraint to decision'))+diagram()+
   note(t('Ліміт відсіює недопустимі рядки. Якість ранжує решту. Як зміниться карта, якщо додати бюджет? Поясніть викладачеві.','The cap filters out infeasible rows. Quality ranks the rest. Explain to your instructor how a budget would change the map.'))
 const options=labels.map((v,i)=>[i,v])
 const choose=field=>k=>{s[field]=k;s.error=null;draw(false)}
 const draft=s.from+s.rel+s.to
 const ready=[s.from,s.to,s.rel].every(x=>typeof x==='string')
 return head(t('Побудуйте карту вибору','Build a decision map'),t('З’єднайте чотири поняття трьома спрямованими зв’язками. Кожен напис використайте один раз.','Connect four concepts with three directed relations. Use each relation once.'))+
  diagram()+'<small>'+t('Від якого поняття?','From')+'</small>'+pick('from',options,s.from,choose('from'))+
  '<small>'+t('Зв’язок','Relation')+'</small>'+pick('rel',verbs.map((v,i)=>[i,v]),s.rel,choose('rel'))+
  '<small>'+t('До якого?','To')+'</small>'+pick('to',options,s.to,choose('to'))+
  (s.error?note(s.error===1?t('Петлі та повтори написів не дозволені.','Self-links and repeated labels are not allowed.'):t('Перевірте напрям. Спочатку обмеження відбирає допустимі моделі. Якість визначає їхній рейтинг.','Check direction. A constraint filters eligible models. Quality determines their ranking.'),true):'')+
  '<div class="picks">'+submit('add',t('Додати зв’язок','Add link'),()=>{
    if(s.from===s.to||s.edges.some(k=>k[1]===s.rel)){s.error=1;draw(false);return}
    s.edges.push(draft);s.from=s.rel=s.to=null;s.error=null;draw()
  },ready&&s.edges.length<3,'secondary')+submit('check',check,()=>{
   s.first??=[...s.edges]
   if(s.edges.every(k=>allowed.includes(k)))complete()
   else{s.error=2;draw(false)}
  },s.edges.length===3)+'</div>'
}

