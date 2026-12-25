CREATE TYPE eleve_type AS OBJECT (numE NUMBER, nomE VARCHAR2(20));
/
CREATE TYPE prof_type AS OBJECT (numP VARCHAR2(4), nomP VARCHAR2(20), nbh NUMBER);
/
CREATE TYPE eleves_varray AS VARRAY(25) OF eleve_type;
/
CREATE TYPE profs_varray AS VARRAY(10) OF prof_type;
/
CREATE TYPE classe_type AS OBJECT (
  nomC   VARCHAR2(10),
  eleves eleves_varray,
  profs  profs_varray
);
/
CREATE TABLE ecole1 OF classe_type (PRIMARY KEY (nomC));

INSERT INTO ecole1 VALUES ('CM1',
  eleves_varray(
    eleve_type(10, 'FRICOTIN'),
    eleve_type(14, 'TARZAN'),
    eleve_type(18, 'FANTASIO'),
    eleve_type(23, 'BILL')),
  profs_varray(
    prof_type('P1', 'DUPONT', 12),
    prof_type('P5', 'DUBALAI', 18),
    prof_type('P6', 'DUVAL', 25)));
INSERT INTO ecole1 VALUES ('CM2',
  eleves_varray(
    eleve_type(11, 'FILOCHARD'),
    eleve_type(15, 'TINTIN'),
    eleve_type(19, 'MICKEY')),
  profs_varray(
    prof_type('P1', 'DUPONT', 25),
    prof_type('P3', 'DUGENOU', 28)));
INSERT INTO ecole1 VALUES ('CE1',
  eleves_varray(
    eleve_type(12, 'CROQUIGNOL'),
    eleve_type(16, 'MILOU'),
    eleve_type(20, 'DONALD')),
  profs_varray(
    prof_type('P2', 'DUBOIS', 18),
    prof_type('P4', 'DURACUIRE', 15),
    prof_type('P5', 'DUBALAI', 32)));
INSERT INTO ecole1 VALUES ('CE2',
  eleves_varray(
    eleve_type(13, 'RIBOULDINGUE'),
    eleve_type(17, 'SPIROU'),
    eleve_type(22, 'BOULE')),
  profs_varray(
    prof_type('P3', 'DUGENOU', 30),
    prof_type('P4', 'DURACUIRE', 30),
    prof_type('P6', 'DUVAL', 28)));

-- Q3 : élèves de la classe CM1
SELECT e.numE, e.nomE
FROM ecole1 c, TABLE(c.eleves) e
WHERE c.nomC = 'CM1'
ORDER BY e.numE;

-- Q4 : élèves qui ont DUBALAI comme professeur
SELECT c.nomC, e.numE, e.nomE
FROM ecole1 c, TABLE(c.eleves) e
WHERE EXISTS (SELECT 1 FROM TABLE(c.profs) p WHERE p.nomP = 'DUBALAI')
ORDER BY c.nomC, e.numE;
COMMIT;
