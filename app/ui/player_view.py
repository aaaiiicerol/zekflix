"""Player de vídeo 100% embutido estilo Netflix usando PyQt6.QtMultimedia (FFmpeg)."""
from __future__ import annotations

import logging
from pathlib import Path

from PyQt6.QtCore import QEvent, QPoint, QSize, Qt, QTimer, QUrl, pyqtSignal
from PyQt6.QtGui import QCursor
from PyQt6.QtMultimedia import QAudioOutput, QMediaMetaData, QMediaPlayer
from PyQt6.QtMultimediaWidgets import QVideoWidget
from PyQt6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QMenu,
    QMessageBox,
    QPushButton,
    QSlider,
    QStyle,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from app.core.i18n import tx
from app.core.models import Media
from app.core.progress import ProgressStore
from app.services.player import play as play_external
from app.ui.icons import make_icon

log = logging.getLogger("zekflix.player_view")


def _fmt_time(ms: int) -> str:
    if ms <= 0:
        return "0:00"
    total = ms // 1000
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    if h:
        return f"{h}:{m:02d}:{s:02d}"
    return f"{m}:{s:02d}"


class _SeekSlider(QSlider):
    """Slider que pula diretamente para o ponto clicado na trilha (estilo Netflix)."""

    seek_clicked = pyqtSignal(int)

    def mousePressEvent(self, e) -> None:
        if e.button() == Qt.MouseButton.LeftButton:
            val = QStyle.sliderValueFromPosition(
                self.minimum(), self.maximum(), int(e.position().x()), self.width()
            )
            self.setValue(val)
            self.seek_clicked.emit(val)
            e.accept()
            return
        super().mousePressEvent(e)


