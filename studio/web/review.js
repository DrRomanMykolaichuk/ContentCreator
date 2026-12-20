function assessmentNote(c,lang,generated=false){
 const t=(uk,en)=>lang==='uk'?uk:en
 const scored=c.lessons.flatMap(l=>l.mode==='score'?l.blocks.filter(b=>gradeTypes.includes(b.type)).map(b=>l.code):[])
 const cases=scored.filter(v=>v==='D1').length
 const n=scored.length,required=Math.ceil(c.pass*n/100)
 const advice=[]
 if(generated&&!n)advice.push(t('LMS зафіксує завершення. Для оцінювання виконання попросіть результат роботи й перевірте його окремо.','The LMS will record completion. Collect and assess the work product separately.'))
 if(n===1)advice.push(t('Залік залежить від одного блоку. Перевірте його відповідність меті.','A single block controls the result. Check how it matches the outcome.'))
 if(generated&&n&&!cases)advice.push(t('Оцінюються вправи на матеріалі джерела. Для застосування додайте нові ситуації. Для виконання потрібна окрема практична перевірка.','Scoring uses the source material. Add new cases for application and a practical check for performance.'))
 if(cases){
   const min=Math.max(0,required-(n-cases))
   advice.push(t('За правильних інших відповідей для заліку потрібно рішень D1 — ','With all other answers correct, the minimum D1 decisions required to pass is ')+min+' / '+cases+'.')
   if(min<cases)advice.push(t('Можна пройти з помилкою в ситуації. Перевірте поріг і склад заліку.','A case error can still pass. Review the threshold and scored items.'))
   advice.push(t('Зміст обґрунтування D1 не оцінюється. Перевірте його окремо.','D1 justification is ungraded. Review it separately.'))
 }
 if(c.lessons.some(l=>l.code==='T5'))advice.push(t('T5 вимагає симуляції, але код не додає бала. Перевірте виконання Python окремо.','T5 requires simulated calls. Code earns no points. Verify Python execution separately.'))
 return advice.join(' ')
}
