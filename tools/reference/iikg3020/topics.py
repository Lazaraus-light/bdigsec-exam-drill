import json, sys

# topic key: (label, years seen in 2018-2021 exams, official question ids, covered in 2026 wrap-up lecture L13)
T = {
 'tlp': ('Traffic Light Protocol (TLP)', [2018, 2019, 2020, 2021], ['H23-7', 'H24-4', 'H25-15'], True),
 'lifecycle': ('IR / incident handling life cycle', [2018, 2019, 2020, 2021], ['H24-1', 'H25-1', 'H23-41'], True),
 'services': ('CSIRT services (reactive / proactive / SQM)', [2018, 2019, 2021], ['H23-11', 'H24-24', 'H25-11'], True),
 'cvss': ('CVSS scoring', [2018, 2021], ['H23-23', 'H24-6', 'H25-20'], True),
 'indicators': ('Indicator types (atomic / computed / host-based / pivoting)', [2018, 2019], ['H23-30', 'H24-5', 'H25-18', 'H24-22', 'H24-20'], True),
 'anomaly': ('Anomaly vs signature detection (zero-days)', [2018, 2021], ['H23-19', 'H24-17', 'H25-6'], True),
 'idps': ('IDPS types, decoys & IPS responses', [2019, 2021], ['H23-9', 'H24-18', 'H23-28'], True),
 'kc_phase': ('Kill chain phases & courses of action', [2018, 2019, 2020, 2021], ['H23-27', 'H25-9'], True),
 'kc_analysis': ('Kill chain: reconstruction, campaign analysis, feedback loop', [2019, 2021], ['H23-15', 'H24-8', 'H23-5', 'H23-24'], True),
 'ioc_sharing': ('IOC sharing (MISP, STIX/TAXII)', [2018, 2019, 2021], ['H23-17', 'H24-14'], True),
 'pyramid': ('Pyramid of Pain', [2019], ['H23-25', 'H24-9', 'H25-8'], True),
 'tools': ('Detection & response tooling (SOAR, SIEM, EDR, UEBA)', [2021], ['H23-45', 'H23-42', 'H23-29', 'H24-19', 'H25-12', 'H25-7'], True),
 'metrics': ('Metrics & reporting to management', [2021], ['H23-38', 'H24-3', 'H25-24'], False),
 'hunting': ('Threat hunting', [2021], ['H23-34', 'H23-40', 'H24-10', 'H25-19'], True),
 'hierarchy': ('IR Hierarchy of Needs', [], ['H23-37', 'H24-15', 'H25-10'], True),
 'attack': ('MITRE ATT&CK', [2020, 2021], ['H24-11', 'H24-12', 'H25-4', 'H23-13'], True),
 'dettect': ('DETT&CT', [2020, 2021], ['H23-1'], False),
 'legal': ('Legal frameworks (GDPR / NIS2)', [2020, 2021], ['H23-33', 'H24-25'], False),
 'csirt_setup': ('Building a CSIRT (CERT/CC first step)', [2018], ['H23-43', 'H24-2'], True),
 'orgmodel': ('CSIRT organisational models', [2018, 2019, 2021], ['H23-32'], True),
 'containment': ('Containment, eradication & recovery', [2019, 2021], ['H23-2', 'H24-13', 'H25-23', 'H25-14'], True),
 'mandiant': ('Mandiant attack life cycle', [2021], ['H23-44', 'H24-7'], True),
 'ti': ('Threat intelligence cycle & intel types', [2019], ['H23-20', 'H24-23', 'H23-10', 'H23-12', 'H24-21'], True),
 'ir_planning': ('IR planning process', [2020, 2021], ['H23-16'], True),
 'ir_docs': ('IR plan vs playbooks / runbooks', [], ['H23-3', 'H25-25'], True),
 'actors': ('Threat landscape & threat actors', [2021], ['H23-26', 'H25-17'], True),
 'vuln_cat': ('Vulnerability catalogues (CWE, CVE, KEV)', [2019], ['H23-18', 'H25-21'], True),
 'ids_tuning': ('IDS alarm filtering / tuning', [2021], ['H23-39', 'H24-16'], False),
 'definite': ('Definite vs possible incident indicators', [2018, 2019, 2021], ['H23-8'], False),
 'pdns': ('Passive DNS', [2019, 2020, 2021], ['H23-22'], False),
 'ddos': ('DDoS (reflection, anti-spoofing, who to call)', [2018, 2019, 2020, 2021], ['H23-31', 'H23-4'], False),
 'ransom_prep': ('Ransomware preparation (backups)', [2019, 2020], ['H23-36'], False),
 'dwell': ('Dwell time', [2021], ['H23-14', 'H23-21'], False),
 'cvd': ('Coordinated vulnerability disclosure (CVD)', [2021], ['H23-6'], False),
 'artifact': ('Artifact / malware analysis tools', [2021], ['H23-35'], False),
 'soc': ('SOC operations & strategy (new in 2025)', [], ['H25-2', 'H25-3', 'H25-5', 'H25-13', 'H25-16', 'H25-22'], False),
}

