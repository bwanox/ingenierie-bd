#!/usr/bin/env python3
"""
Build the Akari learning platform from the legacy pages/ sources.

- Moves the 14 chapters (+ glossaire/bilan) to chapitres/, stripping the inline
  checkpoint quizzes (they become the /quizzes/ bank) and adding topnav,
  breadcrumbs, end-of-chapter quiz CTA and prev/next pager.
- Generates js/quiz-data.js: checkpoint questions extracted verbatim +
  glossary-derived questions (forward + reverse) + 3 hand-written PL/SQL-2
  syntax questions. Exams (3 x 45Q) and QCM sets are sampled/classified here.
- Enhances Fiches_revision/ (transformed fiche pages + new searchable hub).
- Creates quizzes/, examens/, qcm/ landing + runner pages and a new home.
- Replaces legacy pages/*.html with redirect stubs; fixes search-data URLs.

Idempotent: if tools/quiz-bank.json exists it is reused as the question bank.
Run:  python3 tools/build-platform.py   (from the site root)
"""
import html as htmlmod
import json
import re
import random
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGES = ROOT / "pages"
CHAP_DIR = ROOT / "chapitres"
FICHES = ROOT / "Fiches_revision"
BANK_FILE = ROOT / "tools" / "quiz-bank.json"

MODULES = {
    "plsql":      {"label": "PL/SQL (Oracle)", "sec": "plsql"},
    "objet":      {"label": "Objet-relationnel", "sec": "objet"},
    "tp":         {"label": "Travaux pratiques", "sec": "tp"},
    "multimedia": {"label": "Multimédia (Oracle 21c XE)", "sec": "multimedia"},
}

# id, source file (pages/ == chapitres/ basename), module, short title, fiche html, fiche pdf, short desc
CHAPTERS = [
    ("plsql-1", "cours-plsql-1-bases.html", "plsql", "Bases : blocs, variables et requêtes",
     "fiche-plsql-1.html", "fiche-plsql-1-bases.pdf",
     "Blocs anonymes, DECLARE / BEGIN / EXCEPTION, %TYPE, %ROWTYPE, SELECT INTO et transactions."),
    ("plsql-2", "cours-plsql-2-structures.html", "plsql", "Structures de contrôle",
     "fiche-plsql-2.html", "fiche-plsql-2-structures.pdf",
     "IF, CASE, boucles LOOP / FOR / WHILE et EXIT WHEN."),
    ("plsql-3", "cours-plsql-3-curseurs.html", "plsql", "Curseurs explicites",
     "fiche-plsql-3.html", "fiche-plsql-3-curseurs.pdf",
     "OPEN → FETCH → CLOSE, attributs %NOTFOUND, traitement ligne à ligne."),
    ("plsql-4", "cours-plsql-4-declencheurs.html", "plsql", "Déclencheurs (triggers)",
     "fiche-plsql-4.html", "fiche-plsql-4-declencheurs.pdf",
     "Événements INSERT / UPDATE / DELETE, BEFORE / AFTER, par ordre ou par ligne, RAISE_APPLICATION_ERROR."),
    ("plsql-5", "cours-plsql-5-procedures-fonctions.html", "plsql", "Procédures et fonctions",
     "fiche-plsql-5.html", "fiche-plsql-5-procedures-fonctions.pdf",
     "IN / OUT / IN OUT, RETURN, compteur d'employés, modification de salaire."),
    ("plsql-6", "cours-plsql-6-packages.html", "plsql", "Packages + DBA & sauvegarde",
     "fiche-plsql-6.html", "fiche-plsql-6-packages.pdf",
     "Spécification et corps de package ; rôle du DBA et politique de sauvegarde."),
    ("bdro", "cours-bdro-concepts-types-tables.html", "objet", "BDRO : concepts, types et tables objets",
     "fiche-bdro-concepts.html", "fiche-bdro-concepts.pdf",
     "Évolution vers l'objet-relationnel, types structurés, tables objet, REF et exercices (p.1-28)."),
    ("objet", "cours-oracle-objet-relationnel.html", "objet", "Collections : VARRAY et tables imbriquées",
     "fiche-objet-relationnel.html", "fiche-objet-relationnel.pdf",
     "VARRAY, tables imbriquées, méthodes de collection et pièges Oracle (p.29-41)."),
    ("multimedia-1", "cours-multimedia-1-lobs.html", "multimedia", "Types de données et stockage (LOB)",
     "fiche-multimedia-1.html", "fiche-multimedia-1-lobs.pdf",
     "VARCHAR2 / CLOB / BLOB / BFILE, DIRECTORY, signatures de fichiers, Docker 21c XE."),
    ("multimedia-2", "cours-multimedia-2-stocker-blobs.html", "multimedia", "Stocker et manipuler les BLOB",
     "fiche-multimedia-2.html", "fiche-multimedia-2-stocker-blobs.pdf",
     "Localisateur LOB, états NULL / EMPTY_BLOB(), DBMS_LOB, procédure CHARGER_MEDIA."),
    ("multimedia-3", "cours-multimedia-3-modelisation.html", "multimedia", "Modélisation et contraintes",
     "fiche-multimedia-3.html", "fiche-multimedia-3-modelisation.pdf",
     "COURS 1—N MEDIAS, vue V_CATALOGUE, erreurs ORA-00001 à ORA-02292."),
    ("multimedia-4", "cours-multimedia-4-exploiter-securiser.html", "multimedia", "Exploiter et sécuriser",
     "fiche-multimedia-4.html", "fiche-multimedia-4-exploiter-securiser.pdf",
     "EXTRAIRE_MEDIA, Python oracledb (thin), rôles ROLE_LECTEUR_MEDIA / ROLE_GESTION_MEDIA."),
    ("tp-plsql", "tp-plsql.html", "tp", "TP PL/SQL — collections",
     "fiche-tp-plsql.html", "fiche-tp-plsql.pdf",
     "telephone_type : insérer puis modifier un VARRAY de téléphones (personne_table)."),
    ("tp-bdro", "tp-bdro.html", "tp", "TP BDRO — objet-relationnel",
     "fiche-tp-bdro.html", "fiche-tp-bdro.pdf",
     "VARRAY vs tables imbriquées : magasin M1, stock du livre 2, classe de 25 élèves."),
]

TERM_TO_CHAP = {
    "Bloc PL/SQL": "plsql-1", "%TYPE": "plsql-1", "%ROWTYPE": "plsql-1",
    "SELECT … INTO": "plsql-1", "SELECT ... INTO": "plsql-1",
    "NO_DATA_FOUND / TOO_MANY_ROWS": "plsql-1", "Curseur explicite": "plsql-3",
    "%NOTFOUND": "plsql-3", "Déclencheur (trigger)": "plsql-4",
    "RAISE_APPLICATION_ERROR": "plsql-4", "Procédure / fonction": "plsql-5",
    "Package": "plsql-6", "DBA": "plsql-6", "VARRAY": "objet",
    "Table imbriquée (NESTED TABLE)": "objet", "TABLE(collection)": "tp-bdro",
    "telephone_type": "tp-plsql", "LOB (CLOB / BLOB / BFILE)": "multimedia-1",
    "DIRECTORY": "multimedia-1", "Localisateur LOB": "multimedia-2",
    "EMPTY_BLOB()": "multimedia-2", "DBMS_LOB": "multimedia-2", "SecureFiles": "multimedia-2",
    "CHARGER_MEDIA / EXTRAIRE_MEDIA": "multimedia-2", "V_CATALOGUE": "multimedia-3",
    "python-oracledb": "multimedia-4", "Rôles / privilèges": "multimedia-4",
    "XEPDB1 / CDB$ROOT": "multimedia-1", "ORA-00001": "multimedia-3", "ORA-01400": "multimedia-3",
    "ORA-02290": "multimedia-3", "ORA-02291": "multimedia-3", "ORA-02292": "multimedia-3",
    "ORA-00942": "multimedia-4", "COMMIT / ROLLBACK": "multimedia-2",
}

