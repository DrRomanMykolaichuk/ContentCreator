// Reference and exploration formats. Helpers stay inside each entry for offline exports.
function procedure({d,t,s,head,rows,best,table,unit,submit,complete,steps,note,draw}){
 const cap=d.cap, winner=best(rows,cap), feasible=rows.filter(r=>r[1]<=cap)
 const chapters=[
  [t('1. Запишіть критерії','1. Record the criteria'),t('Якість максимізуємо. Час відповіді не повинен перевищувати ','Maximise quality. Response time must not exceed ')+cap+' '+unit+'.'],
  [t('2. Відфільтруйте альтернативи','2. Filter the alternatives'),t('Рядок на межі допустимий. Після відбору залишаються: ','A row at the cap is feasible. After filtering, keep: ')+feasible.map(r=>r[0]).join(', ')+'.'],
  [t('3. Виберіть і поясніть','3. Choose and justify'),t('У допустимій множині перемагає ','Within the feasible set, the highest-quality option is ')+winner[0]+' ('+winner[2]+t(' балів).',' points).')+' '+t('Запишіть модель, її час і причину вилучення альтернатив.','Record the model, its time and why the other options did not win.')]
 ]
 const n=s.n||0
 let body=head(t('Покрокова інструкція','Step-by-step guide'),t('Підготуйте рекомендацію для сервісу перевірки робіт. Виконайте кожну дію, перш ніж рухатися далі.','Prepare a recommendation for an assignment-grading service. Carry out each step before continuing.'))
 body+=steps(n,chapters.length)+table(rows,n?feasible.map(r=>r[0]):[],n?cap:Infinity)
 body+='<section class="sheet" aria-labelledby="procedure-step"><h3 id="procedure-step">'+chapters[n][0]+'</h3><p>'+chapters[n][1]+'</p></section>'
 if(n)body+=submit('procedure-back',t('Попередній крок','Previous step'),()=>{s.n--;draw()},true,'secondary')
 if(n<2)body+=submit('procedure-next',t('Виконано, далі','Done, next'),()=>{s.n++;draw()})
 else if(!s.done)body+=submit('procedure-finish',t('Завершити перегляд','Finish reviewing'),()=>complete())
 if(s.done)body+=note(t('Перегляд інструкції завершено. Правильність вашої записки не оцінювалась.','Guide reviewed. Your written recommendation was not graded.'))
 return body
}
function handbook({d,t,s,head,rows,best,table,unit,submit,pick,complete,draw,note}){
 const cap=d.cap, winner=best(rows,cap)
 const titles=[t('Критерії','Criteria'),t('Правила відбору','Screening rules'),t('Зразок записки','Model memo')]
 const pages=[
  '<p>'+t('Якість вимірюємо в балах; час відповіді — у ','Quality is measured in points; response time in ')+unit+t('. Прийнятність спочатку, оптимізація після неї.','. Check eligibility first, optimise second.')+'</p>',
  '<p>'+t('Ліміт ','A cap of ')+cap+' '+unit+t(' включає рівність. Домінування означає не гірше за обома і строго краще хоча б за одним показником.',' includes equality. Dominance means no worse on either metric and strictly better on at least one.')+'</p>'+table(rows),
  '<blockquote>'+t('Рекомендуємо модель ','Recommend model ')+winner[0]+': '+winner[1]+' '+unit+', '+winner[2]+t(' балів. У межах ліміту це найбільша якість.',' points. It has the highest quality within the cap.')+'</blockquote>'
 ]
 s.read??=[0]
 return head(t('Електронний посібник','Electronic handbook'),t('Скористайтеся змістом, щоб знайти визначення, правило чи зразок.','Use the contents to locate a definition, a rule or a model memo.'))+
 '<nav aria-label="'+t('Зміст посібника','Handbook contents')+'">'+pick('chapter',titles.map((x,i)=>[i,x]),s.n||0,k=>{s.n=+k;if(!s.read.includes(+k))s.read.push(+k);draw(false)})+'</nav>'+
 '<section class="sheet"><h3>'+titles[s.n||0]+'</h3>'+pages[s.n||0]+'</section>'+
 note(t('Відкрито розділів: ','Chapters opened: ')+s.read.length+' / 3')+
 (!s.done?submit('handbook-finish',t('Завершити перегляд','Finish reviewing'),()=>complete(),s.read.length===3):'')
}
function staticgraphic({d,t,s,head,rows,best,unit,submit,complete,note}){
 const cap=d.cap, keep=rows.filter(r=>r[1]<=cap), winner=best(rows,cap)
 const labels=[t('Ліміт','Latency cap'),t('Пройшли відбір','Feasible'),t('Вибір','Choose')]
 const values=[cap+' '+unit,keep.map(x=>x[0]).join(', '),winner[0]+' · '+winner[2]+'/100']
 const figures=labels.map((x,i)=>'<g transform="translate('+(15+i*198)+' 16)"><rect width="180" height="93" rx="12" fill="#eef2ff" stroke="#304be0"/><text x="90" y="31" text-anchor="middle" fill="#172249" font-size="15">'+x+'</text><text x="90" y="65" text-anchor="middle" fill="#172249" font-size="21" font-weight="700">'+values[i]+'</text></g>').join('')
 return head(t('Статична інфографіка','Static infographic'),t('Три кроки рішення в одному зображенні. Це готовий приклад, а не інтерактивний графік.','Three decision steps in one image. This is a worked illustration, not an interactive chart.'))+
 '<figure><svg class="plot" viewBox="0 0 600 125" role="img" aria-labelledby="fixed-graphic-title"><title id="fixed-graphic-title">'+t('Від обмеження до вибору','From constraint to choice')+'</title>'+figures+'</svg><figcaption>'+labels.map((x,i)=>x+': '+values[i]).join(' → ')+'.</figcaption></figure>'+
 note(t('Чому порядок важливий? Модель із високим балом не може виграти, якщо вона не вкладається в ліміт.','Why this order? A high-scoring model cannot win if it exceeds the latency cap.'))+
 (!s.done?submit('graphic-finish',t('Завершити перегляд','Finish reviewing'),()=>complete()):'')
}
function comparison({d,t,s,head,rows,best,unit,table,submit,complete,note}){
 const cap=d.cap, winner=best(rows,cap)
 const cheap=rows.reduce((a,r)=>r[3]<a[3]?r:a)
 const overall=rows.reduce((a,r)=>r[2]>a[2]?r:a)
 return head(t('Порівняльна таблиця','Comparison table'),t('Однакова шкала й одиниці для всіх моделей. Рядки не фільтруються й не сортуються.','Every model uses the same scale and units. The rows are intentionally fixed.'))+
 '<div class="sheet">'+table(rows,[winner[0]],cap,true)+'</div>'+
 '<dl><dt>'+t('Максимальна якість без ліміту','Highest quality without a cap')+'</dt><dd>'+overall[0]+' · '+overall[2]+t(' балів',' points')+'</dd><dt>'+t('Найдешевша модель','Lowest cost')+'</dt><dd>'+cheap[0]+' · '+cheap[3]+t(' кредитів',' credits')+'</dd><dt>'+t('Найкраща якість за ліміту ','Highest quality at a cap of ')+cap+' '+unit+'</dt><dd>'+winner[0]+' · '+winner[2]+t(' балів',' points')+'</dd></dl>'+
 note(t('Позначено умовного переможця, а не універсально найкращу модель.','The marker identifies the conditional winner, not a universally best model.'))+
 (!s.done?submit('comparison-finish',t('Завершити перегляд','Finish reviewing'),()=>complete()):'')
}
function timeline({d,t,s,head,rows,best,unit,submit,complete,note}){
 const caps=[d.cap,rows[1][1],d.slider[1]]
 const titles=[t('09:00 · Запуск','09:00 · Launch'),t('11:00 · Пікове навантаження','11:00 · Peak demand'),t('14:00 · Пакетна обробка','14:00 · Batch processing')]
 const entries=caps.map((cap,i)=>{const w=best(rows,cap);return '<li><h3>'+titles[i]+'</h3><p>'+t('Ліміт затримки: ','Latency cap: ')+cap+' '+unit+'. '+t('Допустимий вибір з найбільшою якістю: ','Highest-quality feasible choice: ')+w[0]+' ('+w[2]+'/100).</p></li>'}).join('')
 return head(t('Шкала часу','Timeline'),t('Простежте, як зміна обмеження змінює вибір протягом умовного робочого дня. Якість моделей залишається сталою.','Trace how a changing cap changes the choice over a simulated day. Model quality remains constant.'))+
 '<ol class="sheet">'+entries+'</ol>'+
 note(t('Це рішення, упорядковані в часі, а не прогноз навантаження чи фактичний журнал сервісу.','These are decisions ordered in time, not a workload forecast or a real service log.'))+
 (!s.done?submit('timeline-finish',t('Завершити перегляд','Finish reviewing'),()=>complete()):'')
}
function longread({d,t,s,head,rows,best,unit,table,submit,pick,draw,complete,note,opts}){
 const cap=d.cap, tight=rows[1][1], w=best(rows,cap), fresh=best(rows,tight)
 let body=head(t('Інтерактивний лонгрид','Interactive longread'),t('Читайте аргумент послідовно і двічі зупиніться, щоб прийняти рішення до пояснення.','Read the argument in sequence and stop twice to decide before seeing the explanation.'))
 body+='<article class="sheet"><h3>'+t('Якість, яку сервіс може собі дозволити','Quality the service can afford')+'</h3><p>'+t('Здавалося б, треба взяти модель із найбільшим балом. Але сервіс обіцяє відповідь не пізніше ніж за ','The highest-scoring model seems an obvious choice, but the service promises a reply within ')+cap+' '+unit+'.</p>'+table(rows)
 if(!s.first){body+='<p>'+t('Яку модель ви порадите?','Which model do you recommend?')+'</p>'+pick('prediction',opts(rows),s.choice,k=>{s.choice=k;draw(false)})+submit('long-reveal',t('Зафіксувати прогноз','Lock prediction'),()=>{s.first=s.choice;s.choice='';draw()},Boolean(s.choice))}
 if(s.first){body+='<h3>'+t('Відбір перед оптимізацією','Screen before optimising')+'</h3>'+note(t('Перший прогноз: ','First prediction: ')+s.first+'. '+t('Еталон: ','Reference: ')+w[0]+t('. Відкиньте моделі за межею, тоді порівнюйте якість.','. Exclude rows beyond the cap, then compare quality.'),s.first!==w[0])+'<p>'+t('Час і якість не підміняють один одного. Що зміниться, якщо нова межа становить ','Time and quality are not interchangeable. What changes when the new cap is ')+tight+' '+unit+'?</p>'
 if(!s.done)body+=pick('transfer',opts(rows),s.choice,k=>{s.choice=k;s.err=false;draw(false)})+submit('long-check',t('Перевірити нове рішення','Check the new choice'),()=>{if(s.choice===fresh[0])complete();else{s.err=true;draw(false)}},Boolean(s.choice))
 if(s.err)body+=note(t('Спершу залиште лише рядки в межі, включно з рівністю.','First retain only rows within the cap, including equality.'),true)
 if(s.done)body+=note(t('Новий ліміт змінює рішення: ','The new cap changes the decision: ')+w[0]+' → '+fresh[0]+'.')
 }
 return body+'</article>'
}
