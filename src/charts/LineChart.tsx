"use client";

import { useEffect, useRef } from "react";
import * as echarts from "echarts";
import type { ChartInput } from "./types";

export default function LineChart({ xTitle, yTitle, data }: ChartInput) {
  const chartRef = useRef<HTMLDivElement>(null);
  const instanceRef = useRef<echarts.ECharts | null>(null);

  useEffect(() => {
    if (!chartRef.current) return;
    if (!instanceRef.current) {
      instanceRef.current = echarts.init(chartRef.current);
    }

    const seriesNames = [...new Set(data.flat().map(([name]) => name))];
    const xValues = [...new Set(data.flat().map(([, x]) => x))].sort((a, b) =>
      typeof a === "number" && typeof b === "number" ? a - b : String(a).localeCompare(String(b))
    );

    const series = seriesNames.map((name) => ({
      name,
      type: "line" as const,
      smooth: true,
      data: xValues.map((x) => {
        const point = data
          .flat()
          .find(([n, v]) => n === name && v === x);
        return point ? point[2] : null;
      }),
    }));

    instanceRef.current.setOption({
      tooltip: { trigger: "axis" },
      legend: { data: seriesNames },
      xAxis: {
        name: xTitle,
        type: "category",
        data: xValues,
      },
      yAxis: { name: yTitle, type: "value" },
      series,
      animationDuration: 1500,
      animationEasing: "cubicOut",
    });

    const handleResize = () => instanceRef.current?.resize();
    window.addEventListener("resize", handleResize);
    return () => window.removeEventListener("resize", handleResize);
  }, [xTitle, yTitle, data]);

  return <div ref={chartRef} className="h-80 w-full" />;
}