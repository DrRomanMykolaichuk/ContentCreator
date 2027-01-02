const repo='https://github.com/DrRomanMykolaichuk/ContentCreator'
const main=document.getElementById('main')
const by=id=>document.getElementById(id)
const session={}
let lang=new URLSearchParams(location.search).get('lang')==='en'?'en':'uk'
let route=()=>location.hash.slice(1).split('/')[0]||'home'
const t=(uk,en)=>lang==='uk'?uk:en
const tr=pair=>t(...pair)
const colors=['#d6e0ff','#cef1e5','#ffe3bc','#efdffd','#cef0f7','#f9d6da','#d5e3ff','#feefb8','#ffdbcb','#d2f0e6','#e8dfff','#d2ebfe','#ddff95','#e4dbff','#ffe3bd','#cdeee7','#cfdefe','#f9dce7','#d9f3b1','#d0eafc','#d9e7fc','#ceeee3','#fbe6b4','#ded5ff','#f6d3e1','#d9f0cd','#e8d9f8','#efe8ff','#cdeee7','#ffe3bc','#d4e1ff']
const githubLabel='GitHub'
const topicCardCodes=['B4','B5','V1','V3','V4','P1']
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
 if(i===6)s=rect(108,19,154,113,'white')+rect(108,19,154,29,blue)+rect(109,73,152,28,lime,0)+line('M108 48H262 M108 73H262 M108 101H262 M155 19V131 M210 19V131')+line('M122 84l6 6 12-11',ink,3)
 if(i===7)s=[0,1,2].map((k)=>rect(123+k*11,18+k*42,115,32,['white',lime,blue][k])+circle(142+k*11,34+k*42,5,ink)+line('M'+(157+k*11)+' '+(34+k*42)+'h53',ink,3)).join('')+line('M119 112H99V32H110 M104 26l7 6-7 6',ink,3)
 if(i===8)s=rect(129,16,107,116,'white')+line('M145 36h70 M145 52h53 M145 68h45 M145 84h44 M145 100h50',ink,3)+circle(219,87,33,lime)+line('M243 111l23 23 M209 77l20 20 M229 77l-20 20',ink,6)
 if(i===9)s=rect(132,12,107,128,blue,15)+rect(143,24,85,31,lime)+[0,1,2].map(k=>[0,1,2].map(j=>rect(144+30*j,66+22*k,22,16,k===2&&j===2?lime:'white',4)).join('')).join('')+line('M203 33v14 M213 33h7v14h-7Z',ink,3)
 if(i===10)s=line('M117 76h65 M182 76V32h66 M182 76v43h66',ink,4)+circle(117,76,18,'white')+circle(182,76,20,blue)+rect(229,14,38,38,lime)+rect(229,100,38,38,'white')+line('M239 33l6 6 12-14',ink,4)
 if(i===11)s=rect(115,16,122,119,'white')+line('M132 38h67 M132 56h75 M132 74h44 M132 92h58 M132 110h37',ink,3)+'<path d="M188 112l7-26 52-58 18 17-53 58Z" fill="'+lime+'"/>'+line('M195 86l17 17 M239 37l17 17',ink,3)
 if(i===12)s=circle(185,76,57,'white')+circle(185,76,41,blue)+line('M164 75l15 15 28-31','white',7)+line('M105 35h-21 M106 76h-38 M105 117H84 M265 35h21 M265 76h38 M265 117h21',ink,3)
 if(i===13)s=rect(97,35,87,98,blue)+rect(185,35,87,98,blue)+'<path d="M185 29Q150 9 106 26V119Q150 102 185 122Q220 102 263 119V26Q219 9 185 29Z" fill="white"/>'+line('M185 29v93 M121 52h44 M121 66h36 M121 80h40 M202 52h43 M202 66h34')+rect(218,17,19,31,lime,2)
 if(i===14)s=line('M139 36L226 113 M139 113L226 36 M139 75H226',ink,3)+[36,75,113].map((y,j)=>circle(134,y,14,['white',blue,lime][j])+rect(225,y-14,30,28,[lime,blue,'white'][j])).join('')
 if(i===15)s=rect(112,23,145,107,'white',14)+line('M130 46h108 M130 69h108 M130 92h74',ink,2)+rect(140,35,51,21,lime)+rect(181,58,30,22,blue)+circle(236,108,23,lime)+line('M225 107l8 9 14-17',ink,4)
 if(i===16)s='<path d="M105 25H223V91H146L119 110V91H105Z" fill="white"/><path d="M180 62H270V116H246V133L221 116H180Z" fill="'+blue+'"/>'+line('M123 45h68 M123 61h38')+[206,225,244].map(a=>circle(a,89,4,lime)).join('')
 if(i===17)s=line('M100 27V123H267 M100 65h167')+[31,66,89,57,44,75].map((h,j)=>rect(115+24*j,122-h,17,h,[lime,blue,'white'][j%3],4)).join('')+line('M114 63L135 39 168 50 205 29 244 42',ink,3)
 if(i===18)s=line('M110 107C90 19 221 14 178 82C155 130 275 145 252 36',ink,4)+circle(111,108,17,'white')+circle(178,81,17,blue)+circle(253,39,18,lime)+line('M253 36V12h23l-8 8 8 8h-23')
 if(i===19)s=line('M127 40L186 77 244 40 M186 77L132 119 M186 77L244 119',ink,4)+rect(104,25,48,28,'white')+rect(220,25,48,28,blue)+circle(186,77,21,lime)+rect(108,104,48,28,blue)+rect(220,104,48,28,'white')
 if(i===20)s=rect(113,14,144,125,blue)+rect(122,22,126,108,'white')+rect(158,12,55,18,lime)+[48,78,108].map(y=>line('M137 '+y+'l5 5 11-12 M166 '+y+'h66',ink,3)).join('')
 if(i===21)s=[32,76,120].map((y,n)=>rect(99,y-17,175,34,n===1?'white':blue)+rect(110,y-10,20,20,n===1?'white':lime,4)+line('M145 '+y+'h98',n===1?ink:'white',4)+(n===1?'':line('M114 '+y+'l5 5 9-11',ink,3))).join('')
 if(i===22)s=rect(87,24,196,103,'white')+line('M105 49h55 M222 49h42 M105 78h95 M105 106h28 M195 106h69')+rect(168,37,46,22,lime)+rect(209,66,55,22,blue)+rect(142,94,45,22,lime)
 if(i===23)s=line('M185 36V68H115V111M185 68H255V111M185 68V111')+rect(147,12,76,36,blue)+circle(115,116,22,lime)+circle(185,116,22,'white')+circle(255,116,22,'white')
 if(i===24)s=rect(97,92,77,43,blue)+rect(195,92,77,43,'white')+line('M185 18V59L124 83 M185 59L243 83')+circle(185,36,23,lime)+line('M173 36h24 M185 24v24')
 if(i===25)s='<path d="M156 18H211M166 18V65L119 123Q115 135 130 135H241Q255 135 248 123L201 65V18" fill="white"/><path d="M149 91H220L244 129H125Z" fill="'+blue+'"/>'+circle(177,76,10,lime)+circle(200,110,8,'white')
 if(i===26)s=rect(101,22,166,111,blue)+rect(109,16,147,108,'white')+line('M129 42H231M129 65H231M129 88H198')+'<path d="M231 81l49-49 15 15-49 49-23 8z" fill="'+lime+'"/>'
 if(i===27)s=rect(130,18,110,118,'white')+line('M148 42h66 M148 65h68 M148 82h61 M148 99h47',ink,3)
 if(i===28)s=line('M116 37h141M184 45v83')+[37,77,117].map((y,n)=>rect(141,y-11,87,25,[blue,'white',lime][n])).join('')
 if(i===29)s=rect(128,22,115,110,'white')+[48,77,105].map((y,n)=>circle(150,y,8,n===1?lime:'white')+line('M168 '+y+'h57',ink,3)).join('')
 if(i===30)s=rect(102,32,106,82,'white')+rect(173,53,94,73,blue)+line('M119 53h53 M119 73h35 M192 79h49 M192 98h36','white',4)
 const topicCard=topicCardCodes.indexOf(codes[i])
 if(topicCard>=0){
   const marker=(j,x,y)=>j%2?rect(x-11,y-11,22,22,lime,4):circle(x,y,11,blue)
   const horizontal=(y)=>line('M112 '+y+'H257',ink,3)
   s=[
     rect(113,19,146,111,'white')+[45,74,102].map((y,j)=>marker(j,143,y)+line('M165 '+y+'h72')).join(''),
     rect(104,25,161,104,'white')+line('M183 26v103 M121 49h44 M121 66h47 M200 48h44 M200 64h40')+rect(226,15,18,27,lime,2),
     [92,153,214].map((x,j)=>rect(x,42,61,69,j===2?lime:'white')+marker(j,x+30,68)+line('M'+(x+11)+' 93h39')).join(''),
     rect(105,25,160,103,'white')+rect(105,25,160,24,blue)+horizontal(72)+horizontal(99)+line('M152 25v103 M210 25v103'),
     horizontal(75)+[111,184,256].map((x,j)=>marker(j,x,75)+line('M'+x+' 61v-22')).join(''),
     rect(117,17,137,121,'white')+line('M134 37h88 M134 52h99 M134 111h84')+rect(136,67,95,31,lime)
   ][topicCard]
 }
 const medium=codes[i]
 if(studioCards.has(i)){
   const paper=rect(113,20,145,111,'white',12)
   const tick=(x,y)=>circle(x,y,19,lime)+line('M'+(x-9)+' '+y+'l7 7 12-15',ink,4)
   const arrows=line('M112 77h54m28 0h56 M154 67l12 10-12 10m84-20 12 10-12 10',ink,3)
   s=({
     T5:paper+rect(113,20,145,24,blue,8)+circle(127,32,4,lime)+line('M155 69l-17 16 17 16 M214 69l17 16-17 16 M192 60l-15 50',ink,5),
     T6:rect(105,25,139,76,'white',16)+line('M126 49h92 M126 65h51 M126 81h37')+rect(181,70,93,51,blue,14)+[208,227,246].map(x=>circle(x,95,5,lime)).join(''),
     W5:paper+line('M134 45h94 M134 66h48 M134 87h52 M134 108h39')+circle(223,82,32,lime)+line('M245 107l22 22 M207 81l12 12 21-25',ink,5),
     T7:paper+line('M132 48h42 M132 69h20 M132 90h31 M132 111h78')+rect(180,35,60,48,blue,8)+line('M210 44v17 M210 70v1','white',5)+tick(237,105),
     E5:line('M106 28v97h161',ink,3)+[47,80,29].map((h,j)=>rect(126+j*45,125-h,24,h,j===1?blue:'white',4)).join('')+line('M137 63l46-35 45 51',ink,3)+circle(137,63,7,lime)+circle(183,28,7,lime)+circle(228,79,7,lime),
     T8:arrows+rect(81,59,36,36,'white')+rect(168,59,36,36,blue)+tick(268,77)+line('M99 47v-19h87v19 M186 107v19h82v-19'),
     K5:rect(101,36,87,71,blue,10)+rect(118,21,125,90,'white')+line('M139 42h84 M139 54h56')+rect(101,68,164,66,lime,12)+tick(233,101)
   })[medium]
 }
 if(['M1','M2','M3','M4','P3','P4','P5'].includes(medium)){
   const bars=[18,43,69,27,56,40,20].map((h,j)=>rect(109+22*j,76-h/2,12,h,j%2?blue:lime,5)).join('')
   const screen=rect(107,20,155,108,'white')+line('M122 111H246',ink,3)
   const play='<path d="M173 52l33 20-33 20Z" fill="'+blue+'"/>'
   const stream=medium==='P4'?line('M186 107v13',ink,4)+circle(186,112,10,lime):circle(163,111,6,blue)
   s=({
     M1:screen+rect(124,40,114,15,blue,3)+line('M125 69h99 M125 83h70 M125 96h41'),
     M2:bars,
     M3:screen+play+stream,
     M4:rect(120,59,56,44,'white')+rect(197,37,54,44,lime)+line('M143 110Q163 121 196 88m-10 2 10-2-2 10'),
     P3:screen+rect(124,48,48,41,blue)+rect(189,48,52,41,lime)+line('m204 70 6 6 15-15'),
     P4:screen+play+stream,
     P5:rect(100,35,170,86,'white')+line('M185 37v82 M119 59h47 M119 73h44 M202 59h42 M202 73h39')+rect(216,28,20,31,lime,3)
   })[medium]
 }
 const family=medium[0]
 if(finalOrder.includes(medium)){
   const grid=(rows,cols)=>Array.from({length:rows*cols},(_,j)=>rect(112+(j%cols)*(146/cols),38+Math.floor(j/cols)*28,130/cols,20,j%3===0?lime:'white',3)).join('')
   const artMap={
     A:rect(103,22,164,108,'white')+line('M121 95l37-33 30 20 37-41 24 19')+circle(158,62,9,blue)+circle(225,41,9,lime),
     R:rect(102,51,166,45,'white')+line('M121 81h100 M130 61v16')+rect(229,60,25,26,lime,3),
     Q:rect(115,22,141,108,'white')+grid(3,3),
     T:rect(104,24,162,105,'white')+rect(104,24,162,24,blue)+grid(2,3),
     E:line('M120 24V119H255')+line('M136 103l24-12 21 4 24-26 16 3 28-34',blue,4)+circle(249,38,9,lime),
     F:grid(3,4),
     K:rect(119,18,130,117,'white')+line('M137 47h91 M137 70h91 M137 93h91 M137 111h64')+rect(177,88,35,9,lime,2),
     G:line('M183 67l-54 42m54-42 56 42m-104 0h105',blue,3)+circle(183,61,20,lime)+circle(129,109,18,'white')+circle(239,109,18,'white')
   }
   s=artMap[family]
 }
 return '<svg viewBox="0 0 370 152" aria-hidden="true"><g stroke="'+ink+'" stroke-width="2.1" stroke-linejoin="round">'+s+'</g></svg>'
}
function navigation(){
 by('nav').innerHTML=[['formats',t('Формати','Formats')],['catalog',t('Каталог','Catalogue')],['create',t('Створити','Create')],['about',t('Про проєкт','About')]].map(([id,title])=>'<a href="#'+id+'" '+(route()===id||id==='formats'&&(ids.includes(route())||route()==='labs')?'aria-current="page"':'')+'>'+title+'</a>').join('')
 document.documentElement.lang=lang;by('skip').textContent=t('До змісту','Skip to content')
 document.querySelectorAll('[data-lang]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.lang===lang)))
 by('footer').innerHTML='<span>ContentCreator · '+t('Інтерактивна лабораторія','Interactive lab')+'</span><a href="'+repo+'" target="_blank" rel="noopener">'+t('Вихідний код на GitHub','Source on GitHub')+' →</a>'
}
function dataPreview({plot,range,input,root,best,rows,quality,unit}){
 const ms=session.limit||spec.practiceCap
 const info=v=>{const b=best(rows,v);return '<div class="row"><strong>'+t('Яка модель виграє?','Which model wins?')+'</strong><span class="livebadge">'+b[0]+' · '+b[2]+'/100</span></div>'+plot(v)}
 input(el=>{session.limit=+el.value;by('limit-out').textContent=el.value+' '+unit;by('demo').innerHTML=info(+el.value)})
 return '<div id="demo" aria-live="polite">'+info(ms)+'</div>'+range('limit',t('Ліміт затримки','Latency limit'),...spec.slider,ms,' '+unit)+'<div class="mini">'+t('Змініть ліміт, щоб знайти найякіснішу допустиму модель.','Move the slider to find the highest-quality model within the limit.')+'</div>'
}
const serial=i=>String(i+1).padStart(2,'0')
const paths=[[0,1,6,13,20,27,28],[3,7,8,9,2,14,15,21,22,23,29],[4,5,10,17,18,24,25],[11,12,16,19,26,30]]
paths[0].push(...[...topicCardCodes,'M1','M2','M3','P5'].map(code=>codes.indexOf(code)))
paths[1].push(...['P3','P4'].map(code=>codes.indexOf(code)))
paths[2].push(codes.indexOf('M4'))
const finalTracks=[
 ['A1','A4','A5','A6'],['R4','T3','T4','F1','F3'],['E3'],['Q3','K3','G1','G2','G3','G4']
]
finalTracks.forEach((group,i)=>paths[i].push(...group.map(code=>codes.indexOf(code)).filter(n=>n>=0)))
paths.push([...studioCards.keys()])
const tracks=()=>[t('Розібратися','Explore'),t('Практикувати','Practise'),t('Експериментувати','Experiment'),t('Обґрунтувати','Justify'),t('Лабораторії Studio','Studio labs')]
const showScore=k=>session[k]?.done?session[k].score+'/100 · '+(session[k].passed?t('залік','passed'):t('повторити','retry')):'—'
function cards(){
 const count=ids.filter(id=>session[id]?.done).length
 const progress='<div class="progressbar"><span>'+t('Завершено вправ','Activities completed')+' <b>'+count+' / '+ids.length+'</b></span>'+
 '<a href="#quiz">'+t('Самоперевірка','Self-check')+' <b>'+showScore('quiz')+'</b></a><a href="#transfer">'+t('Перенесення','Transfer')+' <b>'+showScore('transfer')+'</b> →</a></div>'
 const filters='<div id="tracks" class="picks">'+[t('Усі','All'),...tracks()].map((v,k)=>'<button data-track="'+k+'" class="chip">'+v+' · '+(k?paths[k-1].length:ids.length)+'</button>').join('')+'</div>'
 return '<section class="section" id="show"><div class="row"><h2>'+t('Оберіть формат','Choose a format')+'</h2>'+progress+'</div>'+filters+'<div class="cards">'+ids.map((id,i)=>{
 const done=session[id]?.done,passed=session[id]?.passed
 return '<a class="card'+(studioCards.has(i)?' studio-card':'')+'" data-code="'+codes[i]+'" href="#'+id+'"><div class="visual" style="--tone:'+colors[i%colors.length]+'"><span class="num">'+serial(i)+(studioCards.has(i)?' · '+codes[i]:'')+'</span>'+art(i)+'</div><div class="cardbody"><h3>'+tr(names[i])+'</h3><p>'+tr(desc[i])+'</p><div class="cardfoot"><span class="'+(done?(passed===false?'done retry':'done'):'')+'">'+(done?(passed==null?'✓ '+t('Виконано','Done'):showScore(id)):minutes[i]+t(' хв',' min'))+'</span><span>'+t('Відкрити','Open')+' →</span></div></div></a>'
 }).join('')+'</div></section>'
}
function changeTrack(n){
 document.querySelectorAll('[data-track]').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.track===n)))
 document.querySelectorAll('#show .card').forEach((a,i)=>a.hidden=!!n&&!paths[n-1].includes(i))
}
function home(){
 const labsOnly=route()==='labs'
 main.innerHTML='<section class="hero"><div><div class="eyebrow">'+t('Інтерактивна лабораторія','Interactive lab')+'</div><h1>'+t('Навчання','Learning')+' <br><span>'+t('у '+ids.length+' форматах','in '+ids.length+' formats')+'</span></h1><p class="intro">'+t('Оберіть ШІ-модель за якістю та швидкістю, перевірте код або проведіть власний експеримент. Кожна картка відкриває вправу.','Compare AI models by quality and speed, test code or run an experiment. Each card opens a hands-on activity.')+'</p><div class="picks"><a class="primary" href="#lecture">'+t('Почати з лекції','Start the lecture')+' →</a><a href="#formats" class="secondary">'+t('Усі формати','All formats')+'</a><a class="secondary" href="#labs">'+t('Лабораторії Studio','Studio labs')+' · '+studioCards.size+'</a></div></div><div class="showcase" id="preview"></div></section>'+cards()+'<div class="panel spread"><div><h2>'+t('Хочете створити власний матеріал?','Ready to create your own activity?')+'</h2><p>'+t('Оберіть формат, налаштуйте завдання та завантажте готовий приклад і скіл для адаптації.','Choose a format, customise the brief and download a working example and a skill for adaptation.')+'</p></div><a href="#create" class="primary">'+t('Для викладача','For educators')+' →</a></div><small>'+dataLabel()+' · '+t('Прогрес зберігається у відкритій вкладці до перезавантаження.','Progress lasts until you reload this tab.')+'</small>'
 if(location.protocol!=='file:')main.querySelector('.hero .picks').insertAdjacentHTML('beforeend','<a class="secondary" href="studio.html?lang='+lang+'&amp;course=demo">'+t('Зібрати курс','Build a course')+' →</a><a class="secondary" href="studio.html?lang='+lang+'&amp;course=source">'+t('Studio 1.3 · Курс із джерела','Studio 1.3 · Course from source')+' →</a>')
 if(location.protocol!=='file:')main.querySelector('.hero .picks').insertAdjacentHTML('beforeend','<a class="secondary" href="studio.html?lang='+lang+'&amp;course=research">'+t('Дослідницький практикум','Research labs')+' →</a>')
 changeTrack(labsOnly?paths.length:history.state?.track||0)
 by('tracks').onclick=e=>{
   if(!e.target.dataset.track)return
   const n=+e.target.dataset.track
   changeTrack(n)
   // Keep the selected filter on Back. Only the labs have a dedicated link.
   const url=new URL(location.href)
   if(n===paths.length)url.hash='labs'
   else if(route()==='labs')url.hash='formats'
   history.replaceState({track:n},'',url)
 }
 runModule(by('preview'),lang,dataPreview,null,()=>{})
}
function resources(i,extra=true){
 const how=studioCards.has(i)
  ?t('HTML відкривається у браузері. Імпортуйте ZIP SCORM у LMS без розпакування. Для адаптації розпакуйте скіл і відкрийте у Studio копію references/uk.json або references/en.json.','Open the HTML in a browser. Import the SCORM ZIP into your LMS as is. To adapt the exercise, extract the skill and open a copy of references/en.json or references/uk.json in Studio.')
  :t('HTML працює у браузері. Завантажте ZIP SCORM у LMS без розпакування. Скіл містить обидві мови, вихідні файли, перевірку й команду складання. Розпакуйте його та відкрийте папку в середовищі з підтримкою Agent Skills.','Open HTML in a browser. Import the SCORM ZIP into your LMS as is. Each bilingual skill contains source files, examples, a build script and an independent check. Extract it and use the folder in an Agent Skills environment.')
 return '<aside class="sheet"><h2>'+t('Для викладача','For educators')+'</h2><p>'+tr(outcomes[i])+'</p><hr><div class="label">'+t('Завантажити приклад','Download example')+' · '+lang.toUpperCase()+'</div>'+[['html',t('Автономний HTML','Offline HTML'),'.html'],['scorm','SCORM 1.2','.zip'],['skill',t('Скіл UK + EN','Skill UK + EN'),'.zip']].map(([key,title,ext])=>'<button class="asset" data-file="'+key+'">'+title+'<span>↓ '+ext+'</span></button>').join('')+'<details><summary>'+t('Як використовувати','How to use')+'</summary><p>'+how+'</p></details>'+(extra?'<a href="#create/'+ids[i]+'" class="primary">'+t('Змінити тему','Change topic')+' →</a><button class="link" id="quick">'+t('Скопіювати промпт','Copy prompt')+'</button><div id="feedback" role="status"></div>':'')+'<a class="link" href="'+repo+'/tree/main/'+(studioCards.has(i)?'studio/web':'site')+'" target="_blank" rel="noopener">'+t('Вихідний код','Source files')+' →</a></aside>'
}
function brief(i){
 const sample=labsExample(i)
 return promptFor(i,lang,sample?.title||tr(titlePair),sample?.audience||tr(audiencePair),minutes[i],tr(outcomes[i]).split('. ')[0])
}
async function copyText(text){
 try{await navigator.clipboard.writeText(text);by('feedback').textContent=t('Промпт скопійовано.','Prompt copied.')}
 catch{let a=by('prompt');if(!a){a=document.createElement('textarea');a.readOnly=true;by('feedback').replaceChildren(a)}a.value=text;a.focus();a.select();if(!document.execCommand('copy'))a.before(t('Скопіюйте виділений текст.','Copy the selected text.'))}
}
function bindFiles(i){
 document.querySelectorAll('[data-file]').forEach(b=>b.onclick=()=>{
  try{download(i,lang,b.dataset.file)}
  catch(e){by('feedback').textContent=t('Експорт зупинено. Перевірте дані. ','Export blocked. Check the data. ')+e.message}
 })
 if(by('quick'))by('quick').onclick=()=>copyText(brief(i))
}
function labsExample(i){
 return studioCards.has(i)?tr(studioCards.get(i).examples):null
}
function modulePage(i){
 const id=ids[i],link=ids[i+1]||'formats',example=labsExample(i)
 const context=example?example.title:tr(titlePair)
 const details=example?'':'<details><summary>'+t('Педагогічний задум і джерело','Instructional rationale and source')+'</summary><p>'+tr(research[i])+' <a class="link" target="_blank" rel="noopener" href="'+sourceLinks[i][1]+'">'+sourceLinks[i][0]+' →</a></p></details>'
 main.innerHTML='<div class="pagehead"><a class="back" href="#formats">← '+t('Усі формати','All formats')+'</a><div class="eyebrow">'+serial(i)+' / '+ids.length+' · '+codes[i]+' · '+minutes[i]+t(' хв',' min')+'</div><h1>'+tr(names[i])+'</h1><p>'+context+' · '+dataLabel()+'</p></div><div class="lab"><div><div id="run"></div><div class="under">'+details+'<div class="row"><a class="link" href="#'+(ids[i-1]||'home')+'">← '+(i?tr(names[i-1]):t('Головна','Home'))+'</a><a class="link" href="#'+link+'">'+(i===ids.length-1?t('Усі формати','All formats'):tr(names[i+1]))+' →</a></div></div></div>'+resources(i)+'</div>'
 if(location.protocol!=='file:')main.querySelector('.sheet')?.insertAdjacentHTML('afterbegin','<a class="primary" href="studio.html?lang='+lang+'&amp;course=source">'+t('Studio 1.3 · Курс із джерела','Studio 1.3 · Course from source')+'</a><a class="secondary" href="studio.html?lang='+lang+'&amp;format='+codes[i]+'">'+t('Редагувати у Studio','Edit in Studio')+' →</a>')
 bindFiles(i)
 if(example){
   const host=by('run')
   host.className='activity studio-demo'
   labs.mount(host,example,s=>{session[id]=s})
   return
 }
 runModule(by('run'),lang,modules[i],session[id],s=>{session[id]=s
   if(id!=='transfer'&&s.done&&!by('toExam'))by('run').insertAdjacentHTML('afterend','<a class="examlink" id="toExam" href="#transfer">'+t('Перевірити себе на нових даних','Test yourself on fresh data')+' →</a>')
   if(!s.done)by('toExam')?.remove()
 })
}
function catalog(){
 const linked=location.protocol!=='file:'
 const groups=families
 const total=groups.reduce((n,f)=>n+f.items.length,0)
 main.innerHTML='<div class="pagehead"><div class="eyebrow">ContentCreator · 0.3.0</div><h1>'+t('Каталог типів контенту','Content type catalogue')+'</h1><p>'+total+t(' форматів у ',' formats in ')+groups.length+t(' групах',' groups')+'</p></div><div class="filterbar"><input id="query" type="search" aria-label="'+t('Пошук','Search')+'" placeholder="'+t('Пошук за назвою або кодом','Search by title or code')+'"><select id="only" aria-label="'+t('Доступність','Availability')+'"><option value="all">'+t('Усі типи','All types')+'</option><option value="demo">'+t('Із демонстрацією','With examples')+'</option></select></div><div id="matches" role="status"></div><div id="groups" class="cards under"></div>'
 if(linked)main.querySelector('.pagehead').insertAdjacentHTML('beforeend','<a class="secondary" href="studio.html?lang='+lang+'&amp;course=research">'+t('Дослідницький практикум · 6 етапів','Research labs · 6 activities')+' →</a>')
 function filter(){
  const term=by('query').value.toLocaleLowerCase().trim()
  let n=0
  by('groups').innerHTML=groups.map(f=>{
    const list=f.items.filter(item=>(by('only').value==='all'||codes.includes(item.id))&&[f.code,...f.names,item.id,...item.names].join(' ').toLocaleLowerCase().includes(term))
    n+=list.length
    return !list.length?'':'<article class="catalogitem"><span class="tag">'+f.code+'</span><h3>'+tr(f.names)+'</h3><ul>'+list.map(a=>{const i=codes.indexOf(a.id);return '<li>'+a.id+' · '+tr(a.names)+'<br><a class="link" href="#'+ids[i]+'">'+t('Відкрити приклад','Open example')+' →</a>'+(linked&&studioCards.has(i)?'<br><a class="link" href="studio.html?lang='+lang+'&amp;format='+a.id+'">'+t('Редагувати у Studio','Edit in Studio')+' →</a>':'')+'</li>'}).join('')+'</ul></article>'
  }).join('')
  by('matches').textContent=t('Знайдено типів — ','Matching types — ')+n
 }
 by('query').oninput=by('only').onchange=filter;filter()
}

