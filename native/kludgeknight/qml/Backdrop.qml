import QtQuick

// The picture, faded into the background colour, with sparkles that drift up and twinkle
Item {
    id: backdrop
    property var look
    property bool moving: true
    clip: true
    Rectangle { anchors.fill: parent; color: backdrop.look.background }
    Image {
        id: art
        source: backdrop.look.art
        visible: status === Image.Ready
        // Slightly oversized, so a dark strip along the picture's bottom is cropped off
        height: parent.height * 1.05
        width: status === Image.Ready ? height * implicitWidth / implicitHeight : 0
        x: Math.max(parent.width - 165 - backdrop.look.artFocus * width, parent.width - width)
        sourceSize.height: 1100
        asynchronous: true
        smooth: true
        mipmap: true
    }
    // Softens the picture's left edge when it does not reach across the window
    Rectangle {
        x: art.x - 1
        width: art.width * 0.45
        height: parent.height
        visible: art.visible && art.x > 0
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: backdrop.look.background }
            GradientStop { position: 1; color: Qt.alpha(backdrop.look.background, 0) }
        }
    }
    Rectangle {
        anchors.fill: parent
        visible: art.visible
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: backdrop.look.background }
            GradientStop { position: 0.45; color: Qt.alpha(backdrop.look.background, 0.72) }
            GradientStop { position: 0.8; color: Qt.alpha(backdrop.look.background, 0.12) }
            GradientStop { position: 1; color: Qt.alpha(backdrop.look.background, 0) }
        }
    }
    Repeater {
        model: 26
        Item {
            id: mote
            required property int index
            readonly property bool animal: backdrop.look.sprites.length > 0 && index % 5 === 0
            readonly property real seed: (index * 0.618034) % 1
            property real t: 0
            x: seed * backdrop.width + 26 * Math.sin((t + seed) * Math.PI * 4)
            y: backdrop.height * (1.05 - 1.15 * ((t + index * 0.37) % 1))
            opacity: Math.sin(Math.PI * ((t + index * 0.37) % 1)) * (animal ? 0.75 : 0.6)
            NumberAnimation on t {
                from: 0; to: 1; loops: Animation.Infinite; duration: 16000 + mote.index * 900
                paused: !backdrop.moving
            }
            Spark {
                visible: !mote.animal
                width: 5 + mote.index % 5 * 3
                tint: backdrop.look.sparks[mote.index % backdrop.look.sparks.length]
                opacity: 0.55 + 0.45 * Math.sin(mote.t * Math.PI * 2 * (9 + mote.index % 7) + mote.index)
            }
            Item {
                visible: mote.animal
                width: 34
                height: 34
                clip: true
                Image {
                    source: mote.animal ? backdrop.look.sprites[Math.floor(mote.index / 5) % backdrop.look.sprites.length] : ""
                    readonly property int frames: Math.max(1, Math.round(implicitWidth / Math.max(1, implicitHeight)))
                    height: 34
                    width: 34 * frames
                    x: -34 * (Math.floor(mote.t * 170) % frames)
                    smooth: true
                }
            }
        }
    }
}
