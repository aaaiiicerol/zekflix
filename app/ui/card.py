"""Card de pôster com animação OutCubic, cache de pixmap e overlay de informações."""
from __future__ import annotations

from PyQt6.QtCore import QEasingCurve, QRectF, Qt, QVariantAnimation, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import QWidget

from app.core.i18n import tx
from app.ui.theme import (
    AA,
    BH,
    BW,
    CH,
    CW,
    PH,
    PW,
    RED,
    SM,
    draw_shadow,
    placeholder,
    poster_pixmap,
    rounded,
)


class Card(QWidget):
    clicked = pyqtSignal(object)

    def __init__(self, media, meta: dict | None, progress_ratio: float = 0.0):
        super().__init__()
        self.media = media
        self.progress_ratio = progress_ratio
        self.t = 0.0
        self.setFixedSize(CW, CH)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.anim = QVariantAnimation(self)
        self.anim.setDuration(180)
        self.anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.anim.valueChanged.connect(self._tick)
        self.set_meta(meta)

    def set_meta(self, meta: dict | None) -> None:
        self.meta = meta or {}
        src = poster_pixmap(self.meta)
        if src.isNull():
            src = placeholder(self.media.title, BW, BH)
            self.pm = rounded(src, BW, BH, 12)
        else:
            pf = self.meta.get("poster_file")
            self.pm = rounded(src, BW, BH, 12, cache_key=pf)
        self.update()

    def _tick(self, v) -> None:
        self.t = float(v)
        self.update()

    def _go(self, end: float) -> None:
        self.anim.stop()
        self.anim.setStartValue(self.t)
        self.anim.setEndValue(end)
        self.anim.start()

    def enterEvent(self, e) -> None:
        self._go(1.0)
        super().enterEvent(e)

    def leaveEvent(self, e) -> None:
        self._go(0.0)
        super().leaveEvent(e)

    def mouseReleaseEvent(self, e) -> None:
        if e.button() == Qt.MouseButton.LeftButton and self.rect().contains(
            e.position().toPoint()
        ):
            self.clicked.emit(self.media)

    def paintEvent(self, e) -> None:
        p = QPainter(self)
        p.setRenderHints(AA | SM)
        s = self.t
        w, h = PW + (BW - PW) * s, PH + (BH - PH) * s
        r = QRectF((CW - w) / 2, (CH - h) / 2, w, h)
        draw_shadow(p, r, 12, 8 + int(8 * s))
        p.drawPixmap(r, self.pm, QRectF(self.pm.rect()))

        rating = self.meta.get("imdbRating")
        if rating and rating != "N/A":
            b = QRectF(r.right() - 56, r.top() + 8, 48, 22)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(0, 0, 0, 190))
            p.drawRoundedRect(b, 8, 8)
            f = QFont()
            f.setPixelSize(12)
            f.setBold(True)
            p.setFont(f)
            p.setPen(QColor("#f5c518"))
            p.drawText(b, int(Qt.AlignmentFlag.AlignCenter), f"★ {rating}")

        if s > 0.01:
            p.save()
            p.setOpacity(s)
            clip = QPainterPath()
            clip.addRoundedRect(r, 12, 12)
            p.setClipPath(clip)

            g = QLinearGradient(0, r.bottom() - 140, 0, r.bottom())
            g.setColorAt(0, QColor(0, 0, 0, 0))
            g.setColorAt(0.55, QColor(0, 0, 0, 185))
            g.setColorAt(1, QColor(0, 0, 0, 245))
            p.fillRect(QRectF(r.left(), r.bottom() - 140, r.width(), 140), g)

            f = QFont()
            f.setPixelSize(14)
            f.setBold(True)
            p.setFont(f)
            p.setPen(QColor("white"))
            title = self.meta.get("Title") or self.media.title
            p.drawText(
                QRectF(r.left() + 10, r.bottom() - 68, r.width() - 20, 42),
                int(Qt.AlignmentFlag.AlignBottom) | int(Qt.TextFlag.TextWordWrap),
                title,
            )

            f.setPixelSize(11)
            f.setBold(False)
            p.setFont(f)
            p.setPen(QColor("#b9b9c4"))
            year = self.meta.get("Year") or self.media.year
            kind = tx("kind_series") if self.media.kind == "series" else tx("kind_movie")
            sub_parts = [kind]
            if self.media.kind == "series" and self.media.seasons:
                n_s = len(self.media.seasons)
                sub_parts.append(f"{n_s}T" if n_s > 1 else f"{len(self.media.files)} ep")
            if year:
                sub_parts.append(year)
            p.drawText(
                QRectF(r.left() + 10, r.bottom() - 24, r.width() - 20, 18),
                int(Qt.AlignmentFlag.AlignVCenter),
                "  ·  ".join(sub_parts),
            )

            p.setClipping(False)
            pen = QPen(QColor(255, 255, 255, 215))
            pen.setWidthF(2)
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(r.adjusted(1, 1, -1, -1), 12, 12)
            p.restore()

        # Barra vermelha de progresso estilo Netflix (filmes/séries iniciados)
        if self.progress_ratio > 0.01:
            p.save()
            clip = QPainterPath()
            clip.addRoundedRect(r, 12, 12)
            p.setClipPath(clip)
            bar_h = 5
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(0, 0, 0, 170))
            p.drawRect(QRectF(r.left(), r.bottom() - bar_h, r.width(), bar_h))
            p.setBrush(QColor(RED))
            p.drawRect(
                QRectF(
                    r.left(),
                    r.bottom() - bar_h,
                    r.width() * min(1.0, self.progress_ratio),
                    bar_h,
                )
            )
            p.restore()
