"""Reprodução de vídeos via mpv (embutido ou do sistema), com fallback para VLC/SO."""
from __future__ import annotations

import logging
import os
import shutil
import subprocess
import sys

from PyQt6.QtWidgets import QMessageBox

from app.core.config import app_dir
from app.core.i18n import tx

log = logging.getLogger("zekflix.player")


def find_mpv() -> str | None:
    """Procura o mpv embutido (Windows) e depois o do sistema."""
    local = app_dir() / "mpv" / ("mpv.exe" if os.name == "nt" else "mpv")
    return str(local) if local.exists() else shutil.which("mpv")


def play(files: list[str], start: int = 0) -> None:
    files = files[start:]
    if not files:
        return
    mpv = find_mpv()
    if mpv:
        cmd = [mpv, "--fs", "--save-position-on-quit", "--force-window=yes"] + files
    elif shutil.which("vlc"):
        cmd = ["vlc", "--fullscreen"] + files
    else:
        if os.name == "nt":
            os.startfile(files[0])
            return
        cmd = ["xdg-open", files[0]]

    env = os.environ.copy()
    if getattr(sys, "frozen", False):  # rodando empacotado (AppImage/PyInstaller)
        orig = env.pop("LD_LIBRARY_PATH_ORIG", None)
        if orig is not None:
            env["LD_LIBRARY_PATH"] = orig
        else:
            env.pop("LD_LIBRARY_PATH", None)
        for var in (
            "QT_PLUGIN_PATH",
            "QT_QPA_PLATFORM_PLUGIN_PATH",
            "PYTHONHOME",
            "PYTHONPATH",
        ):
            env.pop(var, None)
    try:
        subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=env,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except Exception as e:
        log.error("Falha ao abrir player: %s", e)
        QMessageBox.warning(
            None, "ZekFlix", f"{tx('player_err')}\n{e}\n\n{tx('player_hint')}"
        )
