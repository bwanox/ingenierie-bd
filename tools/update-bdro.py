#!/usr/bin/env python3
"""Met à jour la partie BDRO du site (chapitres, TP, fiches, quiz, navigation, recherche)."""
import importlib.util
import json
import pathlib
import re
from html.parser import HTMLParser

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
CHAP = ROOT / "chapitres"
FICHES = ROOT / "Fiches_revision"
BANK = TOOLS / "quiz-bank.json"


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


bp = load_module("build_platform", TOOLS / "build-platform.py")
bf = load_module("build_bdro_fiches", TOOLS / "build-bdro-fiches.py")

NEW_QS = {
    "bdro-c1": {
        "q": "Que désigne l'acronyme BDRO ?",
        "opts": ["Base de données relationnelle-objet", "Base de données orientée objet pure", "Base de données réseau"],
        "a": 0,
        "exp": "BDRO = base de données relationnelle-objet, modèle hybride qui combine relationnel et objet (p.1-18).",
        "chap": "bdro", "module": "objet",
    },
    "bdro-c2": {
        "q": "Pourquoi introduit-on le modèle objet-relationnel ?",
        "opts": ["Pour multiplier les jointures entre tables", "Pour réduire le nombre de tables et de jointures en regroupant des données complexes", "Pour supprimer SQL"],
        "a": 1,
        "exp": "Le modèle objet-relationnel regroupe plusieurs tables en une seule et réduit les jointures (p.5-6, p.13-14).",
        "chap": "bdro", "module": "objet",
    },
    "bdro-c3": {
        "q": "Quelle norme normalise l'extension objet du SQL relationnel ?",
        "opts": ["SQL3", "ODMG", "HTML5"],
        "a": 0,
        "exp": "SQL3 est la norme ISO des SGBD relationnels-objets, extension du SQL relationnel (p.15).",
        "chap": "bdro", "module": "objet",
    },
    "bdro-c4": {
        "q": "Que représente un OID dans une table objet ?",
        "opts": ["Un index de colonne", "Un identifiant physique d'objet qui sert de référence", "Un type de LOB"],
        "a": 1,
        "exp": "Chaque ligne d'une table objet possède un OID, identifiant physique unique utilisable comme référence (p.17, p.23).",
        "chap": "bdro", "module": "objet",
    },
    "bdro-c5": {
        "q": "Quelle syntaxe crée un type structuré (type objet) ?",
        "opts": ["CREATE TYPE t AS OBJECT (...);", "CREATE TABLE t OF OBJECT;", "CREATE TYPE t AS VARRAY(5) OF NUMBER;"],
        "a": 0,
        "exp": "Un type structuré se déclare avec CREATE TYPE nom AS OBJECT (attributs, méthodes) (p.19).",
        "chap": "bdro", "module": "objet",
    },
    "bdro-c6": {
        "q": "Où déclare-t-on les contraintes d'intégrité d'une table objet ?",
        "opts": ["Dans le type objet", "Dans la table, lors du CREATE TABLE ... OF type", "Uniquement dans un trigger"],
        "a": 1,
        "exp": "Le type ne porte pas de contrainte d'intégrité ; les contraintes et les DEFAULT se déclarent sur la table (p.19, p.21-22).",
        "chap": "bdro", "module": "objet",
    },
    "bdro-c7": {
        "q": "Que fait DROP TYPE voiture_type FORCE lorsque parking_type en dépend ?",
        "opts": ["Il refuse la suppression", "Il supprime voiture_type et laisse parking_type invalide", "Il supprime aussi parking_type"],
        "a": 1,
        "exp": "DROP TYPE est refusé si un objet en dépend ; FORCE supprime le type et laisse les dépendants invalides (p.20, fichier 01).",
        "chap": "bdro", "module": "objet",
    },
    "bdro-c8": {
        "q": "Comment accéder à l'attribut model de la voiture d'une personne dans une requête ?",
        "opts": ["p.voiture.model avec un alias de table p", "p.model directement", "TABLE(p.voiture)"],
        "a": 0,
        "exp": "Il faut un alias de table pour descendre dans l'objet : p.voiture.model ; sans alias, Oracle renvoie ORA-00904 (p.26, fichier 03).",
        "chap": "bdro", "module": "objet",
    },
    "bdro-c9": {
        "q": "Dans l'exercice 1, comment insérer une personne avec sa voiture ?",
        "opts": ["INSERT INTO personnes_table VALUES ('Hassani', 'Sara', DATE '1995-03-12', voiture_type('45B777', 'Logan', 'Dacia', 5));", "INSERT INTO voiture_type VALUES ('45B777', 'Logan', 'Dacia', 5);", "UPDATE personnes_table SET voiture = NULL;"],
        "a": 0,
        "exp": "Le constructeur voiture_type(...) est obligatoire ; le constructeur personne_type est facultatif (p.24-25, fichier 03).",
        "chap": "bdro", "module": "objet",
    },
    "bdro-c10": {
        "q": "Que fait CREATE TYPE typeNom AS CHAR(20); sur Oracle 26ai Free ?",
        "opts": ["Crée un type distinct valide", "Est refusé (PLS-00103) : Oracle attend AS OBJECT ou une collection", "Crée une table objet"],
        "a": 1,
        "exp": "Le cours présente le type distinct p.18, mais testé sur Oracle 26ai Free cette syntaxe est refusée (PLS-00103) (90_probes P1).",
        "chap": "bdro", "module": "objet",
    },
    "bdro-c11": {
        "q": "Dans l'exercice 2, comment mettre à jour la ville de l'adresse du salarié 123 ?",
        "opts": ["UPDATE salaries_table SET adresse.ville = 'KENITRA' WHERE immatriculation = 123;", "UPDATE adresse_type SET ville = 'KENITRA';", "UPDATE salaries_table s SET s.adresse.ville = 'KENITRA' WHERE s.immatriculation = 123;"],
        "a": 2,
        "exp": "On utilise un alias de table et on descend dans l'attribut adresse : s.adresse.ville (p.28, fichier 04).",
        "chap": "bdro", "module": "objet",
    },
    "bdro-c12": {
        "q": "Quel est l'intérêt principal d'une table objet-relationnelle par rapport à plusieurs tables relationnelles ?",
        "opts": ["Elle supprime toutes les contraintes", "Elle regroupe des données complexes et réduit les jointures", "Elle interdit les types utilisateur"],
        "a": 1,
        "exp": "Le modèle objet-relationnel regroupe les données en une table unique et réduit le nombre de jointures (p.5-6, p.13-16).",
        "chap": "bdro", "module": "objet",
    },
    "bdro-c13": {
        "q": "À quoi sert REF(v) dans une table objet ?",
        "opts": ["À obtenir une référence (pointeur) vers l'objet de la ligne", "À supprimer l'objet", "À convertir l'objet en BLOB"],
        "a": 0,
        "exp": "REF(v) renvoie une référence vers l'objet ; chaque ligne d'une table objet possède un OID (p.23, fichier 02).",
        "chap": "bdro", "module": "objet",
    },
    "objet-c4": {
        "q": "Quelle est la différence principale entre un VARRAY et une table imbriquée ?",
        "opts": ["Un VARRAY est stocké hors ligne ; une table imbriquée est en ligne", "Un VARRAY a une taille maximale fixe et est ordonné ; une table imbriquée est illimitée et non ordonnée", "Un VARRAY n'accepte que des nombres"],
        "a": 1,
        "exp": "VARRAY : ordonné, taille maximale fixe ; table imbriquée : illimitée, non ordonnée, stockée dans une table séparée (p.29-30, p.35-37).",
        "chap": "objet", "module": "objet",
    },
    "objet-c5": {
        "q": "Comment déclarer une table imbriquée dans une table parente ?",
        "opts": ["CREATE TABLE t (... col VARRAY(5));", "CREATE TABLE t (... col TABLE OF type);", "CREATE TABLE t (... col type_table) NESTED TABLE col STORE AS tab;"],
        "a": 2,
        "exp": "On déclare un type TABLE OF, puis la colonne avec NESTED TABLE col STORE AS tab (p.36-37, fichier 07).",
        "chap": "objet", "module": "objet",
    },
    "objet-c6": {
        "q": "Que représente employe_type2() dans un INSERT ?",
        "opts": ["Un NULL", "Une table imbriquée vide", "Une erreur de syntaxe"],
        "a": 1,
        "exp": "employe_type2() construit une collection vide ; l'absence de colonne dans l'INSERT produit un NULL (p.39, fichier 07).",
        "chap": "objet", "module": "objet",
    },
    "objet-c7": {
        "q": "Quelle erreur Oracle est attendue si on insère dans TABLE(SELECT ...) alors que la collection est NULL ?",
        "opts": ["ORA-00001", "ORA-01427", "ORA-22908"],
        "a": 2,
        "exp": "ORA-22908 signale une collection NULL ou aucune ligne ; ORA-01427 signale plusieurs lignes (p.40, fichier 07).",
        "chap": "objet", "module": "objet",
    },
    "objet-c8": {
        "q": "Que fait la méthode COUNT sur une collection Oracle ?",
        "opts": ["Elle ignore les NULL et les éléments supprimés", "Elle compte les éléments non supprimés, y compris les NULL", "Elle retourne la limite du VARRAY"],
        "a": 1,
        "exp": "Testé sur Oracle 26ai Free : COUNT compte les NULL mais pas les éléments supprimés ; le cours p.41 dit que les NULL ne sont pas comptés (fichier 08).",
        "chap": "objet", "module": "objet",
    },
    "objet-c9": {
        "q": "Quelle méthode renvoie NULL pour une table imbriquée ?",
        "opts": ["LIMIT", "COUNT", "FIRST"],
        "a": 0,
        "exp": "LIMIT renvoie la taille maximale d'un VARRAY et NULL pour une table imbriquée (p.41, fichier 08).",
        "chap": "objet", "module": "objet",
    },
    "objet-c10": {
        "q": "Peut-on utiliser DELETE(n) sur un VARRAY ?",
        "opts": ["Oui, pour supprimer un élément", "Non, DELETE(n) n'est pas applicable à un VARRAY", "Oui, mais seulement sur le dernier"],
        "a": 1,
        "exp": "DELETE(n) s'utilise sur une table imbriquée ; sur un VARRAY, on utilise TRIM ou DELETE sans argument (p.41, 90_probes P6).",
        "chap": "objet", "module": "objet",
    },
    "objet-c11": {
        "q": "Que se passe-t-il si on appelle TRIM sur une collection vide ?",
        "opts": ["Rien", "ORA-06532", "ORA-06533"],
        "a": 2,
        "exp": "TRIM sur une taille interne 0 déclenche ORA-06533 ; EXTEND sur un VARRAY plein déclenche ORA-06532 (p.41, Oracle 26ai Free).",
        "chap": "objet", "module": "objet",
    },
    "objet-c12": {
        "q": "Peut-on écrire SELECT h.t.COUNT FROM h; en SQL ?",
        "opts": ["Oui, toujours", "Non : les méthodes de collection ne sont pas utilisables dans les LMD SQL (ORA-00904)", "Oui, avec TABLE()"],
        "a": 1,
        "exp": "Les méthodes de collection sont réservées à PL/SQL ; en SQL, Oracle renvoie ORA-00904 (p.41, 90_probes P7).",
        "chap": "objet", "module": "objet",
    },
    "objet-c13": {
        "q": "Après DELETE(2) sur une table imbriquée [10, NULL, 30], que valent COUNT et LAST ?",
        "opts": ["COUNT=2, LAST=3", "COUNT=3, LAST=2", "COUNT=2, LAST=2"],
        "a": 0,
        "exp": "La case 2 est supprimée : COUNT compte 10 et 30 (2), LAST reste 3 car l'indice 3 existe encore (p.41, lab).",
        "chap": "objet", "module": "objet",
    },
    "objet-c14": {
        "q": "Après DELETE(3) sur une table imbriquée [10, NULL, 30], que vaut LAST ?",
        "opts": ["3", "2", "NULL"],
        "a": 1,
        "exp": "LAST recule au dernier élément existant : 2 ; COUNT vaut 2 (p.41, lab).",
        "chap": "objet", "module": "objet",
    },
}

