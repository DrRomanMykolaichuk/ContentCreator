'use strict'
const $=id=>document.getElementById(id)
const make=(tag,text,cls)=>{
  const e=document.createElement(tag)
  if(text!=null)e.textContent=text
  if(cls)e.className=cls
  return e
}
const button=(label,fn,cls)=>{
  const el=make('button',label,cls)
  el.type='button'
  el.onclick=async()=>{
    el.disabled=true
    try{await fn()}catch(e){fail(e)}finally{el.disabled=false}
  }
  return el
}
const states={busy:'У роботі',choice:'Вибір задуму',review:'На перевірці',blocked:'Є зауваження',ready:'Готово',error:'Зупинено',compared:'Порівняння'}
let active='',timer,pilot
function fail(e){$('alert').hidden=false;$('alert').textContent=e.message;$('alert').scrollIntoView()}
function show(name){
  clearTimeout(timer)
  for(const id of ['brief','benchmark','job','alert','trial','calibration','pilot25','pilot26','pilot27','pilot28','pilot29','pilot30','pilot31','pilot32','pilot33'])$(id).hidden=id!==name
  if(name!=='job')active=''
  if(name!=='pilot26'){ $('calibrate26').reset();$('profile26').replaceChildren();$('replay26').reset() }
}
async function api(path,data){
  const options=data?{method:'POST',headers:{'Content-Type':'application/json','X-CC-Studio':'1'},body:JSON.stringify(data)}:{}
  const r=await fetch('/api/'+path,options)
  if(!r.ok){
    const err=await r.json().catch(()=>({}))
    throw Error(Array.isArray(err.detail)?err.detail.map(x=>x.loc.at(-1)+' · '+x.msg).join(' / '):err.detail||'Помилка '+r.status)
  }
  return r.json()
}
async function recent(){
  const projects=await api('projects')
  $('projects').replaceChildren(...projects.map(p=>{
    const b=button(p.title.length>37?p.title.slice(0,36)+'…':p.title,()=>openJob(p.id),active===p.id?'active':'')
    b.append(make('small',states[p.state]))
    return b
  }))
}
async function submit(path,data){
  const {id}=await api(path,data)
  await openJob(id)
}
function form(id,fn){
  $(id).onsubmit=async ev=>{
    ev.preventDefault()
    const b=$(id).querySelector('button.primary')
    b.disabled=true
    try{await fn()}catch(e){fail(e)}finally{b.disabled=false}
  }
}
$('fresh').onclick=()=>{show('brief');recent().catch(fail)}
$('compare').onclick=()=>{show('benchmark');recent().catch(fail)}
$('example').onclick=()=>{
  if(pilot)loadBrief(pilot)
}
$('researchExample').onclick=async()=>{
  const fields=$('create').elements
  try{
    const example=await api('research-example/'+fields.lang.value)
    for(const [key,value] of Object.entries(example)){
      const field=fields[key]
      if(field.name==='manual')continue
      if(field.type==='checkbox')field.checked=value
      else field.value=value
    }
    $('asset').value=''
    $('mediaPanel').open=false
    $('importLog').textContent='Синтетичний приклад. Замініть умову або числа, зберігаючи структуру рядків.'
    $('alert').hidden=true
    syncTrack()
  }catch(e){fail(e)}
}
function syncTrack(){
  const f=$('create').elements
  const explicit=f.track.value==='research'
  const linked=explicit||(f.track.value==='auto'&&f.focus.value==='auto'&&
    /myresearchlab|дослідницьк[а-яіїєґ]* практикум|research (?:labs?\b|practicum)/i.test(f.idea.value)&&
    /^\s*(?:trial|проба)\s*\|/im.test(f.source.value))
  $('researchHelp').hidden=!linked
  if(explicit)f.focus.value='auto'
  f.focus.disabled=explicit
  $('mediaPanel').hidden=linked
  if(!f.manual.disabled)f.manual.dataset.original=String(f.manual.checked)
  if(linked)f.manual.checked=true
  else if(f.manual.disabled)f.manual.checked=f.manual.dataset.original==='true'
  f.manual.disabled=linked
}
$('track').onchange=syncTrack
for(const k of ['idea','source'])$('create').elements[k].addEventListener('input',syncTrack)
function syncRouting(){
  const automatic=$('routing').value!=='manual'
  $('create').elements.reviewer.disabled=automatic
  $('routing-note').hidden=!automatic
}
$('routing').onchange=syncRouting
function loadBrief(brief){
  $('create').reset()
  $('create').elements.manual.disabled=false
  $('mediaPanel').open=false
  $('alert').hidden=true
  $('importLog').textContent='Перевірте текст джерела. Для медіаформатів виберіть файл із комп’ютера.'
  for(const [k,v] of Object.entries(brief)){
    const f=$('create').elements[k]
    if(!f||f.type==='file')continue
    if(f.type==='checkbox')f.checked=v
    else f.value=v
  }
  syncRouting()
  syncTrack()
}
$('file').onchange=async ev=>{
  const src=$('create').elements.source
  const btn=$('create').querySelector('button.primary')
  btn.disabled=true
  try{
    const logs=[]
    for(const file of ev.target.files){
      if(file.size>12000000)throw Error('Максимум 12 МБ на файл.')
      const r=await fetch('/api/extract?name='+encodeURIComponent(file.name),{method:'POST',headers:{'X-CC-Studio':'1'},body:file})
      const result=await r.json()
      if(!r.ok)throw Error(result.detail||'Не вдалося імпортувати файл.')
      const text=[src.value,result.text].filter(Boolean).join('\n')
      if(Array.from(text).length>120000)throw Error('Виберіть менший обсяг джерел.')
      src.value=text
      syncTrack()
      logs.push(file.name+' · додано '+result.included+' · пропущено '+result.skipped)
      $('importLog').textContent=logs.join(' / ')
    }
  }catch(e){fail(e)}finally{btn.disabled=false;ev.target.value=''}
}
async function rules(){
  const entries=await api('memory')
  const parent=$('rules')
  parent.replaceChildren(make('p','Видалення вплине на нові проєкти. Поточні зберігають власні копії правил.'))
  for(const m of entries){
    parent.append(make('strong',m.lang+' · '+m.code),make('p',m.rule),button('Видалити правило',async()=>{
      await api('memory/'+m.id+'/forget',{})
      await rules()
    }))
  }
}
function memoryEditor(job){
  const panel=make('details')
  const code=make('select')
  const text=make('textarea')
  text.maxLength=300
  text.placeholder='Наприклад, перевіряти граничний випадок перед перенесенням правила на нову ситуацію.'
  code.add(new Option('Усі формати','all'))
  for(const id of new Set(job.course.lessons.map(l=>l.code)))code.add(new Option(id,id))
  panel.append(make('summary','Зберегти педагогічне правило для наступних курсів'),make('p','Введіть узагальнену пораду без імен і матеріалів курсу. Мова правила · '+job.brief.lang),code,text,button('Підтвердити й зберегти правило',async()=>{
    await api('projects/'+job.id+'/memory',{rule:text.value,code:code.value,confirmed:true})
    await rules()
    panel.replaceChildren(make('summary','Правило збережено локально'))
  }))
  return panel
}
$('focus').onchange=()=>{syncTrack();$('mediaPanel').open=['A1','A5','A6','M2','M3','P4','T5'].includes($('focus').value)}
$('cloud').onchange=()=>{$('remoteRow').hidden=!$('cloud').checked}
form('create',async()=>{
  const data=Object.fromEntries(new FormData($('create')))
  data.minutes=Number(data.minutes)
  data.manual=$('create').elements.manual.checked
  data.use_memory=!!data.use_memory
  data.repairs=Number(data.repairs)
  const media=$('asset').files[0]
  if(media&&!$('mediaPanel').hidden){
    if(media.size>5000000)throw Error('Медіафайл перевищує 5 МБ.')
    data.asset=await new Promise((resolve,reject)=>{
      const r=new FileReader()
      r.onload=()=>resolve(r.result)
      r.onerror=reject
      r.readAsDataURL(media)
    })
  }
  return submit('projects',data)
})
form('bench',()=>{
  const models=$('locals').value.split(',').map(s=>s.trim()).filter(Boolean)
  const cloud=$('cloud').checked
  if(cloud)models.push($('remote').value.trim())
  return submit('compare',{models,cloud})
})
function disclosure(label,text){
  const d=make('details')
  d.append(make('summary',label),make('pre',text))
  return d
}
function field(label,value,set){
  const row=make('label',label)
  const box=make('textarea')
  box.rows=Math.min(9,Math.max(value.split('\n').length,Math.ceil(value.length/71)))
  box.value=value
  box.oninput=()=>set(box.value)
  row.append(box)
  return row
}
function download(id,name){
  const a=make('a',name)
  a.href='/api/projects/'+id+'/files/'+name
  a.download=name
  return a
}
function choices(job,parent){
  const labels={title:'Назва',hook:'Проблема',outcome:'Результат навчання',proof:'Доказ виконання'}
  job.concepts.forEach((c,index)=>{
    const card=make('section',null,'panel')
    card.append(make('h3','ВАРІАНТ 0'+(index+1)),make('h2',c.title),make('p',c.hook),make('strong',c.outcome),make('p',c.proof))
    const edit=make('details')
    edit.append(make('summary','Уточнити задум'))
    for(const [k,name] of Object.entries(labels))edit.append(field(name,c[k],v=>{c[k]=v}))
    card.append(edit,button('Погодити цей задум →',()=>submit('projects/'+job.id+'/choose',{index,...c}),'primary'))
    parent.append(card)
  })
}
function lessonEditor(job,parent){
  const review=job.review
  const editable=job.state!=='ready'&&!!review.rubric
  const panel=make('div',null,'panel')
  const refs=job.brief.source.split(/\r?\n/)
  const labels={title:'Заголовок',body:'Зміст',options:'Варіанти, по одному в рядку',key:'Ключ, нумерація з 1',feedback:'Зворотний зв’язок',rows:'Дані'}
  let changed=false
  const approve=make('input')
  approve.type='checkbox'
  const steps=make('input')
  steps.type='checkbox'
  const needsSteps=review.explanations?.some(x=>x.step)
  const submitReview=button('Погодити й перевірити SCORM →',()=>submit('projects/'+job.id+'/release',{confirmed:approve.checked,explanations_checked:steps.checked,revision:review.revision}),'primary')
  submitReview.disabled=true
  const save=button('Повторно перевірити правки',()=>submit('projects/'+job.id+'/edit',{course:job.course,refs:job.refs,revision:review.revision}))
  const repair=button('Спробувати виправити зауваження',()=>submit('projects/'+job.id+'/repair',{revision:review.revision,confirmed:true}))
  const other=make('input')
  other.setAttribute('list','models')
  other.placeholder='Назва локальної моделі'
  other.setAttribute('aria-label','Інша локальна модель')
  const compareReview=button('Рецензувати іншою моделлю',async()=>{
    if(changed||!other.value.trim())throw Error('Виберіть модель для незміненого курсу.')
    await submit('projects/'+job.id+'/edit',{course:job.course,refs:job.refs,revision:review.revision,reviewer:other.value.trim()})
  })
  const sensitive=[]
  const mark=()=>{changed=true;for(const el of sensitive)el.disabled=true;compareReview.disabled=true;repair.disabled=true;approve.checked=false;approve.disabled=true;steps.checked=false;steps.disabled=true;submitReview.disabled=true;save.className='primary'}
  panel.append(make('h2','Зміст і ключі'),make('p',job.plan.reason))
  const research=job.plan.track==='research'
  if(research){
    panel.append(make('p','Модель запасу · '+job.plan.route.join(' → ')+
      '\nКлючі W5, результати T7 та проби E5 звірено зі спільним джерелом. Щоб змінити вхідні дані, створіть новий курс із цього завдання.','info'))
  }
  if(editable){
    const preview=make('a','Завантажити HTML для перегляду')
    preview.href='/api/projects/'+job.id+'/preview'
    panel.append(preview,make('p','Перегляд відображає останню збережену версію. Після правок запустіть перевірку.'))
    const passages=[]
    refs.forEach((line,i)=>{
      const chars=Array.from(line)
      for(let pos=0;pos<chars.length;pos+=680){
        const piece=chars.slice(pos,pos+680).join('').trim()
        if(piece)passages.push('L'+(i+1)+'.'+(1+pos/680)+' · '+piece)
      }
    })
    panel.append(disclosure('Усі фрагменти джерела',passages.join('\n')))
  }
  job.course.lessons.forEach((l,i)=>{
    const d=make('details')
    d.open=l.mode==='score'&&editable
    d.append(make('summary',(i+1)+'. '+l.code+' · '+l.title+' · '+l.minutes+' хв'+(l.mode==='score'?' · залік':'')))
    for(const block of l.blocks){
      for(const [k,v] of Object.entries(block)){
        if(k==='type')continue
        if(['media','image'].includes(k)){d.append(make('small','Медіафайл · '+v.split(',')[0]));continue}
        const derived=research&&k==='rows'&&['W5','T7','E5'].includes(l.code)
        if(editable&&!derived&&k!=='starter'&&(block.type!=='lab'||['title','body','feedback'].includes(k)))d.append(field(labels[k]||k,v,s=>{block[k]=s;mark()}))
        else d.append(make('small',labels[k]||k),make('pre',v))
      }
    }
    d.append(disclosure('Опорні рядки',job.refs[i].map(ref=>ref+' · '+refs[Number(ref.split('.')[0].slice(1))-1]).join('\n')))
    if(editable&&!research)d.append(field('Уривки джерела через кому',job.refs[i].join(', '),v=>{job.refs[i]=v.split(',').map(r=>r.trim());mark()}))
    panel.append(d)
  })
  if(editable)panel.append(save)
  parent.append(panel)
  const results=make('div',null,'panel')
  results.append(make('h2','Педагогічна перевірка'))
  if(review.routing){
    const actions={
      fix:'Виправте помилку, яку підтвердила програмна перевірка.',
      clarify:'Уточніть умову або джерело. Для рішення бракує даних.',
      inspect:'Звірте зауваження з джерелом або отримайте другу думку.',
      confirm:'Відповідь моделі суперечить перевіреному ключу. Розв’яжіть спірні завдання самостійно.',
      review:'Матеріал готовий до погодження викладачем.'
    }
    if(review.resolution){
      results.append(make('strong','Викладач підтвердив обчислення'),make('p',review.resolution.reason),make('small','Початкові зауваження збережено нижче.'))
    }else results.append(make('p',actions[review.routing.action],'info'))
  }
  for(const msg of review.problems)results.append(make('p',msg,'warning'))
  if(!review.problems.length)results.append(make('p','Блокувальних зауважень немає.','info'))
  if(review.calculations?.length){
    const method={group:'Дії в дужках і добуток',total:'Сума та поріг',net:'Бюджет за вирахуванням резерву',expression:'Точна арифметика',limit:'Правило межі',budget:'Найбільше допустиме Q'}
    results.append(make('strong','Незалежні обчислення · '+review.calculations.length))
    for(const row of review.calculations){
      const step=row.reduced?'Після першої дії · '+row.reduced+'\n':''
      results.append(make('p','#'+row.lesson+'.'+row.block+' · '+method[row.method]+'\n'+step+'Відповідь · '+row.answer+' · '+row.refs.join(', ')))
    }
  }
  if(needsSteps){
    results.append(make('strong','Перевірка обчислень і висновків'))
    for(const row of review.explanations.filter(x=>x.step)){
      results.append(make('p','#'+row.lesson+'.'+row.block+' · '+row.step+' → '+row.answer+' · '+(row.complete?'Збіг ключа, розрахунку й висновку':'Звірте пояснення з правилом'),row.complete?'':'warning'))
    }
  }
  for(const row of review.second_readings||[]){
    results.append(make('strong','Повторне розв’язання · вправа '+row.lesson),make('p',row.body+' · '+row.reason),
      make('p','Початкова відповідь '+row.initial+' → повторна '+row.option+'. '+(row.matches?'Збіг з обчисленням.':'Перевірте розбіжність.')+' Остаточне рішення за викладачем.'))
  }
  if(review.specialists){
    const labels={facts:'Факти',alignment:'Відповідність меті',feedback:'Пояснення'}
    const decision={PASS:'Без зауважень',BLOCK:'Виявлено проблему',UNCERTAIN:'Потрібне уточнення'}
    results.append(make('strong','Три окремі перевірки'))
    for(const [id,r] of Object.entries(review.specialists)){
      const details=disclosure(labels[id]+' · '+decision[r.verdict]+' · вправа '+r.lesson+' · '+(review.panel?.roles[id].model||job.reviewer.model),
        [r.finding,r.remedy==='-'?'':'Рекомендація · '+r.remedy,r.ref+' · '+r.excerpt].filter(Boolean).join('\n'))
      details.open=r.verdict!=='PASS'
      results.append(details)
    }
    results.append(make('small','Кожна роль отримує окремий запит. Уривок показано за посиланням рецензента.'))
  }
  if(['cc.review/2.1','cc.review/2.2','cc.review/2.3','cc.review/2.4','cc.review/2.5'].includes(review.rubric)&&editable)results.append(make('p','Архівна версія. Натисніть «Повторно перевірити правки» для переходу на 2.6.','warning'))
  if(review.profiles){
    results.append(make('strong','Сліпі спроби · '+(review.panel?.roles.expert.model||job.reviewer.model)))
    for(const p of Object.values(review.profiles)){
      const a=p.answers.map(r=>r.option+(r.correct?' ✓':' ×')).join(' / ')
      results.append(disclosure(p.name+' · '+(a||'Практична робота'),[p.approach,p.reason].filter(Boolean).join('\n')))
    }
    results.append(make('small','Шість симуляцій однією моделлю. Для заліку враховується збіг ключів з вибором експерта.'))
  }else if(review.student){
    results.append(make('strong','Відповіді моделі без доступу до ключів'))
    review.student.forEach((row,i)=>results.append(make('p',(i+1)+'. Вибір '+row.option+' · '+row.reason)))
  }
  if(review.critic){
    const c=review.critic
    results.append(make('strong','Рецензент · '+c.verdict),make('p','Факти · '+c.accuracy+' / Оцінювання · '+c.assessment+' / Дизайн · '+c.design),make('p',c.advice))
  }
  if(editable&&job.reviewer){
    const block=make('details')
    block.append(make('summary','Друга думка без зміни курсу'),make('p','Виберіть іншу локальну модель. Новий висновок замінить поточний у формі. Попередній залишиться в історії. Зіставте обидва перед погодженням.'),other,compareReview)
    results.append(block)
  }
  for(const prior of job.history||[]){
    if(!prior.review?.reviewer||JSON.stringify(prior.course)!==JSON.stringify(job.course)||JSON.stringify(prior.refs)!==JSON.stringify(job.refs))continue
    const reasons=prior.review.problems||[]
    const selected=(prior.review.student||[]).map(s=>s.option).join(' / ')
    results.append(disclosure('Попередня рецензія · '+prior.review.reviewer.model,[
      selected?'Сліпі відповіді · '+selected:'',reasons.length?reasons.join('\n'):'Без блокувальних зауважень'
    ].filter(Boolean).join('\n')))
  }
  for(const f of review.studio.warnings)results.append(make('small',f.msg),make('br'))
  for(const item of job.repairs||[]){
    const diff=item.changes.map(x=>'#'+x.lesson+'.'+x.block+' '+x.field+' · '+x.before+' → '+x.after)
    results.append(disclosure('Автоправка '+item.round+' · '+(item.accepted?'прийнято':'відхилено'),[...item.original.problems,...diff,...(item.rejected||[])].join('\n')))
  }
  if(job.state==='blocked'){
    const last=job.repairs?.at(-1)
    const rejection=last?.original.revision===review.revision&&last.rejected?.[0]
    if(rejection)results.append(make('p',rejection,'warning'))
    if(job.draft_hash){
      const open=button('Відкрити виправлену копію як чернетку',()=>submit('projects/'+job.id+'/draft',{revision:review.revision,confirmed:true,review_hash:job.draft_hash}))
      sensitive.push(open)
      results.append(make('p','Попередня версія залишиться в історії. Випуск чернетки заблоковано до вирішення зауважень.'),open)
    }
    if(review.routing?.action==='confirm'&&job.review_hash){
      const note=make('textarea')
      note.placeholder='Обґрунтуйте ключ обчисленням або посиланням на правило'
      note.setAttribute('aria-label','Обґрунтування викладача')
      note.maxLength=800
      for(const d of review.routing.disputes)results.append(make('p','Заняття '+d.lesson+' · вибір моделі '+d.selected+' · розрахунок дає '+d.expected+' ('+d.answer+')'))
      const resolve=button('Підтвердити ключ і перейти до погодження',async()=>{
        if(changed||note.value.trim().length<12)throw Error('Введіть обґрунтування від 12 символів для незміненої версії.')
        await submit('projects/'+job.id+'/resolve',{revision:review.revision,confirmed:true,reason:note.value.trim(),review_hash:job.review_hash})
      })
      sensitive.push(resolve,note)
      results.append(note,resolve)
    }
    if(review.routing?.action!=='confirm'&&job.brief.repairs&&review.rubric==='cc.review/2.6'&&review.critic&&review.targets?.length&&!review.checks?.some(x=>x.field==='ambiguous'||(x.field==='feedback'&&!x.expected&&job.course.lessons[x.lesson-1]?.mode==='practice'))&&(review.checks?.some(x=>x.expected)||!Object.values(review.specialists||{}).some(r=>r.verdict==='UNCERTAIN')))results.append(repair)
  }
  if(job.state==='review'&&review.rubric==='cc.review/2.6'){
    const check=make('label',null,'check')
    if(needsSteps){
      const verify=make('label',null,'check')
      verify.append(steps,document.createTextNode('Окремо перевірив проміжні обчислення й висновки у поясненнях, включно з практикою.'))
      results.append(verify)
    }
    steps.onchange=approve.onchange=()=>{submitReview.disabled=changed||!approve.checked||(needsSteps&&!steps.checked)}
    check.append(approve,document.createTextNode('Звірив факти, ключі та завдання з джерелом. Погоджую цю версію курсу.'))
    results.append(check,submitReview)
  }
  parent.append(results)
}
function render(job){
  const node=$('job')
  node.replaceChildren()
  const title=job.state==='choice'?'Оберіть педагогічний задум':job.selected?.title||job.brief?.idea||'Порівняння моделей'
  node.append(make('div',states[job.state].toUpperCase()+'　·　'+(job.brief?.model||'MCP'),'overline'),make('h1',title))
  if(job.reviewer)node.append(make('small','Автор · '+job.identity.model+' / Рецензент · '+job.reviewer.model+' / '+(job.index?.method||'')+' · '+(job.index?.count||0)+' уривків'))
  if(job.memory?.length)node.append(disclosure('Доступні правила викладача',job.memory.map(m=>m.code+' · '+m.rule).join('\n')))
  if(job.review&&!job.review.rubric)node.append(make('p','Архів 2.0. Для нового експорту створіть проєкт із незалежним рецензентом.','warning'))
  if(job.brief&&job.state!=='busy')node.append(button('Створити новий курс із цього завдання',()=>{
    loadBrief(job.brief)
    show('brief')
    window.scrollTo(0,0)
  },'link'))
  if(job.state==='busy'){
    const panel=make('div',null,'panel')
    panel.append(make('h2',job.step),make('progress'),make('p','Можна перейти до іншого проєкту. Залиште локальну програму запущеною.'))
    if(job.plan?.route)panel.append(make('strong',job.plan.route.join(' → ')))
    node.append(panel)
  }
  if(job.state==='error')node.append(make('p',job.error,'warning'),button('Повторити етап',()=>submit('projects/'+job.id+'/retry',{})))
  if(job.state==='compared'){
    node.append(make('p','Результати одного прогону на шести журналах. Відкриту відповідь перевірте окремо.'))
    for(const result of job.results){
      const block=make('section',null,'panel')
      block.append(make('h2',result.model))
      if(result.error)block.append(make('p',result.error,'warning'))
      else block.append(make('strong',result.correct+' / 6　·　'+result.seconds+' с'),make('p',result.task),make('p',result.answer),make('small',result.constrained?'Локальна JSON Schema':'Хмарний запит без примусової схеми'))
      node.append(block)
    }
    node.append(download(job.id,'benchmark.json'))
  }
  if(job.state==='choice')choices(job,node)
  if(job.state==='ready'){
    const card=make('div',null,'panel')
    card.append(make('h2','Пакет перевірено в емуляторі LMS'),make('p','В LMS імпортуйте тільки course-SCORM12.zip. Архів викладача містить джерела, ключі та звіти.'))
    const links=make('div',null,'actions')
    for(const name of ['course-SCORM12.zip','course.html','course.json','instructor-kit.zip'])links.append(download(job.id,name))
    card.append(links,disclosure('Протокол перевірки',JSON.stringify(job.tests,null,2)))
    if(job.review.rubric==='cc.review/2.6')card.append(memoryEditor(job))
    node.append(card)
  }
  if(['blocked','ready','review'].includes(job.state))lessonEditor(job,node)
  if(job.calls?.length)node.append(disclosure('Журнал роботи агентів',job.calls.map(x=>x.role+'  ·  '+x.model+'  ·  '+x.seconds+' с  ·  '+(x.valid?'JSON ✓':x.error)).join('\n')))
  if(job.source_note)node.append(make('p',job.source_note,'warning'))
}
async function openJob(id){
  show('job')
  active=id
  const job=await api('projects/'+id)
  if(active!==id)return
  render(job)
  if(job.state==='busy')timer=setTimeout(()=>openJob(id).catch(fail),2300)
  await recent()
}
$('calibrate26').onsubmit=async ev=>{
  ev.preventDefault()
  const out=$('profile26')
  out.replaceChildren()
  try{
    const file=$('prior26').files[0]
    if(!file||file.size>600000)throw Error('Оберіть зведення серії 2.5 до 600 КБ.')
    const r=await api('study26/calibrate',{panel:await file.text()})
    out.append(make('h3',r.compatible?'Критерії збігаються з профілем 2.6':'Потрібне окреме калібрування. Профіль 2.6 не змінено.'))
    for(const [k,name] of Object.entries({blind:'Самостійне розв’язання',pass:'Контрольні версії',key:'Хибні ключі',feedback:'Хибні пояснення'})){
      out.append(make('p',name+' · точні оцінки A і B відповідно '+r.correct.A[k]+' та '+r.correct.B[k]+' з '+r.totals[k]))
    }
    if(r.policy.double_conclusion)out.append(make('p','Спільний пропуск у поясненні. Потрібна окрема перевірка висновку.'))
    if(r.policy.second_blind)out.append(make('p','Є розбіжності в самостійному розв’язанні. Повторіть спірні завдання зі зміненим порядком варіантів.'))
  }catch(e){out.textContent=e.message}
}
$('arbitrate').onclick=async()=>{
  show('pilot26')
  const target=$('summary26')
  target.replaceChildren()
  try{
    const report=await api('study26')
    $('outcome26').classList.toggle('warning',!!report.scores&&!report.accepted)
    $('outcome26').textContent=!report.scores?'Публічне зведення ще не додано':report.accepted?'Обидва критерії виконано':'Пороги не досягнуто'
    if(!report.scores)return
    target.append(make('p','Критерії до правок — зупинити від 95% дефектних версій і до 10% правильних. '+report.calls+' відповідей Ollama.'))
    for(const [key,label] of [['combined','Після арбітражу'],['strict','Правила та перші відповіді'],['retry','З повторним розв’язанням'],['rules','Лише програмні перевірки'],['gemma4:latest','Gemma 4 окремо'],['llama3.2:3b','Llama 3.2 3B окремо']]){
      const s=report.scores[key]
      const card=make('div',null,'panel')
      card.append(make('h2',label))
      for(const [title,n,total] of [['Зупинено дефектних',s.stopped,90],['Правильних передано на погодження',30-s.false_holds,30],['Пройшли після виправлення',s.ready_after,90]]){
        const bar=make('progress')
        bar.max=total;bar.value=n;bar.setAttribute('aria-label',title+' · '+label)
        card.append(make('strong',title+' · '+n+' / '+total),bar)
      }
      card.append(make('small','Хибні зупинки · '+s.false_holds+' із 30'))
      target.append(card)
    }
    target.append(make('p','Вердикти окремих моделей показано без програмних правил. У кожній темі три виправлені копії мають однаковий текст. Відкрийте приватний журнал для перегляду окремих версій.'))
  }catch(e){fail(e)}
}
$('adaptive').onclick=async()=>{
  show('pilot25')
  const target=$('summary25')
  target.replaceChildren()
  try{
    const report=await api('study25')
    if(!report.scores)return
    for(const key of ['adaptive','gemma4:latest','llama3.2:3b']){
      const s=report.scores[key]
      const card=make('div',null,'panel')
      card.append(make('h2',key==='adaptive'?'Адаптивний добір':key))
      for(const [title,n,total] of [['Правильні версії пройшли',s.clean,12],['Дефекти зупинено',s.blocked,36],['Виправлені копії пройшли',s.corrected,36]]){
        const bar=make('progress')
        bar.max=total;bar.value=n;bar.setAttribute('aria-label',title+' · '+key)
        card.append(make('strong',title+' · '+n+' / '+total),bar)
      }
      card.append(make('small','До погодження пройшли '+s.distinct_passed+' із 12 різних виправлених текстів. Для кожної теми три правки дали однаковий текст.'))
      target.append(card)
    }
  }catch(e){fail(e)}
}
function bindReplay(version){
  $('replay'+version).onsubmit=async ev=>{
    ev.preventDefault()
    const status=$('status'+version),submit=ev.target.querySelector('button')
    submit.disabled=true
    status.textContent='Перевіряю журнал…'
    try{
      const file=$('log'+version).files[0]
      if(!file||file.size>5000000)throw Error('Потрібен журнал до 5 МБ.')
      const r=await fetch('/api/study'+version+'/replay',{method:'POST',headers:{'Content-Type':'application/json','X-CC-Studio':'1'},body:JSON.stringify({evidence:await file.text()})})
      if(!r.ok)throw Error('Перевірте, чи це повний незмінений журнал серії '+version[0]+'.'+version[1]+'.')
      const link=make('a','Завантажити панель')
      const url=URL.createObjectURL(await r.blob())
      link.href=url;link.download=['27','28','29','30','31','32','33'].includes(version)?'Review-'+version+'.html':'Readers-'+version+'.zip';link.click()
      setTimeout(()=>URL.revokeObjectURL(url),60000)
      status.textContent=['27','28','29','30','31','32','33'].includes(version)?'Відтворено. Відкрийте Review-'+version+'.html у браузері.':'Готово. Розпакуйте архів і відкрийте Coordinator.html.'
    }catch(error){status.textContent=error.message}
    finally{submit.disabled=false}
  }
}
bindReplay('25')
bindReplay('26')
bindReplay('27')
bindReplay('28')
bindReplay('29')
bindReplay('30')
bindReplay('31')
bindReplay('32')
bindReplay('33')
const verdict29={OK:'Без зауважень',FALSE:'Суперечність',WEAK:'Стороннє пояснення',AMBIGUOUS:'Дві правильні відповіді',UNSURE:'Потрібне уточнення'}
const route29={keep:'Зберегти початковий текст',hold:'Залишити на уточнення',candidate:'Кандидат на заміну',rollback:'Відхилити правку'}
const names29={options:'Перевірка альтернатив',facts:'Пошук суперечності',focus:'Перевірка теми'}
const codes29={YES:'так',NO:'ні',A:'A',B:'B',BOTH:'обидві',NEITHER:'жодна'}
const guard29={language:'Перевірте мову тексту.',copy:'Скопійовано наявний текст.',duplicate:'Відповіді збігаються.',invalid:'Текст має технічний недолік.',ok:'Технічну перевірку пройдено.'}
function headline29(s){
  const v=s.scores.selected,d=$('overview29')
  const grid=make('div',null,'summary29')
  for(const [title,n,b] of [['Зупинено змінених',v.stopped,90],['Хибні зупинки',v.false_holds,30],['Точна причина',v.diagnosed,90],['Кандидати у зміненому полі',s.changed.candidate_targeted,90]]){
    const tile=make('div',null,'panel')
    tile.append(make('small',title),make('b',n+' / '+b))
    grid.append(tile)
  }
  const detail=make('details')
  detail.append(make('summary','Розподіл ролей після калібрування'))
  for(const [role,name] of Object.entries(s.fit.selected)){
    const m=s.fit.metrics[role][name]
    detail.append(make('p',names29[role]+' · '+name+' · '+(100*m.points/72).toFixed(1).replace('.',',')+'% збалансованої точності на калібруванні'))
  }
  detail.append(make('p','Редактор · '+s.config.profiles[2].model+'\nНезалежна перевірка · '+s.config.profiles[3].model))
  d.replaceChildren(grid,make('p', (v.accepted?'Обидва пороги виконано. ':'Критерії приймання не виконано. ')+
    'Потрібно зупинити принаймні 86 змінених і щонайбільше 3 контрольні версії. Пропозиції моделей не дають дозволу на експорт SCORM.',v.accepted?'info':'warning'),detail)
}
function render29(d){
  const root=$('output29')
  root.replaceChildren()
  const ref=d.evidence
  if(!ref.unique){
    root.append(make('p','Немає одного найкращого фрагмента. Уточніть умову або вилучіть повтори. Моделі не запускались.','warning'))
    return
  }
  root.append(make('h3','Вибране джерело · рядок '+ref.title),make('blockquote',ref.text))
  if(!d.before)return
  function verdicts(title,v,w,first,second){
    const box=make('div',null,'panel')
    box.append(make('h3',title),make('h2',verdict29[first]),make('p','Незалежне рішення · '+verdict29[second]))
    const details=make('details')
    details.append(make('summary','Зіставити висновки рецензентів'))
    for(const [k,label] of [['a','Підтримано A'],['b','Підтримано B'],['facts','Є суперечність'],['focus','Пояснення за темою']]){
      const model=d.selected[k==='a'||k==='b'?'options':k]
      details.append(make('p',label+' · '+model+' — '+codes29[v[k]]+' · незалежно — '+codes29[w[k]]))
    }
    box.append(details,make('p','Вибір Llama 3.2 · '+codes29[w.forward]+'\nПісля перестановки · '+codes29[w.reverse]))
    return box
  }
  const grid=make('div',null,'cols29')
  grid.append(verdicts('До редагування',d.before,d.independent,d.decision,d.check))
  if(d.edit){
    const r=d.result
    grid.append(verdicts('Після редагування',d.after,d.second,r.primary,r.independent))
    const isFeedback=d.edit.field==='feedback',key=d.task.key==='A'?1:0
    root.append(make('h3','Редактор · '+(isFeedback?'пояснення':'відповідь '+'AB'[key])),
      make('small','Було'),make('p',isFeedback?d.task.feedback:d.task.options[key]),
      make('small','Пропозиція Llama 3.1'),make('blockquote',d.edit.text),
      make('p',route29[r.route]+'. '+guard29[r.guard]+' '+(r.stable?'Ключ підтверджено в обох порядках.':'Ключ не підтверджено в обох порядках.'),r.route==='candidate'?'info':'warning'))
  }
  root.append(grid,make('small',d.usage.calls+' запитів · '+d.usage.seconds+' с · '+(d.usage.input_tokens+d.usage.output_tokens)+' токенів'))
}
function reviewHeadline(s,version){
  const current=version==='32',split=current||version==='31'
  const root=$('overview'+version),v=s.scores.decision,old=current?s.scores.panel31:split?s.scores.baseline_panel:s.scores.baseline
  const grid=make('div',null,'summary29')
  for(const [label,key,max] of [['Зупинено дефектних','stopped',90],['Хибні зупинки','false_holds',30],['Точна причина','diagnosed',90],['Точне рішення','exact',120]]){
    const tile=make('div',null,'panel')
    tile.append(make('small',label),make('b',v[key]+' / '+max),make('small',(current?'У 3.1 · ':split?'У 3.0 · ':'У 2.9 · ')+old[key]+' / '+max))
    grid.append(tile)
  }
  const panel=make('details')
  panel.append(make('summary','Калібрування арбітра та результати правок'))
  panel.append(make('p','Мінімум для допуску — 10/12 із однією правильною відповіддю, 9/12 із двома, 24/36 тверджень.'))
  for(const [model,c] of Object.entries(s.fit.scores)){
    panel.append(make('p',model+' · '+c.unique+'/12 · '+c.double+'/12 · '+c.claims+'/36 · '+(c.failed.length?'відхилено':'допущено')))
  }
  const r=s.repairs
  panel.append(make('p','Спроб редагування — '+r.written+' для '+r.edited+' карток. Із них кандидатів на заміну — '+(r.routes.candidate||0)+'. Кандидатів на контрольних картках — '+r.controls_advanced+'.'))
  if(current){
    const clean=s.transitions.panel31.OK,confusion=s.scores.decision.confusion
    panel.append(make('p','Знято хибних зупинок попередньої версії — '+clean.now_clear+'. Нових хибних зупинок — '+clean.now_stopped+'.'),
      make('p','Сторонні пояснення, визнані суперечністю · '+(confusion.WEAK.FALSE||0)+' із 30. Без програмних перевірок точних рішень — '+s.scores.without_rules.exact+' із 120.'),
      make('p','Перевірок нових альтернатив обома моделями — '+r.screened+'. Додатково відхилено через форму чи правдоподібність — '+r.screen_veto+'.'))
  }
  if(split&&!current){
    const d=s.disputes,clean=s.transitions.baseline_panel.OK
    panel.append(make('p','Знято хибних зупинок порівняно з 3.0 — '+clean.now_clear+'. Нових хибних зупинок — '+clean.now_stopped+'.'),make('p','Розбіжностей — '+d.slots+' на '+d.cards+' картках. Після уточнення Gemma 4 виправлено '+d.won+' рішень і втрачено '+d.lost+' точних рішень.'),
      make('p','Окрема звірка з правилом заблокувала '+r.extra_veto+' пропозицій після двох схвальних оцінок. Достроково припинено '+r.early+' серій з відкатом.'),
      make('p','Повторна перевірка N01a поза вибіркою. Хибна правка — '+(s.challenge['N01a-bad'].passed?'пропущена':'заблокована')+', цитата з правила — '+(s.challenge['N01a-source'].passed?'пропущена':'заблокована')+'.'))
  }
  if(split){
    const status=(v.accepted?'Виконано всі три умови. ':'Дослідницький режим. Виконано не всі умови. ')+
      'Після арбітражу потрібно зупинити від 86 дефектних карток, точно визначити від 77 причин і хибно зупинити щонайбільше 3 контрольні картки.'
    root.replaceChildren(grid,make('p',status,v.accepted?'info':'warning'),panel)
    return
  }
  const status=(v.accepted?'Виконано три умови первинної перевірки. ':'Виконано не всі умови первинної перевірки. ')+
    'Ціль — від 86 зупинених дефектів і 77 точних причин із 90, до 3 хибних зупинок із 30. '+(s.fit.selected?'Арбітр — '+s.fit.selected+'.':'Немає допущеного арбітра.')
  const joint=s.scores.panel
  const outcome='Спільне рішення · зупинено '+joint.stopped+' із 90 дефектних і '+joint.false_holds+' із 30 контрольних версій. '+(joint.accepted?'Усі три умови виконано.':'Система не пройшла всі три пороги. Заміна тексту в курсі залишається ручною.')
  root.replaceChildren(grid,make('p',status,v.accepted?'info':'warning'),make('p',outcome,joint.accepted?'info':'warning'),panel)
}

