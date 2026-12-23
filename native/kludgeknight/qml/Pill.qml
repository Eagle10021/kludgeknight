import QtQuick
import QtQuick.Controls

Button {
    id: pill
    property bool chosen: false
    padding: 9
    leftPadding: 16
    rightPadding: 16
    hoverEnabled: true
    font.pixelSize: 14
    contentItem: Text {
        text: pill.text
        font: pill.font
        color: pill.chosen ? "#3a1524" : "#f3dfe5"
        opacity: pill.enabled ? 1 : 0.4
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
    }
    background: Rectangle {
        radius: pill.chosen || pill.down ? 12 : height / 2
        color: pill.chosen ? "#ffb7cd" : pill.hovered ? "#4a2f3b" : "#38232d"
        border.width: pill.visualFocus ? 2 : 0
        border.color: "#ffffff"
        Behavior on radius { NumberAnimation { duration: 180; easing.type: Easing.OutBack } }
        Behavior on color { ColorAnimation { duration: 120 } }
    }
}
