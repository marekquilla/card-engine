import PokerGame from "../games/PokerGame";
import BlackjackGame from "../games/BlackjackGame";
import PrsiGame from "../games/PrsiGame";
import WarGame from "../games/WarGame";
import ZolikyGame from "../games/ZolikyGame";

import PlayerSwitcher from "../components/PlayerSwitcher";

export default function GamePage(props) {
    const {
        gameState,
        currentPlayerName,
        viewPlayerName,
        isViewPlayersTurn,
        nextViewer,
        prevViewer,
        isWar,
        isBlackjack,
        isPoker,
        isPrsi,
        isZoliky,
        players,
        viewHand,
        pokerStacks,
        pokerBets,
        pokerPhase,
        pokerPot,
        toCall,
        playCard,
        drawCard,
        chooseSuit,
        chooseColor,
        prettySuit,
        loading,
        pokerCheck,
        pokerCall,
        pokerRaise,
        pokerFold,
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
        sessionId,
        apiCall,
        setGameState,
    } = props;

    if (!gameState) {
        return <div style={{ padding: "2rem" }}>Načítání hry…</div>;
    }

    return (
        <div style={{ padding: "2rem" }}>
            <h1>{gameState.display_name || `${gameState.game} — Lobby`}</h1>

            <div style={{ display: "flex", gap: 16, alignItems: "center", flexWrap: "wrap" }}>
                <div><strong>Na tahu:</strong> {currentPlayerName}</div>

                <PlayerSwitcher
                    viewPlayerName={viewPlayerName}
                    isViewPlayersTurn={isViewPlayersTurn}
                    onPrev={prevViewer}
                    onNext={nextViewer}
                    showTurnInfo={!isWar && !isBlackjack}
                />

                {gameState.finished && (
                    <div style={{ color: "green", fontWeight: 700 }}>
                        Konec hry {gameState.winner ? `— vítěz: ${gameState.winner}` : ""}
                        {gameState.winners ? ` — vítěz: ${gameState.winners.join(", ")}` : ""}
                    </div>
                )}
            </div>

            {gameState.message && <div style={{ marginTop: 10, color: "orange" }}>{gameState.message}</div>}

            {/* PRŠÍ */}
            {isPrsi && (
                <PrsiGame
                    gameState={gameState}
                    viewPlayerName={viewPlayerName}
                    viewHand={viewHand}
                    isViewPlayersTurn={isViewPlayersTurn}
                    playCard={playCard}
                    drawCard={drawCard}
                    chooseSuit={chooseSuit}
                    chooseColor={chooseColor}
                    prettySuit={prettySuit}
                    loading={loading}
                />
            )}

            {/* POKER */}
            {isPoker && (
                <PokerGame
                    gameState={gameState}
                    players={players}
                    currentPlayerName={currentPlayerName}
                    viewPlayerName={viewPlayerName}
                    viewHand={viewHand}
                    isViewPlayersTurn={isViewPlayersTurn}
                    pokerStacks={pokerStacks}
                    pokerBets={pokerBets}
                    pokerPhase={pokerPhase}
                    pokerPot={pokerPot}
                    toCall={toCall}
                    pokerCheck={pokerCheck}
                    pokerCall={pokerCall}
                    pokerRaise={pokerRaise}
                    pokerFold={pokerFold}
                />
            )}

            {/* ŽOLÍKY (RUMMY) */}
            {isZoliky && (
                <ZolikyGame
                    gameState={gameState}
                    viewPlayerName={viewPlayerName}
                    viewHand={viewHand}
                    isViewPlayersTurn={isViewPlayersTurn}
                    zolikyPhase={zolikyPhase}
                    zolikyOpened={zolikyOpened}
                    openPts={openPts}
                    openReq={openReq}
                    selectedCards={selectedCards}
                    setSelectedCards={setSelectedCards}
                    toggleSelect={toggleSelect}
                    rummyDraw={rummyDraw}
                    rummyMeld={rummyMeld}
                    rummyDiscard={rummyDiscard}
                    rummyAdd={rummyAdd}
                    rummyCancelOpen={rummyCancelOpen}
                />
            )}

            {/* WAR */}
            {isWar && (
                <WarGame
                    gameState={gameState}
                    sessionId={sessionId}
                    apiCall={apiCall}
                    setGameState={setGameState}
                    viewPlayerName={viewPlayerName}
                />
            )}

            {/* BLACKJACK */}
            {isBlackjack && (
                <BlackjackGame
                    gameState={gameState}
                    currentPlayerName={currentPlayerName}
                    sessionId={sessionId}
                    apiCall={apiCall}
                    setGameState={setGameState}
                />
            )}
        </div>
    );
}