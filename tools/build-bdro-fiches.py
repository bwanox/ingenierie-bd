#!/usr/bin/env python3
"""Génère les fiches BDRO (HTML + PDF A4) à partir des scripts SQL exécutés."""
import html
import importlib.util
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SQL_DIR = ROOT / "tools" / "bdro-sql"
FICHES = ROOT / "Fiches_revision"


def load_bp():
    spec = importlib.util.spec_from_file_location("build_platform", ROOT / "tools" / "build-platform.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def sql_text(name, start, end):
    lines = (SQL_DIR / name).read_text(encoding="utf-8").splitlines()
    return "\n".join(lines[start - 1:end])


def p(text):
    return ("p", text)


def ul(items):
    return ("ul", items)


def code(name, start, end, lang="SQL"):
    return ("code", name, start, end, lang)


def table(headers, rows):
    return ("table", headers, rows)


def alert(title, text, kind="info"):
    return ("alert", title, text, kind)


def details(title, blocks):
    return ("details", title, blocks)


def html_code(name, start, end, lang):
    text = html.escape(sql_text(name, start, end), quote=False)
    return (f'<div class="code-block"><div class="code-header"><span class="lang-badge">{lang}</span>'
            f'<button type="button" class="copy-code-btn" aria-label="Copier le code">📋 Copier</button></div>'
            f'<pre><code>{text}</code></pre></div>')


def html_table(headers, rows):
    th = "".join(f"<th>{h}</th>" for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>" for row in rows)
    return f'<div class="table-wrapper"><table class="data-table"><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div>'


def render_html(blocks):
    out = []
    for b in blocks:
        kind = b[0]
        if kind == "p":
            out.append(f"<p>{b[1]}</p>")
        elif kind == "ul":
            out.append("<ul>" + "".join(f"<li>{x}</li>" for x in b[1]) + "</ul>")
        elif kind == "code":
            out.append(html_code(b[1], b[2], b[3], b[4]))
        elif kind == "table":
            out.append(html_table(b[1], b[2]))
        elif kind == "alert":
            out.append(f'<div class="alert alert-{b[3]}"><div class="alert-content">'
                       f'<p class="alert-title">{b[1]}</p><p class="alert-text">{b[2]}</p></div></div>')
        elif kind == "details":
            out.append(f'<details class="corrige"><summary>{b[1]}</summary>'
                       f'<div class="corrige-body">{render_html(b[2])}</div></details>')
    return "\n".join(out)


def render_sections_html(sections):
    out = []
    for sec in sections:
        out.append(f'<section class="content-section" id="{sec["id"]}">'
                   f'<h2 class="section-title">{sec["title"]}</h2>{render_html(sec["blocks"])}</section>')
    return "\n".join(out)


# ---------------------------------------------------------------- PDF
def build_pdf(fiche):
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.lib.units import mm
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        from reportlab.platypus import (KeepTogether, Paragraph, Preformatted, SimpleDocTemplate,
                                        Spacer, Table, TableStyle)
    except ImportError as exc:
        raise SystemExit("reportlab est requis : utilisez /usr/local/bin/python3") from exc

    font_dir = pathlib.Path("/System/Library/Fonts/Supplemental")
    fonts = {
        "Arial": font_dir / "Arial.ttf",
        "Arial-Bold": font_dir / "Arial Bold.ttf",
        "Arial-Italic": font_dir / "Arial Italic.ttf",
        "Arial-BoldItalic": font_dir / "Arial Bold Italic.ttf",
        "CodeFont": font_dir / "Courier New.ttf",
        "CodeFont-Bold": font_dir / "Courier New Bold.ttf",
    }
    for name, path in fonts.items():
        if path.exists():
            pdfmetrics.registerFont(TTFont(name, str(path)))
    pdfmetrics.registerFontFamily("Arial", normal="Arial", bold="Arial-Bold",
                                  italic="Arial-Italic", boldItalic="Arial-BoldItalic")

    accent = colors.HexColor("#1f6f4a")
    text = colors.HexColor("#1f2933")
    muted = colors.HexColor("#52606d")
    border = colors.HexColor("#d0d7de")
    surface = colors.HexColor("#f4f6f8")

    title_st = ParagraphStyle("title", fontName="Arial-Bold", fontSize=16, leading=20, textColor=text, spaceAfter=4)
    meta_st = ParagraphStyle("meta", fontName="Arial", fontSize=8.5, leading=11, textColor=muted, spaceAfter=2)
    h2_st = ParagraphStyle("h2", fontName="Arial-Bold", fontSize=12, leading=15, textColor=accent,
                           spaceBefore=10, spaceAfter=4)
    h3_st = ParagraphStyle("h3", fontName="Arial-Bold", fontSize=10, leading=13, textColor=text,
                           spaceBefore=7, spaceAfter=3)
    body_st = ParagraphStyle("body", fontName="Arial", fontSize=9.2, leading=12.5, textColor=text, spaceAfter=4)
    bullet_st = ParagraphStyle("bullet", parent=body_st, leftIndent=12, bulletIndent=0, spaceAfter=2)
    code_st = ParagraphStyle("code", fontName="CodeFont", fontSize=7.4, leading=9.2, textColor=text,
                             backColor=surface, borderColor=border, borderWidth=0.5, borderPadding=5,
                             spaceBefore=4, spaceAfter=6)
    alert_st = ParagraphStyle("alert", parent=body_st, backColor=colors.HexColor("#eef6ff"),
                              borderColor=colors.HexColor("#9cc3e6"), borderWidth=0.5, borderPadding=6,
                              spaceBefore=4, spaceAfter=6)
    warn_st = ParagraphStyle("warn", parent=alert_st, backColor=colors.HexColor("#fff8e6"),
                             borderColor=colors.HexColor("#e6c36a"))
    danger_st = ParagraphStyle("danger", parent=alert_st, backColor=colors.HexColor("#fdeeee"),
                               borderColor=colors.HexColor("#e6a0a0"))
    cell_st = ParagraphStyle("cell", fontName="Arial", fontSize=8.2, leading=10.5, textColor=text)
    head_st = ParagraphStyle("head", fontName="Arial-Bold", fontSize=8.2, leading=10.5, textColor=text)

    def inline(s):
        s = s.replace("<code>", '<font name="CodeFont" size="8.4">').replace("</code>", "</font>")
        s = s.replace("<strong>", "<b>").replace("</strong>", "</b>")
        s = s.replace("<em>", "<i>").replace("</em>", "</i>")
        return s

    def wrap_code(txt, width=100):
        out = []
        for line in txt.splitlines():
            while len(line) > width:
                out.append(line[:width])
                line = "    " + line[width:]
            out.append(line)
        return "\n".join(out)

    def make_table(headers, rows):
        data = [[Paragraph(inline(h), head_st) for h in headers]]
        for row in rows:
            data.append([Paragraph(inline(c), cell_st) for c in row])
        n = len(headers)
        if n == 2:
            widths = [150, 370]
        elif n == 3:
            widths = [105, 205, 210]
        else:
            widths = [523 / n] * n
        t = Table(data, colWidths=widths, repeatRows=1)
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), surface),
            ("GRID", (0, 0), (-1, -1), 0.4, border),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        return t

    def flow(blocks):
        out = []
        for b in blocks:
            kind = b[0]
            if kind == "p":
                out.append(Paragraph(inline(b[1]), body_st))
            elif kind == "ul":
                for item in b[1]:
                    out.append(Paragraph(inline(item), bullet_st, bulletText="•"))
                out.append(Spacer(1, 2))
            elif kind == "code":
                out.append(Preformatted(wrap_code(sql_text(b[1], b[2], b[3])), code_st))
            elif kind == "table":
                out.append(make_table(b[1], b[2]))
                out.append(Spacer(1, 4))
            elif kind == "alert":
                st = alert_st if b[3] == "info" else (warn_st if b[3] == "warning" else danger_st)
                out.append(Paragraph(f"<b>{inline(b[1])}</b><br/>{inline(b[2])}", st))
            elif kind == "details":
                out.append(Paragraph(inline(b[1]), h3_st))
                out.extend(flow(b[2]))
        return out

    story = [Paragraph(fiche["title"], title_st)]
    for m in fiche["meta"]:
        # Arial n'a pas les emojis : on les retire du PDF (ils restent en HTML).
        story.append(Paragraph(re.sub(r"^\W+", "", m), meta_st))
    story.append(Spacer(1, 6))
    for sec in fiche["sections"]:
        story.append(Paragraph(sec["title"], h2_st))
        story.extend(flow(sec["blocks"]))

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(border)
        canvas.setLineWidth(0.4)
        canvas.line(36, 28, A4[0] - 36, 28)
        canvas.setFont("Arial", 7.5)
        canvas.setFillColor(muted)
        canvas.drawString(36, 18, f"{fiche['title']} — Akari, ENSA Kénitra")
        canvas.drawRightString(A4[0] - 36, 18, f"page {doc.page}")
        canvas.restoreState()

    out = FICHES / fiche["pdf"]
    doc = SimpleDocTemplate(str(out), pagesize=A4, leftMargin=36, rightMargin=36,
                            topMargin=34, bottomMargin=42, title=fiche["title"], author="Akari")
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return out


