/* Firefox on Sailfish OS: landscape full screen, background script.

   Sailfish never rotates a window; the relay does it (rotation.py), when
   asked through the window title. Firefox's own full screen never completes
   here, so "full screen" is redefined: when a page asks for it (its
   player's full screen button), page.js makes the element fill the page,
   and the window is turned to landscape. The toolbar button does the same
   for the page's main video, for sites without a full screen button.

   This script coordinates the frames: the element fills its own frame and
   each frame up the chain fills its parent.
   While it lasts the window title gets an invisible prefix: on that signal
   sailfish.js hides Firefox's bars, and the relay shows the window in
   landscape. */
"use strict";

const PREFIXE = "\u2062";
const LECTURE = "\u2064"; // added while the video is playing: the relay keeps the screen on
let actif = null; // { onglet, fenetre }

const vers = (onglet, cadre, message) => browser.tabs.sendMessage(onglet, message, { frameId: cadre });

async function quitter() {
  const a = actif;
  if (!a) {
    return;
  }
  actif = null;
  browser.tabs.sendMessage(a.onglet, { paysage: "quitter" }).catch(() => {}); // every frame
  browser.windows.update(a.fenetre, { titlePreface: "" }).catch(() => {});
}

// cadre: frame holding the element; quoi: "demande" (the element the page
// asked full screen for) or "video" (the frame's best video)
async function activer(onglet, cadre, quoi) {
  await quitter();
  const cadres = await browser.webNavigation.getAllFrames({ tabId: onglet.id });
  let courant = cadres.find(c => c.frameId == cadre);
  if (!courant || !(await vers(onglet.id, cadre, { paysage: "activer", quoi, tete: cadre == 0 }))) {
    return false;
  }
  while (courant.frameId != 0) {
    const parent = cadres.find(c => c.frameId == courant.parentFrameId);
    if (!parent) {
      break;
    }
    await vers(onglet.id, parent.frameId, { paysage: "activer", quoi: courant.frameId, tete: parent.frameId == 0 });
    courant = parent;
  }
  actif = { onglet: onglet.id, fenetre: onglet.windowId, joue: false };
  await browser.windows.update(onglet.windowId, { titlePreface: PREFIXE });
  vers(onglet.id, cadre, { paysage: "suivre" }).catch(() => {});
  return true;
}

// Toolbar button: the best video of the tab, all frames considered
async function bouton(onglet) {
  if (actif) {
    await quitter();
    return;
  }
  const cadres = await browser.webNavigation.getAllFrames({ tabId: onglet.id });
  let meilleur = null;
  await Promise.all(
    cadres.map(async cadre => {
      try {
        const { note } = await vers(onglet.id, cadre.frameId, { paysage: "chercher" });
        if (note > 0 && (!meilleur || note > meilleur.note)) {
          meilleur = { cadre: cadre.frameId, note };
        }
      } catch (e) {
        // frame where scripts are not allowed (about:, restricted sites…)
      }
    })
  );
  if (!meilleur || !(await activer(onglet, meilleur.cadre, "video"))) {
    vers(onglet.id, 0, { paysage: "annonce", texte: browser.i18n.getMessage("aucune") }).catch(() => {});
  }
}

browser.browserAction.onClicked.addListener(onglet => bouton(onglet).catch(console.error));
browser.runtime.onMessage.addListener((message, source) => {
  if (message?.paysage == "demande" && source.tab) {
    return activer(source.tab, source.frameId, "demande");
  }
  if (message?.paysage == "fini") {
    quitter();
  }
  if (message?.paysage == "lecture" && actif && source.tab?.id == actif.onglet && actif.joue != message.joue) {
    actif.joue = message.joue;
    browser.windows.update(actif.fenetre, { titlePreface: PREFIXE + (actif.joue ? LECTURE : "") }).catch(() => {});
  }
  return undefined;
});
browser.tabs.onActivated.addListener(() => quitter());
browser.tabs.onRemoved.addListener(id => {
  if (actif?.onglet == id) {
    quitter();
  }
});
browser.tabs.onUpdated.addListener(
  (id, changement) => {
    if (actif?.onglet == id && changement.status == "loading") {
      quitter();
    }
  },
  { properties: ["status"] }
);
