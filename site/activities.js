// Worked reasoning, visual diagnosis and self-check.
function lecture({t,s,d,rows,head,steps,submit,choices,note,table,action,draw,complete,unit,dom,get,best,next}){
 const a=get('B'),b=get('C'),cap=d.cap,w=best(rows,cap)
 const none=t('Жодна','Neither')
 const pair=(r,title,why)=>{
   const k=dom(r[0],r[1])?0:dom(r[1],r[0])?1:2
   return [title,r,[r[0][0],r[1][0],none],k,why]
 }
 const same=[['U',145,85],['V',175,85]],equal=[['U',145,85],['V',145,85]]
 const pages=[
 [t('За однакової якості скільки краще чекати?','At equal quality, which wait is preferable?'),null,[t('Менше','Less'),t('Більше','More')],0,t('Мінімізуйте затримку й максимізуйте якість.','Minimise latency and maximise quality.')],
 pair([a,b],t('Яка модель домінує над іншою?','Which model dominates the other?'),t('Порівняйте затримку та якість окремо.','Compare latency and quality separately.')+' B / C — '+a[1]+' / '+b[1]+' '+unit+', '+a[2]+' / '+b[2]+'.'),
 pair(same,t('Якість однакова. Хто домінує?','Equal quality. Which dominates?'),t('U швидша за тієї самої якості. Достатньо однієї строгої переваги, якщо за рештою критеріїв немає втрат.','U is faster at equal quality. One strict advantage suffices if nothing else is worse.')),
 pair(equal,t('Тепер час теж однаковий. Хто домінує?','Now the times also match. Which dominates?'),t('Жодна. За повної рівності обидві залишаються на фронті, якщо немає кращої третьої.','Neither. Both stay on the front unless a third alternative dominates them.')),
 [t('Яка модель дасть найвищу якість за ліміту ','Which model gives the best quality within ')+cap+' '+unit+'?',rows,rows.map(r=>r[0]),rows.indexOf(w),t('Спочатку відкиньте рядки понад ліміт. Найвища доступна якість — ','Filter out times over the cap. Highest eligible quality is ')+w[2]+' ('+w[0]+', '+w[1]+' '+unit+').']]
 s.first??=[]
 if(s.done)return head(t('Ваші перші прогнози','Your first predictions'),t('Порівняйте їх із ключем. Що зміниться, якщо забрати одну мілісекунду?','Compare with the key. What changes if you remove one millisecond?'))+
 '<ol>'+pages.map(([q,,o,k,why],i)=>'<li>'+q+'<br><strong>'+o[s.first[i]]+' '+(k===s.first[i]?'✓':'→ '+o[k])+'</strong> · '+why+'</li>').join('')+'</ol>'
 const [q,r,opts,k,why]=pages[s.n],ans=s.first[s.n]
 opts.forEach((v,i)=>action('pick'+(i+1),()=>{if(ans==null){s.first.push(i);draw()}}))
 return steps(s.n,pages.length)+head(q)+(r?table(r):'')+choices(opts.map((v,i)=>[String(i+1),v]),String(ans+1),ans!=null)+
 (ans==null?'':note((ans===k?t('Правильно. ','Correct. '):t('Правильна відповідь — ','Correct answer — ')+opts[k]+'. ')+why,ans!==k)+submit('next',s.n===4?t('До розбору','Review'):next,()=>{if(s.n===4)complete();else{s.n++;draw()}}))
}

