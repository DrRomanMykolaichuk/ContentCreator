// Pure domain rules. Each export uses these same functions and a single versioned data record.
function model(d) {
 const {rows,trainer,limits,budget,cap,practiceCap,target,slider,qualityRange}=d
 const dom=(a,b)=>a[1]<=b[1]&&a[2]>=b[2]&&(a[1]<b[1]||a[2]>b[2])
 const front=r=>r.filter(a=>!r.some(b=>dom(b,a)))
 const best=(r,m,q=0)=>r.filter(a=>a[1]<=m&&a[2]>=q).sort((a,b)=>b[2]-a[2]||a[1]-b[1])[0]
 const key=r=>r.map(a=>a[0]).sort().join('')
 const get=(k,r=rows)=>r.find(a=>a[0]===k)
 const witnesses=(a,r)=>r.filter(b=>dom(b,a))
 const stages=(r,m)=>[front(r),front(r).filter(a=>a[1]<=m),r.filter(a=>a[1]===best(r,m)?.[1]&&a[2]===best(r,m)?.[2])]
 const threshold=q=>{
   for(let v=slider[0];v<=slider[1];v+=slider[2]) if(best(rows,v,q))return v
   return null
 }
 function plans(discount=false) {
   const data=rows.map(a=>a[0]==='C'&&discount?[...a.slice(0,3),1]:a)
   // Work backwards to reserve the actual cheapest feasible suffix, even if future caps differ.
   const reserve=[...limits.map(()=>0),0]
   for(let i=limits.length-1;i>=0;i--)
     reserve[i]=reserve[i+1]+Math.min(...data.filter(a=>a[1]<=limits[i]).map(a=>a[3]))
   const all=[]
   function visit(path,left,score){
     const n=path.length
     if(n===limits.length){all.push({path,left,score});return}
     for(const [k,x,y,c] of data)
       if(x<=limits[n]&&left>=c+reserve[n+1])visit(path+k,left-c,score+y)
   }
   if(reserve[0]<=budget)visit('',budget,0)
   all.sort((a,b)=>b.score-a.score)
   return {all,data,reserve,top:all[0]?.score??null}
 }
 function answer(r,caps){
   return [key(front(r)),...caps.map(m=>best(r,m)?.[0]||'')]
 }
 function summary(){
   const {penalty,credit,probability,delay}=d.extension
   const extension=[['D','A','E','B'].map(k=>best(rows,get(k)[1])?.[0]).join(''),
     ...['B','D'].map(k=>100*get(k)[2]-penalty*get(k)[1]),
     best(rows.filter(a=>a[3]<=credit),cap)?.[0],
     ...['B','D'].map(k=>get(k)[1]>cap?100:get(k)[1]+delay>cap?probability:0)]
   return {extension,front:key(front(rows)),winner:best(rows,cap)?.[0],below:best(rows,cap-1)?.[0],
     threshold:threshold(target),guided:stages(trainer,practiceCap).map(key),
     games:[plans().top,plans(true).top],routes:[plans().all.length,plans(true).all.length],exam:answer(d.exam,d.examCaps)}
 }
 return {dom,front,best,key,get,witnesses,stages,threshold,plans,answer,summary}
}
function validate(d){
 const requireRule=(condition,name)=>{if(!condition)throw Error('Spec · '+name)}
 const pair=a=>Array.isArray(a)&&a.length===2&&a.every(x=>typeof x==='string'&&x.trim())
 const int=n=>Number.isSafeInteger(n)&&n>=0&&n<100000
 requireRule(d.version===2&&pair(d.topic)&&['item','quality','time','unit'].every(k=>pair(d.labels[k])),'labels')
 for(const [group,keys] of [[d.rows,'ABCDE'],[d.trainer,'KLMNP'],[d.exam,'XYZWV']])
   requireRule(group.map(a=>a[0]).join('')===keys&&group.every(a=>a.length===(group===d.rows?4:3)&&a.slice(1).every(int)&&a[2]<=100&&a[3]!==0),keys)
 const [lo,hi,step]=d.slider,[low,high]=d.qualityRange
 requireRule([lo,hi,step,low,high,...d.limits,d.budget,d.target,d.cap,d.practiceCap,...d.examCaps].every(int)&&
   step>0&&hi>lo&&(hi-lo)%step===0&&(hi-lo)/step<=1000&&low<high&&high<=100&&d.target>=low&&d.target<=high&&
   d.rows.every(a=>a[1]>=lo&&a[1]<=hi&&a[2]>=low&&a[2]<=high)&&d.limits.length===4&&d.examCaps.length===2,'bounds')
 const m=model(d),result=m.summary()
 for(const k of Object.keys(result))requireRule(JSON.stringify(d.expected[k])===JSON.stringify(result[k]),k)
 requireRule(d.quizPass===80&&d.transferRequired===4&&result.games.every(Number.isFinite)&&result.threshold>lo&&
   result.winner&&result.below&&result.guided[2]&&result.exam.every(Boolean)&&result.exam[1]!==result.exam[2],'feasibility')
 requireRule(m.best(d.rows,d.cap)[1]===d.cap&&m.best(d.rows,d.cap-1)[0]!==result.winner&&
   m.best(d.rows,d.slider[1])[0]==='E'&&m.get('E')[1]>d.cap&&m.get('A')[1]<m.get('B')[1]&&
   m.get('A')[1]===Math.min(...d.rows.map(a=>a[1]))&&m.get('A')[2]<m.get('B')[2]&&
   m.best(d.rows,d.cap-1)[0]==='B'&&m.get('D')[1]===d.cap&&m.get('D')[2]<m.get('E')[2]&&
   m.best(d.rows,d.cap)[0]==='D'&&m.threshold(d.target)>lo,'cap contrast')
 requireRule(m.front(d.exam).length===3&&d.examCaps[0]>d.examCaps[1]&&
   d.examCaps.every(limit=>m.stages(d.exam,limit)[2].length===1),'exam rubric')
 requireRule(m.threshold(d.target+1)!==null&&m.threshold(d.target+1)>result.threshold&&m.get('C')[3]>1&&
   m.get('B')[1]<m.get('D')[1]&&m.get('B')[2]<m.get('D')[2]&&m.dom(m.get('B'),m.get('C'))&&
   m.get('B')[3]===m.get('C')[3]&&result.games[1]>result.games[0]&&
   m.plans(true).all.filter(a=>a.score===result.games[1]).every(a=>a.path.includes('C')),'teaching cases')
 const {credit,penalty,probability,delay,seeds}=d.extension
 const a=m.get('A'),b=m.get('B'),c=m.get('C'),e=m.get('E'),z=m.get('D')
 requireRule([credit,penalty,probability,delay,...seeds].every(int)&&probability>0&&probability<100&&
   seeds.length===3&&new Set(seeds).size===3&&delay>0&&b[1]+delay<=d.cap,'load distribution')
 requireRule([a,b,z,e].every(x=>m.best(d.rows,x[1])===x)&&m.best(d.rows.filter(x=>x[3]<=credit),d.cap)===b&&
   z[3]>credit&&b[2]>c[2]&&b[1]<c[1]&&a[2]<b[2]&&
   b[2]-penalty*b[1]/100>z[2]-penalty*z[1]/100,'extension cases')
 return result
}
