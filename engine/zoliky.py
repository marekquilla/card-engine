from __future__ import annotations
from typing import Any, Dict, List, Optional, Tuple
import random
from itertools import combinations

from .cards import Card, Deck, build_deck, parse_card, JOKER
from .players import Player, BotPlayer

RANK_ORDER = {"A":14,"K":13,"Q":12,"J":11}
for i in range(2,11): RANK_ORDER[str(i)] = i

def card_value_points(card: Card) -> int:
    if card.rank == JOKER:
        return 0
    v = RANK_ORDER.get(card.rank, 0)
    return 10 if v >= 10 else v

def rank_values_for_run(card: Card) -> List[int]:
    if card.rank == JOKER:
        return []
    if card.rank == "A":
        return [1, 14]
    return [RANK_ORDER[card.rank]]

def _solve_run(cards: List[Card]) -> Optional[List[Card]]:
    """Return ordered cards representing a valid run (same suit, consecutive, jokers fill gaps)."""
    if len(cards) < 3:
        return None
    non_j = [c for c in cards if c.rank != JOKER]
    jokers = [c for c in cards if c.rank == JOKER]
    if not non_j:
        return None

    suit = non_j[0].suit
    if any(c.suit != suit for c in non_j):
        return None

    n = len(cards)

    # candidates for start value (1..14-n+1)
    for start in range(1, 15 - n + 1):
        targets = list(range(start, start + n))

        # backtrack assign non-jokers to distinct targets
        used = [False]*n
        assignment: Dict[int, int] = {}  # index in non_j -> target position

        def bt(i: int) -> bool:
            if i == len(non_j):
                return True
            c = non_j[i]
            opts = rank_values_for_run(c)
            for val in opts:
                if val not in targets:
                    continue
                pos = targets.index(val)
                if used[pos]:
                    continue
                used[pos] = True
                assignment[i] = pos
                if bt(i+1):
                    return True
                used[pos] = False
                assignment.pop(i, None)
            return False

        if not bt(0):
            continue

        # remaining slots must be filled by jokers
        remaining = sum(1 for u in used if not u)
        if remaining != len(jokers):
            continue

        # build ordered list
        ordered: List[Optional[Card]] = [None]*n
        for i, c in enumerate(non_j):
            ordered[assignment[i]] = c

        joker_iter = iter(jokers)
        for idx in range(n):
            if ordered[idx] is None:
                ordered[idx] = next(joker_iter)

        return [Card(suit, c.rank) if c.rank != JOKER else c for c in ordered]

    return None

def _solve_set(cards: List[Card]) -> Optional[List[Card]]:
    """Return cards if valid set: same rank (non-jokers), all suits different, jokers allowed."""
    if len(cards) < 3:
        return None
    non_j = [c for c in cards if c.rank != JOKER]
    if not non_j:
        return None
    rank = non_j[0].rank
    if any(c.rank != rank for c in non_j):
        return None
    suits = [c.suit for c in non_j]
    if len(set(suits)) != len(suits):
        return None
    if len(non_j) > 4:
        return None
    if len(non_j) + (len(cards) - len(non_j)) > 4:
        return None
    # Keep order stable: group non-j then jokers
    jokers = [c for c in cards if c.rank == JOKER]
    return non_j + jokers

def solve_meld(cards: List[Card]) -> Tuple[str, List[Card]] | None:
    run = _solve_run(cards)
    if run:
        return ("run", run)
    st = _solve_set(cards)
    if st:
        return ("set", st)
    return None

