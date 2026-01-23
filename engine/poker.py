from __future__ import annotations
from typing import Dict, List, Any, Optional
import random

from .cards import Card, Deck, build_deck
from .players import Player, BotPlayer
from .poker_eval import best_hand_score


class PokerEngine:
    name = "Poker"

    def __init__(self, config: Dict[str, Any], players: List[Player]):
        self.config = config
        self.players = players

        self.deck: Optional[Deck] = None
        self.community: List[Card] = []

        # poker economy
        self.stacks: Dict[int, int] = {}
        self.bets: Dict[int, int] = {}
        self.pot: int = 0
        self.current_bet: int = 0

        # game flow
        self.phase: str = "preflop"  # preflop / flop / turn / river / showdown
        self.dealer_index: int = 0
        self.current_player: int = 0
        self.active: List[bool] = []
        self.acted: set[int] = set()

        # betting
        self.last_raiser: Optional[int] = None

        self.finished: bool = False
        self.winners: Optional[List[str]] = None
        self.message: Optional[str] = None

        # blinds
        self.small_blind: int = 10
        self.big_blind: int = 20

    # ---------------- START GAME ----------------

    def start(self) -> None:
        self.deck = build_deck(self.config.get("deck", "standard_52"))
        self.community = []

        self.stacks = {i: 1000 for i in range(len(self.players))}
        self.bets = {i: 0 for i in range(len(self.players))}
        self.active = [True for _ in self.players]

        for p in self.players:
            p.hand = []
            p.folded = False

        # deal hole cards
        for _ in range(2):
            for p in self.players:
                p.hand.append(self.deck.draw())

        self.dealer_index = 0
        self.phase = "preflop"
        self.pot = 0
        self.current_bet = 0
        self.last_raiser = None

        self._post_blinds()
        self.current_player = self._next_player(self.dealer_index + 3)

    # ---------------- BLINDS ----------------

    def _post_blinds(self):
        sb = self._next_player(self.dealer_index + 1)
        bb = self._next_player(self.dealer_index + 2)

        self._bet(sb, self.small_blind)
        self._bet(bb, self.big_blind)

        self.current_bet = self.big_blind
        self.last_raiser = bb

    # ---------------- HELPERS ----------------

    def _next_player(self, idx: int) -> int:
        n = len(self.players)
        i = idx % n
        while not self.active[i]:
            i = (i + 1) % n
        return i

    def _alive_players(self) -> List[int]:
        return [i for i, a in enumerate(self.active) if a]

    def _bet(self, player: int, amount: int):
        amount = min(amount, self.stacks[player])
        self.stacks[player] -= amount
        self.bets[player] += amount
        self.pot += amount

    def _all_called(self) -> bool:
        for i in self._alive_players():
            if self.bets[i] != self.current_bet:
                return False
        return True

    # ---------------- PHASE PROGRESSION ----------------

    def _advance_phase(self):
        self.acted = set()
        for i in self.bets:
            self.bets[i] = 0
        self.current_bet = 0
        self.last_raiser = None

        if self.phase == "preflop":
            self.community.extend(self.deck.draw() for _ in range(3))
            self.phase = "flop"
        elif self.phase == "flop":
            self.community.append(self.deck.draw())
            self.phase = "turn"
        elif self.phase == "turn":
            self.community.append(self.deck.draw())
            self.phase = "river"
        elif self.phase == "river":
            self.phase = "showdown"
            self._showdown()

        self.current_player = self._next_player(self.dealer_index + 1)

    # ---------------- SHOWDOWN ----------------

    def _showdown(self):
        scores = []
        for i in self._alive_players():
            score = best_hand_score(self.players[i].hand + self.community)
            scores.append((score, i))

        best = max(scores, key=lambda x: x[0])[0]
        winners = [i for s, i in scores if s == best]

        win_amount = self.pot // len(winners)
        for i in winners:
            self.stacks[i] += win_amount

        self.winners = [self.players[i].name for i in winners]
        self.finished = True

    # ---------------- BOT LOGIC ----------------

    def bot_tick(self):
        i = self.current_player
        p = self.players[i]
        if not isinstance(p, BotPlayer):
            return

        strat = p.strategy

        to_call = self.current_bet - self.bets[i]

        if strat == "safe":
            if to_call > self.stacks[i] * 0.3:
                self._fold(i)
            else:
                self._call_or_check(i)

        elif strat == "aggressive":
            if random.random() < 0.4:
                self._raise(i, self.stacks[i])  # all-in
            else:
                self._call_or_check(i)

        elif strat == "chaotic":
            r = random.random()
            if r < 0.33:
                self._fold(i)
            elif r < 0.66:
                self._call_or_check(i)
            else:
                self._raise(i, min(100, self.stacks[i]))

        else:  # random
            self._call_or_check(i)

    # ---------------- PLAYER ACTIONS ----------------

    def _fold(self, i: int):
        self.active[i] = False
        self.players[i].folded = True
        self.acted.add(i)
        self._advance_turn()

    def _call_or_check(self, i: int):
        to_call = self.current_bet - self.bets[i]
        if to_call > 0:
            self._bet(i, to_call)
        self.acted.add(i)
        self._advance_turn()

    def _raise(self, i: int, amount: int):
        to_call = self.current_bet - self.bets[i]
        total = to_call + amount
        self._bet(i, total)
        self.current_bet = self.bets[i]
        self.last_raiser = i
        self.acted = {i}   # raise resetuje kolo
        self._advance_turn()

    def _advance_turn(self):
        alive = self._alive_players()

        if len(alive) == 1:
            self._showdown()
            return

        # všichni odehráli a nikdo nezvýšil
        if self.current_bet == 0 and self.acted.issuperset(alive):
            self._advance_phase()
            return

        # všichni dorovnali po raisu
        if self.current_bet > 0 and self._all_called() and self.last_raiser == self.current_player:
            self._advance_phase()
            return

        self.current_player = self._next_player(self.current_player + 1)

    # ---------------- API ENTRY ----------------

    def play(self, action: Dict[str, Any]):
        if self.finished:
            return

        t = action.get("type")
        i = self.current_player

        if t == "poker_fold":
            self._fold(i)

        elif t == "poker_check":
            if self.current_bet == self.bets[i]:
                self._advance_turn()
            else:
                return {"error": "Cannot check, must call or fold"}

        elif t == "poker_call":
            self._call_or_check(i)

        elif t == "poker_raise":
            amount = int(action.get("amount", 0))
            if amount <= 0:
                return {"error": "Invalid raise"}
            self._raise(i, amount)

        elif t == "bot_tick":
            self.bot_tick()

    # ---------------- STATE ----------------

    def state(self) -> Dict[str, Any]:
        return {
            "game": self.name,
            "phase": self.phase,
            "players": [p.name for p in self.players],
            "current_player": self.current_player,
            "hands": {p.name: [str(c) for c in p.hand] for p in self.players},
            "community": [str(c) for c in self.community],
            "pot": self.pot,
            "stacks": {self.players[i].name: self.stacks[i] for i in self.stacks},
            "bets": {self.players[i].name: self.bets[i] for i in self.bets},
            "finished": self.finished,
            "winners": self.winners,
            "message": self.message,
        }
