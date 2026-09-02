// Types du contrat JSON envoye par le backend DataLensAI.
// Chaque valeur porte ses metadonnees de source et de confiance.

export type AiChartType =
  | "line"
  | "bar"
  | "horizontal_bar"
  | "stacked_bar"
  | "pie"
  | "scatter"
  | "heatmap"
  | "gauge"
  | "treemap"
  | "radar";

export interface DataPointSource {
  name: string;
  url: string;
  type: "api" | "website" | "estimation" | "web";
  official?: boolean;
  confidence?: number;
  retrieved_at?: string;
}

// Une valeur, avec sa provenance. `series` porte les series multiples
// (ex: un pays par annee devient category + colonnes numeriques).
export interface DataPoint {
  category: string;
  value?: number;
  unit?: string;
  estimated?: boolean;
  source?: DataPointSource;
  series?: Record<string, number>;
  [key: string]: string | number | boolean | DataPointSource | Record<string, number> | undefined;
}

export interface RapportSourcesDetail {
  url: string;
  nom: string;
  type: string;
  score: number;
}

export interface RapportSources {
  score_global?: number;
  sources_valides?: number;
  sources_rejetees?: number;
  details?: RapportSourcesDetail[];
}

// Contrat retro-compatible avec l'ancien AiChartResult :
// les champs `sources`, `estimated`, `warning`, `data` existent toujours.
export interface FinalResponse {
  title: string;
  description?: string;
  metric?: string;
  chart_type?: AiChartType;
  estimated?: boolean;
  warning?: string;
  sources?: string[];
  rapport_sources?: RapportSources;
  data: DataPoint[];
  analysis?: string;
  options?: Record<string, unknown>;
}
