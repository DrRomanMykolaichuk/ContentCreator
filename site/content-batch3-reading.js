// Self-contained controllers: the offline exporter serializes one function at a time.
function slideDeck({d,t,s,head,rows,best,table,unit,submit,complete,steps,draw}){
 const cap=d.cap, winner=best(rows,cap)
 const pages=[
  [t('Завдання сервісу','The service brief'),'<p>'+t('Оберіть ШІ-модель для перевірки робіт. Потрібна найвища якість, але відповідь має вкладатися в ліміт.','Choose a model for grading assignments. Seek the highest quality, but respect the response-time cap.')+'</p>'],
  [t('Дві різні шкали','Two distinct scales'),'<p>'+t('Якість: більше краще. Затримка: менше краще. Перед переходом порівняйте перші два рядки: який показник поліпшується, а який погіршується?','Quality: higher is better. Latency: lower is better. Before advancing, compare the first two rows: which metric improves and which worsens?')+'</p>'+table(rows.slice(0,2))],
  [t('Відбір до ранжування','Screen before ranking'),'<p>'+t('Позначено альтернативи, які вкладаються в ліміт ','Marked options meet the cap of ')+cap+' '+unit+t('. Рівність із лімітом допустима.','. Equality at the cap is feasible.')+'</p>'+table(rows,rows.filter(r=>r[1]<=cap).map(r=>r[0]),cap)],
  [t('Рішення і його межа','Recommendation and its scope'),'<blockquote>'+t('Рекомендуємо ','Recommend ')+winner[0]+': '+winner[2]+'/100, '+winner[1]+' '+unit+'.</blockquote><p>'+t('Застосовуйте цю рекомендацію тільки за чинного ліміту. Якщо він зміниться, повторіть відбір.','Use this recommendation only under the current cap. If the cap changes, screen the options again.')+'</p>']
 ]
 const n=s.n||0
 return head(t('Слайдова презентація','Slide deck'),t('Послідовний авторський виклад. Перегляд не оцінюється.','A fixed explanatory sequence. Viewing is not graded.'))+
 steps(n,pages.length)+'<section class="sheet"><h3>'+pages[n][0]+'</h3>'+pages[n][1]+'</section>'+
 (n?submit('deck-back',t('Попередній слайд','Previous slide'),()=>{s.n--;draw()},true,'secondary'):'')+
 (n<pages.length-1?submit('deck-next',t('Наступний слайд','Next slide'),()=>{s.n++;draw()}):
 !s.done?submit('deck-finish',t('Завершити перегляд','Finish reviewing'),()=>complete()):'')
}
function explainerAnimation({d,t,s,head,rows,best,unit,submit,complete,steps,draw,root}){
 const cap=d.cap, winner=best(rows,cap), n=s.n||0
 const titles=[t('Усі альтернативи','All alternatives'),t('Відбір за лімітом','Screen by the cap'),t('Найкраща допустима','Best feasible option')]
 const texts=[
  t('Довжина смужки показує затримку, а не якість. Числа праворуч показують якість.','Bar length represents latency, not quality. Numbers at the right show quality.'),
  t('Відхиляємо лише рядки за лімітом. Рядок точно на межі лишається допустимим.','Reject only rows beyond the cap. A row exactly at the cap remains feasible.'),
  t('Серед допустимих перемагає ','Among feasible options choose ')+winner[0]+': '+winner[2]+'/100, '+winner[1]+' '+unit+'.'
 ]
 const x=r=>r*240/d.slider[1]
 const bars=rows.map(([k,time,q],i)=>{
   const drop=n>0&&time>cap, selected=n===2&&k===winner[0], y=32+i*26
   return '<g><text x="8" y="'+(y+12)+'">'+k+(selected?' ★':drop?' ×':'')+'</text><rect data-anim-bar="true" x="54" y="'+y+'" width="'+x(time)+'" height="15" rx="4" fill="'+(selected?'#1c632a':drop?'#9ca3af':'#304be0')+'"/><text x="312" y="'+(y+12)+'">'+q+'/100</text></g>'
 }).join('')
 const capLine=n?'<line x1="'+(54+x(cap))+'" x2="'+(54+x(cap))+'" y1="21" y2="155" stroke="#a03225" stroke-width="2" stroke-dasharray="4 3"/>':''
 const transcript=rows.map(([k,time,q])=>'<li>'+k+': '+time+' '+unit+', '+q+'/100'+(n&&time>cap?t(' · поза лімітом',' · beyond the cap'):n===2&&k===winner[0]?t(' · вибір',' · selected'):'')+'</li>').join('')
 return head(t('Пояснювальна анімація','Explanatory animation'),t('Порівняйте три кадри. Рух запускається тільки за вашим запитом; текст містить ті самі дані.','Compare three frames. Motion starts only on request; the transcript includes the same data.'))+
 steps(n,3)+'<figure><h3>'+titles[n]+'</h3><svg class="plot" viewBox="0 0 370 165" role="img" aria-label="'+titles[n]+'"><text x="54" y="16">'+t('Затримка','Latency')+' ('+unit+')</text><text x="312" y="16">'+t('Якість','Quality')+'</text>'+bars+capLine+'</svg><figcaption>'+texts[n]+(n?' '+t('Ліміт: ','Cap: ')+cap+' '+unit+'.':'')+'</figcaption></figure>'+
 '<details><summary>'+t('Текстовий опис кадру','Frame transcript')+'</summary><ul>'+transcript+'</ul></details>'+
 submit('motion-play',t('Відтворити рух кадру','Animate this frame'),()=>{
   if(globalThis.matchMedia?.('(prefers-reduced-motion: reduce)').matches)return
   root.querySelectorAll('[data-anim-bar]').forEach(bar=>{
     bar.style.transformBox='fill-box';bar.style.transformOrigin='left center'
     bar.getAnimations?.().forEach(a=>a.cancel())
     bar.animate?.([{opacity:.16,transform:'scaleX(.05)'},{opacity:1,transform:'scaleX(1)'}],{duration:540,easing:'ease-out'})
   })
 },true,'secondary')+
 (n?submit('motion-back',t('Попередній кадр','Previous frame'),()=>{s.n--;draw()},true,'secondary'):'')+
 (n<2?submit('motion-next',t('Наступний кадр','Next frame'),()=>{s.n++;draw()}):
 !s.done?submit('motion-finish',t('Завершити перегляд','Finish reviewing'),()=>complete()):'')
}
function interactiveSlides({d,t,s,head,rows,best,table,unit,submit,pick,opts,complete,steps,note,draw}){
 const limits=[d.cap,d.cap-1], n=s.n||0, ref=best(rows,limits[Math.min(n,1)])
 let body=head(t('Інтерактивна презентація','Interactive presentation'),t('Два слайди з питаннями: спершу запишіть прогноз, потім перегляньте свою відповідь і правило.','Two question slides: record a prediction first, then inspect the answer and rule.'))+steps(n,3)
 s.answers??=[]
 if(n===2){
   body+='<h3>'+t('Розбір обох прогнозів','Review both predictions')+'</h3><ol>'+limits.map((c,i)=>'<li>'+c+' '+unit+' · '+t('перший вибір','first choice')+': '+s.answers[i]+'; '+t('еталон','reference')+': '+best(rows,c)[0]+'.</li>').join('')+'</ol>'
   body+=note(t('Зміна межі змінює допустиму множину; якість моделей не змінюється. Прогнози не оцінюються балами.','A cap change alters the feasible set, not the model quality values. Predictions are ungraded.'))
   return body+(!s.done?submit('islides-finish',t('Завершити розбір','Finish review'),()=>complete()):'')
 }
 body+='<h3>'+t('Ліміт ','Cap ')+limits[n]+' '+unit+'</h3>'+table(rows)
 if(s.answers[n])body+=note(t('Ваш прогноз: ','Your prediction: ')+s.answers[n]+'. '+t('Еталон: ','Reference: ')+ref[0]+'. '+t('Відкиньте рядки за лімітом і порівняйте якість решти.','Remove rows beyond the cap and compare the remaining quality values.'),s.answers[n]!==ref[0])+
 submit('islides-next',t('Далі','Continue'),()=>{s.n++;s.selection='';draw()})
 else body+=pick('slide-model',opts(rows),s.selection,k=>{s.selection=k;draw(false)})+submit('islides-record',t('Записати прогноз','Record prediction'),()=>{s.answers[n]=s.selection;s.selection='';draw()},Boolean(s.selection))
 return body
}
function interactiveBook({d,t,s,head,rows,best,table,unit,submit,pick,opts,complete,note,draw}){
 const n=s.n||0, cap=d.cap, tighter=d.cap-1, ref=best(rows,tighter), base=best(rows,cap)
 const chapterTitles=[t('Кому потрібне рішення','Who needs the decision'),t('Інструмент відбору','The screening tool'),t('Редакційна вправа','Editorial workshop')]
 s.visited??=[0]
 const navigate=i=>{s.n=i;if(!s.visited.includes(i))s.visited.push(i);draw()}
 let body=head(t('Інтерактивна книга','Interactive book'),t('Переходьте між розділами, збережіть закладку й виправте рекомендацію в інтерактивній редакційній вправі.','Browse the chapters, save a bookmark and repair the recommendation in an embedded editorial exercise.'))
 body+='<nav aria-label="'+t('Зміст книги','Book contents')+'">'+pick('book-chapter',chapterTitles.map((x,i)=>[i,x]),n,k=>navigate(+k))+'</nav>'+
 submit('book-save',t('Поставити закладку','Bookmark this chapter'),()=>{s.bookmark=n;draw(false)},true,'secondary')+
 (Number.isInteger(s.bookmark)?submit('book-return',t('До закладки: ','Go to bookmark: ')+chapterTitles[s.bookmark],()=>navigate(s.bookmark),true,'secondary'):'')
 body+='<article class="sheet"><h3>'+chapterTitles[n]+'</h3>'
 if(n===0)body+='<p>'+t('Редактор курсу прагне високої якості, а адміністратор сервісу задає час відповіді. Напишіть рекомендацію, яку зрозуміють обидва.','The course editor wants high quality; the service administrator sets the response-time cap. Write a recommendation both can understand.')+'</p>'
 if(n===1)body+='<p>'+t('За ліміту ','At a cap of ')+cap+' '+unit+t(' вихідне рішення — ',' the starting decision is ')+base[0]+'.</p>'+table(rows,[base[0]],cap)+'<details><summary>'+t('Довідка: що означає «допустима»?','Reference: what does “feasible” mean?')+'</summary><p>'+t('Затримка не перевищує ліміт. Рівність не є порушенням.','Latency does not exceed the cap. Equality is not a violation.')+'</p></details>'
 if(n===2){
   body+='<p>'+t('Новий ліміт: ','New cap: ')+tighter+' '+unit+'. '+t('Замість старої рекомендації оберіть допустиму модель найвищої якості.','Replace the old recommendation with the highest-quality feasible model.')+'</p>'+table(rows)
   if(!s.solved)body+=pick('book-model',opts(rows),s.choice,k=>{s.choice=k;s.err=false;draw(false)})+
    submit('book-check',t('Перевірити записку','Check the memo'),()=>{s.solved=s.choice===ref[0];s.err=!s.solved;draw()},Boolean(s.choice))
   if(s.err)body+=note(t('Спочатку перевірте новий ліміт кожної моделі; потім порівняйте якість тих, що залишились.','First use the new cap to screen every model. Then compare the quality of the remaining options.'),true)
   if(s.solved)body+=note(t('Виправлена рекомендація: ','Revised recommendation: ')+ref[0]+' · '+ref[2]+'/100, '+ref[1]+' '+unit+'.')
 }
 return body+'</article>'+note(t('Відкрито розділів: ','Chapters opened: ')+s.visited.length+' / 3')+
 (!s.done?submit('book-finish',t('Завершити книгу','Finish the book'),()=>complete(),Boolean(s.solved&&s.visited.length===3)):'')
}
