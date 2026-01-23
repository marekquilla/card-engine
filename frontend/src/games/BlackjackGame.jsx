import CardPoker from "../components/CardFiles/CardPoker";

export default function BlackjackGame({
    gameState,
    currentPlayerName,
    sessionId,
    apiCall,
    setGameState,
}) {
    return (
        <>
            <h3>Blackjack</h3>

            {/* DEALER */}
            <h4>Dealer</h4>
            <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
                {gameState.hands.Dealer.map((c, i) => (
                    <CardPoker key={i} card={c} />
                ))}
                <strong>({gameState.values.Dealer})</strong>
            </div>

            {/* HRÁČI VEDLE SEBE */}
            <h4 style={{ marginTop: 16 }}>Hráči</h4>

            <div style={{ display: "flex", gap: 24, flexWrap: "wrap" }}>
                {gameState.players.map((p) => {
                    const isActive =
                        gameState.phase === "players" &&
                        p === currentPlayerName;

                    return (
                        <div
                            key={p}
                            style={{
                                padding: 12,
                                borderRadius: 10,
                                border: isActive
                                    ? "2px solid #4caf50"
                                    : "1px solid rgba(255,255,255,0.2)",
                                minWidth: 160,
                            }}
                        >
                            <div style={{ fontWeight: 700 }}>
                                {p} ({gameState.values[p]})
                            </div>

                            {/* KARTY HRÁČE */}
                            <div style={{ display: "flex", gap: 8, marginTop: 6 }}>
                                {gameState.hands[p].map((c, i) => (
                                    <CardPoker key={i} card={c} />
                                ))}
                            </div>

                            {/* OVLÁDÁNÍ JEN PRO AKTIVNÍHO HRÁČE */}
                            {isActive && (
                                <div style={{ marginTop: 10, display: "flex", gap: 8 }}>
                                    <button
                                        onClick={async () => {
                                            const r = await apiCall("/play", {
                                                session_id: sessionId,
                                                type: "blackjack_hit",
                                            });
                                            setGameState(r.state);
                                        }}
                                    >
                                        Hit
                                    </button>

                                    <button
                                        onClick={async () => {
                                            const r = await apiCall("/play", {
                                                session_id: sessionId,
                                                type: "blackjack_stand",
                                            });
                                            setGameState(r.state);
                                        }}
                                    >
                                        Stand
                                    </button>
                                </div>
                            )}
                        </div>
                    );
                })}
            </div>

            {/* VÝSLEDKY */}
            {gameState.finished && (
                <>
                    <h3 style={{ marginTop: 20 }}>Výsledky</h3>
                    {Object.entries(gameState.results).map(([p, r]) => (
                        <div key={p}>
                            {p}: {r}
                        </div>
                    ))}
                </>
            )}
        </>
    );
}
