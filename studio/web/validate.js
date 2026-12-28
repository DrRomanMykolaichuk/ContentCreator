const lines=s=>s.split(/\r?\n/).map(x=>x.trim()).filter(Boolean)
const cells=s=>lines(s).map(x=>x.split('|').map(v=>v.trim()))
const norm=s=>s.trim().toLocaleLowerCase().replace(/\s+/g,' ')
const numOK=s=>/^[+-]?(\d+(\.\d*)?|\.\d+)$/.test(s.trim())&&Number.isFinite(Number(s))&&Math.abs(Number(s))<=1e9
const keys=s=>s.split(',').map(x=>Number(x.trim()))
const cleanRecord=x=>x&&typeof x==='object'&&!Array.isArray(x)
const isMedia=(s,tag)=>s.length<=16*1024*1024&&s.startsWith('data:'+tag+'/')&&/^data:(audio\/(mpeg|ogg|mp4|wav|x-wav)|video\/(mp4|webm|ogg)|image\/(png|jpeg|webp));base64,[a-z0-9+/]+={0,2}$/i.test(s)
const sameKeys=(a,b)=>Object.keys(a).sort().join('\n')===Object.keys(b).sort().join('\n')&&Object.keys(a).every(k=>Object.hasOwn(b,k))
function inspect(d,ui='uk'){
 const t=(u,e)=>ui==='uk'?u:e,issues=[]
 const err=s=>issues.push(s)
 if(!cleanRecord(d)||!['cc.lesson/1','cc.template/1'].includes(d.schema)||!['uk','en'].includes(d.lang)||!Array.isArray(d.blocks)||
  !sameKeys(d,{schema:0,lang:0,code:0,name:0,title:0,audience:0,goal:0,minutes:0,mode:0,pass:0,blocks:0}))
  return [t('Неправильна структура проєкту JSON.','Invalid project JSON structure.')]
 const text=(v,max)=>typeof v==='string'&&v.trim().length&&v.length<=max&&!/[\u0000-\u0008\u000b\u000c\u000e-\u001f\ud800-\udfff\ufffe\uffff]/u.test(v)
 if(!text(d.title,180)||!text(d.name,100)||!text(d.audience,260)||!text(d.goal,1800))err(t('Укажіть назву формату, тему, аудиторію і результат навчання.','Set format name, topic, audience and outcome.'))
 if(!Number.isInteger(d.minutes)||d.minutes<1||d.minutes>480)err(t('Тривалість від 1 до 480 хв.','Duration must be 1 to 480 minutes.'))
 if(!text(d.code,20)||!/^[A-Z][A-Z0-9_-]{1,19}$/.test(d.code))err(t('Код повинен починатися великою латинською літерою, довжина 2–20 знаків.','Use a 2–20 character code starting with an uppercase Latin letter.'))
 if(!['score','practice'].includes(d.mode)||!Number.isInteger(d.pass)||d.pass<1||d.pass>100)err(t('Перевірте режим і прохідний бал 1–100.','Check mode and pass score (1–100).'))
 if(!d.blocks.length||d.blocks.length>40)return [...issues,t('Потрібно від 1 до 40 блоків.','Use 1–40 blocks.')]
 const schema=examples(d.lang)
 let graded=0,bytes=0
 for(const [idx,b] of d.blocks.entries()){
  const warn=(u,e)=>err((idx+1)+' · '+t(u,e))
  if(!cleanRecord(b)||typeof b.type!=='string'||!Object.hasOwn(schema,b.type)||!sameKeys(b,schema[b.type])){
    warn('Невідомий тип або неповний набір полів.','Unknown block type or invalid fields.');continue
  }
  const k=b.type
  if(gradeTypes.includes(k))graded++
  if(!Object.entries(b).every(([f,v])=>typeof v==='string'&&(['media','image'].includes(f)||text(v,f==='title'?240:24000)))){
    warn('Заповніть усі текстові поля блоку.','Fill all text fields in this block.');continue
  }
  const rows=b.rows?cells(b.rows):[],opts=b.options?lines(b.options):[]
  const bounds=(v,l,h)=>numOK(v)&&+v>=l&&+v<=h&&Number.isInteger(+v)
  const unique=arr=>new Set(arr.map(norm)).size===arr.length
  const head=rows.map(r=>r[0])
  const exact=(n,min=2)=>rows.length>=min&&rows.every(r=>r.length===n&&r.every(Boolean))
  const idlist=(v,n)=>v.split(',').every(x=>/^\d+$/.test(x.trim())&&bounds(x.trim(),1,n))&&new Set(keys(v)).size===keys(v).length
  if(['promptLab','workflowLab','portfolioLab'].includes(k)&&(!exact(2,k==='workflowLab'?3:2)||!unique(head)))
    warn('Потрібні різні назви й підказки через |. Для маршруту додайте від трьох кроків.','Enter distinct labels with hints separated by |. A workflow needs at least three steps.')
  if(k==='verifyAI'&&(!exact(3)||!unique(head)||!rows.every(x=>['YES','NO','UNKNOWN'].includes(x[1]))||new Set(rows.map(x=>x[1])).size<2))
    warn('Додайте різні твердження, принаймні два різні статуси YES, NO або UNKNOWN та пояснення.','Provide distinct claims, at least two different YES, NO or UNKNOWN verdicts, and reasons.')
  if(k==='debugLab'){
    const tests=rows.slice(1)
    if(!exact(5,3)||!unique(head.slice(1))||!unique(rows[0].slice(2))||!tests.some(x=>x[1]!==x[2])||
       [3,4].filter(i=>tests.every(x=>x[1]===x[i])).length!==1)
      warn('Додайте заголовок і від двох тестів по п’ять полів. Потрібен початковий збій та одна правка, що проходить усі тести.','Supply a header and at least two distinct cases in five columns. The original must fail and exactly one patch must pass every case.')
  }
  if(k==='experimentLab'&&(!exact(3,3)||!rows.flat().every(x=>/^(0|[1-9]\d{0,5})$/.test(x)&&+x<=100000)||!unique(rows.map(x=>x.join(',')))))
    warn('Потрібні щонайменше три різні трійки цілих чисел від 0 до 100 000.','Use at least three distinct triples of whole numbers from 0 to 100,000.')
  if(k==='lab'){
    const valid=x=>/^[A-Za-z_][A-Za-z_0-9]{0,47}$/.test(x)&&!('False None True and as assert async await break class continue def del elif else except finally for from global if import in is lambda nonlocal not or pass raise return try while with yield').split(' ').includes(x)
    const cat=lines(b.catalog)
    if(!valid(b.tool)||!valid(b.schemaName)||!cat.length||cat.length>10||!cat.every(valid)||!unique(cat)||cat.includes(b.tool))
      warn('Перевірте ідентифікатори й каталог MCP.','Check the Python identifiers and existing MCP catalogue.')
    if(!exact(2)||rows.length!==2||!unique(head)||rows.some(([g,v])=>!valid(g)||!numOK(v)||!/^[+-]?\d+(?:\.\d{1,4})?$/.test(v))||+rows[0][1]===+rows[1][1])
      warn('Потрібні дві різні групи і два різні значення.','Enter two distinct group labels and different means with at most four decimals.')
    if(b.starter.length>2200||b.unit.length>48)warn('Скоротіть каркас або одиницю.','Shorten the starter or unit.')
  }
  if(b.options&&(!unique(opts)||opts.length<2||opts.length>16))warn('Потрібно 2–16 різних варіантів.','Enter 2–16 distinct options.')
  if(b.rows&&(rows.length>40||rows.length<1))warn('Використайте 1–40 рядків.','Use 1–40 rows.')
  if(['single','multi','gate','pause','chart'].includes(k)){
   let n=k==='chart'?rows.length:opts.length
   if(!idlist(b.key,n)||(k!=='multi'&&keys(b.key).length!==1)||(k==='multi'&&keys(b.key).length===n))
    warn('Укажіть номери правильних варіантів від 1. Залиште хибний варіант.','Use valid one-based answer numbers. Leave an incorrect option.')
  }
  if(k==='numeric'&&(!numOK(b.key)||!numOK(b.tolerance)||+b.tolerance<0))warn('Перевірте число та невід’ємний допуск. Використайте крапку.','Check numeric key and nonnegative tolerance. Use a decimal point.')
  if(['order','code','check','list','form','flow'].includes(k)&&(rows.length<2||!unique(lines(b.rows))))warn('Потрібно щонайменше два різні рядки.','Use at least two different lines.')
  if(['match','terms','memory','timeline','slides','motion','bars','chart'].includes(k)&&(!exact(2)||!unique(head)))warn('Потрібні різні пари «назва | значення».','Enter distinct pairs of label | value.')
  if(['bars','chart'].includes(k)&&rows.some(r=>!numOK(r[1]||'')||+r[1]<0))warn('Значення стовпчиків мають бути невід’ємними числами.','Bar values must be nonnegative numbers.')
  if(k==='links'&&(!exact(3)||!unique(rows.map(r=>r.slice(0,2).join('|')))))warn('Використайте трійки «поняття | зв’язок | ціль».','Use triples of concept | relationship | target.')
  if(['memory','match','links'].includes(k)&&(!unique(rows.map(r=>r.at(-1)))||(k==='memory'&&!unique(rows.flat()))))warn('Приберіть дублікати у відповідях.','Remove duplicate answers.')
  if(['gap','interface'].includes(k)&&!rows.every(r=>r.length>=3&&r.every(Boolean)&&unique(r.slice(1))&&(k!=='gap'||r[0].includes('___'))))warn('Додайте назву, ключ і хибний варіант. Пропуск позначте ___.','Enter label, answer and distractor. Mark each gap with ___.')
  if(['table','explore'].includes(k)&&(!exact(rows[0]?.length,3)||rows[0].length<2||rows[0].length>10))warn('Потрібен заголовок і два рядки з однаковими 2–10 стовпцями.','Use a header and at least two rows, with 2–10 columns each.')
  if(k==='branch'&&(!exact(4)||!unique(head)||!unique(lines(b.choices))||lines(b.choices).length<2||rows.some(r=>!lines(b.choices).includes(r[2]))))warn('Для кожної гілки вкажіть точний ключ зі списку відповідей.','Each branch needs an exact answer from the answer list.')
  if(k==='graph'&&(!exact(2)||!unique(head)||rows.some((r,i)=>r[1]!=='-'&&!idlist(r[1],i))))warn('Укажіть «-» або номери попередніх вузлів.','Use - or earlier node numbers as prerequisites.')
  if(['slider','budget'].includes(k)&&(!exact(3)||!unique(head)||rows.some(r=>!numOK(r[1]||'')||+r[1]<0||!numOK(r[2]||''))))warn('Додайте щонайменше два рядки «назва | витрати | бал».','Use two or more rows of name | cost | score.')
  else if(k==='slider'&&(!numOK(b.floor)||!bounds(b.start,0,100000)||rows.some(r=>!bounds(r[1],0,100000))||!rows.some(r=>+r[2]>=+b.floor)))warn('Потрібні цілі межі та хоча б один допустимий результат.','Use integer caps and at least one qualifying score.')
  else if(k==='budget'&&(!numOK(b.limit)||+b.limit<0||!rows.some(r=>2*Number(r[1])<=+b.limit)))warn('Ресурсу не вистачає на два ходи.','The budget must allow two moves.')
  if(k==='queue'&&(!bounds(b.limit,1,1000)||!bounds(b.initial,0,10000)||!bounds(b.incoming,0,1000)))warn('Використайте невід’ємні цілі числа і додатну потужність.','Use nonnegative integers and positive capacity.')
  if(k==='chance'&&(!numOK(b.prob)||+b.prob<0||+b.prob>100||!bounds(b.trials,1,10000)))warn('Імовірність 0–100%, спроб 1–10000.','Use 0–100% and 1–10000 trials.')
  if(['hotspots','map'].includes(k)&&(!exact(k==='map'?5:4)||rows.some(r=>!bounds(r[0],0,100)||!bounds(r[1],0,100))))warn('Перевірте координати 0–100 та підписи.','Check coordinates (0–100) and labels.')
  if(k==='tour'&&(!exact(3)||!unique(head)||rows.some(r=>!bounds(r[0],0,359))))warn('Укажіть різні кути 0–359, назви та описи.','Enter unique angles 0–359, names and descriptions.')
  if(b.image&&!isMedia(b.image,'image'))warn('Потрібне зображення PNG, JPEG або WebP до 12 МіБ.','Use PNG, JPEG or WebP up to 12 MiB.')
  if(Object.hasOwn(b,'media')){
    if(!isMedia(b.media,k==='audio'?'audio':'video'))warn('Виберіть сумісний аудіо- чи відеофайл до 12 МіБ.','Select a supported media file up to 12 MiB.')
    let ts=lines(b.times)
    if(ts.length!==lines(b.transcript).length||ts.some((v,i)=>!numOK(v)||+v<0||(i&&+ts[i-1]>=+v))||+ts[0]!==0||
      k==='pause'&&(!numOK(b.at)||+b.at<=0||!ts.some(x=>+x>=+b.at)))warn('Для кожної репліки потрібен час у секундах від 0 за зростанням. Після паузи має бути репліка.','Use ascending seconds starting at 0, one per transcript line. Include a line after the pause.')
  }
  bytes+=(b.media||b.image||'').length
 }
 if(bytes>40*1024*1024)err(t('Зменште обсяг медіа до 30 МіБ.','Keep combined media below 30 MiB.'))
 if(d.mode==='score'&&!graded)err(t('Додайте хоча б одне оцінюване запитання або виберіть практику.','Add a scored question or select practice mode.'))
 return issues
}

