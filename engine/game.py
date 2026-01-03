from typing import List, Dict, Any, Optional
import random
from itertools import combinations


# ---------- KARTY ----------
class Card:
    def __init__(self, suit: str, rank: str):
        self.suit = suit
        self.rank = rank

    def __repr__(self):
        return f"{self.rank}{self.suit}"


class Deck:
    def __init__(self, suits: List[str], ranks: List[str]):
        self.cards: List[Card] = [Card(s, r) for s in suits for r in ranks]
        random.shuffle(self.cards)

    def draw(self) -> Optional[Card]:
        return self.cards.pop() if self.cards else None


# ---------- HRÁČI ----------
class Player:
    def __init__(self, name: str):
        self.name = name
        self.hand: List[Card] = []

    def draw_card(self, deck: Deck):
        c = deck.draw()
        if c:
            self.hand.append(c)
            print(f"[LOG] {self.name} si líznul {c}")
        return c

    def play_card(self, card: Card):
        if card in self.hand:
            self.hand.remove(card)
            print(f"[LOG] {self.name} zahrál {card}")
            return card
        return None


# ---------- BOT ----------
class BotPlayer(Player):
    def __init__(self, name: str, strategy: str = "random"):
        super().__init__(name)
        self.strategy = strategy

    def _choose_color(self, game) -> str:
        counts: Dict[str, int] = {}
        for c in self.hand:
            counts[c.suit] = counts.get(c.suit, 0) + 1
        if counts:
            return max(counts.items(), key=lambda x: x[1])[0]
        return random.choice(["♥", "♦", "♣", "♠"])

    def bot_play(self, game):
        top = game.pile[-1] if game.pile else None
        valid = []
        for c in list(self.hand):
            if game.active_suit:
                if c.suit == game.active_suit or (top and c.rank == top.rank) or c.rank == "J":
                    valid.append(c)
            elif top and (c.suit == top.suit or c.rank == top.rank or c.rank == "J"):
                valid.append(c)

        chosen = None
        if valid:
            if self.strategy == "aggressive":
                specials = [c for c in valid if c.rank in ("7", "A", "J")]
                chosen = random.choice(specials or valid)
            elif self.strategy == "safe":
                normals = [c for c in valid if c.rank not in ("7", "A", "J")]
                chosen = random.choice(normals or valid)
            elif self.strategy == "chaotic":
                chosen = random.choice(valid)
            else:
                chosen = random.choice(valid)

        if chosen:
            self.hand.remove(chosen)
            game.pile.append(chosen)
            print(f"[BOT] {self.name} zahrál {chosen}")

            if chosen.rank == "J":
                game.active_suit = self._choose_color(game)
                print(f"[BOT] {self.name} změnil barvu na {game.active_suit}")
                game.waiting_for_suit = False

            elif chosen.rank == "7":
                game.pending_draw += 2
                print(f"[BOT] {self.name} přidal 2 karty soupeři")

            elif chosen.rank == "A":
                nxt = (game.current_player + 1) % len(game.players)
                has_ace = any(c.rank == "A" for c in game.players[nxt].hand)
                if not has_ace:
                    print(f"[BOT] {self.name} přeskočil dalšího hráče (eso)")
                    game.current_player = (game.current_player + 1) % len(game.players)

            game.current_player = (game.current_player + 1) % len(game.players)
        else:
            self.draw_card(game.deck)
            game.current_player = (game.current_player + 1) % len(game.players)


