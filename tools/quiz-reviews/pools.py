import json,re
from difflib import SequenceMatcher
items=json.load(open('all_items.json'))
def norm(s):
    s=s.lower().replace('’',"'").replace('‘',"'")
    s=re.sub(r'^\s*[•\u2022]+\s*','',s)
    return re.sub(r'[^a-z0-9]+',' ',s).strip()
def normopt(s): return re.sub(r'[^a-z0-9]+',' ',s.lower()).strip()
# chapter assignment for site questions
assign={}
for l in open('site_chapters.txt'):
    if l.startswith('#') or not l.strip(): continue
    sid,qs,ch=l.split()
    for part in qs.split(','):
        if '-' in part:
            a,b=map(int,part.split('-')); rng=range(a,b+1)
        else: rng=[int(part)]
        for q in rng:
            k=f'{sid} Q{q}'
            assert k not in assign, k
            assign[k]=int(ch)
WEEKS={1:[1,26,2],2:[5,7,6,8],3:[14],4:[15,9,4],5:[25,13],7:[12],8:[10,11,16],9:[17],10:[19,18],11:[21,20]}
COURSE=sum(WEEKS.values(),[])
excl=[]
pool=[]
for x in items:
    if x['src']=='site-practice':
        if x['ref'].split(' Q')[0].startswith('final-exam'):
            excl.append((x['ref'],'final-exam packet: no rationale')); continue
        if not x['rationale']:
            excl.append((x['ref'],'no rationale')); continue
        ch=assign.get(x['ref'])
        if ch is None: excl.append((x['ref'],'no chapter assignment')); continue
        x['chapter']=ch
    if x['chapter'] not in COURSE: continue
    if not x['rationale']:
        excl.append((x['ref'],'guide question without rationale')); continue
    if x['kind']!='short_answer' and not x['correct']:
        excl.append((x['ref'],'no answer')); continue
    x['n']=norm(x['prompt'])
    pool.append(x)
# dedupe
kept=[]; dropped=[]
def neg(p): return bool(re.search(r'\b(not|except|false)\b',p.lower()))
def optset(x): return set(normopt(o) for o in x['options'])
def ans_text(x):
    if x['kind']=='short_answer': return set(normopt(k) for k in x.get('keywords') or [])
    return set(normopt(x['options'][i]) for i in x['correct'])
bych={}
for x in pool: bych.setdefault(x['chapter'],[]).append(x)
PRI={'guide-testbank':0,'guide-extra':1,'site-practice':2}
for ch,xs in bych.items():
    xs.sort(key=lambda x:(PRI[x['src']],x['ref']))
    local=[]
    for x in xs:
        dup=None
        for y in local:
            r=SequenceMatcher(None,x['n'],y['n']).ratio()
            if x['n']==y['n'] or r>=0.82:
                # compare options
                ox,oy=optset(x),optset(y)
                inter=len(ox&oy)/max(1,min(len(ox),len(oy)))
                cand=None
                if x['n']==y['n']: cand=y
                elif r>=0.82 and inter>=0.6: cand=y
                elif r>=0.9 and inter>=0.4: cand=y
                if cand and neg(x['prompt'])!=neg(y['prompt']): cand=None
                if cand and x['n']!=y['n'] and x['kind']!='short_answer' and y['kind']!='short_answer' and ans_text(x)!=ans_text(y): cand=None
                if cand: dup=cand;break
        if dup: dropped.append((x['ref'],dup['ref'],round(SequenceMatcher(None,x['n'],dup['n']).ratio(),2)))
        else: local.append(x)
    kept+=local

# cross-chapter duplicates inside the same covered week: keep the first (guide first)
weekof={c:w for w,chs in WEEKS.items() for c in chs}
kept2=[]; dropped2=[]
for x in kept:
    dup=None
    for y in kept2:
        if weekof[y['chapter']]!=weekof[x['chapter']] or y['chapter']==x['chapter']: continue
        r=SequenceMatcher(None,x['n'],y['n']).ratio()
        if x['n']==y['n'] or r>=0.9:
            ox,oy=optset(x),optset(y)
            inter=len(ox&oy)/max(1,min(len(ox),len(oy)))
            if neg(x['prompt'])==neg(y['prompt']) and inter>=0.5: dup=y;break
    if dup: dropped2.append((x['ref'],dup['ref']))
    else: kept2.append(x)
kept=kept2
print('cross-chapter dups dropped',len(dropped2),dropped2)
json.dump(kept,open('pool.json','w'),indent=0)
json.dump(dropped,open('dups.json','w'),indent=0)
json.dump(excl,open('excluded.json','w'),indent=0)
print('kept',len(kept),'dropped dups',len(dropped),'excluded',len(excl))
from collections import Counter
print(Counter(e[1] for e in excl))
for w,chs in WEEKS.items():
    ks=[x for x in kept if x['chapter'] in chs]
    print(f"covers week {w}: {len(ks)}", {c:sum(1 for x in ks if x['chapter']==c) for c in chs}, Counter(x['src'] for x in ks))
