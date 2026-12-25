/**
 * Course extras: learning objectives + time/difficulty badges per chapter,
 * home-card badges + progress, print-fiche button, glossary filter.
 * Data derives from each chapter's own headings/content (no new course facts).
 */
(function () {
  'use strict';
  var DATA = {
    'cours-plsql-1-bases.html': { min: 25, lvl: 'Débutant', sec: 'plsql', obj: ['Décrire un bloc PL/SQL (DECLARE / BEGIN / EXCEPTION / END)', 'Déclarer des variables avec %TYPE et %ROWTYPE', 'Utiliser SELECT … INTO et ses exceptions NO_DATA_FOUND / TOO_MANY_ROWS'] },
    'cours-plsql-2-structures.html': { min: 30, lvl: 'Débutant', sec: 'plsql', obj: ['Choisir entre IF, CASE et les boucles LOOP / FOR / WHILE', 'Sortir d\'une boucle avec EXIT [WHEN …]', 'Écrire le programme de l\'exercice 2 (années 2022–2035)'] },
    'cours-plsql-3-curseurs.html': { min: 30, lvl: 'Intermédiaire', sec: 'plsql', obj: ['Déclarer, ouvrir, lire (FETCH) et fermer (CLOSE) un curseur explicite', 'Utiliser les attributs du curseur (%NOTFOUND…)', 'Traiter une boucle de curseur sans la fonction AVG (exercice 3)'] },
    'cours-plsql-4-declencheurs.html': { min: 25, lvl: 'Intermédiaire', sec: 'plsql', obj: ['Distinguer événements, modes (ordre / ligne) et moments (BEFORE / AFTER)', 'Écrire un trigger par ligne avec FOR EACH ROW', 'Arrêter un traitement avec RAISE_APPLICATION_ERROR'] },
    'cours-plsql-5-procedures-fonctions.html': { min: 30, lvl: 'Intermédiaire', sec: 'plsql', obj: ['Distinguer procédure et fonction (RETURN)', 'Choisir les modes IN, OUT et IN OUT selon le sens de passage'] },
    'cours-plsql-6-packages.html': { min: 20, lvl: 'Intermédiaire', sec: 'plsql', obj: ['Distinguer spécification et corps de package', 'Situer le rôle du DBA et la politique de sauvegarde'] },
    'cours-bdro-concepts-types-tables.html': { min: 35, lvl: 'Intermédiaire', sec: 'objet', obj: ['Distinguer modèle relationnel, objet et objet-relationnel', 'Créer des types structurés et des tables objet avec contraintes', 'Insérer, interroger et mettre à jour des objets avec un alias de table'] },
    'cours-oracle-objet-relationnel.html': { min: 40, lvl: 'Avancé', sec: 'objet', obj: ['Déclarer et manipuler un VARRAY (INSERT, UPDATE, TABLE())', 'Créer une table imbriquée avec NESTED TABLE … STORE AS', 'Utiliser les méthodes de collection et éviter les pièges (NULL vs vide, DELETE, LIMIT)'] },
    'tp-plsql.html': { min: 20, lvl: 'Intermédiaire', sec: 'tp', obj: ['Insérer un VARRAY telephone_type dans personne_table', 'Modifier un élément du varray (v_tel_varray(1) := …) puis UPDATE'] },
    'tp-bdro.html': { min: 40, lvl: 'Avancé', sec: 'tp', obj: ['Créer LIVRE en VARRAY et en NESTED TABLE (SQL3)', 'Répondre aux requêtes magasin M1 et stock total du livre 2', 'Modéliser une classe (25 élèves, 10 professeurs) en VARRAY'] },
    'cours-multimedia-1-lobs.html': { min: 35, lvl: 'Intermédiaire', sec: 'multimedia', obj: ['Choisir entre VARCHAR2, CLOB, BLOB et BFILE selon le contenu', 'Créer et autoriser un DIRECTORY (Docker / SQL Developer)'] },
    'cours-multimedia-2-stocker-blobs.html': { min: 35, lvl: 'Avancé', sec: 'multimedia', obj: ['Expliquer le localisateur LOB et les états NULL / EMPTY_BLOB() / chargé', 'Charger un fichier avec DBMS_LOB (LOADBLOBFROMFILE, GETLENGTH…)'] },
    'cours-multimedia-3-modelisation.html': { min: 30, lvl: 'Intermédiaire', sec: 'multimedia', obj: ['Modéliser COURS 1—N MEDIAS avec une clé étrangère NOT NULL', 'Lire la vue catalogue V_CATALOGUE sans le contenu BLOB', 'Reconnaître les erreurs ORA-00001 / 02290 / 02291 / 02292 / 01400'] },
    'cours-multimedia-4-exploiter-securiser.html': { min: 35, lvl: 'Avancé', sec: 'multimedia', obj: ['Extraire un BLOB vers un fichier (EXTRAIRE_MEDIA)', 'Écrire un script Python oracledb (mode thin) vers Oracle', 'Appliquer les rôles ROLE_LECTEUR_MEDIA et ROLE_GESTION_MEDIA'] },
    'bilan.html': { min: 10, lvl: 'Revision', sec: 'tools', obj: ['Faire le bilan du module et repérer les points à retravailler'] },
    'glossaire.html': { min: 15, lvl: 'Revision', sec: 'tools', obj: ['Retrouver la définition d\'un terme Oracle / PL/SQL du module'] }
  };
  var base = function (p) { return (p || '').split('#')[0].split('/').pop() || ''; };
  var current = base(location.pathname) || 'index.html';
  var done = function () { try { return JSON.parse(localStorage.getItem('akari-progress')) || {}; } catch (e) { return {}; } };
  function badge(d) {
    var s = document.createElement('span');
    s.className = 'chapter-badges';
    s.innerHTML = '<span class="badge badge-time">⏱ ≈ ' + d.min + ' min</span> <span class="badge badge-lvl lvl-' + d.lvl.toLowerCase().replace(/[^a-z]/g, '') + '">' + d.lvl + '</span>';
    return s;
  }
  document.addEventListener('DOMContentLoaded', function () {
    /* Chapter header: badges + print button + objectives box */
    var d = DATA[current], header = document.querySelector('.page-header');
    if (d && header) {
      var meta = header.querySelector('.page-meta');
      if (meta && !meta.querySelector('.badge-time')) meta.appendChild(badge(d));
      var btn = document.createElement('button');
      btn.type = 'button'; btn.className = 'btn-print-fiche';
      btn.textContent = '🖨 Imprimer / Fiche PDF';
      btn.setAttribute('aria-label', 'Imprimer cette fiche de révision');
      btn.addEventListener('click', function () { window.print(); });
      header.appendChild(btn);
      if (!document.getElementById('objectifs')) {
        var sec = document.createElement('section');
        sec.className = 'content-section objectives-box'; sec.id = 'objectifs';
        sec.setAttribute('aria-labelledby', 'objectifs-title');
        sec.innerHTML = '<h2 class="section-title" id="objectifs-title">Objectifs d\'apprentissage</h2><ul>' +
          d.obj.map(function (o) { return '<li>' + o.replace(/</g, '&lt;') + '</li>'; }).join('') + '</ul>';
        header.after(sec);
      }
    }
    /* Home cards: badges, section colour, done state */
    var cards = document.querySelectorAll('.cards-grid .exercise-card[href]');
    cards.forEach(function (card) {
      var cd = DATA[base(card.getAttribute('href'))];
      if (cd) { card.dataset.sec = cd.sec; if (!card.querySelector('.badge-time')) card.appendChild(badge(cd)); }
    });
    function refreshDone() {
      var st = done(), n = 0, total = 0;
      cards.forEach(function (card) {
        var t = base(card.getAttribute('href'));
        if (!DATA[t]) return;
        total++; var isDone = !!st[t]; if (isDone) n++;
        card.classList.toggle('is-done', isDone);
        var old = card.querySelector('.card-done-mark'); if (old) old.remove();
        if (isDone) { var m = document.createElement('span'); m.className = 'card-done-mark'; m.textContent = '✓ Terminé'; m.setAttribute('aria-hidden', 'true'); card.appendChild(m); }
      });
      var el = document.getElementById('home-progress-text');
      if (el && total) el.textContent = n + '/' + total + ' chapitres terminés — continuez là où vous étiez repris.';
    }
    refreshDone();
    document.addEventListener('change', function (e) { if (e.target.classList && e.target.classList.contains('nav-check')) refreshDone(); });
    var searchBtn = document.querySelector('[data-open-search]');
    if (searchBtn) searchBtn.addEventListener('click', function () { if (window.AkariSearch) window.AkariSearch.open(); });
    /* Glossary live filter */
    var gf = document.getElementById('glossary-filter');
    if (gf) gf.addEventListener('input', function () {
      var q = gf.value.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
      document.querySelectorAll('.glossary-table tbody tr').forEach(function (tr) {
        tr.hidden = !!q && tr.textContent.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().indexOf(q) === -1;
      });
      document.querySelectorAll('.glossary-group').forEach(function (g) {
        var vis = g.querySelectorAll('tbody tr:not([hidden])').length;
        g.hidden = !!q && vis === 0;
      });
    });
  });
})();
