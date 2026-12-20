"""Build the self-contained editor or the Pages variant with shared demo media."""
from pathlib import Path
import json, sys
root=Path(__file__).resolve().parent
def read(f):return (root/f).read_text(encoding="utf-8")
def js(a):return json.dumps(a,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
def build(pages=False):
    if not (root/'web/library.json').exists():
        import subprocess
        subprocess.run([sys.executable,root/'extract.py',root.parent/'index.html'],check=True)
    data=json.loads(read('web/library.json'))
    data['demo']={lang:json.loads(read('examples/X61-'+lang+'.json')) for lang in ('uk','en')}
    if pages:data['media']={'audio':['',''],'video':['','']}
    init='const library='+js(data)+'\nconst readerCSS='+js(read('web/reader.css'))+'\n'
    src=[read('web/'+f+'.js') for f in ['base','presets','validate','runtime','package','sequence','author','course','skills','source','import','enrich','wizard']]
    app='\n'.join(src)
    if pages:app='function launchStudio(){\n'+app+'\n}\n'+read('web/connect.js')
    app=init+app
    if '</script' in app.lower():raise ValueError('literal script closing tag')
    html=read('web/editor.html').replace('/*style*/',read('web/editor.css')).replace('/*app*/',app)
    if pages:html=html.replace('<body>','<body class="loading">')
    return html
if __name__=='__main__':
    pages='--pages' in sys.argv
    html=build(pages)
    target=(root.parent if pages else root)/'studio.html'
    target.write_bytes(html.encode('utf-8'))
    print('Studio', 'Pages' if pages else 'offline',len(html.encode()),'bytes')
