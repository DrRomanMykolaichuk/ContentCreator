"""Check the authored content before packaging. Run in the skill directory.
python scripts/check_content.py draft.json key.json
key.json must be prepared independently by the subject reviewer or an independent solver.
"""
import sys,json,re
from pathlib import Path

def check(d,keys,required):
    problems=[]
    def require(ok,msg):
        if not ok:problems.append(msg)
    for k in ('task','why','hint','new'):
        text=d.get(k)
        require(isinstance(text,str) and bool(text.strip()),k+' missing')
        if not isinstance(text,str):continue
        require(not re.search(r'(?i)\b(?:scripts/|assets/|SKILL\.md|SCORM|HTML|build\.cjs)\b',text),k+' contains build vocabulary. Review the target discipline.')
        require(not re.search(r'(?i)\b(?:(?:drop|truncate|alter)\s+table|delete\s+from|очист\w*\s+таблиц|видал\w*\s+запис)',text),k+' requires a data safety review')
    for k in ('key1','key2','newKey'):
        require(d.get(k) is not None and keys.get(k) is not None and str(d.get(k,'')).strip()!='' and str(d.get(k))==str(keys.get(k,'')),k+' mismatch')
    require(d.get('new')!=d.get('task'),'transfer repeats task')
    require(isinstance(d.get('learningMinutes'),int) and 0<d.get('learningMinutes',0)<=240,'learningMinutes')
    for k in ('domainLimits','units',*required):
        require(bool(d.get(k)) and (not isinstance(d[k],str) or bool(d[k].strip())),k+' missing')
    return problems

if __name__=='__main__':
    root=Path(__file__).resolve().parents[1]
    read=lambda f:json.loads(Path(f).read_text(encoding='utf8'))
    draft,expected=map(read,sys.argv[1:3])
    issues=check(draft,expected,read(root/'references/content.json')['required'])
    if issues:sys.exit('\n'.join(issues))
    print('Structural checks passed. Human review of meaning and accessibility is still required.')
