-- Types structurés (p.19-20)
CREATE TYPE voiture_type AS OBJECT (
  model      VARCHAR2(10),
  marque     VARCHAR2(30),
  puissanceF INTEGER
);
/
CREATE OR REPLACE TYPE voiture_type AS OBJECT (
  matricule  VARCHAR2(10),
  model      VARCHAR2(10),
  marque     VARCHAR2(30),
  puissanceF INTEGER
);
/
CREATE TYPE parking_type AS OBJECT (numero INTEGER, voiture voiture_type);
/
-- Refusé : parking_type dépend de voiture_type
DROP TYPE voiture_type;
-- FORCE le supprime quand même (parking_type devient invalide)
DROP TYPE voiture_type FORCE;
SELECT object_name, status FROM user_objects WHERE object_name = 'PARKING_TYPE';
