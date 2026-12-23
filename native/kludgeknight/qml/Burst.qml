import QtQuick

// Stars that fly out from a point: burst.at(x, y)
Item {
    id: burst
    property var sparks: ["white"]
    property int turn: 0
    readonly property int each: 9
    function at(x, y) {
        for (let i = 0; i < each; i++) {
            const star = stars.itemAt((turn * each + i) % stars.count)
            star.fly(x, y, Math.PI * 2 * i / each + Math.random() * 0.5, 34 + Math.random() * 46)
        }
        turn++
    }
    Repeater {
        id: stars
        model: burst.each * 6
        Spark {
            id: star
            required property int index
            property real fromX
            property real fromY
            property real angle
            property real reach
            property real t: 1
            function fly(x, y, a, r) { fromX = x; fromY = y; angle = a; reach = r; go.restart() }
            width: 8 + index % 4 * 4
            tint: burst.sparks[index % burst.sparks.length]
            x: fromX + Math.cos(angle) * reach * t - width / 2
            y: fromY + Math.sin(angle) * reach * t + 22 * t * t - height / 2
            rotation: 120 * t
            scale: 1 - t * 0.6
            opacity: 1 - t * t
            visible: t < 1
            NumberAnimation on t { id: go; running: false; from: 0; to: 1; duration: 650; easing.type: Easing.OutCubic }
        }
    }
}
