/* Simulateur local de collections Oracle (VARRAY / table imbriquée).
   Fonctions pures exportées pour les tests Node ; l'interface est optionnelle. */
(function (global) {
  'use strict';

  function clone(state) {
    return {
      kind: state.kind,
      limit: state.limit,
      slots: state.slots.slice(),
      deleted: state.deleted.slice()
    };
  }

  function createState(kind) {
    var isVarray = kind === 'varray';
    return {
      kind: isVarray ? 'varray' : 'nested',
      limit: isVarray ? 5 : null,
      slots: [10, null, 30],
      deleted: [false, false, false]
    };
  }

  function count(state) {
    var n = 0;
    for (var i = 0; i < state.slots.length; i++) {
      if (!state.deleted[i]) n++;
    }
    return n;
  }

  function first(state) {
    for (var i = 0; i < state.slots.length; i++) {
      if (!state.deleted[i]) return i + 1;
    }
    return null;
  }

  function last(state) {
    for (var i = state.slots.length - 1; i >= 0; i--) {
      if (!state.deleted[i]) return i + 1;
    }
    return null;
  }

  function limit(state) {
    return state.kind === 'varray' ? state.limit : null;
  }

  function exists(state, n) {
    return Number.isInteger(n) && n >= 1 && n <= state.slots.length && !state.deleted[n - 1];
  }

  function extend(state, value) {
    var next = clone(state);
    if (next.kind === 'varray' && next.slots.length >= next.limit) {
      return { ok: false, state: state, error: 'ORA-06532 : EXTEND impossible, VARRAY plein (limite ' + next.limit + ').' };
    }
    next.slots.push(value === '' || value === undefined ? null : value);
    next.deleted.push(false);
    return { ok: true, state: next };
  }

  function trim(state) {
    if (state.slots.length === 0) {
      return { ok: false, state: state, error: 'ORA-06533 : TRIM impossible, collection vide.' };
    }
    var next = clone(state);
    next.slots.pop();
    next.deleted.pop();
    return { ok: true, state: next };
  }

  function deleteAt(state, n) {
    if (state.kind === 'varray') {
      return { ok: false, state: state, error: 'DELETE(n) est interdit sur un VARRAY : utilisez TRIM ou DELETE (sans argument).' };
    }
    if (!Number.isInteger(n) || n < 1 || n > state.slots.length) {
      return { ok: true, state: state, message: 'Aucun élément à l’indice demandé : comme Oracle, DELETE(n) ne fait rien.' };
    }
    if (state.deleted[n - 1]) {
      return { ok: true, state: state, message: 'Élément déjà supprimé : aucun effet.' };
    }
    var next = clone(state);
    next.deleted[n - 1] = true;
    return { ok: true, state: next };
  }

  function deleteAll(state) {
    var next = clone(state);
    next.slots = [];
    next.deleted = [];
    return { ok: true, state: next };
  }

  function reset(kind) {
    return createState(kind);
  }

  function parseValue(raw) {
    var s = String(raw == null ? '' : raw).trim();
    if (s === '') return null;
    if (/^-?\d+$/.test(s)) return Number(s);
    return s;
  }

  function initLab() {
    var root = document.getElementById('collection-lab');
    if (!root) return;
    var kindInputs = root.querySelectorAll('input[name="lab-kind"]');
    var valueInput = root.getElementById ? root.getElementById('lab-value') : document.getElementById('lab-value');
    var indexInput = document.getElementById('lab-index');
    var extendBtn = document.getElementById('lab-extend');
    var trimBtn = document.getElementById('lab-trim');
    var deleteAtBtn = document.getElementById('lab-delete-at');
    var deleteAllBtn = document.getElementById('lab-delete-all');
    var resetBtn = document.getElementById('lab-reset');
    var slotsEl = document.getElementById('lab-slots');
    var statusEl = document.getElementById('lab-status');
    var noteEl = document.getElementById('lab-delete-note');
    var countEl = document.getElementById('lab-count');
    var firstEl = document.getElementById('lab-first');
    var lastEl = document.getElementById('lab-last');
    var limitEl = document.getElementById('lab-limit');
    var existsEl = document.getElementById('lab-exists');
    var state = createState('nested');

    function currentKind() {
      for (var i = 0; i < kindInputs.length; i++) {
        if (kindInputs[i].checked) return kindInputs[i].value;
      }
      return 'nested';
    }

    function setStatus(message, isError) {
      statusEl.textContent = message || '';
      statusEl.classList.toggle('is-error', !!isError);
    }

    function renderSlots() {
      slotsEl.innerHTML = '';
      if (!state.slots.length) {
        var empty = document.createElement('p');
        empty.className = 'lab-empty';
        empty.textContent = 'Collection vide (COUNT = 0).';
        slotsEl.appendChild(empty);
        return;
      }
      var list = document.createElement('ol');
      list.className = 'lab-slot-list';
      list.setAttribute('aria-label', 'Éléments de la collection, index de 1 à ' + state.slots.length);
      for (var i = 0; i < state.slots.length; i++) {
        var li = document.createElement('li');
        li.className = 'lab-slot' + (state.deleted[i] ? ' deleted' : '');
        var idx = document.createElement('span');
        idx.className = 'lab-slot-index';
        idx.textContent = String(i + 1);
        var val = document.createElement('span');
        val.className = 'lab-slot-value';
        if (state.deleted[i]) val.textContent = '— supprimé';
        else if (state.slots[i] === null) val.textContent = 'NULL';
        else val.textContent = String(state.slots[i]);
        li.appendChild(idx);
        li.appendChild(val);
        list.appendChild(li);
      }
      slotsEl.appendChild(list);
    }

    function renderMetrics() {
      var n = parseInt(indexInput.value, 10);
      countEl.textContent = String(count(state));
      firstEl.textContent = first(state) === null ? 'NULL' : String(first(state));
      lastEl.textContent = last(state) === null ? 'NULL' : String(last(state));
      limitEl.textContent = limit(state) === null ? 'NULL' : String(limit(state));
      existsEl.textContent = 'EXISTS(' + (Number.isInteger(n) ? n : '?') + ') = ' + (exists(state, n) ? 'TRUE' : 'FALSE');
    }

    function render() {
      var isVarray = state.kind === 'varray';
      deleteAtBtn.disabled = isVarray;
      deleteAtBtn.setAttribute('aria-disabled', isVarray ? 'true' : 'false');
      noteEl.textContent = isVarray
        ? 'DELETE(n) est interdit sur un VARRAY : le bouton est désactivé. Utilisez TRIM ou DELETE (sans argument).'
        : 'DELETE(n) supprime l’élément à l’indice n ; la case reste visible comme trou.';
      renderSlots();
      renderMetrics();
    }

    for (var i = 0; i < kindInputs.length; i++) {
      kindInputs[i].addEventListener('change', function () {
        state = createState(currentKind());
        setStatus('Collection réinitialisée : ' + (state.kind === 'varray' ? 'VARRAY(5)' : 'table imbriquée') + '.');
        render();
      });
    }

    extendBtn.addEventListener('click', function () {
      var res = extend(state, parseValue(valueInput.value));
      if (!res.ok) { setStatus(res.error, true); return; }
      state = res.state;
      setStatus('EXTEND : valeur ajoutée.');
      render();
    });

    trimBtn.addEventListener('click', function () {
      var res = trim(state);
      if (!res.ok) { setStatus(res.error, true); return; }
      state = res.state;
      setStatus('TRIM : dernier emplacement interne supprimé.');
      render();
    });

    deleteAtBtn.addEventListener('click', function () {
      var res = deleteAt(state, parseInt(indexInput.value, 10));
      if (!res.ok) { setStatus(res.error, true); return; }
      state = res.state;
      setStatus(res.message || 'DELETE(n) : élément supprimé (trou conservé).');
      render();
    });

    deleteAllBtn.addEventListener('click', function () {
      state = deleteAll(state).state;
      setStatus('DELETE : collection vidée (taille interne 0).');
      render();
    });

    resetBtn.addEventListener('click', function () {
      state = reset(currentKind());
      setStatus('Réinitialisé : [10, NULL, 30].');
      render();
    });

    indexInput.addEventListener('input', renderMetrics);
    render();
  }

  if (typeof document !== 'undefined') {
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', initLab);
    else initLab();
  }

  var api = {
    createState: createState,
    count: count,
    first: first,
    last: last,
    limit: limit,
    exists: exists,
    extend: extend,
    trim: trim,
    deleteAt: deleteAt,
    deleteAll: deleteAll,
    reset: reset
  };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  global.AkariCollectionLab = api;
})(typeof window !== 'undefined' ? window : globalThis);
