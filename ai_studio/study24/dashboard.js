// No model calls. Both arms have already been replayed and matched by topic and variant.
function pairedDashboard(){
 const x=data.paired24
 const series=[x.baseline,x.candidate]
 const block=node('section')
 block.append(node('div','30 ТЕМ   /   ПАРНЕ ПОРІВНЯННЯ','over'),node('h2','Що змінилося після заміни рецензента'))
 block.append(table(['Рецензент','Правильні пройшли / 30','Дефекти пропущено / 90','Правки прийнято / 90','Очікують розгляду / 120'],series.map(r=>[
   r.reviewer,r.outcomes.pass,r.initial.combined.FN,r.outcomes.restored,r.pending
 ])))
 block.append(node('p','Обидві моделі отримали ті самі 120 версій і 90 правок. У таблиці діють однакові суворі критерії. Направлення до викладача не зараховано як успіх.','muted'))
 const paired=[['Правильні версії',x.controls],['Виправлені версії',x.candidates]]
 const pct=n=>(n*100).toLocaleString('uk-UA',{maximumFractionDigits:1})
 block.append(table(['Порівняння','Пройшли в обох','Лише у другій','Лише в першій','В обох зупинено','Зміна, в. п. [95 %]'],paired.map(([name,p])=>[
  name,p.both,p.gained,p.lost,p.neither,pct(p.interval[0])+' ['+pct(p.interval[1])+' … '+pct(p.interval[2])+']'
 ])))
 block.append(node('p','Зміна частки допущених версій оцінена за 2 000 парних бутстреп-вибірок тем у межах трьох сімейств. Одна тема з трьома правками є однією одиницею повторного відбору.','muted'))
 const view=node('section')
 view.append(node('h2','Яка дія потрібна викладачу'))
 const labels=[['controls','Контроль'],['defective','Із дефектом'],['candidates','Після правки']]
 view.append(table(['Рецензент','Група','Виправити','Уточнити','Переглянути','Звірити ключ','Погодити'],series.flatMap(r=>labels.map(([k,name])=>[
   r.reviewer,name,r[k].fix,r[k].clarify,r[k].inspect,r[k].confirm,r[k].review
 ]))))
 view.append(node('p','«Звірити ключ» означає окрему суперечку щодо обчислюваної відповіді. «Погодити» вимагає фінального рішення викладача. Ця серія не дозволяє випускати SCORM.','message'))
 view.append(node('h3','Помилки моделей до застосування програмних правил'))
 view.append(table(['Рецензент','Хибні блокування / 30','Пропущено / 90','Тільки дефект зупинено / 90 пар','Змінні відповіді / групи'],series.map(r=>[
   r.reviewer,r.initial.model.FP,r.initial.model.FN,r.matched['pass-hold']||0,r.varied+' / '+r.groups
 ])))
 app.append(block,view)
}
function pairedDetail(view,d){
 const labels={fix:'Виправити',clarify:'Уточнити',inspect:'Переглянути',confirm:'Звірити ключ',review:'Погодити'}
 const x=data.paired24
 const series=[[x.baseline,d.baseline],[x.candidate,d]]
 view.append(table(['Рецензент','До правки','Сліпа спроба','Після правки','Повторна спроба'],series.map(([s,r])=>[
   s.reviewer,labels[r.route],r.choice.join(' / '),r.recheck?labels[r.recheck.route]:'—',r.recheck?r.recheck.choice.join(' / '):'—'
 ])))
}
