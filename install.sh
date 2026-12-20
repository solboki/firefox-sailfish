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

OUTIL="$HOME/.local/bin/flatpak-runner-icon"
# present only when lanceur.sh downloaded the icon tool (another project may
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
    # Firefox itself goes too; its profile is kept
    flatpak mask --user --remove org.mozilla.firefox >/dev/null 2>&1 || true
    flatpak uninstall --user -y --noninteractive org.mozilla.firefox 2>/dev/null || true
    flatpak uninstall --user -y --noninteractive --unused 2>/dev/null || true
    dire "Adaptation et Firefox retirés. Le profil (marque-pages, mots de passe, historique) est conservé : rm -rf ~/.var/app/org.mozilla.firefox pour l'effacer." "Adaptation and Firefox removed. The profile (bookmarks, passwords, history) is kept: rm -rf ~/.var/app/org.mozilla.firefox erases it."
    exit 0
fi

# Firefox itself and the phone's graphics drivers
"$ICI/preparer.sh"

dire "== Lanceurs" "== Launchers"
mkdir -p "$HOME/.local/bin"
ln -sf "$ICI/firefox-sailfish" "$HOME/.local/bin/firefox-sailfish"
ln -sf "$ICI/ouvrir-lien" "$HOME/.local/bin/firefox-sailfish-lien"
"$ICI/lanceur.sh" "$HOME/.local/bin/firefox-sailfish" "$HOME/.local/bin/firefox-sailfish-lien"
python3 "$ICI/preparer_profil.py" || true

echo
dire "Terminé : « Firefox » apparaît dans la grille des applications." "Done: “Firefox” now appears in the app grid."
dire "Ne déplacez pas ce dossier ($ICI) : les lanceurs y renvoient." "Do not move this folder ($ICI): the launchers point to it."
