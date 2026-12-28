let course=null,courseDirty=false,pendingEdit=null,inCourse=false,cTimer

function emptyCourse(lang){
 return {schema:'cc.course/1',lang,title:lang==='uk'?'Мій курс':'My course',goal:'',audience:'',pass:80,lessons:[]}
}
function courseNotice(message='',warning=false){
 const e=$('courseNotice');e.textContent=message;e.hidden=!message;e.className=warning?'bad':'note'
}
function switchView(value){
 inCourse=value
 if(!course)course=emptyCourse(ui)
 $('courseMain').hidden=!value;$('lessonMain').hidden=value
 $('lessonTab').setAttribute('aria-pressed',String(!value))
 $('courseTab').setAttribute('aria-pressed',String(value))
 $('sourceTab').hidden=!!pendingEdit;$('editing').hidden=!pendingEdit;$('join').hidden=!!pendingEdit
 $('coursePreview').classList.remove('wide');$('right').classList.remove('wide')
 $('open').hidden=!!pendingEdit
 if(value){
   if(!courseDirty&&!course.lessons.length)course=emptyCourse(ui)
   clearTimeout(timer)
   translateUI();courseControls();courseRows();showCourse()
 }else{clearTimeout(cTimer);show()}
 window.scrollTo(0,0)
}
function changeCourse(relist=true){
 courseDirty=true;courseNotice()
 if(relist)courseRows()
 clearTimeout(cTimer)
 if(relist)showCourse()
 else cTimer=setTimeout(showCourse,320)
}
function courseControls(){
 const f=$('courseFields');f.replaceChildren()
 const edit=(key,u,e,rows=0,type='text')=>{
  let x=inp(course[key],v=>{course[key]=v;changeCourse(false)},rows,type)
  x.id='course-'+key
  if(type==='number'){x.min=1;x.max=100}
  else x.maxLength=key==='title'?180:key==='goal'?1800:260
  return field(tr(u,e),x)
 }
 const pair=el('div',null,'pair')
 pair.append(edit('audience','Аудиторія','Audience'),edit('pass','Поріг курсу, %','Pass mark, %',0,'number'))
 const policy=list([['standard',tr('За налаштуваннями елементів','Use lesson modes')],['decisions',tr('Два обов’язкові рішення','Two required decisions')],['external',tr('Виконання з оцінкою викладача','Instructor assessment')]],course.assessment||'standard',v=>{
   if(v==='standard')delete course.assessment
   else{
     course.assessment=v
     for(const l of course.lessons)l.mode=v==='decisions'&&l.code==='D1'?'score':'practice'
   }
   changeCourse()
 })
 policy.id='course-assessment'
 f.append(field(tr('Правило заліку','Assessment policy'),policy))
 f.append(edit('title','Назва курсу','Course title'),pair,edit('goal','Результат навчання','Learning outcome',2))
}
function showCourse(){
 clearTimeout(cTimer)
 const items=course.lessons,n=items.length,m=items.reduce((sum,x)=>sum+x.minutes,0)
 const scored=items.flatMap(x=>x.mode==='score'?x.blocks:[]).filter(b=>gradeTypes.includes(b.type)).length
 const blocks=items.reduce((sum,x)=>sum+x.blocks.length,0)
 $('courseHeading').textContent=course.title||tr('Без назви','Untitled')
 $('courseStats').textContent=tr('Елементів ','Elements ')+n+tr('  ·  Блоків ','  ·  Blocks ')+blocks+'  ·  '+m+tr(' хв',' min')+'  ·  '+course.lang.toUpperCase()
 $('course-pass').disabled=!scored
 $('scoreGuide').textContent=scored?tr('Завдань із балом — ','Scored questions · ')+scored+tr('. Вага однакова. Діє спільний поріг курсу. Потрібно правильних відповідей — ','. Equal weight. The course pass mark overrides lesson thresholds. Correct answers needed · ')+Math.ceil(scored*course.pass/100):tr('Усі елементи практичні. LMS отримає відмітку про завершення без бала.','Practice only. The LMS receives completion without a score.')
 const issues=checkCourse(course,ui)
 if(!issues.length)$('scoreGuide').textContent+=' '+assessmentNote(course,ui)
 $('save').disabled=$('courseHTML').disabled=$('courseZip').disabled=$('restartC').disabled=!!issues.length
 $('reviewCourse').disabled=!!issues.length
 if(!issues.length){
   const audit=redTeam(course,ui)
   $('reviewCourse').textContent=tr('Ред-тім','Red team')+' · '+(audit.blocks.length?audit.blocks.length+tr(' критичних',' blocking'):tr('Перевірити','Review'))
 }
 $('issues').textContent=n?issues.slice(0,5).join('\n'):''
 $('firstCourse').hidden=!!n
 const f=$('courseFrame');f.hidden=!!issues.length
 if(!issues.length)f.srcdoc=courseOutput(course,'preview')
 else f.removeAttribute('srcdoc')
 $('invalidC').hidden=!n||!issues.length
 $('invalidC').textContent=issues.slice(0,5).join('\n')
}
function courseRows(){
 const container=$('lessonList'),items=course.lessons
 container.replaceChildren()
 if(!items.length)container.append(el('p',tr('Додайте перший формат або виберіть кілька проєктів JSON. Курс відтворить елементи в порядку списку.','Choose a format or add several project JSON files. The order shown here is the playback order.'),'note'))
 items.forEach((l,i)=>{
  const card=el('article',null,'lessonCard')
  const summary=el('div',null,'strip'),title=el('div',null,'unitTitle')
  title.append(el('span',(i+1)+' · '+l.code,'badge'),el('b',l.title))
  const score=el('input');score.type='checkbox';score.checked=l.mode==='score'
  score.disabled=!l.blocks.some(b=>gradeTypes.includes(b.type))
  score.onchange=()=>{l.mode=score.checked?'score':'practice';changeCourse()}
  const check=field(tr('До оцінки','Scored'),score);check.className='toggle'
  if(score.disabled)check.title=tr('Немає оцінюваних завдань','No scorable tasks')
  summary.append(el('span',l.name+' · '+l.minutes+tr(' хв',' min'),'muted'),check)
  const tools=el('div',null,'controls')
  function control(key,u,e,action,disabled=false,cls=''){
   const b=click(tr(u,e),action,cls);b.dataset.act=key;b.disabled=disabled
   b.setAttribute('aria-label',tr(u,e)+' · '+(i+1))
   if(key==='up'||key==='down')b.textContent=key==='up'?'↑':'↓'
   tools.append(b)
  }
  const move=by=>{items.splice(i+by,0,items.splice(i,1)[0]);changeCourse();container.children[i+by].querySelector('button').focus()}
  control('edit','Редагувати','Edit',()=>startEdit(i))
  control('up','Перемістити вгору','Move up',()=>move(-1),i===0)
  control('down','Перемістити вниз','Move down',()=>move(1),i===items.length-1)
  control('copy','Копія','Clone',()=>addLessons([l],i+1))
  control('delete','Вилучити','Remove',()=>{if(confirm(tr('Вилучити елемент із курсу?','Remove this element from the course?'))){items.splice(i,1);changeCourse()}},false,'del')
  card.append(title,summary,tools);container.append(card)
 })
}
function startEdit(i){
 pendingEdit={doc,dirty,step,index:i,ui}
 swap(course.lessons[i])
 $('editingTitle').textContent=tr('Редагування елемента ','Editing element ')+(i+1)+' / '+course.lessons.length
 switchView(false)
}
function finishEdit(save){
 if(!pendingEdit)return
 const old=pendingEdit
 if(save){
   const issues=inspect(doc,ui)
   if(issues.length||doc.lang!==course.lang){alert(issues[0]||tr('Виберіть мову курсу.','Select the course language.'));return}
   const candidate=course.lessons.slice();candidate[old.index]=doc
   if(!fits(candidate))return
   course.lessons[old.index]=structuredClone(doc);courseDirty=true
 }else if(!discard())return
 pendingEdit=null;doc=old.doc;dirty=old.dirty;step=old.step;ui=old.ui
 courseNotice();switchView(true)
}
function fits(lessons){
 const json=JSON.stringify({...course,lessons})
 if(lessons.length>100||lessons.reduce((n,x)=>n+x.blocks.length,0)>500||new TextEncoder().encode(json).length>52*1024*1024){
   alert(tr('Перевищено межу 100 елементів, 500 блоків або 52 МіБ JSON.','Maximum 100 lessons, 500 blocks and 52 MiB of JSON.'));return false
 }
 return true
}
function addLessons(batch,index=course?.lessons.length||0){
 if(!batch.length)return
 const report=msg=>{if(inCourse)courseNotice(msg,true);else notify(msg,true);window.scrollTo(0,0)}
 const copies=[]
 for(const l of batch){
   const errors=inspect(l,ui)
   if(errors.length)return report(errors[0])
   copies.push({...structuredClone(l),schema:'cc.lesson/1'})
 }
 const lang=course?.lessons.length?course.lang:copies[0].lang
 if(copies.some(l=>l.lang!==lang))return report(tr('Усі елементи мають бути однією мовою. Збережіть курс або змініть мову матеріалу.','Use a single language. Save this course or change the lesson language.'))
 if(!course)course=emptyCourse(lang)
 const list=course.lessons.slice()
 list.splice(index,0,...copies)
 if(!fits(list))return
 if(!course.lessons.length){
   course.lang=lang
   course.audience||=copies[0].audience;course.goal||=copies[0].goal
   if(['Мій курс','My course',''].includes(course.title))course.title=copies[0].title
 }
 course.lessons=list;courseDirty=true
 switchView(true);$('courseDetails').open=list.length===copies.length
 courseNotice(tr('Додано копій — ','Copies added · ')+copies.length+tr('. Перевірте спільну мету й порядок.','. Check course outcome and order.'))
}
function replaceOK(){return !courseDirty||confirm(tr('Замінити курс із незбереженими змінами?','Replace the course with unsaved changes?'))}
function openCourse(data){
 const errors=checkCourse(data,ui)
 if(errors.length)throw Error(errors[0])
 if(!replaceOK())return
 course=structuredClone(data);ui=course.lang;courseDirty=false;courseNotice()
 switchView(true);$('courseDetails').open=false
}
function languageCourse(v){
 if(v===ui)return
 if(!courseDirty&&JSON.stringify(course)===JSON.stringify(exampleCourse(course.lang)))return openCourse(exampleCourse(v))
 if(!courseDirty&&JSON.stringify(course)===JSON.stringify(researchCourse(course.lang)))return openCourse(researchCourse(v))
 if(!course.lessons.length&&!courseDirty)course=emptyCourse(v)
 ui=v;switchView(true)
 if(course.lang!==ui)courseNotice(tr('Мова інтерфейсу змінилася. Власний курс зберіг мову матеріалів.','The interface language changed. Course content keeps its language.'))
}
function exportCourse(kind){
 showCourse()
 const errors=checkCourse(course,ui)
 if(errors.length)return courseNotice(errors[0],true)
 const base='CC-'+course.title.replace(/[^\p{L}\p{N}]+/gu,'-').slice(0,55)+'-'+course.lang
 if(kind==='json'){
  download(new Blob([JSON.stringify(course)],{type:'application/json'}),base+'.json');courseDirty=false
 }else{
  const warnings=course.lessons.map((l,i)=>sampleWarning(l)&&!['Вибір моделі ШІ','Choosing an AI model'].includes(l.title)&&!exampleCourse(l.lang).lessons.some(v=>v.title===l.title)?i+1:null).filter(Boolean)
  if(warnings.length&&!confirm(tr('Перевірте фрагменти прикладу в елементах ','Check remaining sample content in lessons ')+warnings.join(', ')+tr('. Експортувати?','. Export?')))return
  if(kind==='html')download(new Blob([courseOutput(course,'html')],{type:'text/html;charset=utf-8'}),base+'.html')
  else return reviewPanel(course,()=>download(archive(courseOutput(course,'scorm')),base+'-SCORM12.zip'))
 }
 courseNotice(tr('Файл підготовлено. Перевірте завантаження браузера.','File prepared. Check your downloads.'))
}
$('lessonTab').onclick=()=>{if(!pendingEdit&&inCourse){switchView(false)}}
$('courseTab').onclick=()=>{if(pendingEdit)finishEdit(true);else if(!inCourse){courseNotice();switchView(true)}}
$('join').onclick=()=>addLessons([doc])
$('cancelEdit').onclick=()=>finishEdit(false);$('applyEdit').onclick=()=>finishEdit(true)
$('fromLibrary').onclick=()=>picker(x=>{if(!course||!course.lessons.length||x.lang===course.lang)return addLessons([x]);if(Object.hasOwn(formats,x.code))return addLessons([original(x.code,course.lang)]);addLessons([x])})
$('fromJSON').onclick=()=>$('lessonFiles').click()
$('lessonFiles').onchange=async e=>{
 const files=[...e.target.files];e.target.value=''
 if(!files.length)return
 try{
   if(files.reduce((n,f)=>n+f.size,0)>60000000)throw Error(tr('Вибір перевищує 60 МБ.','Selection exceeds 60 MB.'))
   const docs=await Promise.all(files.map(async file=>JSON.parse((await file.text()).replace(/^\uFEFF/,''))))
   const lessons=docs.flatMap(d=>{
    if(d?.schema!=='cc.course/1')return [d]
    const issues=checkCourse(d,ui);if(issues.length)throw Error(issues[0]);return d.lessons
   })
   addLessons(lessons)
 }catch(err){courseNotice(err instanceof SyntaxError?tr('Помилка у файлі JSON.','Invalid JSON file.'):err.message,true)}
}
$('newCourse').onclick=()=>{if(!replaceOK())return;course=emptyCourse(ui);courseDirty=false;courseNotice();switchView(true);$('courseDetails').open=true}
$('tryC').onclick=$('exampleCourse').onclick=()=>openCourse(exampleCourse(ui))
$('restartC').onclick=showCourse
$('courseHTML').onclick=()=>exportCourse('html')
$('reviewCourse').onclick=()=>reviewPanel(course)
$('courseZip').onclick=()=>exportCourse('scorm')
$('expandC').onclick=()=>$('coursePreview').classList.toggle('wide')
document.addEventListener('keydown',e=>{if(e.key==='Escape')$('coursePreview').classList.remove('wide')})
const viewParam=new URLSearchParams(location.search).get('course')
$('openLab').onclick=()=>{if(discard())swap(original('T5',ui))}
$('day3').onclick=()=>{if(discard())openCourse(structuredClone(library.day3))}
$('research').onclick=()=>{if(discard())openCourse(researchCourse(ui))}
if(viewParam==='research')openCourse(researchCourse(ui))
else if(viewParam==='day3')openCourse(structuredClone(library.day3))
else if(viewParam==='demo')openCourse(exampleCourse(ui))
else if(viewParam==='1')switchView(true)
