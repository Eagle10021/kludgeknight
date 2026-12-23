import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts

ApplicationWindow {
    id: window
    visible: true
    width: 980
    height: 720
    minimumWidth: 720
    minimumHeight: 560
    title: "Kludge Knight"
    color: "#1d1217"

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

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 24
        spacing: 18

        RowLayout {
            spacing: 8
            Column {
                Layout.fillWidth: true
                Text { text: kk.name; color: "#fff4f7"; font.pixelSize: 24; font.weight: Font.DemiBold }
                Text {
                    text: !kk.connected ? "Not plugged in. It needs the USB cable; Bluetooth can't change settings."
                        : !kk.allowed ? "Plugged in, but this user may not change it yet: run install.sh"
                        : kk.playing ? "Playing " + kk.playing : "Plugged in"
                    color: "#cfb3bd"
                    font.pixelSize: 14
                }
            }
            Repeater {
                model: kk.canPlay ? ["Keys", "Lighting", "Video"] : ["Keys", "Lighting"]
                Pill {
                    required property string modelData
                    text: modelData
                    chosen: window.page === modelData
                    onClicked: window.page = modelData
                }
            }
        }

        // The keyboard
        Rectangle {
            id: board
            Layout.fillWidth: true
            readonly property real unit: (width - 36) / kk.size.w
            implicitHeight: kk.size.h * unit + 36
            radius: 22
            color: "#2a1a21"
            Repeater {
                model: kk.keys
                Rectangle {
                    id: key
                    required property var modelData
                    readonly property string changed: kk.mappings[modelData.index] ?? ""
                    readonly property real lit: kk.playing ? (kk.levels[modelData.index] ?? 0) : kk.lighting.brightness / 5
                    readonly property bool chosen: window.page === "Keys" && window.selected === modelData.index
                    x: 18 + modelData.x * board.unit + 2
                    y: 18 + modelData.y * board.unit + 2
                    width: modelData.w * board.unit - 1
                    height: modelData.h * board.unit - 1
                    radius: chosen ? 14 : 8
                    color: chosen ? "#ffb7cd" : Qt.tint("#38232d", Qt.rgba(0.86, 0.95, 1, window.page === "Keys" ? 0.05 : 0.05 + 0.85 * lit))
                    border.width: changed ? 2 : 0
                    border.color: "#ffb7cd"
                    Behavior on radius { NumberAnimation { duration: 200; easing.type: Easing.OutBack } }
                    Text {
                        anchors.fill: parent
                        anchors.margins: 3
                        text: key.changed || key.modelData.label
                        horizontalAlignment: Text.AlignHCenter
                        verticalAlignment: Text.AlignVCenter
                        wrapMode: Text.WordWrap
                        elide: Text.ElideRight
                        maximumLineCount: 2
                        font.pixelSize: Math.min(14, Math.max(9, parent.height * 0.28))
                        color: key.chosen || (window.page !== "Keys" && key.lit > 0.45) ? "#3a1524" : "#f3dfe5"
                    }
                    MouseArea {
                        anchors.fill: parent
                        enabled: window.page === "Keys"
                        cursorShape: Qt.PointingHandCursor
                        onClicked: window.selected = key.chosen ? -1 : key.modelData.index
                    }
                }
            }
        }

        StackLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            currentIndex: ["Keys", "Lighting", "Video"].indexOf(window.page)

            // Keys
            ColumnLayout {
                spacing: 12
                RowLayout {
                    Text {
                        Layout.fillWidth: true
                        text: window.selectedKey ? window.selectedKey.label + " sends…" : "Click a key to change what it sends"
                        color: "#fff4f7"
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
                                Text { text: group.modelData.category; color: "#cfb3bd"; font.pixelSize: 13 }
                                Flow {
                                    width: parent.width
                                    spacing: 6
                                    Repeater {
                                        model: group.modelData.codes
                                        Pill {
                                            required property var modelData
                                            text: modelData.label
                                            chosen: window.selectedKey !== undefined
                                                && (kk.mappings[window.selected] ?? window.selectedKey.label) === modelData.label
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
                            chosen: kk.lighting.known && kk.lighting.mode === modelData.id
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

            // Video
            ColumnLayout {
                spacing: 14
                RowLayout {
                    spacing: 8
                    Pill { text: "Choose a video"; onClicked: { files.currentFolder = kk.videoFolder(); files.open() } }
                    Text {
                        Layout.fillWidth: true
                        text: window.video ? decodeURIComponent(window.video.split("/").pop()) : "Silhouettes such as Bad Apple look best"
                        color: "#cfb3bd"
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
                        model: [...(kk.rgb ? [["grey", "In-between levels"]] : []), ["invert", "Invert"], ["mute", "No sound"], ["loop", "Repeat"]]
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
                    color: "#cfb3bd"
                    font.pixelSize: 13
                }
                Item { Layout.fillHeight: true }
            }
        }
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
        color: "#ffd9e4"
        opacity: 0
        visible: opacity > 0
        Behavior on opacity { NumberAnimation { duration: 180 } }
        Text { id: label; anchors.centerIn: parent; color: "#3a1524"; font.pixelSize: 14 }
        Timer { id: hide; interval: 4000; onTriggered: toast.opacity = 0 }
    }
}
