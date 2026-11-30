import pathlib,json,sqlite3,fcntl,signal,time,traceback,hashlib,os
import sys
D=pathlib.Path('/home/baby/elephant-category-pilot/benchmark-nvfp4-20261123/deps');sys.path.insert(0,str(D));os.environ['CUDA_HOME']='/usr/local/cuda';os.environ['PATH']=str(D/'bin')+':/usr/local/cuda/bin:'+os.environ['PATH'];os.environ['MAX_JOBS']='4'
import transformers
from checkpoint_loader import load, PackedLinear
from qev.engine import DecisionEngine
from qev.schema import SystemOneRequest
P=pathlib.Path(__file__).resolve().parent
lock=open(P/'worker.lock','w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
stop=False
def stopping(*args):
 global stop;stop=True
signal.signal(signal.SIGTERM,stopping);signal.signal(signal.SIGINT,stopping)
def save(n,d):
 f=P/(n+'.tmp');f.write_text(json.dumps(d,indent=2));f.replace(P/(n+'.json'))
manifest=json.loads((P/'manifest.json').read_text())
for n,h in manifest['frozen_files'].items():assert hashlib.sha256((P/n).read_bytes()).hexdigest()==h,n
catalog={c['type_id']:c for c in json.loads((P/'catalog.json').read_text())['categories']}
summary=json.loads((P/'selection-summary.json').read_text());db=sqlite3.connect(P/'queue.sqlite');db.execute('PRAGMA journal_mode=WAL');db.execute('PRAGMA synchronous=FULL')
db.execute('CREATE TABLE IF NOT EXISTS screened (seq INTEGER NOT NULL, brand TEXT NOT NULL, data TEXT NOT NULL, PRIMARY KEY(seq,brand))');db.commit()
screened=db.execute('SELECT count(*) FROM screened').fetchone()[0]
completed=db.execute('SELECT count(*) FROM finished').fetchone()[0];decisions=db.execute('SELECT count(*) FROM decision').fetchone()[0];start=time.time()
def progress(stage,**kw):save('progress',{'stage':stage,'completed_pairs':completed,'total_pairs':summary['category_comment_pairs'],'committed_brand_decisions':decisions,'total_brand_decisions':summary['brand_decisions_expected'],'screened_out_brand_checks':screened,'accounted_brand_checks':decisions+screened,'optimization':'v8-routing-fused-norm','precision':'published-NVFP4-MLP/BF16','checkpoint_revision':'49a6902e10b2ce8c020ff5606939d1b864ad92ce','output_head':'BF16-three-answer-slots','updated':time.time(),**kw})
progress('loading')
original_loader=transformers.Qwen3_5ForCausalLM.from_pretrained
transformers.Qwen3_5ForCausalLM.from_pretrained=load
try:engine=DecisionEngine('/home/baby/elephant-category-pilot/nvfp4-checkpoint-comparison/checkpoint',device='cuda:0',max_branch_tokens=16384,max_request_tokens=65536)
finally:transformers.Qwen3_5ForCausalLM.from_pretrained=original_loader
from routing_v8 import route
from fused_norm import install
assert engine.info.fork_mode=='batched' and engine.readout.head is None
restore_norm=install(engine)
from answer_head import install as install_answer_head
answer_head_info=install_answer_head(engine)
assert answer_head_info["dtype"]=="torch.bfloat16" and answer_head_info["output_rows"]==3
try:
 for seq,i,t in db.execute('SELECT seq,id,type_id FROM task WHERE seq NOT IN (SELECT seq FROM finished) ORDER BY seq'):
  row=json.loads(db.execute('SELECT payload FROM context WHERE id=?',(i,)).fetchone()[0]);category=catalog[t];prior={b for b, in db.execute('SELECT brand FROM decision WHERE seq=?',(seq,))}
  if stop:raise InterruptedError()
  prior_screened={b for b, in db.execute('SELECT brand FROM screened WHERE seq=?',(seq,))}
  kept=route(row,t);assert kept and kept<={b['brand'] for b in category['brands']}
  newly_screened=[b['brand'] for b in category['brands'] if b['brand'] not in kept and b['brand'] not in prior and b['brand'] not in prior_screened]
  with db:
   for brand in newly_screened:db.execute('INSERT INTO screened VALUES (?,?,?)',(seq,brand,json.dumps({'status':'screened_out','method':'v8_candidate_router','model_evaluated':False})))
  screened+=len(newly_screened)
  # Retain original full-catalog batch boundaries and question IDs from the benchmark.
  remaining=category['brands']
  state=json.dumps({'TARGET':row['body'],'title':row.get('post_title',''),'parent':row.get('parent'),'parent_missing':row.get('parent_missing'),'product_type':category['category']},ensure_ascii=False)
  for offset in range(0,len(remaining),48):
   if stop:raise InterruptedError()
   batch=remaining[offset:offset+48];questions={}
   for j,b in enumerate(batch):
    questions['brand_'+str(j)]={'type':'choice','instructions':"Does TARGET discuss a "+category['category']+" from brand "+b['brand']+"? Brand aliases: "+', '.join(b.get('aliases',[]))+". Confirm BOTH this product type and this brand. Use title/parent only to resolve a clear reference made by TARGET. A brand merely in title/parent, bare thanks, or an ambiguous reference among products is insufficient. Another product made by the same brand does not count. Do not infer brands from generic descriptions. Retailers and accessory-only mentions do not establish the target product. No sentiment, ratings, or model/version inference. Prior type confirmation is not proof. For newborn/unscented/season-specific categories, require support for that subtype.",'criteria':{'yes':'Target clearly discusses this brand for this product type.','no':'Not discussed, another brand/type, or unrelated context.','unclear':'Insufficient context or genuinely ambiguous attribution.'}}
   selected={j:b for j,b in enumerate(batch) if b['brand'] in kept and b['brand'] not in prior and b['brand'] not in prior_screened}
   questions={k:v for k,v in questions.items() if int(k.split('_')[1]) in selected}
   if not questions:continue
   tick=time.perf_counter();response=engine.decide(SystemOneRequest(state=state,questions=questions))[0].model_dump()['answers'];elapsed=time.perf_counter()-tick
   assert set(response)==set(questions)
   with db:
    for j,b in selected.items():
     answer=response['brand_'+str(j)];answer['inference_runtime']='published-nvfp4-mlp-49a6902-v8-fused-b48-bf16-3slot';assert answer['choice'] in ('yes','no','unclear');db.execute('INSERT INTO decision VALUES (?,?,?,?)',(seq,b['brand'],json.dumps(answer),elapsed/len(selected)))
   decisions+=len(selected);progress('running',current_comment=i,current_type=t,last_batch_seconds=elapsed)
  actual={b for b, in db.execute('SELECT brand FROM decision WHERE seq=?',(seq,))};skipped={b for b, in db.execute('SELECT brand FROM screened WHERE seq=?',(seq,))}
  assert not actual&skipped and actual|skipped=={b['brand'] for b in category['brands']}
  with db:db.execute('INSERT INTO finished VALUES (?,?)',(seq,time.time()))
  completed+=1;progress('running')
 progress('verifying')
 assert completed==summary['category_comment_pairs'] and decisions+screened==summary['brand_decisions_expected']
 assert db.execute('SELECT count(*) FROM task t LEFT JOIN finished f ON f.seq=t.seq WHERE f.seq IS NULL').fetchone()[0]==0
 with open(P/'results.jsonl.tmp','w') as f:
  for seq,i,t in db.execute('SELECT seq,id,type_id FROM task ORDER BY seq'):
   ans={b:json.loads(d) for b,d in db.execute('SELECT brand,data FROM decision WHERE seq=?',(seq,))};skipped={b:json.loads(d) for b,d in db.execute('SELECT brand,data FROM screened WHERE seq=?',(seq,))};assert not set(ans)&set(skipped) and set(ans)|set(skipped)=={b['brand'] for b in catalog[t]['brands']}
   f.write(json.dumps({'id':i,'type_id':t,'brand_decisions':ans,'screened_out_brands':skipped,'no_sentiment':True,'model_predictions_not_audited':True},ensure_ascii=False)+'\n')
 os.replace(P/'results.jsonl.tmp',P/'results.jsonl');save('complete',{'pairs':completed,'brand_decisions':decisions,'screened_out_brand_checks':screened,'accounted_brand_checks':decisions+screened,'updated':time.time(),'last_worker_seconds':time.time()-start});progress('complete')
except InterruptedError:progress('checkpointed');raise SystemExit(75)
except Exception:save('error',{'traceback':traceback.format_exc(),'updated':time.time()});raise