EXPLICIT_SETS = {
    "syntaxe": ["bdro-c5", "bdro-c9", "bdro-c11", "objet-c5", "objet-c6", "objet-c12"],
    "concepts": list(NEW_QS),
    "trouble": ["bdro-c10", "objet-c7", "objet-c11", "objet-c12"],
}


def fix_bug(s):
    return s.replace("06777777" + "92", "06777777").replace("92" + "hada", "hada")


def update_bank():
    bank = json.loads(BANK.read_text(encoding="utf-8"))
    meta = bp.parse_course_extra()
    bank["chapters"] = [
        {"id": chap, "file": fname, "module": mod, "title": title,
         "desc": desc, "ficheHtml": fhtml, "fichePdf": fpdf,
         "min": meta.get(fname, {}).get("min", 30),
         "lvl": meta.get(fname, {}).get("lvl", ""),
         "obj": meta.get(fname, {}).get("obj", [])}
        for chap, fname, mod, title, fhtml, fpdf, desc in bp.CHAPTERS
    ]
    for q in bank["questions"].values():
        q["q"] = fix_bug(q["q"])
        q["opts"] = [fix_bug(o) for o in q["opts"]]
        q["exp"] = fix_bug(q["exp"])
    for qid, q in NEW_QS.items():
        if qid not in bank["questions"]:
            bank["questions"][qid] = q
            bank["byChapter"].setdefault(q["chap"], []).append(qid)
    for chap, ids in list(bank["byChapter"].items()):
        seen = []
        for qid in ids:
            if qid in bank["questions"] and qid not in seen:
                seen.append(qid)
        bank["byChapter"][chap] = seen

    def textof(q):
        return q["q"] + " " + " ".join(q["opts"]) + " " + q["exp"]

    syntax_re = re.compile(
        r"%TYPE|%ROWTYPE|%NOTFOUND|DBMS_|SELECT|OPEN|FETCH|ELSIF|EXIT|EMPTY_BLOB|"
        r"LOADBLOB|FOR EACH|RETURN|IN OUT|DIRECTORY|VARRAY|TABLE\(|RAISE_APPLICATION|"
        r"END IF|LOOP|GETLENGTH|SUBSTR|CHARGER_MEDIA|EXTRAIRE_MEDIA")
    sets = {
        "syntaxe": [qid for qid, q in bank["questions"].items()
                    if syntax_re.search(q["q"] + " " + q["opts"][q["a"]])],
        "concepts": [qid for qid in bank["questions"] if "-g" in qid or "-r" in qid],
        "trouble": [qid for qid, q in bank["questions"].items()
                    if "ORA-" in textof(q) or "NO_DATA_FOUND" in textof(q) or "TOO_MANY_ROWS" in textof(q)],
    }
    for key, ids in EXPLICIT_SETS.items():
        for qid in ids:
            if qid in bank["questions"] and qid not in sets[key]:
                sets[key].append(qid)
    bank["sets"] = sets
    for ex in bank["exams"].values():
        ex["qids"] = [qid for qid in ex["qids"] if qid in bank["questions"]]
        assert len(ex["qids"]) == 45, ex["id"]
    BANK.write_text(json.dumps(bank, ensure_ascii=False, indent=1), encoding="utf-8")
    (ROOT / "js" / "quiz-data.js").write_text(
        "/* Generated by tools/build-platform.py — do not edit by hand. Source: legacy chapter\n"
        "   checkpoints (verbatim), glossaire.html terms, PL/SQL-2 syntax additions. */\n"
        "window.AKARI_QUIZ = " + json.dumps(bank, ensure_ascii=False) + ";\n", encoding="utf-8")
    return bank