# ---------------------------------------------------------------- HTML
def build_html(fiche, bp):
    body = render_sections_html(fiche["sections"])
    body = (f'<div class="fiche-actions"><a class="pdf" href="{fiche["pdf"]}" download>⬇ PDF</a>'
            f'<a href="../chapitres/{fiche["chapter"]}">📖 Chapitre lié</a>'
            f'<button type="button" class="btn-print-page">🖨 Imprimer</button></div>\n' + body)
    page = bp.shell("../", "fiches", "fiches", fiche["title"], fiche["desc"],
                    [("Accueil", "index.html"), ("Fiches", "Fiches_revision/index.html"), (fiche["title"], None)],
                    body, data_section="objet", extra_scripts=["js/playground.js"])
    page = re.sub(r'<aside class="sidebar".*?</aside>', bp.sidebar("../", "fiches"), page, count=1, flags=re.S)
    meta = "".join(f"<span>{m}</span>" for m in fiche["meta"])
    page = re.sub(r'<div class="page-meta">.*?</div>', f'<div class="page-meta">{meta}</div>', page, count=1, flags=re.S)
    footer = (f'<footer class="page-footer"><nav class="footer-links" aria-label="Navigation">'
              f'<a href="{fiche["prev"][0]}">{fiche["prev"][1]}</a>'
              f'<a href="{fiche["next"][0]}">{fiche["next"][1]}</a></nav>'
              f'<p>Dernière mise à jour : <span id="current-date"></span></p></footer>')
    page = re.sub(r'<footer class="page-footer">.*?</footer>', footer, page, count=1, flags=re.S)
    page = page.replace("</body>", '<script src="../js/quiz-data.js"></script>\n</body>', 1)
    out = FICHES / fiche["file"]
    out.write_text(page, encoding="utf-8")
    return out