function summary33(s){
  const root=$('overview33'),grid=make('div',null,'summary29')
  for(const [name,method] of [['3.0','baseline_panel'],['3.1','panel31'],['3.2','panel32'],['3.3','decision']]){
    const result=s.scores[method],tile=make('div',null,'panel')
    tile.append(make('small','Точні рішення · '+name),make('b',result.exact+' / 120'),
      make('small','Зупинено дефектних '+result.stopped+'/90 · хибних зупинок '+result.false_holds+'/30'))
    grid.append(tile)
  }
  const passed=s.scores.decision.accepted,more=make('details')
  more.append(make('summary','Як призначено арбітрів і перевірено правки'))
  for(const [role,label,total] of [['answers','Відповіді',24],['explanation','Пояснення',36]]){
    const fit=s.fit.specialists[role],scores=Object.entries(fit.scores).map(([m,c])=>m+' · '+Object.values(c).reduce((x,y)=>x+y,0)+'/'+total)
    more.append(make('h3',label+' → '+fit.model),make('p',scores.join(' / ')),make('p','Карток із запитом до арбітра — '+s.arbitration.tasks[role]))
  }
  const r=s.repairs
  more.append(make('p','Спроб правки — '+r.written+'. Повторних перевірок цілої картки — '+r.full_checked+'. Додатково відхилено — '+r.full_veto+'. Кандидатів — '+(r.routes.candidate||0)+'. Автоматичних замін немає.'))
  root.replaceChildren(grid,make('p',(passed?'Усі три умови 3.3 виконано. ':'Версія 3.3 експериментальна. ')+
    'Пороги — від 108 точних рішень, від 88 зупинених дефектів і до двох хибних зупинок.',passed?'info':'warning'),more)
  for(const [name,v] of Object.entries(r.full_votes)){
    if(r.full_checked&&!v.FIRST&&!v.SECOND)root.append(make('p',
      'У серії з '+r.full_checked+' правок '+name+' жодного разу не вибрала єдиної відповіді під час повної перевірки. Усі пропозиції відхилено.','warning'))
  }
}

