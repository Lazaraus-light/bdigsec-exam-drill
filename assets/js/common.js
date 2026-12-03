/* Shared helpers for every page. No dependencies, no build step. */
(function () {
  'use strict';
  const NS = 'bdigsec.';
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  /* Per-user, per-subject storage: bdigsec.u.<uid>.<slug>.<key> */
  function scoped(uid, slug) {
    const p = `${NS}u.${uid}.${slug}.`;
    return {
      get(k, d) { try { const v = localStorage.getItem(p + k); return v ? JSON.parse(v) : d; } catch (e) { return d; } },
      set(k, v) { try { localStorage.setItem(p + k, JSON.stringify(v)); } catch (e) {} },
      del(k) { try { localStorage.removeItem(p + k); } catch (e) {} }
    };
  }

  async function loadJSON(url) {
    const r = await fetch(url, { cache: 'no-cache' });
    if (!r.ok) throw new Error(`${url}: HTTP ${r.status}`);
    return r.json();
  }

  function shuffled(a) {
    a = a.slice();
    for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; }
    return a;
  }

  /* Accuracy summary across all logged rounds for one user + subject (used on the front page). */
  function progress(uid, slug) {
    const rounds = Object.values(scoped(uid, slug).get('rounds', {}));
    let n = 0, ok = 0;
    rounds.forEach(r => (r.events || []).forEach(e => { if (e && e.c !== null && e.c !== undefined) { n++; ok += e.ok ? 1 : 0; } }));
    return { rounds: rounds.length, answers: n, correct: ok };
  }

  function topbar(user, extra) {
    const el = document.getElementById('topbar'); if (!el) return;
    el.innerHTML = `<a class="brand" href="index.html">BDIGSEC <span>exam drill</span></a>
      ${user ? `<div class="who">${extra || ''}<a class="linkbtn" href="progress.html" id="myprogress">My progress</a><span>Logged in as <b style="color:var(--ink)">${esc(user.name)}</b></span><button class="linkbtn" id="logout">Log out</button></div>` : ''}`;
    const lo = document.getElementById('logout');
    if (lo) lo.addEventListener('click', () => window.Auth.logout());
  }

  window.Common = { esc, scoped, loadJSON, shuffled, progress, topbar };
})();
