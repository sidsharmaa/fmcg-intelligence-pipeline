import type { AnalyticsSummary } from "@/types/analytics";
import type { Deal } from "@/types/deal";
import type {
  DashboardData,
  DownloadsData,
  ExecutionStatusData,
  HealthData,
  LogsData,
  NewsletterMetadata,
} from "@/types/dashboard";
import type { PipelineStageData, PipelineSummary } from "@/types/pipeline";
import type { SettingsConfig } from "@/types/settings";
import type { DealsResponse } from "@/types/deal";

export const mockDeals: Deal[] = [
  {
    id: "c000e9cd96fb2b38",
    headline: "Royal A-ware takes stake in cheese producer Amalthea",
    summary:
      "Royal A-ware, the Dutch dairy group, agreed to acquire a 35% stake in goat cheese producer Amalthea, expanding its specialty dairy footprint.",
    companies: [],
    dealType: "stake",
    dealValue: "undisclosed",
    publisher: "Just Food",
    sourceDomain: "just-food.com",
    publicationDate: "2026-07-15",
    credibilityTier: 2,
    credibilityLabel: "tier2",
    originalUrl: "https://www.just-food.com/news/royal-a-ware-stake-amalthea/",
    relevanceReason:
      "The article discusses Royal A-ware's agreement to acquire a 35% stake in Amalthea.",
    extractedAt: "2026-07-17T12:21:45.798347Z",
  },
  {
    id: "81656e4f41f5d965",
    headline: "FlavorSum strengthens footprint with S&S Flavors deal",
    summary:
      "FlavorSum acquired S&S Flavors, following its earlier purchase of Beverage Flavors International, consolidating flavor capabilities.",
    companies: [],
    dealType: "acquisition",
    dealValue: "undisclosed",
    publisher: "Food Business News M&A",
    sourceDomain: "foodbusinessnews.net",
    publicationDate: "2026-07-14",
    credibilityTier: 2,
    credibilityLabel: "tier2",
    originalUrl:
      "https://www.foodbusinessnews.net/articles/30657-flavorsum-strengthens-footprint-with-s-and-s-flavors-deal",
    relevanceReason: "The article covers an announced FMCG acquisition of a flavor house.",
    extractedAt: "2026-07-17T12:21:45.798347Z",
  },
  {
    id: "e40d91657e232d52",
    headline: "Land O’Lakes invests in dairy-ingredients production",
    summary:
      "US dairy major Land O’Lakes plans an investment in a California site to expand dairy-ingredients production for protein demand.",
    companies: [],
    dealType: "invests in",
    dealValue: "undisclosed",
    publisher: "Just Food",
    sourceDomain: "just-food.com",
    publicationDate: "2026-07-15",
    credibilityTier: 2,
    credibilityLabel: "tier2",
    originalUrl:
      "https://www.just-food.com/news/land-olakes-invests-in-dairy-ingredients-production/",
    relevanceReason: "The article describes an announced dairy investment.",
    extractedAt: "2026-07-17T12:21:45.798347Z",
  },
];