EXTRA_QS = {  # hand-written from plsql-2 source syntax (ELSIF/END IF, FOR, WHILE)
    "plsql-2": [
        ("Comment se termine une instruction IF en PL/SQL ?",
         ["END IF;", "ENDIF;", "END;"], 0,
         "ELSIF s'écrit en un mot et le IF se ferme par END IF en deux mots (rappel du cours, chapitre 2)."),
        ("Que fait une boucle FOR REVERSE 10..1 ?",
         ["Elle exécute le corps de 10 jusqu'à 1, en décrémentant", "Elle exécute le corps de 1 à 10", "Elle ne s'exécute jamais"], 0,
         "FOR REVERSE parcourt les bornes dans le sens décroissant (de la borne haute vers la borne basse)."),
        ("Quelle boucle teste sa condition AVANT chaque tour d'exécution ?",
         ["WHILE", "LOOP (sans EXIT)", "FOR"], 0,
         "WHILE évalue la condition en tête de boucle : si elle est fausse au départ, le corps n'est pas exécuté."),
    ],
}

TABS = [("chapitres", "Chapitres", "chapitres/index.html"),
        ("quizzes", "Quizzes", "quizzes/index.html"),
        ("fiches", "Fiches", "Fiches_revision/index.html"),
        ("examens", "Examens", "examens/index.html"),
        ("qcm", "QCM", "qcm/index.html")]


def clean(txt):
    txt = re.sub(r"<[^>]+>", "", txt or "")
    txt = htmlmod.unescape(txt)
    return re.sub(r"\s+", " ", txt).strip()


def esc(s):
    return htmlmod.escape(s, quote=True)


# ---------------------------------------------------------------- bank
def parse_course_extra():
    """min / level / objectives keyed by file basename, from js/course-extra.js."""
    src = (ROOT / "js" / "course-extra.js").read_text(encoding="utf-8")
    out = {}
    pat = re.compile(r"'([^']+\.html)': \{ min: (\d+), lvl: '([^']+)', sec: '([^']+)', obj: \[(.*?)\] \}", re.S)
    for m in pat.finditer(src):
        objs = [o.replace("\\'", "'") for o in re.findall(r"'((?:[^'\\]|\\.)*)'", m.group(5))]
        out[m.group(1)] = {"min": int(m.group(2)), "lvl": m.group(3), "sec": m.group(4), "obj": objs}
    return out


def extract_checkpoints(path):
    text = path.read_text(encoding="utf-8")
    qs = []
    for block, exp in re.findall(
            r'<div class="quiz-question">(.*?)<p class="quiz-feedback"[^>]*data-explanation="([^"]*)"', text, re.S):
        h = re.search(r"<h4>(.*?)</h4>", block, re.S)
        qtext = re.sub(r"^Q\d+\.\s*", "", clean(h.group(1) if h else ""))
        opts, correct = [], -1
        for lab in re.findall(r'<label class="quiz-option"(.*?)</label>', block, re.S):
            opts.append(clean(re.search(r'quiz-option-label">(.*)', lab, re.S).group(1)) if "quiz-option-label" in lab else "")
            if 'data-correct="true"' in lab:
                correct = len(opts) - 1
        if qtext and len(opts) >= 3 and correct >= 0:
            qs.append({"q": qtext, "opts": opts, "a": correct, "exp": clean(htmlmod.unescape(exp))})
    return qs


def extract_glossary(path):
    text = path.read_text(encoding="utf-8")
    rows = []
    for term, defn in re.findall(r"<tr><td>(.*?)</td><td>(.*?)</td></tr>", text, re.S):
        term, defn = clean(term), clean(defn)
        defn = re.sub(r"[\s·]*(\d+|TP BDRO|TP PL/SQL)+\.?\s*$", "", defn).strip()  # strip trailing chapter refs
        defn = re.sub(r"[\s·]*\d+\s*$", "", defn).strip()
        if term and defn:
            rows.append((term, defn))
    return rows


def build_bank():
    if BANK_FILE.exists():
        return json.loads(BANK_FILE.read_text(encoding="utf-8"))
    meta = parse_course_extra()
    chapmod = {c[0]: c[2] for c in CHAPTERS}
    questions, by_chapter = {}, {}

    def add(chap, q, opts, correct, exp, tag):
        qid = f"{chap}-{tag}"
        if qid in questions:
            return
        questions[qid] = {"q": q, "opts": opts, "a": correct, "exp": exp,
                          "chap": chap, "module": chapmod[chap]}
        by_chapter.setdefault(chap, []).append(qid)

    # 1. verbatim checkpoint questions (moved out of the chapter pages)
    for chap, fname, *_ in CHAPTERS:
        for i, qq in enumerate(extract_checkpoints(PAGES / fname), 1):
            add(chap, qq["q"], qq["opts"], qq["a"], qq["exp"], f"c{i}")
    for chap, lst in EXTRA_QS.items():
        for i, (q, opts, a, exp) in enumerate(lst, 1):
            add(chap, q, opts, a, exp, f"x{i}")

    # 2. glossary-derived questions: term -> definition, definition -> term
    terms = [(t, d, TERM_TO_CHAP[t]) for t, d in extract_glossary(PAGES / "glossaire.html") if t in TERM_TO_CHAP]
    by_mod_terms = {}
    for t, d, chap in terms:
        by_mod_terms.setdefault(chapmod[chap], []).append((t, d))
    rng = random.Random(20261216)
    for t, d, chap in terms:
        pool = [x for x in by_mod_terms.get(chapmod[chap], []) if x[0] != t]
        if len(pool) < 2:  # small modules (objet/tp: 2 terms) — top up from PL/SQL terms
            pool += [x for x in by_mod_terms.get("plsql", []) if x[0] != t and x not in pool]
        rng.shuffle(pool)
        distract = [p[1] for p in pool[:2]]
        opts = distract + [d]
        rng.shuffle(opts)
        add(chap, f"Que désigne « {t} » ?", opts, opts.index(d),
            f"{t} : {d}", f"g{abs(hash(t)) % 997}")
        short = d if len(d) <= 120 else d[:117].rsplit(" ", 1)[0] + "…"
        topts = [p[0] for p in pool[:2]] + [t]
        rng.shuffle(topts)
        add(chap, f"« {short} » — de quel terme s'agit-il ?", topts, topts.index(t),
            f"{t} : {d}", f"r{abs(hash(t)) % 997}")

    # deterministic option shuffling for checkpoint/extra questions
    for qid, q in questions.items():
        r = random.Random(qid)
        order = list(range(len(q["opts"])))
        r.shuffle(order)
        q["opts"] = [q["opts"][i] for i in order]
        q["a"] = order.index(q["a"])

    # 3. QCM sets (classified views of the bank)
    def textof(q):
        return q["q"] + " " + " ".join(q["opts"]) + " " + q["exp"]
    syntax_re = re.compile(r"%TYPE|%ROWTYPE|%NOTFOUND|DBMS_|SELECT|OPEN|FETCH|ELSIF|EXIT|EMPTY_BLOB|"
                           r"LOADBLOB|FOR EACH|RETURN|IN OUT|DIRECTORY|VARRAY|TABLE\(|RAISE_APPLICATION|"
                           r"END IF|LOOP|GETLENGTH|SUBSTR|CHARGER_MEDIA|EXTRAIRE_MEDIA")
    sets = {
        "syntaxe": [qid for qid, q in questions.items() if syntax_re.search(q["q"] + " " + q["opts"][q["a"]])],
        "concepts": [qid for qid in questions if "-g" in qid or "-r" in qid],
        "trouble": [qid for qid, q in questions.items()
                    if "ORA-" in textof(q) or "NO_DATA_FOUND" in textof(q) or "TOO_MANY_ROWS" in textof(q)],
    }
    assert len(sets["syntaxe"]) >= 12 and len(sets["concepts"]) >= 12 and len(sets["trouble"]) >= 10, \
        {k: len(v) for k, v in sets.items()}

    # 4. mock exams: stratified deterministic sampling (45Q each, 60 min)
    exams = {}
    quotas = {"plsql": 18, "multimedia": 14, "objet": 5, "tp": 8}
    for n in (1, 2, 3):
        r = random.Random(1000 + n)
        picked = []
        for mod, quota in quotas.items():
            pool = [qid for qid, q in questions.items() if q["module"] == mod]
            r.shuffle(pool)
            picked += pool[:quota]
        exams[str(n)] = {"id": str(n), "title": f"Examen blanc n°{n} — Session complète",
                         "minutes": 60, "qids": picked}
        assert len(picked) == 45

    chap_meta = []
    for chap, fname, mod, title, fhtml, fpdf, desc in CHAPTERS:
        m = meta.get(fname, {})
        chap_meta.append({"id": chap, "file": fname, "module": mod, "title": title,
                          "desc": desc, "ficheHtml": fhtml, "fichePdf": fpdf,
                          "min": m.get("min", 30), "lvl": m.get("lvl", ""), "obj": m.get("obj", [])})
    bank = {"chapters": chap_meta, "questions": questions, "byChapter": by_chapter,
            "sets": sets, "exams": exams}
    BANK_FILE.write_text(json.dumps(bank, ensure_ascii=False, indent=1), encoding="utf-8")
    return bank


