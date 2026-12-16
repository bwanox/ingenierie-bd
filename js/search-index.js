/**
 * Global full-text search. The index (js/search-data.js, ~80 KB) is injected
 * lazily on first open; scoring is a tiny custom solution (no CDN dependency,
 * works offline / on file://). Exposes window.AkariSearch.open().
 */
(function () {
  'use strict';
  var scriptSrc = (document.currentScript && document.currentScript.src) || '';
  var scriptDir = scriptSrc.replace(/search-index\.js(?:\?.*)?$/, '');
  var indexPromise = null;
  var FILTERS = [
    ['all', 'Tous'], ['plsql', 'PL/SQL'], ['objet', 'Objet'],
    ['multimedia', 'Multimédia'], ['tp', 'TP']
  ];
  var SEC_LABELS = { plsql: 'PL/SQL', objet: 'Objet', multimedia: 'Multimédia', tp: 'TP', tools: 'Outils' };

  function ensureIndex() {
    if (!indexPromise) {
      indexPromise = new Promise(function (resolve, reject) {
        if (window.AKARI_INDEX) return resolve(window.AKARI_INDEX);
        var s = document.createElement('script');
        s.src = scriptDir + 'search-data.js';
        s.onload = function () { resolve(window.AKARI_INDEX || []); };
        s.onerror = function () { reject(new Error('search-data.js introuvable')); };
        document.head.appendChild(s);
      });
    }
    return indexPromise;
  }

  function norm(s) {
    return s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  }
  function escapeHtml(s) {
    return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  }

  function search(index, query, filter) {
    var terms = norm(query).trim().split(/\s+/).filter(Boolean);
    if (!terms.length) return [];
    var results = [];
    index.forEach(function (entry) {
      if (filter !== 'all' && entry.s !== filter) return;
      var titleN = norm(entry.t), textN = norm(entry.x);
      var score = 0;
      terms.forEach(function (term) {
        if (titleN.indexOf(term) !== -1) score += 10;
        var count = 0, idx = textN.indexOf(term);
        while (idx !== -1 && count < 5) { count++; idx = textN.indexOf(term, idx + term.length); }
        score += count;
      });
      if (score > 0) results.push({ entry: entry, score: score, terms: terms });
    });
    results.sort(function (a, b) { return b.score - a.score; });
    return results.slice(0, 20);
  }

  function snippet(entry, terms) {
    var textN = norm(entry.x);
    var at = -1;
    for (var i = 0; i < terms.length; i++) {
      var p = textN.indexOf(terms[i]);
      if (p !== -1 && (at === -1 || p < at)) at = p;
    }
    if (at === -1) at = 0;
    var start = Math.max(0, at - 80);
    var slice = entry.x.slice(start, at + 140);
    var html = escapeHtml((start > 0 ? '…' : '') + slice + (start + slice.length < entry.x.length ? '…' : ''));
    terms.forEach(function (term) {
      var re = new RegExp('(' + term.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + ')', 'gi');
      html = html.replace(re, '<mark>$1</mark>');
    });
    return html;
  }

  function open() {
    if (!window.AkariOpenModal) return;
    var m = window.AkariOpenModal('Recherche dans tout le site');
    var filter = 'all';

    var input = document.createElement('input');
    input.type = 'search';
    input.className = 'search-input';
    input.placeholder = 'Rechercher (ex : curseur, BLOB, VARRAY…)';
    input.setAttribute('aria-label', 'Rechercher dans tout le site');

    var chips = document.createElement('div');
    chips.className = 'filter-chips';
    var chipBtns = {};
    FILTERS.forEach(function (f) {
      var b = document.createElement('button');
      b.type = 'button';
      b.className = 'filter-chip';
      b.textContent = f[1];
      b.setAttribute('aria-pressed', f[0] === 'all' ? 'true' : 'false');
      b.addEventListener('click', function () {
        filter = f[0];
        Object.keys(chipBtns).forEach(function (k) { chipBtns[k].setAttribute('aria-pressed', k === filter ? 'true' : 'false'); });
        render();
      });
      chipBtns[f[0]] = b;
      chips.appendChild(b);
    });

    var status = document.createElement('p');
    status.className = 'visually-hidden';
    status.setAttribute('role', 'status');
    var ol = document.createElement('ol');
    ol.className = 'search-results';

    m.body.appendChild(input);
    m.body.appendChild(chips);
    m.body.appendChild(status);
    m.body.appendChild(ol);
    input.focus();

    var index = null, timer = null;
    function render() {
      if (!index) return;
      var q = input.value.trim();
      ol.innerHTML = '';
      if (!q) { status.textContent = ''; return; }
      var results = search(index, q, filter);
      status.textContent = results.length + ' résultat(s)';
      if (!results.length) {
        var li = document.createElement('li');
        li.className = 'search-empty-result';
        li.textContent = 'Aucun résultat pour « ' + q + ' ».';
        ol.appendChild(li);
        return;
      }
      results.forEach(function (r) {
        var li = document.createElement('li');
        var a = document.createElement('a');
        a.className = 'search-result';
        a.href = scriptDir.replace(/js\/$/, '') + r.entry.u;
        var title = document.createElement('span');
        title.className = 'search-result-title';
        title.innerHTML = escapeHtml(r.entry.t);
        var sec = document.createElement('span');
        sec.className = 'search-result-sec';
        sec.textContent = SEC_LABELS[r.entry.s] || r.entry.s;
        var snip = document.createElement('span');
        snip.className = 'search-result-snippet';
        snip.innerHTML = snippet(r.entry, r.terms);
        a.appendChild(title); a.appendChild(sec); a.appendChild(snip);
        a.addEventListener('click', function () { m.close(); });
        li.appendChild(a);
        ol.appendChild(li);
      });
    }

    input.addEventListener('input', function () {
      clearTimeout(timer);
      timer = setTimeout(render, 120);
    });
    input.addEventListener('keydown', function (e) {
      if (e.key === 'Enter') {
        e.preventDefault();
        var first = ol.querySelector('a.search-result');
        if (first) first.click();
      }
    });

    ensureIndex().then(function (loaded) {
      index = loaded;
      if (input.value.trim()) render();
    }, function () {
      status.textContent = 'Index de recherche indisponible.';
      if (window.AkariToast) window.AkariToast('Index de recherche indisponible', true);
    });
  }

  window.AkariSearch = { open: open };
})();
