// Rebuild from source. Uses only Node 18+ and Python 3.9+ standard libraries.
const fs=require('node:fs'),path=require('node:path'),cp=require('node:child_process')
process.chdir(path.resolve(__dirname,'..'))
const read=name=>fs.readFileSync('assets/'+name,'utf8')
const raw=read('spec.json'),spec=JSON.parse(raw),config=JSON.parse(read('format.json'))
const runtime=read('rules.cjs').split('\n// exports')[0]+'\n'+mediaRuntime(['M2','M3','P4'].includes(config.code) ? JSON.parse(read('media.json')) : null)+read('module.js').trimEnd()
const {validate}=require('../assets/rules.cjs')
const css=read('style.css')
const schemas=Object.fromEntries(fs.readdirSync('assets/schemas').sort().map(name=>[name,read('schemas/'+name)]))
async function buildSkill(){
 const ref=cp.execFileSync(process.env.PYTHON||'python',['scripts/verify.py'],{encoding:'utf8'})
 const result=validate(spec)
 if(JSON.stringify(JSON.parse(ref))!==JSON.stringify(result))throw Error('The solvers disagree')
 if(!/^[a-z][a-z0-9-]{0,48}$/.test(config.id)||!runtime.includes('function '+config.entry+'('))throw Error('Bad format metadata')
 const output=[]
 for(const lang of ['uk','en']){
   const bundle=makePackage(config,lang,spec,runtime,css,schemas)
   const html=renderDoc(config,lang,spec,runtime,css,false)
   for(const doc of [html,bundle['index.html']]){
     if(!doc.includes(runtime))throw Error('Missing runtime')
     new Function(doc.split('<script>')[1].split('</script>')[0])
   }
   output.push([lang,html,Buffer.from(await archive(bundle).arrayBuffer())])
 }
 fs.mkdirSync('dist',{recursive:true})
 for(const [lang,html,zip] of output){
   const name='dist/'+config.id+'-'+lang
   fs.writeFileSync(name+'.html',html)
   fs.writeFileSync(name+'-SCORM12.zip',zip)
 }
 console.log('Built UK + EN in dist. Review the format-specific cases before release.')
}
buildSkill().catch(e=>{console.error(e.message);process.exitCode=1})
