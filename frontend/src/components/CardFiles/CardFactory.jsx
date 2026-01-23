// src/components/CardFiles/CardFactory.jsx
import CardPrsi from "./CardPrsi";
import CardPoker from "./CardPoker";

function CardFactory({ card, onClick, gameType }) {
  if (gameType === "Prší") return <CardPrsi card={card} onClick={onClick} />;
  if (gameType === "Poker") return <CardPoker card={card} onClick={onClick} />;
  if (gameType === "Žolíky") return <CardPoker card={card} onClick={onClick} />;
  return null;
}

export default CardFactory;
