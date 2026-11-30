import pathlib,json,sqlite3,hashlib,os
P=pathlib.Path(__file__).resolve().parent
if (P/'queue.sqlite').exists():raise SystemExit('Queue already exists; refusing to rebuild')
src=sqlite3.connect('file:/home/baby/elephant-category-pilot/full-identification/queue.sqlite?mode=ro',uri=True);src.execute('PRAGMA query_only=ON')
ids=json.loads((P/'selected-ids.json').read_text()); summary=json.loads((P/'selection-summary.json').read_text())
db=sqlite3.connect(P/'queue.building.sqlite');db.executescript('CREATE TABLE context(id TEXT PRIMARY KEY,payload TEXT);CREATE TABLE task(seq INTEGER PRIMARY KEY,id TEXT,type_id TEXT,UNIQUE(id,type_id));CREATE TABLE decision(seq INTEGER,brand TEXT,data TEXT,seconds REAL,PRIMARY KEY(seq,brand));CREATE TABLE finished(seq INTEGER PRIMARY KEY,at REAL);')
unique=sorted({i for rows in ids.values() for i in rows})
for start in range(0,len(unique),500):
 batch=unique[start:start+500]; rows=src.execute('SELECT id,payload FROM task WHERE id IN ('+','.join('?' for _ in batch)+')',batch).fetchall();assert len(rows)==len(batch);db.executemany('INSERT INTO context VALUES (?,?)',rows)
 if start%10000==0:db.commit()
seq=0
for t,ii in sorted(ids.items()):
 for i in ii:seq+=1;db.execute('INSERT INTO task VALUES (?,?,?)',(seq,i,t))
db.commit();assert seq==summary['category_comment_pairs'];assert db.execute('SELECT COUNT(*) FROM context').fetchone()[0]==summary['unique_comments'];assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok';db.close();os.rename(P/'queue.building.sqlite',P/'queue.sqlite')
(P/'initialized.json').write_text(json.dumps({'pairs':seq,'unique_comments':len(unique)}));print('Initialized',seq,'pairs',flush=True)