class PlayerView(QWidget):
    """Tela completa de reprodução embutida na janela principal do ZekFlix."""

    back_requested = pyqtSignal()
    toggle_fullscreen_requested = pyqtSignal()

    def __init__(self, progress: ProgressStore, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("playerRoot")
        self.setMouseTracking(True)

        self.progress = progress
        self.media: Media | None = None
        self.meta: dict = {}
        self.current_index: int = 0
        self._seeking = False
        self._pending_seek_ms: int = 0
        self._last_saved_pos: int = -1

        self.audio = QAudioOutput(self)
        self.audio.setVolume(0.9)

        self.player = QMediaPlayer(self)
        self.player.setAudioOutput(self.audio)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        # --- Barra superior ---
        self.top_bar = QWidget()
        self.top_bar.setObjectName("playerTopBar")
        self.top_bar.setFixedHeight(64)
        th = QHBoxLayout(self.top_bar)
        th.setContentsMargins(24, 0, 24, 0)
        th.setSpacing(14)

        self.btn_back = QPushButton("  " + tx("back"))
        self.btn_back.setObjectName("playerBackBtn")
        self.btn_back.setIcon(make_icon("back", 18, "#ffffff"))
        self.btn_back.setIconSize(QSize(18, 18))
        self.btn_back.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_back.clicked.connect(self.stop_and_back)
        th.addWidget(self.btn_back)

        self.title_lbl = QLabel("")
        self.title_lbl.setObjectName("playerTitle")
        th.addWidget(self.title_lbl, 1)

        self.btn_ext = QToolButton()
        self.btn_ext.setObjectName("playerCtrlBtn")
        self.btn_ext.setText("mpv")
        self.btn_ext.setToolTip(tx("open_external"))
        self.btn_ext.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_ext.clicked.connect(self._open_in_external)
        th.addWidget(self.btn_ext)

        lay.addWidget(self.top_bar)

        # --- Área do vídeo ---
        self.video = QVideoWidget()
        self.video.setObjectName("videoSurface")
        self.video.setMouseTracking(True)
        self.video.installEventFilter(self)
        self.player.setVideoOutput(self.video)
        lay.addWidget(self.video, 1)

        # --- Barra inferior (controles estilo Netflix) ---
        self.bottom_bar = QWidget()
        self.bottom_bar.setObjectName("playerBottomBar")
        bv = QVBoxLayout(self.bottom_bar)
        bv.setContentsMargins(24, 10, 24, 16)
        bv.setSpacing(8)

        # Linha da barra de progresso vermelha + tempos
        seek_row = QHBoxLayout()
        seek_row.setSpacing(12)

        self.time_cur = QLabel("0:00")
        self.time_cur.setObjectName("playerTime")
        seek_row.addWidget(self.time_cur)

        self.slider = _SeekSlider(Qt.Orientation.Horizontal)
        self.slider.setObjectName("playerSeek")
        self.slider.setRange(0, 0)
        self.slider.setCursor(Qt.CursorShape.PointingHandCursor)
        self.slider.sliderPressed.connect(self._on_seek_start)
        self.slider.sliderReleased.connect(self._on_seek_end)
        self.slider.sliderMoved.connect(self._on_seek_move)
        self.slider.seek_clicked.connect(self._seek_to)
        seek_row.addWidget(self.slider, 1)

        self.time_dur = QLabel("0:00")
        self.time_dur.setObjectName("playerTime")
        seek_row.addWidget(self.time_dur)
        bv.addLayout(seek_row)

        # Linha de botões
        ctrl = QHBoxLayout()
        ctrl.setSpacing(10)

        self.btn_play = self._ctrl_btn("pause", 22, self.toggle_play)
        self.btn_next = self._ctrl_btn("next", 20, self.play_next)
        self.btn_next.setToolTip(tx("next_ep"))
        self.btn_rew = self._ctrl_btn("rewind", 20, lambda: self.skip(-10_000))
        self.btn_fwd = self._ctrl_btn("forward", 20, lambda: self.skip(10_000))
        self.btn_mute = self._ctrl_btn("volume", 20, self.toggle_mute)

        self.vol_slider = QSlider(Qt.Orientation.Horizontal)
        self.vol_slider.setObjectName("playerVol")
        self.vol_slider.setRange(0, 100)
        self.vol_slider.setValue(90)
        self.vol_slider.setFixedWidth(92)
        self.vol_slider.setCursor(Qt.CursorShape.PointingHandCursor)
        self.vol_slider.valueChanged.connect(self._on_volume_changed)

        ctrl.addWidget(self.btn_play)
        ctrl.addWidget(self.btn_next)
        ctrl.addWidget(self.btn_rew)
        ctrl.addWidget(self.btn_fwd)
        ctrl.addSpacing(8)
        ctrl.addWidget(self.btn_mute)
        ctrl.addWidget(self.vol_slider)
        ctrl.addStretch(1)

        self.btn_audio = self._ctrl_btn("audio", 20, self._show_audio_menu)
        self.btn_audio.setToolTip(tx("audio_tracks"))
        ctrl.addWidget(self.btn_audio)

        self.btn_subs = self._ctrl_btn("subtitles", 20, self._show_subtitle_menu)
        self.btn_subs.setToolTip(tx("subtitle_tracks"))
        ctrl.addWidget(self.btn_subs)

        self.btn_fs = self._ctrl_btn("fullscreen", 19, self.toggle_fullscreen_requested.emit)
        ctrl.addWidget(self.btn_fs)

        bv.addLayout(ctrl)
        lay.addWidget(self.bottom_bar)

        # Sinais do QMediaPlayer
        self.player.positionChanged.connect(self._on_position)
        self.player.durationChanged.connect(self._on_duration)
        self.player.playbackStateChanged.connect(self._on_state)
        self.player.mediaStatusChanged.connect(self._on_media_status)
        self.player.errorOccurred.connect(self._on_error)

        # Timer para salvar progresso a cada 5s durante a reprodução
        self._save_timer = QTimer(self)
        self._save_timer.setInterval(5000)
        self._save_timer.timeout.connect(self.save_progress)

        # Auto-hide dos controles após 3.2s sem movimento do mouse
        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.setInterval(3200)
        self._hide_timer.timeout.connect(self._hide_chrome)

        # Polling leve de QCursor.pos() (100ms) para detectar movimento mesmo sobre
        # superfícies nativas do QVideoWidget que não propagam MouseMove no Windows/Wayland
        self._last_cursor_pos = QPoint()
        self._cursor_poll = QTimer(self)
        self._cursor_poll.setInterval(100)
        self._cursor_poll.timeout.connect(self._poll_cursor)

    def _ctrl_btn(self, icon_name: str, size: int, slot) -> QToolButton:
        b = QToolButton()
        b.setObjectName("playerCtrlBtn")
        b.setIcon(make_icon(icon_name, size, "#ffffff"))
        b.setIconSize(QSize(size, size))
        b.setFixedSize(38, 38)
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        b.clicked.connect(slot)
        return b

    def retranslate(self) -> None:
        self.btn_back.setText("  " + tx("back"))
        self.btn_ext.setToolTip(tx("open_external"))
        self.btn_audio.setToolTip(tx("audio_tracks"))
        self.btn_subs.setToolTip(tx("subtitle_tracks"))
        self.btn_next.setToolTip(tx("next_ep"))

    def load_media(self, media: Media, meta: dict, start_index: int = 0) -> None:
        self.media = media
        self.meta = meta or {}
        self.current_index = max(0, min(start_index, len(media.files) - 1))
        self._start_current()

    def _start_current(self) -> None:
        if not self.media or not self.media.files:
            return
        file_path = self.media.files[self.current_index]
        title = self.meta.get("Title") or self.media.title
        if self.media.kind == "series" and self.current_index < len(self.media.episodes):
            ep = self.media.episodes[self.current_index]
            num = ep.number if ep.number is not None else (self.current_index + 1)
            code = f"S{ep.season:02d}E{num:02d}"
            label = f"{title}   •   {code}" + (f" — {ep.title}" if ep.title != code else "")
            self.title_lbl.setText(label)
        else:
            self.title_lbl.setText(title)

        has_next = self.current_index + 1 < len(self.media.files)
        self.btn_next.setVisible(has_next)

        self._pending_seek_ms = self.progress.resume_position(file_path)
        self._last_saved_pos = -1
        self.slider.setRange(0, 0)
        self.time_cur.setText("0:00")
        self.time_dur.setText("0:00")

        self.player.setSource(QUrl.fromLocalFile(str(Path(file_path).resolve())))
        self.player.play()
        self._save_timer.start()
        self._last_cursor_pos = QCursor.pos()
        self._cursor_poll.start()
        self._show_chrome()

    def toggle_play(self) -> None:
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
            self.save_progress()
        else:
            self.player.play()
        self._show_chrome()

    def skip(self, delta_ms: int) -> None:
        dur = self.player.duration()
        if dur <= 0:
            return
        target = max(0, min(dur, self.player.position() + delta_ms))
        self.player.setPosition(target)
        self._show_chrome()

    def toggle_mute(self) -> None:
        muted = not self.audio.isMuted()
        self.audio.setMuted(muted)
        self.btn_mute.setIcon(make_icon("mute" if muted else "volume", 20, "#ffffff"))

    def _on_volume_changed(self, value: int) -> None:
        self.audio.setMuted(value == 0)
        self.audio.setVolume(value / 100.0)
        self.btn_mute.setIcon(make_icon("mute" if value == 0 else "volume", 20, "#ffffff"))

    def play_next(self) -> None:
        if not self.media or self.current_index + 1 >= len(self.media.files):
            return
        self.save_progress()
        self.current_index += 1
        self._start_current()

    def save_progress(self) -> None:
        if not self.media or not self.media.files:
            return
        dur = self.player.duration()
        pos = self.player.position()
        if dur > 0 and pos != self._last_saved_pos:
            self._last_saved_pos = pos
            file_path = self.media.files[self.current_index]
            self.progress.update(self.media.key, file_path, self.current_index, pos, dur)

    def stop_and_back(self) -> None:
        self._save_timer.stop()
        self._hide_timer.stop()
        self._cursor_poll.stop()
        self.save_progress()
        self.player.stop()
        self.player.setSource(QUrl())
        self.unsetCursor()
        self.video.unsetCursor()
        self.top_bar.setVisible(True)
        self.bottom_bar.setVisible(True)
        self.back_requested.emit()

    def _open_in_external(self) -> None:
        if not self.media:
            return
        files = self.media.files
        idx = self.current_index
        self.stop_and_back()
        play_external(files, idx)

    # --- Seek
    def _on_seek_start(self) -> None:
        self._seeking = True

    def _on_seek_move(self, val: int) -> None:
        self.time_cur.setText(_fmt_time(val))

    def _on_seek_end(self) -> None:
        self._seeking = False
        self.player.setPosition(self.slider.value())

    def _seek_to(self, val: int) -> None:
        self.player.setPosition(val)
        self.time_cur.setText(_fmt_time(val))

    # --- Sinais do QMediaPlayer
    def _on_position(self, pos: int) -> None:
        if not self._seeking:
            self.slider.setValue(pos)
            self.time_cur.setText(_fmt_time(pos))

    def _on_duration(self, dur: int) -> None:
        self.slider.setRange(0, dur)
        self.time_dur.setText(_fmt_time(dur))
        if self._pending_seek_ms > 0 and dur > self._pending_seek_ms:
            self.player.setPosition(self._pending_seek_ms)
            self._pending_seek_ms = 0

    def _on_state(self, state: QMediaPlayer.PlaybackState) -> None:
        playing = state == QMediaPlayer.PlaybackState.PlayingState
        self.btn_play.setIcon(make_icon("pause" if playing else "play", 22, "#ffffff"))
        if not playing:
            self._hide_timer.stop()
            self._show_chrome(auto_hide=False)
        else:
            self._hide_timer.start()

    def _on_media_status(self, status: QMediaPlayer.MediaStatus) -> None:
        if status == QMediaPlayer.MediaStatus.EndOfMedia:
            if self.media and self.media.files:
                dur = self.player.duration()
                file_path = self.media.files[self.current_index]
                if dur > 0:
                    self.progress.update(self.media.key, file_path, self.current_index, dur, dur)
            if self.media and self.current_index + 1 < len(self.media.files):
                self.current_index += 1
                self._start_current()
            else:
                self.stop_and_back()

    def _on_error(self, err, err_str: str) -> None:
        if err == QMediaPlayer.Error.NoError:
            return
        log.warning("Erro no player embutido (%s): %s", err, err_str)
        if not self.media:
            return
        res = QMessageBox.question(
            self,
            "ZekFlix",
            f"{tx('codec_fallback')}\n\n{err_str}",
        )
        if res == QMessageBox.StandardButton.Yes:
            self._open_in_external()
        else:
            self.stop_and_back()

    # --- Menus de Áudio e Legendas
    def _track_label(self, track_meta, index: int) -> str:
        title = track_meta.stringValue(QMediaMetaData.Key.Title)
        lang = track_meta.stringValue(QMediaMetaData.Key.Language)
        parts = [p for p in (title, lang) if p]
        return " — ".join(parts) if parts else tx("track_n", n=index + 1)

    def _show_audio_menu(self) -> None:
        tracks = self.player.audioTracks()
        menu = QMenu(self)
        cur = self.player.activeAudioTrack()
        if not tracks:
            act = menu.addAction(tx("track_n", n=1))
            act.setEnabled(False)
        else:
            for i, tm in enumerate(tracks):
                act = menu.addAction(self._track_label(tm, i))
                act.setCheckable(True)
                act.setChecked(i == cur)
                act.triggered.connect(lambda _, idx=i: self.player.setActiveAudioTrack(idx))
        menu.exec(self.btn_audio.mapToGlobal(self.btn_audio.rect().topLeft()))

    def _show_subtitle_menu(self) -> None:
        tracks = self.player.subtitleTracks()
        menu = QMenu(self)
        cur = self.player.activeSubtitleTrack()
        off_act = menu.addAction(tx("off"))
        off_act.setCheckable(True)
        off_act.setChecked(cur < 0)
        off_act.triggered.connect(lambda: self.player.setActiveSubtitleTrack(-1))
        for i, tm in enumerate(tracks):
            act = menu.addAction(self._track_label(tm, i))
            act.setCheckable(True)
            act.setChecked(i == cur)
            act.triggered.connect(lambda _, idx=i: self.player.setActiveSubtitleTrack(idx))
        menu.exec(self.btn_subs.mapToGlobal(self.btn_subs.rect().topLeft()))

    # --- Auto-hide e interações do mouse/teclado
    def _poll_cursor(self) -> None:
        if not self.isVisible():
            return
        pos = QCursor.pos()
        if pos != self._last_cursor_pos:
            self._last_cursor_pos = pos
            local = self.mapFromGlobal(pos)
            if self.rect().contains(local):
                self._show_chrome()

    def _show_chrome(self, auto_hide: bool = True) -> None:
        self.top_bar.setVisible(True)
        self.bottom_bar.setVisible(True)
        self.unsetCursor()
        self.video.unsetCursor()
        if auto_hide and self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self._hide_timer.start()

    def _hide_chrome(self) -> None:
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            # Não esconde se o mouse estiver sobre os controles ou um menu estiver aberto
            if QApplication.activePopupWidget() is not None:
                self._hide_timer.start()
                return
            pos = QCursor.pos()
            over_top = self.top_bar.isVisible() and self.top_bar.rect().contains(
                self.top_bar.mapFromGlobal(pos)
            )
            over_bot = self.bottom_bar.isVisible() and self.bottom_bar.rect().contains(
                self.bottom_bar.mapFromGlobal(pos)
            )
            if over_top or over_bot:
                self._hide_timer.start()
                return
            self.top_bar.setVisible(False)
            self.bottom_bar.setVisible(False)
            self.setCursor(Qt.CursorShape.BlankCursor)
            self.video.setCursor(Qt.CursorShape.BlankCursor)

    def mouseMoveEvent(self, e) -> None:
        self._show_chrome()
        super().mouseMoveEvent(e)

    def eventFilter(self, obj, event) -> bool:
        if obj is self.video:
            t = event.type()
            if t == QEvent.Type.MouseMove:
                self._show_chrome()
            elif t == QEvent.Type.MouseButtonRelease and event.button() == Qt.MouseButton.LeftButton:
                self.toggle_play()
                return True
            elif t == QEvent.Type.MouseButtonDblClick and event.button() == Qt.MouseButton.LeftButton:
                self.toggle_fullscreen_requested.emit()
                return True
        return super().eventFilter(obj, event)
