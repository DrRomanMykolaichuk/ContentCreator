({start=0,stop=spec.blocks.length,wrong=false,expectScore=null}={})=>{
 const assert=(x,msg)=>{if(!x)throw Error(spec.code+' '+msg)}
 for(let i=start;i<stop;i++){
   const b=spec.blocks[i],k=b.type,r=b.rows?cells(b.rows):[],box=document.querySelector('#run .box'),next=document.querySelector('#next')
   assert(box&&next&&document.querySelector('#run h2').textContent===b.title,'step '+i+' '+k)
   const q=selector=>box.querySelector(selector),all=selector=>[...box.querySelectorAll(selector)]
   const check=()=>q('#check').click()
   if(['slides','motion'].includes(k))for(let j=1;j<r.length;j++)all('button')[1].click()
   if(['form','reflect','predict'].includes(k)){
     for(let a of all('textarea'))a.value='TEST_NOTE'
     q('.check')?.click()
   }
   if(['promptLab','debugLab','workflowLab','experimentLab','portfolioLab','verifyAI'].includes(k)){
     const act=name=>q('[data-action="'+name+'"]').click()
     assert(next.disabled,'no empty research step')
     for(const field of all('textarea'))field.value='TEST_NOTE'
     if(k==='verifyAI')all('select').forEach((el,j)=>el.value=r[j][1])
     if(k==='workflowLab')for(const [name] of r)all('button.option').find(x=>x.textContent===name).click()
     if(k==='debugLab'){
       act('reproduce')
       q('select').value=[3,4].find(j=>r.slice(1).every(row=>row[1]===row[j]))
     }
     if(k==='experimentLab')all('[data-action="trial"]').forEach(x=>x.click())
     act(k==='promptLab'||k==='portfolioLab'?'build':'check')
   }
   if(k==='lab'){
     const field=q('textarea')
     field.value='from schemas import '+b.schemaName+'\n@mcp.tool(structured_output=True)\ndef '+b.tool+'(group_a: str, group_b: str) -> '+b.schemaName+':\n    """Compare first minus second."""\n    try:\n        return functions.'+b.tool+'(group_a, group_b)\n    except ValueError as error:\n        raise ToolError(str(error)) from None'
     field.dispatchEvent(new Event('input'))
     q('.lab-check').click();all('.lab-call').forEach(v=>v.click())
   }
   if(k==='pause')box.lastElementChild.querySelector('button').click()
   if(['single','multi','gate','chart','pause'].includes(k)){
     check();assert(next.disabled,'empty choice accepted')
     const ids=keys(b.key)
     for(let el of all('input'))if(wrong?!ids.includes(+el.value):ids.includes(+el.value))el.click()
     check()
   }
   if(k==='numeric'||k==='short'){
     q('input').value=wrong?'999999':(k==='numeric'?b.key:lines(b.rows)[0]);check()
   }
   if(k==='order'||k==='code'){
     for(let v of lines(b.rows))all('button.option').find(el=>el.textContent===v).click()
     check()
   }
   if(k==='check')all('input').forEach(v=>v.click())
   if(['match','gap','links','interface'].includes(k)){
     all('select').forEach((v,j)=>v.value=['match','links'].includes(k)?r[j].at(-1):r[j][1]);check()
   }
   if(k==='branch'){
     q('button').click();all('input')[lines(b.choices).indexOf(r[0][2])].click();check()
   }
   if(k==='graph')all('button').forEach(v=>v.click())
   if(k==='memory'){
    const cards=all('.row button')
    for(let a=0;a<cards.length;a++)for(let z=a+1;z<cards.length;z++){
      if(cards[a].disabled||cards[z].disabled)continue
      cards[a].click();cards[z].click();if(!box.lastElementChild.hidden)box.lastElementChild.click()
    }
    assert(cards.every(c=>c.dataset.solved),'memory')
   }
   if(k==='budget'){
     const pairs=r.flatMap((a,u)=>r.map((v,w)=>[u,w,+a[1]+ +v[1],+a[2]+ +v[2]]))
     let best=pairs.filter(x=>x[2]<=+b.limit).sort((x,y)=>y[3]-x[3])[0]
     for(let j of best.slice(0,2))all('.row button')[j].click()
   }
   if(['slider','queue','chance'].includes(k)){
     q('button').click()
     if(k!=='chance'){let v=q('input');v.value=v.value==='0'?v.max:'0';v.dispatchEvent(new Event('input'))}
     q('button').click()
   }
   if(['map','hotspots','tour'].includes(k))r.forEach((_,j)=>all('.row').at(-1).querySelectorAll('button')[j].click())
   if(k==='survey')q('input').click()
   if(k==='explore'||k==='terms'){
     let f=q('input')
     for(let v of ['NO_SUCH_ENTRY','']){f.value=v;f.dispatchEvent(new Event('input'))}
     if(k==='explore')q('th button').click()
     else q('summary').click()
   }
   if(spec.mode==='score'&&(!spec.chapters||b.credit)&&gradeTypes.includes(k))assert(!document.getElementById('msg').textContent.includes(b.feedback||'__none__'),'early feedback')
   if(spec.mode==='practice'&&gradeTypes.includes(k))assert(document.getElementById('msg').className==='yes','incorrect answer '+k)
   assert(!next.disabled,'locked '+k);next.click()
   assert(next!==document.getElementById('next'),'no advance '+k)
 }
 if(stop===spec.blocks.length){
   assert(!document.getElementById('next'),'did not finish')
   if(spec.mode==='score')assert(document.querySelector('.summary').textContent.endsWith(' '+ (expectScore??(wrong?0:100))+'/100'),'score')
   else assert(!document.querySelector('.summary'),'graded practice')
 }
 return true
}
