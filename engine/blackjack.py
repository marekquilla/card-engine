# engine/blackjack.py
import random
from typing import Dict, Any, List

CARD_VALUES = {
    "2": 2, "3": 3, "4": 4, "5": 5, "6": 6,
    "7": 7, "8": 8, "9": 9, "10": 10,
    "J": 10, "Q": 10, "K": 10,
    "A": 11,
}

def make_standard_52_deck():
    suits = ["♠", "♥", "♦", "♣"]
    ranks = ["2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"]
    return [{"rank": r, "suit": s} for s in suits for r in ranks]


class BlackjackGame:
    def __init__(self, config: Dict[str, Any], players: List[Any]):
        self.players = [p.name if hasattr(p, "name") else str(p) for p in players]
        self.dealer = "Dealer"

        self.deck = []
        self.hands: Dict[str, List[dict]] = {}
        self.finished = False

        self.current_player_index = 0
        self.phase = "players"  # players | dealer | finished
        self.message = ""

    # -------------------------

    def start(self):
        self.deck = make_standard_52_deck()
        random.shuffle(self.deck)

        self.hands = {p: [] for p in self.players}
        self.hands[self.dealer] = []

        for _ in range(2):
            for p in self.players:
                self.hands[p].append(self.deck.pop())
            self.hands[self.dealer].append(self.deck.pop())

        self.current_player_index = 0
        self.phase = "players"
        self.finished = False
        self.message = f"Na tahu: {self.players[0]}"

    # -------------------------

    def hand_value(self, hand: List[dict]) -> int:
        value = sum(CARD_VALUES[c["rank"]] for c in hand)
        aces = sum(1 for c in hand if c["rank"] == "A")
        while value > 21 and aces:
            value -= 10
            aces -= 1
        return value

    # -------------------------

    def hit(self):
        if self.phase != "players":
            return

        player = self.players[self.current_player_index]
        self.hands[player].append(self.deck.pop())

        val = self.hand_value(self.hands[player])
        if val > 21:
            self.message = f"{player} přestřelil ({val})."
            self.next_player()
        else:
            self.message = f"{player} lízne kartu."

    def stand(self):
        if self.phase != "players":
            return

        player = self.players[self.current_player_index]
        self.message = f"{player} stojí."
        self.next_player()

    # -------------------------

    def next_player(self):
        self.current_player_index += 1
        if self.current_player_index >= len(self.players):
            self.play_dealer()
        else:
            self.message = f"Na tahu: {self.players[self.current_player_index]}"

    # -------------------------

    def play_dealer(self):
        self.phase = "dealer"

        # hodnoty hráčů, kteří nejsou bust
        active_player_values = [
            self.hand_value(self.hands[p])
            for p in self.players
            if self.hand_value(self.hands[p]) <= 21
        ]

        # pokud všichni bustli → dealer nehraje
        if not active_player_values:
            self.finish_game()
            return

        target = max(active_player_values)

        # dealer hraje chytře: jen když musí
        while True:
            dealer_value = self.hand_value(self.hands[self.dealer])

            # dealer už poráží všechny (nebo remizuje = výhra)
            if dealer_value >= target:
                break

            # další karta by byla příliš riskantní?
            self.hands[self.dealer].append(self.deck.pop())

        self.finish_game()


    # -------------------------

    def finish_game(self):
        dealer_val = self.hand_value(self.hands[self.dealer])
        results = {}

        for p in self.players:
            pv = self.hand_value(self.hands[p])
            if pv > 21:
                results[p] = "bust"
            elif dealer_val > 21 or pv > dealer_val:
                results[p] = "win"
            elif pv == dealer_val:
                results[p] = "push"
            else:
                results[p] = "lose"

        self.finished = True
        self.phase = "finished"
        self.message = "Hra skončila."

        self.results = results

    # -------------------------

    @staticmethod
    def card_to_str(c):
        return f"{c['rank']}{c['suit']}"

    def state(self):
        return {
            "game": "Blackjack",
            "players": self.players,
            "dealer": self.dealer,
            "hands": {
                p: [self.card_to_str(c) for c in self.hands[p]]
                for p in self.hands
            },
            "values": {
                p: self.hand_value(self.hands[p])
                for p in self.hands
            },
            "current_player": (
                self.players[self.current_player_index]
                if self.phase == "players" else None
            ),
            "phase": self.phase,
            "results": getattr(self, "results", {}),
            "message": self.message,
            "finished": self.finished,
        }

    def play(self, action: Dict[str, Any]):
        t = action.get("type")

        if t == "blackjack_hit":
            self.hit()
        elif t == "blackjack_stand":
            self.stand()

        return {"state": self.state()}
