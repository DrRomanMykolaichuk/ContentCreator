// ZIP with stored entries. CRC-32, UTF-8 names, one local header per file.
function archive(files){
 const encode=s=>new TextEncoder().encode(s)
 const header=(...entries)=>{
    const b=new Uint8Array(entries.reduce((n,[v,w])=>n+w,0))
    let offset=0
    for(let [v,w] of entries)for(let j=0;j<w;j++)b[offset++]=(v>>>(8*j))&255
    return b
 }
 const short=v=>[v,2],long=v=>[v,4],local=[],directory=[]
 let offset=0,size=0
 for(const [path,body] of Object.entries(files)){
   const name=encode(path),payload=encode(body)
   let crc=-1
   for(const b of payload){crc^=b;for(let j=0;j<8;j++)crc=(crc>>>1)^((crc&1)?0xedb88320:0)}
   const shared=[short(20),short(2048),short(0),short(0),short(0x5c21),long(~crc),long(payload.length),long(payload.length),short(name.length),short(0)]
   const start=header(long(0x04034b50),...shared)
   const listing=header(long(0x02014b50),short(20),...shared,short(0),short(0),short(0),long(0),long(offset))
   local.push(start,name,payload);directory.push(listing,name)
   offset+=start.length+name.length+payload.length;size+=listing.length+name.length
 }
 const count=Object.keys(files).length
 const end=header(long(0x06054b50),short(0),short(0),short(count),short(count),long(size),long(offset),short(0))
 return new Blob([...local,...directory,end],{type:'application/zip'})
}
function scoPlayer(root,lang,fn,id){
 const text=(uk,en)=>lang==='uk'?uk:en
 const log=document.getElementById('session'),exit=document.getElementById('exit')
 const say=(a,b)=>{log.textContent=text(a,b)}
 function locate(w){
  for(let n=0;w&&n<32;n++)try{
    if(w.API&&typeof w.API.LMSInitialize==='function')return w.API
    if(w===w.parent)break
    w=w.parent
  }catch{break}
 }
 let api=locate(window),initialized=false,readOnly=false,finished=false,state=null,attempt=null
 if(!api)try{api=locate(window.opener)||locate(window.top.opener)}catch{}
 const start=Date.now()
 function check(method,...args){
   const value=api[method](...args)
   if(method==='LMSGetValue'){
     const code=String(api.LMSGetLastError())
     if(code==='403')return ''
     if(code!=='0')throw Error(code)
     return String(value||'')
   }
   if(String(value)!=='true')throw Error(method)
 }
 const get=k=>check('LMSGetValue',k),set=(k,v)=>check('LMSSetValue',k,String(v))
 const fail=()=>say('LMS не підтвердила операцію. Перевірте збереження.','LMS operation failed. Check whether your work was saved.')
 if(api)try{
   check('LMSInitialize','');initialized=true
   const previous=get('cmi.core.lesson_status'),mode=get('cmi.core.lesson_mode')
   readOnly=['review','browse'].includes(mode)||['passed','failed','completed'].includes(previous)
   if(readOnly||get('cmi.core.entry')==='resume'){
     const saved=get('cmi.suspend_data')
     if(saved){
       const data=JSON.parse(saved)
       if(data.v!==2||data.id!==id||!data.s||!Number.isInteger(data.s.n))throw Error('state')
       state=data.s
     }
   }
   if(readOnly)say('Режим перегляду без змін','Read-only review')
 }catch{readOnly=true;fail()}
 else say('Автономний перегляд без запису в LMS','Offline preview without LMS tracking')
 function commit(s,closing=false){
   attempt=s
   if(!initialized||finished||readOnly)return true
   try{
     const data=JSON.stringify({v:2,id,s})
     if(new TextEncoder().encode(data).length>4096)throw Error('state')
     set('cmi.suspend_data',data)
     set('cmi.core.lesson_location',id+'-'+s.n)
     let status=s.done?'completed':'incomplete'
     if(s.done&&s.score!==null){
       set('cmi.core.score.min',0);set('cmi.core.score.max',100);set('cmi.core.score.raw',s.score)
       status=s.passed===true?'passed':'failed'
     }
     set('cmi.core.lesson_status',status);set('cmi.core.exit',s.done?'':'suspend')
     if(closing){
        const ticks=Math.max(0,Math.floor((Date.now()-start)/10)),pad=(x,n=2)=>String(Math.floor(x)).padStart(n,'0')
        set('cmi.core.session_time',pad(Math.min(9999,ticks/360000),4)+':'+pad(ticks/6000%60)+':'+pad(ticks/100%60)+'.'+pad(ticks%100))
     }
     check('LMSCommit','');say('SCORM 1.2 · Збережено','SCORM 1.2 · Saved');return true
   }catch{fail();return false}
 }
 function finish(force){
   if(!initialized||finished)return
   if(!commit(attempt,true)&&!force)return
   try{check('LMSFinish','');finished=true;exit.hidden=true;root.hidden=true;say('Сеанс завершено. Поверніться до LMS.','Session ended. Return to the LMS.')}catch{fail()}
 }
 if(initialized){
   exit.hidden=false;exit.textContent=readOnly?text('Завершити перегляд','Exit review'):text('Зберегти й вийти','Save and exit')
   exit.onclick=()=>finish(false);window.addEventListener('pagehide',()=>finish(true))
 }
 runModule(root,lang,fn,state,commit,!!api)
}