# ---------------------------------------------------------------- chrome
def topnav(prefix, active):
    links = []
    for key, label, href in TABS:
        cur = ' class="topnav-link active" aria-current="page"' if key == active else ' class="topnav-link"'
        links.append(f'<a href="{prefix}{esc(href)}"{cur}>{esc(label)}</a>')
    return (f'<header class="topnav"><a class="topnav-brand" href="{prefix}index.html" aria-label="Accueil Akari">'
            f'<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">'
            f'<rect x="3" y="3" width="18" height="18" rx="2" ry="2"></rect><line x1="3" y1="12" x2="21" y2="12"></line></svg>'
            f'<span class="brand-name">Akari</span></a>'
            f'<nav class="topnav-links" aria-label="Sections du site">{"".join(links)}</nav>'
            f'<button type="button" class="topnav-search" data-open-search aria-label="Rechercher dans tout le cours (Ctrl+K)">'
            f'<span aria-hidden="true">🔍</span> <span class="search-label">Rechercher</span></button></header>')


def sidebar(prefix, section, current="", current_query=""):
    """Section sidebar. prefix = path back to site root ('' or '../')."""
    brand = (f'<div class="sidebar-header"><a href="{prefix}index.html" class="site-title" aria-label="Accueil du site">'
             f'<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">'
             f'<rect x="3" y="3" width="18" height="18" rx="2" ry="2"></rect><line x1="3" y1="12" x2="21" y2="12"></line></svg>Akari</a>'
             f'<p class="site-subtitle">Ingénierie BD — PL/SQL &amp; Oracle — ENSA Kénitra</p>'
             f'<button id="sidebar-close" class="sidebar-close" type="button" aria-label="Fermer le menu">Fermer</button></div>')
    search = (f'<div class="nav-search"><label class="visually-hidden" for="chapter-search">Rechercher un chapitre</label>'
              f'<input id="chapter-search" type="search" placeholder="Rechercher un chapitre…" aria-describedby="search-status" autocomplete="off">'
              f'<p id="search-status" class="visually-hidden" role="status"></p></div>')
    theme = ('<div class="theme-toggle"><button id="theme-toggle" class="btn-theme" type="button" '
             'aria-label="Thème : Clair — cliquer pour changer de thème (Alt+T)">Thème : Clair</button></div>')

    def chap_items(linkcls="nav-link"):
        groups = ""
        for mod, mm in MODULES.items():
            items = ""
            for chap, fname, m2, title, *_ in CHAPTERS:
                if m2 != mod:
                    continue
                act = ' active" aria-current="page"' if (linkcls == "nav-link" and fname == current) else '"'
                items += (f'<li class="nav-item"><a href="{prefix}chapitres/{esc(fname)}" class="{linkcls}{act}>{esc(title)}</a></li>')
            groups += (f'<nav class="nav-section" data-accent="{mm["sec"]}" aria-labelledby="nav-{mod}">'
                       f'<h2 id="nav-{mod}" class="nav-section-title">{esc(mm["label"])}</h2>'
                       f'<ul class="nav-list">{items}</ul></nav>')
        return groups

    if section == "chapitres":
        body = chap_items()
        body += ('<nav class="nav-section" data-accent="tools" aria-labelledby="nav-res">'
                 '<h2 id="nav-res" class="nav-section-title">Ressources</h2><ul class="nav-list">'
                 f'<li class="nav-item"><a href="{prefix}chapitres/glossaire.html" class="nav-sublink">Glossaire</a></li>'
                 f'<li class="nav-item"><a href="{prefix}chapitres/bilan.html" class="nav-sublink">Bilan &amp; Limites</a></li>'
                 '</ul></nav>')
    elif section == "quizzes":
        items = "".join(
            f'<li class="nav-item"><a href="{prefix}quizzes/quiz.html?chap={esc(c[0])}" class="nav-sublink">{esc(c[3])}</a></li>'
            for c in CHAPTERS)
        body = (f'<nav class="nav-section" data-accent="tools" aria-labelledby="nav-qz">'
                f'<h2 id="nav-qz" class="nav-section-title">Quiz par chapitre</h2><ul class="nav-list">{items}</ul></nav>'
                f'<nav class="nav-section" data-accent="tools" aria-labelledby="nav-qz2">'
                f'<h2 id="nav-qz2" class="nav-section-title">Entraînement</h2><ul class="nav-list">'
                f'<li class="nav-item"><a href="{prefix}quizzes/quiz.html?mode=examen" class="nav-sublink">Mode examen (20Q, 20 min)</a></li>'
                f'<li class="nav-item"><a href="{prefix}quizzes/index.html" class="nav-sublink">Hub Quizzes &amp; résultats</a></li></ul></nav>')
    elif section == "examens":
        items = "".join(
            f'<li class="nav-item"><a href="{prefix}examens/examen.html?id={n}" class="nav-sublink">Examen blanc n°{n}</a></li>'
            for n in (1, 2, 3))
        body = (f'<nav class="nav-section" data-accent="tools" aria-labelledby="nav-ex">'
                f'<h2 id="nav-ex" class="nav-section-title">Examens blancs</h2><ul class="nav-list">{items}'
                f'<li class="nav-item"><a href="{prefix}examens/index.html" class="nav-sublink">Présentation &amp; conditions</a></li></ul></nav>')
    elif section == "qcm":
        body = (f'<nav class="nav-section" data-accent="tools" aria-labelledby="nav-qcm">'
                f'<h2 id="nav-qcm" class="nav-section-title">Séries QCM</h2><ul class="nav-list">'
                f'<li class="nav-item"><a href="{prefix}qcm/qcm.html?set=syntaxe" class="nav-sublink">Syntaxe</a></li>'
                f'<li class="nav-item"><a href="{prefix}qcm/qcm.html?set=concepts" class="nav-sublink">Concepts</a></li>'
                f'<li class="nav-item"><a href="{prefix}qcm/qcm.html?set=trouble" class="nav-sublink">Dépannage (troubleshooting)</a></li>'
                f'<li class="nav-item"><a href="{prefix}qcm/qcm.html?set=srs" class="nav-sublink">Répétition espacée</a></li>'
                f'<li class="nav-item"><a href="{prefix}qcm/index.html" class="nav-sublink">Hub QCM</a></li></ul></nav>')
    elif section == "fiches":
        items = "".join(
            f'<li class="nav-item"><a href="{esc(c[4])}" class="nav-sublink">{esc(c[3])}</a></li>' for c in CHAPTERS)
        body = (f'<nav class="nav-section" data-accent="tools" aria-labelledby="nav-fi">'
                f'<h2 id="nav-fi" class="nav-section-title">Les 14 fiches</h2><ul class="nav-list">{items}</ul></nav>')
    else:  # home: chapter sidebar (progress tracking)
        body = chap_items()
    return f'<aside class="sidebar" id="sidebar" aria-label="Navigation principale">{brand}{search}{body}{theme}</aside>'


