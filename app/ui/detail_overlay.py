"""Overlay modal estilo Netflix: rolável, cabeçalho cinematográfico e episódios em largura total."""
from __future__ import annotations

from PyQt6.QtCore import QEasingCurve, QPropertyAnimation, QRectF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap
from PyQt6.QtWidgets import (
    QComboBox,
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from app.core.i18n import tx
from app.core.models import Episode, Media
from app.core.progress import ProgressStore
from app.ui.icons import icon_pixmap, make_icon
from app.ui.theme import (
    AA,
    BG,
    RED,
    SM,
    blur_cover,
    draw_shadow,
    meta_line,
    placeholder,
    plot_text,
    poster_pixmap,
    rounded,
)


class _EpisodeThumb(QWidget):
    """Miniatura 16:9 estilo Netflix com código do episódio, play no hover e barra de progresso."""

    def __init__(self, poster: QPixmap, code: str, ratio: float):
        super().__init__()
        self.code = code
        self.ratio = ratio
        self.hovered = False
        self.setFixedSize(136, 76)
        self._pm = rounded(poster, 136, 76, 8) if not poster.isNull() else None

    def set_hovered(self, val: bool) -> None:
        if self.hovered != val:
            self.hovered = val
            self.update()

    def paintEvent(self, e) -> None:
        p = QPainter(self)
        p.setRenderHints(AA | SM)
        W, H = self.width(), self.height()
        r = QRectF(0, 0, W, H)

        clip = QPainterPath()
        clip.addRoundedRect(r, 8, 8)
        p.setClipPath(clip)

        if self._pm is not None:
            p.drawPixmap(0, 0, self._pm)
            p.fillRect(r, QColor(0, 0, 0, 85 if self.hovered else 115))
        else:
            g = QLinearGradient(0, 0, W, H)
            g.setColorAt(0, QColor("#2c2c36"))
            g.setColorAt(1, QColor("#16161c"))
            p.fillRect(r, g)

        # Círculo de play central
        cx, cy = W / 2, H / 2
        rad = 18 if self.hovered else 16
        p.setPen(QPen(QColor(255, 255, 255, 220 if self.hovered else 140), 1.4))
        p.setBrush(QColor(229, 9, 20, 230) if self.hovered else QColor(0, 0, 0, 145))
        p.drawEllipse(QRectF(cx - rad, cy - rad, rad * 2, rad * 2))

        play_pm = icon_pixmap("play", 13, "#ffffff")
        p.drawPixmap(int(cx - 5), int(cy - 6), play_pm)

        # Código discreto (ex: S04E01)
        if self.code:
            f = QFont()
            f.setPixelSize(10)
            f.setBold(True)
            p.setFont(f)
            badge = QRectF(6, 6, 48, 17)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(0, 0, 0, 170))
            p.drawRoundedRect(badge, 4, 4)
            p.setPen(QColor("#e5e5eb"))
            p.drawText(badge, int(Qt.AlignmentFlag.AlignCenter), self.code)

        # Barra vermelha de progresso na base da miniatura
        if self.ratio > 0.01:
            bar_h = 4
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(255, 255, 255, 55))
            p.drawRect(QRectF(0, H - bar_h, W, bar_h))
            p.setBrush(QColor(RED))
            p.drawRect(QRectF(0, H - bar_h, W * min(1.0, self.ratio), bar_h))


