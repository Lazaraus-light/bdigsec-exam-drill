/* Simple login for a static GitHub Pages site.
 *
 * READ THIS BEFORE CHANGING: GitHub Pages serves every file in the repo to anyone.
 * This login is a per-browser *profile* system: it separates answer histories between
 * people sharing a browser and greets the student by name. It is NOT access control —
 * anyone can open data/subjects/*.json directly. See CLAUDE.md → "Login" for how to swap
 * in a real backend (the rest of the site only talks to window.Auth below).
 *
 * Storage (localStorage, prefix "bdigsec."):
 *   profiles = { <uid>: { name, salt, pin: sha256(salt:pin), createdAt } }
 *   session  = { uid, at }
 */
(function () {
  'use strict';
  const NS = 'bdigsec.';
  const ls = {
    get(k, d) { try { const v = localStorage.getItem(NS + k); return v ? JSON.parse(v) : d; } catch (e) { return d; } },
    set(k, v) { try { localStorage.setItem(NS + k, JSON.stringify(v)); } catch (e) {} },
    del(k) { try { localStorage.removeItem(NS + k); } catch (e) {} }
  };
  const norm = n => String(n || '').trim().replace(/\s+/g, ' ');
  const fold = n => norm(n).toLocaleLowerCase('nb');
  const rid = () => Math.random().toString(36).slice(2, 10) + Date.now().toString(36);
  const fail = msg => Object.assign(new Error(msg), { user: true });

  async function hash(salt, pin) {
    if (!(window.crypto && crypto.subtle)) throw fail('This page must be opened over https:// or http://localhost for the login to work.');
    const buf = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(salt + ':' + pin));
    return Array.from(new Uint8Array(buf), b => b.toString(16).padStart(2, '0')).join('');
  }

  /* Adapter contract — any replacement must implement these four methods. */
  const LocalProfiles = {
    current() {
      const s = ls.get('session', null); if (!s) return null;
      const p = ls.get('profiles', {})[s.uid];
      return p ? { id: s.uid, name: p.name } : null;
    },
    profiles() {
      return Object.entries(ls.get('profiles', {})).map(([id, p]) => ({ id, name: p.name }))
        .sort((a, b) => a.name.localeCompare(b.name, 'nb'));
    },
    async login(name, pin) {
      name = norm(name); pin = String(pin || '').trim();
      if (name.length < 2 || name.length > 32) throw fail('Use a name of 2–32 characters.');
      if (!/^\d{4,8}$/.test(pin)) throw fail('The PIN must be 4–8 digits.');
      const profiles = ls.get('profiles', {});
      let id = Object.keys(profiles).find(k => fold(profiles[k].name) === fold(name));
      let created = false;
      if (id) {
        if (await hash(profiles[id].salt, pin) !== profiles[id].pin) throw fail('Wrong PIN for this profile.');
      } else {
        id = 'u' + rid(); const salt = rid();
        profiles[id] = { name, salt, pin: await hash(salt, pin), createdAt: new Date().toISOString() };
        ls.set('profiles', profiles); created = true;
      }
      ls.set('session', { uid: id, at: new Date().toISOString() });
      return { id, name: profiles[id].name, created };
    },
    logout() { ls.del('session'); }
  };

  const Auth = {
    adapter: LocalProfiles,
    current: () => Auth.adapter.current(),
    profiles: () => Auth.adapter.profiles(),
    login: (n, p) => Auth.adapter.login(n, p),
    logout() { Auth.adapter.logout(); location.href = 'index.html'; },
    /* Call at the top of every protected page. Redirects to the front page if nobody is logged in. */
    require() {
      const u = Auth.current();
      if (!u) {
        const here = location.pathname.split('/').pop() + location.search + location.hash;
        location.replace('index.html?next=' + encodeURIComponent(here));
      }
      return u;
    },
    /* Only follow redirects back to our own pages. */
    safeNext(raw) { return raw && /^(quiz|progress)\.html(\?[\w=&%.-]*)?(#[\w-]*)?$/.test(raw) ? raw : null; }
  };
  window.Auth = Auth;
})();
