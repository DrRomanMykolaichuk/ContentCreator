// T5 checks a small, explicit wrapper grammar. Never evaluate a learner's source.
function compareLab(host,b,lang,done){
 const t=(u,e)=>lang==='uk'?u:e
 const el=(tag,text,cls)=>{const v=document.createElement(tag);if(text!=null)v.textContent=text;if(cls)v.className=cls;return v}
 function action(text,cls,fn){const v=el('button',text,cls);v.type='button';v.onclick=fn;return v}
 const {tool,schemaName}=b,data=cells(b.rows),[A,B]=data.map(x=>x[0])
 const catalog=lines(b.catalog),values=new Map(data.map(([x,y])=>[x,+y]))
 const sample=[
   'from schemas import '+schemaName,
   '@mcp.tool(structured_output=True)',
   'def '+tool+'(group_a: str, group_b: str) -> '+schemaName+':',
   '    """'+t('Порівняй різні групи. Перша мінус друга.','Compare distinct groups, first minus second.')+'"""',
   '    try:',
   '        return functions.'+tool+'(group_a, group_b)',
   '    except ValueError as error:',
   '        raise ToolError(str(error)) from None']
 const actions=[
   t('Імпортуйте схему результату з модуля schemas.','Import the result type from schemas.'),
   t('Укажіть декоратор MCP для структурованого результату.','Use the MCP decorator for structured output.'),
   t('Перевірте назву, group_a, group_b, типи str і тип результату.','Check the name, group_a, group_b, both str types and the return type.'),
   t('Опишіть інструмент в одному рядку в лапках. Зазначте порядок.','Write a one-line docstring in quotes. Specify the direction of subtraction.'),
   t('Залиште try у тілі функції.','Keep try inside the function.'),
   t('Викличте наявну функцію через functions і передайте обидва параметри.','Return the result from the functions module using both input labels.'),
   t('Перехопіть ValueError як error.','Catch ValueError as error.'),
   t('Передайте помилку клієнту через ToolError.','Report the failure through ToolError.')]
 host.classList.add('cc-lab')
 const banner=el('div',t('Симуляція MCP · Код не виконується','MCP simulation · No Python execution'),'lab-label')
 const ref=el('div',null,'lab-ref')
 ref.append(el('strong',t('Контракт','Contract')),el('code',tool+'(group_a: str, group_b: str) → '+schemaName),
  el('span',data.map(([id,v])=>id+' = '+v).join('   /   ')+' '+b.unit+'   ·   '+t('Перша група мінус друга','First group minus second')))
 const area=el('textarea');area.spellcheck=false;area.autocomplete='off';area.maxLength=2200
 area.setAttribute('aria-label',t('Редактор Python','Python editor'));area.setAttribute('wrap','off')
 const src=el('div',null,'lab-source'),linesCol=el('pre',null,'lab-lines')
 linesCol.setAttribute('aria-hidden','true');src.append(linesCol,area)
 const stats=el('div',null,'lab-tools'),report=el('div',null,'lab-report')
 report.setAttribute('role','status')
 const header=el('div',null,'lab-head')
 header.append(el('span','server.py'),el('span',t('Фрагмент · Python','Python · excerpt')))
 const panel=el('div',null,'lab-editor');panel.append(header,src)
 const row=el('div',null,'lab-controls'),tests=el('div',null,'lab-controls'),log=el('pre',null,'lab-log')
 log.setAttribute('aria-live','polite')
 const hint=el('details'),hintTitle=el('summary',t('Підказка для наступної правки','Hint for the next edit')),help=el('p'),example=el('code')
 hint.append(hintTitle,help,example)
 let state=null,checked='',seen=new Set()
 const scenarios=[[A,B],[B,A],[A,A]]
 const run=action(t('Перевірити реєстрацію','Check registration'),'main lab-check',verify)
 const calls=scenarios.map(([a,c],i)=>action(a+' → '+c,'lab-call',()=>call(i)))
 const counter=el('span',null,'lab-counter')
 tests.append(...calls,counter)
 function drawTools(extra){
   const tags=extra?[...catalog,tool]:catalog
   stats.replaceChildren(el('strong','tools/list · '+tags.length),...tags.map(x=>el('code',x,x===tool?'added':'')))
 }
 function mark(){counter.textContent=seen.size+' / 3 '+t('перевірено','checked')
   calls.forEach((v,i)=>{v.disabled=!state;v.classList.toggle('tested',seen.has(i))
     v.textContent=(seen.has(i)?'✓ ':'')+scenarios[i].join(' → ')})
 }
 function message(text,kind=''){report.className='lab-report '+kind;report.textContent=text}
 function renderLines(){linesCol.textContent=area.value.split('\n').map((_,i)=>i+1).join('\n');linesCol.scrollTop=area.scrollTop}
 function edit(){
   renderLines();state=null;seen.clear();done(false);mark();drawTools(false);hint.hidden=true;hint.open=false
   log.textContent=t('Очікуємо реєстрації.','Waiting for registration.')
   message(t('Доповніть обгортку та перевірте її.','Complete the wrapper, then check registration.'))
 }
 area.oninput=edit;area.onscroll=()=>{linesCol.scrollTop=area.scrollTop}
 area.onkeydown=e=>{if(e.key==='Enter'&&(e.ctrlKey||e.metaKey)){e.preventDefault();verify()}}
 function reset(){area.value=b.starter;edit()}
 row.append(run,action(t('Відновити умову','Reset code'),'lab-reset',()=>{reset();area.focus()}))
 const guide=el('details')
 guide.append(el('summary',t('Правила вправи','Exercise rules')),el('p',t(
  'На сервері вже є mcp, functions і ToolError. Замініть пропуски. Залиште відступи у 4 і 8 пробілів. Підтримується один рядок для кожного елемента обгортки, як у зразку воркшопу. Після кожної зміни повторіть перевірки. Чернетка залишається на поточному екрані.',
  'The server already provides mcp, functions and ToolError. Replace the blanks. Use four and eight spaces for indentation. This exercise checks one line per part in the workshop style. Editing resets the tests. Drafts stay on this screen until you leave.')))
 host.append(banner,ref,guide,panel,row,report,hint,stats,el('strong',t('Виконайте три виклики','Run all three calls')),tests,log)
 function verify(){
   const text=area.value
   if(state&&text===checked)return
   edit()
   const rows=text.split('\n').map((s,i)=>({n:i+1,s:s.trimEnd()})).filter(v=>v.s.trim()&&!v.s.trim().startsWith('#'))
   function error(i){
     const n=rows[i]?.n||text.split('\n').length
     message(t('Рядок ','Line ')+n+' · '+actions[i],'bad')
     hint.hidden=false;help.textContent=actions[i];example.textContent=sample[i]
     const pos=text.split('\n').slice(0,n-1).reduce((s,x)=>s+x.length+1,0)
     area.setSelectionRange(pos,pos+(rows[i]?.s.length||0))
   }
   const rules=[
    new RegExp('^from +schemas +import +'+schemaName+'$'),
    /^@mcp\.tool\s*\(\s*structured_output\s*=\s*True\s*\)$/,
    new RegExp('^def +'+tool+'\\s*\\(\\s*group_a\\s*:\\s*str\\s*,\\s*group_b\\s*:\\s*str\\s*\\)\\s*->\\s*'+schemaName+'\\s*:$'),
    /^ {4}(?:"""[^"]+"""|'''[^']+'''|"[^"]+"|'[^']+')$/,
    /^ {4}try\s*:$/,
    new RegExp('^ {8}return +functions\\.'+tool+'\\s*\\(\\s*(group_[ab])\\s*,\\s*(group_[ab])\\s*\\)$'),
    /^ {4}except +ValueError +as +error\s*:$/,
    /^ {8}raise +ToolError\s*\(\s*str\s*\(\s*error\s*\)\s*\) +from +None$/]
   let pair
   for(let i=0;i<rules.length;i++){
     const m=rules[i].exec(rows[i]?.s||'')
     if(!m)return error(i)
     if(i===3&&(!/[A-Za-zА-Яа-яіІїЇєЄґҐ]{2}/.test(m[0])||m[0].includes('___')))return error(i)
     if(i===5)pair=m.slice(1)
   }
   if(rows.length!==8)return message(t('Залиште лише вісім рядків обгортки.','Keep just the eight wrapper lines. Remove additional statements.'),'bad')
   state=pair;checked=text;drawTools(true);mark()
   message(t('Інструмент зареєстровано в симуляції. Перевірте обидва порядки та відмову.','Registered in the simulation. Test both orders and a repeated label.'),'ok')
   log.textContent='tools/list   + '+tool
 }
 function call(index){
   if(!state||area.value!==checked){edit();return}
   const [a,c]=scenarios[index],args={group_a:a,group_b:c}
   const [left,right]=state.map(x=>args[x])
   const fmt=n=>(n>0?'+':'')+Number(n.toFixed(4))+' '+b.unit
   const actual=left===right?'REJECTED':fmt(values.get(left)-values.get(right))
   const expected=a===c?'REJECTED':fmt(values.get(a)-values.get(c))
   const ok=actual===expected
   log.textContent=['tools/call   '+tool+' '+JSON.stringify(args),'functions.'+tool+'("'+left+'", "'+right+'")',
     (left===right?'ToolError    '+t('Оберіть різні групи.','Choose two different groups.'):'difference   '+actual),
     (ok?'PASS':'CHECK')+'   ·   '+t('Очікуємо ','Expected ')+expected].join('\n')
   if(!ok){
     message(t('Звірте порядок параметрів у return. Перший аргумент має залишитися першим.','Inspect the return line. Pass the first argument first, then the second.'),'bad')
     help.textContent=actions[5];example.textContent=sample[5];hint.hidden=false;return
   }
   seen.add(index);mark()
   if(seen.size===3){
     done(true,checked)
     message(t('3/3 · ','3/3 · ')+b.feedback,'ok')
   }else message(index===2?t('Очікувана відмова. Спробуйте ще один виклик.','Expected rejection. Try another call.'):t('Правильний знак. Виконайте решту викликів.','Correct sign. Run the remaining calls.'),'ok')
 }
 reset()
}
