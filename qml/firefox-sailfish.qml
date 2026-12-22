// Screen of the RPM package, shown by the launcher before Firefox.
// First start: Firefox is fetched from Flathub for the user (several hundred
// megabytes), which takes a few minutes; the screen shows the progress.
// If Flatpak itself is missing, the screen first asks before installing it.
// Later: when an update of Firefox is to be offered (mise_a_jour.py), the
// screen asks, then shows the progress the same way.
// It closes by itself and lets the launcher start Firefox.
import QtQuick 2.0
import Sailfish.Silica 1.0
import io.thp.pyotherside 1.5

ApplicationWindow {
    id: fenetre
    property bool fr: Qt.locale().name.substring(0, 2) === "fr"
    property bool echec: false
    property bool travail: false
    property var offre: ({})          // update offered; empty at the first start
    property bool maj: offre.version !== undefined
    property bool manque: false       // Flatpak is not installed
    property bool echecPrerequis: false
    property bool question: (maj || manque) && !travail && !echec
    property string commandes: "devel-su ssu ar rinigus-flatpak https://repo.sailfishos.org/obs/home:/rinigus:/flatpak/sailfish_latest_aarch64/\ndevel-su pkcon refresh\ndevel-su pkcon install flatpak"
    property string ligne: ""

    function texte() {
        if (echecPrerequis)
            return fr ? "Flatpak n'a pas pu être installé. Vérifiez la connexion, ou installez-le depuis le Terminal avec les commandes ci-dessous, puis relancez Firefox."
                      : "Flatpak could not be installed. Check the connection, or install it from the Terminal with the commands below, then start Firefox again."
        if (manque && !travail)
            return fr ? "Firefox a besoin de Flatpak, qui n'est pas installé sur ce téléphone."
                      : "Firefox needs Flatpak, which is not installed on this phone."
        if (echec)
            return maj
                ? (fr ? "La mise à jour a échoué. Vérifiez la connexion et l'espace libre ; elle sera proposée de nouveau."
                      : "The update failed. Check the connection and the free space; it will be offered again.")
                : (fr ? "L'installation a échoué. Vérifiez la connexion et l'espace libre, puis relancez Firefox."
                      : "The installation failed. Check the connection and the free space, then start Firefox again.")
        if (!maj)
            return fr ? "Premier lancement : installation de Firefox depuis Flathub. Cela prend quelques minutes, gardez cette fenêtre ouverte."
                      : "First start: installing Firefox from Flathub. This takes a few minutes, keep this window open."
        if (travail)
            return fr ? "Mise à jour de Firefox. Cela prend quelques minutes, gardez cette fenêtre ouverte."
                      : "Updating Firefox. This takes a few minutes, keep this window open."
        return fr ? "Firefox " + offre.version + " est disponible (version installée : " + offre.installee + ")."
                  : "Firefox " + offre.version + " is available (installed version: " + offre.installee + ")."
    }

    initialPage: Component {
        Page {
            SilicaFlickable {
                anchors.fill: parent
                contentHeight: colonne.height
                Column {
                    id: colonne
                    width: parent.width
                    spacing: Theme.paddingLarge
                    PageHeader { title: "Firefox" }
                    Label {
                        x: Theme.horizontalPageMargin
                        width: parent.width - 2 * x
                        wrapMode: Text.Wrap
                        color: Theme.highlightColor
                        text: fenetre.texte()
                    }
                    Label {
                        x: Theme.horizontalPageMargin
                        width: parent.width - 2 * x
                        wrapMode: Text.Wrap
                        visible: fenetre.question
                        font.pixelSize: Theme.fontSizeSmall
                        color: Theme.secondaryHighlightColor
                        text: fenetre.manque
                            ? (fenetre.fr ? "« Installer » ajoute le dépôt de logiciels de rinigus (repo.sailfishos.org, home:rinigus:flatpak) aux sources de ce téléphone, puis installe le paquet flatpak et ses dépendances. Ils resteront installés, et mis à jour par ce dépôt, même si Firefox est désinstallé."
                                          : "\"Install\" adds rinigus's software repository (repo.sailfishos.org, home:rinigus:flatpak) to this phone's sources, then installs the package flatpak and its dependencies. They stay installed, and updated from that repository, even if Firefox is uninstalled.")
                            : fenetre.offre.avertir
                            ? (fenetre.fr ? "Cette version n'a pas encore été essayée avec l'interface Sailfish : une partie de l'interface peut mal fonctionner. La version installée ne reçoit plus de correctifs de sécurité."
                                          : "This version has not been tested with the Sailfish interface yet: part of the interface may misbehave. The installed version no longer gets security fixes.")
                            : (fenetre.fr ? "Elle apporte des correctifs de sécurité. Vos onglets et réglages sont conservés."
                                          : "It brings security fixes. Your tabs and settings are kept.")
                    }
                    BusyIndicator {
                        anchors.horizontalCenter: parent.horizontalCenter
                        size: BusyIndicatorSize.Large
                        running: !fenetre.echec && !fenetre.question
                        visible: running
                    }
                    Label {
                        x: Theme.horizontalPageMargin
                        width: parent.width - 2 * x
                        wrapMode: Text.Wrap
                        font.pixelSize: Theme.fontSizeSmall
                        color: Theme.secondaryColor
                        text: fenetre.echecPrerequis ? fenetre.commandes + "\n\n" + fenetre.ligne : fenetre.ligne
                    }
                    Button {
                        anchors.horizontalCenter: parent.horizontalCenter
                        visible: fenetre.question && fenetre.manque
                        text: fenetre.fr ? "Installer" : "Install"
                        onClicked: {
                            fenetre.travail = true
                            python.call("premier.installer_prerequis", [])
                        }
                    }
                    Button {
                        anchors.horizontalCenter: parent.horizontalCenter
                        visible: fenetre.question && fenetre.manque
                        text: fenetre.fr ? "Annuler" : "Cancel"
                        onClicked: Qt.quit()
                    }
                    Button {
                        anchors.horizontalCenter: parent.horizontalCenter
                        visible: fenetre.question && fenetre.maj
                        text: fenetre.fr ? "Mettre à jour" : "Update"
                        onClicked: {
                            fenetre.travail = true
                            python.call("premier.mettre_a_jour", [fenetre.offre.commit])
                        }
                    }
                    Button {
                        anchors.horizontalCenter: parent.horizontalCenter
                        visible: fenetre.question && fenetre.maj
                        text: fenetre.fr ? "Plus tard" : "Later"
                        onClicked: python.call("premier.reporter", [], function () { Qt.quit() })
                    }
                    Button {
                        anchors.horizontalCenter: parent.horizontalCenter
                        visible: fenetre.echec
                        text: fenetre.fr ? "Fermer" : "Close"
                        onClicked: Qt.quit()
                    }
                }
            }
        }
    }

    Python {
        id: python
        Component.onCompleted: {
            addImportPath(Qt.resolvedUrl("."))
            setHandler("ligne", function (l) { fenetre.ligne = l })
            setHandler("fin", function (code) {
                if (code === 0) Qt.quit()
                else { fenetre.echecPrerequis = code === 2; fenetre.echec = true }
            })
            importModule("premier", function () {
                call("premier.offre", [], function (o) {
                    fenetre.offre = o
                    if (o.version !== undefined) {
                        if (o.directe) {
                            fenetre.travail = true
                            call("premier.mettre_a_jour", [o.commit])
                        }
                        return
                    }
                    call("premier.prerequis", [], function (presents) {
                        if (presents) {
                            fenetre.travail = true
                            call("premier.lancer", [])
                        } else {
                            fenetre.manque = true
                        }
                    })
                })
            })
        }
        onError: { fenetre.ligne = traceback; fenetre.echec = true }
    }
}
