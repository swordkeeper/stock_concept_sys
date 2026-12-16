import { StockCard } from "../components/StockCard";
import { useQuotes } from "../hooks/useQuotes";

export function Dashboard() {
  const { quotes, loading, error } = useQuotes();

  if (loading) return <p className="status">加载行情中...</p>;
  if (error) return <p className="status status--error">{error}</p>;

  return (
    <section>
      <h2 className="section-title">自选行情</h2>
      <div className="stock-grid">
        {quotes.map((quote) => (
          <StockCard key={quote.symbol} quote={quote} />
        ))}
      </div>
    </section>
  );
}
