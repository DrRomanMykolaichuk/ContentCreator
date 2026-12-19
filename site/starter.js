// Four catalogue starter formats. Each activity is self-contained for offline exports.
function article({t,s,head,note,rows,get,unit,table,submit,pick,draw,complete}){
 const a=get('A'),b=get('B'),c=get('C'),d=get('D')
 const sections=[
  [t('Обмеження — не перевага','A limit is not a preference'),
   t('Жорстке обмеження визначає, що взагалі можна обрати. Якщо межа включна, значення, яке їй дорівнює, допустиме.','A hard limit defines what can be chosen at all. If the limit is inclusive, an equal value is feasible.')],
  [t('Порівнюйте лише потрібні показники','Compare the metrics that matter'),
   t('Кращий бал якості не скасовує перевищення часу. Серед допустимих моделей порівнюйте якість. За однакових балів не оголошуйте одну кращою без додаткового правила.','A higher quality score does not cancel a missed deadline. Rank quality among feasible models. Do not break a quality tie without an additional rule.')],
  [t('Розібраний приклад','Worked example'),
   t('Якщо доступні лише B та C, B швидша й має вищу якість. Це домінування, а не просто наслідок установленої межі.','If only B and C are available, B is both faster and higher quality. That is dominance, not just a consequence of the chosen cap.')]]
 const reading='<article aria-label="'+t('Текст статті','Article text')+'">'+sections.map(([h,p],i)=>'<section><h3>'+h+'</h3><p>'+p+'</p>'+(i===2?table([b,c]):'')+'</section>').join('')+'</article>'
 if(s.done)return head(t('Статтю опрацьовано','Article reviewed'))+reading+note(t('Спочатку допустимість, потім якість. Це самоперевірка без бала.','Check feasibility first, then quality. This is an ungraded self-check.'))
 const cap=Math.min(a[1],b[1]-1), answer=[a,b,d].filter(r=>r[1]<=cap).sort((x,y)=>y[2]-x[2])[0]?.[0]
 return head(t('Як читати обмеження','How to read constraints'),t('Коротка стаття з одним прикладом і застосуванням на новій парі.','A short article with a worked example and one application on a new pair.'))+
 reading+(s.ready?'<h3>'+t('Застосуйте правило','Apply the rule')+'</h3><p>'+t('Межа затримки — ','The latency cap is ')+cap+' '+unit+'.</p>'+table([a,b,d])+
 pick('apply',[[a[0],a[0]],[b[0],b[0]],[d[0],d[0]]],s.last,k=>{s.last=k;if(k===answer)complete();else draw(false)})+
 (s.last?note(t('Спершу відкиньте значення, що перевищують межу.','First exclude values above the cap.'),true):''):
 submit('read',t('Перейти до застосування','Try an application'),()=>{s.ready=true;draw()}))
}

function pipeline({t,s,d,head,note,table,rows,get,esc,pick,submit,draw,complete}){
 const phases=[t('Вхідні дані','Input data'),t('Фільтр допустимості','Feasibility filter'),t('Порівняння якості','Quality comparison'),t('Рекомендація','Recommendation')]
 const caps=[d.cap,d.cap-1]
 const nodes='<ol class="decision-flow" aria-label="'+t('Чотири етапи рішення','Four decision stages')+'">'+phases.map((x,i)=>'<li><b>'+(i+1)+'</b><span>'+esc(x)+'</span></li>').join('')+'</ol>'
 if(s.done)return head(t('Схема комплектна','Diagram complete'))+nodes+
 note(t('Зміна часової межі діє на другому етапі. Дані якості не змінюються.','The changed time cap acts at stage two. Quality data does not change.'))
 return head(t('Від вимог до рішення','From requirements to a decision'),t('Структурна схема відокремлює дані, правила і результат.','The structural diagram separates data, rules and outcome.'))+nodes+
 '<p>'+t('Ліміт затримки змінився з ','The latency cap changed from ')+caps[0]+t(' до ',' to ')+caps[1]+'. '+t('На якому етапі застосувати нову межу?','Where should the new cap be applied?')+'</p>'+
 pick('stage',phases.map((x,i)=>[i,x]),s.last,k=>{s.last=k;s.bad=false;draw(false)})+
 submit('inspect',t('Перевірити етап','Check stage'),()=>{if(s.last==='1')complete();else{s.bad=true;draw(false)}},Boolean(s.last))+
 (s.bad?note(t('Нове обмеження змінює набір допустимих варіантів, а не числа в таблиці.','The new cap changes the feasible set, not the data values.'),true):'')
}

