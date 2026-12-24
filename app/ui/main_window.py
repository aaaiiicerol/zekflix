"""Janela principal do ZekFlix: TopBar, filtros/ordenação, debounce, overlay e prints."""
from __future__ import annotations

import random
import sys
from pathlib import Path

from PyQt6.QtCore import QEvent, QLocale, QSize, Qt, QTimer
from PyQt6.QtGui import QColor, QIcon, QKeySequence, QLinearGradient, QPainter, QShortcut
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from app.core.config import (
    CONFIG_FILE,
    META_FILE,
    POSTER_DIR,
    app_dir,
    get_api_key,
    load_json,
    save_json,
    set_api_key,
    setup_logging,
)
from app.core.i18n import (
    LANGS,
    ask_language,
    get_lang,
    install_qt_translator,
    set_language,
    tx,
)
from app.core.models import Media
from app.core.progress import ProgressStore
from app.core.scanner import ScanWorker, natural_key
from app.services.omdb import MetaWorker
from app.services.translator import has_tr
from app.ui.card import Card
from app.ui.detail_overlay import DetailOverlay
from app.ui.grid import Grid
from app.ui.hero import Hero
from app.ui.icons import icon_pixmap, make_icon
from app.ui.player_view import PlayerView
from app.ui.row import Row
from app.ui.theme import clear_pixmap_cache, extract_genres, load_stylesheet


class TopBar(QWidget):
    def paintEvent(self, e) -> None:
        p = QPainter(self)
        g = QLinearGradient(0, 0, 0, self.height())
        g.setColorAt(0.0, QColor(8, 8, 10))
        g.setColorAt(1.0, QColor(20, 20, 20))
        p.fillRect(self.rect(), g)


class SearchBox(QFrame):
    """Campo de busca moderno com ícone vetorial de lupa e botão limpar."""

    def __init__(self, on_change):
        super().__init__()
        self.setObjectName("searchBox")
        self.setFixedHeight(38)

        h = QHBoxLayout(self)
        h.setContentsMargins(13, 0, 10, 0)
        h.setSpacing(8)

        self.icon_lbl = QLabel()
        self.icon_lbl.setPixmap(icon_pixmap("search", 15, "#a6a6b0"))
        h.addWidget(self.icon_lbl)

        self.input = QLineEdit()
        self.input.setObjectName("searchInput")
        self.input.setPlaceholderText(tx("search"))
        self.input.installEventFilter(self)
        self.input.textChanged.connect(self._on_text)
        h.addWidget(self.input, 1)

        self.clear_btn = QToolButton()
        self.clear_btn.setObjectName("clearBtn")
        self.clear_btn.setIcon(make_icon("close", 13, "#b8b8c0"))
        self.clear_btn.setIconSize(QSize(13, 13))
        self.clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clear_btn.setVisible(False)
        self.clear_btn.clicked.connect(self.input.clear)
        h.addWidget(self.clear_btn)

        self._debounce = QTimer(self)
        self._debounce.setSingleShot(True)
        self._debounce.setInterval(180)
        self._debounce.timeout.connect(on_change)

    def _on_text(self, text: str) -> None:
        self.clear_btn.setVisible(bool(text))
        self._debounce.start()

    def text(self) -> str:
        return self.input.text()

    def setPlaceholderText(self, txt: str) -> None:
        self.input.setPlaceholderText(txt)

    def focus_input(self) -> None:
        self.input.setFocus()
        self.input.selectAll()

    def eventFilter(self, obj, event) -> bool:
        if obj is self.input and event.type() in (
            QEvent.Type.FocusIn,
            QEvent.Type.FocusOut,
        ):
            self.setProperty("focused", event.type() == QEvent.Type.FocusIn)
            self.style().unpolish(self)
            self.style().polish(self)
        return super().eventFilter(obj, event)


