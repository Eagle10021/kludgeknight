import QtQuick
import QtQuick.Controls

Button {
    id: pill
    property bool chosen: false
    readonly property var look: kk.look
    padding: 9
    leftPadding: 16
    rightPadding: 16
    hoverEnabled: true
    font.pixelSize: 14
    font.weight: chosen ? Font.DemiBold : Font.Normal
    scale: down ? 0.94 : hovered ? 1.05 : 1
    Behavior on scale { NumberAnimation { duration: 240; easing.type: Easing.OutBack; easing.overshoot: 2.5 } }
    contentItem: Text {
        text: pill.text
        font: pill.font
        color: pill.chosen ? pill.look.onAccent : pill.look.text
        opacity: pill.enabled ? 1 : 0.4
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
    }
    background: Rectangle {
        radius: pill.chosen || pill.down ? 12 : height / 2
        color: pill.chosen ? pill.look.accent : pill.hovered ? pill.look.capTop : pill.look.cap
        border.width: pill.visualFocus ? 2 : 1
        border.color: pill.visualFocus ? pill.look.text : Qt.alpha(pill.look.accent, pill.hovered ? 0.7 : 0.22)
        Behavior on radius { NumberAnimation { duration: 260; easing.type: Easing.OutBack } }
        Behavior on color { ColorAnimation { duration: 140 } }
        // a glint that runs across when the pointer arrives
        Item {
            anchors.fill: parent
            anchors.margins: 2
            clip: true
            Rectangle {
                id: glint
                property real t: 1
                width: 18
                height: parent.height * 2
                y: -parent.height / 2
                x: -30 + (parent.width + 60) * t
                rotation: 20
                visible: t < 1
                color: Qt.alpha("#ffffff", 0.35)
                NumberAnimation on t { id: run; running: false; from: 0; to: 1; duration: 420; easing.type: Easing.InOutQuad }
            }
        }
        Spark {
            visible: pill.chosen
            width: 13
            x: parent.width - 9
            y: -5
            tint: "#ffffff"
            SequentialAnimation on scale {
                running: pill.chosen && pill.visible && !pill.look.calm
                loops: Animation.Infinite
                NumberAnimation { from: 0.3; to: 1; duration: 700; easing.type: Easing.InOutSine }
                NumberAnimation { from: 1; to: 0.3; duration: 900; easing.type: Easing.InOutSine }
            }
        }
    }
    onHoveredChanged: if (hovered && !look.calm) run.restart()
}
