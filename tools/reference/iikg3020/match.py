import json, re, difflib, sys
qs = json.load(open('data.json', encoding='utf-8'))['questions']
old = []
for y in [2018, 2019, 2020, 2021]:
    t = open(f'old{y}.txt', encoding='utf-8').read()
    t = re.sub(r'\n(?!\d+\)|[a-d]\) )', ' ', t)
    cur = None
    for l in t.split('\n'):
        l = l.strip()
        m = re.match(r'^(\d+)\)\s*(.*)', l)
        if m:
            cur = {'id': f'{y}-{m.group(1)}', 'year': y, 'question': m.group(2), 'options': []}; old.append(cur)
        elif cur and re.match(r'^[a-d]\) ', l):
            cur['options'].append(l[3:])
allq = old + [dict(q, year=2000 + int(q['exam'][1:])) for q in qs]
norm = lambda s: re.sub(r'[^a-z0-9 ]', '', s.lower())
def sim(a, b):
    s1 = difflib.SequenceMatcher(None, norm(a['question']), norm(b['question'])).ratio()
    oa = set(map(norm, a['options'])); ob = set(map(norm, b['options']))
    s2 = len(oa & ob) / max(1, min(len(oa), len(ob)))
    return s1, s2
for q in allq:
    if q['year'] < 2021: continue
    cands = sorted(((sim(q, p), p) for p in allq if p['year'] < q['year']), key=lambda x: -(x[0][0] + .5 * x[0][1]))[:2]
    best = cands[0]
    print(f"{q['id']:8s} {best[0][0]:.2f} {best[0][1]:.2f} {best[1]['id']:8s} | {q['question'][:70]}  <<  {best[1]['question'][:60]}")