function renderDoc(config,lang,spec,runtime,css,sco){
 const uk=lang==='uk',idx=uk?0:1
 const esc=x=>String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
 const title=esc(config.names[idx]),brief=esc(config.desc[idx])
 if(!/^[a-zA-Z]+$/.test(config.entry)||!title||!brief||!config.outcomes[idx]||/<\/script/i.test(runtime)||/<\/style/i.test(css))throw Error('Malformed source')
 const code='const spec='+JSON.stringify(spec).replaceAll('<','\\u003c')+'\n'+runtime+'\n'+(sco?scoPlayer.toString():'')+'\n'+
   (sco?'scoPlayer':'runModule')+'(document.getElementById("run"),"'+lang+'",'+config.entry+','+(sco?'"'+config.id+'"':'null,()=>{}')+');'
 return '<!doctype html><html lang="'+lang+'"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+title+' · ContentCreator</title><style>'+css+'[hidden]{display:none!important}</style></head><body><main class="standalone"><div class="eyebrow">ContentCreator · '+esc(config.code)+'</div><h1>'+title+'</h1><p>'+brief+'</p><p class="muted">'+esc(config.outcomes[idx])+'</p><div id="session" role="status"></div><div id="run"></div><footer><small>'+esc(spec.topic[idx])+' · '+(uk?'Синтетичні дані':'Synthetic data')+'</small><button hidden id="exit" class="secondary"></button></footer></main><script>'+code+'<\/script></body></html>'
}
function makePackage(config,lang,spec,runtime,css,schemas){
 const title=config.names[lang==='uk'?0:1].replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
 const key='CC2_'+config.id+'_'+lang
 const manifest='<?xml version="1.0" encoding="UTF-8"?>\n<manifest identifier="'+key+'" version="1.0" xmlns="http://www.imsproject.org/xsd/imscp_rootv1p1p2" xmlns:adlcp="http://www.adlnet.org/xsd/adlcp_rootv1p2" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:schemaLocation="http://www.imsproject.org/xsd/imscp_rootv1p1p2 imscp_rootv1p1p2.xsd http://www.adlnet.org/xsd/adlcp_rootv1p2 adlcp_rootv1p2.xsd">\n<metadata><schema>ADL SCORM</schema><schemaversion>1.2</schemaversion></metadata>\n<organizations default="ORG"><organization identifier="ORG" structure="hierarchical"><title>'+title+'</title><item identifier="ITEM" identifierref="RES"><title>'+title+'</title></item></organization></organizations>\n<resources><resource identifier="RES" type="webcontent" adlcp:scormtype="sco" href="index.html"><file href="index.html"/></resource></resources></manifest>'
 return {'imsmanifest.xml':manifest,'index.html':renderDoc(config,lang,spec,runtime,css,true),...schemas}
}
function definition(i){
 return {id:ids[i],entry:modules[i].name,code:codes[i],names:names[i],desc:desc[i],outcomes:outcomes[i],minutes:minutes[i]}
}
const theme=()=>document.getElementById('theme').textContent
const commonRules=()=>[model,validate].map(String).join('\n')
const moduleCode=i=>[runModule,modules[i]].map(String).join('\n')
const embeddedMedia=i=>codes[i]==='M2'?{audio:clipAssets.audio}:
 ['M3','P4'].includes(codes[i])?{video:clipAssets.video}:null
