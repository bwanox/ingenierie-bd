CREATE TYPE telephone_type AS VARRAY(3) OF VARCHAR2(10);
/
CREATE TYPE personne_type AS OBJECT (
  nom            VARCHAR2(15),
  prenom         VARCHAR2(15),
  date_naissance DATE,
  tele           telephone_type
);
/
CREATE TABLE personne_table OF personne_type;

INSERT INTO personne_table VALUES ('Mohamed', 'Ilias', DATE '1990-01-01',
  telephone_type('0666666666', '066', '0923'));
INSERT INTO personne_table VALUES ('said', 'hafid', DATE '1998-01-01',
  telephone_type('01555'));

-- Déplier la collection : une ligne par numéro
SELECT p.nom, t.column_value AS numero
FROM personne_table p, TABLE(p.tele) t;

SELECT p.nom, VALUE(t) AS numero
FROM personne_table p, TABLE(p.tele) t;

-- En SQL, on remplace toute la collection
UPDATE personne_table
SET tele = telephone_type('0600000000', '0111111111', '02222222')
WHERE nom = 'Mohamed';

-- Agrandir la limite puis la taille des éléments (p.34)
ALTER TYPE telephone_type MODIFY LIMIT 5 CASCADE;
ALTER TYPE telephone_type MODIFY ELEMENT TYPE VARCHAR2(64) CASCADE;
SELECT type_name, upper_bound, length FROM user_coll_types WHERE type_name = 'TELEPHONE_TYPE';
COMMIT;