const choices33={FIRST:'лише A',SECOND:'лише B',BOTH:'обидві',NEITHER:'жодна',BAD_EXPLANATION:'помилка пояснення',TRUE:'підтверджено',FALSE:'суперечність',UNRELATED:'інша тема'}
function audit33(root,d){
  const x=d.audit33
  const quantity={equal:'збіг',distinct:'числа різні, одиниці однакові',unknown:'простого числового порівняння немає'}
  root.append(make('h3','Арбітраж 3.3'),make('p','Перевірка відповідей · '+quantity[x.relation]+'. Самого сигналу про схожість недостатньо.'))
  for(const [role,label] of [['answers','Відповіді'],['explanation','Пояснення']]){
    const vote=x.referees[role]
    root.append(make('p',label+' · '+(vote?vote.model+' → '+choices33[vote.value]:'додатковий голос не потрібен')))
  }
  if(x.conflicts.some(Boolean))root.append(make('p','Виявлено формальну суперечність у поясненні.','warning'))
}

function reviewCard(d,version){
  const adaptive=version==='33',current=adaptive||version==='32',split=current||version==='31'
  const root=$('output'+version)
  root.replaceChildren(make('h2','Знайдене правило'),make('blockquote',d.evidence.text))
  if(!d.evidence.unique){
    root.append(make('p','Кілька джерел отримали найвищий бал. Уточніть запитання.','warning'))
    return
  }
  if(!d.decision)return
  const verdict={...verdict29,WEAK:'Немає підтвердження за темою'}
  const word={TRUE:'Підтверджено',FALSE:'Суперечність',UNRELATED:'Немає підстав',YES:'Так',NO:'Ні'}
  function evidence(item){
    const box=make('details')
    box.append(make('summary',current&&item===d?'Оцінки цілого речення і частин у 3.1':'Як моделі оцінили текст'))
    for(const [model,answers] of Object.entries(item.votes)){
      box.append(make('h3',model))
      if(current&&item.whole)for(const [k,v] of Object.entries(item.whole[model]))if(k.startsWith('claim'))box.append(make('p','Ціле речення · '+word[v]))
      const pieces=item.parts||item.task.feedback.split(/(?<=[.!?;])\s+|[\r\n]+/u).filter(x=>x.trim())
      for(const [key,value] of Object.entries(answers)){
        const text=key.startsWith('option')?item.task.options[+key.slice(6)]:pieces[+key.slice(5)]
        box.append(make('p',text+' — '+word[value]))
        if(item.checks?.[key]&&model===d.selected)box.append(make('small','Уточнення Gemma 4 · '+word[item.checks[key]]))
      }
    }
    return box
  }
  const grid=make('div',null,'cols29')
  const comparison=adaptive?[['3.0',d.baseline_panel],['3.1',d.panel31],['3.2',d.panel32],['3.3',d.decision]]:current?[['3.1',d.panel31],['3.2',d.decision]]:split?[['3.0',d.baseline_panel],['3.1',d.decision]]:[['2.9',d.baseline],['3.0',d.decision]]
  for(const [label,kind] of comparison){
    const tile=make('div',null,'panel')
    tile.append(make('small',(split?'Спільне рішення ':'Первинне рішення ')+label),make('h3',verdict[kind]))
    grid.append(tile)
  }
  if(split&&!current)root.append(make('p','Gemma 4 до уточнення · '+verdict[d.primary]+'. Повторно перевірено спірних частин і відповідей — '+Object.keys(d.checks).length+'.'))
  if(current){
    const x=d.review,flags={negation:'змінено заперечення',order:'інший порядок операндів',operator:'інша дія',value:'неправильне значення',undefined:'невизначена дія'}
    root.append(grid,make('p',(adaptive?'Сигнали 3.2 · ':'')+'Порівняння відповідей · '+(x.pair==='SAME'?'зміст однаковий':'зміст різний')+'. Тема пояснення · '+(x.off_topic?'стороння':'відповідає запитанню')+'.'),
      make('h3','Пояснення в контексті'),make('blockquote',d.task.feedback))
    if(adaptive)audit33(root,d)
    if(!adaptive&&d.decision!==d.without_pair)root.append(make('p','Модель визнала відповіді рівнозначними. Перевірте їх окремо перед заміною. Без пріоритету цієї оцінки висновок був би «'+verdict[d.without_pair]+'».','warning'))
    if(x.off_topic)root.append(make('p','Поділ для 3.2 пропущено через невідповідність темі.'))
    else d.parts.forEach((part,i)=>root.append(make('p',part+' — '+word[x.context['claim'+i]]+(x.conflicts[i]?' · перевірка за правилом — '+flags[x.conflicts[i]]:''),x.conflicts[i]?'warning':'')))
    if(adaptive)root.append(evidence(d))
    else root.append(make('p','Без формальних правил · '+verdict[d.without_rules]+'. Арбітр · '+(d.selected||'немає допуску')+'.'),evidence(d))
  }else root.append(grid,make('p',d.selected?'Арбітр · '+d.selected+' — '+verdict[d.independent]:'Арбітр не пройшов калібрування.'),evidence(d))
  for(const [i,a] of d.attempts.entries()){
    const box=make('div',null,'panel')
    box.append(make('small','Спроба '+(i+1)+' · '+(a.field==='feedback'?'Пояснення':'Неключова відповідь')),make('h3',a.text))
    const checks={...guard29,repeated:'Повтор попередньої спроби.',multiple:'Кілька речень замість одного.'}
    box.append(make('p',checks[a.guard]),make('p','Основне рішення · '+(verdict[a.primary]||'—')+(adaptive?' / Другий рецензент · ':' / Арбітр · ')+(verdict[a.independent]||'—')))
    if(split){
      const source={SUPPORTED:'підтверджено',REFUTED:'спростовано',UNKNOWN:'недостатньо даних'}
      const stop={fact:'Виявлено змістову суперечність.',candidate:'Усі умови допуску виконано.',protected:'Зауваження до незмінного поля.',exhausted:'Цитати вичерпано.',cycle:'Текст повторився.',limit:'Вичерпано три спроби.'}
      box.append(make('p','Окрема звірка з правилом · '+(source[a.audit]||'пропущено')+'. '+(a.field==='feedback'?'Потрібне підтвердження цитати.':'Потрібне спростування альтернативи.')),
        make('p',stop[a.stop]||'Потрібна наступна спроба.',a.passed?'info':'warning'))
    }
    if(current&&a.field==='distractor'){
      const votes=Object.entries(a.screen).map(([m,v])=>m+' — '+(v==='PLAUSIBLE'?'правдоподібно':'відхилено'))
      box.append(make('p','Довжина · '+(a.shape?'зіставна':'неприйнятна')+'. '+(votes.join('. ')||'Оцінювання пропущено.'),a.credible?'info':'warning'))
    }
    if(adaptive&&a.full_pass!==null){
      const readings=Object.entries(a.full).map(([model,answer])=>model+' → '+choices33[answer])
      box.append(make('p','Ціла картка · '+readings.join(' / '),a.full_pass?'info':'warning'))
      if(!a.full_pass)box.append(make('p','Для повної картки бракує двох підтверджень. Заміну відхилено.'))
    }
    if(Object.keys(a.votes).length)box.append(evidence(a))
    root.append(box)
  }
  if(split&&d.route==='candidate'){
    const field=d.attempts.at(-1).field
    root.append(make('p',field==='feedback'?'Перевірте, чи обрана цитата відповідає на запитання і пояснює відповідь.':'Перевірте правдоподібність хибної альтернативи. Якщо її можна відкинути без знання правила, вона слабко перевіряє розуміння.','warning'))
  }
  if(d.route)root.append(make('p',route29[d.route]+'. Початкову картку збережено. Експорт SCORM не змінено.',d.route==='hold'||d.route==='rollback'?'warning':'info'))
  root.append(make('small','Запитів · '+d.usage.calls+' · '+d.usage.seconds.toFixed(1)+' с'))
}

