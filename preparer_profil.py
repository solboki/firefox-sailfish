#!/usr/bin/env python3
"""Prépare le profil Firefox avant chaque lancement : réglages mobiles,
feuilles de style Sailfish et couleurs de l'ambiance courante."""
import glob
import json
import os
import shutil
import subprocess
import sys

ICI = os.path.dirname(os.path.realpath(__file__))
# Extension Flatpak locale, montée dans /app/etc/firefox : permet de charger
# un script d'interface (autoconfig) sans toucher à Firefox lui-même.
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
    """Les couleurs Sailfish sont en #AARRGGBB ; CSS veut #RRGGBB."""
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
    """Agrandissement de l'interface : la page fait 375 points de large, comme
    sur les autres téléphones. FIREFOX_SAILFISH_ECHELLE force une autre valeur."""
    v = os.environ.get("FIREFOX_SAILFISH_ECHELLE")
    if v:
        return v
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
    """Garde Firefox proposé pour les liens sans masquer les autres navigateurs.

    Sailfish (libcontentaction) ne lit que le premier mimeinfo.cache qui cite
    un type : celui du dossier de l'utilisateur masque celui du système. On le
    régénère donc, puis on y ajoute les applications du système.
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


def main():
    try:
        associations()
    except Exception as e:
        print("firefox-sailfish : associations de liens non mises à jour :", repr(e), file=sys.stderr)
    sombre = dconf("/desktop/jolla/theme/color_scheme", "0") == "0"  # texte clair sur fond sombre
    ambiance = """:root {
  --sf-fond: %s;
  --sf-primaire: %s;
  --sf-secondaire: %s;
  --sf-surbrillance: %s;
  --sf-surbrillance-secondaire: %s;
}
""" % (
        "#000000" if sombre else "#ffffff",
        couleur("primary", "#ffffff" if sombre else "#000000"),
        couleur("secondary", "#bababa" if sombre else "#444444"),
        couleur("highlight", "#7fdfff"),
        couleur("secondaryHighlight", "#5fa7bf"),
    )
    prefs = {
        "layout.css.devPixelsPerPx": echelle(),
        "toolkit.legacyUserProfileCustomizations.stylesheets": True,
        "dom.w3c_touch_events.enabled": 1,
        "browser.newtabpage.activity-stream.showWeather": False,
        "ui.systemUsesDarkTheme": 1 if sombre else 0,
        # traduction locale des pages (désactivée par défaut dans ce Firefox) ;
        # déclenchée par le bouton « Traduire » de la barre supplémentaire
        "browser.translations.enable": True,
        "browser.translations.automaticallyPopup": False,
        # pas de synthèse vocale sur Sailfish : ne pas le signaler à chaque lancement
        "media.webspeech.synth.dont_notify_on_error": True,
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
        for f in ("userChrome.css", "userContent.css", "sailfish.js", "langues.js"):
            shutil.copy(os.path.join(ICI, "profil", f), os.path.join(chrome, f))
        with open(os.path.join(chrome, "ambiance.css"), "w") as f:
            f.write(ambiance)
        with open(os.path.join(profil, "user.js"), "w") as f:
            for cle, val in prefs.items():
                f.write("user_pref(%s, %s);\n" % (json.dumps(cle), json.dumps(val)))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # ne jamais empêcher le lancement
        print("firefox-sailfish : préparation du profil échouée :", repr(e), file=sys.stderr)
