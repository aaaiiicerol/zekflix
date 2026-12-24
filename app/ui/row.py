"""Carrossel horizontal estilo Netflix com setas flutuantes e easing OutCubic."""
from __future__ import annotations

from PyQt6.QtCore import QEasingCurve, QPropertyAnimation, QSize, Qt
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from app.ui.icons import make_icon
from app.ui.theme import CH, CW


class HScroll(QScrollArea):
    def wheelEvent(self, e) -> None:
        dx, dy = e.angleDelta().x(), e.angleDelta().y()
        if abs(dx) > abs(dy):
            sb = self.horizontalScrollBar()
            sb.setValue(sb.value() - dx)
            e.accept()
        else:
            e.ignore()


class Row(QWidget):
    def __init__(self, title: str, cards: list[QWidget]):
        super().__init__()
        self._hovered = False
        self._anim: QPropertyAnimation | None = None

        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(4)

        head = QHBoxLayout()
        head.setContentsMargins(56, 0, 56, 0)
        lab = QLabel(title)
        lab.setObjectName("row")
        head.addWidget(lab)
        head.addStretch(1)
        v.addLayout(head)

        self.track = QWidget()
        self.track.setFixedHeight(CH + 8)
        t_lay = QVBoxLayout(self.track)
        t_lay.setContentsMargins(0, 0, 0, 0)

        self.sc = HScroll()
        self.sc.setFixedHeight(CH + 8)
        self.sc.setWidgetResizable(True)
        self.sc.setFrameShape(QFrame.Shape.NoFrame)
        self.sc.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.sc.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.sc.viewport().setAutoFillBackground(False)

        inner = QWidget()
        h = QHBoxLayout(inner)
        h.setContentsMargins(46, 0, 46, 0)
        h.setSpacing(0)
        for c in cards:
            h.addWidget(c)
        h.addStretch(1)
        self.sc.setWidget(inner)
        inner.setAutoFillBackground(False)
        t_lay.addWidget(self.sc)
        v.addWidget(self.track)

        # Setas laterais flutuantes sobre o carrossel
        self.btn_left = QToolButton(self.track)
        self.btn_left.setObjectName("rowArrow")
        self.btn_left.setIcon(make_icon("chevron_left", 22, "#ffffff"))
        self.btn_left.setIconSize(QSize(22, 22))
        self.btn_left.setFixedSize(40, 40)
        self.btn_left.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_left.clicked.connect(lambda: self.slide(-1))

        self.btn_right = QToolButton(self.track)
        self.btn_right.setObjectName("rowArrow")
        self.btn_right.setIcon(make_icon("chevron_right", 22, "#ffffff"))
        self.btn_right.setIconSize(QSize(22, 22))
        self.btn_right.setFixedSize(40, 40)
        self.btn_right.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_right.clicked.connect(lambda: self.slide(1))

        sb = self.sc.horizontalScrollBar()
        sb.valueChanged.connect(self._update_arrows)
        sb.rangeChanged.connect(self._update_arrows)
        self._update_arrows()

    def _position_arrows(self) -> None:
        cy = (self.track.height() - self.btn_left.height()) // 2
        self.btn_left.move(14, cy)
        self.btn_right.move(self.track.width() - self.btn_right.width() - 14, cy)
        self.btn_left.raise_()
        self.btn_right.raise_()

    def _update_arrows(self, *_args) -> None:
        sb = self.sc.horizontalScrollBar()
        can_left = sb.value() > 2
        can_right = sb.maximum() > 0 and sb.value() < sb.maximum() - 2
        self.btn_left.setVisible(self._hovered and can_left)
        self.btn_right.setVisible(self._hovered and can_right)

    def resizeEvent(self, e) -> None:
        super().resizeEvent(e)
        self._position_arrows()
        self._update_arrows()

    def enterEvent(self, e) -> None:
        self._hovered = True
        self._position_arrows()
        self._update_arrows()
        super().enterEvent(e)

    def leaveEvent(self, e) -> None:
        self._hovered = False
        self._update_arrows()
        super().leaveEvent(e)

    def slide(self, direction: int) -> None:
        sb = self.sc.horizontalScrollBar()
        step = max(CW * 2, int(self.width() * 0.72))
        target = max(0, min(sb.maximum(), sb.value() + direction * step))
        if self._anim is not None:
            self._anim.stop()
        self._anim = QPropertyAnimation(sb, b"value", self)
        self._anim.setDuration(360)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.setEndValue(target)
        self._anim.start()
