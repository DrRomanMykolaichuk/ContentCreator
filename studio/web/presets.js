// Format codes select editable compositions. The player dispatches on block types only.
const formats={
 ...researchFormats,
 B1:'lesson transfer',B2:'terms match',B3:'check single',B4:'steps check',B5:'article steps terms multi',
 V1:'bars article',V2:'flow spot',V3:'table single',V4:'timeline reflect',
 M1:'slides',M2:'audio single',M3:'video multi',M4:'motion single',
 P1:'article predict article2 multi',P2:'predict reveal single',P3:'slides predict slides2 multi',P4:'pause',P5:'article single article2 numeric',
 A1:'hotspots single',A2:'explore numeric',A3:'chart single',A4:'graph order',A5:'map multi',A6:'tour short',
 R1:'single',R2:'numeric',R3:'multi',R4:'short',Q1:'single multi',Q2:'exam1 exam2 exam3 exam4',Q3:'survey',Q4:'adaptive numeric',
 W1:'order',W2:'match',W3:'gap',W4:'spot',
 T1:'step1 step2',T2:'calc1 calc2',T3:'interface step2',T4:'code',T5:'lab',
 D1:'scenario reflect',D2:'branch single',D3:'budget',D4:'dialogue scenario',
 E1:'slider reflect',E2:'predictLab slider labnotes',E3:'queue reflectQueue',E4:'chance reflectChance',
 F1:'memory',F2:'mission1 mission2',F3:'puzzle',F4:'game',
 K1:'explain',K2:'links',K3:'project',K4:'before reveal after',
 G1:'vote discussion vote2',G2:'review response',G3:'roles agreement',G4:'links revisions'
}
const kindNames={
 ...Object.fromEntries(Object.entries(researchFormats).map(([code,type])=>[type,library.items.find(x=>x.code===code).names])),
 lab:['Редактор і симуляція MCP','Code editor and MCP simulation'],
 text:['Текст','Text'],list:['Картки','Cards'],check:['Контрольний список','Checklist'],terms:['Глосарій','Glossary'],
 table:['Таблиця','Table'],explore:['Пошук і сортування','Search and sort'],bars:['Діаграма','Bar chart'],chart:['Вибір на діаграмі','Chart selection'],
 flow:['Схема','Diagram'],timeline:['Події','Timeline'],slides:['Слайди','Slides'],motion:['Анімація','Animation'],
 predict:['Прогноз і розбір','Prediction and reveal'],reflect:['Власна відповідь','Reflection'],form:['Робочий аркуш','Worksheet'],
 single:['Одна відповідь','Single choice'],multi:['Кілька відповідей','Multiple choice'],numeric:['Число','Number'],short:['Короткий текст','Short answer'],
 order:['Послідовність','Sequence'],match:['Пари','Matching'],gap:['Пропуски','Fill gaps'],branch:['Сценарій із наслідками','Branching case'],
 gate:['Крок із перевіркою','Mastery checkpoint'],memory:['Гра на пошук пар','Memory game'],links:['Зв’язки понять','Concept links'],
 slider:['Зміна порога','Adjust a threshold'],budget:['Розподіл ресурсу','Budget allocation'],queue:['Динаміка черги','Queue simulation'],
 chance:['Випадкові події','Random events'],graph:['Граф передумов','Prerequisite graph'],map:['Карта з шарами','Layered map'],tour:['Огляд 360°','360° view'],
 hotspots:['Активні точки','Hotspots'],audio:['Аудіо','Audio'],video:['Відео','Video'],pause:['Відео із запитанням','Video checkpoint'],
 survey:['Опитування','Survey'],code:['Код з фрагментів','Code fragments'],interface:['Панель керування','Control panel']
}
const gradeTypes=['single','multi','numeric','short','order','match','gap','links','code','chart','pause']
const demoRows='A | 120 | 75\nB | 180 | 84\nC | 240 | 80\nD | 300 | 92\nE | 420 | 96'
function starters(lang){
 const en=lang==='en',t=(u,e)=>en?e:u
 const b=(type,title,body,more={})=>({type,title,body,...more})
 const read=(k,title,body,rows)=>b(k,title,body,{rows})
 const x=t('Дані умовні. Допустимі моделі мають якість від 84 балів і час до 300 мс включно. Оберіть найвищу якість.','Synthetic data. Eligible models score at least 84 and take at most 300 ms. Maximise the score.')
 const data=t('Модель · час у мс · якість','Model · time in ms · score')+'\nA · 120 · 75     B · 180 · 84     C · 240 · 80\nD · 300 · 92     E · 420 · 96'
 const ctx=x+'\n\n'+data
 const why=t('B і D проходять обидва пороги. D має 92 бали проти 84 у B. Для E потрібно 420 мс.','B and D meet both constraints. D scores 92 versus 84 for B. E takes 420 ms.')
 const q=(title,body,options,key,feedback,kind='single')=>b(kind,title,body,{options,key,feedback})
 const ask=t('Яка модель переможе?','Which model wins?')
 const pick=q(ask,ctx,'B\nD\nE','2',why)
 const multi=q(t('Які моделі допустимі?','Which models qualify?'),ctx,'A\nB\nC\nD\nE','2,4',why,'multi')
 const quantity=(title,body,key,unit,feedback)=>b('numeric',title,body,{key,unit,tolerance:'0',feedback})
 const num=quantity(t('Який приріст якості?','How much does the score increase?'),data+'\n'+t('Знайдіть різницю D − B в балах.','Calculate D minus B in points.'),'8',t('балів','points'),'92 − 84 = 8')
 const steps=t('Випишіть обмеження\nВідкиньте недопустимі моделі\nВиберіть найкращу серед решти\nЗвірте рішення з порогами','List constraints\nDiscard ineligible models\nChoose the best remaining model\nVerify the decision against the thresholds')
 const items=t('Ліміт | Найбільший дозволений час\nПоріг | Найменша потрібна якість\nОптимум | Найкращий допустимий результат','Time cap | Maximum permitted time\nScore floor | Minimum required quality\nOptimum | Best eligible result')
 const head=t('Модель | Час, мс | Якість','Model | Time, ms | Score')
 const chart=t('Якість моделі','Model quality'), barData='A | 75\nB | 84\nC | 80\nD | 92\nE | 96'
 const task=t('Спочатку перевірте обмеження','Check the constraints first')
 const tip=t('За 299 мс доступна лише B з якістю від 84. За 300 мс доступною стає і D, що дає ще 8 балів.','At 299 ms only B meets the score floor of 84. At 300 ms D also qualifies and adds 8 points.')
 const form=(title,body,rows)=>read('form',title,body,rows)
 const reflect=(title,body,feedback)=>b('reflect',title,body,{feedback})
 const t299=t('Залиште поріг якості 84 та скоротіть час до 299 мс. Хто переможе?','Keep the score floor at 84 and cut the time cap to 299 ms. Who wins?')
 const testData=t('Умовні сервіси · час у мс · якість','Synthetic services · time in ms · score')+'\nK · 160 · 82\nL · 190 · 86\nM · 250 · 93\nN · 290 · 98'
 const testRule=t('Потрібно щонайменше 86 балів за час до 250 мс включно. Оберіть найвищу допустиму якість.','Require at least 86 points in at most 250 ms. Choose the highest eligible score.')
 const testWhy=t('L і M проходять пороги. M має 93 бали проти 86 у L.','L and M qualify. M scores 93 compared with 86 for L.')
 const first=q(t('Крок 1 · Відбір','Step 1 · Eligibility'),ctx+'\n'+t('Оберіть повну множину допустимих моделей.','Choose the complete eligible set.'),'B\nB, D\nB, D, E','2',why,'gate')
 const second={...pick,type:'gate',title:t('Крок 2 · Остаточне рішення','Step 2 · Final decision')}
 const transcript=t('Потрібна якість не нижче вісімдесяти чотирьох балів. Спочатку відкиньмо моделі, які перевищують ліміт часу.\nЗа ліміту двісті дев’яносто дев’ять мілісекунд перемагає модель B. Модель D потребує триста мілісекунд, тож вона недопустима.\nЗа ліміту триста мілісекунд модель D стає допустимою і перемагає з дев’яноста двома балами. Змінився лише ліміт часу.','We need quality of at least eighty-four. At either deadline, first exclude models that take too long.\nAt two hundred ninety-nine milliseconds, model B wins. D takes three hundred milliseconds, so it is not eligible.\nAt three hundred milliseconds, D becomes eligible and wins with ninety-two points. Only the time cap changed.')
 const media=(k)=>b(k,t('Одна мілісекунда','One millisecond'),t('Перегляньте матеріал або прочитайте стенограму.','Use the media or follow its transcript.'),{media:library.media[k][+en],transcript,times:'0\n9\n18'})
 const notes=t('Поріг | 84 бали\nЛіміт | 300 мс\nРішення | D, 92 бали','Score floor | 84 points\nTime limit | 300 ms\nDecision | D, 92 points')
 const points=t('20 | 28 | B | 180 мс, 84 бали\n55 | 64 | D | 300 мс, 92 бали\n83 | 24 | E | 420 мс, 96 балів','20 | 28 | B | 180 ms, 84 points\n55 | 64 | D | 300 ms, 92 points\n83 | 24 | E | 420 ms, 96 points')
 const budget=b('budget',t('Бюджет двох підрозділів','Two teams, one budget'),t('Дайте кожному підрозділу по одній моделі. Повторення дозволені. Максимізуйте суму балів у межах спільного бюджету.','Assign one model to each team. Repeats are allowed. Maximise the combined score within budget.'),{limit:'5',rows:'A | 1 | 75\nB | 2 | 84\nD | 4 | 92'})
 const rationale=t('Яку умову слід уточнити?','Which constraint needs clarification?')
 const dialogue=b('branch',rationale,t('Замовник хоче найкращу якість. Почніть з одного запитання. Оцініть наступне рішення.','A client wants the best score. Start with one question, then decide.'),{rows:t('Який ліміт часу? | 299 мс за якості від 84. Кого вибрати? | B | 420 мс потрібні E, а D вимагає 300 мс.\nЯкий мінімум якості? | 90 балів за 300 мс. Кого вибрати? | D | У B лише 84 бали.','What is the deadline? | 299 ms with a floor of 84. Which model? | B | E takes 420 and D takes 300 ms.\nWhat score is needed? | 90 points within 300 ms. Which model? | D | B scores only 84.'),choices:'B\nD\nE'})
 const nodeData=t('Поріг | визначає | Допуск\nДопуск | обмежує | Вибір\nЯкість | ранжує | Альтернативи','Floor | determines | Eligibility\nEligibility | constrains | Choice\nQuality | ranks | Alternatives')
 const sort=b('order',t('Відновіть послідовність','Reconstruct the sequence'),t('Почніть з умов і завершіть незалежною перевіркою рішення.','Start with the constraints and end by checking your decision.'),{rows:steps,feedback:t('Спершу фільтруємо, далі порівнюємо.','Filter first, then compare.')})
 const slide=read('slides',task,t('Простежте логіку вибору.','Follow the decision.'),notes)
 const intro=b('text',t('Вибір за двома критеріями','Two-criterion decision'),ctx)
 const branch={...dialogue,title:t('Умови змінюються','Changing conditions'),body:data+'\n'+t('Оберіть контракт. Потім уточніть рішення.','Choose a contract. Then revise the choice.'),rows:t('Швидкий | До 200 мс, якість від 84. | B | B потребує 180 мс.\nЗбалансований | До 300 мс, якість від 90. | D | D має 92 бали.\nТочний | До 450 мс, якість від 95. | E | E має 96 балів.','Fast | At most 200 ms, at least 84. | B | B takes 180 ms.\nBalanced | At most 300 ms, at least 90. | D | D scores 92.\nAccurate | At most 450 ms, at least 95. | E | E scores 96.')}
 const vote=b('survey',t('Вибір до обговорення','Vote before discussion'),data+'\n'+t('Яку модель ви б рекомендували? Запишіть вибір окремо для обговорення.','Which model would you recommend? Record your vote separately for discussion.'),{options:'B\nD\nE'})
 return {
 ...researchStarters(lang),
 lab:b('lab',t('Зареєструйте третій інструмент','Register the third tool'),
 t('Заповніть пропуски в обгортці для наявної функції. Порівняйте середні прирости синтетичних груп в обох напрямках і перевірте відмову.',
 'Fill the gaps in the wrapper for an existing function. Compare the two synthetic groups in both directions and test a repeated group.'),{
  tool:'compare_groups',schemaName:'GroupComparison',catalog:'get_group_data\ncalculate_learning_gain',
  starter:"from schemas import ___\n\n@___\ndef compare_groups(group_a: ___, group_b: ___) -> ___:\n    \"\"\"___\"\"\"\n    try:\n        return functions.___(___, ___)\n    except ValueError as error:\n        raise ToolError(str(error)) from None",
  rows:'A | 22.0\nB | 7.8',unit:t('бала','score points'),
  feedback:t('Порядок аргументів визначає знак різниці. Перевірте, чи опис вказує на віднімання другої групи від першої.','Argument order sets the sign. Check that your docstring says first minus second.')} ),
 lesson:b('text',t('Коли швидкості недостатньо','When speed alone is not enough'),ctx+'\n\n'+t('1. Перевірте час. Модель E дає 96 балів, однак 420 мс перевищують ліміт.\n\n2. Перевірте якість. Найшвидша модель A вкладається в ліміт часу, однак її 75 балів нижчі за поріг. C також не проходить.\n\n3. Порівняйте тих, хто залишився. У B є 84 бали, у D — 92. Рівність ліміту допускається, тому D перемагає.','1. Check time. Model E scores 96 but its 420 ms exceeds the cap.\n\n2. Check quality. The fastest model A meets the time constraint, yet scores only 75. C falls short too.\n\n3. Compare the remaining options. B scores 84 and D scores 92. The cap is inclusive, so D wins.')),
 transfer:q(t('Новий контракт','A new contract'),data+'\n'+t('Потрібно щонайменше 90 балів за час до 250 мс включно. Що запропонуєте?','The new contract requires at least 90 points in at most 250 ms. What would you recommend?'),t('B\nD\nЖодна модель','B\nD\nNo eligible model'),'3',t('A, B і C встигають, але мають менше 90 балів. D і E перевищують 250 мс. Варто переглянути умови.','A, B and C meet the deadline but score below 90. D and E take over 250 ms. Revisit the constraints.')),
 article:intro,article2:b('text',t('На межі','At the boundary'),tip),reveal:b('text',task,why+'\n'+tip),
 terms:read('terms',t('Мова рішення','Decision vocabulary'),t('Знайдіть термін і зіставте його з прикладом.','Find a term and relate it to the case.'),items),
 check:read('check',t('Пам’ятка перед рішенням','Decision checklist'),x,steps),
 steps:read('list',task,ctx,steps),flow:read('flow',task,ctx,steps),
 table:read('table',t('Порівняйте показники','Compare performance'),x,head+'\n'+demoRows),
 explore:read('explore',t('Знайдіть B і D','Find B and D'),t('Відфільтруйте та відсортуйте рядки за якістю. Яка різниця між B і D?','Filter and sort by score. How far apart are B and D?'),head+'\n'+demoRows),
 timeline:read('timeline',t('Зміна вимог','Changes to requirements'),t('Зіставте ліміт і рішення для кожної події.','Compare each cap with the decision.'),t('09:00 | 299 мс, рішення B\n10:30 | 300 мс, рішення D\n14:00 | 420 мс, рішення E','09:00 | 299 ms, choose B\n10:30 | 300 ms, choose D\n14:00 | 420 ms, choose E')),
 bars:read('bars',chart,t('Шкала якості у балах. Перевіряйте також час виконання.','Scores in points. Also check response times.'),barData),
 chart:b('chart',chart,t('Оберіть стовпчик, який відповідає 92 балам.','Choose the bar worth 92 points.'),{rows:barData,key:'4',feedback:t('D має 92 бали.','D scores 92 points.')}),
 slides:slide,slides2:read('slides',t('Дві межі','Two thresholds'),data,t('299 мс | B має 84 бали.\n300 мс | D має 92 бали.','299 ms | B scores 84.\n300 ms | D scores 92.')),
 motion:{...slide,type:'motion'},audio:media('audio'),video:media('video'),
 pause:{...media('video'),type:'pause',question:t('Хто переможе за 300 мс?','Who wins at 300 ms?'),body:data,options:'B\nD\nE',key:'2',feedback:tip,at:'17.7'},
 single:pick, multi, numeric:num,
 exam1:q(t('Відбір сервісу','Service selection'),testData+'\n'+testRule,'K\nL\nM\nN','3',testWhy),
 exam2:quantity(t('Резерв часу','Time margin'),testData+'\n'+t('Скільки мілісекунд залишається в L до ліміту 250 мс?','How many milliseconds does L have to spare under a 250 ms limit?'),'60',t('мс','ms'),'250 − 190 = 60'),
 exam4:q(t('Коли рішення немає?','When is no option feasible?'),testData+'\n'+t('За ліміту 250 мс збільште мінімум якості до 95. Який сервіс допустимий?','At a cap of 250 ms, raise the quality floor to 95. Which service qualifies?'),t('M\nN\nЖоден','M\nN\nNone'),'3',t('Лише N має 95 або більше, проте потребує 290 мс.','Only N scores at least 95, but needs 290 ms.')),
 exam3:q(t('Зміна умови','Changed constraint'),testData+'\n'+t('Мінімум якості 86. Ліміт часу 249 мс. Хто дає найвищу допустиму якість?','The floor is 86 and the cap is 249 ms. Which service achieves the highest eligible score?'),'K\nL\nM\nN','2',t('M потребує 250 мс, а K має лише 82 бали. N теж не вкладається в час.','M needs 250 ms and K scores only 82. N also misses the deadline.')),
 short:b('short',t('Резервний вибір','Fallback choice'),t299+'\n'+data,{rows:t('B\nМодель B','B\nModel B'),feedback:tip}),
 predict:b('predict',t('Що змінить 1 мс?','What difference can 1 ms make?'),ctx+'\n'+t299,{feedback:tip}),
 reflect:reflect(t('Поясніть рішення','Explain your choice'),ctx,t('Перевірте обидві межі та назвіть відхилену альтернативу.','Check both limits and name a rejected alternative.')+' '+why),
 spot:q(t('Знайдіть першу помилку','Find the first error'),ctx,t('1. Ліміт включає 300 мс.\n2. E проходить за часом.\n3. Обираю E для роботи.','1. The deadline includes 300 ms.\n2. E meets the deadline.\n3. I select E for deployment.'),'2',t('Другий крок хибний. E потребує 420 мс. Третій крок є наслідком.','Step two is wrong. E needs 420 ms. Step three follows from that mistake.')),
 order:sort,match:read('match',t('Зіставте терміни','Match terms'),t('Виберіть визначення для кожного поняття.','Choose a definition for each term.'),items),
 gap:read('gap',t('Заповніть пропуски','Fill the gaps'),data,t('За 299 мс та якості від 84 перемагає ___ | B | A | D\nЗа 300 мс та якості від 84 перемагає ___ | D | B | E','For 299 ms and at least 84, the winner is ___ | B | A | D\nFor 300 ms and at least 84, the winner is ___ | D | B | E')),
 scenario:{...pick,title:t('Рекомендація для замовника','Client recommendation'),body:t('Клієнт очікує відповідь до 300 мс включно. Яку модель рекомендуєте?','Your client expects a reply in at most 300 ms. Which model would you recommend?')+'\n'+ctx},
 branch,dialogue:{...dialogue,body:dialogue.body+'\n'+data},adaptive:{...branch,title:t('Діагностика та уточнення','Diagnosis and follow-up'),body:ctx+'\n'+t('Оберіть модель. Далі перевірте ще одну умову.','Choose a model, then check a new condition.'),rows:t('B | Допустима, але чи є краща за 300 мс? | D | D має 92 бали.\nD | Правильно. А за 299 мс? | B | D більше не проходить.\nE | Забагато часу. Яка найкраща за 300 мс? | D | E потребує 420 мс.','B | Eligible, but is there a better one at 300 ms? | D | D scores 92.\nD | Correct. What about 299 ms? | B | D no longer qualifies.\nE | Too slow. Which is best at 300 ms? | D | E takes 420 ms.')},
 step1:first,step2:second,calc1:quantity(t('Різниця в часі','Time difference'),data+'\n'+t('На скільки мс D повільніша за B?','How many ms slower is D than B?'),'120',t('мс','ms'),'300 − 180 = 120'),calc2:num,
 mission1:{...first,title:t('Місія 1 · Відкрийте доступ','Mission 1 · Unlock access')},mission2:{...second,title:t('Місія 2 · Виберіть переможця','Mission 2 · Pick the winner'),body:data+'\n'+t('Використайте множину з попередньої місії. Максимізуйте якість.','Use the eligible set from mission one. Maximise quality.')},

 memory:read('memory',t('Знайдіть пари','Find pairs'),t('Зіставте моделі із затримками.','Match models to latencies.'),'A | 120\nB | 180\nD | 300\nE | 420'),
 puzzle:{...sort,title:t('Логічна головоломка','Logic puzzle'),body:t('Вибір іде після відбору. Відбір іде після задання межі. Відновіть порядок трьох карток.','Choice comes after filtering. Filtering comes after setting the cap. Order the three cards.'),rows:t('Задати межу\nВідфільтрувати\nОбрати','Set cap\nFilter\nChoose')},
 links:read('links',t('Зв’язки між поняттями','Concept relationships'),t('Завершіть спрямовані зв’язки, обравши кінцеві вузли.','Complete each directed relationship by selecting its target.'),nodeData),
 graph:read('graph',t('Що потрібно знати раніше?','What must be known first?'),t('Вибирайте вершини, починаючи з тих, які не мають передумов.','Choose nodes starting with those without prerequisites.'),t('Ліміт | -\nЯкість | -\nВідбір | 1,2\nВибір | 3','Time cap | -\nQuality | -\nFiltering | 1,2\nChoice | 3')),
 hotspots:b('hotspots',t('Умовна схема стендів','Lab stations'),t('Вивчіть характеристики трьох стендів. Координати умовні.','Explore three stations. Positions are illustrative.'),{image:'',rows:points}),
 map:b('map',t('План лабораторії','Lab layout'),t('Перемикайте шари й відкрийте всі об’єкти.','Switch layers and visit all locations.'),{image:'',rows:points.split('\n').map((x,i)=>x+' | '+(i===2?t('Резерв','Reserve'):t('Основний','Main'))).join('\n')}),
 tour:b('tour',t('Огляд лабораторії','Explore the lab'),t('Поверніться до кожного стенда й порівняйте моделі.','Turn to each station and compare the models.'),{image:'',rows:points.split('\n').map((x,i)=>(i*120)+' | '+x.split(' | ').slice(2).join(' | ')).join('\n')}),
 budget,game:{...budget,type:'budget',title:t('Два ходи й один бюджет','Two moves, one budget'),limit:'6',body:t('За два ходи придбайте рівно дві моделі з максимальною сумою балів. Кошти спільні, повторення дозволені.','Buy exactly two models in two moves to maximise total score. Both moves share the budget. Repeats are allowed.')},
 slider:b('slider',t('Змініть межу часу','Vary the time limit'),t('Виконайте дві проби з різними межами. Як зміниться максимум якості?','Run two trials with different caps. How does the best score change?'),{rows:demoRows,unit:t('мс','ms'),floor:'84',start:'299'}),
 predictLab:b('predict',t('Запишіть гіпотезу','Record a hypothesis'),data+'\n'+t('Як зміниться вибір після збільшення ліміту з 299 до 300 мс?','What happens when the time limit rises from 299 to 300 ms?'),{feedback:t('Залиште мінімальну якість 84 незмінною для обох проб.','Keep the minimum quality fixed at 84 for both trials.')}),
 labnotes:form(t('Протокол експерименту','Trial report'),t('Зіставте проби. Запишіть числа й межу застосування висновку.','Compare the trials. Record the numbers and the limits of the conclusion.'),t('Контрольована змінна\nПерша проба\nДруга проба\nВисновок','Control variable\nFirst trial\nSecond trial\nConclusion')),
 chance:b('chance',t('Ризик затримки','Risk of a delay'),t('Порівняйте дві випадкові серії з теоретичною частотою перевищення ліміту.','Compare two random samples with the theoretical probability of a delay.'),{prob:'25',trials:'40'}),
 reflectChance:reflect(t('Частота та ймовірність','Frequency and probability'),t('Чому результати можуть відрізнятися?','Why might the two results differ?'),t('Частота залежить від вибірки. Параметр моделі в обох серіях сталий.','Frequency varies from sample to sample. The model parameter is fixed.')),
 queue:b('queue',t('Черга запитів','Request queue'),t('Змініть потужність і простежте залишок після кожного кроку.','Change capacity and inspect the remaining queue after each step.'),{initial:'4',incoming:'7',limit:'12'}),
 reflectQueue:reflect(t('Стабільність','Stability'),t('Коли черга зменшується?','When does the queue shrink?'),t('Черга зменшується, коли обсяг обслуговування перевищує надходження й був ненульовий залишок.','When the queue is nonempty and capacity exceeds arrivals.')),
 code:b('code',t('Складіть програму','Assemble the program'),t('Відновіть три рядки Python. Вхідні трійки мають порядок назва, час, якість. Код перевіряється як послідовність без виконання.','Reassemble the three Python lines. Input triples contain name, latency, score. The order is checked without running code.'),{rows:'ok = [r for r in rows if r[1] <= 300 and r[2] >= 84]\nwinner = max(ok, key=lambda r: r[2])\nprint(winner[0])',feedback:t('Для даних A–E з прикладу результат D. Вибір потребує попереднього відбору.','For example rows A–E the output is D. Select only after filtering.')}),
 interface:read('interface',t('Налаштування сервісу','Configure the service'),t('Встановіть ліміт 300 мс і поріг 84. Застосуйте налаштування.','Set the cap to 300 ms and the floor to 84. Apply the configuration.'),t('Ліміт | 300 | 299 | 500\nПоріг | 84 | 75 | 96','Time cap | 300 | 299 | 500\nFloor | 84 | 75 | 96')),
 survey:b('survey',t('Ваша думка','Your opinion'),t('Яка частина вибору була найскладнішою?','Which aspect did you find most challenging?'),{options:t('Межа часу\nЯкість\nПеревірка рішення','Deadline\nScore\nChecking the decision')}),
 vote,vote2:{...vote,title:t('Голосування після дискусії','Vote after discussion')},
 discussion:reflect(t('Порівняйте позиції','Compare viewpoints'),t('Обміняйтеся аргументами з колегою поза сторінкою. Запишіть сильний аргумент на користь альтернативи.','Discuss with a peer outside this page. Record a strong argument for an alternative.'),t('Зафіксуйте зміну критеріїв до другого голосування.','Record any change in criteria before the second vote.')),
 explain:reflect(t('Обґрунтуйте вибір','Justify your choice'),ctx,t('Звірте три ознаки — поріг часу, мінімум якості, максимум серед допустимих.','Check all three points — time, minimum score, and best eligible option.')+' '+why),
 before:reflect(t('Перша позиція','First position'),ctx,t('Збережіть початковий аргумент для порівняння.','Keep the initial argument for comparison.')),
 after:form(t('Що змінилося?','What changed?'),tip,t('Що змусило переглянути рішення?\nЯку перевірку додасте наступного разу?','Which evidence changed your decision?\nWhat will you check next time?')),
 project:form(t('План перевірки сервісу','Service validation plan'),ctx,t('Результат проєкту\nПлан роботи\nВимірюваний критерій приймання\nПриклад граничного тесту','Deliverable\nWork plan\nMeasurable acceptance criterion\nBoundary test')),
 review:form(t('Рецензія','Peer review'),ctx+'\n'+t('Колега пропонує E. Надайте анонімізований відгук.','A peer recommends E. Write feedback without names.'),t('Яку вимогу порушено?\nЯке свідчення це доводить?\nЩо змінити?','Which rule is broken?\nWhat evidence supports this?\nWhat should change?')),
 response:reflect(t('Відповідь автору','Reply to the author'),t('Поділіться нотатками поза сторінкою. Яку зміну погоджено?','Share notes outside this page. Which revision was agreed?'),why),
 roles:read('list',t('Команда вибору','Decision team'),ctx,t('Інженер перевіряє час\nАналітик звіряє якість\nРецензент шукає контрприклад','Engineer checks time\nAnalyst verifies quality\nReviewer looks for a counterexample')),
 agreement:form(t('Командний протокол','Team record'),t('Обговоріть вибір разом. Внесіть рішення без персональних даних.','Discuss together. Record the decision without personal details.'),t('Аргументи ролей\nСпільне рішення\nНезгода і спосіб перевірки','Role arguments\nShared decision\nDisagreement and verification')),
 revisions:form(t('Спільна редакція карти','Joint map review'),t('Обміняйтеся версіями за межами сторінки. Визначте одну зміну у зв’язках.','Exchange versions outside this page. Agree on a change to one relationship.'),t('Початковий зв’язок\nЗапропонований зв’язок\nПідстава й погоджена версія','Original edge\nProposed edge\nReason and agreed version'))
 }
}
function original(code,lang){
 if(code==='T5')return {schema:'cc.lesson/1',lang,code,name:library.items.find(x=>x.code===code).names[+(lang==='en')],
 title:lang==='uk'?'Від Python до інструмента MCP':'From Python to an MCP tool',
 audience:lang==='uk'?'Дослідники й викладачі':'Researchers and educators',minutes:4,
 goal:lang==='uk'?'Зареєструйте функцію порівняння й перевірте три виклики у симуляції.':'Register a comparison function and verify three simulated calls.',mode:'practice',pass:100,blocks:[starters(lang).lab]}
 const item=library.items.find(x=>x.code===code),l=+(lang==='en'),sample=starters(lang)
 if(Object.hasOwn(researchFormats,code)){
   const b=sample[researchFormats[code]],[titles,goals]=researchOutcomes[code]
   return {schema:'cc.lesson/1',lang,code,name:item.names[l],title:titles[l],minutes:item.minutes,
    audience:l?'First-time researchers':'Дослідники-початківці',goal:goals[l],mode:'practice',pass:75,blocks:[b]}
 }
 return {schema:'cc.lesson/1',lang,code,name:item.names[l],title:l?'Choosing an AI model':'Вибір моделі ШІ',audience:l?'IT master’s students':'Магістри ІТ',minutes:item.minutes,
 goal:l?'Justify a choice using score and response time.':'Обґрунтувати вибір за якістю і часом відповіді.',mode:code==='Q2'?'score':'practice',pass:code==='Q2'?100:80,
 blocks:formats[code].split(' ').map(k=>structuredClone(sample[k]))}
}
function examples(lang){let byType={};for(const b of Object.values(starters(lang)))byType[b.type]??=b;return byType}

