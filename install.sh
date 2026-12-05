#!/bin/sh
# Installs the Sailfish OS adaptation of Firefox (official Flathub Flatpak).
# Everything is installed for the current user; nothing needs root, except
# installing Flatpak itself beforehand (see README.md).
set -e
ICI="$(dirname "$(readlink -f "$0")")"
# messages in French or English depending on the system language
case "${LC_ALL:-${LC_MESSAGES:-$LANG}}" in fr*) FR=1 ;; *) FR= ;; esac
dire() { if [ -n "$FR" ]; then echo "$1"; else echo "$2"; fi; }

[ "$(id -u)" -ne 0 ] || { dire "À lancer en utilisateur normal, pas en root." "Run as a normal user, not as root." >&2; exit 1; }
command -v flatpak >/dev/null || { dire "Flatpak n'est pas installé : voir README.fr.md." "Flatpak is not installed: see README.md." >&2; exit 1; }
python3 -c "import dbus, gi" 2>/dev/null || {
    dire "Il manque python3-dbus ou python3-gobject (devel-su pkcon install python3-dbus python3-gobject)." "python3-dbus or python3-gobject is missing (devel-su pkcon install python3-dbus python3-gobject)." >&2; exit 1; }

# Launcher icon in the Sailfish shape, made by flatpak-runner-icon (pinned
# release of github.com/solboki/flatpak-runner, aarch64 binary).
OUTIL="$HOME/.local/bin/flatpak-runner-icon"
OUTIL_URL=https://github.com/solboki/flatpak-runner/releases/download/v0.9.2/flatpak-runner-icon-aarch64
OUTIL_SHA256=7e80444c1ab98f6d0e3a06b1a959c6c11252e77ecf82555bdbe84798ac469038
# present only when this script downloaded the tool (another project may
# have put it there, and may still need it)
OUTIL_MARQUE="$HOME/.local/share/firefox-sailfish/flatpak-runner-icon.pose"
ICONE_SAILFISH="$HOME/.local/share/icons/firefox-sailfish.png"

if [ "$1" = "--desinstaller" ]; then
    rm -f "$ICONE_SAILFISH"
    if [ -e "$OUTIL_MARQUE" ]; then
        rm -f "$OUTIL" "$OUTIL_MARQUE"
        rmdir "$(dirname "$OUTIL_MARQUE")" 2>/dev/null || true
    fi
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
# X-Flatpak in the launcher: solboki's flatpak-runner then does not generate
# a second launcher for Firefox (ignored by other versions).
mkdir -p "$HOME/.local/bin" "$HOME/.local/share/applications"
ln -sf "$ICI/firefox-sailfish" "$HOME/.local/bin/firefox-sailfish"
ln -sf "$ICI/ouvrir-lien" "$HOME/.local/bin/firefox-sailfish-lien"
ICONE="$HOME/.local/share/flatpak/exports/share/icons/hicolor/128x128/apps/org.mozilla.firefox.png"
# Sailfish-shaped icon; on any failure the icon exported by Flatpak is kept.
icone_sailfish() {
    outil=$(command -v flatpak-runner-icon || true)
    [ -n "$outil" ] || { [ -x "$OUTIL" ] && outil="$OUTIL"; }
    if [ -z "$outil" ]; then
        [ "$(uname -m)" = aarch64 ] || return 1
        curl -fsSL --max-time 60 -o "$OUTIL.tmp" "$OUTIL_URL" || { rm -f "$OUTIL.tmp"; return 1; }
        if [ "$(sha256sum "$OUTIL.tmp" | cut -d" " -f1)" != "$OUTIL_SHA256" ]; then
            rm -f "$OUTIL.tmp"
            return 1
        fi
        chmod +x "$OUTIL.tmp" && mv "$OUTIL.tmp" "$OUTIL" || return 1
        mkdir -p "$(dirname "$OUTIL_MARQUE")" && : > "$OUTIL_MARQUE"
        outil="$OUTIL"
    fi
    "$outil" org.mozilla.firefox "$ICONE_SAILFISH.tmp.png" && mv "$ICONE_SAILFISH.tmp.png" "$ICONE_SAILFISH"
}
if icone_sailfish; then
    ICONE="$ICONE_SAILFISH"
else
    rm -f "$ICONE_SAILFISH.tmp.png"
    dire "Icône au style Sailfish non générée : l'icône d'origine de Firefox est utilisée." "Sailfish-style icon not generated: Firefox's original icon is used." >&2
fi
cat > "$HOME/.local/share/applications/firefox-sailfish.desktop" <<FIN
[Desktop Entry]
Type=Application
Name=Firefox
Icon=$ICONE
Exec=$HOME/.local/bin/firefox-sailfish %u
Categories=Network;WebBrowser;
X-Flatpak=org.mozilla.firefox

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