FICHES_DATA = [
    {
        "id": "bdro-concepts",
        "file": "fiche-bdro-concepts.html",
        "pdf": "fiche-bdro-concepts.pdf",
        "title": "Fiche 7A — BDRO : concepts, types et tables objets",
        "desc": "Fiche de révision 7A — BDRO : évolution, types structurés, tables objet, REF, exercices 1 et 2 (p.1-28).",
        "meta": ["📖 Chapitre 7A", "🗄️ Oracle 26ai Free (testé) / SQL Developer", "📄 Source : 2 BDRO.pdf (p.1-28)"],
        "chapter": "cours-bdro-concepts-types-tables.html",
        "prev": ("fiche-plsql-6.html", "← Fiche précédente"),
        "next": ("fiche-objet-relationnel.html", "Fiche suivante →"),
        "sections": [
            {"id": "evolution", "title": "Pourquoi le modèle objet-relationnel ? (p.1-18)", "blocks": [
                p("Le relationnel éclate les entités du monde réel en plusieurs tables : jointures nombreuses, performances dégradées, domaines de valeurs limités (p.5-6)."),
                p("La <strong>BDRO</strong> combine relationnel et objet ; <strong>SQL3</strong> normalise cette extension (p.10-15)."),
                ul([
                    "Identité d'objet : OID / pointeurs physiques au lieu des jointures (p.8, p.17).",
                    "TAD : types utilisateur simples ou complexes, utilisables dans des tables ou d'autres types (p.17).",
                    "Collections : VARRAY et tables imbriquées ; modèle NF2 (p.8, p.29).",
                ]),
            ]},
            {"id": "types", "title": "Types structurés (OBJECT) (p.19-20)", "blocks": [
                p("Un type structuré déclare attributs et méthodes ; un OID est créé implicitement pour chaque tuple (p.19)."),
                code("01_types.sql", 1, 15),
                ul([
                    "<code>CREATE OR REPLACE TYPE</code> redéfinit un type existant (p.20).",
                    "<code>DROP TYPE</code> est refusé si un autre objet en dépend ; <code>FORCE</code> force la suppression et laisse les dépendants invalides (p.20).",
                    "Pas de contrainte d'intégrité dans le type : elles se déclarent sur la table (p.19, p.22).",
                ]),
                code("01_types.sql", 17, 21),
                alert("Piège p.18 — type distinct",
                      "Le cours présente <code>CREATE TYPE typeNom AS CHAR(20);</code>. Testé sur Oracle 26ai Free, cette syntaxe est refusée (<code>PLS-00103</code>) : Oracle attend <code>AS OBJECT</code> ou une collection. À l'examen, sachez distinguer type distinct et type structuré ; sur Oracle, n'exécutez pas cette ligne telle quelle.", "warning"),
                code("90_probes.sql", 1, 4),
            ]},
            {"id": "tables", "title": "Tables objet et REF (p.21-23)", "blocks": [
                p("Table relationnelle vs table objet : <code>CREATE TABLE ... OF type</code> stocke des instances d'objet ; chaque ligne a un OID et peut être référencée par <code>REF</code> (p.21-23)."),
                code("02_tables.sql", 1, 9),
                code("02_tables.sql", 11, 27),
                ul([
                    "Contraintes et <code>DEFAULT</code> se déclarent dans <code>CREATE TABLE ... OF type (...)</code> (p.22).",
                    "<code>REF(v)</code> renvoie une référence (pointeur) vers l'objet de la ligne (p.23).",
                ]),
                alert("Piège p.24 — « hérite »",
                      "Le cours dit que <code>personne_type</code> hérite de <code>voiture_type</code> ; en réalité c'est une composition : <code>personne_type</code> contient un attribut <code>voiture</code> de type <code>voiture_type</code>. Il n'y a pas d'héritage entre types ici.", "warning"),
            ]},
            {"id": "exercice1", "title": "Exercice 1 — personnes_table (p.24)", "blocks": [
                p("Énoncé p.24 : créer <code>personnes_table</code> de type <code>personne_type</code> avec <code>nom</code>, <code>prenom</code>, <code>date_naissance</code>, <code>voiture</code> (type <code>voiture_type</code>)."),
                details("Corrigé proposé — Exercice 1 (fichier 03)", [
                    code("03_ex1_personnes.sql", 1, 34),
                    p("Testé sur Oracle 26ai Free. L'alias de table <code>p</code> est obligatoire pour descendre dans <code>p.voiture.model</code> (p.26) ; sans alias, <code>ORA-00904</code>."),
                    p("Dates : préférer <code>DATE '1990-01-01'</code> à <code>'01/01/1990'</code> ; les guillemets typographiques sont refusés par Oracle."),
                ]),
            ]},
            {"id": "exercice2", "title": "Exercice 2 — salariés et adresses (p.28)", "blocks": [
                p("Énoncé p.28 : structure <code>immatriculation</code>, <code>nom</code>, <code>salaire</code>, <code>cin</code>, <code>adresse</code> (<code>num</code>, <code>rue</code>, <code>ville</code>, <code>cp</code>) ; insérer et mettre à jour."),
                table(["immatriculation", "nom", "salaire", "cin", "adresse"], [
                    ["123", "Hamid", "5000", "RA445", "5 Bd narjiss, FES, 53000"],
                ]),
                details("Corrigé proposé — Exercice 2 (fichier 04)", [
                    code("04_ex2_adresse.sql", 1, 30),
                    p("Testé sur Oracle 26ai Free. <code>adresse</code> est un attribut de type <code>adresse_type</code> (composition) ; la mise à jour descend avec <code>s.adresse.ville</code>."),
                ]),
            ]},
            {"id": "checklist", "title": "Checklist révision", "blocks": [
                ul([
                    "□ Je distingue relationnel, objet et objet-relationnel (SQL3).",
                    "□ Je sais créer un type structuré et une table objet avec contraintes.",
                    "□ Je connais OID, REF, composition et dépendances de types.",
                    "□ Je sais écrire les exercices 1 et 2 avec les alias et les dates littérales.",
                ]),
            ]},
        ],
    },
    {
        "id": "objet",
        "file": "fiche-objet-relationnel.html",
        "pdf": "fiche-objet-relationnel.pdf",
        "title": "Fiche 7B — Collections : VARRAY et tables imbriquées",
        "desc": "Fiche de révision 7B — Collections Oracle : VARRAY, tables imbriquées, méthodes et pièges (p.29-41).",
        "meta": ["📖 Chapitre 7B", "🗄️ Oracle 26ai Free (testé) / SQL Developer", "📄 Source : 2 BDRO.pdf (p.29-41)"],
        "chapter": "cours-oracle-objet-relationnel.html",
        "prev": ("fiche-bdro-concepts.html", "← Fiche précédente"),
        "next": ("fiche-tp-plsql.html", "Fiche suivante →"),
        "sections": [
            {"id": "varray", "title": "VARRAY (p.29-34)", "blocks": [
                p("VARRAY = collection ordonnée, de taille maximale fixe, d'éléments d'un même type (p.29-30). Syntaxe : <code>CREATE TYPE nom_type AS VARRAY(nb_max) OF type [NOT NULL];</code> (p.30)."),
                code("05_varray.sql", 1, 15),
                p("Insertion avec le constructeur <code>telephone_type(...)</code> ; <code>TABLE(p.tele)</code> déplie la collection en lignes (p.31-32)."),
                code("05_varray.sql", 17, 27),
                p("En SQL, <code>UPDATE</code> remplace toute la collection ; pour modifier un élément, passer par PL/SQL (p.32-33)."),
                code("05_varray.sql", 29, 32),
                alert("Piège p.34 — réduire la limite",
                      "<code>ALTER TYPE ... MODIFY LIMIT 5 CASCADE</code> agrandit la limite ; essayer de la réduire déclenche une erreur (<code>PLS-00728</code> testé sur Oracle 26ai Free).", "warning"),
            ]},
            {"id": "exercice3", "title": "Exercice 3 — PL/SQL sur VARRAY (p.33)", "blocks": [
                p("Énoncé p.33 : utiliser <code>personne_table</code> et une variable <code>telephone_type</code> pour (1) ajouter un enregistrement, (2) modifier un élément du VARRAY."),
                details("Corrigé proposé — Exercice 3 (fichier 06)", [
                    code("06_ex3_plsql.sql", 1, 29),
                    p("Testé sur Oracle 26ai Free. Le script utilise <code>DATE '2002-02-01'</code> et le nom <code>'hada'</code>."),
                ]),
            ]},
            {"id": "nested", "title": "Tables imbriquées (p.35-40)", "blocks": [
                p("Table imbriquée = collection illimitée, non ordonnée, stockée dans une table de stockage séparée via <code>NESTED TABLE ... STORE AS</code> (p.35-37)."),
                code("07_nested.sql", 1, 13),
                p("Insertion : constructeur <code>employe_type2(...)</code>, collection vide <code>employe_type2()</code>, ou absence de colonne = <code>NULL</code> (p.38-39)."),
                code("07_nested.sql", 15, 25),
                p("Mise à jour et suppression via <code>TABLE(SELECT ...)</code> (p.40)."),
                code("07_nested.sql", 27, 32),
                p("Vérifier NULL vs VIDE avec <code>IS NULL</code>, <code>IS EMPTY</code> et <code>CARDINALITY</code> (p.39-40)."),
                code("07_nested.sql", 34, 42),
                alert("Piège p.35 — imbrication",
                      "Le cours dit qu'Oracle n'autorise qu'un seul niveau ; testé sur Oracle 26ai Free, deux niveaux sont acceptés (script 90_probes P2).", "warning"),
                code("90_probes.sql", 5, 14),
                alert("Piège p.40 — TABLE(SELECT ...)",
                      "La sous-requête doit retourner exactement une ligne : collection NULL ou aucune ligne → <code>ORA-22908</code> ; plusieurs lignes → <code>ORA-01427</code>.", "danger"),
                code("07_nested.sql", 44, 47),
            ]},
            {"id": "methodes", "title": "Méthodes de collection (p.41)", "blocks": [
                p("Méthodes de collection : utilisables en PL/SQL, pas dans les LMD SQL (p.41)."),
                code("08_methodes.sql", 1, 24),
                table(["Méthode", "Rôle", "VARRAY", "Table imbriquée"], [
                    ["EXISTS(n)", "L'élément n existe-t-il ?", "Oui (testé)", "Oui"],
                    ["COUNT", "Éléments non supprimés (NULL compté, testé)", "Oui", "Oui"],
                    ["LIMIT", "Taille maximale", "n (ex. 5)", "NULL"],
                    ["FIRST / LAST", "Plus petit / plus grand indice existant", "Oui", "Oui"],
                    ["TRIM", "Supprime le dernier emplacement interne", "Oui", "Oui"],
                    ["DELETE(n)", "Supprime l'élément n (trou)", "Interdit", "Oui"],
                    ["DELETE", "Vide la collection", "Oui", "Oui"],
                    ["EXTEND", "Ajoute un emplacement (complément absent p.41)", "Oui", "Oui"],
                ]),
                alert("Pièges p.41 (vérifiés sur Oracle 26ai Free)",
                      "<code>COUNT</code> compte les <code>NULL</code> (le cours dit le contraire) ; <code>EXISTS</code> fonctionne aussi sur un VARRAY ; <code>DELETE(n)</code> est interdit sur un VARRAY ; les méthodes ne s'utilisent pas en SQL (<code>ORA-00904</code>). Complément hors p.41 : <code>EXTEND</code> sur un VARRAY plein → <code>ORA-06532</code> ; <code>TRIM</code> sur une collection vide → <code>ORA-06533</code>.", "warning"),
                code("90_probes.sql", 31, 38),
                code("90_probes.sql", 39, 44),
            ]},
            {"id": "comparaison", "title": "VARRAY vs table imbriquée", "blocks": [
                table(["Critère", "VARRAY", "Table imbriquée"], [
                    ["Ordre", "Ordonné (index)", "Non ordonné"],
                    ["Taille", "Maximale fixe déclarée", "Illimitée"],
                    ["Stockage", "Dans la table (généralement en ligne)", "Table de stockage séparée (STORE AS)"],
                    ["DELETE(n)", "Interdit", "Autorisé (trou)"],
                    ["LIMIT", "n", "NULL"],
                ]),
            ]},
            {"id": "checklist", "title": "Checklist révision", "blocks": [
                ul([
                    "□ Je sais créer et insérer un VARRAY avec son constructeur.",
                    "□ Je sais créer une table imbriquée avec NESTED TABLE ... STORE AS.",
                    "□ Je sais interroger une collection avec TABLE() et column_value.",
                    "□ Je distingue NULL et collection vide ; je connais ORA-22908 / ORA-01427.",
                    "□ Je connais les méthodes et les pièges COUNT, EXISTS, DELETE(n), LIMIT.",
                ]),
            ]},
        ],
    },
    {
        "id": "tp-bdro",
        "file": "fiche-tp-bdro.html",
        "pdf": "fiche-tp-bdro.pdf",
        "title": "Fiche TP BDRO (Objet-Relationnel)",
        "desc": "Fiche TP BDRO — VARRAY et tables imbriquées sur LIVRE, classe d'élèves ; corrigés proposés testés (Oracle 26ai Free).",
        "meta": ["📝 Travaux pratiques", "🗄️ Oracle 26ai Free (testé) / SQL Developer", "📄 Source : TP Ingenierie BD BDRO.pdf"],
        "chapter": "tp-bdro.html",
        "prev": ("fiche-tp-plsql.html", "← Fiche précédente"),
        "next": ("fiche-multimedia-1.html", "Fiche suivante →"),
        "sections": [
            {"id": "objectif", "title": "Objectif du TP", "blocks": [
                p("Manipuler des collections SQL3 (VARRAY et tables imbriquées) sur la table <strong>LIVRE</strong>, puis modéliser une classe avec des VARRAY (25 élèves, 10 professeurs)."),
            ]},
            {"id": "exercice1", "title": "Exercice 1 — LIVRE en VARRAY", "blocks": [
                code("09_tp_ex1_varray.sql", 1, 16),
                code("09_tp_ex1_varray.sql", 37, 46),
                table(["Requête", "Résultat obtenu"], [
                    ["Q1 — livres du magasin M1", "livre 1 : 50 ; livre 2 : 25 ; livre 3 : 25"],
                    ["Q2 — stock total du livre 2", "145"],
                ]),
            ]},
            {"id": "exercice2", "title": "Exercice 2 — LIVRE en table imbriquée", "blocks": [
                code("10_tp_ex2_nested.sql", 1, 17),
                code("10_tp_ex2_nested.sql", 38, 47),
                table(["Requête", "Résultat obtenu"], [
                    ["Q1 — livres du magasin M1", "livre 1 : 50 ; livre 2 : 25 ; livre 3 : 25"],
                    ["Q2 — stock total du livre 2", "145"],
                ]),
            ]},
            {"id": "exercice3", "title": "Exercice 3 — classe, élèves et professeurs", "blocks": [
                code("11_tp_ex3_classe.sql", 1, 15),
                code("11_tp_ex3_classe.sql", 54, 64),
                table(["Requête", "Résultat obtenu"], [
                    ["Q3 — élèves de CM1", "10 FRICOTIN, 14 TARZAN, 18 FANTASIO, 23 BILL"],
                    ["Q4 — élèves ayant DUBALAI", "CE1 : 12 CROQUIGNOL, 16 MILOU, 20 DONALD ; CM1 : les 4 élèves ; 7 lignes"],
                ]),
            ]},
            {"id": "comparaison", "title": "VARRAY vs table imbriquée", "blocks": [
                table(["Critère", "VARRAY", "Table imbriquée"], [
                    ["Taille max", "Limitée, déclarée", "Illimitée"],
                    ["Ordre", "Préservé", "Non garanti"],
                    ["Stockage", "Dans la table", "Table de stockage séparée"],
                    ["DELETE(n)", "Interdit", "Autorisé"],
                ]),
            ]},
            {"id": "checklist", "title": "Checklist révision", "blocks": [
                ul([
                    "□ Je sais créer LIVRE en VARRAY puis en NESTED TABLE.",
                    "□ Je sais répondre aux requêtes M1 et stock total du livre 2.",
                    "□ Je sais modéliser une classe (25 élèves, 10 professeurs) en VARRAY.",
                    "□ Je connais les résultats attendus : 50/25/25, 145, 7 lignes pour DUBALAI.",
                ]),
            ]},
        ],
    },
]


def main():
    bp = load_bp()
    for fiche in FICHES_DATA:
        html_path = build_html(fiche, bp)
        pdf_path = build_pdf(fiche)
        print(f"OK {html_path.relative_to(ROOT)} + {pdf_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
