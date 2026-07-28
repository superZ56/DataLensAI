export type ChartTriple = [string, number, number];

export interface ChartInput {
  xTitle: string;
  yTitle: string;
  data: ChartTriple[][];
}

export interface PieChartProps {
  title?: string;
  data: [string, number][];
}