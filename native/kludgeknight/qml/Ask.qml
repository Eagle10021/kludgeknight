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
    background: Rectangle { radius: 24; color: "#38232d" }
    contentItem: ColumnLayout {
        spacing: 14
        Text { text: ask.title; color: "#fff4f7"; font.pixelSize: 18 }
        Text {
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            text: ask.text
            color: "#cfb3bd"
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