def render_blocks(blocks):
    out = []
    for b in blocks:
        if b[0] == "raw":
            out.append(b[1])
        else:
            out.append(bf.render_html([b]))
    return "\n".join(out)


def render_sections(sections):
    out = []
    for sec in sections:
        out.append(f'<section class="content-section" id="{sec["id"]}">'
                   f'<h2 class="section-title">{sec["title"]}</h2>'
                   f'{render_blocks(sec["blocks"])}</section>')
    return "\n".join(out)


def lab_html():
    return """
<div class="collection-lab" id="collection-lab">
  <div class="lab-controls">
    <fieldset class="lab-kind">
      <legend>Type de collection</legend>
      <label><input type="radio" name="lab-kind" value="nested" checked> Table imbriquée</label>
      <label><input type="radio" name="lab-kind" value="varray"> VARRAY(5)</label>
    </fieldset>
    <label class="lab-field" for="lab-value">Valeur à ajouter (EXTEND)
      <input id="lab-value" type="text" value="40" inputmode="numeric">
    </label>
    <label class="lab-field" for="lab-index">Indice n (DELETE(n) / EXISTS(n))
      <input id="lab-index" type="number" min="1" value="2">
    </label>
  </div>
  <div class="lab-actions">
    <button type="button" id="lab-extend" class="btn-quiz btn-primary">EXTEND</button>
    <button type="button" id="lab-trim" class="btn-quiz btn-secondary">TRIM</button>
    <button type="button" id="lab-delete-at" class="btn-quiz btn-secondary">DELETE(n)</button>
    <button type="button" id="lab-delete-all" class="btn-quiz btn-secondary">DELETE</button>
    <button type="button" id="lab-reset" class="btn-quiz btn-secondary">Réinitialiser</button>
  </div>
  <p id="lab-delete-note" class="lab-note">DELETE(n) supprime l’élément à l’indice n ; la case reste visible comme trou.</p>
  <div id="lab-slots" aria-label="Éléments de la collection"></div>
  <dl class="lab-metrics" id="lab-metrics" aria-live="polite">
    <div><dt>COUNT</dt><dd id="lab-count">3</dd></div>
    <div><dt>FIRST</dt><dd id="lab-first">1</dd></div>
    <div><dt>LAST</dt><dd id="lab-last">3</dd></div>
    <div><dt>LIMIT</dt><dd id="lab-limit">NULL</dd></div>
    <div><dt>EXISTS(n)</dt><dd id="lab-exists">EXISTS(2) = TRUE</dd></div>
  </dl>
  <p id="lab-status" class="lab-status" role="status" aria-live="polite"></p>
  <noscript><p class="alert alert-warning">Activez JavaScript pour utiliser le simulateur.</p></noscript>
</div>
"""


