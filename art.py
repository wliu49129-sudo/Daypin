"""Original vector art for Daypin. All distances are logical pixels."""

from PyQt5.QtCore import Qt, QPointF, QRectF
from PyQt5.QtGui import (
    QColor,
    QPen,
    QPainter,
    QPainterPath,
    QPolygonF,
    QLinearGradient,
    QPixmap,
    QIcon,
)

BLUE = "#3876eb"
LIGHT = [
    "#ffffff",
    "#1e304b",
    "#64758c",
    "#a2afc1",
    "#e9eef5",
    "#f2f6fc",
    "#3067cb",
    "#dfebff",
    "#dd703c",
]
DARK = [
    "#202a3a",
    "#eff5ff",
    "#acbbd1",
    "#8094ae",
    "#334155",
    "#2b384c",
    "#8fb9ff",
    "#364f75",
    "#ffac83",
]


def polygon(p, color, *coords):
    p.setBrush(QColor(color))
    p.drawPolygon(QPolygonF([QPointF(x, y) for x, y in zip(coords[::2], coords[1::2])]))


def pen(color, w):
    return QPen(QColor(color), w, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)


def symbol(name, color, size=20):
    pix = QPixmap(size * 3, size * 3)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(size * 3 / 24, size * 3 / 24)
    p.setPen(pen(color, 1.85))

    def line(*pts):
        p.drawPolyline(QPolygonF([QPointF(x, y) for x, y in zip(pts[::2], pts[1::2])]))

    if name in ("check", "circle", "clock"):
        if name == "check":
            p.setBrush(QColor(color))
        p.drawEllipse(QRectF(2.4, 2.4, 19.2, 19.2))
        if name == "check":
            p.setPen(pen("white", 2.2))
            line(7, 12, 10.5, 15.5, 17, 8.5)
        if name == "clock":
            line(12, 6.5, 12, 12, 15.7, 14)
    elif name in ("star", "favorite"):
        if name == "favorite":
            p.setBrush(QColor(color))
        line(
            12,
            2.4,
            15.1,
            8.45,
            21.8,
            9.5,
            17,
            14.25,
            18.1,
            21,
            12,
            17.8,
            5.9,
            21,
            7,
            14.25,
            2.2,
            9.5,
            8.9,
            8.45,
            12,
            2.4,
        )
    elif name == "refresh":
        p.drawArc(QRectF(3.7, 3.7, 16.6, 16.6), 30 * 16, 275 * 16)
        line(15, 8, 20, 8, 20, 3)
    elif name == "external":
        line(5, 19, 18, 6)
        line(7, 6, 18, 6, 18, 17)
    elif name == "quote":
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(color))
        for x in (2, 13):
            path = QPainterPath()
            path.moveTo(x, 15)
            path.cubicTo(x, 8, x + 2, 5, x + 8, 4)
            path.lineTo(x + 8, 7)
            path.quadTo(x + 4, 8, x + 4, 12)
            path.lineTo(x + 8, 12)
            path.lineTo(x + 8, 20)
            path.lineTo(x, 20)
            path.closeSubpath()
            p.drawPath(path)
    elif name == "plus":
        p.setPen(pen(color, 2.3))
        line(5, 12, 19, 12)
        line(12, 5, 12, 19)
    elif name in ("pin", "pinned"):
        p.translate(12, 12)
        p.rotate(36)
        p.translate(-12, -12)
        line(12, 15, 12, 22)
        if name == "pinned":
            p.setBrush(QColor(color))
        p.drawPolygon(
            QPolygonF(
                [
                    QPointF(x, y)
                    for x, y in [
                        (7, 3),
                        (17, 3),
                        (15.5, 5),
                        (16, 10),
                        (19, 13),
                        (19, 14.5),
                        (5, 14.5),
                        (5, 13),
                        (8, 10),
                        (8.5, 5),
                    ]
                ]
            )
        )
    elif name == "dots":
        p.setPen(pen(color, 3.6))
        for x in [4, 12, 20]:
            p.drawPoint(x, 12)
    elif name == "calendar":
        p.drawRoundedRect(QRectF(3, 5, 18, 16), 3, 3)
        line(3, 10, 21, 10)
        for x in (8, 16):
            line(x, 3, x, 7)
    elif name == "close":
        line(5, 5, 19, 19)
        line(19, 5, 5, 19)
    elif name == "down":
        line(5, 9, 12, 16, 19, 9)
    elif name == "left":
        line(15, 5, 8, 12, 15, 19)
    elif name == "right":
        line(9, 5, 16, 12, 9, 19)
    elif name == "up":
        line(5, 15, 12, 8, 19, 15)
    elif name == "grip":
        for a in (8, 14):
            line(a, 20, 20, a)
    p.end()
    pix.setDevicePixelRatio(3)
    return QIcon(pix)


