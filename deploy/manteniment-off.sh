#!/bin/sh
# Plan 114: turn manual maintenance OFF (removes the flag file nginx looks for).
# Undo: deploy/manteniment-on.sh
set -e
FLAG=/home/masellas-grausfp/htdocs/grausfp.masellas.info/fp-cercador/frontend/manteniment.on
rm -f "$FLAG"
echo "Maintenance OFF. The site is back for everyone."