function infographic({t,s,head,plot,rows,table,submit,note,unit,draw,complete,witnesses,get,front,key,d,pick,opts,check}){
 const high=d.slider[1],low=d.qualityRange[0],target=get('C')
 const pair=rows.filter(a=>a[0]!=='C'), ref=witnesses(target,rows)
 const candidates=[...opts(pair),['none',t('Жодна','None')]]
 if(!s.unlocked){
   const checkPair=()=>{
     const ok=ref.length?ref.some(a=>a[0]===s.reason):s.reason==='none'
     s.first??=s.reason;s.wrong=!ok;s.unlocked=ok;draw()
   }
   return head(t('Чи варто виключати C?','Should we eliminate C?'),t('Знайдіть точку, що домінує над C. Кращі значення розташовані вгорі ліворуч.','Find a point dominating C. Better values lie towards the top left.'))+
    plot(high,low,'C',false,false)+table()+pick('why',candidates,s.reason,k=>{s.reason=k;s.wrong=false;draw(false)})+
    (s.wrong?note(t('Шукайте час не більший і якість не нижчу за C. Хоч одна перевага має бути строгою.','Look for no more time and no less quality than C, with one strict improvement.'),true):'')+
    submit('check',check,checkPair,!!s.reason)
 }
 s.visited??=[]
 const a=get(s.k),winner=a&&witnesses(a,rows)[0],f=front(rows)
 let detail=t('Виберіть точку або кнопку під графіком.','Select a point or use the letter buttons.')
 if(a){
   const quicker=rows.filter(b=>b[1]<a[1])
   detail='<b>'+a[0]+' · '+a[1]+' '+unit+' · '+a[2]+'/100</b><br>'+(winner?
   winner[0]+t(' домінує. Час ',' dominates. Time ')+winner[1]+' ≤ '+a[1]+t(', якість ',', quality ')+winner[2]+' ≥ '+a[2]+'.':
   t('На фронті. ','On the front. ')+(quicker.length?t('Максимум якості серед швидших — ','Best quality among faster options is ')+Math.max(...quicker.map(r=>r[2]))+'.':t('Немає швидшої моделі.','No other model is faster.')))
 }
 const visit=k=>{s.k=k;if(!s.visited.includes(k))s.visited.push(k);draw(false)}
 return head(t('Карта компромісів','Trade-off map'),t('Лінія з’єднує недоміновані точки. Між ними немає доступних моделей.','The line connects nondominated points. No intermediate models are available.'))+
  '<div class="split"><div>'+plot(high,low,s.k||'_',true)+'</div><div>'+pick('point',opts(rows),s.k,visit)+note(detail)+
  '<small>'+t('Переглянуто ','Explored ')+s.visited.length+'/'+rows.length+'</small></div></div>'+
  '<details><summary>'+t('Таблиця даних','Data table')+'</summary>'+table()+'</details>'+
  (s.done?note(t('Фронт — ','Front — ')+key(f).split('').join(', ')+'. '+t('Чому найповільніша модель може залишитися на фронті?','Why can the slowest model stay on the front?')):submit('end',t('Підсумувати','Summarise'),()=>complete(),s.visited.length===rows.length))
}

