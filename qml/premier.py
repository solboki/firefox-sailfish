"""Screen of the RPM package (firefox-sailfish.qml). At the first start it
runs preparer.sh and lanceur.sh; when the launcher has an update of Firefox
to offer (mise_a_jour.py), it runs mettre_a_jour.sh once the user agrees.
The output of the scripts is reported to the screen."""
import json
import os
import subprocess
import sys
import threading

import pyotherside

ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ICI)
LANCEURS = 'sh "$0/lanceur.sh" /usr/bin/firefox-sailfish /usr/bin/firefox-sailfish-lien'


def offre():
    """The update to offer ({} at the first start): set by the launcher."""
    try:
        return json.loads(os.environ.get("FIREFOX_SAILFISH_OFFRE") or "{}")
    except ValueError:
        return {}


def _executer(commande, *arguments, apres=None):
    def travail():
        try:
            p = subprocess.Popen(["sh", "-c", commande, ICI] + list(arguments), stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, universal_newlines=True, errors="replace")
            for ligne in p.stdout:
                ligne = ligne.strip()
                if ligne:
                    pyotherside.send("ligne", ligne)
            code = p.wait()
            if code == 0 and apres:
                apres()
        except Exception as e:
            pyotherside.send("ligne", str(e))
            code = 1
        pyotherside.send("fin", code)
    threading.Thread(target=travail, daemon=True).start()


def lancer():
    # Firefox and the drivers, then the launchers again: they get Firefox's icon
    _executer('sh "$0/preparer.sh" && ' + LANCEURS)


def mettre_a_jour(commit):
    import mise_a_jour
    _executer('sh "$0/mettre_a_jour.sh" "$1" && ' + LANCEURS, commit or "", apres=mise_a_jour.faite)


def reporter():
    import mise_a_jour
    mise_a_jour.reporter()
