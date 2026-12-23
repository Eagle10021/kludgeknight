import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts

ApplicationWindow {
    id: window
    visible: true
    width: 1240
    height: 760
    minimumWidth: 720
    minimumHeight: 560
    title: "Kludge Knight"
    color: look.background

    readonly property var look: kk.look
    readonly property bool lively: active && visibility !== Window.Minimized && !look.calm

    property string page: "Keys"
    property int selected: -1
    property string video
    property var afterWarning: null
    readonly property var effect: kk.effects.find(e => e.id === kk.lighting.mode)
    readonly property var selectedKey: kk.keys.find(k => k.index === selected)

    // The first change replaces everything set up with other software, so it is confirmed once
    function changeKeys(action) {
        if (kk.keysSent) { action(); return }
        afterWarning = action
        warning.open()
    }

    Connections {
        target: kk
        function onMessage(text) { toast.show(text) }
    }

    Backdrop {
        anchors.fill: parent
        look: window.look
        moving: window.lively
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 24
        anchors.rightMargin: window.look.art && window.width > 1100 ? 300 : 24  // leaves the picture's subject in view
        spacing: 18

        RowLayout {
            spacing: 8
            Column {
                Layout.fillWidth: true
                Row {
                    spacing: 10
                    Text { text: kk.name; color: window.look.text; font.pixelSize: 24; font.weight: Font.Bold }
                    Repeater {
                        model: 3
                        Spark {
                            id: gem
                            required property int index
                            width: 18 - index * 4
                            anchors.verticalCenter: parent.verticalCenter
                            tint: window.look.sparks[index % window.look.sparks.length]
                            RotationAnimation on rotation {
                                running: !window.look.calm
                                paused: running && !window.lively
                                from: 0; to: 360; loops: Animation.Infinite; duration: 6000 + gem.index * 2500
                            }
                        }
                    }
                }
                Text {
                    text: !kk.connected ? "Not plugged in. It needs the USB cable; Bluetooth can't change settings."
                        : !kk.allowed ? "Plugged in, but this user may not change it yet: run install.sh"
                        : kk.playing ? "Playing " + kk.playing
                        : kk.glow ? "Plugged in · " + kk.customEffects.find(e => e.id === kk.glow)?.name : "Plugged in"
                    color: window.look.soft
                    font.pixelSize: 14
                }
            }
            Repeater {
                model: ["Keys", "Lighting", ...(kk.canGlow ? ["Custom"] : []), ...(kk.canPlay ? ["Video"] : [])]
                Pill {
                    required property string modelData
                    text: modelData
                    chosen: window.page === modelData
                    onClicked: window.page = modelData
                }
            }
        }

        Board {
            id: board
            Layout.fillWidth: true
            look: window.look
            page: window.page
            selected: window.selected
            moving: window.lively
            onPicked: (index, x, y) => {
                if (index >= 0 && window.page === "Keys") window.selected = window.selected === index ? -1 : index
                if (index >= 0 && window.page === "Custom" && kk.glow === "paint") kk.paint(index)
                if (!window.look.calm) burst.at(board.mapToItem(burst, x, y).x, board.mapToItem(burst, x, y).y)
            }
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.fillHeight: true
            radius: 24
            color: window.look.panel
            border.width: 1
            border.color: Qt.alpha(window.look.accent, 0.25)
        StackLayout {
            id: pages
            anchors.fill: parent
            anchors.margins: 16
            transform: Translate { id: slide }
            onCurrentIndexChanged: if (!window.look.calm) enter.restart()
            ParallelAnimation {
                id: enter
                NumberAnimation { target: slide; property: "y"; from: 28; to: 0; duration: 380; easing.type: Easing.OutBack }
                NumberAnimation { target: pages; property: "opacity"; from: 0; to: 1; duration: 220 }
            }
            currentIndex: ["Keys", "Lighting", "Custom", "Video"].indexOf(window.page)

            // Keys
            ColumnLayout {
                spacing: 12
                RowLayout {
                    Text {
                        Layout.fillWidth: true
                        text: window.selectedKey ? window.selectedKey.name + " sends…" : "Click a key to change what it sends"
                        color: window.look.text
                        font.pixelSize: 18
                    }
                    Pill {
                        text: "Reset this key"
                        visible: window.selected in kk.mappings
                        onClicked: window.changeKeys(() => kk.clearKey(window.selected))
                    }
                    Pill {
                        text: "Reset every key"
                        onClicked: window.changeKeys(() => kk.clearKeys())
                    }
                }
                ScrollView {
                    id: picker
                    visible: window.selectedKey !== undefined
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    contentWidth: availableWidth
                    clip: true
                    Column {
                        width: picker.availableWidth
                        spacing: 10
                        Repeater {
                            model: kk.codes
                            Column {
                                id: group
                                required property var modelData
                                width: parent.width
                                spacing: 6
                                Text { text: group.modelData.category; color: window.look.soft; font.pixelSize: 13 }
                                Flow {
                                    width: parent.width
                                    spacing: 6
                                    Repeater {
                                        model: group.modelData.codes
                                        Pill {
                                            required property var modelData
                                            text: modelData.label
                                            chosen: window.selectedKey !== undefined
                                                && (kk.mappings[window.selected] ? kk.mappings[window.selected] === modelData.short : window.selectedKey.name === modelData.label)
                                            onClicked: window.changeKeys(() => kk.mapKey(window.selected, modelData.fw))
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
                Item { Layout.fillHeight: true; visible: !picker.visible }
            }

            // Lighting
            ColumnLayout {
                spacing: 14
                Flow {
                    Layout.fillWidth: true
                    spacing: 6
                    Repeater {
                        model: kk.effects
                        Pill {
                            required property var modelData
                            text: modelData.name
                            chosen: !kk.glow && kk.lighting.known && kk.lighting.mode === modelData.id
                            onClicked: kk.light({mode: modelData.id})
                        }
                    }
                }
                Level {
                    label: "Brightness"
                    from: 0
                    Layout.fillWidth: true
                    value: kk.lighting.brightness
                    onPicked: value => kk.light({brightness: value})
                }
                Level {
                    label: "Speed"
                    Layout.fillWidth: true
                    visible: window.effect?.speed ?? false
                    value: kk.lighting.speed
                    onPicked: value => kk.light({speed: value})
                }
                Level {
                    label: "Lights off"
                    Layout.fillWidth: true
                    value: kk.lighting.sleep
                    shown: ["5 min", "10 min", "20 min", "30 min", "Never"][value - 1]
                    onPicked: value => kk.light({sleep: value})
                }
                Pill {
                    visible: window.effect?.color ?? false
                    text: "Colour #" + kk.lighting.color
                    onClicked: colors.open()
                }
                Item { Layout.fillHeight: true }
            }

            // Custom
            ColumnLayout {
                spacing: 14
                Flow {
                    Layout.fillWidth: true
                    spacing: 6
                    Repeater {
                        model: kk.customEffects
                        Pill {
                            required property var modelData
                            text: modelData.name
                            chosen: kk.glow === modelData.id
                            onClicked: chosen ? kk.stopGlow() : kk.setGlow({name: modelData.id})
                        }
                    }
                }
                Level {
                    label: "Brightness"
                    from: 0
                    Layout.fillWidth: true
                    value: kk.glowSettings.brightness
                    onPicked: value => kk.setGlow({brightness: value})
                }
                Level {
                    label: "Speed"
                    Layout.fillWidth: true
                    visible: kk.glow !== "paint"
                    value: kk.glowSettings.speed
                    onPicked: value => kk.setGlow({speed: value})
                }
                RowLayout {
                    visible: kk.glow === "paint"
                    Text {
                        Layout.fillWidth: true
                        text: "Click the keys above: dim, half, full, off."
                        color: window.look.text
                        font.pixelSize: 15
                    }
                    Pill { text: "Clear"; onClicked: kk.clearPaint() }
                }
                RowLayout {
                    visible: kk.glow === "message"
                    spacing: 8
                    TextField {
                        id: message
                        Layout.fillWidth: true
                        maximumLength: 80
                        placeholderText: "What should the keys spell?"
                        color: window.look.text
                        placeholderTextColor: window.look.soft
                        font.pixelSize: 15
                        leftPadding: 16
                        rightPadding: 16
                        topPadding: 9
                        bottomPadding: 9
                        background: Rectangle {
                            radius: height / 2
                            color: window.look.cap
                            border.width: message.activeFocus ? 2 : 1
                            border.color: Qt.alpha(window.look.accent, message.activeFocus ? 1 : 0.3)
                        }
                        onAccepted: if (text.trim()) kk.setGlow({name: "message", text: text})
                    }
                    Pill { text: "Spell it"; enabled: message.text.trim() !== ""; onClicked: message.accepted() }
                }
                Text {
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    text: kk.glow ? "Keeps going when this window is closed. Click the effect again to go back to the keyboard's own lighting."
                        : "Drawn by the computer, so these need the USB cable. Nothing is saved to the keyboard."
                    color: window.look.soft
                    font.pixelSize: 13
                }
                Item { Layout.fillHeight: true }
            }

            // Video
            ColumnLayout {
                spacing: 14
                RowLayout {
                    spacing: 8
                    Pill { text: "Choose a video"; onClicked: { files.currentFolder = kk.videoFolder(); files.open() } }
                    Text {
                        Layout.fillWidth: true
                        text: window.video ? decodeURIComponent(window.video.split("/").pop()) : "Silhouettes such as Bad Apple look best"
                        color: window.look.soft
                        elide: Text.ElideMiddle
                        font.pixelSize: 14
                    }
                    Pill {
                        text: "Preview here"
                        enabled: window.video !== "" && !kk.playing
                        onClicked: kk.play(window.video, false, options.values)
                    }
                    Pill {
                        text: kk.playing ? "Stop" : "Play on the keyboard"
                        chosen: true
                        enabled: window.video !== "" || kk.playing
                        onClicked: kk.playing ? kk.stop()  : kk.videoAccepted
                            ? kk.play(window.video, true, options.values) : wear.open()
                    }
                }
                Flow {
                    id: options
                    property var values: ({fit: "stretch"})
                    function set(name, value) { values = Object.assign({}, values, {[name]: value}) }
                    Layout.fillWidth: true
                    spacing: 6
                    Repeater {
                        model: [["stretch", "Stretch"], ["fill", "Crop to fill"], ["fit", "Whole picture"]]
                        Pill {
                            required property var modelData
                            text: modelData[1]
                            chosen: options.values.fit === modelData[0]
                            onClicked: options.set("fit", modelData[0])
                        }
                    }
                    Item { width: 16; height: 1 }
                    Repeater {
                        model: [["contrast", "Only on or off"], ["invert", "Invert"], ["mute", "No sound"], ["loop", "Repeat"]]
                        Pill {
                            required property var modelData
                            text: modelData[1]
                            chosen: options.values[modelData[0]] ?? false
                            onClicked: options.set(modelData[0], !chosen)
                        }
                    }
                }
                Text {
                    text: "Videos in Videos/Keyboard also show up in Longarm. Changes to the options apply to the next start."
                    color: window.look.soft
                    font.pixelSize: 13
                }
                Item { Layout.fillHeight: true }
            }
        }
        }
    }

    Row {   // themes, and a switch that stops all movement
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.margins: 24
        spacing: 8
        Repeater {
            model: kk.themes
            Rectangle {
                id: dot
                required property var modelData
                readonly property bool chosen: window.look.theme === modelData.id
                width: 34
                height: 34
                radius: chosen ? 11 : 17
                color: modelData.cap
                border.width: chosen ? 3 : 2
                border.color: modelData.accent
                Behavior on radius { NumberAnimation { duration: 260; easing.type: Easing.OutBack } }
                Spark { anchors.centerIn: parent; width: 16; tint: dot.modelData.accent }
                HoverHandler { id: over; cursorShape: Qt.PointingHandCursor }
                TapHandler { onTapped: { kk.pickTheme(dot.modelData.id); if (!window.look.calm) burst.at(dot.parent.x + dot.x + 17, dot.parent.y + 17) } }
                ToolTip.visible: over.hovered
                ToolTip.text: modelData.title
            }
        }
        Pill { text: window.look.calm ? "Sparkle" : "Calm"; onClicked: kk.setCalm(!window.look.calm) }
    }

    Burst {
        id: burst
        anchors.fill: parent
        sparks: window.look.sparks
    }

    FileDialog {
        id: files
        title: "Choose a video"
        nameFilters: ["Videos (*.mp4 *.mkv *.webm *.mov *.avi *.gif *.m4v)"]
        onAccepted: window.video = selectedFile
    }

    ColorDialog {
        id: colors
        onAccepted: kk.light({color: selectedColor.toString().slice(-6)})
    }

    Ask {
        id: warning
        title: "Replace the keyboard's keymap?"
        text: "The keyboard can only take a whole keymap, and can't show the one it has. Keys you changed with other "
            + "software go back to their defaults, together with this change."
        yes: "Replace"
        onAgreed: window.afterWarning()
    }

    Ask {
        id: wear
        title: "Play on the keyboard?"
        text: kk.wear
        yes: "Play"
        onAgreed: { kk.acceptVideo(); kk.play(window.video, true, options.values) }
    }

    Rectangle {
        id: toast
        function show(text) { label.text = text; opacity = 1; hide.restart() }
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 24
        width: label.implicitWidth + 40
        height: 44
        radius: 22
        color: window.look.accent
        opacity: 0
        visible: opacity > 0
        Behavior on opacity { NumberAnimation { duration: 180 } }
        Text { id: label; anchors.centerIn: parent; color: window.look.onAccent; font.pixelSize: 14 }
        Timer { id: hide; interval: 4000; onTriggered: toast.opacity = 0 }
    }
}
