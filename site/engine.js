// Shared UI and deterministic rules. This function is embedded in each offline export.
function runModule(root, lang, activity, previous, notify, locked=false){
 const t=(uk,en)=>lang==='uk'?uk:en
 const d=spec, {rows,slider,qualityRange}=d, math=model(d)
 const {best,dom,front,key,get,witnesses}=math
 const esc=x=>String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
 const label=k=>esc(t(...d.labels[k]))
 const unit=label('unit'), quality=label('quality'), delay=label('time')
 const s=previous||{n:0,done:false,score:null}
 const btn=(id,label,cls='primary',extra='')=>'<button type="button" class="'+cls+'" data-do="'+id+'" '+extra+'>'+label+'</button>'
 const note=(msg,bad=false)=>'<div role="status" class="notice '+(bad?'warn':'')+'">'+msg+'</div>'
 const head=(title,desc='')=>'<h2>'+title+'</h2>'+(desc?'<p>'+desc+'</p>':'')
 const steps=(n,count)=>'<div class="steps" aria-label="'+(n+1)+' / '+count+'">'+Array.from({length:count},(_,i)=>'<i class="'+(i<=n?'filled':'')+'"></i>').join('')+'</div>'
 function table(data=rows,marks=[],limit=Infinity,cost=false){
   return '<table><thead><tr><th>'+label('item')+'</th><th>'+delay+' ('+unit+') ↓</th><th>'+quality+' ↑</th>'+(cost?'<th>'+t('Ціна','Cost')+'</th>':'')+'</tr></thead><tbody>'+data.map(([k,x,y,c])=>'<tr class="'+(marks.includes(k)?'marked':x>limit?'dim':'')+'"><th scope="row">'+k+(marks.includes(k)?' •':'')+'</th><td>'+x+'</td><td>'+y+'</td>'+(cost?'<td>'+c+'</td>':'')+'</tr>').join('')+'</tbody></table>'
 }
 function plot(ms=d.practiceCap,q=qualityRange[0],highlight='',active=false,show=true){
   const [lo,hi]=slider,[low,high]=qualityRange
   const x=v=>63+(v-lo)*378/(hi-lo),y=v=>190-155*(v-low)/(high-low)
   const id=show?best(rows,ms,q)?.[0]:''
   let svg='<svg class="plot" viewBox="0 0 492 246" role="img" aria-label="'+quality+' / '+delay+' · '+rows.map(a=>a[0]+' '+a[1]+' '+unit+', '+a[2]).join('. ')+'">'
   svg+='<rect x="48" y="25" width="'+(x(ms)-48)+'" height="'+(y(q)-25)+'" fill="currentColor" opacity=".08"/>'
   for(const v of Array.from({length:4},(_,i)=>Math.round(low+i*(high-low)/3)))svg+='<path class="gridline" d="M48 '+y(v)+'H451"/><text class="scale" x="37" y="'+(y(v)+5)+'" text-anchor="end">'+v+'</text>'
   for(const v of Array.from({length:6},(_,i)=>lo+i*Math.max(1,Math.floor((hi-lo)/5/slider[2]))*slider[2]).filter(v=>v<=hi))svg+='<path class="gridline" d="M'+x(v)+' 25V190"/><text class="scale" x="'+x(v)+'" y="211" text-anchor="middle">'+v+'</text>'
   svg+='<text x="48" y="15" class="scale">'+quality+' ↑</text><text x="451" y="239" class="scale" text-anchor="end">'+delay+', '+unit+' →</text>'
   svg+='<path d="M'+x(ms)+' 25V190" stroke="currentColor" stroke-dasharray="5 4" stroke-width="1.7"/>'
   if(q>low)svg+='<path d="M48 '+y(q)+'H451" stroke="currentColor" stroke-dasharray="5 4"/>'
   if(show)svg+='<polyline fill="none" stroke="currentColor" stroke-width="2.6" stroke-linejoin="round" points="'+front(rows).sort((a,b)=>a[1]-b[1]).map(a=>x(a[1])+','+y(a[2])).join(' ')+'"/>'
   for(const [k,u,v] of rows){
     const current=k===(highlight||id)
     svg+='<g transform="translate('+x(u)+' '+y(v)+')" '+(active?'data-do="point'+k+'" style="cursor:pointer"':'')+'><title>'+k+' · '+u+' '+unit+' · '+v+'</title>'+(current?'<circle fill="currentColor" opacity=".18" r="19"/>':'')+'<circle r="'+(current?9:6)+'" stroke="currentColor" stroke-width="2.5" fill="'+(current?'#e3ff62':'var(--surface)')+'"/><text x="'+(k==='A'?'-18':'12')+'" y="-9" font-weight="700" font-size="16">'+k+'</text></g>'
   }
   return svg+'</svg>'
 }
 function range(id,label,min,max,step,val,suffix=''){
  return '<label class="rangelabel"><span>'+label+'</span><output id="'+id+'-out">'+val+suffix+'</output><input aria-label="'+label+'" type="range" id="'+id+'" min="'+min+'" max="'+max+'" step="'+step+'" value="'+val+'"></label>'
 }
 function choices(items,selected='',blocked=false){
   return '<div class="choices">'+items.map(([k,label])=>btn('pick'+k,'<b>'+k+'</b> '+label,'opt '+(k===selected?'selected':''),'aria-pressed="'+(k===selected)+'" '+(blocked?'disabled':''))).join('')+'</div>'
 }
 let actions={},slide=null
 function pick(id,options,selected,change,disabled=false){
  return '<div class="picks">'+options.map(([k,title])=>{
   const v=String(k),on=Array.isArray(selected)?selected.includes(v):String(selected)===v
   if(!disabled)actions[id+v]=()=>change(v)
   return btn(id+v,title,'chip'+(on?' selected':''),'aria-pressed="'+on+'" '+(disabled?'disabled':''))
  }).join('')+'</div>'
 }
 function submit(id,title,fn,ready=true,kind='primary'){
   if(ready)actions[id]=fn
   return btn(id,title,kind,ready?'':'disabled')
 }
 const opts=r=>r.map(([k])=>[k,k])
 const toggle=(a,k)=>a.includes(k)?a.filter(v=>v!==k):a.concat(k)
 const check=t('Перевірити','Check')
 const next=t('Далі','Continue')
 const api={media:typeof clipAssets==='undefined'?null:clipAssets,d,math,key,get,front,witnesses,esc,pick,submit,opts,toggle,check,next,t,s,rows,root,delay,quality,unit,dom,best,plot,table,range,head,btn,steps,note,choices,
    action:(id,fn)=>{actions[id]=fn},input:fn=>{slide=fn},draw,save:()=>notify(s),
    complete:(score=null,passed=null)=>{s.done=true;s.score=score;s.passed=passed;draw()}}
 function draw(focus=true){
   const focusId=root.contains(document.activeElement)?document.activeElement?.dataset.do:null
   actions={};slide=null
   const body=activity(api)
   root.innerHTML='<div class="activity">'+body+(s.done?'<div class="finish" data-result="'+(s.passed===false?'retry':'done')+'"><b>'+(s.passed===false?t('Потрібна практика','Practice needed'):s.passed===true?t('Зараховано','Passed'):t('Завершено','Completed'))+(s.score!==null?' · '+s.score+'/100':'')+'</b>'+(locked?t('Нова спроба через LMS','Start a new attempt in the LMS'):btn('reset',t('Спробувати ще раз','Try again'),'secondary'))+'</div>':'')+'</div>'
   notify(s)
   if(!focus&&focusId){
     const target=root.querySelector('button[data-do="'+focusId+'"]:enabled')
     if(target)target.focus({preventScroll:true})
     else root.querySelector('button:enabled')?.focus({preventScroll:true})
   }
   if(focus){const h=root.querySelector('h2');if(h){h.tabIndex=-1;h.focus({preventScroll:true})}
      const rect=root.getBoundingClientRect();if(rect.top<0||rect.top>innerHeight-200)root.scrollIntoView({block:'start'})}
 }
 root.onclick=e=>{
   const b=e.target.closest('[data-do]');if(!b)return
   const id=b.dataset.do
   if(id==='reset'&&!locked){const attempt=s.attempt||0,newSeed=s.seed==null?null:s.seed+1;for(const k of Object.keys(s))delete s[k];Object.assign(s,{n:0,done:false,score:null,attempt:attempt+1});if(newSeed!=null)s.seed=newSeed;draw()}
   else if(actions[id])actions[id]()
 }
 root.oninput=e=>{if(slide)slide(e.target)}
 draw(false)
}
