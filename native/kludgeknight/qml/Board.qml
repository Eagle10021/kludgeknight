import QtQuick
import QtQuick.Effects

// The keyboard: shows remapped keys, acts out the lighting effect, and lights the keys that are pressed
Rectangle {
    id: board
    property var look
    property string page
    property int selected: -1
    property bool moving: true
    signal picked(int index, real x, real y)

    readonly property real unit: (width - 40) / kk.size.w
    readonly property string kind: kindOf(kk.lighting.mode)
    readonly property bool animated: kind !== "steady" && kind !== "touch"
    property real now: 0
    property var touched: ({})

    // The keyboard's own animations can't be read, so these only resemble them
    function kindOf(mode) {
        const name = (kk.effects.find(e => e.id === mode)?.name ?? "").toLowerCase()
        if (/shadow|flash|brilliant|reaction/.test(name)) return "touch"
        if (/breath|respire/.test(name)) return "breath"
        if (/ripple|raindrop|dripping/.test(name)) return "ripple"
        if (/star/.test(name)) return "stars"
        if (/snake|marquee|horse|scan/.test(name)) return "snake"
        if (/windmill|storm|wheel|roulette/.test(name)) return "spin"
        if (/stream|wave|ambi|diagonal|neon|waterfall|rich/.test(name)) return "wave"
        return "steady"
    }
    function shine(key) {
        const speed = 0.5 + kk.lighting.speed * 0.28, t = now * speed
        const x = (key.x + key.w / 2) / kk.size.w, y = (key.y + key.h / 2) / kk.size.h
        switch (kind) {
        case "touch": return 0
        case "breath": return 0.5 - 0.5 * Math.cos(t * 2.2)
        case "wave": return Math.pow(0.5 + 0.5 * Math.sin((x * 1.5 + y * 0.3) * 6.28 - t * 3), 1.6)
        case "ripple": return Math.pow(0.5 + 0.5 * Math.sin(Math.hypot((x - 0.5) * 3.2, y - 0.5) * 7 - t * 4), 2)
        case "stars": return Math.pow(Math.max(0, Math.sin(t * 1.7 + key.index * 2.4)), 6)
        case "snake": {
            const row = Math.min(4, Math.floor(y * 5)), along = (row + (row % 2 ? 1 - x : x)) / 5
            return Math.max(0, 1 - ((t * 0.28 - along) % 1 + 1) % 1 * 4)
        }
        case "spin": return Math.pow(0.5 + 0.5 * Math.sin(Math.atan2(y - 0.5, (x - 0.5) * 3.2) * 2 - t * 3), 2)
        }
        return 1
    }

    implicitHeight: kk.size.h * unit + 40
    radius: 24
    color: look.panel
    border.width: 1
    border.color: Qt.alpha(look.accent, 0.35)

    Timer {
        running: board.moving && board.animated && !kk.playing && !kk.glow
        interval: 33
        repeat: true
        onTriggered: board.now += interval / 1000
    }
    Connections {
        target: kk
        function onPressed(index) {
            for (let i = 0; i < caps.count; i++)
                if (caps.itemAt(i).modelData.index === index) caps.itemAt(i).touch()
        }
    }

    Repeater {
        id: caps
        model: kk.keys
        Item {
            id: key
            required property var modelData
            required property int index
            readonly property string changed: kk.mappings[modelData.index] ?? ""
            readonly property bool chosen: board.page === "Keys" && board.selected === modelData.index
            property real flash: 0
            property real arrive: board.look.calm ? 1 : 0
            readonly property real lit: Math.max(flash, kk.playing || kk.glow
                ? (kk.levels[modelData.index] ?? 0) : board.shine(modelData) * kk.lighting.brightness / 5 * (board.page === "Keys" ? 0.45 : 1))
            function touch() { fade.restart(); if (!board.look.calm) board.picked(-1, x + width / 2, y + height / 2) }

            x: 20 + modelData.x * board.unit + 2
            y: 20 + modelData.y * board.unit + 2 + (1 - arrive) * 26 + flash * 3
            width: modelData.w * board.unit - 1
            height: modelData.h * board.unit - 1
            opacity: arrive
            scale: mouse.containsMouse ? 1.07 : 1
            z: mouse.containsMouse ? 1 : 0
            Behavior on scale { NumberAnimation { duration: 220; easing.type: Easing.OutBack; easing.overshoot: 3 } }
            NumberAnimation on flash { id: fade; running: false; from: 1; to: 0; duration: 1100; easing.type: Easing.InQuad }
            SequentialAnimation on arrive {
                running: !board.look.calm
                PauseAnimation { duration: 120 + key.modelData.x * 0.7 + key.modelData.y * 0.9 }
                NumberAnimation { to: 1; duration: 420; easing.type: Easing.OutBack }
            }

            RectangularShadow {
                anchors.fill: parent
                radius: 10
                blur: 20
                spread: 2
                color: Qt.alpha(board.look.glow, 0.85 * key.lit)
                visible: key.lit > 0.03
            }
            Rectangle {     // the cap's side
                anchors.fill: parent
                radius: key.chosen ? 14 : 9
                color: Qt.tint(Qt.darker(board.look.cap, 1.35), Qt.alpha(board.look.glow, 0.8 * key.lit))
                border.width: key.changed || key.chosen ? 2 : 1
                border.color: key.changed || key.chosen ? board.look.accent : Qt.alpha(board.look.accent, 0.18 + 0.6 * key.lit)
                Behavior on radius { NumberAnimation { duration: 200; easing.type: Easing.OutBack } }
            }
            Rectangle {     // and its top
                anchors.fill: parent
                anchors.margins: 3
                anchors.bottomMargin: 7
                radius: key.chosen ? 12 : 7
                gradient: Gradient {
                    GradientStop { position: 0; color: key.chosen ? Qt.lighter(board.look.accent, 1.12) : Qt.tint(board.look.capTop, Qt.alpha(board.look.glow, 0.75 * key.lit)) }
                    GradientStop { position: 1; color: key.chosen ? board.look.accent : Qt.tint(board.look.cap, Qt.alpha(board.look.glow, 0.6 * key.lit)) }
                }
                Rectangle { x: 6; y: 2; width: parent.width - 12; height: 1; color: Qt.alpha("#ffffff", 0.28) }
                Text {
                    anchors.fill: parent
                    anchors.margins: 1
                    text: key.changed || key.modelData.label
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                    fontSizeMode: Text.HorizontalFit
                    minimumPixelSize: 7
                    font.pixelSize: Math.min(14, Math.max(9, key.height * 0.29))
                    font.weight: Font.Medium
                    color: key.chosen || key.lit > 0.62 ? board.look.onAccent : board.look.text
                }
            }
            Spark {         // a rhinestone on some of the caps
                visible: key.index % 4 === 1
                width: 11
                x: parent.width - 9
                y: -3
                tint: board.look.sparks[key.index % board.look.sparks.length]
                SequentialAnimation on scale {
                    running: visible && !board.look.calm
                    paused: running && !board.moving
                    loops: Animation.Infinite
                    PauseAnimation { duration: key.index * 53 % 1700 }
                    NumberAnimation { from: 0.25; to: 1.1; duration: 420; easing.type: Easing.OutSine }
                    NumberAnimation { from: 1.1; to: 0.25; duration: 700; easing.type: Easing.InSine }
                    PauseAnimation { duration: 1700 - key.index * 53 % 1700 }
                }
            }
            MouseArea {
                id: mouse
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: board.page === "Keys" || board.page === "Custom" && kk.glow === "paint" ? Qt.PointingHandCursor : Qt.ArrowCursor
                onClicked: {
                    fade.restart()
                    board.picked(key.modelData.index, key.x + width / 2, key.y + height / 2)
                }
            }
        }
    }
}
