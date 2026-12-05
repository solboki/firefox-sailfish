#!/usr/bin/env python3
"""Mini-client Marionette (diagnostic) : capture d'écran et exécution de JS
dans le contexte chrome de Firefox lancé avec --marionette."""
import base64, json, socket, sys


class Marionette:
    def __init__(self, port=2828):
        self.s = socket.create_connection(("127.0.0.1", port), timeout=60)
        self.n = 0
        self._lire()
        self.cmd("WebDriver:NewSession", {"capabilities": {}})

    def _lire(self):
        tete = b""
        while not tete.endswith(b":"):
            tete += self.s.recv(1)
        reste = int(tete[:-1])
        data = b""
        while len(data) < reste:
            data += self.s.recv(reste - len(data))
        return json.loads(data)

    def cmd(self, nom, params=None):
        self.n += 1
        m = json.dumps([0, self.n, nom, params or {}])
        self.s.sendall(("%d:%s" % (len(m), m)).encode())
        _, _, err, res = self._lire()
        if err:
            raise RuntimeError(err)
        return res

    def chrome(self):
        self.cmd("Marionette:SetContext", {"value": "chrome"})

    def js(self, script, args=()):
        return self.cmd("WebDriver:ExecuteScript", {"script": script, "args": list(args)})["value"]

    def capture(self, chemin):
        r = self.cmd("WebDriver:TakeScreenshot", {"full": True})
        open(chemin, "wb").write(base64.b64decode(r["value"]))

    def fin(self):
        try:
            self.cmd("WebDriver:DeleteSession")
        except Exception:
            pass


if __name__ == "__main__":
    m = Marionette()
    if sys.argv[1] != "jsc":
        m.chrome()
    if sys.argv[1] == "capture":
        m.capture(sys.argv[2])
    elif sys.argv[1] in ("js", "jsc"):
        print(json.dumps(m.js(sys.argv[2]), ensure_ascii=False, indent=1))
    m.fin()
