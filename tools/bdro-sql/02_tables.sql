-- Table relationnelle (p.21)
CREATE TABLE voiture_tableR (
  matricule  VARCHAR2(10),
  model      VARCHAR2(10),
  marque     VARCHAR2(30),
  puissanceF INTEGER DEFAULT 5,
  PRIMARY KEY (matricule)
);
INSERT INTO voiture_tableR VALUES ('23A1243', 'R13', 'Renault', 6);

-- Table objet (p.21-22) : contraintes au niveau de la table, pas du type
CREATE TYPE voiture_type AS OBJECT (
  matricule  VARCHAR2(10),
  model      VARCHAR2(10),
  marque     VARCHAR2(30),
  puissanceF INTEGER
);
/
CREATE TABLE voiture_tableOR OF voiture_type (
  PRIMARY KEY (matricule),
  puissanceF DEFAULT 5
);
INSERT INTO voiture_tableOR VALUES ('23A1243', 'R13', 'Renault', 6);
INSERT INTO voiture_tableOR (matricule, model, marque) VALUES ('11B2000', 'Logan', 'Dacia');
SELECT * FROM voiture_tableOR ORDER BY matricule;
-- Chaque ligne d'une table objet a un OID, lisible à travers REF
SELECT v.matricule, REF(v) AS reference FROM voiture_tableOR v WHERE v.matricule = '23A1243';
