#!/usr/bin/env python3
"""Prepares the Firefox profile before each start: mobile settings,
Sailfish style sheets and colours of the current ambience."""
import glob
import json
import os
import shutil
import subprocess
import sys

ICI = os.path.dirname(os.path.realpath(__file__))
# Local Flatpak extension, mounted in /app/etc/firefox: lets us load an
# interface script (autoconfig) without touching Firefox itself.
CONFIG_SYSTEME = os.path.expanduser(
    "~/.local/share/flatpak/extension/org.mozilla.firefox.systemconfig/%s/stable" % os.uname().machine
)
PROFILS = os.path.expanduser("~/.var/app/org.mozilla.firefox/config/mozilla/firefox/*.default-release")


def dconf(cle, defaut):
    try:
        v = subprocess.run(["dconf", "read", cle], capture_output=True, text=True, timeout=5).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return defaut
    return v.strip("'") if v else defaut


def couleur(cle, defaut):
    """Sailfish colours are #AARRGGBB; CSS wants #RRGGBB."""
    v = dconf("/desktop/jolla/theme/color/" + cle, defaut)
    return "#" + v[-6:] if len(v) in (7, 9) and v.startswith("#") else defaut


def version_firefox():
    try:
        sortie = subprocess.run(
            ["flatpak", "--user", "info", "org.mozilla.firefox"], capture_output=True, text=True, timeout=20
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    for ligne in sortie.splitlines():
        if ligne.strip().startswith("Version:"):
            return ligne.split(":", 1)[1].strip().split(".")[0]
    return None


def echelle():
    """Interface scale: the page is 375 points wide, as on other phones.
    FIREFOX_SAILFISH_ECHELLE forces another value."""
    v = os.environ.get("FIREFOX_SAILFISH_ECHELLE")
    if v:
        return v
    # The resolution Lipstick uses now: some screens (4K Xperias) run at a
    # lower one than their largest mode.
    try:
        cotes = [int(dconf("/lipstick/screen/primary/" + c, "0")) for c in ("width", "height")]
        if min(cotes) > 0:
            return "%.2f" % (min(cotes) / 375.0)
    except ValueError:
        pass
    # otherwise, the largest mode of the screen
    largeurs = []
    for f in glob.glob("/sys/class/drm/*/modes"):
        try:
            for ligne in open(f):
                l, h = ligne.strip().split("x")[:2]
                largeurs.append(min(int(l), int("".join(c for c in h if c.isdigit()))))
        except (OSError, ValueError):
            pass
    return "%.2f" % (max(largeurs) / 375.0) if largeurs else "2.75"


def associations():
    """Keeps Firefox offered for links without hiding the other browsers.

    Sailfish (libcontentaction) only reads the first mimeinfo.cache that
    mentions a type: the one in the user's folder hides the system one. So we
    regenerate it, then add the system applications to it.
    """
    locales = os.path.expanduser("~/.local/share/applications")
    cache = os.path.join(locales, "mimeinfo.cache")
    subprocess.run(["update-desktop-database", locales], capture_output=True, timeout=20)
    systeme = {}
    try:
        for ligne in open("/usr/share/applications/mimeinfo.cache"):
            if "=" in ligne:
                mime, apps = ligne.strip().split("=", 1)
                systeme[mime] = [a for a in apps.split(";") if a]
    except OSError:
        pass
    sortie = []
    for ligne in open(cache):
        if "=" in ligne:
            mime, apps = ligne.strip().split("=", 1)
            apps = [a for a in apps.split(";") if a]
            apps += [a for a in systeme.get(mime, []) if a not in apps]
            ligne = "%s=%s;\n" % (mime, ";".join(apps))
        sortie.append(ligne)
    with open(cache, "w") as f:
        f.writelines(sortie)


def couleurs():
    """(dark scheme?, content of ambiance.css) for the current ambience."""
    sombre = dconf("/desktop/jolla/theme/color_scheme", "0") == "0"  # light text on a dark background
    return sombre, """/* sombre: %d */
:root {
  --sf-fond: %s;
  --sf-primaire: %s;
  --sf-secondaire: %s;
  --sf-surbrillance: %s;
  --sf-surbrillance-secondaire: %s;
}
""" % (
        1 if sombre else 0,
        "#000000" if sombre else "#ffffff",
        couleur("primary", "#ffffff" if sombre else "#000000"),
        couleur("secondary", "#bababa" if sombre else "#444444"),
        couleur("highlight", "#7fdfff"),
        couleur("secondaryHighlight", "#5fa7bf"),
    )


def ecrire_ambiance():
    """Only the colours, for an ambience changed while Firefox runs
    (suivi_ambiance.py); profil/sailfish.js applies them."""
    ambiance = couleurs()[1]
    for profil in glob.glob(PROFILS):
        chemin = os.path.join(profil, "chrome", "ambiance.css")
        try:
            if open(chemin).read() == ambiance:
                continue
        except OSError:
            pass
        with open(chemin + ".tmp", "w") as f:
            f.write(ambiance)
        os.replace(chemin + ".tmp", chemin)


def reprise_session():
    """True when the user asked Firefox to reopen the previous tabs (Settings,
    General, Startup: browser.startup.page is 3)."""
    for profil in glob.glob(PROFILS):
        try:
            for ligne in open(os.path.join(profil, "prefs.js"), errors="replace"):
                if ligne.startswith('user_pref("browser.startup.page"'):
                    return ligne.split(",", 1)[1].strip().startswith("3")
        except OSError:
            pass
    return False


def main():
    try:
        associations()
    except Exception as e:
        print("firefox-sailfish : associations de liens non mises à jour :", repr(e), file=sys.stderr)
    sombre, ambiance = couleurs()
    prefs = {
        "layout.css.devPixelsPerPx": echelle(),
        "toolkit.legacyUserProfileCustomizations.stylesheets": True,
        "dom.w3c_touch_events.enabled": 1,
        # Pages must also SEE a touch screen: with the mobile user agent, sites
        # serve players whose buttons only work when "ontouchstart" exists or
        # when the pointer is declared coarse, without hover.
        "dom.w3c_touch_events.legacy_apis.enabled": True,
        "ui.primaryPointerCapabilities": 1,
        "ui.allPointerCapabilities": 1,
        "browser.newtabpage.activity-stream.showWeather": False,
        "ui.systemUsesDarkTheme": 1 if sombre else 0,
        # local page translation (disabled by default in this Firefox);
        # triggered by the "Translate" button of the extra bar
        "browser.translations.enable": True,
        "browser.translations.automaticallyPopup": False,
        # no speech synthesis on Sailfish: do not report it at every start
        "media.webspeech.synth.dont_notify_on_error": True,
        # After 3 crashes in a row Firefox offers its Troubleshoot Mode in a dialog
        # that cannot open here: it then never starts again ("we don't have any
        # display"). -1 turns that dialog off.
        "toolkit.startup.max_resumed_crashes": -1,
        # Sailfish never lets Firefox quit by itself (closed window, phone
        # switched off): every start looked like a crash and showed the
        # "restore the session?" page. The choice made in the settings decides
        # instead: the previous tabs come back without asking, or the home
        # page opens.
        "browser.sessionstore.max_resumed_crashes": -1,
        "browser.sessionstore.resume_from_crash": reprise_session(),
        # A phone shows one window: what a page opens as a separate window
        # (window.open with a size) opens as a tab.
        "browser.link.open_newwindow.restriction": 0,
        # Picture-in-picture needs a second, floating window: Sailfish has none.
        "media.videocontrols.picture-in-picture.enabled": False,
        "media.videocontrols.picture-in-picture.video-toggle.enabled": False,
        "browser.uiCustomization.state": json.dumps(
            json.load(open(os.path.join(ICI, "profil", "barre.json"))), separators=(",", ":")
        ),
    }
    v = version_firefox()
    if v:
        prefs["general.useragent.override"] = "Mozilla/5.0 (Android 14; Mobile; rv:%s.0) Gecko/%s.0 Firefox/%s.0" % (v, v, v)
    os.makedirs(os.path.join(CONFIG_SYSTEME, "defaults", "pref"), exist_ok=True)
    shutil.copy(os.path.join(ICI, "profil", "autoconfig.js"), os.path.join(CONFIG_SYSTEME, "defaults", "pref"))
    shutil.copy(os.path.join(ICI, "profil", "sailfish.cfg"), CONFIG_SYSTEME)
    for profil in glob.glob(PROFILS):
        chrome = os.path.join(profil, "chrome")
        os.makedirs(chrome, exist_ok=True)
        for f in ("userChrome.css", "userContent.css", "sailfish.js", "langues.js", "pivoter.svg"):
            shutil.copy(os.path.join(ICI, "profil", f), os.path.join(chrome, f))
        # landscape video extension, loaded by sailfish.js
        shutil.rmtree(os.path.join(chrome, "paysage"), ignore_errors=True)
        shutil.copytree(os.path.join(ICI, "profil", "paysage"), os.path.join(chrome, "paysage"))
        with open(os.path.join(chrome, "ambiance.css"), "w") as f:
            f.write(ambiance)
        with open(os.path.join(profil, "user.js"), "w") as f:
            for cle, val in prefs.items():
                f.write("user_pref(%s, %s);\n" % (json.dumps(cle), json.dumps(val)))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # never prevent the launch
        print("firefox-sailfish : préparation du profil échouée :", repr(e), file=sys.stderr)
