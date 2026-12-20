#!/bin/sh
# Per-user part of the installation: Firefox from Flathub and the phone's
# graphics drivers as a Flatpak GL extension. Used by install.sh and, for the
# RPM package, by the first-start screen (qml/). Nothing here needs root.
set -e
APP=org.mozilla.firefox
# messages in French or English depending on the system language
case "${LC_ALL:-${LC_MESSAGES:-$LANG}}" in fr*) FR=1 ;; *) FR= ;; esac
dire() { if [ -n "$FR" ]; then echo "$1"; else echo "$2"; fi; }

command -v flatpak >/dev/null || { dire "Flatpak n'est pas installé : voir README.fr.md." "Flatpak is not installed: see README.md." >&2; exit 1; }

echo "== Firefox (Flathub)"
flatpak remote-add --user --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
# (already there when only Flatpak itself had gone missing)
flatpak info --user $APP >/dev/null 2>&1 || flatpak install --user -y --noninteractive flathub $APP

dire "== Pilotes graphiques du téléphone (extension GL)" "== Phone graphics drivers (GL extension)"
SYNC=/usr/share/flatpak-runner/scripts/flatpak-extension-hybris
[ "$(uname -m)" = aarch64 ] && SYNC="$SYNC-aarch64"
if [ -x "$SYNC" ]; then
    "$SYNC"
else
    dire "flatpak-runner est absent : l'extension GL n'est pas préparée (voir README.fr.md)." "flatpak-runner is missing: the GL extension is not prepared (see README.md)." >&2
fi
