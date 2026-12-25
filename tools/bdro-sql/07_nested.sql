CREATE TYPE employe_type AS OBJECT (
  num_insee VARCHAR2(20),
  nom       VARCHAR2(30),
  age       NUMBER
);
/
CREATE TYPE employe_type2 AS TABLE OF employe_type;
/
CREATE TABLE departments_table (
  num_dep  NUMBER,
  budget   NUMBER,
  employes employe_type2
) NESTED TABLE employes STORE AS tab_emp;

INSERT INTO departments_table VALUES (1, 200000,
  employe_type2(employe_type('12345', 'toto', 25),
                employe_type('2222', 'titi', 28)));
-- Table imbriquée VIDE
INSERT INTO departments_table VALUES (2, 100000, employe_type2());
-- NULL : il n'y a pas de table imbriquée du tout
INSERT INTO departments_table (num_dep, budget) VALUES (4, 100000);

-- Ajouter un élément dans la table imbriquée du département 1
INSERT INTO TABLE(SELECT d.employes FROM departments_table d WHERE d.num_dep = 1)
VALUES (employe_type('789', 'tutu', 20));

UPDATE TABLE(SELECT d.employes FROM departments_table d WHERE d.num_dep = 1) emp
SET emp.nom = 'Toto Updated'
WHERE emp.num_insee = '12345';

DELETE FROM TABLE(SELECT d.employes FROM departments_table d WHERE d.num_dep = 1) emp
WHERE emp.nom = 'tutu';

SELECT d.num_dep, e.num_insee, e.nom, e.age
FROM departments_table d, TABLE(d.employes) e
ORDER BY d.num_dep, e.num_insee;

SELECT d.num_dep,
       CASE WHEN d.employes IS NULL THEN 'NULL'
            WHEN d.employes IS EMPTY THEN 'VIDE'
            ELSE TO_CHAR(CARDINALITY(d.employes)) END AS contenu
FROM departments_table d ORDER BY d.num_dep;

-- Erreur attendue : la collection du département 4 est NULL
INSERT INTO TABLE(SELECT d.employes FROM departments_table d WHERE d.num_dep = 4)
VALUES (employe_type('1', 'x', 30));
COMMIT;
