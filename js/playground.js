/**
 * Code playground: a "▶ Essayer" button on every code block opens an editable
 * modal with a *simulated* run (no Oracle server is contacted). The simulator
 * understands DBMS_OUTPUT.PUT_LINE with literals, simple `:=` assignments,
 * `||` concatenation and FOR i IN a..b loops; anything else is reported as
 * not determined by the simulation.
 */
(function () {
  'use strict';

  function simulate(code) {
    var out = [];
    var vars = {};       // name (lowercase) -> value (string|number)
    var loops = {};      // loop var (lowercase) -> [lo, hi]
    var lines = code.split('\n');

    lines.forEach(function (raw) {
      var line = raw.trim();
      // loopless FOR bounds are recorded even inside other blocks
      var forMatch = line.match(/FOR\s+(\w+)\s+IN\s+(-?\d+)\s*\.\.\s*(-?\d+)/i);
      if (forMatch) loops[forMatch[1].toLowerCase()] = [parseInt(forMatch[2], 10), parseInt(forMatch[3], 10)];

      // simple assignments: name := expr;  |  name TYPE := expr;
      var assign = /^DBMS_OUTPUT/i.test(line) ? null
        : line.match(/\b(\w+)(?:\s+(?:NUMBER|VARCHAR2?|CHAR|DATE|BOOLEAN|PLS_INTEGER|BINARY_INTEGER|INTEGER)(?:\s*\([^)]*\))?)?\s*:=\s*([^;]+);?/i);
      if (assign && !/^SELECT/i.test(assign[2])) {
        var val = resolveExpr(assign[2], vars, null);
        if (val !== null) vars[assign[1].toLowerCase()] = val;
      }

      var put = line.match(/DBMS_OUTPUT\.PUT_LINE\s*\(([\s\S]+?)\)\s*;/i);
      if (put) {
        var arg = put[1].trim();
        var loopVar = arg.toLowerCase();
        if (loops[loopVar] && /^\w+$/.test(arg)) {
          var range = loops[loopVar];
          for (var n = range[0]; n <= range[1] && out.length < 50; n++) out.push(String(n));
        } else {
          var resolved = resolveExpr(arg, vars, loops);
          out.push(resolved === null ? '« ' + arg + ' » (non déterminé par la simulation)' : String(resolved));
        }
      }
    });

    if (!out.length && /\bSELECT\b/i.test(code)) {
      out.push('Requête exécutée (simulation) : les lignes correspondantes seraient affichées dans SQL Developer.');
    }
    if (!out.length) out.push('Aucune sortie simulable : le bloc ne contient pas de DBMS_OUTPUT.PUT_LINE.');
    return out.slice(0, 50).join('\n');
  }

  function resolveExpr(expr, vars, loops) {
    expr = expr.trim().replace(/;$/, '');
    var parts = expr.split('||');
    if (parts.length > 1) {
      var joined = '';
      for (var i = 0; i < parts.length; i++) {
        var v = resolveExpr(parts[i], vars, loops);
        if (v === null) return null;
        joined += v;
      }
      return joined;
    }
    var str = expr.match(/^'(.*)'$/);
    if (str) return str[1].replace(/''/g, "'");
    if (/^[0-9+\-*/().\s]+$/.test(expr)) {
      try { return Function('"use strict"; return (' + expr + ')')(); } catch (e) { return null; }
    }
    if (loops && loops[expr.toLowerCase()] && /^\w+$/.test(expr)) return expr; // handled by caller normally
    var name = expr.toLowerCase();
    if (Object.prototype.hasOwnProperty.call(vars, name)) return vars[name];
    return null;
  }

  function openPlayground(code) {
    if (!window.AkariOpenModal) return;
    var m = window.AkariOpenModal('Playground PL/SQL — simulation', { wide: true });
    var editor = document.createElement('textarea');
    editor.className = 'playground-editor';
    editor.value = code;
    editor.setAttribute('aria-label', 'Code PL/SQL éditable');
    editor.setAttribute('spellcheck', 'false');
    var actions = document.createElement('div');
    actions.className = 'playground-actions';
    var runBtn = document.createElement('button');
    runBtn.type = 'button';
    runBtn.className = 'btn-action primary';
    runBtn.textContent = '▶ Exécuter (simulation)';
    var copyBtn = document.createElement('button');
    copyBtn.type = 'button';
    copyBtn.className = 'btn-action';
    copyBtn.textContent = 'Copier le code';
    actions.appendChild(runBtn);
    actions.appendChild(copyBtn);
    var output = document.createElement('output');
    output.className = 'playground-output';
    output.setAttribute('aria-live', 'polite');
    output.setAttribute('aria-label', 'Résultat simulé');
    var note = document.createElement('p');
    note.className = 'sim-note';
    note.textContent = 'Simulation locale : aucun serveur Oracle n\u2019est utilisé. Pour le vrai résultat, exécutez ce code dans SQL Developer (Oracle 21c XE).';
    m.body.appendChild(editor);
    m.body.appendChild(actions);
    m.body.appendChild(output);
    m.body.appendChild(note);

    runBtn.addEventListener('click', function () { output.textContent = simulate(editor.value); });
    copyBtn.addEventListener('click', function () {
      function done(ok) { if (window.AkariToast) window.AkariToast(ok ? 'Code copié' : 'Copie impossible', !ok); }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(editor.value).then(function () { done(true); }, function () { done(false); });
      } else { done(false); }
    });
    editor.focus();
  }

  document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('.code-block').forEach(function (block) {
      var header = block.querySelector('.code-header');
      if (!header || block.querySelector('.btn-try-code')) return;
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'copy-code-btn btn-try-code';
      btn.textContent = '▶ Essayer';
      btn.setAttribute('aria-label', 'Ouvrir le code dans le playground (simulation)');
      var copyBtn = header.querySelector('.copy-code-btn');
      if (copyBtn) copyBtn.parentNode.insertBefore(btn, copyBtn.nextSibling);
      else header.appendChild(btn);
    });
    document.addEventListener('click', function (e) {
      var btn = e.target.closest ? e.target.closest('.btn-try-code') : null;
      if (!btn) return;
      var codeEl = btn.closest('.code-block') && btn.closest('.code-block').querySelector('code');
      if (codeEl) openPlayground(codeEl.textContent);
    });
  });
})();
