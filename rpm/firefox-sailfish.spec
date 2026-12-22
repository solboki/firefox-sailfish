# Built by .github/workflows/build-rpm.yml: this spec only installs files.
# The package holds scripts only, but is marked aarch64: Firefox on Flathub
# and the launcher's driver paths are for that architecture.
%global debug_package %{nil}
%global _build_id_links none
%global __os_install_post %{nil}
AutoReqProv: no

Name:       firefox-sailfish
Summary:    Firefox (official Flathub build) adapted to Sailfish OS
Version:    0.4.3
Release:    1
License:    MPL-2.0
URL:        https://github.com/solboki/firefox-sailfish
Source0:    %{name}-%{version}.tar.gz
# flatpak is needed too, but comes from a repository that Sailfish does not
# know: required here, the package could not be installed at all without it.
# The first-start screen offers to install it (prerequis.sh). Flatpak Runner
# is not needed: its script for the graphics drivers is shipped (pilotes.sh).
Requires:   rsync
Requires:   python3-base
Requires:   python3-dbus
Requires:   python3-gobject
Requires:   pixman
Requires:   pyotherside-qml-plugin-python3-qt5
Requires:   sailfishsilica-qt5
Requires:   libsailfishapp-launcher

%description
Runs the official, unmodified Firefox Flatpak on a Sailfish OS phone: phone
interface in the Sailfish style, touch, Sailfish keyboard with word
suggestions, landscape mode. Firefox itself is not in this package: it is
fetched from Flathub, for the user, the first time the app is started.
Independent project, not affiliated with Mozilla or Jolla.

%prep
%setup -q

%install
d=%{buildroot}/usr/share/%{name}
install -d $d/qml %{buildroot}/usr/bin
install -m 0755 firefox-sailfish ouvrir-lien preparer.sh lanceur.sh mettre_a_jour.sh prerequis.sh pilotes.sh masquer_doublon.sh appui wl-relais.py $d/
install -m 0644 maliit_pont.py rotation.py preparer_profil.py suivi_volume.py suivi_ambiance.py \
    mise_a_jour.py firefox-valide \
    marionette.py mesure_cadence.py ecouteurs.js $d/
cp -r profil $d/
chmod -R u=rwX,go=rX $d/profil
install -m 0644 qml/firefox-sailfish.qml qml/premier.py $d/qml/
# Flatpak installed on request (prerequis.sh): the screen creates a file, a
# path unit starts the root service.
install -D -m 0644 rpm/firefox-sailfish-prerequis.service %{buildroot}/usr/lib/systemd/system/firefox-sailfish-prerequis.service
install -D -m 0644 rpm/firefox-sailfish-prerequis.path %{buildroot}/usr/lib/systemd/system/firefox-sailfish-prerequis.path
# Second launcher made by Flatpak Runner, hidden as soon as it appears
# (masquer_doublon.sh): path unit of the user.
install -D -m 0644 rpm/firefox-sailfish-doublon.service %{buildroot}/usr/lib/systemd/user/firefox-sailfish-doublon.service
install -D -m 0644 rpm/firefox-sailfish-doublon.path %{buildroot}/usr/lib/systemd/user/firefox-sailfish-doublon.path
install -d %{buildroot}/usr/lib/systemd/user/user-session.target.wants
ln -s ../firefox-sailfish-doublon.path %{buildroot}/usr/lib/systemd/user/user-session.target.wants/firefox-sailfish-doublon.path
install -D -m 0644 rpm/firefox-sailfish.tmpfiles %{buildroot}/usr/lib/tmpfiles.d/firefox-sailfish.conf
ln -s ../share/%{name}/firefox-sailfish %{buildroot}/usr/bin/firefox-sailfish
ln -s ../share/%{name}/ouvrir-lien %{buildroot}/usr/bin/firefox-sailfish-lien
# The app grid entry belongs to the package, so that Sailfish offers to
# uninstall the app from the grid, and package tools (Harpoon) show its name
# and icon. The icon shipped here is used until Firefox is installed.
install -D -m 0644 rpm/firefox-sailfish.desktop %{buildroot}/usr/share/applications/firefox-sailfish.desktop
for t in 86 108 128 172 256; do
    install -D -m 0644 rpm/icones/$t.png %{buildroot}/usr/share/icons/hicolor/${t}x$t/apps/firefox-sailfish.png
