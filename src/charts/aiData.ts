import type {
  AiChartResult,
  ChartInput,
  ChartTriple,
  PieChartProps,
} from "./types";

export function parseAiResult(input: string | unknown): AiChartResult {
  let result: AiChartResult;

  if (input && typeof input === "object") {
    result = input as AiChartResult;
  } else {
    let text = typeof input === "string" ? input : "";
    if (text.includes("```")) {
      const inner = text.split("```")[1];
      if (inner) text = inner;
    }
    text = text.trim();
    if (text.startsWith("json")) text = text.slice(4).trim();

    const start = text.indexOf("{");
    const end = text.lastIndexOf("}");
    if (start === -1 || end === -1) {
      throw new Error("Aucun objet JSON trouvé dans la réponse");
    }
    result = JSON.parse(text.slice(start, end + 1)) as AiChartResult;
  }

  // Normalisation : garantit toujours un tableau `data` exploitable
  if (!Array.isArray(result.data)) {
    result = { ...result, data: [] };
  }
  return result;
}

export function getUnit(result: AiChartResult): string {
  const first = result.data?.[0];
  return first?.unite || first?.unit || "";
}

const META_KEYS = new Set(["category", "name", "value", "unite", "unit"]);

function sortCategories(a: unknown, b: unknown): number {
  const na = Number(a);
  const nb = Number(b);
  if (!Number.isNaN(na) && !Number.isNaN(nb)) return na - nb;
  return String(a).localeCompare(String(b));
}

export function toChartTriples(result: AiChartResult): ChartTriple[][] {
  const items = result.data ?? [];
  if (items.length === 0) return [];

  // Series temporelles API : les colonnes numeriques (ex: "France") sont des series
  const seriesKeys = [
    ...new Set(
      items.flatMap((item) =>
        Object.keys(item).filter(
          (k) => !META_KEYS.has(k) && typeof item[k] === "number"
        )
      )
    ),
  ];

  if (seriesKeys.length > 0) {
    const xValues = [...new Set(items.map((i) => i.category))].sort(
      sortCategories
    );
    return seriesKeys.map((name) =>
      xValues.map((x) => {
        const item = items.find((i) => i.category === x);
        const v = item?.[name];
        return [name, x, typeof v === "number" ? v : null] as ChartTriple;
      })
    );
  }

  // Mode standard : une seule serie {category, value}
  const seriesName = result.metric || result.title || "Valeur";
  const points = items
    .filter((item) => typeof item.value === "number")
    .map(
      (item) => [seriesName, item.category, item.value as number] as ChartTriple
    );
  return points.length > 0 ? [points] : [];
}

export function toPieData(result: AiChartResult): [string, number][] {
  return (result.data ?? [])
    .filter((item) => typeof item.value === "number")
    .map((item) => [item.category, item.value as number]);
}

export function toChartInput(result: AiChartResult): ChartInput {
  const unit = getUnit(result);
  const metric = result.metric || "";
  const yTitle = unit ? `${metric} (${unit})` : metric;
  return {
    xTitle: metric,
    yTitle: yTitle || "Valeur",
    data: toChartTriples(result),
  };
}

export function toPieChartProps(result: AiChartResult): PieChartProps {
  return { title: result.title, data: toPieData(result) };
}
