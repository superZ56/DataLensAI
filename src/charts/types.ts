export type ChartTriple = [string, string | number, number];

export interface ChartInput {
  xTitle: string;
  yTitle: string;
  data: ChartTriple[][];
}

export interface PieChartProps {
  title?: string;
  data: [string, number][];
}

export type AiChartType = "line" | "bar" | "horizontal_bar" | "pie";

export interface AiDataItem {
  category: string;
  value?: number;
  unite?: string;
  unit?: string;
  // Series temporelles API : chaque pays devient une colonne numerique
  [pays: string]: string | number | undefined;
}

export interface AiChartResult {
  title: string;
  description?: string;
  metric?: string;
  chart_type?: AiChartType;
  sources?: string[];
  estimated?: boolean;
  warning?: string;
  rapport_sources?: {
    score_global?: number;
    sources_valides?: number;
    sources_rejetees?: number;
  };
  data: AiDataItem[];
}