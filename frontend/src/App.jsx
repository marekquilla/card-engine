import { useEffect, useRef, useState } from "react";
import CardFactory from "./components/CardFiles/CardFactory";

const API_BASE = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

async function apiCall(endpoint, body = null) {
  const init = {
    method: body ? "POST" : "GET",
    headers: { "Content-Type": "application/json" },
  };
  if (body) init.body = JSON.stringify(body);
  const res = await fetch(`${API_BASE}${endpoint}`, init);
  if (!res.ok) throw new Error(`HTTP ${res.status} at ${endpoint}`);
  return res.json();
}

export default function App() {
  // --- LOBBY ---
  const [sessionId, setSessionId] = useState("");
  const [lobby, setLobby] = useState(null);
  const [myName, setMyName] = useState("Player");
  const [botName, setBotName] = useState("Bot");
  const [botStrategy, setBotStrategy] = useState("random");
  const [selectedGame, setSelectedGame] = useState("prsi");
  const [maxPlayers, setMaxPlayers] = useState(4);

  // --- GAME ---
  const [gameState, setGameState] = useState(null);
  const [chooseSuit, setChooseSuit] = useState(false);
  const [loading, setLoading] = useState(false);
  const pollRef = useRef(null);

  // polling
  useEffect(() => {
    if (!sessionId || !gameState) return;
    pollRef.current = setInterval(async () => {
      try {
        const s = await apiCall(`/state?session_id=${sessionId}`);
        if (!s.error) setGameState(s);
      } catch { }
    }, 1500);
    return () => clearInterval(pollRef.current);
  }, [sessionId, gameState]);

  // ---- LOBBY handlers ----
  async function createLobby() {
    const r = await apiCall("/create_lobby", {
      game: selectedGame,
      max_players: maxPlayers,
    });
    setSessionId(r.session_id);
    setLobby({ players: [], max: r.config.max, game_name: selectedGame });
  }

  async function loadLobby(id) {
    const r = await apiCall(`/lobby/${id}`);
    if (r.error) return alert(r.error);
    setSessionId(id);
    setLobby(r);
  }

  async function joinAsHuman() {
    const r = await apiCall("/join_lobby", {
      session_id: sessionId,
      name: myName,
      is_bot: false,
    });
    if (r.error) return alert(r.error);
    await loadLobby(sessionId);
  }

  async function addBot() {
    const r = await apiCall("/join_lobby", {
      session_id: sessionId,
      name: botName,
      is_bot: true,
      bot_strategy: botStrategy,
    });
    if (r.error) return alert(r.error);
    await loadLobby(sessionId);
  }

  async function startLobby() {
    const r = await apiCall("/start_lobby", { session_id: sessionId });
    if (r.error) return alert(r.error);
    setGameState(r.state);
  }

  // ---- GAME handlers ----
  async function playCard(card) {
    setLoading(true);
    try {
      const res = await apiCall("/play", { session_id: sessionId, type: "play_card", card });
      if (res.choose_suit) {
        setChooseSuit(true);
      } else if (res.state) {
        setGameState(res.state);
      }
    } finally {
      setLoading(false);
    }
  }
  async function drawCard() {
    const r = await apiCall("/play", { session_id: sessionId, type: "draw_card" });
    if (!r.error) setGameState(r.state);
  }
  async function chooseColor(unicodeSuit) {
    const r = await apiCall("/play", { session_id: sessionId, type: "choose_suit", suit: unicodeSuit });
    setChooseSuit(false);
    if (!r.error) setGameState(r.state);
  }

  // Poker-only
  async function pokerNext() {
    const r = await apiCall("/play", { session_id: sessionId, type: "poker_next" });
    if (!r.error) setGameState(r.state);
  }
  async function pokerFold() {
    const r = await apiCall("/play", { session_id: sessionId, type: "poker_fold" });
    if (!r.error) setGameState(r.state);
  }

  // ---------- RENDERY ----------
  if (!sessionId && !gameState) {
    return (
      <div style={{ padding: "2rem" }}>
        <h1>Karetní Engine</h1>

        <h3>Vytvořit lobby</h3>
        <div>
          Hra:&nbsp;
          <select value={selectedGame} onChange={e => setSelectedGame(e.target.value)}>
            <option value="prsi">Prší</option>
            <option value="poker">Poker</option>
          </select>
        </div>
        <div style={{ marginTop: 8 }}>
          Max hráčů:&nbsp;
          <input
            type="number"
            min={2}
            max={selectedGame === "poker" ? 6 : 4}
            value={maxPlayers}
            onChange={e => setMaxPlayers(+e.target.value)}
          />
        </div>
        <button style={{ marginTop: 8 }} onClick={createLobby}>➕ Vytvořit</button>

        <h3 style={{ marginTop: 24 }}>Připojit se k lobby</h3>
        <input placeholder="session id…" onChange={e => setSessionId(e.target.value)} />
        <button onClick={() => loadLobby(sessionId)}>Připojit</button>
      </div>
    );
  }

  if (sessionId && !gameState) {
    return (
      <div style={{ padding: "2rem" }}>
        <h1>Lobby {sessionId}</h1>
        <button onClick={() => loadLobby(sessionId)}>↻ Refresh</button>
        <div style={{ marginTop: 10 }}>
          <strong>Hráči:</strong>
          <ul>
            {(lobby?.players || []).map((p, i) => (
              <li key={i}>{p.name} {p.is_bot ? `(bot: ${p.strategy})` : ""}</li>
            ))}
          </ul>
          <div>Max: {lobby?.max}</div>
        </div>

        <div style={{ marginTop: 16 }}>
          <h3>Přidat hráče</h3>
          <input value={myName} onChange={e => setMyName(e.target.value)} />
          <button onClick={joinAsHuman}>Přidat</button>
        </div>

        <div style={{ marginTop: 16 }}>
          <h3>Přidat bota</h3>
          <input value={botName} onChange={e => setBotName(e.target.value)} />
          <select value={botStrategy} onChange={e => setBotStrategy(e.target.value)}>
            <option value="random">random</option>
            <option value="safe">safe</option>
            <option value="aggressive">aggressive</option>
            <option value="chaotic">chaotic</option>
          </select>
          <button onClick={addBot}>Přidat bota</button>
        </div>

        <div style={{ marginTop: 24 }}>
          <button onClick={startLobby}>▶️ Start hry</button>
        </div>
      </div>
    );
  }

  const isPoker = gameState?.game === "Poker";
  const players = Object.keys(gameState?.hands || {});
  const current = players[gameState?.current_player || 0] || "";
  const myHand = gameState?.hands?.[current] || [];

  const prettySuit = (s) => {
    switch (s) {
      case "♥": return "Srdce ♥";
      case "●": return "Kule ●";
      case "♣": return "Žaludy ♣";
      case "♦": return "Zelené ♦";
      default: return s || "";
    }
  };

  return (
    <div style={{ padding: "2rem" }}>
      <h1>{gameState.game} — lobby {sessionId}</h1>
      <div><strong>Na tahu:</strong> {current}</div>

      {!isPoker && (
        <>
          <h3>Tvá ruka</h3>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            {myHand.map((c, i) => (
              <CardFactory key={i} gameType="Prší" card={c} onClick={() => playCard(c)} />
            ))}
          </div>
          <button style={{ marginTop: 10 }} disabled={loading} onClick={drawCard}>🃏 Lízni kartu</button>

          {chooseSuit && (
            <div style={{ marginTop: 12 }}>
              <h4>Vyber barvu:</h4>
              <button onClick={() => chooseColor("♥")}>♥ Srdce</button>
              <button onClick={() => chooseColor("●")}>● Kule</button>
              <button onClick={() => chooseColor("♣")}>♣ Žaludy</button>
              <button onClick={() => chooseColor("♦")}>♦ Zelené</button>
            </div>
          )}

          <h3 style={{ marginTop: 16 }}>Karta na stole</h3>
          {gameState.pile?.length > 0 &&
            <CardFactory gameType="Prší" card={gameState.pile.at(-1)} />
          }

          <div style={{ marginTop: 8 }}>Balíček: {gameState.deck_count}</div>
          {gameState.active_suit && <div>Aktivní barva: {prettySuit(gameState.active_suit)}</div>}
          {gameState.message && <div style={{ color: "orange" }}>{gameState.message}</div>}
        </>
      )}

      {isPoker && (
        <>
          <div style={{ marginTop: 8 }}>
            <strong>Kolo:</strong> {gameState.round}
          </div>

          <h3>Moje karty (na tahu hráč)</h3>
          <div style={{ display: "flex", gap: 8 }}>
            {myHand.map((c, i) => <CardFactory key={i} gameType="Poker" card={c} />)}
          </div>

          <h3 style={{ marginTop: 12 }}>Community</h3>
          <div style={{ display: "flex", gap: 8 }}>
            {(gameState.community || []).map((c, i) =>
              <CardFactory key={i} gameType="Poker" card={c} />)}
          </div>

          <div style={{ marginTop: 12 }}>
            {!gameState.winners ? (
              <>
                <button onClick={pokerNext}>Pokračovat</button>
                <button style={{ marginLeft: 8 }} onClick={pokerFold}>🫳 Fold</button>
              </>
            ) : (
              <>
                <h2>Vítěz: {gameState.winners.join(", ")}</h2>
              </>
            )}
          </div>
        </>
      )}
    </div>
  );
}