def bdro_sections():
    return [
        {"id": "evolution", "title": "Pourquoi le modèle objet-relationnel ?", "blocks": [
            bf.p("<strong>Avantages du relationnel (p.2-4)</strong>"),
            bf.ul([
                "Indépendance données / traitements ; modèle formel (théorie de la normalisation) ; langage déclaratif et standardisé (SQL) ; partage entre utilisateurs.",
                "Centralisation : moins de redondances, unicité des saisies, contrôles centralisés ; modèle simple, très utilisé en gestion.",
                "Cohérence dans le temps : règles de gestion programmées côté base, sécurité en cas de panne, sauvegarde et restauration.",
            ]),
            bf.p("<strong>Limites (p.5-6)</strong> : les entités du monde réel sont éclatées en plusieurs relations ; jointures et tables se multiplient ; performances mauvaises pour ces applications ; impossible de définir de nouveaux domaines avec leurs fonctions. Un <em>objet complexe</em> est caractérisé par une structure de valeurs, pas par une seule valeur."),
            bf.p("<strong>Bases de données orientées objet, BDOO (p.7-10)</strong>"),
            bf.ul([
                "Nées de la convergence des bases de données et de la programmation objet ; premier SGBD objet : Gemstone, 1983 (extension de Smalltalk).",
                "Avantages : pointeurs (moins de jointures), tables imbriquées qui s'affranchissent de la 1NF (modèle <em>NF2</em>, Non First Normal Form), liens par OID.",
                "Normalisation : ODMG, 1993, pour les SGBD objet « purs ».",
                "Problèmes : moins souples que le relationnel (plusieurs applications, montée en charge) et peu d'informaticiens formés.",
            ]),
            bf.p("<strong>La solution : combiner objet et relationnel (p.11-12)</strong>. Avant cela, le relationnel stockait déjà du non structuré en <code>BLOB</code>. Historique cité par le cours : UniSQL (1992), puis Open ODB ; Illustra, version commerciale de Postgres (1993) ; Informix intègre Illustra (1996) ; IBM et Oracle ajoutent l'objet (1997)."),
            bf.p("<strong>Exemple TPersonne (p.13-14)</strong> : en objet-relationnel, la colonne <code>Voiture</code> (modèle, marque, puissance) contient une collection. En relationnel, il faut deux tables reliées par <code>ID_P</code> :"),
            bf.table(["Table", "Colonnes"], [
                ["TPersonne", "Nom, Prénom, Date de naissance, Nbre d'enfant, ID_P"],
                ["TVoiture", "Modèle, Marque, PuissanceF, ID_P"],
            ]),
            bf.p("Cette solution évite la redondance mais pénalise l'accès : pour retrouver les voitures, on passe par les personnes (p.14)."),
            bf.p("<strong>SQL3 (p.15)</strong> : norme ISO, extension du SQL relationnel aux fonctionnalités objet, compatible avec l'ancien SQL."),
            bf.p("<strong>Apports du relationnel-objet (p.16)</strong> : bonnes performances transactionnelles, gestion de données complexes, facilité de gestion, développement plus rapide, requêtes flexibles, stabilité pour les applications objet."),
            bf.table(["Aspect", "Relationnel", "Objet-relationnel"], [
                ["Entités", "Éclatées en plusieurs tables", "Regroupées en une table unique"],
                ["Accès", "Jointures", "Pointeurs / REF, collections"],
                ["Types", "Types standards", "Types utilisateur (TAD)"],
            ]),
            bf.alert("Périmètre vérifié", "Les scripts 01 à 11 et 90_probes ont été exécutés sur <strong>Oracle 26ai Free (23.26)</strong>, pas sur 21c XE. Les blocs affichés sont copiés de <code>tools/bdro-sql/*.sql</code>.", "info"),
        ]},
        {"id": "types", "title": "Types structurés et types distincts", "blocks": [
            bf.p("Le cours distingue deux familles de types : le type distinct (p.18) et les types structurés (p.19-20)."),
            bf.p("Un type structuré (type objet) déclare des attributs et des méthodes ; un OID est créé implicitement pour chaque tuple (p.19)."),
            bf.code("01_types.sql", 1, 15),
            bf.ul([
                "Les attributs ont un nom unique dans le type ; pas de contrainte d'intégrité dans le type (p.19).",
                "Un type ne stocke rien à lui seul : il sert à créer une table objet (p.19) ou à typer un attribut ou une colonne (p.17).",
                "<code>CREATE OR REPLACE TYPE</code> redéfinit un type existant (p.20).",
                "<code>DROP TYPE</code> est refusé si un autre objet en dépend ; <code>FORCE</code> force la suppression et laisse les dépendants invalides (p.20).",
            ]),
            bf.code("01_types.sql", 17, 21),
            bf.alert("Piège p.18 — type distinct", "Le cours présente <code>CREATE TYPE typeNom AS CHAR(20);</code>. Testé sur Oracle 26ai Free, cette syntaxe est refusée (<code>PLS-00103</code>) : Oracle attend <code>AS OBJECT</code> ou une collection. À l'examen, sachez distinguer type distinct et type structuré ; sur Oracle, n'exécutez pas cette ligne telle quelle.", "warning"),
            bf.code("90_probes.sql", 1, 4),
            bf.p("Vérifié sur Oracle 26ai Free : le script <code>90_probes</code> P1 montre le refus ; les types structurés et collections des fichiers 01 à 11 ont été exécutés."),
        ]},
        {"id": "tables", "title": "Tables objet, OID et REF", "blocks": [
            bf.p("Une table relationnelle stocke des valeurs ; une table objet (<code>CREATE TABLE ... OF type</code>) stocke des instances d'objet. Chaque ligne possède un OID et peut être référencée par <code>REF</code> (p.21-23)."),
            bf.code("02_tables.sql", 1, 9),
            bf.code("02_tables.sql", 11, 27),
            bf.ul([
                "Contraintes et <code>DEFAULT</code> se déclarent dans <code>CREATE TABLE ... OF type (...)</code> (p.22).",
                "Chaque ligne correspond à une instance d'objet ; chaque colonne à un attribut du type (p.23).",
                "<code>REF(v)</code> renvoie une référence (pointeur) vers l'objet de la ligne (p.23).",
            ]),
            bf.alert("Piège p.24 — « hérite »", "Le cours dit que <code>personne_type</code> hérite de <code>voiture_type</code> ; en réalité c'est une composition : <code>personne_type</code> contient un attribut <code>voiture</code> de type <code>voiture_type</code>. Il n'y a pas d'héritage entre types ici.", "warning"),
        ]},
        {"id": "exercice1", "title": "Exercice 1 — personnes et voitures", "blocks": [
            bf.p("Énoncé p.24 : créer <code>personnes_table</code> de type <code>personne_type</code> avec <code>nom</code>, <code>prenom</code>, <code>date_naissance</code>, <code>voiture</code> (type <code>voiture_type</code>)."),
            bf.details("Corrigé proposé — Exercice 1 (fichier 03)", [
                bf.code("03_ex1_personnes.sql", 1, 34),
                bf.p("Testé sur Oracle 26ai Free. L'alias de table <code>p</code> est obligatoire pour descendre dans <code>p.voiture.model</code> (p.26) ; sans alias, <code>ORA-00904</code>."),
                bf.code("90_probes.sql", 19, 24),
            ]),
            bf.p("Dates : préférer <code>DATE '1990-01-01'</code> à <code>'01/01/1990'</code> ; les guillemets typographiques sont refusés par Oracle."),
        ]},
        {"id": "exercice2", "title": "Exercice 2 — salariés et adresses", "blocks": [
            bf.p("Énoncé p.28 : structure <code>immatriculation</code>, <code>nom</code>, <code>salaire</code>, <code>cin</code>, <code>adresse</code> (<code>num</code>, <code>rue</code>, <code>ville</code>, <code>cp</code>) ; insérer et mettre à jour."),
            bf.table(["immatriculation", "nom", "salaire", "cin", "adresse"], [
                ["123", "Hamid", "5000", "RA445", "5 Bd narjiss, FES, 53000"],
            ]),
            bf.details("Corrigé proposé — Exercice 2 (fichier 04)", [
                bf.code("04_ex2_adresse.sql", 1, 30),
                bf.p("Testé sur Oracle 26ai Free. <code>adresse</code> est un attribut de type <code>adresse_type</code> (composition) ; la mise à jour descend avec <code>s.adresse.ville</code>."),
            ]),
            bf.p("Suite du cours : collections VARRAY et tables imbriquées (p.29-41) dans le chapitre <a href=\"cours-oracle-objet-relationnel.html\">Collections : VARRAY et tables imbriquées</a>."),
        ]},
    ]


