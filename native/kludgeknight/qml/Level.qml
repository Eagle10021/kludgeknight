import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// A labelled slider with whole steps
RowLayout {
    id: level
    property string label
    property int from: 1
    property int to: 5
    property int value: 1
    property string shown: value
    signal picked(int value)
    spacing: 14
    Text { text: level.label; color: "#f3dfe5"; font.pixelSize: 14; Layout.preferredWidth: 90 }
    Slider {
        id: slider
        Layout.fillWidth: true
        from: level.from
        to: level.to
        stepSize: 1
        snapMode: Slider.SnapAlways
        value: level.value
        onMoved: level.picked(value)
        background: Rectangle {
            x: slider.leftPadding
            y: slider.topPadding + slider.availableHeight / 2 - 7
            width: slider.availableWidth
            height: 14
            radius: 7
            color: "#38232d"
            Rectangle { width: Math.max(14, slider.visualPosition * parent.width); height: 14; radius: 7; color: "#ffb7cd" }
        }
        handle: Rectangle {
            x: slider.leftPadding + slider.visualPosition * (slider.availableWidth - width)
            y: slider.topPadding + slider.availableHeight / 2 - height / 2
            width: slider.pressed ? 5 : 8
            height: 32
            radius: 4
            color: "#fff4f7"
        }
    }
    Text { text: level.shown; color: "#cfb3bd"; font.pixelSize: 14; Layout.preferredWidth: 50 }
}