def breadcrumbs(trail, prefix):
    lis = []
    for label, href in trail:
        if href:
            lis.append(f'<li><a href="{prefix}{esc(href)}">{esc(label)}</a></li>')
        else:
            lis.append(f'<li aria-current="page">{esc(label)}</li>')
    return f'<nav class="breadcrumbs" aria-label="Fil d\'Ariane"><ol>{"".join(lis)}</ol></nav>'


def scripts(prefix, extra=()):
    tags = []
    for src in extra:
        tags.append(f'<script src="{prefix}{esc(src)}"></script>')
    tags += [f'<script src="{prefix}js/main.js"></script>',
             f'<script src="{prefix}js/transitions.js" defer></script>',
             f'<script src="{prefix}js/enhancements.js" defer></script>',
             f'<script src="{prefix}js/search-index.js" defer></script>',
             f'<script src="{prefix}js/course-extra.js" defer></script>',
             f'<script src="{prefix}js/platform.js" defer></script>']
    return "\n".join(tags)


def shell(prefix, section, active, title, desc, trail, body, data_section="tools", extra_scripts=(), head_extra=""):
    return f"""<!DOCTYPE html>
<html lang="fr" data-section="{esc(data_section)}">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="color-scheme" content="light dark">
  <meta name="description" content="{esc(desc)}">
  <title>{esc(title)} | Akari — Ingénierie BD</title>
  <script>try{{document.documentElement.dataset.theme=localStorage.getItem('akari-theme')==='dark'?'dark':'light';}}catch(e){{document.documentElement.dataset.theme='light';}}</script>
  <link rel="stylesheet" href="{prefix}css/design-system.css">
  <link rel="icon" type="image/svg+xml" href="{prefix}assets/favicon.svg">
  {head_extra}
</head>
<body>
  <a href="#main-content" class="skip-link">Aller au contenu principal</a>
  {topnav(prefix, active)}
  <div class="app-layout">
    {sidebar(prefix, section)}
    <div class="sidebar-overlay" aria-hidden="true"></div>
    <main class="main-content" id="main-content" role="main" tabindex="-1">
      {breadcrumbs(trail, prefix) if trail else ""}
      <header class="page-header" id="top">
        <button id="menu-toggle" class="menu-toggle" type="button" aria-label="Ouvrir le menu" aria-expanded="false" aria-controls="sidebar">
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><line x1="3" y1="6" x2="21" y2="6"></line><line x1="3" y1="12" x2="21" y2="12"></line><line x1="3" y1="18" x2="21" y2="18"></line></svg>
        </button>
        <h1 class="page-title">{esc(title)}</h1>
        <div class="page-meta"><span>{esc(desc)}</span></div>
      </header>
      {body}
      <footer class="page-footer">
        <nav class="footer-links" aria-label="Liens utiles">
          <a href="{prefix}index.html">Accueil</a>
          <a href="{prefix}chapitres/index.html">Chapitres</a>
          <a href="{prefix}quizzes/index.html">Quizzes</a>
          <a href="{prefix}Fiches_revision/index.html">Fiches</a>
          <a href="{prefix}examens/index.html">Examens</a>
          <a href="{prefix}qcm/index.html">QCM</a>
        </nav>
        <p>Site généré localement — <strong>Akari</strong> — Ingénierie BD / PLSQL / Oracle, ENSA Kénitra</p>
        <p>Dernière mise à jour : <span id="current-date"></span></p>
      </footer>
    </main>
  </div>
  {scripts(prefix, extra_scripts)}
</body>
</html>
"""


def runner_body(mode, section_label):
    return f"""
      <section class="content-section" aria-labelledby="runner-title">
        <div class="quiz-runner" id="runner" data-mode="{esc(mode)}">
          <div class="runner-head">
            <h2 id="runner-title">Chargement du quiz…</h2>
            <span id="runner-timer" class="runner-timer" hidden aria-label="Temps restant"></span>
            <span id="runner-count" class="runner-count"></span>
            <span id="runner-live" class="runner-live" aria-live="polite"></span>
          </div>
          <div class="runner-progress" aria-hidden="true"><div id="runner-bar-fill" class="runner-progress-fill"></div></div>
          <form id="runner-form">
            <span id="q-tag" class="q-tag"></span>
            <fieldset>
              <legend id="q-text"></legend>
              <div id="q-opts" class="qcm-options"></div>
            </fieldset>
            <p id="q-feedback" class="quiz-feedback" role="status"></p>
            <p id="srs-note" class="srs-note"></p>
            <div class="runner-actions">
              <button id="btn-prev" type="button" class="btn-quiz btn-secondary">← Précédent</button>
              <button id="btn-validate" type="button" class="btn-quiz btn-primary">Valider ✓</button>
              <span class="spacer"></span>
              <button id="btn-finish" type="button" class="btn-quiz btn-secondary">Terminer</button>
              <button id="btn-next" type="button" class="btn-quiz btn-primary">Suivant →</button>
            </div>
            <div id="runner-nav" class="runner-navgrid" aria-label="Navigation entre les questions"></div>
          </form>
        </div>
        <noscript><p class="alert alert-warning">Activez JavaScript pour passer ce quiz : toutes les questions et corrections sont générées localement, sans serveur.</p></noscript>
      </section>
"""


# ---------------------------------------------------------------- transform legacy pages
def transform_source(text, prefix, section, active, current_file, trail, cta_html="", pager_html="", data_section=None):
    # 1. replace legacy sidebar with the section sidebar
    text = re.sub(r'<aside class="sidebar".*?</aside>', sidebar(prefix, section, current_file), text, count=1, flags=re.S)
    # 2. topnav after skip-link
    if 'class="topnav"' not in text:
        text = re.sub(r'(<a href="#main-content" class="skip-link">.*?</a>)', r'\1\n  ' + topnav(prefix, active),
                      text, count=1, flags=re.S)
    # 3. breadcrumbs inside page-header, after the menu-toggle button
    if 'class="breadcrumbs"' not in text:
        text = re.sub(r'(<button id="menu-toggle".*?</button>)',
                      r'\1\n        ' + breadcrumbs(trail, prefix), text, count=1, flags=re.S)
    # 4. strip inline checkpoint quiz (moved to /quizzes/)
    text = re.sub(r'<section class="content-section" id="checkpoint">.*?</section>\s*', "", text, flags=re.S)
    # 0. section accent (PL/SQL=red, Objet=green, Multimédia=blue, TP=orange)
    if data_section:
        text = re.sub(r'(data-section=")[^"]*(")',
                      lambda m: m.group(1) + data_section + m.group(2), text, count=1)
    # 5. end-of-chapter CTA + pager before the footer (idempotent)
    text = re.sub(r'\s*<section class="content-section chapter-checkpoint".*?</section>', "", text, flags=re.S)
    text = re.sub(r'\s*<section class="chapter-end-quiz".*?</section>', "", text, flags=re.S)
    text = re.sub(r'\s*<nav class="chapter-pager".*?</nav>', "", text, flags=re.S)
    if cta_html or pager_html:
        text = text.replace('<footer class="page-footer">', cta_html + pager_html + '<footer class="page-footer">', 1)
    # 6. internal links to sibling chapters now live in chapitres/ (same basenames): nothing to rewrite,
    #    but legacy links pointing at ../pages/ must point at ../chapitres/
    text = text.replace("../pages/", "../chapitres/").replace('href="pages/', 'href="../chapitres/')
    return text