def objet_sections():
    return [
        {"id": "varray", "title": "VARRAY : collection ordonnée à taille fixe", "blocks": [
            bf.alert("Périmètre vérifié", "Scripts 05 à 08 et 90_probes exécutés sur <strong>Oracle 26ai Free (23.26)</strong> ; non testés sur 21c XE. Les blocs sont copiés verbatim de <code>tools/bdro-sql/*.sql</code>.", "info"),
            bf.p("Un VARRAY est une collection ordonnée et limitée en nombre d'éléments d'un même type (p.29-30). Syntaxe : <code>CREATE TYPE nom_type AS VARRAY(nb_max) OF type [NOT NULL];</code> (p.30)."),
            bf.code("05_varray.sql", 1, 15),
            bf.p("Insertion avec le constructeur <code>telephone_type(...)</code> ; <code>TABLE(p.tele)</code> déplie la collection en lignes (p.31-32)."),
            bf.code("05_varray.sql", 17, 27),
            bf.p("En SQL, <code>UPDATE</code> remplace toute la collection ; pour modifier un élément, passer par PL/SQL (p.32-33)."),
            bf.alert("Piège p.34 — réduire la limite", "<code>ALTER TYPE ... MODIFY LIMIT 5 CASCADE</code> agrandit la limite ; essayer de la réduire déclenche une erreur (<code>PLS-00728</code> testé sur Oracle 26ai Free).", "warning"),
            bf.code("05_varray.sql", 29, 32),
            bf.code("90_probes.sql", 15, 18),
        ]},
        {"id": "exercice3", "title": "Exercice 3 — VARRAY en PL/SQL", "blocks": [
            bf.p("Énoncé p.33 : utiliser <code>personne_table</code> et une variable <code>telephone_type</code> pour (1) ajouter un enregistrement, (2) modifier un élément du VARRAY."),
            bf.details("Corrigé proposé — Exercice 3 (fichier 06)", [
                bf.code("06_ex3_plsql.sql", 1, 29),
                bf.p("Testé sur Oracle 26ai Free. Le script utilise <code>DATE '2002-02-01'</code> et le nom <code>'hada'</code>."),
            ]),
        ]},
        {"id": "nested", "title": "Tables imbriquées (NESTED TABLE)", "blocks": [
            bf.p("Une table imbriquée est une collection illimitée et non ordonnée, stockée dans une table de stockage séparée via <code>NESTED TABLE ... STORE AS</code> (p.35-37)."),
            bf.code("07_nested.sql", 1, 13),
            bf.p("Insertion : constructeur <code>employe_type2(...)</code>, collection vide <code>employe_type2()</code>, ou absence de colonne = <code>NULL</code> (p.38-39)."),
            bf.code("07_nested.sql", 15, 25),
            bf.p("Mise à jour et suppression via <code>TABLE(SELECT ...)</code> (p.40)."),
            bf.code("07_nested.sql", 27, 32),
            bf.p("Vérifier NULL vs VIDE avec <code>IS NULL</code>, <code>IS EMPTY</code> et <code>CARDINALITY</code> (p.39-40)."),
            bf.code("07_nested.sql", 34, 42),
            bf.alert("Piège p.35 — imbrication", "Le cours dit qu'Oracle n'autorise qu'un seul niveau ; testé sur Oracle 26ai Free, deux niveaux sont acceptés (script <code>90_probes</code> P2).", "warning"),
            bf.code("90_probes.sql", 5, 14),
            bf.alert("Piège p.40 — TABLE(SELECT ...)", "La sous-requête doit retourner exactement une ligne : collection NULL ou aucune ligne → <code>ORA-22908</code> ; plusieurs lignes → <code>ORA-01427</code>.", "danger"),
            bf.code("90_probes.sql", 25, 30),
            bf.code("07_nested.sql", 44, 47),
        ]},
        {"id": "methodes", "title": "Méthodes de collection et pièges", "blocks": [
            bf.p("Méthodes de collection : utilisables en PL/SQL, pas dans les LMD SQL (p.41)."),
            bf.code("08_methodes.sql", 1, 24),
            bf.table(["Méthode", "Rôle", "VARRAY", "Table imbriquée"], [
                ["COUNT", "Nombre d'éléments non supprimés (NULL compté)", "Oui", "Oui"],
                ["FIRST / LAST", "Premier / dernier indice existant", "Oui", "Oui"],
                ["LIMIT", "Taille maximale", "Oui", "NULL"],
                ["EXISTS(n)", "L'élément n existe-t-il ?", "Oui", "Oui"],
                ["EXTEND / TRIM", "Ajoute / retire en fin", "Oui", "Oui"],
                ["DELETE(n)", "Supprime l'élément n", "Non", "Oui"],
                ["DELETE", "Vide la collection", "Oui", "Oui"],
            ]),
            bf.alert("Pièges p.41 (vérifiés sur Oracle 26ai Free)", "<code>COUNT</code> compte les <code>NULL</code> (le cours dit le contraire) ; <code>EXISTS</code> fonctionne aussi sur un VARRAY ; <code>DELETE(n)</code> est interdit sur un VARRAY ; les méthodes ne s'utilisent pas en SQL (<code>ORA-00904</code>).", "warning"),
            bf.code("90_probes.sql", 31, 38),
            bf.code("90_probes.sql", 39, 44),
            bf.p("Complément hors p.41 : <code>EXTEND</code> ajoute un emplacement ; sur un VARRAY plein, Oracle renvoie <code>ORA-06532</code> ; <code>TRIM</code> sur une collection vide renvoie <code>ORA-06533</code>."),
        ]},
        {"id": "comparaison", "title": "Comparaison VARRAY / table imbriquée", "blocks": [
            bf.table(["Critère", "VARRAY", "Table imbriquée"], [
                ["Taille", "Maximale fixe", "Illimitée"],
                ["Ordre", "Ordonné", "Non ordonné"],
                ["Stockage", "Avec la ligne (en LOB s'il est très grand)", "Table de stockage séparée (NESTED TABLE ... STORE AS)"],
                ["Déclaration", "CREATE TYPE ... AS VARRAY(n) OF ...", "CREATE TYPE ... AS TABLE OF ... puis NESTED TABLE"],
                ["DELETE(n)", "Interdit", "Autorisé"],
                ["LIMIT", "Taille maximale", "NULL"],
            ]),
        ]},
        {"id": "labo", "title": "Labo interactif — simuler les méthodes", "blocks": [
            bf.p("Manipulez une collection et observez <code>COUNT</code>, <code>FIRST</code>, <code>LAST</code>, <code>LIMIT</code> et <code>EXISTS(n)</code>. Le simulateur reprend les règles vérifiées sur Oracle 26ai Free (p.41) : les trous restent visibles, <code>DELETE(n)</code> est désactivé sur un VARRAY, <code>EXTEND</code> sur un VARRAY plein et <code>TRIM</code> sur une collection vide affichent les erreurs Oracle."),
            ("raw", lab_html()),
            bf.p("Après chaque action, le statut explique l'effet et les métriques se mettent à jour."),
        ]},
        {"id": "tp", "title": "Passer au TP", "blocks": [
            bf.p("Les exercices LIVRE et classe sont dans le <a href=\"tp-bdro.html\">TP BDRO</a> (corrigés proposés repliés)."),
        ]},
    ]


