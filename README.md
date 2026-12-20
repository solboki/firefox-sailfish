# Firefox on Sailfish OS (Flatpak adaptation)

*[Français](README.fr.md)*

This project runs the **official, unmodified Firefox from Flathub** on
Sailfish OS, with an interface adapted to the phone and to the Sailfish look.
It contains no Firefox code: only what is needed around it.

Independent project, not affiliated with Mozilla or Jolla. Firefox is a
trademark of the Mozilla Foundation.

## What it brings

- **Wayland relay** (`wl-relais.py`) between Firefox and Lipstick: Firefox
  starts (Lipstick only offers `wl_compositor` v3), touch and the Sailfish
  virtual keyboard (Maliit) work, with word suggestions, menus react to taps, the window thumbnail
  shows in the app switcher.
- **Sailfish-styled mobile interface**: single bar at the bottom, colours of
  the current ambience (followed when it changes), Sail Sans font, compact menu, "See more" panel,
  scaled-down internal pages.
- **Configurable bars**: long press on the bar to choose and order the buttons
  of the main bar and of an extra pull-up bar (swipe up on the bar), including
  a "Translate page" button. The buttons of extensions are offered there too:
  a new one goes to the extra bar, and its popup is as wide as the screen.
- **Start**: Sailfish never lets Firefox quit by itself, so every start used
  to show the "restore the session?" page. The choice made in Firefox's
  settings (General, Startup, "Open previous windows and tabs") decides
  instead: the tabs come back without asking, or the home page opens.
- **Landscape mode**: Sailfish does not rotate Firefox's window, so the relay
  does it: the interface, keyboard included, follows the way the phone is
  held (unless Sailfish's orientation lock is set), a "Landscape / portrait"
  button keeps it in landscape, and a site's full screen button shows its player in landscape, full screen (a
  "Landscape video" button does the same for videos without such a button).
  A full screen video is drawn at two thirds of the screen size and enlarged
  by the relay, to keep its frame rate, and the screen stays on while it plays.
- **Opening links**: Sailfish offers Firefox among the browsers; a link opens
  in a new tab when Firefox is already running.
- **Links to other applications**: `tel:`, `mailto:` and app links (Android
  apps included, for instance the return to an app after signing in on a web
  page) are handed to Sailfish; a page that opens one by itself is confirmed
  first.

## Requirements

