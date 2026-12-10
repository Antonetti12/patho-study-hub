import json,glob,re,unicodedata,os
from difflib import SequenceMatcher
SITE='/workspace/patho_site'; G='/workspace/gould_guides'
def norm(s):
    s=unicodedata.normalize('NFKD',s or '').lower()
    s=s.replace('’',"'")
    s=re.sub(r'^\s*[•\u2022]+\s*','',s)
    return re.sub(r'[^a-z0-9]+',' ',s).strip()
items=[]
# guide questions
tb=json.load(open(f'{G}/testbank/testbank.json'))
for n,c in tb.items():
    n=int(n)
    rat={}
    rp=f'{G}/rationales/ch{n:02d}.txt'
    if os.path.exists(rp):
        for l in open(rp):
            m=re.match(r'\s*(\d+)\s*\|\s*(.*?)\s*\|\s*(.*\S)\s*$',l)
            if m: rat[int(m.group(1))]=m.group(3)
    qs=[(q,'guide-testbank') for q in c['questions']]
    ep=f'{G}/extras/ch{n:02d}.json'
    if os.path.exists(ep): qs+=[(q,'guide-extra') for q in json.load(open(ep))]
    for q,src in qs:
        opts=q['options']; keys=sorted(opts.keys())
        ans=q['answer'].strip().lower()
        items.append(dict(src=src, ref=f"ch{n:02d} guide Q{q['num']}", chapter=n, prompt=q['stem'].strip(),
            options=[opts[k] for k in keys], kind='multiple_choice',
            correct=[keys.index(ans)] if len(ans)==1 else [keys.index(a) for a in re.split(r'[,\s]+',ans)],
            rationale=q.get('why') or rat.get(q['num'],''), official=(src=='guide-testbank')))
# site practice tests
sug=json.load(open(f'{SITE}/data/suggested_answers.json'))
for f in sorted(glob.glob(f'{SITE}/data/quizzes/*.json')):
    d=json.load(open(f)); sid=d['id']; sg=sug.get(sid,{})
    for i,q in enumerate(d['questions']):
        if q['kind'] in ('empty',): continue
        v=sg.get(str(i))
        if q.get('answerKnown'):
            corr=q.get('correctIndices') or ([q['correctIndex']] if isinstance(q.get('correctIndex'),int) else None); official=True
        elif v and v[0] is not None:
            corr=v[0] if isinstance(v[0],list) else [v[0]]; official=False
        elif q.get('acceptedKeywords'):
            corr=None; official=False
        else:
            continue  # unscored
        rat=q.get('suggestedRationale') or q.get('rationale') or (v[1] if v and len(v)>1 else '')
        items.append(dict(src='site-practice', ref=f"{sid} Q{i+1}", chapter=None, prompt=re.sub(r'^\s*[•\u2022]\s*','',q['prompt']).strip(),
            options=q['options'], kind=q['kind'], correct=corr, rationale=rat, official=official,
            keywords=q.get('acceptedKeywords')))
json.dump(items,open('all_items.json','w'),indent=0)
from collections import Counter
print(Counter(x['src'] for x in items))
