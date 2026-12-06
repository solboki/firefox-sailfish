"""Landscape mode for wl-relais: the client draws a landscape window, the
relay turns every image by 90 degrees before Lipstick sees it.

Lipstick never rotates a window (set_buffer_transform is only noted) and
Firefox cannot rotate its own interface. So, in landscape mode, the relay
tells the client its window is wide (configure with width and height
swapped), and for each committed buffer copies the pixels, rotated, into a
portrait buffer of the same byte size. Touch coordinates, popup positions and
window geometry are converted the other way.

No Wayland object is added: the file descriptor of each wl_shm pool is
replaced, on its way to Lipstick, by one of ours of the same size; a buffer
of w x h pixels at some offset in the client's pool becomes a buffer of
h x w pixels at the same offset in ours.

sens: 0 portrait, 1 landscape with the top of the image on the right edge of
the screen, 2 with the top on the left edge.
"""
import ctypes
import os
import struct
import subprocess
import threading
import time
import weakref

TOUT = 0x7FFFFFFF
UN = 65536  # 1.0 in pixman fixed point
SRC = 1  # PIXMAN_OP_SRC
FORMATS = {0: 0x20028888, 1: 0x20020888}  # wl_shm ARGB8888 / XRGB8888 -> pixman
# The client asks for landscape through its window title: invisible characters
# at its start (removed before Lipstick sees the title). See profil/sailfish.js
# and profil/paysage/fond.js.
MARQUE_PAYSAGE = "\u2063"  # the whole interface in landscape
MARQUE_VIDEO = "\u2062"  # a video fills the window: landscape, drawn smaller
MARQUE_LECTURE = "\u2064"  # ... and it is playing: the screen must stay on
MARQUES = MARQUE_PAYSAGE + MARQUE_VIDEO + MARQUE_LECTURE
# Full screen video: the client draws at REDUIT of the screen size and the
# relay enlarges every image. Firefox draws without hardware acceleration and
# cannot keep up with a full size landscape video. (Lipstick advertises
# wp_viewporter but does not enlarge a surface on set_destination.)
REDUIT = (2, 3)
FACTEUR = 4  # room kept in our pools: for (3/2) squared, or for a whole
# window when the client's is made narrower by the keyboard
ANGLES = {0: 0, 1: 90, 2: 270}  # our orientation -> the one told to the keyboard

_libc = ctypes.CDLL(None, use_errno=True)
_libc.mmap.restype = ctypes.c_void_p
_libc.mmap.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_long]
_libc.munmap.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
_pix = None


def pixman():
    global _pix
    if _pix is None:
        p = ctypes.CDLL("libpixman-1.so.0")
        p.pixman_image_create_bits.restype = ctypes.c_void_p
        p.pixman_image_create_bits.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int]
        p.pixman_image_set_transform.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        p.pixman_image_unref.argtypes = [ctypes.c_void_p]
        p.pixman_image_set_filter.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_int]
        p.pixman_image_set_repeat.argtypes = [ctypes.c_void_p, ctypes.c_int]
        p.pixman_image_composite32.argtypes = [ctypes.c_int] + [ctypes.c_void_p] * 3 + [ctypes.c_int32] * 8
        _pix = p
    return _pix


def disponible():
    try:
        pixman()
        return hasattr(os, "memfd_create")
    except OSError:
        return False


def projeter(fd, taille, ecriture):
    adresse = _libc.mmap(None, taille, 3 if ecriture else 1, 1, fd, 0)  # MAP_SHARED
    if adresse in (None, ctypes.c_void_p(-1).value):
        raise OSError(ctypes.get_errno(), "mmap")
    return adresse


