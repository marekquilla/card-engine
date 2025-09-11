# engine/game.py
from typing import List, Dict, Any
import random
from itertools import combinations

# ---------- ZÁKLADNÍ TŘÍDY ----------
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
    def draw(self) -> Card | None:
        return self.cards.pop() if self.cards else None

class Player:
    def __init__(self, name: str):
        self.name = name
        self.hand: List[Card] = []
    def draw_card(self, deck: Deck):
        c = deck.draw()
        if c: self.hand.append(c)
        return c
    def play_card(self, card: Card):
        if card in self.hand:
            self.hand.remove(card)
            return card
        return None


# ---------- BOT (pro Prší i Poker) ----------
class BotPlayer(Player):
    """Bot používáme v Prší i Pokeru. V Pokeru má 'strategy' (random/tight/loose)."""
    def __init__(self, name: str, strategy: str | None = None):
        super().__init__(name)
        self.strategy = strategy or "random"

    # --- bot pro PRŠÍ (stejný jako dřív, jednoduše náhodný validní tah) ---
    def play_turn_prsi(self, game):
        top = game.pile[-1] if game.pile else None
        active = getattr(game, "active_suit", None)

        valid = []
        for c in self.hand:
            if active:
                if c.suit == active or (top and c.rank == top.rank) or c.rank == "J":
                    valid.append(c)
            elif top:
                if c.suit == top.suit or c.rank == top.rank or c.rank == "J":
                    valid.append(c)

        if valid:
            chosen = random.choice(valid)
            self.hand.remove(chosen)
            game.pile.append(chosen)
            # J → náhodná barva
            if chosen.rank == "J":
                game.active_suit = random.choice(["♥", "♦", "♣", "♠"])
        else:
            _ = game.deck.draw()
            if _: self.hand.append(_)

    # --- rozhodování v pokeru: vrací True = FOLD, False = pokračuj ---
    def decide_poker_fold(self, game) -> bool:
        """Velmi jednoduché rozhodování:
         - preflop: podle síly startovní dvojice (pair, highcards, suited)
         - flop/turn/river: pokud i s boardem máme jen high-card/nízké páry, tight bot častěji folderuje
        """
        round_ = game.round or "preflop"
        my_idx = game.players.index(self)
        if my_idx in game.folded:
            return False  # už je foldupnutý

        # --- PRE-FLOP heuristika ---
        if round_ == "preflop":
            rmap = Game._rank_order
            a, b = self.hand[0], self.hand[1]
            vals = sorted([rmap[a.rank], rmap[b.rank]], reverse=True)
            is_pair = (a.rank == b.rank)
            suited = (a.suit == b.suit)

            score = 0
            if is_pair: score += 5 + (vals[0] >= 8) * 2              # páry jsou fajn, vyšší lépe
            score += (vals[0] >= 11) + (vals[1] >= 11)               # broadwaye
            score += suited                                          # suited +1

            if self.strategy == "tight":
                # tight: zahodí, pokud fakt slabé (score <= 1)
                return score <= 1
            if self.strategy == "loose":
                # loose: folduje jen naprosto bídu (obě karty <=5, nesuited a ne pair)
                return (vals[0] <= 5 and vals[1] <= 5 and not suited and not is_pair)
            # random: trochu náhody – slabé handy (score 0) zahazuje v ~50 %
            if score == 0:
                return random.random() < 0.5
            return False

        # --- POST-FLOP jednoduchá heuristika podle nejlepší pětice ---
        # Vytvoř zatím známé karty (moje + board doposud)
        known = self.hand + game.community
        cat, kickers = game._best_of_7(known)
        hand_category = cat[0]  # 0-high card, 1-one pair, 2-two pairs, 3-trips, ...
        # tight: zahodí high-card a hodně nízké páry
        if self.strategy == "tight":
            if hand_category == 0:    # high card
                return True
            if hand_category == 1 and kickers and kickers[0] < 8:   # pár menší než 8
                return True
        # random: s high-cardem fold v ~35 %
        if self.strategy == "random" and hand_category == 0:
            return random.random() < 0.35
        # loose: skoro nikdy, jen když má jen high-card a nic se nezlepšuje
        if self.strategy == "loose" and hand_category == 0 and len(game.community) >= 4:
            return random.random() < 0.15

        return False


