"""Cliente OMDb e worker paralelo para busca de metadados e capas."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import logging
import urllib.error
import urllib.parse

from PyQt6.QtCore import QThread, pyqtSignal

from app.core.config import POSTER_DIR, get_api_key
from app.core.i18n import get_lang, tx
from app.core.models import Media
from app.services.net import https_open
from app.services.translator import add_translation

log = logging.getLogger("zekflix.omdb")


class OmdbError(Exception):
    """Problema com a chave ou com o limite diário do OMDb."""


def omdb_request(**params) -> dict:
    api_key = get_api_key()
    if not api_key:
        raise OmdbError(tx("err_nokey"))
    params["apikey"] = api_key
    url = "https://www.omdbapi.com/?" + urllib.parse.urlencode(params)
    try:
        with https_open(url) as r:
            data = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code == 401:
            raise OmdbError(tx("err_key"))
        raise
    err = str(data.get("Error", ""))
    if data.get("Response") == "False":
        if "limit" in err.lower():
            raise OmdbError(tx("err_limit"))
        if "api key" in err.lower():
            raise OmdbError(tx("err_key"))
    return data


def fetch_metadata(m: Media, lang: str) -> dict:
    base = dict(t=m.title, type=m.kind, plot="full")
    data = omdb_request(**base, **({"y": m.year} if m.year else {}))
    if data.get("Response") != "True" and m.year:
        data = omdb_request(**base)
    if data.get("Response") != "True":
        return {"notfound": True}
    poster = data.get("Poster", "")
    if poster and poster != "N/A":
        dest = POSTER_DIR / (hashlib.md5(m.key.encode()).hexdigest() + ".jpg")
        try:
            with https_open(poster) as r, open(dest, "wb") as f:
                f.write(r.read())
            data["poster_file"] = str(dest)
        except Exception as exc:
            log.warning("Falha ao baixar pôster de %s: %s", m.title, exc)
    return add_translation(data, lang)


class MetaWorker(QThread):
    done = pyqtSignal(str, dict)
    error = pyqtSignal(str)

    def __init__(self, jobs: list[Media], cache: dict, max_workers: int = 5):
        super().__init__()
        self.jobs = jobs
        self.cache = cache
        self.max_workers = max_workers
        self.lang = get_lang()

    def _process(self, m: Media) -> tuple[str, dict]:
        old = self.cache.get(m.key)
        data = add_translation(dict(old), self.lang) if old else fetch_metadata(m, self.lang)
        return m.key, data

    def run(self) -> None:
        fails, last = 0, ""
        with ThreadPoolExecutor(max_workers=self.max_workers) as pool:
            futures = {pool.submit(self._process, m): m for m in self.jobs}
            for fut in as_completed(futures):
                if self.isInterruptionRequested():
                    for f in futures:
                        f.cancel()
                    return
                try:
                    key, data = fut.result()
                    self.done.emit(key, data)
                except OmdbError as e:
                    for f in futures:
                        f.cancel()
                    self.error.emit(str(e))
                    return
                except Exception as e:
                    fails += 1
                    last = f"{type(e).__name__}: {e}"
                    log.warning("Erro ao buscar metadados: %s", last)
        if fails:
            self.error.emit(
                f"{tx('err_fetch1', fails=fails)}\n\n{tx('reason')} {last}\n\n{tx('err_fetch2')}"
            )