class Reserve:
    """A wl_shm pool: the client's memory and ours, which Lipstick reads.
    facteur: ours is that many times larger, and a buffer at some offset in
    the client's pool sits at facteur times that offset in ours; this leaves
    room for the enlarged images of a full screen video."""

    def __init__(self, fd_client, taille, facteur):
        self.fd_client = fd_client
        self.fd = os.memfd_create("wl-relais-paysage")
        self.facteur = facteur
        self.taille = 0
        self.client = self.notre = None
        self.usages = 1  # the pool itself, plus one per buffer
        self.version = 0  # changes whenever the mappings move
        self.redimensionner(taille)

    def redimensionner(self, taille):
        self._liberer_projections()
        self.version += 1
        os.ftruncate(self.fd, taille * self.facteur)
        self.taille = taille
        self.client = projeter(self.fd_client, taille, False)
        self.notre = projeter(self.fd, taille * self.facteur, True)

    def _liberer_projections(self):
        if self.client:
            _libc.munmap(self.client, self.taille)
        if self.notre:
            _libc.munmap(self.notre, self.taille * self.facteur)
        self.client = self.notre = None

    def lacher(self):
        self.usages -= 1
        if self.usages <= 0:
            self._liberer_projections()
            for fd in (self.fd_client, self.fd):
                try:
                    os.close(fd)
                except OSError:
                    pass