def logo():
    pic = QPixmap(256, 256)
    pic.fill(Qt.transparent)
    p = QPainter(pic)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(4, 4)
    p.setPen(Qt.NoPen)
    g = QLinearGradient(0, 0, 32, 64)
    g.setColorAt(0, QColor("#76baff"))
    g.setColorAt(1, QColor("#245ad9"))
    p.setBrush(g)
    p.drawRoundedRect(QRectF(1, 1, 62, 62), 16, 16)
    p.setBrush(QColor("#ffda82"))
    p.drawEllipse(13, 12, 13, 13)
    p.setPen(pen("#ffffff", 6))
    p.drawPolyline(QPolygonF([QPointF(13, 34), QPointF(27, 47), QPointF(51, 19)]))
    p.end()
    return pic


def landscape(p, width, night):
    def c(a, b):
        return b if night else a

    p.save()
    p.setPen(Qt.NoPen)
    sky = QLinearGradient(0, 0, 0, 144)
    sky.setColorAt(0, QColor(c("#d9edff", "#182945")))
    sky.setColorAt(1, QColor(c("#f5f9ff", "#364e70")))
    p.fillRect(0, 0, width, 144, sky)
    p.scale(width / 400, 1)
    p.setBrush(QColor(c("#ffcf76", "#fff1c2")))
    p.drawEllipse(QPointF(275, 66), 19, 19)
    if night:
        p.setBrush(QColor("#223858"))
        p.drawEllipse(QPointF(268, 59), 18, 18)
        p.setBrush(QColor("#cee1fc"))
        for x, y in [(228, 40), (335, 55), (197, 71), (376, 66), (243, 74), (173, 26), (309, 43)]:
            p.drawEllipse(QPointF(x, y), 1.2, 1.2)
    else:
        p.setBrush(QColor("#caffffff"))
        for x, y, w in [(200, 67, 52), (222, 62, 18), (303, 48, 31), (370, 69, 50), (261, 82, 45)]:
            p.drawRoundedRect(QRectF(x, y, w, 4), 2, 2)
    polygon(
        p,
        c("#c3ddf7", "#435e84"),
        130,
        144,
        202,
        99,
        217,
        100,
        242,
        79,
        263,
        97,
        292,
        86,
        337,
        113,
        400,
        74,
        400,
        146,
        130,
        146,
    )
    polygon(
        p,
        c("#8ab7e7", "#56749b"),
        205,
        144,
        278,
        92,
        293,
        91,
        322,
        56,
        355,
        89,
        372,
        92,
        400,
        113,
        400,
        145,
    )
    polygon(
        p,
        c("#6499d5", "#354c72"),
        322,
        56,
        355,
        89,
        372,
        92,
        400,
        113,
        400,
        144,
        344,
        128,
        318,
        88,
        303,
        99,
    )
    polygon(
        p,
        c("#fcfdff", "#b3c9e4"),
        292,
        92,
        322,
        56,
        347,
        81,
        333,
        75,
        336,
        85,
        323,
        77,
        317,
        85,
        314,
        78,
        304,
        89,
        304,
        84,
    )
    polygon(p, c("#ffffff", "#bacde3"), 228, 91, 242, 79, 258, 93, 245, 88, 241, 91, 239, 87)
    polygon(
        p,
        c("#93c4ec", "#334c71"),
        161,
        145,
        216,
        123,
        233,
        114,
        256,
        112,
        285,
        103,
        307,
        115,
        372,
        145,
    )
    polygon(
        p,
        c("#538fcc", "#233955"),
        194,
        145,
        253,
        128,
        292,
        125,
        319,
        110,
        343,
        106,
        387,
        90,
        400,
        89,
        400,
        145,
    )

    def pine(x, y, h, col):
        p.save()
        p.translate(x, y)
        p.scale(h / 30, h / 30)
        polygon(
            p,
            col,
            0,
            -30,
            -5,
            -18,
            -3,
            -19,
            -7,
            -10,
            -4,
            -12,
            -9,
            -3,
            -1,
            -5,
            -1,
            0,
            1,
            0,
            1,
            -5,
            9,
            -3,
            4,
            -12,
            7,
            -10,
            3,
            -19,
            5,
            -18,
        )
        p.restore()

    for x, h in [(311, 13), (325, 18), (337, 12), (362, 24), (377, 17), (381, 26), (396, 32)]:
        pine(x, 116 - int((x - 310) * 0.21), h, c("#538fcc", "#233955"))
    fg = c("#326bab", "#14263d")
    polygon(p, fg, 260, 145, 316, 135, 343, 126, 369, 125, 400, 110, 400, 145)
    for x, y, h in [
        (317, 140, 23),
        (333, 135, 34),
        (348, 134, 21),
        (366, 131, 42),
        (385, 123, 30),
        (396, 128, 54),
    ]:
        pine(x, y, h, fg)
    p.setPen(pen(c("#507eb0", "#cadaed"), 1.5))
    for x, y, r in [(221, 43, 6), (237, 35, 4), (198, 54, 3)]:
        path = QPainterPath(QPointF(x - r, y - 2))
        path.quadTo(x - 1, y - 2, x, y + 2)
        path.quadTo(x + 2, y - 2, x + r, y - 2)
        p.drawPath(path)
    p.restore()
