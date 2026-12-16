/**
 * Enhancements: toasts, scroll-reveal, reading time, TOC sidebar (scroll-spy),
 * global-search entry point, keyboard-shortcuts cheat sheet (?).
 * Shared modal builder exposed as window.AkariOpenModal for playground.js / search-index.js.
 */
(function () {
  'use strict';
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var typing = function (el) {
    return el && (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA' || el.tagName === 'SELECT' || el.isContentEditable);
  };

  /* ---------- Toast ---------- */
  var toastRegion = null;
  window.AkariToast = function (message, isError) {
    if (!toastRegion) {
      toastRegion = document.createElement('div');
      toastRegion.className = 'toast-region';
      toastRegion.setAttribute('aria-live', 'polite');
      document.body.appendChild(toastRegion);
    }
    var toast = document.createElement('div');
    toast.className = 'toast' + (isError ? ' error' : '');
    toast.textContent = message;
    toastRegion.appendChild(toast);
    setTimeout(function () { toast.remove(); }, 2600);
  };

  /* ---------- Shared modal ---------- */
  var openModal = null;
  window.AkariOpenModal = function (title, options) {
    options = options || {};
    if (openModal) openModal.close();
    var previouslyFocused = document.activeElement;
    var backdrop = document.createElement('div');
    backdrop.className = 'modal-backdrop';
    var card = document.createElement('div');
    card.className = 'modal-card' + (options.wide ? ' wide' : '');
    card.setAttribute('role', 'dialog');
    card.setAttribute('aria-modal', 'true');
    card.setAttribute('aria-label', title);
    var head = document.createElement('div');
    head.className = 'modal-head';
    var heading = document.createElement('h2');
    heading.textContent = title;
    var closeBtn = document.createElement('button');
    closeBtn.type = 'button';
    closeBtn.className = 'modal-close';
    closeBtn.setAttribute('aria-label', 'Fermer');
    closeBtn.textContent = '✕';
    head.appendChild(heading);
    head.appendChild(closeBtn);
    var body = document.createElement('div');
    card.appendChild(head);
    card.appendChild(body);
    backdrop.appendChild(card);
    document.body.appendChild(backdrop);
    document.body.style.overflow = 'hidden';

    function close() {
      backdrop.remove();
      document.body.style.overflow = '';
      openModal = null;
      if (previouslyFocused && previouslyFocused.focus) previouslyFocused.focus();
    }
    closeBtn.addEventListener('click', close);
    backdrop.addEventListener('click', function (e) { if (e.target === backdrop) close(); });
    backdrop.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') { e.stopPropagation(); close(); }
      if (e.key === 'Tab') { // lite focus trap
        var focusables = $$('button, [href], input, textarea, select, [tabindex]:not([tabindex="-1"])', card)
          .filter(function (el) { return !el.disabled && el.offsetParent !== null; });
        if (!focusables.length) return;
        var first = focusables[0], last = focusables[focusables.length - 1];
        if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
        else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
      }
    });
    openModal = { close: close, body: body, card: card };
    var firstField = $('input, textarea', body) || closeBtn;
    firstField.focus();
    return openModal;
  };

  /* ---------- Shortcuts cheat sheet ---------- */
  function openShortcuts() {
    var m = window.AkariOpenModal('Raccourcis clavier');
    var rows = [
      ['<kbd>?</kbd>', 'Afficher cette aide'],
      ['<kbd>Ctrl</kbd>+<kbd>K</kbd> / <kbd>⌘</kbd>+<kbd>K</kbd>', 'Recherche globale dans toutes les pages'],
      ['<kbd>/</kbd>', 'Filtrer les chapitres dans la barre latérale'],
      ['<kbd>Alt</kbd>+<kbd>T</kbd>', 'Basculer thème clair / sombre'],
      ['<kbd>Alt</kbd>+<kbd>M</kbd>', 'Ouvrir / fermer le menu (mobile)'],
      ['<kbd>Échap</kbd>', 'Fermer la fenêtre ou le menu']
    ];
    var table = document.createElement('table');
    table.className = 'kbd-table';
    rows.forEach(function (r) {
      var tr = document.createElement('tr');
      var td1 = document.createElement('td'); td1.innerHTML = r[0];
      var td2 = document.createElement('td'); td2.textContent = r[1];
      tr.appendChild(td1); tr.appendChild(td2); table.appendChild(tr);
    });
    m.body.appendChild(table);
  }

  document.addEventListener('DOMContentLoaded', function () {
    /* ---------- Reading time ---------- */
    var main = $('#main-content');
    var meta = $('.page-meta');
    if (main && !$('.reading-time')) {
      if (!meta) {
        var header = $('.page-header');
        if (header) {
          meta = document.createElement('div');
          meta.className = 'page-meta';
          header.appendChild(meta);
        }
      }
      if (meta) {
        var words = (main.innerText || '').trim().split(/\s+/).filter(Boolean).length;
        var mins = Math.max(1, Math.round(words / 180));
        var span = document.createElement('span');
        span.className = 'reading-time';
        span.textContent = '⏱ ≈ ' + mins + ' min de lecture';
        meta.appendChild(span);
      }
    }

    /* ---------- Scroll reveal ---------- */
    if (!reducedMotion && 'IntersectionObserver' in window) {
      document.documentElement.classList.add('reveal-on');
    }
    if (!reducedMotion && 'IntersectionObserver' in window) {
      var io = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) { entry.target.classList.add('in-view'); io.unobserve(entry.target); }
        });
      }, { threshold: 0.05, rootMargin: '0px 0px -6% 0px' });
      $$('.content-section, .exercise-card, .code-block, .alert, .table-wrapper, .quote-block').forEach(function (el) {
        el.classList.add('reveal');
        io.observe(el);
      });
    }

    /* ---------- TOC sidebar with scroll-spy ---------- */
    var sectionEls = $$('.content-section[id]');
    if (sectionEls.length > 1 && !$('.toc')) {
      var toc = document.createElement('nav');
      toc.className = 'toc has-items';
      toc.setAttribute('aria-label', 'Sommaire de la page');
      var tocTitle = document.createElement('h2');
      tocTitle.textContent = 'Sur cette page';
      toc.appendChild(tocTitle);
      var ul = document.createElement('ul');
      var tocLinks = {};
      sectionEls.forEach(function (sec) {
        var heading = $('.section-title, h2, h3', sec);
        if (!heading) return;
        var li = document.createElement('li');
        var a = document.createElement('a');
        a.href = '#' + sec.id;
        a.textContent = heading.textContent.trim().replace(/\s+/g, ' ');
        li.appendChild(a);
        ul.appendChild(li);
        tocLinks[sec.id] = a;
      });
      toc.appendChild(ul);
      document.body.appendChild(toc);
      if (!reducedMotion && 'IntersectionObserver' in window && Object.keys(tocLinks).length) {
        var spy = new IntersectionObserver(function (entries) {
          entries.forEach(function (entry) {
            if (entry.isIntersecting) {
              Object.keys(tocLinks).forEach(function (id) {
                tocLinks[id].classList.toggle('active', id === entry.target.id);
              });
            }
          });
        }, { rootMargin: '-80px 0px -65% 0px', threshold: 0 });
        sectionEls.forEach(function (sec) { spy.observe(sec); });
      }
    }

    /* ---------- Sidebar buttons: global search + shortcuts ---------- */
    var navSearch = $('.nav-search');
    if (navSearch && !$('.btn-search-open', navSearch)) {
      var searchBtn = document.createElement('button');
      searchBtn.type = 'button';
      searchBtn.className = 'btn-theme btn-search-open';
      searchBtn.textContent = '🔍 Recherche globale (Ctrl+K)';
      searchBtn.addEventListener('click', function () {
        if (window.AkariSearch && window.AkariSearch.open) window.AkariSearch.open();
        else window.AkariToast('Recherche indisponible sur cette page', true);
      });
      navSearch.appendChild(searchBtn);
    }
    var themeToggle = $('.theme-toggle');
    if (themeToggle && !$('.shortcuts-row')) {
      var row = document.createElement('div');
      row.className = themeToggle.className + ' shortcuts-row';
      var keysBtn = document.createElement('button');
      keysBtn.type = 'button';
      keysBtn.className = 'btn-theme';
      keysBtn.textContent = '⌨ Raccourcis (?)';
      keysBtn.setAttribute('aria-label', 'Afficher les raccourcis clavier (?)');
      keysBtn.addEventListener('click', openShortcuts);
      row.appendChild(keysBtn);
      themeToggle.parentNode.insertBefore(row, themeToggle.nextSibling);
    }

    /* ---------- Global keys: Ctrl/Cmd+K, /, ? ---------- */
    document.addEventListener('keydown', function (e) {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        if (window.AkariSearch && window.AkariSearch.open) window.AkariSearch.open();
        return;
      }
      if (typing(e.target) || openModal) return;
      if (e.key === '?') { e.preventDefault(); openShortcuts(); }
      else if (e.key === '/') {
        var input = $('#chapter-search');
        if (input) { e.preventDefault(); input.focus(); }
      }
    });
  });
})();
