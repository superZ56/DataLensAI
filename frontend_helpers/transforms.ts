// Transformation d'un FinalResponse en options ECharts.
// Le helper reste decouple du type ECharts : il retourne un objet d'options
// que le composant passe a chart.setOption().
import type { DataPoint, FinalResponse } from "./types";
import { formatAxis, formatCompact, formatNumber } from "./format";

const META_KEYS = new Set([
  "category",
  "value",
  "unit",
  "unite",
  "estimated",
  "source",
  "series",
]);

function numericSort(a: unknown, b: unknown): number {
  const na = Number(a);
  const nb = Number(b);
  if (!Number.isNaN(na) && !Number.isNaN(nb)) return na - nb;
  return String(a).localeCompare(String(b));
}

function getSeriesKeys(points: DataPoint[]): string[] {
  const keys = new Set<string>();
  for (const p of points) {
    // Series normalisees (objet `series`)...
    if (p.series) {
      Object.keys(p.series).forEach((k) => keys.add(k));
    }
    // ...et colonnes numeriques aplaties (retro-compatible)
    for (const [k, v] of Object.entries(p)) {
      if (!META_KEYS.has(k) && typeof v === "number") keys.add(k);
    }
  }
  return [...keys];
}

function hasMultiSeries(points: DataPoint[]): boolean {
  return (
    points.some((p) => p.series && Object.keys(p.series).length > 0) ||
    getSeriesKeys(points).length > 0
  );
}

function getCategories(points: DataPoint[]): string[] {
  return [...new Set(points.map((p) => p.category))].sort(numericSort);
}

function valueAt(points: DataPoint[], category: string, seriesName: string): number | null {
  const point = points.find((p) => p.category === category);
  if (!point) return null;
  if (point.series && seriesName in point.series) {
    return point.series[seriesName] ?? null;
  }
  const v = point[seriesName];
  return typeof v === "number" ? v : point.value ?? null;
}

function singleValues(points: DataPoint[]): Array<[string, number]> {
  return points
    .filter((p) => typeof p.value === "number")
    .map((p) => [p.category, p.value as number]);
}

export function getUnit(result: FinalResponse): string {
  return result.data.find((p) => p.unit)?.unit ?? "";
}

function valueFormatter(unit: string) {
  return (value: number) =>
    formatCompact(value, 1) + (unit ? ` ${unit}` : "");
}

// Convertit une FinalResponse en options ECharts selon le chart_type demande.
export function toEChartsOption(result: FinalResponse): Record<string, unknown> {
  const unit = getUnit(result);
  const metric = result.metric || result.title || "Valeur";
  const multi = hasMultiSeries(result.data);

  switch (result.chart_type) {
    case "pie":
      return pieOption(result, unit);
    case "gauge":
      return gaugeOption(result, unit);
    case "treemap":
      return treemapOption(result);
    case "scatter":
      return scatterOption(result, unit);
    case "radar":
      return radarOption(result, unit);
    case "heatmap":
      return heatmapOption(result);
    case "horizontal_bar":
      return barOption(result, unit, metric, multi, "horizontal");
    case "stacked_bar":
      return barOption(result, unit, metric, multi, "stacked");
    case "line":
      return lineOption(result, unit, metric, multi);
    case "bar":
    default:
      return barOption(result, unit, metric, multi, "plain");
  }
}

function baseTooltip(trigger: "axis" | "item", unit: string) {
  return {
    trigger,
    valueFormatter: valueFormatter(unit),
  };
}

function lineOption(
  result: FinalResponse,
  unit: string,
  metric: string,
  multi: boolean
): Record<string, unknown> {
  const categories = getCategories(result.data);
  const seriesNames = multi ? getSeriesKeys(result.data) : [metric];
  return {
    tooltip: baseTooltip("axis", unit),
    legend: seriesNames.length > 1 ? { data: seriesNames } : undefined,
    grid: { left: 56, right: 24, top: 40, bottom: 48 },
    xAxis: { type: "category", data: categories, axisLabel: { rotate: 30 } },
    yAxis: { type: "value", axisLabel: { formatter: formatAxis } },
    series: seriesNames.map((name) => ({
      name,
      type: "line",
      smooth: true,
      showSymbol: false,
      data: categories.map((c) => valueAt(result.data, c, name)),
    })),
    animationDuration: 1200,
    animationEasing: "cubicOut",
  };
}

