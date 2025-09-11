import { useState } from "react";
import CardFactory from "./components/CardFiles/CardFactory";

function App() {
  const [gameState, setGameState] = useState(null);
  const [loading, setLoading] = useState(false);
  const [chooseSuit, setChooseSuit] = useState(false);

  // výběr hry / hráčů / bota
  const [selectedGame, setSelectedGame] = useState("prsi");
  const [playerCount, setPlayerCount] = useState(2);
  const [useBot, setUseBot] = useState(false);

  const [lastError, setLastError] = useState("");

  async function apiCall(endpoint, body = null) {
    const init = {
      method: body ? "POST" : "GET",
      headers: { "Content-Type": "application/json" },
    };
    if (body) init.body = JSON.stringify(body);

    const url = `http://127.0.0.1:8000${endpoint}`;
    const res = await fetch(url, init);
    if (!res.ok) {
      const txt = await res.text().catch(() => "");
      throw new Error(`HTTP ${res.status} ${res.statusText} at ${endpoint} → ${txt}`);
    }
    return res.json();
  }

  async function startGame() {
    setLoading(true);
    setLastError("");
    try {
      const data = await apiCall("/new_game", {
        game: selectedGame,
        player_count: playerCount,
        use_bot: useBot,
      });
      if (data.error) {
        setLastError(String(data.error));
        setGameState(null);
      } else {
        setGameState(data.state);
      }
    } catch (e) {
      console.error("startGame failed:", e);
      setLastError(String(e?.message || e));
      setGameState(null);
    } finally {
      setLoading(false);
    }
  }

  async function refreshState() {
    try {
      const data = await apiCall("/state");
      if (data.error) setLastError(String(data.error));
      setGameState(data);
    } catch (e) {
      console.error("refreshState failed:", e);
      setLastError(String(e?.message || e));
    }
  }

  // ---- PRŠÍ akce ----
  async function playCard(card) {
    setLoading(true);
    setLastError("");
    try {
      const res = await apiCall("/play", { type: "play_card", card });
      if (res.choose_suit) {
        setChooseSuit(true);
      } else if (res.state) {
        setGameState(res.state);
      } else {
        await refreshState();
      }
    } catch (e) {
      console.error("playCard failed:", e);
      setLastError(String(e?.message || e));
    } finally {
      setLoading(false);
    }
  }

  async function drawCard() {
    setLoading(true);
    setLastError("");
    try {
      await apiCall("/play", { type: "draw_card" });
      await refreshState();
    } catch (e) {
      console.error("drawCard failed:", e);
      setLastError(String(e?.message || e));
    } finally {
      setLoading(false);
    }
  }

  async function chooseColor(suit) {
    setLastError("");
    try {
      await apiCall("/play", { type: "choose_suit", suit });
      await refreshState();
      setChooseSuit(false);
    } catch (e) {
      console.error("chooseColor failed:", e);
      setLastError(String(e?.message || e));
    }
  }

  // ---- POKER akce ----
  async function pokerNext() {
    setLastError("");
    try {
      await apiCall("/play", { type: "poker_next" });
      await refreshState();
    } catch (e) {
      console.error("pokerNext failed:", e);
      setLastError(String(e?.message || e));
    }
  }

  async function pokerFold() {
    setLastError("");
    try {
      await apiCall("/play", { type: "poker_fold" });
      await refreshState();
    } catch (e) {
      console.error("pokerFold failed:", e);
      setLastError(String(e?.message || e));
    }
  }

  function pokerNextLabel(round) {
    switch (round) {
      case "preflop": return "Vyložit flop";
      case "flop": return "Vyložit turn";
      case "turn": return "Vyložit river";
      case "river": return "Showdown";
      case "showdown": return "Nová hra";
      default: return "Pokračovat";
    }
  }

  // ---- Úvodní menu ----
  if (!gameState) {
    return (
      <div style={{ padding: "2rem", fontFamily: "sans-serif" }}>
        <h1>Karetní Engine 🎴</h1>

        <div style={{ marginBottom: "1rem" }}>
          <label>Vyber hru: </label>
          <select value={selectedGame} onChange={(e) => setSelectedGame(e.target.value)}>
            <option value="prsi">Prší</option>
            <option value="poker">Poker</option>
          </select>
        </div>

        <div style={{ marginBottom: "1rem" }}>
          <label>Počet hráčů: </label>
          <input
            type="number"
            min="2"
            max={selectedGame === "poker" ? 6 : 4}
            value={playerCount}
            onChange={(e) => setPlayerCount(Number(e.target.value))}
          />
        </div>

        <div style={{ marginBottom: "1rem" }}>
          <label>
            <input
              type="checkbox"
              checked={useBot}
              onChange={(e) => setUseBot(e.target.checked)}
            />
            {" "}Hrát s botem (poslední hráč)
          </label>
        </div>

        <button onClick={startGame} disabled={loading}>
          ▶️ Start hry
        </button>

        {lastError && (
          <div style={{ marginTop: "1rem", color: "tomato" }}>
            Chyba: {lastError}
          </div>
        )}
      </div>
    );
  }

  // ---- Výhra v Prší ----
  if (gameState.winner && gameState.game !== "Poker") {
    return (
      <div style={{ padding: "2rem", fontFamily: "sans-serif" }}>
        <h1>{gameState.game}</h1>
        <h2>🎉 {gameState.winner} vyhrál! 🎉</h2>
        <button onClick={() => setGameState(null)}>🔄 Nová hra</button>
      </div>
    );
  }

  const isPoker = gameState.game === "Poker";
  const players = Object.keys(gameState.hands || {});
  const currentPlayer = players[gameState.current_player] || "Player 1";
  const hand = (gameState.hands && gameState.hands[currentPlayer]) || [];

  return (
    <div style={{ padding: "2rem", fontFamily: "sans-serif" }}>
      <h1>{gameState.game}</h1>

      {!isPoker && (
        <>
          <h2>Na tahu: {currentPlayer}</h2>

          {lastError && (
            <div style={{ margin: "0.5rem 0", color: "tomato" }}>{lastError}</div>
          )}

          <h3>Tvá ruka</h3>
          <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
            {hand.map((card, idx) => (
              <CardFactory key={idx} gameType="Prší" card={card} onClick={() => playCard(card)} />
            ))}
          </div>

          <div style={{ marginTop: "1rem" }}>
            <button onClick={drawCard} disabled={loading}>🃏 Lízni kartu</button>
          </div>

          {chooseSuit && (
            <div style={{ marginTop: "1.5rem" }}>
              <h3>Vyber barvu:</h3>
              <button onClick={() => chooseColor("srdce")}>♥ Srdce</button>
              <button onClick={() => chooseColor("kule")}>● Kule</button>
              <button onClick={() => chooseColor("zaludy")}>♣ Žaludy</button>
              <button onClick={() => chooseColor("zelene")}>♦ Zelené</button>
            </div>
          )}

          <h3 style={{ marginTop: "2rem" }}>Karta na stole</h3>
          {gameState.pile?.length > 0 && (
            <CardFactory gameType="Prší" card={gameState.pile[gameState.pile.length - 1]} />
          )}

          <h3 style={{ marginTop: "2rem" }}>
            Počet karet v balíčku: {gameState.deck_count}
          </h3>

          {gameState.active_suit && (
            <h3 style={{ marginTop: "1rem" }}>
              Aktivní barva: {gameState.active_suit}
            </h3>
          )}

          {gameState.message && (
            <div style={{ margin: "1rem 0", fontWeight: "bold", color: "orange" }}>
              {gameState.message}
            </div>
          )}
        </>
      )}

      {isPoker && (
        <>
          {lastError && (
            <div style={{ margin: "0.5rem 0", color: "tomato" }}>{lastError}</div>
          )}

          <div style={{ marginBottom: "0.5rem" }}>
            <strong>Kolo:</strong> {gameState.round || "preflop"}
          </div>

          <div style={{ marginBottom: "0.5rem" }}>
            <strong>Folded:</strong>{" "}
            {Array.isArray(gameState.folded) && gameState.folded.length
              ? gameState.folded.join(", ")
              : "—"}
          </div>

          <h3>Tvoje karty (Player 1)</h3>
          <div style={{ display: "flex", gap: "0.5rem" }}>
            {(gameState.hands?.["Player 1"] || []).map((c, i) => (
              <CardFactory key={i} gameType="Poker" card={c} />
            ))}
          </div>

          <h3 style={{ marginTop: "1rem" }}>Community karty</h3>
          <div style={{ display: "flex", gap: "0.5rem" }}>
            {(gameState.community || []).map((c, i) => (
              <CardFactory key={i} gameType="Poker" card={c} />
            ))}
          </div>

          <div style={{ marginTop: "1rem", display: "flex", gap: "0.5rem" }}>
            {!gameState.winners ? (
              <>
                <button onClick={pokerNext}>{pokerNextLabel(gameState.round)}</button>
                {/* Fold dostupný, pokud není showdown a Player 1 ještě nefoldnul */}
                {!(gameState.folded || []).includes("Player 1") &&
                  gameState.round !== "showdown" && (
                    <button onClick={pokerFold}>🪦 Fold (zahodit)</button>
                  )}
              </>
            ) : (
              <>
                <h2 style={{ marginTop: "1rem" }}>
                  🏆 Vítěz: {gameState.winners.join(", ")}
                </h2>
                <button style={{ marginTop: "0.5rem" }} onClick={() => setGameState(null)}>
                  🔄 Nová hra
                </button>
              </>
            )}
          </div>
        </>
      )}
    </div>
  );
}

export default App;
