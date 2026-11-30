import pathlib,subprocess,time,fcntl,json,signal
P=pathlib.Path(__file__).resolve().parent;lock=open(P/'supervisor.lock','w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);child=None

def status(stage,**kw):
 d={'stage':stage,'updated':time.time(),**kw};t=P/'supervisor-status.tmp';t.write_text(json.dumps(d));t.replace(P/'supervisor-status.json')
 with open(P/'events.jsonl','a') as f:f.write(json.dumps(d)+'\n')
def busy(pid=None):
 try:return set(subprocess.check_output(['nvidia-smi','--query-compute-apps=pid','--format=csv,noheader'],text=True,timeout=10).split())-({str(pid)} if pid else set())
 except Exception:return {'gpu_status_unavailable'}
def stop_own(*args):
 if child and child.poll() is None:
  child.terminate()
  try:child.wait(timeout=15)
  except subprocess.TimeoutExpired:child.kill();child.wait()
 if args:status('stopped');raise SystemExit(0)
signal.signal(signal.SIGTERM,stop_own);signal.signal(signal.SIGINT,stop_own)
while not (P/'complete.json').exists():
 while busy():status('waiting_for_other_gpu_work',other=sorted(busy()));time.sleep(30)
 clear=True
 for _ in range(6):
  time.sleep(5)
  if busy():clear=False;break
 if not clear:continue
 status('starting_worker')
 with open(P/'worker.log','a') as log:child=subprocess.Popen(['/home/baby/elephant-category-pilot/env/bin/python','-u',str(P/'offload-worker.py')],stdout=log,stderr=subprocess.STDOUT)
 start=time.time();yielded=False
 while child.poll() is None:
  other=busy(child.pid)
  if other:status('yielding_to_other_work',other=sorted(other));stop_own();yielded=True;break
  if (P/'progress.json').exists() and time.time()-(P/'progress.json').stat().st_mtime>1800:status('progress_stall');stop_own();raise SystemExit(1)
  time.sleep(2)
 if yielded:continue
 if child.returncode:status('failed',exitcode=child.returncode);raise SystemExit(child.returncode)
status('complete')
