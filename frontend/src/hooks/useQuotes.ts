import { useEffect, useState } from "react";

import { fetchQuotes } from "../api/stocks";
import type { StockQuote } from "../types/stock";

export function useQuotes() {
  const [quotes, setQuotes] = useState<StockQuote[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchQuotes()
      .then(setQuotes)
      .catch((err: unknown) => setError(err instanceof Error ? err.message : "加载失败"))
      .finally(() => setLoading(false));
  }, []);

  return { quotes, loading, error };
}