def make_chapter_page(bank, chap_id, body, extra_scripts=(), meta_html=None):
    idx, c = next((i, c) for i, c in enumerate(bp.CHAPTERS) if c[0] == chap_id)
    chap, fname, mod, title, fhtml, fpdf, desc = c
    trail = [("Accueil", "index.html"), ("Chapitres", "chapitres/index.html"), (title, None)]
    page = bp.shell("../", "chapitres", "chapitres", title, desc, trail,
                    body + bp.chapter_cta(bank, chap) + bp.chapter_pager(idx),
                    data_section=bp.MODULES[mod]["sec"], extra_scripts=extra_scripts)
    page = re.sub(r'<aside class="sidebar".*?</aside>',
                  lambda m: bp.sidebar("../", "chapitres", fname), page, count=1, flags=re.S)
    if meta_html:
        page = re.sub(r'<div class="page-meta">.*?</div>',
                      f'<div class="page-meta">{meta_html}</div>', page, count=1, flags=re.S)
    return page


def write_chapters(bank):
    bdro_meta = ('<span>📄 <strong>Source :</strong> <cite>2 BDRO.pdf</cite> (p.1-28)</span>'
                 '<span>🗄️ <strong>Test :</strong> Oracle 26ai Free (23.26)</span>'
                 '<span>📘 <strong>Fiche :</strong> <a href="../Fiches_revision/fiche-bdro-concepts.pdf" class="meta-link">PDF</a> / '
                 '<a href="../Fiches_revision/fiche-bdro-concepts.html" class="meta-link">HTML</a></span>')
    objet_meta = ('<span>📄 <strong>Source :</strong> <cite>2 BDRO.pdf</cite> (p.29-41)</span>'
                  '<span>🗄️ <strong>Test :</strong> Oracle 26ai Free (23.26)</span>'
                  '<span>📘 <strong>Fiche :</strong> <a href="../Fiches_revision/fiche-objet-relationnel.pdf" class="meta-link">PDF</a> / '
                  '<a href="../Fiches_revision/fiche-objet-relationnel.html" class="meta-link">HTML</a></span>')
    (CHAP / "cours-bdro-concepts-types-tables.html").write_text(
        make_chapter_page(bank, "bdro", render_sections(bdro_sections()),
                          extra_scripts=["js/playground.js"], meta_html=bdro_meta),
        encoding="utf-8")
    (CHAP / "cours-oracle-objet-relationnel.html").write_text(
        make_chapter_page(bank, "objet", render_sections(objet_sections()),
                          extra_scripts=["js/playground.js", "js/collection-lab.js"], meta_html=objet_meta),
        encoding="utf-8")


