CREATE TYPE telephone_type AS VARRAY(3) OF VARCHAR2(10);
/
CREATE TYPE personne_type AS OBJECT (
  nom VARCHAR2(15), prenom VARCHAR2(15), date_naissance DATE, tele telephone_type
);
/
CREATE TABLE personne_table OF personne_type;

-- 1. Ajouter un enregistrement
DECLARE
  v_tel telephone_type := telephone_type('0677777777', '0614558688');
BEGIN
  INSERT INTO personne_table VALUES ('hada', 'hua', DATE '2002-02-01', v_tel);
  COMMIT;
END;
/

-- 2. Modifier un élément : lire, modifier en mémoire, réécrire
DECLARE
  v_tel telephone_type;
BEGIN
  SELECT p.tele INTO v_tel FROM personne_table p WHERE p.nom = 'hada';
  v_tel(1) := '0600000000';
  UPDATE personne_table p SET p.tele = v_tel WHERE p.nom = 'hada';
  COMMIT;
END;
/

SELECT p.nom, t.column_value AS numero FROM personne_table p, TABLE(p.tele) t;
