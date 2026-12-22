/* Loaded in every browser window by sailfish.cfg (autoconfig).
   Adds the "See more" entry to the main menu: a second panel, opened on the
   left over the menu, giving access to the desktop entries hidden from the
   main menu (userChrome.css). Each row triggers the original entry, which
   stays in the main menu. */
if (!window.sailfishT) {
  try {
    Services.scriptloader.loadSubScript("resource://sailfish/langues.js?" + Date.now(), window);
  } catch (e) {
    console.error(e);
  }
  window.sailfishT = window.sailfishT || (texte => texte);
}
(function () {
  const t = window.sailfishT;
  // [id of the original entry, fallback label, keep the menu open]
  const ENTREES = [
    ["appMenu-fxa-label2", t("Compte Firefox")],
    ["appMenu-new-window-button2", t("Nouvelle fenêtre")],
    ["appMenu-tab-groups-button", t("Groupes d’onglets"), true],
    ["appMenu-create-profile-button", t("Créer un nouveau profil")],
    ["appMenu-print-button2", t("Imprimer")],
    ["appMenu-save-file-button2", t("Enregistrer sous…")],
    ["appMenu-zoomEnlarge-button2", t("Zoom avant"), true],
    ["appMenu-zoomReduce-button2", t("Zoom arrière"), true],
    ["appMenu-zoomReset-button2", t("Taille normale"), true],
    ["appMenu-fullscreen-button2", t("Plein écran")],
    ["appMenu-more-button2", t("Outils supplémentaires"), true],
    ["appMenu-help-button2", t("Aide et signalements"), true],
    ["appMenu-quit-button2", t("Quitter")],
  ];
  // entries that open a submenu of the main menu: we only close the
  // "See more" panel
  const SOUS_MENUS = ["appMenu-tab-groups-button", "appMenu-more-button2", "appMenu-help-button2"];

  function xul(nom, attributs, parent) {
    const e = document.createXULElement(nom);
    for (const [cle, valeur] of Object.entries(attributs || {})) {
      e.setAttribute(cle, valeur);
    }
    parent?.appendChild(e);
    return e;
  }

  function creerPanneau() {
    let panneau = document.getElementById("sailfish-plus-panel");
    if (panneau) {
      return panneau;
    }
    panneau = xul("panel", {
      id: "sailfish-plus-panel",
      class: "panel-no-padding",
      type: "arrow",
      orient: "vertical",
      level: "top",
    });
    const boite = xul("vbox", { id: "sailfish-plus-boite" }, panneau);
    const entete = xul("hbox", { id: "sailfish-plus-entete", class: "sailfish-entete", align: "center" }, boite);
    xul("label", { id: "sailfish-plus-titre", class: "sailfish-titre", value: t("Voir davantage"), flex: "1" }, entete);
    const fermer = xul("toolbarbutton", { id: "sailfish-plus-fermer", class: "sailfish-fermer", label: "✕", tooltiptext: t("Fermer") }, entete);
    fermer.addEventListener("command", () => panneau.hidePopup());
    const perso = xul("toolbarbutton", { class: "subviewbutton sailfish-plus-ligne", label: t("Choisir les boutons de la barre") }, boite);
    perso.addEventListener("command", () => {
      panneau.hidePopup();
      PanelUI.hide();
      setTimeout(() => window.sailfishPersonnaliser?.(), 300);
    });
    for (const [id, secours, garder] of ENTREES) {
      const origine = PanelMultiView.getViewNode(document, id);
      if (!origine) {
        continue;
      }
      const ligne = xul("toolbarbutton", { class: "subviewbutton sailfish-plus-ligne" }, boite);
      ligne.setAttribute("label", id.includes("zoom") || id.includes("fxa") ? secours : origine.getAttribute("label") || secours);
      ligne.addEventListener("command", () => {
        if (!garder || SOUS_MENUS.includes(id)) {
          panneau.hidePopup();
        }
        if (SOUS_MENUS.includes(id)) {
          // the submenu needs its original entry to be visible in order to open
          origine.setAttribute("sfvisible", "true");
          const menu = document.getElementById("appMenu-popup");
          const cacher = () => origine.removeAttribute("sfvisible");
          menu.addEventListener("ViewShown", cacher, { once: true });
          menu.addEventListener("popuphidden", cacher, { once: true });
        }
        origine.doCommand ? origine.doCommand() : origine.click();
      });
    }
    document.getElementById("mainPopupSet").appendChild(panneau);
    return panneau;
  }

  function preparer() {
    if (PanelMultiView.getViewNode(document, "sailfish-plus-button")) {
      return true;
    }
    const reglages = PanelMultiView.getViewNode(document, "appMenu-settings-button");
    if (!reglages) {
      return false;
    }
    const bouton = xul("toolbarbutton", {
      id: "sailfish-plus-button",
      class: "subviewbutton",
      label: t("Voir davantage"),
      closemenu: "none",
    });
    bouton.addEventListener("command", () => {
      // left edge of the screen, bottom of the panel resting on the bar
      const panneau = creerPanneau();
      const hauteur = 44 * panneau.querySelectorAll("toolbarbutton").length + 2;
      const bas = document.getElementById("nav-bar").screenY;
      panneau.openPopupAtScreen(window.mozInnerScreenX, Math.max(window.mozInnerScreenY, bas - hauteur), false);
    });
    reglages.after(bouton);
    // Update of Firefox itself: the launcher offers it at start, and again a
    // day later when it was put off. Meanwhile this entry, present only
    // while an update is pending, installs it at once: it leaves a request
    // for the launcher and quits Firefox, which cannot be updated while it
    // runs (mise_a_jour.py tells us about the update, in the profile).
    const maj = xul("toolbarbutton", { id: "sailfish-maj-button", class: "subviewbutton", hidden: "true" });
    maj.addEventListener("command", async () => {
      const demande = Services.dirsvc.get("UChrm", Ci.nsIFile);
      demande.append("mise-a-jour-demandee");
      await IOUtils.writeUTF8(demande.path, "");
      Services.startup.quit(Ci.nsIAppStartup.eAttemptQuit);
    });
    bouton.after(maj);
    const actualiser = async () => {
      let version = "";
      try {
        version = (await (await fetch("resource://sailfish/mise-a-jour.json?" + Date.now())).json()).version || "";
      } catch (ex) {
        // no file: nothing pending
      }
      maj.setAttribute("label", t("Mettre à jour Firefox") + (version ? " (" + version + ")" : ""));
      maj.hidden = !version;
    };
    // read now, so that the menu opens at its final height, and at every
    // opening: the daily check may have found an update since
    actualiser();
    document.getElementById("appMenu-popup")?.addEventListener("popupshowing", e => {
      if (e.target.id == "appMenu-popup") {
        actualiser();
      }
    });
    return true;
  }

  try {
    if (!preparer()) {
      document.getElementById("PanelUI-menu-button")?.addEventListener("mousedown", preparer, { capture: true });
    }
  } catch (e) {
    console.error("sailfish.js", e);
  }
})();