def update_tp_bdro():
    p = CHAP / "tp-bdro.html"
    t = p.read_text(encoding="utf-8")
    t = re.sub(r'<details class="corrige">.*?</details>', "", t, flags=re.S)
    details = {
        "exercice1": render_blocks([bf.details("Corrigé proposé — Exercice 1 (VARRAY)", [
            bf.p("Corrigé proposé, non officiel — testé sur Oracle 26ai Free (23.26), pas sur 21c XE."),
            bf.code("09_tp_ex1_varray.sql", 1, 47),
            bf.p("Résultats obtenus :"),
            bf.table(["Requête", "Résultat"], [
                ["Livres du magasin M1 et quantité", "livre 1 : 50 ; livre 2 : 25 ; livre 3 : 25"],
                ["Stock total du livre 2", "145 (25 + 35 + 40 + 45)"],
            ]),
        ])]),
        "exercice2": render_blocks([bf.details("Corrigé proposé — Exercice 2 (NESTED TABLE)", [
            bf.p("Corrigé proposé, non officiel — testé sur Oracle 26ai Free (23.26), pas sur 21c XE."),
            bf.code("10_tp_ex2_nested.sql", 1, 48),
            bf.p("Résultats obtenus :"),
            bf.table(["Requête", "Résultat"], [
                ["Livres du magasin M1 et quantité", "livre 1 : 50 ; livre 2 : 25 ; livre 3 : 25"],
                ["Stock total du livre 2", "145 (25 + 35 + 40 + 45)"],
            ]),
        ])]),
        "exercice3": render_blocks([bf.details("Corrigé proposé — Exercice 3 (classe)", [
            bf.p("Corrigé proposé, non officiel — testé sur Oracle 26ai Free (23.26), pas sur 21c XE."),
            bf.code("11_tp_ex3_classe.sql", 1, 65),
            bf.p("Résultats obtenus :"),
            bf.table(["Requête", "Résultat"], [
                ["Élèves de la classe CM1", "10 FRICOTIN, 14 TARZAN, 18 FANTASIO, 23 BILL"],
                ["Élèves ayant DUBALAI comme professeur", "7 : CE1 (12 CROQUIGNOL, 16 MILOU, 20 DONALD) et les 4 élèves de CM1"],
            ]),
        ])]),
    }
    for sec_id, html in details.items():
        pattern = rf'(<section class="content-section" id="{sec_id}">.*?</section>)'
        t, n = re.subn(pattern, lambda m: m.group(1) + html, t, count=1, flags=re.S)
        assert n == 1, sec_id
    t = t.replace('<span>🗄️ <strong>SGBD :</strong> Oracle / SQL3</span>',
                  '<span>🗄️ <strong>Test :</strong> Oracle 26ai Free (23.26) — corrigés testés</span>')
    t = t.replace('<a href="cours-oracle-objet-relationnel.html">Cours : Objet-relationnel</a>',
                  '<a href="cours-bdro-concepts-types-tables.html">Cours : BDRO</a>\n'
                  '          <a href="cours-oracle-objet-relationnel.html">Cours : Collections</a>')
    p.write_text(t, encoding="utf-8")


def update_tp_plsql():
    p = CHAP / "tp-plsql.html"
    t = p.read_text(encoding="utf-8")
    ajout = f'''<section class="content-section" id="ajout">
        <h2 class="section-title">1. Ajout d'un enregistrement avec varray de téléphones</h2>
        {bf.html_code("06_ex3_plsql.sql", 1, 16, "PL/SQL")}
        <p>Le bloc déclare une variable de type <code>telephone_type</code> (VARRAY de numéros), l'initialise avec deux valeurs, insère un enregistrement dans <code>personne_table</code> et valide la transaction.</p>
        <p>Le script exécuté (fichier 06) utilise <code>telephone_type('0677777777','0614558688')</code> et le nom <code>'hada'</code>. Les valeurs corrigées du TP d'origine sont <code>telephone_type('06777777','14558688',NULL)</code> et <code>'hada'</code>.</p>
      </section>'''
    modif = f'''<section class="content-section" id="modification">
        <h2 class="section-title">2. Modification d'un numéro dans le varray</h2>
        {bf.html_code("06_ex3_plsql.sql", 18, 29, "PL/SQL")}
        <p>Le programme récupère le varray de téléphones de l'étudiant <code>'hada'</code> avec <code>SELECT … INTO</code>, modifie le premier élément (<code>v_tel(1)</code>), puis met à jour la ligne et valide.</p>
      </section>'''
    t, n1 = re.subn(r'<section class="content-section" id="ajout">.*?</section>', lambda m: ajout, t, count=1, flags=re.S)
    t, n2 = re.subn(r'<section class="content-section" id="modification">.*?</section>', lambda m: modif, t, count=1, flags=re.S)
    assert n1 == 1 and n2 == 1
    t = t.replace('<span>🗄️ <strong>Test :</strong> SQL*Plus / SQL Developer (Oracle)</span>',
                  '<span>🗄️ <strong>Test :</strong> Oracle 26ai Free (fichier 06)</span>')
    t = t.replace('Le code ci-dessus est fourni <strong>non exécuté</strong> : il doit être adapté aux noms réels de vos tables et types, puis testé dans votre environnement Oracle (SQL Developer / SQL*Plus).',
                  'Le script du fichier 06 a été exécuté sur <strong>Oracle 26ai Free (23.26)</strong> ; les blocs ci-dessus en sont copiés verbatim.')
    t = t.replace('<a href="cours-oracle-objet-relationnel.html">Cours : Objet-relationnel</a>',
                  '<a href="cours-bdro-concepts-types-tables.html">Cours : BDRO</a>\n'
                  '          <a href="cours-oracle-objet-relationnel.html">Cours : Collections</a>')
    p.write_text(t, encoding="utf-8")


def update_glossaire():
    p = CHAP / "glossaire.html"
    t = p.read_text(encoding="utf-8")
    t = t.replace("telephone_type('06777777" + "92','14558688',NULL)",
                  "telephone_type('06777777','14558688',NULL)")
    p.write_text(t, encoding="utf-8")


