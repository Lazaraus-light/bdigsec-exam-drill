import json, re, difflib
old = json.load(open('old.json', encoding='utf-8'))
keyed = json.load(open('data2.json', encoding='utf-8'))['questions'] + json.load(open('kahoot.json', encoding='utf-8'))
norm = lambda s: re.sub(r'[^a-z0-9 ]', '', s.lower().replace('&', ' and ')).strip()
def ans_texts(k):
    a = k['answer']; return [k['options'][i] for i in (a if isinstance(a, list) else [a])]
for o in old:
    best = []
    for k in keyed:
        if isinstance(k['answer'], list): continue
        s = difflib.SequenceMatcher(None, norm(o['question']), norm(k['question'])).ratio()
        if s < 0.75: continue
        at = norm(ans_texts(k)[0])
        hit = [i for i, op in enumerate(o['options']) if difflib.SequenceMatcher(None, norm(op), at).ratio() > 0.85]
        best.append((s, k['id'], hit))
    best.sort(reverse=True)
    if best:
        s, kid, hit = best[0]
        print(f"{o['id']:7s} {s:.2f} {kid:7s} opt{hit} | {o['question'][:62]}")
