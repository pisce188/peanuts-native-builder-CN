// Developed by @davdxpx
import QtQuick
import QtQuick.Controls.Basic

// The device's Peanuts Native is the official one, signed with another key, so it cannot be updated in place. Asked before
// anything is downloaded or removed: a yes backs the app's folder on the device up to this PC, removes the official app and
// installs the Chinese edition. Any other answer changes nothing.
Popup {
    id: sheet

    readonly property var q: backend.setup.replace || ({})

    objectName: "replace"
    anchors.centerIn: Overlay.overlay
    width: Math.min(560, (parent ? parent.width : 560) - 40)
    padding: 24
    modal: true
    closePolicy: Popup.CloseOnEscape
    Overlay.modal: Rectangle { color: "#8C000000" }
    background: Rectangle { radius: 24; color: Look.card; border.color: Look.cardStroke; border.width: 1 }
    enter: Transition { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Look.enter } }
    onOpened: notNow.forceActiveFocus()
    onClosed: if (sheet.q.serial) backend.setup.replaceWith("")   // Escape: Not now

    property string shownFor: ""
    function follow() {
        const key = q.serial || ""
        if (key === shownFor)
            return
        shownFor = key
        key ? open() : close()
    }
    Component.onCompleted: follow()
    Connections {
        target: backend.setup
        function onChanged() { sheet.follow() }
    }

    contentItem: Column {
        spacing: 10
        Words { width: parent.width; text: Tr.t(sheet.q.title || ""); style: "heading"; Accessible.role: Accessible.Heading }
        Words { width: parent.width; color: Look.text2; text: Tr.t(sheet.q.detail || "") }
        Row {
            topPadding: 10
            spacing: 10
            anchors.right: parent.right
            Push { id: notNow; text: Tr.t("Not now"); kind: "soft"; onClicked: backend.setup.replaceWith("") }
            Push { text: Tr.t("Back up and replace"); kind: "primary"; onClicked: backend.setup.replaceWith(sheet.q.serial || "") }
        }
    }
}