class _EpisodeRow(QFrame):
    """Linha de episódio ampla e clicável em largura total (estilo Netflix)."""

    clicked = pyqtSignal(int)

    def __init__(
        self,
        ep: Episode,
        display_num: int,
        poster: QPixmap,
        progress_info: dict | None,
        is_current: bool = False,
    ):
        super().__init__()
        self.ep = ep
        self.setObjectName("epCard")
        self.setProperty("current", is_current)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(96)

        ratio = float(progress_info.get("ratio", 0.0)) if progress_info else 0.0
        finished = bool(progress_info.get("finished")) if progress_info else False

        h = QHBoxLayout(self)
        h.setContentsMargins(16, 10, 18, 10)
        h.setSpacing(18)

        num_lbl = QLabel(f"{display_num}")
        num_lbl.setObjectName("epNum")
        num_lbl.setFixedWidth(30)
        num_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        h.addWidget(num_lbl)

        code = f"S{ep.season:02d}E{display_num:02d}"
        self.thumb = _EpisodeThumb(poster, code, 1.0 if finished else ratio)
        h.addWidget(self.thumb)

        info = QVBoxLayout()
        info.setContentsMargins(0, 4, 0, 4)
        info.setSpacing(4)

        title_row = QHBoxLayout()
        title_row.setSpacing(10)
        title_lbl = QLabel(ep.title)
        title_lbl.setObjectName("epTitle")
        title_row.addWidget(title_lbl, 1)

        if finished:
            done_lbl = QLabel("✓  " + tx("watched"))
            done_lbl.setObjectName("epWatched")
            title_row.addWidget(done_lbl)
        elif ratio > 0.01:
            pct_lbl = QLabel(f"{int(ratio * 100)}%")
            pct_lbl.setObjectName("epPct")
            title_row.addWidget(pct_lbl)

        info.addLayout(title_row)

        sub_lbl = QLabel(tx("ep_sub", s=ep.season, e=display_num))
        sub_lbl.setObjectName("epSub")
        info.addWidget(sub_lbl)
        info.addStretch(1)
        h.addLayout(info, 1)

    def enterEvent(self, e) -> None:
        self.thumb.set_hovered(True)
        super().enterEvent(e)

    def leaveEvent(self, e) -> None:
        self.thumb.set_hovered(False)
        super().leaveEvent(e)

    def mouseReleaseEvent(self, e) -> None:
        if e.button() == Qt.MouseButton.LeftButton and self.rect().contains(
            e.position().toPoint()
        ):
            self.clicked.emit(self.ep.global_index)