/* Extra, retractable toolbar: it appears when swiping up on the main bar,
   disappears when swiping down, and scrolls under the finger to reach all
   its buttons. A long press on the bars opens the button chooser (instead
   of Firefox's desktop customization mode, unusable with a finger). */
(function () {
  const t = window.sailfishT;
  if (document.getElementById("sailfish-barre2")) {
    return;
  }
  const barre = document.getElementById("nav-bar");
  if (!barre) {
    return;
  }
  // 1: main bar (the one with the address field), 2: extra bar
  const PREFS = { 1: "sailfish.barre1.boutons", 2: "sailfish.barre2.boutons" };
  const UA = "general.useragent.override";
  const commande = id => () => {
    const c = document.getElementById(id);
    c ? c.doCommand() : goDoCommand(id);
  };
  // main menu entry (even hidden) triggered as is
  const duMenu = id => () => PanelMultiView.getViewNode(document, id)?.doCommand();
  // Short message above the bars
  let annonceur = null;
  let minuterie = null;
  function annonce(texte) {
    if (!annonceur) {
      annonceur = document.createXULElement("label");
      annonceur.id = "sailfish-annonce";
      document.getElementById("sailfish-barre2").before(annonceur);
    }
    annonceur.setAttribute("value", texte);
    annonceur.hidden = false;
    clearTimeout(minuterie);
    minuterie = setTimeout(() => (annonceur.hidden = true), 3500);
  }
  // Landscape full screen: done by a small local extension (profil/paysage),
  // loaded as a temporary add-on at every start. It acts by itself when a
  // page asks for full screen; the button presses its toolbar action, for
  // videos without a full screen button.
  const PAYSAGE = "paysage@firefox-sailfish";
  const extensionPaysage = () => WebExtensionPolicy.getByID(PAYSAGE)?.extension;
  if (!extensionPaysage()) {
    try {
      const dossier = Services.dirsvc.get("UChrm", Ci.nsIFile);
      dossier.append("paysage");
      if (dossier.exists()) {
        ChromeUtils.importESModule("resource://gre/modules/AddonManager.sys.mjs")
          .AddonManager.installTemporaryAddon(dossier)
          .catch(Cu.reportError);
      }
    } catch (e) {
      Cu.reportError(e);
    }
  }
  // Landscape: the relay (rotation.py) turns the whole window when the
  // window title starts with an invisible mark. The mark is added here for
  // the "Landscape" button; the extension adds its own, as a title prefix,
  // while a video fills the page.
  const MARQUE_PAYSAGE = "\u2063";
  const titreDOrigine = gBrowser.updateTitlebar.bind(gBrowser);
  gBrowser.updateTitlebar = function () {
    titreDOrigine();
    if (window.sailfishEnPaysage && !document.title.startsWith(MARQUE_PAYSAGE)) {
      document.title = MARQUE_PAYSAGE + document.title;
    }
  };
  function basculerPaysage() {
    window.sailfishEnPaysage = !window.sailfishEnPaysage;
    gBrowser.updateTitlebar();
  }
  // While a video fills the page, the extension gives the window a title
  // prefix: our bars are hidden meanwhile.
  new MutationObserver(() => {
    document.documentElement.toggleAttribute(
      "sailfish-video",
      !!document.documentElement.getAttribute("titlepreface")
    );
  }).observe(document.documentElement, { attributes: true, attributeFilter: ["titlepreface"] });
  function videoPaysage() {
    const extension = extensionPaysage();
    if (extension) {
      // same as a press on the extension's own toolbar button
      ChromeUtils.importESModule("resource://gre/modules/ExtensionParent.sys.mjs")
        .ExtensionParent.apiManager.global.browserActionFor(extension)
        ?.triggerAction(window);
    }
  }
  // Direct page translation (Firefox's panel anchors to an address bar
  // button that we do not show); a second press restores the original
  // page.
  function traduire() {
    let acteur;
    try {
      acteur = gBrowser.selectedBrowser.browsingContext.currentWindowGlobal.getActor("Translations");
    } catch (e) {
      annonce(t("Traduction indisponible sur cette page"));
      return;
    }
    const etat = acteur.languageState;
    if (etat.requestedLanguagePair) {
      acteur.restorePage();
      annonce(t("Page d’origine rétablie"));
      return;
    }
    const langues = etat.detectedLanguages;
    if (!langues?.docLangTag || !langues.isDocLangTagSupported) {
      annonce(t("Langue de la page non reconnue ou non prise en charge"));
    } else if (langues.docLangTag == langues.userLangTag) {
      annonce(t("La page est déjà en %s").replace("%s", langues.userLangTag));
    } else {
      annonce(t("Traduction") + " " + langues.docLangTag + " → " + langues.userLangTag + "…");
      Promise.resolve(
        acteur.translate({ sourceLanguage: langues.docLangTag, targetLanguage: langues.userLangTag }, false)
      ).catch(() => annonce(t("La traduction a échoué")));
    }
  }
  const B = "chrome://browser/skin/";
  const G = "chrome://global/skin/icons/";
  // id: [label, icon, action]
  const ACTIONS = {
    avancer: [t("Avancer"), B + "forward.svg", commande("Browser:Forward")],
    accueil: [t("Accueil"), B + "home.svg", () => BrowserCommands.home()],
    fermer: [t("Fermer l’onglet"), G + "close.svg", commande("cmd_close")],
    marquer: [t("Marquer cette page"), B + "bookmark-hollow.svg", commande("Browser:AddBookmarkAs")],
    chercher: [t("Rechercher dans la page"), G + "search-glass.svg", commande("cmd_find")],
    lecture: [t("Mode lecture"), B + "reader-mode.svg", commande("View:ReaderView")],
    ordinateur: [
      t("Version ordinateur / mobile"),
      B + "device-desktop.svg",
      () => {
        // the mobile version is restored at every start by the launcher
        if (Services.prefs.prefHasUserValue(UA)) {
          window._sfUA = Services.prefs.getStringPref(UA);
          Services.prefs.clearUserPref(UA);
        } else if (window._sfUA) {
          Services.prefs.setStringPref(UA, window._sfUA);
        }
        BrowserCommands.reloadSkipCache();
      },
    ],
    zoomMoins: [t("Zoom arrière"), G + "minus.svg", commande("cmd_fullZoomReduce")],
    zoomPlus: [t("Zoom avant"), G + "plus.svg", commande("cmd_fullZoomEnlarge")],
    historique: [t("Historique"), B + "history.svg", () => FirefoxViewHandler.openTab("history")],
    telechargements: [t("Téléchargements"), B + "downloads/downloads.svg", () => switchToTabHavingURI("about:downloads", true)],
    capture: [t("Capture de la page"), B + "screenshot.svg", commande("Browser:Screenshot")],
    parametres: [t("Paramètres"), G + "settings.svg", () => openPreferences()],
    traduire: [t("Traduire la page"), B + "translations.svg", traduire],
    paysage: [t("Vidéo en paysage"), "chrome://global/skin/media/picture-in-picture-open.svg", videoPaysage],
    pivoter: [t("Paysage / portrait"), "resource://sailfish/pivoter.svg", basculerPaysage],
    rouvrir: [t("Rouvrir l’onglet fermé"), G + "undo.svg", commande("History:UndoCloseTab")],
    haut: [t("Haut de la page"), G + "arrow-up.svg", commande("cmd_scrollTop")],
    bas: [t("Bas de la page"), G + "arrow-down.svg", commande("cmd_scrollBottom")],
    actualiser: [t("Actualiser"), G + "reload.svg", commande("Browser:Reload")],
    enregistrer: [t("Enregistrer la page"), B + "save.svg", commande("Browser:SavePage")],
    imprimer: [t("Imprimer"), G + "print.svg", commande("cmd_print")],
    pleinEcran: [t("Plein écran"), B + "fullscreen.svg", commande("View:FullScreen")],
    prive: [t("Nouvelle fenêtre privée"), B + "privateBrowsing.svg", commande("Tools:PrivateBrowsing")],
    extensions: [t("Extensions et thèmes"), "chrome://mozapps/skin/extensions/extension.svg", duMenu("appMenu-extensions-themes-button")],
    motsDePasse: [t("Mots de passe"), B + "login.svg", duMenu("appMenu-passwords-button")],
  };
  // Items specific to the main bar: Firefox's own buttons
  // id: [label, icon, id of the Firefox button]
  const NATIFS = {
    retour: [t("Retour"), B + "back.svg", "back-button"],
    adresse: [t("Champ d’adresse (toujours présent)"), G + "search-glass.svg", "urlbar-container"],
    recharger: [t("Recharger / arrêter"), G + "reload.svg", "stop-reload-button"],
    nouvelOnglet: [t("Nouvel onglet"), B + "new-tab.svg", "new-tab-button"],
    onglets: [t("Liste des onglets"), B + "tab.svg", "alltabs-button"],
  };
  const DEFAUT1 = ["retour", "adresse", "recharger", "nouvelOnglet", "onglets"];
  // Buttons of the extensions: Firefox puts them in the main bar by itself.
  // They are offered in the chooser like the other buttons, for both bars;
  // a new one goes to the extra bar. In the extra bar they live in a small
  // toolbar of their own (EXT_ZONE): they must stay Firefox's real buttons,
  // which carry the extension's panel and badge.
  const EXT_ZONE = "sailfish-barre2-ext";
  const EXT_VUES = "sailfish.extensions.vues";
  // Popups of extensions: Firefox sizes them to their content, up to 800 px,
  // wider than the screen. Declared "fixed width" (what Firefox does for a
  // popup shown inside its overflow menu), they take the width given by
  // userChrome.css and only their height follows the content.
  try {
    const { BasePopup } = ChromeUtils.importESModule("resource:///modules/ExtensionPopups.sys.mjs");
    if (!Object.getOwnPropertyDescriptor(BasePopup.prototype, "fixedWidth")) {
      Object.defineProperty(BasePopup.prototype, "fixedWidth", { get: () => true, set() {}, configurable: true });
    }
  } catch (e) {
    console.error("sailfish: extension popups", e);
  }
  // … and they get the heading of our own panels: the name of the extension
  // and a button to close. As wide as the screen, and often as tall, they
  // leave little room to press beside them.
  window.addEventListener("WebExtPopupLoaded", evenement => {
    try {
      const navigateur = evenement.target;
      const vue = navigateur.closest("panelview");
      const pile = navigateur.closest(".webextension-popup-stack");
      if (!vue || !pile || pile.parentNode != vue || vue.querySelector(".sailfish-entete-ext")) {
        return;
      }
      const entete = document.createXULElement("hbox");
      entete.setAttribute("class", "sailfish-entete sailfish-entete-ext");
      entete.setAttribute("align", "center");
      const titre = document.createXULElement("label");
      titre.setAttribute("class", "sailfish-titre");
      titre.setAttribute("flex", "1");
      titre.setAttribute("crop", "end");
      titre.setAttribute("value", evenement.detail?.extension?.name || "");
      const fermer = document.createXULElement("toolbarbutton");
      fermer.setAttribute("class", "sailfish-fermer");
      fermer.setAttribute("label", "✕");
      fermer.setAttribute("tooltiptext", window.sailfishT("Fermer"));
      fermer.addEventListener("command", () => vue.closest("panel")?.hidePopup());
      entete.append(titre, fermer);
      vue.insertBefore(entete, pile);
    } catch (e) {
      console.error("sailfish: extension popups", e);
    }
  });
  // (our own extension's button stays in Firefox's panel: the "Landscape
  // video" button stands for it)
  const estExt = id => id.endsWith("-browser-action") && !id.startsWith("paysage_firefox-sailfish");
  function widgetsExt() {
    const ids = new Set();
    for (const zone of ["nav-bar", CustomizableUI.AREA_ADDONS, EXT_ZONE, CustomizableUI.AREA_FIXED_OVERFLOW_PANEL]) {
      try {
        CustomizableUI.getWidgetIdsInArea(zone).filter(estExt).forEach(w => ids.add(w));
      } catch (e) {}
    }
    try {
      CustomizableUI.getUnusedWidgets(gNavToolbox.palette).map(w => w.id).filter(estExt).forEach(w => ids.add(w));
    } catch (e) {}
    return [...ids];
  }
  function entreesExt() {
    const entrees = {};
    for (const w of widgetsExt()) {
      let nom = w;
      let icone = "chrome://mozapps/skin/extensions/extension.svg";
      try {
        const info = CustomizableUI.getWidget(w);
        nom = info.label || w;
        const noeud = info.forWindow(window).node;
        const image = noeud && /url\("?([^")]+)"?\)/.exec(getComputedStyle(noeud).getPropertyValue("--webextension-toolbar-image"));
        if (image) {
          icone = image[1];
        }
      } catch (e) {}
      entrees[w] = [nom, icone, null];
    }
    return entrees;
  }
  const catalogue = quelle => ({ ...(quelle == 1 ? NATIFS : {}), ...ACTIONS, ...entreesExt() });
  const DEFAUT = [
    "avancer", "accueil", "fermer", "marquer", "chercher", "lecture", "traduire", "pivoter", "paysage", "ordinateur",
    "zoomMoins", "zoomPlus", "historique", "telechargements", "capture", "parametres",
  ];

  function choisis(quelle = 2) {
    let liste = null;
    try {
      liste = JSON.parse(Services.prefs.getStringPref(PREFS[quelle], ""));
    } catch (e) {}
    if (!Array.isArray(liste)) {
      liste = (quelle == 1 ? DEFAUT1 : DEFAUT).slice();
    }
    liste = liste.filter(id => id in catalogue(quelle));
    if (quelle == 1 && !liste.includes("adresse")) {
      liste.push("adresse");
    }
    return liste;
  }
  function enregistrer(quelle, liste) {
    Services.prefs.setStringPref(PREFS[quelle], JSON.stringify(liste));
    if (quelle == 1) {
      appliquerBarre1();
    }
    placerExtensions();
  }

  // --- main bar -----------------------------------------------------------
  // Our actions become real Firefox toolbar buttons there.
  window.sailfishAction = id => {
    try {
      ACTIONS[id][2]();
    } catch (e) {
      console.error("sailfish.js", id, e);
    }
  };
  const widget = id => (id in NATIFS ? NATIFS[id][2] : estExt(id) ? id : "sailfish-w-" + id);
  for (const [id, [nom, icone]] of Object.entries(ACTIONS)) {
    try {
      if (CustomizableUI.getWidget("sailfish-w-" + id)?.provider != CustomizableUI.PROVIDER_API) {
        CustomizableUI.createWidget({
          id: "sailfish-w-" + id,
          type: "button",
          label: nom,
          tooltiptext: nom,
          removable: true,
          defaultArea: null,
          onCreated(noeud) {
            noeud.setAttribute("image", icone);
            noeud.classList.add("sailfish-w");
          },
          onCommand(evenement) {
            // (ownerGlobal no longer exists in recent Firefox versions)
            const cible = evenement.target;
            (cible.ownerGlobal || cible.ownerDocument.defaultView).sailfishAction?.(id);
          },
        });
      }
    } catch (e) {
      console.error("sailfish.js", "bouton", id, e);
    }
  }
  function appliquerBarre1() {
    const voulus = choisis(1).map(widget);
    for (const w of CustomizableUI.getWidgetIdsInArea("nav-bar")) {
      // (the extensions' buttons are moved by placerExtensions)
      if (!voulus.includes(w) && !estExt(w) && CustomizableUI.isWidgetRemovable(w)) {
        CustomizableUI.removeWidgetFromArea(w);
      }
    }
    voulus.forEach((w, rang) => {
      try {
        CustomizableUI.addWidgetToArea(w, "nav-bar", rang);
      } catch (e) {
        console.error("sailfish.js", "placement", w, e);
      }
    });
  }
  // The launcher resets the default layout at every start: we reapply
  // the user's choice if there is one.
  if (Services.prefs.prefHasUserValue(PREFS[1])) {
    try {
      appliquerBarre1();
    } catch (e) {
      console.error("sailfish.js", e);
    }
  }

  function xul(nom, attributs, parent) {
    const e = document.createXULElement(nom);
    for (const [cle, valeur] of Object.entries(attributs || {})) {
      e.setAttribute(cle, valeur);
    }
    parent?.appendChild(e);
    return e;
  }

  // --- the extra bar ------------------------------------------------------
  const barre2 = xul("hbox", { id: "sailfish-barre2", align: "center" });
  barre2.hidden = true;
  barre.before(barre2);

  // the extensions' buttons of the extra bar, at the place of the first one
  try {
    CustomizableUI.registerArea(EXT_ZONE, { type: CustomizableUI.TYPE_TOOLBAR, defaultPlacements: [] });
  } catch (e) {} // another window did it
  const zoneExt = xul("toolbar", { id: EXT_ZONE, customizable: "true", mode: "icons", context: "" }, barre2);
  try {
    CustomizableUI.registerToolbarNode(zoneExt);
  } catch (e) {
    console.error("sailfish.js", "zone des extensions", e);
  }

  function reconstruire() {
    for (const b of [...barre2.children]) {
      if (b != zoneExt) {
        b.remove();
      }
    }
    let avantZone = true;
    let nombre = 0;
    for (const id of choisis()) {
      nombre++;
      if (estExt(id)) {
        avantZone = false;
        continue;
      }
      const [nom, icone, action] = ACTIONS[id];
      const b = xul("toolbarbutton", { class: "sailfish-barre2-bouton", image: icone, tooltiptext: nom, "aria-label": nom });
      avantZone ? zoneExt.before(b) : barre2.appendChild(b);
      b.addEventListener("command", () => {
        try {
          action();
        } catch (e) {
          console.error("sailfish.js", nom, e);
        }
      });
    }
    if (!nombre) {
      xul("label", { id: "sailfish-barre2-vide", value: t("Appui long pour choisir des boutons") }, barre2);
    }
  }
  window.sailfishBarre2Reconstruire = reconstruire;
  reconstruire();

  // Where each extension's button goes: the main bar or the extra bar if it
  // was chosen there, otherwise Firefox's extensions panel, out of sight.
  let placement = false;
  function placerExtensions() {
    if (placement) {
      return;
    }
    placement = true;
    try {
      const tous = widgetsExt();
      let vues = [];
      try {
        vues = JSON.parse(Services.prefs.getStringPref(EXT_VUES, "[]"));
      } catch (e) {}
      const nouvelles = tous.filter(w => !vues.includes(w));
      if (nouvelles.length) {
        const deja = choisis(1).concat(choisis(2));
        Services.prefs.setStringPref(PREFS[2], JSON.stringify(choisis(2).concat(nouvelles.filter(w => !deja.includes(w)))));
        Services.prefs.setStringPref(EXT_VUES, JSON.stringify(vues.concat(nouvelles)));
      }
      const b1 = choisis(1);
      const b2 = choisis(2).filter(w => estExt(w) && !b1.includes(w));
      for (const w of tous) {
        if (b1.includes(w)) {
          continue; // placed by appliquerBarre1
        }
        const rang = b2.indexOf(w);
        try {
          if (rang >= 0) {
            CustomizableUI.addWidgetToArea(w, EXT_ZONE, rang);
          } else {
            CustomizableUI.addWidgetToArea(w, CustomizableUI.AREA_ADDONS);
          }
        } catch (e) {
          console.error("sailfish.js", "placement", w, e);
        }
      }
      if (b1.some(estExt)) {
        appliquerBarre1();
      }
      // every window follows
      for (const f of Services.wm.getEnumerator("navigator:browser")) {
        f.sailfishBarre2Reconstruire?.();
      }
    } catch (e) {
      console.error("sailfish.js", e);
    } finally {
      placement = false;
    }
  }
  // extensions create their buttons after the window, and at any time later
  let attente = null;
  const bientot = id => {
    if (estExt(id) && !placement) {
      clearTimeout(attente);
      attente = setTimeout(placerExtensions, 300);
    }
  };
  const ecoute = { onWidgetAfterCreation: bientot, onWidgetAdded: bientot, onWidgetDestroyed: bientot };
  CustomizableUI.addListener(ecoute);
  window.addEventListener("unload", () => CustomizableUI.removeListener(ecoute), { once: true });
  attente = setTimeout(placerExtensions, 300);

  const montrer = oui => {
    barre2.hidden = !oui;
    if (oui) {
      barre2.scrollLeft = 0;
    }
  };
  window.sailfishBarre2 = montrer;

  // --- gestures -----------------------------------------------------------
  // Finger scrolling of a box; "glisse" suppresses the click that follows.
  let glisse = false;
  const point = e => e.touches?.[0] || e.changedTouches?.[0] || e;
  function gestes(zone, defilable, horizontal, surBalayage) {
    let depart = null;
    zone.addEventListener(
      "touchstart",
      e => {
        const p = point(e);
        depart = { x: p.screenX, y: p.screenY, pos: horizontal ? defilable?.scrollLeft : defilable?.scrollTop };
        glisse = false;
      },
      { passive: true, capture: true }
    );
    zone.addEventListener(
      "touchmove",
      e => {
        if (!depart) {
          return;
        }
        const p = point(e);
        const dx = p.screenX - depart.x;
        const dy = p.screenY - depart.y;
        if (Math.abs(dx) > 8 || Math.abs(dy) > 8) {
          glisse = true;
        }
        if (defilable && horizontal && Math.abs(dx) > Math.abs(dy)) {
          defilable.scrollLeft = depart.pos - dx;
        } else if (defilable && !horizontal && Math.abs(dy) > Math.abs(dx)) {
          defilable.scrollTop = depart.pos - dy;
        }
      },
      { passive: true, capture: true }
    );
    zone.addEventListener(
      "touchend",
      e => {
        if (!depart) {
          return;
        }
        const p = point(e);
        const dx = p.screenX - depart.x;
        const dy = p.screenY - depart.y;
        depart = null;
        surBalayage?.(dx, dy);
      },
      { passive: true, capture: true }
    );
    // a swipe must not trigger the button under the finger
    for (const type of ["click", "command"]) {
      zone.addEventListener(
        type,
        e => {
          if (glisse) {
            if (type == "click") {
              setTimeout(() => (glisse = false), 0);
            }
            e.stopPropagation();
            e.preventDefault();
          }
        },
        true
      );
    }
  }
  const balayageVertical = (dx, dy) => {
    if (Math.abs(dy) > 24 && Math.abs(dy) > 1.5 * Math.abs(dx)) {
      montrer(dy < 0);
    }
  };
  gestes(barre, null, true, balayageVertical);
  gestes(barre2, barre2, true, balayageVertical);

  // --- button chooser -----------------------------------------------------
  let panneau = null;
  let liste = null;
  let quelle = 2; // bar currently being configured
  let onglets = {};
  function remplir() {
    const cat = catalogue(quelle);
    const pris = choisis(quelle);
    const position = liste.scrollTop;
    for (const [n, b] of Object.entries(onglets)) {
      n == quelle ? b.setAttribute("actif", "true") : b.removeAttribute("actif");
    }
    liste.replaceChildren();
    const deplacer = (rang, vers) => {
      const c = choisis(quelle);
      c.splice(vers, 0, c.splice(rang, 1)[0]);
      enregistrer(quelle, c);
      remplir();
    };
    const fleche = (l, signe, visible, action) => {
      const f = xul("toolbarbutton", { class: "sailfish-perso-fleche", label: signe }, l);
      if (visible) {
        f.addEventListener("command", action);
      } else {
        f.setAttribute("inactif", "true");
      }
    };
    const ligne = (id, rang) => {
      const [nom, icone] = cat[id];
      const present = rang >= 0;
      const l = xul("hbox", { class: "sailfish-perso-ligne", align: "center" }, liste);
      if (present) {
        l.setAttribute("present", "true");
      }
      const principal = xul("toolbarbutton", { class: "sailfish-perso-nom", image: icone, label: nom, crop: "end", flex: "1" }, l);
      if (id != "adresse") {
        principal.addEventListener("command", () => {
          const c = choisis(quelle);
          present ? c.splice(rang, 1) : c.push(id);
          if (!present && estExt(id)) {
            // an extension's button is in one bar only
            const autre = quelle == 1 ? 2 : 1;
            Services.prefs.setStringPref(PREFS[autre], JSON.stringify(choisis(autre).filter(x => x != id)));
          }
          enregistrer(quelle, c);
          remplir();
        });
      }
      if (present) {
        fleche(l, "↑", rang > 0, () => deplacer(rang, rang - 1));
        fleche(l, "↓", rang < pris.length - 1, () => deplacer(rang, rang + 1));
      }
    };
    xul("label", { class: "sailfish-perso-section", value: t("Dans la barre · toucher le nom pour retirer, ↑ ↓ pour l’ordre") }, liste);
    pris.forEach((id, rang) => ligne(id, rang));
    xul("label", { class: "sailfish-perso-section", value: t("Disponibles · toucher pour ajouter") }, liste);
    Object.keys(cat).filter(id => !pris.includes(id)).forEach(id => ligne(id, -1));
    liste.scrollTop = position;
  }
  function personnaliser(laquelle) {
    if (!panneau) {
      panneau = xul("panel", { id: "sailfish-perso-panel", class: "panel-no-padding", type: "arrow", orient: "vertical", level: "top" });
      const boite = xul("vbox", { id: "sailfish-perso-boite" }, panneau);
      const entete = xul("hbox", { class: "sailfish-entete", align: "center" }, boite);
      xul("label", { class: "sailfish-titre", value: t("Boutons des barres"), flex: "1" }, entete);
      const defaut = xul("toolbarbutton", { class: "sailfish-perso-defaut", label: t("Par défaut") }, entete);
      defaut.addEventListener("command", () => {
        enregistrer(quelle, (quelle == 1 ? DEFAUT1 : DEFAUT).slice());
        Services.prefs.clearUserPref(PREFS[quelle]);
        remplir();
      });
      const fermer = xul("toolbarbutton", { class: "sailfish-fermer", label: "✕", tooltiptext: t("Fermer") }, entete);
      fermer.addEventListener("command", () => panneau.hidePopup());
      const choix = xul("hbox", { id: "sailfish-perso-onglets" }, boite);
      for (const [n, nom] of [[1, t("Barre principale")], [2, t("Barre supplémentaire")]]) {
        onglets[n] = xul("toolbarbutton", { class: "sailfish-perso-onglet", label: nom, flex: "1" }, choix);
        onglets[n].addEventListener("command", () => {
          quelle = n;
          liste.scrollTop = 0;
          remplir();
        });
      }
      liste = xul("vbox", { id: "sailfish-perso-liste" }, boite);
      gestes(liste, liste, false, null);
      document.getElementById("mainPopupSet").appendChild(panneau);
    }
    if (laquelle) {
      quelle = laquelle;
    }
    remplir();
    montrer(true);
    const hauteur = 45 + 44 + 396;
    panneau.openPopupAtScreen(window.mozInnerScreenX, Math.max(window.mozInnerScreenY, barre2.screenY - hauteur), false);
  }
  window.sailfishPersonnaliser = personnaliser;

  // Close button of the address suggestions: on a phone the list covers the
  // page, and nothing but choosing a suggestion got out of it. It closes the
  // list, gives the field its address back and returns to the page.
  (function fermetureSuggestions() {
    const vue = document.querySelector("#urlbar .urlbarView");
    if (!vue || vue.querySelector(".sailfish-entete-adresse")) {
      return;
    }
    const entete = document.createXULElement("hbox");
    entete.setAttribute("class", "sailfish-entete sailfish-entete-adresse");
    entete.setAttribute("pack", "end");
    const fermer = document.createXULElement("toolbarbutton");
    fermer.setAttribute("class", "sailfish-fermer");
    fermer.setAttribute("label", "✕");
    fermer.setAttribute("tooltiptext", t("Fermer"));
    // "mousedown" would take the focus away from the field before the click
    fermer.addEventListener("mousedown", e => e.preventDefault());
    fermer.addEventListener("click", e => {
      e.preventDefault();
      e.stopPropagation();
      gURLBar.handleRevert();
      gURLBar.view.close();
      gBrowser.selectedBrowser.focus();
    });
    entete.append(fermer);
    vue.prepend(entete);
  })();

  // A long press on the bars used to open the desktop "Customize toolbar"
  // menu; we replace it (except in the address field, which keeps its
  // copy/paste menu).
  document.getElementById("navigator-toolbox").addEventListener(
    "contextmenu",
    e => {
      if (e.target.closest?.("#urlbar")) {
        return;
      }
      e.preventDefault();
      e.stopPropagation();
      // the bar that was touched is the one being configured
      personnaliser(barre2.contains(e.target) ? 2 : 1);
    },
    true
  );
})();