function quiz({t,s,d,rows,head,steps,submit,note,choices,table,action,draw,complete,unit,dom,best,front,key,get,next,pick}){
 // All keys, including corrective items, follow the same operation as the prompt.
 s.answers??=[];s.fixes??=[]
 const base=d.cap,low=base-1,b=get('B'),c=get('C'),again=(s.attempt||0)%2
 const variants=again?[['Y',175,84],['Z',120,81],['X',200,79]]:[['X',160,88],['Y',140,85],['Z',200,87]]
 const other=[['L',120,79],['M',110,84],['N',180,94]]
 const tie=[['U',145,81],['V',145,81]],different=[['U',142,81],['V',133,81]]
 const kPair=(r)=>dom(...r)?r[0][0]:dom(r[1],r[0])?r[1][0]:none
 const none=t('Жодна','Neither')
 const pairQ=r=>[t('Хто домінує?','Which dominates?'),r,[...r.map(a=>a[0]),none],kPair(r),t('Потрібна хоча б одна строга перевага без втрати за іншим критерієм.','At least one strict advantage is required with no loss on the other criterion.')]
 const limitQ=(r,m,order)=>[t('Найвища якість за ліміту ','Highest quality within ')+m+' '+unit+'?',r,order,best(r,m)[0],best(r,m)[0]+' · '+best(r,m)[1]+' '+unit+' ≤ '+m+', '+best(r,m)[2]+'/100.']
 const frontQ=r=>[t('Який фронт до обмеження?','Which is the unconstrained front?'),r,[[0,1],[0,2],[1,2]].map(([i,j])=>key([r[i],r[j]])),key(front(r)),r.filter(a=>!front(r).includes(a)).map(a=>r.find(x=>dom(x,a))[0]+t(' домінує над ',' dominates ')+a[0]+'.').join(' ')]
 const delta=(m,n)=>[t('Ліміт зростає з ','The cap rises from ')+m+t(' до ',' to ')+n+' '+unit+t('. Чи зміниться переможець?','. Does the winner change?'),rows,[t('Ні','No'),t('Так','Yes'),t('Бракує даних','Insufficient data')],best(rows,m)===best(rows,n)?t('Ні','No'):t('Так','Yes'),m+' → '+best(rows,m)[0]+', '+n+' → '+best(rows,n)[0]+'.']
 const alt=[['J',145,89],['K',125,91]]
 const items=[
 [[t('Яка модель домінована?','Which model is dominated?'),[b,c],['B','C',none],dom(b,c)?'C':dom(c,b)?'B':none,'B / C · '+b[1]+' / '+c[1]+' '+unit+', '+b[2]+' / '+c[2]+'. '+t('Домінована поступається іншій моделі.','The dominated model loses to the other option.')],[t('Яка модель домінована?','Which model is dominated?'),alt,['K','J',none],'J',t('K швидша й має вищу якість.','K is faster and scores higher.')]],
 [limitQ(rows,low,['D','C','B','A','E']),limitQ([['L',100,83],['M',101,92],['N',90,78]],100,['M','L','N'])],
 [delta(base,get('E')[1]-1),delta(get('E')[1]-1,get('E')[1])],
 [pairQ(tie),pairQ(different)],
 [frontQ(variants),frontQ(other)]]
 if(again)for(const item of items)for(const x of item)x[2].reverse()
 const correct=(i,fix=false)=>{const x=items[i][+fix];return x[2][(fix?s.fixes:s.answers)[i]]===x[3]}
 const raw=items.filter((_,i)=>correct(i)).length*20
 if(s.done)return head(t('Самоперевірка','Self-check'),t('Перші відповіді — ','First answers — ')+raw+'/100. '+t('Для заліку потрібні щонайменше 80 та правильний перший вибір у п’ятому завданні.','Passing requires at least 80 and a correct first response to item five.'))+
   note(t('Нові дані · ','New data · ')+(correct(4)?t('Фронт визначено.','Front identified.'):t('Повторіть побудову фронту на іншому наборі.','Rebuild the front on another dataset.')),!correct(4))+
   items.map(([[q,r,o,k,why]],i)=>'<details><summary>'+(correct(i)?'✓ ':'× ')+(i+1)+' · '+q+'</summary>'+table(r)+o[s.answers[i]]+' → '+k+'. '+why+'</details>').join('')+
   '<p>'+t('Самостійну перевірку пройдіть окремо у форматі Q2.','Take the independent Q2 assessment separately.')+'</p>'
 const i=s.n,done=s.answers[i]!=null,needs=done&&!correct(i)
 function item(fix){
   const [q,r,o,k,why]=items[i][+fix],a=(fix?s.fixes:s.answers)[i]
   if(!fix)o.forEach((v,j)=>action('pick'+(j+1),()=>{if(a==null){s.answers[i]=j;draw()}}))
   const choice=fix?pick('rx',o.map((x,j)=>[j,x]),a,v=>{s.fixes[i]=+v;draw()},a!=null):choices(o.map((x,j)=>[String(j+1),x]),String(a+1),a!=null)
   return (fix?'<h3>'+t('Те саме правило на нових даних','Same rule, fresh data')+'</h3><p>'+q+'</p>':head(q))+table(r)+choice+
    (a==null?'':note((correct(i,fix)?t('Правильно. ','Correct. '):t('Ваш вибір — ','You chose ')+o[a]+t('. Правильно — ','. Correct — ')+k+'. ')+why,!correct(i,fix)))
 }
 return steps(i,5)+item(false)+(needs?item(true):'')+(done&&(!needs||s.fixes[i]!=null)?
   submit('next',i===4?t('Результати','Results'):next,()=>{if(i===4)complete(raw,raw>=d.quizPass&&correct(4));else{s.n++;draw()}}):'')
}