def update_bilan():
    p = CHAP / "bilan.html"
    t = p.read_text(encoding="utf-8")
    t = t.replace("Le site reprend les 11 chapitres du module", "Le site reprend les 14 chapitres du module")
    t = t.replace(
        "<li>modèle objet-relationnel : VARRAY, tables imbriquées, table LIVRE, type telephone_type ;</li>",
        "<li>BDRO : évolution, types structurés, tables objet, REF, exercices ; collections : VARRAY, tables imbriquées, méthodes et pièges ; TP BDRO (LIVRE, classe) ;</li>")
    if "<cite>2 BDRO.pdf</cite>" not in t:
      t = t.replace(
        "<li><cite>TP Ingenierie BD BDRO.pdf</cite> (Univ. Ibn Tofail — ENSA Kénitra, El HAMI) : TP BDRO (VARRAY, tables imbriquées).</li>",
        "<li><cite>2 BDRO.pdf</cite> (Pr. N. EL HAMI) : cours BDRO (p.1-41) — concepts, types, tables objet, collections.</li>\n"
        "          <li><cite>TP Ingenierie BD BDRO.pdf</cite> (Univ. Ibn Tofail — ENSA Kénitra, El HAMI) : TP BDRO (VARRAY, tables imbriquées).</li>")
    t = t.replace(
        '<p class="alert-title">Code non exécuté</p>\n'
        '            <p class="alert-text">Tous les blocs SQL/PL/SQL et le script Python sont fournis <strong>non exécutés</strong>. À tester dans votre environnement : SQL Developer / SQL*Plus sur Oracle 21c XE (conteneur <code>glsid2025</code>, service <code>XEPDB1</code>, port 1521), et Python avec <code>oracledb</code> pour la partie application.</p>',
        '<p class="alert-title">Code partiellement exécuté</p>\n'
        '            <p class="alert-text">Les scripts BDRO (<code>tools/bdro-sql/*.sql</code>) ont été exécutés sur <strong>Oracle 26ai Free (23.26)</strong>, pas sur 21c XE ; les blocs affichés dans les chapitres BDRO et le TP BDRO en sont copiés verbatim. Les autres blocs SQL/PL/SQL (PL/SQL, multimédia) et le script Python sont fournis <strong>non exécutés</strong> : à tester dans votre environnement (SQL Developer / SQL*Plus sur Oracle 21c XE, conteneur <code>glsid2025</code>, service <code>XEPDB1</code>, port 1521 ; Python avec <code>oracledb</code>).</p>')
    p.write_text(t, encoding="utf-8")


def refresh_chapter_chrome(bank):
    for idx, (chap, fname, mod, title, *_rest) in enumerate(bp.CHAPTERS):
        p = CHAP / fname
        t = p.read_text(encoding="utf-8")
        t = re.sub(r'<aside class="sidebar".*?</aside>',
                   lambda m: bp.sidebar("../", "chapitres", fname), t, count=1, flags=re.S)
        t = re.sub(r'<section class="chapter-end-quiz".*?</section>',
                   lambda m: bp.chapter_cta(bank, chap), t, count=1, flags=re.S)
        t = re.sub(r'<nav class="chapter-pager".*?</nav>',
                   lambda m: bp.chapter_pager(idx), t, count=1, flags=re.S)
        t = re.sub(r'(<html lang="fr" data-section=")[^"]*(")',
                   lambda m: m.group(1) + bp.MODULES[mod]["sec"] + m.group(2), t, count=1)
        p.write_text(t, encoding="utf-8")
    for extra in ("glossaire.html", "bilan.html"):
        p = CHAP / extra
        t = p.read_text(encoding="utf-8")
        t = re.sub(r'<aside class="sidebar".*?</aside>',
                   lambda m: bp.sidebar("../", "chapitres", extra), t, count=1, flags=re.S)
        p.write_text(t, encoding="utf-8")


def refresh_fiches(bank):
    for c in bank["chapters"]:
        p = FICHES / c["ficheHtml"]
        t = p.read_text(encoding="utf-8")
        t = re.sub(r'<aside class="sidebar".*?</aside>',
                   lambda m: bp.sidebar("../", "fiches"), t, count=1, flags=re.S)
        t = t.replace('name="description"content=', 'name="description" content=')
        p.write_text(t, encoding="utf-8")
    p = FICHES / "fiche-plsql-6.html"
    t = p.read_text(encoding="utf-8")
    t = t.replace('<a href="fiche-objet-relationnel.html">Fiche suivante →</a>',
                  '<a href="fiche-bdro-concepts.html">Fiche suivante →</a>')
    p.write_text(t, encoding="utf-8")


class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.skip = 0
        self.parts = []
        self.title = ""
        self.in_h1 = False
        self.in_main = False
        self.h1 = []

    def handle_starttag(self, tag, attrs):
        if tag == "main":
            self.in_main = True
        elif tag in ("script", "style", "noscript", "title"):
            self.skip += 1
        elif tag == "h1":
            self.in_h1 = True

    def handle_endtag(self, tag):
        if tag == "main":
            self.in_main = False
        elif tag in ("script", "style", "noscript", "title") and self.skip:
            self.skip -= 1
        elif tag == "h1":
            self.in_h1 = False

    def handle_data(self, data):
        if self.skip or not self.in_main:
            return
        text = re.sub(r"\s+", " ", data).strip()
        if not text:
            return
        self.parts.append(text)
        if self.in_h1:
            self.h1.append(text)


def build_search_data():
    files = [ROOT / "index.html"]
    files += sorted(CHAP.glob("*.html"))
    files += sorted(FICHES.glob("*.html"))
    entries = []
    for p in files:
        if p.name in ("quiz.html", "examen.html", "qcm.html"):
            continue
        t = p.read_text(encoding="utf-8")
        m = re.search(r'<html[^>]*data-section="([^"]+)"', t)
        section = m.group(1) if m else "tools"
        ex = TextExtractor()
        ex.feed(t)
        title = " ".join(ex.h1) if ex.h1 else p.stem
        url = p.relative_to(ROOT).as_posix()
        entries.append({"u": url, "t": title, "s": section, "x": " ".join(ex.parts)})
    out = ("// Auto-generated full-text index (%d pages). Regenerate from the HTML files.\n"
           "window.AKARI_INDEX = %s;\n" % (len(entries), json.dumps(entries, ensure_ascii=False, separators=(",", ":"))))
    (ROOT / "js" / "search-data.js").write_text(out, encoding="utf-8")
    return len(entries)


def main():
    bank = update_bank()
    write_chapters(bank)
    update_tp_bdro()
    update_tp_plsql()
    update_glossaire()
    update_bilan()
    refresh_chapter_chrome(bank)
    refresh_fiches(bank)
    bp.build_home(bank)
    bp.build_chapitres_index(bank)
    bp.build_quizzes_index(bank)
    bp.build_examens(bank)
    bp.build_qcm(bank)
    bp.build_fiches_index(bank)
    n = build_search_data()
    print(f"OK: {len(bank['chapters'])} chapters, {len(bank['questions'])} questions, "
          f"sets={ {k: len(v) for k, v in bank['sets'].items()} }, search={n} pages")
    print("Per chapter:", {c['id']: len(bank['byChapter'].get(c['id'], [])) for c in bank['chapters']})


if __name__ == "__main__":
    main()
