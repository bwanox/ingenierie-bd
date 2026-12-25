CREATE TYPE voiture_type AS OBJECT (
  matricule  VARCHAR2(10),
  model      VARCHAR2(10),
  marque     VARCHAR2(30),
  puissanceF INTEGER
);
/
CREATE TYPE personne_type AS OBJECT (
  nom            VARCHAR2(15),
  prenom         VARCHAR2(15),
  date_naissance DATE,
  voiture        voiture_type
);
/
CREATE TABLE personnes_table OF personne_type;

-- Avec le constructeur externe
INSERT INTO personnes_table VALUES (
  personne_type('Madihi', 'Yassine', DATE '1990-01-01',
                voiture_type('23A1243', 'R13', 'Renault', 6)));
-- Sans lui : il est facultatif, mais voiture_type(...) reste obligatoire
INSERT INTO personnes_table VALUES (
  'Hassani', 'Sara', DATE '1995-03-12',
  voiture_type('45B777', 'Logan', 'Dacia', 5));

SELECT nom, prenom, date_naissance FROM personnes_table;
-- Alias de table obligatoire pour descendre dans l'objet
SELECT p.nom, p.voiture.model AS "modele de la voiture" FROM personnes_table p;
SELECT p.nom, p.voiture.model FROM personnes_table p WHERE p.voiture.model = 'R13';

UPDATE personnes_table SET date_naissance = DATE '1990-01-02' WHERE nom = 'Hassani';
UPDATE personnes_table p SET p.voiture.puissanceF = 7 WHERE p.voiture.model = 'R13';
SELECT p.nom, p.date_naissance, p.voiture.puissanceF FROM personnes_table p ORDER BY p.nom;
COMMIT;
