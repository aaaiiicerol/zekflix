"""Configurações, caminhos persistentes, logging e utilidades de JSON."""
from __future__ import annotations

import json
import logging
import os
import sys
from pathlib import Path

OMDB_API_KEY = ""  # cada usuário informa a sua (fica em config.json)


def set_api_key(key: str | None) -> None:
    global OMDB_API_KEY
    OMDB_API_KEY = (key or "").strip()


def get_api_key() -> str:
    return OMDB_API_KEY


def app_dir() -> Path:
    """Pasta onde está o programa (ou o .py raiz)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parents[2]


if (app_dir() / "portable.txt").exists():  # modo portátil: tudo na pasta do programa
    CONFIG_DIR = CACHE_DIR = app_dir() / "data"
elif os.name == "nt":  # Windows instalado
    CONFIG_DIR = Path(os.environ.get("APPDATA", str(Path.home()))) / "ZekFlix"
    CACHE_DIR = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "ZekFlix"
else:  # Linux / macOS
    CONFIG_DIR = Path.home() / ".config" / "zekflix"
    CACHE_DIR = Path.home() / ".cache" / "zekflix"

POSTER_DIR = CACHE_DIR / "posters"
CONFIG_FILE = CONFIG_DIR / "config.json"
META_FILE = CACHE_DIR / "metadata.json"
LOG_FILE = CACHE_DIR / "zekflix.log"

for _d in (CONFIG_DIR, CACHE_DIR, POSTER_DIR):
    _d.mkdir(parents=True, exist_ok=True)


def setup_logging() -> logging.Logger:
    logger = logging.getLogger("zekflix")
    if logger.handlers:
        return logger
    logger.setLevel(logging.INFO)
    try:
        handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
        handler.setFormatter(
            logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
        )
        logger.addHandler(handler)
    except Exception:
        logger.addHandler(logging.NullHandler())
    return logger


def load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def save_json(path: Path, data) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(path)
