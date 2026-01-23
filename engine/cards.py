from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional
import random

JOKER = "🃏"

@dataclass(frozen=True, slots=True)
class Card:
    suit: str
    rank: str

    def __str__(self) -> str:
        return JOKER if self.rank == JOKER else f"{self.rank}{self.suit}"

    def __repr__(self) -> str:
        return str(self)

def parse_card(card_str: str) -> Card:
    if card_str == JOKER:
        return Card("", JOKER)
    suit = card_str[-1]
    rank = card_str[:-1]
    return Card(suit, rank)

class Deck:
    def __init__(self, cards: List[Card]):
        self.cards: List[Card] = list(cards)
        random.shuffle(self.cards)

    def draw(self) -> Optional[Card]:
        if not self.cards:
            return None
        return self.cards.pop()

    def shuffle(self) -> None:
        random.shuffle(self.cards)

def build_deck(deck_name: str) -> Deck:
    """
    Supported decks:
      - standard_32: 32-card (7-A) suits: ● ♥ ♦ ♣
      - standard_52: 52-card (2-A) suits: ♣ ♦ ♥ ♠
      - standard_54_poker: standard_52 + 2 jokers
    """
    if deck_name == "standard_32":
        suits = ["●", "♥", "♦", "♣"]
        ranks = ["7", "8", "9", "10", "J", "Q", "K", "A"]
        return Deck([Card(s, r) for s in suits for r in ranks])

    if deck_name == "standard_52":
        suits = ["♣", "♦", "♥", "♠"]
        ranks = ["2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"]
        return Deck([Card(s, r) for s in suits for r in ranks])

    if deck_name == "standard_54_poker":
        d = build_deck("standard_52").cards
        d.extend([Card("", JOKER), Card("", JOKER)])
        return Deck(d)

    raise ValueError(f"Unknown deck '{deck_name}'")
