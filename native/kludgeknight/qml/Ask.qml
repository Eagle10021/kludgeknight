import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Dialog {
    id: ask
    property string text
    property string yes
    signal agreed()
    anchors.centerIn: parent
    width: 440
    modal: true
    padding: 24
    header: null
    background: Rectangle { radius: 24; color: kk.look.cap; border.color: Qt.alpha(kk.look.accent, 0.5) }
    contentItem: ColumnLayout {
        spacing: 14
        Text { text: ask.title; color: kk.look.text; font.pixelSize: 18 }
        Text {
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            text: ask.text
            color: kk.look.soft
            font.pixelSize: 14
        }
        RowLayout {
            Layout.alignment: Qt.AlignRight
            spacing: 8
            Pill { text: "Cancel"; onClicked: ask.close() }
            Pill { text: ask.yes; chosen: true; onClicked: { ask.close(); ask.agreed() } }
        }
    }
}
