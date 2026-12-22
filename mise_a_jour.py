#!/usr/bin/env python3
"""Updates of Firefox itself (the Flathub Flatpak).

Nothing updates a Flatpak by itself on Sailfish, and a new major version of
Firefox can break the Sailfish interface. So:
- minor updates of the tested major version (security fixes) are offered as
  soon as Flathub has them;
- a newer major version is offered once a release of this project names it
  in the file "firefox-valide";
- Firefox is masked in Flatpak, so that a plain "flatpak update" run for
  another application does not bring an untested version.

  mise_a_jour.py verifier      looks for an update (at most once a day)
  mise_a_jour.py proposition   exit status 0 when an update is to be offered
                               (--maintenant: also when it was put off)
  mise_a_jour.py publier       tells Firefox's main menu about the update
The offer itself is the screen in qml/, shown by the launcher at the next
start; mettre_a_jour.sh installs the update. An update put off ("Later")
is offered again a day later; meanwhile the main menu of Firefox has an
entry to install it at once (profil/sailfish.js).

An empty file ~/.config/firefox-sailfish/mises-a-jour-libres turns all this
off (no offer, no mask).
"""
import json
import os
import subprocess
import sys
import time
import urllib.request

APP = "org.mozilla.firefox"
ICI = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "firefox-sailfish")
ETAT = os.path.join(CONFIG, "mise-a-jour.json")
LIBRES = os.path.join(CONFIG, "mises-a-jour-libres")
# what the main menu of Firefox reads, and where it leaves its request: the
# profile is the only place both sides of the sandbox can reach
PROFILS = os.path.expanduser("~/.var/app/" + APP + "/config/mozilla/firefox/*.default-release")
MENU = "mise-a-jour.json"
DEMANDE = "mise-a-jour-demandee"
API = "https://flathub.org/api/v2/appstream/" + APP
JOUR = 86400
# a newer major version left untested this long is offered anyway, with a
# warning: the tested one no longer gets security fixes
DELAI_MAJEURE = 21 * JOUR


def numero(version):
    """'161.0.1' -> (161, 0, 1)"""
    morceaux = []
    for m in str(version).split("."):
        chiffres = ""
        for c in m:
            if not c.isdigit():
                break
            chiffres += c
        morceaux.append(int(chiffres or 0))
    return tuple(morceaux)


def validee():
    v = {}
    try:
        for ligne in open(os.path.join(ICI, "firefox-valide")):
            if "=" in ligne and not ligne.startswith("#"):
                cle, valeur = ligne.strip().split("=", 1)
                v[cle] = valeur
    except OSError:
        pass
    return v


def installee():
    try:
        sortie = subprocess.run(["flatpak", "info", "--user", APP], capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.SubprocessError):
        return ""
    for ligne in sortie.splitlines():
        cle, _, valeur = ligne.partition(":")
        if cle.strip() == "Version":
            return valeur.strip()
    return ""


def derniere():
    """Latest version on Flathub, '' when it cannot be known."""
    try:
        requete = urllib.request.Request(API, headers={"User-Agent": "firefox-sailfish"})
        with urllib.request.urlopen(requete, timeout=20) as r:
            versions = [x.get("version", "") for x in json.load(r).get("releases", []) if x.get("type", "stable") == "stable"]
        return max(versions, key=numero) if versions else ""
    except (OSError, ValueError):
        return ""


def lire():
    try:
        with open(ETAT) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def ecrire(etat):
    os.makedirs(CONFIG, exist_ok=True)
    with open(ETAT + ".tmp", "w") as f:
        json.dump(etat, f)
    os.replace(ETAT + ".tmp", ETAT)