def can_add_to_meld(meld_type: str, meld_cards: List[Card], new_card: Card) -> Tuple[bool, List[Card]]:
    if meld_type == "set":
        if new_card.rank == JOKER:
            if len(meld_cards) >= 4: 
                return (False, meld_cards)
            return (True, meld_cards + [new_card])
        # rank determined by first non-joker
        base_rank = next((c.rank for c in meld_cards if c.rank != JOKER), None)
        if base_rank is None:
            return (False, meld_cards)
        if new_card.rank != base_rank:
            return (False, meld_cards)
        existing_suits = {c.suit for c in meld_cards if c.rank != JOKER}
        if new_card.suit in existing_suits:
            return (False, meld_cards)
        if len(meld_cards) >= 4:
            return (False, meld_cards)
        return (True, meld_cards + [new_card])

    # run: validate by re-solving with added card (and then keep ordered)
    if meld_type == "run":
        candidate = meld_cards + [new_card]
        solved = _solve_run(candidate)
        if not solved:
            return (False, meld_cards)
        # only allow if new card ends up on an end (classic rummy)
        # find where the new card is in solved order
        if new_card.rank != JOKER:
            # compare by exact identity not possible -> compare string, but suits/ranks are enough
            s_new = str(new_card)
            idxs = [i for i,c in enumerate(solved) if str(c)==s_new]
            idx = idxs[0] if idxs else -1
            if idx not in (0, len(solved)-1):
                return (False, meld_cards)
        else:
            # joker: allow add only to an end too (by checking if a joker is at an end after solve)
            if solved[0].rank != JOKER and solved[-1].rank != JOKER:
                return (False, meld_cards)
        return (True, solved)

    return (False, meld_cards)

