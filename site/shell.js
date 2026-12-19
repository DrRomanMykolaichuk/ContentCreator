const repo='https://github.com/DrRomanMykolaichuk/ContentCreator'
const main=document.getElementById('main')
const by=id=>document.getElementById(id)
const session={}
let lang=new URLSearchParams(location.search).get('lang')==='en'?'en':'uk'
let route=()=>location.hash.slice(1).split('/')[0]||'home'
const t=(uk,en)=>lang==='uk'?uk:en
const tr=pair=>t(...pair)
const colors=['#d6e0ff','#cef1e5','#ffe3bc','#efdffd','#cef0f7','#f9d6da']
const githubLabel='GitHub'
const dataLabel=()=>t('Синтетичні дані','Synthetic data')
function art(i){
 const ink='#1b2451',blue='#3957ed',lime='#e3ff79'
 const rect=(x,y,w,h,fill,r=7)=>'<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" rx="'+r+'" fill="'+fill+'"/>'
 const circle=(x,y,r,fill)=>'<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+fill+'"/>'
 const line=(d,stroke=ink,w=2)=>'<path d="'+d+'" stroke="'+stroke+'" fill="none" stroke-width="'+w+'" stroke-linecap="round" stroke-linejoin="round"/>'
 let s=''
 if(i===0)s='<g transform="rotate(-8 190 80)">'+rect(126,24,134,99,blue)+rect(112,31,134,99,'white')+rect(125,46,63,9,ink,3)+line('M126 71H183 M126 84H166 M126 97H176')+circle(227,94,36,lime)+'<path fill="'+ink+'" d="M220 80L241 94 220 108Z"/></g>'
 if(i===1)s=line('M107 27V120H263 M108 91H262M108 58H262','#88b3b1',1.2)+line('M120 103L159 67 221 54 255 24',ink,3)+circle(120,103,7,'white')+circle(159,67,10,blue)+circle(193,92,8,'white')+circle(221,54,16,lime)+circle(255,24,8,blue)+line('M222 80V126L233 116L245 134L254 128L243 111L259 107Z')+'<path d="M222 80V126L233 116L245 134L254 128L243 111L259 107Z" fill="white"/>'
 if(i===2)s='<g transform="rotate(7 182 76)">'+rect(133,15,108,119,'white')+rect(150,31,47,7,ink,2)+[51,78,104].map((y,n)=>rect(151,y,14,14,n===1?blue:'white',3)+line('M177 '+(y+6)+'h44')).join('')+circle(231,95,32,lime)+line('M218 94l10 11 19-22',ink,5)+'</g>'
 if(i===3)s=line('M109 107H150V72H211V36H265',ink,3)+circle(116,107,17,'white')+rect(161,53,40,40,blue,10)+line('M173 73L180 81 192 65','white',3)+circle(248,36,21,lime)+line('M242 36H254M248 30V42')+line('M168 121H245M236 112L245 121L236 130',ink,2)
 if(i===4)s=rect(107,23,155,107,'white',13)+[45,77,108].map((y,n)=>line('M127 '+y+'H242',ink,3)+circle([162,220,182][n],y,13,[blue,lime,'#ffc1c3'][n])).join('')
 if(i===5)s='<g transform="translate(185 75)">'+[-1,0,1].map(x=>[-1,0,1].map(y=>'<path d="M'+((x-y)*32)+' '+((x+y)*17-17)+'l32 17 -32 17 -32-17Z" fill="'+((x+y)%2?blue:'white')+'"/>').join('')).join('')+rect(-14,-42,28,42,lime,13)+circle(0,-40,18,lime)+rect(-22,-9,44,13,lime)+circle(61,-19,11,ink)+circle(-60,13,11,ink)+'</g>'
 return '<svg viewBox="0 0 370 152" aria-hidden="true"><g stroke="'+ink+'" stroke-width="2.1" stroke-linejoin="round">'+s+'</g></svg>'
}
function navigation(){
 by('nav').innerHTML=[['formats',t('Формати','Formats')],['catalog',t('Каталог','Catalogue')],['create',t('Створити','Create')],['about',t('Про проєкт','About')]].map(([id,title])=>'<a href="#'+id+'" '+(route()===id||id==='formats'&&ids.includes(route())?'aria-current="page"':'')+'>'+title+'</a>').join('')
 document.documentElement.lang=lang;by('skip').textContent=t('До змісту','Skip to content')
 document.querySelectorAll('[data-lang]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.lang===lang)))
 by('footer').innerHTML='<span>ContentCreator · '+t('Багатокритеріальний вибір','Multi-criteria decision making')+'</span><a href="'+repo+'" target="_blank" rel="noopener">'+t('Вихідний код на GitHub','Source on GitHub')+' →</a>'
}
function dataPreview({plot,range,input,root,best,rows,quality,unit}){
 const ms=session.limit||260
 const info=v=>{const b=best(rows,v);return '<div class="row"><strong>'+t('Яка модель виграє?','Which model wins?')+'</strong><span class="livebadge">'+b[0]+' · '+b[2]+'/100</span></div>'+plot(v)}
 input(el=>{session.limit=+el.value;by('limit-out').textContent=el.value+' '+unit;by('demo').innerHTML=info(+el.value)})
 return '<div id="demo" aria-live="polite">'+info(ms)+'</div>'+range('limit',t('Ліміт затримки','Latency limit'),120,450,10,ms,' '+unit)+'<div class="mini">'+t('Змініть ліміт, щоб знайти найякіснішу допустиму модель.','Move the slider to find the highest-quality model within the limit.')+'</div>'
}
function cards(){
 const count=ids.filter(id=>session[id]?.done).length
 return '<section class="section" id="show"><div class="row"><h2>'+t('Оберіть формат','Choose a format')+'</h2><p>'+t('Завершено','Completed')+' '+count+' / 6</p></div><div class="cards">'+ids.map((id,i)=>'<a class="card" href="#'+id+'"><div class="visual" style="--tone:'+colors[i]+'"><span class="num">0'+(i+1)+'</span>'+art(i)+'</div><div class="cardbody"><h3>'+tr(names[i])+'</h3><p>'+tr(desc[i])+'</p><div class="cardfoot"><span class="'+(session[id]?.done?'done':'')+'">'+(session[id]?.done?'✓ '+t('Готово','Done'):minutes[i]+t(' хв',' min'))+'</span><span>'+t('Спробувати','Try it')+' →</span></div></div></a>').join('')+'</div></section>'
}
function home(){
 main.innerHTML='<section class="hero"><div><div class="eyebrow">'+t('Багатокритеріальний вибір','Multi-criteria decision making')+'</div><h1>'+t('Одна тема.','One topic.')+' <br><span>'+t('Шість форматів.','Six formats.')+'</span></h1><p class="intro">'+t('Яку ШІ-модель обрати для перевірки робіт, якщо важливі і якість, і швидкість? Порівняйте варіанти в шести форматах — від лекції до стратегічної гри.','Which AI model should grade assignments when both quality and speed matter? Explore one decision in six ways, from an interactive lecture to a strategy game.')+'</p><div class="picks"><a class="primary" href="#lecture">'+t('Почати з лекції','Start the lecture')+' →</a><a href="#formats" class="secondary">'+t('Усі формати','All formats')+'</a></div></div><div class="showcase" id="preview"></div></section>'+cards()+'<div class="panel spread"><div><h2>'+t('Хочете створити власний матеріал?','Ready to create your own activity?')+'</h2><p>'+t('Оберіть формат, налаштуйте завдання та завантажте готовий приклад і скіл для адаптації.','Choose a format, customise the brief and download a working example and a skill for adaptation.')+'</p></div><a href="#create" class="primary">'+t('Для викладача','For educators')+' →</a></div><small>'+dataLabel()+' · '+t('Прогрес зберігається у відкритій вкладці до перезавантаження.','Progress lasts until you reload this tab.')+'</small>'
 runModule(by('preview'),lang,dataPreview,null,()=>{})
}
function resources(i,extra=true){
 return '<aside class="sheet"><h2>'+t('Для викладача','For educators')+'</h2><p>'+tr(outcomes[i])+'</p><hr><div class="label">'+t('Завантажити приклад','Download example')+' · '+lang.toUpperCase()+'</div>'+[['html',t('Автономний HTML','Offline HTML'),'.html'],['scorm','SCORM 1.2','.zip'],['skill',t('Скіл для адаптації','Authoring skill'),'.zip']].map(([key,title,ext])=>'<button class="asset" data-file="'+key+'">'+title+'<span>↓ '+ext+'</span></button>').join('')+'<details><summary>'+t('Як використовувати','How to use')+'</summary><p>'+t('HTML працює у браузері. Завантажте ZIP SCORM у LMS без розпакування. Архів скілу містить SKILL.md і зразки. Розпакуйте його та відкрийте папку в середовищі з підтримкою Agent Skills.','Open HTML in a browser. Import the SCORM ZIP into your LMS as is. The skill archive contains SKILL.md and examples. Extract it and use the folder in an Agent Skills environment.')+'</p></details>'+(extra?'<a href="#create/'+ids[i]+'" class="primary">'+t('Змінити тему','Change topic')+' →</a><button class="link" id="quick">'+t('Скопіювати промпт','Copy prompt')+'</button><div id="feedback" role="status"></div>':'')+'<a class="link" href="'+repo+'/tree/main/site" target="_blank" rel="noopener">'+t('Вихідний код','Source files')+' →</a></aside>'
}
function brief(i){
 return promptFor(i,lang,tr(titlePair),tr(audiencePair),minutes[i],tr(outcomes[i]).split('. ')[0])
}
async function copyText(text){
 try{await navigator.clipboard.writeText(text);by('feedback').textContent=t('Промпт скопійовано.','Prompt copied.')}
 catch{let a=by('prompt');if(!a){a=document.createElement('textarea');a.readOnly=true;by('feedback').replaceChildren(a)}a.value=text;a.focus();a.select();if(!document.execCommand('copy'))a.before(t('Скопіюйте виділений текст.','Copy the selected text.'))}
}
function bindFiles(i){
 document.querySelectorAll('[data-file]').forEach(b=>b.onclick=()=>download(i,lang,b.dataset.file))
 if(by('quick'))by('quick').onclick=()=>copyText(brief(i))
}
function modulePage(i){
 const id=ids[i],link=ids[i+1]||'formats'
 main.innerHTML='<div class="pagehead"><a class="back" href="#formats">← '+t('Усі формати','All formats')+'</a><div class="eyebrow">0'+(i+1)+' / 06 · '+codes[i]+' · '+minutes[i]+t(' хв',' min')+'</div><h1>'+tr(names[i])+'</h1><p>'+tr(titlePair)+' · '+dataLabel()+'</p></div><div class="lab"><div><div id="run"></div><div class="under"><details><summary>'+t('Педагогічний задум і джерело','Instructional rationale and source')+'</summary><p>'+tr(research[i])+' <a class="link" target="_blank" rel="noopener" href="'+sourceLinks[i][1]+'">'+sourceLinks[i][0]+' →</a></p></details><div class="row"><a class="link" href="#'+(ids[i-1]||'home')+'">← '+(i?tr(names[i-1]):t('Головна','Home'))+'</a><a class="link" href="#'+link+'">'+(i===5?t('Усі формати','All formats'):tr(names[i+1]))+' →</a></div></div></div>'+resources(i)+'</div>'
 bindFiles(i)
 runModule(by('run'),lang,modules[i],session[id],s=>{session[id]=s})
}
function catalog(){
 main.innerHTML='<div class="pagehead"><div class="eyebrow">ContentCreator · 0.1.0</div><h1>'+t('Каталог типів контенту','Content type catalogue')+'</h1><p>'+t('60 типів у 14 групах. Шість типів мають робочі приклади, інші описано в каталозі.','60 types in 14 groups. Six have working examples. The others are catalogue entries.')+'</p></div><div class="filterbar"><input id="query" type="search" aria-label="'+t('Пошук','Search')+'" placeholder="'+t('Пошук за назвою або кодом','Search by title or code')+'"><select id="only" aria-label="'+t('Доступність','Availability')+'"><option value="all">'+t('Усі типи','All types')+'</option><option value="demo">'+t('Із демонстрацією','With examples')+'</option></select></div><div id="matches" role="status"></div><div id="groups" class="cards under"></div>'
 function filter(){
  const term=by('query').value.toLocaleLowerCase().trim()
  let n=0
  by('groups').innerHTML=families.map(f=>{
    const list=f.items.filter(item=>(by('only').value==='all'||codes.includes(item.id))&&[f.code,...f.names,item.id,...item.names].join(' ').toLocaleLowerCase().includes(term))
    n+=list.length
    return !list.length?'':'<article class="catalogitem"><span class="tag">'+f.code+'</span><h3>'+tr(f.names)+'</h3><ul>'+list.map(a=>{const i=codes.indexOf(a.id);return '<li>'+a.id+' · '+tr(a.names)+(i<0?'':'<br><a class="link" href="#'+ids[i]+'">'+t('Відкрити приклад','Open example')+' →</a>')+'</li>'}).join('')+'</ul></article>'
  }).join('')
  by('matches').textContent=t('Знайдено типів — ','Matching types — ')+n
 }
 by('query').oninput=by('only').onchange=filter;filter()
}

function createPage(){
 const i=Math.max(0,ids.indexOf(location.hash.split('/')[1]))
 main.innerHTML='<div class="pagehead"><div class="eyebrow">'+t('Для викладача','For educators')+'</div><h1>'+t('Створіть власне завдання','Design your own activity')+'</h1><p>'+t('Заповніть поля, скопіюйте промпт і передайте його ШІ разом зі скілом. Конструктор змінює текст запиту. Файли прикладу зберігають початкову тему.','Fill in the fields, then give your AI assistant the prompt and the skill. The form updates the prompt. Downloads retain the original topic.')+'</p></div><div class="lab"><div class="activity"><div class="formrow"><label>'+t('Формат','Format')+'<select id="format">'+names.map((x,k)=>'<option value="'+k+'" '+(i===k?'selected':'')+'>'+tr(x)+'</option>').join('')+'</select></label><label>'+t('Тема','Topic')+'<input type="text" id="topic"></label><label>'+t('Аудиторія','Audience')+'<input type="text" id="who"></label><label>'+t('Тривалість, хв','Duration, minutes')+'<input type="text" inputmode="numeric" id="time"></label></div><label>'+t('Очікуваний результат','Learning outcome')+'<textarea id="goal" rows="2"></textarea></label><h3>'+t('Ваш промпт','Your prompt')+'</h3><textarea id="prompt" aria-label="'+t('Промпт','Prompt')+'" rows="10"></textarea><div class="picks"><button id="copy" class="primary">'+t('Скопіювати промпт','Copy prompt')+'</button><a class="secondary" href="#'+ids[i]+'">'+t('Переглянути приклад','View example')+'</a></div><div id="feedback" role="status"></div></div>'+resources(i,false)+'</div>'
 const draft=session['draft'+lang]??={}
 const update=()=>{by('prompt').value=promptFor(i,lang,by('topic').value,by('who').value,by('time').value,by('goal').value);by('feedback').textContent=''}
 Object.entries({topic:tr(titlePair),who:tr(audiencePair),time:minutes[i],goal:tr(outcomes[i]).split('. ')[0]}).forEach(([k,v])=>{const key=k==='goal'||k==='time'?k+i:k;by(k).value=draft[key]??v;by(k).oninput=()=>{draft[key]=by(k).value;update()}})
 by('format').onchange=()=>{location.hash='create/'+ids[+by('format').value]}
 by('copy').onclick=()=>copyText(by('prompt').value)
 by('prompt').oninput=()=>by('feedback').textContent=''
 bindFiles(i);update()
}
function about(){
 main.innerHTML='<div class="pagehead"><div class="eyebrow">ContentCreator</div><h1>'+t('Як працює ця лабораторія','How this lab works')+'</h1></div><div class="activity">'+
 '<h2>'+tr(titlePair)+'</h2><p>'+t('Аудиторія — магістри ІТ та викладачі. Протягом приблизно 31 хвилини можна пройти всі шість форматів або обрати один. Мета — обґрунтувати вибір за двома критеріями й перевірити його за змінених умов.','Designed for IT master’s students and educators. Allow about 31 minutes for all six formats or pick just one. The aim is to justify a choice using two criteria and test it under changed conditions.')+'</p><p>'+t('Усі моделі та вимірювання синтетичні. Обираємо найбільшу якість серед моделей, що задовольняють ліміт затримки. У грі додається бюджет. Якість у балах не є виміряною точністю реальної системи.','All models and measurements are synthetic. Maximise quality among models meeting the latency cap. The game adds a budget. The quality score is not measured accuracy for any real system.')+'</p><h3>'+t('Як працювати з результатами','Using the results')+'</h3><p>'+t('На сайті дані спроби містяться лише в пам’яті поточної вкладки до перезавантаження. Для обліку імпортуйте SCORM 1.2 у LMS. Кожен пакет містить один формат однією мовою. Тест має поріг 80 %. Для інших форматів передається завершення.','The website keeps attempts only in memory until you reload the tab. For tracking, import SCORM 1.2 into an LMS. Each package covers one format in one language. The quiz pass mark is 80%. Other formats record completion.')+'</p><h3>'+t('Педагогічні орієнтири','Research informing the design')+'</h3><p>'+t('Джерела обґрунтовують окремі рішення. Навчальний ефект цих демонстрацій потребує апробації.','These sources inform individual design decisions. The demonstrations still need classroom evaluation.')+'</p><ol>'+sourceLinks.map(([name,url],i)=>'<li>'+tr(names[i])+' · <a class="link" target="_blank" rel="noopener" href="'+url+'">'+name+' →</a></li>').join('')+'</ol><div class="picks"><a class="primary" href="#formats">'+t('Відкрити формати','Explore formats')+'</a><a class="secondary" href="'+repo+'/blob/main/docs/research.md">'+t('Огляд джерел','Literature review (UK)')+' →</a></div></div>'
}
function routeRender(){
 navigation()
 const id=route(),i=ids.indexOf(id)
 if(i>=0)modulePage(i)
 else if(id==='catalog')catalog()
 else if(id==='create')createPage()
 else if(id==='about')about()
 else home()
 document.title=(i>=0?tr(names[i]):t('Типи навчального контенту','Learning formats'))+' · ContentCreator'
 if(id==='formats')by('show').scrollIntoView()
 else window.scrollTo(0,0)
 const h=main.querySelector(id==='formats'?'#show h2':'h1')
 if(h){h.tabIndex=-1;h.focus({preventScroll:true})}
}
document.querySelectorAll('[data-lang]').forEach(b=>b.onclick=()=>{
 lang=b.dataset.lang
 try{const url=new URL(location.href);url.searchParams.set('lang',lang);history.replaceState(null,'',url)}catch{}
 routeRender()
})
by('skip').onclick=e=>{e.preventDefault();main.focus();main.scrollIntoView()}
window.addEventListener('hashchange',routeRender)
routeRender()
