#!/bin/sh
# Plan 114: turn manual maintenance ON. Everyone gets manteniment.html (503) except the owner
# (bypass rule in the nginx vhost). nginx checks the file on every request: no reload needed.
# Undo: deploy/manteniment-off.sh
set -e
FLAG=/home/masellas-grausfp/htdocs/grausfp.masellas.info/fp-cercador/frontend/manteniment.on
touch "$FLAG"
echo "Maintenance ON ($FLAG). Turn it off with: sh deploy/manteniment-off.sh"
