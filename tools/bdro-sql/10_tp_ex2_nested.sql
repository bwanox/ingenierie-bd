CREATE TYPE magasin_type AS OBJECT (
  numM  VARCHAR2(4),
  ville VARCHAR2(20),
  cp    VARCHAR2(10),
  qte   NUMBER
);
/
CREATE TYPE stock_table AS TABLE OF magasin_type;
/
CREATE TABLE livre (
  numL   NUMBER PRIMARY KEY,
  auteur VARCHAR2(40),
  titre  VARCHAR2(60),
  prix   NUMBER,
  stocks stock_table
)
NESTED TABLE stocks STORE AS tab_stocks;

INSERT INTO livre VALUES (1, 'Jules Verne', 'Cinq semaines en ballon', 12,
  stock_table(
    magasin_type('M1', 'Paris', '75005', 50),
    magasin_type('M2', 'Lyon', '69000', 30),
    magasin_type('M3', 'Marseille', '13000', 40),
    magasin_type('M4', 'Bordeaux', '33000', 45)));
INSERT INTO livre VALUES (2, 'Alexandrie Dumas', 'Les trois mousquetaires', 15,
  stock_table(
    magasin_type('M1', 'Paris', '75005', 25),
    magasin_type('M2', 'Lyon', '69000', 35),
    magasin_type('M3', 'Marseille', '13000', 40),
    magasin_type('M4', 'Bordeaux', '33000', 45)));
INSERT INTO livre VALUES (3, 'Molière', 'Le bourgeois gentilhomme', 8,
  stock_table(
    magasin_type('M1', 'Paris', '75005', 25),
    magasin_type('M2', 'Lyon', '69000', 35),
    magasin_type('M3', 'Marseille', '13000', 40),
    magasin_type('M4', 'Bordeaux', '33000', 45)));

-- Q1 : livres proposés par le magasin M1 et leur quantité
SELECT l.numL, l.titre, s.qte
FROM livre l, TABLE(l.stocks) s
WHERE s.numM = 'M1'
ORDER BY l.numL;

-- Q2 : stock total du livre 2
SELECT SUM(s.qte) AS stock_total
FROM livre l, TABLE(l.stocks) s
WHERE l.numL = 2;
COMMIT;
