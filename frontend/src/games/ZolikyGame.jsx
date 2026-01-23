import CardFactory from "../components/CardFiles/CardFactory";
import CardPoker from "../components/CardFiles/CardPoker";

export default function ZolikyGame({
    gameState,

    viewPlayerName,
    viewHand,
    isViewPlayersTurn,

    zolikyPhase,
    zolikyOpened,
    openPts,
    openReq,

    selectedCards,
    setSelectedCards,
    toggleSelect,

    rummyDraw,
    rummyMeld,
    rummyDiscard,
    rummyAdd,
    rummyCancelOpen,
}) {
    return (
        <>
            <div style={{ marginTop: 10 }}>
                <strong>Fáze:</strong> {zolikyPhase} &nbsp;|&nbsp;
                <strong>Otevřeno:</strong> {zolikyOpened ? "ano" : `ne (${openPts}/${openReq})`}
            </div>

            <div style={{ marginTop: 10, display: "flex", gap: 18, alignItems: "center", flexWrap: "wrap" }}>
                <div>
                    <strong>Balíček:</strong> {gameState.deck_count} &nbsp;|&nbsp;
                    <strong>Odkládací:</strong> {gameState.discard_count}
                </div>
                <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                    <strong>Vrchní odhoz:</strong>
                    {gameState.discard_top ? <CardPoker card={gameState.discard_top} /> : <span>—</span>}
                </div>
            </div>

            <h3 style={{ marginTop: 16 }}>Ruka hráče: {viewPlayerName}</h3>
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                {viewHand.map((c, i) => {
                    const isSelected = selectedCards.includes(c);
                    return (
                        <div key={i} style={{ outline: isSelected ? "3px solid #4caf50" : "none", borderRadius: 10 }}>
                            <CardFactory
                                gameType="Žolíky"
                                card={c}
                                onClick={() => (isViewPlayersTurn ? toggleSelect(c) : null)}
                            />
                        </div>
                    );
                })}
            </div>

            {isViewPlayersTurn && (
                <div style={{ marginTop: 12, display: "flex", gap: 8, flexWrap: "wrap" }}>
                    {zolikyPhase === "draw" ? (
                        <>
                            <button onClick={() => rummyDraw("deck")}>Lízni z balíčku</button>
                            <button onClick={() => rummyDraw("discard")} disabled={!gameState.discard_top}>Lízni z odkládacího</button>
                        </>
                    ) : (
                        <>
                            <button onClick={rummyMeld} disabled={selectedCards.length < 3}>Vyložit kupu</button>
                            <button onClick={rummyDiscard} disabled={selectedCards.length !== 1}>Odhodit (konec tahu)</button>
                            <button onClick={() => setSelectedCards([])} disabled={!selectedCards.length}>Zrušit výběr</button>
                            {!zolikyOpened && openPts > 0 && (
                                <button onClick={rummyCancelOpen}>Zrušit otevření</button>
                            )}
                        </>
                    )}
                </div>
            )}

            <h3 style={{ marginTop: 18 }}>Kupičky na stole</h3>
            {(gameState.melds || []).length === 0 && <div>— zatím nic —</div>}
            <div style={{ display: "flex", gap: 18, flexWrap: "wrap" }}>
                {(gameState.melds || []).map((meld, idx) => (
                    <div key={idx} style={{ padding: 10, border: "1px solid rgba(255,255,255,0.2)", borderRadius: 10 }}>
                        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                            {meld.map((c, i) => <CardFactory key={i} gameType="Žolíky" card={c} />)}
                        </div>
                        {isViewPlayersTurn && zolikyPhase === "play" && (
                            <button style={{ marginTop: 8 }} onClick={() => rummyAdd(idx)} disabled={selectedCards.length !== 1}>
                                Přidat sem
                            </button>
                        )}
                    </div>
                ))}
            </div>

            {gameState.pending_melds?.[viewPlayerName]?.length > 0 && (
                <>
                    <h3 style={{ marginTop: 18 }}>Rozvyložené (čeká na otevření)</h3>
                    <div style={{ display: "flex", gap: 18, flexWrap: "wrap" }}>
                        {gameState.pending_melds[viewPlayerName].map((meld, idx) => (
                            <div key={idx} style={{ padding: 10, border: "1px dashed rgba(255,255,255,0.35)", borderRadius: 10 }}>
                                <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                                    {meld.map((c, i) => <CardFactory key={i} gameType="Žolíky" card={c} />)}
                                </div>
                            </div>
                        ))}
                    </div>
                </>
            )}
        </>
    );
}