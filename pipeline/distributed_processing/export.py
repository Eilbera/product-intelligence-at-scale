import sqlite3,pathlib,json,sys
p=pathlib.Path(__file__).resolve().parent;c=sqlite3.connect('file:'+str(p/'queue.sqlite')+'?mode=ro',uri=True);c.execute('pragma query_only=on');after=int(sys.argv[1]);rows=c.execute('select f.seq,t.id,t.type_id,f.at from finished f join task t on t.seq=f.seq where f.seq>? order by f.seq limit 1000',(after,)).fetchall()
for seq,i,t,at in rows:
 print(json.dumps(dict(seq=seq,id=i,type_id=t,at=at,decisions=c.execute('select brand,data,seconds from decision where seq=? order by brand',(seq,)).fetchall(),screened=c.execute('select brand,data from screened where seq=? order by brand',(seq,)).fetchall())))
