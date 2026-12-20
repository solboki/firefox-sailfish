#!/bin/sh
# Hides the second launcher of Firefox that the "Flatpak" application
# (Flatpak Runner) generates, if the user has it: that launcher would start
# Firefox without the Sailfish adaptation. Flatpak Runner writes its
# launchers again every time it is opened, so this runs from a systemd path
# unit of the user (rpm/firefox-sailfish-doublon.*) and at every start of
# Firefox.
F="$HOME/.local/share/applications/flatpak-runner-autogen-org.mozilla.firefox.desktop"
# A few passes: the unit may start us while the launcher is still being
# written, and misses what happens while we run.
for passe in 1 2 3; do
    if [ -f "$F" ] && ! grep -q '^NoDisplay=true' "$F"; then
        sed -i '/^\[Desktop Entry\]/a NoDisplay=true' "$F"
    fi
    [ "$1" = --une-fois ] && break
    sleep 1
done
