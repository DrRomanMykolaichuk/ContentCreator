// These functions are self-contained for the standalone and SCORM exporters.
function matchingPairsGame({t,s,head,submit,draw,complete,note,root}){
 const pairs=[
  [t('Жорстка межа','Hard constraint'),t('Рядок повільніший за встановлений ліміт.','A row is slower than the stated cap.'),[
   t('Вища якість не робить цей рядок допустимим.','Higher quality cannot make this row feasible.'),
   t('Висока якість скасовує ліміт.','High quality overrides the cap.')]],
  [t('Рівність на межі','Equality at the boundary'),t('Затримка рівно дорівнює максимуму.','Latency is exactly the allowed maximum.'),[
   t('За правилом ≤ межа включена.','The ≤ rule includes equality.'),
   t('Максимум завжди означає строго менше.','A maximum always means strictly less.')]],
  [t('Ранжування допустимих','Ranking feasible options'),t('Обидва рядки допустимі; потрібна найбільша якість.','Both rows are feasible; highest quality is the goal.'),[
   t('Після відбору порівнюємо бали якості.','After screening, compare the quality scores.'),
   t('Після відбору завжди обираємо найшвидший рядок.','After screening, always choose the fastest row.')]],
  [t('Немає допустимих','No feasible option'),t('Кожен рядок перевищує ліміт.','Every row exceeds the cap.'),[
   t('Повідомляємо про відсутність рішення за чинної межі.','Report that there is no feasible option under this cap.'),
   t('Мовчки послаблюємо вимогу і називаємо переможця.','Quietly relax the cap and announce a winner.')]]
 ]
 const seed=((s.seed??17)+(s.seed==null?(s.attempt||0):0))>>>0
 if(!s.deck){
  let n=(seed^0x9e3779b9)>>>0
  s.deck=Array.from({length:8},(_,i)=>i)
  for(let i=7;i>0;i--){n=(Math.imul(n,1664525)+1013904223)>>>0;const j=(n>>>12)%(i+1);[s.deck[i],s.deck[j]]=[s.deck[j],s.deck[i]]}
 }
 s.open??=[];s.matched??=[];s.tries??=0
 const [a,b]=s.open, full=s.open.length===2
 const potential=full&&a%4===b%4
 const found=potential?pairs[a%4]:null
 const labels={mismatch:t('Ці картки не утворюють пару. Пригадайте, яка з них описує правило, а яка ситуацію.','These cards do not match. Recall which describes a rule and which describes a situation.'),
 reasoning:t('Картки підходять, але пояснення не випливає з правила. Прочитайте обидва варіанти й спробуйте ще раз.','The cards fit, but that reason contradicts the rule. Read both options and try again.'),
 match:t('Пару зафіксовано: ','Pair secured: ')}
 const focus=id=>root.querySelector('[data-do="'+id+'"]')?.focus({preventScroll:true})
 const grid='<section class="sheet"><p>'+t('Пари: ','Pairs: ')+s.matched.length+'/4 · '+t('Відкрито двокарткових спроб: ','Two-card attempts: ')+s.tries+' · '+t('Розклад: ','Layout: ')+seed+'</p><div class="choices" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,9rem),1fr));gap:.55rem">'+s.deck.map((card,i)=>{
  const known=s.matched.includes(card%4), active=s.open.includes(card), visible=known||active
  const role=card<4?t('Правило: ','Rule: '):t('Ситуація: ','Situation: ')
  const label=(i+1)+'. '+(visible?role+pairs[card%4][card<4?0:1]+(known?t(' ✓ Знайдено',' ✓ Matched'):''):t('Закрита картка','Hidden card'))
  return submit('pair-card'+i,label,()=>{s.open.push(card);s.signal='';if(s.open.length===2){s.tries++;if(s.open[0]%4!==s.open[1]%4)s.signal='mismatch'}draw(false);if(s.open.length===2)focus(s.open[0]%4===s.open[1]%4?'pair-reason0':'pair-hide')},!full&&!visible,'secondary')
 }).join('')+'</div></section>'
 const prompt=found?'<section class="sheet"><h3>'+t('Чому це пара?','Why do these cards match?')+'</h3>'+[0,1].map(i=>{
  const candidate=(seed+a)%2?1-i:i
  return submit('pair-reason'+i,found[2][candidate],()=>{
   if(candidate!==0){s.signal='reasoning';draw(false);return}
   s.matched.push(a%4);s.last=a%4;s.signal='match';s.open=[];draw(false)
  },true,'secondary')
 }).join('')+'</section>':full?submit('pair-hide',t('Закрити обидві картки','Turn both cards back over'),()=>{s.open=[];s.signal='';draw(false)}):''
 return head(t('Гра «Знайди пару»','Matching-pairs game'),t('Відкрийте по дві картки. Поєднайте правило із ситуацією і поясніть зв’язок, щоб пара залишилася відкритою. Час не обмежений; кількість спроб не є оцінкою.','Turn over two cards at a time. Pair a rule with a situation and explain the connection to keep them face up. There is no time limit, and the attempt count is not a grade.'))+
 grid+(s.signal?note(labels[s.signal]+(s.signal==='match'?pairs[s.last][2][0]:''),s.signal!=='match'):'')+prompt+
 (!s.done&&s.matched.length===4?submit('pair-finish',t('Підсумувати гру','Finish the game'),()=>complete()):'')
}
function logicPuzzle({t,s,head,submit,draw,complete,note,input,root,save}){
 const acts=[
  ['B',t('Базовий замір','Baseline measurement')],
  ['R',t('Повтор після навантаження','Repeat under load')],
  ['C',t('Калібрування шкали якості','Quality-scale calibration')]
 ]
 const order=s.order??(s.order=['','',''])
 const hints=[
  [t('Повтор має бути одразу після базового заміру.','The repeat is immediately after the baseline.'),t('Перевірте сусідство і напрям: між базовим заміром і повтором не може бути третьої дії.','Check both adjacency and direction: no third action can separate the baseline and repeat.')],
  [t('Калібрування не може бути першим.','Calibration cannot be first.'),t('Якщо зв’язка «база → повтор» стоїть на 2–3, калібрування опиняється першим. Перевірте інше місце зв’язки.','If the baseline → repeat block occupies slots 2–3, calibration ends up first. Try the other location for the block.')]
 ]
 const slot=(val,i)=>'<label style="display:block;margin:.65rem 0">'+t('Позиція ','Slot ')+(i+1)+' <select id="logic-slot'+i+'" data-puzzle-slot="'+i+'" '+(s.done?'disabled':'')+'><option value="">'+t('Оберіть дію','Choose an action')+'</option>'+acts.map(([key,name])=>'<option value="'+key+'" '+(key===val?'selected':'')+'>'+name+'</option>').join('')+'</select></label>'
 input(el=>{
  if(el.dataset.puzzleSlot===undefined||s.done)return
  order[+el.dataset.puzzleSlot]=el.value;s.feedback=null
  root.querySelector('[data-puzzle-feedback]').textContent=''
  save()
 })
 const check=()=>{
  if(order.some(x=>!x)||new Set(order).size!==3){s.feedback='incomplete';draw(false);return}
  const pass=[order.indexOf('R')===order.indexOf('B')+1,order[0]!=='C']
  s.feedback=pass
  if(pass.every(Boolean)){complete();return}
  draw(false)
 }
 const reply=s.feedback==='incomplete'?note(t('Використайте кожну з трьох дій рівно один раз.','Use each of the three actions exactly once.'),true):
 Array.isArray(s.feedback)?'<ul>'+hints.map(([clue,help],i)=>'<li><strong>'+(s.feedback[i]?t('Виконано: ','Satisfied: '):t('Порушено: ','Not satisfied: '))+'</strong>'+clue+(s.feedback[i]?'':' '+help)+'</li>').join('')+'</ul>':''
 return head(t('Логічна головоломка: три дії','Logic puzzle: three actions'),t('У тренувальному аудиті моделі є три реєстраційні дії й лише один розклад, що виконує обидві умови. Розташовуйте дії за підказками, а не за здогадом про реальний процес.','A fictional model audit has three logged actions and exactly one order that meets both clues. Use the clues rather than assumptions about real auditing.'))+
 '<section class="sheet"><h3>'+t('Умови журналу','Log clues')+'</h3><ol>'+hints.map(([clue])=>'<li>'+clue+'</li>').join('')+'</ol>'+order.map(slot).join('')+'</section>'+
 (!s.done?submit('logic-check',t('Звірити з умовами','Check against clues'),check):'<p>'+t('Єдиність: зв’язка може зайняти 1–2 або 2–3. Другий варіант суперечить забороні починати з калібрування. Бал не нараховано.','Uniqueness: the block can occupy slots 1–2 or 2–3. The second would put calibration first. No grade is assigned.')+'</p>')+
 '<div data-puzzle-feedback role="status">'+reply+'</div>'
}
function projectWorkTemplate({d,t,s,head,submit,draw,complete,note,input,root,esc,table,save}){
 const prompts=[
  ['goal',t('Мета та межі','Goal and scope'),t('Хто приймає рішення, який результат потрібен і яку межу не можна порушити?','Who decides, what outcome is needed, and which limit is non-negotiable?')],
  ['evidence',t('Дані, метод і доказ','Data, method and evidence'),t('Що виміряєте, з чим порівняєте і який артефакт залишиться?','What will you measure, what will you compare it with, and what evidence will remain?')],
  ['criteria',t('Критерій приймання','Acceptance criterion'),t('Дайте поріг або перевірне правило та дію, якщо вимогу не виконано.','Give a threshold or checkable rule and a response if it is missed.')],
  ['handoff',t('Етапи й відповідальність','Milestones and responsibility'),t('Назвіть проміжний результат, відповідальну роль та наступну перевірку.','Name a milestone, an accountable role and the next review.')]
 ]
 const example=[
 t('Керівник сервісу обирає модель; максимум '+d.cap+' мс. Мета: найвища якість серед допустимих.','The service lead chooses a model; '+d.cap+' ms maximum. Goal: highest feasible quality.'),
 t('Таблиця CSV з незалежними вимірами затримки й якості для A–E; контроль — поточна модель.','CSV with independent latency and quality measurements for A–E; compare against the current model.'),
 t('Затримка ≤ '+d.cap+' мс. Порушення відхиляємо; за зменшення межі повторюємо відбір.','Latency ≤ '+d.cap+' ms. Reject violations; repeat screening under a tighter cap.'),
 t('Аналітик готує CSV; рецензент відтворює відбір; керівник затверджує лише після звірки.','Analyst prepares CSV; reviewer reproduces screening; lead approves only after reconciliation.')
 ]
 const values=s.project??(s.project={})
 const ready=()=>prompts.every(([key])=>Boolean(values[key]?.trim()))
 const worksheet=()=>{
  const title=t('План проєктної роботи · вибір моделі','Project plan · model selection')
  const line=String.fromCharCode(10), data='# '+title+line+line+t('Шаблон на синтетичному прикладі. Автоматичної оцінки немає.','Synthetic planning worksheet. No automated grade.')+line+line+
   prompts.map(([k,name])=>'## '+name+line+line+(values[k]?.trim()||t('[Заповніть]','[Fill in]'))).join(line+line)+line
  const link=document.createElement('a'), url=URL.createObjectURL(new Blob([data],{type:'text/markdown;charset=utf-8'}))
  link.href=url;link.download='model-selection-project-plan.'+t('uk','en')+'.md';document.body.append(link);link.click();link.remove()
  setTimeout(()=>URL.revokeObjectURL(url),1200)
 }
 input(el=>{
  const k=el.dataset.projectField
  if(!k||s.done||!prompts.some(a=>a[0]===k))return
  values[k]=el.value.slice(0,180);s.feedback=false
  root.querySelector('[data-plan-feedback]').textContent=''
  save()
 })
 return head(t('Шаблон проєктної роботи','Project work template'),t('Складіть план невеликого пілота на синтетичних даних. Можна редагувати всі поля, завантажувати чернетку й самостійно вирішувати, коли вона готова до людського перегляду. Не вводьте персональні дані. У LMS чернетка може зберігатися у вашій спробі ще до завершення.','Plan a small pilot using synthetic data. Edit every field, download a draft, and decide when it is ready for human review. Do not enter personal data. In an LMS, unfinished drafts may be saved with your attempt.'))+
 '<details><summary>'+t('Вихідні числа й приклад формулювань','Reference numbers and example wording')+'</summary>'+table()+'<ul>'+example.map(x=>'<li>'+x+'</li>').join('')+'</ul></details>'+
 '<section class="sheet">'+prompts.map(([k,name,hint])=>'<label for="project-'+k+'"><strong>'+name+'</strong></label><p class="muted" id="project-'+k+'-hint">'+hint+'</p><textarea id="project-'+k+'" data-project-field="'+k+'" aria-describedby="project-'+k+'-hint" rows="3" maxlength="180" style="display:block;width:100%;max-width:100%;margin-bottom:.85rem" '+(s.done?'readonly':'')+'>'+esc(values[k]||'')+'</textarea>').join('')+'</section>'+
 '<ul><li>'+t('Критерій містить перевірне правило, а не лише намір.','The criterion specifies a checkable rule, not just an intention.')+'</li><li>'+t('У доказу є формат і роль, яка його звірить.','The evidence has a format and an accountable reviewer.')+'</li></ul>'+
 submit('project-export',t('Завантажити план .md','Download plan .md'),worksheet,true,'secondary')+
 (!s.done?submit('project-finish',t('Позначити готовим до перегляду','Mark ready for review'),()=>{if(ready()){s.feedback=false;complete();return}s.feedback=true;draw(false)}):'')+
 '<div data-plan-feedback role="status">'+(s.feedback?note(t('Перед переглядом заповніть усі чотири поля. Це перевірка комплектності, а не якості.','Fill all four fields before review. This checks completeness, not quality.'),true):s.done?note(t('Позначено для людського перегляду. Це не оцінювання.','Marked for human review. This is not a grade.')):'')+'</div>'
}
