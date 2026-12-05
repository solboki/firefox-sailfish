#!/usr/bin/env python3
"""Diagnostics: measures how many images per second Firefox really shows in
landscape mode, and which threads use the processor meanwhile.

Usage: mesure_cadence.py [seconds] [delay before starting]
The screen must be on and Firefox visible, in landscape, for the whole
measure: a hidden window draws about one image per second.

In landscape the relay copies every image into memory of its own
(rotation.py); those areas are readable through /proc, so their changes can be
counted from outside, without touching the running relay.
"""
import os
import subprocess
import sys
import time
import zlib

DUREE = float(sys.argv[1]) if len(sys.argv) > 1 else 10.0
DELAI = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
TIC = os.sysconf("SC_CLK_TCK")


def processus(motif):
    sortie = subprocess.run(["ps", "-o", "pid,args"], capture_output=True, text=True).stdout
    return [int(l.split()[0]) for l in sortie.splitlines() if motif in l and "mesure_cadence" not in l]


def temps_fils(pids):
    """(pid, thread name) -> processor time used so far, in seconds."""
    temps = {}
    for pid in pids:
        try:
            for fil in os.listdir("/proc/%d/task" % pid):
                champs = open("/proc/%d/task/%s/stat" % (pid, fil)).read().rsplit(")", 1)
                nom = champs[0].split("(", 1)[1]
                reste = champs[1].split()
                temps[(pid, fil, nom)] = (int(reste[11]) + int(reste[12])) / TIC
        except OSError:
            pass
    return temps


def main():
    relais = processus("firefox-sailfish/wl-relais")
    if not relais:
        sys.exit("relais de Firefox introuvable")
    time.sleep(DELAI)
    dossier = "/proc/%d/fd" % relais[0]
    zones = {}
    for f in os.listdir(dossier):
        try:
            if "wl-relais-paysage" in os.readlink(dossier + "/" + f):
                etat = os.stat(dossier + "/" + f)
                if etat.st_size >= 4_000_000:  # window-sized buffers only
                    zones[etat.st_ino] = (dossier + "/" + f, etat.st_size)
        except OSError:
            pass
    if not zones:
        sys.exit("aucune image en paysage : Firefox est-il en mode paysage ?")
    ouverts = [(os.open(f, os.O_RDONLY), t) for f, t in zones.values()]

    def empreinte(fd, taille):
        h = 0
        for k in range(1, 32):
            h = zlib.crc32(os.pread(fd, 128, (taille * k // 32) & ~3), h)
        return h

    firefox = processus("lib/firefox/firefox")
    avant = temps_fils(firefox + relais)
    dernier = [empreinte(fd, t) for fd, t in ouverts]
    debut = time.perf_counter()
    changements = []
    while time.perf_counter() - debut < DUREE:
        for i, (fd, t) in enumerate(ouverts):
            e = empreinte(fd, t)
            if e != dernier[i]:
                dernier[i] = e
                changements.append((time.perf_counter(), i))
        time.sleep(0.0005)
    apres = temps_fils(firefox + relais)

    # One image = a burst of changes in ONE buffer (the copy takes a few ms).
    images = []
    for t, i in changements:
        if not images or images[-1][1] != i or t - images[-1][2] > 0.007:
            images.append([t, i, t])
        else:
            images[-1][2] = t
    print("images par seconde : %.1f" % (len(images) / DUREE))
    ecarts = sorted((b[0] - a[0]) * 1000 for a, b in zip(images, images[1:]))
    if ecarts:
        n = len(ecarts)
        print("écart entre images : médian %.1f ms, 10 %% sous %.1f, 90 %% sous %.1f, max %.1f"
              % (ecarts[n // 2], ecarts[n // 10], ecarts[n * 9 // 10], ecarts[-1]))
        copies = sorted((x[2] - x[0]) * 1000 for x in images)
        print("copie tournée (relais) : %.1f ms en médiane" % copies[len(copies) // 2])
    print("processeur, en % d'un cœur, pendant la mesure :")
    usage = sorted(((apres[k] - avant.get(k, apres[k])) / DUREE * 100, k) for k in apres)
    for pourcent, (pid, _, nom) in reversed(usage[-12:]):
        if pourcent >= 1:
            print("  %5.1f %%  %s%s" % (pourcent, nom, "  (relais)" if pid in relais else ""))


if __name__ == "__main__":
    main()
