/* Quiz engine — one page for every subject: quiz.html?s=<slug>
 * Generalised from the IIKG3020 exam drill. All subject-specific text lives in
 * data/subjects/<slug>.json (schema in CLAUDE.md); nothing here should name a subject.
 */
(async function () {
'use strict';
const user = Auth.current(); if (!user) return;           // Auth.require() already redirected
const { esc, scoped, loadJSON, shuffled, topbar } = Common;
topbar(user);

const slug = new URLSearchParams(location.search).get('s') || '';
const stop = html => { document.getElementById('loading').innerHTML = html; };
let REG, D;
try { REG = await loadJSON('data/subjects.json'); } catch (e) { return stop(`Could not load the subject list (${esc(e.message)}).`); }
const entry = REG.subjects.find(s => s.slug === slug);
if (!entry) return stop('Unknown subject. <a href="index.html">Back to all subjects</a>');
document.title = entry.name + ' · exam drill';
if (!entry.file) return stop(`<b style="color:var(--ink)">${esc(entry.name)}</b> has no questions yet. <a href="index.html">Back to all subjects</a>`);
try { D = await loadJSON(entry.file); } catch (e) { return stop(`Could not load the questions (${esc(e.message)}).`); }
document.getElementById('loading').hidden = true;
document.getElementById('app').hidden = false;

/* ---------- data ---------- */
const SUB = D.subject, SETS = D.sets, SETBY = {}, T = {}, byId = {};
SETS.forEach(s => SETBY[s.key] = s);
D.topics.forEach(t => T[t.key] = t);
const ALL = D.questions;
ALL.concat(D.retired || []).forEach(q => byId[q.id] = q);
const YEARS = SUB.years || [], RECENT = SUB.recentYears || [];
const EXAM_N = SUB.examSize || 25;
const BANK = SETS.find(s => s.filters) || SETS[0];          // main bank: topic drills and the repeat map use it
const L = 'ABCDEF';

const isOk = (q, c) => c !== undefined && c !== null && (Array.isArray(q.answer) ? q.answer.includes(c) : c === q.answer);
const ansText = q => !Array.isArray(q.answer) ? q.options[q.answer]
  : q.answer.length === q.options.length ? 'any of the options' : q.answer.map(i => q.options[i]).join(' / ');
const tierOf = q => (T[q.topic] || {}).tier || '';
const topicLabel = k => T[k] ? T[k].label : String(k);
const setOf = q => SETBY[q.set] || {};
const kindOf = q => q.kind || setOf(q).kind || 'official';
const groupLabel = q => { const s = setOf(q), g = (s.groups || []).find(g => g.key === q.group); return g ? g.label : q.year ? String(q.year) : (s.short || s.label || q.group || ''); };
const KIND = Object.assign({ official: 'Past exam', kahoot: 'Lecturer quiz', older: 'Confirmed older exam', practice: 'Practice question',
  repeat: 'Predicted: confirmed repeat', variant: 'Predicted: new on recurring topic', new: 'Predicted: new material' }, SUB.kindLabels || {});
const pct = (a, b) => b ? Math.round(a / b * 100) : 0;
const $ = id => document.getElementById(id);

document.title = SUB.name + ' · exam drill';
$('title').textContent = SUB.name;
$('intro').textContent = SUB.intro || '';

/* ---------- settings (per user + subject) ---------- */
const store = scoped(user.id, slug);
const S = Object.assign({ set: SETS[0].key, src: {}, focus: 'all', mode: SETS[0].defaultMode || 'practice', shuffle: true }, store.get('settings', {}));
if (!SETBY[S.set]) S.set = SETS[0].key;
if (typeof S.src !== 'object' || Array.isArray(S.src)) S.src = {};
S.topic = null;
let R = null;

const FOCUS = [['all', 'All questions'], ['likely', 'Very likely + likely'], ['hot', 'Very likely only'], ['reused', 'Reused questions']];
const MODES = [['practice', 'Practice (instant feedback)'], ['exam', `Exam (${EXAM_N} questions, graded at end)`]];
const groupsOn = set => S.src[set.key] || (set.groups || []).map(g => g.key);

function pool() {
  if (S.topic) return ALL.filter(q => q.set === BANK.key && q.topic === S.topic);
  const set = SETBY[S.set];
  let qs = ALL.filter(q => q.set === set.key);
  if (!set.filters) return qs;
  if (set.groups && set.groups.length) { const on = groupsOn(set); qs = qs.filter(q => on.includes(q.group)); }
  return qs.filter(q => {
    const t = tierOf(q);
    if (S.focus === 'hot') return t === 'hot';
    if (S.focus === 'likely') return t === 'hot' || t === 'likely';
    if (S.focus === 'reused') return !!q.twins;
    return true;
  });
}

function renderSetup() {
  const set = SETBY[S.set], anyFilters = SETS.some(s => s.filters);
  $('grp-set').hidden = SETS.length < 2;
  $('set').innerHTML = SETS.map(s => { const n = ALL.filter(q => q.set === s.key).length;
    return `<button class="chip${s.highlight ? ' hotc' : ''}" data-set="${esc(s.key)}" aria-pressed="${S.set === s.key && !S.topic}">${esc(s.label)}${s.filters ? '' : ` (${n})`}</button>`; }).join('');
  const groups = set.groups || [], on = groupsOn(set);
  $('grp-src').hidden = groups.length < 2 || !set.filters || !!S.topic;   // only the main bank has exam-year chips
  $('src').innerHTML = groups.map(g => `<button class="chip" data-src="${esc(g.key)}" aria-pressed="${on.includes(g.key)}">${esc(g.label)}</button>`).join('');
  const hasTwins = ALL.some(q => q.set === set.key && q.twins), hasTiers = D.topics.some(t => t.tier);
  $('grp-focus').hidden = !anyFilters || !hasTiers;
  $('focus').innerHTML = FOCUS.filter(([k]) => k !== 'reused' || hasTwins)
    .map(([k, l]) => `<button class="chip${k === 'hot' || k === 'reused' ? ' hotc' : ''}" data-focus="${k}" aria-pressed="${!S.topic && S.focus === k}">${l}</button>`).join('');
  $('mode').innerHTML = MODES.map(([k, l]) => `<button class="chip" data-mode="${k}" aria-pressed="${S.mode === k}">${l}</button>`).join('');
  $('shuf').setAttribute('aria-pressed', S.shuffle);
  const off = !set.filters || !!S.topic;
  $('grp-src').classList.toggle('off', off);
  $('grp-focus').classList.toggle('off', off);
  $('pinfo').classList.toggle('show', !!set.info && !S.topic);
  $('pinfotext').textContent = set.info || '';
  const mix = set.kind === 'predicted' ? ['repeat', 'variant', 'new'].map(k => [k, ALL.filter(q => q.set === set.key && q.kind === k).length]).filter(([, n]) => n) : [];
  const MIXL = { repeat: ['b-off', 'confirmed repeats'], variant: ['b-var', 'new on recurring topics'], new: ['b-new', 'on not-yet-examined material'] };
  $('pmix').innerHTML = mix.map(([k, n]) => `<span class="badge ${MIXL[k][0]}">${n} ${MIXL[k][1]}</span>`).join('');
  $('pmix').style.display = mix.length ? '' : 'none';
  const n = pool().length, take = S.mode === 'exam' ? Math.min(EXAM_N, n) : n;
  $('poolinfo').textContent = S.topic ? `Topic: ${topicLabel(S.topic)}. ${n} question${n === 1 ? '' : 's'} from ${BANK.label}.`
    : !set.filters ? `${set.label}: ${n} questions${S.shuffle ? ' in shuffled order' : ' in original order'}${S.mode === 'exam' && n > EXAM_N ? `; an exam round draws ${EXAM_N}` : ''}.`
    : `${n} question${n === 1 ? '' : 's'} match these settings` + (S.mode === 'exam' && n > EXAM_N ? `; an exam round draws ${EXAM_N} at random.` : `; this round will have ${take}.`);
  store.set('settings', { set: S.set, src: S.src, focus: S.focus, mode: S.mode, shuffle: S.shuffle });
}

function newRound(ids, mode, label) {
  R = { id: 'r' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6), ids, mode, idx: 0, ans: {}, done: false, perm: {}, shown: {}, ms: {}, at: {},
        set: label || S.set, startedAt: new Date().toISOString(),
        filter: S.topic ? 'topic:' + S.topic : SETBY[S.set].filters ? S.focus + ':' + groupsOn(SETBY[S.set]).join('+') : S.set };
  ids.forEach(id => { const k = byId[id].options.map((_, i) => i); R.perm[id] = S.shuffle ? shuffled(k) : k; });
  $('results').className = 'card results';
  render();
}
function start() {
  let ids = pool().map(q => q.id);
  if (S.shuffle || (S.mode === 'exam' && (SETBY[S.set].filters || S.topic))) ids = shuffled(ids);
  if (S.mode === 'exam') ids = ids.slice(0, EXAM_N);
  newRound(ids, S.mode, S.topic ? 'topic' : S.set);
}

/* ---------- question card ---------- */
function badges(q) {
  const t = T[q.topic] || { years: [], tier: '' }, n = (t.years || []).length, k = kindOf(q), out = [];
  if (k === 'repeat') out.push(`<span class="badge b-off">Confirmed question, reused</span>`);
  if (k === 'variant') out.push(`<span class="badge b-var">New question, recurring topic</span>`);
  if (k === 'new') out.push(`<span class="badge b-new">New material</span>`);
  if (k === 'kahoot') out.push(q.seen ? `<span class="badge b-off">${esc(setOf(q).label)} · also on ${esc(q.seen)}</span>` : `<span class="badge b-new">${esc(setOf(q).label)} · new question</span>`);
  if (k === 'older' && q.conf) out.push(`<span class="badge b-off">Answer confirmed by ${esc(({ kahoot: 'the lecturer’s quiz', official: 'an official key', slide: 'the slides' })[q.conf] || q.conf)}</span>`);
  if (q.badge) out.push(`<span class="badge">${esc(q.badge)}</span>`);
  if (t.tier === 'hot') out.push(`<span class="badge b-hot">Very likely${YEARS.length ? ` · topic in ${n} of ${YEARS.length} exams` : ''}</span>`);
  else if (t.tier === 'likely') out.push(`<span class="badge b-likely">Likely${YEARS.length ? ` · topic in ${n} of ${YEARS.length} exams` : ''}</span>`);
  if (k === 'official' && q.twins) out.push(`<span class="badge b-reuse">Reused question</span>`);
  if (t.flag && SUB.flagLabel) out.push(`<span class="badge b-l13">${esc(SUB.flagLabel)}</span>`);
  return out.join('');
}

function render() {
  const card = $('card');
  if (!R || !R.ids.length) {
    card.className = 'card';
    card.innerHTML = `<div class="empty">No questions match these settings. Select at least one exam, or widen the focus.</div>`;
    renderSide(); return;
  }
  const id = R.ids[R.idx], q = byId[id];
  if (!R.shown[id]) R.shown[id] = Date.now();
  const chosen = R.ans[id];
  const reveal = (R.mode === 'practice' && chosen !== undefined) || R.done;
  card.className = 'card ' + tierOf(q);
  const opts = R.perm[id].map((oi, pos) => {
    let cls = 'opt';
    if (reveal) { if (isOk(q, oi)) cls += ' right'; else if (oi === chosen) cls += ' wrong'; }
    else if (oi === chosen) cls += ' sel';
    return `<button class="${cls}" data-oi="${oi}" ${reveal ? 'disabled' : ''}><span class="k">${L[pos]}</span><span>${esc(q.options[oi])}</span></button>`;
  }).join('');
  let fb = '';
  if (reveal) {
    const ok = isOk(q, chosen);
    const what = kindOf(q) === 'repeat' ? 'The official answer' : (setOf(q).answerLabel || 'The answer');
    const ansStr = !Array.isArray(q.answer) ? `${what} is ${L[R.perm[id].indexOf(q.answer)]}: ${esc(q.options[q.answer])}`
      : q.answer.length === q.options.length ? 'Every option counts as correct'
      : `Correct answers: ${q.answer.map(a => L[R.perm[id].indexOf(a)]).sort().join(', ')}`;
    fb = `<div class="fb show">${chosen === undefined ? '<strong class="no">Not answered.</strong>' : ok ? '<strong class="ok">Correct.</strong>' : '<strong class="no">Wrong.</strong>'} ${ansStr}.`;
    if (q.why) fb += `<p>${esc(q.why)}</p>`;
    const base = q.ref && byId[q.ref] ? byId[q.ref] : q;
    if (base.twins) {
      fb += `<p class="twin"><b>${esc(base.twin || 'Related questions')}</b></p>` + base.twins.map(x => { const z = byId[x];
        return z ? `<p class="twin">${esc(groupLabel(z))}${z.num ? ' Q' + z.num : ''}: ${esc(z.question)} <b>Answer: ${esc(ansText(z))}</b></p>` : ''; }).join('');
    }
    if (q.source) fb += `<p class="src">Source: ${esc(q.source)}</p>`;
    fb += `</div>`;
  }
  const last = R.idx === R.ids.length - 1;
  card.innerHTML = `<div class="cardtop"><span class="qnum">Question ${R.idx + 1} of ${R.ids.length} · ${esc(groupLabel(q))}${q.num ? ' Q' + q.num : ''}</span>${badges(q)}</div>
    <div class="cardbody"><p class="topic">${esc(topicLabel(q.topic))}</p><p class="qtext">${esc(q.question)}</p><div class="opts">${opts}</div>${fb}</div>
    <div class="navrow"><button class="btn" id="prev" ${R.idx === 0 ? 'disabled' : ''}>Previous</button>
    ${R.mode === 'exam' && !R.done ? `<button class="btn" id="submit">Submit exam</button>` : ''}
    <button class="btn pri" id="next">${last ? (R.mode === 'exam' && !R.done ? 'Submit exam' : 'See results') : 'Next'}</button></div>`;
  renderSide();
}

function tally() {
  let ok = 0, answered = 0;
  R.ids.forEach(id => { if (R.ans[id] !== undefined) { answered++; if (isOk(byId[id], R.ans[id])) ok++; } });
  return { ok, answered };
}

function renderSide() {
  const nav = $('nav'), sc = $('score'), bar = $('scorebar'), lab = $('scorelabel');
  if (!R) { nav.innerHTML = ''; return; }
  const showRes = R.mode === 'practice' || R.done;
  nav.innerHTML = R.ids.map((id, i) => {
    const a = R.ans[id]; let c = 'cell ' + tierOf(byId[id]);
    if (i === R.idx) c += ' cur';
    if (a !== undefined) c += showRes ? (isOk(byId[id], a) ? ' ok' : ' no') : ' ans';
    return `<button class="${c}" data-go="${i}" aria-label="Question ${i + 1}">${i + 1}</button>`;
  }).join('');
  const { ok, answered } = tally();
  if (showRes) {
    lab.textContent = R.done && R.mode === 'exam' ? 'Exam score' : 'Correct so far';
    const den = R.done ? R.ids.length : answered;
    sc.innerHTML = `${ok}<small> / ${den}</small>`;
    bar.style.width = (den ? ok / den * 100 : 0) + '%';
  } else {
    lab.textContent = 'Answered';
    sc.innerHTML = `${answered}<small> / ${R.ids.length}</small>`;
    bar.style.width = (R.ids.length ? answered / R.ids.length * 100 : 0) + '%';
  }
}

function finish() {
  R.done = true;
  const { ok } = tally(), n = R.ids.length;
  const part = f => { const ids = R.ids.filter(f); const k = ids.filter(id => isOk(byId[id], R.ans[id])).length; return ids.length ? `${k} / ${ids.length}` : '–'; };
  const wrong = R.ids.map((id, i) => [id, i]).filter(([id]) => !isOk(byId[id], R.ans[id]));
  const pred = (SETBY[R.set] || {}).kind === 'predicted';
  const split = pred
    ? `<div><b>${part(id => byId[id].kind === 'repeat')}</b><span>Confirmed repeats</span></div><div><b>${part(id => byId[id].kind === 'variant')}</b><span>New on recurring topics</span></div><div><b>${part(id => byId[id].kind === 'new')}</b><span>New material</span></div>`
    : `<div><b>${part(id => tierOf(byId[id]) === 'hot')}</b><span>Very likely topics</span></div><div><b>${part(id => tierOf(byId[id]) === 'likely')}</b><span>Likely topics</span></div><div><b>${part(id => !tierOf(byId[id]))}</b><span>Other topics</span></div>`;
  const el = $('results');
  el.className = 'card results show';
  el.innerHTML = `<div class="cardbody"><p class="topic">Round finished and saved to your history</p><p class="qtext" style="margin-bottom:4px">${ok} of ${n} correct (${pct(ok, n)}%)</p>
    <div class="split">${split}</div>
    ${wrong.length ? `<ul class="rlist">${wrong.map(([id, i]) => `<li><button data-go="${i}">Q${i + 1} · ${esc(byId[id].question)}</button></li>`).join('')}</ul>` : '<p>No mistakes in this round.</p>'}
    <div class="navrow" style="padding:16px 0 0;justify-content:flex-start">${wrong.length ? `<button class="btn pri" id="retry">Retry the ${wrong.length} missed</button>` : ''}<button class="btn" id="again">New round</button></div></div>`;
  logRound();
  render();
  el.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

function retryMissed() {
  const ids = R.ids.filter(id => !isOk(byId[id], R.ans[id]));
  newRound(S.shuffle ? shuffled(ids) : ids, 'practice', R.set.replace(/-retry$/, '') + '-retry');
  $('card').scrollIntoView({ behavior: 'smooth', block: 'start' });
}

function answer(oi) {
  const id = R.ids[R.idx];
  if (R.done || (R.mode === 'practice' && R.ans[id] !== undefined)) return;
  R.ans[id] = oi;
  R.ms[id] = Date.now() - (R.shown[id] || Date.now());
  R.at[id] = new Date().toISOString();
  logRound();
  render();
}
function go(i) { if (!R) return; R.idx = Math.max(0, Math.min(R.ids.length - 1, i)); render(); }
function next() {
  if (!R || !R.ids.length) return;
  if (R.idx < R.ids.length - 1) return go(R.idx + 1);
  if (!R.done && R.mode === 'exam') { const left = R.ids.length - tally().answered; if (left && !$('submit').dataset.confirm) { $('next').textContent = `${left} unanswered. Submit anyway?`; $('submit').dataset.confirm = '1'; return; } }
  if (!R.done) finish();
}

/* ---------- history log (localStorage, per user + subject) ----------
 * Round document: {v,id,set,mode,filter,n,answered,correct,startedAt,updatedAt,finishedAt,events:[{q,t,k,c,a,ok,ms,at}]}
 * Analysed by assets/js/analytics.js (Progress tab, progress.html, JSON export). */
const LOG = { rounds: store.get('rounds', {}) };
function roundDoc() {
  const { ok, answered } = tally();
  return { v: 1, id: R.id, set: R.set, mode: R.mode, filter: R.filter, n: R.ids.length, answered, correct: ok,
    startedAt: R.startedAt, updatedAt: new Date().toISOString(), finishedAt: R.done ? new Date().toISOString() : null,
    events: R.ids.filter(id => R.ans[id] !== undefined || R.done).map(id => {
      const q = byId[id];
      return { q: id, t: q.topic, k: kindOf(q), c: R.ans[id] === undefined ? null : R.ans[id], a: q.answer, ok: isOk(q, R.ans[id]) ? 1 : 0, ms: R.ms[id] || null, at: R.at[id] || null };
    }) };
}
function logRound() {
  if (!R) return;
  const doc = roundDoc();
  LOG.rounds[doc.id] = doc;
  const ids = Object.keys(LOG.rounds).sort((a, b) => (LOG.rounds[a].startedAt || '').localeCompare(LOG.rounds[b].startedAt || ''));
  while (ids.length > 300) delete LOG.rounds[ids.shift()];
  store.set('rounds', LOG.rounds);
  if (!$('view-history').hidden) renderHistory();
}

const roundLabel = s => s === 'topic' ? 'Topic drill' : s === 'weak-topics' ? 'Weakest topics' : s === 'missed' ? 'Questions you keep missing'
  : /-retry$/.test(s) ? roundLabel(s.replace(/-retry$/, '')) + ' (retry)' : (SETBY[s] ? SETBY[s].label : String(s));
let SUGG = [];

function renderHistory() {
  const A = Analytics.report(D, LOG.rounds), s = A.summary;
  const meter = p => `<div class="meter"><i class="${p < 60 ? 'lo' : p < 80 ? 'mid' : ''}" style="width:${p}%"></i></div>`;
  const split = t => `<div class="split2" role="img" aria-label="${t.right} right, ${t.wrong} wrong">${t.right ? `<i class="r" style="flex:${t.right}"></i>` : ''}${t.wrong ? `<i class="w" style="flex:${t.wrong}"></i>` : ''}</div>`;
  const tierBadge = t => t.tier === 'hot' ? ' <span class="badge b-hot">Very likely</span>' : t.tier === 'likely' ? ' <span class="badge b-likely">Likely</span>' : '';
  $('hstatus').textContent = `Saved in this browser for ${user.name}. Nothing is sent anywhere. Download your progress as JSON to move it to another device or to give it to an AI assistant for a study plan.`;
  $('hstats').innerHTML = [[s.rounds, 'rounds'], [s.answers, 'answers logged'], [s.answers ? s.accuracy + '%' : '–', 'correct overall'],
    [`${s.questionsMastered} / ${s.questionsInBank}`, 'questions mastered'], [`${s.questionsSeen} / ${s.questionsInBank}`, 'questions seen'],
    [s.bestExam ? `${s.bestExam.correct} / ${s.bestExam.n}` : '–', 'best exam-mode score']].map(([b, l]) => `<div><b>${esc(b)}</b><span>${l}</span></div>`).join('');

  SUGG = A.suggestions;
  $('hsugg').innerHTML = Analytics.suggestionsHTML(SUGG);
  $('hchart').innerHTML = Analytics.chartHTML(A.trend, roundLabel);
  Analytics.wireChart($('hchart'));

  const done = A.topics.filter(t => t.answers).sort((a, b) => a.accuracy - b.accuracy || b.answers - a.answers);
  const todo = A.topics.filter(t => !t.answers && t.questions);
  const trow = t => `<div class="trow tw" data-topic-row="${esc(t.key)}"><span>${esc(t.label)}${tierBadge(t)}<span class="tsub">Mastered ${t.mastered} of ${t.questions} question${t.questions === 1 ? '' : 's'}</span></span>
      <span class="num"><span class="okc">${t.right} right</span><br><span class="noc">${t.wrong} wrong</span></span>${split(t)}</div>`;
  $('htopics').innerHTML = done.length
    ? done.slice(0, 10).map(trow).join('')
      + (done.length > 10 ? `<details class="more"><summary>Show all ${done.length} practised topics</summary>${done.slice(10).map(trow).join('')}</details>` : '')
      + (todo.length ? `<p class="note">Not practised yet: ${todo.map(t => esc(t.label)).join(', ')}.</p>` : '')
    : '<p class="empty2">No answers yet. Finish a few questions in the Quiz tab.</p>';
  $('hstrong').innerHTML = A.strong.length ? A.strong.slice(0, 6).map(t => `<div class="trow"><span>${esc(t.label)}</span><span class="num">${t.right}/${t.answers} · ${t.accuracy}%</span>${meter(t.accuracy)}</div>`).join('')
    : '<p class="empty2">A topic shows here once you get at least 85% right over 4 or more answers.</p>';
  $('hkinds').innerHTML = Object.keys(KIND).filter(k => A.kinds[k]).map(k => { const v = A.kinds[k], p = pct(v.right, v.answers);
    return `<div class="trow"><span>${esc(KIND[k])}</span><span class="num">${v.right}/${v.answers} · ${p}%</span>${meter(p)}</div>`; }).join('') || '<p class="empty2">Nothing yet.</p>';
  const keep = A.missed.filter(m => m.misses >= 2);
  $('hmissed').innerHTML = keep.length ? `<ul class="rlist">${keep.slice(0, 10).map(m => `<li>${esc(m.question)} <span style="color:var(--bad)">· missed ${m.misses}×</span>${m.lastCorrect ? ' <span style="color:var(--good)">· right last time</span>' : ''}<span class="tsub">Answer: ${esc(m.correct.join(' / '))}</span></li>`).join('')}</ul>`
    : '<p class="empty2">No question missed twice yet.</p>';
  const rounds = Object.values(LOG.rounds).filter(r => r && Array.isArray(r.events)).sort((a, b) => (b.startedAt || '').localeCompare(a.startedAt || ''));
  $('hrounds').innerHTML = rounds.length ? rounds.slice(0, 8).map(r => `<div class="trow"><span>${esc(new Date(r.startedAt).toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' }))} · ${esc(roundLabel(r.set))} · ${esc(r.mode)}${r.finishedAt ? '' : ' (unfinished)'}</span><span class="num">${esc(r.correct)}/${esc(r.answered)}</span>${meter(r.answered ? pct(r.correct, r.answered) : 0)}</div>`).join('') : '<p class="empty2">No rounds yet.</p>';
}
function summaryText() { return Analytics.summaryText(Analytics.report(D, LOG.rounds), user.name, roundLabel); }
function downloadJSON() {
  Analytics.download(Analytics.filename(user.name, SUB.name), Analytics.exportDoc(user.name, [{ bank: D, rounds: LOG.rounds }]));
  $('copied').textContent = 'Downloaded. Upload it on another device under My progress, or attach it in a chat with an AI assistant.';
}
function clearLog() { LOG.rounds = {}; store.set('rounds', {}); renderHistory(); }
function drillWeak() {
  const A = Analytics.report(D, LOG.rounds);
  const done = A.topics.filter(t => t.answers).sort((a, b) => a.accuracy - b.accuracy || b.answers - a.answers);
  const weak = done.filter(t => t.answers >= 2 && t.accuracy < 100).slice(0, 3).map(t => t.key);
  const keys = weak.length ? weak : done.slice(0, 3).map(t => t.key);
  if (!keys.length) { $('copied').textContent = 'Answer some questions first.'; return; }
  const ids = ALL.filter(q => !q.ref && keys.includes(q.topic)).map(q => q.id);   // skip predicted repeats (duplicates of bank questions)
  location.hash = 'quiz';
  newRound(shuffled(ids), 'practice', 'weak-topics');
  $('poolinfo').textContent = `Drilling your weakest topics: ${keys.map(topicLabel).join(', ')} (${ids.length} questions).`;
}
/* Run a suggestion's action from the Progress tab. */
function runSuggestion(sg) {
  const a = sg && sg.action; if (!a) return;
  const inBank = a.kind === 'topic' && ALL.some(q => q.set === BANK.key && q.topic === a.topic);
  if (inBank) { S.topic = a.topic; S.mode = 'practice'; renderSetup(); start(); }
  else if (a.kind === 'topic' || a.kind === 'ids') {
    const ids = (a.ids || []).filter(id => byId[id] && !byId[id].retired);
    if (!ids.length) return;
    S.topic = null; renderSetup();
    newRound(S.shuffle ? shuffled(ids) : ids, 'practice', a.kind === 'ids' ? 'missed' : 'topic');
    $('poolinfo').textContent = a.kind === 'ids' ? `Retrying ${ids.length} question${ids.length === 1 ? '' : 's'} you keep missing.` : `Topic: ${topicLabel(a.topic)}. ${ids.length} questions.`;
  } else if (a.kind === 'set' && SETBY[a.set]) {
    S.set = a.set; S.topic = null;
    if (a.mode) S.mode = a.mode;
    if (a.focus) S.focus = a.focus;
    renderSetup(); start();
  } else return;
  location.hash = 'quiz';
}

/* ---------- repeat map ---------- */
const MAP_ON = YEARS.length > 0 && D.topics.some(t => (t.years || []).length);
function renderMap() {
  if (!MAP_ON) return;
  const bank = ALL.filter(q => q.set === BANK.key);
  const count = k => bank.filter(q => q.topic === k).length;
  const topics = D.topics.filter(t => (t.years || []).length);
  const hot = topics.filter(t => t.tier === 'hot'), likely = topics.filter(t => t.tier === 'likely');
  const qHot = bank.filter(q => tierOf(q) === 'hot').length, qLikely = bank.filter(q => tierOf(q) === 'likely').length;
  const reused = bank.filter(q => q.twins).length;
  const showFlag = !!SUB.flagShort && topics.some(t => t.flag);
  $('maptitle').textContent = SUB.mapTitle || 'Which topics keep coming back';
  $('mapfinding').textContent = `${hot.length} topics are rated very likely and cover ${qHot} of the ${bank.length} questions in ${BANK.label}. ${likely.length} more topics are rated likely and cover another ${qLikely}.` + (reused ? ` ${reused} questions were reused almost word for word between exams.` : '');
  $('mapstats').innerHTML = [[qHot, 'questions on very likely topics'], [qLikely, 'on likely topics'], [reused, 'reused questions']].map(([b, s]) => `<div><b>${b}</b><span>${s}</span></div>`).join('');
  const head = `<thead><tr><th class="tl">Topic</th>${YEARS.map(y => `<th>${y}</th>`).join('')}${showFlag ? `<th>${esc(SUB.flagShort)}</th>` : ''}<th>Questions</th><th></th></tr></thead>`;
  const rows = topics.map(t => `<tr class="${t.tier || ''}"><td class="tl">${t.tier === 'hot' ? '<span class="badge b-hot" style="margin-right:6px">Very likely</span>' : t.tier === 'likely' ? '<span class="badge b-likely" style="margin-right:6px">Likely</span>' : ''}${esc(t.label)}</td>${YEARS.map(y => `<td class="yr"><span class="dot ${t.years.includes(y) ? (RECENT.includes(y) ? 'on rec' : 'on') : ''}" title="${y}"></span></td>`).join('')}${showFlag ? `<td class="yr">${t.flag ? `<span class="dot l13" title="${esc(SUB.flagLabel || '')}"></span>` : ''}</td>` : ''}<td>${count(t.key)}</td><td>${count(t.key) ? `<button class="drill" data-topic="${esc(t.key)}">Drill</button>` : ''}</td></tr>`).join('');
  $('maptable').innerHTML = head + `<tbody>${rows}</tbody>`;
  $('mapnote').textContent = SUB.mapNote || '';
}

/* ---------- routing + events ---------- */
const VIEWS = MAP_ON ? ['quiz', 'repeats', 'history'] : ['quiz', 'history'];
if (!MAP_ON) { $('tab-repeats').hidden = true; }
function showView(v) {
  ['quiz', 'repeats', 'history'].forEach(x => { $('view-' + x).hidden = x !== v; $('tab-' + x).setAttribute('aria-selected', x === v); });
  if (v === 'history') renderHistory();
}

document.addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b || b.id === 'logout') return;
  if (b.dataset.set) { S.set = b.dataset.set; S.topic = null; S.mode = SETBY[S.set].defaultMode || S.mode; renderSetup(); return; }
  if (b.dataset.src) { const set = SETBY[S.set], on = groupsOn(set), g = b.dataset.src; S.src[set.key] = on.includes(g) ? on.filter(x => x !== g) : [...on, g]; renderSetup(); return; }
  if (b.dataset.focus) { S.focus = b.dataset.focus; S.topic = null; renderSetup(); return; }
  if (b.dataset.mode) { S.mode = b.dataset.mode; renderSetup(); return; }
  if (b.dataset.topic) { S.topic = b.dataset.topic; S.mode = 'practice'; renderSetup(); start(); location.hash = 'quiz'; return; }
  if (b.dataset.go !== undefined) { go(+b.dataset.go); $('card').scrollIntoView({ behavior: 'smooth', block: 'nearest' }); return; }
  if (b.dataset.oi !== undefined) { answer(+b.dataset.oi); return; }
  if (b.dataset.sugg !== undefined) { runSuggestion(SUGG[+b.dataset.sugg]); return; }
  switch (b.id) {
    case 'shuf': S.shuffle = !S.shuffle; renderSetup(); break;
    case 'start': start(); break;
    case 'prev': go(R.idx - 1); break;
    case 'next': next(); break;
    case 'submit': if (b.dataset.confirm) finish(); else { const left = R.ids.length - tally().answered; if (left) { b.textContent = `${left} unanswered. Click again to submit`; b.dataset.confirm = '1'; } else finish(); } break;
    case 'retry': retryMissed(); break;
    case 'again': start(); $('card').scrollIntoView({ behavior: 'smooth', block: 'start' }); break;
    case 'tab-quiz': location.hash = 'quiz'; break;
    case 'tab-repeats': location.hash = 'repeats'; break;
    case 'tab-history': location.hash = 'history'; break;
    case 'drillweak': drillWeak(); break;
    case 'dljson': downloadJSON(); break;
    case 'copylog': {
      const txt = summaryText(), dump = $('dump'), note = $('copied');
      dump.value = txt; dump.classList.add('show');
      const manual = () => { dump.select(); note.textContent = 'Select the text below and copy it.'; };
      try { navigator.clipboard.writeText(txt).then(() => { note.textContent = 'Copied. Paste it into the chat with Claude.'; }, manual); } catch (err) { manual(); }
      break;
    }
    case 'clearlog':
      if (b.dataset.confirm) { delete b.dataset.confirm; b.textContent = 'Clear history'; clearLog(); $('copied').textContent = 'History cleared.'; }
      else { b.dataset.confirm = '1'; b.textContent = 'Click again to delete all history for this subject'; }
      break;
  }
});
document.addEventListener('keydown', e => {
  if (!R || $('view-quiz').hidden || e.target.closest('input,textarea') || e.metaKey || e.ctrlKey || e.altKey) return;
  const k = e.key.toUpperCase(), map = { '1': 0, '2': 1, '3': 2, '4': 3, '5': 4, '6': 5, A: 0, B: 1, C: 2, D: 3, E: 4, F: 5 };
  if (k in map && R.ids.length) { const p = R.perm[R.ids[R.idx]]; if (map[k] < p.length) { answer(p[map[k]]); e.preventDefault(); } }
  else if (e.key === 'ArrowRight' || e.key === 'Enter') { if (e.target.closest('button') && e.key === 'Enter') return; next(); e.preventDefault(); }
  else if (e.key === 'ArrowLeft') { go(R.idx - 1); e.preventDefault(); }
});
const route = () => { const h = location.hash.slice(1); showView(VIEWS.includes(h) ? h : 'quiz'); };
window.addEventListener('hashchange', route);

renderSetup();
renderMap();
start();
route();
})();