def chapter_cta(bank, chap):
    n = len(bank["byChapter"].get(chap, []))
    title = next(c["title"] for c in bank["chapters"] if c["id"] == chap)
    return (f'<section class="chapter-end-quiz" aria-labelledby="quiz-du-chapitre">'
            f'<div><h3 id="quiz-du-chapitre">Quiz du chapitre : {esc(title)}</h3>'
            f'<p>{n} questions, avec corrigé et explications. Votre score alimente l’historique et les « points faibles » des Quizzes.</p></div>'
            f'<a class="btn-platform" href="../quizzes/quiz.html?chap={esc(chap)}">Passer le quiz →</a></section>')


def chapter_quiz(bank, chap):
    """Embedded checkpoint quiz at the end of the chapter (main.js .quiz-container contract)."""
    title = next(c["title"] for c in bank["chapters"] if c["id"] == chap)
    qids = bank["byChapter"].get(chap, [])
    blocks = ""
    for n, qid in enumerate(qids, 1):
        q = bank["questions"][qid]
        opts = ""
        for i, opt in enumerate(q["opts"]):
            correct = "true" if i == q["a"] else "false"
            opts += (f'<label class="quiz-option" data-correct="{correct}">'
                     f'<input type="radio" name="chapq-{esc(chap)}-{n}" value="{i}">'
                     f'<span class="quiz-option-label">{esc(opt)}</span></label>')
        blocks += (f'<div class="quiz-question"><h4>Q{n}. {esc(q["q"])}</h4>'
                   f'<div class="quiz-options">{opts}</div>'
                   f'<p class="quiz-feedback" data-explanation="{esc(q["exp"])}"></p></div>')
    return (f'<section class="content-section chapter-checkpoint" id="quiz-du-chapitre" aria-labelledby="quiz-du-chapitre-title">'
            f'<h2 class="section-title" id="quiz-du-chapitre-title">Quiz du chapitre : {esc(title)}</h2>'
            f'<p>{len(qids)} questions à correction immédiate. Choisissez une réponse par question, puis « Valider » : '
            f'le corrigé et les explications s’affichent. Pour une session chronométrée, utilisez le lien ci-dessous.</p>'
            f'<div class="quiz-container">{blocks}'
            f'<p class="quiz-score" aria-live="polite"></p>'
            f'<div class="quiz-actions"><button type="button" class="btn-quiz btn-primary btn-submit-quiz">Valider</button>'
            f'<button type="button" class="btn-quiz btn-secondary btn-reset-quiz" style="display:none">Recommencer</button></div></div>'
            f'<p><a class="btn-platform" href="../quizzes/quiz.html?chap={esc(chap)}">Quiz complet du chapitre (session guidée) →</a></p></section>')


def chapter_pager(idx):
    prev_c = CHAPTERS[idx - 1] if idx > 0 else None
    next_c = CHAPTERS[idx + 1] if idx < len(CHAPTERS) - 1 else None
    def card(c, cls, direction, arrow):
        if not c:
            return f'<span class="pager-card {cls} disabled"><span class="pager-dir">{direction}</span><span class="pager-title">—</span></span>'
        return (f'<a class="pager-card {cls}" href="{esc(c[1])}"><span class="pager-dir">{direction} {arrow}</span>'
                f'<span class="pager-title">{esc(c[3])}</span></a>')
    return ('<nav class="chapter-pager" aria-label="Navigation entre chapitres">'
            + card(prev_c, "prev", "Chapitre précédent", "←")
            + card(next_c, "next", "Chapitre suivant", "→") + "</nav>")


def fiche_actions(chap_meta):
    links = ""
    if chap_meta["fichePdf"]:
        links += f'<a class="pdf" href="{esc(chap_meta["fichePdf"])}" download>⬇ PDF</a>'
    links += f'<a href="../chapitres/{esc(chap_meta["file"])}">📖 Chapitre lié</a>'
    links += '<button type="button" class="btn-print-page">🖨 Imprimer</button>'
    return f'<div class="fiche-actions">{links}</div>'


# ---------------------------------------------------------------- pages
def build_home(bank):
    nq = len(bank["questions"])
    body = f"""
      <section class="hero" aria-labelledby="hero-title">
        <p class="hero-eyebrow">ENSA Kénitra · Ingénierie BD / PL/SQL / Oracle</p>
        <h2 id="hero-title">Apprenez Oracle, section par section.</h2>
        <p>Cinq espaces séparés : les <strong>chapitres</strong> du cours, les <strong>quizzes</strong> par chapitre et en mode examen, les <strong>fiches mémoire</strong> imprimables, les <strong>examens blancs</strong> en conditions réelles et le <strong>QCM</strong> d'entraînement rapide.</p>
        <div class="hero-actions">
          <a class="hero-btn primary" href="chapitres/cours-plsql-1-bases.html">Commencer au chapitre 1</a>
          <a class="hero-btn" href="quizzes/quiz.html?mode=examen">Mode examen (20Q)</a>
          <a class="hero-btn" href="qcm/index.html">QCM rapide</a>
        </div>
        <p id="home-progress-text" role="status">Marquez des chapitres comme terminés : votre progression est conservée sur cet appareil.</p>
      </section>
      <section class="content-section" aria-labelledby="sections-title">
        <h2 class="section-title" id="sections-title">Les 5 sections</h2>
        <div class="section-cards">
          <a class="section-card" data-sec="plsql" href="chapitres/index.html">
            <span class="section-card-icon" aria-hidden="true">📚</span><h3>Chapitres</h3>
            <p>14 chapitres : PL/SQL (6), Objet-relationnel (2), Travaux pratiques (2), Multimédia (4) — objectifs, code copiable, exercices.</p>
            <span class="card-cta">Parcourir le cours →</span>
            <div class="card-progress"><div class="card-progress-fill" data-progress-fill></div></div>
            <span data-done-count class="best-score">0 / 14</span>
          </a>
          <a class="section-card" data-sec="quiz" href="quizzes/index.html">
            <span class="section-card-icon" aria-hidden="true">🧩</span><h3>Quizzes</h3>
            <p>Un quiz par chapitre + un mode examen aléatoire de 20 questions en 20 minutes. Historique et points faibles.</p>
            <span class="card-cta">Tester mes connaissances →</span><br>
            <span class="best-score" data-best-any>Aucun quiz passé pour l’instant</span>
          </a>
          <a class="section-card" data-sec="multimedia" href="Fiches_revision/index.html">
            <span class="section-card-icon" aria-hidden="true">🗂️</span><h3>Fiches mémoire</h3>
            <p>14 fiches (1 par chapitre) en HTML imprimable et en PDF, cherchables et filtrables par module.</p>
            <span class="card-cta">Réviser en un coup d’œil →</span>
          </a>
          <a class="section-card" data-sec="examen" href="examens/index.html">
            <span class="section-card-icon" aria-hidden="true">📝</span><h3>Examens blancs</h3>
            <p>3 examens complets de 45 questions en 60 minutes, tous modules mélangés, avec correction détaillée.</p>
            <span class="card-cta">Simuler l’examen →</span>
          </a>
          <a class="section-card" data-sec="qcm" href="qcm/index.html">
            <span class="section-card-icon" aria-hidden="true">⚡</span><h3>QCM</h3>
            <p>Entraînement rapide par thème — syntaxe, concepts, dépannage — avec retour immédiat et répétition espacée.</p>
            <span class="card-cta">S’entraîner →</span>
          </a>
        </div>
        <div class="stat-grid" aria-label="Contenu du site">
          <div class="stat-card"><div class="stat-num">14</div><div class="stat-label">chapitres (PL/SQL 6 · Objet 2 · TP 2 · Multimédia 4)</div></div>
          <div class="stat-card"><div class="stat-num">{nq}</div><div class="stat-label">questions dans la banque (quiz, QCM, examens)</div></div>
          <div class="stat-card"><div class="stat-num">3 × 45</div><div class="stat-label">questions d’examens blancs (60 min chacun)</div></div>
          <div class="stat-card"><div class="stat-num">14</div><div class="stat-label">fiches mémoire (HTML + PDF)</div></div>
        </div>
      </section>
      <section class="content-section" id="sources">
        <h2 class="section-title">Sources documentaires</h2>
        <p>Ce site a été construit exclusivement à partir des documents suivants (aucun contenu externe) :</p>
        <ul>
          <li><strong>Cours PL/SQL :</strong> <cite>1 Ingenierie BD plsql.pdf</cite> — blocs, curseurs, déclencheurs, procédures, fonctions, packages.</li>
          <li><strong>TP PL/SQL :</strong> <cite>TP_PLSQL.rtf</cite> — collections VARRAY, type <code>telephone_type</code>.</li>
          <li><strong>Cours BDRO :</strong> <cite>2 BDRO.pdf</cite> (Pr. N. EL HAMI) — évolution, types structurés, tables objet, REF, collections VARRAY et tables imbriquées (p.1-41).</li>
          <li><strong>TP BDRO :</strong> <cite>TP Ingenierie BD BDRO.pdf</cite> (Univ. Ibn Tofail — ENSA Kénitra, El HAMI) — VARRAY, tables imbriquées, SQL3 sur LIVRE.</li>
          <li><strong>Cours multimédia :</strong> <cite>Cours_Oracle_Multimedia.pdf</cite> — Oracle 21c XE : BLOB, BFILE, CLOB, DIRECTORY, DBMS_LOB, Python oracledb, rôles.</li>
          <li><strong>Scripts SQL :</strong> <cite>Oracle.zip</cite> — <code>entreprise_creation.sql</code>, <code>entreprise_plsql_features.sql</code>.</li>
        </ul>
        <p>Le glossaire et le bilan d'origine sont conservés dans la section <a href="chapitres/index.html">Chapitres</a> (Ressources).</p>
      </section>
"""
    page = shell("", "chapitres", "", "Ingénierie des Bases de Données — PL/SQL & Oracle",
                 "ENSA Kénitra · Oracle Database 21c XE + SQL Developer",
                 [("Accueil", None)], body, data_section="tools",
                 extra_scripts=["js/quiz-data.js"])
    (ROOT / "index.html").write_text(page, encoding="utf-8")


