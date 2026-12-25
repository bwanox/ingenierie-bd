CREATE TYPE adresse_type AS OBJECT (
  num   NUMBER,
  rue   VARCHAR2(40),
  ville VARCHAR2(30),
  cp    VARCHAR2(10)
);
/
CREATE TYPE salarie_type AS OBJECT (
  immatriculation NUMBER,
  nom             VARCHAR2(30),
  salaire         NUMBER(10,2),
  cin             VARCHAR2(10),
  adresse         adresse_type
);
/
CREATE TABLE salaries_table OF salarie_type (PRIMARY KEY (immatriculation));

INSERT INTO salaries_table VALUES (
  123, 'Hamid', 5000, 'RA445',
  adresse_type(5, 'Bd narjiss', 'FES', '53000'));

UPDATE salaries_table s
SET s.salaire = 5500, s.adresse.ville = 'KENITRA', s.adresse.cp = '14000'
WHERE s.immatriculation = 123;

SELECT s.immatriculation, s.nom, s.salaire, s.cin,
       s.adresse.num AS num, s.adresse.rue AS rue,
       s.adresse.ville AS ville, s.adresse.cp AS cp
FROM salaries_table s;
COMMIT;