- Sailfish OS on aarch64 (developed on Sailfish OS 5.2).
- `flatpak` (rinigus' package, OBS repository `home:rinigus:flatpak`).
  Sailfish does not provide it: see the notice below. Flatpak Runner is not
  needed.

> **Please read before installing: a software repository is added to your
> phone.** Firefox runs through Flatpak, which is not part of Sailfish OS. If
> Flatpak is missing, the first start of the app **asks for your agreement**,
> then adds rinigus's repository
> (`https://repo.sailfishos.org/obs/home:/rinigus:/flatpak/`) to the phone's
> software sources and installs the package `flatpak` and its dependencies
> from it, as root. Nothing is added without that agreement. The repository
> and these packages **stay on the phone**, and are updated from that
> repository, even after Firefox is uninstalled. To remove them:
> `devel-su pkcon remove flatpak` and
> `devel-su ssu rr rinigus-flatpak`.

## Installation

Either with the RPM package of the
[latest release](https://github.com/solboki/firefox-sailfish/releases/latest):

```sh
devel-su pkcon install-local firefox-sailfish-*.rpm
```

At the first start, the app offers to install Flatpak if it is missing (see
the notice above). To do it yourself instead, before the first start:

```sh
devel-su ssu ar rinigus-flatpak https://repo.sailfishos.org/obs/home:/rinigus:/flatpak/sailfish_latest_aarch64/
devel-su pkcon refresh
devel-su pkcon install flatpak
```

Firefox itself is then fetched from Flathub, for the user, the first time the
app is started.

To uninstall: long press on the icon in the app grid, or Harpoon, or
`devel-su pkcon remove firefox-sailfish`. Firefox itself (the Flatpak) is
removed too; the profile (bookmarks, passwords, history) is kept, and
`rm -rf ~/.var/app/org.mozilla.firefox` erases it.

[![Add to Harpoon](add-to-harpoon.png)](https://github.com/JuhaniLehtimaeki/Harpoon)

With [Harpoon](https://github.com/JuhaniLehtimaeki/Harpoon), scan this code
(or add `https://github.com/solboki/firefox-sailfish`) to install the package
and follow its updates.

Or from a clone, without root:

```sh
git clone https://github.com/solboki/firefox-sailfish ~/src/firefox-sailfish
cd ~/src/firefox-sailfish
./install.sh
```

The script installs Firefox from Flathub for the user (`--user`), prepares the
phone's graphics extension, then creates the launchers. The launcher icon is
Firefox's own, put in the Sailfish icon shape by `flatpak-runner-icon`
(downloaded from [solboki/flatpak-runner](https://github.com/solboki/flatpak-runner)
if absent; without it, the original icon is used). The cloned folder must
stay in place. Update: `git pull`, then restart Firefox. Removal:
`./install.sh --desinstaller` (Firefox goes too, the profile is kept).

## Updates of Firefox

Nothing updates a Flatpak by itself on Sailfish, and a new major version of
Firefox can break the Sailfish interface. The package therefore handles the
updates of Firefox itself:

- **Minor updates** (161.0.1 → 161.0.2: security fixes) are offered at the
  start of Firefox as soon as Flathub has them.
- **A new major version** (161 → 162) is offered once a release of this
  project has been tested with it, after the package is updated. Left
  untested for three weeks, it is offered anyway, with a warning: the
  previous one no longer gets security fixes.
- Firefox is **masked** in Flatpak, so that a `flatpak update` run for
  another application does not bring an untested version.

The check runs at most once a day and asks Flathub for the latest version
number; the offer shows at the next start, and "Later" postpones it by a day.

To install the latest version yourself, tested or not, close Firefox and run
`sh /usr/share/firefox-sailfish/mettre_a_jour.sh`. To manage the updates
alone (no offer, no mask): `touch ~/.config/firefox-sailfish/mises-a-jour-libres`
then `flatpak mask --user --remove org.mozilla.firefox`.

## How it works

| File | Role |
| --- | --- |
| `firefox-sailfish` | launcher: prepares the profile, starts the relay, then Firefox |
| `wl-relais.py`, `maliit_pont.py` | Wayland relay and bridge to the Sailfish keyboard |
| `preparer_profil.py` | at each start: preferences, style sheets, ambience colours, link associations |
| `profil/userChrome.css`, `profil/userContent.css` | style of the interface and of internal pages |
| `profil/sailfish.js` | menus and bars; loaded by the autoconfig (`profil/autoconfig.js`, `profil/sailfish.cfg`) installed in a local Flatpak extension |
| `rotation.py` | landscape mode of the relay: Firefox draws a wide window, every image is turned by 90° (with pixman) before Sailfish shows it |
| `profil/paysage/` | small local extension: a page's full screen request makes its video fill the window, in landscape |
| `profil/langues.js` | translations of the added labels (follows Firefox's interface language) |
| `ouvrir-lien` | opening a link from Sailfish |
| `preparer.sh`, `lanceur.sh`, `qml/`, `rpm/` | per-user installation (Firefox from Flathub, launchers), first-start screen and spec of the RPM package |
| `suivi_volume.py` | makes Firefox's sound follow the Sailfish media volume (volume keys) |
| `suivi_ambiance.py` | makes Firefox's colours follow a change of ambience |
| `pilotes.sh` | copies the phone's graphics drivers to a Flatpak GL extension (script of rinigus' Flatpak Runner, shipped here) |
| `masquer_doublon.sh` | hides the second launcher of Firefox that the "Flatpak" application generates, if installed |
| `prerequis.sh` | installs Flatpak if missing, at the request of the first-start screen (root service of the package) |
| `mise_a_jour.py`, `mettre_a_jour.sh`, `firefox-valide` | updates of Firefox itself: what to offer, the update, the tested version |
| `marionette.py`, `appui`, `ecouteurs.js`, `mesure_cadence.py` | diagnostic tools |

The display scale is computed from the screen width (375-point wide page);
`FIREFOX_SAILFISH_ECHELLE=2.5` forces another value. `WL_RELAIS_DEBUG=1` makes
the relay verbose. Comments are in English; identifiers and log messages are
in French.

## Translations

Added labels exist in French (source), English, German, Spanish, Italian,
Portuguese, Dutch, Polish, Russian, Finnish, Swedish and Chinese; English is
used for any other language. Translations other than French have not been
reviewed by native speakers: corrections and new languages are welcome in
`profil/langues.js`.

## Known limits

- Tested on a single phone model (Jolla Phone, Sailfish OS 5.2); aarch64 only,
  as Flathub has no Firefox for 32-bit ARM.
- No speech synthesis.
- Firefox's "Customize toolbar" mode is replaced by the button chooser panel.

## How it was made

The code was written with the help of an AI assistant (Claude Fable, by
Anthropic), working on the phone itself under the author's direction, and
tested by the author in daily use. Reviews and corrections are welcome.

## Licence

[Mozilla Public License 2.0](LICENSE).
