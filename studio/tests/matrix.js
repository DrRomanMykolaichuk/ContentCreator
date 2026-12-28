// Natural-language target cues. No forced code or primary format in the planner input.
([lang,code,pack])=>{
 const t=(en,uk)=>lang==='en'?en:uk
 const cues={
 T6:['ai prompt','запит до ШІ'],W5:['verify AI','перевірити відповідь ШІ'],E5:['computational experiment','обчислювальний експеримент'],
 T7:['debugging','налагодження'],T8:['research workflow','дослідницький процес'],K5:['portfolio','портфоліо'],
 B1:['overview','огляд'],B2:['vocabulary','словник'],B3:['checklist','пам’ятка'],B4:['walkthrough','інструкція'],B5:['manual','підручник'],
 V1:['infographic','інфографіка'],V2:['flow','схема'],V3:['compare values','порівняти значення'],V4:['chronology','хронологія'],
 M1:['slides','слайди'],M2:['listen','слухати'],M3:['watch','переглянути'],M4:['motion','анімація'],
 P1:['long read','лонгрід'],P2:['anticipate','спрогнозувати'],P3:['interactive presentation','інтерактивна презентація'],P4:['pause','пауза'],P5:['book','книга'],
 A1:['annotate','активні точки'],A2:['sort','сортування'],A3:['chart','діаграма'],A4:['prerequisites','граф передумов'],A5:['layers','шари'],A6:['panorama','панорама'],
 R1:['single choice','одна відповідь'],R2:['difference','різниця'],R3:['select all','кілька відповідей'],R4:['recall a term','пригадати'],
 Q1:['short quiz','короткий тест'],Q2:['exam','іспит'],Q3:['survey','анкета'],Q4:['adaptive quiz','розгалужений тест'],
 W1:['reorder','упорядкувати'],W2:['match pairs','зіставити'],W3:['cloze','пропуски'],W4:['spot the error','знайти помилку'],
 T1:['guided procedure','відпрацювати кроки'],T2:['practice calculations','тренажер обчислень'],T3:['settings','інтерфейс'],T4:['code fragments','фрагменти коду'],T5:['code lab','лабораторія коду'],
 D1:['diagnose','діагностика'],D2:['branching scenario','розгалужений сценарій'],D3:['allocate','розподілити'],D4:['dialogue','діалог'],
 E1:['vary the cap','поріг'],E2:['experiment','експеримент'],E3:['dynamic','динаміка'],E4:['random events','випадкові події'],
 F1:['memory game','знайди пару'],F2:['mission','квест'],F3:['puzzle','головоломка'],F4:['budget game','ігровий бюджет'],
 K1:['explain','пояснити'],K2:['concept map','карта понять'],K3:['project','проєкт'],K4:['journal','рефлексія'],
 G1:['poll','голосування'],G2:['peer review','рецензування'],G3:['role play','командна вправа'],G4:['collaborative map','спільна карта']
 }
 const topic=t('# Synthetic workshop','# Синтетичний практикум')
 const terms=t('Entry — starts a recorded visit.\nExit — ends a recorded visit.\nRoom — identifies the meeting location.\nBadge — identifies the visitor.','Вхід — починає облік відвідування.\nВихід — завершує облік відвідування.\nЗала — визначає місце зустрічі.\nПерепустка — ідентифікує відвідувача.')
 const seq=t('1. Open the draft.\n2. Check the title.\n3. Correct the title.\n4. Save the draft.','1. Відкрийте чернетку.\n2. Перевірте назву.\n3. Виправте назву.\n4. Збережіть чернетку.')
 const data=t('Room | Seats','Зала | Місця')+'\nR1 | 11\nR2 | 21\nR3 | 35\nR4 | 44'
 const prose=t('Registration closes at noon. The secretary records each visit. Each room receives a unique number. Visitors return all badges before leaving. The organiser checks attendance in the evening. The summary includes only totals.','Реєстрація завершується опівдні. Секретар реєструє кожне відвідування. Кожній залі надають унікальний номер. Відвідувачі повертають перепустки перед виходом. Увечері організатор звіряє відвідуваність. У звіті зберігаються лише підсумки.')
 const coords='Point | 20 | 35 | A | Alpha\nPoint | 35 | 78 | B | Beta\nPoint | 70 | 90 | C | Gamma'
 const cuesMedia='Cue | 0 | Alpha\nCue | 0.1 | Beta\nCue | 0.2 | Gamma'
 const params='Option | Standard | 2 | 44\nOption | Plus | 4 | 56\nLimit | 6 | 40 | credits'
 const content={
   prompt:'Prompt | Goal | Count visits\nPrompt | Evidence | Check total',workflow:'Workflow | Record | List\nWorkflow | Count | Number\nWorkflow | Review | Log',
   debug:'Debug | Test | Reference | x + 1 | x | x - 1\nDebug | one | 1 | 2 | 1 | 0\nDebug | zero | 0 | 1 | 0 | -1',
   trial:'Trial | 30 | 2 | 5\nTrial | 30 | 6 | 5\nTrial | 30 | 7 | 5',
   claim:'Claim | This is synthetic | YES | See title\nClaim | It is Monday | UNKNOWN | No date given',
   portfolio:'Portfolio | Evidence | Output file\nPortfolio | Limits | Counterexample',
   steps:seq,longSteps:seq,read:prose,slides:prose,deck:prose,data,chart:data,terms,memory:terms,blanks:prose,quiz:terms,exam:data,cases:seq,
   audio:cuesMedia,video:cuesMedia,pause:cuesMedia,points:coords,map:coords.split('\n').map((s,i)=>s.replace('Point','Layer')+' | '+(i?'West':'North')).join('\n'),
   tour:'View | 0 | A | Alpha\nView | 120 | B | Beta\nView | 240 | C | Gamma',budget:params,slider:params,events:'Event | 2022 | Alpha\nEvent | 2023 | Beta',
   queue:'Queue | 4 | 6 | 9',chance:'Chance | 40 | 75',code:'Code | value = 5\nCode | amount = value + 1\nCode | print(amount)',lab:'Lab | compare_data | DataGap | find_groups | L | 8 | M | 19 | points',
   interface:'Setting | Source | Local | Remote\nSetting | Mode | Open | Closed'}
 const need=studioRoutes[code][0],goal=t(...cues[code])
 const attachment=need==='audio'?library.media.audio[0]:['pause','video'].includes(need)?library.media.video[0]:['points','map','tour'].includes(need)?document.createElement('canvas').toDataURL('image/png'):''
 const r=sourceCourse({raw:topic+'\n'+content[need],goal,lang,attachment,minutes:25})
 const inspect=redTeam(r.course)
 const result={code,lang,goal,primary:r.primary,used:r.course.lessons.map(l=>l.code),blocks:inspect.blocks,scored:inspect.count}
 if(r.ranking.length!==67||!r.map.every(v=>v.lines.length&&v.skill==='cc-studio-'+v.code.toLowerCase()))throw Error('trace')
 if(!pack)return result
 const files=courseOutput(r.course,'scorm')
 return archive(files).arrayBuffer().then(ab=>{
   const a=new Uint8Array(ab);let bytes=''
   for(let i=0;i<a.length;i+=32768)bytes+=String.fromCharCode(...a.subarray(i,i+32768))
   return {...result,zip:btoa(bytes)}
 })
}