# near-identical questions across official exams: id -> note
TWINS = {
 ('H24-1', 'H25-1'): 'Identical question in 2024 and 2025.',
 ('H23-43', 'H24-2'): 'Identical question in 2023 and 2024.',
 ('H23-20', 'H24-23'): 'Identical question in 2023 and 2024.',
 ('H23-30', 'H24-5'): 'Same question in 2023 and 2024 (same answer).',
 ('H23-39', 'H24-16'): 'Same question in 2023 ("filtering") and 2024 ("tuning"), same answer.',
 ('H23-33', 'H24-25'): 'Same stem in 2023 and 2024, but different options and a different correct claim. Read the options.',
 ('H24-3', 'H25-24'): 'Same stem in 2024 and 2025, with a different correct answer. Read the options.',
 ('H24-6', 'H25-20'): 'Mirror questions: CVSS 10.0 (2024) vs 1.0 (2025).',
 ('H23-7', 'H24-4'): 'Trap: "within an organization" (2023) gives AMBER+STRICT; "organisation and its clients" (2024) gives AMBER.',
 ('H23-25', 'H24-9', 'H25-8'): 'Asked in all three recent exams: the top of the pyramid (TTPs).',
 ('H23-37', 'H24-15', 'H25-10'): 'Asked in all three recent exams: top (2023) vs base (2024, 2025) of the hierarchy.',
 ('H23-44', 'H24-7'): 'Mirror questions: what comes last (2023) vs first (2024) in the Mandiant life cycle.',
 ('H23-2', 'H25-23'): 'Mirror questions: "not a containment step" (2023) vs "a containment action" (2025).',
 ('H23-11', 'H24-24'): 'Same question in 2023 and 2024: which is a reactive service.',
 ('H23-19', 'H24-17'): 'Same concept in 2023 and 2024: anomaly-based detection of zero-days.',
 ('H23-45', 'H24-19', 'H25-12'): 'SOAR is the answer in all three recent exams.',
}


def tier(years):
    recent = {2023, 2024, 2025} & years
    if (len(years) >= 5 and len(recent) >= 2) or len(recent) == 3:
        return 'hot'
    if len(years) >= 3 or len(recent) >= 2:
        return 'likely'
    return ''


qs = json.load(open(sys.argv[1], encoding='utf-8'))
byid = {q['id']: q for q in qs}
seen = set()
topics = []
for k, (label, old, ids, l13) in T.items():
    for i in ids:
        assert i in byid, i
        assert i not in seen, i
        seen.add(i)
    years = set(old) | {2000 + int(i[1:3]) for i in ids}
    t = tier(years)
    topics.append({'key': k, 'label': label, 'years': sorted(years), 'tier': t, 'l13': l13, 'count': len(ids)})
    for i in ids:
        byid[i]['topic'] = k
missing = set(byid) - seen
assert not missing, missing
for ids, note in TWINS.items():
    for i in ids:
        byid[i]['twin'] = note
        byid[i]['twins'] = [x for x in ids if x != i]
for q in qs:
    q['answer'] = q['answer'][0]
    q['question'] = q['question'].replace('need- to-know', 'need-to-know').replace('signature- based', 'signature-based')
    q.pop('extra', None)
order = {'hot': 0, 'likely': 1, '': 2}
topics.sort(key=lambda t: (order[t['tier']], -len(t['years']), t['label']))
json.dump({'questions': qs, 'topics': topics}, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False)
for t in topics:
    print(f"{t['tier']:6s} {len(t['years'])} {'L13' if t['l13'] else '   '} {t['label']}  {t['years']}")
print(sum(1 for q in qs if next(t for t in topics if t['key']==q['topic'])['tier']=='hot'), 'hot questions;',
      sum(1 for q in qs if next(t for t in topics if t['key']==q['topic'])['tier']=='likely'), 'likely')
