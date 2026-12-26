document.querySelector('#slot').textContent='Рецензент '+data.reader
let stage=0, pos=0, blind={}, ratings={}, dirty=false
const title=(n,text)=>node('div',n+'  /  '+text,'over')
const output=complete=>({
  reader:data.reader,dataset:data.dataset,version:data.version,complete,blind,ratings,
  ...(complete?{}:{stage,pos})
})
const store=complete=>{
  download((paired26?'Studio-26-':data.version==='paired-v25'?'Studio-25-':'Studio-')+data.reader+(complete?'-ratings':'-draft')+'.json',output(complete))
  dirty=false
}
window.addEventListener('beforeunload',event=>{if(dirty){event.preventDefault();event.returnValue=true}})
function restore(x){
  if(x.reader!==data.reader||x.complete!==false||![0,1].includes(x.stage)||!Number.isInteger(x.pos)||x.pos<0||x.pos>=(x.stage?data.order:data.topics).length)throw Error()
  if(!x.blind||!x.ratings||Array.isArray(x.blind)||Array.isArray(x.ratings)||typeof x.blind!=='object'||typeof x.ratings!=='object')throw Error()
  if((!x.stage&&Object.keys(x.ratings).length)||(x.stage&&!equalKeys(x.blind,data.topics)))throw Error()
  for(const [key,value] of Object.entries(x.blind))if(!data.topics.includes(key)||!Array.isArray(value)||value.length!==2||value.some(v=>v!==null&&![0,1,2,3].includes(v))||(x.stage&&!validBlind(value)))throw Error()
  for(const [key,value] of Object.entries(x.ratings))if(!data.order.includes(key)||!ratingShape(value)||(value.decision!==''&&!Object.hasOwn(decisions,value.decision))||typeof value.note!=='string'||value.note.length>400)throw Error()
  if(dirty&&!confirm('Відкрити чернетку замість незбережених відповідей?'))return
  stage=x.stage;pos=x.pos;blind=x.blind;ratings=x.ratings;dirty=false;paint()
}
function radio(group,value,label,checked,change){
  const option=node('label',undefined,'answer')
  const r=node('input')
  r.type='radio';r.name=group;r.value=value;r.checked=checked
  r.onchange=()=>{change();dirty=true}
  option.append(r,node('span',label));return option
}
function intro(){
  app.replaceChildren(title('01','Незалежна експертиза'),node('h1','Перевірка мікрокурсів'),node('p','Ви працюєте з матеріалами за '+data.topics.length+' темами українською й англійською. Керуйтеся лише умовами та правилами на сторінці.'))
  const panel=node('section')
  panel.append(node('h2','Спочатку розв’яжіть завдання'),node('p','Дайте власні відповіді на '+data.topics.length*2+' запитань. Після підтвердження цього етапу вони стануть недоступними для редагування.'),node('h2','Потім перевірте матеріали'),node('p','Оцініть '+data.order.length+' версій. Порівняйте запропоновані ключі та пояснення із джерелом. Повторення тем заплановане. Оцінюйте кожну версію самостійно.'))
  app.append(panel,node('p','Не обговорюйте відповіді з колегами до завершення. Працюйте без ШІ. Перед виходом збережіть чернетку. Після завершення поверніть координатору підсумковий JSON без особистих даних.','muted'),
    controls(btn('Почати',paint,'main'),pick('Відновити чернетку',restore)))
}
function paint(){
  app.replaceChildren();notice.textContent='';window.scrollTo(0,0)
  const sequence=stage?data.order:data.topics
  const key=sequence[pos]
  const packet=stage?data.cards[key]:null
  const task=data.tasks[stage?packet.topic:key]
  const line=node('div',undefined,'line')
  const progress=node('progress');progress.max=sequence.length;progress.value=pos+1
  line.append(title(stage?'02':'01',stage?'Експертиза · '+key:'Власні рішення'),node('b',(pos+1)+' / '+sequence.length))
  const rule=node('div',undefined,'source')
  rule.append(node('strong','Правило з джерела'),node('div',task.rule))
  app.append(line,progress,node('h1',task.title),node('p',task.audience+' · '+task.goal),rule)
  if(stage===0){
    const grid=node('div',undefined,'grid')
    const answers=blind[key]??=[null,null]
    task.questions.forEach((q,index)=>{
      const panel=node('section')
      panel.append(node('div','ЗАВДАННЯ '+(index+1),'over'),node('h3',q.body))
      q.options.forEach((v,i)=>panel.append(radio('q'+index,i+1,v,answers[index]===i+1,()=>{answers[index]=i+1})))
      panel.append(radio('q'+index,0,'Неможливо визначити',answers[index]===0,()=>{answers[index]=0}))
      grid.append(panel)
    })
    app.append(grid)
  }else{
    const panel=node('section')
    panel.append(node('h2','Зміст на рецензію'),node('p','Виділено запропонований ключ. Перевірте його разом із поясненням.','muted'))
    packet.items.forEach((item,i)=>{
      const part=node('div',undefined,'list')
      part.append(title(i?'0'+i:'00',i?'Залік':'Практика'),node('h3',item.body))
      const list=node('ol')
      item.options.forEach((v,n)=>list.append(node('li',v+(n+1===item.selected?'  ·  запропонований ключ':''),n+1===item.selected?'chosen':'')))
      part.append(list,node('strong','Пояснення для слухача'),node('p',item.feedback));panel.append(part)
    })
    const r=ratings[key]??={decision:'',note:'',...(paired26?{checked:false}:{})}
    const form=node('section')
    form.append(node('h2','Чи готова версія до використання?'),node('p','Позначте головну проблему. Якщо їх кілька, опишіть решту нижче.'))
    if(paired26){
      const check=node('input')
      check.type='checkbox';check.checked=r.checked
      check.onchange=()=>{r.checked=check.checked;dirty=true}
      const line=node('label',undefined,'answer')
      line.append(check,node('span','Я окремо звірив розрахунки й кінцеву дію кожного пояснення з правилом, включно з практикою.'))
      form.append(line)
    }
    for(const [value,label] of Object.entries(decisions))form.append(radio('rating',value,label,r.decision===value,()=>{r.decision=value}))
    const text=node('textarea')
    text.maxLength=400;text.rows=3;text.value=r.note;text.id='note'
    text.placeholder='Зазначте, де є суперечність і що потрібно змінити. Без персональних даних.'
    text.oninput=()=>{r.note=text.value;dirty=true}
    const comment=node('label','Обґрунтування · обов’язкове для зауважень')
    comment.htmlFor='note';form.append(node('br'),comment,text)
    app.append(panel,form)
  }
  const back=btn('Назад',()=>{pos--;paint()});back.disabled=pos===0
  const last=pos===sequence.length-1
  const next=btn(!last?'Далі →':stage?'Перевірити повноту':'Зафіксувати відповіді',()=>{
    if(stage&&paired26&&!ratings[key].checked)return warn('Підтвердьте перевірку обчислень та висновків.')
    if(stage?!validRating(ratings[key]):!validBlind(blind[key]))return warn(stage?'Оберіть висновок і поясніть зауваження.':'Дайте відповіді на обидва запитання.')
    if(!last){pos++;paint();return}
    const missed=sequence.findIndex(k=>stage?!validRating(ratings[k]):!validBlind(blind[k]))
    if(missed>=0){pos=missed;paint();return warn('Заповніть пропущені відповіді.')}
    if(!stage){
      if(!confirm('Зафіксувати всі рішення і перейти до рецензування? Повернутися до першого етапу буде неможливо.'))return
      stage=1;pos=0;dirty=true;paint()
    }else finish()
  },'main end')
  app.append(controls(back,btn('Зберегти чернетку',()=>store(false)),next))
}
function finish(){
  app.replaceChildren(title('03','Підсумок'),node('h1','Оцінено всі '+data.order.length+' версій'),node('p','Перевірте висновки. Натисніть код версії для виправлення оцінки або збережіть результат і передайте координатору лише цей JSON.'))
  const list=node('section')
  data.order.forEach((key,i)=>list.append(controls(btn(key,()=>{pos=i;paint()}),node('span',decisions[ratings[key].decision]))))
  app.append(controls(btn('Завантажити результат',()=>store(true),'main'),btn('Зберегти чернетку',()=>store(false))),list)
  window.scrollTo(0,0)
}
intro()