# ---------- HRA ----------
class Game:
    def __init__(self, config: Dict[str, Any]):
        self.name = config["name"]            # "Prší" nebo "Poker"
        self.variant = self.name
        self.rules = config["rules"]
        self.config = config
        self.players: List[Player] = []
        self.deck: Deck | None = None
        self.pile: List[Card] = []
        self.current_player = 0

        # Prší
        self.active_suit = None
        self.waiting_for_suit = False
        self.pending_draw = 0
        self.last_message = None

        # Poker
        self.community: List[Card] = []
        self.round: str | None = None
        self.winners: List[str] | None = None
        self.folded: set[int] = set()
        self.poker_bot_strategy = (
            (self.rules.get("bot") or {}).get("strategy") if isinstance(self.rules, dict) else None
        ) or "random"

    # ---------- START HRY ----------
    def start(self):
        if self.variant == "Poker":
            return self.start_poker()

        # ---- PRŠÍ ----
        suits = ["●", "♥", "♦", "♣"]
        ranks = ["7", "8", "9", "10", "J", "Q", "K", "A"]
        self.deck = Deck(suits, ranks)
        self.pile = []
        self.community = []
        self.round = None
        self.winners = None
        self.folded = set()
        self.active_suit = None
        self.waiting_for_suit = False
        self.pending_draw = 0
        self.last_message = None

        # vytvoř hráče (poslední může být bot)
        self.players = []
        for i in range(self.config["players"]):
            if i == self.config["players"] - 1 and self.config.get("use_bot", False):
                self.players.append(BotPlayer(f"Bot {i+1}"))
            else:
                self.players.append(Player(f"Player {i+1}"))

        # rozdej
        for _ in range(self.rules.get("start_cards", 4)):
            for p in self.players:
                p.draw_card(self.deck)
        self.pile.append(self.deck.draw())
        self.current_player = 0

    def start_poker(self):
        suits = ["♣", "♦", "♥", "♠"]
        ranks = ["2","3","4","5","6","7","8","9","10","J","Q","K","A"]
        self.deck = Deck(suits, ranks)

        # hráči (poslední může být bot)
        self.players = []
        for i in range(self.config["players"]):
            if i == self.config["players"] - 1 and self.config.get("use_bot", False):
                self.players.append(BotPlayer(f"Bot {i+1}", strategy=self.poker_bot_strategy))
            else:
                self.players.append(Player(f"Player {i+1}"))

        for p in self.players: p.hand = []
        self.community = []
        self.round = "preflop"
        self.winners = None
        self.folded = set()

        # deal 2 karty každému
        for _ in range(2):
            for p in self.players:
                p.draw_card(self.deck)

        # hned na začátku necháme bota udělat preflop rozhodnutí
        self._poker_auto_bots_maybe_fold()

    # ---------- TAH ----------
    def play_turn(self, action: Dict[str, Any]):
        if self.variant == "Poker":
            return self.play_turn_poker(action)

        # ---- PRŠÍ ----
        player = self.players[self.current_player]
        if isinstance(player, BotPlayer):
            player.play_turn_prsi(self)
            self.current_player = (self.current_player + 1) % len(self.players)
            return

        t = action.get("type")
        if t == "play_card":
            card_str = action.get("card")
            card = next((c for c in player.hand if str(c) == card_str), None)
            if not card:
                return {"error": "Card not in hand"}

            top_card = self.pile[-1]
            active_suit = self.active_suit
            if active_suit:
                valid = (card.suit == active_suit or card.rank == top_card.rank or card.rank == "J")
            else:
                valid = (card.suit == top_card.suit or card.rank == top_card.rank or card.rank == "J")
            if not valid:
                return {"error": "Invalid move"}

            player.play_card(card)
            self.pile.append(card)

            if card.rank == "J":
                self.active_suit = None
                self.waiting_for_suit = True
                return {"choose_suit": True}
            elif card.rank == "7":
                self.pending_draw += 2
            elif card.rank == "A":
                next_idx = (self.current_player + 1) % len(self.players)
                next_player = self.players[next_idx]
                if not any(c.rank == "A" for c in next_player.hand):
                    self.current_player = (self.current_player + 2) % len(self.players)
                    return
            self.active_suit = None

        elif t == "choose_suit":
            self.active_suit = action.get("suit")
            self.waiting_for_suit = False
            self.current_player = (self.current_player + 1) % len(self.players)

        elif t == "draw_card":
            if self.pending_draw > 0:
                for _ in range(self.pending_draw):
                    player.draw_card(self.deck)
                self.last_message = f"{player.name} si líznul {self.pending_draw} karet"
                self.pending_draw = 0
                self.current_player = (self.current_player - 1) % len(self.players)
            else:
                player.draw_card(self.deck)
                self.current_player = (self.current_player + 1) % len(self.players)

        if not self.waiting_for_suit and t not in ["draw_card", "choose_suit"]:
            self.current_player = (self.current_player + 1) % len(self.players)

        # pokud je další na tahu bot → hraje hned
        if isinstance(self.players[self.current_player], BotPlayer):
            self.players[self.current_player].play_turn_prsi(self)
            self.current_player = (self.current_player + 1) % len(self.players)

    # ---------- POKER ----------
    def _burn(self, n=1):
        for _ in range(n): _ = self.deck.draw()

    def play_turn_poker(self, action: Dict[str, Any]):
        t = action.get("type")

        # --- hráč: FOLD ---
        if t == "poker_fold":
            # pro jednoduchost: foldne Player 1
            if 0 not in self.folded:
                self.folded.add(0)
            self._poker_check_early_win()
            return

        # --- postup kol ---
        if t == "poker_next" and not self.winners:
            if self.round == "preflop":
                self._burn(1)
                for _ in range(3): self.community.append(self.deck.draw())
                self.round = "flop"
                self._poker_auto_bots_maybe_fold()
            elif self.round == "flop":
                self._burn(1)
                self.community.append(self.deck.draw())
                self.round = "turn"
                self._poker_auto_bots_maybe_fold()
            elif self.round == "turn":
                self._burn(1)
                self.community.append(self.deck.draw())
                self.round = "river"
                self._poker_auto_bots_maybe_fold()
            elif self.round == "river":
                # showdown: pokud někdo zůstal, vyhodnotíme
                alive = [i for i in range(len(self.players)) if i not in self.folded]
                if len(alive) == 1:
                    self.winners = [self.players[alive[0]].name]
                else:
                    self.winners = self._poker_showdown()
                self.round = "showdown"
        return

    def _poker_auto_bots_maybe_fold(self):
        """Po každé fázi necháme boty případně foldnout dle strategie."""
        for idx, p in enumerate(self.players):
            if idx in self.folded: 
                continue
            if isinstance(p, BotPlayer):
                if p.decide_poker_fold(self):
                    self.folded.add(idx)
        self._poker_check_early_win()

    def _poker_check_early_win(self):
        alive = [i for i in range(len(self.players)) if i not in self.folded]
        if len(alive) == 1:
            self.winners = [self.players[alive[0]].name]
            self.round = "showdown"

    # ---- Evaluátor hand ----
    _rank_order = {"2":2,"3":3,"4":4,"5":5,"6":6,"7":7,"8":8,"9":9,"10":10,"J":11,"Q":12,"K":13,"A":14}

    def _is_straight(self, ranks):
        r = sorted(set(ranks))
        if set([14,5,4,3,2]).issubset(set(ranks)):  # wheel
            return 5
        best = 0
        for i in range(len(r)-4):
            window = r[i:i+5]
            if window == list(range(window[0], window[0]+5)):
                best = max(best, window[-1])
        return best

    def _score_5(self, five: List[Card]):
        ranks = [self._rank_order[c.rank] for c in five]
        suits = [c.suit for c in five]
        ranks_sorted = sorted(ranks, reverse=True)
        counts = {}
        for v in ranks:
            counts[v] = counts.get(v,0)+1
        groups = sorted(((cnt,val) for val,cnt in counts.items()), reverse=True)

        flush = len(set(suits)) == 1
        straight_high = self._is_straight(ranks)

        if flush and straight_high:
            return (8, [straight_high])                       # straight flush
        if groups[0][0] == 4:
            four = groups[0][1]
            kicker = max(v for v in ranks if v != four)
            return (7, [four, kicker])                        # quads
        if groups[0][0] == 3 and groups[1][0] == 2:
            return (6, [groups[0][1], groups[1][1]])         # full house
        if flush:
            return (5, ranks_sorted)
        if straight_high:
            return (4, [straight_high])
        if groups[0][0] == 3:
            trips = groups[0][1]
            kickers = sorted([v for v in ranks if v != trips], reverse=True)[:2]
            return (3, [trips] + kickers)
        if groups[0][0] == 2 and groups[1][0] == 2:
            hp, lp = max(groups[0][1], groups[1][1]), min(groups[0][1], groups[1][1])
            kicker = max(v for v in ranks if v != hp and v != lp)
            return (2, [hp, lp, kicker])
        if groups[0][0] == 2:
            pair = groups[0][1]
            kickers = sorted([v for v in ranks if v != pair], reverse=True)[:3]
            return (1, [pair] + kickers)
        return (0, ranks_sorted)                              # high card

    def _best_of_7(self, cards7: List[Card]):
        best = ((-1, []))
        best_tuple = (-1, [])
        for five in combinations(cards7, 5):
            sc = self._score_5(list(five))
            if sc > best_tuple:
                best_tuple = sc
        return (best_tuple, best_tuple[1])

    def _poker_showdown(self) -> List[str]:
        scores = []
        for p in self.players:
            if self.players.index(p) in self.folded:
                scores.append((-1, []))  # folded hráči projdou
                continue
            seven = p.hand + self.community
            scores.append(self._best_of_7(seven)[0])
        best = max(scores)
        winners = [self.players[i].name for i, sc in enumerate(scores) if sc == best]
        return winners

    # ---------- STAV ----------
    def state(self) -> Dict[str, Any]:
        # prší – okamžitá výhra při vyprázdnění ruky
        winner = None
        if self.variant != "Poker":
            for p in self.players:
                if not p.hand:
                    winner = p.name

        return {
            "game": self.name,
            "current_player": self.current_player,
            "hands": {p.name: [str(c) for c in p.hand] for p in self.players},
            "pile": [str(c) for c in self.pile],
            "deck_count": len(self.deck.cards) if self.deck else 0,
            "active_suit": self.active_suit,
            "winner": winner,
            "message": self.last_message,
            # pokerové klíče
            "community": [str(c) for c in getattr(self, "community", [])],
            "round": self.round,
            "winners": self.winners,
            "folded": [self.players[i].name for i in sorted(list(self.folded))],
        }
