import QtQuick
import QtQuick.Shapes

// A four-pointed star
Shape {
    id: spark
    property color tint: "white"
    readonly property real r: width / 2
    height: width
    preferredRendererType: Shape.CurveRenderer
    ShapePath {
        strokeWidth: -1
        fillColor: spark.tint
        startX: spark.r; startY: 0
        PathQuad { x: spark.width; y: spark.r; controlX: spark.r * 1.12; controlY: spark.r * 0.88 }
        PathQuad { x: spark.r; y: spark.height; controlX: spark.r * 1.12; controlY: spark.r * 1.12 }
        PathQuad { x: 0; y: spark.r; controlX: spark.r * 0.88; controlY: spark.r * 1.12 }
        PathQuad { x: spark.r; y: 0; controlX: spark.r * 0.88; controlY: spark.r * 0.88 }
    }
}
