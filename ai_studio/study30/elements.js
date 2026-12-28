const labels={OK:'Без дефекту',FALSE:'Суперечність',AMBIGUOUS:'Дві правильні',WEAK:'Інша тема',UNSURE:'Невизначено'}
const routes={keep:'Збережено',hold:'На уточнення',candidate:'Кандидат на заміну',rollback:'Відкат'}
const guards={ok:'Пройдено',invalid:'Некоректний текст',multiple:'Кілька речень',repeated:'Повтор попередньої спроби',language:'Мова',copy:'Повтор оригіналу',duplicate:'Однакові альтернативи'}
const votes={TRUE:'Підтверджено',FALSE:'Суперечність',UNRELATED:'Немає підстав',YES:'Так',NO:'Ні'}
const mk=(tag,text,cls)=>{
  const n=document.createElement(tag)
  if(text!=null)n.textContent=text
  if(cls)n.className=cls
  return n
}
const pct=(n,d)=>(100*n/d).toLocaleString('uk-UA',{maximumFractionDigits:1})+'%'
const sign=n=>(n>0?'+':'')+n
function table(parent,head,body,wide=true){
  const frame=mk('div',null,wide?'viewport':''),t=mk('table')
  for(const [i,line] of [head,...body].entries()){
    const tr=mk('tr')
    for(const value of line)tr.append(mk(i?'td':'th',value))
    t.append(tr)
  }
  frame.append(t)
  parent.append(frame)
}