function single({t,s,d,head,note,table,get,unit,pick,submit,best,draw,complete}){
 const eligible=[get('B'),get('C'),get('D'),get('E')]
 const cap=d.cap,answer=best(eligible,cap)?.[0]
 if(s.done){
  const first=get(s.initial),right=get(answer)
  const verdict=s.initial===answer?t('Ваша відповідь правильна.','Your answer is correct.'):
   first[1]>cap?t('Ваш варіант перевищує ліміт.','Your option misses the deadline.'):
   t('Ваш варіант допустимий, але має нижчий бал якості.','Your option is eligible but scores lower on quality.')
  return head(t('Розбір єдиної відповіді','Single-answer review'))+table(eligible,[answer])+
   note(verdict+' '+t('Ключ: ','Key: ')+answer+' · '+right[1]+' '+unit+' · '+right[2]+'/100. '+t('Рівність із межею допустима.','Equality at the cap is allowed.'))
 }
 return head(t('Одне запитання, одна відповідь','One question, one answer'),t('Оберіть найвищу якість за затримки до ','Choose the highest quality within ')+cap+' '+unit+'.')+
 table(eligible)+pick('choice',eligible.map(r=>[r[0],r[0]]),s.selected,k=>{s.selected=k;draw(false)})+
 submit('submit',t('Подати відповідь','Submit response'),()=>{s.initial=s.selected;complete()},Boolean(s.selected))
}

function scenario({t,s,d,head,note,table,rows,get,unit,pick,submit,best,draw,complete}){
 const cap=d.cap-1, answer=best(rows,cap)?.[0], naive=get('D')
 const reasons=[
   [0,t('Змінена межа визначає допустимість; далі порівнюємо якість.','The changed cap defines feasibility; then compare quality.')],
   [1,t('Найшвидша модель завжди найкраща.','The fastest model must be best.')],
   [2,t('Для більшої якості ліміт можна ігнорувати.','Higher quality overrides the cap.')]]
 const brief=t('Онлайн-консультація затримується. Замовник затвердив включну межу ','An online consultation is lagging. The client set an inclusive cap of ')+cap+' '+unit+t(' і хоче найвищу допустиму якість. Колега рекомендує D.',' and wants maximum eligible quality. A colleague recommends D.')
 if(s.done)return head(t('Рекомендація замовнику','Recommendation to the client'),brief)+
 table(rows,[answer])+note(t('Модель ','Model ')+answer+t(' має найвищу якість серед допустимих. D має затримку ',' has the highest feasible quality. D takes ')+naive[1]+' '+unit+' > '+cap+' '+unit+'.')
 let msg=''
 if(s.bad==='model')msg=t('Перевірте допустимість і максимальну якість серед тих, хто пройшов фільтр.','Check feasibility, then the highest quality among options passing the filter.')
 if(s.bad==='reason')msg=t('Посилайтеся на вимогу замовника, перш ніж порівнювати бали.','Justify the choice from the client constraint before ranking scores.')
 return head(t('Ситуаційна задача','Situational case'),brief)+table(rows)+
 '<fieldset><legend>'+t('Ваше рішення','Your decision')+'</legend>'+pick('model',rows.map(r=>[r[0],r[0]]),s.choice,k=>{s.choice=k;draw(false)})+'</fieldset>'+
 '<fieldset><legend>'+t('Ваш аргумент','Your rationale')+'</legend>'+pick('reason',reasons,s.reason,k=>{s.reason=k;draw(false)})+'</fieldset>'+
 submit('send',t('Подати рекомендацію','Submit recommendation'),()=>{
  s.first??=[s.choice,s.reason];s.bad=s.choice!==answer?'model':s.reason!=='0'?'reason':'';
  if(s.bad)draw(false);else complete()
 },Boolean(s.choice&&s.reason))+(msg?note(msg,true):'')
}