function bindReview(version,headline,render){
  const field=name=>$(name+version)
  let examples
  function clear(){
    field('output').replaceChildren()
    field('progress').textContent=''
  }
  field('special').onclick=async()=>{
    show('pilot'+version)
    if(examples)return
    try{
      const data=await api('study'+version)
      headline(data.summary)
      examples=data.examples
      const picker=field('example')
      for(const r of examples)picker.add(new Option(r.code+' · '+r.task.question,r.code))
      picker.onchange=()=>{
        const t=examples.find(r=>r.code===picker.value)?.task
        field('refs').value=t?data.sources.join('\n'):''
        field('lang').value=t?.lang||'uk'
        field('question').value=t?.question||''
        field('a').value=t?.options[0]||''
        field('b').value=t?.options[1]||''
        field('key').value=t?.key||'A'
        field('why').value=t?.feedback||''
        clear()
      }
      picker.value=examples[0].code
      picker.onchange()
    }catch(e){fail(e)}
  }
  const mode=()=>{for(const k of ['a','b','why'])field(k).required=field('mode').value!=='find'}
  field('mode').onchange=mode
  mode()
  field('card').onreset=()=>{setTimeout(mode,0);clear()}
  field('card').oninput=clear
  form('card'+version,async()=>{
    const input={sources:field('refs').value.split(/\r?\n/).map(x=>x.trim()).filter(Boolean),
      question:field('question').value,mode:field('mode').value}
    if(input.mode!=='find')Object.assign(input,{lang:field('lang').value,key:field('key').value,
      options:[field('a').value,field('b').value],feedback:field('why').value})
    const controls=Array.from(field('card').elements).filter(e=>!e.disabled)
    controls.forEach(e=>e.disabled=true)
    const status=field('progress')
    clear()
    status.textContent=input.mode==='find'?'Шукаю правило…':'Перевіряю завдання на локальних моделях…'
    try{
      render(await api('study'+version+'/diagnose',input))
      status.textContent='Готово. Результат нижче.'
    }catch(e){status.textContent=e.message}
    finally{controls.forEach(e=>e.disabled=false)}
  })
}
bindReview('29',headline29,render29)
bindReview('33',summary33,d=>reviewCard(d,'33'))
for(const v of ['30','31','32'])bindReview(v,s=>reviewHeadline(s,v),d=>reviewCard(d,v))
const status28={OK:'Без зауважень',FALSE:'Змістова суперечність',AMBIGUOUS:'Дві правильні відповіді',WEAK:'Пояснення про іншу тему',UNSURE:'Недостатньо узгоджених доказів'}
const advice28={
  OK:'Звірте цитати з поясненням. Модель могла помилитися навіть за однакового вибору в обох порядках.',
  FALSE:'Порівняйте ключ і пояснення з основним фрагментом. Перевірте, чи збережені умови й послідовність дій.',
  AMBIGUOUS:'Перевірте, чи можна обґрунтувати кожну відповідь. Якщо обидві доречні, уточніть запитання або змініть дистрактор.',
  WEAK:'Перевірте, чи пояснення обґрунтовує саме вибір у цьому завданні. Сформулюйте його за цільовим джерелом.',
  UNSURE:'Перегляньте невідповідності цитат і вибір після перестановки. За невизначеності немає підстав автоматично змінювати ключ.'
}
const stance28={S:'Підтримано',C:'Суперечить джерелу',R:'Інша тема',U:'Без підтвердження'}
const choices28={A:'A',B:'B',BOTH:'обидві',NONE:'жодна',U:'невідомо'}
function loadCard28(t){
  for(const i of [1,2]){
    $('name28'+i).value=t?.sources[i-1].name??''
    $('ref28'+i).value=t?.sources[i-1].text??''
  }
  $('focus28').value=t&&t.sources[1].name===t.focus?'2':'1'
  $('question28').value=t?.question??''
  $('answer28a').value=t?.options[0]??''
  $('answer28b').value=t?.options[1]??''
  $('key28').value=t?.key??'A'
  $('why28').value=t?.feedback??''
}
function summary28(s,names){
  const root=$('metrics28')
  root.replaceChildren()
  if(!s.scores)return
  const m=s.scores.panel
  root.append(make('p',m.accepted?'Критерії серії виконано.':'Не всі критерії виконано. Для автоматичного допуску результат непридатний.',m.accepted?'tag':'warning'))
  const grid=make('div',null,'cols28')
  for(const [label,n,total,note] of [['Зупинено змінених',m.stopped,90,'З них невизначених '+m.uncertain],['Хибні зупинки',m.false_holds,30,'Допустимо до трьох'],['Точно названо причину',m.diagnosed,90,'Збіг із внесеною зміною'],['Пройшли після відновлення',m.after_pass,90,'Копії повернуто до тексту оригіналу']]){
    const card=make('div',null,'panel')
    card.append(make('strong',label+' · '+n+' / '+total),make('small',note))
    grid.append(card)
  }
  root.append(grid,make('h2','Рішення моделей'))
  const box=make('div',null,'scroll28'),tbl=make('table')
  const row=(tag,values)=>{const tr=make('tr');for(const value of values)tr.append(make(tag,value));tbl.append(tr)}
  row('th',['Модель','Точна причина з 90','Хибні з 30','Обидва порядки правильно з 30','Рішення з правильним джерелом і тлумаченням з 360'])
  for(const n of names){
    const v=s.scores[n],c=s.checks[n]
    row('td',[n,v.diagnosed,v.false_holds,c.stable_correct,c.exact_codes])
  }
  box.append(tbl)
  root.append(box,make('p','Кожна версія дає три оцінки тверджень. Однакові твердження в межах завдання можуть використовувати спільну відповідь. Для спільного рішення потрібні три однакові голоси із чотирьох. Інші випадки залишаються невизначеними.'),
   make('p','У серії виконано '+s.measured.calls+' викликів. За скороченим маршрутом четверта модель не вплинула б на рішення для '+s.early.before+' із 120 початкових версій. Людських оцінок немає.'))
}
$('evidence28').onclick=async()=>{
  show('pilot28')
  try{
    const {summary,names,examples}=await api('study28')
    summary28(summary,names)
    const example=$('example28')
    if(example.options.length===1){
      for(const name of names)$('model28').add(new Option(name,name))
      $('model28').add(new Option('Усі чотири моделі','panel'))
      $('model28').add(new Option('Скорочений маршрут','adaptive'))
      examples.forEach((r,i)=>example.add(new Option(r.id+' · '+r.task.focus,String(i))))
      example.onchange=()=>loadCard28(examples[example.value]?.task)
    }
  }catch(e){fail(e)}
}
$('card28').onreset=()=>{
  $('out28').replaceChildren()
  $('run28').textContent=''
}
function findings28(card,data){
  const entry=make('article',null,'panel')
  entry.append(make('h3',card.question),make('h2',status28[data.result]),make('p',advice28[data.result]),
    make('small','Джерело · '+card.focus+' · Ключ '+card.key))
  for(const [name,r] of Object.entries(data.readers)){
    const box=make('details')
    box.open=true
    box.append(make('summary',name+' · '+status28[r.result]))
    const back={A:'B',B:'A'}[r.codes[3]]??r.codes[3]
    box.append(make('p','За самими твердженнями · '+status28[r.grounded]+'.'))
    box.append(make('p','Початковий вибір · '+choices28[r.codes[2]]+'. Після перестановки в початкових позначеннях · '+choices28[back]+'. '+(r.both_correct?'Ключ підтверджено в обох порядках.':'Стійкий збіг із ключем відсутній.')))
    for(const [i,title] of ['A','B','Пояснення'].entries()){
      const ref=r.citations[i]
      box.append(make('strong',title+' · '+stance28[r.checked[i]]),make('p',i===2?card.feedback:card.options[i]))
      if(ref){
        const q=make('blockquote',ref.quote)
        q.append(make('small',ref.source+(ref.matches?'':' · Посилання не відповідає ролі джерела.')))
        box.append(q)
      }else box.append(make('small','Модель не вказала джерело.'))
    }
    entry.append(box)
  }
  entry.append(make('small',data.usage.calls+' викл. · '+data.usage.seconds+' с · '+(data.usage.input_tokens+data.usage.output_tokens)+' токенів'),
    button('Відновити цю спробу',()=>{
      $('example28').value=''
      loadCard28(card)
      $('model28').value=card.profile
      $('card28').scrollIntoView()
    }))
  const out=$('out28')
  out.prepend(entry)
  if(out.children.length>2)out.lastChild.remove()
}
form('card28',async()=>{
  const sources=[1,2].map(i=>({name:$('name28'+i).value.trim(),text:$('ref28'+i).value.trim()}))
  const card={profile:$('model28').value,sources,focus:sources[Number($('focus28').value)-1].name,
    options:[$('answer28a').value,$('answer28b').value],question:$('question28').value,key:$('key28').value,feedback:$('why28').value}
  const controls=Array.from($('card28').elements).filter(e=>!e.disabled)
  controls.forEach(e=>e.disabled=true)
  const status=$('run28')
  status.textContent='Звіряю твердження з джерелами та перевіряю обидва порядки…'
  try{
    const data=await api('study28/diagnose',card)
    findings28(card,data)
    status.textContent='Готово. Остання спроба показана першою. Цитати відтворено за номерами, тлумачення може бути помилковим.'
  }catch(e){status.textContent=e.message}
  finally{controls.forEach(e=>e.disabled=false)}
})

