// Import editable lessons only. No code, HTML or opaque ZIP players are executed.
function exampleCourse(lang){
 const t=(a,b)=>lang==='uk'?a:b
 const data=[
 ['B1',t('Як відібрати допустимі моделі','How to identify feasible models'),t('Застосувати обидві межі й розпізнати випадок без рішення.','Apply both constraints and recognise an infeasible case.')],
 ['T1',t('Контрольований відбір','Guided selection'),t('Скласти множину допустимих моделей і вибрати найкращу.','Build a feasible set and select its best member.')],
 ['E1',t('Ціна однієї мілісекунди','The value of a millisecond'),t('Пояснити зміну переможця за двох близьких значень ліміту.','Explain the effect of a small change in the deadline.')],
 ['Q2',t('Перевірка на нових даних','Assessment with new data'),t('Самостійно вибрати сервіс і виявити недосяжну вимогу.','Choose a service independently and identify an impossible requirement.')]]
 const lessons=data.map(([code,title,goal])=>({...original(code,lang),title,goal}))
 lessons[2].blocks[1]={type:'reflect',title:t('Порівняння двох проб','Compare two trials'),body:t('Відтворіть результати для 299 та 300 мс за порога 84. Як змінився максимум і чому?','Recall the results for 299 and 300 ms with a floor of 84. How and why did the best score change?'),feedback:t('За 299 мс можна вибрати B з 84 балами. За 300 мс додається D з 92. Приріст становить 8 балів, бо верхня межа включна.','B scores 84 under a 299 ms cap. At 300 ms D becomes eligible and scores 92. The gain of 8 follows from the inclusive cap.')}
 lessons[2].blocks[0].body=t('Зафіксуйте дві проби з лімітами 299 і 300 мс. Запам’ятайте обидва результати для наступного кроку.','Record trials at 299 and 300 ms. Remember the results for the next step.')
 return {schema:'cc.course/1',lang,title:t('Вибір моделі ШІ за двома критеріями','Choosing an AI model under two constraints'),audience:lessons[0].audience,
 goal:t('Відібрати сервіси за якістю й часом, обґрунтувати вибір та виявити несумісні вимоги.','Filter services by quality and latency. Justify the choice and identify infeasible requirements.'),pass:75,lessons}
}
function checkCourse(c,lang='uk'){
 const t=(a,b)=>lang==='uk'?a:b
 if(!cleanRecord(c)||c.schema!=='cc.course/1'||!sameKeys(c,{schema:1,lang:1,title:1,audience:1,goal:1,pass:1,lessons:1,...(Object.hasOwn(c,'assessment')?{assessment:1}:{})})||
  (Object.hasOwn(c,'assessment')&&!['decisions','external'].includes(c.assessment))||
 !['uk','en'].includes(c.lang)||!Array.isArray(c.lessons))return [t('Перевірте структуру курсу.','Invalid course structure.')]
 const issues=[]
 for(let [k,max] of [['title',180],['goal',1800],['audience',260]]){
   let v=c[k]
   if(typeof v!=='string'||!v.trim()||v.length>max||/[\u0000-\u0008\u000b\u000c\u000e-\u001f\ud800-\udfff\ufffe\uffff]/u.test(v))issues.push(t('Перевірте назву, аудиторію та результат курсу.','Review title, audience and course outcome.'))
 }
 if(!Number.isInteger(c.pass)||c.pass<1||c.pass>100)issues.push(t('Поріг курсу має бути цілим числом 1–100.','Enter an integer pass mark from 1 to 100.'))
 if(!c.lessons.length||c.lessons.length>100)return [...issues,t('Оберіть від 1 до 100 елементів.','Select 1 to 100 elements.')]
 let n=0
 for(const [i,d] of c.lessons.entries()){
   const errors=inspect(d,lang)
   if(errors.length)issues.push((i+1)+' · '+errors[0])
   else {
     if(d.schema!=='cc.lesson/1'||d.lang!==c.lang)issues.push((i+1)+' · '+t('Мова матеріалу має відповідати мові курсу.','Lesson and course languages must match.'))
     n+=d.blocks.length
   }
 }
 if(n>500)issues.push(t('Один курс підтримує до 500 блоків.','One course supports up to 500 blocks.'))
 if(new TextEncoder().encode(JSON.stringify(c)).length>52*1024*1024)issues.push(t('Розмір проєкту перевищує 52 МіБ.','Project JSON exceeds 52 MiB.'))
 return [...new Set(issues)]
}
function sequence(c){
 const issues=checkCourse(c,c.lang)
 if(issues.length)throw Error(issues[0])
 const {title,lang,goal,pass,audience}=c,chapters=[],blocks=[]
 let minutes=0,count=0
 for(const d of c.lessons){
   const scored=d.mode==='score'
   chapters.push({start:blocks.length,length:d.blocks.length,code:d.code,name:d.name,title:d.title,goal:d.goal,minutes:d.minutes,scored})
   minutes+=d.minutes
   for(const b of d.blocks){
     const credit=scored&&gradeTypes.includes(b.type)
     if(credit)count++
     blocks.push({...b,credit})
   }
 }
 return {title,lang,goal,pass,audience,minutes,chapters,blocks,code:'COURSE',name:lang==='uk'?'Навчальний курс':'Learning course',mode:count?'score':'practice'}
}
function courseOutput(c,kind){
 if(kind==='scorm')requireReview(c)
 const d=sequence(c)
 const config={id:token(d),names:[d.title,d.title]}
 if(kind==='scorm')return makePackage(config,c.lang,d,runtimeSource(),readerCSS,library.schemas)
 return renderDoc(config,c.lang,kind==='preview'?{...d,preview:true}:d,runtimeSource(),readerCSS,false)
}
