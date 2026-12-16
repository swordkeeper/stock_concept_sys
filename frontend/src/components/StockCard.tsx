import type { StockQuote } from "../types/stock";

export function StockCard({ quote }: { quote: StockQuote }) {
  const up = quote.change >= 0;
  return (
    <article className="stock-card">
      <div className="stock-card__head">
        <span className="stock-card__symbol">{quote.symbol}</span>
        <span className="stock-card__name">{quote.name}</span>
      </div>
      <div className={`stock-card__price ${up ? "is-up" : "is-down"}`}>
        {quote.price.toFixed(2)}
      </div>
      <div className={`stock-card__change ${up ? "is-up" : "is-down"}`}>
        {up ? "+" : ""}
        {quote.change.toFixed(2)} ({up ? "+" : ""}
        {quote.change_percent.toFixed(2)}%)
      </div>
      <div className="stock-card__meta">成交量 {quote.volume.toLocaleString()}</div>
    </article>
  );
}
