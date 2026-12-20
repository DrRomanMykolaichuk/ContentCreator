// Formats are data. Generate the same lesson structure used by the course builder.
function studioSkills(only=null){
 const files={}
 for(const x of library.items.filter(x=>!only||x.code===only)){
   const folder='cc-studio-'+x.code.toLowerCase()
   const add=(k,v)=>files[folder+'/'+k]=v
   let body=['---','name: '+folder,'description: '+JSON.stringify('Create or adapt '+x.names[1]+' ('+x.names[0]+') as an editable ContentCreator Studio '+x.code+' lesson for HTML and SCORM courses in Ukrainian or English.'),'---','','# '+x.names.join(' / '),'']
   for(let i=0;i<2;i++){
    const lang=['uk','en'][i],lesson=original(x.code,lang),t=(u,e)=>i?e:u
    const fields=lesson.blocks.map((b,j)=>'- '+(j+1)+'. '+b.type+' · '+[...new Set(Object.keys(b).map(k=>guidance(b.type,k,lang)))].filter(Boolean).join(' ')).join('\n')
    body.push(t('## Українська','## English'),'',
     t('Уточни результат, аудиторію, тривалість, опорні факти та критерій успіху. Працюй з копією references/uk.json.','Establish outcome, audience, duration, source evidence and success criterion. Work from a copy of references/en.json.'),'',
     t('Врахуй задум формату в межах можливостей шаблону.','Use this design guidance within the capabilities of the template.'),x.profile[i],'',
     t('Дотримуйся схеми cc.lesson/1. Збережи код формату, мову, типи та порядок блоків. Зміни тему і приклади, усі змінні та пояснення. Окремо перерахуй відповіді. Не додавай HTML, скрипти чи персональні дані. Познач синтетичні дані.','Preserve cc.lesson/1, code, language, block types and order. Replace sample subject matter, variables, keys and feedback. Recompute the answers independently. Avoid HTML, scripts and personal data. Label synthetic data.'),'',fields,'',
     t('У полях блоку зберігай рядки. Залиши медіадані без змін, доки автор не надасть новий файл, стенограму й час. Для оцінювання обирай score та цілий pass. Одна оцінювана дія має вагу один. Учасники обговорюють матеріал поза програвачем.','Block values are strings. Preserve media until the author supplies replacement media, transcript and timing. For grading choose score and an integer pass. Each scored question has unit weight. Discussion occurs outside the player.'),'',
     t('Перед SCORM виконай педагогічний ред-тім. Перевір, чи можна отримати бал копіюванням або обійти критичне рішення. Для виконання роботи потрібна перевірка продукту, для застосування потрібні нові ситуації. Повторно пройди експорт після зміни ключів.','Run the pedagogical red team before SCORM. Test for copying and compensation of a wrong decision. Use fresh cases for application and inspect the product for performance. Review again after changing keys.'),
     t('Дані для автоматичного добору','Automatic selection input')+' · '+studioRoutes[x.code][0],
     t('Збережи lesson.json і запусти node scripts/check.cjs lesson.json. Перевір зміст незалежним способом. У Studio відкрий JSON, пройди коректний та помилковий шлях, додай до курсу. У текстовій відповіді поверни тільки JSON.','Save lesson.json and run node scripts/check.cjs lesson.json. Check meaning independently. Open the JSON in Studio and test correct and incorrect paths before adding it to a course. When responding in chat return JSON only.'),'')
    add('references/'+lang+'.json',JSON.stringify(lesson,null,2))
   }
   add('SKILL.md',body.join('\n'))
   add('scripts/check.cjs',"'use strict'\nconst fs=require('node:fs')\nconst d=JSON.parse(fs.readFileSync(process.argv[2],'utf8'))\n"+
    "const gradeTypes="+JSON.stringify(gradeTypes)+"\nconst examples=()=>("+JSON.stringify(Object.fromEntries(Object.entries(examples('uk')).map(([k,b])=>[k,Object.fromEntries(Object.keys(b).map(a=>[a,1]))])))+")\n"+
    [lines,cells,norm,numOK,keys,cleanRecord,isMedia,sameKeys].map((f,j)=>'const '+['lines','cells','norm','numOK','keys','cleanRecord','isMedia','sameKeys'][j]+'='+f.toString()).join('\n')+'\n'+inspect.toString()+
    "\nconst errors=inspect(d,'en');if(errors.length)throw Error(errors.join('\\n'));\nif(d.schema!=='cc.lesson/1'||d.code!=="+JSON.stringify(x.code)+"||d.blocks.map(b=>b.type).join(',')!=="+JSON.stringify(original(x.code,'uk').blocks.map(b=>b.type).join(','))+")throw Error('Unexpected format or sequence');\nconsole.log('Structure OK. Review facts, media and keys separately.')\n")
 }
 return files
}