def build_chapitres_index(bank):
    groups = ""
    for mod, mm in MODULES.items():
        cards, i = "", 0
        for c in bank["chapters"]:
            if c["module"] != mod:
                continue
            i += 1
            cards += (f'<a href="{esc(c["file"])}" class="exercise-card card-link" data-sec="{mm["sec"]}">'
                      f'<div class="exercise-header"><span class="exercise-number">{i}</span>'
                      f'<div class="exercise-title"><h3>{esc(c["title"])}</h3></div></div>'
                      f'<p>{esc(c["desc"])}</p>'
                      f'<span class="exercise-tag db">{esc(mm["label"])}</span>'
                      f'<span class="badge">⏱ ≈ {c["min"]} min</span></a>')
        groups += (f'<section class="content-section" id="mod-{mod}"><h2 class="section-title">{esc(mm["label"])} '
                   f'<span data-module-count="{mod}"></span></h2>'
                   f'<div class="card-progress" style="margin-bottom:1rem"><div class="card-progress-fill" data-module-bar="{mod}"></div></div>'
                   f'<div class="cards-grid">{cards}</div></section>')
    body = f"""
      <section class="content-section">
        <p>Chaque chapitre : objectifs, cours, blocs de code copiables, exercices avec solutions — puis un lien vers son <a href="../quizzes/index.html">quiz</a> en fin de page. Cochez les chapitres terminés dans la barre latérale : la progression est conservée sur cet appareil.</p>
        <p><strong>Progression globale :</strong> <span data-done-count>0 / 14</span></p>
        <div class="card-progress"><div class="card-progress-fill" data-progress-fill></div></div>
      </section>
      {groups}
      <section class="content-section" id="ressources">
        <h2 class="section-title">Ressources</h2>
        <div class="cards-grid">
          <a href="glossaire.html" class="exercise-card card-link"><div class="exercise-header"><span class="exercise-number">📖</span><div class="exercise-title"><h3>Glossaire</h3></div></div><p>Les termes du module définis en une ligne : %TYPE, curseur, VARRAY, BLOB, DIRECTORY, DBMS_LOB…</p><span class="exercise-tag theory">Révision</span></a>
          <a href="bilan.html" class="exercise-card card-link"><div class="exercise-header"><span class="exercise-number">ℹ️</span><div class="exercise-title"><h3>Bilan &amp; Limites</h3></div></div><p>Ce que le site couvre, ce qui manque, dépendances, biais et conseils de révision.</p><span class="exercise-tag theory">Bilan</span></a>
          <a href="../Fiches_revision/index.html" class="exercise-card card-link"><div class="exercise-header"><span class="exercise-number">🗂️</span><div class="exercise-title"><h3>Fiches mémoire</h3></div></div><p>Une fiche imprimable par chapitre, dans la section Fiches.</p><span class="exercise-tag theory">Révision</span></a>
        </div>
      </section>
"""
    page = shell("../", "chapitres", "chapitres", "Chapitres du cours",
                 "14 chapitres organisés par module — PL/SQL, objet-relationnel, TP, multimédia",
                 [("Accueil", "index.html"), ("Chapitres", None)], body,
                 extra_scripts=["js/quiz-data.js"])
    (CHAP_DIR / "index.html").write_text(page, encoding="utf-8")