class _HeroHeader(QWidget):
    """Cabeçalho da modal com fundo borrado do pôster em cache."""

    def __init__(self, poster: QPixmap):
        super().__init__()
        self.src = poster
        self._bg: tuple[tuple[int, int], QPixmap] | None = None

    def paintEvent(self, e) -> None:
        p = QPainter(self)
        p.setRenderHints(AA | SM)
        W, H = self.width(), self.height()
        p.fillRect(0, 0, W, H, QColor("#18181c"))
        if not self.src.isNull():
            if not self._bg or self._bg[0] != (W, H):
                self._bg = ((W, H), blur_cover(self.src, W, H))
            c = self._bg[1]
            p.drawPixmap((W - c.width()) // 2, (H - c.height()) // 2, c)
        g = QLinearGradient(0, 0, 0, H)
        g.setColorAt(0.0, QColor(20, 20, 24, 175))
        g.setColorAt(0.65, QColor(24, 24, 28, 232))
        g.setColorAt(1.0, QColor(24, 24, 28, 255))
        p.fillRect(0, 0, W, H, g)


class _DetailCard(QFrame):
    """Cartão central arredondado com rolagem vertical unificada (estilo Netflix)."""

    play_requested = pyqtSignal(object, int)

    def __init__(
        self,
        media: Media,
        meta: dict,
        progress: ProgressStore,
        on_close,
    ):
        super().__init__()
        self.setObjectName("detailCard")
        self.media = media
        self.meta = meta
        self.progress = progress
        self.src = poster_pixmap(meta)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.viewport().setAutoFillBackground(False)

        body = QWidget()
        body.setObjectName("detailBody")
        body_lay = QVBoxLayout(body)
        body_lay.setContentsMargins(0, 0, 0, 32)
        body_lay.setSpacing(0)

        # --- 1. Cabeçalho cinematográfico ---
        header = _HeroHeader(self.src)
        h_lay = QHBoxLayout(header)
        h_lay.setContentsMargins(40, 38, 64, 30)
        h_lay.setSpacing(30)

        poster_lbl = QLabel()
        pf = meta.get("poster_file")
        if not self.src.isNull():
            pm = rounded(self.src, 196, 294, 12, cache_key=pf)
        else:
            pm = rounded(placeholder(media.title, 196, 294), 196, 294, 12)
        poster_lbl.setPixmap(pm)
        poster_lbl.setAlignment(Qt.AlignmentFlag.AlignTop)
        poster_lbl.setFixedWidth(196)
        h_lay.addWidget(poster_lbl)

        info_col = QVBoxLayout()
        info_col.setSpacing(10)

        tag_txt = tx("tag_series") if media.kind == "series" else tx("tag_movie")
        tag = QLabel(f"●  {tag_txt}")
        tag.setObjectName("tag")
        info_col.addWidget(tag)

        title = QLabel(meta.get("Title") or media.title)
        title.setObjectName("h1")
        title.setWordWrap(True)
        info_col.addWidget(title)

        sub = QLabel(meta_line(meta))
        sub.setObjectName("sub")
        sub.setWordWrap(True)
        info_col.addWidget(sub)

        # Botão principal (Assistir ou Continuar) logo no topo!
        resume_idx, btn_label = self._primary_action()
        btn_row = QHBoxLayout()
        btn_row.setContentsMargins(0, 6, 0, 6)
        self.btn_play = QPushButton("  " + btn_label)
        self.btn_play.setObjectName("play")
        self.btn_play.setIcon(make_icon("play", 15, "#0d0d0f"))
        self.btn_play.setIconSize(QSize(15, 15))
        self.btn_play.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_play.clicked.connect(lambda: self.play_requested.emit(self.media, resume_idx))
        btn_row.addWidget(self.btn_play)
        btn_row.addStretch(1)
        info_col.addLayout(btn_row)

        desc = QLabel(plot_text(meta))
        desc.setObjectName("plot")
        desc.setWordWrap(True)
        desc.setAlignment(Qt.AlignmentFlag.AlignTop)
        info_col.addWidget(desc)

        extra = []
        if meta.get("Director") not in (None, "N/A"):
            extra.append(f"<b>{tx('director')}</b> {meta['Director']}")
        if meta.get("Actors") not in (None, "N/A"):
            extra.append(f"<b>{tx('cast')}</b> {meta['Actors']}")
        if extra:
            e = QLabel("<br>".join(extra))
            e.setWordWrap(True)
            e.setObjectName("sub")
            info_col.addWidget(e)

        info_col.addStretch(1)
        h_lay.addLayout(info_col, 1)
        body_lay.addWidget(header)

        # --- 2. Seção de Episódios em largura total (para séries) ---
        if media.kind == "series":
            divider = QFrame()
            divider.setObjectName("detailDivider")
            divider.setFixedHeight(1)
            body_lay.addWidget(divider)

            ep_section = QWidget()
            ep_lay = QVBoxLayout(ep_section)
            ep_lay.setContentsMargins(40, 24, 40, 8)
            ep_lay.setSpacing(14)

            ep_head = QHBoxLayout()
            ep_head.setSpacing(12)

            ep_title = QLabel(tx("episodes_heading"))
            ep_title.setObjectName("row")
            ep_head.addWidget(ep_title)

            self.ep_count_lbl = QLabel()
            self.ep_count_lbl.setObjectName("sub")
            ep_head.addWidget(self.ep_count_lbl)
            ep_head.addStretch(1)

            seasons = media.seasons
            self.season_combo: QComboBox | None = None
            if len(seasons) > 1:
                self.season_combo = QComboBox()
                for s_num in seasons:
                    self.season_combo.addItem(tx("season", n=s_num), s_num)
                self.season_combo.currentIndexChanged.connect(self._on_season_changed)
                ep_head.addWidget(self.season_combo)
            elif len(seasons) == 1:
                s_lbl = QLabel(tx("season", n=seasons[0]))
                s_lbl.setObjectName("seasonBadge")
                ep_head.addWidget(s_lbl)

            ep_lay.addLayout(ep_head)

            self.ep_list_lay = QVBoxLayout()
            self.ep_list_lay.setContentsMargins(0, 4, 0, 0)
            self.ep_list_lay.setSpacing(8)
            ep_lay.addLayout(self.ep_list_lay)
            body_lay.addWidget(ep_section)

            # Abre na temporada do último episódio assistido (se houver)
            initial_season = seasons[0] if seasons else 1
            last_media = self.progress.get_media(media.key)
            if last_media and 0 <= last_media.get("index", 0) < len(media.episodes):
                initial_season = media.episodes[last_media["index"]].season
                if self.season_combo is not None:
                    idx = self.season_combo.findData(initial_season)
                    if idx >= 0:
                        self.season_combo.setCurrentIndex(idx)
            self._populate_season(initial_season)

        body_lay.addStretch(1)
        self.scroll.setWidget(body)
        outer.addWidget(self.scroll)

        # Botão circular ✕ flutuante sempre fixo no topo direito
        self.close_btn = QToolButton(self)
        self.close_btn.setObjectName("closeOverlay")
        self.close_btn.setIcon(make_icon("close", 16, "#ffffff"))
        self.close_btn.setIconSize(QSize(16, 16))
        self.close_btn.setFixedSize(36, 36)
        self.close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.close_btn.clicked.connect(on_close)

    def _primary_action(self) -> tuple[int, str]:
        last = self.progress.get_media(self.media.key)
        if self.media.kind == "movie":
            if last and not last.get("finished") and float(last.get("ratio", 0)) > 0.02:
                return 0, tx("continue_btn")
            return 0, tx("watch")
        if last:
            idx = int(last.get("index", 0))
            if last.get("finished") and idx + 1 < len(self.media.episodes):
                idx += 1
            if 0 <= idx < len(self.media.episodes):
                ep = self.media.episodes[idx]
                num = ep.number if ep.number is not None else (idx + 1)
                return idx, f"{tx('continue_btn')} S{ep.season:02d}E{num:02d}"
        return 0, tx("watch")

    def _on_season_changed(self, idx: int) -> None:
        if self.season_combo is not None and idx >= 0:
            self._populate_season(self.season_combo.itemData(idx))

    def _populate_season(self, season: int) -> None:
        while self.ep_list_lay.count():
            item = self.ep_list_lay.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

        eps = self.media.episodes_for_season(season)
        self.ep_count_lbl.setText(f"•  {tx('episodes_count', n=len(eps))}")

        last = self.progress.get_media(self.media.key)
        last_idx = int(last.get("index", -1)) if last else -1

        for idx, ep in enumerate(eps, 1):
            num = ep.number if ep.number is not None else idx
            p_info = self.progress.get_file(ep.path)
            row = _EpisodeRow(
                ep=ep,
                display_num=num,
                poster=self.src,
                progress_info=p_info,
                is_current=(ep.global_index == last_idx),
            )
            row.clicked.connect(lambda gi: self.play_requested.emit(self.media, gi))
            self.ep_list_lay.addWidget(row)

    def resizeEvent(self, e) -> None:
        super().resizeEvent(e)
        self.close_btn.move(self.width() - self.close_btn.width() - 18, 16)
        self.close_btn.raise_()


class DetailOverlay(QWidget):
    """Overlay modal que cobre a janela principal com fundo escurecido e fade-in."""

    closed = pyqtSignal()
    play_requested = pyqtSignal(object, int)

    def __init__(self, media: Media, meta: dict, progress: ProgressStore, parent: QWidget):
        super().__init__(parent)
        self.setGeometry(parent.rect())
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(40, 28, 40, 28)
        lay.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.card = _DetailCard(media, meta, progress, self.dismiss)
        self.card.play_requested.connect(self._on_play)
        lay.addWidget(self.card)
        self._fit_card()

        self._fx = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self._fx)
        self._anim = QPropertyAnimation(self._fx, b"opacity", self)
        self._anim.setDuration(190)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.start()

    def _fit_card(self) -> None:
        w = min(980, max(680, self.width() - 96))
        h = min(760, max(500, self.height() - 64))
        self.card.setFixedSize(w, h)

    def resizeEvent(self, e) -> None:
        super().resizeEvent(e)
        self._fit_card()

    def _on_play(self, media: Media, start_index: int) -> None:
        self.play_requested.emit(media, start_index)
        self.dismiss()

    def dismiss(self) -> None:
        self.closed.emit()
        self.deleteLater()

    def mousePressEvent(self, e) -> None:
        if not self.card.geometry().contains(e.position().toPoint()):
            self.dismiss()
        else:
            super().mousePressEvent(e)

    def paintEvent(self, e) -> None:
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(0, 0, 0, 195))
        card_r = QRectF(self.card.geometry())
        if card_r.isValid():
            draw_shadow(p, card_r, 16, 24)
