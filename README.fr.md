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
  virtuel Sailfish (Maliit) fonctionnent, suggestions de mots comprises, les menus réagissent aux appuis, la
  vignette apparaît dans l'écran des applications.
- **Interface mobile au style Sailfish** : barre unique en bas, couleurs de
  l'ambiance courante, police Sail Sans, menu compact, panneau « Voir
  davantage », pages internes réduites.
- **Barres configurables** : appui long sur la barre pour choisir et ordonner
  les boutons de la barre principale et d'une barre supplémentaire escamotable
  (glisser vers le haut sur la barre), dont un bouton « Traduire ». Les boutons des extensions y sont
  proposés aussi : un nouveau bouton va dans la barre supplémentaire, et son
  panneau prend la largeur de l'écran.
- **Démarrage** : Sailfish ne laisse jamais Firefox se fermer de lui-même, si
  bien que chaque démarrage affichait la page « restaurer la session ? ». Le
  choix fait dans les paramètres de Firefox (Général, Démarrage, « Ouvrir les
  fenêtres et onglets précédents ») décide à la place : les onglets reviennent
  sans question, ou la page d'accueil s'ouvre.
- **Mode paysage** : Sailfish ne fait pas pivoter la fenêtre de Firefox, le
  relais s'en charge : l'interface, clavier compris, suit la tenue du
  téléphone (sauf si le verrouillage d'orientation de Sailfish est actif), un
  bouton « Paysage / portrait » la maintient en paysage, et le bouton plein écran d'un site affiche son lecteur en
  paysage, en plein écran (un bouton « Vidéo en paysage » fait de même pour
  les vidéos sans ce bouton). Une vidéo en plein écran est dessinée aux deux
  tiers de la taille de l'écran puis agrandie par le relais, pour tenir sa
  cadence, et l'écran reste allumé pendant la lecture.
- **Ouverture des liens** : Firefox est proposé par Sailfish parmi les
  navigateurs ; un lien s'ouvre dans un nouvel onglet si Firefox tourne déjà.
- **Liens vers d'autres applications** : `tel:`, `mailto:` et les liens
  d'applications (Android comprises, par exemple le retour vers une application
  après une connexion sur une page web) sont remis à Sailfish ; une page qui en
  ouvre un d'elle-même demande d'abord confirmation.

## Prérequis

- Sailfish OS sur aarch64 (mis au point sur Sailfish OS 5.2).
- `flatpak` (paquet de rinigus, dépôt OBS `home:rinigus:flatpak`). Sailfish
  ne le fournit pas : voir l'avertissement ci-dessous. Flatpak Runner n'est
  pas nécessaire.

> **À lire avant d'installer : un dépôt de logiciels est ajouté à votre
> téléphone.** Firefox fonctionne grâce à Flatpak, qui ne fait pas partie de
> Sailfish OS. Si Flatpak manque, le premier démarrage de l'application
> **demande votre accord**, puis ajoute le dépôt de rinigus
> (`https://repo.sailfishos.org/obs/home:/rinigus:/flatpak/`) aux sources de
> logiciels du téléphone et en installe le paquet `flatpak` et ses
> dépendances, en root. Rien n'est ajouté sans cet accord. Le dépôt et
> ces paquets **restent sur le téléphone**, et sont mis à jour par ce
> dépôt, même après la désinstallation de Firefox. Pour les retirer :
> `devel-su pkcon remove flatpak` et
> `devel-su ssu rr rinigus-flatpak`.

## Installation

