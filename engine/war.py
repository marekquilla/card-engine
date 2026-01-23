# engine/war.py
import random
from collections import deque
from typing import Dict, Any, List

CARD_VALUES = {
    "2": 2, "3": 3, "4": 4, "5": 5, "6": 6,
    "7": 7, "8": 8, "9": 9, "10": 10,
    "J": 11, "Q": 12, "K": 13, "A": 14,
}


def make_standard_52_deck():
    suits = ["♠", "♥", "♦", "♣"]
    ranks = ["2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"]
    return [{"rank": r, "suit": s} for s in suits for r in ranks]


class WarGame:
    """
    Asynchronní War:
    - každý hráč klikem otočí JEN svoji kartu
    - hra čeká, dokud oba neotočí
    - pak se kolo okamžitě vyhodnotí
    """

    def __init__(self, config: Dict[str, Any], players: List[Any]):
        self.config = config
        self.players = [p.name if hasattr(p, "name") else str(p) for p in players]

        self.decks: Dict[str, deque] = {}
        self.pending_cards: Dict[str, dict] = {}   # hráč -> karta (čekající)
        self.table: List = []                       # [(player, card)]
        self.war_piles: List = []                  # [(player, [cards])]
        self.round_resolved = False

        self.message = ""
        self.finished = False
        self.winner = None

        self._initial_deck = make_standard_52_deck()

    # --------------------------------------------------

    def start(self):
        self.decks = {p: deque() for p in self.players}
        self.pending_cards.clear()
        self.table = []
        self.war_piles = []
        self.finished = False
        self.winner = None
        self.message = "Hra začala."
        self.round_resolved = False

        deck = list(self._initial_deck)
        random.shuffle(deck)

        i = 0
        while deck:
            self.decks[self.players[i % 2]].append(deck.pop())
            i += 1

    # --------------------------------------------------

    def reshuffle(self):
        for p in self.players:
            lst = list(self.decks[p])
            random.shuffle(lst)
            self.decks[p] = deque(lst)
        self.message = "Balíčky byly zamíchány."

    # --------------------------------------------------

    def card_value(self, card):
        return CARD_VALUES[card["rank"]]

    # --------------------------------------------------
    # HLAVNÍ LOGIKA – HRÁČ OTOČÍ JEDNU KARTU
    # --------------------------------------------------

    def play_turn(self, player: str):
        if self.round_resolved:
            self.pending_cards.clear()
            self.table = []
            self.war_piles = []
            self.round_resolved = False
            self.message = "Nové kolo."

        if self.finished:
            return

        if player not in self.players:
            self.message = "Neplatný hráč."
            return

        if player in self.pending_cards:
            self.message = "Už jsi otočil kartu, čeká se na soupeře."
            return

        if not self.decks[player]:
            self.end_game()
            return

        # hráč otočí kartu
        card = self.decks[player].popleft()
        self.pending_cards[player] = card

        self.table = [(p, c) for p, c in self.pending_cards.items()]
        self.message = f"{player} otočil kartu."

        # čekáme na druhého hráče
        if len(self.pending_cards) < 2:
            return

        # oba hráči otočili → vyhodnotit kolo
        self.resolve_round()

    # --------------------------------------------------

    def resolve_round(self):
        p1, p2 = self.players
        c1 = self.pending_cards[p1]
        c2 = self.pending_cards[p2]

        v1 = self.card_value(c1)
        v2 = self.card_value(c2)

        if v1 == v2:
            self.resolve_war(c1, c2)
        else:
            winner = p1 if v1 > v2 else p2
            self.decks[winner].extend([c1, c2])
            self.message = f"{winner} vyhrává kolo."
        
        self.round_resolved = True
        self.check_end()
    # --------------------------------------------------
    # VÁLKA
    # --------------------------------------------------

    def resolve_war(self, base_c1, base_c2):
        p1, p2 = self.players
        war_cards = {
            p1: [base_c1],
            p2: [base_c2],
        }

        for _ in range(3):
            if self.decks[p1]:
                war_cards[p1].append(self.decks[p1].popleft())
            if self.decks[p2]:
                war_cards[p2].append(self.decks[p2].popleft())

        # pokud někdo nemá dost karet
        if len(war_cards[p1]) < 4 or len(war_cards[p2]) < 4:
            self.end_game()
            return

        self.war_piles = [
            (p1, war_cards[p1][1:]),
            (p2, war_cards[p2][1:]),
        ]

        c1 = war_cards[p1][-1]
        c2 = war_cards[p2][-1]

        winner = p1 if self.card_value(c1) > self.card_value(c2) else p2

        collected = war_cards[p1] + war_cards[p2]
        for c in collected:
            self.decks[winner].append(c)

        self.message = f"VÁLKA! Vyhrává {winner}."
        self.war_piles = []
        self.round_resolved = True
    # --------------------------------------------------

    def check_end(self):
        for p in self.players:
            if not self.decks[p]:
                self.end_game()

    def end_game(self):
        self.finished = True
        self.winner = max(self.players, key=lambda p: len(self.decks[p]))
        self.message = f"Hra skončila. Vítěz: {self.winner}"

    # --------------------------------------------------
    @staticmethod
    def card_to_str(card):
        return f"{card['rank']}{card['suit']}"

    def state(self):
        return {
            "game": "War",
            "players": self.players,
            "deck_sizes": {p: len(self.decks[p]) for p in self.players},
            "table": [(p, self.card_to_str(c)) for (p, c) in self.table],
            "war_piles": [
                (p, [self.card_to_str(c) for c in cards])
                for (p, cards) in self.war_piles
            ],
            "message": self.message,
            "finished": self.finished,
            "winner": self.winner,
        }

    # --------------------------------------------------

    def play(self, action: Dict[str, Any]):
        t = action.get("type")

        if t == "war_turn":
            self.play_turn(action.get("player"))

        elif t == "war_shuffle":
            self.reshuffle()

        return {"state": self.state()}
