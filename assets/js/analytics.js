/* Learning analytics — window.Analytics
 *
 * Turns the logged rounds of one user + subject into progress figures, right/wrong per topic,
 * study suggestions, and a JSON export that can be uploaded again or handed to an AI assistant.
 * Pure functions over (bank, rounds); nothing here names a subject. Needs common.js (esc).
 *
 * Round document (written by quiz.js):
 *   {v,id,set,mode,filter,n,answered,correct,startedAt,updatedAt,finishedAt,
 *    events:[{q:questionId,t:topic,k:kind,c:chosenIndex|slotArray|null,a:answer,ok:0|1,ms,at}]}
 * Round v2 (export version 2): for an ordering question c is the step index placed in each slot
 * (null = empty slot). Written questions are never logged and do not count towards mastery.
 * Export format: see CLAUDE.md → "Progress export".
 */
(function () {
  'use strict';
  const FORMAT = 'bdigsec-exam-drill/analytics', VERSION = 2, MAX_ROUNDS = 300, MAX_FILE = 5 * 1024 * 1024;
  const TIERW = { hot: 3, likely: 2, '': 1 };
  const TIERTXT = { hot: 'Very likely on the exam.', likely: 'Likely on the exam.', '': '' };
  const esc = s => window.Common.esc(s);
  const pct = (a, b) => b ? Math.round(a / b * 100) : 0;
  const answered = e => e && e.c !== null && e.c !== undefined;
  const plural = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`;
  const fail = msg => Object.assign(new Error(msg), { user: true });

  function index(bank) {
    const byId = {}, T = {}, SETBY = {};
    (bank.questions || []).concat(bank.retired || []).forEach(q => { byId[q.id] = q; });
    (bank.topics || []).forEach(t => { T[t.key] = t; });
    (bank.sets || []).forEach(s => { SETBY[s.key] = s; });
    // A predicted "repeat" points at the bank question it repeats; count them as one question.
    const canon = id => { const q = byId[id]; return q && q.ref && byId[q.ref] ? q.ref : id; };
    const live = (bank.questions || []).filter(q => !q.ref && q.format !== 'written');
    const sets = bank.sets || [];
    const main = sets.find(s => s.filters) || sets[0] || {};
    return { byId, T, SETBY, canon, live, main };
  }
  const seqText = (q, c) => c.map(i => (q.options || [])[i] ?? '(empty)').join(' → ');
  const correctTexts = q => q.format === 'order' ? [seqText(q, q.answer || [])]
    : (Array.isArray(q.answer) ? q.answer : [q.answer]).map(i => (q.options || [])[i]).filter(x => x !== undefined);

  /* ---------- report ---------- */
  function report(bank, roundsObj) {
    const X = index(bank), sub = bank.subject || {};
    const rounds = Object.values(roundsObj || {}).filter(r => r && Array.isArray(r.events))
      .sort((a, b) => String(a.startedAt || '').localeCompare(String(b.startedAt || '')));
    const liveIds = new Set(X.live.map(q => q.id));
    const topicOf = id => (X.byId[X.canon(id)] || {}).topic;

    // Replay every answer in order: latest result per question (mastery), misses, mastery after each round.
    const ev = [], last = {}, qstat = {}, trend = [];
    let mastered = 0;
    rounds.forEach(r => {
      const re = r.events.filter(e => answered(e) && X.byId[e.q]);
      re.forEach(e => {
        const id = X.canon(e.q), ok = !!e.ok;
        ev.push({ q: e.q, id, k: e.k, ok, at: e.at || r.startedAt || '' });
        if (liveIds.has(id)) { const prev = last[id]; if (prev && !ok) mastered--; if (!prev && ok) mastered++; }
        last[id] = ok;
        const s = qstat[id] = qstat[id] || { n: 0, miss: 0, picks: {} };
        s.n++;
        if (!ok) { s.miss++; const qq = X.byId[e.q], t = Array.isArray(e.c) ? seqText(qq, e.c) : (qq.options || [])[e.c]; if (t !== undefined) s.picks[t] = (s.picks[t] || 0) + 1; }
      });
      if (re.length) {
        const c = re.filter(e => e.ok).length;
        trend.push({ id: r.id, at: r.startedAt || null, set: r.set, mode: r.mode, answered: re.length, correct: c,
          accuracy: pct(c, re.length), finished: !!r.finishedAt, masteredAfter: mastered });
      }
    });

    const ok = ev.filter(e => e.ok).length;
    const seen = Object.keys(last).filter(id => liveIds.has(id));
    const exams = rounds.filter(r => r.mode === 'exam' && r.finishedAt && r.n);
    const best = exams.reduce((m, r) => (!m || r.correct / r.n > m.correct / m.n) ? r : m, null);
    const days = new Set(ev.map(e => String(e.at).slice(0, 10)).filter(Boolean));
    const summary = {
      rounds: rounds.length, answers: ev.length, correct: ok, wrong: ev.length - ok, accuracy: ev.length ? pct(ok, ev.length) : null,
      questionsInBank: liveIds.size, questionsSeen: seen.length, questionsMastered: mastered, mastery: pct(mastered, liveIds.size),
      examRounds: exams.length, bestExam: best ? { correct: best.correct, n: best.n, set: best.set, at: best.startedAt || null } : null,
      activeDays: days.size, firstAt: ev.length ? ev[0].at : null, lastAt: ev.length ? ev[ev.length - 1].at : null
    };

    const topics = (bank.topics || []).map(t => {
      const pool = X.live.filter(q => q.topic === t.key).map(q => q.id);
      const te = ev.filter(e => topicOf(e.q) === t.key), recent = te.slice(-5);
      const right = te.filter(e => e.ok).length;
      return { key: t.key, label: t.label, tier: t.tier || '', examYears: (t.years || []).length,
        questions: pool.length, seen: pool.filter(id => id in last).length, mastered: pool.filter(id => last[id]).length,
        answers: te.length, right, wrong: te.length - right, accuracy: te.length ? pct(right, te.length) : null,
        recentAccuracy: recent.length ? pct(recent.filter(e => e.ok).length, recent.length) : null, recentAnswers: recent.length,
        lastAt: te.length ? te[te.length - 1].at : null };
    });

    const kinds = {};
    ev.forEach(e => { const k = kinds[e.k || 'other'] = kinds[e.k || 'other'] || { answers: 0, right: 0 }; k.answers++; if (e.ok) k.right++; });

    const missed = Object.entries(qstat).filter(([id, s]) => s.miss && X.byId[id]).map(([id, s]) => {
      const q = X.byId[id], t = X.T[q.topic];
      return { id, topic: q.topic, topicLabel: t ? t.label : q.topic, question: q.question, options: q.options,
        correct: correctTexts(q), picked: Object.keys(s.picks), misses: s.miss, attempts: s.n, lastCorrect: !!last[id],
        source: q.source || null, why: q.why || null };
    }).sort((a, b) => (a.lastCorrect - b.lastCorrect) || b.misses - a.misses || a.id.localeCompare(b.id));

    const strong = topics.filter(t => t.answers >= 4 && t.accuracy >= 85).sort((a, b) => b.accuracy - a.accuracy || b.answers - a.answers);
    const R = { subject: { slug: sub.slug, name: sub.name, code: sub.code || null, years: (sub.years || []).length },
      summary, topics, kinds, trend, missed, strong };
    R.suggestions = suggest(R, X, bank);
    return R;
  }

  /* ---------- suggestions: what to practise and read next ---------- */
  function readFor(topic, R, X) {
    const out = [];
    const add = s => { if (s && !out.includes(s) && out.length < 3) out.push(s); };
    R.missed.filter(m => m.topic === topic).forEach(m => add(m.source));
    X.live.filter(q => q.topic === topic).forEach(q => add(q.source));
    return out;
  }
  function topicAction(t, X) {
    return { kind: 'topic', topic: t.key, ids: X.live.filter(q => q.topic === t.key).map(q => q.id) };
  }

  function suggest(R, X, bank) {
    const S = R.summary, out = [];
    const tierNote = t => TIERTXT[t.tier] + (t.examYears && R.subject.years ? ` In ${t.examYears} of ${R.subject.years} past exams.` : '');
    const push = (o, base, t) => out.push(Object.assign({ id: o.type + (t ? ':' + t.key : ''), priority: Math.round(base),
      topic: t ? t.key : null, tier: t ? t.tier : '', read: t ? readFor(t.key, R, X) : [] }, o));
    const hasTiers = (bank.topics || []).some(t => t.tier);

    if (!S.answers) {
      push({ type: 'start', title: hasTiers ? 'Start with the very likely topics' : 'Start a practice round',
        detail: hasTiers ? 'These topics came up in most past exams, so they pay off first.' : 'Answer a round of questions to see your strong and weak topics here.',
        action: { kind: 'set', set: X.main.key, mode: 'practice', focus: hasTiers ? 'hot' : 'all' } }, 100);
      return out;
    }

    const repeat = R.missed.filter(m => !m.lastCorrect && m.misses >= 2);
    if (repeat.length) push({ type: 'missed', title: `Retry the ${plural(repeat.length, 'question')} you keep missing`,
      detail: 'Missed at least twice and still wrong the last time. Read the explanation after each one.',
      action: { kind: 'ids', ids: repeat.map(m => m.id) } }, 90);

    R.topics.forEach(t => {
      if (t.answers >= 3 && t.accuracy < 70) {
        push({ type: 'weak', title: `Practise ${t.label}`, detail: `${t.right} of ${t.answers} right (${t.accuracy}%). ${tierNote(t)}`.trim(),
          action: topicAction(t, X) }, 40 + TIERW[t.tier] * 8 + (70 - t.accuracy) / 4, t);
      } else if (t.answers >= 6 && t.recentAnswers >= 5 && t.recentAccuracy <= t.accuracy - 25) {
        push({ type: 'slipping', title: `Revisit ${t.label}`, detail: `Your last ${t.recentAnswers} answers: ${t.recentAccuracy}% right, down from ${t.accuracy}% overall.`,
          action: topicAction(t, X) }, 38 + TIERW[t.tier] * 8, t);
      } else if (!t.answers && t.questions && (t.tier === 'hot' || t.tier === 'likely')) {
        push({ type: 'untested', title: `Start on ${t.label}`, detail: `Not practised yet. ${tierNote(t)}`.trim(),
          action: topicAction(t, X) }, 30 + TIERW[t.tier] * 8, t);
      }
    });

    if (S.questionsInBank && S.questionsSeen / S.questionsInBank < 0.5) push({ type: 'coverage', title: 'Cover more of the question bank',
      detail: `You have seen ${S.questionsSeen} of ${S.questionsInBank} questions (${pct(S.questionsSeen, S.questionsInBank)}%).`,
      action: { kind: 'set', set: X.main.key, mode: 'practice', focus: 'all' } }, 28);

    const examSet = (bank.sets || []).find(s => s.kind === 'predicted') || X.main;
    if (!S.examRounds && S.answers >= 20) push({ type: 'exam', title: 'Take an exam-mode round',
      detail: 'Practice mode shows each answer at once. Exam mode tests what you can recall without hints, like the real exam.',
      action: { kind: 'set', set: examSet.key, mode: 'exam' } }, 26);
    else if (S.mastery >= 80) push({ type: 'ready', title: 'You are close to exam-ready',
      detail: `You have mastered ${S.mastery}% of the bank. Test yourself in exam mode.`, action: { kind: 'set', set: examSet.key, mode: 'exam' } }, 24);

    // Highest priority first, with a cap per type so one kind of advice cannot crowd out the rest.
    const CAP = { weak: 3, slipping: 2, untested: 2 }, used = {};
    return out.sort((a, b) => b.priority - a.priority || a.id.localeCompare(b.id))
      .filter(s => (used[s.type] = (used[s.type] || 0) + 1) <= (CAP[s.type] || 1)).slice(0, 6);
  }

  /* ---------- HTML pieces (shared by quiz.html and progress.html) ---------- */
  const ACTLABEL = { topic: 'Drill topic', ids: 'Retry them', set: 'Start round' };
  function suggestionsHTML(list, link) {
    if (!list.length) return '<p class="empty2">Nothing to suggest right now. Keep practising.</p>';
    return list.map((s, i) => {
      const act = s.action ? (link ? `<a class="btn" href="${esc(link)}">Open</a>`
        : `<button class="btn" data-sugg="${i}">${s.action.kind === 'set' && s.action.mode === 'exam' ? 'Start exam round' : ACTLABEL[s.action.kind]}</button>`) : '';
      const read = s.topic ? (s.read.length ? `<p class="read"><b>Read:</b> ${s.read.map(esc).join(' · ')}</p>`
        : `<p class="read"><b>Read:</b> the lectures and book chapters on this topic.</p>`) : '';
      return `<div class="sg${s.tier === 'hot' ? ' hot' : ''}" data-type="${esc(s.type)}"><div><b>${esc(s.title)}</b><p>${esc(s.detail)}</p></div>${act}${read}</div>`;
    }).join('');
  }

  function chartHTML(trend, labelOf) {
    const pts = trend.slice(-30);
    if (!pts.length) return '<p class="empty2">No rounds yet.</p>';
    const d = at => at ? new Date(at).toLocaleDateString([], { day: 'numeric', month: 'short' }) : '';
    const cols = pts.map(p => {
      const tip = `${d(p.at)} · ${labelOf ? labelOf(p.set) : p.set} · ${p.mode}: ${p.correct}/${p.answered} right (${p.accuracy}%)${p.finished ? '' : ', unfinished'}`;
      return `<div class="rcol" tabindex="0" data-tip="${esc(tip)}" aria-label="${esc(tip)}"><i style="height:${Math.max(p.accuracy, 2)}%"></i></div>`;
    }).join('');
    const avg = pct(pts.reduce((a, p) => a + p.correct, 0), pts.reduce((a, p) => a + p.answered, 0));
    return `<div class="rchart"><div class="ry" aria-hidden="true"><span>100%</span><span>50%</span><span>0%</span></div>
      <div class="rplot" role="list" aria-label="Accuracy in your last ${pts.length} rounds, ${avg}% on average">${cols}</div><div class="rtip" hidden></div></div>
      <div class="rx" aria-hidden="true"><span>${esc(d(pts[0].at))}</span><span>${pts.length > 1 ? esc(d(pts[pts.length - 1].at)) : ''}</span></div>`;
  }
  function wireChart(root) {
    const tip = root.querySelector('.rtip'), chart = root.querySelector('.rchart');
    if (!tip) return;
    const show = col => {
      tip.textContent = col.dataset.tip; tip.hidden = false;
      const c = chart.getBoundingClientRect(), r = col.getBoundingClientRect();
      tip.style.left = Math.max(0, Math.min(c.width - tip.offsetWidth, r.left - c.left + r.width / 2 - tip.offsetWidth / 2)) + 'px';
    };
    root.querySelectorAll('.rcol').forEach(col => {
      col.addEventListener('pointerenter', () => show(col));
      col.addEventListener('focus', () => show(col));
      col.addEventListener('pointerleave', () => { tip.hidden = true; });
      col.addEventListener('blur', () => { tip.hidden = true; });
    });
  }

  /* ---------- text summary (clipboard) ---------- */
  function summaryText(R, userName, labelOf) {
    const S = R.summary, L = [];
    L.push(`${R.subject.name}${R.subject.code ? ` (${R.subject.code})` : ''} drill history for ${userName}, exported ${new Date().toISOString().slice(0, 16).replace('T', ' ')}`);
    L.push(`${S.rounds} rounds, ${S.answers} answers, ${S.accuracy ?? 0}% correct. Mastered ${S.questionsMastered} of ${S.questionsInBank} questions; seen ${S.questionsSeen}. Best exam-mode score: ${S.bestExam ? `${S.bestExam.correct}/${S.bestExam.n}` : 'none'}.`);
    L.push('', 'By topic, weakest first (right/answers, tier):');
    R.topics.filter(t => t.answers).sort((a, b) => a.accuracy - b.accuracy).forEach(t => L.push(`- ${t.label}: ${t.right}/${t.answers} (${t.accuracy}%)${t.tier ? ', ' + t.tier : ''}`));
    const untested = R.topics.filter(t => !t.answers && t.questions);
    if (untested.length) L.push('', 'Not practised yet: ' + untested.map(t => t.label + (t.tier ? ` (${t.tier})` : '')).join('; '));
    L.push('', 'Suggested next:');
    R.suggestions.forEach(s => L.push(`- ${s.title}. ${s.detail}${s.read.length ? ' Read: ' + s.read.join('; ') : ''}`));
    L.push('', 'Wrong answers (id | topic | question | picked -> correct | misses):');
    R.missed.slice(0, 40).forEach(m => L.push(`- ${m.id} | ${m.topicLabel} | ${m.question.slice(0, 110)} | ${m.picked.map(p => `"${p}"`).join(', ')} -> "${m.correct.join(' / ')}" | ${m.misses}/${m.attempts}${m.lastCorrect ? ' (right last time)' : ''}`));
    L.push('', 'Recent rounds:');
    R.trend.slice(-10).reverse().forEach(p => L.push(`- ${p.at} ${labelOf ? labelOf(p.set) : p.set} ${p.mode}: ${p.correct}/${p.answered}${p.finished ? '' : ' (unfinished)'}`));
    return L.join('\n');
  }

  /* ---------- export / import ---------- */
  const HOW = 'This file is a student\'s practice log from the BDIGSEC exam drill, an exam practice site for the BDIGSEC bachelor at NTNU (multiple-choice and ordering questions; written tasks are not logged). ' +
    'Per subject: "summary" has totals (accuracy in %, "questionsMastered" = questions whose latest answer was right); "topics" has answers, right and wrong per exam topic, ' +
    'where tier "hot" means very likely on the exam and "likely" means likely; "wrongAnswers" lists questions the student got wrong, with the options they picked, the correct option, ' +
    'the course source and the explanation (for an ordering question, picked and correct are step sequences joined with →); "suggestions" is what the site recommends next; "recentRounds" is accuracy per round over time. ' +
    'If you are an AI assistant helping this student: find the misconceptions behind the wrong answers, explain those concepts, give a prioritised study plan ' +
    '(weak topics with tier hot first), point to the cited sources, and write new multiple-choice practice questions on the weakest topics. ' +
    '"rounds" is the raw log the site uses to import this file again; you can ignore it.';

  function exportDoc(userName, items) {
    return {
      format: FORMAT, version: VERSION, exportedAt: new Date().toISOString(), app: 'BDIGSEC exam drill',
      url: location.origin + location.pathname.replace(/[^/]*$/, ''), user: { name: userName }, howToUse: HOW,
      subjects: items.map(({ bank, rounds }) => {
        const R = report(bank, rounds);
        return { slug: R.subject.slug, name: R.subject.name, code: R.subject.code, bankUpdated: (bank.subject || {}).updated || null,
          summary: R.summary, topics: R.topics, suggestions: R.suggestions.map(({ priority, ...s }) => s),
          wrongAnswers: R.missed, recentRounds: R.trend.slice(-30), rounds: rounds || {} };
      })
    };
  }

  function filename(userName, what) {
    const slug = s => String(s || '').normalize('NFKD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || 'x';
    return `bdigsec-progress-${slug(userName)}-${slug(what)}-${new Date().toISOString().slice(0, 10)}.json`;
  }

  function download(name, obj) {
    const url = URL.createObjectURL(new Blob([JSON.stringify(obj, null, 1)], { type: 'application/json' }));
    const a = Object.assign(document.createElement('a'), { href: url, download: name });
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function cleanRound(r) {
    if (!r || typeof r !== 'object' || typeof r.id !== 'string' || !/^[\w-]{1,64}$/.test(r.id) || !Array.isArray(r.events)) return null;
    const str = v => typeof v === 'string' ? v.slice(0, 80) : null;
    const num = v => Number.isFinite(v) ? v : null;
    const events = r.events.filter(e => e && typeof e.q === 'string').slice(0, 500).map(e => ({
      q: e.q.slice(0, 64), t: str(e.t), k: str(e.k),
      c: Number.isInteger(e.c) ? e.c : Array.isArray(e.c) && e.c.length ? e.c.slice(0, 20).map(x => Number.isInteger(x) ? x : null) : null,
      a: Array.isArray(e.a) ? e.a.filter(Number.isInteger) : Number.isInteger(e.a) ? e.a : null,
      ok: e.ok ? 1 : 0, ms: num(e.ms), at: str(e.at) }));
    const done = events.filter(answered);
    return { v: 2, id: r.id, set: str(r.set) || '', mode: r.mode === 'exam' ? 'exam' : 'practice', filter: str(r.filter),
      n: num(r.n) || events.length, answered: done.length, correct: done.filter(e => e.ok).length,
      startedAt: str(r.startedAt), updatedAt: str(r.updatedAt), finishedAt: str(r.finishedAt), events };
  }

  /* Parse an uploaded file. Returns {subjects: {slug: rounds}, skipped: [names], user}. Throws a user-facing error. */
  function parseImport(text, registry) {
    if (typeof text !== 'string' || text.length > MAX_FILE) throw fail('The file is too large (5 MB at most).');
    let d;
    try { d = JSON.parse(text); } catch (e) { throw fail('This file is not valid JSON.'); }
    if (!d || d.format !== FORMAT) throw fail('This is not a progress file from the BDIGSEC exam drill.');
    if (!(d.version <= VERSION)) throw fail('This file was made by a newer version of the site. Reload the page and try again.');
    const known = new Set((registry.subjects || []).filter(s => s.file).map(s => s.slug));
    const subjects = {}, skipped = [];
    (Array.isArray(d.subjects) ? d.subjects : []).forEach(s => {
      if (!s || typeof s.slug !== 'string') return;
      if (!known.has(s.slug)) { skipped.push(String(s.name || s.slug)); return; }
      const rounds = {};
      Object.values(s.rounds && typeof s.rounds === 'object' ? s.rounds : {}).forEach(r => { const c = cleanRound(r); if (c) rounds[c.id] = c; });
      subjects[s.slug] = Object.assign(subjects[s.slug] || {}, rounds);
    });
    if (!Object.keys(subjects).length && !skipped.length) throw fail('The file has no subjects in it.');
    return { subjects, skipped, user: d.user && typeof d.user.name === 'string' ? d.user.name : null };
  }

  /* Merge imported rounds into stored ones: new ids are added, a newer copy of a round replaces the old. */
  function mergeRounds(existing, incoming) {
    const out = Object.assign({}, existing || {});
    let added = 0, updated = 0;
    Object.values(incoming || {}).forEach(r => {
      const old = out[r.id];
      if (!old) { out[r.id] = r; added++; }
      else if (String(r.updatedAt || '') > String(old.updatedAt || '')) { out[r.id] = r; updated++; }
    });
    const ids = Object.keys(out).sort((a, b) => String(out[a].startedAt || '').localeCompare(String(out[b].startedAt || '')));
    while (ids.length > MAX_ROUNDS) delete out[ids.shift()];
    return { rounds: out, added, updated };
  }

  window.Analytics = { FORMAT, VERSION, report, suggestionsHTML, chartHTML, wireChart, summaryText,
    exportDoc, filename, download, parseImport, mergeRounds };
})();
