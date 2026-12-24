"""Tradução automática de metadados e textos de interface com cache."""
from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request

from app.services.net import https_open


def _gt(q: str, tl: str) -> str:
    body = urllib.parse.urlencode(
        {"client": "gtx", "sl": "en", "tl": tl, "dt": "t", "q": q}
    ).encode()
    req = urllib.request.Request(
        "https://translate.googleapis.com/translate_a/single", data=body
    )
    with https_open(req) as r:
        res = json.loads(r.read().decode("utf-8"))
    return "".join(seg[0] for seg in res[0] if seg[0])


def translate_text(text: str, tl: str) -> str:
    """Traduz do inglês para o idioma 'tl'."""
    if not text or text == "N/A":
        return text
    parts, buf = [], ""
    for sent in re.split(r"(?<=[.!?])\s+", text):
        if buf and len(buf) + len(sent) > 800:
            parts.append(buf)
            buf = ""
        buf = (buf + " " + sent).strip()
    if buf:
        parts.append(buf)
    return " ".join(_gt(c, tl) for c in parts)


def translate_lines(lines: list[str], tl: str) -> list[str]:
    out: list[str] = []
    batch: list[str] = []
    size = 0

    def flush():
        if not batch:
            return
        parts = _gt("\n".join(batch), tl).split("\n")
        if len(parts) != len(batch):
            parts = [_gt(x, tl) for x in batch]
        out.extend(parts)
        batch.clear()

    for ln in lines:
        if batch and size + len(ln) > 1500:
            flush()
            size = 0
        batch.append(ln)
        size += len(ln) + 1
    flush()
    return out


def has_tr(meta: dict, lang: str) -> bool:
    return lang == "en" or lang in meta.get("tr", {}) or (lang == "pt" and "PlotPT" in meta)


def get_tr(meta: dict, lang: str) -> tuple[str | None, str | None]:
    """(descrição, gêneros) no idioma pedido; cai para o inglês se não houver."""
    if lang != "en":
        tr = meta.get("tr", {}).get(lang)
        if tr:
            return tr.get("Plot"), tr.get("Genre")
        if lang == "pt" and meta.get("PlotPT"):
            return meta["PlotPT"], meta.get("GenrePT") or meta.get("Genre")
    return meta.get("Plot"), meta.get("Genre")


def add_translation(data: dict, lang: str) -> dict:
    if data.get("notfound") or has_tr(data, lang):
        return data
    try:
        new = {
            "Plot": translate_text(data.get("Plot", ""), lang),
            "Genre": translate_text(data.get("Genre", ""), lang),
        }
        data["tr"] = {**data.get("tr", {}), lang: new}
    except Exception:
        pass  # sem tradução agora: tenta de novo na próxima abertura
    return data
