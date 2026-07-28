"use client";

import { useEffect, useRef } from "react";
import * as echarts from "echarts";
import type { PieChartProps } from "./types"



export default function PieChart({ title, data }: PieChartProps) {
  const chartRef = useRef<HTMLDivElement>(null);
  const instanceRef = useRef<echarts.ECharts | null>(null);

  useEffect(() => {
    if (!chartRef.current) return;
    if (!instanceRef.current) {
      instanceRef.current = echarts.init(chartRef.current);
    }

    instanceRef.current.setOption({
      title: title ? { text: title, left: "center" } : undefined,
      tooltip: { trigger: "item", formatter: "{b}: {d}%" },
      legend: { bottom: 0 },
      series: [
        {
          type: "pie",
          radius: ["40%", "70%"],
          avoidLabelOverlap: true,
          label: { show: true, formatter: "{b}: {d}%" },
          emphasis: {
            label: { show: true, fontSize: 14, fontWeight: "bold" },
          },
          data: data.map(([name, value]) => ({ name, value })),
          animationDuration: 1000,
          animationEasing: "cubicOut",
        },
      ],
    });

    const handleResize = () => instanceRef.current?.resize();
    window.addEventListener("resize", handleResize);
    return () => window.removeEventListener("resize", handleResize);
  }, [title, data]);

  return <div ref={chartRef} className="h-80 w-full" />;
}