class ZekFlix(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ZekFlix")
        self.resize(1360, 860)

        self.cfg = load_json(CONFIG_FILE, {})
        set_api_key(self.cfg.get("omdb_key", ""))
        set_language(self.cfg.get("lang", "en"))
        self.meta = load_json(META_FILE, {})
        self.progress = ProgressStore()

        self.items: list[Media] = []
        self.worker: MetaWorker | None = None
        self.scan_worker: ScanWorker | None = None
        self.filter = "all"
        self.selected_genre = ""
        self.sort_mode = "rating"
        self.cards: dict[str, list[Card]] = {}
        self.dirty = False
        self.hero_key: str | None = None
        self.overlay: DetailOverlay | None = None
        self._was_maximized_before_fs = False

        # Gravação de metadata.json em lote (evita I/O excessivo durante downloads)
        self._meta_save_pending = False
        self._save_timer = QTimer(self)
        self._save_timer.setSingleShot(True)
        self._save_timer.setInterval(1500)
        self._save_timer.timeout.connect(self._flush_meta)

        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        root = QWidget()
        root.setObjectName("root")
        self.stack.addWidget(root)
        v = QVBoxLayout(root)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)

        bar = TopBar()
        bar.setFixedHeight(76)
        h = QHBoxLayout(bar)
        h.setContentsMargins(56, 0, 48, 0)
        h.setSpacing(10)

        logo = QLabel("ZEKFLIX")
        logo.setObjectName("logo")
        h.addWidget(logo)
        h.addSpacing(20)

        self.navs: dict[str, QPushButton] = {}
        for key, label in (
            ("all", "nav_home"),
            ("movie", "nav_movies"),
            ("series", "nav_series"),
        ):
            b = QPushButton(tx(label))
            b.setObjectName("nav")
            b.setCheckable(True)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _, k=key: self.set_filter(k))
            self.navs[key] = b
            h.addWidget(b)
        self.navs["all"].setChecked(True)

        h.addStretch(1)

        self.search = SearchBox(self.refresh_view)
        h.addWidget(self.search)

        mb = QToolButton()
        mb.setObjectName("iconBtn")
        mb.setIcon(make_icon("settings", 20, "#c8c8d0"))
        mb.setIconSize(QSize(20, 20))
        mb.setFixedSize(36, 36)
        mb.setCursor(Qt.CursorShape.PointingHandCursor)
        mb.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        menu = QMenu(self)
        self.acts = {}
        for k, fn in (
            ("m_folder", self.choose_folder),
            ("m_key", self.change_key),
            ("m_lang", self.change_lang),
            ("m_rescan", self.rescan),
            ("m_clear", self.clear_cache),
        ):
            self.acts[k] = menu.addAction(tx(k), fn)
        mb.setMenu(menu)
        h.addWidget(mb)
        v.addWidget(bar)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.viewport().setAutoFillBackground(False)
        v.addWidget(self.scroll, 1)

        self.status = QLabel("")
        self.status.setObjectName("status")
        v.addWidget(self.status)

        # Página 1: Player 100% embutido
        self.player_view = PlayerView(self.progress, self)
        self.player_view.back_requested.connect(self._exit_player)
        self.player_view.toggle_fullscreen_requested.connect(self._toggle_fullscreen)
        self.stack.addWidget(self.player_view)

        # Atalhos de teclado (biblioteca + player; atalhos do player só ficam ativos durante a reprodução)
        QShortcut(QKeySequence("Ctrl+F"), self, activated=self._shortcut_search)
        QShortcut(QKeySequence("Escape"), self, activated=self._handle_escape)
        self._player_shortcuts = [
            QShortcut(QKeySequence("Space"), self, activated=self._shortcut_play_pause),
            QShortcut(QKeySequence("Left"), self, activated=lambda: self._shortcut_skip(-10_000)),
            QShortcut(QKeySequence("Right"), self, activated=lambda: self._shortcut_skip(10_000)),
            QShortcut(QKeySequence("F"), self, activated=self._shortcut_fullscreen),
            QShortcut(QKeySequence("M"), self, activated=self._shortcut_mute),
        ]
        for sc in self._player_shortcuts:
            sc.setEnabled(False)

    def _in_player(self) -> bool:
        return self.stack.currentWidget() is self.player_view

    def _shortcut_search(self) -> None:
        if not self._in_player():
            self.search.focus_input()

    def _shortcut_play_pause(self) -> None:
        if self._in_player():
            self.player_view.toggle_play()

    def _shortcut_skip(self, delta_ms: int) -> None:
        if self._in_player():
            self.player_view.skip(delta_ms)

    def _shortcut_fullscreen(self) -> None:
        if self._in_player():
            self._toggle_fullscreen()

    def _shortcut_mute(self) -> None:
        if self._in_player():
            self.player_view.toggle_mute()

    def _toggle_fullscreen(self) -> None:
        if self.isFullScreen():
            if self._was_maximized_before_fs:
                self.showMaximized()
            else:
                self.showNormal()
        else:
            self._was_maximized_before_fs = self.isMaximized()
            self.showFullScreen()

    def _handle_escape(self) -> None:
        if self._in_player():
            if self.isFullScreen():
                self._toggle_fullscreen()
            else:
                self.player_view.stop_and_back()
        elif self.overlay is not None:
            self.overlay.dismiss()
        elif self.search.text():
            self.search.input.clear()

    def play_media(self, media: Media, start_index: int | None = None) -> None:
        if not media.files:
            return
        if self.overlay is not None:
            self.overlay.dismiss()
        if start_index is None:
            last = self.progress.get_media(media.key)
            if last:
                idx = int(last.get("index", 0))
                if media.kind == "series" and last.get("finished") and idx + 1 < len(media.files):
                    idx += 1
                start_index = idx
            else:
                start_index = 0
        self.stack.setCurrentWidget(self.player_view)
        for sc in self._player_shortcuts:
            sc.setEnabled(True)
        self.player_view.load_media(media, self.meta.get(media.key, {}), start_index)

    def _exit_player(self) -> None:
        for sc in self._player_shortcuts:
            sc.setEnabled(False)
        if self.isFullScreen():
            self._toggle_fullscreen()
        self.stack.setCurrentIndex(0)
        self.refresh_view()

    def resizeEvent(self, e) -> None:
        super().resizeEvent(e)
        if self.overlay is not None:
            self.overlay.setGeometry(self.rect())

    # --- idioma
    def ensure_lang(self) -> None:
        if "lang" in self.cfg:
            return
        guess = QLocale.system().name().replace("_", "-")
        guess = guess if guess in LANGS else guess.split("-")[0]
        code = ask_language(self, guess if guess in LANGS else "en") or "en"
        self.apply_language(code)

    def apply_language(self, code: str) -> None:
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            set_language(code)
        finally:
            QApplication.restoreOverrideCursor()
        self.cfg["lang"] = get_lang()
        save_json(CONFIG_FILE, self.cfg)
        install_qt_translator(QApplication.instance(), get_lang())
        self.retranslate()

    def change_lang(self) -> None:
        code = ask_language(self, get_lang())
        if code and code != get_lang():
            self.selected_genre = ""
            self.apply_language(code)
            if self.cfg.get("library"):
                self.rescan()
            else:
                self.refresh_view()

    def retranslate(self) -> None:
        names = {"all": "nav_home", "movie": "nav_movies", "series": "nav_series"}
        for k, b in self.navs.items():
            b.setText(tx(names[k]))
        self.search.setPlaceholderText(tx("search"))
        for k, a in self.acts.items():
            a.setText(tx(k))
        self.player_view.retranslate()

    # --- chave do OMDb
    def ensure_key(self) -> None:
        if not get_api_key():
            self.ask_key()

    def ask_key(self) -> bool:
        text, ok = QInputDialog.getText(
            self, tx("key_title"), tx("key_text"), text=get_api_key()
        )
        if ok and text.strip():
            self.cfg["omdb_key"] = text.strip()
            save_json(CONFIG_FILE, self.cfg)
            set_api_key(text)
            return True
        return False

    def change_key(self) -> None:
        if self.ask_key() and self.cfg.get("library"):
            self.rescan()

    def on_error(self, msg: str) -> None:
        self.status.setText(msg)
        hint = (
            "\n\n" + tx("hint_key")
            if msg in (tx("err_key"), tx("err_nokey"))
            else ""
        )
        QMessageBox.warning(self, "ZekFlix — OMDb", msg + hint)

    # --- pasta
    def ensure_folder(self) -> bool:
        p = self.cfg.get("library")
        if p and Path(p).is_dir():
            return True
        QMessageBox.information(self, tx("welcome_title"), tx("welcome_text"))
        return self.choose_folder()

    def choose_folder(self) -> bool:
        d = QFileDialog.getExistingDirectory(
            self, tx("folder_title"), self.cfg.get("library", str(Path.home()))
        )
        if not d:
            return False
        self.cfg["library"] = d
        save_json(CONFIG_FILE, self.cfg)
        self.rescan()
        return True

    # --- biblioteca
    def rescan(self) -> None:
        lib = self.cfg.get("library")
        if not lib:
            return
        if self.scan_worker and self.scan_worker.isRunning():
            self.scan_worker.requestInterruption()
            self.scan_worker.wait()
        self.status.setText(tx("st_scan"))
        self.scan_worker = ScanWorker(Path(lib))
        self.scan_worker.finished_scan.connect(self._on_scan_done)
        self.scan_worker.start()

    def _on_scan_done(self, items: list[Media]) -> None:
        self.items = items
        self.refresh_view()
        lang = get_lang()
        pending = [
            m
            for m in self.items
            if m.key not in self.meta
            or (not self.meta[m.key].get("notfound") and not has_tr(self.meta[m.key], lang))
        ]
        if self.worker and self.worker.isRunning():
            self.worker.requestInterruption()
            self.worker.wait()
        if pending and not get_api_key():
            self.status.setText(tx("st_nokey"))
            return
        if pending:
            self.status.setText(tx("st_fetch", n=len(pending)))
            self.worker = MetaWorker(pending, dict(self.meta))
            self.worker.done.connect(self.on_meta)
            self.worker.error.connect(self.on_error)
            self.worker.finished.connect(self.on_finished)
            self.worker.start()
        else:
            self.on_finished()

    def _flush_meta(self) -> None:
        if self._meta_save_pending:
            self._meta_save_pending = False
            save_json(META_FILE, self.meta)

    def on_finished(self) -> None:
        self._flush_meta()
        self.status.setText(
            tx("st_lib", n=len(self.items), path=self.cfg.get("library", ""))
        )
        if self.dirty:
            self.dirty = False
            self.refresh_view()

    def on_meta(self, key: str, data: dict) -> None:
        self.meta[key] = data
        self._meta_save_pending = True
        if not self._save_timer.isActive():
            self._save_timer.start()
        self.dirty = True
        for c in self.cards.get(key, []):
            c.set_meta(data)

    def clear_cache(self) -> None:
        if (
            QMessageBox.question(self, "ZekFlix", tx("clear_q"))
            != QMessageBox.StandardButton.Yes
        ):
            return
        self.meta = {}
        self._meta_save_pending = False
        save_json(META_FILE, self.meta)
        clear_pixmap_cache()
        for f in POSTER_DIR.glob("*"):
            f.unlink(missing_ok=True)
        self.rescan()

    def set_filter(self, k: str) -> None:
        self.filter = k
        self.selected_genre = ""
        for kk, b in self.navs.items():
            b.setChecked(kk == k)
        self.refresh_view()

    # --- ordenação e filtros
    def rating(self, m: Media) -> float:
        try:
            return float(self.meta.get(m.key, {}).get("imdbRating", 0))
        except (TypeError, ValueError):
            return 0.0

    def year_num(self, m: Media) -> int:
        raw = str(self.meta.get(m.key, {}).get("Year") or m.year or "")
        digits = "".join(ch for ch in raw[:4] if ch.isdigit())
        return int(digits) if len(digits) == 4 else 0

    def _available_genres(self, pool: list[Media]) -> list[str]:
        genres: set[str] = set()
        for m in pool:
            genres.update(extract_genres(self.meta.get(m.key)))
        return sorted(genres, key=str.lower)

    def _apply_sort(self, items: list[Media]) -> list[Media]:
        if self.sort_mode == "rating":
            return sorted(items, key=lambda m: (-self.rating(m), natural_key(m.title)))
        if self.sort_mode == "year":
            return sorted(items, key=lambda m: (-self.year_num(m), natural_key(m.title)))
        return sorted(items, key=lambda m: natural_key(self.meta.get(m.key, {}).get("Title") or m.title))

    def _on_genre_changed(self, combo: QComboBox) -> None:
        self.selected_genre = combo.currentData() or ""
        self.refresh_view()

    def _on_sort_changed(self, combo: QComboBox) -> None:
        self.sort_mode = combo.currentData() or "rating"
        self.refresh_view()

    def make_card(self, m: Media) -> Card:
        c = Card(m, self.meta.get(m.key), progress_ratio=self.progress.media_ratio(m.key))
        c.clicked.connect(self.open_item)
        self.cards.setdefault(m.key, []).append(c)
        return c

    def _build_filter_header(self, title_text: str, pool: list[Media]) -> QWidget:
        wrap = QWidget()
        h = QHBoxLayout(wrap)
        h.setContentsMargins(56, 22, 56, 6)
        h.setSpacing(12)

        head = QLabel(title_text)
        head.setObjectName("head")
        h.addWidget(head)
        h.addStretch(1)

        genres = self._available_genres(pool)
        if genres:
            g_box = QComboBox()
            g_box.addItem(tx("genre_all"), "")
            for g in genres:
                g_box.addItem(g, g)
            idx = g_box.findData(self.selected_genre)
            if idx >= 0:
                g_box.setCurrentIndex(idx)
            g_box.currentIndexChanged.connect(lambda _, cb=g_box: self._on_genre_changed(cb))
            h.addWidget(g_box)

        s_box = QComboBox()
        for code, key in (("rating", "sort_rating"), ("year", "sort_year"), ("az", "sort_az")):
            s_box.addItem(tx(key), code)
        s_idx = s_box.findData(self.sort_mode)
        if s_idx >= 0:
            s_box.setCurrentIndex(s_idx)
        s_box.currentIndexChanged.connect(lambda _, cb=s_box: self._on_sort_changed(cb))
        h.addWidget(s_box)
        return wrap

    def refresh_view(self) -> None:
        sb = self.scroll.verticalScrollBar()
        keep = sb.value()
        self.cards = {}

        content = QWidget()
        content.setObjectName("content")
        lay = QVBoxLayout(content)
        lay.setContentsMargins(0, 0, 0, 44)
        lay.setSpacing(22)

        q = self.search.text().strip().lower()
        base_pool = [
            m
            for m in self.items
            if self.filter in ("all", m.kind)
            and (
                not q
                or q in m.title.lower()
                or q in str(self.meta.get(m.key, {}).get("Title", "")).lower()
            )
        ]

        items = base_pool
        if self.selected_genre:
            items = [
                m
                for m in base_pool
                if self.selected_genre in extract_genres(self.meta.get(m.key))
            ]

        if not items:
            if self.filter != "all" or q or self.selected_genre:
                name = (
                    tx("results", q=q)
                    if q
                    else tx("nav_movies" if self.filter == "movie" else "nav_series")
                )
                lay.addWidget(self._build_filter_header(name, base_pool))
            msg = QLabel(tx("empty_none") if self.items else tx("empty_lib"))
            msg.setObjectName("empty")
            msg.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lay.addSpacing(80)
            lay.addWidget(msg)
            lay.addStretch(1)
        elif self.filter == "all" and not q and not self.selected_genre:
            self.add_home(lay, items)
        else:
            name = (
                tx("results", q=q)
                if q
                else tx("nav_movies" if self.filter == "movie" else "nav_series")
            )
            lay.addWidget(self._build_filter_header(name, base_pool))
            sorted_items = self._apply_sort(items)
            lay.addWidget(Grid([self.make_card(m) for m in sorted_items]))
            lay.addStretch(1)

        self.scroll.setWidget(content)
        QTimer.singleShot(0, lambda: sb.setValue(keep))

    def add_home(self, lay: QVBoxLayout, items: list[Media]) -> None:
        cands = sorted(
            (m for m in items if self.meta.get(m.key, {}).get("poster_file")),
            key=self.rating,
            reverse=True,
        )[:5]
        if cands:
            keys = [m.key for m in cands]
            if self.hero_key not in keys:
                self.hero_key = random.choice(keys)
            start_idx = keys.index(self.hero_key)
            entries = [(m, self.meta[m.key]) for m in cands]
            hero = Hero(entries, start_index=start_idx)
            hero.watch.connect(lambda m: self.play_media(m))
            hero.info.connect(self.open_item)
            lay.addWidget(hero)
        else:
            lay.addSpacing(10)

        # Fileira "Continuar assistindo" no topo quando houver progresso salvo
        by_key = {m.key: m for m in items}
        cw_items = [by_key[k] for k in self.progress.continue_watching_keys() if k in by_key]
        if cw_items:
            lay.addWidget(Row(tx("row_continue"), [self.make_card(m) for m in cw_items]))

        top = [
            m
            for m in sorted(items, key=self.rating, reverse=True)
            if self.rating(m) > 0
        ][:15]
        for name, group in (
            (tx("row_top"), top),
            (tx("nav_movies"), [m for m in items if m.kind == "movie"]),
            (tx("nav_series"), [m for m in items if m.kind == "series"]),
        ):
            if group:
                lay.addWidget(Row(name, [self.make_card(m) for m in group]))
        lay.addStretch(1)

    def open_item(self, m: Media) -> None:
        if self.overlay is not None:
            self.overlay.dismiss()
        self.overlay = DetailOverlay(m, self.meta.get(m.key, {}), self.progress, self)
        self.overlay.closed.connect(self._on_overlay_closed)
        self.overlay.play_requested.connect(self.play_media)
        self.overlay.show()
        self.overlay.raise_()

    def _on_overlay_closed(self) -> None:
        self.overlay = None

    def closeEvent(self, e) -> None:
        if self._in_player():
            self.player_view.save_progress()
            self.player_view.player.stop()
        self._flush_meta()
        if self.scan_worker and self.scan_worker.isRunning():
            self.scan_worker.requestInterruption()
            self.scan_worker.wait(2000)
        if self.worker and self.worker.isRunning():
            self.worker.requestInterruption()
            self.worker.wait(3000)
        super().closeEvent(e)


