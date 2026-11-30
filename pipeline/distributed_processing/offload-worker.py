"""Scheduling-only adapter; execute frozen worker with identical inference code."""
import pathlib
P=pathlib.Path(__file__).resolve().parent
code=(P/'worker.py').read_text()
old="SELECT seq,id,type_id FROM task WHERE seq NOT IN (SELECT seq FROM finished) ORDER BY seq"
assert code.count(old)==1
code=code.replace(old,"SELECT seq,id,type_id FROM task WHERE (seq<=660000 OR seq>720000) AND seq NOT IN (SELECT seq FROM finished) ORDER BY seq")
# Materialize task cursor so concurrent imports cannot invalidate a WAL read snapshot.
code=code.replace("for seq,i,t in db.execute('SELECT seq,id,type_id FROM task WHERE (seq<=660000 OR seq>720000) AND seq NOT IN (SELECT seq FROM finished) ORDER BY seq'):","for seq,i,t in list(db.execute('SELECT seq,id,type_id FROM task WHERE (seq<=660000 OR seq>720000) AND seq NOT IN (SELECT seq FROM finished) ORDER BY seq')):")
anchor="def progress(stage,**kw):save('progress',"
assert code.count(anchor)==1
code=code.replace(anchor,"""offload_start=db.execute('select pairs,decisions,screened from offload_stats where id=1').fetchone()
def offload_delta():
 now=db.execute('select pairs,decisions,screened from offload_stats where id=1').fetchone()
 return tuple(a-b for a,b in zip(now,offload_start))
def progress(stage,**kw):save('progress',""")
code=code.replace("'completed_pairs':completed,","'completed_pairs':completed+offload_delta()[0],").replace("'committed_brand_decisions':decisions,","'committed_brand_decisions':decisions+offload_delta()[1],").replace("'screened_out_brand_checks':screened,","'screened_out_brand_checks':screened+offload_delta()[2],").replace("'accounted_brand_checks':decisions+screened,","'accounted_brand_checks':decisions+screened+sum(offload_delta()[1:]),")
anchor=" progress('verifying')"
assert code.count(anchor)==1
code=code.replace(anchor,""" while db.execute('select count(*) from finished').fetchone()[0]<summary['category_comment_pairs']:
  if stop:raise InterruptedError()
  progress('waiting_for_spark6');time.sleep(10)
 completed=db.execute('select count(*) from finished').fetchone()[0]
 decisions=db.execute('select count(*) from decision').fetchone()[0]
 screened=db.execute('select count(*) from screened').fetchone()[0]
 offload_start=db.execute('select pairs,decisions,screened from offload_stats where id=1').fetchone()
 progress('verifying')""")
exec(compile(code,str(P/'worker.py'),'exec'))