function mediaRuntime(data){
 if(data===null)return ''
 const keys=Object.keys(data)
 const types={audio:'audio/ogg',video:'video/webm'}
 if(keys.length!==1||!Object.hasOwn(types,keys[0]))throw Error('Invalid media asset type')
 const name=keys[0],files=data[name],prefix='data:'+types[name]+';base64,'
 if(!Array.isArray(files)||files.length!==2||!files.every(v=>typeof v==='string'&&v.startsWith(prefix)&&
   v.length<=2000000&&/^[A-Za-z0-9+/]+=*$/.test(v.slice(prefix.length))))throw Error('Invalid embedded media; provide UK and EN data URLs')
 return 'const clipAssets='+JSON.stringify(data)+'\n'
}
const runtimeFor=i=>commonRules()+'\n'+mediaRuntime(embeddedMedia(i))+moduleCode(i)
function exported(i,lang,sco=false){
 if(studioCards.has(i))return labs.produce(labs.original(codes[i],lang),'html')
 validate(spec)
 return renderDoc(definition(i),lang,spec,runtimeFor(i),theme(),sco)
}
function pack(i,lang){
 if(studioCards.has(i))return labs.produce(labs.original(codes[i],lang),'scorm')
 validate(spec)
 return makePackage(definition(i),lang,spec,runtimeFor(i),theme(),schemas)
}
function skillFiles(i){
 if(studioCards.has(i))return labs.studioSkills(codes[i])
 validate(spec)
 const folder='create-'+ids[i],prefix=folder+'/',files={}
 const add=(n,data)=>files[prefix+n]=data
 const description='Design or adapt '+names[i][1]+' ('+names[i][0]+') for HTML and SCORM 1.2. Use for '+outcomes[i][1]+' UK and EN.'
 const body=['---','name: '+folder,'description: '+JSON.stringify(description),'---','','# '+names[i].join(' / '),'']
 const profile=authorProfiles[ids[i]]
 const required=profile.slice(2)
 for(const j of [0,1]){
  body.push(j?'## English':'## Українська','',studentPlan(i,j),'',
   j?'Use references/content.json for this format. Verify the draft against an independent key with scripts/check_content.py. Review meaning, then use references/build.md and references/qa.md.':'Візьми поля формату з references/content.json. Звір чернетку з незалежним ключем через scripts/check_content.py. Проведи предметну рецензію, потім застосуй references/build.md і references/qa.md.','')
 }
 add('SKILL.md',body.join('\n'))
 add('scripts/check_content.py',authorCheck)
 add('references/content.json',JSON.stringify({type:codes[i],required,uk:studentPlan(i,0),en:studentPlan(i,1)},null,2))
 add('draft.json',JSON.stringify(Object.fromEntries(['learningMinutes','domainLimits','units','task','key1','key2','why','hint','new','newKey',...required].map(k=>[k,k==='learningMinutes'?minutes[i]:null])),null,2))
 add('references/build.md',[
  '# Після предметного контролю / After content review','',
  'Заповни draft.json. Для кожного спеціального поля опиши механіку вправи. Незалежно підготуй key.json з key1, key2, newKey. / Fill draft.json and describe the mechanism in the two format fields. Independently prepare key.json with key1, key2 and newKey.',
  'python scripts/check_content.py draft.json key.json',
  'Прототип для перевірки лише структури. Після рецензії вручну перенеси сценарій у файли assets. Код складання не читає чернетку. / Structural check only. After review, manually implement the script in assets. The build does not read draft.json.',
  'Перевірка навчального прикладу / Example-specific design and build',
  ...buildGuide(i)
 ].join('\n\n'))
 add('references/contract.md',[
  '# Контракт / Contract','',
  'Node.js 18+ · Python 3.9+ · node scripts/build.cjs',
  'Команда python має запускати Python 3. За потреби задайте шлях у PYTHON. / Set PYTHON if python is not Python 3.',
  'spec.json — синтетична задача мінімізації часу й максимізації якості. Масиви рядків — [id, time, quality, cost]. Ціна потрібна лише в rows. / Minimise time, maximise quality. Cost applies only to rows.',
  'Не змінюйте фіксовані літери, розмірності та одиниці без редагування сценарію. / Review fixed IDs, dimensions and units before changing the scenario.',
  'Задача зі знижкою вимагає, щоб C за 1 кредит стала необхідною. Дві межі іспиту мають змінювати переможця. / Discounted C must be essential. Exam caps must change the winner.',
  'Модель є спільною для лабораторії. Навіть окрема вправа перевіряє весь набір. Для іншого предмета замініть пов’язані обмеження та незалежну перевірку. / All formats share the lab model. Replace its constraints and independent checks when changing domains.',
  'extension · credit = ліміт кредитів / spending cap, penalty = штраф на 100 мс / penalty per 100 ms, probability and delay = імовірність у % та величина додаткової затримки / percent risk and delay, seeds = три початкові значення / three fixed seeds.',
  'expected.extension · пари D/A/E/B, корисність B і D у сотих бала, резерв, ризики запізнення B і D у % / matches for D/A/E/B caps, B/D utility in hundredths, fallback, B/D late risks in percent.',
  'format.json — id, entry, code, names, desc, outcomes, minutes. Порядок текстів [UK, EN]. Не перейменовуйте entry без зміни функції. / Keep entry aligned with the function name.',
  'module.js — runModule and the selected activity. rules.cjs — pure solver, constraints and export checks. examples/ contains reference HTML and SCORM for both languages. Only edit sources.',
  ...(embeddedMedia(i)?[
    'assets/media.json · UK, EN · base64. Для нового кейсу заміни запис, субтитри, транскрипт і часові мітки разом. / Replace the recording, captions, transcript and chapter times together for a new case.',
    'Зберігай медіа локально: Ogg Opus для аудіо, WebM для відео. Перевір прямий експорт і повторну збірку без мережі. / Keep assets local: Ogg Opus audio or WebM video. Test exports and rebuilt files offline.'
   ]:[]),
  'Для реального курсу перевіряйте зміст із фахівцем. / Have a subject specialist review meaning and feedback.',
  'Source · https://github.com/DrRomanMykolaichuk/ContentCreator · '+sourceLinks[i].join(' ')
 ].join('\n'))
 add('references/qa.md',['# '+codes[i]+' · QA',...acceptance[i],...pitfalls[i],
  'Позитивний, хибний та граничний шлях · Success, error and boundary cases.',
  'Змініть одну еталонну відповідь. Складання має зупинитися. / Mutate one expected answer. The build must stop.',
  'Перевірте Tab, Enter, 320 px, відсутність мережі, рівність HTML і SCO. / Verify keyboard, small viewport, offline run and HTML/SCO parity.',
  'LMS · Import ZIP, suspend during an attempt, resume, finish, review without overwrites, start a new attempt.',
  'Звіт / Report · version | language | input | expected | actual | environment | skipped checks'
 ].join('\n\n'))
 add('assets/spec.json',JSON.stringify(spec,null,2))
 add('assets/format.json',JSON.stringify(definition(i),null,2))
 add('assets/module.js',moduleCode(i))
 if(embeddedMedia(i))add('assets/media.json',JSON.stringify(embeddedMedia(i)))
 add('assets/rules.cjs',commonRules()+'\n// exports\nmodule.exports={validate,model}\n')
 add('assets/style.css',theme())
 for(const [n,src] of Object.entries(schemas))add('assets/schemas/'+n,src)
 add('scripts/verify.py',verifySource)
 add('scripts/build.cjs',[archive,scoPlayer,renderDoc,makePackage,mediaRuntime].map(String).join('\n')+'\n'+buildSource)
 for(const lang of ['uk','en']){
    add('examples/'+lang+'/index.html',exported(i,lang))
    for(const [k,v] of Object.entries(pack(i,lang)))add('examples/'+lang+'/scorm/'+k,v)
 }
 return files
}
function download(i,lang,type){
 const skill=type==='skill',all=type==='all'
 const data=type==='html'?new Blob([exported(i,lang)],{type:'text/html;charset=utf-8'}):
   archive(all?Object.assign({},...ids.map((_,n)=>skillFiles(n))):skill?skillFiles(i):pack(i,lang))
 const link=document.createElement('a')
 link.href=URL.createObjectURL(data)
 link.download=all?'ContentCreator-'+ids.length+'-skills.zip':skill?'create-'+ids[i]+'.zip':'CC-'+ids[i]+'-'+lang+(type==='html'?'.html':'-SCORM12.zip')
 document.body.appendChild(link);link.click();link.remove()
 setTimeout(()=>URL.revokeObjectURL(link.href),10000)
}


