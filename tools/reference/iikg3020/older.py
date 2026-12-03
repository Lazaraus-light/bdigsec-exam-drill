import json, re, difflib
old = {q['id']: q for q in json.load(open('old.json', encoding='utf-8'))}
d = json.load(open('data2.json', encoding='utf-8'))
keyed = {q['id']: q for q in d['questions'] + json.load(open('kahoot.json', encoding='utf-8'))}
norm = lambda s: re.sub(r'[^a-z0-9 ]', '', s.lower()).strip()
# (old id, twin id or None, answer letter, how confirmed, topic)
C = [
 ('O18-6','K-2','a','kahoot',None), ('O19-1','K-11','a','kahoot',None), ('O19-5','K-12','d','kahoot',None),
 ('O19-6','K-2','c','kahoot',None), ('O19-7','K-13','a','kahoot',None), ('O19-9','K-5','d','kahoot',None),
 ('O19-11','K-14','c','kahoot',None), ('O19-13','K-16','c','kahoot',None), ('O19-14','K-17','a','kahoot',None),
 ('O19-15','K-3','d','kahoot',None), ('O19-20','K-18','c','kahoot',None), ('O20-5','K-16','c','kahoot',None),
 ('O20-9','K-19','a','kahoot',None), ('O20-10','K-20','b','kahoot',None), ('O21-14','K-4','c','kahoot',None),
 ('O21-40','K-20','b','kahoot',None),
 ('O21-1','H23-26','a','official',None), ('O21-23','H23-4','a','official',None), ('O21-24','H24-6','a','official',None),
 ('O21-32','H23-14','d','official',None), ('O21-38','H23-24','a','official',None), ('O21-41','H23-15','d','official',None),
 ('O18-9',None,'d','slide:Lecture 6 slide 24 lists "notification by partner or peer" as a definite indicator; the other options are probable or possible (slides 22–23)','definite'),
 ('O21-10',None,'d','slide:Lecture 6 slide 24 lists "presence of hacker tools" as a definite indicator; the other options are probable or possible (slides 22–23)','definite'),
 ('O21-6',None,'c','slide:Lecture 6 slide 16 lists Intrusion Detection Services under CSIRT proactive services; incident, vulnerability and artifact handling are reactive','services'),
 ('O18-14',None,'d','slide:Lecture 9 slide 17: atomic indicators are IP addresses, email addresses, domains; hashes, regexes and IDS rules are computed','indicators'),
]
out, skipped = [], []
for oid, tw, letter, how, topic in C:
    o = old[oid]; a = 'abcd'.index(letter)
    if tw:
        k = keyed[tw]
        r = difflib.SequenceMatcher(None, norm(o['options'][a]), norm(k['options'][k['answer']])).ratio()
        assert oid in ('O20-9',) or r > 0.8 or norm(k['options'][k['answer']])[:40] in norm(o['options'][a]), (oid, r, o['options'][a], k['options'][k['answer']])
        if {norm(x) for x in o['options']} == {norm(x) for x in k['options']}:
            skipped.append(oid); continue
        topic = k['topic']
        lab = ('Kahoot Q%d' % k['num']) if tw.startswith('K') else ('official %s exam Q%d' % (k['exam'].replace('H', '20'), k['num']))
        src = f"{o['year']} exam Q{o['num']}. Answer confirmed by the identical question in the {lab}"
        why = k.get('why')
    else:
        src = f"{o['year']} exam Q{o['num']}. Answer from the slides: " + how.split(':', 1)[1]
        why = None
    out.append({'id': oid, 'exam': 'O', 'num': o['num'], 'year': o['year'], 'topic': topic, 'question': o['question'], 'options': o['options'],
                'answer': a, 'kind': 'older', 'source': src, 'why': why, 'conf': 'kahoot' if tw and tw.startswith('K') else ('official' if tw else 'slide')})
json.dump(out, open('older.json', 'w', encoding='utf-8'), ensure_ascii=False)
print(len(out), 'older questions kept; skipped exact duplicates:', skipped)
for q in out: print(q['id'], q['conf'], '|', q['question'][:55], '->', q['options'][q['answer']][:45])
