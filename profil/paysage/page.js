/* Firefox on Sailfish OS: landscape full screen, page side (see fond.js).

   Replaces the page's full screen API: requestFullscreen() makes the element
   fill the page and the page is told it is in full screen, so that players
   switch to their full screen layout; the relay shows the window in
   landscape meanwhile.

   The element is put in the top layer with the popover API: it is not moved
   in the document (players do not survive that) and it escapes its
   ancestors' clipping and transforms. */
"use strict";

(function () {
  const TAILLE_MIN = 80; // px: smaller videos are decorations, not content
  const COMMUN = {
    position: "fixed",
    inset: "auto",
    top: "0",
    left: "0",
    margin: "0",
    padding: "0",
    border: "0",
    "max-width": "none",
    "max-height": "none",
    "min-width": "0",
    "min-height": "0",
    "z-index": "2147483647",
    "background-color": "black",
    opacity: "1",
    visibility: "visible",
  };
  const PLEIN = { width: "100vw", height: "100vh", transform: "none" };
  let etat = null; // what currently fills the page
  let demande = null; // element the page last asked full screen for
  let annonce_ = null; // element shown to the page as document.fullscreenElement

  const styler = (element, style) => {
    for (const [nom, valeur] of Object.entries(style)) {
      element.style.setProperty(nom, valeur, "important");
    }
  };

  function signaler(element) {
    for (const nom of ["fullscreenchange", "mozfullscreenchange"]) {
      (element.isConnected ? element : document).dispatchEvent(new Event(nom, { bubbles: true, composed: true }));
    }
    window.dispatchEvent(new Event("resize"));
  }

  // The video worth showing in this document: the largest visible one, a
  // playing one first.
  function meilleure() {
    let choix = null;
    let note = 0;
    for (const video of document.querySelectorAll("video")) {
      const r = video.getBoundingClientRect();
      if (r.width < TAILLE_MIN || r.height < TAILLE_MIN || video.readyState == 0) {
        continue;
      }
      const n = r.width * r.height * (video.paused ? 1 : 4);
      if (n > note) {
        choix = video;
        note = n;
      }
    }
    return { video: choix, note };
  }

  function versPremierPlan(element) {
    try {
      if (element.matches(":popover-open")) {
        element.hidePopover();
      }
      element.setAttribute("popover", "manual");
      element.showPopover();
    } catch (e) {
      // not allowed here (element in a dialog…): the fixed position and the
      // z-index have to do
    }
  }

  // A way out that does not depend on the site: top right corner
  function boutonFermer() {
    const bouton = document.createElement("div");
    bouton.textContent = "✕";
    bouton.setAttribute("role", "button");
    styler(bouton, {
      ...COMMUN,
      left: "auto",
      top: "8px",
      right: "8px",
      width: "36px",
      height: "36px",
      "line-height": "36px",
      "border-radius": "50%",
      "text-align": "center",
      font: "18px sans-serif",
      color: "white",
      "background-color": "rgba(0, 0, 0, 0.45)",
      cursor: "pointer",
      "user-select": "none",
      overflow: "hidden",
    });
    bouton.addEventListener(
      "click",
      evenement => {
        evenement.preventDefault();
        evenement.stopPropagation();
        browser.runtime.sendMessage({ paysage: "fini" });
      },
      true
    );
    document.documentElement.appendChild(bouton);
    versPremierPlan(bouton); // opened last: above the element
    return bouton;
  }

  // quoi: "demande", "video", or the id of the child frame to enlarge
  // tete: this is the top document
  function activer(quoi, tete) {
    quitter();
    let element = null;
    if (quoi == "demande") {
      element = demande;
    } else if (quoi == "video") {
      element = meilleure().video;
    } else {
      for (const f of document.querySelectorAll("iframe, frame, embed, object")) {
        if (browser.runtime.getFrameId(f) == quoi) {
          element = f;
          break;
        }
      }
    }
    if (!element?.isConnected) {
      return false;
    }
    const video = quoi == "video";
    etat = {
      element,
      style: element.getAttribute("style"),
      popover: element.getAttribute("popover"),
      controles: video ? element.controls : null,
      bouton: null,
      annonce: quoi == "demande",
    };
    versPremierPlan(element);
    styler(element, { ...COMMUN, ...PLEIN });
    if (video) {
      styler(element, { "object-fit": "contain" });
      element.controls = true; // the site's own controls stay behind, in the page
    }
    if (tete) {
      etat.bouton = boutonFermer();
    }
    if (etat.annonce) {
      annonce_ = element;
      signaler(element);
    }
    return true;
  }

  function quitter() {
    const e = etat;
    if (!e) {
      return;
    }
    etat = null;
    suivre(false);
    e.bouton?.remove();
    try {
      if (e.element.matches(":popover-open")) {
        e.element.hidePopover();
      }
    } catch (err) {
      // already out of the top layer
    }
    const remettre = (nom, valeur) => (valeur == null ? e.element.removeAttribute(nom) : e.element.setAttribute(nom, valeur));
    remettre("popover", e.popover);
    remettre("style", e.style);
    if (e.controles != null) {
      e.element.controls = e.controles;
    }
    if (e.annonce) {
      annonce_ = null;
      signaler(e.element);
    }
  }

  // Tells the background script whether the video shown is playing, for as
  // long as it fills the page.
  function lecture() {
    const e = etat?.element;
    if (!e) {
      return;
    }
    const videos = e.localName == "video" ? [e] : [...e.querySelectorAll("video")];
    // no video in sight (a player in a frame of its own): assume it plays
    const joue = !videos.length || videos.some(v => !v.paused && !v.ended);
    browser.runtime.sendMessage({ paysage: "lecture", joue }).catch(() => {});
  }
  const SIGNES = ["play", "playing", "pause", "ended", "emptied"];
  function suivre(oui) {
    for (const nom of SIGNES) {
      (oui ? addEventListener : removeEventListener)(nom, lecture, true);
    }
    if (oui) {
      lecture();
    }
  }

  // Short message at the bottom of the page
  function annonce(texte) {
    const boite = document.createElement("div");
    boite.textContent = texte;
    styler(boite, {
      ...COMMUN,
      top: "auto",
      bottom: "24px",
      left: "50%",
      transform: "translateX(-50%)",
      padding: "10px 16px",
      "border-radius": "8px",
      font: "15px sans-serif",
      color: "white",
      "background-color": "rgba(0, 0, 0, 0.8)",
      "max-width": "80vw",
      "text-align": "center",
    });
    document.documentElement.appendChild(boite);
    versPremierPlan(boite);
    setTimeout(() => boite.remove(), 3000);
  }

  // --- the page's full screen API, replaced ---
  const page = window.wrappedJSObject;
  const promesse = () => page.Promise.resolve();
  function entrer() {
    demande = this;
    browser.runtime.sendMessage({ paysage: "demande" }).catch(() => {});
    return promesse();
  }
  function sortir() {
    if (etat) {
      browser.runtime.sendMessage({ paysage: "fini" }).catch(() => {});
    }
    return promesse();
  }
  try {
    const E = page.Element.prototype;
    const D = page.Document.prototype;
    for (const nom of ["requestFullscreen", "mozRequestFullScreen", "webkitRequestFullscreen", "webkitRequestFullScreen"]) {
      if (nom in E) {
        exportFunction(entrer, E, { defineAs: nom });
      }
    }
    for (const nom of ["exitFullscreen", "mozCancelFullScreen", "webkitExitFullscreen", "webkitCancelFullScreen"]) {
      if (nom in D) {
        exportFunction(sortir, D, { defineAs: nom });
      }
    }
    const lecture = (nom, valeur) => {
      if (nom in D) {
        page.Object.defineProperty(D, nom, cloneInto({ configurable: true, enumerable: true, get: valeur }, page, { cloneFunctions: true }));
      }
    };
    for (const nom of ["fullscreenElement", "mozFullScreenElement", "webkitFullscreenElement"]) {
      lecture(nom, () => annonce_);
    }
    for (const nom of ["fullscreen", "mozFullScreen", "webkitIsFullScreen"]) {
      lecture(nom, () => annonce_ != null);
    }
    for (const nom of ["fullscreenEnabled", "mozFullScreenEnabled", "webkitFullscreenEnabled"]) {
      lecture(nom, () => true);
    }
  } catch (e) {
    console.error("paysage :", e);
  }

  browser.runtime.onMessage.addListener(message => {
    switch (message?.paysage) {
      case "chercher":
        return Promise.resolve({ note: meilleure().note });
      case "activer":
        return Promise.resolve(activer(message.quoi, message.tete));
      case "suivre":
        suivre(true);
        return Promise.resolve(true);
      case "quitter":
        quitter();
        return Promise.resolve(true);
      case "annonce":
        annonce(message.texte);
        return Promise.resolve(true);
    }
    return undefined;
  });
  addEventListener("pagehide", () => {
    if (etat) {
      browser.runtime.sendMessage({ paysage: "fini" }).catch(() => {});
    }
  });
})();
