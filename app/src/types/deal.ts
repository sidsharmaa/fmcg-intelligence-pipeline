import type { CredibilityLabel } from "./api";

export interface Deal {
  id: string;
  headline: string;
  summary: string;
  companies: string[];
  dealType: string;
  dealValue: string;
  publisher: string;
  sourceDomain: string;
  publicationDate: string;
  credibilityTier: number;
  credibilityLabel: CredibilityLabel;
  originalUrl: string;
  relevanceReason: string;
  extractedAt: string;
}

export interface DealsResponse {
  deals: Deal[];
  summary: {
    totalDeals: number;
    averageCredibility: number;
    topPublisher: string;
    pipelineDate: string;
  };
  pagination: {
    page: number;
    pageSize: number;
    total: number;
  };
}
