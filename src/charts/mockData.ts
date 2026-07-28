import type { ChartTriple } from "./types";

// mock Data pour test de graph ( bargrach et linegraph )

export function generateMockData(): ChartTriple[][] {
  const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

  const series = [
    months.map((m, i) => ["Algérie", i + 1, Math.floor(Math.random() * 300 + 200)] as ChartTriple),
    months.map((m, i) => ["France", i + 1, Math.floor(Math.random() * 150 + 50)] as ChartTriple),
    months.map((m, i) => ["Canada", i + 1, Math.floor(Math.random() * 200 + 10)] as ChartTriple),
    months.map((m, i) => ["USA", i + 1, Math.floor(Math.random() * 270 + 87)] as ChartTriple),


  ];

  console.log(series)

  return series;
}

// mockData pour test PieChart 

export function generatePieMockData(): [string, number][] {
  return [
    ["Afrique", 35],
    ["Europe", 28],
    ["Asie", 20],
    ["Amérique", 12],
    ["Océanie", 5],
  ];
}