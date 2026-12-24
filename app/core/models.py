"""Modelos de dados de mídia, episódios e temporadas."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Episode:
    path: str
    season: int
    number: int | None
    title: str
    global_index: int  # índice em Media.files


@dataclass
class Media:
    name: str
    kind: str  # "movie" | "series"
    files: list[str] = field(default_factory=list)
    title: str = ""
    year: str = ""
    episodes: list[Episode] = field(default_factory=list)

    @property
    def key(self) -> str:
        return f"{self.kind}|{self.title.lower()}|{self.year}"

    @property
    def seasons(self) -> list[int]:
        if not self.episodes:
            return []
        return sorted({ep.season for ep in self.episodes})

    def episodes_for_season(self, season: int) -> list[Episode]:
        return [ep for ep in self.episodes if ep.season == season]