function trainer({t,s,head,steps,d,math,table,draw,complete,submit,pick,toggle,opts,check,note,unit,key}){
 const data=d.trainer,cap=d.practiceCap,stages=math.stages(data,cap)
 const title=[t('Залиште недоміновані моделі','Keep the nondominated models'),t('Залиште варіанти в межах ','Keep options within ')+cap+' '+unit,t('Оберіть найвищу якість','Choose the highest quality')]
 s.ids??=[];s.errors??=[0,0,0];s.first??=[]
 if(s.done)return head(t('Рішення знайдено','Decision reached'),stages.map(r=>key(r).split('').join(', ')).join(' → '))+
  table(data,stages[2].map(r=>r[0]))+note(t('Перші відповіді — ','First responses — ')+s.first.join(' → ')+'. '+t('Виправлення за кроками — ','Corrections per step — ')+s.errors.join(' / ')+'.')+
  '<p>'+t('Перевірте себе без підказок у підсумковому тесті Q2.','Try the independent Q2 assessment without hints.')+'</p>'
 const i=s.n,items=i?stages[i-1]:data,expected=key(stages[i])
 const extra=s.ids.filter(k=>!expected.includes(k)),missing=[...expected].filter(k=>!s.ids.includes(k))
 const feedback=[]
 if(extra.length){
   const a=math.get(extra[0],data),b=math.witnesses(a,data)[0]
   feedback.push(i===0?t('Зайвий рядок. Порівняйте ','Extra row. Compare ')+a[0]+' / '+b[0]+t(' за обома показниками.',' on both metrics.'):
    i===1?a[0]+' · '+a[1]+' > '+cap+' '+unit+'.':t('Є вища якість у межах ліміту.','A higher eligible quality exists.'))
 }
 if(missing.length)feedback.push(i===1?t('Пропущено допустимих рядків — ','Missing eligible rows — ')+missing.length+'. '+t('Перевірте також рівність із лімітом.','Include equality at the cap.'):
  i===0?t('Пропущено точок на фронті — ','Missing front points — ')+missing.length+'. '+t('Перевірте проміжні компроміси.','Check intermediate trade-offs.'):t('Позначте один найкращий варіант.','Pick one best option.'))
 return steps(i,3)+head(title[i],i===2?t('За повної рівності підійде будь-який один із найкращих.','If tied on both values, either best option is valid.'):t('Позначте всі відповідні рядки. Крапка означає ваш вибір.','Select all matching rows. A dot marks your choice.'))+
  table(items,s.ids)+pick('sel',opts(items),s.ids,k=>{s.ids=i===2?[k]:toggle(s.ids,k);s.wrong=false;draw(false)})+
  (s.wrong?note(feedback.join(' '),true):'')+submit('check',check,()=>{
   s.first[i]??=s.ids.slice().sort().join('')||'–'
   if(extra.length||(i<2?missing.length:!s.ids.length)){s.wrong=true;s.errors[i]++;draw(false);return}
   s.wrong=false;s.ids=[]
   if(i===2)complete();else{s.n++;draw()}
  })
}

