import { request } from "./client";
import type { ConceptSourcesResponse } from "../types/concept";

export function fetchConceptSources(): Promise<ConceptSourcesResponse> {
  return request<ConceptSourcesResponse>("/concepts/sources");
}
