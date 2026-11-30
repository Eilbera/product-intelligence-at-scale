import pathlib,subprocess,time,json,signal,fcntl
P=pathlib.Path(__file__).resolve().parent;lock=open(P/'scheduler.lock','w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);child=None
PYTHON='/home/baby/elephant-category-pilot/env/bin/python'
def gpu():
 return set(subprocess.check_output(['nvidia-smi','--query-compute-apps=pid','--format=csv,noheader'],text=True,timeout=15).split())
def status(stage,**kw):
 f=P/'scheduler-status.tmp';f.write_text(json.dumps(dict(stage=stage,updated=time.time(),**kw)));f.replace(P/'scheduler-status.json')
def stop(*args):
 if child and child.poll() is None:
  child.terminate()
  try:child.wait(timeout=120)
  except subprocess.TimeoutExpired:child.kill();child.wait()
 if args:raise SystemExit(0)
signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
while not (P/'complete.json').exists():
 while gpu():status('waiting_for_gpu');time.sleep(15)
 # Give the unchanged sentiment supervisor an opportunity to claim pending work.
 sp=P.parent/'brand-sentiment-20261125/production-v6/progress.json'
 if sp.exists() and json.loads(sp.read_text()).get('stage')!='snapshot_complete':status('waiting_for_sentiment');time.sleep(30);continue
 status('starting_brand_worker')
 with (P/'worker.log').open('a') as log:child=subprocess.Popen([PYTHON,'-u',str(P/'rebalance-worker.py')],stdout=log,stderr=subprocess.STDOUT,cwd=P)
 start=time.time();yielded=False
 while child.poll() is None:
  other=gpu()-{str(child.pid)}
  if other or time.time()-start>=900:
   status('yielding',other=sorted(other));stop();yielded=True;break
  time.sleep(3)
 if not yielded and child.returncode not in (0,75):status('failed',exitcode=child.returncode);raise SystemExit(1)
 if not (P/'complete.json').exists():status('sentiment_window');time.sleep(90)
status('complete')
