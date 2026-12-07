# Built by .github/workflows/build-rpm.yml: this spec only installs files.
# The package holds scripts only, but is marked aarch64: Firefox on Flathub
# and the launcher's driver paths are for that architecture.
%global debug_package %{nil}
%global _build_id_links none
%global __os_install_post %{nil}
AutoReqProv: no

Name:       firefox-sailfish
Summary:    Firefox (official Flathub build) adapted to Sailfish OS
Version:    0.2.1
Release:    1
License:    MPL-2.0
URL:        https://github.com/solboki/firefox-sailfish
Source0:    %{name}-%{version}.tar.gz
Requires:   flatpak
Requires:   flatpak-runner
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
install -m 0755 firefox-sailfish ouvrir-lien preparer.sh lanceur.sh appui wl-relais.py $d/
install -m 0644 maliit_pont.py rotation.py preparer_profil.py suivi_volume.py \
    marionette.py mesure_cadence.py ecouteurs.js $d/
cp -r profil $d/
chmod -R u=rwX,go=rX $d/profil
install -m 0644 qml/firefox-sailfish.qml qml/premier.py $d/qml/
ln -s ../share/%{name}/firefox-sailfish %{buildroot}/usr/bin/firefox-sailfish
ln -s ../share/%{name}/ouvrir-lien %{buildroot}/usr/bin/firefox-sailfish-lien
# what package tools show for the installed package (see the file)
install -D -m 0644 rpm/firefox-sailfish.desktop %{buildroot}/usr/share/applications/firefox-sailfish.desktop
install -D -m 0644 rpm/firefox-sailfish.png %{buildroot}/usr/share/icons/hicolor/128x128/apps/firefox-sailfish.png

# The launchers are files of the phone's user (uid 100000), not of the
# package: their icon is made on the phone from Firefox's own, once Firefox
# is there, and only a file of the user can point to it.
%post
u=$(getent passwd 100000 | cut -d: -f1)
[ -z "$u" ] || su "$u" -c "sh /usr/share/%{name}/lanceur.sh /usr/bin/firefox-sailfish /usr/bin/firefox-sailfish-lien" >/dev/null 2>&1 || :

# Firefox, its profile and the user's settings are kept.
%postun
if [ "$1" = 0 ]; then
    h=$(getent passwd 100000 | cut -d: -f6)
    if [ -n "$h" ]; then
        rm -f "$h/.local/share/applications/firefox-sailfish.desktop" \
              "$h/.local/share/applications/firefox-sailfish-lien.desktop" \
              "$h/.local/share/icons/firefox-sailfish.png"
        rm -rf "$h/.local/share/flatpak/extension/org.mozilla.firefox.systemconfig"
    fi
fi

%files
%license LICENSE
%doc README.md README.fr.md
/usr/bin/firefox-sailfish
/usr/bin/firefox-sailfish-lien
/usr/share/%{name}
/usr/share/applications/firefox-sailfish.desktop
/usr/share/icons/hicolor/128x128/apps/firefox-sailfish.png
