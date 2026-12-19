// Bilingual practice formats: interfaces, bounded rules, and state evolution.
function interfacesimulator({t,s,d,head,rows,table,pick,submit,best,draw,note,unit,complete}){
 const caps=[d.cap,d.cap-1], target=caps[1], answer=best(rows,target)[0]
 const tabs='<p class="math">'+t('Вимоги → перевірка → публікація','Requirements → validation → publication')+'</p>'
 if(s.done)return head(t('Рішення опубліковано','Decision published'))+tabs+
  note(t('Запис: ліміт ','Record: cap ')+target+' '+unit+' · '+answer+'. '+t('Звіт створено після перевірки, не з чернетки.','The report used a validated record, not a draft.'))
 if(s.n===0)return head(t('1. Вимоги замовника','1. Client requirements'),
  t('У навчальній панелі встановіть новий включний ліміт: ','In the training dashboard, set the new inclusive cap: ')+target+' '+unit+'.')+tabs+
  pick('icap',caps.map(x=>[x,x+' '+unit]),s.cap,k=>{s.cap=k;s.bad=false;draw(false)})+
  submit('isave',t('Зберегти чернетку','Save draft'),()=>{s.n=1;draw()},Boolean(s.cap))
 if(s.n===1)return head(t('2. Перевірка чернетки','2. Draft validation'),t('Збережений ліміт: ','Saved cap: ')+s.cap+' '+unit+'.')+tabs+table(rows)+
  pick('imodel',rows.map(r=>[r[0],r[0]]),s.selection,k=>{s.selection=k;s.bad=false;draw(false)})+
  submit('ivalidate',t('Перевірити запис','Validate record'),()=>{
   s.bad=+s.cap!==target?'cap':s.selection!==answer?'model':''
   if(!s.bad)s.n=2
   draw(false)
  },Boolean(s.selection))+
  submit('iedit',t('Повернутися до вимог','Edit requirements'),()=>{s.n=0;s.bad=false;draw()},true,'secondary')+
  (s.bad?note(s.bad==='cap'?t('Чернетка не відповідає новому ліміту. Відкрийте вимоги.','The draft does not use the new cap. Return to requirements.'):t('Перевірте, яка з допустимих моделей має найвищу якість.','Check which feasible model has the highest quality.'),true):'')
 return head(t('3. Готовий запис','3. Validated record'))+tabs+note(s.selection+' · '+s.cap+' '+unit)+
  submit('ipublish',t('Опублікувати у симуляторі','Publish in simulator'),()=>complete())+
  submit('iedit',t('Змінити вимоги','Edit requirements'),()=>{s.n=0;draw()},true,'secondary')
}

function blockbuilder({t,s,d,head,rows,table,pick,submit,best,draw,note,unit,complete}){
 const caps=[d.cap,d.cap-1], blocks=[
  ['filter',t('Відібрати допустимі','Filter feasible rows'),'valid = candidates.filter(row => row.latency <= cap);'],
  ['rank',t('Упорядкувати за якістю','Rank by quality'),'ranked = valid.sort(byQualityDescending);'],
  ['choose',t('Повернути перший рядок','Return the first row'),'return ranked[0];']]
 // This closed, data-only interpreter never executes the displayed pseudocode.
 s.program??=[]
 if(s.done)return head(t('Правило відтворюється','The rule is reproducible'))+
  '<ol>'+blocks.map(b=>'<li><code>'+b[2].replaceAll('<','&lt;').replaceAll('>','&gt;')+'</code></li>').join('')+'</ol>'+
  note(caps.map((c,i)=>c+' '+unit+' → '+s.output[i]).join(' · ')+'. '+t('Та сама програма працює для обох меж.','The same program works under both caps.'))
 const claimed=blocks.filter(b=>s.program.includes(b[0]))
 const open=blocks.filter(b=>!s.program.includes(b[0]))
 const run=()=>{
  let phase='start'
  const previous={filter:'start',rank:'filter',choose:'rank'}
  for(const step of s.program){
   if(phase!==previous[step]){s.bad=step;s.preview=false;draw(false);return}
   phase=step
  }
  const execute=cap=>{
   let data=rows.slice()
   for(const step of s.program){
    if(step==='filter')data=data.filter(row=>row[1]<=cap)
    else if(step==='rank')data.sort((a,b)=>b[2]-a[2]||a[1]-b[1])
    else if(step==='choose')return data[0]?.[0]||'—'
   }
   return '—'
  }
  s.output=caps.map(execute)
  s.bad='';s.preview=phase==='choose';draw()
 }
 return head(t('Зберіть правило з блоків','Build a rule from blocks'),t('Додайте три інструкції в потрібному порядку. Тут немає виконання довільного коду.','Add the three instructions in the right order. This activity does not execute arbitrary code.'))+table(rows)+
  (claimed.length?'<ol>'+s.program.map(k=>'<li>'+blocks.find(b=>b[0]===k)[1]+'</li>').join('')+'</ol>':'')+
  pick('block',open.map(b=>b.slice(0,2)),null,k=>{s.program.push(k);s.bad='';s.preview=false;draw(false)})+
  submit('bundo',t('Скасувати останній блок','Undo last block'),()=>{s.program.pop();s.bad='';s.preview=false;draw(false)},Boolean(s.program.length),'secondary')+
  submit('btest',t('Перевірити програму','Test program'),run,s.program.length===3)+
  (s.bad?note(s.bad==='rank'?t('Упорядкування потребує вже відфільтрованих рядків.','Ranking needs a filtered set.'):s.bad==='choose'?t('Перед поверненням рядка сформуйте рейтинг.','Rank the rows before returning one.'):t('Фільтр має починати програму.','Filtering must start the program.'),true):'')+
  (s.preview?note(t('Два автоматичні тести: ','Two automatic test cases: ')+caps.map((c,i)=>c+' '+unit+' → '+s.output[i]).join(' · '))+
   submit('bfinish',t('Завершити','Finish'),()=>complete()):'')
}

