import sqlite3,pathlib,json,subprocess,time,fcntl,hashlib,traceback
B=pathlib.Path('/home/baby/elephant-category-pilot');P=B/'category-brands-60-20261123';D=B/'spark6-brand-offload-20261128';lock=open(D/'importer.lock','w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
cat={c['type_id']:{b['brand'] for b in c['brands']} for c in json.loads((P/'catalog.json').read_text())['categories']};db=sqlite3.connect(P/'queue.sqlite',timeout=120);db.execute('pragma synchronous=FULL')
while True:
 try:
  after=db.execute('select coalesce(max(seq),660000) from offload_provenance').fetchone()[0]
  cmd=['ssh','-i','/home/baby/.ssh/elephant_sentiment_transfer','-o','BatchMode=yes','-o','ConnectTimeout=15','baby@100.120.52.10','python3 /home/baby/elephant-category-pilot/spark6-brand-offload-20261128/export.py '+str(after)]
  result=subprocess.run(cmd,capture_output=True,text=True,timeout=120,check=True);rows=[json.loads(l) for l in result.stdout.splitlines()]
  with db:
   for r in rows:
    seq=r['seq'];assert 660000<seq<=738790
    assert db.execute('select id,type_id from task where seq=?',(seq,)).fetchone()==(r['id'],r['type_id'])
    aa={a[0] for a in r['decisions']};ss={a[0] for a in r['screened']};assert len(aa)==len(r['decisions']) and len(ss)==len(r['screened']) and not aa&ss and aa|ss==cat[r['type_id']]
    digest=hashlib.sha256(json.dumps(r,sort_keys=True).encode()).hexdigest();existing=db.execute('select digest from offload_provenance where seq=?',(seq,)).fetchone()
    if existing:assert existing[0]==digest;continue
    for tab in ['finished','decision','screened']:assert db.execute('select count(*) from '+tab+' where seq=?',(seq,)).fetchone()[0]==0
    for brand,data,seconds in r['decisions']:
     a=json.loads(data);assert a['choice'] in ('yes','no','unclear') and a['inference_runtime']=='published-nvfp4-mlp-49a6902-v8-fused-b48-bf16-3slot'
     db.execute('insert into decision values (?,?,?,?)',(seq,brand,data,seconds))
    for brand,data in r['screened']:
     a=json.loads(data);assert a['status']=='screened_out' and a['model_evaluated'] is False
     db.execute('insert into screened values (?,?,?)',(seq,brand,data))
    db.execute('insert into finished values (?,?)',(seq,r['at']));db.execute('insert into offload_provenance values (?,?,?,?,?)',(seq,'spark-6',digest,time.time(),'spark6-brand-offload-20261128'));db.execute('update offload_stats set pairs=pairs+1,decisions=decisions+?,screened=screened+? where id=1',(len(aa),len(ss)))
  totals=db.execute('select pairs,decisions,screened from offload_stats where id=1').fetchone();o=dict(updated=time.time(),imported_pairs=totals[0],decisions=totals[1],screened=totals[2],last_seq=after,batch=len(rows));f=D/'import-status.tmp';f.write_text(json.dumps(o));f.replace(D/'import-status.json')
  if totals[0]==78790:break
  time.sleep(2 if len(rows)==1000 else 30)
 except Exception:
  (D/'import-error.json').write_text(json.dumps(dict(at=time.time(),traceback=traceback.format_exc())));raise
