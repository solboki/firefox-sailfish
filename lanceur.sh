#!/bin/sh
# Writes the user's launchers: the app grid entry and the hidden one Sailfish
# uses to open links, with Firefox's own icon put in the Sailfish shape. The
# icon is made on the phone from the one the Flatpak exports: it is not
# redistributed. Used by install.sh and by the RPM package (at installation,
# then again once Firefox is there).
# With the RPM package, the app grid entry is the package's own file in
# /usr/share/applications (Sailfish then offers to uninstall the app from the
# grid), with icons in /usr/share/icons; the package hands those files to the
# user so that the icons can be replaced here. From a clone, the entry and
# its icon are files of the user.
EXEC="${1:?usage: lanceur.sh <command> <link command>}"
EXEC_LIEN="${2:?usage: lanceur.sh <command> <link command>}"
APP=org.mozilla.firefox
# messages in French or English depending on the system language
case "${LC_ALL:-${LC_MESSAGES:-$LANG}}" in fr*) FR=1 ;; *) FR= ;; esac
dire() { if [ -n "$FR" ]; then echo "$1"; else echo "$2"; fi; }

APPLIS="$HOME/.local/share/applications"
SYSTEME=/usr/share/applications/firefox-sailfish.desktop
[ "$EXEC" = /usr/bin/firefox-sailfish ] && [ -w "$SYSTEME" ] || SYSTEME=
mkdir -p "$HOME/.local/bin" "$HOME/.local/share/icons" "$APPLIS"
if [ ! -d "$HOME/.local/share/flatpak/app/$APP" ]; then
    # Firefox is not installed yet (RPM package before its first start): the
    # package's own icon, or the default one
    ICONE=icon-launcher-default
    [ -z "$SYSTEME" ] || ICONE=firefox-sailfish
else
    # flatpak-runner-icon (https://github.com/solboki/flatpak-runner) shapes
    # the icon. Any failure here falls back to the icon exported by Flatpak.
    ICONE="$HOME/.local/share/icons/firefox-sailfish.png"
    OUTIL=$(PATH="$HOME/.local/bin:$PATH" command -v flatpak-runner-icon || true)
    if [ -z "$OUTIL" ] && [ "$(uname -m)" = aarch64 ]; then
        OUTIL_URL=https://github.com/solboki/flatpak-runner/releases/download/v0.9.2/flatpak-runner-icon-aarch64
        OUTIL_SHA=7e80444c1ab98f6d0e3a06b1a959c6c11252e77ecf82555bdbe84798ac469038
        TMP="$HOME/.local/bin/.flatpak-runner-icon.tmp"
        if curl -fsSL --max-time 60 -o "$TMP" "$OUTIL_URL" && [ "$(sha256sum "$TMP" | cut -d' ' -f1)" = "$OUTIL_SHA" ]; then
            chmod +x "$TMP"
            mv -f "$TMP" "$HOME/.local/bin/flatpak-runner-icon"
            OUTIL="$HOME/.local/bin/flatpak-runner-icon"
            # remembered so that uninstalling only removes what was put here
            mkdir -p "$HOME/.local/share/firefox-sailfish"
            : > "$HOME/.local/share/firefox-sailfish/flatpak-runner-icon.pose"
        fi
        rm -f "$TMP"
    fi
    if [ -n "$SYSTEME" ]; then
        # The package's icons, rewritten in place, one size at a time. The
        # entry keeps its icon name: Lipstick only reloads the icon of a
        # changed entry when it finds it by name in the system's folders.
        ICONE=firefox-sailfish
        TMP="$HOME/.local/share/icons/.firefox-sailfish.tmp.png"
        for f in /usr/share/icons/hicolor/*/apps/firefox-sailfish.png; do
            t=${f#/usr/share/icons/hicolor/}; t=${t%%x*}
            [ -w "$f" ] && [ -n "$OUTIL" ] && "$OUTIL" -s "$t" "$APP" "$TMP" >/dev/null 2>&1 && [ -s "$TMP" ] && cat "$TMP" > "$f"
        done
        rm -f "$TMP" "$HOME/.local/share/icons/firefox-sailfish.png"
    elif [ -z "$OUTIL" ] || ! "$OUTIL" "$APP" "$ICONE.tmp.png" >/dev/null 2>&1 || [ ! -s "$ICONE.tmp.png" ]; then
        rm -f "$ICONE.tmp.png"
        dire "Icône au style Sailfish non générée : l'icône d'origine de Firefox est utilisée." "Sailfish-style icon not generated: Firefox's original icon is used." >&2
        ICONE="$HOME/.local/share/flatpak/exports/share/icons/hicolor/128x128/apps/$APP.png"
    else
        mv -f "$ICONE.tmp.png" "$ICONE"
    fi
fi
# X-Flatpak: solboki's flatpak-runner then does not generate a second
# launcher for Firefox (ignored by other versions).
principal() {
    cat <<FIN
[Desktop Entry]
Type=Application
Name=Firefox
Icon=$ICONE
Exec=$EXEC %u
Categories=Network;WebBrowser;
X-Flatpak=$APP

[X-Sailjail]
Sandboxing=Disabled
FIN
}
if [ -n "$SYSTEME" ]; then
    # rewritten in place (its folder is root's), after the icons: this is
    # what makes Lipstick reload them; a launcher left in the user's folder
    # by an earlier version would hide it
    principal > "$SYSTEME"
    rm -f "$APPLIS/firefox-sailfish.desktop"
else
    # written aside then moved: the app grid never reads a half-written file
    principal > "$APPLIS/.firefox-sailfish.tmp"
    mv -f "$APPLIS/.firefox-sailfish.tmp" "$APPLIS/firefox-sailfish.desktop"
fi
cat > "$APPLIS/.firefox-sailfish-lien.tmp" <<FIN
[Desktop Entry]
Type=Application
Name=Firefox
Icon=$ICONE
Exec=$EXEC_LIEN %u
NoDisplay=true
X-Nemo-Single-Instance=no
Categories=Network;WebBrowser;
MimeType=text/html;application/xhtml+xml;x-scheme-handler/http;x-scheme-handler/https;

[X-Sailjail]
Sandboxing=Disabled
FIN
mv -f "$APPLIS/.firefox-sailfish-lien.tmp" "$APPLIS/firefox-sailfish-lien.desktop"
update-desktop-database "$APPLIS" 2>/dev/null || true

# The "Flatpak" application (Flatpak Runner), if the user has it, makes a
# second launcher for Firefox: hidden now, and whenever it comes back (path
# unit of the package, started here without waiting for the next session).
sh "$(dirname "$(readlink -f "$0")")/masquer_doublon.sh" --une-fois
if [ -e /usr/lib/systemd/user/firefox-sailfish-doublon.path ]; then
    export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
    systemctl --user daemon-reload 2>/dev/null || true
    systemctl --user start firefox-sailfish-doublon.path 2>/dev/null || true
fi
