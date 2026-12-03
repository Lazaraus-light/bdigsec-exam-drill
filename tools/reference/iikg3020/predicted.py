"""Builds the predicted 2026 exam and merges it into data.json -> data2.json."""
import json, sys

d = json.load(open(sys.argv[1], encoding='utf-8'))
byid = {q['id']: q for q in d['questions']}

# kind: repeat = official question reused verbatim (official key)
#       variant = Claude-written, new question on a recurring topic
#       new     = Claude-written, material new in the 2026 slides
P = []

def rep(oid):
    q = byid[oid]
    P.append({'ref': oid, 'kind': 'repeat',
              'source': f"Official answer key, {q['exam'].replace('H', '20')} exam Q{q['num']}"})

def w(kind, topic, question, options, answer, source, why):
    P.append({'kind': kind, 'topic': topic, 'question': question, 'options': options,
              'answer': answer, 'source': source, 'why': why})

rep('H25-1')
w('variant', 'tlp', 'Which TLP label should be used for information that carries minimal or no foreseeable risk of misuse and may be shared without restriction?',
  ['TLP:WHITE', 'TLP:GREEN', 'TLP:CLEAR', 'TLP:AMBER'], 2,
  'Lecture 8, slide 35–36 (TLP 2.0 table, FIRST)',
  'TLP 2.0 (authoritative since August 2022) replaced TLP:WHITE with TLP:CLEAR. TLP:GREEN is limited to the community and not for publicly accessible channels.')
rep('H24-2')
w('variant', 'mandiant', 'Which stage comes directly after "Initial Compromise" in the Mandiant cyber attack life cycle?',
  ['Escalate Privileges', 'Establish Foothold', 'Internal Reconnaissance', 'Move Laterally'], 1,
  'Lecture 9, slide 11 (The Cyber Attack Life Cycle)',
  'Order: Initial Recon, Initial Compromise, Establish Foothold, then the loop of Escalate Privileges, Internal Reconnaissance, Move Laterally and Maintain Presence, and finally Complete Mission.')
rep('H24-5')
w('new', 'mtrends26', 'According to Mandiant M-Trends 2026, what was the most common initial infection vector in 2025 investigations?',
  ['Email phishing', 'Stolen credentials', 'Exploits', 'Voice phishing'], 2,
  'Lecture 1, slide 11; M-Trends 2026 report',
  'Exploits were 32% of identified initial infection vectors, the most common vector for a sixth consecutive year.')
rep('H25-20')
w('variant', 'killchain_coa', 'In the Courses of Action matrix of the intrusion kill chain, which is an example of a "Deny" action in the Delivery phase?',
  ['Patch', 'Proxy filter', 'Tarpit', 'DNS redirect'], 1,
  'Lecture 9, slide 16 (Courses of Action Examples, Hutchins et al.)',
  'Delivery row: Detect = vigilant user, Deny = proxy filter, Disrupt = in-line AV, Degrade = queuing. Patch denies Exploitation; tarpit (Degrade) and DNS redirect (Deceive) belong to C2.')
rep('H25-8')
w('variant', 'ti', 'Who are the main consumers of strategic threat intelligence?',
  ['SOC/IR staff', 'Defenders', 'Sysadmins and architects', 'Management and the board'], 3,
  'Lecture 9, slide 6 (Threat Intelligence Categories)',
  'Strategic: high-level, long-term, for management and the board. Tactical (TTPs): sysadmins and architects. Operational (ongoing attacks): defenders. Technical (IOCs): SOC/IR staff.')
rep('H25-10')
w('new', 'mtrends26', 'According to M-Trends 2026, which initial infection vector became more common than email phishing in 2025?',
  ['Voice phishing', 'Third-party compromise', 'Removable media', 'None. Email phishing was still the second most common vector'], 0,
  'Lecture 1, slides 11–12; M-Trends 2026 report',
  'Voice phishing rose to second place at 11%, while email phishing fell to 6% (from 22% in 2022, 17% in 2023 and 14% in 2024). Third-party compromise was 5%.')
rep('H25-12')
w('variant', 'indicators', 'According to Hutchins et al., what is a behavioral indicator?',
  ['An indicator that cannot be broken down into smaller parts and retain its meaning',
   'A value derived from incident data, such as a hash value or regular expression',
   'A collection of computed and atomic indicators',
   'An anomaly score produced by a UEBA system'], 2,
  'Lecture 9, slide 17 (Indicators)',
  'Atomic = cannot be broken down (IP, email address, domain). Computed = derived from incident data (hash, regex, IDS rule). Behavioral = collections of computed and atomic indicators.')
