"""Hero Banner com carrossel de destaques, indicadores clicáveis e ícones vetoriais."""
from __future__ import annotations

from PyQt6.QtCore import QRectF, QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QLinearGradient, QPainter, QPen
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from app.core.i18n import tx
from app.ui.icons import make_icon
from app.ui.theme import (
    AA,
    BG,
    SM,
    blur_cover,
    draw_shadow,
    meta_line,
    plot_text,
    poster_pixmap,
    rounded,
)


class Hero(QWidget):
    watch = pyqtSignal(object)
    info = pyqtSignal(object)

    def __init__(self, entries: list[tuple], start_index: int = 0):
        super().__init__()
        self.entries = entries  # lista de (Media, meta_dict)
        self.idx = start_index % len(entries)
        self._hovered = False
        self._bg: tuple[tuple[int, int, int], object] | None = None
        self.src = None
        self.big = None

        self.setFixedHeight(455)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(56, 24, 56, 20)
        lay.setSpacing(0)

        box = QWidget()
        box.setFixedWidth(580)
        b = QVBoxLayout(box)
        b.setContentsMargins(0, 0, 0, 0)
        b.setSpacing(12)

        self.tag_lbl = QLabel()
        self.tag_lbl.setObjectName("tag")
        self.title_lbl = QLabel()
        self.title_lbl.setObjectName("herotitle")
        self.title_lbl.setWordWrap(True)
        self.sub_lbl = QLabel()
        self.sub_lbl.setObjectName("sub")
        self.plot_lbl = QLabel()
        self.plot_lbl.setObjectName("plot")
        self.plot_lbl.setWordWrap(True)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)

        self.btn_play = QPushButton("  " + tx("watch"))
        self.btn_play.setObjectName("play")
        self.btn_play.setIcon(make_icon("play", 15, "#0d0d0f"))
        self.btn_play.setIconSize(QSize(15, 15))
        self.btn_play.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_play.clicked.connect(self._on_watch)

        self.btn_info = QPushButton("  " + tx("more"))
        self.btn_info.setObjectName("info")
        self.btn_info.setIcon(make_icon("info", 16, "#ffffff"))
        self.btn_info.setIconSize(QSize(16, 16))
        self.btn_info.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_info.clicked.connect(self._on_info)

        btn_row.addWidget(self.btn_play)
        btn_row.addWidget(self.btn_info)
        btn_row.addStretch(1)

        for w in (self.tag_lbl, self.title_lbl, self.sub_lbl, self.plot_lbl):
            b.addWidget(w)
        b.addSpacing(6)
        b.addLayout(btn_row)

        lay.addStretch(1)
        lay.addWidget(box)
        lay.addStretch(1)

        # Indicadores de carrossel na base (quando houver mais de 1 destaque)
        self.dots: list[QPushButton] = []
        if len(self.entries) > 1:
            dots_row = QHBoxLayout()
            dots_row.setSpacing(8)
            dots_row.addStretch(1)
            for i in range(len(self.entries)):
                dot = QPushButton()
                dot.setObjectName("heroDot")
                dot.setFixedSize(26, 6)
                dot.setCursor(Qt.CursorShape.PointingHandCursor)
                dot.clicked.connect(lambda _, k=i: self.show_slide(k, reset_timer=True))
                self.dots.append(dot)
                dots_row.addWidget(dot)
            dots_row.addStretch(1)
            lay.addLayout(dots_row)

        # Setas laterais discretas (visíveis no hover)
        self.btn_prev = QToolButton(self)
        self.btn_prev.setObjectName("heroArrow")
        self.btn_prev.setIcon(make_icon("chevron_left", 18, "#ffffff"))
        self.btn_prev.setIconSize(QSize(18, 18))
        self.btn_prev.setFixedSize(36, 36)
        self.btn_prev.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_prev.clicked.connect(lambda: self.step(-1))
        self.btn_prev.setVisible(False)

        self.btn_next = QToolButton(self)
        self.btn_next.setObjectName("heroArrow")
        self.btn_next.setIcon(make_icon("chevron_right", 18, "#ffffff"))
        self.btn_next.setIconSize(QSize(18, 18))
        self.btn_next.setFixedSize(36, 36)
        self.btn_next.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_next.clicked.connect(lambda: self.step(1))
        self.btn_next.setVisible(False)

        self._timer = QTimer(self)
        self._timer.setInterval(9000)
        self._timer.timeout.connect(lambda: self.step(1))
        if len(self.entries) > 1:
            self._timer.start()

        self.show_slide(self.idx)

    @property
    def current_media(self):
        return self.entries[self.idx][0]

    def show_slide(self, index: int, reset_timer: bool = False) -> None:
        self.idx = index % len(self.entries)
        media, meta = self.entries[self.idx]

        self.src = poster_pixmap(meta)
        pf = meta.get("poster_file")
        self.big = (
            rounded(self.src, 256, 384, 14, cache_key=pf)
            if not self.src.isNull()
            else None
        )
        self._bg = None

        kind_txt = tx("tag_series") if media.kind == "series" else tx("tag_movie")
        self.tag_lbl.setText(f"●  {kind_txt}")
        self.title_lbl.setText(meta.get("Title") or media.title)
        self.sub_lbl.setText(meta_line(meta))

        txt = plot_text(meta)
        if len(txt) > 235:
            txt = txt[:235].rsplit(" ", 1)[0] + "…"
        self.plot_lbl.setText(txt)

        for i, dot in enumerate(self.dots):
            active = i == self.idx
            dot.setProperty("active", active)
            dot.setFixedWidth(34 if active else 22)
            dot.style().unpolish(dot)
            dot.style().polish(dot)

        if reset_timer and len(self.entries) > 1:
            self._timer.start()
        self.update()

    def step(self, delta: int) -> None:
        if len(self.entries) > 1:
            self.show_slide(self.idx + delta, reset_timer=True)

    def _on_watch(self) -> None:
        self.watch.emit(self.current_media)

    def _on_info(self) -> None:
        self.info.emit(self.current_media)

    def _position_arrows(self) -> None:
        cy = (self.height() - self.btn_prev.height()) // 2
        self.btn_prev.move(12, cy)
        self.btn_next.move(self.width() - self.btn_next.width() - 12, cy)

    def resizeEvent(self, e) -> None:
        super().resizeEvent(e)
        self._position_arrows()

    def enterEvent(self, e) -> None:
        self._hovered = True
        if len(self.entries) > 1:
            self._timer.stop()
            self._position_arrows()
            self.btn_prev.setVisible(True)
            self.btn_next.setVisible(True)
        super().enterEvent(e)

    def leaveEvent(self, e) -> None:
        self._hovered = False
        self.btn_prev.setVisible(False)
        self.btn_next.setVisible(False)
        if len(self.entries) > 1:
            self._timer.start()
        super().leaveEvent(e)

    def paintEvent(self, e) -> None:
        p = QPainter(self)
        p.setRenderHints(AA | SM)
        W, H = self.width(), self.height()
        p.fillRect(0, 0, W, H, QColor(BG))

        if self.src and not self.src.isNull():
            key = (self.idx, W, H)
            if not self._bg or self._bg[0] != key:
                self._bg = (key, blur_cover(self.src, W, H))
            c = self._bg[1]
            p.drawPixmap((W - c.width()) // 2, (H - c.height()) // 2, c)

        # Gradiente horizontal cinematográfico
        g = QLinearGradient(0, 0, W, 0)
        g.setColorAt(0.0, QColor(14, 14, 16, 252))
        g.setColorAt(0.45, QColor(18, 18, 20, 215))
        g.setColorAt(0.75, QColor(20, 20, 22, 130))
        g.setColorAt(1.0, QColor(16, 16, 18, 165))
        p.fillRect(0, 0, W, H, g)

        # Gradiente vertical para fundir suavemente com o fundo da página
        gv = QLinearGradient(0, 0, 0, H)
        gv.setColorAt(0.0, QColor(14, 14, 16, 120))
        gv.setColorAt(0.22, QColor(20, 20, 20, 0))
        gv.setColorAt(0.62, QColor(20, 20, 20, 0))
        gv.setColorAt(1.0, QColor(20, 20, 20, 255))
        p.fillRect(0, 0, W, H, gv)

        if self.big and W > 920:
            r = QRectF(W - 256 - 92, (H - 384) / 2 - 4, 256, 384)
            draw_shadow(p, r, 14, 22)
            p.drawPixmap(int(r.x()), int(r.y()), self.big)
            pen = QPen(QColor(255, 255, 255, 38))
            pen.setWidthF(1.2)
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(r, 14, 14)
