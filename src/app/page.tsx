"use client";

import LineChart from "@/charts/LineChart";
import BarChart from "@/charts/BarChart";
import PieChart from "@/charts/PieChart";
import AiChart from "@/components/AiChart";
import { generateMockData , generatePieMockData } from "@/charts/mockData";
import type { AiChartResult } from "@/charts/types";

const mockData = generateMockData();
const pieData = generatePieMockData();

const aiResult: AiChartResult = {
  title: "Population des plus grands pays",
  description: "Population totale par pays, source World Bank.",
  metric: "Population",
  chart_type: "bar",
  estimated: false,
  sources: ["https://api.worldbank.org/v2/country/all/indicator/SP.POP.TOTL"],
  data: [
    { category: "Chine", value: 1410000000 },
    { category: "Inde", value: 1430000000 },
    { category: "USA", value: 335000000 },
    { category: "Indonésie", value: 277000000 },
    { category: "Pakistan", value: 241000000 },
    { category: "Nigéria", value: 223000000 },
  ],
};

const aiPieResult: AiChartResult = {
  title: "Utilisateurs par réseau social",
  metric: "MAU",
  chart_type: "pie",
  estimated: false,
  sources: ["https://www.wikipedia.org"],
  data: [
    { category: "Facebook", value: 3000000000 },
    { category: "YouTube", value: 2500000000 },
    { category: "WhatsApp", value: 2000000000 },
    { category: "Instagram", value: 2000000000 },
    { category: "TikTok", value: 1500000000 },
  ],
};

export default function Home() {
  return (
    <div className="space-y-8 p-6">
      <LineChart xTitle="Mois" yTitle="Valeur" data={mockData} />
      <BarChart xTitle="Mois" yTitle="Valeur" data={mockData} />
      <PieChart title="Répartition par continent" data={pieData} />
      <AiChart result={aiResult} />
      <AiChart result={aiPieResult} />      
    </div>
  );
}
