import "./lobby.css";

const BOT_STRATEGIES = [
    { value: "random", label: "Random" },
    { value: "safe", label: "Safe" },
    { value: "aggressive", label: "Aggressive" },
    { value: "chaotic", label: "Chaotic" },
];

export default function LobbyPage({
    lobby,
    myName,
    setMyName,
    joinAsHuman,

    addBot,
    removeBot,
    updateBotStrategy,

    onStart,
    onBack,
}) {
    if (!lobby) return null;

    const players = lobby.players || [];
    const maxPlayers = lobby.max || 0;

    return (
        <div className="lobby">
            {/* Zpět */}
            <button className="lobby-back" onClick={onBack}>
                ← Zpět na výběr her
            </button>

            {/* Titulek */}
            <h1 className="lobby-title">
                {lobby.display_name} — Lobby
            </h1>
            <p className="lobby-subtitle">Připravte se na hru</p>

            <div className="lobby-content">
                <div className="lobby-card">

                    {/* Header */}
                    <div className="lobby-card-header">
                        <h2>
                            Hráči ({players.length}/{maxPlayers})
                        </h2>

                        <div className="lobby-actions">
                            <div className="add-human-inline">
                                <input
                                    value={myName}
                                    onChange={e => setMyName(e.target.value)}
                                    placeholder="Jméno hráče"
                                />
                                <button
                                    className="btn secondary"
                                    onClick={joinAsHuman}
                                >
                                    Přidat hráče
                                </button>
                            </div>

                            <button
                                className="btn secondary"
                                onClick={() => addBot("random")}
                            >
                                Přidat bota
                            </button>
                        </div>
                    </div>

                    {/* Seznam hráčů */}
                    <div className="players">
                        {players.map(p => (
                            <div
                                key={p.name}
                                className={`player ${!p.is_bot ? "player-you" : ""}`}
                            >
                                <span className="player-name">
                                    {p.name}
                                </span>

                                {p.is_bot ? (
                                    <div className="bot-controls">
                                        <select
                                            value={p.bot_strategy || "random"}
                                            onChange={e =>
                                                updateBotStrategy(
                                                    p.name,
                                                    e.target.value
                                                )
                                            }
                                        >
                                            {BOT_STRATEGIES.map(s => (
                                                <option key={s.value} value={s.value}>
                                                    {s.label}
                                                </option>
                                            ))}
                                        </select>

                                        <span
                                            className="bot-remove"
                                            onClick={() => removeBot(p.name)}
                                            title="Odebrat bota"
                                        >
                                            ✕
                                        </span>
                                    </div>
                                ) : (
                                    <span className="ready">
                                        ✔ Připraven
                                    </span>
                                )}
                            </div>
                        ))}

                        {players.length < maxPlayers && (
                            <div className="player empty">
                                Volné místo
                            </div>
                        )}
                    </div>

                    {/* Start hry */}
                    <div className="lobby-start">
                        <button
                            className="btn primary"
                            disabled={players.length < 2}
                            onClick={onStart}
                        >
                            ▶ Začít hru
                        </button>

                        {players.length < 2 && (
                            <div className="lobby-warning">
                                Minimum 2 hráči potřební
                            </div>
                        )}
                    </div>

                </div>
            </div>
        </div>
    );
}
