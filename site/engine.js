// Shared UI and deterministic rules. This function is embedded in each offline export.
function runModule(root, lang, activity, previous, notify, locked=false){
 const t=(uk,en)=>lang==='uk'?uk:en
 const rows=[['A',120,75,1],['B',180,84,2],['C',240,80,2],['D',300,92,4],['E',420,96,6]]
 const unit=t('мс','ms'), quality=t('Якість','Quality'), delay=t('Затримка','Latency')
 const best=(r,limit,low=0)=>r.filter(a=>a[1]<=limit&&a[2]>=low).sort((a,b)=>b[2]-a[2]||a[1]-b[1])[0]
 const dom=(a,b)=>a[1]<=b[1]&&a[2]>=b[2]&&(a[1]<b[1]||a[2]>b[2])
 const s=previous||{n:0,done:false,score:null}
 const btn=(id,label,cls='primary',extra='')=>'<button type="button" class="'+cls+'" data-do="'+id+'" '+extra+'>'+label+'</button>'
 const note=(msg,bad=false)=>'<div class="notice '+(bad?'warn':'')+'">'+msg+'</div>'
 const head=(title,desc='')=>'<h2>'+title+'</h2>'+(desc?'<p>'+desc+'</p>':'')
 const steps=(n,count)=>'<div class="steps" aria-label="'+(n+1)+' / '+count+'">'+Array.from({length:count},(_,i)=>'<i class="'+(i<=n?'filled':'')+'"></i>').join('')+'</div>'
 function table(data=rows,marks=[],limit=999,cost=false){
   return '<table><thead><tr><th>'+t('Модель','Model')+'</th><th>'+delay+' ('+unit+') ↓</th><th>'+quality+' ↑</th>'+(cost?'<th>'+t('Ціна','Cost')+'</th>':'')+'</tr></thead><tbody>'+data.map(([k,x,y,c])=>'<tr class="'+(marks.includes(k)?'marked':x>limit?'dim':'')+'"><th scope="row">'+k+(marks.includes(k)?' ✓':'')+'</th><td>'+x+'</td><td>'+y+'</td>'+(cost?'<td>'+c+'</td>':'')+'</tr>').join('')+'</tbody></table>'
 }
 function plot(ms=260,q=70,highlight='',active=false){
   const x=v=>48+(v-90)*1.12,y=v=>190-5.5*(v-70)
   const id=best(rows,ms,q)?.[0]
   let svg='<svg class="plot" viewBox="0 0 492 246" role="img" aria-label="'+t('Якість залежно від затримки','Quality against latency')+'">'
   svg+='<rect x="48" y="25" width="'+(x(ms)-48)+'" height="'+(y(q)-25)+'" fill="currentColor" opacity=".08"/>'
   for(const v of [70,80,90,100])svg+='<path class="gridline" d="M48 '+y(v)+'H451"/><text class="scale" x="37" y="'+(y(v)+5)+'" text-anchor="end">'+v+'</text>'
   for(const v of [120,180,240,300,360,420])svg+='<path class="gridline" d="M'+x(v)+' 25V190"/><text class="scale" x="'+x(v)+'" y="211" text-anchor="middle">'+v+'</text>'
   svg+='<text x="48" y="15" class="scale">'+quality+' ↑</text><text x="451" y="239" class="scale" text-anchor="end">'+delay+', '+unit+' →</text>'
   svg+='<path d="M'+x(ms)+' 25V190" stroke="currentColor" stroke-dasharray="5 4" stroke-width="1.7"/>'
   if(q>70)svg+='<path d="M48 '+y(q)+'H451" stroke="currentColor" stroke-dasharray="5 4"/>'
   svg+='<polyline fill="none" stroke="currentColor" stroke-width="2.6" stroke-linejoin="round" points="'+rows.filter(a=>!rows.some(b=>dom(b,a))).map(a=>x(a[1])+','+y(a[2])).join(' ')+'"/>'
   for(const [k,u,v] of rows){
     const current=k===(highlight||id)
     svg+='<g transform="translate('+x(u)+' '+y(v)+')" '+(active?'data-do="point'+k+'" style="cursor:pointer"':'')+'><title>'+k+' · '+u+' '+unit+' · '+v+'</title>'+(current?'<circle fill="currentColor" opacity=".18" r="19"/>':'')+'<circle r="'+(current?9:6)+'" stroke="currentColor" stroke-width="2.5" fill="'+(current?'#e3ff62':'var(--surface)')+'"/><text x="'+(k==='A'?'-18':'12')+'" y="-9" font-weight="700" font-size="16">'+k+'</text></g>'
   }
   return svg+'</svg>'
 }
 function range(id,label,min,max,step,val,suffix=''){
  return '<label class="rangelabel"><span>'+label+'</span><output id="'+id+'-out">'+val+suffix+'</output><input aria-label="'+label+'" type="range" id="'+id+'" min="'+min+'" max="'+max+'" step="'+step+'" value="'+val+'"></label>'
 }
 function choices(items,selected='',blocked=false){
   return '<div class="choices">'+items.map(([k,label])=>btn('pick'+k,'<b>'+k+'</b> '+label,'opt '+(k===selected?'selected':''),'aria-pressed="'+(k===selected)+'" '+(blocked?'disabled':''))).join('')+'</div>'
 }
 let actions={},slide=null
 const api={t,s,rows,root,delay,quality,unit,dom,best,plot,table,range,head,btn,steps,note,choices,
    action:(id,fn)=>{actions[id]=fn},input:fn=>{slide=fn},draw,save:()=>notify(s),
    complete:(score=null)=>{s.done=true;s.score=score;draw()}}
 function draw(focus=true){
   actions={};slide=null
   const body=activity(api)
   root.innerHTML='<div class="activity">'+body+(s.done?'<div class="finish"><b>'+t('Завершено','Completed')+(s.score!==null?' · '+s.score+'/100':'')+'</b>'+(locked?t('Нова спроба через LMS','Start a new attempt in the LMS'):btn('reset',t('Спробувати ще раз','Try again'),'secondary'))+'</div>':'')+'</div>'
   notify(s)
   if(focus){const h=root.querySelector('h2');if(h){h.tabIndex=-1;h.focus({preventScroll:true})}
      const rect=root.getBoundingClientRect();if(rect.top<0||rect.top>innerHeight-200)root.scrollIntoView({block:'start'})}
 }
 root.onclick=e=>{
   const b=e.target.closest('[data-do]');if(!b)return
   const id=b.dataset.do
   if(id==='reset'&&!locked){for(const k of Object.keys(s))delete s[k];Object.assign(s,{n:0,done:false,score:null});draw()}
   else if(actions[id])actions[id]()
 }
 root.oninput=e=>{if(slide)slide(e.target)}
 draw(false)
}
function lecture({t,s,rows,head,steps,btn,choices,note,table,action,draw,complete,unit}){
 const pages=[
 [t('Який показник важливіший?','Which metric matters more?'),t('Ви обираєте ШІ для перевірки навчальних відповідей. Якість оцінюємо від 0 до 100. Затримка показує, скільки часу доводиться чекати. Що краще за однакової якості?','You are choosing AI to check student answers. Quality ranges from 0 to 100. Latency is the wait for an answer. With equal quality, which is better?'),[t('Менша затримка','Lower latency'),t('Більша затримка','Higher latency')],0,t('Якість максимізуємо, час мінімізуємо. У таблиці кращі значення можуть бути в різних рядках.','Maximise quality and minimise time. The best values may occur in different rows.')],
 [t('Коли можна відкинути модель?','When can we rule out a model?'),t('Порівняйте B і C. Яка з них краща за обома критеріями?','Compare B and C. Which is better on both criteria?'),['B','C',t('Вони рівноцінні','They are tied')],0,t('B швидша на 60 мс та краща на 4 бали. Модель x домінує над y, якщо tₓ ≤ tᵧ та qₓ ≥ qᵧ і хоча б одна нерівність строга.','B is 60 ms faster and scores 4 points higher. Model x dominates y if tₓ ≤ tᵧ and qₓ ≥ qᵧ with at least one strict inequality.')],
 [t('Як обрати з фронту Парето?','How do we choose on the Pareto front?'),t('Залишаємо моделі, над якими ніхто не домінує. Для сервісу допустима затримка до 300 мс включно. Яка модель дає найвищу допустиму якість?','Keep the models that no other model dominates. For this service latency must be at most 300 ms. Which model gives the highest feasible quality?'),['B','D','E'],1,t('Задача має вигляд max qᵢ за умови tᵢ ≤ 300. D відповідає за 300 мс і дає 92 бали. E має 96 балів, але перевищує ліміт.','Maximise qᵢ subject to tᵢ ≤ 300. D takes 300 ms and scores 92. E scores 96 but misses the time limit.')]
 ]
 if(s.done)return head(t('Алгоритм вибору','Decision rule'))+'<ol><li>'+t('Визначте кращий напрям для кожного критерію.','Specify which direction is better for each criterion.')+'</li><li>'+t('Відкиньте доміновані варіанти.','Remove dominated alternatives.')+'</li><li>'+t('Застосуйте обмеження та оптимізуйте ціль.','Apply constraints and optimise the objective.')+'</li></ol>'+note(t('Перенесення. Якщо ліміт зріс до 420 мс, тепер можна обрати E. Перелік недомінованих моделей повної множини не змінився.','Transfer. At 420 ms you can now choose E. The nondominated set of the original data has not changed.'))
 const [title,desc,opts,correct,why]=pages[s.n]
 opts.forEach((v,i)=>action('pick'+(i+1),()=>{s.answer=i;draw()}))
 action('next',()=>{delete s.answer;if(s.n===2)complete();else{s.n++;draw()}})
 return steps(s.n,3)+head(title,desc)+table(s.n===1?rows.slice(1,3):rows)+choices(opts.map((x,i)=>[String(i+1),x]),String(s.answer+1),s.answer!=null)+(s.answer!=null?note((s.answer===correct?t('Правильно. ','Correct. '):t('Перевірте міркування. ','Check your reasoning. '))+why,s.answer!==correct)+btn('next',s.n===2?t('Підсумок','Recap'):t('Далі','Next')):'')
}
function infographic({t,s,head,plot,rows,table,btn,note,unit,action,dom,draw,complete}){
 s.visited??=['A'];s.k??='A'
 const curr=rows.find(a=>a[0]===s.k), other=rows.find(a=>dom(a,curr))
 rows.forEach(([k])=>action('point'+k,()=>{s.k=k;if(!s.visited.includes(k))s.visited.push(k);draw(false)}))
 action('end',()=>complete())
 const detail=other?t('B домінує над C. За меншої затримки вона забезпечує вищу якість.','B dominates C. It gives higher quality with less delay.'):({A:t('Найшвидша відповідь. Жодна інша модель не вкладається у 120 мс.','The fastest response. No other model fits 120 ms.'),B:t('Порівняно з A ви отримуєте ще 9 балів за додаткові 60 мс.','Compared with A, gain 9 points for an extra 60 ms.'),D:t('Порівняно з B якість зростає на 8 балів, час — на 120 мс.','Compared with B, gain 8 points at a cost of 120 ms.'),E:t('Найкраща якість. Останні 4 бали після D коштують ще 120 мс.','Highest quality. The last 4 points beyond D cost another 120 ms.')})[s.k]
 return head(t('Карта компромісів','Trade-off map'),t('Угорі ліворуч — кращі значення. Лінія з’єднує недоміновані моделі. Виберіть кожну точку або літеру.','Higher and further left is better. The line connects nondominated models. Explore each point or letter.'))+'<div class="split"><div>'+plot(450,70,s.k,true)+'</div><div><div class="picks">'+rows.map(([k])=>btn('point'+k,k,'chip '+(k===s.k?'selected':''),'aria-pressed="'+(k===s.k)+'"')).join('')+'</div>'+note('<b>'+s.k+' · '+curr[1]+' '+unit+' · '+curr[2]+'/100</b><br>'+detail)+'<small>'+t('Переглянуто','Explored')+' '+s.visited.length+'/5</small></div></div><details><summary>'+t('Показати таблицю','Show data table')+'</summary>'+table()+'</details>'+(s.visited.length===5&&!s.done?btn('end',t('Підсумувати','Summarise')):'')+(s.done?note(t('Фронт Парето — A, B, D, E. Точки між моделями не означають, що доступні проміжні варіанти.','Pareto front — A, B, D, E. Connecting lines do not imply intermediate models are available.')):'')
}
function quiz({t,s,head,btn,steps,note,choices,table,action,draw,complete}){
 const qs=[
 [t('Яка модель домінована?','Which model is dominated?'),['B','C','D'],1,t('B має 84 бали за 180 мс, C лише 80 за 240 мс.','B scores 84 at 180 ms, C only 80 at 240 ms.'),t('Домінування','Dominance'),t('За однакового часу 150 мс хто домінує?','With both times at 150 ms, which dominates?'),['X · 85','Y · 80'],0],
 [t('Яка найякісніша модель відповість за час ≤ 299 мс?','Which model has the highest quality at ≤ 299 ms?'),['D','C','B'],2,t('D запізниться на 1 мс. B має вищу якість за решту допустимих.','D misses by 1 ms. B has the highest quality among eligible models.'),t('Обмеження','Constraints'),t('Яка відповідь укладається у ліміт ≤ 90 мс?','Which response fits the limit of ≤ 90 ms?'),['91','90'],1],
 [t('Як зміниться вибір, коли ліміт зросте з 300 до 410 мс?','What changes if the limit rises from 300 to 410 ms?'),[t('Залишиться D','Still D'),t('Переможе E','E wins'),t('Переможе B','B wins')],0,t('E потребує 420 мс. До цієї межі D залишається найякіснішою допустимою.','E needs 420 ms. Until then, D remains the best feasible option.'),t('Чутливість','Sensitivity'),t('Чи доступна E за ліміту 420 мс включно?','Is E feasible at an inclusive 420 ms?'),[t('Так','Yes'),t('Ні','No')],0],
 [t('U і V мають однакову якість і затримку. Яка модель домінує?','U and V have equal quality and latency. Which dominates?'),['U','V',t('Жодна','Neither')],2,t('Для домінування потрібна хоча б одна строга перевага.','Dominance requires at least one strict improvement.'),t('Рівність','Ties'),t('За однакової якості хто домінує?','At equal quality, which model dominates?'),['U · 140 ms','V · 120 ms'],1],
 [t('Нові дані. X (160 мс, 88), Y (140 мс, 85), Z (200 мс, 87). Який фронт до обмеження?','New data. X (160 ms, 88), Y (140 ms, 85), Z (200 ms, 87). What is the unconstrained front?'),['X, Y','X, Z','Y, Z'],0,t('X краща за Z за обома критеріями. Y швидша за X, але має нижчу якість.','X beats Z on both metrics. Y is faster than X but scores lower.'),t('Перенесення','Transfer'),t('Якщо для X та Y знизити ліміт до 150 мс, хто залишиться?','With the limit lowered to 150 ms, which of X and Y remains?'),['X','Y'],1]
 ]
 s.answers??=[];s.fixes??=[]
 const hits=qs.filter((a,i)=>s.answers[i]===a[2]).length
 if(s.done)return head(t('Ваші результати','Your results'),(hits>=4?t("Зараховано","Passed"):t("Не зараховано","Not passed"))+" · "+hits+' / 5 · '+t('Поріг — 4 правильні відповіді. Додаткові запитання не змінюють бал.','Pass mark is 4 correct. Follow-ups do not change the score.'))+qs.map((a,i)=>'<details><summary>'+(s.answers[i]===a[2]?'✓ ':'× ')+a[4]+'</summary>'+a[3]+'</details>').join('')+note(hits===5?t('Усі п’ять рішень правильні. Перевірте стратегію в грі.','All five are correct. Try your strategy in the game.'):t('Повторіть теми, позначені ×, і застосуйте правило на нових даних.','Revisit topics marked × and practise on new data.'),hits<4)
 const [q,a,k,why,topic,again,fix,fk]=qs[s.n],ans=s.answers[s.n],retry=s.fixes[s.n]
 a.forEach((_,i)=>action('pick'+(i+1),()=>{if(ans==null){s.answers[s.n]=i;draw()}}))
 fix.forEach((_,i)=>action('fix'+i,()=>{s.fixes[s.n]=i;draw(false)}))
 action('next',()=>{if(s.n===4)complete(20*hits);else{s.n++;draw()}})
 return steps(s.n,5)+'<small>'+t('Завдання','Question')+' '+(s.n+1)+'/5 · '+topic+'</small>'+head(q)+(s.n<3?table():'')+choices(a.map((x,i)=>[String(i+1),x]),String(ans+1),ans!=null)+(ans==null?'':note((ans===k?t('Правильно. ','Correct. '):t('Правильна відповідь — ','Correct answer — ')+a[k]+'. ')+why,ans!==k))+(ans!=null&&ans!==k?'<h3>'+t('Спробуйте на іншому прикладі','Try a related example')+'</h3><p>'+again+'</p><div class="picks">'+fix.map((x,i)=>btn('fix'+i,x,'chip '+(i===retry?'selected':''),retry!=null?'disabled':'')).join('')+'</div>'+(retry!=null?note(retry===fk?t('Саме так.','Exactly right.'):t('Перевірте ще раз. Правильно — ','Check again. Correct answer — ')+fix[fk]+'.',retry!==fk):''):'')+(ans===k||retry!=null?btn('next',s.n===4?t('Результати','Results'):t('Далі','Next')):'')
}
function trainer({t,s,head,steps,btn,note,table,action,draw,complete,rows,dom,best}){
 const data=[['K',290,92],['L',130,80],['M',210,89],['N',250,86],['P',180,80]]
 const front=data.filter(a=>!data.some(b=>dom(b,a))), eligible=front.filter(a=>a[1]<=260)
 const expected=[front,eligible,[best(data,260)]].map(list=>list.map(r=>r[0]).join(''))
 const labels=[t('Залиште недоміновані моделі','Keep all nondominated models'),t('Застосуйте ліміт 260 мс','Apply the 260 ms limit'),t('Оберіть найкращу якість','Maximise quality')]
 const desc=[t('На нових даних позначте весь фронт до застосування ліміту.','Using fresh data, mark the entire front before applying a limit.'),t('Позначте всі моделі з фронту, які відповідають вчасно.','Mark all front members meeting the deadline.'),t('Із допустимих моделей оберіть одну з найбільшою якістю.','Select one eligible model with the highest quality.')]
 s.ids??=[];s.misses??=0
 if(s.done)return head(t('Рішення знайдено','Decision reached'),t('Фронт K, L, M → допустимі L, M → вибір M.','Front K, L, M → eligible L, M → winner M.'))+table(data,['M'])+note(t('M дає 89 балів за 210 мс. За ліміту 300 мс виграла б K. Кількість виправлень — ','M scores 89 at 210 ms. With 300 ms, K would win. Corrections — ')+s.misses)
 const subset=[data,front,eligible][s.n]
 for(const [k] of subset)action('sel'+k,()=>{s.ids=s.n===2?[k]:s.ids.includes(k)?s.ids.filter(a=>a!==k):s.ids.concat(k);s.wrong=false;draw(false);rootFocus(k)})
 function rootFocus(k){document.querySelector('[data-do=sel'+k+']')?.focus({preventScroll:true})}
 action('check',()=>{if(s.ids.slice().sort().join('')===expected[s.n]){s.ids=[];s.wrong=false;if(s.n===2)complete();else{s.n++;draw()}}else{s.wrong=true;s.misses++;draw(false)}})
 let tip=t('Порівняйте найшвидший варіант і варіант з найвищою якістю. Перевірте й проміжні компроміси.','Start with the fastest and highest quality options. Check intermediate trade-offs too.')
 if(s.ids.includes('N'))tip=t('Порівняйте N з M за обома стовпцями.','Compare N and M in both columns.')
 else if(s.ids.includes('P'))tip=t('У P та L однакова якість. Яка модель швидша?','P and L tie on quality. Which is faster?')
 else if(s.n===1)tip=t('Відкиньте лише рядки з часом понад 260 мс.','Remove only rows taking more than 260 ms.')
 else if(s.n===2)tip=t('Порівняйте 80 і 89. Обидві моделі вкладаються в ліміт.','Compare 80 with 89. Both meet the limit.')
 return steps(s.n,3)+head(labels[s.n],desc[s.n])+table(subset,s.ids)+'<div class="picks">'+subset.map(([k])=>btn('sel'+k,k,'chip '+(s.ids.includes(k)?'selected':''),'aria-pressed="'+s.ids.includes(k)+'"')).join('')+'</div>'+(s.wrong?note(tip,true):'')+btn('check',t('Перевірити','Check'),'primary',s.ids.length?'':'disabled')
}
function simulation({t,s,rows,head,btn,note,plot,table,range,unit,root,action,input,save,best,draw,complete}){
 s.ms??=220;s.floor??=80;s.log??=[]
 function summary(){
   const pick=best(rows,s.ms,s.floor)
   return plot(s.ms,s.floor)+note(pick?t('Вибір — ','Best option — ')+pick[0]+' · '+pick[2]+'/100 · '+pick[1]+' '+unit:t('Немає допустимої моделі.','No model is feasible.'),!pick)
 }
 input(el=>{s[el.id]=Number(el.value);root.querySelector('#'+el.id+'-out').textContent=el.value+(el.id==='ms'?' '+unit:'');root.querySelector('.live').innerHTML=summary();save()})
 action('log',()=>{if(!s.log.some(a=>a[0]===s.ms&&a[1]===s.floor)){s.log.push([s.ms,s.floor,best(rows,s.ms,s.floor)?.[0]||'–']);s.log=s.log.slice(-24);s.dup=false}else s.dup=true;draw(false)})
 action('clear',()=>{s.log=[];s.dup=false;draw(false)})
 action('end',()=>complete())
 const success=s.log.some(([m,q])=>m===290&&q===92)&&s.log.some(([m,q])=>m===300&&q===92)
 return head(t('Знайдіть межу допустимості','Find the feasibility threshold'),t('Спрогнозуйте, чи досяжні 92 бали за 290 мс. Задайте мінімум 92, зафіксуйте дослід для 290 мс і повторіть для 300 мс.','Predict whether 92 points are possible in 290 ms. Set the minimum to 92, record a run at 290 ms, then repeat at 300 ms.'))+'<div class="split"><div class="live" aria-live="polite">'+summary()+'</div><div>'+range('ms',t('Ліміт затримки','Latency cap'),120,450,10,s.ms,' '+unit)+range('floor',t('Мінімум якості','Minimum quality'),70,100,1,s.floor)+'<div class="picks">'+(s.done?'':btn('log',t('Записати дослід','Record run'))+(s.log.length?btn('clear',t('Очистити','Clear'),'secondary'):''))+'</div></div></div><details><summary>'+t('Вихідні дані','Input data')+'</summary>'+table()+'</details>'+(s.log.length?'<h3>'+t('Журнал дослідів','Experiment log')+'</h3><table><thead><tr><th>'+t('Ліміт','Limit')+'</th><th>'+t('Мінімум','Minimum')+'</th><th>'+t('Вибір','Choice')+'</th></tr></thead><tbody>'+s.log.map(a=>'<tr><td>'+a[0]+' '+unit+'</td><td>'+a[1]+'</td><td>'+a[2]+'</td></tr>').join('')+'</tbody></table>':'')+(s.dup?note(t('Цей дослід уже є в журналі.','Run already recorded.')):'')+(s.done?note(t('Поріг — 300 мс. D першою задовольняє вимогу. Наступний стрибок якості відбудеться за 420 мс.','The threshold is 300 ms. D is the first option to qualify. The next quality increase occurs at 420 ms.')):success?btn('end',t('Пояснити результат','Explain result')):'')
}
function game({t,s,rows,head,btn,note,steps,table,action,draw,complete,unit}){
 const limits=[420,180,300,420],budget=11
 const names=[t('Пробний запуск','Trial run'),t('Пікове навантаження','Peak load'),t('Перевірка робіт','Assignment review'),t('Фінальна сесія','Final session')]
 s.picks??=[]
 const used=s.picks.reduce((z,k)=>z+rows.find(a=>a[0]===k)[3],0),left=budget-used
 const points=s.picks.reduce((z,k)=>z+rows.find(a=>a[0]===k)[2],0)
 const available=(i,b)=>rows.filter(r=>r[1]<=limits[i]&&r[3]<=b-(limits.length-i-1))
 function optimum(i,b){
    if(i===limits.length)return [0,[]]
    return available(i,b).map(r=>{const [p,path]=optimum(i+1,b-r[3]);return [p+r[2],[r[0],...path]]}).sort((a,b)=>b[0]-a[0])[0]
 }
 const [max,ref]=optimum(0,budget)
 const stats='<div class="metrics"><div>'+t('Кредити','Credits')+'<strong>'+left+' / '+budget+'</strong></div><div>'+t('Якість разом','Total quality')+'<strong>'+points+'</strong></div><div>'+t('Ціль','Goal')+'<strong>'+max+'</strong></div></div>'
 const track='<div class="rounds">'+limits.map((l,i)=>'<div class="'+(s.picks[i]?'played':i===s.n?'now':'')+'"><b>'+(s.picks[i]||'·')+'</b>'+l+' '+unit+'</div>').join('')+'</div>'
 if(s.done)return head(points===max?t('Оптимальна стратегія!','Optimal strategy!'):t('Чотири раунди завершено','Four rounds complete'),t('Ваша стратегія','Your strategy')+' · '+s.picks.join(' → '))+stats+track+note(t('Один оптимальний маршрут — ','One optimal route is ')+ref.join(' → ')+'. '+t('Розрив із максимумом — ','Gap to optimum — ')+(max-points)+'. '+t('Порівняйте приріст якості від переходу A → B із дорожчим D → E. Максимум обчислено перебором допустимих послідовностей.','Compare the gain from A → B with the more expensive D → E. The maximum is computed by enumerating feasible sequences.'))+table(rows,[],999,true)
 const valid=available(s.n,left).map(a=>a[0])
 valid.forEach(k=>action('select'+k,()=>{s.choice=k;draw(false);document.querySelector('[data-do=select'+k+']')?.focus({preventScroll:true})}))
 action('play',()=>{if(!valid.includes(s.choice))return;s.picks.push(s.choice);s.choice=null;s.n++;if(s.n===4)complete();else draw()})
 const cand=rows.find(a=>a[0]===s.choice)
 return head((s.n+1)+'/4 · '+names[s.n],t('Максимізуйте суму якості за 4 раунди. Кожна модель обслуговує один раунд. Повтори дозволені. Залишайте по кредиту на кожен наступний раунд.','Maximise total quality over 4 rounds. Choose one model per round. Repeats are allowed. Keep one credit for each remaining round.'))+stats+track+'<p>'+t('Поточний ліміт — ','Current cap — ')+limits[s.n]+' '+unit+'. '+t('Недоступні моделі перевищують ліміт або бюджет із резервом.','Unavailable choices exceed the cap or the budget after reserves.')+'</p>'+table(rows,s.choice?[s.choice]:[],limits[s.n],true)+'<div class="picks">'+rows.map(([k])=>btn('select'+k,k,'chip '+(s.choice===k?'selected':''),'aria-pressed="'+(s.choice===k)+'" '+(valid.includes(k)?'':'disabled'))).join('')+'</div>'+(cand?note(t('Після ходу залишиться кредитів — ','Credits after this move — ')+(left-cand[3])+'. '+t('Приріст якості — ','Quality gain — ')+cand[2]+'.'):'')+btn('play',t('Підтвердити хід','Confirm move'),'primary',cand?'':'disabled')
}
