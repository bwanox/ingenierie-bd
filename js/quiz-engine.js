/**
 * Akari quiz engine — shared by Quizzes, Examens blancs and QCM.
 * Modes (from #runner[data-mode] + query string):
 *   chapter : ?chap=<id>            untimed, instant feedback per question
 *   examen  : ?mode=examen          random 20Q, 20 min, correction at the end
 *   mock    : ?id=<1|2|3>           timed (data), no instant feedback, correction
 *   qcm     : ?set=syntaxe|concepts|trouble|srs  instant feedback (+ SRS requeue)
 * Results are stored in localStorage "akari-results"; QCM mastery in "akari-qcm-srs".
 */
(function () {
  'use strict';
  var runner = document.getElementById('runner');
  if (!runner || !window.AKARI_QUIZ) return;
  var DATA = window.AKARI_QUIZ;
  var qs = new URLSearchParams(location.search);
  var mode = runner.dataset.mode || 'chapter';
  if (qs.get('mode') === 'examen') mode = 'examen'; /* quizzes/quiz.html?mode=examen */
  var instant = (mode === 'chapter' || mode === 'qcm');

  var $ = function (s) { return runner.querySelector(s); };
  var shuffle = function (arr) {
    var a = arr.slice();
    for (var i = a.length - 1; i > 0; i--) { var j = Math.floor(Math.random() * (i + 1)); var t = a[i]; a[i] = a[j]; a[j] = t; }
    return a;
  };
  var store = {
    get: function (k, d) { try { var v = JSON.parse(localStorage.getItem(k)); return v == null ? d : v; } catch (e) { return d; } },
    set: function (k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* storage unavailable */ } }
  };
  var chapTitle = {};
  DATA.chapters.forEach(function (c) { chapTitle[c.id] = c.title; });
  var modLabel = { plsql: 'PL/SQL', objet: 'Objet-relationnel', tp: 'TP', multimedia: 'Multimédia' };

  /* ---- Resolve the question list for this session ---- */
  var title = '', ref = '', type = '', minutes = 0, qids = [];
  function byChapter(chap) { return (DATA.byChapter[chap] || []).slice(); }
  if (mode === 'chapter') {
    var chap = qs.get('chap') || '';
    if (!chapTitle[chap]) { fail('Chapitre introuvable. Choisissez un quiz dans le hub Quizzes.'); return; }
    title = 'Quiz — ' + chapTitle[chap]; ref = chap; type = 'chapter'; qids = byChapter(chap);
  } else if (mode === 'examen') {
    title = 'Mode examen — 20 questions aléatoires'; ref = 'mode-examen'; type = 'examen-rapide'; minutes = 20;
    qids = shuffle(Object.keys(DATA.questions)).slice(0, 20);
  } else if (mode === 'mock') {
    var ex = DATA.exams[qs.get('id') || ''];
    if (!ex) { fail('Examen introuvable. Choisissez un examen blanc dans la section Examens.'); return; }
    title = ex.title; ref = ex.id; type = 'examen-blanc'; minutes = ex.minutes; qids = ex.qids.slice();
  } else if (mode === 'qcm') {
    var set = qs.get('set') || 'concepts';
    type = 'qcm'; ref = set;
    if (set === 'srs') {
      var srs = store.get('akari-qcm-srs', {});
      qids = Object.keys(DATA.questions).sort(function (a, b) {
        var sa = srs[a] ? srs[a].ok / Math.max(1, srs[a].n) : 0.5;
        var sb = srs[b] ? srs[b].ok / Math.max(1, srs[b].n) : 0.5;
        return sa - sb;
      }).slice(0, 15);
      title = 'QCM — Répétition espacée (vos points faibles)';
    } else {
      if (!DATA.sets[set]) { fail('Série QCM introuvable.'); return; }
      qids = shuffle(DATA.sets[set]).slice(0, 20); /* sessions de 20 questions, ordre aléatoire à chaque passage */
      title = 'QCM — ' + ({ syntaxe: 'Syntaxe', concepts: 'Concepts', trouble: 'Dépannage (troubleshooting)' }[set] || set);
    }
  } else { fail('Mode de quiz inconnu.'); return; }

  function fail(msg) {
    var p = document.createElement('p');
    p.className = 'alert alert-danger';
    p.textContent = msg;
    runner.replaceChildren(p);
  }

  /* Session items: options shuffled once, correct index remapped */
  var isSrs = (mode === 'qcm');
  var items = qids.map(function (qid) {
    var q = DATA.questions[qid];
    var opts = q.opts.map(function (t, i) { return { t: t, ok: i === q.a }; });
    opts = shuffle(opts);
    return { qid: qid, q: q.q, exp: q.exp, chap: q.chap, module: q.module,
             opts: opts, answer: null, locked: false, requeued: false, isReview: false };
  });
  var idx = 0, submitted = false, timerId = null, startAt = Date.now();
  var answered = function () { return items.filter(function (it) { return it.answer !== null; }).length; };
  var scoreNow = function () { return items.filter(function (it) { return it.answer !== null && it.opts[it.answer].ok; }).length; };

  var titleEl = $('#runner-title'), timerEl = $('#runner-timer'), countEl = $('#runner-count'),
      liveEl = $('#runner-live'), barEl = $('#runner-bar-fill'), formEl = $('#runner-form'),
      legendEl = $('#q-text'), optsEl = $('#q-opts'), tagEl = $('#q-tag'),
      feedbackEl = $('#q-feedback'), prevBtn = $('#btn-prev'), nextBtn = $('#btn-next'),
      validateBtn = $('#btn-validate'), finishBtn = $('#btn-finish'), navEl = $('#runner-nav'),
      actionsEl = $('#runner-actions'), srsNote = $('#srs-note');
  titleEl.textContent = title;
  document.title = title + ' | Akari';

  if (minutes > 0) {
    timerEl.hidden = false;
    var left = minutes * 60;
    var tick = function () {
      var m = Math.floor(left / 60), s = left % 60;
      timerEl.textContent = '⏱ ' + (m < 10 ? '0' : '') + m + ':' + (s < 10 ? '0' : '') + s;
      timerEl.classList.toggle('low', left <= 120);
      if (left <= 0) submit(true);
      left--;
    };
    tick();
    timerId = setInterval(tick, 1000);
  }

  function render() {
    var it = items[idx];
    if (!it) return;
    var q = DATA.questions[it.qid];
    tagEl.textContent = (modLabel[it.module] || it.module) + ' · ' + (chapTitle[it.chap] || it.chap) + (it.isReview ? ' · révision SRS' : '');
    legendEl.textContent = 'Q' + (idx + 1) + '. ' + it.q;
    countEl.textContent = 'Question ' + (idx + 1) + ' / ' + items.length;
    barEl.style.width = Math.round(((idx + 1) / items.length) * 100) + '%';
    /* options */
    optsEl.replaceChildren();
    it.opts.forEach(function (opt, i) {
      var lab = document.createElement('label');
      lab.className = 'qcm-option' + (it.answer === i ? ' selected' : '') +
        (it.locked && opt.ok ? ' correct' : '') +
        (it.locked && it.answer === i && !opt.ok ? ' incorrect' : '') + (it.locked ? ' locked' : '');
      var radio = document.createElement('input');
      radio.type = 'radio'; radio.name = 'q'; radio.value = i;
      radio.checked = (it.answer === i);
      radio.disabled = it.locked || submitted;
      radio.addEventListener('change', function () { it.answer = i; renderSelection(); });
      var letter = document.createElement('span');
      letter.className = 'q-opt-letter'; letter.setAttribute('aria-hidden', 'true');
      letter.textContent = 'ABCD'[i] || (i + 1);
      var txt = document.createElement('span');
      txt.textContent = opt.t;
      lab.append(radio, letter, txt);
      optsEl.appendChild(lab);
    });
    /* feedback (instant modes) */
    feedbackEl.className = 'quiz-feedback' + (it.locked ? ' show ' + (it.opts[it.answer] && it.opts[it.answer].ok ? 'correct' : 'incorrect') : '');
    if (it.locked && it.answer !== null) {
      feedbackEl.textContent = (it.opts[it.answer].ok ? '✓ Bonne réponse. ' : '✗ Pas tout à fait. ') + it.exp;
    } else { feedbackEl.textContent = ''; }
    /* buttons */
    prevBtn.disabled = idx === 0;
    validateBtn.hidden = !(instant && !it.locked);
    validateBtn.disabled = it.answer === null;
    var last = idx === items.length - 1;
    nextBtn.textContent = last ? 'Terminer ✓' : 'Suivant →';
    nextBtn.hidden = false;
    nextBtn.disabled = instant && !it.locked && it.answer === null;
    finishBtn.hidden = false; /* toujours pouvoir terminer (séries QCM longues) */
    liveEl.textContent = instant ? ('Score : ' + scoreNow() + ' / ' + answered()) : '';
    renderNav();
    var first = optsEl.querySelector('input:not(:disabled)');
    if (first) first.focus({ preventScroll: true });
  }
  function renderSelection() { render(); }
  function renderNav() {
    navEl.replaceChildren();
    if (instant) return;
    items.forEach(function (it, i) {
      var b = document.createElement('button');
      b.type = 'button'; b.textContent = i + 1;
      b.className = (i === idx ? 'current ' : '') + (it.answer !== null ? 'answered' : '');
      b.setAttribute('aria-label', 'Question ' + (i + 1) + (it.answer !== null ? ' (répondue)' : ''));
      b.addEventListener('click', function () { idx = i; render(); });
      navEl.appendChild(b);
    });
  }

  function recordSrs(it, ok) {
    if (!isSrs) return;
    var srs = store.get('akari-qcm-srs', {});
    var cur = srs[it.qid] || { ok: 0, n: 0 };
    cur.n++; if (ok) cur.ok++;
    srs[it.qid] = cur;
    store.set('akari-qcm-srs', srs);
  }

  validateBtn.addEventListener('click', function () {
    var it = items[idx];
    if (!it || it.locked || it.answer === null) return;
    it.locked = true;
    var ok = it.opts[it.answer].ok;
    recordSrs(it, ok);
    /* Spaced repetition: a missed question comes back once at the end of the session */
    if (isSrs && !ok && !it.isReview && !it.requeued) {
      it.requeued = true;
      items.push({ qid: it.qid, q: it.q, exp: it.exp, chap: it.chap, module: it.module,
                   opts: items[idx].opts, answer: null, locked: false, requeued: true, isReview: true });
      if (srsNote) srsNote.textContent = '↺ Cette question reviendra en révision espacée à la fin de la série.';
    }
    render();
  });
  prevBtn.addEventListener('click', function () { if (idx > 0) { idx--; render(); } });
  nextBtn.addEventListener('click', function () {
    if (idx < items.length - 1) { idx++; render(); } else { submit(false); }
  });
  finishBtn.addEventListener('click', function () { submit(false); });
  formEl.addEventListener('submit', function (e) { e.preventDefault(); });

  function submit(auto) {
    if (submitted) return;
    var missing = items.filter(function (it) { return it.answer === null; }).length;
    if (!auto && missing > 0 && !instant) {
      if (!window.confirm(missing + ' question(s) sans réponse. Terminer quand même ?')) return;
    }
    submitted = true;
    if (timerId) clearInterval(timerId);
    /* unique questions for scoring (SRS reviews excluded from the headline score) */
    var scored = items.filter(function (it) { return !it.isReview; });
    var score = scored.filter(function (it) { return it.answer !== null && it.opts[it.answer].ok; }).length;
    var byModule = {}, missed = [];
    scored.forEach(function (it) {
      var m = byModule[it.module] || { ok: 0, n: 0 };
      m.n++;
      if (it.answer !== null && it.opts[it.answer].ok) m.ok++; else missed.push(it.qid);
      byModule[it.module] = m;
    });
    var hist = store.get('akari-results', []);
    hist.unshift({ t: Date.now(), type: type, ref: ref, label: title, score: score, total: scored.length, byModule: byModule, missed: missed, seconds: Math.round((Date.now() - startAt) / 1000) });
    store.set('akari-results', hist.slice(0, 50));
    renderResults(scored, score, byModule, auto);
  }

  function renderResults(scored, score, byModule, auto) {
    runner.replaceChildren();
    var wrap = document.createElement('div');

    var sum = document.createElement('div');
    sum.className = 'result-summary';
    var pct = scored.length ? Math.round((score / scored.length) * 100) : 0;
    var sc = document.createElement('p'); sc.className = 'result-score'; sc.textContent = score + ' / ' + scored.length;
    var vd = document.createElement('p'); vd.className = 'result-verdict';
    vd.textContent = (auto ? 'Temps écoulé — ' : '') +
      (pct >= 80 ? 'Excellent travail 🎉' : pct >= 60 ? 'Bon travail, continuez ainsi.' : pct >= 40 ? 'En progrès — revoyez les corrections ci-dessous.' : 'Révisez les fiches et les chapitres concernés, puis retentez.');
    var pctEl = document.createElement('p'); pctEl.textContent = pct + ' % de bonnes réponses';
    sum.append(sc, vd, pctEl);
    wrap.appendChild(sum);

    var mods = document.createElement('div'); mods.className = 'module-scores';
    Object.keys(byModule).forEach(function (m) {
      var d = document.createElement('div'); d.className = 'module-score';
      var st = document.createElement('strong'); st.textContent = modLabel[m] || m;
      var v = document.createElement('span');
      v.textContent = byModule[m].ok + ' / ' + byModule[m].n + ' (' + Math.round((byModule[m].n ? byModule[m].ok / byModule[m].n : 0) * 100) + ' %)';
      d.append(st, v); mods.appendChild(d);
    });
    wrap.appendChild(mods);

    var h = document.createElement('h2'); h.className = 'subsection-title'; h.textContent = 'Correction détaillée';
    wrap.appendChild(h);
    scored.forEach(function (it, i) {
      var good = it.answer !== null && it.opts[it.answer].ok;
      var card = document.createElement('div');
      card.className = 'correction-item ' + (good ? 'good' : 'bad');
      var qh = document.createElement('h4'); qh.textContent = 'Q' + (i + 1) + '. ' + it.q;
      var your = document.createElement('p'); your.className = 'corr-line';
      your.textContent = 'Votre réponse : ' + (it.answer === null ? '— (sans réponse)' : it.opts[it.answer].t);
      var corr = document.createElement('p'); corr.className = 'corr-line';
      var okOpt = it.opts.filter(function (o) { return o.ok; })[0];
      corr.textContent = 'Bonne réponse : ' + (okOpt ? okOpt.t : '');
      var exp = document.createElement('p'); exp.className = 'corr-exp';
      var est = document.createElement('strong'); est.textContent = 'Explication — ';
      exp.append(est, document.createTextNode(it.exp + ' · Chapitre : ' + (chapTitle[it.chap] || it.chap)));
      card.append(qh, your, corr, exp);
      wrap.appendChild(card);
    });

    var acts = document.createElement('div'); acts.className = 'runner-actions';
    var again = document.createElement('a'); again.className = 'btn-platform'; again.href = location.pathname + location.search; again.textContent = '↺ Refaire cette session';
    var hub = document.createElement('a'); hub.className = 'btn-platform ghost';
    hub.href = mode === 'mock' ? '../examens/index.html' : mode === 'qcm' ? 'index.html' : 'index.html';
    hub.textContent = '← Retour au hub';
    acts.append(again, hub);
    wrap.appendChild(acts);
    runner.appendChild(wrap);
    sum.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  render();
})();
