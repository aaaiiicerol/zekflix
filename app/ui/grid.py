"""Grade responsiva de cards para abas Filmes, Séries e resultados de busca."""
from __future__ import annotations

from PyQt6.QtWidgets import QWidget

from app.ui.theme import CH, CW


class Grid(QWidget):
    def __init__(self, cards: list[QWidget]):
        super().__init__()
        self.cards = cards
        for c in cards:
            c.setParent(self)
            c.show()

    def relayout(self) -> None:
        cols = max(1, (self.width() - 92) // CW)
        for i, c in enumerate(self.cards):
            c.move(46 + (i % cols) * CW, (i // cols) * CH)
        rows = (len(self.cards) + cols - 1) // cols if self.cards else 0
        self.setFixedHeight(max(0, rows * CH + 12))

    def resizeEvent(self, e) -> None:
        self.relayout()
        super().resizeEvent(e)