Soit avec le paquet RPM de la
[dernière version](https://github.com/solboki/firefox-sailfish/releases/latest) :

```sh
devel-su pkcon install-local firefox-sailfish-*.rpm
```

Au premier démarrage, l'application propose d'installer Flatpak s'il manque
(voir l'avertissement ci-dessus). Pour le faire soi-même, avant le premier
démarrage :

```sh
devel-su ssu ar rinigus-flatpak https://repo.sailfishos.org/obs/home:/rinigus:/flatpak/sailfish_latest_aarch64/
devel-su pkcon refresh
devel-su pkcon install flatpak
```

Firefox lui-même est alors récupéré sur Flathub, pour l'utilisateur, au
premier démarrage.

Pour désinstaller : appui long sur l'icône dans la grille, ou Harpoon, ou
`devel-su pkcon remove firefox-sailfish`. Firefox lui-même (le Flatpak) est
retiré aussi ; le profil (marque-pages, mots de passe, historique) est
conservé, et `rm -rf ~/.var/app/org.mozilla.firefox` l'efface.

[![Ajouter à Harpoon](add-to-harpoon.png)](https://github.com/JuhaniLehtimaeki/Harpoon)

Avec [Harpoon](https://github.com/JuhaniLehtimaeki/Harpoon), scannez ce code
(ou ajoutez `https://github.com/solboki/firefox-sailfish`) pour installer le
paquet et suivre ses mises à jour.

Soit depuis un clone, sans root :

```sh
git clone https://github.com/solboki/firefox-sailfish ~/src/firefox-sailfish
cd ~/src/firefox-sailfish
./install.sh
```

Le script installe Firefox depuis Flathub pour l'utilisateur (`--user`),
prépare l'extension graphique du téléphone, puis crée les lanceurs. L'icône du
lanceur est celle de Firefox, mise à la forme des icônes Sailfish par
`flatpak-runner-icon` (téléchargé depuis
[solboki/flatpak-runner](https://github.com/solboki/flatpak-runner) s'il est
absent ; sans lui, l'icône d'origine est utilisée). Le dossier
cloné doit rester en place. Mise à jour : `git pull`, puis relancer Firefox.
Retrait : `./install.sh --desinstaller` (Firefox part aussi, le profil est conservé).

## Mises à jour de Firefox

Rien ne met à jour un Flatpak de lui-même sur Sailfish, et une nouvelle
version majeure de Firefox peut casser l'interface Sailfish. Le paquet
s'occupe donc des mises à jour de Firefox lui-même :

- **Les mises à jour mineures** (161.0.1 → 161.0.2 : correctifs de sécurité)
  sont proposées au démarrage de Firefox dès que Flathub les publie.
- **Une nouvelle version majeure** (161 → 162) est proposée une fois qu'une
  version de ce projet a été essayée avec elle, après mise à jour du paquet.
  Restée sans essai pendant trois semaines, elle est proposée quand même,
  avec un avertissement : la précédente ne reçoit plus de correctifs de
  sécurité.
- Firefox est **bloqué** dans Flatpak (`flatpak mask`), pour qu'un
  `flatpak update` lancé pour une autre application n'apporte pas une
  version non essayée.

La vérification a lieu au plus une fois par jour et demande à Flathub le
numéro de la dernière version ; la proposition s'affiche au démarrage
suivant, et « Plus tard » la repousse d'un jour.

Pour installer soi-même la dernière version, essayée ou non, fermer Firefox
et lancer `sh /usr/share/firefox-sailfish/mettre_a_jour.sh`. Pour gérer les
mises à jour seul (ni proposition ni blocage) :
`touch ~/.config/firefox-sailfish/mises-a-jour-libres` puis
`flatpak mask --user --remove org.mozilla.firefox`.

## Fonctionnement

| Fichier | Rôle |
| --- | --- |
| `firefox-sailfish` | lanceur : prépare le profil, démarre le relais puis Firefox |
| `wl-relais.py`, `maliit_pont.py` | relais Wayland et pont vers le clavier Sailfish |
| `preparer_profil.py` | à chaque lancement : préférences, feuilles de style, couleurs de l'ambiance, associations de liens |
| `profil/userChrome.css`, `profil/userContent.css` | style de l'interface et des pages internes |
| `rotation.py` | mode paysage du relais : Firefox dessine une fenêtre large, chaque image est tournée de 90° (avec pixman) avant d'être montrée par Sailfish |
| `profil/paysage/` | petite extension locale : la demande de plein écran d'une page fait remplir la fenêtre par sa vidéo, en paysage |
| `profil/langues.js` | traductions des libellés ajoutés (langue de l'interface de Firefox) |
| `profil/sailfish.js` | menus et barres ; chargé par l'autoconfig (`profil/autoconfig.js`, `profil/sailfish.cfg`) installée dans une extension Flatpak locale |
| `ouvrir-lien` | ouverture d'un lien par Sailfish |
| `preparer.sh`, `lanceur.sh`, `qml/`, `rpm/` | installation par utilisateur (Firefox depuis Flathub, lanceurs), écran de premier démarrage et spec du paquet RPM |
| `suivi_volume.py` | fait suivre au son de Firefox le volume des médias de Sailfish (touches de volume) |
| `suivi_ambiance.py` | fait suivre aux couleurs de Firefox un changement d'ambiance |
| `pilotes.sh` | copie les pilotes graphiques du téléphone dans une extension GL de Flatpak (script du Flatpak Runner de rinigus, embarqué ici) |
| `masquer_doublon.sh` | masque le second lanceur de Firefox que génère l'application « Flatpak », si elle est installée |
| `prerequis.sh` | installe Flatpak s'il manque, à la demande de l'écran de premier démarrage (service root du paquet) |
| `mise_a_jour.py`, `mettre_a_jour.sh`, `firefox-valide` | mises à jour de Firefox lui-même : quoi proposer, la mise à jour, la version essayée |
| `marionette.py`, `appui`, `ecouteurs.js`, `mesure_cadence.py` | outils de diagnostic |

L'échelle d'affichage est calculée d'après la largeur de l'écran (page de
375 points de large) ; `FIREFOX_SAILFISH_ECHELLE=2.5` force une autre valeur.
`WL_RELAIS_DEBUG=1` rend le relais bavard. Les commentaires du code sont en
anglais ; les identifiants et les messages du journal restent en français.

## Limites connues

- Testé sur un seul modèle de téléphone (Jolla Phone, Sailfish OS 5.2) ;
  aarch64 seulement, Flathub n'ayant pas de Firefox pour ARM 32 bits.
- Libellés ajoutés traduits en 12 langues (`profil/langues.js`) ; les traductions
  autres que le français n'ont pas été relues par des locuteurs natifs.
- Pas de synthèse vocale.
- Le mode « Personnaliser la barre d'outils » de Firefox est remplacé par le
  panneau de choix des boutons.

## Réalisation

Le code a été écrit avec l'aide d'un assistant IA (Claude Fable, d'Anthropic),
qui travaillait sur le téléphone lui-même sous la direction de l'auteur, et
testé par l'auteur au quotidien. Relectures et corrections bienvenues.

## Licence

[Mozilla Public License 2.0](LICENSE).
