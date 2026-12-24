"""Varredura da biblioteca local e parsing inteligente de títulos e episódios."""
from __future__ import annotations

import re
from pathlib import Path

from PyQt6.QtCore import QThread, pyqtSignal

from app.core.models import Episode, Media

VIDEO_EXT = {
    ".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm", ".m4v",
    ".mpg", ".mpeg", ".ts", ".m2ts", ".3gp", ".ogv", ".divx", ".vob",
}

IGNORE_DIRS = {"extras", "featurettes", "sample", "samples", "trailers", "bonus", "behind the scenes"}

_RE_SE = re.compile(r"(?:^|[\s._\-\(\[])[Ss](\d{1,2})[\s._\-]*[Ee](\d{1,3})(?:[\s._\-\)\]]|$)")
_RE_X = re.compile(r"(?:^|[\s._\-\(\[])(\d{1,2})[xX](\d{1,3})(?:[\s._\-\)\]]|$)")
_RE_EP = re.compile(r"(?:^|[\s._\-])(?:ep(?:is[oó]dio|isode)?|e)[\s._\-]*(\d{1,3})(?:[\s._\-]|$)", re.I)
_RE_SEASON_DIR = re.compile(r"(?:season|temporada|temp|s)[\s._\-]*(\d{1,2})", re.I)
_RE_JUNK = re.compile(
    r"\b(2160p|1080p|720p|480p|4k|uhd|hdr|hdr10|dv|bluray|blu-ray|bdrip|brrip|web-?dl|webrip|"
    r"hdtv|dvdrip|x264|x265|h\.?264|h\.?265|hevc|av1|aac|ac3|eac3|dts|atmos|truehd|dual|"
    r"dublado|legendado|nacional|multi|repack|proper|extended|remux|10bit)\b.*",
    re.I,
)


def natural_key(s) -> list:
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", str(s))]


def parse_name(name: str) -> tuple[str, str]:
    """'Matrix (1999) [1080p]' -> ('Matrix', '1999')"""
    s = re.sub(r"[._]", " ", name)
    s = re.sub(r"\[[^\]]*\]", " ", s)
    m = re.search(r"[\(\s]((?:19|20)\d{2})\)?(?:\s|$)", s + " ")
    year = m.group(1) if m else ""
    if m and m.start() > 0:
        s = s[: m.start()]
    s = re.sub(r"[\(\)]", " ", s)
    s = _RE_JUNK.sub("", s)
    return re.sub(r"\s+", " ", s).strip() or name, year


def _season_from_parents(rel_path: Path) -> int | None:
    for part in rel_path.parts[:-1]:
        m = _RE_SEASON_DIR.search(part)
        if m:
            return int(m.group(1))
    return None


def _clean_episode_title(stem: str, series_title: str) -> str:
    s = re.sub(r"\[[^\]]*\]", " ", stem)
    s = re.sub(r"[._]", " ", s)
    s = _RE_JUNK.sub("", s)
    # Remove prefixo com nome da série se presente
    if series_title:
        pattern = re.compile(r"^\s*" + re.escape(series_title) + r"[\s\-:]*", re.I)
        s = pattern.sub("", s)
    # Remove código S01E02 ou 1x02 do texto do título
    s = _RE_SE.sub(" ", s)
    s = _RE_X.sub(" ", s)
    s = re.sub(r"^[\s\-–—:]+|[\s\-–—:]+$", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def parse_episode(file_path: Path, root_dir: Path, series_title: str, global_index: int) -> Episode:
    rel = file_path.relative_to(root_dir)
    stem = file_path.stem
    season: int | None = None
    number: int | None = None

    m = _RE_SE.search(stem) or _RE_X.search(stem)
    if m:
        season = int(m.group(1))
        number = int(m.group(2))
    else:
        season = _season_from_parents(rel)
        m_ep = _RE_EP.search(stem)
        if m_ep:
            number = int(m_ep.group(1))

    if season is None:
        season = 1

    clean = _clean_episode_title(stem, series_title)
    if not clean:
        if number is not None:
            clean = f"S{season:02d}E{number:02d}"
        else:
            clean = stem

    return Episode(
        path=str(file_path),
        season=season,
        number=number,
        title=clean,
        global_index=global_index,
    )


def _is_ignored(rel_path: Path) -> bool:
    for part in rel_path.parts[:-1]:
        if part.lower() in IGNORE_DIRS or part.startswith("."):
            return True
    name_low = rel_path.stem.lower()
    return "sample" in name_low and len(name_low) < 24


def _looks_like_series(vids: list[Path], root_dir: Path) -> bool:
    if len(vids) > 1:
        return True
    if len(vids) == 1:
        rel = vids[0].relative_to(root_dir)
        if _RE_SE.search(vids[0].stem) or _RE_X.search(vids[0].stem):
            return True
        if _season_from_parents(rel) is not None:
            return True
    return False


def scan_library(root: Path) -> list[Media]:
    items: list[Media] = []
    if not root.is_dir():
        return items

    for entry in sorted(root.iterdir(), key=lambda p: natural_key(p.name)):
        if entry.name.startswith("."):
            continue
        if entry.is_dir():
            all_vids = [
                f
                for f in entry.rglob("*")
                if f.is_file()
                and f.suffix.lower() in VIDEO_EXT
                and not _is_ignored(f.relative_to(entry))
            ]
            vids = sorted(all_vids, key=lambda f: natural_key(f.relative_to(entry)))
            if not vids:
                continue
            t, y = parse_name(entry.name)
            kind = "series" if _looks_like_series(vids, entry) else "movie"
            episodes = (
                [parse_episode(v, entry, t, i) for i, v in enumerate(vids)]
                if kind == "series"
                else []
            )
            items.append(Media(entry.name, kind, [str(v) for v in vids], t, y, episodes))
        elif entry.suffix.lower() in VIDEO_EXT:  # vídeo solto = filme
            t, y = parse_name(entry.stem)
            items.append(Media(entry.stem, "movie", [str(entry)], t, y))
    return items


class ScanWorker(QThread):
    finished_scan = pyqtSignal(list)

    def __init__(self, root: Path):
        super().__init__()
        self.root = root

    def run(self) -> None:
        items = scan_library(self.root)
        if not self.isInterruptionRequested():
            self.finished_scan.emit(items)
