#!/usr/bin/env python3
"""Makes Firefox's audio streams follow the Sailfish media volume.

Firefox labels its PulseAudio streams with its own stream-restore id
("cubeb-output-v1:..."), so the Sailfish media volume, stored under
"sink-input-by-media-role:x-maemo", never reaches them: they stay at 100 %
and the volume keys seem dead. This script copies the media volume onto
those streams, when they appear and whenever the media volume changes.

Runs next to Firefox, started and stopped by the launcher.
"""
import sys

import dbus
import dbus.mainloop.glib
from gi.repository import GLib

PROPS = "org.freedesktop.DBus.Properties"
COEUR = "org.PulseAudio.Core1"
FLUX = "org.PulseAudio.Core1.Stream"
ENTREE = "org.PulseAudio.Ext.StreamRestore1.RestoreEntry"
RESTAURATION = "org.PulseAudio.Ext.StreamRestore1"
ROLE_MEDIA = "sink-input-by-media-role:x-maemo"
PREFIXE_FIREFOX = "cubeb-output-v1:"


def journal(*a):
    print("[suivi-volume]", *a, file=sys.stderr, flush=True)


class Suivi:
    def __init__(self):
        session = dbus.SessionBus()
        adresse = session.get_object("org.PulseAudio1", "/org/pulseaudio/server_lookup1").Get(
            "org.PulseAudio.ServerLookup1", "Address", dbus_interface=PROPS
        )
        self.conn = dbus.connection.Connection(str(adresse))
        self.coeur = self.conn.get_object(object_path="/org/pulseaudio/core1")
        self.entree = self._entree_media()
        if self.entree is None:
            raise RuntimeError("volume des médias introuvable")
        # PulseAudio only emits the signals a client has asked for.
        for signal in (COEUR + ".NewPlaybackStream", ENTREE + ".VolumeUpdated"):
            self.coeur.ListenForSignal(signal, dbus.Array([], signature="o"), dbus_interface=COEUR)
        self.conn.add_signal_receiver(self.nouveau_flux, "NewPlaybackStream", COEUR)
        self.conn.add_signal_receiver(
            self.volume_change, "VolumeUpdated", ENTREE, path=self.entree.object_path
        )
        self.appliquer_partout()

    def _entree_media(self):
        restauration = self.conn.get_object(object_path="/org/pulseaudio/stream_restore1")
        for chemin in restauration.Get(RESTAURATION, "Entries", dbus_interface=PROPS):
            entree = self.conn.get_object(object_path=chemin)
            if str(entree.Get(ENTREE, "Name", dbus_interface=PROPS)) == ROLE_MEDIA:
                return entree
        return None

    def volume_media(self):
        volumes = self.entree.Get(ENTREE, "Volume", dbus_interface=PROPS)
        return int(volumes[0][1]) if volumes else None

    def appliquer(self, chemin, volume):
        try:
            flux = self.conn.get_object(object_path=chemin)
            proprietes = flux.Get(FLUX, "PropertyList", dbus_interface=PROPS)
            ident = bytes(proprietes.get("module-stream-restore.id", b"")).rstrip(b"\0").decode(errors="replace")
            if not ident.startswith(PREFIXE_FIREFOX):
                return
            canaux = len(flux.Get(FLUX, "Channels", dbus_interface=PROPS))
            flux.Set(
                FLUX, "Volume", dbus.Array([dbus.UInt32(volume)] * canaux, signature="u"), dbus_interface=PROPS
            )
            journal("volume", volume, "appliqué à", chemin)
        except dbus.DBusException as e:  # the stream may already be gone
            journal("flux", chemin, ":", e.get_dbus_name())

    def appliquer_partout(self):
        volume = self.volume_media()
        if volume is None:
            return
        for chemin in self.coeur.Get(COEUR, "PlaybackStreams", dbus_interface=PROPS):
            self.appliquer(chemin, volume)

    def nouveau_flux(self, chemin):
        volume = self.volume_media()
        if volume is not None:
            self.appliquer(chemin, volume)

    def volume_change(self, *_):
        self.appliquer_partout()


def main():
    dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
    try:
        suivi = Suivi()  # noqa: F841 (keeps the signal receivers alive)
    except Exception as e:
        journal("abandon :", repr(e))
        return 1
    GLib.MainLoop().run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
