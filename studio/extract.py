"""Extract data from an audited ContentCreator v1.0 build without executing the HTML."""
import json,sys,re
from pathlib import Path
root=Path(__file__).resolve().parent
h=Path(sys.argv[1]).read_text(encoding='utf-8')
def read(key):
    return json.JSONDecoder().raw_decode(h.split('\nconst '+key+'=',1)[1])[0]
data=dict(schemas=read('schemas'),media=read('clipAssets'),families=read('families'))
data['items']=json.loads((root/'web/items.json').read_text(encoding='utf-8'))
assert {r['code'] for r in data['items'] if 'profile' not in r}=={r['id'] for f in data['families'] for r in f['items']}
assert len(data['items'])==len(set(r['code'] for r in data['items']))
for item in data['items']:
    if 'profile' not in item:item['profile']=read('authorProfiles')[item['id']]
(root/'web/library.json').write_text(json.dumps(data,ensure_ascii=False),encoding='utf-8')
a=h.index('function archive(files)')
b=h.index('function renderDoc(',a)
c=h.index('function makePackage(',b)
d=h.index('function definition(',c)
base=h[a:b]+h[c:d]
assert base.count('fn,state,commit,!!api)')==1
base=base.replace('state=data.s','state=data.s;attempt=state')
base=base.replace('fn,state,commit,!!api)','fn,state,commit,!!api,readOnly)')
(root/'web/base.js').write_text('// From ContentCreator 9037efb. Forward readOnly explicitly to the learner player.\n'+base,encoding='utf-8')

