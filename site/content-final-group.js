// Group formats are offline preparation and explicit handoffs, not collaboration servers.
// Each exported controller must be self-contained; helpers are scoped to that controller.
function discussionpoll({d,t,s,head,rows,table,unit,submit,pick,opts,note,draw,input,save,esc,complete,root,action,btn}){
 const ready=keys=>keys.every(k=>String(s[k]||'').trim()!=='')
 const section=(label,inner)=>'<section class="sheet"><h3>'+label+'</h3>'+inner+'</section>'
 const choose=(id,label,items,value,change)=>'<div role="group" aria-label="'+esc(label)+'"><p><strong>'+label+'</strong></p>'+pick(id,items,value,change)+'</div>'
 const area=(key,label)=>'<label for="group-'+key+'">'+label+'<textarea id="group-'+key+'" data-group-field="'+key+'" maxlength="180" rows="3" style="max-width:100%">'+esc(s[key]||'')+'</textarea></label>'
 const handoff=(text,card,limit)=>section(t('Справжня групова фаза поза пакетом','Real group phase outside the package'),
 '<p>'+text+'</p><p>'+t('Пишіть лише про вигадані дані: не вводьте імен чи інших персональних відомостей. Нижче можна скопіювати готову картку; автономна сторінка не зберігає її після закриття.','Use fictional data only: do not enter names or personal details. Copy the ready card below; the standalone page will not retain it after closing.')+'</p>'+
 (card?'<label for="group-card">'+t('Картка для ручного перенесення (без оцінки)','Card to copy manually (ungraded)')+'<textarea id="group-card" rows="5" readonly style="max-width:100%">'+esc(card.join('\n'))+'</textarea></label>':'')+'<p class="muted">'+limit+' '+t('«Завершено» означає лише готову особисту картку.','“Completed” means only that the individual card is ready.')+'</p>')
 let gate=null
 const finish=(id,label,fn,keys)=>{
  gate={id,keys}
  action(id,()=>{if(ready(keys)&&!s.done)fn()})
  return btn(id,label,'primary',ready(keys)?'':'disabled')
 }
 if(!s.done)input(el=>{
  const k=el.dataset.groupField
  if(!gate||!gate.keys.includes(k))return
  s[k]=el.value.slice(0,180);save()
  const end=root.querySelector('[data-do="'+gate.id+'"]')
  if(end)end.disabled=!ready(gate.keys)
 })
 const title=t('Дискусія з голосуванням','Discussion with polling')
 const phase=t('Фасилітатор збирає перший голос у закритому опитуванні LMS або на папері. Після двох аргументів організуйте друге голосування з тими самими варіантами. Порівняйте лише зведений розподіл і пояснення змін або сталих позицій.','The facilitator collects the first vote in a closed LMS poll or on paper. Hear two arguments, then run a second poll with the same options. Compare only aggregate distributions and reasons for changed or unchanged positions.')
 let h=note(t('Працюйте лише з вигаданими даними. У LMS вибір і чернетка можуть зберігатися в стані спроби до завершення.', 'Use fictional data only. In an LMS, selections and drafts may be saved with your attempt before completion.'))+head(title,t('Чи варто залишати чинний ліміт часу для моделі, якщо наша мета — якісна перевірка робіт?','Should the grading service keep its current response-time cap when quality is important?'))+
 '<p>'+t('Чинний ліміт: ','Current cap: ')+d.cap+' '+unit+'.</p>'+table(rows)
 const options=[['keep',t('Залишити ліміт','Keep the cap')],['raise',t('Запропонувати перегляд ліміту','Propose a cap review')],['evidence',t('Спершу зібрати більше даних','Collect more evidence first')]]
 const name=k=>options.find(x=>x[0]===k)?.[1]||'—'
 if(!s.first)return h+handoff(phase,null,t('Пакет не збирає чужих голосів.','The package does not collect other votes.'))+choose('vote-one',t('Позиція до обговорення','Position before discussion'),options,s.vote,k=>{s.vote=k;draw(false)})+
 submit('poll-first',t('Зафіксувати першу позицію','Record first position'),()=>{s.first=s.vote;s.n=1;draw()},!!s.vote)
 h+=note(t('Ваша перша позиція: ','Your first position: ')+name(s.first))
 h+=section(t('Друга позиція: після обговорення або розбору двох вигаданих аргументів','Second position: after a discussion or a reading of two fictional arguments'),
 '<ul><li>'+t('Аргумент 1: модель D вкладається в чинний ліміт, тому його не варто змінювати без даних про потреби користувачів.','Argument 1: D meets the cap, so do not change it without evidence about user needs.')+'</li><li>'+t('Аргумент 2: E має вищу якість, але перевищує ліміт; перевірте, чи вартує приріст якості додаткового очікування.','Argument 2: E has higher quality but exceeds the cap; test whether the improvement justifies added waiting.')+'</li></ul>')
 if(!s.done) h+=choose('vote-two',t('Ваша друга позиція','Your second position'),options,s.second,k=>{s.second=k;draw(false)})+
 area('reason',t('Назвіть аргумент або число, яке змінило чи підкріпило вашу позицію.','Name an argument or value that changed or strengthened your position.'))+
 finish('poll-finish',t('Підготувати картку позицій','Prepare positions card'),()=>{s.n=2;complete()},['second','reason'])
 return h+handoff(phase,s.done?[title,name(s.first)+' → '+name(s.second),s.reason]:null,
 t('Пакет не збирає і не перевіряє чужих голосів, участі в дискусії чи підсумку групи.','The package does not collect or verify anyone else’s vote, discussion participation, or group totals.'))
}
function peerreview({d,t,s,head,rows,table,unit,submit,pick,note,draw,input,save,esc,complete,root,action,btn}){
 const ready=keys=>keys.every(k=>String(s[k]||'').trim()!=='')
 const section=(label,inner)=>'<section class="sheet"><h3>'+label+'</h3>'+inner+'</section>'
 const choose=(id,label,items,value,change)=>'<div role="group" aria-label="'+esc(label)+'"><p><strong>'+label+'</strong></p>'+pick(id,items,value,change)+'</div>'
 const area=(key,label)=>'<label for="group-'+key+'">'+label+'<textarea id="group-'+key+'" data-group-field="'+key+'" maxlength="180" rows="3" style="max-width:100%">'+esc(s[key]||'')+'</textarea></label>'
 const handoff=(text,card,limit)=>section(t('Справжня групова фаза поза пакетом','Real group phase outside the package'),
 '<p>'+text+'</p><p>'+t('Пишіть лише про вигадані дані: не вводьте імен чи інших персональних відомостей. Нижче можна скопіювати готову картку; автономна сторінка не зберігає її після закриття.','Use fictional data only: do not enter names or personal details. Copy the ready card below; the standalone page will not retain it after closing.')+'</p>'+
 (card?'<label for="group-card">'+t('Картка для ручного перенесення (без оцінки)','Card to copy manually (ungraded)')+'<textarea id="group-card" rows="5" readonly style="max-width:100%">'+esc(card.join('\n'))+'</textarea></label>':'')+'<p class="muted">'+limit+' '+t('«Завершено» означає лише готову особисту картку.','“Completed” means only that the individual card is ready.')+'</p>')
 let gate=null
 const finish=(id,label,fn,keys)=>{
  gate={id,keys}
  action(id,()=>{if(ready(keys)&&!s.done)fn()})
  return btn(id,label,'primary',ready(keys)?'':'disabled')
 }
 if(!s.done)input(el=>{
  const k=el.dataset.groupField
  if(!gate||!gate.keys.includes(k))return
  s[k]=el.value.slice(0,180);save()
  const end=root.querySelector('[data-do="'+gate.id+'"]')
  if(end)end.disabled=!ready(gate.keys)
 })
 const title=t('Форма взаємного рецензування','Peer-review worksheet')
 const phase=t('Фасилітатор розподіляє синтетичні або знеособлені звіти в закритій групі. Кожен рецензент повертає одне зауваження з доказом; автор відповідає, що виправив або чому відхилив. Фасилітатор перевіряє пару «рецензія → відповідь», а не факт натискання кнопки.','The facilitator assigns synthetic or de-identified reports in a closed group. Each reviewer returns one evidence-based comment; the author explains what was changed or why they declined. The facilitator checks the review → response pair, not a button click.')
 let h=note(t('Працюйте лише з вигаданими даними. У LMS вибір і чернетка можуть зберігатися в стані спроби до завершення.', 'Use fictional data only. In an LMS, selections and drafts may be saved with your attempt before completion.'))+head(title,t('Калібруйте рубрику на вигаданому міні-звіті, потім підготуйте картку для обміну.','Calibrate a rubric on a fictional mini-report, then prepare a card for exchange.'))+
 table(rows)+'<blockquote>'+t('«Рекомендую E: її якість найвища. Ліміт — ','“I recommend E: it has the highest quality. The cap is ')+d.cap+' '+unit+t('.»','.”')+'</blockquote>'
 const opts=[['yes',t('Виконано','Met')],['no',t('Не виконано','Not met')]]
 if(!s.checked){
  h+=choose('review-claim',t('Бал якості підтверджує твердження, що E має найвищу якість?','Do the quality scores support the claim that E has the highest quality?'),opts,s.claim,k=>{s.claim=k;s.err=false;draw(false)})+
  choose('review-cap',t('Запропонована модель укладається в ліміт?','Does the recommended model meet the cap?'),opts,s.capCheck,k=>{s.capCheck=k;s.err=false;draw(false)})+
  submit('review-check',t('Звірити калібрування','Check calibration'),()=>{s.checked=s.claim==='yes'&&s.capCheck==='no';s.err=!s.checked;if(s.checked)s.n=1;draw()},ready(['claim','capCheck']))
  if(s.err)h+=note(t('Перевірте два твердження окремо: максимум якості й допустимість за часом.','Check the two claims separately: highest quality and time feasibility.'),true)
 }else{
  h+=note(t('Ключ: E має найвищий бал, але перевищує ліміт; D є допустимою альтернативою найвищої якості.','Key: E has the highest score but exceeds the cap; D is the highest-quality feasible alternative.'))
  if(!s.done)h+=area('comment',t('Рецензія: недолік, свідчення і конкретна порада автору.','Review: issue, evidence and one specific suggestion to the author.'))+
   area('revision',t('Пробна відповідь автора: яке речення ви замінили б і на яке?','Practice author response: which sentence would you replace, and with what?'))+
   finish('review-finish',t('Підготувати картку рецензії','Prepare review card'),()=>{s.n=2;complete()},['comment','revision'])
 }
 return h+handoff(phase,s.done?[title,t('Рецензія: ','Review: ')+s.comment,t('Пробна відповідь автора: ','Practice author response: ')+s.revision]:null,
 t('Пакет звіряє лише закриті пункти калібрування. Він не призначає робіт, не перевіряє текст рецензії й не засвідчує справжню відповідь автора.','The package checks only closed calibration items. It does not assign work, evaluate review prose, or verify an actual author response.'))
}
function teamcase({d,t,s,head,rows,table,unit,submit,pick,note,draw,input,save,esc,complete,root,action,btn}){
 const ready=keys=>keys.every(k=>String(s[k]||'').trim()!=='')
 const section=(label,inner)=>'<section class="sheet"><h3>'+label+'</h3>'+inner+'</section>'
 const choose=(id,label,items,value,change)=>'<div role="group" aria-label="'+esc(label)+'"><p><strong>'+label+'</strong></p>'+pick(id,items,value,change)+'</div>'
 const area=(key,label)=>'<label for="group-'+key+'">'+label+'<textarea id="group-'+key+'" data-group-field="'+key+'" maxlength="180" rows="3" style="max-width:100%">'+esc(s[key]||'')+'</textarea></label>'
 const handoff=(text,card,limit)=>section(t('Справжня групова фаза поза пакетом','Real group phase outside the package'),
 '<p>'+text+'</p><p>'+t('Пишіть лише про вигадані дані: не вводьте імен чи інших персональних відомостей. Нижче можна скопіювати готову картку; автономна сторінка не зберігає її після закриття.','Use fictional data only: do not enter names or personal details. Copy the ready card below; the standalone page will not retain it after closing.')+'</p>'+
 (card?'<label for="group-card">'+t('Картка для ручного перенесення (без оцінки)','Card to copy manually (ungraded)')+'<textarea id="group-card" rows="5" readonly style="max-width:100%">'+esc(card.join('\n'))+'</textarea></label>':'')+'<p class="muted">'+limit+' '+t('«Завершено» означає лише готову особисту картку.','“Completed” means only that the individual card is ready.')+'</p>')
 let gate=null
 const finish=(id,label,fn,keys)=>{
  gate={id,keys}
  action(id,()=>{if(ready(keys)&&!s.done)fn()})
  return btn(id,label,'primary',ready(keys)?'':'disabled')
 }
 if(!s.done)input(el=>{
  const k=el.dataset.groupField
  if(!gate||!gate.keys.includes(k))return
  s[k]=el.value.slice(0,180);save()
  const end=root.querySelector('[data-do="'+gate.id+'"]')
  if(end)end.disabled=!ready(gate.keys)
 })
 const title=t('Командний кейс','Team case')
 const roles=[['quality',t('Методист','Teaching lead'),t('Вимога: найвищий бал якості серед допустимих. Обґрунтуйте виграш якості відносно A.','Requirement: choose the highest quality among feasible models. Quantify the quality gain over A.')],['capacity',t('Інженер сервісу','Service engineer'),t('Жорсткий ліміт: ','Hard cap: ')+d.cap+' '+unit+t('. Рівність допустима. Перевірте запас часу.','. Equality is feasible. Check the latency margin.')],['risk',t('Аналітик ризиків','Risk analyst'),t('Якщо ліміт знизиться до ','If the cap drops to ')+(d.cap-1)+' '+unit+t(', потрібна запасна модель. Поясніть умову перемикання.',', provide a fallback. Explain what triggers a switch.')]]
 const phase=t('Фасилітатор розподіляє три ролі, просить кожну окремо назвати свою вимогу, потім дає команді узгодити модель, запасний варіант і відкритий ризик. Передайте спільне рішення й три короткі внески за ролями, без імен у навчальній картці.','The facilitator assigns the three roles; each states a requirement before the team negotiates a recommendation, fallback and open risk. Submit the joint decision plus three short contributions labelled by role, without names in the activity card.')
 let h=note(t('Працюйте лише з вигаданими даними. У LMS вибір і чернетка можуть зберігатися в стані спроби до завершення.', 'Use fictional data only. In an LMS, selections and drafts may be saved with your attempt before completion.'))+head(title,t('Команда обирає модель для синтетичного сервісу. В офлайн-версії ви готуєте лише один рольовий внесок.','A team chooses a model for a synthetic service. In this offline version you prepare a single role contribution.'))+table(rows)
 if(!s.role)h+=choose('case-role',t('Обрати роль для особистої підготовки','Choose a preparation role'),roles.map(([k,v])=>[k,v]),s.role,k=>{s.role=k;s.n=1;draw()})
 else{
  const sel=roles.find(x=>x[0]===s.role)
  h+=section(t('Ваша картка: ','Your card: ')+sel[1],'<p>'+sel[2]+'</p>')
  h+='<details><summary>'+t('Дві інші ролі для самостійної репетиції','Two other roles for solo rehearsal')+'</summary><ul>'+roles.filter(x=>x!==sel).map(x=>'<li><strong>'+x[1]+':</strong> '+x[2]+'</li>').join('')+'</ul></details>'
  if(!s.done)h+=area('evidence',t('Внесок вашої ролі: число або перевірне правило.','Role contribution: a value or verifiable rule.'))+
   area('proposal',t('Пропозиція для команди: рішення, умова або ризик.','Proposal for the team: a decision, condition or risk.'))+
   finish('case-finish',t('Підготувати рольову картку','Prepare role card'),()=>{s.n=2;complete()},['evidence','proposal'])
 }
 return h+handoff(phase,s.done?[title,roles.find(x=>x[0]===s.role)[1],s.evidence,s.proposal]:null,
 t('Пакет не засвідчує обмін ролями, узгоджене рішення чи внески інших людей. У ньому немає групового бала.','The package does not verify role exchange, consensus or other participants’ contributions. It assigns no group score.'))
}
function knowledgegroup({d,t,s,head,rows,table,unit,submit,pick,note,draw,input,save,esc,complete,root,action,btn}){
 const ready=keys=>keys.every(k=>String(s[k]||'').trim()!=='')
 const section=(label,inner)=>'<section class="sheet"><h3>'+label+'</h3>'+inner+'</section>'
 const choose=(id,label,items,value,change)=>'<div role="group" aria-label="'+esc(label)+'"><p><strong>'+label+'</strong></p>'+pick(id,items,value,change)+'</div>'
 const area=(key,label)=>'<label for="group-'+key+'">'+label+'<textarea id="group-'+key+'" data-group-field="'+key+'" maxlength="180" rows="3" style="max-width:100%">'+esc(s[key]||'')+'</textarea></label>'
 const handoff=(text,card,limit)=>section(t('Справжня групова фаза поза пакетом','Real group phase outside the package'),
 '<p>'+text+'</p><p>'+t('Пишіть лише про вигадані дані: не вводьте імен чи інших персональних відомостей. Нижче можна скопіювати готову картку; автономна сторінка не зберігає її після закриття.','Use fictional data only: do not enter names or personal details. Copy the ready card below; the standalone page will not retain it after closing.')+'</p>'+
 (card?'<label for="group-card">'+t('Картка для ручного перенесення (без оцінки)','Card to copy manually (ungraded)')+'<textarea id="group-card" rows="5" readonly style="max-width:100%">'+esc(card.join('\n'))+'</textarea></label>':'')+'<p class="muted">'+limit+' '+t('«Завершено» означає лише готову особисту картку.','“Completed” means only that the individual card is ready.')+'</p>')
 let gate=null
 const finish=(id,label,fn,keys)=>{
  gate={id,keys}
  action(id,()=>{if(ready(keys)&&!s.done)fn()})
  return btn(id,label,'primary',ready(keys)?'':'disabled')
 }
 if(!s.done)input(el=>{
  const k=el.dataset.groupField
  if(!gate||!gate.keys.includes(k))return
  s[k]=el.value.slice(0,180);save()
  const end=root.querySelector('[data-do="'+gate.id+'"]')
  if(end)end.disabled=!ready(gate.keys)
 })
 const title=t('Колективна карта знань','Collective knowledge map')
 const phase=t('У спільному редакторі або на папері фасилітатор відкриває v0. Автор за роллю пропонує ребро; інша роль перевіряє його на таблиці, редактор ухвалює або відхиляє з причиною. Здайте v1, журнал «було → стало» і результат перевірки за нової межі.','In a shared editor or on paper the facilitator opens v0. A proposer submits an edge; another role checks the table evidence; an editor accepts or rejects it with a reason. Submit v1, a before → after change log and a test result under the new cap.')
 const options=[['feasible',t('Ліміт → фільтрує → допустимі моделі','Cap → filters → feasible models')],['wrong',t('Якість → скасовує → ліміт','Quality → overrides → cap')]]
 let h=note(t('Працюйте лише з вигаданими даними. У LMS вибір і чернетка можуть зберігатися в стані спроби до завершення.', 'Use fictional data only. In an LMS, selections and drafts may be saved with your attempt before completion.'))+head(title,t('Запропонуйте ребро до спільної карти й перевірте його на новому ліміті.','Propose an edge for a shared map and check it under a changed cap.'))+
 section(t('Вихідна карта v0','Baseline map v0'),'<p>'+t('Допустимі моделі → ранжуються за → якістю. Бракує зв’язку, який визначає їхню допустимість.','Feasible models → are ranked by → quality. The map is missing the relation that defines eligibility.')+'</p>')+
 '<p>'+t('Нова межа для перевірки: ','New cap for the check: ')+(d.cap-1)+' '+unit+'.</p>'+table(rows)
 if(!s.checked){
  h+=choose('map-edge',t('Нове ребро','New edge'),options,s.edge,k=>{s.edge=k;s.err=false;draw(false)})+
   choose('map-evidence',t('Який рядок показує, що стара найкраща допустима модель тепер поза лімітом?','Which row shows the old best feasible model is now beyond the cap?'),rows.map(r=>[r[0],r[0]]),s.row,k=>{s.row=k;s.err=false;draw(false)})+
   submit('map-check',t('Звірити ребро й доказ','Check edge and evidence'),()=>{s.checked=s.edge==='feasible'&&s.row==='D';s.err=!s.checked;if(s.checked)s.n=1;draw()},ready(['edge','row']))
  if(s.err)h+=note(t('Якість не скасовує обмеження. Порівняйте затримку D з новою межею.','Quality cannot override the constraint. Compare D’s latency with the new cap.'),true)
 }else{
  h+=note(options[0][1]+'. '+t('D була на попередній межі й тепер не проходить; B стає найкращою допустимою.','D sat exactly on the old cap and now fails it; B becomes the best feasible model.'))
  if(!s.done)h+=area('log',t('Запишіть зміну для журналу: яку умову додано й який наслідок?','Draft a change log: which rule was added, and what did it change?'))+
   finish('map-finish',t('Підготувати пропозицію ребра','Prepare edge proposal'),()=>{s.n=2;complete()},['log'])
 }
 return h+handoff(phase,s.done?[title,t('Локальна пропозиція до v0: ','Local proposal against v0: ')+options[0][1],t('Перевірка: ','Check: ')+s.row,s.log]:null,
 t('Це одна локальна пропозиція, не спільна версія v1. Пакет не синхронізує редактор, не відстежує чужі правки й не перевіряє їх приймання.','This is one local proposal, not a shared v1. The package does not sync the editor, track others’ edits or verify acceptance.'))
}
