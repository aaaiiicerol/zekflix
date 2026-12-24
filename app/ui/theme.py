"""Constantes visuais, carregamento de QSS, cache de pixmaps e helpers de texto."""
from __future__ import annotations

from collections import OrderedDict
from pathlib import Path
import sys

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPixmap

from app.core.i18n import get_lang, tx
from app.services.translator import get_tr

RED = "#E50914"
BG = "#141414"

PW, PH = 170, 255  # pôster em repouso
BW, BH = 186, 279  # pôster com zoom (hover)
CW, CH = 196, 292  # espaço de cada card

AA = QPainter.RenderHint.Antialiasing
SM = QPainter.RenderHint.SmoothPixmapTransform
COVER = Qt.AspectRatioMode.KeepAspectRatioByExpanding
SMOOTH = Qt.TransformationMode.SmoothTransformation
ALIGN_C = int(Qt.AlignmentFlag.AlignCenter) | int(Qt.TextFlag.TextWordWrap)

_POSTER_CACHE: OrderedDict[str, QPixmap] = OrderedDict()
_ROUNDED_CACHE: OrderedDict[tuple, QPixmap] = OrderedDict()
_MAX_CACHE = 256


def _lru_put(cache: OrderedDict, key, value) -> None:
    cache[key] = value
    cache.move_to_end(key)
    while len(cache) > _MAX_CACHE:
        cache.popitem(last=False)


def clear_pixmap_cache() -> None:
    _POSTER_CACHE.clear()
    _ROUNDED_CACHE.clear()


def load_stylesheet() -> str:
    qss_path = Path(__file__).with_name("styles.qss")
    if not qss_path.exists() and hasattr(sys, "_MEIPASS"):
        qss_path = Path(sys._MEIPASS) / "app" / "ui" / "styles.qss"
    try:
        return qss_path.read_text(encoding="utf-8")
    except Exception:
        return ""


def cover(pm: QPixmap, w: int, h: int) -> QPixmap:
    return pm.scaled(w, h, COVER, SMOOTH)


def blur_cover(pm: QPixmap, w: int, h: int) -> QPixmap:
    small = pm.scaled(40, 60, Qt.AspectRatioMode.IgnoreAspectRatio, SMOOTH)
    return cover(small, w, h)


def poster_pixmap(meta: dict | None) -> QPixmap:
    pf = (meta or {}).get("poster_file")
    if not pf:
        return QPixmap()
    cached = _POSTER_CACHE.get(pf)
    if cached is not None:
        _POSTER_CACHE.move_to_end(pf)
        return cached
    if Path(pf).exists():
        pm = QPixmap(pf)
        if not pm.isNull():
            _lru_put(_POSTER_CACHE, pf, pm)
            return pm
    return QPixmap()


def placeholder(title: str, w: int, h: int) -> QPixmap:
    pm = QPixmap(w, h)
    p = QPainter(pm)
    g = QLinearGradient(0, 0, w, h)
    g.setColorAt(0, QColor("#30303b"))
    g.setColorAt(1, QColor("#15151b"))
    p.fillRect(0, 0, w, h, g)
    f = QFont()
    f.setPixelSize(17)
    f.setBold(True)
    p.setFont(f)
    p.setPen(QColor("#cfcfd6"))
    p.drawText(QRectF(14, 14, w - 28, h - 28), ALIGN_C, title)
    p.end()
    return pm


def rounded(pm: QPixmap, w: int, h: int, r: int, cache_key: str | None = None) -> QPixmap:
    if cache_key is not None:
        ck = (cache_key, w, h, r)
        cached = _ROUNDED_CACHE.get(ck)
        if cached is not None:
            _ROUNDED_CACHE.move_to_end(ck)
            return cached

    out = QPixmap(w, h)
    out.fill(Qt.GlobalColor.transparent)
    p = QPainter(out)
    p.setRenderHints(AA | SM)
    path = QPainterPath()
    path.addRoundedRect(QRectF(0, 0, w, h), r, r)
    p.setClipPath(path)
    c = cover(pm, w, h)
    p.drawPixmap((w - c.width()) // 2, (h - c.height()) // 2, c)
    p.end()

    if cache_key is not None:
        _lru_put(_ROUNDED_CACHE, (cache_key, w, h, r), out)
    return out


def draw_shadow(p: QPainter, r: QRectF, radius: float, spread: int) -> None:
    p.setPen(Qt.PenStyle.NoPen)
    for i in range(spread):
        p.setBrush(QColor(0, 0, 0, int(46 * (1 - i / spread) ** 2)))
        p.drawRoundedRect(r.adjusted(-i, -i + 4, i, i + 4), radius + i, radius + i)


def meta_line(meta: dict) -> str:
    bits = [
        meta.get("Year"),
        meta.get("Rated"),
        meta.get("Runtime"),
        get_tr(meta, get_lang())[1],
    ]
    line = "  •  ".join(b for b in bits if b and b != "N/A")
    rating = meta.get("imdbRating")
    if rating and rating != "N/A":
        prefix = f"<span style='color:#f5c518;font-weight:700'>★ {rating}</span>"
        line = f"{prefix}  •  {line}" if line else prefix
    return line


def plot_text(meta: dict) -> str:
    txt = get_tr(meta, get_lang())[0]
    return txt if txt and txt != "N/A" else tx("no_plot")


def extract_genres(meta: dict | None) -> list[str]:
    if not meta:
        return []
    raw = get_tr(meta, get_lang())[1] or meta.get("Genre")
    if not raw or raw == "N/A":
        return []
    return [g.strip() for g in raw.split(",") if g.strip()]
