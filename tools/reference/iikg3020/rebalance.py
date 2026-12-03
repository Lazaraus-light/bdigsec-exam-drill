"""Rebalance predicted exam and merge Kahoot + older sets -> data3.json"""
import json, sys
d = json.load(open('data2.json', encoding='utf-8'))
K = json.load(open('kahoot.json', encoding='utf-8'))
O = json.load(open('older.json', encoding='utf-8'))
P = {p['id']: p for p in d['predicted']}
RETIRED = [dict(P[i], retired=True) for i in ('P26-6', 'P26-12', 'P26-22', 'P26-23', 'P26-24')]

def put(pid, **kw):
    base = {'id': pid + 'b', 'exam': 'P26', 'num': int(pid.split('-')[1])}
    base.update(kw)
    for k in ('ref',):
        base.setdefault(k, None)
    assert len(base['options']) == 4 and 0 <= base['answer'] < 4
    P[pid] = base

put('P26-6', kind='new', topic='ioc_sharing',
    question='What is OpenIOC?',
    options=['A malware information sharing platform developed by the Belgian Defence',
             'An extensible XML schema developed by Mandiant for describing indicators of compromise',
             'A transport standard for indicator exchange developed by US-CERT and MITRE',
             'A scoring system for vulnerability severity maintained by FIRST'], answer=1,
    source='Lecture 13, slide 48; Lecture 10, slide 15 (Sharing indicators of compromise)',
    why='OpenIOC = Mandiant’s extensible XML schema. MISP = Belgian Defence (used by NATO NCIRC). STIX/TAXII = US-CERT and MITRE. CVSS = FIRST. The 2024 Q14 distractor "an extensible XML schema developed by Mandiant" describes OpenIOC.')
put('P26-12', kind='new', topic='ir_planning',
    question='When planning an IR exercise, which phase does the course say the organisation must set aside enough time and resources for, even if the planning is outsourced?',
    options=['Preparation', 'Implementation', 'Evaluation', 'Hotwash'], answer=0,
    source='Lecture 13, slide 9 (How to plan an IR Exercise)',
    why='The exercise cycle is Preparation → Implementation → Evaluation. Planning is like managing a small project, and exercise objectives should reflect genuine, existing needs.')
put('P26-22', kind='variant', topic='definite',
    question='Which of these is a probable (not a definite) indicator of an incident?',
    options=['Use of dormant accounts', 'Notification from IDS or SIEM', 'Changes to logs', 'Presence of unfamiliar files'], answer=1,
    source='Lecture 6, slides 22–24 (possible / probable / definite indicators); Lecture 13, slide 23',
    why='Probable: activity at unexpected times, unexpected new accounts, reported attacks, IDS/SIEM notifications. Definite: dormant accounts used, logs changed, hacker tools, partner/peer tip-off, notice from the attacker. Possible: unfamiliar files, unknown programs, unusual resource use, unusual crashes.')
put('P26-23', kind='new', topic='tools',
    question='According to 11 Strategies of a World-Class Cybersecurity Operations Center, UEBA can be defined by its attributes in three pillars. Which?',
    options=['Users, entities and behaviours', 'Use cases, data sources and analytics', 'Detection, triage and response', 'Collection, correlation and alerting'], answer=1,
    source='Lecture 13, slide 29 (UEBA; 11 Strategies, Strategy 8, p. 263)',
    why='The three pillars are use cases, data sources and analytics. Compared with a traditional SIEM, UEBA focuses more on internal users and threats. Use cases include insiders, data loss, alert prioritisation, peer grouping and spotting lateral movement.')
k14 = next(k for k in K if k['id'] == 'K-14')
put('P26-24', kind='repeat', topic='idps', question=k14['question'], options=k14['options'], answer=k14['answer'],
    source="Lecturer's wrap-up Kahoot Q14 and 2019 exam Q11 (lecturer-marked answer)",
    why=k14['why'], twin='Trap pair: files accessed without authorisation → honeytokens (this question); files or directories CHANGED unexpectedly → HIDPS (2023 Q9).',
    twins=['H23-9'])
P['P26-20'].update(kind='repeat', source="Same question as the lecturer's Kahoot Q2 and the 2018/2019 exams (answer confirmed by the Kahoot); distractors written by Claude")
pred = [P[f'P26-{i}'] for i in range(1, 26)]
kinds = {k: sum(1 for p in pred if p['kind'] == k) for k in ('repeat', 'variant', 'new')}
print(kinds)
topics = {t['key'] for t in d['topics']}
d['topics'].append({'key': 'apt1', 'label': 'Case study: APT1 (Lecture 11)', 'years': [], 'tier': '', 'l13': False, 'count': 0})
for q in pred + K + O:
    assert q['topic'] in topics | {'apt1', 'mtrends26', 'case26'}, (q['id'], q['topic'])
d['predicted'] = pred
d['kahoot'] = K
d['older'] = O
d['retired'] = RETIRED
json.dump(d, open('data3.json', 'w', encoding='utf-8'), ensure_ascii=False)
for p in pred: print(p['id'], p['kind'], p['topic'], '|', p['question'][:55], '->', p['options'][p['answer']][:40])
