export interface SettingsConfig {
  days: number;
  topN: number;
  skipNewsApi: boolean;
  mockLlm: boolean;
  llmModel: string;
  similarityThreshold: number;
  outputDir: string;
  newsletterDir: string;
  applicationVersion: string;
  supportedModels: string[];
  defaults: {
    days: number;
    topN: number;
    llmModel: string;
    similarityThreshold: number;
  };
  validation: {
    daysMin: number;
    daysMax: number;
    topNMin: number;
    topNMax: number;
    similarityMin: number;
    similarityMax: number;
  };
}

export type SettingsUpdate = Partial<
  Pick<
    SettingsConfig,
    | "days"
    | "topN"
    | "skipNewsApi"
    | "mockLlm"
    | "llmModel"
    | "similarityThreshold"
    | "outputDir"
    | "newsletterDir"
  >
>;
