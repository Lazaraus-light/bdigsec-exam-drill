/* My progress — progress.html: every subject's progress, suggestions, and JSON download/upload. */
(async function () {
'use strict';
const user = Auth.current(); if (!user) return;           // Auth.require() already redirected
const { esc, scoped, loadJSON, topbar } = Common;
const $ = id => document.getElementById(id);
topbar(user);
$('pme').textContent = user.name;

let REG;
const BANKS = {};
try { REG = await loadJSON('data/subjects.json'); }
catch (e) { $('psubjects').innerHTML = `<p class="err">Could not load the subject list (${esc(e.message)}).</p>`; return; }
const READY = REG.subjects.filter(s => s.file);
const roundsOf = slug => scoped(user.id, slug).get('rounds', {});
const hasRounds = slug => Object.keys(roundsOf(slug)).length > 0;

async function bank(s) {
  if (!BANKS[s.slug]) BANKS[s.slug] = await loadJSON(s.file);
  return BANKS[s.slug];
}

async function render() {
  const started = READY.filter(s => hasRounds(s.slug));
  const reports = [];
  for (const s of started) {
    try { reports.push({ s, R: Analytics.report(await bank(s), roundsOf(s.slug)) }); }
    catch (e) { reports.push({ s, err: e.message }); }
  }
  const ok = reports.filter(r => r.R);
  const sum = k => ok.reduce((a, r) => a + (r.R.summary[k] || 0), 0);
  const answers = sum('answers'), correct = sum('correct'), inBank = sum('questionsInBank'), mastered = sum('questionsMastered');
  $('pstats').innerHTML = [[`${started.length} / ${READY.length}`, 'subjects started'], [answers, 'answers logged'],
    [answers ? Math.round(correct / answers * 100) + '%' : '–', 'correct overall'], [inBank ? `${mastered} / ${inBank}` : '–', 'questions mastered in started subjects']]
    .map(([b, l]) => `<div><b>${esc(b)}</b><span>${l}</span></div>`).join('');

  const meter = p => `<div class="meter" role="img" aria-label="${p}%"><i class="${p < 60 ? 'lo' : p < 80 ? 'mid' : ''}" style="width:${p}%"></i></div>`;
  $('psubjects').innerHTML = reports.length ? reports.map(({ s, R, err }) => {
    const link = `quiz.html?s=${encodeURIComponent(s.slug)}`;
    if (err) return `<div class="pcard" data-slug="${esc(s.slug)}"><h3>${esc(s.name)}</h3><p class="err">Could not load this subject (${esc(err)}).</p></div>`;
    const S = R.summary, weak = R.topics.filter(t => t.answers).sort((a, b) => a.accuracy - b.accuracy).slice(0, 3);
    return `<div class="pcard" data-slug="${esc(s.slug)}">
      <h3>${esc(s.name)}</h3>
      <div class="pline">${S.answers} answers · ${S.accuracy}% correct · ${S.rounds} round${S.rounds === 1 ? '' : 's'}${S.bestExam ? ` · best exam ${S.bestExam.correct}/${S.bestExam.n}` : ''}</div>
      <div><div class="pline" style="margin-bottom:4px">Mastered ${S.questionsMastered} of ${S.questionsInBank} questions (${S.mastery}%)</div>${meter(S.mastery)}</div>
      ${weak.length ? `<div class="pline">Weakest: ${weak.map(t => `${esc(t.label)} (${t.accuracy}%)`).join(', ')}</div>` : ''}
      <div><div class="pline" style="margin-bottom:6px">Suggested next</div><div class="sugg">${Analytics.suggestionsHTML(R.suggestions.slice(0, 2), link + '#history')}</div></div>
      <div class="nav"><a class="btn pri" href="${link}">Practise</a><a class="btn" href="${link}#history">Full progress</a><button class="btn" data-dl="${esc(s.slug)}">Download JSON</button></div>
    </div>`;
  }).join('') : '<p class="empty2">No answers yet. Pick a subject on the front page and finish a few questions, or upload a progress file below.</p>';
  const notYet = READY.filter(s => !hasRounds(s.slug));
  $('pnot').textContent = notYet.length && started.length ? `Not started yet: ${notYet.map(s => s.name).join(', ')}.` : '';
  $('dlall').disabled = !started.length;
}

async function download(subjects, what) {
  const items = [];
  for (const s of subjects) items.push({ bank: await bank(s), rounds: roundsOf(s.slug) });
  Analytics.download(Analytics.filename(user.name, what), Analytics.exportDoc(user.name, items));
  $('pmsg').textContent = 'Downloaded.';
}

async function upload(file) {
  $('perr').textContent = ''; $('pmsg').textContent = '';
  try {
    if (file.size > 5 * 1024 * 1024) throw Object.assign(new Error('The file is too large (5 MB at most).'), { user: true });
    const parsed = Analytics.parseImport(await file.text(), REG);
    let added = 0, updated = 0, subjects = 0;
    Object.entries(parsed.subjects).forEach(([slug, rounds]) => {
      const store = scoped(user.id, slug), m = Analytics.mergeRounds(store.get('rounds', {}), rounds);
      if (m.added || m.updated) { store.set('rounds', m.rounds); subjects++; }
      added += m.added; updated += m.updated;
    });
    const parts = [`Imported ${added} new round${added === 1 ? '' : 's'}${updated ? ` and updated ${updated}` : ''} in ${subjects} subject${subjects === 1 ? '' : 's'}.`];
    if (!added && !updated) parts[0] = 'Nothing new: every round in the file is already here.';
    if (parsed.skipped.length) parts.push(`Skipped subjects this site does not have: ${parsed.skipped.join(', ')}.`);
    if (parsed.user && parsed.user.toLocaleLowerCase('nb') !== user.name.toLocaleLowerCase('nb')) parts.push(`The file was made by ${parsed.user}; its rounds are now in ${user.name}'s profile.`);
    $('pmsg').textContent = parts.join(' ');
    await render();
  } catch (e) {
    $('perr').textContent = e.user ? e.message : 'Could not read the file: ' + e.message;
  }
}

document.addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) return;
  if (b.dataset.dl) { const s = READY.find(x => x.slug === b.dataset.dl); if (s) download([s], s.name); return; }
  if (b.id === 'dlall') download(READY.filter(s => hasRounds(s.slug)), 'all-subjects');
  if (b.id === 'upbtn') $('upfile').click();
});
$('upfile').addEventListener('change', e => { const f = e.target.files[0]; if (f) upload(f); e.target.value = ''; });

await render();
})();
