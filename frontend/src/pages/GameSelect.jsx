import GameCard from "../components/GameCard";
import "./gameselect.css";

export default function GameSelect({ onPick, onBack }) {
    return (
        <div className="game-select">
            <button className="back-btn" onClick={onBack}>
                ← Zpět
            </button>
            <h1 className="game-select-title">Vyberte hru</h1>
            <p className="game-select-subtitle">
                Jakou hru si dnes zahrajete?
            </p>

            <div className="game-select-grid">
                <GameCard
                    title="Poker"
                    desc="Classic Texas Hold'em poker game"
                    players="2–8 hráčů"
                    onSelect={() => onPick("poker")}
                />

                <GameCard
                    title="Blackjack"
                    desc="Beat the dealer to 21"
                    players="1–7 hráčů"
                    onSelect={() => onPick("blackjack")}
                />

                <GameCard
                    title="Prší"
                    desc="UNO styl"
                    players="2–10 hráčů"
                    onSelect={() => onPick("prsi")}
                />

                <GameCard
                    title="Valka"
                    desc="Create your own card game"
                    players="Unlimited"
                    onSelect={() => onPick("war")}
                />
                <GameCard
                    title="Žolíky"
                    desc="Create your own card game"
                    players="Unlimited"
                    onSelect={() => onPick("zoliky")}
                />
            </div>
        </div>
    );
}