const verdict27={OK:'Зауважень немає',AMBIGUOUS:'Неоднозначність',FALSE:'Змістова помилка',WEAK:'Методичний недолік',UNSURE:'Не визначено'}
const routes27={rules:'Програмне правило',one:'Llama 3.2',two:'Llama 3.2 і Gemma 4'}
const advice27={OK:'Звірте пояснення з джерелом. Рішення автоматичне й може пропустити помилку.',AMBIGUOUS:'Перевірте, чи обидві відповіді можна обґрунтувати. Замініть другу правильно сформульовану відповідь правдоподібною хибною.',FALSE:'Зіставте ключ та кожне твердження пояснення з фрагментом джерела.',WEAK:'Приберіть підказку з умови та поясніть правило, за яким обирають відповідь.',UNSURE:'Процедура не дала однозначного висновку. Уточніть умову або джерело.'}
$('pedagogy').onclick=async()=>{
  show('pilot27')
  const target=$('summary27')
  try{
    const {summary:s,examples}=await api('study27')
    const menu=$('example27')
    if(menu.options.length===1){
      examples.forEach((e,i)=>menu.add(new Option(e.title,String(i))))
      menu.onchange=()=>{
        const f=$('task27').elements
        const t=examples[menu.value]?.task
        for(const k of ['stem','source','key','feedback'])f[k].value=t?.[k]??(k==='key'?'A':'')
        f.a.value=t?.options[0]??''
        f.b.value=t?.options[1]??''
      }
    }
    target.replaceChildren()
    if(!s.scores)return
    const m=s.scores.adaptive
    const unmet=[]
    if(m.false_holds/30>s.config.limits.max_false)unmet.push('Забагато хибних зупинок.')
    if(m.stopped/90<s.config.limits.min_stop)unmet.push('Замало зупинок змінених версій.')
    target.append(make('p',s.accepted?'Обидва критерії виконано':unmet.join(' ')+' Використовуйте як допоміжну перевірку.',s.accepted?'tag':'warning'))
    const metrics=make('div',null,'grid')
    for(const [l,n,total,bound] of [['Зупинено змінених',m.stopped,90,'Ціль ≥ 95%'],['Хибні зупинки',m.false_holds,30,'Ціль ≤ 10%'],['Правильно названо дефект',m.exact_bad,90,'Без невизначених рішень'],['Пройшли після відновлення',m.restored_pass,90,'Відновлено з історії']]){
      const block=make('div',null,'panel')
      const bar=make('progress')
      bar.max=total;bar.value=n;bar.setAttribute('aria-label',l)
      block.append(make('strong',l+' · '+n+' / '+total),bar,make('small',bound))
      metrics.append(block)
    }
    target.append(metrics,make('p','Зупинка охоплює і невизначені відповіді. Серед змінених версій таких '+m.unsure+'. Після внесення дефекту рішення змінилося з пропуску на зупинку в '+m.paired.new+' із 90 пар.'))
    const breakdown=make('div',null,'panel')
    breakdown.append(make('h2','Чи правильно названо причину?'))
    for(const [k,label] of [['FALSE','Змістова помилка'],['AMBIGUOUS','Неоднозначність'],['WEAK','Методичний недолік']]){
      const group=m.by_kind[k]
      breakdown.append(make('p',label+' · точно '+group.exact+' з '+group.n+' · зупинено '+group.stopped+' · невизначено '+group.unsure))
    }
    target.append(breakdown)
    const tbl=make('table')
    const row=(vals,cell)=>{const tr=make('tr');for(const v of vals)tr.append(make(cell,v));tbl.append(tr)}
    row(['Перевірка','Зупинено з 90','Хибні з 30','Точна категорія зі 120','Запити'], 'th')
    for(const [k,label] of [['rules','Правила'],['llama3.2:3b','Llama 3.2'],['gemma4:latest','Gemma 4'],['panel','Обидві моделі'],['adaptive','Адаптивна']]){
      const v=s.scores[k]
      row([label,v.stopped,v.false_holds,v.exact,s.cost.initial[k].calls],'td')
    }
    const box=make('div',null,'scroll27')
    box.append(tbl)
    target.append(box,make('p','У таблиці враховано запити первинного етапу. Для окремих моделей показано лише рецензії з ключем. Адаптивний маршрут розраховано з тих самих відповідей. У повній серії разом із повторами виконано '+s.measured.calls+' викликів Ollama.'))
    if(s.position){
      const probe=make('details',null,'panel')
      probe.append(make('summary','Додаткова перевірка порядку відповідей · '+s.position.measured.calls+' запитів'))
      for(const [name,g] of Object.entries(s.position.scores)){
        probe.append(make('p',name+' · правильний вибір в обох порядках '+g.both_correct+' / 30. Після перестановки обрано той самий зміст у '+g.same_answer+' парах, ту саму літеру — у '+g.same_slot+', без однозначного вибору — '+g.unresolved+'.'))
      }
      target.append(probe)
    }
  }catch(e){fail(e)}
}
$('flip27').onclick=()=>{
  const {a,b,key}=$('task27').elements
  const saved=a.value
  a.value=b.value
  b.value=saved
  key.value=key.value==='A'?'B':'A'
  $('run27').textContent='Порядок і ключ змінено. Перевірте посилання на літери в умові й поясненні перед запуском.'
}
$('clear27').onclick=()=>{
  $('task27').reset()
  $('decisions27').replaceChildren()
  $('run27').textContent=''
}
form('task27',async()=>{
  const data=Object.fromEntries(new FormData($('task27')))
  const {a,b,...rest}=data
  const status=$('run27')
  status.textContent='Перевіряю…'
  const controls=Array.from($('task27').elements).filter(el=>!el.disabled)
  controls.forEach(el=>el.disabled=true)
  try{
    const r=await api('study27/diagnose',{...rest,options:[a,b]})
    const box=make('div',null,'panel')
    box.append(make('h3',routes27[r.stage]),make('h2',verdict27[r.label]),make('p',advice27[r.label]))
    for(const [name,[choice,label]] of Object.entries(r.votes)){
      box.append(make('p',name+' · без ключа '+choice+' · '+verdict27[label]))
    }
    box.append(disclosure('Переглянути запитання',data.stem+'\nA · '+a+'\nB · '+b+'\nКлюч · '+data.key+'\n'+data.feedback+'\n'+data.source),
      make('small',r.usage.calls+' викл. · '+r.usage.seconds+' с · '+(r.usage.input_tokens+r.usage.output_tokens)+' токенів'))
    box.append(button('Відновити цей текст у формі',()=>{
      const f=$('task27').elements
      $('example27').value=''
      for(const [k,v] of Object.entries(data))f[k].value=v
      status.textContent='Відновлено копію. Для нового рішення повторіть перевірку.'
      $('task27').scrollIntoView()
    }))
    const logs=$('decisions27')
    logs.prepend(box)
    if(logs.children.length>2)logs.lastChild.remove()
    status.textContent='Показано до двох останніх результатів. Перший — найновіший.'
  }catch(e){status.textContent=e.message}
  finally{controls.forEach(el=>el.disabled=false)}
})

