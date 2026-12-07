#!/bin/bash
set -eu
umask 077
: "${PGDATABASE:?Set PGDATABASE}"
file=$2
case "$1" in
 backup)
   test ! -e "$file"
   pg_dump -Fc -f "$file" "$PGDATABASE"
   sha256sum < "$file" > "$file.sha256";;
 restore)
   test "$(sha256sum < "$file")" = "$(cat "$file.sha256")"
   [[ $3 =~ ^[a-z][a-z0-9_]{0,50}$ ]]
   createdb -T template0 "$3"
   pg_restore -O -x -1 -d "$3" "$file"
   PGDATABASE="$3" alembic current;;
 *) exit 2;;
esac
