export interface ConceptItem {
  code: string;
  name: string;
}

export interface ConceptSourceGroup {
  source: string;
  source_name: string;
  count: number;
  concepts: ConceptItem[];
}

export interface ConceptSourcesResponse {
  sources: ConceptSourceGroup[];
}

export interface ConceptEndpoint {
  source: string;
  code: string;
}

export interface ConceptLink {
  id: string;
  from: ConceptEndpoint;
  to: ConceptEndpoint;
}
