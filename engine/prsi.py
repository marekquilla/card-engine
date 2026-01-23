from __future__ import annotations
from typing import Any, Dict, List, Optional
import random
from .cards import Card, Deck, build_deck, parse_card, JOKER
from .players import Player, BotPlayer

class PrsiEngine:
    name = "Prší"

    def __init__(self, config: Dict[str, Any], players: List[Player]):
        self.config = config
        self.rules = config.get("rules", {})
        self.players = players

        self.deck: Optional[Deck] = None
        self.pile: List[Card] = []
        self.active_suit: Optional[str] = None
        self.waiting_for_suit: bool = False
        self.pending_draw: int = 0
        self.pending_skip: int = 0

        self.current_player: int = 0
        self.finished: bool = False
        self.winner: Optional[str] = None
        self.message: Optional[str] = None

        self.special = self.rules.get("special_cards", {})

    def start(self) -> None:
        self.deck = build_deck(self.config.get("deck", "standard_32"))
        for p in self.players:
            p.hand = []
            p.folded = False

        start_cards = int(self.config.get("start_cards", 4))
        for _ in range(start_cards):
            for p in self.players:
                c = self.deck.draw()
                if c: p.hand.append(c)

        # place first non-J
        self.pile = []
        while True:
            c = self.deck.draw()
            if c is None: break
            if c.rank == "J":
                # put back and reshuffle
                if self.deck:
                    self.deck.cards.insert(0, c)
                    self.deck.shuffle()
                continue
            self.pile.append(c)
            break
        if not self.pile:
            c = self.deck.draw()
            if c: self.pile.append(c)

        self.active_suit = None
        self.waiting_for_suit = False
        self.pending_draw = 0
        self.pending_skip = 0

        self.current_player = 0
        self.finished = False
        self.winner = None
        self.message = None

    def _top(self) -> Card:
        return self.pile[-1]

    def _valid_play(self, card: Card) -> bool:
        top = self._top()
        if self.active_suit:
            return card.suit == self.active_suit or card.rank == top.rank or card.rank == "J"
        return card.suit == top.suit or card.rank == top.rank or card.rank == "J"

    def _valid_cards(self, pi: int, allow_counters: bool = True) -> List[Card]:
        p = self.players[pi]
        draw_ranks = {r for r, rule in self.special.items() if rule.get("action") == "draw"}
        skip_ranks = {r for r, rule in self.special.items() if rule.get("action") == "skip"}

        out: List[Card] = []
        for c in p.hand:
            if self.pending_draw and allow_counters and c.rank in draw_ranks:
                out.append(c); continue
            if self.pending_skip and allow_counters and c.rank in skip_ranks:
                out.append(c); continue
            if self._valid_play(c):
                out.append(c)
        return out

    def _reshuffle_if_needed(self) -> None:
        if self.deck and self.deck.cards:
            return
        if not self.deck:
            return
        if len(self.pile) <= 1:
            return
        top = self.pile[-1]
        recycle = self.pile[:-1]
        self.pile = [top]
        self.deck.cards.extend(recycle)
        self.deck.shuffle()

    def _draw(self) -> Optional[Card]:
        self._reshuffle_if_needed()
        return self.deck.draw() if self.deck else None

    def _apply_special(self, card: Card) -> Optional[Dict[str, Any]]:
        rule = self.special.get(card.rank)
        if not rule: return None
        action = rule.get("action")
        if action == "choose_suit":
            # set waiting_for_suit so only the player who played the J or bot can choose
            self.waiting_for_suit = True
            return {"choose_suit": True}
        if action == "draw":
            self.pending_draw += int(rule.get("count", 0))
            return None
        if action == "skip":
            self.pending_skip += 1
            return None
        return None

    def _advance(self, steps: int = 1) -> None:
        self.current_player = (self.current_player + steps) % len(self.players)

    def _check_win(self) -> None:
        for p in self.players:
            if not p.hand:
                self.finished = True
                self.winner = p.name
                self.message = f"Vyhrál {p.name}"
                return

    def bot_tick(self) -> None:
        """
        Bot behaviour with simple 'personalities':
          - random: původní náhodné chování
          - safe: vyhýbat se hraní '7' a 'J' pokud možno, preferuje líznout
          - aggressive: preferuje hrát '7' / 'J' (pokoušet se naložit stack)
          - chaotic: hodně náhodné (více risk)
        """
        p = self.players[self.current_player]
        if not isinstance(p, BotPlayer):
            return

        # if we are waiting for suit (someone played J), only that player may choose suit
        if self.waiting_for_suit:
            # choose most common suit or random
            counts: Dict[str, int] = {}
            for c in p.hand:
                counts[c.suit] = counts.get(c.suit, 0) + 1
            suit = max(counts.items(), key=lambda x: x[1])[0] if counts else random.choice(["♥","●","♣","♦"])
            self.play({"type": "choose_suit", "suit": suit, "_internal": True})
            return

        valid = self._valid_cards(self.current_player, allow_counters=True)

        strat = getattr(p, "strategy", "random")

        # handle pending draw
        if self.pending_draw:
            draw_ranks = {r for r, rule in self.special.items() if rule.get("action") == "draw"}
            cover = [c for c in valid if c.rank in draw_ranks]
            # strategy affects probability to cover vs draw
            if strat == "safe":
                cover_prob = 0.15
            elif strat == "aggressive":
                cover_prob = 0.95
            elif strat == "chaotic":
                cover_prob = 0.6
            else:  # random
                cover_prob = 0.7

            if cover and random.random() < cover_prob:
                # play a cover card (random among covers)
                chosen = random.choice(cover)
                self.play({"type": "play_card", "card": str(chosen), "_internal": True})
            else:
                # draw all pending_draw
                self.play({"type": "draw_card", "_internal": True})
            return

        # normal play
        if valid:
            # strategy affects selection
            if strat == "safe":
                # prefer non-special cards if possible
                non_special = [c for c in valid if c.rank not in ("7", "A", "J")]
                if non_special:
                    chosen = random.choice(non_special)
                else:
                    chosen = random.choice(valid)
            elif strat == "aggressive":
                # prefer special cards
                specials = [c for c in valid if c.rank in ("7", "J", "A")]
                if specials:
                    chosen = random.choice(specials)
                else:
                    chosen = random.choice(valid)
            elif strat == "chaotic":
                # sometimes try to ignore optimal choices (full random)
                chosen = random.choice(valid)
            else:  # random
                chosen = random.choice(valid)

            self.play({"type": "play_card", "card": str(chosen), "_internal": True})
        else:
            self.play({"type": "draw_card", "_internal": True})

    def play(self, action: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        if self.finished:
            return {"error": "Game is finished"}

        player = self.players[self.current_player]
        if isinstance(player, BotPlayer) and not action.get("_internal"):
            # if client tried to control bot, ignore and run bot tick
            self.bot_tick()
            self._check_win()
            return None

        t = action.get("type")

        # if we're waiting for suit, only 'choose_suit' is allowed (and only by the player who played J)
        if self.waiting_for_suit and t != "choose_suit":
            return {"error": "Must choose suit first"}

        # -------- pending draw ----------
        if self.pending_draw:
            if t == "play_card":
                card_str = action.get("card")
                card = next((c for c in player.hand if str(c) == card_str), None)
                if not card:
                    return {"error": "Card not in hand"}
                if self.special.get(card.rank, {}).get("action") != "draw":
                    return {"error": "Must cover with draw-card or draw"}
                player.hand.remove(card)
                self.pile.append(card)
                # when playing a cover, active suit reset (only J sets suit)
                self.active_suit = None
                res = self._apply_special(card)
                if res:
                    return res
                self._advance()
                self._check_win()
                return None

            if t == "draw_card":
                for _ in range(self.pending_draw):
                    c = self._draw()
                    if c: player.hand.append(c)
                self.message = f"{player.name} si líznul {self.pending_draw} karet"
                self.pending_draw = 0
                self._advance()
                self._check_win()
                return None

            return {"error": "Invalid action during pending draw"}

        # -------- pending skip ----------
        if self.pending_skip:
            if t == "play_card":
                card_str = action.get("card")
                card = next((c for c in player.hand if str(c) == card_str), None)
                if card and self.special.get(card.rank, {}).get("action") == "skip":
                    player.hand.remove(card)
                    self.pile.append(card)
                    self._apply_special(card)
                    self.pending_skip -= 1
                    self.active_suit = None
                    self._advance()
                    self._check_win()
                    return None
            # skip consumes; can't play other moves
            self.pending_skip -= 1
            self.message = f"{player.name} byl přeskočen"
            self._advance()
            self._check_win()
            return None

        # -------- normal ----------
        if t == "play_card":
            card_str = action.get("card")
            card = next((c for c in player.hand if str(c) == card_str), None)
            if not card:
                return {"error": "Card not in hand"}
            if not self._valid_play(card):
                return {"error": "Invalid move"}
            player.hand.remove(card)
            self.pile.append(card)
            # Only J triggers a suit selection; otherwise clear active_suit (it will be inherited by new top)
            if card.rank == "J":
                # allow choose_suit flow
                res = self._apply_special(card)
                if res:
                    return res
            else:
                # reset active suit (normal card defines natural suit via pile top)
                self.active_suit = None
                res = self._apply_special(card)
                if res:
                    return res
                self._advance()
                self._check_win()
                return None

        if t == "choose_suit":
            # Only allow choosing suit if waiting_for_suit is True
            if not self.waiting_for_suit:
                return {"error": "No suit selection pending"}
            suit = action.get("suit")
            if suit not in ["♥","●","♣","♦"]:
                return {"error": "Invalid suit"}
            self.active_suit = suit
            self.waiting_for_suit = False
            self._advance()
            self._check_win()
            return None

        if t == "draw_card":
            c = self._draw()
            if c: player.hand.append(c)
            self.message = f"{player.name} si líznul 1 kartu"
            self._advance()
            self._check_win()
            return None

        if t == "bot_tick":
            self.bot_tick()
            self._check_win()
            return None

        return {"error": f"Unknown action '{t}'"}

    def state(self) -> Dict[str, Any]:
        return {
            "game": self.name,
            "players": [p.name for p in self.players],
            "current_player": self.current_player,
            "hands": {p.name: [str(c) for c in p.hand] for p in self.players},
            "deck_count": len(self.deck.cards) if self.deck else 0,
            "pile": [str(c) for c in self.pile],
            "active_suit": self.active_suit,
            "message": self.message,
            "finished": self.finished,
            "winner": self.winner,
        }
