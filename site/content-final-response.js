// Two response formats: exact free-text terminology and a voluntary questionnaire.
function shortresponse({t,s,head,table,rows,root,submit,complete,draw,note}){
 const title=t('Коротка текстова відповідь','Short typed response')
 const description=t('B і C — дві альтернативи з відомими затримкою та якістю. B не гірша за C за жодним критерієм і краща принаймні за одним. Назвіть це відношення, а не метод вибору.','B and C are two options with known latency and quality. B is no worse than C on either criterion and better on at least one. Name this relationship, not a selection method.')
 const normalize=value=>{
  // Strip accents only from Latin e (café-style spelling in Paréto), never from Ukrainian letters.
  return value.normalize('NFKC').toLowerCase().replace(/é/g,'e')
   .replace(/[‐‑‒–—−]/g,'-').trim().replace(/\s+/g,' ').replace(/\s*-\s*/g,'-')
   .replace(/[.!]$/,'').trim()
 }
 const canonical=t('домінування за Парето','Pareto dominance')
 const answers=new Set(['домінування','домінування за парето','парето-домінування','парето домінування','dominance','pareto dominance','pareto-dominance'])
 const related=new Set(['оптимальність','оптимальність за парето','парето-оптимальність','фронт парето','pareto optimality','pareto-optimality','pareto front','pareto frontier','minimax','максимін'])
 if(s.done)return head(title)+note(t('Зараховано термін: ','Accepted term: ')+canonical+'. '+t('Рівність за одним показником можлива: достатньо строгої переваги за іншим.','One criterion may tie if the other strictly improves.')+' '+t('Це формувальна перевірка без бала.','This is an ungraded formative check.'))
 const feedback={
  empty:t('Введіть один термін.','Enter one term.'),
  related:t('Це інше поняття. Назвіть відношення між двома альтернативами, а не властивість фронту або метод вибору.','That is a different concept. Name the relation between two options, not a property of the frontier or a selection method.'),
  other:t('Потрібен лише ствердний термін, без заперечення або речення. Згадайте відношення «не гірше за всіма, краще хоча б за одним».','Enter the affirmative term alone, not a negation or a sentence. Recall the relation “no worse on all criteria and better on at least one”.')
 }
 return head(title,description)+table(rows.filter(r=>r[0]==='B'||r[0]==='C'))+
  '<label for="typed-response">'+t('Термін','Term')+'</label> <input id="typed-response" type="text" maxlength="70" autocomplete="off" aria-describedby="typed-help" style="max-width:100%">'+
  '<p class="muted" id="typed-help">'+t('Лише термін українською або англійською. Не вводьте особисті відомості.','Term only, in Ukrainian or English. Do not enter personal information.')+'</p>'+
  (s.diagnosis?note(feedback[s.diagnosis],true):'')+
  submit('typed-check',t('Перевірити термін','Check term'),()=>{
   const value=normalize(root.querySelector('#typed-response')?.value??'')
   const result=answers.has(value)?'correct':!value?'empty':related.has(value)?'related':'other'
   // Store only the outcome classification; never include the typed text in LMS state.
   if(result!=='empty')s.first??=result
   if(result==='correct')complete()
   else {s.diagnosis=result;draw(false);root.querySelector('#typed-response')?.focus({preventScroll:true})}
  })
}
function questionnaire({t,s,head,pick,submit,complete,draw,note}){
 const title=t('Добровільна анкета','Optional questionnaire')
 const disclosure=t('Участь добровільна. Можна пропустити будь-яке питання або відмовитися від усіх. Не вводьте особисті відомості. Якщо анкету відкрито як активну спробу в LMS, вибрані відповіді, навіть часткові, можуть зберегтися у вашій спробі ще до завершення. Самостійний HTML і сторінка сайту не записують відповідей у LMS. Анкета не перевіряє знань і не передає бала.',
  'Taking part is optional. Skip any question or decline all. Do not enter personal information. When launched as a writable LMS attempt, selected responses, including partial ones, may be stored in your attempt before you finish. The standalone HTML and website do not write responses to an LMS. This questionnaire does not assess knowledge or send a score.')
 const items=[
  {key:'clarity',prompt:t('Наскільки зрозумілим для вас був приклад?','How clear did you find the example?'),
   values:[['clear',t('Зрозумілим','Clear')],['mixed',t('Частково зрозумілим','Partly clear')],['unclear',t('Незрозумілим','Unclear')]]},
  {key:'preference',prompt:t('Який спосіб подання вам зручніший?','Which presentation format is more convenient for you?'),
   values:[['text',t('Текст','Text')],['video',t('Відео','Video')],['either',t('Обидва однаково','Either')]]}
 ]
 const decline=t('Не бажаю відповідати','Prefer not to answer'),unanswered=t('Залишено без відповіді','Left unanswered')
 s.responses??={}
 if(s.done){return head(title)+note(disclosure)+
  '<dl>'+items.map(({key,prompt,values})=>'<dt>'+prompt+'</dt><dd>'+
   (s.responses[key]==='decline'?decline:values.find(([id])=>id===s.responses[key])?.[1]??unanswered)+'</dd>').join('')+'</dl>'+
  note(t('Анкету завершено без бала.','Questionnaire completed without a score.'))}
 return head(title)+note(disclosure)+items.map(({key,prompt,values},i)=>
  '<fieldset><legend>'+prompt+'</legend>'+pick('survey'+i+'-',values.concat([['decline',decline]]),s.responses[key],k=>{s.responses[key]=k;draw(false)})+
  '<div class="picks">'+submit('survey-skip'+i,t('Пропустити / очистити вибір','Skip / clear answer'),()=>{
    delete s.responses[key];draw(false)
  },key in s.responses,'secondary')+'</div></fieldset>').join('')+
  '<div class="picks">'+submit('survey-finish',t('Завершити з поточним вибором','Finish with current choices'),()=>complete())+
  submit('survey-decline-all',t('Відмовитися від усіх і завершити','Decline all and finish'),()=>{
   s.responses=Object.fromEntries(items.map(({key})=>[key,'decline']));complete()
  },true,'secondary')+'</div>'
}