class ZolikyEngine:
    name = "Žolíky"

    def __init__(self, config: Dict[str, Any], players: List[Player]):
        # ... (nezměněno)
        self.config = config
        self.rules = config.get("rules", {})
        self.players = players

        self.deck: Optional[Deck] = None
        self.discard: List[Card] = []
        self.melds: List[Tuple[str, List[Card]]] = []  # (type, cards)

        self.current_player: int = 0
        self.phase: str = "draw"

        self.open_points_req: int = int(self.rules.get("open_points", 30))
        self.opened: List[bool] = [False]*len(players)
        self.pending_points: List[int] = [0]*len(players)
        self.pending_melds: List[List[Tuple[str, List[Card]]]] = [[] for _ in players]

        self.finished: bool = False
        self.winner: Optional[str] = None
        self.message: Optional[str] = None

    def start(self) -> None:
        # build base deck
        self.deck = build_deck(self.config.get("deck", "standard_54_poker"))

        # If available card count is too small for allocation (e.g. 4 players x 12 each),
        # extend deck by concatenating another deck of the same kind.
        start_count = int(self.config.get("start_cards", 12))
        players_count = len(self.players)
        need_cards = start_count * players_count + 10  # + some buffer for pile/discard
        if self.deck and len(self.deck.cards) < need_cards:
            # create second deck and extend
            extra = build_deck(self.config.get("deck", "standard_54_poker"))
            self.deck.cards.extend(extra.cards)
            # shuffle combined deck
            self.deck.shuffle()

        for p in self.players:
            p.hand = []
            p.folded = False

        n = start_count
        for _ in range(n):
            for p in self.players:
                c = self.deck.draw()
                if c: p.hand.append(c)

        self.discard = []
        top = self.deck.draw()
        if top: self.discard.append(top)

        self.melds = []
        self.current_player = 0
        self.phase = "draw"

        self.opened = [False]*len(self.players)
        self.pending_points = [0]*len(self.players)
        self.pending_melds = [[] for _ in self.players]

        self.finished = False
        self.winner = None
        self.message = None

    def _advance(self) -> None:
        self.current_player = (self.current_player + 1) % len(self.players)
        self.phase = "draw"
        self.pending_points[self.current_player] = 0
        self.pending_melds[self.current_player] = []
        self.message = None

    def _reshuffle_if_needed(self) -> None:
        if self.deck and self.deck.cards:
            return
        if not self.deck:
            return
        if len(self.discard) <= 1:
            return
        top = self.discard[-1]
        recycle = self.discard[:-1]
        self.discard = [top]
        self.deck.cards.extend(recycle)
        self.deck.shuffle()

    def _draw_from_deck(self) -> Optional[Card]:
        self._reshuffle_if_needed()
        return self.deck.draw() if self.deck else None

    def _draw_from_discard(self) -> Optional[Card]:
        if not self.discard:
            return None
        return self.discard.pop()

    def _hand_has_card(self, p: Player, card_str: str) -> Optional[Card]:
        return next((c for c in p.hand if str(c) == card_str), None)

    def _ensure_keep_one(self, p: Player, cards_to_remove: List[Card]) -> Optional[str]:
        if len(p.hand) - len(cards_to_remove) < 1:
            return "Musí ti zůstat alespoň 1 karta na odhození."
        return None

    def _commit_pending_if_opened(self, pi: int) -> None:
        if self.opened[pi] and self.pending_melds[pi]:
            self.melds.extend(self.pending_melds[pi])
            self.pending_melds[pi] = []
            self.pending_points[pi] = 0

    def bot_tick(self) -> None:
        p = self.players[self.current_player]
        if not isinstance(p, BotPlayer):
            return

        if self.phase == "draw":
            # draw from discard occasionally
            source = "discard" if (self.discard and random.random() < 0.3) else "deck"
            self.play({"type": "draw_card", "source": source, "_internal": True})
            return

        # try to add to meld if opened
        if self.opened[self.current_player] and self.melds:
            random.shuffle(p.hand)
            for c in p.hand:
                for mi,(mt, mc) in enumerate(self.melds):
                    ok, new_cards = can_add_to_meld(mt, mc, c)
                    if ok:
                        self.play({"type": "rummy_add", "card": str(c), "meld_index": mi, "_internal": True})
                        break

        # if not opened, try open with any set/run (no jokers)
        if not self.opened[self.current_player]:
            # simple try find any set of 3 non-joker
            nonj = [c for c in p.hand if c.rank != JOKER]
            # sets
            by_rank: Dict[str, List[Card]] = {}
            for c in nonj:
                by_rank.setdefault(c.rank, []).append(c)
            for r, lst in by_rank.items():
                if len(lst) >= 3:
                    cand = lst[:3]
                    if sum(card_value_points(x) for x in cand) >= self.open_points_req:
                        self.play({"type": "rummy_meld", "cards": [str(x) for x in cand], "_internal": True})
                        break

        # discard random
        if self.phase == "play":
            self.play({"type": "rummy_discard", "card": str(random.choice(p.hand)), "_internal": True})

    def play(self, action: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        if self.finished:
            return {"error": "Game is finished"}

        p = self.players[self.current_player]
        if isinstance(p, BotPlayer) and not action.get("_internal"):
            self.bot_tick()
            return None

        t = action.get("type")

        if t == "bot_tick":
            self.bot_tick()
            return None

        # -------- draw ----------
        if self.phase == "draw":
            if t != "draw_card":
                return {"error": "Nejdřív musíš líznout."}
            source = action.get("source", "deck")
            if source == "discard":
                if not self.discard:
                    return {"error": "Odkládací balíček je prázdný."}
                c = self._draw_from_discard()
            else:
                c = self._draw_from_deck()
            if not c:
                return {"error": "Není odkud lízat."}
            p.hand.append(c)
            self.phase = "play"
            self.message = f"{p.name} líznul kartu ({'odkládací' if source=='discard' else 'balíček'})"
            return None

        # -------- play ----------
        if t == "rummy_cancel_open":
            # return pending melds to hand (only if not opened yet)
            pi = self.current_player
            if self.opened[pi]:
                return {"error": "Už jsi otevřel."}
            if not self.pending_melds[pi]:
                return {"error": "Nemáš nic rozvyloženého."}
            for _, meld_cards in self.pending_melds[pi]:
                p.hand.extend(meld_cards)
            self.pending_melds[pi] = []
            self.pending_points[pi] = 0
            self.message = "Otevření zrušeno."
            return None

        if t == "rummy_meld":
            cards_str = action.get("cards") or []
            if not isinstance(cards_str, list) or len(cards_str) < 3:
                return {"error": "Vyložená kupa musí mít aspoň 3 karty."}

            selected: List[Card] = []
            for s in cards_str:
                c = self._hand_has_card(p, s)
                if not c:
                    return {"error": f"Karta {s} není v ruce."}
                selected.append(c)

            # opening restriction: no jokers before opened
            pi = self.current_player
            if not self.opened[pi] and not self.rules.get("joker_allowed_in_opening", False):
                if any(c.rank == JOKER for c in selected):
                    return {"error": "Žolík nesmí být v prvním vyložení (otevření)."}

            keep_err = self._ensure_keep_one(p, selected)
            if keep_err:
                return {"error": keep_err}

            solved = solve_meld(selected)
            if not solved:
                return {"error": "Neplatná kupa (musí být postupka stejné barvy nebo trojice stejné hodnoty s různými znaky)."}

            # remove from hand
            for c in selected:
                p.hand.remove(c)

            mtype, mcards = solved

            if not self.opened[pi]:
                pts = sum(card_value_points(c) for c in mcards)
                self.pending_points[pi] += pts
                self.pending_melds[pi].append((mtype, mcards))

                if self.pending_points[pi] >= self.open_points_req:
                    self.opened[pi] = True
                    self._commit_pending_if_opened(pi)
                    self.message = f"{p.name} otevřel ({self.open_points_req}+ bodů)."
                else:
                    self.message = f"Otevření: {self.pending_points[pi]}/{self.open_points_req} bodů (ještě nemáš otevřeno)."
            else:
                self.melds.append((mtype, mcards))
                self.message = f"{p.name} vyložil kupu."
            return None

        if t == "rummy_add":
            pi = self.current_player
            if not self.opened[pi]:
                return {"error": "Nejdřív musíš otevřít (30 bodů)."}
            card_str = action.get("card")
            meld_index = action.get("meld_index")
            if card_str is None or meld_index is None:
                return {"error": "Chybí card nebo meld_index"}
            if not isinstance(meld_index, int):
                return {"error": "meld_index musí být číslo"}

            card = self._hand_has_card(p, card_str)
            if not card:
                return {"error": "Karta není v ruce"}
            if meld_index < 0 or meld_index >= len(self.melds):
                return {"error": "Neexistující kupa"}

            keep_err = self._ensure_keep_one(p, [card])
            if keep_err:
                return {"error": keep_err}

            mt, mc = self.melds[meld_index]
            ok, new_cards = can_add_to_meld(mt, mc, card)
            if not ok:
                return {"error": "Tu kartu tam nelze přidat."}

            p.hand.remove(card)
            self.melds[meld_index] = (mt, new_cards)
            self.message = f"{p.name} přidal kartu do kupy."
            return None

        if t == "rummy_discard":
            # cannot discard if attempted opening but didn't reach
            pi = self.current_player
            if not self.opened[pi] and self.pending_points[pi] > 0:
                return {"error": "Otevření musí mít aspoň 30 bodů v jednom tahu. Přidej další kupu, nebo zruš otevření."}

            card_str = action.get("card")
            if not card_str:
                return {"error": "Chybí card"}
            card = self._hand_has_card(p, card_str)
            if not card:
                return {"error": "Karta není v ruce"}
            p.hand.remove(card)
            self.discard.append(card)

            # win condition: after discard, empty hand
            if not p.hand:
                self.finished = True
                self.winner = p.name
                self.message = f"Vyhrál {p.name}"
                return None

            self._advance()
            return None

        return {"error": f"Unknown action '{t}'"}

    def state(self) -> Dict[str, Any]:
        # show melds as lists
        melds_out = [[str(c) for c in cards] for _, cards in self.melds]
        pending_out = {
            self.players[i].name: [[str(c) for c in cards] for _, cards in self.pending_melds[i]]
            for i in range(len(self.players))
            if self.pending_melds[i]
        }
        return {
            "game": self.name,
            "players": [p.name for p in self.players],
            "current_player": self.current_player,
            "hands": {p.name: [str(c) for c in p.hand] for p in self.players},
            "deck_count": len(self.deck.cards) if self.deck else 0,
            "discard_top": str(self.discard[-1]) if self.discard else None,
            "discard_count": len(self.discard),
            "melds": melds_out,
            "phase": self.phase,
            "opened": {self.players[i].name: self.opened[i] for i in range(len(self.players))},
            "open_points_req": self.open_points_req,
            "pending_points": {self.players[i].name: self.pending_points[i] for i in range(len(self.players))},
            "pending_melds": pending_out,
            "finished": self.finished,
            "winner": self.winner,
            "message": self.message,
        }
