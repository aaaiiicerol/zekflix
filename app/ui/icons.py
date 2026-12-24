"""Ícones vetoriais nítidos desenhados via QPainter (HiDPI, zero dependência de QtSvg)."""
from __future__ import annotations

import math

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap

_ICON_CACHE: dict[tuple[str, int, str], QIcon] = {}
_PIXMAP_CACHE: dict[tuple[str, int, str], QPixmap] = {}


def icon_pixmap(name: str, size: int = 18, color: str = "#e5e5e5") -> QPixmap:
    key = (name, size, color)
    cached = _PIXMAP_CACHE.get(key)
    if cached is not None:
        return cached

    dpr = 2
    px = size * dpr
    pm = QPixmap(px, px)
    pm.fill(Qt.GlobalColor.transparent)
    pm.setDevicePixelRatio(dpr)

    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    c = QColor(color)
    pen = QPen(c)
    pen.setWidthF(max(1.5, size * 0.1))
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)

    s = float(size)

    if name == "search":
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        r = s * 0.30
        cx, cy = s * 0.43, s * 0.43
        p.drawEllipse(QPointF(cx, cy), r, r)
        p.drawLine(QPointF(cx + r * 0.72, cy + r * 0.72), QPointF(s * 0.84, s * 0.84))

    elif name == "settings":
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        cx, cy = s * 0.5, s * 0.5
        r_inner = s * 0.16
        r_outer = s * 0.31
        r_tooth = s * 0.41
        p.drawEllipse(QPointF(cx, cy), r_inner, r_inner)
        p.drawEllipse(QPointF(cx, cy), r_outer, r_outer)
        for i in range(8):
            ang = i * math.pi / 4.0
            x1 = cx + math.cos(ang) * r_outer
            y1 = cy + math.sin(ang) * r_outer
            x2 = cx + math.cos(ang) * r_tooth
            y2 = cy + math.sin(ang) * r_tooth
            p.drawLine(QPointF(x1, y1), QPointF(x2, y2))

    elif name == "play":
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(c)
        path = QPainterPath()
        path.moveTo(s * 0.24, s * 0.16)
        path.lineTo(s * 0.84, s * 0.50)
        path.lineTo(s * 0.24, s * 0.84)
        path.closeSubpath()
        p.drawPath(path)

    elif name == "info":
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(QRectF(s * 0.12, s * 0.12, s * 0.76, s * 0.76))
        p.drawLine(QPointF(s * 0.50, s * 0.44), QPointF(s * 0.50, s * 0.70))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(c)
        dot = s * 0.065
        p.drawEllipse(QPointF(s * 0.50, s * 0.30), dot, dot)

    elif name == "close":
        p.setPen(pen)
        m = s * 0.25
        p.drawLine(QPointF(m, m), QPointF(s - m, s - m))
        p.drawLine(QPointF(s - m, m), QPointF(m, s - m))

    elif name == "chevron_left":
        p.setPen(pen)
        path = QPainterPath()
        path.moveTo(s * 0.64, s * 0.20)
        path.lineTo(s * 0.34, s * 0.50)
        path.lineTo(s * 0.64, s * 0.80)
        p.drawPath(path)

    elif name == "chevron_right":
        p.setPen(pen)
        path = QPainterPath()
        path.moveTo(s * 0.36, s * 0.20)
        path.lineTo(s * 0.66, s * 0.50)
        path.lineTo(s * 0.36, s * 0.80)
        p.drawPath(path)

    elif name == "pause":
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(c)
        w = s * 0.22
        h = s * 0.64
        y = s * 0.18
        p.drawRoundedRect(QRectF(s * 0.22, y, w, h), 2, 2)
        p.drawRoundedRect(QRectF(s * 0.56, y, w, h), 2, 2)

    elif name == "back":
        p.setPen(pen)
        p.drawLine(QPointF(s * 0.78, s * 0.50), QPointF(s * 0.24, s * 0.50))
        path = QPainterPath()
        path.moveTo(s * 0.46, s * 0.24)
        path.lineTo(s * 0.20, s * 0.50)
        path.lineTo(s * 0.46, s * 0.76)
        p.drawPath(path)

    elif name == "rewind":
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawArc(QRectF(s * 0.16, s * 0.20, s * 0.68, s * 0.68), 30 * 16, -290 * 16)
        path = QPainterPath()
        path.moveTo(s * 0.28, s * 0.16)
        path.lineTo(s * 0.16, s * 0.34)
        path.lineTo(s * 0.36, s * 0.36)
        p.drawPath(path)

    elif name == "forward":
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawArc(QRectF(s * 0.16, s * 0.20, s * 0.68, s * 0.68), 150 * 16, 290 * 16)
        path = QPainterPath()
        path.moveTo(s * 0.72, s * 0.16)
        path.lineTo(s * 0.84, s * 0.34)
        path.lineTo(s * 0.64, s * 0.36)
        p.drawPath(path)

    elif name == "volume":
        p.setPen(pen)
        p.setBrush(c)
        path = QPainterPath()
        path.moveTo(s * 0.14, s * 0.38)
        path.lineTo(s * 0.32, s * 0.38)
        path.lineTo(s * 0.52, s * 0.22)
        path.lineTo(s * 0.52, s * 0.78)
        path.lineTo(s * 0.32, s * 0.62)
        path.lineTo(s * 0.14, s * 0.62)
        path.closeSubpath()
        p.drawPath(path)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawArc(QRectF(s * 0.52, s * 0.32, s * 0.22, s * 0.36), -50 * 16, 100 * 16)
        p.drawArc(QRectF(s * 0.56, s * 0.20, s * 0.32, s * 0.60), -50 * 16, 100 * 16)

    elif name == "mute":
        p.setPen(pen)
        p.setBrush(c)
        path = QPainterPath()
        path.moveTo(s * 0.14, s * 0.38)
        path.lineTo(s * 0.32, s * 0.38)
        path.lineTo(s * 0.50, s * 0.22)
        path.lineTo(s * 0.50, s * 0.78)
        path.lineTo(s * 0.32, s * 0.62)
        path.lineTo(s * 0.14, s * 0.62)
        path.closeSubpath()
        p.drawPath(path)
        p.drawLine(QPointF(s * 0.64, s * 0.36), QPointF(s * 0.88, s * 0.64))
        p.drawLine(QPointF(s * 0.88, s * 0.36), QPointF(s * 0.64, s * 0.64))

    elif name == "fullscreen":
        p.setPen(pen)
        m, k = s * 0.16, s * 0.36
        # 4 cantos
        p.drawLine(QPointF(m, k), QPointF(m, m))
        p.drawLine(QPointF(m, m), QPointF(k, m))
        p.drawLine(QPointF(s - k, m), QPointF(s - m, m))
        p.drawLine(QPointF(s - m, m), QPointF(s - m, k))
        p.drawLine(QPointF(m, s - k), QPointF(m, s - m))
        p.drawLine(QPointF(m, s - m), QPointF(k, s - m))
        p.drawLine(QPointF(s - k, s - m), QPointF(s - m, s - m))
        p.drawLine(QPointF(s - m, s - m), QPointF(s - m, s - k))

    elif name == "next":
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(c)
        path = QPainterPath()
        path.moveTo(s * 0.18, s * 0.20)
        path.lineTo(s * 0.66, s * 0.50)
        path.lineTo(s * 0.18, s * 0.80)
        path.closeSubpath()
        p.drawPath(path)
        p.drawRoundedRect(QRectF(s * 0.70, s * 0.20, s * 0.12, s * 0.60), 2, 2)

    elif name == "subtitles":
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(QRectF(s * 0.12, s * 0.22, s * 0.76, s * 0.56), 3, 3)
        p.drawLine(QPointF(s * 0.26, s * 0.56), QPointF(s * 0.54, s * 0.56))
        p.drawLine(QPointF(s * 0.62, s * 0.56), QPointF(s * 0.74, s * 0.56))
        p.drawLine(QPointF(s * 0.26, s * 0.66), QPointF(s * 0.42, s * 0.66))
        p.drawLine(QPointF(s * 0.50, s * 0.66), QPointF(s * 0.74, s * 0.66))

    elif name == "audio":
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(QRectF(s * 0.14, s * 0.20, s * 0.72, s * 0.54), 4, 4)
        p.drawLine(QPointF(s * 0.34, s * 0.74), QPointF(s * 0.26, s * 0.86))
        p.drawLine(QPointF(s * 0.26, s * 0.86), QPointF(s * 0.46, s * 0.74))
        p.drawLine(QPointF(s * 0.30, s * 0.42), QPointF(s * 0.70, s * 0.42))
        p.drawLine(QPointF(s * 0.30, s * 0.55), QPointF(s * 0.56, s * 0.55))

    p.end()
    _PIXMAP_CACHE[key] = pm
    return pm


def make_icon(name: str, size: int = 18, color: str = "#e5e5e5") -> QIcon:
    key = (name, size, color)
    cached = _ICON_CACHE.get(key)
    if cached is not None:
        return cached
    icon = QIcon(icon_pixmap(name, size, color))
    _ICON_CACHE[key] = icon
    return icon
