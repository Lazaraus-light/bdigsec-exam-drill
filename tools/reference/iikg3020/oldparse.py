import re, json, sys
out = []
for y in [2018, 2019, 2020, 2021]:
    t = open(f'old{y}.txt', encoding='utf-8').read()
    t = re.sub(r'\f', '\n', t)
    t = re.sub(r'\n(?!\s*\d+\)\s|\s*[a-d]\)\s)', ' ', t)
    cur = None
    for l in t.split('\n'):
        l = re.sub(r'\s+', ' ', l).strip()
        m = re.match(r'^(\d+)\)\s*(.*)', l)
        if m:
            cur = {'id': f'O{str(y)[2:]}-{m.group(1)}', 'year': y, 'num': int(m.group(1)), 'question': m.group(2).strip(), 'options': []}; out.append(cur)
        elif cur and re.match(r'^[a-d]\) ', l):
            cur['options'].append(l[3:].strip())
json.dump(out, open(sys.argv[1], 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print(len(out), 'old questions;', sum(1 for q in out if len(q['options']) != 4), 'without exactly 4 options')
for q in out:
    if len(q['options']) != 4: print('  ', q['id'], len(q['options']), q['question'][:60])
