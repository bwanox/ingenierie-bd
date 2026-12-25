#!/bin/sh
# Execute chaque script dans un schema Oracle neuf (conteneur akari-ora-test).
cd "$(dirname "$0")"
[ $# -eq 0 ] && set -- [0-9]*.sql
for f in "$@"; do
  echo "=================== $f"
  { printf "DROP USER bdro CASCADE;\nCREATE USER bdro IDENTIFIED BY bdro QUOTA UNLIMITED ON users;\nGRANT CREATE SESSION, CREATE TABLE, CREATE TYPE, CREATE PROCEDURE TO bdro;\nEXIT\n"; } |
    docker exec -i akari-ora-test sqlplus -s system/akari_test@//localhost/FREEPDB1 >/dev/null
  { printf "SET LINESIZE 160 PAGESIZE 100 ECHO OFF\nSET SQLBLANKLINES ON\nCOLUMN object_name FORMAT A20\nCOLUMN type_name FORMAT A20\n"; cat "$f"; printf "\nEXIT\n"; } |
    docker exec -i -e NLS_LANG=.AL32UTF8 akari-ora-test sqlplus -s bdro/bdro@//localhost/FREEPDB1
done
