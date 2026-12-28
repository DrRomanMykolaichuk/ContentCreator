// Standalone learner runtime. Content is data and never executed as markup or code.
function runModule(root,lang,fn,saved,commit,api=false,locked=false){
 const t=(u,e)=>lang==='uk'?u:e
 const d=spec,graded=d.mode==='score',bs=d.blocks
 const labBlock=bs.find(v=>v.type==='lab')
 function bodyText(text){
   if(!labBlock||!text.includes('\n    '))return p(text)
   const content=node('div')
   for(const part of text.split(/\n\n/)){
     if(part.startsWith('    ')){
       const block=node('pre',null,'snippet')
       part.split('\n').forEach((line,i)=>{
         if(i)block.append(document.createTextNode('\n'))
         block.append(node(i===0?'span':'code',line.slice(4)))
       })
       content.append(block)
     }else content.append(p(part))
   }
   return content
 }
 const empty=()=>({n:spec.start||0,hits:[],done:false,score:null})
 let s=saved||empty()
 let notes={}
 const node=(tag,txt,cls)=>{let x=document.createElement(tag);if(txt!=null)x.textContent=txt;if(cls)x.className=cls;return x}
 const p=(txt,cls)=>node('p',txt,cls)
 function btn(txt,f,cls=''){let x=node('button',txt,cls);x.type='button';x.onclick=f;return x}
 function group(){return node('div',null,'row')}
 function label(title,field){let a=node('label',title);a.append(field);return a}
 function select(a){
  let x=node('select');x.add(new Option(t('Оберіть…','Choose…'),''));a.forEach(v=>x.add(new Option(v,v)));return x
 }
 function shuffle(list){let a=list.slice();for(let i=a.length-1;i>0;i--){let j=Math.floor(Math.random()*(i+1));[a[i],a[j]]=[a[j],a[i]]}if(a.length>1&&a.every((v,i)=>v===list[i]))a.push(a.shift());return a}
 function scoreKey(b){
  let r=b.rows?cells(b.rows):[]
  switch(b.type){
   case 'single':case 'multi':case 'pause':return keys(b.key).map(i=>lines(b.options)[i-1]).join(', ')
   case 'chart':return r[+b.key-1].join(' · ')
   case 'short':return lines(b.rows).join(' / ')
   case 'numeric':return b.key+' '+b.unit+' ± '+b.tolerance
   case 'order':case 'code':return lines(b.rows).join(' → ')
   case 'gap':return r.map(z=>z[0].replace('___',z[1])).join('\n')
   case 'match':case 'links':return r.map(row=>row.join(' → ')).join('\n')
   default:return ''
  }
 }
 const credit=b=>d.chapters?b.credit:graded&&gradeTypes.includes(b.type)
 const count=bs.filter(credit).length
 function roadmap(index,complete=false){
   const part=d.chapters[index]
   const holder=node('details',null,'outline')
   holder.append(node('summary',complete?t('Результати за елементами','Results by element'):t('Маршрут курсу','Course outline')+' · '+(index+1)+' / '+d.chapters.length))
   const list=node('ol')
   d.chapters.forEach((x,i)=>{
     const tests=bs.slice(x.start,x.start+x.length).filter(credit).length
     const right=s.hits.slice(x.start,x.start+x.length).filter(v=>v===1).length
     const badge=complete&&tests?right+' / '+tests:tests?t('оцінювання','scored'):t('практика','practice')
     let li=node('li',(complete||i<index?'✓ ':i===index?'→ ':'')+x.title+' · '+badge)
     if(i===index&&!complete)li.setAttribute('aria-current','step')
     list.append(li)
   })
   holder.append(list);holder.open=complete
   if(complete){root.append(holder);return}
   const pane=node('section',null,'unit')
   pane.append(holder,p(part.code+' · '+part.name+' · '+part.minutes+t(' хв',' min'),'cap'),node('h3',part.title),p(part.goal),p(t('Блок ','Block ')+(s.n-part.start+1)+' / '+part.length,'meta'))
   if(graded&&part.start===0&&s.n===0)pane.append(p(t('Для заліку потрібно правильних відповідей — ','Correct responses required to pass · ')+Math.ceil(count*d.pass/100)+' / '+count,'meta'))
   if(labBlock){
     const strip=node('div',null,'shortcuts');strip.setAttribute('aria-hidden','true')
     d.chapters.forEach((_,i)=>strip.append(node('i',null,i<index?'past':i===index?'here':'')))
     pane.prepend(strip)
   }
   root.prepend(pane)
 }
 const status=(x,ok)=>{x.className=ok?'yes':'no';x.hidden=false}
 function summary(){
  root.replaceChildren(node('h2',s.done?t('Завершено','Completed'):t('Перегляд','Review')))
  if(s.done&&graded)root.append(p((s.passed?t('Зараховано','Passed'):t('Не зараховано','Not passed'))+' · '+s.score+'/100','summary'))
  if(s.done&&!graded)root.append(p(t('Практику завершено. Бали не виставляються.','Practice completed. No grade is assigned.')))
  if(d.chapters&&s.done)roadmap(0,true)
  if(graded&&s.done)bs.forEach((b,i)=>{if(credit(b)){
   const v=node('details');v.append(node('summary',(s.hits[i]?'✓ ':'× ')+b.title),p(scoreKey(b)),p(b.feedback||''));root.append(v)
  }})
  if(Object.values(notes).some(v=>v.trim())){
   let text=Object.entries(notes).filter(([,v])=>v.trim()).map(([i,v])=>bs[+i].title+'\n'+v).join('\n\n')
   root.append(node('h3',t('Ваші записи','Your notes')),p(text),btn(t('Зберегти TXT','Save TXT'),()=>{
    let a=node('a');a.href=URL.createObjectURL(new Blob([text],{type:'text/plain'}));a.download='notes.txt';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),15000)
   }))
  }
  if(!api)root.append(btn(t('Пройти ще раз','Try again'),()=>{s=empty();notes={};render()},'main'))
  if(locked&&!s.done)root.append(p(t('У LMS доступний лише перегляд.','This LMS session is read-only.')))
 }
 function render(){
  if(locked||s.done||!bs[s.n])return summary()
  let b=bs[s.n],k=b.type,r=b.rows?cells(b.rows):[],marked=credit(b)
  let box=node('div',null,'box'),next=btn(s.n===bs.length-1?t('Завершити','Finish'):t('Далі →','Next →'),advance,'main')
  next.id='next';let msg=p('');msg.id='msg';msg.setAttribute('role','status');msg.hidden=true
  let caption=node('h2',b.title);caption.tabIndex=-1
  let progress=node('progress');progress.max=bs.length;progress.value=s.n+1;progress.setAttribute('aria-label',t('Поступ','Progress'))
  root.replaceChildren(p((s.n+1)+' / '+bs.length+' · '+(graded?(marked?t('Оцінюється','Scored'):t('Практика','Practice')):t('Практика без бала','Ungraded practice')),'meta'),progress,caption,bodyText(b.body),box,msg,next)
  if(d.chapters){
    const j=d.chapters.findIndex(x=>x.start+x.length>s.n)
    roadmap(j)
    if(d.chapters[j+1]?.start===s.n+1)next.textContent=t('Наступний елемент →','Next element →')
  }
  let ready=()=>true,before=()=>{},close=()=>{}
  function err(str=t('Спочатку виконайте завдання.','Complete this step first.')){status(msg,false);msg.textContent=str}
  function note(str){status(msg,true);msg.textContent=str}
  function advance(){
   if(!ready()){err();return}
   before();close();s.n++
   if(s.n>=bs.length){
    s.done=true
    if(graded){const right=s.hits.filter(v=>v===1).length;s.score=Math.floor(right*10000/count)/100;s.passed=right*100>=d.pass*count}
   }
   commit(s);render()
   if(!spec.preview){window.scrollTo(0,0);let h=root.querySelector('h2');if(h){h.tabIndex=-1;h.focus({preventScroll:true})}}
  }
  function readOnly(panel){for(let el of panel.querySelectorAll('input,textarea,select,button'))el.disabled=true}
  function check(panel,judge,explain=b.feedback||'',retry=false,after=null){
    let accepted=false
    ready=()=>accepted
    next.disabled=true
    const action=btn(t('Перевірити','Check'),()=>{
      let result=judge()
      if(result==null)return err()
      let correct=!!result
      if(!correct&&retry){err(t('Спробуйте ще. ','Try again. ')+explain);return}
      if(marked){s.hits[s.n]=+correct;commit(s)}
      readOnly(panel)
      if(marked)note(t('Відповідь прийнято. Розбір наприкінці.','Submitted. Review follows at the end.'))
      else {
       status(msg,correct)
       msg.textContent=(correct?t('Правильно. ','Correct. '):t('Потрібне виправлення. ','Review your answer. '))+(correct?'':scoreKey(b)+'\n')+explain
      }
      action.disabled=true;accepted=true;next.disabled=false
      if(after)after()
    },'check')
    action.id='check';panel.append(action)
  }
  function options(host,values,multi=false){
   const fields=values.map((v,i)=>{let el=node('input');el.type=multi?'checkbox':'radio';el.name='answer';el.value=String(i+1)
    let l=node('label',null,'option');l.append(el,node('span',v));host.append(l);return el})
   return ()=>fields.filter(f=>f.checked).map(f=>+f.value)
  }
  function choice(panel,after){
    const get=options(panel,lines(b.options),k==='multi')
    check(panel,()=>{let v=get(),goal=keys(b.key);return v.length?v.length===goal.length&&v.every(n=>goal.includes(n)):null},b.feedback,k==='gate',after)
  }
  function collect(fields){
   ready=()=>fields.every(f=>!!f.value.trim())
   before=()=>{notes[s.n]=fields.map(f=>f.parentNode.firstChild.textContent+'\n'+f.value.trim()).join('\n')}
   box.append(p(t('Текст залишиться в цій вкладці до перезавантаження. Наприкінці його можна зберегти. У LMS зберігається лише поступ.','Notes stay in this tab until reload. Save them at the end. The LMS receives progress only.'),'meta'))
  }
  if(marked&&[0,1].includes(s.hits[s.n])){
    note(t('Відповідь уже збережено. Перейдіть далі.','Your response was recorded. Continue to the next step.'))
    return
  }
  if(typeof researchPlayer==='function'&&['promptLab','debugLab','workflowLab','verifyAI','experimentLab','portfolioLab'].includes(k)){
    next.disabled=true
    ready=()=>!!notes[s.n]
    const previous=Object.entries(notes).filter(([i])=>+i<s.n&&bs[i].type!=='portfolioLab').map(([i,v])=>bs[i].title+'\n'+v)
    researchPlayer({b,box,t,r,node,p,label,btn,shuffle,group,err,note,previous,record(text){
      next.disabled=!text
      if(text)notes[s.n]=text
      else delete notes[s.n]
    }})
    return
  }
  if(k==='lab'){
    next.disabled=true
    compareLab(box,b,lang,(ok,code)=>{next.disabled=!ok;ready=()=>ok
      if(ok)notes[s.n]=code
      else delete notes[s.n]
    })
    return
  }
  if(k==='text')return
  if(k==='list'||k==='flow'||k==='timeline'){
   let ol=node('ol',null,k);r.forEach((row,i)=>{let li=node('li',row.join(' · '));ol.append(li)});box.append(ol)
  }else if(k==='terms'){
    let f=node('input');box.append(label(t('Шукати','Search'),f))
    let all=r.map(row=>{let a=node('details');a.append(node('summary',row[0]),p(row[1]));box.append(a);return a})
    f.oninput=()=>all.forEach(el=>{el.hidden=!norm(el.textContent).includes(norm(f.value))})
  }else if(k==='check'){
    const get=options(box,lines(b.rows),true);ready=()=>get().length===r.length
  }else if(k==='table'||k==='explore'){
    let table=node('table'),wrap=node('div',null,'scroll'),f=node('input'),order=0
    if(k==='explore')box.append(label(t('Фільтр','Filter'),f))
    function refresh(){
      let h=node('tr');r[0].forEach((v,i)=>{let th=node('th');th.scope='col'
       if(k==='explore')th.append(btn(v+(Math.abs(order)===i+1?order>0?' ↑':' ↓':''),()=>{order=order===i+1?-i-1:i+1;refresh()}))
       else th.textContent=v
       h.append(th)})
      table.replaceChildren(h)
      let filtered=r.slice(1).filter(row=>norm(row.join(' ')).includes(norm(f.value)))
      let idx=Math.abs(order)-1
      if(order)filtered.sort((x,y)=>x[idx].localeCompare(y[idx],lang,{numeric:true})*Math.sign(order))
      for(const row of filtered){let tr=node('tr');row.forEach(v=>tr.append(node('td',v)));table.append(tr)}
    }
    f.oninput=refresh;wrap.append(table);box.append(wrap);refresh()
  }else if(k==='bars'||k==='chart'){
    let max=Math.max(...r.map(v=>+v[1]),1)
    for(const [i,row] of r.entries()){
      let v=node(k==='chart'?'label':'div',null,'bar')
      if(k==='chart'){let el=node('input');el.type='radio';el.name='bar';el.value=String(i+1);v.append(el)}
      let meter=node('meter');meter.max=max;meter.value=+row[1];meter.setAttribute('aria-label',row[0])
      v.append(node('span',row[0]),meter,node('b',row[1]));box.append(v)
    }
    if(k==='chart')check(box,()=>{let v=box.querySelector('input:checked');return v?+v.value===+b.key:null})
  }else if(k==='slides'||k==='motion'){
    let i=0,viewed=new Set(),pane=node('div',null,'slide'),nav=group()
    const prev=btn('←',()=>go(i-1)),more=btn('→',()=>go(i+1))
    prev.setAttribute('aria-label',t('Назад','Back'));more.setAttribute('aria-label',t('Вперед','Forward'))
    function go(n){i=n;viewed.add(i);prev.disabled=i===0;more.disabled=i===r.length-1
     pane.replaceChildren(p((i+1)+' / '+r.length,'meta'),node('h3',r[i][0]),p(r[i][1]))
     if(k==='motion'&&!matchMedia('(prefers-reduced-motion: reduce)').matches)pane.animate([{transform:'translateX(-12%)',opacity:0},{transform:'none',opacity:1}],{duration:540})
    }
    pane.setAttribute('aria-live','polite');nav.append(prev,more);box.append(pane,nav)
    if(k==='motion'){
      const auto=btn(t('Відтворити','Play'),()=>{go(0);auto.disabled=true;let id=setInterval(()=>{if(i<r.length-1)go(i+1);else close()},1700);close=()=>{clearInterval(id);auto.disabled=false}})
      nav.append(auto,btn(t('Зупинити','Stop'),()=>close()))
    }
    go(0);ready=()=>viewed.size===r.length
  }else if(k==='predict'||k==='reflect'||k==='form'){
    const fs=(k==='form'?lines(b.rows):[t('Ваша відповідь','Your answer')]).map(title=>{let el=node('textarea');el.maxLength=2400;box.append(label(title,el));return el})
    collect(fs)
    if(k!=='form'){
      next.disabled=true
      box.append(btn(t('Зафіксувати й порівняти','Commit and compare'),()=>{if(!fs[0].value.trim())return err()
        readOnly(box);note(b.feedback);next.disabled=false},'check'))
    }
  }else if(['single','multi','gate'].includes(k))choice(box)
  else if(k==='numeric'||k==='short'){
    let input=node('input');input.maxLength=240
    box.append(label(k==='numeric'?b.unit+' (± '+b.tolerance+')':t('Відповідь','Answer'),input))
    check(box,()=>{
      if(!input.value.trim())return null
      if(k==='short')return lines(b.rows).map(norm).includes(norm(input.value))
      let raw=input.value.trim().replace(',','.')
      return /^[+-]?(\d+(\.\d*)?|\.\d+)$/.test(raw)&&Math.abs(Number(raw)-Number(b.key))<=Number(b.tolerance)+Number.EPSILON*4*Math.max(1,Math.abs(Number(b.key)))
    })
  }else if(k==='order'||k==='code'){
    const bank=node('div'),ol=node('ol'),values=lines(b.rows),ids=shuffle(values.map((_,i)=>i)),used=[]
    const undo=btn(t('Скасувати останній крок','Undo last'),()=>{used.pop();redraw()})
    function redraw(){
      ol.replaceChildren(...used.map(i=>node('li',values[i])))
      bank.replaceChildren(...ids.filter(i=>!used.includes(i)).map(i=>btn(values[i],()=>{used.push(i);redraw()},'option')))
      undo.disabled=!used.length
    }
    if(k==='code')box.classList.add('mono')
    box.append(bank,ol,undo);redraw()
    check(box,()=>used.length===values.length?used.every((n,i)=>n===i):null)
  }else if(['match','gap','links','interface'].includes(k)){
    let pairs=['match','links'].includes(k),bank=pairs?shuffle(r.map(row=>row.at(-1))):[]
    const fields=r.map(row=>{let name=k==='links'?row.slice(0,2).join(' → ')+' →':row[0]
      let el=select(pairs?bank:shuffle(row.slice(1)));box.append(label(name,el));return el})
    check(box,()=>fields.every(f=>f.value)?fields.every((f,i)=>f.value===(pairs?r[i].at(-1):r[i][1])):null,k==='interface'?t('Звірте значення з умовою.','Check settings against the brief.'):b.feedback||'',k==='interface')
  }else if(k==='branch'){
    let choices=group(),stage=node('div')
    box.append(choices,stage);next.disabled=true
    r.forEach(([start,question,key,why])=>choices.append(btn(start,()=>{
      readOnly(choices);stage.append(p(question));const answers=lines(b.choices),get=options(stage,answers)
      check(stage,()=>get().length?answers[get()[0]-1]===key:null,key+' · '+why)
    })))
  }else if(k==='graph'){
    let visited=new Set()
    r.forEach(([name,dep],i)=>{
      const before=dep==='-'?[]:keys(dep)
      let el=btn((i+1)+' · '+name,()=>{
       const missing=before.filter(z=>!visited.has(z))
       if(missing.length)return err(t('Спочатку відвідайте вузли ','Visit first ')+missing.join(', '))
       visited.add(i+1);el.disabled=true;el.textContent='✓ '+name;note([...visited].join(' → '))
      })
      box.append(el,p(t('Передумови ','Requires ')+(before.map(z=>r[z-1][0]).join(', ')||'—'),'meta'))
    });ready=()=>visited.size===r.length
  }else if(k==='memory'){
   let deck=shuffle(r.flatMap(([a,b],id)=>[{v:a,id},{v:b,id}])),first=null,solved=0,grid=group()
   const reset=btn(t('Закрити непарні картки','Hide unmatched cards'),()=>{cards.forEach((c,i)=>{if(c.dataset.solved)return;c.textContent=String(i+1);c.disabled=false});first=null;reset.hidden=true})
   reset.hidden=true
   const cards=deck.map(({v,id},i)=>btn(String(i+1),()=>{
     if(!reset.hidden)return
     let c=cards[i];c.textContent=v;c.disabled=true
     if(first===null){first=i;return}
     if(deck[first].id===id){solved++;c.dataset.solved=cards[first].dataset.solved='1';first=null;note(solved+' / '+r.length)}
     else{reset.hidden=false;err(t('Різні пари. Закрийте й повторіть.','Different pairs. Hide and try again.'))}
   }))
   grid.append(...cards);box.append(grid,reset);ready=()=>solved===r.length
  }else if(k==='survey'){
    options(box,lines(b.options));box.append(p(t('Відповідь добровільна. Можна пропустити. Вибір не зберігається і не надсилається.','Optional. You may skip. The choice is not stored or sent.'),'meta'))

  }else if(k==='slider'||k==='queue'||k==='chance'){
    const range=node('input'),result=node('output'),log=node('ol'),seen=new Set()
    let n=+b.initial
    range.type='range';range.min=0;range.max=k==='slider'?Math.max(1,+b.start,...r.map(v=>+v[1])):k==='queue'?b.limit:1
    range.value=k==='slider'?b.start:0
    if(k==='slider')box.append(p(t('Варіант · витрати · бал','Option · cost · score')+'\n'+b.rows+'\n'+t('Мінімум ','Minimum ')+b.floor))
    if(k==='queue')box.append(p(t('Початкова черга / надходження за крок','Initial queue / arrivals per step')+' · '+b.initial+' / '+b.incoming))
    if(k==='chance')box.append(p('p = '+b.prob+'%, n = '+b.trials))
    else{box.append(label(k==='slider'?b.unit:t('Потужність','Capacity'),range),result);range.oninput=()=>{result.textContent=range.value};range.oninput()}
    box.append(btn(t('Додати пробу','Record trial'),()=>{
      let v=+range.value,txt
      if(k==='slider'){
       const best=r.filter(z=>+z[1]<=v&&+z[2]>=+b.floor).sort((a,c)=>+c[2]- +a[2])
       txt=v+' '+b.unit+' → '+(best.length?best.filter(x=>+x[2]===+best[0][2]).map(x=>x[0]).join(', ')+' · '+best[0][2]:t('немає рішення','no feasible option'))
       seen.add(v)
      }else if(k==='queue'){
       let old=n;n=Math.max(0,n+Number(b.incoming)-v);txt=old+' + '+b.incoming+' − '+v+' → '+n;seen.add(log.children.length)
      }else{
       let successes=0;for(let j=0;j<+b.trials;j++)if(Math.random()*100<+b.prob)successes++
       txt=successes+' / '+b.trials+' · '+(successes*100/+b.trials).toFixed(1)+'%';seen.add(log.children.length)
      }
      log.append(node('li',txt));msg.hidden=true
    }),log,p(k==='slider'?t('Потрібні дві різні межі.','Use two different limits.'):t('Виконайте щонайменше дві проби.','Run at least two trials.'),'meta'))
    ready=()=>seen.size>=2
  }else if(k==='budget'){
    const options=r.flatMap((a,i)=>r.map((c,j)=>({i,j,cost:+a[1]+ +c[1],gain:+a[2]+ +c[2]})))
    const best=Math.max(...options.filter(z=>z.cost<=+b.limit).map(z=>z.gain))
    let chosen=[],nav=group(),res=p(''),done=false
    function draw(){
     let cost=chosen.reduce((a,i)=>a+Number(r[i][1]),0),gain=chosen.reduce((a,i)=>a+Number(r[i][2]),0)
     res.textContent=chosen.map(i=>r[i][0]).join(' + ')+' · '+t('Залишок ','Remaining ')+(+b.limit-cost)+' · '+t('Бал ','Score ')+gain
     nav.replaceChildren()
     if(chosen.length===2){
       done=gain===best
       if(done)note(t('Оптимум ','Optimal ')+best)
       else err(t('Можна краще. Повторіть.','A higher score is possible. Retry.'))
     }else r.forEach((a,i)=>{let el=btn(a.join(' · '),()=>{chosen.push(i);draw()});el.disabled=(cost+Number(a[1])>+b.limit);nav.append(el)})
     nav.append(btn(t('Скинути','Reset'),()=>{chosen=[];done=false;msg.hidden=true;draw()}))
    }
    box.append(p(t('Варіант · ціна · бал','Option · cost · score')),res,nav);ready=()=>done;draw()
  }else if(['map','tour','hotspots'].includes(k)){
    let visited=new Set(),area=node('div',null,'scene'),nav=group(),report=p(''),tools=group(),layer='',angle=0
    if(b.image)area.style.backgroundImage='url('+b.image+')'
    function show(i){
      let row=r[i];visited.add(i);report.textContent=row[k==='tour'?2:3]+' · '+visited.size+'/'+r.length
      if(k==='tour'){angle=+row[0];slider.value=angle;place()}
      msg.hidden=true
    }
    function place(){
      nav.replaceChildren();area.replaceChildren()
      if(k==='tour'){area.style.backgroundPosition=(angle/360*100)+'% center';deg.textContent=angle+'°'}
      r.forEach((row,i)=>{
        if(k==='map'&&layer&&row[4]!==layer)return
        let title=row[k==='tour'?1:2],a=btn(title,()=>show(i)),pin=btn(title,()=>show(i))
        nav.append(a)
        if(k==='tour'){
         const diff=((+row[0]-angle+540)%360)-180
         if(Math.abs(diff)>55)return
         pin.style.left=(50+diff*.75)+'%';pin.style.top='50%'
        }else{pin.style.left=Math.min(93,Math.max(7,+row[0]))+'%';pin.style.top=Math.min(90,Math.max(10,+row[1]))+'%'}
        area.append(pin)
      })
    }
    const slider=node('input'),deg=node('output')
    if(k==='tour'){slider.type='range';slider.min=0;slider.max=359;slider.value=0;slider.oninput=()=>{angle=+slider.value;place()};tools.append(label(t('Напрям','Bearing'),slider),deg)}
    if(k==='map')for(const v of ['',...new Set(r.map(x=>x[4]))])tools.append(btn(v||t('Усі шари','All layers'),()=>{layer=v;place()}))
    box.append(tools,area,nav,report,p(t('Відкрийте кожну точку.','Visit every point.'),'meta'));place();ready=()=>visited.size===r.length
  }else if(['audio','video','pause'].includes(k)){
    let media=node(k==='audio'?'audio':'video'),stage=node('div'),transcript=node('div'),ts=lines(b.times).map(Number),txt=lines(b.transcript)
    let revealed=k!=='pause',start=0
    media.controls=true;media.preload='metadata';media.src=b.media
    const subtitle=p('','caption')
    function chapters(){
      transcript.replaceChildren(node('h3',t('Стенограма','Transcript')))
      txt.forEach((v,i)=>{if(revealed||ts[i]<+b.at)transcript.append(btn(ts[i]+' s',()=>{media.currentTime=ts[i]}),p(v))})
    }
    media.ontimeupdate=media.onseeking=()=>{
      if(!revealed&&media.currentTime>=+b.at){media.pause();if(media.currentTime>+b.at+.02)media.currentTime=+b.at;showQ()}
      const i=ts.filter(x=>x<=media.currentTime).length-1
      subtitle.textContent=i>=0&&(revealed||ts[i]<+b.at)?txt[i]:''
    }
    media.onerror=()=>{subtitle.textContent=t('Скористайтеся стенограмою.','Use the transcript below.')}
    function showQ(){
      if(start||revealed)return;start=1
      stage.replaceChildren(node('h3',b.question))
      choice(stage,()=>{revealed=true;chapters();if(Number.isFinite(media.duration)&&+b.at<media.duration)media.currentTime=+b.at})
    }
    if(!revealed){next.disabled=true;stage.append(btn(t('До запитання за текстом','Use text and answer'),()=>{media.pause();showQ()}))}
    chapters();box.append(media,subtitle,transcript,stage)
  }
 }
 if(labBlock&&d.chapters&&!api&&!d.preview){
   const open=btn(t('Спробувати T5','Preview T5 lab'),()=>{
     const pop=node('dialog'),title=node('h2',t('Практика T5','T5 practice lab'))
     const body=node('div')
     pop.setAttribute('aria-label',title.textContent)
     pop.append(btn(t('Закрити','Close'),()=>pop.close(),'close-lab'),title,p(t('Окрема спроба без зміни поступу курсу.','Practice separately without changing your course progress.')),p(labBlock.body),body)
     pop.onclose=()=>pop.remove()
     document.body.append(pop);compareLab(body,labBlock,lang,()=>{});pop.showModal()
   },'lab-open')
   document.querySelector('header').append(open)
 }
 if(api&&!locked&&!saved)commit(s)
 render()
}

