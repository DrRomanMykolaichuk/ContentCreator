// Source analysis and evidence-based lesson assembly. Never interpret source as HTML.
const draftText=lang=>(uk,en)=>lang==='uk'?uk:en
function workshopText(lang){
 return draftText(lang)(
'# Як функція Python стає інструментом MCP\n\nВикладач хоче отримувати кількість записів у невеликій навчальній вибірці. Агенту потрібні опис доступного інструмента, вхідні дані та результат виконання.\n\nФункція Python — виконує обчислення для переданих аргументів.\nДекоратор @mcp.tool() — реєструє функцію як інструмент у сервері FastMCP.\nСервер MCP — надає інструмент і виконує запит на його виклик.\nКлієнт MCP — запитує перелік інструментів і надсилає запити на виклик серверу.\n\n1. Напишіть функцію count_rows(values), що повертає len(values).\n2. Перевірте її локально на трьох записах і порожньому списку.\n3. Створіть екземпляр FastMCP і додайте @mcp.tool() над визначенням функції.\n4. Запустіть сервер і під’єднайте клієнт.\n5. Запитайте tools/list і перевірте назву та вхідну схему count_rows.\n6. Викличте count_rows через tools/call зі списком із трьох записів і звірте результат із локальною перевіркою.\n\nСитуація | Функція правильно рахує рядки, але після запуску сервера її немає в переліку. Яку зміну в коді перевірите першою? | Наявність @mcp.tool() над функцією | Кількість записів у тестовому списку | Формулювання остаточної відповіді агента | Локальне обчислення вже перевірене. Для появи функції в переліку FastMCP потрібна її реєстрація.\n\nДжерело | https://modelcontextprotocol.io/docs/develop/build-server\nДжерело | https://modelcontextprotocol.io/specification/2025-06-18/server/tools',
'# From a Python function to an MCP tool\n\nAn instructor wants to count records in a small training data set. An agent needs a tool description, input data and an execution result.\n\nPython function — computes a result from the supplied arguments.\n@mcp.tool() decorator — registers a function as a tool on a FastMCP server.\nMCP server — exposes the tool and handles tool calls.\nMCP client — requests the tool list and sends tool calls to the server.\n\n1. Write count_rows(values) to return len(values).\n2. Test the function locally with three records and an empty list.\n3. Create a FastMCP instance and add @mcp.tool() above the function definition.\n4. Start the server and connect a client.\n5. Request tools/list and verify the name and input schema of count_rows.\n6. Invoke count_rows through tools/call with three records and compare the result to the local test.\n\nCase | The function counts rows correctly but is absent from the running server’s tool list. Which code change should you check first? | The @mcp.tool() registration above the function | The number of records in the test input | The wording of the agent’s final answer | The local computation already works. FastMCP needs the function to be registered before it appears in the tool list.\n\nSource | https://modelcontextprotocol.io/docs/develop/build-server\nSource | https://modelcontextprotocol.io/specification/2025-06-18/server/tools')
}
const ccWords=s=>s.match(/[\p{L}][\p{L}\p{M}\p{N}_’'\-]*/gu)||[]
const ccStop=new Set(('після перед який кожен яких через серед коли якщо можна тоді може потрібно тому також цього лише саме мають однак вони того така таким потім щоб після будь перш далі which when must from then your that this more into before after than only other have with there should this their each these also between about first finally because will some such using under while через таких').split(' '))
const ccKeys=s=>ccWords(s).filter(x=>x.length>=4&&!ccStop.has(norm(x)))
const ccCell=x=>String(x).replaceAll('|','∣').replace(/\s+/g,' ').trim()
const ccUnique=list=>{const seen=new Set();return list.filter(v=>{const key=norm(v);if(seen.has(key))return false;seen.add(key);return true})}
function ccSelect(a,limit){
 if(a.length<=limit)return a.slice()
 if(limit===1)return a.slice(0,1)
 return Array.from({length:limit},(_,i)=>a[Math.round(i*(a.length-1)/(limit-1))])
}
function readSource(raw,lang,goal=''){
 const t=draftText(lang)
 if(typeof raw!=='string'||raw.length>120000||/[\x00-\x08\x0b\x0c\x0e-\x1f]/.test(raw))throw Error(t('Потрібен текст до 120 000 знаків.','Provide text up to 120,000 characters.'))
 const text=raw.replace(/^\uFEFF/,'').replace(/\r\n?/g,'\n')
 let heading='',sentences=[],terms=[],groups=[],numbers=[],cases=[],refs=[],seq=[],last=0,unit='',header='',inFence=false,skipped=0,tableDone=false
 let used=new Set(),labels=new Set(),defs=new Set()
 const segment=typeof Intl.Segmenter==='function'?new Intl.Segmenter(lang,{granularity:'sentence'}):null
 const add=(s,n)=>{
   s=ccCell(s)
   if(s.length<9||!ccWords(s).length||used.has(norm(s)))return
   if(s.length>900){skipped++;return}
   used.add(norm(s));sentences.push({s,n})
 }
 const rows=text.split('\n')
 for(let i=0;i<rows.length;i++){
   let n=i+1,line=rows[i].trim()
   if(!line)continue
   if(/^~~~|^\x60\x60\x60/.test(line)){inFence=!inFence;continue}
   if(inFence){skipped++;continue}
   line=line.replace(/\*\*|__|\x60/g,'').replace(/^[-*•]\s+/,'').trim()
   if(/^#/.test(line)){heading||=line.replace(/^#+\s*/,'');continue}
   const part=line.replace(/^\||\|$/g,'').split('|').map(ccCell)
   if(/^(джерело|source)$/i.test(part[0])){if(part[1])refs.push(part[1]);continue}
   if(/^(ситуація|case)$/i.test(part[0])){
      if(part.length!==6||part.some(s=>!s)||ccUnique(part.slice(2,5)).length!==3)throw Error(t('Перевірте поля ситуації в рядку ','Check the case fields on line ')+n)
      cases.push({n,q:part[1],choices:part.slice(2,5),why:part[5]});continue
   }
   if(part.length===2){
    if(part.every(x=>/^:?-{2,}:?$/.test(x)))continue
    const value=part[1].replace(',','.')
    if(!tableDone&&header&&part[0]&&/^\d{1,8}(\.\d{1,4})?$/.test(value)){
     if(numbers.some(x=>norm(x.label)===norm(part[0])))throw Error(t('Повторена назва в таблиці, рядок ','Duplicate table label, line ')+n)
     numbers.push({n,label:part[0],value:+value});continue
    }
    if(!numbers.length&&part.every(Boolean)&&!/^\d+(?:[.,]\d+)?$/.test(part[1])){header=part[0];unit=part[1];continue}
   }
   if(numbers.length)tableDone=true
   const ordered=line.match(/^(?:крок\s*|step\s*)?(\d{1,3})[).:–—-]\s+(.+)/iu)
   if(ordered){
     if(+ordered[1]!==last+1||!seq.length){seq=[];groups.push(seq)}
     last=+ordered[1];const s=ccCell(ordered[2])
     seq.push({n,s});add(s,n);continue
   }
   if(!ordered&&line.length<110&&!/[.:!?]$/.test(line)&&!/(?:\s+(?:is|means|означає|це)\s+|:\s+)/iu.test(line)&&!line.includes(' — ')&&!line.includes(' – ')&&!heading&&!sentences.length&&!line.includes('|')&&rows.length>1){heading=line;continue}
   const term=line.match(/^(.{1,65}?)(?:\s+[—–-]\s+|:\s+|\s+(?:is|means|означає|це)\s+)(.{8,430})$/iu)
   if(term&&!/[.!?]\s+\p{Lu}/u.test(line)&&!/[?!]/.test(term[1])&&!labels.has(norm(term[1]))&&!defs.has(norm(term[2]))){
     const left=ccCell(term[1]),right=ccCell(term[2])
     if(left&&right){terms.push({n,left,right});labels.add(norm(left));defs.add(norm(right));add(line,n);continue}
   }
   const chunks=segment?[...segment.segment(line)].map(v=>v.segment):line.split(/(?<=[.!?])\s+/)
   for(const s of chunks)add(s,n)
 }
 let steps=groups.sort((a,b)=>b.length-a.length)[0]||[]
 if(steps.length<3||steps.length>40||ccUnique(steps.map(v=>v.s)).length!==steps.length||steps.some(v=>v.s.length>550))steps=[]
 if(terms.length<3)terms=[]
 if(numbers.length<3||numbers.length>35||new Set(numbers.map(x=>x.value)).size<2)numbers=[]
 if(!numbers.length&&!terms.length&&!steps.length&&sentences.length<3)throw Error(t('Додайте щонайменше три змістовні речення, три кроки або таблицю із заголовком та трьома числами.','Add at least three substantive sentences, three steps, or a table with a header and three values.'))
 const focus=new Set(ccKeys(goal+' '+heading).map(norm))
 const freq=new Map()
 for(const {s} of sentences)for(const w of new Set(ccKeys(s).map(norm)))freq.set(w,(freq.get(w)||0)+1)
 const weight=s=>ccKeys(s).reduce((sum,w)=>sum+Number(focus.has(norm(w)))*8+Math.min(6,freq.get(norm(w))||0),0)/Math.sqrt(s.length)
 function relevant(a,limit){
   if(a.length<=limit)return a
   const selected=[]
   for(let i=0;i<limit;i++){
    const chunk=a.slice(Math.floor(i*a.length/limit),Math.floor((i+1)*a.length/limit))
    selected.push(chunk.sort((x,y)=>weight(y.s)-weight(x.s))[0])
   }
   return selected
 }
 const core=relevant(sentences,12)
 const blanks=[],taken=new Set()
 for(const item of core){
   const words=ccUnique(ccKeys(item.s)).filter(w=>!taken.has(norm(w))&&item.s.toLowerCase().split(w.toLowerCase()).length===2)
   words.sort((a,b)=>(Number(focus.has(norm(b)))-Number(focus.has(norm(a))))*12+(freq.get(norm(b))||0)-(freq.get(norm(a))||0)+b.length-a.length)
   const key=words[0]
   if(key){blanks.push({...item,key,mask:item.s.replace(key,'___')});taken.add(norm(key))}
 }
 return {heading:ccCell(heading||unit||ccWords(sentences[0]?.s||'').slice(0,10).join(' ')||'').slice(0,150),terms:ccSelect(terms,8),steps,numbers,header,unit,cases,refs,core,blanks,skipped,total:sentences.length,rows}
}
// A new composition is assembled with the same reference, profile and field contract
// as the downloadable bilingual Studio skill. No demo body or default key survives.
function courseSkill(code,lang){
 const folder='cc-studio-'+code.toLowerCase(),files=studioSkills(code)
 const template=JSON.parse(files[folder+'/references/'+lang+'.json'])
 const guide=files[folder+'/SKILL.md']
 const instructions=guide.split(lang==='uk'?'## Українська':'## English')[1].split('## English')[0].trim()
 return {folder,template,instructions}
}
function sourceCourse(args){
 const {lang,raw,focus='auto',minutes,pass}=args,t=draftText(lang)
 if(!Number.isInteger(minutes)||minutes<5||minutes>90||!Number.isInteger(pass)||pass<1||pass>100)throw Error(t('Тривалість 5–90 хв, поріг 1–100%. Введіть цілі числа.','Use whole minutes from 5 to 90 and an integer pass mark of 1–100%.'))
 const src=readSource(raw,lang,args.goal),{steps,terms,numbers,unit,header,core,blanks,cases}=src
 const target=norm(args.goal)
 const inferred=numbers.length&&/обчисл|вимір|порівн|розрах|кількіс|calculat|compar|measure|quantit/.test(target)?'data':
    steps.length&&/процедур|крок|послідов|порядок|step|procedure|sequence|order/.test(target)?'steps':
    terms.length&&/термін|понят|ознаки|визначенн|concept|term|defin/.test(target)?'terms':''
 const kind=focus==='auto'?inferred||(steps.length?'steps':numbers.length?'data':terms.length?'terms':'text'):focus
 const need={steps:steps.length,data:numbers.length,terms:terms.length,text:blanks.length>=3}
 if(!need[kind])throw Error(t('Для цього маршруту бракує даних. Оберіть автоматичний добір або додайте три різні визначення, послідовні кроки чи числові рядки з заголовком.','Insufficient evidence for this route. Try Auto or add three distinct definitions, ordered steps or labelled numeric rows.'))
 const title=args.title.trim()||src.heading||t('Робота з джерелом','Working with the source')
 const audience=args.audience.trim()||t('Дорослі слухачі','Adult learners')
 const goals={
  steps:t('Відтворити послідовність дій і визначити, яка дія потрібна на конкретному етапі.','Reconstruct the procedure and identify which action is needed at a given stage.'),
  terms:t('Розрізнити поняття за ключовими ознаками та зіставити їх з визначеннями.','Distinguish concepts by their defining features and match them to definitions.'),
  data:t('Порівняти значення показника, визначити різницю та обґрунтувати висновок.','Compare values, calculate a difference and justify a conclusion.'),
  text:t('Відтворити ключові твердження джерела і пояснити зв’язок між ними.','Reconstruct key claims and explain how they are related.')}
 const goal=args.goal.trim()||goals[kind]
 const course={schema:'cc.course/1',lang,title,audience,goal,pass,lessons:[]},map=[]
 function lesson(code,title,why,blocks,evidence,score=false,weight=1){
   const skill=courseSkill(code,lang),ref=skill.template
   if(ref.blocks.length!==blocks.length||blocks.some((b,i)=>b.type!==ref.blocks[i].type||!sameKeys(b,ref.blocks[i])))throw Error('Skill contract · '+code)
   const built={...ref,title,audience,goal:why,pass,mode:score?'score':'practice',blocks}
   const errors=inspect(built,lang);if(errors.length)throw Error(code+' · '+errors[0])
   course.lessons.push(built)
   map.push({skill:skill.folder,code,why,weight,lines:[...new Set(evidence.map(x=>x.n))].sort((a,b)=>a-b)})
 }
 const b=(type,title,body,rest={})=>({type,title,body,...rest})
 const rows=(type,title,body,items)=>b(type,title,body,{rows:items.join('\n')})
 const single=(title,body,options,feedback,type='single')=>{
   const a=ccUnique(options)
   if(a.length<2)throw Error(t('Потрібні різні відповіді.','Distinct answers required.'))
   let pos=Array.from(body).reduce((v,c)=>(v*31+c.charCodeAt(0))%104729,7)%a.length
   a.splice(pos,0,a.shift())
   return b(type,title,body,{options:a.join('\n'),key:String(pos+1),feedback})
 }
 const small=minutes<10,large=minutes>=20,more=minutes>=30
 const pairRows=terms.map(x=>x.left+' | '+x.right)
 const firstTerms=()=>lesson('B2',t('Поняття та їхні ознаки','Concepts and features'),t('Знайдіть терміни, потім зіставте їх з ознаками.','Look up the terms and match them with their features.'),[
  rows('terms',t('Словник','Glossary'),t('Знайдіть два поняття, які легко сплутати. Назвіть відмінну ознаку кожного.','Find two concepts you might confuse. Identify a distinguishing feature of each.'),pairRows),
  rows('match',t('Відновіть зв’язки','Match the pairs'),t('Доберіть визначення до кожного терміна.','Choose the definition of each term.'),pairRows)],terms,false,2)
 const checkpoint=(title,items)=>{
  const item=items[0],pool=[item,...items.slice(1,4)]
  return single(title,t('Яке поняття відповідає цьому опису?','Which term matches this description?')+'\n'+item.right,pool.map(v=>v.left),pool.map(v=>v.left+' — '+v.right).join('\n'))
 }
 const reflect=(prompt,model,use)=>lesson('K1',t('Поясніть своїми словами','Explain in your own words'),t('Підкріпіть висновок двома фактами й назвіть межу застосування.','Use two facts to justify a conclusion and identify a limitation.'),[
  b('reflect',t('Відповідь і самоперевірка','Respond and self-check'),prompt,{feedback:t('Звірте три складники відповіді — твердження, опорні факти та обмеження висновку. Порівняйте з матеріалом.','Check for a claim, supporting facts and a limitation. Compare with this evidence.')+'\n'+model})],use)
 if(kind==='steps'){
   if(terms.length&&!small)firstTerms()
   const order=steps.map(x=>x.s)
   const next=(j,type='single')=>single(t('Що далі?','What comes next?'),t('У наведеній процедурі щойно виконано дію','In this procedure the following step has just been completed')+'\n«'+order[j-1]+'»\n'+t('Оберіть безпосередньо наступну дію.','Choose the immediate next step.'),[order[j],...order.filter((s,i)=>i!==j&&i!==j-1).slice(-3)],order[j-1]+' → '+order[j],type)
   lesson('V2',t('Від першої дії до результату','From first action to result'),t('Простежте залежності між кроками інструкції.','Trace dependencies between the steps.'),[
    rows('flow',t('Порядок дій','Sequence'),t('Знайдіть крок, який готує останню дію.','Find the step that prepares the final action.'),order),next(steps.length-1)],steps,false,2)
   if(!small&&steps.length>3)lesson('T1',t('Проміжні рішення','Guided decisions'),t('Виберіть наступну дію на двох етапах із можливістю виправлення.','Choose the next action at two stages, with corrective practice.'),[next(1,'gate'),next(Math.floor(order.length/2),'gate')],steps,false,2)
   if(more)reflect(t('Що зміниться, якщо пропустити передостанній крок? Відокремте факт від припущення.','What might change if you skipped the penultimate step? Separate evidence from assumptions.'),order.slice(-2).join(' → '),steps.slice(-2))
   lesson('W1',t('Відновлення процедури','Reconstruct the procedure'),t('Відтворіть порядок за інструкцією без підказок.','Reconstruct the specified order without hints.'),[
    b('order',t('Упорядкуйте дії','Order the steps'),t('Вибирайте картки від першої до останньої. Оцінюється саме порядок із джерела.','Select the cards from first to last. The reference order is the one specified by the source.'),{rows:order.join('\n'),feedback:t('Зіставте перше відхилення з порядком у схемі.','Check your first deviation against the sequence.')+'\n'+order.join(' → ')})],steps,true,2)
 }else if(kind==='data'){
   const sorted=numbers.slice().sort((x,y)=>x.value-y.value)
   const lo=sorted[0],hi=sorted.at(-1),bars=numbers.map(x=>x.label+' | '+x.value),table=[header+' | '+unit,...bars]
   const measure=(x,y)=>b('numeric',t('Абсолютна різниця','Absolute difference'),t('Яка абсолютна різниця між двома значеннями?','What is the absolute difference between these values?')+'\n'+x.label+' = '+x.value+'\n'+y.label+' = '+y.value,{key:String(+Math.abs(x.value-y.value).toFixed(4)),unit,tolerance:'0',feedback:'|'+x.value+' − '+y.value+'| = '+Number(Math.abs(x.value-y.value).toFixed(4))+' '+unit})
   const pair=sorted.slice(0,2)
   lesson('A2',t('Порівняння показників','Compare the data'),t('Знайдіть два рядки й обчисліть різницю.','Locate two rows and calculate the difference.'),[
    rows('explore',unit,t('Відсортуйте таблицю за числовим стовпцем. Знайдіть ','Sort the numeric column. Find ')+pair.map(x=>x.label).join(' / ')+'.',table),measure(...pair)],numbers,false,2)
   const unique=numbers.find(x=>numbers.filter(y=>y.value===x.value).length===1)
   if(unique)lesson('A3',t('Перевірка за діаграмою','Read the chart'),t('Пов’яжіть значення зі стовпчиком і назвою.','Connect a value to its label.'),[
     b('chart',unit,t('Оберіть стовпчик зі значенням ','Select the bar showing ')+unique.value+' '+unit,{rows:bars.join('\n'),key:String(numbers.indexOf(unique)+1),feedback:unique.label+' — '+unique.value+' '+unit}),
     single(t('Межі показника','Value range'),t('Яке найбільше значення у вибірці?','What is the largest value in the sample?')+'\n'+bars.join('\n'),[hi.value,lo.value,sorted[1].value].map(String),hi.label+' — '+hi.value+' '+unit)],numbers)
   if(!small||!unique)reflect(t('Порівняйте крайні значення. Який висновок про причину різниці потребує додаткових даних?','Compare the extremes. What causal claim would require more evidence?')+'\n'+table.join('\n'),lo.label+' — '+lo.value+', '+hi.label+' — '+hi.value+' '+unit+'. '+t('Значення показують різницю. Причина потребує окремої перевірки.','These values show a difference. A cause needs independent evidence.'),numbers)
   lesson('R2',t('Обчислення розмаху','Calculate the range'),t('Визначте розмах між крайніми значеннями.','Calculate the range between the extremes.'),[measure(hi,lo)],[hi,lo],true)
 }else{
   if(kind==='terms'){
     firstTerms()
     if(large&&terms.length>=4&&ccUnique(terms.slice(0,4).flatMap(v=>[v.left,v.right])).length===8)lesson('F1',t('Пошук пар','Pair practice'),t('Зіставте термін і визначення по пам’яті.','Retrieve term-definition pairs from memory.'),[
       rows('memory',t('Чотири пари','Four pairs'),t('Відкривайте по дві картки. Перед другою поясніть собі очікуваний зв’язок.','Reveal two cards at a time. Before the second, explain the expected link.'),pairRows.slice(0,4))],terms.slice(0,4))
     if(!small)reflect(t('У чому відмінність між поняттями? Наведіть приклад, коли їх підміна призведе до помилки.','How do these concepts differ? Give a case where confusing them would matter.')+'\n'+terms[0].left+' / '+terms[1].left,pairRows.slice(0,2).join('\n'),terms.slice(0,2))
     lesson('R1',t('Розпізнавання поняття','Identify a concept'),t('Оберіть поняття за його визначальною ознакою.','Select a term by its defining feature.'),[checkpoint(t('Точність вибору','Choose precisely'),terms.slice().reverse())],terms.slice(-4),true)
     if(terms.length>=3)lesson('R4',t('Відтворення терміна','Recall a term'),t('Назвіть термін без варіантів відповіді.','Recall the term without options.'),[
       b('short',t('Запишіть точну назву з матеріалу','Enter the exact term from the source'),terms[1].right,{rows:terms[1].left,feedback:pairRows[1]})],[terms[1]],true)
   }else{
     const opening=core
     const slideCount=Math.min(opening.length,4)
     const slides=Array.from({length:slideCount},(_,i)=>opening.slice(Math.floor(i*opening.length/slideCount),Math.floor((i+1)*opening.length/slideCount)))
     lesson('M1',t('Опорні твердження','Key claims'),t('Виділіть основну думку і знайдіть деталі, що її уточнюють.','Identify the main claim and its supporting details.'),[
       rows('slides',title,t('Відкрийте всі слайди. Після кожного сформулюйте коротке запитання.','Visit every slide. Formulate a short question after each one.'),slides.map((g,i)=>(i+1)+' · '+(ccKeys(g[0].s).slice(0,3).join(' · ')||t('Теза','Claim'))+' | '+g.map(v=>v.s).join(' ')))],opening,false,2)
     if(!small)reflect(t('Поясніть можливий зв’язок між двома твердженнями. Що безпосередньо випливає з тексту, а що слід перевірити?','Explain a possible connection between the claims. What follows from the text and what requires verification?')+'\n'+[core[0].s,core.at(-1).s].join('\n'),[core[0].s,core.at(-1).s].join('\n'),[core[0],core.at(-1)])
     const held=blanks.at(-1),practice=blanks.slice(0,Math.min(3,blanks.length-1))
     const choices=x=>[x.key,...blanks.filter(r=>r!==x).slice(0,2).map(r=>r.key)]
     const gap=items=>rows('gap',t('Відновіть твердження','Restore the statements'),t('Виберіть оригінальне слово в кожному пропуску.','Choose the original word in each gap.'),items.map(x=>[x.mask,...choices(x)].join(' | ')))
     lesson('W3',t('Відновлення змісту','Reconstruct meaning'),t('Використайте контекст для заповнення пропусків.','Use context to complete the statements.'),[gap(practice)],practice)
     if(large&&blanks.length>=6)lesson('W3',t('Самостійна робота','Independent task'),t('Відновіть слова в інших фрагментах.','Restore terms in new excerpts.'),[gap(blanks.slice(3,5))],blanks.slice(3,5),true)
     lesson('R1',t('Точність відтворення','Recall check'),t('Зіставте ключове слово з контекстом джерела.','Match the original word to its context.'),[single(t('Яке слово вжито в джерелі?','Which word did the source use?'),held.mask,choices(held),held.s)], [held],true)
   }
 }
 for(const item of cases.slice(0,small?1:3))lesson('D1',t('Перенесення у ситуацію','Apply to a case'),t('Прийміть рішення й окремо поясніть його.','Decide and justify the choice independently.'),[
   single(t('Оберіть дію','Choose an action'),item.q,item.choices,item.why),
   b('reflect',t('Обґрунтування','Justification'),item.q+'\n'+t('Який факт підтримує ваше рішення? Чому інший варіант слабший?','What fact supports your decision? Why is an alternative weaker?'),{feedback:t('Перевірте, чи наведено факт, зв’язок із рішенням та причину відхилення альтернативи. Розбір відкриється в підсумку.','Check for a fact, a link to the decision and a reason to reject an alternative. Review the answer at the end.')})],[item],true,2)
 planTime({course,map},minutes)
 const errors=checkCourse(course,lang)
 if(errors.length)throw Error(errors.join('\n'))
 return {course,map,src,kind,selectedBy:focus!=='auto'?'author':inferred?'goal':'structure'}
}