export const mockPipelineSummary: PipelineSummary = {
  pipelineName: "FMCG Deal Intelligence",
  executionId: "exec-mock-001",
  runtimeSeconds: 187,
  currentStage: null,
  currentStatus: "Completed",
  stages: [
    {
      name: "raw",
      order: 1,
      label: "Raw Articles",
      inputCount: 0,
      outputCount: 77,
      acceptanceRate: 100,
      executionTimeSeconds: 95,
      status: "Completed",
    },
    {
      name: "cleaned",
      order: 2,
      label: "Cleaned Articles",
      inputCount: 77,
      outputCount: 70,
      acceptanceRate: 90.9,
      executionTimeSeconds: 3,
      status: "Completed",
    },
    {
      name: "keyword",
      order: 3,
      label: "Keyword Filter",
      inputCount: 70,
      outputCount: 12,
      acceptanceRate: 17.1,
      executionTimeSeconds: 1,
      status: "Completed",
    },
    {
      name: "llm",
      order: 4,
      label: "LLM Review",
      inputCount: 12,
      outputCount: 3,
      acceptanceRate: 25,
      executionTimeSeconds: 48,
      status: "Completed",
    },
    {
      name: "scored",
      order: 5,
      label: "Scored Deals",
      inputCount: 3,
      outputCount: 3,
      acceptanceRate: 100,
      executionTimeSeconds: 1,
      status: "Completed",
    },
    {
      name: "newsletter",
      order: 6,
      label: "Newsletter",
      inputCount: 3,
      outputCount: 3,
      acceptanceRate: 100,
      executionTimeSeconds: 39,
      status: "Completed",
    },
  ],
  totalArticles: 77,
  finalDeals: 3,
  acceptanceRate: 3.9,
  version: "0.1.0",
  startedAt: "2026-07-17T12:18:00Z",
  completedAt: "2026-07-17T12:21:07Z",
};

export const mockAnalytics: AnalyticsSummary = {
  publisherDistribution: [
    { label: "Livemint", value: 20 },
    { label: "Just Food", value: 8 },
    { label: "Food Business News", value: 12 },
    { label: "FoodNavigator", value: 6 },
    { label: "ET Manufacturing", value: 10 },
  ],
  dealTypeDistribution: [
    { label: "stake", value: 1 },
    { label: "acquisition", value: 1 },
    { label: "invests in", value: 1 },
  ],
  credibilityDistribution: [
    { label: "tier1", value: 0 },
    { label: "tier2", value: 3 },
    { label: "tier3", value: 0 },
  ],
  pipelineFunnel: [
    { stage: "Raw", count: 77 },
    { stage: "Cleaned", count: 70 },
    { stage: "Keyword", count: 12 },
    { stage: "LLM", count: 3 },
    { stage: "Scored", count: 3 },
    { stage: "Newsletter", count: 3 },
  ],
  executionMetrics: {
    runtimeSeconds: 187,
    articlesProcessed: 77,
    dealsAccepted: 3,
    acceptanceRate: 3.9,
  },
  timeline: [
    { date: "2026-07-13", count: 8 },
    { date: "2026-07-14", count: 14 },
    { date: "2026-07-15", count: 22 },
    { date: "2026-07-16", count: 18 },
    { date: "2026-07-17", count: 15 },
  ],
};

export const mockNewsletter: NewsletterMetadata = {
  title: "FMCG Deals Intelligence",
  generationTime: "2026-07-17T12:21:07Z",
  dealCount: 3,
  availableFormats: ["docx", "xlsx", "pptx", "csv"],
  fileAvailability: {
    docx: true,
    xlsx: true,
    pptx: true,
    csv: true,
  },
  generationStatus: "available",
};

export const mockDashboard: DashboardData = {
  pipelineStatus: "Completed",
  executionTimestamp: "2026-07-17T12:21:07Z",
  pipelineRuntimeSeconds: 187,
  kpis: {
    rawArticles: 77,
    cleanedArticles: 70,
    stepAPassed: 12,
    llmPassed: 3,
    finalDeals: 3,
    pipelineRuntimeSeconds: 187,
  },
  recentDeals: mockDeals,
  analyticsSnapshot: mockAnalytics,
  newsletter: mockNewsletter,
  pipelineSummary: mockPipelineSummary,
};

export const mockHealth: HealthData = {
  backendStatus: "online",
  applicationVersion: "0.1.0",
  backendVersion: "0.1.0",
  pipelineStatus: "Completed",
  uptimeSeconds: 3600,
};

