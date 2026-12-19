#!/usr/bin/env python3
"""Keeps Firefox's colours in step with the Sailfish ambience.

The colours are written at start by preparer_profil.py; this script writes
them again whenever the ambience changes while Firefox runs, and
profil/sailfish.js applies the new ones to the open windows.

Runs next to Firefox, started and stopped by the launcher.
"""
import os
import select
import signal
import subprocess
import sys

import preparer_profil


def main():
    guet = subprocess.Popen(["dconf", "watch", "/desktop/jolla/theme/"], stdout=subprocess.PIPE, bufsize=0)

    def fin(*_):
        guet.terminate()
        sys.exit(0)

    signal.signal(signal.SIGTERM, fin)
    signal.signal(signal.SIGINT, fin)
    parent = os.getppid()
    while guet.poll() is None:
        if not select.select([guet.stdout], [], [], 5)[0]:
            if os.getppid() != parent:
                break  # the launcher was killed without being able to stop us
            continue
        if not guet.stdout.readline():
            break
        # an ambience changes several keys in a row: wait until it is quiet
        while select.select([guet.stdout], [], [], 0.5)[0]:
            if not guet.stdout.readline():
                break
        try:
            preparer_profil.ecrire_ambiance()
        except Exception as e:
            print("[suivi-ambiance]", repr(e), file=sys.stderr, flush=True)
    guet.terminate()


if __name__ == "__main__":
    main()
