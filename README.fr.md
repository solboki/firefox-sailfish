# Firefox sur Sailfish OS (adaptation Flatpak)

*[English](README.md)*

Ce projet fait tourner le **Firefox officiel de Flathub, non modifié**, sur
Sailfish OS, avec une interface adaptée au téléphone et au style Sailfish.
Il ne contient aucun code de Firefox : seulement ce qu'il faut autour.

Projet indépendant, sans lien avec Mozilla ni Jolla. Firefox est une marque de
la Fondation Mozilla.

## Ce que ça apporte

- **Relais Wayland** (`wl-relais.py`) entre Firefox et Lipstick : Firefox
  démarre (Lipstick n'offre que `wl_compositor` v3), le tactile et le clavier
  virtuel Sailfish (Maliit) fonctionnent, les menus réagissent aux appuis, la
  vignette apparaît dans l'écran des applications.
- **Interface mobile au style Sailfish** : barre unique en bas, couleurs de
  l'ambiance courante, police Sail Sans, menu compact, panneau « Voir
  davantage », pages internes réduites.
- **Barres configurables** : appui long sur la barre pour choisir et ordonner
  les boutons de la barre principale et d'une barre supplémentaire escamotable
  (glisser vers le haut sur la barre), dont un bouton « Traduire ».
- **Ouverture des liens** : Firefox est proposé par Sailfish parmi les
  navigateurs ; un lien s'ouvre dans un nouvel onglet si Firefox tourne déjà.

## Prérequis

- Sailfish OS sur aarch64 (mis au point sur Sailfish OS 5.2).
- `flatpak` et `flatpak-runner` (paquets de rinigus, dépôt OBS
  `home:rinigus:flatpak`), `python3-dbus`, `python3-gobject`. C'est la seule
  étape qui demande root (`devel-su`).

## Installation

```sh
git clone https://github.com/solboki/firefox-sailfish ~/src/firefox-sailfish
cd ~/src/firefox-sailfish
./install.sh
```

Le script installe Firefox depuis Flathub pour l'utilisateur (`--user`),
prépare l'extension graphique du téléphone, puis crée les lanceurs. Le dossier
cloné doit rester en place. Mise à jour : `git pull`, puis relancer Firefox.
Retrait : `./install.sh --desinstaller`.

## Fonctionnement

| Fichier | Rôle |
| --- | --- |
| `firefox-sailfish` | lanceur : prépare le profil, démarre le relais puis Firefox |
| `wl-relais.py`, `maliit_pont.py` | relais Wayland et pont vers le clavier Sailfish |
| `preparer_profil.py` | à chaque lancement : préférences, feuilles de style, couleurs de l'ambiance, associations de liens |
| `profil/userChrome.css`, `profil/userContent.css` | style de l'interface et des pages internes |
| `profil/langues.js` | traductions des libellés ajoutés (langue de l'interface de Firefox) |
| `profil/sailfish.js` | menus et barres ; chargé par l'autoconfig (`profil/autoconfig.js`, `profil/sailfish.cfg`) installée dans une extension Flatpak locale |
| `ouvrir-lien` | ouverture d'un lien par Sailfish |
| `suivi_volume.py` | fait suivre au son de Firefox le volume des médias de Sailfish (touches de volume) |
| `marionette.py`, `appui`, `ecouteurs.js` | outils de diagnostic |

L'échelle d'affichage est calculée d'après la largeur de l'écran (page de
375 points de large) ; `FIREFOX_SAILFISH_ECHELLE=2.5` force une autre valeur.
`WL_RELAIS_DEBUG=1` rend le relais bavard. Les commentaires du code sont en
anglais ; les identifiants et les messages du journal restent en français.

## Limites connues

- Testé sur un seul modèle de téléphone.
- Libellés ajoutés traduits en 12 langues (`profil/langues.js`) ; les traductions
  autres que le français n'ont pas été relues par des locuteurs natifs.
- Mode paysage non traité ; prédiction de mots du clavier désactivée.
- Pas de synthèse vocale.
- Le mode « Personnaliser la barre d'outils » de Firefox est remplacé par le
  panneau de choix des boutons.

## Réalisation

Le code a été écrit avec l'aide d'un assistant IA (Claude Fable, d'Anthropic),
qui travaillait sur le téléphone lui-même sous la direction de l'auteur, et
testé par l'auteur au quotidien. Relectures et corrections bienvenues.

## Licence

[Mozilla Public License 2.0](LICENSE).
