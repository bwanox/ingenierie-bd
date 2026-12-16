/**
 * Akari platform widgets: section hub stats, quiz history + weak topics,
 * fiches search/filter, QCM mastery. All guarded — each widget only runs
 * when its elements exist. Data: localStorage akari-progress / akari-results / akari-qcm-srs.
 */
(function () {
  'use strict';
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.from((r || document).querySelectorAll(s)); };
  var store = {
    get: function (k, d) { try { var v = JSON.parse(localStorage.getItem(k)); return v == null ? d : v; } catch (e) { return d; } },
    set: function (k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* storage unavailable */ } }
  };
  var DATA = window.AKARI_QUIZ || { chapters: [], questions: {} };
  var CHAP_FILES = DATA.chapters.map(function (c) { return c.file; });

  /* ---- Chapter progress: counts + per-module bars ---- */
  function renderProgress() {
    /* main.js injects a progress widget counting .sidebar .nav-link targets (on
       DOMContentLoaded, after this deferred script) — hide it on sections whose
       sidebar has no chapter links (would show 0/0). Registered after main.js,
       so this DOMContentLoaded handler runs second. */
    var hideEmptyWidget = function () {
      if (document.querySelectorAll('.sidebar .nav-link').length) return;
      var w = document.querySelector('.progress-widget');
      if (w) w.style.display = 'none';
    };
    hideEmptyWidget();
    document.addEventListener('DOMContentLoaded', hideEmptyWidget);
    var done = store.get('akari-progress', {});
    var n = CHAP_FILES.filter(function (f) { return done[f]; }).length;
    $$('[data-done-count]').forEach(function (el) { el.textContent = n + ' / ' + CHAP_FILES.length; });
    var bar = $('[data-progress-fill]');
    if (bar && CHAP_FILES.length) bar.style.width = Math.round((n / CHAP_FILES.length) * 100) + '%';
    $$('[data-module-bar]').forEach(function (el) {
      var mod = el.getAttribute('data-module-bar');
      var files = DATA.chapters.filter(function (c) { return c.module === mod; }).map(function (c) { return c.file; });
      var d = files.filter(function (f) { return done[f]; }).length;
      el.style.width = (files.length ? Math.round((d / files.length) * 100) : 0) + '%';
      var lab = document.querySelector('[data-module-count="' + mod + '"]');
      if (lab) lab.textContent = d + ' / ' + files.length + ' terminés';
    });
    var home = document.getElementById('home-progress-text');
    if (home && CHAP_FILES.length) {
      home.textContent = n + '/' + CHAP_FILES.length + ' chapitres terminés — ' +
        (n === CHAP_FILES.length ? 'module terminé, place aux examens blancs !' : 'continuez là où vous étiez.');
    }
  }

  /* ---- Quiz results: best scores, history table, weak topics ---- */
  var results = store.get('akari-results', []);
  function pct(r) { return r.total ? Math.round((r.score / r.total) * 100) : 0; }
  function bestFor(type, ref) {
    var best = null;
    results.forEach(function (r) {
      if (r.type === type && r.ref === ref && (!best || pct(r) > pct(best))) best = r;
    });
    return best;
  }
  function renderBests() {
    $$('[data-best-for]').forEach(function (el) {
      var b = bestFor('chapter', el.getAttribute('data-best-for'));
      el.textContent = b ? ('Meilleur score : ' + b.score + '/' + b.total + ' (' + pct(b) + ' %)') : 'Pas encore passé';
    });
    $$('[data-exam-best]').forEach(function (el) {
      var b = bestFor('examen-blanc', el.getAttribute('data-exam-best'));
      el.textContent = b ? ('Meilleur score : ' + b.score + '/' + b.total + ' (' + pct(b) + ' %)') : 'Pas encore passé';
    });
    $$('[data-best-any]').forEach(function (el) {
      var b = null;
      results.forEach(function (r) { if (!b || pct(r) > pct(b)) b = r; });
      el.textContent = b ? (b.score + '/' + b.total + ' — ' + b.label) : 'Aucun quiz passé pour l’instant';
    });
  }
  function renderHistory() {
    var tbody = $('#quiz-history-body');
    if (!tbody) return;
    tbody.replaceChildren();
    var empty = $('#quiz-history-empty');
    if (!results.length) { if (empty) empty.hidden = false; return; }
    if (empty) empty.hidden = true;
    results.slice(0, 15).forEach(function (r) {
      var tr = document.createElement('tr');
      var date = document.createElement('td');
      date.textContent = new Date(r.t).toLocaleDateString('fr-FR', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' });
      var lab = document.createElement('td'); lab.textContent = r.label;
      var sc = document.createElement('td'); sc.textContent = r.score + ' / ' + r.total + ' (' + pct(r) + ' %)';
      tr.append(date, lab, sc);
      tbody.appendChild(tr);
    });
  }
  function renderWeak() {
    var box = $('#weak-topics');
    if (!box) return;
    box.replaceChildren();
    var counts = {};
    results.forEach(function (r) {
      (r.missed || []).forEach(function (qid) {
        var q = DATA.questions[qid];
        if (q) counts[q.chap] = (counts[q.chap] || 0) + 1;
      });
    });
    var entries = Object.keys(counts).map(function (k) { return { chap: k, n: counts[k] }; })
      .sort(function (a, b) { return b.n - a.n; }).slice(0, 5);
    if (!entries.length) {
      var p = document.createElement('p'); p.className = 'empty-note';
      p.textContent = 'Aucun point faible détecté pour l’instant — passez quelques quiz pour personnaliser cette analyse.';
      box.appendChild(p); return;
    }
    var titles = {}; DATA.chapters.forEach(function (c) { titles[c.id] = c.title; });
    var max = entries[0].n;
    entries.forEach(function (e) {
      var row = document.createElement('div'); row.className = 'weak-row';
      var name = document.createElement('span'); name.textContent = titles[e.chap] || e.chap;
      var wrap = document.createElement('div'); wrap.className = 'weak-bar-wrap';
      var bar = document.createElement('div'); bar.className = 'weak-bar';
      var fill = document.createElement('div'); fill.className = 'weak-bar-fill';
      fill.style.width = Math.round((e.n / max) * 100) + '%';
      bar.appendChild(fill); wrap.appendChild(bar);
      var cnt = document.createElement('span'); cnt.className = 'weak-count';
      cnt.textContent = e.n + ' erreur' + (e.n > 1 ? 's' : '');
      row.append(name, wrap, cnt);
      box.appendChild(row);
    });
  }

  /* ---- QCM mastery (spaced repetition store) ---- */
  function renderMastery() {
    var el = $('[data-srs-mastery]');
    if (!el) return;
    var srs = store.get('akari-qcm-srs', {});
    var ids = Object.keys(DATA.questions);
    var seen = ids.filter(function (id) { return srs[id]; }).length;
    var mastered = ids.filter(function (id) { return srs[id] && srs[id].n >= 2 && srs[id].ok === srs[id].n; }).length;
    el.textContent = seen ? (mastered + ' questions maîtrisées sur ' + seen + ' travaillées (' + ids.length + ' au total)')
      : 'Aucune série QCM travaillée pour l’instant (' + ids.length + ' questions au total)';
  }

  /* ---- Fiches hub: live search + module filter chips ---- */
  function norm(s) { return (s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase(); }
  function initFiches() {
    var input = $('#fiche-search');
    var cards = $$('.fiche-card');
    if (!input && !cards.length) return;
    var active = 'all';
    function apply() {
      var q = norm(input ? input.value : '');
      cards.forEach(function (card) {
        var okMod = active === 'all' || card.getAttribute('data-module') === active;
        var okText = !q || norm(card.getAttribute('data-search') || card.textContent).indexOf(q) !== -1;
        card.hidden = !(okMod && okText);
      });
    }
    if (input) input.addEventListener('input', apply);
    $$('.filter-chip[data-filter]').forEach(function (chip) {
      chip.addEventListener('click', function () {
        active = chip.getAttribute('data-filter');
        $$('.filter-chip[data-filter]').forEach(function (c) { c.setAttribute('aria-pressed', String(c === chip)); });
        apply();
      });
    });
    apply();
  }

  /* ---- Misc: print buttons, clear history ---- */
  $$('.btn-print-page').forEach(function (b) {
    b.addEventListener('click', function () { window.print(); });
  });
  var clearBtn = $('#btn-clear-history');
  if (clearBtn) clearBtn.addEventListener('click', function () {
    if (!window.confirm('Effacer tout l’historique des quiz et les points faibles ?')) return;
    store.set('akari-results', []);
    results = [];
    renderBests(); renderHistory(); renderWeak(); renderMastery();
  });

  renderProgress();
  renderBests();
  renderHistory();
  renderWeak();
  renderMastery();
  initFiches();
  document.addEventListener('change', function (e) { if (e.target.classList && e.target.classList.contains('nav-check')) renderProgress(); });
})();
