export type Metadata = {
  abstract: string;
  keywords: string[];
  category: string | null;
};

export type ResourceType = 'dataset' | 'document' | 'raster';

export type Dataset = {
  id: number;
  title: string;
  resource_type: ResourceType;
  subtype: string | null;
  metadata: Metadata;
  version: string;
  actions?: Record<string, boolean>;
};

export type CatalogPage = {
  count: number;
  next_page: number | null;
  results: Dataset[];
};

export type Identity = {
  id: number;
  username: string;
  roles: string[];
};

export type Proposal = {
  id: string;
  dataset_id: number;
  resource_type: ResourceType;
  dataset_title: string;
  original: Metadata;
  changes: Partial<Metadata>;
  source_version: string;
  decision: 'pending' | 'approved' | 'rejected';
  publication: '' | 'queued' | 'applying' | 'published' | 'failed' | 'uncertain' | 'conflict';
  comment: string;
  created_at: string;
  reviewed_at: string | null;
};

export type ProposalPage = {
  count: number;
  next: string | null;
  previous: string | null;
  results: Proposal[];
};

export type Suggestion = Metadata & { quality_score: number | null };
export type TokenPair = { access: string; refresh: string };
