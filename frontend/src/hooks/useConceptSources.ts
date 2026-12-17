import { useEffect, useState } from "react";

import { fetchConceptSources } from "../api/concepts";
import type { ConceptSourceGroup } from "../types/concept";

export function useConceptSources() {
  const [sources, setSources] = useState<ConceptSourceGroup[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchConceptSources()
      .then((data) => setSources(data.sources))
      .catch((err: unknown) => setError(err instanceof Error ? err.message : "加载失败"))
      .finally(() => setLoading(false));
  }, []);

  return { sources, loading, error };
}
