import sqlite3,json,datetime,os
from pathlib import Path
BASE=Path('/home/baby/elephant-category-pilot/brand-sentiment-20261125')
OUT=BASE/'vote-reporting'
LABELS=['positive','negative','mixed','neutral','unclear']
FIELDS=['comments','usable_scores','missing_scores','hidden_scores','positive_score_points','negative_score_points','net_score_points','negative_score_comments','zero_score_comments']
def build():
 c=sqlite3.connect('file:'+str(BASE/'production-v6/results.sqlite')+'?mode=ro',uri=True)
 c.execute('attach database ? as votes',('file:'+str(BASE/'vote-metadata-20261127/votes.sqlite')+'?mode=ro',))
 c.execute('pragma query_only=ON'); c.execute('begin')
 rows=c.execute('''SELECT r.type_id,r.brand,json_extract(r.input,'$.category'),json_extract(r.answer,'$.choice'),count(*),sum(v.comment_id IS NOT NULL AND v.score_hidden=0 AND v.score IS NOT NULL),sum(v.comment_id IS NULL OR (coalesce(v.score_hidden,0)=0 AND v.score IS NULL)),sum(coalesce(v.score_hidden,0)!=0),sum(CASE WHEN v.score_hidden=0 AND v.score>0 THEN v.score ELSE 0 END),sum(CASE WHEN v.score_hidden=0 AND v.score<0 THEN v.score ELSE 0 END),sum(CASE WHEN v.score_hidden=0 THEN coalesce(v.score,0) ELSE 0 END),sum(v.score_hidden=0 AND v.score<0),sum(v.score_hidden=0 AND v.score=0) FROM effective_result r LEFT JOIN votes.vote v ON r.comment_id=v.comment_id GROUP BY 1,2,3,4''').fetchall()
 total,distinct=c.execute('select count(*),count(distinct comment_id) from effective_result').fetchone()
 unique=c.execute('select count(*) from (select source_run,comment_id,type_id,brand from effective_result group by 1,2,3,4)').fetchone()[0]
 dates=c.execute('''select min(cast(v.retrieved_on as integer)),max(cast(v.retrieved_on as integer)) from votes.vote v join effective_result r on r.comment_id=v.comment_id''').fetchone()
 c.close()
 groups={};totals={l:dict.fromkeys(FIELDS,0) for l in LABELS}
 for type_id,brand,category,label,*values in rows:
  assert label in LABELS
  group=groups.setdefault((type_id,brand),dict(type_id=type_id,brand=brand,category=category,sentiment={l:dict.fromkeys(FIELDS,0) for l in LABELS}))
  values=[v or 0 for v in values];record=dict(zip(FIELDS,values))
  assert record['net_score_points']==record['positive_score_points']+record['negative_score_points']
  assert record['comments']==record['usable_scores']+record['missing_scores']+record['hidden_scores']
  group['sentiment'][label]=record
  for f in FIELDS:totals[label][f]+=record[f]
 assert sum(t['comments'] for t in totals.values())==total==unique
 return dict(generated_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),method='Archived signed score summed within each unchanged sentiment label; hidden/missing scores excluded only from weighting; zero contributes zero.',unit='source_run/comment_id/type_id/brand; overall totals count brand-category matches, not unique comments',results=total,distinct_comments=distinct,brand_category_groups=len(groups),retrieved_on_unix_range=dates,verification=dict(unique_keys=True,label_totals_match=True,all_rows_accounted=True),totals=totals,groups=list(groups.values()))
def main():
 report=build();OUT.mkdir(exist_ok=True)
 tmp=OUT/'latest.json.tmp';tmp.write_text(json.dumps(report,indent=2));os.replace(tmp,OUT/'latest.json')
 print(json.dumps({k:v for k,v in report.items() if k!='groups'}))
if __name__=='__main__':main()
