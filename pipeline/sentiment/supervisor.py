import subprocess,pathlib,time,sys,json
P=pathlib.Path(__file__).resolve().parent
while True:
 r=subprocess.run([sys.executable,'-u',str(P/'worker.py')],cwd=P)
 if r.returncode not in (0,75):sys.exit(r.returncode)
 time.sleep(60 if r.returncode==0 else 30)
