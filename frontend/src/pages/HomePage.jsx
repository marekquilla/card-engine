import "./home.css";

export default function HomePage({ onStart }) {
    return (
        <div className="home">
            <div className="home-icons">♠ ♥ ♣ ♦</div>

            <h1 className="home-title">
                General Card<br />Game Model
            </h1>

            <button className="home-btn" onClick={onStart}>
                ▶ Hrát
            </button>
        </div>
    );
}