def build_quizzes_index(bank):
    cards = ""
    for c in bank["chapters"]:
        n = len(bank["byChapter"].get(c["id"], []))
        cards += (f'<a class="section-card" data-sec="quiz" href="quiz.html?chap={esc(c["id"])}">'
                  f'<h3>{esc(c["title"])}</h3><p>{n} questions · {esc(MODULES[c["module"]]["label"])}</p>'
                  f'<span class="best-score" data-best-for="{esc(c["id"])}">Pas encore passé</span><br>'
                  f'<span class="card-cta">Passer le quiz →</span></a>')
    body = f"""
      <section class="content-section">
        <div class="section-cards" style="margin-top:0">
          <a class="section-card" data-sec="examen" href="quiz.html?mode=examen">
            <span class="section-card-icon" aria-hidden="true">⏱️</span><h3>Mode examen</h3>
            <p>20 questions aléatoires tirées de toute la banque, en 20 minutes, sans aide — comme le jour J.</p>
            <span class="card-cta">Lancer une session →</span>
          </a>
          <div class="section-card" data-sec="quiz">
            <span class="section-card-icon" aria-hidden="true">🏆</span><h3>Meilleur score récent</h3>
            <p class="best-score" data-best-any>Aucun quiz passé pour l’instant</p>
            <p>{len(bank["questions"])} questions dans la banque, tous chapitres confondus.</p>
          </div>
        </div>
        <h2 class="section-title">Quiz par chapitre</h2>
        <div class="section-cards">{cards}</div>
      </section>
      <section class="content-section" aria-labelledby="weak-title">
        <h2 class="section-title" id="weak-title">Vos points faibles</h2>
        <p>Chapitres où vous faites le plus d'erreurs, d'après votre historique :</p>
        <div id="weak-topics"><p class="empty-note">Passez quelques quiz pour personnaliser cette analyse.</p></div>
      </section>
      <section class="content-section" aria-labelledby="hist-title">
        <h2 class="section-title" id="hist-title">Historique des résultats</h2>
        <div class="table-wrapper"><table class="data-table">
          <thead><tr><th>Date</th><th>Session</th><th>Score</th></tr></thead>
          <tbody id="quiz-history-body"></tbody>
        </table></div>
        <p id="quiz-history-empty" class="empty-note">Aucun résultat pour l’instant — votre historique apparaîtra ici après votre premier quiz.</p>
        <p><button type="button" class="btn-quiz btn-secondary" id="btn-clear-history">Effacer l’historique</button></p>
      </section>
"""
    page = shell("../", "quizzes", "quizzes", "Quizzes",
                 "Quiz par chapitre, mode examen chronométré, historique et points faibles",
                 [("Accueil", "index.html"), ("Quizzes", None)], body,
                 extra_scripts=["js/quiz-data.js"])
    (ROOT / "quizzes" / "index.html").write_text(page, encoding="utf-8")
    runner = shell("../", "quizzes", "quizzes", "Session de quiz",
                   "Répondez, validez, consultez la correction",
                   [("Accueil", "index.html"), ("Quizzes", "quizzes/index.html"), ("Session", None)],
                   runner_body("chapter", "Quizzes"),
                   extra_scripts=["js/quiz-data.js", "js/quiz-engine.js"])
    (ROOT / "quizzes" / "quiz.html").write_text(runner, encoding="utf-8")


def build_examens(bank):
    cards = ""
    for n in ("1", "2", "3"):
        ex = bank["exams"][n]
        mods = {}
        for qid in ex["qids"]:
            m = bank["questions"][qid]["module"]
            mods[m] = mods.get(m, 0) + 1
        mix = " · ".join(f'{MODULES[m]["label"]} : {c}' for m, c in mods.items())
        cards += (f'<a class="section-card" data-sec="examen" href="examen.html?id={n}">'
                  f'<span class="section-card-icon" aria-hidden="true">📝</span>'
                  f'<h3>{esc(ex["title"])}</h3><p>{len(ex["qids"])} questions · {ex["minutes"]} minutes · {esc(mix)}.</p>'
                  f'<span class="best-score" data-exam-best="{n}">Pas encore passé</span><br>'
                  f'<span class="card-cta">Démarrer (chronomètre) →</span></a>')
    body = f"""
      <section class="content-section">
        <div class="alert alert-info"><div class="alert-content">
          <p class="alert-title">Conditions d'examen</p>
          <p class="alert-text">Chronomètre visible, soumission automatique à la fin du temps, navigation libre entre les questions (grille numérotée), aucune aide pendant l'épreuve. À la fin : score par module et <strong>correction détaillée avec explications</strong> de chaque question. Les trois sujets mélangent tous les modules ; une même question peut revenir d'un sujet à l'autre avec des propositions dans un ordre différent.</p>
        </div></div>
        <div class="section-cards">{cards}</div>
      </section>
"""
    page = shell("../", "examens", "examens", "Examens blancs",
                 "3 examens complets de 45 questions en 60 minutes, en conditions réelles",
                 [("Accueil", "index.html"), ("Examens", None)], body,
                 extra_scripts=["js/quiz-data.js"])
    (ROOT / "examens" / "index.html").write_text(page, encoding="utf-8")
    runner = shell("../", "examens", "examens", "Examen blanc",
                   "Session chronométrée — correction détaillée à la fin",
                   [("Accueil", "index.html"), ("Examens", "examens/index.html"), ("Session", None)],
                   runner_body("mock", "Examens"),
                   extra_scripts=["js/quiz-data.js", "js/quiz-engine.js"])
    (ROOT / "examens" / "examen.html").write_text(runner, encoding="utf-8")


def build_qcm(bank):
    sets_info = [("syntaxe", "⚡", "Syntaxe",
                  "Mots-clés, attributs (%TYPE, %NOTFOUND…) et fonctions DBMS_LOB : la forme exacte du code."),
                 ("concepts", "🧠", "Concepts",
                  "Définitions du glossaire dans les deux sens : terme → définition et définition → terme."),
                 ("trouble", "🛠️", "Dépannage (troubleshooting)",
                  "Exceptions PL/SQL et erreurs ORA- : diagnostiquer ce qui a échoué et pourquoi.")]
    cards = ""
    for key, icon, label, desc in sets_info:
        n = len(bank["sets"][key])
        cards += (f'<a class="section-card" data-sec="qcm" href="qcm.html?set={key}">'
                  f'<span class="section-card-icon" aria-hidden="true">{icon}</span>'
                  f'<h3>{esc(label)}</h3><p>{esc(desc)}</p><p><strong>{n} questions</strong></p>'
                  f'<span class="card-cta">S’entraîner →</span></a>')
    body = f"""
      <section class="content-section">
        <p>Entraînement rapide, une question à la fois, avec <strong>retour immédiat</strong> et explication après chaque réponse. En mode <strong>répétition espacée</strong>, les questions ratées reviennent en fin de série et vos points faibles sont priorisés aux sessions suivantes.</p>
        <div class="section-cards">{cards}
          <a class="section-card" data-sec="qcm" href="qcm.html?set=srs">
            <span class="section-card-icon" aria-hidden="true">↺</span><h3>Répétition espacée</h3>
            <p>15 questions choisies parmi vos plus faibles (d'après vos réponses précédentes), + les erreurs reviennent dans la session.</p>
            <p><strong data-srs-mastery>Aucune série travaillée pour l’instant</strong></p>
            <span class="card-cta">Réviser mes points faibles →</span></a>
        </div>
      </section>
"""
    cards = '<a class="section-card" data-sec="qcm" href="complet.html"><span class="section-card-icon" aria-hidden="true">📚</span><h3>QCM complet par chapitre</h3><p>PL/SQL, BDRO et Multimédia : toutes les questions, filtres par thème et par type, progression sauvegardée et reprise des erreurs.</p><span class="card-cta">Ouvrir le QCM complet →</span></a>' + cards
    page = shell("../", "qcm", "qcm", "QCM — entraînement rapide",
                 "Séries thématiques avec retour immédiat et répétition espacée",
                 [("Accueil", "index.html"), ("QCM", None)], body,
                 extra_scripts=["js/quiz-data.js"])
    (ROOT / "qcm" / "index.html").write_text(page, encoding="utf-8")
    runner = shell("../", "qcm", "qcm", "Session QCM",
                   "Retour immédiat après chaque réponse",
                   [("Accueil", "index.html"), ("QCM", "qcm/index.html"), ("Session", None)],
                   runner_body("qcm", "QCM"),
                   extra_scripts=["js/quiz-data.js", "js/quiz-engine.js"])
    (ROOT / "qcm" / "qcm.html").write_text(runner, encoding="utf-8")


