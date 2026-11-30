"""Offline broad routing feasibility. No production filtering."""
import json,pathlib,re,unicodedata,collections,difflib
P=pathlib.Path(__file__).resolve().parent;R=P
cat={c['type_id']:c for c in json.loads((R/'catalog.json').read_text())['categories']}
def tokens(s):return re.findall('[a-z0-9]+',unicodedata.normalize('NFKD',s).casefold())
lex={}
for t,c in cat.items():
 owners=collections.defaultdict(set)
 for b in c['brands']:
  words=set(tokens(' '.join([b['brand']]+b.get('aliases',[])+[e.get('title','') for e in b.get('evidence',[])])))
  for w in words:
   if len(w)>=4:owners[w].add(b['brand'])
 lex[t]={b['brand']:{w for w,bs in owners.items() if bs=={b['brand']}} for b in c['brands']}
# Development-only name expansion; never modifies frozen production catalog.
for t,c in cat.items():
 for b in c['brands']:
  lex[t][b['brand']].update(w for w in tokens(b['brand']+' '+' '.join(b.get('aliases',[]))) if len(w)>=4)
  if b['brand']=='Kirkland Signature':lex[t][b['brand']].add('costco')
  if b['brand']=='My Brest Friend':lex[t][b['brand']].update({'breastfriend','brestfriend'})
  if b['brand']=='HiPP':lex[t][b['brand']].add('hip')
# Version3 development: share name aliases across categories, retain short names,
# and retain brands with two product-title words in context even when nonunique.
allnames=collections.defaultdict(set)
for c in cat.values():
 for b in c['brands']:
  allnames[b['brand']].update(w for w in tokens(' '.join([b['brand']]+b.get('aliases',[]))) if len(w)>=3 and w not in {'the','and','for'})
def phrase_pairs(text):
 words=[w for w in tokens(text) if w not in {'a','an','the','and','for','with','of','to','in'}]
 return {tuple(words[i:i+2]) for i in range(len(words)-1) if all(len(w)>=3 for w in words[i:i+2])}
models={t:{b['brand']:set().union(*(phrase_pairs(e.get('title','')) for e in b.get('evidence',[]))) for b in c['brands']} for t,c in cat.items()}
for t,c in cat.items():
 for b in c['brands']:lex[t][b['brand']].update(allnames[b['brand']])
# Avoid treating a shared brand-name word such as baby/little as a brand identity.
# Full brand/alias phrase checks and product phrase matches remain unchanged.
for t,c in cat.items():
 name_owners=collections.defaultdict(set)
 for b in c['brands']:
  for w in allnames[b['brand']]:name_owners[w].add(b['brand'])
 common={w for w,owners in name_owners.items() if len(owners)>1}
 for b in c['brands']:lex[t][b['brand']]-=common

from functools import lru_cache
@lru_cache(maxsize=100000)
def character_counts(word):return collections.Counter(word)
@lru_cache(maxsize=200000)
def similar(a,b):
 if len(a)<5 or len(b)<5 or abs(len(a)-len(b))>2:return False
 ac=character_counts(a);bc=character_counts(b)
 common=sum(min(count,bc.get(char,0)) for char,count in ac.items())
 # Matching subsequence cannot exceed character-multiset intersection.
 if 5*common<2*(len(a)+len(b)):return False
 return difflib.SequenceMatcher(None,a,b).ratio()>=0.80
def fuzzy_hit(terms,words):
 buckets=collections.defaultdict(list)
 for word in words:
  if len(word)>=5:buckets[len(word)].append(word)
 return any(similar(a,b) for a in terms if len(a)>=5 for length in range(max(5,len(a)-2),len(a)+3) for b in buckets[length])

def route(context,type_id):
 text=context['body']+' '+context.get('post_title','')+' '+(context.get('parent') or {}).get('body','')
 ordered=tokens(text);words=set(ordered);normalized=' '+' '.join(ordered)+' '
 words.update(ordered[i]+ordered[i+1] for i in range(len(ordered)-1))
 for word in tuple(words):
  for ending in ('baby','babies','kids','mom'):
   if word.endswith(ending) and len(word)-len(ending)>=4:words.add(word[:-len(ending)])
 kept={b['brand'] for b in cat[type_id]['brands'] if any(' '+' '.join(tokens(a))+' ' in normalized for a in [b['brand']]+b.get('aliases',[]))}
 for brand,terms in lex[type_id].items():
  if terms & words or fuzzy_hit(terms,words):kept.add(brand)
 pairs=phrase_pairs(context['body'])|phrase_pairs(context.get('post_title',''))|phrase_pairs((context.get('parent') or {}).get('body',''))
 for brand,title_pairs in models[type_id].items():
  if title_pairs & pairs:kept.add(brand)
 return kept or {b['brand'] for b in cat[type_id]['brands']}

import math
removed_generic_phrases={}
for t,bybrand in models.items():
 owners=collections.Counter(pair for pairs in bybrand.values() for pair in pairs)
 threshold=max(3,math.ceil(len(bybrand)/3))
 generic={pair for pair,n in owners.items() if n>=threshold}
 removed_generic_phrases[t]=sorted(generic)
 for brand in bybrand:bybrand[brand]-=generic
