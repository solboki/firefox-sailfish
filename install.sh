#!/bin/sh
# Installe l'adaptation Sailfish OS de Firefox (Flatpak officiel de Flathub).
# Tout est installé pour l'utilisateur courant ; rien ne demande root, sauf
# l'installation préalable de Flatpak lui-même (voir README.md).
set -e
ICI="$(dirname "$(readlink -f "$0")")"
# messages en français ou en anglais selon la langue du système
case "${LC_ALL:-${LC_MESSAGES:-$LANG}}" in fr*) FR=1 ;; *) FR= ;; esac
dire() { if [ -n "$FR" ]; then echo "$1"; else echo "$2"; fi; }

[ "$(id -u)" -ne 0 ] || { dire "À lancer en utilisateur normal, pas en root." "Run as a normal user, not as root." >&2; exit 1; }
command -v flatpak >/dev/null || { dire "Flatpak n'est pas installé : voir README.fr.md." "Flatpak is not installed: see README.md." >&2; exit 1; }
python3 -c "import dbus, gi" 2>/dev/null || {
    dire "Il manque python3-dbus ou python3-gobject (devel-su pkcon install python3-dbus python3-gobject)." "python3-dbus or python3-gobject is missing (devel-su pkcon install python3-dbus python3-gobject)." >&2; exit 1; }

if [ "$1" = "--desinstaller" ]; then
    rm -f "$HOME/.local/bin/firefox-sailfish" "$HOME/.local/bin/firefox-sailfish-lien"
    rm -f "$HOME/.local/share/applications/firefox-sailfish.desktop" \
          "$HOME/.local/share/applications/firefox-sailfish-lien.desktop"
    rm -rf "$HOME/.local/share/flatpak/extension/org.mozilla.firefox.systemconfig"
    update-desktop-database "$HOME/.local/share/applications" 2>/dev/null || true
    dire "Adaptation retirée. Firefox et son profil sont conservés (flatpak uninstall --user org.mozilla.firefox pour le retirer aussi)." "Adaptation removed. Firefox and its profile are kept (flatpak uninstall --user org.mozilla.firefox to remove it too)."
    exit 0
fi

echo "== Firefox (Flathub)"
flatpak remote-add --user --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
flatpak install --user -y --noninteractive flathub org.mozilla.firefox

dire "== Pilotes graphiques du téléphone (extension GL)" "== Phone graphics drivers (GL extension)"
ARCH=$(uname -m)
SYNC=/usr/share/flatpak-runner/scripts/flatpak-extension-hybris
[ "$ARCH" = aarch64 ] && SYNC="$SYNC-aarch64"
if [ -x "$SYNC" ]; then
    "$SYNC"
else
    dire "flatpak-runner est absent : l'extension GL n'est pas préparée (voir README.fr.md)." "flatpak-runner is missing: the GL extension is not prepared (see README.md)." >&2
fi

dire "== Lanceurs" "== Launchers"
mkdir -p "$HOME/.local/bin" "$HOME/.local/share/applications"
ln -sf "$ICI/firefox-sailfish" "$HOME/.local/bin/firefox-sailfish"
ln -sf "$ICI/ouvrir-lien" "$HOME/.local/bin/firefox-sailfish-lien"
ICONE="$HOME/.local/share/flatpak/exports/share/icons/hicolor/128x128/apps/org.mozilla.firefox.png"
cat > "$HOME/.local/share/applications/firefox-sailfish.desktop" <<FIN
[Desktop Entry]
Type=Application
Name=Firefox
Icon=$ICONE
Exec=$HOME/.local/bin/firefox-sailfish %u
Categories=Network;WebBrowser;

[X-Sailjail]
Sandboxing=Disabled
FIN
cat > "$HOME/.local/share/applications/firefox-sailfish-lien.desktop" <<FIN
[Desktop Entry]
Type=Application
Name=Firefox
Icon=$ICONE
Exec=$HOME/.local/bin/firefox-sailfish-lien %u
NoDisplay=true
X-Nemo-Single-Instance=no
Categories=Network;WebBrowser;
MimeType=text/html;application/xhtml+xml;x-scheme-handler/http;x-scheme-handler/https;

[X-Sailjail]
Sandboxing=Disabled
FIN
python3 "$ICI/preparer_profil.py" || true

echo
dire "Terminé : « Firefox » apparaît dans la grille des applications." "Done: “Firefox” now appears in the app grid."
dire "Ne déplacez pas ce dossier ($ICI) : les lanceurs y renvoient." "Do not move this folder ($ICI): the launchers point to it."