function createPage(){
 const i=Math.max(0,ids.indexOf(location.hash.split('/')[1]))
 main.innerHTML='<div class="pagehead"><div class="eyebrow">'+t('Для викладача','For educators')+'</div><h1>'+t('Створіть власне завдання','Design your own activity')+'</h1><p>'+t('Заповніть поля, скопіюйте промпт і передайте його ШІ разом зі скілом. Конструктор змінює текст запиту. Файли прикладу зберігають початкову тему.','Fill in the fields, then give your AI assistant the prompt and the skill. The form updates the prompt. Downloads retain the original topic.')+'</p></div><div class="lab"><div class="activity"><div class="formrow"><label>'+t('Формат','Format')+'<select id="format">'+names.map((x,k)=>'<option value="'+k+'" '+(i===k?'selected':'')+'>'+tr(x)+'</option>').join('')+'</select></label><label>'+t('Тема','Topic')+'<input type="text" id="topic"></label><label>'+t('Аудиторія','Audience')+'<input type="text" id="who"></label><label>'+t('Тривалість, хв','Duration, minutes')+'<input type="number" min="1" max="240" step="1" id="time"></label></div><div class="formrow"><label>'+t('Обмеження задачі','Case constraints')+'<input type="text" id="domainLimits"></label><label>'+t('Одиниці вимірювання','Units')+'<input type="text" id="units"></label></div><label>'+t('Очікуваний результат','Learning outcome')+'<textarea id="goal" rows="2"></textarea></label><h3>'+t('Ваш промпт','Your prompt')+'</h3><textarea id="prompt" aria-label="'+t('Промпт','Prompt')+'" rows="10"></textarea><div class="picks"><button id="copy" class="primary">'+t('Скопіювати промпт','Copy prompt')+'</button><a class="secondary" href="#'+ids[i]+'">'+t('Переглянути приклад','View example')+'</a></div><div id="feedback" role="status"></div></div>'+resources(i,false)+'</div>'
 const sample=labsExample(i)
 const draft=session['draft'+lang+(sample?codes[i]:'')]??={}
 const update=()=>{
  const msg=promptFor(i,lang,by('topic').value,by('who').value,by('time').value,by('goal').value,by('domainLimits').value,by('units').value)
  by('prompt').value=msg
  by('prompt').disabled=by('copy').disabled=!msg
  by('feedback').textContent=msg?'':t('Заповніть усі поля. Тривалість — від 1 до 240 цілих хвилин.','Fill in every field. Enter 1 to 240 whole minutes.')
 }
 Object.entries({topic:sample?.title||tr(titlePair),who:sample?.audience||tr(audiencePair),domainLimits:'',units:'',time:minutes[i],goal:tr(outcomes[i]).split('. ')[0]}).forEach(([k,v])=>{const key=k==='goal'||k==='time'?k+i:k;by(k).value=draft[key]??v;by(k).oninput=()=>{draft[key]=by(k).value;update()}})
 by('format').onchange=()=>{location.hash='create/'+ids[+by('format').value]}
 by('copy').onclick=()=>copyText(by('prompt').value)
 by('prompt').oninput=()=>by('feedback').textContent=''
 main.insertAdjacentHTML('beforeend','<section class="panel spread"><div><h2>'+t('Комплект скілів · ','Skill bundle · ')+ids.length+'</h2><p>'+t('Двомовні інструкції та приклади. Для лабораторій Studio відкрийте JSON у редакторі. Для повторного складання інших прикладів потрібні Node.js 18+ та Python 3.9+.','Bilingual instructions and examples. Open the lab JSON files in Studio. Rebuild other examples with Node.js 18+ and Python 3.9+.')+'</p></div><button data-file="all" class="primary">'+t('Завантажити комплект','Download bundle')+' ↓</button></section>')
 if(location.protocol!=='file:')main.querySelector('.pagehead').insertAdjacentHTML('afterend','<section class="panel spread"><div><h2>ContentCreator Studio 1.3</h2><p>'+t('Створіть курс із джерела. Studio добирає серед 67 форматів, генерує ситуації та перевіряє залік перед експортом SCORM.','Build from one source. Studio selects from 67 formats, creates decision cases and reviews the assessment before SCORM export.')+'</p></div><div class="picks"><a class="primary" href="studio.html?lang='+lang+'&amp;course=source">'+t('Studio 1.3 · Курс із джерела','Studio 1.3 · Course from source')+'</a><a class="secondary" href="studio.html?lang='+lang+'&amp;format='+codes[i]+'">'+t('Редактор','Edit lesson')+'</a><a class="secondary" href="studio.html?lang='+lang+'&amp;course=demo">'+t('Курс SCORM','SCORM course')+'</a></div></section>')
 bindFiles(i);update()
}
function about(){
 main.innerHTML='<div class="pagehead"><div class="eyebrow">ContentCreator</div><h1>'+t('Як працює ця лабораторія','How this lab works')+'</h1></div><div class="activity">'+
 '<p>'+t('Серед '+ids.length+' форматів є '+(ids.length-studioCards.size)+' вправ із вибору моделі, лабораторія коду й шість дослідницьких вправ.','The '+ids.length+' formats include '+(ids.length-studioCards.size)+' decision activities, a code lab and six research activities.')+' <a class="link" href="#labs">'+t('Відкрити лабораторії Studio','Open Studio labs')+' →</a></p>'+
 '<h2>'+tr(titlePair)+'</h2><p>'+t('Аудиторія — магістри ІТ та викладачі. Оберіть формат із каталогу або пройдіть короткий маршрут за 21 хвилину. Мета — обґрунтувати вибір за двома критеріями й перевірити його за змінених умов.','Designed for IT master’s students and educators. Pick one of '+ids.length+' formats or try the 21-minute route. The aim is to justify a choice using two criteria and test it under changed conditions.')+'</p><p>'+t('Усі моделі та вимірювання синтетичні. Обираємо найбільшу якість серед моделей, що задовольняють ліміт затримки. У грі додається бюджет. Якість у балах не є виміряною точністю реальної системи.','All models and measurements are synthetic. Maximise quality among models meeting the latency cap. The game adds a budget. The quality score is not measured accuracy for any real system.')+'</p><h3>'+t('Як працювати з результатами','Using the results')+'</h3><p>'+t('На сайті дані спроби містяться лише в пам’яті поточної вкладки до перезавантаження. Для обліку імпортуйте SCORM 1.2 у LMS. Кожен пакет містить один формат однією мовою. Q1 вимагає 80 % і правильної першої відповіді на останнє питання. Q2 вимагає 4/4. Решта фіксує завершення. Оцінки тренування та перенесення відображаються окремо.','The website keeps attempts only in memory until you reload the tab. For tracking, import SCORM 1.2 into an LMS. Each package covers one format in one language. Q1 requires 80% and a correct first answer on the last item. Q2 requires 4/4. Other formats track completion.')+'</p><h3>'+t('Короткий маршрут','Short path')+'</h3><div class="picks">'+[0,3,4,12].map(i=>'<a class="chip" href="#'+ids[i]+'">'+tr(names[i])+' →</a>').join('')+'</div><h3>'+t('Педагогічні орієнтири','Research informing the design')+'</h3><p>'+t('Джерела обґрунтовують окремі рішення. Навчальний ефект цих демонстрацій потребує апробації.','These sources inform individual design decisions. The demonstrations still need classroom evaluation.')+'</p><ol>'+sourceLinks.map(([name,url],i)=>'<li>'+tr(names[i])+' · <a class="link" target="_blank" rel="noopener" href="'+url+'">'+name+' →</a></li>').join('')+'</ol><div class="picks"><a class="primary" href="#formats">'+t('Відкрити формати','Explore formats')+'</a><a class="secondary" href="'+repo+'/blob/main/docs/research.md">'+t('Огляд джерел','Literature review (UK)')+' →</a></div></div>'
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
 const gallery=id==='formats'||id==='labs'
 if(gallery)by('show').scrollIntoView()
 else window.scrollTo(0,0)
 const h=main.querySelector(gallery?'#show h2':'h1')
 if(h){h.tabIndex=-1;h.focus({preventScroll:true})}
}
document.querySelectorAll('[data-lang]').forEach(b=>b.onclick=()=>{
 lang=b.dataset.lang
 try{const url=new URL(location.href);url.searchParams.set('lang',lang);history.replaceState(history.state,'',url)}catch{}
 routeRender()
})
document.addEventListener('click',e=>{
 if(e.target.closest('a[href="#formats"]')&&route()==='formats'){
   history.replaceState(null,'')
   changeTrack(0)
   by('show').scrollIntoView()
 }
})
by('skip').onclick=e=>{e.preventDefault();main.focus();main.scrollIntoView()}
window.addEventListener('hashchange',routeRender)
routeRender()
