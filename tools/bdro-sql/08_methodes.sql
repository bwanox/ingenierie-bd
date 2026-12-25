SET SERVEROUTPUT ON
DECLARE
  TYPE liste IS TABLE OF NUMBER;
  TYPE tab3  IS VARRAY(3) OF NUMBER;
  n liste := liste(10, NULL, 30, 40, 50);
  v tab3  := tab3(1, 2);
  PROCEDURE etat(titre VARCHAR2) IS
  BEGIN
    DBMS_OUTPUT.PUT_LINE(titre || ' : COUNT=' || n.COUNT
      || ' FIRST=' || n.FIRST || ' LAST=' || n.LAST);
  END;
BEGIN
  etat('départ');               -- le NULL est compté
  n.TRIM;       etat('TRIM');
  n.DELETE(1);  etat('DELETE(1)');
  IF NOT n.EXISTS(1) THEN DBMS_OUTPUT.PUT_LINE('EXISTS(1) = FALSE'); END IF;
  IF n.EXISTS(2)     THEN DBMS_OUTPUT.PUT_LINE('EXISTS(2) = TRUE (valeur NULL)'); END IF;
  n.EXTEND;  n(n.LAST) := 60;   etat('EXTEND');
  n.DELETE;     etat('DELETE');
  DBMS_OUTPUT.PUT_LINE('VARRAY : COUNT=' || v.COUNT || ' LIMIT=' || v.LIMIT);
  IF v.EXISTS(2) THEN DBMS_OUTPUT.PUT_LINE('EXISTS marche aussi sur un VARRAY'); END IF;
  IF n.LIMIT IS NULL THEN DBMS_OUTPUT.PUT_LINE('nested table : LIMIT est NULL'); END IF;
END;
/