# ---------- HRA ----------
class Game:
    def __init__(self, config: Dict[str, Any], players: List[Player]):
        self.name = config["name"]
        self.variant = self.name
        self.rules = config["rules"]
        self.config = config
        self.players: List[Player] = players
        self.deck: Optional[Deck] = None
        self.pile: List[Card] = []
        self.current_player = 0
        self.active_suit: Optional[str] = None
        self.waiting_for_suit = False
        self.pending_draw = 0
        self.last_message: Optional[str] = None

        # poker
        self.community: List[Card] = []
        self.round: Optional[str] = None
        self.winners: Optional[List[str]] = None

    # ---------- START ----------
    def start(self):
        if self.variant == "Poker":
            return self._start_poker()

        suits = ["●", "♥", "♦", "♣"]  # kule, srdce, zelene, zaludy
        ranks = ["7", "8", "9", "10", "J", "Q", "K", "A"]

        self.deck = Deck(suits, ranks)
        self.pile.clear()
        self.community.clear()
        self.round = None
        self.winners = None

        for _ in range(self.config.get("start_cards", 4)):
            for p in self.players:
                p.draw_card(self.deck)

        first = self.deck.draw()
        if first:
            self.pile.append(first)

        self.current_player = 0
        print(f"[LOG] Hra '{self.name}' spuštěna s hráči {[p.name for p in self.players]}")

    # ---------- PRŠÍ ----------
    def play_turn(self, action: Dict[str, Any]):
        """Zpracuje tah hráče podle akce"""
        if self.variant == "Poker":
            return self._play_turn_poker(action)

        player = self.players[self.current_player]

        if isinstance(player, BotPlayer) and action["type"] != "force":
            player.bot_play(self)
            return

        if action["type"] == "play_card":
            card = next((c for c in player.hand if str(c) == action["card"]), None)
            if not card:
                return {"error": "Card not in hand"}

            top = self.pile[-1]
            valid = False
            if self.active_suit:
                valid = (card.suit == self.active_suit or card.rank == top.rank or card.rank == "J")
            else:
                valid = (card.suit == top.suit or card.rank == top.rank or card.rank == "J")

            if not valid:
                print(f"[WARN] {player.name} zahrál neplatnou kartu {card}")
                return {"error": "Invalid move"}

            player.play_card(card)
            self.pile.append(card)

            if card.rank == "J":
                self.waiting_for_suit = True
                print(f"[LOG] {player.name} zahrál J – čekám na výběr barvy")
                return {"choose_suit": True}

            elif card.rank == "7":
                self.pending_draw += 2
                print(f"[LOG] {player.name} zahrál 7 – další hráč táhne +2")

            elif card.rank == "A":
                nxt = (self.current_player + 1) % len(self.players)
                if not any(c.rank == "A" for c in self.players[nxt].hand):
                    print(f"[LOG] {player.name} zahrál A – přeskočení hráče {self.players[nxt].name}")
                    self.current_player = (self.current_player + 2) % len(self.players)
                    return

            self.active_suit = None

        elif action["type"] == "choose_suit":
            self.active_suit = action["suit"]
            self.waiting_for_suit = False
            print(f"[LOG] {player.name} vybral novou barvu: {self.active_suit}")
            self.current_player = (self.current_player + 1) % len(self.players)
            return

        elif action["type"] == "draw_card":
            if self.pending_draw > 0:
                for _ in range(self.pending_draw):
                    player.draw_card(self.deck)
                self.last_message = f"{player.name} si líznul {self.pending_draw} karet"
                print(f"[LOG] {self.last_message}")
                self.pending_draw = 0
            else:
                player.draw_card(self.deck)
                print(f"[LOG] {player.name} si líznul 1 kartu")

        if not self.waiting_for_suit and action["type"] not in ["choose_suit"]:
            self.current_player = (self.current_player + 1) % len(self.players)
            print(f"[LOG] Další na tahu: {self.players[self.current_player].name}")

    # ---------- POKER ----------
    def _start_poker(self):
        suits = ["♣", "♦", "♥", "♠"]
        ranks = ["2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"]
        self.deck = Deck(suits, ranks)
        for p in self.players:
            p.hand = []
        for _ in range(2):
            for p in self.players:
                p.draw_card(self.deck)
        self.community.clear()
        self.round = "preflop"
        self.winners = None
        print("[LOG] Pokerová hra zahájena")

    def _play_turn_poker(self, action: Dict[str, Any]):
        if action.get("type") == "poker_fold":
            print(f"[LOG] {self.players[self.current_player].name} složil karty (fold)")
            self.players[self.current_player].hand = []
            self.current_player = (self.current_player + 1) % len(self.players)
            return
        if action.get("type") == "poker_next":
            print(f"[LOG] Pokračování kola pokeru: {self.round}")
            pass

    # ---------- STAV ----------
    def state(self) -> Dict[str, Any]:
        winner = None
        for p in self.players:
            if self.variant == "Prší" and not p.hand:
                winner = p.name
        return {
            "game": self.name,
            "current_player": self.current_player,
            "players": [p.name for p in self.players],
            "hands": {p.name: [str(c) for c in p.hand] for p in self.players},
            "pile": [str(c) for c in self.pile],
            "deck_count": len(self.deck.cards) if self.deck else 0,
            "active_suit": self.active_suit,
            "winner": winner,
            "message": self.last_message,
        }