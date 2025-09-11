import json
import os

def load_game_config(name: str):
    config_path = os.path.join("configs", "games.json")
    with open(config_path, encoding="utf-8") as f:
        all_configs = json.load(f)
    if name not in all_configs:
        raise ValueError(f"Hra '{name}' nebyla nalezena v konfiguraci")
    return all_configs[name]