function simulation({t,s,d,math,head,submit,pick,note,plot,table,range,input,save,best,rows,draw,complete,unit,root}){
 const [lo,hi,step]=d.slider,[low,high]=d.qualityRange,q=d.target,edge=math.threshold(q),lower=edge-step
 const goal=t('Знайдіть мінімальний ліміт для якості ','Find the lowest cap for quality ')+q+'.'
 if(s.pred==null)return head(t('Передбачте межу','Predict the threshold'),goal+' '+t('Який ваш прогноз до експерименту?','What do you predict before running the experiment?'))+
  table()+pick('pred',Array.from(new Set(rows.map(r=>Math.ceil((r[1]-lo)/step)*step+lo))).sort((a,b)=>a-b).map(v=>[v,v+' '+unit]),'',v=>{s.pred=+v;draw()})
 s.ms??=lo;s.floor??=q;s.log??=[];s.proof??=[false,false]
 const ready=s.proof.every(Boolean),answer=math.threshold(q+1)
 const result=()=>{
  const r=best(rows,s.ms,s.floor)
  return plot(s.ms,s.floor)+note(r?t('Вибір — ','Best option — ')+r[0]+' · '+r[2]+'/100 · '+r[1]+' '+unit:t('Немає допустимої моделі.','No feasible model.'),!r)
 }
 if(s.done)return head(t('Де змінилося рішення?','Where did the decision change?'),t('Прогноз — ','Prediction — ')+s.pred+' '+unit+'.')+
  note(lower+' → '+t('немає','none')+', '+edge+' → '+best(rows,edge,q)[0]+'. '+t('За вимоги ','With a target of ')+(q+1)+t(' межа зростає до ',' the threshold rises to ')+answer+' '+unit+'.')+table()
 input(el=>{s[el.id]=+el.value;root.querySelector('#'+el.id+'-out').textContent=el.value+(el.id==='ms'?' '+unit:'');root.querySelector('.live').innerHTML=result();save()})
 const log=()=>{
  s.dup=s.log.some(a=>a[0]===s.ms&&a[1]===s.floor)
  if(!s.dup){s.log.push([s.ms,s.floor,best(rows,s.ms,s.floor)?.[0]||'–']);s.log=s.log.slice(-24)}
  if(s.floor===q&&[lower,edge].includes(s.ms))s.proof[+(s.ms===edge)]=true
  draw(false)
 }
 return head(goal,t('Запишіть перший допустимий дослід і сусідній нижчий ліміт. Зберігайте вимогу до якості сталою.','Record the first feasible run and the adjacent lower cap. Hold the quality requirement constant.'))+
 '<div class="split"><div class="live">'+result()+'</div><div>'+range('ms',t('Ліміт часу','Time limit'),lo,hi,step,s.ms,' '+unit)+range('floor',t('Мінімальна якість','Minimum quality'),low,high,1,s.floor)+
 '<div class="picks">'+submit('log',t('Записати дослід','Record run'),log)+submit('clear',t('Очистити журнал','Clear log'),()=>{s.log=[];s.dup=false;draw(false)},s.log.length,'secondary')+'</div></div></div>'+
 '<div role="status">'+t('Підтверджено межі — ','Boundary points verified — ')+s.proof.filter(Boolean).length+'/2. '+(s.dup?t('Такий дослід уже записано.','Already recorded.'):'')+'</div>'+
 (ready?'<h3>'+t('Який мінімальний ліміт для якості ','What is the lowest cap for quality ')+(q+1)+'?</h3>'+
 pick('apply',[lower,edge,answer].map(v=>[v,v+' '+unit]),s.applied,v=>{s.applied=v;if(+v===answer)complete();else draw(false)})+
 (s.applied?note(t('Збільште мінімальну якість і перевірте сусідні значення.','Raise the quality floor and check adjacent values.'),true):''):'')+
 '<details><summary>'+t('Вихідні дані','Input data')+'</summary>'+table()+'</details>'+
 (s.log.length?'<h3>'+t('Журнал · останні 24 записи','Log · last 24 entries')+'</h3><table><thead><tr><th>'+t('Ліміт','Cap')+'</th><th>'+t('Мінімум','Minimum')+'</th><th>'+t('Вибір','Choice')+'</th></tr></thead><tbody>'+s.log.slice().reverse().map(a=>'<tr><td>'+a[0]+' '+unit+'</td><td>'+a[1]+'</td><td>'+a[2]+'</td></tr>').join('')+'</tbody></table>':'')
}

