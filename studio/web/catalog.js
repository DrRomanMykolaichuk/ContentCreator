// Planner signals are bilingual. Each candidate must also satisfy its evidence requirements.
const studioRoutes={
 T6:['prompt',/промпт|запит (?:до|для) ші|ai prompt|prompt lab/],
 T7:['debug',/налагод|зневадж|debugging|debug code/],
 T8:['workflow',/дослідницького процесу|дослідницький процес|маршрут дослідження|research workflow/],
 E5:['trial',/обчислювальн[а-яіїє]+ експеримент|серія проб|computational experiment|trial series/],
 W5:['claim',/перевір(?:ити|ка) (?:відповідь|відповіді) ші|ai output verification|verify ai/],
 K5:['portfolio',/портфоліо|portfolio/],
 B1:['read',/огляд|статт|article|overview/],B2:['terms',/словник|глосар|glossary|vocabulary/],B3:['read',/пам’ят|пам'ят|довідк|reference|checklist/],B4:['steps',/інструкц|покроков|walkthrough|guide/],B5:['terms',/довідник|підручник|handbook|manual/],
 V1:['data',/інфограф|infographic/],V2:['steps',/схем|залежн|diagram|flow/],V3:['data',/порівняльн|порівняти знач|comparison table|compare values/],V4:['events',/хронолог|поді[йї]|timeline|chronolog/],
 M1:['slides',/слайд|slides|slide deck/],M2:['audio',/аудіо|слухати|audio|listen/],M3:['video',/відеолек|переглянути|video lecture|watch/],M4:['slides',/анімац|рух|motion|animat/],
 P1:['read',/лонгрід|розгорнут|longread|long read/],P2:['read',/передбач|спрогноз|predict|anticipat/],P3:['deck',/інтерактивн.+презентац|interactive presentation/],P4:['pause',/пауз|відео.*запит|checkpoint|pause|interactive video/],P5:['data',/книг|book/],
 A1:['points',/активн.+точ|позначки|hotspot|annotat/],A2:['data',/відсорту|сортуван|фільтр|sort|filter/],A3:['chart',/діаграм|графік|chart|барчарт/],A4:['steps',/граф передумов|граф залежн|prerequisite|directed graph/],A5:['map',/шар|мап[ауі]|layer|географ|interactive map/],A6:['tour',/панорам|тур|panoram|virtual tour|360/],
 R1:['quiz',/одн.+відповід|single choice/],R2:['data',/різниц|обчислити розмах|range|difference/],R3:['read',/кілька відповід|множинн|multiple response|select all/],R4:['terms',/пригадати|назвати|recall a term|typed answer/],
 Q1:['read',/короткий тест|short quiz|quick test/],Q2:['exam',/іспит|підсумков|exam|final assessment/],Q3:['read',/анкет|опитуван|questionnaire|survey/],Q4:['data',/розгалужен.+тест|branching quiz|adaptive quiz/],
 W1:['steps',/відновити порядок|упорядку|reconstruct|reorder/],W2:['terms',/зістав|відповідність|match pairs|match the/],W3:['blanks',/пропуск|gap|cloze/],W4:['steps',/знайти помилк|виявити помилк|spot the error|find the error/],
 T1:['longSteps',/тренажер процедур|відпрацювати крок|guided procedure|procedure trainer/],T2:['data',/тренажер обчис|розрахунки|calculation trainer|practice calculations/],T3:['interface',/інтерфейс|панель|interface|settings/],T4:['code',/фрагмент.+код|порядок рядків|code fragments|code builder/],T5:['lab',/лабораторія коду|реалізувати.+mcp|python.+mcp|code lab|implement.+tool/],
 D1:['cases',/ситуац|діагност|кейс|diagnos|case study|scenario/],D2:['cases',/розгалужен.+сценар|наслідк|branching case|branching scenario/],D3:['budget',/розподіл|розподіли|allocat|resource/],D4:['cases',/діалог|замовник|dialogue|client/],
 E1:['slider',/поріг|порога|ліміт|threshold|vary the cap/],E2:['slider',/віртуальн.+лаборатор|експеримент|virtual lab|experiment/],E3:['queue',/динамік|черг[аиу]|queue|dynamic/],E4:['chance',/випадков|ймовірн|імовірн|probability|stochastic|random event/],
 F1:['memory',/знайди пару|по пам’яті|memory game|matching.pairs game/],F2:['steps',/квест|quest\b|mission/],F3:['steps',/головолом|загадк|puzzle/],F4:['budget',/стратегічн.+гр|ігров|гра з|strategy game|budget game/],
 K1:['read',/пояснити|власними словами|self.expla|explain/],K2:['terms',/карт.+понять|концептуальн|concept map/],K3:['read',/проєкт|проект|project/],K4:['read',/щоденник|рефлекс|journal|reflect/],
 G1:['read',/дискус|голосув|discussion|poll/],G2:['read',/взаємо|реценз|peer review|peer.review/],G3:['read',/команд|рольов|team case|role play/],G4:['terms',/спільн.+карт|колективн.+карт|collective|collaborative map/]
}
const assetLabels={
 prompt:'запит',claim:'теза',workflow:'етап',trial:'проба',debug:'тесткоду',portfolio:'портфоліо',
 event:'подія',point:'точка',layer:'шар',view:'огляд',cue:'репліка',code:'код',queue:'черга',chance:'шанс',option:'варіант',limit:'ліміт',lab:'лабораторія',setting:'налаштування',rule:'правило'
}
function readBrief(args){
 const rows=args.raw.replace(/\r\n?/g,'\n').split('\n'),extras={},names=Object.keys(assetLabels),t=draftText(args.lang)
 let fence=false
 const clean=rows.map((s,i)=>{
   if(/^\s*(?:~~~|\x60\x60\x60)/.test(s))fence=!fence
   if(fence)return s
   const [key,...a]=s.trim().split('|').map(v=>v.trim())
   const name=names.find(x=>[x,assetLabels[x]].includes(norm(key)))
   if(!name||!a.length||name!=='code'&&a.length===1)return s
   if(a.some(v=>!v))throw Error(t('Порожнє поле в рядку ','Empty field on line ')+(i+1))
   ;(extras[name]??=[]).push({n:i+1,a})
   return ''
 })
 const raw=clean.join('\n'),parts=k=>(extras[k]||[]).map(r=>r.a),has=(k,len,n=1)=>parts(k).length>=n&&parts(k).every(a=>a.length===len)
 const evidence=Object.values(extras).flat().sort((a,b)=>a.n-b.n)
 let seed=raw
 // Allow standalone structured material. The proxy is used only for parsing and never as an assessment.
 let standalone=false
 try{readSource(raw,args.lang,args.goal)}
 catch(e){
  if(!evidence.length||!/three substantive|три змістовні/.test(e.message))throw e
  standalone=true
  seed=raw+'\n1. Input supplied for analysis.\n2. Check the source data.\n3. Review the results.'
 }
 const src=readSource(seed,args.lang,args.goal)
 src.rows=rows
 if(standalone)Object.assign(src,{steps:[],core:[],blanks:[],total:0,heading:raw.match(/^\s*#+\s*([^\n]+)/m)?.[1]||t('Практикум','Practical exercise')})
 const file=args.attachment||'',asset=tag=>isMedia(file,tag)
 const caps={
 prompt:has('prompt',2,2),claim:has('claim',3,2),debug:has('debug',5,3),
 workflow:has('workflow',2,3),trial:has('trial',3,3),portfolio:has('portfolio',2,2),
 read:src.core.length>=3||!!src.numbers.length,steps:src.steps.length>=3,longSteps:src.steps.length>=4,terms:src.terms.length>=3,
 data:src.numbers.length>=3,chart:src.numbers.some(x=>src.numbers.filter(y=>x.value===y.value).length===1),
 memory:src.terms.length>=4&&ccUnique(src.terms.slice(0,4).flatMap(x=>[x.left,x.right])).length===8,
 events:has('event',2,2),audio:asset('audio')&&has('cue',2,3),video:asset('video')&&has('cue',2,3),
 points:asset('image')&&has('point',4,3),map:asset('image')&&has('layer',5,3),tour:asset('image')&&has('view',3,3),
 code:has('code',1,3),lab:has('lab',8),interface:has('setting',3,2),
 queue:has('queue',3),chance:has('chance',2),budget:has('option',3,2)&&has('limit',3),blanks:src.blanks.length>=3}
 caps.pause=caps.video;caps.slider=caps.budget
 if(extras.rule)caps.rule=true
 caps.slides=caps.deck=src.core.length>=4
 caps.quiz=caps.terms||caps.steps||caps.blanks||caps.data
 caps.exam=src.numbers.length>=3
 for(const k of Object.keys(extras)){
   if(!has(k,({prompt:2,claim:3,debug:5,workflow:2,trial:3,portfolio:2,event:2,point:4,layer:5,view:3,cue:2,code:1,queue:3,chance:2,option:3,limit:3,lab:8,setting:3,rule:5})[k]))
     throw Error(t('Перевірте поля у рядку ','Check fields on line ')+extras[k][0].n)
   if(['limit','rule','lab','queue','chance'].includes(k)&&parts(k).length>1)throw Error(t('Повтор параметра ','Repeated parameter ')+k)
 }
 return {rows,raw,src,extras,evidence,parts,caps,standalone,file}
}
function rankFormats(ctx,args){
 const t=draftText(args.lang),target=norm(args.goal),heading=norm(ctx.src.heading),aud=norm(args.audience)
 const special=[...Object.values(researchTags),'lab','code','interface','queue','chance','events','points','map','tour','video','audio','budget']
 const starter=/початк|новач|beginner|novice/.test(aud),advanced=/досвідч|експерт|advanced|expert|experienced/.test(aud)
 const catalog=library.items.map(item=>{
  const {code,names}=item,[need,re]=studioRoutes[code]
  const allowed=!!ctx.caps[need]
  const exact=names.filter(n=>target.includes(norm(n)))
  const goal=exact.length?100+Math.max(...exact.map(n=>n.length)):re.test(target)?65+Math.min(20,target.match(re)[0].length):0
  const fit=special.includes(need)?24:need==='cases'&&ctx.extras.rule?25:0
  const learner=starter&&['B3','B4','V3','B2'].includes(code)||advanced&&['G2','D2','T2','W4'].includes(code)?7:0
  const weight=goal+(re.test(heading)?5:0)+fit+learner+(item.minutes<=args.minutes/2?1:0)
  return {code,need,allowed,weight,name:names[+(args.lang==='en')],reason:!allowed?t('Бракує даних','Missing evidence'):goal?t('Дія в меті','Outcome cue'):fit?t('Спеціальні дані','Structured input'):learner?t('Аудиторія','Audience'):t('Сумісна структура','Compatible source')}
 })
 return catalog.sort((a,b)=>Number(b.allowed)-Number(a.allowed)||b.weight-a.weight||a.code.localeCompare(b.code))
}