export const mockSettings: SettingsConfig = {
  days: 7,
  topN: 10,
  skipNewsApi: false,
  mockLlm: false,
  llmModel: "gpt-4o-mini",
  similarityThreshold: 0.85,
  outputDir: "./data",
  newsletterDir: "./newsletter",
  applicationVersion: "0.1.0",
  supportedModels: ["gpt-4o-mini", "gpt-4o"],
  defaults: {
    days: 7,
    topN: 10,
    llmModel: "gpt-4o-mini",
    similarityThreshold: 0.85,
  },
  validation: {
    daysMin: 1,
    daysMax: 30,
    topNMin: 1,
    topNMax: 50,
    similarityMin: 0,
    similarityMax: 1,
  },
};

export const mockDealsResponse: DealsResponse = {
  deals: mockDeals,
  summary: {
    totalDeals: 3,
    averageCredibility: 2,
    topPublisher: "Just Food",
    pipelineDate: "2026-07-17",
  },
  pagination: {
    page: 1,
    pageSize: 20,
    total: 3,
  },
};

export const mockDownloads: DownloadsData = {
  files: [
    {
      format: "docx",
      filename: "fmcg_deals_newsletter.docx",
      available: true,
      sizeBytes: 42000,
      generatedAt: "2026-07-17T12:21:07Z",
    },
    {
      format: "xlsx",
      filename: "fmcg_deals_newsletter.xlsx",
      available: true,
      sizeBytes: 18000,
      generatedAt: "2026-07-17T12:21:07Z",
    },
    {
      format: "pptx",
      filename: "fmcg_deals_newsletter.pptx",
      available: true,
      sizeBytes: 65000,
      generatedAt: "2026-07-17T12:21:07Z",
    },
    {
      format: "csv",
      filename: "scored_deals.csv",
      available: true,
      sizeBytes: 4200,
      generatedAt: "2026-07-17T12:21:07Z",
    },
  ],
  generationStatus: "available",
};

export const mockExecutionStatus: ExecutionStatusData = {
  executionId: "exec-mock-001",
  currentStage: null,
  completedStages: ["raw", "cleaned", "keyword", "llm", "scored", "newsletter"],
  progressPercent: 100,
  estimatedRemainingSeconds: 0,
  status: "Completed",
  message: "Pipeline finished successfully.",
};

export const mockLogs: LogsData = {
  entries: [
    {
      timestamp: "12:18:00",
      severity: "INFO",
      message: "FMCG Deal Intelligence Pipeline started",
      stage: "raw",
    },
    {
      timestamp: "12:19:35",
      severity: "INFO",
      message: "Total raw articles fetched: 77",
      stage: "raw",
    },
    {
      timestamp: "12:19:38",
      severity: "INFO",
      message: "Cleaning complete: 70 cleaned articles",
      stage: "cleaned",
    },
    {
      timestamp: "12:19:39",
      severity: "INFO",
      message: "[STEP_A] 12/70 articles passed keyword check",
      stage: "keyword",
    },
    {
      timestamp: "12:20:27",
      severity: "INFO",
      message: "Articles passing full relevance filter: 3",
      stage: "llm",
    },
    {
      timestamp: "12:21:07",
      severity: "INFO",
      message: "Pipeline finished successfully.",
      stage: "newsletter",
    },
  ],
};

export function mockStageData(stage: string): PipelineStageData {
  const summary =
    mockPipelineSummary.stages.find((s) => s.name === stage) ??
    mockPipelineSummary.stages[0];

  return {
    stage: summary,
    records: mockDeals.map((deal) => ({
      id: deal.id,
      headline: deal.headline,
      publisher: deal.publisher,
      publishedDate: deal.publicationDate,
      status: "passed",
      reason: deal.relevanceReason,
      credibility: deal.credibilityLabel,
      url: deal.originalUrl,
      companies: deal.companies,
      summary: deal.summary,
    })),
    counts: {
      total: summary.inputCount || summary.outputCount,
      passed: summary.outputCount,
      rejected: Math.max(0, summary.inputCount - summary.outputCount),
    },
  };
}