function game({t,s,d,math,head,submit,btn,note,table,action,draw,complete,unit,pick}){
 const {limits,budget}=d
 s.picks??=[]
 const {all,data,top,reserve}=math.plans(!!s.discount)
 if(!all.length)return head(t('Немає допустимого плану','No feasible plan'))+note(t('Змініть бюджет або ліміти в специфікації.','Revise the budget or caps in the specification.'),true)
 const path=s.picks.join(''),n=path.length,legal=all.filter(a=>a.path.startsWith(path))
 const sum=j=>s.picks.reduce((a,k)=>a+math.get(k,data)[j],0),points=sum(2),left=budget-sum(3)
 const stats='<div class="metrics"><div>'+t('Кредити','Credits')+'<strong>'+left+' / '+budget+'</strong></div><div>'+t('Сума балів','Total score')+'<strong>'+points+'</strong></div><div>'+t('Ціль','Goal')+'<strong>'+top+'</strong></div></div>'
 const track='<div class="rounds">'+limits.map((l,i)=>'<div class="'+(i===n?'now':i<n?'played':'')+'"><b>'+(s.picks[i]||'·')+'</b>'+l+' '+unit+'</div>').join('')+'</div>'
 function start(discount){s.first??={path,points};s.n=0;s.picks=[];s.choice=null;s.discount=discount;draw()}
 if(n===limits.length){
  const wins=all.filter(a=>a.score===top)
  const compare=a=>[...path].map((x,i)=>a.path[i]===x?'':(i+1)+'. '+x+' → '+a.path[i]).filter(Boolean)
  const improved=all.filter(a=>a.score>points).sort((a,b)=>compare(a).length-compare(b).length||a.score-b.score)[0]
  const guide=improved?t('Спробуйте таку зміну за раундами — ','Try changing these rounds — ')+compare(improved).join(', ')+'. '+t('Приріст балів — ','Score gain — ')+(improved.score-points)+'. '+t('Залишок кредитів — ','Credits left — ')+improved.left+'.':
     t('Оптимум досягнуто. Рівноцінних маршрутів — ','Optimal. Number of equally good paths — ')+wins.length+'.'
  let out=head(points===top?t('Оптимальна стратегія!','Optimal strategy!'):t('Розрив із максимумом — ','Gap to optimum — ')+(top-points),t('Ваш план — ','Your plan — ')+s.picks.join(' → '))+stats+track+note(guide)
  if(s.done)return out+(s.first?'<p>'+t('Перший план — ','Initial plan — ')+s.first.path+' · '+s.first.points+'.</p>':'')+note(t('Усі найкращі плани — ','All best plans — ')+wins.map(x=>x.path).join(', ')+'. '+(s.discount?
    t('Дешевша C дає змогу зберегти кредит. Без неї максимум — ','Cheaper C frees up a credit. Without C the best is ')+all.find(a=>!a.path.includes('C'))?.score+'. '+t('Ваш прогноз — ','Your prediction — ')+(s.forecast==='yes'?t('потрібна','needed'):t('зайва','unnecessary'))+'.':t('Порівняйте, де витрати дали найбільший приріст.','Compare where the budget bought the largest gain.')))+table(data,[],Infinity,true)
  if(!s.discount){
   if(!s.first)out+=submit('retry',t('Перепланувати','Replan'),()=>start(false),true,'secondary')
   else out+=note(t('Перший план — ','First plan — ')+s.first.path+' · '+s.first.points+'. '+t('Один із оптимальних — ','One optimal plan — ')+wins[0].path+'.')
   out+='<h3>'+t('Ціна C падає до 1. Чи знадобиться вона для максимуму?','C now costs 1. Will you need it for the optimum?')+'</h3>'+
    pick('forecast',[['yes',t('Так, перевірити','Yes, test it')],['no',t('Ні, перевірити','No, test it')]],null,v=>{s.forecast=v;start(true)})
  }
  return out+((s.first||points===top)?submit('end',t('Завершити гру','Finish game'),()=>complete()):'')+table(data,[],Infinity,true)
 }
 const valid=data.map(a=>a[0]).filter(k=>legal.some(a=>a.path[n]===k))
 valid.forEach(k=>action('select'+k,()=>{s.choice=k;draw(false)}))
 const picked=math.get(s.choice,data)
 return head((n+1)+'/4 · '+(s.discount?t('Нова ціна C','New price for C'):t('План на чотири раунди','Four-round plan')),
 t('Максимізуйте суму якості. Повтори дозволені. Резерв на наступні раунди — ','Maximise total quality. Repeats are allowed. Credits reserved for later rounds — ')+reserve[n+1]+'.')+stats+track+
 '<p>'+t('Ліміт — ','Cap — ')+limits[n]+' '+unit+'. '+t('Активні лише ходи, після яких можна завершити гру.','Only moves allowing a complete plan are available.')+'</p>'+
 table(data,s.choice?[s.choice]:[],limits[n],true)+'<div class="picks">'+data.map(([k])=>btn('select'+k,k,'chip '+(s.choice===k?'selected':''),'aria-pressed="'+(s.choice===k)+'" '+(valid.includes(k)?'':'disabled'))).join('')+'</div>'+
 (picked?note(t('Залишиться кредитів — ','Remaining credits — ')+(left-picked[3])+' · +'+picked[2]):'')+
 submit('play',t('Підтвердити хід','Confirm move'),()=>{s.picks.push(s.choice);s.choice=null;s.n++;draw()},!!picked&&valid.includes(s.choice))
}

