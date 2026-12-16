/**
 * Site Pédagogique Akari - JavaScript principal
 * Gestion du thème, navigation, quiz, solutions, copy code
 */

(function() {
  'use strict';

  // ==========================================================================
  // État global
  // ==========================================================================
  const state = {
    theme: 'auto',
    sidebarOpen: false,
    quizResults: {}
  };

  // ==========================================================================
  // Utilitaires DOM
  // ==========================================================================
  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));

  function createElement(tag, attrs = {}, children = []) {
    const el = document.createElement(tag);
    Object.entries(attrs).forEach(([key, value]) => {
      if (key === 'class') el.className = value;
      else if (key === 'dataset') Object.entries(value).forEach(([k, v]) => el.dataset[k] = v);
      else if (key.startsWith('on') && typeof value === 'function') el.addEventListener(key.slice(2), value);
      else el.setAttribute(key, value);
    });
    children.forEach(child => {
      if (typeof child === 'string') el.appendChild(document.createTextNode(child));
      else if (child instanceof Node) el.appendChild(child);
    });
    return el;
  }

  // ==========================================================================
  // Gestion du thème
  // ==========================================================================
  // Light is the primary theme: only an explicit saved 'dark' opts into dark.
  function initTheme() {
    let saved = null;
    try { saved = localStorage.getItem('akari-theme'); } catch (e) { saved = null; }
    state.theme = saved === 'dark' ? 'dark' : 'light';
    applyTheme(state.theme);
    updateThemeButton();
  }

  function applyTheme(theme) {
    document.documentElement.setAttribute('data-theme', theme === 'dark' ? 'dark' : 'light');
  }

  function cycleTheme() {
    state.theme = state.theme === 'dark' ? 'light' : 'dark';
    try { localStorage.setItem('akari-theme', state.theme); } catch (e) { /* storage unavailable */ }
    applyTheme(state.theme);
    updateThemeButton();
  }

  function updateThemeButton() {
    const btn = $('#theme-toggle');
    if (!btn) return;
    const labels = { light: 'Thème : Clair', dark: 'Thème : Sombre' };
    btn.textContent = labels[state.theme];
    btn.setAttribute('aria-label', labels[state.theme] + ' — cliquer pour changer de thème (Alt+T)');
  }

  // ==========================================================================
  // Sidebar mobile
  // ==========================================================================
  function initSidebar() {
    const toggle = $('#menu-toggle');
    const sidebar = $('.sidebar');
    const overlay = $('.sidebar-overlay');
    const closeBtn = $('#sidebar-close');

    // Ensure sidebar has id for aria-controls
    if (sidebar && !sidebar.id) {
      sidebar.id = 'sidebar';
    }

    const setOpen = open => {
      state.sidebarOpen = open;
      sidebar.classList.toggle('open', open);
      overlay?.classList.toggle('visible', open);
      document.body.classList.toggle('sidebar-open', open);
      toggle?.setAttribute('aria-expanded', String(open));
      toggle?.setAttribute('aria-label', open ? 'Fermer le menu' : 'Ouvrir le menu');
      if (open && window.innerWidth <= 1024) closeBtn?.focus();
      if (!open && toggle && window.innerWidth <= 1024) toggle.focus();
    };

    toggle?.addEventListener('click', () => setOpen(!state.sidebarOpen));
    overlay?.addEventListener('click', () => setOpen(false));
    closeBtn?.addEventListener('click', () => setOpen(false));

    // Fermer au clic sur un lien (mobile)
    $$('.nav-link, .nav-sublink').forEach(link => {
      link.addEventListener('click', () => {
        if (window.innerWidth <= 1024) setOpen(false);
      });
    });
  }

  // ==========================================================================
  // Navigation active
  // ==========================================================================
  function initActiveNav() {
    // Compare basenames so relative hrefs (pages/…, ../Fiches_revision/…) match.
    const current = window.location.pathname.split('/').pop() || 'index.html';
    $$('.nav-link, .nav-sublink').forEach(link => {
      const href = (link.getAttribute('href') || '').split('#')[0];
      if (href && href.split('/').pop() === current) {
        link.classList.add('active');
        link.setAttribute('aria-current', 'page');
      }
    });
  }

  // ==========================================================================
  // Copie de code + coloration syntaxique légère (SQL/PLSQL/Python)
  // ==========================================================================
  const SQL_KEYWORDS = 'DECLARE BEGIN END EXCEPTION IF THEN ELSE ELSIF LOOP WHILE FOR IN OUT RETURN SELECT INSERT UPDATE DELETE FROM WHERE CREATE TABLE PROCEDURE FUNCTION PACKAGE CURSOR OPEN FETCH CLOSE COMMIT ROLLBACK RAISE CONSTANT TYPE VARRAY ALTER DROP INDEX VIEW TRIGGER BEFORE AFTER EACH ROW EXECUTE IMMEDIATE INTO VALUES SET AND OR NOT NULL IS LIKE BETWEEN CASE WHEN WITH AS DISTINCT ORDER BY GROUP HAVING UNION ALL EXCEPTION PRAGMA AUTONOMOUS_TRANSACTION';
  const PY_KEYWORDS = 'def class return for while if elif else import from as with try except finally pass break continue lambda print raise del global nonlocal yield async await True False None';
  const SQL_TYPES = 'NUMBER VARCHAR2 VARCHAR CHAR DATE BOOLEAN BINARY_INTEGER PLS_INTEGER INTEGER BLOB CLOB BFILE TIMESTAMP INTERVAL';

  function escapeHtml(text) {
    return text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  }

  function highlightCode(codeEl) {
    if (!codeEl || codeEl.querySelector('span')) return; // already highlighted
    const keywords = SQL_KEYWORDS + ' ' + PY_KEYWORDS;
    const pattern = new RegExp(
      '(--[^\\n]*|#[^\\n]*|/\\*[\\s\\S]*?\\*/)' +                // 1 comment
      "|('(?:[^']|'')*'|\"(?:[^\"\\\\]|\\\\.)*\")" +               // 2 string
      '|\\b(\\d+(?:\\.\\d+)?)\\b' +                                 // 3 number
      '|\\b(' + keywords.replace(/ /g, '|') + ')\\b' +              // 4 keyword
      '|\\b(' + SQL_TYPES.replace(/ /g, '|') + ')\\b', 'gi');      // 5 type
    const html = escapeHtml(codeEl.textContent).replace(pattern, (match, comment, str, num, kw) => {
      if (comment) return '<span class="tk-comment">' + match + '</span>';
      if (str) return '<span class="tk-string">' + match + '</span>';
      if (num) return '<span class="tk-number">' + match + '</span>';
      if (kw) return '<span class="tk-keyword">' + match + '</span>';
      return '<span class="tk-type">' + match + '</span>';
    });
    // Line numbers: only when no token spans lines (block comments), else wrapping breaks HTML.
    if (!codeEl.textContent.includes('/*') && html.includes('\n')) {
      const pre = codeEl.closest('pre');
      if (pre) pre.classList.add('code-lined');
      codeEl.innerHTML = html.split('\n').map(line => '<span class="code-line">' + (line || ' ') + '</span>').join('\n');
    } else {
      codeEl.innerHTML = html;
    }
  }

  async function copyText(text) {
    try {
      await navigator.clipboard.writeText(text);
      return true;
    } catch (e) {
      // Fallback (e.g. file:// contexts where the Clipboard API is unavailable)
      const ta = document.createElement('textarea');
      ta.value = text;
      ta.style.position = 'fixed';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      let ok = false;
      try { ok = document.execCommand('copy'); } catch (err) { ok = false; }
      ta.remove();
      return ok;
    }
  }

  function initCodeCopy() {
    // Ensure every code block has a copy button, then highlight it.
    $$('.code-block').forEach(block => {
      const header = $('.code-header', block);
      if (header && !$('.copy-code-btn', block)) {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'copy-code-btn';
        btn.setAttribute('aria-label', 'Copier le code');
        btn.textContent = 'Copier';
        header.appendChild(btn);
      }
      highlightCode(block.querySelector('code'));
    });

    // Delegation covers buttons present in markup and those added above.
    document.addEventListener('click', async e => {
      const btn = e.target.closest('.copy-code-btn');
      if (!btn) return;
      const codeEl = btn.closest('.code-block')?.querySelector('code');
      if (!codeEl) return;
      const original = btn.textContent;
      const ok = await copyText(codeEl.textContent);
      btn.classList.toggle('copied', ok);
      btn.textContent = ok ? 'Copié ✓' : 'Erreur — copiez manuellement';
      if (window.AkariToast) window.AkariToast(ok ? 'Code copié dans le presse-papiers' : 'Copie impossible — sélectionnez le code manuellement', !ok);
      setTimeout(() => { btn.classList.remove('copied'); btn.textContent = original; }, 2000);
    });
  }

  // ==========================================================================
  // Solutions dépliantes (aria-expanded / aria-controls / hidden)
  // ==========================================================================
  function initSolutions() {
    $$('.solution-toggle').forEach((btn, i) => {
      const content = btn.nextElementSibling;
      if (!content?.classList.contains('solution-content')) return;
      if (!content.id) content.id = 'solution-' + (i + 1);
      content.hidden = true;
      btn.setAttribute('aria-controls', content.id);
      btn.setAttribute('aria-expanded', 'false');
      btn.textContent = 'Afficher la solution';
      btn.addEventListener('click', () => {
        const opening = content.hidden;
        content.hidden = !opening;
        btn.setAttribute('aria-expanded', String(opening));
        btn.textContent = opening ? 'Masquer la solution' : 'Afficher la solution';
      });
    });
  }

  // ==========================================================================
  // Recherche / filtre des chapitres (sidebar + cartes de l'accueil)
  // ==========================================================================
  function initSearch() {
    const input = $('#chapter-search');
    if (!input) return;
    const status = $('#search-status');
    const norm = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
    const items = $$('.sidebar .nav-item').map(li => ({ li, text: norm(li.textContent) }));
    const cards = $$('.cards-grid .exercise-card');

    const empty = document.createElement('p');
    empty.className = 'search-empty';
    empty.textContent = 'Aucun chapitre trouvé.';
    empty.hidden = true;
    input.closest('.nav-search')?.appendChild(empty);

    const apply = () => {
      const q = norm(input.value.trim());
      let visible = 0;
      items.forEach(({ li, text }) => {
        const show = !q || text.includes(q);
        li.hidden = !show;
        if (show) visible++;
      });
      $$('.sidebar .nav-section').forEach(sec => {
        sec.hidden = !$$('.nav-item', sec).some(li => !li.hidden);
      });
      cards.forEach(card => { card.hidden = !!q && !norm(card.textContent).includes(q); });
      empty.hidden = !(q && visible === 0);
      if (status) status.textContent = q ? visible + ' chapitre(s) trouvé(s)' : '';
    };
    input.addEventListener('input', apply);
    input.addEventListener('keydown', e => {
      if (e.key === 'Escape') { input.value = ''; apply(); }
    });
  }

  // ==========================================================================
  // Progression : barre de lecture + chapitres marqués terminés (localStorage)
  // ==========================================================================
  function initProgress() {
    // Reading progress bar
    const bar = document.createElement('div');
    bar.className = 'reading-progress';
    bar.setAttribute('aria-hidden', 'true');
    document.body.prepend(bar);
    let ticking = false;
    const onScroll = () => {
      if (ticking) return;
      ticking = true;
      requestAnimationFrame(() => {
        const doc = document.documentElement;
        const max = doc.scrollHeight - doc.clientHeight;
        bar.style.setProperty('--progress', max > 0 ? String(doc.scrollTop / max) : '0');
        ticking = false;
      });
    };
    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();

    // Completed chapters (keyed by file basename, shared across the site)
    const STORE = 'akari-progress';
    const base = p => (p || '').split('#')[0].split('/').pop() || '';
    const current = base(window.location.pathname) || 'index.html';
    const load = () => { try { return JSON.parse(localStorage.getItem(STORE)) || {}; } catch (e) { return {}; } };
    const save = done => { try { localStorage.setItem(STORE, JSON.stringify(done)); } catch (e) { /* storage unavailable */ } };

    const sidebar = $('.sidebar');
    const links = $$('.sidebar .nav-link');
    const targets = [...new Set(links.map(l => base(l.getAttribute('href'))).filter(Boolean))];

    // Per-chapter checkboxes in the sidebar (persisted like the done button)
    const checks = [];
    links.forEach(link => {
      const item = link.closest('.nav-item');
      const target = base(link.getAttribute('href'));
      if (!item || !target || $('.nav-check', item)) return;
      const cb = document.createElement('input');
      cb.type = 'checkbox';
      cb.className = 'nav-check';
      cb.setAttribute('aria-label', 'Marquer « ' + link.textContent.trim().replace(/\s+/g, ' ') + ' » comme terminé');
      cb.addEventListener('change', () => {
        const done = load();
        if (cb.checked) done[target] = true; else delete done[target];
        save(done);
        render();
      });
      item.insertBefore(cb, link);
      checks.push({ cb, target });
    });

    let widget = null, label = null, fill = null, track = null, doneBtn = null;
    if (sidebar) {
      widget = document.createElement('div');
      widget.className = 'progress-widget';
      widget.innerHTML =
        '<p><strong>Progression</strong></p>' +
        '<div class="progress-track" role="progressbar" aria-label="Chapitres terminés" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"><div class="progress-fill"></div></div>';
      label = document.createElement('p');
      label.className = 'progress-label';
      widget.appendChild(label);
      sidebar.insertBefore(widget, $('.theme-toggle', sidebar) || null);
      track = $('.progress-track', widget);
      fill = $('.progress-fill', widget);
    }

    const header = $('.page-header');
    const isOwnPage = links.some(l => base(l.getAttribute('href')) === current);
    if (header && isOwnPage && targets.length && !$('.btn-done', header)) {
      doneBtn = document.createElement('button');
      doneBtn.type = 'button';
      doneBtn.className = 'btn-done';
      doneBtn.addEventListener('click', () => {
        const done = load();
        if (done[current]) { delete done[current]; } else { done[current] = true; }
        save(done);
        render();
      });
      header.appendChild(doneBtn);
    }

    function render() {
      const done = load();
      checks.forEach(({ cb, target }) => { cb.checked = !!done[target]; });
      const doneCount = targets.filter(t => done[t]).length;
      links.forEach(link => {
        const existing = $('.nav-done', link);
        if (existing) existing.remove();
        if (done[base(link.getAttribute('href'))]) {
          const mark = document.createElement('span');
          mark.className = 'nav-done';
          mark.setAttribute('aria-hidden', 'true');
          mark.textContent = '✓';
          link.appendChild(mark);
          const sr = document.createElement('span');
          sr.className = 'visually-hidden';
          sr.textContent = ' (terminé)';
          link.appendChild(sr);
        }
      });
      if (label) label.textContent = doneCount + '/' + targets.length + ' chapitres terminés';
      if (track && fill) {
        const pct = targets.length ? Math.round(doneCount / targets.length * 100) : 0;
        fill.style.width = pct + '%';
        track.setAttribute('aria-valuenow', String(pct));
      }
      if (doneBtn) {
        const isDone = !!done[current];
        doneBtn.setAttribute('aria-pressed', String(isDone));
        doneBtn.textContent = isDone ? '✓ Chapitre terminé' : 'Marquer ce chapitre comme terminé';
      }
    }
    render();
  }

  // ==========================================================================
  // Quiz interactif (inputs radio natifs)
  // ==========================================================================
  function initQuizzes() {
    $$('.quiz-container').forEach(container => {
      const quizId = container.dataset.quizId || 'quiz-' + Math.random().toString(36).slice(2);
      container.dataset.quizId = quizId;

      const questions = container.querySelectorAll('.quiz-question');
      const submitBtn = container.querySelector('.btn-submit-quiz');
      const resetBtn = container.querySelector('.btn-reset-quiz');
      const scoreEl = container.querySelector('.quiz-score');

      const refreshSelection = question => {
        const options = question.querySelectorAll('.quiz-option');
        const checked = question.querySelector('input[type="radio"]:checked');
        options.forEach(o => o.classList.remove('selected'));
        if (checked) checked.closest('.quiz-option').classList.add('selected');
      };

      questions.forEach(question => {
        const options = question.querySelectorAll('.quiz-option');

        options.forEach(option => {
          const input = option.querySelector('input[type="radio"]');
          if (!input) return;

          // Clic sur toute la carte d'option
          option.addEventListener('click', () => {
            if (submitBtn.disabled) return;
            input.checked = true;
            refreshSelection(question);
          });

          // Mise à jour visuelle à la sélection (souris ou clavier natif)
          input.addEventListener('change', () => refreshSelection(question));
        });
      });

      if (submitBtn) {
        submitBtn.addEventListener('click', () => {
          let correct = 0;
          let total = 0;

          container.querySelectorAll('.quiz-question').forEach(question => {
            total++;
            const input = question.querySelector('input[type="radio"]:checked');
            const option = input ? input.closest('.quiz-option') : null;
            const correctOption = question.querySelector('.quiz-option[data-correct="true"]');
            const feedback = question.querySelector('.quiz-feedback');
            const isCorrect = Boolean(option && option.dataset.correct === 'true');

            if (isCorrect) {
              correct++;
              option.classList.add('correct');
            } else if (option) {
              option.classList.add('incorrect');
            }
            correctOption.classList.add('correct');

            if (feedback) {
              feedback.className = 'quiz-feedback show ' + (isCorrect ? 'correct' : 'incorrect');
              feedback.textContent = (isCorrect
                ? '✓ Correct ! '
                : input ? '✗ Incorrect. ' : '⚠ Non répondu. '
              ) + (feedback.dataset.explanation || '');
              feedback.classList.add('show');
            }
          });

          if (scoreEl) {
            const pct = Math.round((correct / total) * 100);
            scoreEl.innerHTML = `Score : <strong>${correct}/${total}</strong> (${pct}%)`;
            scoreEl.style.color = pct >= 70 ? 'var(--success)' : pct >= 50 ? 'var(--warning)' : 'var(--danger)';
          }

          container.querySelectorAll('input[type="radio"]').forEach(input => { input.disabled = true; });
          submitBtn.disabled = true;
          submitBtn.textContent = 'Corrigé';
          resetBtn.style.display = 'inline-flex';
        });
      }

      if (resetBtn) {
        resetBtn.addEventListener('click', () => {
          container.querySelectorAll('input[type="radio"]').forEach(input => { input.checked = false; input.disabled = false; });
          container.querySelectorAll('.quiz-option').forEach(o => {
            o.classList.remove('selected', 'correct', 'incorrect');
          });
          container.querySelectorAll('.quiz-feedback').forEach(f => {
            f.classList.remove('show', 'correct', 'incorrect');
            f.textContent = '';
          });
          submitBtn.disabled = false;
          submitBtn.textContent = 'Valider';
          resetBtn.style.display = 'none';
          if (scoreEl) scoreEl.textContent = '';
          const first = container.querySelector('input[type="radio"]');
          if (first) first.focus();
        });
      }
    });
  }

  // ==========================================================================
  // Ancres lisses
  // ==========================================================================
  function initSmoothScroll() {
    $$('a[href^="#"]').forEach(anchor => {
      anchor.addEventListener('click', e => {
        const targetId = anchor.getAttribute('href').slice(1);
        const target = document.getElementById(targetId);
        if (target) {
          e.preventDefault();
          target.scrollIntoView({ behavior: 'smooth', block: 'start' });
          target.focus({ preventScroll: true });
          history.pushState(null, '', `#${targetId}`);
        }
      });
    });
  }

  // ==========================================================================
  // Raccourcis clavier
  // ==========================================================================
  function initKeyboardShortcuts() {
    document.addEventListener('keydown', e => {
      // Alt+T : basculer thème
      if (e.altKey && e.key === 't') {
        e.preventDefault();
        cycleTheme();
      }
      // Alt+M : basculer sidebar (mobile)
      if (e.altKey && e.key === 'm') {
        e.preventDefault();
        $('#menu-toggle')?.click();
      }
      // Échap : fermer sidebar
      if (e.key === 'Escape' && state.sidebarOpen) {
        $('.sidebar-overlay')?.click();
      }
    });
  }

  // ==========================================================================
  // Mise en surbrillance de la navigation au scroll
  // ==========================================================================
  function initScrollSpy() {
    const sections = $$('.content-section[id]');
    const navLinks = $$('.nav-link[href^="#"], .nav-sublink[href^="#"]');

    if (!sections.length || !navLinks.length) return;

    const observer = new IntersectionObserver(entries => {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          const id = entry.target.id;
          navLinks.forEach(link => {
            link.classList.toggle('active', link.getAttribute('href') === `#${id}`);
          });
        }
      });
    }, {
      rootMargin: '-80px 0px -60% 0px',
      threshold: 0.1
    });

    sections.forEach(section => observer.observe(section));
  }

  // ==========================================================================
  // Initialisation au chargement
  // ==========================================================================
  document.addEventListener('DOMContentLoaded', () => {
    initTheme();
    initSidebar();
    initActiveNav();
    initCodeCopy();
    initSolutions();
    initSearch();
    initProgress();
    initQuizzes();
    initSmoothScroll();
    initKeyboardShortcuts();
    initScrollSpy();

    // Exposer pour debug
    window.AkariSite = {
      state,
      cycleTheme,
      applyTheme
    };
  });
})();

// Initialisation de la date courante
document.addEventListener('DOMContentLoaded', () => {
  const dateEl = document.getElementById('current-date');
  if (dateEl) {
    dateEl.textContent = new Date().toLocaleDateString('fr-FR', {
      year: 'numeric', month: 'long', day: 'numeric'
    });
  }
  const dateElBilan = document.getElementById('current-date-bilan');
  if (dateElBilan) {
    dateElBilan.textContent = new Date().toLocaleDateString('fr-FR', {
      year: 'numeric', month: 'long', day: 'numeric'
    });
  }
});