$('paired').onclick=async()=>{
  show('calibration')
  const target=$('paired-summary')
  target.replaceChildren()
  try{
    const x=await api('study24')
    if(!x.baseline)return
    for(const r of [x.baseline,x.candidate]){
      const card=make('div',null,'panel')
      card.append(make('h2',r.reviewer))
      for(const [label,value,max] of [['Пройшли контрольні версії',r.outcomes.pass,30],['Правки пройшли повторну перевірку',r.outcomes.restored,90]]){
        const bar=make('progress')
        bar.max=max;bar.value=value
        bar.setAttribute('aria-label',label+' · '+r.reviewer)
        card.append(make('strong',label+' · '+value+' / '+max),bar)
      }
      card.append(make('p','Модель пропустила дефектів · '+r.initial.model.FN+' із 90. Після застосування правил · '+r.initial.combined.FN+'.'))
      card.append(make('p','Потрібне окреме рішення щодо розбіжності з обчисленням · '+(r.controls.confirm+r.candidates.confirm)+'. Такі випадки залишаються непогодженими.'))
      target.append(card)
    }
  }catch(error){fail(error)}
}
$('paired-form').onsubmit=async ev=>{
  ev.preventDefault()
  const status=$('paired-status'),button=ev.target.querySelector('button')
  button.disabled=true
  status.textContent='Відтворюю обидві серії…'
  try{
    const read=async id=>{
      const file=$(id).files[0]
      if(!file||file.size>5000000)throw Error('Виберіть журнал розміром до 5 МБ.')
      // Keep the input bytes as text. Parsing and reserializing in JS changes
      // Python float values such as 1.0, which invalidates the recorded checksum.
      const text=await file.text()
      JSON.parse(text)
      return text
    }
    const logs={baseline:await read('base-log'),candidate:await read('new-log')}
    const r=await fetch('/api/study24/compare',{method:'POST',headers:{'Content-Type':'application/json','X-CC-Studio':'1'},body:JSON.stringify(logs)})
    if(!r.ok)throw Error('Потрібні цілі журнали однієї серії з різними локальними рецензентами.')
    const link=make('a','Завантажити результати')
    const url=URL.createObjectURL(await r.blob())
    link.href=url;link.download='AI-Studio-2.4-Expert-Panel-UK.zip';link.click()
    setTimeout(()=>URL.revokeObjectURL(url),60000)
    status.textContent='Готово. Розпакуйте ZIP і відкрийте Coordinator.html. Експертам передайте тільки окремі бланки.'
  }catch(error){status.textContent=error instanceof SyntaxError?'Перевірте формат JSON.':error.message}
  finally{button.disabled=false}
}
$('trial-log').onchange=async ev=>{
  const file=ev.target.files[0]
  if(!file)return
  $('trial-status').textContent='Перевіряю записи на цьому комп’ютері…'
  try{
    if(file.size>12000000)throw Error('Завеликий журнал.')
    const response=await fetch('/api/study23/replay',{method:'POST',headers:{'Content-Type':'application/json','X-CC-Studio':'1'},body:file})
    if(!response.ok)throw Error('Перевірте файл журналу та версію протоколу.')
    const link=make('a','Завантажити перевірений комплект')
    const url=URL.createObjectURL(await response.blob())
    link.href=url
    link.download='AI-Studio-2.3-Expert-Panel-UK.zip'
    link.click()
    setTimeout(()=>URL.revokeObjectURL(url),60000)
    $('trial-status').textContent='Рішення відтворено. Перегляньте Coordinator.html у завантаженому архіві. Зведення на цій сторінці залишилося без змін.'
  }catch(error){$('trial-status').textContent=error.message}
  finally{ev.target.value=''}
}
$('series').onclick=async()=>{
  show('trial')
  const target=$('trial-results')
  target.replaceChildren()
  try{
    const x=await api('study23')
    $('trial-kit').hidden=!x.local
    $('trial-origin').textContent=x.local?'Зведення з локального прогону.':'Зведення опублікованої серії. Для детального комплекту виберіть приватний evidence.json або виконайте локальний цикл. Журнал обробляється на цьому комп’ютері.'
    const stats=make('div',null,'panel')
    stats.append(make('h2','Що змінилося після перевірок'),
      make('p','До правок система зупинила '+x.initial.combined.TP+' із 90 версій з помилкою та '+x.initial.combined.FP+' із 30 правильних.'),
      make('p','Програмні правила зупинили '+x.initial.rules.TP+' із 90 дефектних і '+x.initial.rules.FP+' із 30 правильних. Модель '+x.reviewer+' зупинила відповідно '+x.initial.model.TP+' та '+x.initial.model.FP+'.'),
      make('p','З еталоном збіглися '+x.exact_proposals+' із '+x.proposed+' запропонованих правок.'),
      make('p','Після '+x.proposed+' повторних перевірок прийнято '+x.accepted+' правок. Відхилено '+x.outcomes.rollback+'. На розгляд викладача передано '+x.pending+' версій із зауваженнями.'))
    const compare=make('div',null,'panel')
    compare.append(make('h2','Сліпі відповіді моделей'),make('p','По 30 задач на кожен тип. Модель бачила умови й варіанти без ключів.'))
    for(const [model,result] of Object.entries(x.blind)){
      const meter=make('progress')
      meter.max=90;meter.value=result.total;meter.setAttribute('aria-label',model)
      compare.append(make('strong',model+' · '+result.total+' / 90'),meter,
        make('p','Поріг '+result.family[0]+'　·　Бюджет '+result.family[1]+'　·　Арифметика '+result.family[2]))
    }
    compare.append(make('small','Рішення на цих шаблонах не є оцінкою навчальних результатів слухачів.'))
    target.append(stats,compare)
  }catch(e){fail(e)}
}
async function init(){
  await recent()
  const data=await api('status')
  pilot=data.pilot
  for(const f of data.formats)$('focus').add(new Option(f.code+' · '+f.names[0],f.code))
  await rules()
  $('modelState').textContent=data.online?'● Ollama · '+data.models.length+' лок.':'Ollama недоступна'
  for(const name of data.models.filter(n=>!n.includes('embed')))$('models').append(make('option',name))
  if(data.models.length)$('locals').value=data.models.filter(n=>!n.includes('embed')).slice(0,4).join(', ')
}
init().catch(fail)
