"use client";

import LineChart from "@/charts/LineChart";
import BarChart from "@/charts/BarChart";
import PieChart from "@/charts/PieChart";
import { generateMockData , generatePieMockData } from "@/charts/mockData";

const mockData = generateMockData();
const pieData = generatePieMockData();

export default function Home() {
  return (
    <div className="space-y-8 p-6">
      <LineChart xTitle="Mois" yTitle="Valeur" data={mockData} />
      <BarChart xTitle="Mois" yTitle="Valeur" data={mockData} />
      <PieChart title="Répartition par continent" data={pieData} />      
    </div>
  );
}