def build_fiches_index(bank):
    cards, chips = "", ""
    chips += '<button type="button" class="filter-chip" data-filter="all" aria-pressed="true">Tous</button>'
    for mod, mm in MODULES.items():
        chips += f'<button type="button" class="filter-chip" data-filter="{mod}" aria-pressed="false">{esc(mm["label"])}</button>'
    for c in bank["chapters"]:
        search_text = f'{c["title"]} {c["desc"]} ' + " ".join(c["obj"])
        cards += (f'<article class="exercise-card fiche-card" data-module="{esc(c["module"])}" data-sec="{MODULES[c["module"]]["sec"]}" data-search="{esc(search_text)}">'
                  f'<div class="exercise-header"><span class="exercise-number">📄</span>'
                  f'<div class="exercise-title"><h3>{esc(c["title"])}</h3>'
                  f'<div class="exercise-meta"><span>{esc(MODULES[c["module"]]["label"])}</span><span>⏱ ≈ {c["min"]} min</span></div></div></div>'
                  f'<p>{esc(c["desc"])}</p>'
                  f'<div class="fiche-actions">'
                  f'<a href="{esc(c["ficheHtml"])}">Lire la fiche HTML</a>'
                  f'<a class="pdf" href="{esc(c["fichePdf"])}" download>⬇ PDF</a>'
                  f'<a href="../chapitres/{esc(c["file"])}">Chapitre lié</a></div></article>')
    body = f"""
      <section class="content-section">
        <p>Une fiche par chapitre (14) : l'essentiel du cours — définitions, syntaxe, code, pièges — dans une carte claire, lisible sur téléphone et <strong>imprimable</strong>. Ouvrez la version HTML pour une lecture confortable, ou téléchargez le PDF.</p>
        <div class="fiche-controls">
          <label class="visually-hidden" for="fiche-search">Rechercher dans les fiches</label>
          <input id="fiche-search" class="fiche-search" type="search" placeholder="Rechercher une fiche (ex. BLOB, curseur, VARRAY…)…" autocomplete="off">
          <div class="filter-chips" role="group" aria-label="Filtrer par module">{chips}</div>
        </div>
        <div class="cards-grid">{cards}</div>
        <p class="alert alert-info"><strong>Astuce :</strong> depuis une fiche ouverte, le bouton « Imprimer » produit une version propre, sans navigation. Les PDF sont au format téléphone : aucun défilement horizontal nécessaire.</p>
      </section>
"""
    page = shell("../", "fiches", "fiches", "Fiches mémoire",
                 "14 fiches de révision imprimables, une par chapitre, en HTML et en PDF",
                 [("Accueil", "index.html"), ("Fiches", None)], body,
                 extra_scripts=["js/quiz-data.js"])
    (FICHES / "index.html").write_text(page, encoding="utf-8")


def write_redirects(names):
    for name in names:
        stub = f"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="UTF-8">
  <meta http-equiv="refresh" content="0; url=../chapitres/{esc(name)}">
  <link rel="canonical" href="../chapitres/{esc(name)}">
  <title>Page déplacée — Akari</title>
</head>
<body>
  <p>Cette page a déménagé dans la section <a href="../chapitres/{esc(name)}">Chapitres</a> du nouveau site. Redirection en cours…</p>
</body>
</html>
"""
        (PAGES / name).write_text(stub, encoding="utf-8")


def fix_search_data():
    p = ROOT / "js" / "search-data.js"
    t = p.read_text(encoding="utf-8")
    t2 = re.sub(r'"u":"pages/', '"u":"chapitres/', t)
    if t2 != t:
        p.write_text(t2, encoding="utf-8")
        print(f"search-data.js: {t.count(chr(34)+'u'+chr(34)+':'+chr(34)+'pages/')} URLs rewritten")


def main():
    for d in (CHAP_DIR, ROOT / "quizzes", ROOT / "examens", ROOT / "qcm"):
        d.mkdir(exist_ok=True)
    bank = build_bank()

    # sanity: every chapter has questions, fiche files exist
    for c in bank["chapters"]:
        assert bank["byChapter"].get(c["id"]), c["id"]
        assert (FICHES / c["ficheHtml"]).exists(), c["ficheHtml"]
        assert (FICHES / c["fichePdf"]).exists(), c["fichePdf"]

    # quiz-data.js (generated bank)
    (ROOT / "js" / "quiz-data.js").write_text(
        "/* Generated by tools/build-platform.py — do not edit by hand. Source: legacy chapter\n"
        "   checkpoints (verbatim), glossaire.html terms, PL/SQL-2 syntax additions. */\n"
        "window.AKARI_QUIZ = " + json.dumps(bank, ensure_ascii=False) + ";\n", encoding="utf-8")

    # chapters (+ glossaire/bilan) -> chapitres/, checkpoints stripped
    names = []
    for idx, (chap, fname, mod, title, *_rest) in enumerate(CHAPTERS):
        src = PAGES / fname
        if 'http-equiv="refresh"' in src.read_text(encoding="utf-8"):
            src = CHAP_DIR / fname  # re-run: source already moved
        text = transform_source(
            src.read_text(encoding="utf-8"), "../", "chapitres", "chapitres", fname,
            [("Accueil", "index.html"), ("Chapitres", "chapitres/index.html"), (title, None)],
            cta_html=chapter_quiz(bank, chap) + chapter_cta(bank, chap), pager_html=chapter_pager(idx),
            data_section=MODULES[mod]["sec"])
        (CHAP_DIR / fname).write_text(text, encoding="utf-8")
        names.append(fname)

    for extra, label, cta in (
            ("glossaire.html", "Glossaire",
             '<section class="chapter-end-quiz"><div><h3>Entraînez-vous</h3>'
             '<p>Questions de concepts générées depuis ce glossaire, dans la section QCM.</p></div>'
             '<a class="btn-platform" href="../qcm/qcm.html?set=concepts">QCM Concepts →</a></section>'),
            ("bilan.html", "Bilan & Limites",
             '<section class="chapter-end-quiz"><div><h3>Prêt pour le jour J ?</h3>'
             '<p>Simulez un examen complet de 45 questions en 60 minutes.</p></div>'
             '<a class="btn-platform" href="../examens/index.html">Examens blancs →</a></section>')):
        src = PAGES / extra
        if 'http-equiv="refresh"' in src.read_text(encoding="utf-8"):
            src = CHAP_DIR / extra
        text = transform_source(
            src.read_text(encoding="utf-8"), "../", "chapitres", "chapitres", extra,
            [("Accueil", "index.html"), ("Chapitres", "chapitres/index.html"), (label, None)],
            cta_html=cta, data_section="tools")
        (CHAP_DIR / extra).write_text(text, encoding="utf-8")
        names.append(extra)

    # fiche pages: new chrome + actions (content untouched)
    by_html = {c["ficheHtml"]: c for c in bank["chapters"]}
    for c in bank["chapters"]:
        p = FICHES / c["ficheHtml"]
        text = p.read_text(encoding="utf-8")
        if 'class="topnav"' not in text:
            text = transform_source(text, "../", "fiches", "fiches", c["ficheHtml"],
                                    [("Accueil", "index.html"), ("Fiches", "Fiches_revision/index.html"), (c["title"], None)])
            # insert actions after the page-header closes (NOT after the topnav header)
            text = re.sub(r'(<header class="page-header".*?</header>)',
                          lambda m: m.group(1) + "\n      " + fiche_actions(c), text, count=1, flags=re.S)
            text = text.replace("</body>", '<script src="../js/quiz-data.js"></script>\n</body>', 1)
            p.write_text(text, encoding="utf-8")

    # new section pages
    build_home(bank)
    build_chapitres_index(bank)
    build_quizzes_index(bank)
    build_examens(bank)
    build_qcm(bank)
    build_fiches_index(bank)

    # legacy pages/ -> redirect stubs, and fix global search URLs
    write_redirects(names)
    fix_search_data()

    nq = len(bank["questions"])
    print(f"OK: {len(bank['chapters'])} chapters, {nq} questions, "
          f"sets={ {k: len(v) for k, v in bank['sets'].items()} }, exams=3x45")
    print("Per chapter:", {c['id']: len(bank['byChapter'][c['id']]) for c in bank['chapters']})


if __name__ == "__main__":
    main()
