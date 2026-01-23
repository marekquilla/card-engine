import "./gamecard.css";

export default function GameCard({ title, desc, players, onSelect }) {
    return (
        <div className="game-card">
            <h3>{title}</h3>
            <p>{desc}</p>
            <small>{players}</small>
            <button onClick={onSelect}>▶ Vybrat</button>
        </div>
    );
}
