/**
 * Akari — QCM complet (PL/SQL, BDRO, Multimédia).
 * Données : window.AKARI_QCM_COMPLET (chargé par ../js/qcm-complet-data.js avant ce script).
 * ?module=<id> ouvre un module ; sans paramètre, écran de choix des modules.
 * Progression : localStorage "akari-qcm-complet" (réponses par id + position par module).
 */
(function () {
  'use strict';
  var root = document.getElementById('qcm-complet');
  if (!root) return;

  var STORAGE_KEY = 'akari-qcm-complet';
  var TYPE_LABELS = {
    cours: 'Cours',
    syntaxe: 'Syntaxe',
    affichage: "Qu'affiche ?",
    erreur: 'Corriger',
    cas: 'Cas pratique'
  };
  var LEVEL_LABELS = { 1: 'Base', 2: 'Examen', 3: 'Piège' };
  var LETTERS = 'ABCDEFGH';

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text !== undefined && text !== null) n.textContent = text;
    return n;
  }

  function shuffle(arr) {
    var a = arr.slice();
    for (var i = a.length - 1; i > 0; i--) {
      var j = Math.floor(Math.random() * (i + 1));
      var t = a[i]; a[i] = a[j]; a[j] = t;
    }
    return a;
  }

  function plural(n, word) {
    return n + ' ' + word + (n > 1 ? 's' : '');
  }

  /* ---- Progression sauvegardée ---- */
  function loadState() {
    var empty = { answers: {}, positions: {} };
    try {
      var raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return empty;
      var s = JSON.parse(raw);
      if (!s || typeof s !== 'object') return empty;
      if (!s.answers || typeof s.answers !== 'object') s.answers = {};
      if (!s.positions || typeof s.positions !== 'object') s.positions = {};
      return s;
    } catch (e) {
      return empty;
    }
  }
  var state = loadState();

  function saveState() {
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(state)); } catch (e) { /* stockage indisponible */ }
  }

  function getAnswer(q) {
    var a = state.answers[q.id];
    if (a && typeof a.chosen === 'string' && typeof a.ok === 'boolean') return a;
    return null;
  }

  /* ---- Données ---- */
  var DATA = window.AKARI_QCM_COMPLET;
  var modules = [];
  if (DATA && Array.isArray(DATA.modules)) {
    DATA.modules.forEach(function (m) {
      if (m && typeof m.id === 'string' && Array.isArray(m.questions)) modules.push(m);
    });
  }

  function renderFatal() {
    root.replaceChildren();
    root.appendChild(el('p', 'alert alert-danger',
      'Les questions du QCM complet ne sont pas chargées. Vérifiez que le fichier js/qcm-complet-data.js est présent avant le moteur.'));
  }
  if (!modules.length) { renderFatal(); return; }

  var qs = new URLSearchParams(location.search);
  var moduleParam = qs.get('module');

  var currentModule = null;
  var qMap = {};
  var topicList = [];

  var session = {
    filters: { topic: '', type: '', level: '', status: 'all' },
    mix: false,
    shuffled: null,
    displayOrder: {},
    missedOnly: null,
    order: [],
    index: 0,
    selected: -1,
    selectedQid: null,
    view: 'questions'
  };

  /* Éléments de la vue module */
  var stageEl = null, countEl = null, statsEl = null, statusEl = null;
  var bannerEl = null, liveEl = null, bilanBtn = null;
  var filterSelects = {};

  /* ---- Ordre et filtres ---- */
  function baseOrder() {
    var ids = currentModule.questions.map(function (q) { return q.id; });
    if (session.mix) {
      if (!session.shuffled || session.shuffled.length !== ids.length) session.shuffled = shuffle(ids);
      return session.shuffled.slice();
    }
    return ids;
  }

  function matches(q) {
    if (session.missedOnly && session.missedOnly.indexOf(q.id) === -1) return false;
    var f = session.filters;
    if (f.topic && q.topic !== f.topic) return false;
    if (f.type && q.type !== f.type) return false;
    if (f.level && String(q.level) !== String(f.level)) return false;
    var ans = getAnswer(q);
    if (f.status === 'never' && ans) return false;
    if (f.status === 'missed' && !(ans && !ans.ok)) return false;
    return true;
  }

  function filteredQids() {
    return baseOrder().filter(function (id) {
      var q = qMap[id];
      return q && matches(q);
    });
  }

  function applyFilters() {
    var prev = session.order[session.index] || null;
    session.order = filteredQids();
    var pos = prev ? session.order.indexOf(prev) : -1;
    session.index = pos >= 0 ? pos : 0;
  }

  function savePosition() {
    if (!currentModule) return;
    var qid = session.order[session.index] || null;
    state.positions[currentModule.id] = { qid: qid, index: session.index };
    saveState();
  }

  /* Options mélangées à l'affichage, ordre stable pour la session */
  function getDisplayOrder(q) {
    if (!session.displayOrder[q.id]) {
      var order = q.opts.map(function (_, i) { return i; });
      session.displayOrder[q.id] = shuffle(order);
    }
    return session.displayOrder[q.id];
  }

  /* ---- Écran de choix des modules ---- */
  function renderChooser(message) {
    currentModule = null;
    root.replaceChildren();
    var wrap = el('div', 'qc-chooser');
    if (message) {
      var msg = el('p', 'qc-status', message);
      msg.setAttribute('role', 'status');
      wrap.appendChild(msg);
    }
    wrap.appendChild(el('p', 'qc-intro',
      'Choisissez un module pour vous entraîner sur toutes ses questions. Vos réponses et votre position sont enregistrées dans ce navigateur.'));

    var grid = el('div', 'qc-modules');
    modules.forEach(function (m) {
      var total = m.questions.length;
      var done = 0, good = 0;
      m.questions.forEach(function (q) {
        var a = getAnswer(q);
        if (a) { done++; if (a.ok) good++; }
      });
      var isLink = total > 0;
      var card = el(isLink ? 'a' : 'div', 'qc-module-card');
      if (isLink) card.href = '?module=' + encodeURIComponent(m.id);
      else card.classList.add('is-disabled');
      card.setAttribute('data-mod', m.id);

      card.appendChild(el('span', 'qc-module-title', m.title || m.id));
      card.appendChild(el('span', 'qc-module-stat', plural(total, 'question')));
      card.appendChild(el('span', 'qc-module-stat', 'Faites : ' + done + ' / ' + total + ' · Justes : ' + good));

      var bar = el('div', 'qc-bar');
      bar.setAttribute('aria-hidden', 'true');
      var fill = el('div', 'qc-bar-fill');
      fill.style.width = (total ? Math.round(done / total * 100) : 0) + '%';
      bar.appendChild(fill);
      card.appendChild(bar);

      card.appendChild(el('span', 'qc-module-cta', !isLink ? 'Aucune question' : (done > 0 ? 'Continuer →' : 'Commencer →')));
      grid.appendChild(card);
    });
    wrap.appendChild(grid);
    root.appendChild(wrap);
  }

  /* ---- Ouverture d'un module ---- */
  function openModule(m, startIndex) {
    currentModule = m;
    qMap = {};
    topicList = [];
    m.questions.forEach(function (q) {
      qMap[q.id] = q;
      if (topicList.indexOf(q.topic) === -1) topicList.push(q.topic);
    });

    session.filters = { topic: '', type: '', level: '', status: 'all' };
    session.mix = false;
    session.shuffled = null;
    session.displayOrder = {};
    session.missedOnly = null;
    session.view = 'questions';
    session.selected = -1;
    session.selectedQid = null;
    session.order = filteredQids();

    var start = 0;
    if (typeof startIndex === 'number') {
      start = startIndex;
    } else {
      var saved = state.positions[m.id];
      if (saved && typeof saved === 'object') {
        if (saved.qid) {
          var byQid = session.order.indexOf(saved.qid);
          if (byQid >= 0) start = byQid;
          else if (typeof saved.index === 'number') start = saved.index;
        } else if (typeof saved.index === 'number') {
          start = saved.index;
        }
      }
    }
    if (session.order.length) {
      start = Math.max(0, Math.min(session.order.length - 1, start));
    } else {
      start = 0;
    }
    session.index = start;

    renderModuleView();
  }

  function syncFilterControls() {
    Object.keys(filterSelects).forEach(function (k) {
      filterSelects[k].value = session.filters[k];
    });
    var mix = document.getElementById('qc-mix');
    if (mix) mix.checked = session.mix;
  }

  function setStatus(message) {
    if (statusEl) statusEl.textContent = message || '';
  }

  function updateCount() {
    if (!countEl || !currentModule) return;
    var shown = session.order.length;
    countEl.textContent = plural(shown, 'question') + ' sur ' + currentModule.questions.length;
  }

  function updateModuleStats() {
    if (!statsEl || !currentModule) return;
    var total = currentModule.questions.length;
    var done = 0, good = 0;
    currentModule.questions.forEach(function (q) {
      var a = getAnswer(q);
      if (a) { done++; if (a.ok) good++; }
    });
    statsEl.textContent = plural(total, 'question') + ' · Faites : ' + done + ' · Justes : ' + good;
  }

  function renderBanner() {
    if (!bannerEl) return;
    bannerEl.replaceChildren();
    if (!session.missedOnly || !session.missedOnly.length) {
      bannerEl.hidden = true;
      return;
    }
    bannerEl.hidden = false;
    bannerEl.appendChild(el('span', null,
      'Session ciblée : ' + plural(session.missedOnly.length, 'erreur') + ' à refaire.'));
    var btn = el('button', 'qc-btn', 'Tout afficher');
    btn.type = 'button';
    btn.addEventListener('click', function () {
      session.missedOnly = null;
      session.view = 'questions';
      applyFilters();
      savePosition();
      updateCount();
      renderBanner();
      renderStage({ focusCard: true });
    });
    bannerEl.appendChild(btn);
  }

  /* ---- Vue d'un module (enveloppe + filtres) ---- */
  function renderModuleView() {
    var m = currentModule;
    root.replaceChildren();

    var wrap = el('div', 'qc-module');

    var head = el('div', 'qc-module-head');
    var back = el('a', 'qc-back', '← Tous les modules');
    back.href = location.pathname;
    head.appendChild(back);
    head.appendChild(el('h2', 'qc-module-title', m.title || m.id));
    statsEl = el('div', 'qc-stats');
    statsEl.id = 'qc-stats';
    head.appendChild(statsEl);
    wrap.appendChild(head);

    var filtersForm = el('form', 'qc-filters');
    filtersForm.setAttribute('aria-label', 'Filtres des questions');
    var grid = el('div', 'qc-filter-grid');
    filterSelects = {};

    function addSelect(id, labelText, options, filterKey) {
      var label = el('label', 'qc-field', labelText);
      label.htmlFor = id;
      var sel = document.createElement('select');
      sel.id = id;
      options.forEach(function (o) {
        var opt = document.createElement('option');
        opt.value = o.value;
        opt.textContent = o.label;
        sel.appendChild(opt);
      });
      sel.value = session.filters[filterKey];
      sel.addEventListener('change', function () {
        session.filters[filterKey] = sel.value;
        session.view = 'questions';
        session.missedOnly = null;
        applyFilters();
        savePosition();
        updateCount();
        renderBanner();
        renderStage();
      });
      filterSelects[filterKey] = sel;
      label.appendChild(sel);
      grid.appendChild(label);
    }

    var topicOpts = [{ value: '', label: 'Tous les thèmes' }];
    topicList.forEach(function (t) { topicOpts.push({ value: t, label: t }); });
    var typeOpts = [{ value: '', label: 'Tous les types' }];
    ['cours', 'syntaxe', 'affichage', 'erreur', 'cas'].forEach(function (t) {
      typeOpts.push({ value: t, label: TYPE_LABELS[t] });
    });
    var levelOpts = [
      { value: '', label: 'Tous les niveaux' },
      { value: '1', label: LEVEL_LABELS[1] },
      { value: '2', label: LEVEL_LABELS[2] },
      { value: '3', label: LEVEL_LABELS[3] }
    ];
    var statusOpts = [
      { value: 'all', label: 'Toutes' },
      { value: 'never', label: 'Jamais répondues' },
      { value: 'missed', label: 'Ratées' }
    ];
    addSelect('qc-f-topic', 'Thème', topicOpts, 'topic');
    addSelect('qc-f-type', 'Type', typeOpts, 'type');
    addSelect('qc-f-level', 'Niveau', levelOpts, 'level');
    addSelect('qc-f-status', 'État', statusOpts, 'status');

    var mixLabel = el('label', 'qc-check');
    mixLabel.htmlFor = 'qc-mix';
    var mixInput = document.createElement('input');
    mixInput.type = 'checkbox';
    mixInput.id = 'qc-mix';
    mixInput.checked = session.mix;
    mixInput.addEventListener('change', function () {
      session.mix = mixInput.checked;
      if (session.mix && !session.shuffled) {
        session.shuffled = shuffle(m.questions.map(function (q) { return q.id; }));
      }
      session.view = 'questions';
      session.missedOnly = null;
      applyFilters();
      savePosition();
      updateCount();
      renderBanner();
      renderStage();
    });
    mixLabel.appendChild(mixInput);
    mixLabel.appendChild(document.createTextNode('Mélanger les questions'));
    grid.appendChild(mixLabel);
    filtersForm.appendChild(grid);

    var fActions = el('div', 'qc-filter-actions');
    var redoBtn = el('button', 'qc-btn', 'Refaire mes erreurs');
    redoBtn.type = 'button';
    redoBtn.addEventListener('click', redoErrors);
    var resetBtn = el('button', 'qc-btn danger', 'Réinitialiser ce module');
    resetBtn.type = 'button';
    resetBtn.addEventListener('click', resetModule);
    bilanBtn = el('button', 'qc-btn', 'Bilan');
    bilanBtn.type = 'button';
    bilanBtn.addEventListener('click', function () {
      session.view = session.view === 'bilan' ? 'questions' : 'bilan';
      renderStage({ focusCard: session.view === 'bilan' });
    });
    fActions.append(redoBtn, resetBtn, bilanBtn);
    filtersForm.appendChild(fActions);
    filtersForm.addEventListener('submit', function (e) { e.preventDefault(); });
    wrap.appendChild(filtersForm);

    countEl = el('p', 'qc-count', '');
    countEl.id = 'qc-count';
    countEl.setAttribute('aria-live', 'polite');
    wrap.appendChild(countEl);

    statusEl = el('p', 'qc-status', '');
    statusEl.id = 'qc-status';
    statusEl.setAttribute('role', 'status');
    statusEl.setAttribute('aria-live', 'polite');
    wrap.appendChild(statusEl);

    bannerEl = el('div', 'qc-banner');
    bannerEl.id = 'qc-banner';
    bannerEl.hidden = true;
    wrap.appendChild(bannerEl);

    liveEl = el('p', 'visually-hidden', '');
    liveEl.id = 'qc-live';
    liveEl.setAttribute('role', 'status');
    liveEl.setAttribute('aria-live', 'polite');
    wrap.appendChild(liveEl);

    stageEl = el('div', 'qc-stage');
    stageEl.id = 'qc-stage';
    wrap.appendChild(stageEl);

    root.appendChild(wrap);
    updateModuleStats();
    updateCount();
    renderBanner();
    renderStage();
  }

  /* ---- Scène : question, état vide ou bilan ---- */
  function renderStage(opts) {
    opts = opts || {};
    if (bilanBtn) bilanBtn.textContent = session.view === 'bilan' ? 'Retour aux questions' : 'Bilan';
    if (!stageEl) return;
    stageEl.replaceChildren();

    if (session.view === 'bilan') {
      stageEl.appendChild(buildBilan());
    } else if (!session.order.length) {
      stageEl.appendChild(buildEmpty());
    } else {
      if (session.index < 0) session.index = 0;
      if (session.index >= session.order.length) session.index = session.order.length - 1;
      stageEl.appendChild(buildQuestion());
    }

    if (opts.focusCard) {
      scrollStageIntoView();
      var target = stageEl.querySelector('.qc-q-text, .qc-bilan-title, .qc-empty-text');
      if (target) {
        try { target.focus({ preventScroll: true }); } catch (err) { target.focus(); }
      }
    } else if (opts.focusAction) {
      var next = stageEl.querySelector('.qc-next');
      if (next) {
        try { next.focus({ preventScroll: true }); } catch (err) { next.focus(); }
      }
    }
  }

  function scrollStageIntoView() {
    if (!stageEl || !stageEl.scrollIntoView) return;
    var reduce = false;
    try { reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (err) { reduce = false; }
    try { stageEl.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'start' }); }
    catch (err) { stageEl.scrollIntoView(); }
  }

  function buildEmpty() {
    var box = el('div', 'qc-empty');
    var text = el('p', 'qc-empty-text', 'Aucune question ne correspond à ces filtres.');
    text.tabIndex = -1;
    box.appendChild(text);
    var btn = el('button', 'qc-btn', 'Effacer les filtres');
    btn.type = 'button';
    btn.addEventListener('click', function () {
      session.filters = { topic: '', type: '', level: '', status: 'all' };
      session.missedOnly = null;
      session.view = 'questions';
      syncFilterControls();
      applyFilters();
      savePosition();
      updateCount();
      renderBanner();
      renderStage({ focusCard: true });
    });
    box.appendChild(btn);
    return box;
  }

  function updateSelectionUI(card) {
    if (!card) return;
    var labels = card.querySelectorAll('.qc-option');
    for (var i = 0; i < labels.length; i++) {
      var orig = Number(labels[i].getAttribute('data-orig'));
      labels[i].classList.toggle('selected', orig === session.selected);
    }
    var validateBtn = card.querySelector('.qc-validate');
    if (validateBtn) validateBtn.disabled = session.selected < 0;
  }

  function selectOption(q, origIndex, card) {
    if (!card || getAnswer(q)) return;
    session.selected = origIndex;
    session.selectedQid = q.id;
    var radios = card.querySelectorAll('input[type="radio"]');
    for (var i = 0; i < radios.length; i++) {
      var r = radios[i];
      var on = Number(r.value) === origIndex;
      r.checked = on;
      if (on) {
        try { r.focus({ preventScroll: true }); } catch (err) { r.focus(); }
      }
    }
    updateSelectionUI(card);
  }

  function buildQuestion() {
    var qid = session.order[session.index];
    var q = qMap[qid];
    var ans = getAnswer(q);
    var locked = !!ans;
    var correctIdx = Number(q.a);
    var chosenIdx = -1;
    if (locked) {
      chosenIdx = q.opts.indexOf(ans.chosen);
      if (chosenIdx < 0 && ans.ok) chosenIdx = correctIdx;
    } else if (session.selectedQid !== q.id) {
      session.selectedQid = q.id;
      session.selected = -1;
    }

    var card = el('div', 'qc-card');
    card.id = 'qc-card';

    var top = el('div', 'qc-card-top');
    top.appendChild(el('span', 'qc-card-counter',
      'Question ' + (session.index + 1) + ' / ' + session.order.length));
    var badges = el('div', 'qc-badges');
    badges.appendChild(el('span', 'qc-badge topic', q.topic));
    badges.appendChild(el('span', 'qc-badge type', TYPE_LABELS[q.type] || q.type));
    badges.appendChild(el('span', 'qc-badge level level-' + q.level, LEVEL_LABELS[q.level] || ('Niveau ' + q.level)));
    top.appendChild(badges);
    card.appendChild(top);

    var progress = el('div', 'qc-progress');
    progress.setAttribute('role', 'progressbar');
    progress.setAttribute('aria-valuemin', '0');
    progress.setAttribute('aria-valuemax', String(session.order.length));
    progress.setAttribute('aria-valuenow', String(session.index + 1));
    progress.setAttribute('aria-label', 'Progression dans les questions filtrées');
    var progressFill = el('div', 'qc-progress-fill');
    progressFill.style.width = Math.round(((session.index + 1) / Math.max(1, session.order.length)) * 100) + '%';
    progress.appendChild(progressFill);
    card.appendChild(progress);

    var heading = el('h3', 'qc-q-text', q.q);
    heading.id = 'qc-q-text';
    heading.tabIndex = -1;
    card.appendChild(heading);

    if (q.code) {
      var pre = el('pre', 'qc-code', q.code);
      pre.tabIndex = 0;
      pre.setAttribute('aria-label', 'Code de la question');
      card.appendChild(pre);
    }

    var order = getDisplayOrder(q);
    var options = el('fieldset', 'qc-options');
    options.appendChild(el('legend', 'visually-hidden', 'Réponses possibles'));

    order.forEach(function (origIdx, displayPos) {
      var isCorrect = origIdx === correctIdx;
      var isChosen = locked && origIdx === chosenIdx;
      var label = el('label', 'qc-option');
      label.setAttribute('data-orig', String(origIdx));
      if (locked) {
        label.classList.add('locked');
        if (isCorrect) label.classList.add('correct');
        else if (isChosen) label.classList.add('incorrect');
      } else if (origIdx === session.selected) {
        label.classList.add('selected');
      }

      var radio = document.createElement('input');
      radio.type = 'radio';
      radio.name = 'qc-answer';
      radio.value = String(origIdx);
      radio.checked = locked ? isChosen : (origIdx === session.selected);
      radio.disabled = locked;
      radio.addEventListener('change', function () {
        if (locked) return;
        session.selected = origIdx;
        session.selectedQid = q.id;
        updateSelectionUI(card);
      });

      var letter = el('span', 'qc-option-letter', LETTERS.charAt(displayPos) || String(displayPos + 1));
      letter.setAttribute('aria-hidden', 'true');

      var text = el('span', 'qc-option-text', q.opts[origIdx]);
      if (locked) {
        if (isCorrect) text.appendChild(el('span', 'qc-mark', '✓ Bonne réponse'));
        else if (isChosen) text.appendChild(el('span', 'qc-mark', '✗ Votre réponse'));
      }

      label.append(radio, letter, text);
      options.appendChild(label);
    });
    card.appendChild(options);

    var feedback = el('div', 'qc-feedback');
    feedback.id = 'qc-feedback';
    if (locked) {
      feedback.classList.add(ans.ok ? 'correct' : 'incorrect');
      feedback.appendChild(el('strong', 'qc-verdict', ans.ok ? '✓ Bonne réponse.' : '✗ Réponse incorrecte.'));
      if (!ans.ok) {
        feedback.appendChild(el('span', 'qc-exp', 'Bonne réponse : ' + q.opts[correctIdx]));
      }
      feedback.appendChild(el('span', 'qc-exp', q.exp || ''));
      if (q.ref) feedback.appendChild(el('span', 'qc-ref', 'Référence : ' + q.ref));
    } else {
      feedback.classList.add('idle');
      feedback.appendChild(el('span', 'qc-hint', 'Choisissez une réponse (ou touche 1 à 4), puis validez.'));
    }
    card.appendChild(feedback);

    var actions = el('div', 'qc-actions');
    var prevBtn = el('button', 'qc-btn qc-prev', '← Précédent');
    prevBtn.type = 'button';
    prevBtn.disabled = session.index <= 0;
    prevBtn.addEventListener('click', goPrev);

    var validateBtn = el('button', 'qc-btn primary qc-validate', 'Valider ✓');
    validateBtn.type = 'button';
    validateBtn.hidden = locked;
    validateBtn.disabled = locked || session.selected < 0;
    validateBtn.addEventListener('click', validateAnswer);

    var nextBtn = el('button', 'qc-btn primary qc-next',
      session.index >= session.order.length - 1 ? 'Bilan →' : 'Suivant →');
    nextBtn.type = 'button';
    nextBtn.addEventListener('click', goNext);

    actions.append(prevBtn, validateBtn, el('span', 'qc-spacer'), nextBtn);
    card.appendChild(actions);

    var jumpForm = el('form', 'qc-jump');
    jumpForm.setAttribute('aria-label', 'Saut direct à une question');
    var jumpLabel = el('label', null, 'Aller à la question');
    jumpLabel.htmlFor = 'qc-jump';
    var jumpInput = document.createElement('input');
    jumpInput.type = 'number';
    jumpInput.id = 'qc-jump';
    jumpInput.min = '1';
    jumpInput.max = String(session.order.length);
    jumpInput.value = String(session.index + 1);
    jumpInput.setAttribute('inputmode', 'numeric');
    var jumpBtn = el('button', 'qc-btn', 'Aller');
    jumpBtn.type = 'submit';
    jumpForm.append(jumpLabel, jumpInput, jumpBtn);
    jumpForm.addEventListener('submit', function (e) {
      e.preventDefault();
      var n = parseInt(jumpInput.value, 10);
      if (!isFinite(n)) return;
      goTo(n - 1);
    });
    card.appendChild(jumpForm);

    return card;
  }

  /* ---- Navigation et validation ---- */
  function goPrev() {
    if (!session.order.length || session.index <= 0) return;
    session.view = 'questions';
    session.index--;
    session.selected = -1;
    session.selectedQid = null;
    savePosition();
    renderStage({ focusCard: true });
  }

  function goNext() {
    if (!session.order.length) return;
    if (session.index >= session.order.length - 1) {
      session.view = 'bilan';
      renderStage({ focusCard: true });
      return;
    }
    session.view = 'questions';
    session.index++;
    session.selected = -1;
    session.selectedQid = null;
    savePosition();
    renderStage({ focusCard: true });
  }

  function goTo(index) {
    if (!session.order.length) return;
    var i = Math.max(0, Math.min(session.order.length - 1, index));
    session.view = 'questions';
    session.index = i;
    session.selected = -1;
    session.selectedQid = null;
    savePosition();
    renderStage({ focusCard: true });
  }

  function validateAnswer() {
    if (!currentModule || session.view !== 'questions') return;
    var qid = session.order[session.index];
    var q = qMap[qid];
    if (!q || getAnswer(q)) return;
    if (session.selected < 0 || session.selected >= q.opts.length) return;

    var correctIdx = Number(q.a);
    var ok = session.selected === correctIdx;
    state.answers[q.id] = { chosen: q.opts[session.selected], ok: ok };
    session.selected = -1;
    session.selectedQid = null;
    savePosition();
    updateModuleStats();

    if (liveEl) {
      liveEl.textContent = (ok ? '✓ Bonne réponse. ' : '✗ Réponse incorrecte. Bonne réponse : ' + q.opts[correctIdx] + '. ')
        + (q.exp || '') + (q.ref ? ' Référence : ' + q.ref : '');
    }
    renderStage({ focusAction: true });
  }

  /* ---- Actions globales du module ---- */
  function redoErrors() {
    if (!currentModule) return;
    var missed = [];
    currentModule.questions.forEach(function (q) {
      var a = getAnswer(q);
      if (a && !a.ok) missed.push(q.id);
    });
    if (!missed.length) {
      setStatus('Aucune erreur à refaire pour ce module.');
      return;
    }
    if (!window.confirm('Effacer ' + (missed.length > 1 ? 'vos ' + missed.length + ' erreurs' : 'cette erreur') + ' pour ' + (missed.length > 1 ? 'les refaire' : 'la refaire') + ' ?')) return;

    missed.forEach(function (id) { delete state.answers[id]; });
    session.filters = { topic: '', type: '', level: '', status: 'all' };
    session.missedOnly = missed;
    session.view = 'questions';
    session.selected = -1;
    session.selectedQid = null;
    syncFilterControls();
    applyFilters();
    session.index = 0;
    savePosition();
    updateModuleStats();
    updateCount();
    renderBanner();
    setStatus(plural(missed.length, 'erreur') + (missed.length > 1 ? ' effacées' : ' effacée') + ' — à vous de les refaire.');
    renderStage({ focusCard: true });
  }

  function resetModule() {
    if (!currentModule) return;
    if (!window.confirm('Réinitialiser toute la progression de ce module (réponses et position) ?')) return;

    currentModule.questions.forEach(function (q) { delete state.answers[q.id]; });
    delete state.positions[currentModule.id];
    session.filters = { topic: '', type: '', level: '', status: 'all' };
    session.mix = false;
    session.shuffled = null;
    session.missedOnly = null;
    session.view = 'questions';
    session.selected = -1;
    session.selectedQid = null;
    syncFilterControls();
    applyFilters();
    session.index = 0;
    savePosition();
    updateModuleStats();
    updateCount();
    renderBanner();
    setStatus('Module réinitialisé.');
    renderStage({ focusCard: true });
  }

  /* ---- Bilan ---- */
  function buildBilan() {
    var m = currentModule;
    var box = el('div', 'qc-bilan');
    var title = el('h2', 'subsection-title qc-bilan-title', 'Bilan — ' + (m.title || m.id));
    title.tabIndex = -1;
    box.appendChild(title);

    var total = m.questions.length;
    var answered = 0, correct = 0, wrong = [];
    var topics = {};
    m.questions.forEach(function (q) {
      var t = topics[q.topic] || (topics[q.topic] = { total: 0, done: 0, ok: 0 });
      t.total++;
      var a = getAnswer(q);
      if (a) {
        answered++;
        t.done++;
        if (a.ok) { correct++; t.ok++; }
        else wrong.push(q);
      }
    });

    var summary = el('div', 'qc-bilan-summary');
    summary.appendChild(el('div', 'qc-score-big', correct + ' / ' + total));
    summary.appendChild(el('div', 'qc-score-sub',
      Math.round(total ? (correct / total) * 100 : 0) + ' % du module · Répondues : ' + answered + ' · Sans réponse : ' + (total - answered)));
    box.appendChild(summary);

    box.appendChild(el('h3', 'qc-subtitle', 'Score par thème'));
    var topicGrid = el('div', 'qc-topic-list');
    Object.keys(topics).forEach(function (name) {
      var t = topics[name];
      var pct = t.total ? Math.round((t.ok / t.total) * 100) : 0;
      var row = el('div', 'qc-topic-row');
      row.appendChild(el('span', 'qc-topic-name', name));
      row.appendChild(el('span', 'qc-topic-val', t.ok + ' / ' + t.total + ' · ' + pct + ' %'));
      var bar = el('div', 'qc-bar');
      bar.setAttribute('aria-hidden', 'true');
      var fill = el('div', 'qc-bar-fill');
      fill.style.width = pct + '%';
      bar.appendChild(fill);
      row.appendChild(bar);
      row.appendChild(el('span', 'qc-topic-val', 'Répondues : ' + t.done + ' / ' + t.total));
      topicGrid.appendChild(row);
    });
    box.appendChild(topicGrid);

    box.appendChild(el('h3', 'qc-subtitle', 'Questions ratées (' + wrong.length + ')'));
    if (!wrong.length) {
      box.appendChild(el('p', 'empty-note',
        answered ? 'Aucune erreur enregistrée. Bon travail.' : 'Aucune question répondue pour l’instant.'));
    } else {
      wrong.forEach(function (q) {
        var ans = getAnswer(q);
        var item = el('div', 'qc-missed-item');
        item.appendChild(el('h4', null, q.q));
        if (q.code) {
          var pre = el('pre', 'qc-code', q.code);
          pre.tabIndex = 0;
          item.appendChild(pre);
        }
        item.appendChild(el('p', 'qc-missed-ans', 'Votre réponse : ' + ans.chosen));
        item.appendChild(el('p', 'qc-missed-good', 'Bonne réponse : ' + q.opts[Number(q.a)]));
        item.appendChild(el('p', 'qc-missed-exp', (q.exp || '') + (q.ref ? ' (Référence : ' + q.ref + ')' : '')));
        box.appendChild(item);
      });
    }

    var acts = el('div', 'qc-actions');
    var backBtn = el('button', 'qc-btn primary', '← Retour aux questions');
    backBtn.type = 'button';
    backBtn.addEventListener('click', function () {
      session.view = 'questions';
      renderStage({ focusCard: true });
    });
    acts.appendChild(backBtn);
    if (wrong.length) {
      var redoBtn = el('button', 'qc-btn', 'Refaire mes erreurs');
      redoBtn.type = 'button';
      redoBtn.addEventListener('click', redoErrors);
      acts.appendChild(redoBtn);
    }
    box.appendChild(acts);
    return box;
  }

  /* ---- Clavier : 1-4 sélectionne, Entrée valide puis avance ---- */
  function isEditableTarget(t) {
    if (!t || !t.tagName) return false;
    var tag = t.tagName;
    if (tag === 'TEXTAREA' || tag === 'SELECT') return true;
    if (t.isContentEditable) return true;
    if (tag === 'INPUT') return t.type !== 'radio';
    return false;
  }

  function isButtonLike(t) {
    if (!t || !t.tagName) return false;
    var tag = t.tagName;
    return tag === 'BUTTON' || tag === 'A' || tag === 'SUMMARY';
  }

  document.addEventListener('keydown', function (e) {
    if (!currentModule || session.view !== 'questions') return;
    if (e.altKey || e.ctrlKey || e.metaKey || e.defaultPrevented) return;
    var target = e.target || document.activeElement;
    if (isEditableTarget(target) || isButtonLike(target)) return;
    var qid = session.order[session.index];
    var q = qid ? qMap[qid] : null;
    if (!q) return;

    var locked = !!getAnswer(q);
    var key = e.key;
    if (key.length === 1 && key >= '1' && key <= '4') {
      if (locked) return;
      var order = getDisplayOrder(q);
      var pos = parseInt(key, 10) - 1;
      if (pos < 0 || pos >= order.length) return;
      var card = document.getElementById('qc-card');
      if (!card) return;
      selectOption(q, order[pos], card);
      e.preventDefault();
      return;
    }
    if (key === 'Enter') {
      if (!locked) {
        if (session.selected >= 0) {
          e.preventDefault();
          validateAnswer();
        }
      } else {
        e.preventDefault();
        goNext();
      }
    }
  });

  /* ---- Démarrage ---- */
  var requested = null;
  modules.forEach(function (m) { if (m.id === moduleParam) requested = m; });
  if (requested) openModule(requested);
  else renderChooser(moduleParam ? 'Module « ' + moduleParam + ' » introuvable. Choisissez-en un ci-dessous.' : '');
})();