def masquer():
    try:
        subprocess.run(["flatpak", "mask", "--user", APP], capture_output=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        pass


def choisir(actuelle, valide, nouvelle, etat, maintenant):
    """What to offer: {} or {"version", "commit", "avertir"}.

    actuelle: installed version; valide: content of firefox-valide;
    nouvelle: latest version on Flathub ('' if unknown)."""
    majeure = max(int(valide.get("majeure") or 0), numero(actuelle)[0])
    if nouvelle and numero(nouvelle)[0] <= majeure:
        if numero(nouvelle) > numero(actuelle):
            return {"version": nouvelle, "commit": "", "avertir": False}
        return {}
    # Flathub's latest is a major version not tested yet (or is unknown)
    if valide.get("version") and valide.get("commit") and numero(valide["version"]) > numero(actuelle):
        return {"version": valide["version"], "commit": valide["commit"], "avertir": False}
    if nouvelle:
        vues = etat.setdefault("majeures_vues", {})
        vues.setdefault(str(numero(nouvelle)[0]), maintenant)
        if maintenant - min(vues.values()) >= DELAI_MAJEURE:
            return {"version": nouvelle, "commit": "", "avertir": True}
    return {}


def verifier(force=False):
    if os.path.exists(LIBRES):
        return
    etat = lire()
    maintenant = int(time.time())
    if not force and maintenant - etat.get("verifie", 0) < JOUR:
        return
    actuelle = installee()
    if not actuelle:
        return
    masquer()
    nouvelle = derniere()
    valide = validee()
    # first sightings of majors older than the installed one are forgotten
    etat["majeures_vues"] = {m: t for m, t in etat.get("majeures_vues", {}).items()
                             if int(m) > max(int(valide.get("majeure") or 0), numero(actuelle)[0])}
    etat["offre"] = choisir(actuelle, valide, nouvelle, etat, maintenant)
    etat["installee"] = actuelle
    if nouvelle:
        etat["verifie"] = maintenant
    ecrire(etat)


def offre(sans_delai=False):
    """The update to offer now, or {}. sans_delai: also one put off less than
    a day ago."""
    if os.path.exists(LIBRES):
        return {}
    etat = lire()
    o = etat.get("offre") or {}
    if not o.get("version"):
        return {}
    if not sans_delai and time.time() - etat.get("reportee", 0) < JOUR:
        return {}
    actuelle = installee()
    if not actuelle or numero(actuelle) >= numero(o["version"]):
        return {}
    return dict(o, installee=actuelle)


def publier(depart=False):
    """Writes the pending update where the main menu of Firefox reads it.
    depart: at the start of Firefox, a request left by a session that did not
    end normally is dropped."""
    import glob

    o = offre(sans_delai=True)
    for profil in glob.glob(PROFILS):
        chrome = os.path.join(profil, "chrome")
        try:
            os.makedirs(chrome, exist_ok=True)
            with open(os.path.join(chrome, MENU), "w") as f:
                json.dump({"version": o["version"]} if o else {}, f)
            if depart and os.path.exists(os.path.join(chrome, DEMANDE)):
                os.remove(os.path.join(chrome, DEMANDE))
        except OSError:
            pass


def demandee():
    """True when the menu entry was used; the request is taken."""
    import glob

    trouvee = False
    for demande in glob.glob(os.path.join(PROFILS, "chrome", DEMANDE)):
        trouvee = True
        try:
            os.remove(demande)
        except OSError:
            pass
    return trouvee


def reporter():
    etat = lire()
    etat["reportee"] = int(time.time())
    ecrire(etat)


def faite():
    etat = lire()
    etat.pop("offre", None)
    etat.pop("reportee", None)
    ecrire(etat)
    publier()


if __name__ == "__main__":
    action = sys.argv[1] if len(sys.argv) > 1 else ""
    if action == "verifier":
        verifier("--force" in sys.argv)
        publier()
    elif action == "publier":
        publier(depart=True)
    elif action == "demandee":
        sys.exit(0 if demandee() else 1)
    elif action == "proposition":
        o = offre(sans_delai="--maintenant" in sys.argv)
        if o:
            print(json.dumps(o))
        sys.exit(0 if o else 1)
    else:
        print(__doc__)
        sys.exit(2)