function dynamics({t,s,head,note,pick,submit,draw,complete}){
 const traffic=[5,0,5,0], policies=[['steady',t('Стала: обслуговує до 2','Steady: serves up to 2')],['responsive',t('Адаптивна: до 4 за черги ≥ 4, інакше до 2','Responsive: up to 4 with a backlog of at least 4, otherwise up to 2')]]
 s.logs??={}
 const trace=(id)=>s.logs[id]||[]
 const result=(id)=>trace(id).at(-1)?.[3]
 const collected=policies.every(([id])=>trace(id).length===traffic.length)
 const table=(id=s.policy)=>'<table><thead><tr><th>'+t('Крок','Step')+'</th><th>'+t('Надійшло','Arrived')+'</th><th>'+t('Виконано','Served')+'</th><th>'+t('Черга','Backlog')+'</th></tr></thead><tbody>'+
  trace(id).map(row=>'<tr>'+row.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</tbody></table>'
 const verdict=()=>note(t('За однакового потоку фінальна черга: стала ','With identical arrivals, final backlog: steady ')+result('steady')+t(', адаптивна ',', responsive ')+result('responsive')+'. '+t('Це висновок лише для цього потоку.','This conclusion is limited to these arrivals.'))
 if(s.done)return head(t('Дві траєкторії порівняно','Two trajectories compared'))+verdict()+policies.map(([id,name])=>'<h3>'+name+'</h3>'+table(id)).join('')
 return head(t('Черга завдань у часі','Assignment queue over time'),
  t('Дві політики отримують однакові надходження за чотири кроки: ','The two policies receive identical arrivals over four steps: ')+traffic.join(' · ')+'.')+
  pick('dpredict',policies,s.pred,k=>{s.pred??=k;s.policy??=k;draw(false)},Boolean(s.pred))+
  (s.pred?'<h3>'+t('Обрана політика','Selected policy')+'</h3>'+
    pick('dpolicy',policies,s.policy,k=>{s.policy=k;draw(false)})+table()+
    submit('dstep',t('Наступний крок','Step forward'),()=>{
     const log=trace(s.policy),i=log.length,total=(log.at(-1)?.[3]||0)+traffic[i]
     const served=Math.min(total,s.policy==='responsive'&&total>=4?4:2)
     s.logs[s.policy]=log.concat([[i+1,traffic[i],served,total-served]]);draw(false)
    },trace(s.policy).length<traffic.length):'')+
  (collected?'<h3>'+t('У якої політики менша фінальна черга?','Which policy has the smaller final backlog?')+'</h3>'+
    pick('djudge',policies,s.answer,k=>{s.answer=k;s.bad=false;draw(false)})+
    submit('dcheck',t('Перевірити висновок','Check conclusion'),()=>{if(s.answer===(result('steady')<result('responsive')?'steady':'responsive'))complete();else{s.bad=true;draw(false)}},Boolean(s.answer))+
    (s.bad?note(t('Порівняйте останні рядки обох журналів, не перші кроки.','Compare the last row of both logs, not the first step.'),true):''):'')
}