done

# The app grid entry and its icons are handed to the phone's user (uid
# 100000): once Firefox is there, lanceur.sh replaces the icons shipped here
# by Firefox's own, shaped on the phone. The hidden launcher for links is the
# user's file.
%post
systemd-tmpfiles --create /usr/lib/tmpfiles.d/firefox-sailfish.conf >/dev/null 2>&1 || :
systemctl daemon-reload >/dev/null 2>&1 || :
systemctl enable --now firefox-sailfish-prerequis.path >/dev/null 2>&1 || :
u=$(getent passwd 100000 | cut -d: -f1)
if [ -n "$u" ]; then
    chown "$u" /usr/share/applications/firefox-sailfish.desktop /usr/share/icons/hicolor/*/apps/firefox-sailfish.png || :
    su "$u" -c "sh /usr/share/%{name}/lanceur.sh /usr/bin/firefox-sailfish /usr/bin/firefox-sailfish-lien" >/dev/null 2>&1 || :
fi

# Uninstalling also removes Firefox itself (the Flatpak) and what this package
# put in the user's folder. The profile (bookmarks, passwords, history) is
# kept: rm -rf ~/.var/app/org.mozilla.firefox erases it.
%preun
if [ "$1" = 0 ]; then
    systemctl disable --now firefox-sailfish-prerequis.path >/dev/null 2>&1 || :
    u=$(getent passwd 100000 | cut -d: -f1)
    [ -z "$u" ] || su "$u" -c "XDG_RUNTIME_DIR=/run/user/100000 systemctl --user stop firefox-sailfish-doublon.path" >/dev/null 2>&1 || :
    # Firefox still running would survive the removal of its files: the app
    # grid icon would then only bring that old window back, and a package
    # installed again could not start (invoker --single-instance).
    [ -z "$u" ] || su "$u" -c "flatpak kill org.mozilla.firefox" >/dev/null 2>&1 || :
fi

%postun
if [ "$1" = 0 ]; then
    systemctl daemon-reload >/dev/null 2>&1 || :
    u=$(getent passwd 100000 | cut -d: -f1)
    h=$(getent passwd 100000 | cut -d: -f6)
    if [ -n "$u" ] && [ -n "$h" ]; then
        su "$u" -c "flatpak mask --user --remove org.mozilla.firefox; flatpak uninstall --user -y --noninteractive org.mozilla.firefox; flatpak uninstall --user -y --noninteractive --unused" >/dev/null 2>&1 || :
        rm -f "$h/.local/share/applications/firefox-sailfish.desktop" \
              "$h/.local/share/applications/firefox-sailfish-lien.desktop" \
              "$h/.local/share/icons/firefox-sailfish.png"
        rm -rf "$h/.local/share/flatpak/extension/org.mozilla.firefox.systemconfig"
        # the icon tool, only if lanceur.sh downloaded it
        if [ -e "$h/.local/share/firefox-sailfish/flatpak-runner-icon.pose" ]; then
            rm -f "$h/.local/bin/flatpak-runner-icon"
            rm -rf "$h/.local/share/firefox-sailfish"
        fi
        su "$u" -c "update-desktop-database $h/.local/share/applications" >/dev/null 2>&1 || :
    fi
fi

%files
%license LICENSE LICENSE.flatpak-runner
%doc README.md README.fr.md
/usr/bin/firefox-sailfish
/usr/bin/firefox-sailfish-lien
/usr/share/%{name}
/usr/lib/systemd/system/firefox-sailfish-prerequis.service
/usr/lib/systemd/system/firefox-sailfish-prerequis.path
/usr/lib/tmpfiles.d/firefox-sailfish.conf
/usr/lib/systemd/user/firefox-sailfish-doublon.service
/usr/lib/systemd/user/firefox-sailfish-doublon.path
/usr/lib/systemd/user/user-session.target.wants/firefox-sailfish-doublon.path
/usr/share/applications/firefox-sailfish.desktop
/usr/share/icons/hicolor/*/apps/firefox-sailfish.png
