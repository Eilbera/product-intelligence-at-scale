import pathlib,os,sys,json,time,sqlite3,hashlib,subprocess,signal,fcntl,traceback,math
P=pathlib.Path(__file__).resolve().parent;B=pathlib.Path('/home/baby/elephant-category-pilot')
D=B/'benchmark-nvfp4-20261123/deps';sys.path.insert(0,str(D));os.environ['CUDA_HOME']='/usr/local/cuda';os.environ['PATH']=str(D/'bin')+':/usr/local/cuda/bin:'+os.environ['PATH'];os.environ['MAX_JOBS']='1';os.environ['FLASHINFER_NVCC_THREADS']='1'
lock=open(P/'worker.lock','w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
stop=False
def stopping(*a):
 global stop;stop=True
signal.signal(signal.SIGTERM,stopping);signal.signal(signal.SIGINT,stopping)
def save(name,obj):
 f=P/(name+'.tmp');f.write_text(json.dumps(obj,indent=2));f.replace(P/(name+'.json'))
def other_gpu():
 r=subprocess.run(['nvidia-smi','--query-compute-apps=pid','--format=csv,noheader,nounits'],capture_output=True,text=True,check=True)
 return [s.strip() for s in r.stdout.splitlines() if s.strip().isdigit() and int(s.strip())!=os.getpid()]
rubric=json.loads((P/'rubric.json').read_text());labels=rubric['labels'];assert len(labels)==5
mode=os.environ.get('SENTIMENT_MODE','pilot');limit=48 if mode=='pilot' else None
rows=[json.loads(l) for l in (P/'accepted.jsonl').open()]
assert len({(r['source_run'],r['comment_id'],r['type_id'],r['brand']) for r in rows})==len(rows)
# Deterministic pilot across brands/categories, with known upstream multibrand edge case included.
if limit:
 priority=[]  # Publication: historical pilot comment ID removed.
 groups={}
 for r in rows:groups.setdefault((r['type_id'],r['brand']),[]).append(r)
 import random
 rng=random.Random(20261125)
 for g in groups.values():rng.shuffle(g)
 chosen=list(priority);seen={(r['seq'],r['brand']) for r in chosen}
 while len(chosen)<min(limit,len(rows)):
  for k,g in sorted(groups.items()):
   while g and (g[-1]['seq'],g[-1]['brand']) in seen:g.pop()
   if g and len(chosen)<limit:
    r=g.pop();chosen.append(r);seen.add((r['seq'],r['brand']))
 rows=chosen
 (P/'pilot-input.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows))
db=sqlite3.connect(P/'results.sqlite');db.execute('PRAGMA journal_mode=WAL');db.execute('PRAGMA synchronous=FULL');db.execute('CREATE TABLE IF NOT EXISTS result(source_run TEXT,comment_id TEXT,type_id TEXT,brand TEXT,input TEXT,answer TEXT,seconds REAL,at REAL,PRIMARY KEY(source_run,comment_id,type_id,brand))');db.commit()
def done(r):
 key=(r['source_run'],r['comment_id'],r['type_id'],r['brand'])
 row=db.execute('SELECT answer FROM result WHERE source_run=? AND comment_id=? AND type_id=? AND brand=?',key).fetchone()
 if not row:return False
 a=json.loads(row[0])
 if a.get('rubric_sha256')==hashlib.sha256((P/'rubric.json').read_bytes()).hexdigest():return True
 if a['choice']!='neutral':return True
 return db.execute('SELECT 1 FROM ownership_revision WHERE source_run=? AND comment_id=? AND type_id=? AND brand=?',key).fetchone()

remaining=[r for r in rows if not done(r)]
def progress(stage,**kw):save('progress',dict(stage=stage,mode=mode,total=len(rows),completed=len(rows)-len(remaining),updated=time.time(),**kw))
if not remaining:progress('pilot_complete' if limit else 'snapshot_complete');sys.exit(0)
if other_gpu():progress('waiting_for_other_gpu');sys.exit(75)
progress('loading')
try:
 import torch,transformers
 from checkpoint_loader import load
 from qev.engine import DecisionEngine
 from qev.schema import SystemOneRequest
 old=transformers.Qwen3_5ForCausalLM.from_pretrained;transformers.Qwen3_5ForCausalLM.from_pretrained=load
 try:engine=DecisionEngine(str(B/'nvfp4-checkpoint-comparison/checkpoint'),device='cuda:0',max_branch_tokens=16384,max_request_tokens=65536)
 finally:transformers.Qwen3_5ForCausalLM.from_pretrained=old
 from fused_norm import install
 install(engine)
 # Keep complete vocabulary head for first sentiment pilot; support all six answers explicitly.
 engine.model.get_output_embeddings().to(torch.bfloat16)
 engine.model.get_output_embeddings().register_forward_pre_hook(lambda module,args: (args[0].to(module.weight.dtype),)+tuple(args[1:]))
 engine.head_dtype='bfloat16'
 for r in list(remaining):
  if stop or other_gpu():progress('checkpointed');sys.exit(75)
  ctx=r['context'];state=json.dumps({'TARGET':ctx['body'],'title':ctx.get('post_title',''),'parent':ctx.get('parent'),'parent_missing':ctx.get('parent_missing')},ensure_ascii=False)
  instructions=f"Spark-5 has already assigned this comment to {r['brand']} in {r['category']}. Your only task is sentiment toward that supplied brand/category. Do not classify brand presence or reject the upstream match. Judge the TARGET author's opinion, not the overall emotional tone. Keep opinions about other brands separate. Use title/parent only to resolve references, never inherit another author's opinion. If the supplied brand-specific sentiment cannot be determined, choose unclear. The target author owning or using this specific brand in this specific category counts as positive unless they express dissatisfaction. Explicit criticism overrides ownership: ownership plus criticism alone is negative, not mixed. Mixed requires actual praise and criticism. Questions, facts, hypothetical purchases and another person's use alone are neutral. Do not transfer ownership or sentiment from another product category."
  scoped_labels={k:f"For {r['brand']} {r['category']}: {v}" for k,v in labels.items()}
  req=SystemOneRequest(state=state,questions={'sentiment':{'type':'choice','instructions':instructions,'criteria':scoped_labels}})
  tick=time.perf_counter()
  ans=engine.decide(req)[0].model_dump()['answers']['sentiment']
  elapsed=time.perf_counter()-tick
  assert ans['choice'] in labels
  def finite(v):
   if isinstance(v,float):assert math.isfinite(v)
   elif isinstance(v,dict):
    for x in v.values():finite(x)
   elif isinstance(v,list):
    for x in v:finite(x)
  finite(ans)
  ans['inference_runtime']='published-nvfp4-mlp-49a6902-ownership-production-v7-fullhead';ans['rubric_sha256']=hashlib.sha256((P/'rubric.json').read_bytes()).hexdigest()
  key=(r['source_run'],r['comment_id'],r['type_id'],r['brand'])
  existing=db.execute('SELECT answer FROM result WHERE source_run=? AND comment_id=? AND type_id=? AND brand=?',key).fetchone()
  table='ownership_revision' if existing else 'result'
  if existing:assert json.loads(existing[0])['choice']=='neutral'
  with db:db.execute('INSERT INTO '+table+' VALUES (?,?,?,?,?,?,?,?)',(*key,json.dumps(r,ensure_ascii=False),json.dumps(ans),elapsed,time.time()))
  remaining.remove(r);progress('running',last_seconds=elapsed)
 progress('pilot_complete' if limit else 'snapshot_complete')
except Exception:
 save('error',dict(traceback=traceback.format_exc(),updated=time.time()));raise
