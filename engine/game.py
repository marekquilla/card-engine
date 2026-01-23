from __future__ import annotations
from typing import Any, Dict, List, Optional

from .players import Player, BotPlayer
from .prsi import PrsiEngine
from .poker import PokerEngine
from .zoliky import ZolikyEngine
from .war import WarGame
from .blackjack import BlackjackGame

class Game:
    """
    Wrapper that delegates to the correct engine based on config["name"].
    Public API used by main.py:
      - start()
      - play_turn(action_dict)
      - state()
    """
    def __init__(self, config: Dict[str, Any], players: List[Player]):
        self.config = config
        self.players = players
        name = config.get("name")
        if name == "Prší":
            self.impl = PrsiEngine(config, players)
        elif name == "Poker":
            self.impl = PokerEngine(config, players)
        elif name == "Žolíky":
            self.impl = ZolikyEngine(config, players)
        elif name == "War":
            self.impl = WarGame(config, players)
        elif name == "Blackjack":
            self.impl = BlackjackGame(config, players)
        else:
            raise ValueError(f"Unknown game '{name}'")

    @property
    def current_player(self):
        return 0

    @property
    def finished(self) -> bool:
        return getattr(self.impl, "finished", False)

    def start(self) -> None:
        self.impl.start()

    def play_turn(self, action: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        return self.impl.play(action)

    def state(self) -> Dict[str, Any]:
        return self.impl.state()

# re-export for main.py imports
__all__ = ["Game", "Player", "BotPlayer"]
