"""Scheduling-only reassignment adapter; frozen inference remains unchanged."""
import pathlib
P=pathlib.Path(__file__).resolve().parent
code=(P/'worker.py').read_text()
old="SELECT seq,id,type_id FROM task WHERE seq NOT IN (SELECT seq FROM finished) ORDER BY seq"
assert code.count(old)==1
code=code.replace(old,"SELECT seq,id,type_id FROM task WHERE seq<=720000 AND seq NOT IN (SELECT seq FROM finished) ORDER BY seq")
anchor="screened=db.execute('SELECT count(*) FROM screened').fetchone()[0]"
assert code.count(anchor)==1
code=code.replace(anchor,"""summary=dict(summary)
summary['category_comment_pairs']=db.execute('SELECT count(*) FROM task WHERE seq<=720000').fetchone()[0]
summary['brand_decisions_expected']=sum(n*len(catalog[t]['brands']) for t,n in db.execute('SELECT type_id,count(*) FROM task WHERE seq<=720000 GROUP BY type_id'))
"""+anchor)
code=code.replace('WHERE f.seq IS NULL','WHERE t.seq<=720000 AND f.seq IS NULL')
code=code.replace('SELECT seq,id,type_id FROM task ORDER BY seq','SELECT seq,id,type_id FROM task WHERE seq<=720000 ORDER BY seq')
exec(compile(code,str(P/'worker.py'),'exec'))