class Tampon:
    """A wl_buffer: l x h pixels drawn by the client; Lipstick is given
    dl x dh pixels. The client's image, turned if sens, covers el x eh of
    them (enlarged if that is more than the turned size), from column ox on:
    the columns before it are those the keyboard hides."""

    def __init__(self, reserve, decalage, l, h, pas, forme, sens, dl, dh, el=None, eh=None, ox=0):
        self.reserve = reserve
        self.decalage, self.l, self.h, self.pas, self.forme = decalage, l, h, pas, forme
        self.sens = sens  # orientation the buffer was announced to Lipstick with
        self.dl, self.dh = dl, dh
        self.el, self.eh = (el, eh) if el else ((h, l) if sens else (l, h))
        self.ox = ox
        self.agrandi = bool(sens) and (self.el, self.eh) != (h, l)
        self.images = None  # pixman images, tied to the pool's current mappings
        self.base = None
        self.petit = None  # turned image before enlargement

    def copier(self):
        r = self.reserve
        sortie = self.decalage * r.facteur
        if (
            r.client is None
            or r.notre is None
            or self.decalage + self.pas * self.h > r.taille
            or sortie + self.dl * self.dh * 4 > r.taille * r.facteur
        ):
            return
        if not self.sens:
            ctypes.memmove(r.notre + sortie, r.client + self.decalage, self.pas * self.h)
            return
        p = pixman()
        if self.images is None or self.base != r.version:
            self.liberer_images()
            src = p.pixman_image_create_bits(self.forme, self.l, self.h, r.client + self.decalage, self.pas)
            dst = p.pixman_image_create_bits(self.forme, self.dl, self.dh, r.notre + sortie, self.dl * 4)
            m = (ctypes.c_int32 * 9)()
            if self.sens == 1:
                m[:] = [0, UN, 0, -UN, 0, self.h * UN, 0, 0, UN]
            else:
                m[:] = [0, -UN, self.l * UN, UN, 0, 0, 0, 0, UN]
            p.pixman_image_set_transform(src, m)
            petit = None
            if self.agrandi:
                # Two passes, each one on a fast path of pixman: turn, then
                # enlarge (both at once is five times slower).
                self.petit = ctypes.create_string_buffer(self.h * self.l * 4)
                petit = p.pixman_image_create_bits(self.forme, self.h, self.l, ctypes.addressof(self.petit), self.h * 4)
                e = (ctypes.c_int32 * 9)()
                e[:] = [self.h * UN // self.el, 0, 0, 0, self.l * UN // self.eh, 0, 0, 0, UN]
                p.pixman_image_set_transform(petit, e)
                p.pixman_image_set_filter(petit, 2, None, 0)  # bilinear
                p.pixman_image_set_repeat(petit, 2)  # pad: no dark line on the edges
            self.images, self.base = (src, dst, petit), r.version
        src, dst, petit = self.images
        if petit:
            p.pixman_image_composite32(SRC, src, None, petit, 0, 0, 0, 0, 0, 0, self.h, self.l)
            p.pixman_image_composite32(SRC, petit, None, dst, 0, 0, 0, 0, self.ox, 0, self.el, self.eh)
        else:
            p.pixman_image_composite32(SRC, src, None, dst, 0, 0, 0, 0, self.ox, 0, self.h, self.l)

    def liberer_images(self):
        if self.images:
            for image in self.images:
                if image:
                    pixman().pixman_image_unref(image)
        self.images = None


class Eveil:
    """Keeps the screen on while asked to (mce forgets a request after a minute)."""

    def __init__(self, journal):
        self.journal = journal
        self.voulu = False
        self.reveil = threading.Event()
        self.fil = None

    def regler(self, voulu):
        if voulu == self.voulu:
            return
        self.voulu = voulu
        if self.fil is None:
            self.fil = threading.Thread(target=self._tourner, daemon=True)
            self.fil.start()
        self.reveil.set()

    def _tourner(self):
        try:
            import dbus

            mce = dbus.Interface(
                dbus.SystemBus(private=True).get_object("com.nokia.mce", "/com/nokia/mce/request"),
                "com.nokia.mce.request",
            )
        except Exception as e:
            self.journal("écran : mce injoignable :", repr(e))
            return
        actif = False
        while True:
            self.reveil.wait(None if not self.voulu else 30)
            self.reveil.clear()
            try:
                if self.voulu:
                    mce.req_display_blanking_pause()
                elif actif:
                    mce.req_display_cancel_blanking_pause()
                if actif != self.voulu:
                    self.journal("écran maintenu allumé :", self.voulu)
                actif = self.voulu
            except Exception as e:
                self.journal("écran : demande refusée :", repr(e))


class Capteur:
    """Follows the orientation sensor (Sailfish's sensor service) while one
    of our windows is the active one, and turns them as the phone is held.
    Nothing is done while Sailfish's orientation lock is set
    (Settings > Display), or with WL_RELAIS_CAPTEUR=0."""

    # readings of the sensor service -> our orientation; the others (face
    # up, face down, upside down) change nothing
    SENS = {4: 0, 1: 2, 2: 1}  # bottom down, left side up, right side up

    def __init__(self, journal):
        self.journal = journal
        self.rotations = weakref.WeakSet()
        self.fil = None
        self.permis, self.vu = True, 0.0

    def suivre(self, rotation):
        self.rotations.add(rotation)
        if self.fil is None and os.environ.get("WL_RELAIS_CAPTEUR", "1") != "0":
            self.fil = threading.Thread(target=self._tourner, daemon=True)
            self.fil.start()

    def _permis(self):
        if time.monotonic() - self.vu > 5:
            self.vu = time.monotonic()
            try:
                v = subprocess.run(
                    ["dconf", "read", "/lipstick/orientationLock"], capture_output=True, text=True, timeout=3
                ).stdout.strip().strip("'")
                self.permis = v in ("", "dynamic")
            except Exception:
                self.permis = True
        return self.permis

    def _tourner(self):
        try:
            import dbus

            bus = dbus.SystemBus(private=True)
            service = dbus.Interface(bus.get_object("com.nokia.SensorService", "/SensorManager"), "local.SensorManager")
            service.loadPlugin("orientationsensor")
            session = dbus.Int32(service.requestSensor("orientationsensor", dbus.Int64(os.getpid())))
            objet = bus.get_object("com.nokia.SensorService", "/SensorManager/orientationsensor")
            capteur = dbus.Interface(objet, "local.OrientationSensor")
            proprietes = dbus.Interface(objet, "org.freedesktop.DBus.Properties")
        except Exception as e:
            self.journal("capteur d'orientation injoignable :", repr(e))
            return
        en_marche = False
        dernier, compte = None, 0
        while True:
            try:
                actifs = [r for r in list(self.rotations) if r.active]
                permis = self._permis()
                if not actifs or not permis:
                    if en_marche:
                        capteur.stop(session)
                        en_marche = False
                        dernier, compte = None, 0
                    if not permis:
                        for rot in actifs:
                            rot.orienter(0)
                    time.sleep(1)
                    continue
                if not en_marche:
                    capteur.start(session)
                    en_marche = True
                sens = self.SENS.get(int(proprietes.Get("local.OrientationSensor", "orientation")[1]))
                if sens is not None:
                    dernier, compte = sens, (compte + 1 if sens == dernier else 1)
                    if compte >= 2:  # the same twice: not a passing movement
                        for rot in actifs:
                            rot.orienter(sens)
                time.sleep(0.4)
            except Exception as e:
                self.journal("capteur d'orientation :", repr(e))
                time.sleep(5)


CAPTEUR = None


class Rotation:
    def __init__(self, session, journal):
        self.session = session
        self.journal = journal
        self.verrou = threading.Lock()
        self.sens = 0
        self.reduit = False  # the client is asked for a smaller window (full screen video)
        self.marque_paysage = self.marque_video = False  # what the window title asks for
        self.capteur = 0  # how the phone is held, by the sensor: 0 portrait, 1 or 2 landscape
        self.cote = 1  # the landscape side used last
        self.epais = 0  # landscape: thickness of the keyboard, at the bottom of the client's window
        self.zone_ouverte = False  # the keyboard is shown
        self.plein = None  # (w, h) of the window in portrait, keyboard closed
        self.decals = {}  # wl_surface id -> column where its image starts in the buffer given to Lipstick
        self.lecture = False  # a full screen video is playing
        self.eveil = Eveil(journal)
        self.shms = set()
        self.reserves = {}  # wl_shm_pool id -> Reserve
        self.tampons = {}  # wl_buffer id -> Tampon
        self.attaches = {}  # wl_surface id -> wl_buffer id attached, not yet committed
        self.tailles = {}  # wl_surface id -> (w, h, sens) of its last committed buffer
        self.etats = {}  # wl_surface id -> (w, h, sens, reduced) of that buffer
        self.dests = {}  # wl_surface id -> (w, h) of the viewport destination we asked for
        self.viewports = {}  # wp_viewport id -> wl_surface id
        self.places = {}  # child wl_surface id -> (wl_subsurface id, parent surface, x, y), client coordinates
        self.reel = {}  # xdg_toplevel id -> (w, h, states) as Lipstick sent it
        self.faux_accuses = set()  # serials of the configure events we made up
        self.doigts = {}  # (wl_touch id, touch point) -> surface
        self.active = False  # the window is the one in front
        self.derniers = {}  # wl_surface id -> last buffer shown, for diagnostics
        self.copies, self.duree = 0, 0.0  # statistics for the journal
        self.rang = 0  # file descriptors of the current batch already used

    # --- conversions ----------------------------------------------------
    def _taille(self, surface):
        return self.tailles.get(surface) or (0, 0, 0)

    def _rapport(self, surface):
        """How much larger than drawn Lipstick sees the surface (x, y factors)."""
        dest = self.dests.get(surface)
        l, h, sens = self._taille(surface)
        if not dest or not l or not h:
            return 1.0, 1.0
        return (dest[0] / h, dest[1] / l) if sens else (dest[0] / l, dest[1] / h)

    def _agrandi(self, l, h):
        """Size given to Lipstick for an l x h landscape image of a full
        screen video: turned, enlarged, and exactly the window when close."""
        n, d = REDUIT
        dl, dh = (h * d + n // 2) // n, (l * d + n // 2) // n
        if self.plein and abs(self.plein[0] - dl) <= 2 and abs(self.plein[1] - dh) <= 2:
            return self.plein
        return dl, dh

    def _pour_client(self, l, h):
        """Window size announced to the client, from the one Lipstick gives."""
        if not self.sens:
            # (told that the keyboard is turned, Lipstick gives landscape sizes)
            return self.plein if l > h and self.plein else (l, h)
        # In landscape Lipstick's sizes are of no use: with the keyboard open
        # it shortens the long side of the window. We do it ourselves.
        pl, ph = self.plein or (min(l, h), max(l, h))
        if self.reduit:
            return ph * REDUIT[0] // REDUIT[1], pl * REDUIT[0] // REDUIT[1]
        return ph, max(pl - self.epais, pl // 4)

    def _cache(self, l, h):
        """Is an l x h image the client's window, narrowed by the keyboard?"""
        return bool(self.sens and self.epais and not self.reduit and self.plein and (l, h) == self._pour_client(0, 0))

    def clavier(self, x, y, l, h):
        """The keyboard's area on the screen changed (portrait coordinates)."""
        with self.verrou:
            self.zone_ouverte = l > 0 and h > 0
            epais = l if self.sens and h > l > 0 else 0
            if epais == self.epais:
                return
            self.epais = epais
        self.journal("paysage : clavier épais de", epais)
        self._reconfigurer()

    def rect_vers_portrait(self, x, y, l, h, pl, ph, sens):
        """Rectangle (x, y, l, h) inside a pl x ph landscape area -> portrait."""
        if sens == 1:
            return ph - y - h, x, h, l
        if sens == 2:
            return y, pl - x - l, h, l
        return x, y, l, h

    def position(self, sous_surface, enfant, parent, x, y):
        """Position of a subsurface, as Lipstick must be told."""
        with self.verrou:
            self.places[enfant] = (sous_surface, parent, x, y)
            px, py = self._position(enfant)
            self.journal("paysage : sous-surface", enfant, "en", (x, y), "->", (px, py), "tailles", self._taille(enfant), self._taille(parent))
            return px, py

    def oublier(self, enfant):
        with self.verrou:
            self.places.pop(enfant, None)

    def _position(self, enfant):
        _, parent, x, y = self.places[enfant]
        l, h, sens = self._taille(enfant)
        pl, ph, psens = self._taille(parent)
        if not psens:
            return x, y
        px, py = self.rect_vers_portrait(x, y, l, h, pl, ph, psens)[:2]
        rx, ry = self._rapport(parent)
        return round(px * rx) + self.decals.get(parent, 0), round(py * ry)

    # --- client -> Lipstick ----------------------------------------------
    def requete(self, msg, fds):
        """Adapts a request in place. Returns (drop, before): whether the
        request must not reach Lipstick, and bytes to send just before it."""
        s = self.session
        oid, op, taille = struct.unpack_from("<IHH", msg, 0)
        if oid in s.xdg_fenetres and op == 2:  # set_title
            n = struct.unpack_from("<I", msg, 8)[0]
            titre = bytes(msg[12 : 12 + n - 1]).decode(errors="replace")
            nu = titre.lstrip(MARQUES)
            marques = titre[: len(titre) - len(nu)]
            self.lecture = MARQUE_LECTURE in marques
            self.marque_video = MARQUE_VIDEO in marques
            self.marque_paysage = MARQUE_PAYSAGE in marques
            self._appliquer()
            self._regler_eveil()
            if nu == titre:
                return False, b""
            texte = nu.encode() + b"\0"
            corps = struct.pack("<I", len(texte)) + texte + b"\0" * (-len(texte) % 4)
            return True, struct.pack("<IHH", oid, 2, 8 + len(corps)) + corps
        with self.verrou:
            if oid in s.registres and op == 0:  # wl_registry.bind
                lg = struct.unpack_from("<I", msg, 12)[0]
                if bytes(msg[16 : 16 + lg - 1]) == b"wl_shm":
                    self.shms.add(struct.unpack_from("<I", msg, taille - 4)[0])
            elif oid in self.shms and op == 0:  # create_pool(new_id, fd, size)
                nid, octets = struct.unpack_from("<Ii", msg, 8)
                i, self.rang = self.rang, self.rang + 1
                # Only while in landscape: clients make a pool for each buffer,
                # so portrait images keep going straight to Lipstick, uncopied.
                if self.sens and i < len(fds):
                    try:
                        reserve = Reserve(os.dup(fds[i]), octets, FACTEUR)
                    except OSError as e:
                        self.journal("paysage : réserve non doublée :", e)
                    else:
                        os.close(fds[i])
                        fds[i] = os.dup(reserve.fd)
                        self.reserves[nid] = reserve
                        struct.pack_into("<i", msg, 12, octets * reserve.facteur)
                if nid not in self.reserves:
                    s.reserves_directes.add(nid)
            elif oid in s.reserves_directes and op == 0 and self.sens:
                self.journal("paysage : tampon créé dans une réserve d'avant la bascule, non tourné")
            elif oid in self.reserves:
                reserve = self.reserves[oid]
                if op == 0:  # create_buffer(new_id, offset, width, height, stride, format)
                    nid, decalage, l, h, pas, forme = struct.unpack_from("<IiiiiI", msg, 8)
                    sens = self.sens if forme in FORMATS and pas == l * 4 else 0
                    dl, dh = (h, l) if sens else (l, h)
                    el = eh = None
                    ox = 0
                    if sens and self.reduit and reserve.facteur >= FACTEUR:
                        dl, dh = el, eh = self._agrandi(l, h)
                    elif sens and reserve.facteur >= FACTEUR and self._cache(l, h):
                        # Lipstick keeps a whole window; the keyboard covers
                        # the columns our image leaves empty
                        dl, dh = self.plein
                        ox = self.epais if sens == 1 else 0
                    self.tampons[nid] = Tampon(reserve, decalage, l, h, pas, FORMATS.get(forme, 0), sens, dl, dh, el, eh, ox)
                    reserve.usages += 1
                    struct.pack_into("<i", msg, 12, decalage * reserve.facteur)
                    if sens:
                        struct.pack_into("<iii", msg, 16, dl, dh, dl * 4)
                elif op == 1:  # destroy
                    del self.reserves[oid]
                    reserve.lacher()
                elif op == 2:  # resize
                    try:
                        reserve.redimensionner(struct.unpack_from("<i", msg, 8)[0])
                    except OSError as e:
                        self.journal("paysage : réserve non agrandie :", e)
                    struct.pack_into("<i", msg, 8, reserve.taille * reserve.facteur)
            elif oid in self.tampons and op == 0:  # wl_buffer.destroy
                tampon = self.tampons.pop(oid)
                tampon.liberer_images()
                tampon.reserve.lacher()
            elif oid in s.surfaces:
                if op == 1:  # attach(buffer, x, y)
                    self.attaches[oid] = struct.unpack_from("<I", msg, 8)[0]
                elif op == 2 and self._taille(s.aplaties.get(oid, oid))[2]:  # damage, in landscape coordinates
                    struct.pack_into("<iiii", msg, 8, 0, 0, TOUT, TOUT)
                elif op == 6:  # commit
                    return False, self._valider(oid)
                elif op == 0:
                    for d in (self.attaches, self.tailles, self.places, self.derniers, self.etats, self.dests, self.decals):
                        d.pop(oid, None)
            elif oid in s.sous_surfaces and op == 1:  # wl_subsurface.set_position(x, y)
                # (popups, which the relay presents as subsurfaces, come through position())
                enfant = s.sous_surfaces[oid]
                x, y = struct.unpack_from("<ii", msg, 8)
                if enfant in s.parents:
                    parent = s.parents[enfant][0]
                    s.parents[enfant][1:] = [x, y]  # what the session keeps: client coordinates
                    self.places[enfant] = (oid, parent, x, y)
                    px, py = self._position(enfant)
                    self.journal("paysage : sous-surface", enfant, "en", (x, y), "->", (px, py))
                    return True, struct.pack("<IHHii", oid, 1, 16, px, py)
            elif oid in s.viewporters and op == 1:  # get_viewport(new_id, surface)
                self.viewports[struct.unpack_from("<I", msg, 8)[0]] = struct.unpack_from("<I", msg, 12)[0]
            elif oid in self.viewports:
                if op == 0:
                    del self.viewports[oid]
                elif op == 2 and self.sens:  # set_destination(width, height)
                    l, h = struct.unpack_from("<ii", msg, 8)
                    if l > 0 and h > 0:
                        # the client gives the size it draws at: what Lipstick
                        # must hear is the size of the image it is given
                        dest = self._agrandi(l, h) if self.reduit else (h, l)
                        if self._cache(l, h):
                            dest = self.plein
                        struct.pack_into("<ii", msg, 8, *dest)
            elif oid in s.regions and op in (1, 2) and self.sens:
                # Regions are written for a landscape surface: "everything"
                # replaces the rectangles added, nothing is subtracted.
                struct.pack_into("<iiii", msg, 8, 0, 0, TOUT if op == 1 else 0, TOUT if op == 1 else 0)
            elif oid in s.xdg_surfaces:
                if op == 3:  # set_window_geometry(x, y, width, height)
                    x, y, l, h = struct.unpack_from("<iiii", msg, 8)
                    pl, ph, sens = self._taille(s.surface_de_xdg.get(oid))
                    if sens != self.sens:  # the buffer of the new orientation is still to come
                        pl, ph, sens = l + 2 * x, h + 2 * y, self.sens
                    if sens:
                        r = self.rect_vers_portrait(x, y, l, h, pl, ph, sens)
                        if self.reduit:
                            n, d = REDUIT
                            r = [(v * d + n // 2) // n for v in r]
                        elif self._cache(l + 2 * x, h + 2 * y):
                            r = (0, 0) + self.plein
                        struct.pack_into("<iiii", msg, 8, *r)
                elif op == 4 and struct.unpack_from("<I", msg, 8)[0] in self.faux_accuses:  # ack_configure
                    self.faux_accuses.discard(struct.unpack_from("<I", msg, 8)[0])
                    return True, b""
            elif oid in s.xdg_fenetres and op in (7, 8) and self.sens:  # set_max_size / set_min_size
                l, h = struct.unpack_from("<ii", msg, 8)
                struct.pack_into("<ii", msg, 8, h, l)
        return False, b""

    def _valider(self, surface):
        s = self.session
        tid = self.attaches.pop(surface, None)
        tampon = self.tampons.get(tid) if tid else None
        if surface in s.parents_aplatis:
            return b""  # drawing the relay discards anyway
        if tampon is None:
            if tid:  # a buffer Lipstick reads directly: the surface is back to portrait
                for cle in (surface, s.aplaties.get(surface, surface)):
                    for d in (self.tailles, self.etats, self.dests, self.derniers, self.decals):
                        d.pop(cle, None)
            return b""
        debut = time.perf_counter()
        tampon.copier()
        self.duree += time.perf_counter() - debut
        self.copies += 1
        if self.copies % 200 == 0:
            self.journal("paysage : copie d'image en %.1f ms en moyenne" % (self.duree / 200 * 1000))
            self.duree = 0.0
        cible = s.aplaties.get(surface, surface)
        self.derniers[cible] = tampon
        taille = (tampon.l, tampon.h, tampon.sens)
        etat = taille + (tampon.dl, tampon.dh, tampon.ox)
        avant = b""
        if self.etats.get(cible) != etat:
            self.etats[cible] = etat
            self.tailles[cible] = self.tailles[surface] = taille
            self.decals[cible] = self.decals[surface] = tampon.ox
            if tampon.agrandi:
                self.dests[cible] = self.dests[surface] = (tampon.el, tampon.eh)
            else:
                self.dests.pop(cible, None)
                self.dests.pop(surface, None)
            # subsurfaces placed before the sizes were known
            for enfant, (sid, parent, x, y) in list(self.places.items()):
                if cible not in (enfant, parent):
                    continue
                if sid not in s.popups and sid not in s.sous_surfaces:
                    del self.places[enfant]
                    continue
                avant += struct.pack("<IHHii", sid, 1, 16, *self._position(enfant))
                if cible == enfant:  # a position takes effect when the parent is committed
                    avant += struct.pack("<IHH", s.aplaties.get(parent, parent), 6, 8)
        return avant

    # --- Lipstick -> client ----------------------------------------------
    def evenement(self, msg):
        s = self.session
        oid, op, taille = struct.unpack_from("<IHH", msg, 0)
        with self.verrou:
            if oid in s.xdg_fenetres and op == 0:  # configure(width, height, states)
                l, h, n = struct.unpack_from("<iiI", msg, 8)
                self.reel[oid] = (l, h, bytes(msg[20 : 20 + n]))
                # (a much shorter window is one the keyboard shortened)
                if not self.sens and not self.zone_ouverte and 0 < l <= h:
                    if not self.plein or l != self.plein[0] or h >= self.plein[1] * 0.9:
                        self.plein = (l, h)
                if l > 0 and h > 0:
                    struct.pack_into("<ii", msg, 8, *self._pour_client(l, h))
                global CAPTEUR
                if CAPTEUR is None:
                    CAPTEUR = Capteur(self.journal)
                CAPTEUR.suivre(self)
                actif = 4 in struct.unpack_from("<%dI" % (n // 4), msg, 20)
                if actif != self.active:
                    self.active = actif
                    self._regler_eveil()
            elif oid in s.tactiles and op in (0, 2):
                if op == 0:  # down(serial, time, surface, id, x, y)
                    surface, doigt, x, y = struct.unpack_from("<Iiii", msg, 16)
                    self.doigts[(oid, doigt)] = surface
                    pos = 24
                else:  # motion(time, id, x, y)
                    doigt, x, y = struct.unpack_from("<iii", msg, 12)
                    surface = self.doigts.get((oid, doigt))
                    pos = 16
                l, h, sens = self._taille(surface)
                rx, ry = self._rapport(surface)
                x -= self.decals.get(surface, 0) * 256
                x, y = round(x / rx), round(y / ry)
                if not sens and (rx, ry) != (1.0, 1.0):
                    struct.pack_into("<ii", msg, pos, x, y)
                if sens == 1:
                    struct.pack_into("<ii", msg, pos, y, h * 256 - x)
                elif sens == 2:
                    struct.pack_into("<ii", msg, pos, l * 256 - y, x)
            elif oid == 1 and op == 1:  # wl_display.delete_id
                i = struct.unpack_from("<I", msg, 8)[0]
                self.shms.discard(i)
                self.viewports.pop(i, None)
                s.reserves_directes.discard(i)
        return msg

    # --- switching ---------------------------------------------------------
    def _regler_eveil(self):
        self.eveil.regler(self.lecture and self.active)

    def orienter(self, sens):
        """The sensor tells how the phone is held."""
        if sens != self.capteur:
            self.journal("paysage : capteur", sens)
            self.capteur = sens
            self._appliquer()

    def _appliquer(self):
        """Landscape when the title asks for it (button, full screen video),
        on the side the phone is held; otherwise as the phone is held."""
        if self.capteur:
            self.cote = self.capteur
        force = self.marque_video or self.marque_paysage
        self.changer(self.cote if force else self.capteur, self.marque_video)

    def changer(self, sens, reduit=False):
        """Asks the client for a window in the other orientation or size."""
        s = self.session
        reduit = bool(sens) and reduit
        with self.verrou:
            if (sens, reduit) == (self.sens, self.reduit):
                return
            tourne = sens != self.sens
            if tourne:
                self.epais = 0  # the keyboard tells its new place once turned
            self.sens, self.reduit = sens, reduit
            fenetre = bool(self.reel)
        self.journal("paysage : sens", sens, "réduit" if reduit else "")
        if tourne and fenetre:
            s.clavier_oriente(ANGLES.get(sens, 0))
        self._reconfigurer()

    def _reconfigurer(self):
        """Sends the client the size its window must have now."""
        s = self.session
        with self.verrou:
            messages = b""
            confs = {}
            for fenetre, (l, h, etats) in self.reel.items():
                xs = s.xdg_de_fenetre.get(fenetre)
                if not xs or fenetre not in s.xdg_fenetres or l <= 0 or h <= 0:
                    continue
                l, h = self._pour_client(l, h)
                s.derniere_serie += 1
                self.faux_accuses.add(s.derniere_serie)
                messages += struct.pack("<IHHiiI", fenetre, 0, 20 + len(etats), l, h, len(etats)) + etats
                messages += struct.pack("<IHHI", xs, 0, 12, s.derniere_serie)
                confs[fenetre] = (l, h, etats)
        with s.verrou:
            s.conf_reelle.update(confs)
        if messages:
            s.vers_client(messages)

    def photographier(self, chemin):
        """Diagnostics: writes what Lipstick was last given for each surface
        as PNG files (<chemin> for the largest, <chemin>.<surface>.png for
        the others)."""
        import zlib

        with self.verrou:
            images = []
            for surface, t in self.derniers.items():
                if t.reserve.notre:
                    l, h = t.dl, t.dh
                    adresse = t.reserve.notre + t.decalage * t.reserve.facteur
                    images.append((l * h, surface, l, h, ctypes.string_at(adresse, l * h * 4)))
        images.sort(reverse=True)

        def bloc(nom, donnees):
            return struct.pack(">I", len(donnees)) + nom + donnees + struct.pack(">I", zlib.crc32(nom + donnees))

        for rang, (_, surface, l, h, brut) in enumerate(images):
            rvb = bytearray(l * h * 3)
            rvb[0::3], rvb[1::3], rvb[2::3] = brut[2::4], brut[1::4], brut[0::4]
            lignes = b"".join(b"\0" + rvb[y * l * 3 : (y + 1) * l * 3] for y in range(h))
            nom = chemin if rang == 0 else "%s.%d.png" % (chemin, surface)
            with open(nom, "wb") as f:
                f.write(b"\x89PNG\r\n\x1a\n" + bloc(b"IHDR", struct.pack(">IIBBBBB", l, h, 8, 2, 0, 0, 0)))
                f.write(bloc(b"IDAT", zlib.compress(lignes, 1)) + bloc(b"IEND", b""))
            self.journal("paysage : surface", surface, "écrite dans", nom, l, "x", h)
        return bool(images)
