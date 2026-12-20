const briefStore={}
let currentRun=null
function sourceWizard(sample=false){
 if(pendingEdit)return
 const language=ui,t=draftText(language)
 const box=popup(t('Створити курс із джерела','Build a course from a source'))
 const dialog=$('popup');dialog.classList.add('wizard')
 let last=null,active=false
 const previous=briefStore[language]||{}
 const input=(id,v,size=0,type='text')=>{
  const x=inp(v,invalidate,size,type);x.id='src-'+id;return x
 }
 const text=input('text',previous.raw??(sample?workshopText(language):''),10)
 const name=input('name',previous.title||''),aud=input('audience',previous.audience||(sample?t('Студенти ІТ','IT students'):t('Дорослі слухачі','Adult learners'))),goal=input('goal',previous.goal||'',2)
 name.placeholder=t('Автоматично з матеріалу','From the material')
 goal.placeholder=t('Автоматично за обраним маршрутом','Suggested from the route')
 name.maxLength=180;goal.maxLength=1800;aud.maxLength=260;text.maxLength=120000
 const mins=input('minutes',previous.minutes||20,0,'number'),pass=input('pass',previous.pass||75,0,'number')
 mins.min=5;mins.max=90;pass.min=1;pass.max=100
 const focus=list([['auto',t('Автоматичний добір','Select automatically')],['steps',t('Порядок дій','Procedure')],['terms',t('Розрізнення понять','Concepts')],['data',t('Числове порівняння','Data comparison')],['text',t('Ключові твердження','Key statements')]],previous.focus||'auto',invalidate)
 focus.id='src-focus'
 const ai=el('input');ai.type='checkbox';ai.id='src-ai'
 const model=input('model',previous.model||'gemma3:1b')
 const file=el('input');file.type='file';file.accept='.md,.markdown,.txt,.docx';file.id='src-file';file.hidden=true
 const grid=el('div',null,'draftGrid'),left=el('section'),right=el('section',null,'draftPreview')
 const intro=el('p',t('Вставте матеріал. Studio добере формат для кожного етапу, збере вправи з ключами й розподілить час.','Paste a source. Studio selects formats, builds activities with keys and allocates the time.'),'muted')
 const toolbar=el('div',null,'strip'),load=click(t('Відкрити файл','Open file'),()=>file.click()),trySample=click(t('Приклад MCP','MCP example'),()=>{text.value=workshopText(language);name.value='';goal.value='';focus.value='auto';invalidate()}),clear=click(t('Очистити','Clear'),()=>{text.value='';name.value='';goal.value='';invalidate();text.focus()},'link')
 toolbar.append(load,trySample,clear,file)
 const summary=el('small'),sourceField=field(t('Навчальний матеріал','Source material'),text)
 sourceField.append(summary)
 const details=el('details')
 details.append(el('summary',t('Як підготувати джерело','Source tips')),
  el('p',t('Підійде звичайний текст із трьома або більше повними реченнями. Заголовок можна почати з #. Для розпізнавання структури використовуйте окремі рядки.','Use prose with at least three full sentences. An optional heading starts with #. Use separate lines for structured content.')),
  el('p',t('• Термін — визначення. Щонайменше три пари.\n• 1. Дія, 2. Дія, 3. Дія. Один крок на рядок.\n• Назва | одиниця. Далі щонайменше три рядки виду Варіант | 15.\n• Ситуація | питання | правильна дія | хибна дія | інша хибна дія | пояснення.','• Term — definition. At least three pairs.\n• 1. Action, 2. Action, 3. Action. One step per line.\n• Name | unit. Follow with three or more rows such as Item | 15.\n• Case | question | correct action | wrong action | other wrong action | explanation.')),
  el('p',t('Після DOCX перевірте списки й таблиці. Ілюстрації та формули замініть текстовими поясненнями.','Check lists and tables after importing DOCX. Describe figures and equations in words.')))
 const brief=el('div',null,'draftInputs')
 brief.append(field(t('Назва курсу','Course title'),name),field(t('Аудиторія','Audience'),aud),field(t('Тривалість, хв','Minutes'),mins),field(t('Поріг, %','Pass mark, %'),pass))
 const extra=el('div'),aiLabel=field(t('Додати практичний кейс через локальну Ollama','Add a practice case with local Ollama'),ai);aiLabel.className='toggle'
 extra.append(field(t('Локальна модель','Local model'),model),el('p',t('Після запуску цей режим передасть тему, мету, аудиторію й окремі рядки службі 127.0.0.1:11434. Використовуйте локальну модель. Перевірте кейс до експорту. Якщо браузер блокує запит із сайту, запустіть локальну версію через open_local.py.','On generation, this option sends topic, outcome, audience and excerpts to 127.0.0.1:11434. Use an installed local model. Review before export. If blocked on Pages, use open_local.py in the local kit.'),'muted'))
 extra.hidden=true
 ai.onchange=()=>{extra.hidden=!ai.checked;invalidate()}
 const flow=el('div'),report=el('div',null,'bad'),buttons=el('div',null,'actions')
 report.id='generationFeedback';report.setAttribute('role','status')
 const run=click(t('Сформувати курс','Generate course'),generate,'primary'),apply=click(t('Відкрити в редакторі','Open in editor'),()=>{
  if(!last||!replaceOK())return
  course=structuredClone(last.course);courseDirty=true;ui=course.lang;hide()
  switchView(true);$('courseDetails').open=false
  courseNotice(t('Чернетка з джерела. Перевірте завдання та ключі. Після редагування збережіть JSON і завантажте SCORM.','Source-based draft. Check activities and keys, save the project JSON and download SCORM.'))
 },'primary')
 const savePlan=click(t('План JSON','Plan JSON'),()=>{
   if(last)projectFile({schema:'cc.plan/1',title:last.course.title,lang:language,route:last.kind,selectedBy:last.selectedBy,elements:last.map.map(({weight,...x},i)=>({...x,minutes:last.course.lessons[i].minutes,mode:last.course.lessons[i].mode})),references:last.src.refs},'ContentCreator-plan-'+language)
 })
 run.id='generate';apply.id='acceptCourse';savePlan.id='savePlan'
 buttons.append(run,apply,savePlan)
 right.append(el('div',t('ПЛАН І ПЕРЕВІРКА','PLAN AND REVIEW'),'kicker'),flow,report,buttons)
 left.append(intro,toolbar,sourceField,details,brief,field(t('Результат навчання','Learning outcome'),goal),field(t('Основна дія слухача','Primary learner action'),focus),aiLabel,extra)
 grid.append(left,right);box.append(grid)
 function values(){return {raw:text.value,title:name.value,goal:goal.value,audience:aud.value,minutes:+mins.value,pass:+pass.value,focus:focus.value,lang:language,model:model.value}}
 function invalidate(){
  if(active)currentRun?.abort()
  briefStore[language]=values()
  last=null;apply.hidden=savePlan.hidden=true;run.hidden=false;report.textContent=''
  summary.textContent=text.value.length.toLocaleString()+' / 120 000 · TXT, MD, DOCX'
  flow.replaceChildren(el('h3',t('Від джерела до SCORM','From source to SCORM')),el('p',t('1. Проаналізуйте джерело кнопкою нижче.\n2. Перевірте формат, тривалість і фрагменти, на яких побудовано вправи.\n3. Відкрийте курс у редакторі для перегляду й експорту.','1. Generate a draft below.\n2. Review the formats, time and source excerpts.\n3. Open in the editor to preview and export.')))
  flow.append(el('p',t('Базовий режим працює локально за шаблонами скілів. Мову джерела має бути узгоджено з мовою інтерфейсу.','Standard mode uses the skill templates locally. Use a source in the interface language.'),'muted'))
 }
 file.onchange=async()=>{
  const selected=file.files[0];file.value=''
  if(!selected)return
  try{
   const content=await readTeachingFile(selected,language)
   if(content.length>120000)throw Error(t('Текст завеликий. Оберіть уривок до 120 000 знаків.','Choose an excerpt of up to 120,000 characters.'))
   if(!box.contains(text)||!dialog.open)return
   text.value=content;name.value='';goal.value='';focus.value='auto';invalidate()
  }catch(e){report.textContent=e.message}
 }
 function review(r){
   last=r
   const {course:c,src}=r,tests=sequence(c).blocks.filter(x=>x.credit).length
   const visited=new Set(r.map.flatMap(x=>x.lines))
   flow.replaceChildren(el('h3',c.title),el('p',c.goal),el('p',t('Елементів ','Elements ')+c.lessons.length+' · '+mins.value+t(' хв · Завдань із балом ',' min · Scored tasks ')+tests+' · '+t('Поріг ','Pass ')+c.pass+'% · '+t('потрібно ','need ')+Math.ceil(c.pass*tests/100)+' / '+tests,'stat'))
   const countBy={steps:src.steps.length,terms:src.terms.length,text:src.core.length,data:src.numbers.length}
   const action={steps:t('упорядкованих кроків','ordered steps'),terms:t('пар термінів та визначень','term and definition pairs'),text:t('опорних тверджень','selected statements'),data:t('числових записів','numeric rows')}
   const why=r.selectedBy==='author'?t('Ваш вибір','Author selection'):r.selectedBy==='goal'?t('За результатом навчання','Based on the outcome'):t('За структурою джерела','Based on source structure')
   flow.append(el('p',why+' · '+action[r.kind]+' — '+countBy[r.kind]+'.','muted'))
   r.map.forEach((v,i)=>{
     const d=el('details',null,'sourceCard'),l=c.lessons[i]
     const caption=el('summary',(i+1)+'. '+l.code+' · '+l.name+' · '+l.minutes+t(' хв',' min'))
     const why=el('p',v.why)
     d.append(caption,why,el('p',v.skill+' · '+(l.mode==='score'?t('оцінювання','scored'):t('практика','practice')),'muted'))
     if(v.model){d.open=true;d.append(el('p',v.model+' · '+t('Перевірте ключ і пояснення.','Review the key and rationale.'),'note'))}
     l.blocks.forEach(b=>{
       d.append(el('b',b.title),el('p',b.body))
       if(b.rows)d.append(el('p',b.rows))
       if(b.options)d.append(el('p',b.options))
       if(b.key)d.append(el('p',t('Ключ — ','Key · ')+b.key))
       if(b.feedback)d.append(el('p',b.feedback))
     })
     d.append(el('b',t('Рядки джерела','Source lines')),el('p',v.lines.map(n=>'['+n+'] '+src.rows[n-1]).join('\n'),'muted'))
     flow.append(d)
   })
   flow.append(el('p',t('Використано рядків джерела — ','Source lines used · ')+visited.size+t('. Це вибірка. Перевірте пропуски й правильність ключів.','. Review source coverage and keys.'),'muted'))
   if(src.skipped)flow.append(el('p',t('Пропущено довгих фрагментів або рядків коду — ','Long excerpts or code lines skipped · ')+src.skipped,'note'))
   if(!src.cases.length&&!ai.checked)flow.append(el('p',t('Для перевірки перенесення додайте власну ситуацію. Базові завдання спираються на текст джерела.','For transfer, add your own case. Standard tasks use source wording.'),'muted'))
   apply.hidden=savePlan.hidden=false;run.hidden=true;apply.focus()
 }
 async function generate(){
  if(active){currentRun?.abort();return}
  invalidate()
  try{
    let r=sourceCourse(values())
    if(ai.checked){
      active=true;run.textContent=t('Зупинити генерацію','Cancel generation');currentRun=new AbortController()
      const ctrl=currentRun,timeout=setTimeout(()=>ctrl.abort(),150000)
      try{
       r=await addLocalCase(r,model.value.trim(),+mins.value,ctrl.signal)
       if(ctrl.signal.aborted||!dialog.open)return
      }finally{clearTimeout(timeout)}
    }
    review(r)
  }catch(e){report.textContent=e.message;report.scrollIntoView({block:'nearest'})}
  finally{active=false;run.textContent=t('Сформувати курс','Generate course')}
 }
 dialog.addEventListener('close',()=>{currentRun?.abort();dialog.classList.remove('wizard')},{once:true})
 invalidate()
}
$('sourceTab').onclick=()=>sourceWizard(false)
const launchFromURL=new URLSearchParams(location.search).get('course')
if(launchFromURL==='source')sourceWizard(true)
