from __future__ import annotations
from typing import List
from .cards import Card

class Player:
    def __init__(self, name: str):
        self.name = name
        self.hand: List[Card] = []
        # poker
        self.folded: bool = False
        # chips for poker (default seed)
        self.chips: int = 1000

class BotPlayer(Player):
    def __init__(self, name: str, strategy: str = "random"):
        super().__init__(name)
        self.strategy = strategy