function barOption(
  result: FinalResponse,
  unit: string,
  metric: string,
  multi: boolean,
  mode: "plain" | "stacked" | "horizontal"
): Record<string, unknown> {
  const categories = getCategories(result.data);
  const seriesNames = multi ? getSeriesKeys(result.data) : [metric];
  const horizontal = mode === "horizontal";

  return {
    tooltip: baseTooltip("axis", unit),
    legend: seriesNames.length > 1 ? { data: seriesNames } : undefined,
    grid: { left: 56, right: 24, top: 40, bottom: 48 },
    xAxis: horizontal
      ? { type: "value", axisLabel: { formatter: formatAxis } }
      : { type: "category", data: categories, axisLabel: { rotate: 30 } },
    yAxis: horizontal
      ? { type: "category", data: categories, axisLabel: { width: 90, overflow: "truncate" } }
      : { type: "value", axisLabel: { formatter: formatAxis } },
    series: seriesNames.map((name) => ({
      name,
      type: "bar",
      stack: mode === "stacked" ? "total" : undefined,
      data: categories.map((c) => valueAt(result.data, c, name)),
    })),
    animationDuration: 1200,
    animationEasing: "elasticOut",
  };
}

function pieOption(result: FinalResponse, unit: string): Record<string, unknown> {
  const data = singleValues(result.data).map(([name, value]) => ({
    name,
    value,
  }));
  return {
    tooltip: {
      trigger: "item",
      formatter: `{b}: {c}${unit ? ` ${unit}` : ""} ({d}%)`,
    },
    legend: { bottom: 0 },
    series: [
      {
        type: "pie",
        radius: ["40%", "70%"],
        avoidLabelOverlap: true,
        label: { show: true, formatter: "{b}: {d}%" },
        emphasis: { label: { show: true, fontSize: 14, fontWeight: "bold" } },
        data,
      },
    ],
    animationDuration: 1000,
    animationEasing: "cubicOut",
  };
}

function scatterOption(result: FinalResponse, unit: string): Record<string, unknown> {
  const points = result.data
    .filter((p) => typeof p.value === "number")
    .map((p, i) => [i, p.value as number]);
  return {
    tooltip: baseTooltip("item", unit),
    xAxis: { type: "category", data: result.data.filter((p) => typeof p.value === "number").map((p) => p.category) },
    yAxis: { type: "value", axisLabel: { formatter: formatAxis } },
    series: [{ type: "scatter", symbolSize: 10, data: points }],
  };
}

function gaugeOption(result: FinalResponse, unit: string): Record<string, unknown> {
  const values = singleValues(result.data).map(([, v]) => v);
  const current = values[0] ?? 0;
  const max = Math.max(...values, 1) * 1.2;
  return {
    tooltip: { trigger: "item", valueFormatter: valueFormatter(unit) },
    series: [
      {
        type: "gauge",
        max,
        axisLine: { lineStyle: { width: 18 } },
        detail: { formatter: (v: number) => formatNumber(v, 0) + (unit ? ` ${unit}` : "") },
        data: [{ value: current, name: result.metric || result.title }],
      },
    ],
  };
}

function treemapOption(result: FinalResponse): Record<string, unknown> {
  return {
    tooltip: { trigger: "item" },
    series: [
      {
        type: "treemap",
        breadcrumb: { show: false },
        data: singleValues(result.data).map(([name, value]) => ({ name, value })),
      },
    ],
  };
}

function radarOption(result: FinalResponse, unit: string): Record<string, unknown> {
  const values = singleValues(result.data);
  return {
    tooltip: baseTooltip("item", unit),
    radar: {
      indicator: values.map(([name]) => ({ name })),
    },
    series: [
      {
        type: "radar",
        data: [
          {
            name: result.metric || "Valeur",
            value: values.map(([, v]) => v),
          },
        ],
      },
    ],
  };
}

function heatmapOption(result: FinalResponse): Record<string, unknown> {
  // Heatmap : series en Y, categories en X, valeur en intensite.
  const categories = getCategories(result.data);
  const seriesNames = getSeriesKeys(result.data);
  const data: Array<[number, number, number]> = [];
  result.data.forEach((p, xi) => {
    seriesNames.forEach((name, yi) => {
      const v = valueAt(result.data, p.category, name);
      if (v !== null) data.push([xi, yi, v]);
    });
  });
  return {
    tooltip: { position: "top" },
    grid: { left: 80, right: 24, top: 24, bottom: 60 },
    xAxis: { type: "category", data: categories },
    yAxis: { type: "category", data: seriesNames },
    visualMap: { min: 0, max: 100, calculable: true, orient: "horizontal", left: "center", top: "top" },
    series: [{ type: "heatmap", data }],
  };
}