function buildGuide(i){
 const body=[]
 for(const j of [0,1]){
  const t=(a,b)=>j?b:a
  body.push(t('## Українська','## English'),'',
    t('1. Зафіксуй аудиторію, тему, тривалість, мову й самостійне рішення. Почни з еталона для нового кейсу. Приклад для магістрів ІТ, ','1. Specify audience, topic, time, language and independent decision. Start with an answer key for a fresh case. IT graduate example, ')+minutes[i]+t(' хв.',' min.'),
    '2. '+outcomes[i][j],
    '3. '+rules[i][j],
    '4. '+pitfalls[i][j],
    t('5. Працюй з копією. Зміни assets/spec.json та assets/format.json, включно з унікальним id матеріалу. Узгодь обидві мови, текст у assets/module.js та конкретні сценарії з новими даними. Для нової математики перепиши assets/rules.cjs і незалежно scripts/verify.py. Перевір усі припущення у references/contract.md.','5. Work on a copy. Edit assets/spec.json and assets/format.json including a unique activity id. Align both languages, assets/module.js and authored scenarios with the new data. For new mathematics update assets/rules.cjs and independently rewrite scripts/verify.py. Check references/contract.md.'),
    t('6. Виконай node scripts/build.cjs з кореня скілу. Якщо перевірка не пройшла, зупини видачу й знайди розбіжність. Не копіюй обчислений ключ у expected без незалежного розв’язання.','6. Run node scripts/build.cjs from the skill root. On failure stop delivery and resolve the discrepancy. Never copy the computed key into expected without independent reasoning.'),
    '7. '+acceptance[i][j],
    t('8. Виконай сценарії з references/qa.md у двох мовах. Передай файли dist для потрібних мов і протокол перевірок. Розмежуй браузер, імітацію API і справжню LMS. Використовуй лише дозволені або синтетичні дані.','8. Run references/qa.md in both languages. Deliver the requested languages from dist with a test report. Distinguish browser, simulated API and live LMS. Use only approved or synthetic data.'),'')
 }
 return body
}