rep('H25-23')
w('new', 'mtrends26', 'How did the global median dwell time change from 2024 to 2025, according to M-Trends 2026?',
  ['It decreased from 14 to 11 days', 'It stayed at 11 days', 'It increased from 11 to 14 days', 'It fell below 7 days for the first time'], 2,
  'Lecture 1, slide 14; M-Trends 2026 report',
  'Median dwell time rose to 14 days from 11, driven largely by long-term espionage and DPRK IT worker operations. Internally detected incidents stayed at 9 days.')
w('variant', 'hunting', 'Which mindset is a foundation of threat hunting?',
  ['Assume breach: adversaries have (or had) access that is previously unknown',
   'Wait for high-fidelity alerts before starting an investigation',
   'Only search for known IOCs from threat intelligence feeds',
   'Trust security controls unless they raise an alert'], 0,
  'Lecture 10, slide 23 (Threat Hunting Foundations)',
  'The mindset is assume breach, look for unknowns, and deductive reasoning. The method is to follow a process, be proactive and work methodically.')
rep('H24-14')
w('new', 'case26', 'In the December 2025 cyber operations against Polish energy infrastructure, CERT Polska found that the attack infrastructure overlapped with which publicly known activity cluster?',
  ['Sandworm', 'APT1 (Comment Crew)', 'Berserk Bear / Dragonfly ("Static Tundra")', 'Lazarus Group'], 2,
  'Lecture 11, slides 28–29 (CERT.PL energy sector incident report)',
  'CERT.PL found a high degree of overlap with the cluster known as Static Tundra (Cisco), Berserk Bear (CrowdStrike), Ghost Blizzard (Microsoft) and Dragonfly (Symantec).')
w('variant', 'services', 'Which of these is a CSIRT proactive service?',
  ['Incident handling', 'Vulnerability handling', 'Technology watch', 'Artifact handling'], 2,
  'Lecture 6, slides 15–16 (CSIRT proactive services)',
  'Technology watch, announcements and intrusion detection services are proactive. Incident, vulnerability and artifact handling are reactive.')
rep('H24-23')
w('variant', 'tools', 'What does the acronym XDR stand for?',
  ['Extended Detection and Response', 'External Detection and Remediation', 'Cross-Domain Recovery', 'Extended Data Retention'], 0,
  'Lecture 6, slide 17 (Detection & Response acronyms)',
  'XDR is Extended Detection and Response, and MXDR is managed XDR. Related terms are EDR (endpoint), NDR (network) and MDR (managed).')
w('new', 'attack', 'What are MITRE ATT&CK "Detection Strategies"?',
  ['Lists of IOCs associated with each threat group',
   'High-level approaches for detecting specific adversary techniques that organise platform-specific analytics',
   'Adversary emulation plans for red teams',
   'Mappings from CVEs to the mitigations that patch them'], 1,
  'Lecture 11, slide 31 (MITRE ATT&CK Detection Strategies)',
  'Introduced in ATT&CK v18 (October 2025), Detection Strategies replaced the old free-text detection notes. Each one groups platform-specific Analytics into a method for detecting a technique.')
w('variant', 'containment', 'After evicting an APT that had compromised the entire domain, what does the course stress as essential?',
  ['Paying the ransom to receive the decryption key',
   'Visibility: monitor the environment and look for signs of re-compromise',
   'Publishing the attribution before the rebuild is complete',
   'Restoring the original environment exactly as it was'], 1,
  'Lecture 11, slide 32 (Eradication and Recovery: APT eviction)',
  'Rebuild the environment to be more defendable (PAM, WAF, endpoint detection), and keep visibility to catch re-compromise. Technical debt raises the risk of an unsuccessful eviction.')
rep('H24-17')

assert len(P) == 25, len(P)
kinds = {k: sum(1 for p in P if p['kind'] == k) for k in ('repeat', 'variant', 'new')}
print(kinds)

topics = {t['key'] for t in d['topics']}
d['topics'] += [
    {'key': 'mtrends26', 'label': 'Threat landscape: M-Trends 2026 (new)', 'years': [], 'tier': '', 'l13': False, 'count': 0},
    {'key': 'case26', 'label': 'Case study: Polish energy sector 2025 (new)', 'years': [], 'tier': '', 'l13': False, 'count': 0},
]
alias = {'killchain_coa': 'kc_phase'}
for i, p in enumerate(P, 1):
    p['id'] = f'P26-{i}'
    p['exam'] = 'P26'
    p['num'] = i
    if p['kind'] == 'repeat':
        q = byid[p['ref']]
        p.update({'topic': q['topic'], 'question': q['question'], 'options': q['options'], 'answer': q['answer']})
    else:
        p['topic'] = alias.get(p['topic'], p['topic'])
        assert p['topic'] in topics | {'mtrends26', 'case26'}, p['topic']
        assert 0 <= p['answer'] < 4 and len(p['options']) == 4
d['predicted'] = P
json.dump(d, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False)
for p in P:
    print(p['id'], p['kind'], p['topic'], '|', p['question'][:60], '->', p['options'][p['answer']][:40])
