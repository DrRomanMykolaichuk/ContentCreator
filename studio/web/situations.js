// Only source-backed or explicitly synthetic decisions. Generated answers never come from a language model.
function decisionPair(ctx,args){
 const {src,extras,parts}=ctx,{steps,terms,numbers}=src,t=draftText(args.lang)
 const goal=norm(args.goal),scope=args.focus||'auto'
 const pair=(method,items,make)=>[0,1].map(i=>{
   const [q,right,other,third,why]=make(i)
   return {method,evidence:items,q,choices:[right,other,third],why}
 })
 if(src.cases.length>=2&&!args.replaceCases)return src.cases.map(x=>({...x,method:'author',evidence:[x]}))
 if(extras.rule){
   const [label,str,a,b,c]=parts('rule')[0],cut=Number(str.replace(',','.'))
   if(!Number.isFinite(cut)||!numOK(str.replace(',','.'))||ccUnique([a,b,c]).length!==3)throw Error(t('Перевірте поріг і три дії правила.','Check the rule threshold and three actions.'))
   return pair('boundary',extras.rule,i=>{
    const x=+(cut+ i).toFixed(6)
    return [t('Синтетична заявка. ','Synthetic request. ')+label+' = '+x+'. '+t('Яку дію передбачає правило?','Which action follows the rule?'),i?b:a,i?a:b,c,label+' '+x+(i?' > ':' ≤ ')+cut+' → '+(i?b:a)]
   })
 }
 if(/tools\/list/i.test(ctx.raw)&&/tools\/call/i.test(ctx.raw)&&/@mcp\.tool/i.test(ctx.raw)&&scope==='auto'){
   const reg=t('Перевірити реєстрацію функції на сервері','Check registration on the running server'),call=t('Звірити поля виклику зі схемою інструмента','Compare call fields with the tool schema')
   const proof=ctx.rows.flatMap((s,i)=>/tools\/list|tools\/call|@mcp\.tool/i.test(s)?[{n:i+1}]:[])
   return pair('mcp',proof,i=>[t('Симуляція. ','Simulation. ')+(i?t('У tools/list видно filter_items з параметром values. Клієнт передає rows і отримує помилку входу. З чого почати?','tools/list shows filter_items with a values parameter. The client sends rows and gets an input error. What should you check first?'):t('filter_items локально працює. Після запуску tools/list показує інші функції, але filter_items відсутня. З чого почати?','filter_items works locally. After startup tools/list shows other functions but filter_items is missing. What should you check first?')),i?call:reg,i?reg:call,t('Переформатувати виведений результат','Reformat the returned result'),i?t('Інструмент видимий. Параметр rows не відповідає назві values у схемі.','Discovery worked. The field rows does not match values in the schema.'):t('Функції ще немає в переліку. Спочатку перевірте @mcp.tool() на запущеному сервері.','The tool is absent before invocation. Check @mcp.tool() on the running server first.')])
 }
 if(numbers.length&&(scope==='data'||scope==='auto'&&(!steps.length||/ліміт|час|показник|кільк|limit|time|numer|value/.test(goal)))){
  const n=numbers.slice().sort((a,b)=>a.value-b.value),start=n[Math.floor((n.length-1)/2)]
  const min=/містк|місц|вміст|вміщ|capacity|seat|fits|smallest/.test(norm(goal+' '+src.unit))
  const mid=Math.max(2,Math.min(99999999,Math.round(start.value)||2)),vals=[mid-1,mid,mid+1]
  return pair('constraint',numbers,i=>{
    const lim=min?mid+i:mid-i,j=min?1+i:1-i
    const axis=t('Синтетичні варіанти','Synthetic alternatives')+' · '+src.unit+'\n'+['X','Y','Z'].map((x,k)=>x+' = '+vals[k]).join(' · ')
    const prompt=min?t('Оберіть найменше значення, яке становить щонайменше ','Choose the smallest value that reaches at least '):t('Оберіть найбільше значення, що не перевищує ','Choose the greatest value that does not exceed ')
    const choices=['X','Y','Z'],right=choices.splice(j,1)[0]
    return [axis+'\n'+prompt+lim+' '+src.unit+'.',right,...choices,right+' = '+vals[j]+'. '+(i?t('Y порушує обмеження на одну одиницю.','Y misses the constraint by one unit.'):t('Рівність дозволена. Перехід до наступного значення погіршує вибір або порушує межу.','Equality is allowed. The adjacent options either violate the bound or give a worse fit.'))]
  })
 }
 if(steps.length&&scope!=='terms'&&scope!=='text'){
   return pair('repair',steps,i=>{
    const a=steps.slice(0,3).map(x=>x.s)
    ;[a[i],a[i+1]]=[a[i+1],a[i]]
    const fixes=[t('Поміняти місцями записи 1 і 2','Swap entries 1 and 2'),t('Поміняти місцями записи 2 і 3','Swap entries 2 and 3')]
    return [t('У журналі перших трьох дій переставлено два записи. Як відновити порядок з інструкції?','Two entries in the log of the first three actions were swapped. How do you restore the documented sequence?')+'\n'+a.map((s,j)=>(j+1)+'. '+s).join('\n'),fixes[i],fixes[1-i],t('Залишити журнал як є','Keep the log as written'),t('В інструкції попередня дія передує наступній. ','This is the documented order. ')+steps[i].s+' → '+steps[i+1].s]
   })
 }
 if(terms.length&&scope!=='text'){
   return pair('classification',terms.slice(0,3),i=>{
    const f=[0,1,2].map(j=>terms[j].right)
    ;[f[i],f[i+1]]=[f[i+1],f[i]]
    const actions=[t('Виправити підписи A та B','Correct labels A and B'),t('Виправити підписи B та C','Correct labels B and C')]
    return [t('Ви редагуєте навчальну пам’ятку. Які два підписи переплутано?','You are editing a job aid. Which two labels were switched?')+'\n'+f.map((v,j)=>'ABC'[j]+'. '+terms[j].left+' — '+v).join('\n'),actions[i],actions[1-i],t('Виправити підписи A та C','Correct labels A and C'),terms.slice(i,i+2).map(x=>x.left+' — '+x.right).join('\n')]
   })
 }
 return src.cases.map(x=>({...x,method:'author',evidence:[x]}))
}
function makeChoice(title,body,opts,feedback,offset=0,type='single',right=1){
 const a=ccUnique(opts)
 if(a.length<=right)throw Error('Check distinct options · '+title)
 const pos=(offset+Array.from(body).length)%a.length
 const correct=a.slice(0,right)
 a.push(...a.splice(0,pos))
 return {type,title,body,options:a.join('\n'),key:a.flatMap((v,i)=>correct.includes(v)?[i+1]:[]).join(','),feedback}
}
function evidenceType(c){
 const g=norm(c.goal)
 if(/реалізува|запрограм|написати (?:код|функці)|розробити|створити (?:власн|програм)|виконати (?:код|програм)|implement|build a|write (?:a |the )?(?:function|code)|deploy|program a/.test(g))return 'perform'
 if(/застосува|прийняти рішення|вирішити|діагност|обрати|вибрати|виправити|виявити|добрати|підібрати|оцінити обґрунт|нов(ий|ої|ого|у) (ситуац|випадк|задач|заявк|звернен)|diagnos|choose|apply|select a |decide|resolve|judge |detect |new (case|request|submission|situation)/.test(g))return 'apply'
 return 'recall'
}
