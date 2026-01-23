export default function LobbyCreate({
    selectedGame,
    setSelectedGame,
    maxPlayers,
    setMaxPlayers,
    createLobby,
}) {
    return (
        <div style={{ padding: "2rem" }}>
            <h1>Karetní Engine</h1>

            <h3>Vytvořit lobby</h3>
            <div>
                Hra:&nbsp;
                <select value={selectedGame} onChange={(e) => setSelectedGame(e.target.value)}>
                    <option value="prsi">Prší</option>
                    <option value="poker">Poker (Texas Hold'em)</option>
                    <option value="zoliky">Žolíky (Rummy)</option>
                    <option value="war">Válka (War)</option>
                    <option value="blackjack">Blackjack</option>
                </select>
            </div>

            <div style={{ marginTop: 8 }}>
                Max hráčů:&nbsp;
                <input
                    type="number"
                    min={2}
                    max={selectedGame === "poker" ? 6 : 4}
                    value={maxPlayers}
                    onChange={(e) => setMaxPlayers(+e.target.value)}
                />
            </div>

            <button style={{ marginTop: 8 }} onClick={createLobby}>➕ Vytvořit</button>


        </div>
    );
}