def take_prints(w: ZekFlix, out_dir: Path | None = None) -> None:
    """python3 zekflix.py --prints -> salva 4 prints em ~/zekflix-prints"""
    out = out_dir or (Path.home() / "zekflix-prints")
    out.mkdir(parents=True, exist_ok=True)

    def save(name: str, widget: QWidget) -> None:
        widget.grab().save(str(out / name))
        print("salvo:", out / name)

    def s1():
        save("1-inicio.png", w)
        w.set_filter("movie")
        QTimer.singleShot(900, s2)

    def s2():
        save("2-filmes.png", w)
        w.set_filter("series")
        QTimer.singleShot(900, s3)

    def s3():
        save("3-series.png", w)
        m = next((m for m in w.items if m.kind == "series"), None) or (
            w.items[0] if w.items else None
        )
        if not m:
            QApplication.quit()
            return
        w.open_item(m)

        def s4():
            save("4-detalhes.png", w)
            QApplication.quit()

        QTimer.singleShot(900, s4)

    s1()


def main() -> None:
    setup_logging()
    app = QApplication(sys.argv)
    app.setApplicationName("ZekFlix")
    app.setStyleSheet(load_stylesheet())
    if sys.platform == "win32":
        try:
            import ctypes

            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "ezekielso.ZekFlix"
            )
        except Exception:
            pass
    icon = Path(getattr(sys, "_MEIPASS", app_dir())) / "zekflix.png"
    if icon.exists():
        app.setWindowIcon(QIcon(str(icon)))
    w = ZekFlix()
    w.show()
    w.ensure_lang()
    install_qt_translator(app, get_lang())
    w.ensure_key()
    if not w.ensure_folder():
        sys.exit(0)
    if not w.items:
        w.rescan()
    if "--prints" in sys.argv:
        QTimer.singleShot(5000, lambda: take_prints(w))
    sys.exit(app.exec())
