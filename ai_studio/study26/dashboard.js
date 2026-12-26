// The reader pages never include this script, the gold labels or model outputs.
function agreement26(items){
  const methods={
    'Llama 3.2 3B':r=>data.diagnostics[r.code].comparisons['llama3.2:3b'],
    'Gemma 4':r=>data.diagnostics[r.code].comparisons['gemma4:latest'],
    'Програмні правила':r=>data.diagnostics[r.code].blocked.rules,
    'Перші відповіді й правила':r=>data.diagnostics[r.code].blocked.strict,
    'Арбітраж':r=>r.blocked
  }
  return roles.flatMap(reviewer=>Object.entries(methods).map(([name,stop])=>({
    reviewer,name,...binaryAgreement(items,r=>r[reviewer.toLowerCase()].decision!=='pass',stop)
  })))
}
function display26(){
  const s=data.study26, m=s.scores.combined
  const section=node('section')
  section.append(node('h2',s.accepted?'Обидва критерії виконано':'Потрібна перевірка результатів'),
    node('p','Пороги до виправлень — зупинити щонайменше 95% дефектних версій та помилково зупинити не більше 10% правильних.'))
  const stats=node('div',undefined,'stats')
  for(const [label,value] of [
    ['Зупинено дефектних',m.stopped+' / 90'],
    ['Хибні зупинки',m.false_holds+' / 30'],
    ['Точно виправлено',s.exact_repairs+' / 90'],
    ['Після правок пройшли',m.ready_after+' / 90']
  ]){
    const tile=node('div')
    tile.append(node('small',label),node('b',value))
    stats.append(tile)
  }
  section.append(stats,node('p','Є 30 незалежно підготовлених тем. Три виправлені копії в темі мають однаковий текст. Для '+s.all_three_ready+' тем до погодження пройшли всі три копії. Остаточне рішення завжди приймає викладач.','muted'))
  const methods={'llama3.2:3b':'Llama 3.2 3B','gemma4:latest':'Gemma 4',rules:'Правила та аудит Studio',strict:'Правила й перші відповіді',retry:'З повторним розв’язанням',combined:'Після арбітражу'}
  section.append(table(['Перевірка','Зупинено з 90','Хибні зупинки з 30','Пройшли після правок з 90'],Object.entries(methods).map(([k,v])=>{
    const r=s.scores[k]
    return [v,r.stopped,r.false_holds,r.ready_after]
  })),node('p','Перші два рядки показують окремі вердикти моделей без правил. Кожне зауваження, включно з невпевненістю, зупиняє версію. Воно може стосуватися іншої проблеми.','muted'))
  const names=['llama3.2:3b','gemma4:latest']
  section.append(node('h3','Самостійне розв’язання та перевірка версій'),table(['Модель','Сліпі відповіді з 90','З першим кроком з 90','Точна категорія зі 120'],names.map(k=>{
    const r=s.scores[k]
    return [methods[k],r.blind,r.assisted,r.exact_category]
  })),node('p','Сліпі спроби включають практику. У повторній спробі перший крок виконує програма, а порядок варіантів змінено. Всього зареєстровано '+s.calls+' відповідей Ollama.'))
  section.append(node('h3','Чи реагує модель саме на внесену зміну?'),
    table(['Модель','Нова зупинка','Обидві пройшли','Обидві зупинені','Зупинка зникла'],names.map(k=>{
      const pairs=s.scores[k].paired
      return [methods[k],pairs.new_hold,pairs.both_pass,pairs.both_hold,pairs.lost_hold]
    })),node('p','Кожну змінену версію зіставлено з контрольною тієї самої теми. Нова зупинка означає, що модель схвалила контроль і висловила зауваження після зміни. Усі 90 пар утворено з 30 тем.','muted'))
  app.append(section)
  const panel=node('section')
  const selector=node('select')
  const selectLabel=node('label','Тема й версія')
  selectLabel.append(selector)
  panel.append(node('h2','Перегляд версії та правок'),selectLabel)
  const target=node('div')
  panel.append(target)
  const cases=[...data.rows].sort((a,b)=>a.topic.localeCompare(b.topic)||a.condition.localeCompare(b.condition))
  for(const row of cases)selector.add(new Option(row.code+' · '+row.title+' · '+labels[row.condition],row.code))
  const focus=cases.find(r=>r.condition==='clean'&&r.blocked)||cases.find(r=>r.condition==='compound')
  const exceptions=cases.filter(r=>r.condition==='clean'?r.blocked:!r.repaired)
  const links=node('div',undefined,'actions')
  for(const row of exceptions){
    links.append(btn(row.code,()=>{selector.value=row.code;view()}))
  }
  if(exceptions.length>0)panel.insertBefore(node('p','Потребують додаткового розгляду після всіх перевірок'),target)
  panel.insertBefore(links,target)
  selector.value=focus.code
  function view(){
    const code=selector.value, d=data.diagnostics[code], c=data.cards[code]
    const verdict={KEY:'Ключ',END:'Висновок',STEP:'Розрахунок',MULTIPLE:'Кілька помилок',UNCLEAR:'Невпевненість',OK:'Без зауважень'}
    const status={fix:'Виправити',inspect:'Розібрати розбіжність',review:'Передати на погодження'}
    const confirm={MATCH:'Збіг',CONFLICT:'Суперечність',UNCLEAR:'Невпевненість'}
    target.replaceChildren(node('p',data.tasks[c.topic].rule,'source'))
    function judgments(title,pass){
      target.append(node('h3',title+' · '+status[pass.route]),
        table(['Модель','Сліпа спроба','З підказкою','Висновок','Зіставлення з доказом'],names.map(n=>{
          const x=pass.codes[n]
          return [methods[n],x.blind.join(' / '),x.assisted.join(' / '),verdict[x.verdict],confirm[x.comparison]||'—']
        })))
    }
    judgments('До правок',d)
    if(d.blocked.rules)target.append(node('p','Спрацювала програмна перевірка. Перегляньте конфліктні поля нижче.','source'))
    else if(d.route==='inspect')target.append(node('p','Потрібне рішення викладача. Зіставте обидва вердикти з джерелом.','source'))
    target.append(node('p','Номери варіантів подано в початковому порядку. Знак «?» означає брак однозначної відповіді.','muted'))
    for(const [i,item] of c.items.entries()){
      const changes=d.proposed.filter(p=>p.lesson===i+1)
      const detail=node('details',undefined,'list')
      detail.open=changes.length>0
      detail.append(node('summary',(i?'Залік '+i:'Практика')+' · '+item.body))
      const ol=node('ol')
      item.options.forEach((v,j)=>ol.append(node('li',v+(item.selected===j+1?' · подано':''))))
      detail.append(ol,node('p',item.feedback))
      for(const x of changes)detail.append(node('p',(x.field==='key'?'Ключ':'Пояснення')+' · '+x.before+' → '+x.after,'source'))
      target.append(detail)
    }
    if(d.recheck)judgments('Після правок',d.recheck)
  }
  selector.onchange=view; view()
  app.append(panel)
}
