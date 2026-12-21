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
  for(const id of ['brief','benchmark','job','alert'])$(id).hidden=id!==name
  if(name!=='job')active=''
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
  if(!pilot)return
  for(const [k,v] of Object.entries(pilot)){
    const f=$('create').elements[k]
    if(f.type==='checkbox')f.checked=v
    else f.value=v
  }
}
$('file').onchange=async ev=>{
  const file=ev.target.files[0]
  if(!file)return
  const text=await file.text()
  if(text.length>120000)return fail(Error('Джерело перевищує 120 000 знаків. Виберіть потрібний фрагмент.'))
  $('create').elements.source.value=text
}
$('cloud').onchange=()=>{$('remoteRow').hidden=!$('cloud').checked}
form('create',()=>{
  const data=Object.fromEntries(new FormData($('create')))
  data.minutes=Number(data.minutes)
  data.manual=!!data.manual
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
  const editable=job.state!=='ready'
  const panel=make('div',null,'panel')
  const refs=job.brief.source.split(/\r?\n/)
  const labels={title:'Заголовок',body:'Зміст',options:'Варіанти, по одному в рядку',key:'Ключ, нумерація з 1',feedback:'Зворотний зв’язок',rows:'Дані'}
  let changed=false
  const approve=make('input')
  approve.type='checkbox'
  const submitReview=button('Погодити й перевірити SCORM →',()=>submit('projects/'+job.id+'/release',{confirmed:approve.checked,revision:review.revision}),'primary')
  submitReview.disabled=true
  const save=button('Повторно перевірити правки',()=>submit('projects/'+job.id+'/edit',{course:job.course,refs:job.refs,revision:review.revision}))
  const mark=()=>{changed=true;approve.checked=false;approve.disabled=true;submitReview.disabled=true;save.className='primary'}
  panel.append(make('h2','Зміст і ключі'),make('p',job.plan.reason))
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
        if(editable&&labels[k]&&(block.type!=='lab'||['title','body','feedback'].includes(k)))d.append(field(labels[k],v,s=>{block[k]=s;mark()}))
        else d.append(make('small',labels[k]||k),make('pre',v))
      }
    }
    d.append(disclosure('Опорні рядки',job.refs[i].map(ref=>ref+' · '+refs[Number(ref.split('.')[0].slice(1))-1]).join('\n')))
    if(editable)d.append(field('Уривки джерела через кому',job.refs[i].join(', '),v=>{job.refs[i]=v.split(',').map(r=>r.trim());mark()}))
    panel.append(d)
  })
  if(editable)panel.append(save)
  parent.append(panel)
  const results=make('div',null,'panel')
  results.append(make('h2','Педагогічна перевірка'))
  for(const msg of review.problems)results.append(make('p',msg,'warning'))
  if(!review.problems.length)results.append(make('p','Блокувальних зауважень немає.','info'))
  if(review.student){
    results.append(make('strong','Відповіді моделі без доступу до ключів'))
    review.student.forEach((row,i)=>results.append(make('p',(i+1)+'. Вибір '+row.option+' · '+row.reason)))
  }
  if(review.critic)results.append(make('strong','Рецензент'),make('p',review.critic.advice))
  for(const f of review.studio.warnings)results.append(make('small',f.msg),make('br'))
  if(job.state==='review'){
    const check=make('label',null,'check')
    approve.onchange=()=>{submitReview.disabled=changed||!approve.checked}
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
  if(job.state==='busy'){
    const panel=make('div',null,'panel')
    panel.append(make('h2',job.step),make('progress'),make('p','Можна перейти до іншого проєкту. Залиште локальну програму запущеною.'))
    if(job.plan)panel.append(make('strong',job.plan.route.join(' → ')))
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
    node.append(card)
  }
  if(['blocked','ready','review'].includes(job.state))lessonEditor(job,node)
  if(job.calls?.length)node.append(disclosure('Журнал роботи агентів',job.calls.map(x=>x.role+'  ·  '+x.seconds+' с  ·  '+(x.valid?'JSON ✓':x.error)).join('\n')))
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
async function init(){
  await recent()
  const data=await api('status')
  pilot=data.pilot
  $('modelState').textContent=data.online?'● Ollama · '+data.models.length+' лок.':'Ollama недоступна'
  for(const name of data.models)$('models').append(make('option',name))
  if(data.models.length)$('locals').value=data.models.slice(0,4).join(', ')
}
init().catch(fail)
