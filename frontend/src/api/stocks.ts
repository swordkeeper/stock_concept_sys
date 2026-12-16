import { request } from "./client";
import type { StockQuote } from "../types/stock";

export function fetchQuotes(): Promise<StockQuote[]> {
  return request<StockQuote[]>("/stocks/quotes");
}