/* Links meant for another application (tel:, whatsapp:, the return to an
   Android app after signing in on a web page, intent: addresses...).
   Firefox hands them to the desktop portal, which Sailfish does not have:
   nothing happened. They go to Sailfish's own opening service instead, which
   also knows the Android apps; the launcher opens the D-Bus access. */
(function () {
  const t = window.sailfishT;
  const proto = ChromeUtils.importESModule("resource://gre/modules/ContentDispatchChooser.sys.mjs")
    .nsContentDispatchChooser.prototype;
  if (proto.sailfishOrigine) {
    return; // once for all windows
  }
  const { Subprocess } = ChromeUtils.importESModule("resource://gre/modules/Subprocess.sys.mjs");

  // Calls org.sailfishos.fileservice through gdbus (present in the Flatpak
  // runtime) and returns what it prints, or null on failure.
  async function service(methode, adresse) {
    const p = await Subprocess.call({
      command: "/usr/bin/gdbus",
      arguments: [
        "call", "--session", "--dest", "org.sailfishos.fileservice", "--object-path", "/",
        "--method", "org.sailfishos.fileservice." + methode,
        // quoted: gdbus reads its arguments as GVariant text
        '"' + adresse.replace(/[\\"]/g, "\\$&") + '"',
      ],
    });
    let sortie = "";
    for (let lu = await p.stdout.readString(); lu; lu = await p.stdout.readString()) {
      sortie += lu;
    }
    return (await p.wait()).exitCode == 0 ? sortie : null;
  }

  // intent://host/path#Intent;scheme=x;S.browser_fallback_url=...;end is
  // Android's own form: x://host/path, and a page to show if no app takes it.
  function pourSysteme(uri) {
    if (uri.scheme != "intent") {
      return { adresse: uri.spec };
    }
    const [debut, reste = ""] = uri.spec.split("#Intent;");
    const reglages = {};
    for (const morceau of reste.split(";")) {
      const i = morceau.indexOf("=");
      if (i > 0) {
        try {
          reglages[morceau.slice(0, i)] = decodeURIComponent(morceau.slice(i + 1));
        } catch (e) {}
      }
    }
    const secours = reglages["S.browser_fallback_url"];
    return {
      adresse: /^[a-z][a-z0-9+.-]*$/i.test(reglages.scheme || "")
        ? reglages.scheme + debut.slice("intent".length)
        : null,
      secours: /^https?:\/\//i.test(secours || "") ? secours : null,
    };
  }

  async function confirmer(contexte, uri) {
    const P = Services.prompt;
    const texte = uri.spec.length > 90 ? uri.spec.slice(0, 90) + "…" : uri.spec;
    const reponse = await P.asyncConfirmEx(
      contexte, contexte ? P.MODAL_TYPE_TAB : P.MODAL_TYPE_WINDOW,
      null, t("Ouvrir ce lien dans une autre application ?") + "\n\n" + texte,
      P.BUTTON_TITLE_IS_STRING * P.BUTTON_POS_0 + P.BUTTON_TITLE_CANCEL * P.BUTTON_POS_1,
      t("Ouvrir"), null, null, null, false
    );
    return reponse.QueryInterface(Ci.nsIPropertyBag2).get("buttonNumClicked") == 0;
  }

  proto.sailfishOrigine = proto.handleURI;
  proto.handleURI = async function (gestionnaire, uri, auteur, contexte, externe, geste) {
    try {
      // left to Firefox: a web site chosen as handler (web mail...), and
      // links coming from outside, which the system has just handed to us
      const web =
        gestionnaire.preferredAction == Ci.nsIHandlerInfo.useHelperApp &&
        gestionnaire.preferredApplicationHandler instanceof Ci.nsIWebHandlerApp;
      if (!web && !externe) {
        const { adresse, secours } = pourSysteme(uri);
        if (adresse && /true/.test(await service("checkUrlSupported", adresse))) {
          // a tap on a link is enough; a page acting alone has to be confirmed
          if (geste || (await confirmer(contexte, uri))) {
            await service("openUrl", adresse);
          }
          return;
        }
        if (secours && contexte) {
          contexte.loadURI(Services.io.newURI(secours), {
            triggeringPrincipal: auteur || Services.scriptSecurityManager.createNullPrincipal({}),
          });
          return;
        }
      }
    } catch (e) {
      console.error(e);
    }
    return proto.sailfishOrigine.apply(this, arguments);
  };
})();

/* The ambience can change while Firefox runs: the launcher keeps
   ambiance.css up to date (suivi_ambiance.py), and its variables are copied
   here onto the window, where they take precedence over the style sheet
   loaded at start. */
(function () {
  let dernier = null;
  async function suivre() {
    try {
      const texte = await (await fetch("resource://sailfish/ambiance.css?" + Date.now())).text();
      if (texte == dernier) {
        return;
      }
      const premier = dernier === null;
      dernier = texte;
      if (premier) {
        return; // what the style sheet already says
      }
      for (const [, nom, valeur] of texte.matchAll(/(--sf-[a-z-]+):\s*([^;]+);/g)) {
        document.documentElement.style.setProperty(nom, valeur.trim());
      }
      const sombre = /sombre:\s*([01])/.exec(texte);
      if (sombre) {
        Services.prefs.setIntPref("ui.systemUsesDarkTheme", Number(sombre[1]));
      }
    } catch (e) {}
  }
  suivre();
  const horloge = setInterval(suivre, 3000);
  window.addEventListener("unload", () => clearInterval(horloge), { once: true });
})();

/* One window only. A popup window (opened by a page or an extension, or
   brought back by the session) has no bars but the address: unusable on a
   phone. Its tabs move to the main window, which closes it. */
(function () {
  if (window.toolbar.visible) {
    return;
  }
  const prive = PrivateBrowsingUtils.isWindowPrivate(window);
  const principale = () =>
    BrowserWindowTracker.orderedWindows.find(
      f => f != window && !f.closed && f.toolbar.visible && PrivateBrowsingUtils.isWindowPrivate(f) == prive
    );
  function reunir() {
    const cible = principale();
    if (!cible) {
      return;
    }
    try {
      for (const onglet of [...gBrowser.tabs]) {
        cible.gBrowser.adoptTab(onglet, { selectTab: true });
      }
      cible.focus();
    } catch (e) {
      console.error("sailfish.js", "fenêtre unique", e);
    }
  }
  // (the session, when it restores this window, fills it after its start)
  window.delayedStartupPromise.then(() => setTimeout(reunir, 800));
})();
