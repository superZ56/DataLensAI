// Validation et nettoyage du JSON recu depuis le backend.
// Tout champ inconnu ou mal forme est ignore, jamais bruyant.
import type { DataPoint, FinalResponse, RapportSources } from "./types";

export function toNumber(value: unknown): number | undefined {
  if (typeof value === "number" && Number.isFinite(value)) return value;
  if (typeof value === "string") {
    const n = Number(value.replace(",", ".").trim());
    if (Number.isFinite(n)) return n;
  }
  return undefined;
}

function toSource(raw: unknown): DataPoint["source"] | undefined {
  if (!raw || typeof raw !== "object") return undefined;
  const src = raw as Record<string, unknown>;
  if (typeof src.url !== "string") return undefined;
  return {
    name: typeof src.name === "string" ? src.name : src.url,
    url: src.url,
    type:
      src.type === "api" || src.type === "website" || src.type === "estimation" || src.type === "web"
        ? src.type
        : "web",
    official: Boolean(src.official),
    confidence: toNumber(src.confidence),
    retrieved_at: typeof src.retrieved_at === "string" ? src.retrieved_at : undefined,
  };
}

function toSeries(raw: unknown): Record<string, number> | undefined {
  if (!raw || typeof raw !== "object") return undefined;
  const out: Record<string, number> = {};
  for (const [key, value] of Object.entries(raw as Record<string, unknown>)) {
    const n = toNumber(value);
    if (n !== undefined) out[key] = n;
  }
  return Object.keys(out).length > 0 ? out : undefined;
}

const SERIES_KEYS = new Set([
  "category",
  "value",
  "unit",
  "unite",
  "estimated",
  "source",
  "series",
]);

export function sanitizeDataPoint(raw: unknown): DataPoint | null {
  if (!raw || typeof raw !== "object") return null;
  const item = raw as Record<string, unknown>;
  const category = typeof item.category === "string" ? item.category : "";
  if (!category) return null;

  // Serie explicite : objet `series` OU colonnes numeriques aplaties (ex: "Algeria").
  let series = toSeries(item.series);
  if (!series) {
    const flat: Record<string, number> = {};
    for (const [key, value] of Object.entries(item)) {
      if (SERIES_KEYS.has(key)) continue;
      const n = toNumber(value);
      if (n !== undefined) flat[key] = n;
    }
    if (Object.keys(flat).length > 0) series = flat;
  }

  if (series) {
    return {
      category,
      series,
      estimated: Boolean(item.estimated),
      source: toSource(item.source),
    };
  }

  const value = toNumber(item.value);
  if (value !== undefined) {
    return {
      category,
      value,
      unit: typeof item.unit === "string" ? item.unit : undefined,
      estimated: Boolean(item.estimated),
      source: toSource(item.source),
    };
  }
  return null;
}

export function parseFinalResponse(raw: unknown): FinalResponse {
  const data = raw && typeof raw === "object" ? (raw as Record<string, unknown>) : {};
  const points: DataPoint[] = [];
  if (Array.isArray(data.data)) {
    for (const item of data.data) {
      const point = sanitizeDataPoint(item);
      if (point) points.push(point);
    }
  }

  const chartType = typeof data.chart_type === "string" ? (data.chart_type as FinalResponse["chart_type"]) : "bar";

  return {
    title: typeof data.title === "string" ? data.title : "Resultat",
    description: typeof data.description === "string" ? data.description : undefined,
    metric: typeof data.metric === "string" ? data.metric : undefined,
    chart_type: chartType,
    estimated: Boolean(data.estimated),
    warning: typeof data.warning === "string" ? data.warning : undefined,
    sources: Array.isArray(data.sources)
      ? data.sources.filter((s): s is string => typeof s === "string")
      : undefined,
    rapport_sources: sanitizeRapport(data.rapport_sources),
    data: points,
    analysis: typeof data.analysis === "string" ? data.analysis : undefined,
    options: data.options && typeof data.options === "object" ? (data.options as Record<string, unknown>) : undefined,
  };
}

function sanitizeRapport(raw: unknown): FinalResponse["rapport_sources"] {
  if (!raw || typeof raw !== "object") return undefined;
  const r = raw as Record<string, unknown>;
  return {
    score_global: toNumber(r.score_global),
    sources_valides: toNumber(r.sources_valides),
    sources_rejetees: toNumber(r.sources_rejetees),
    details: Array.isArray(r.details) ? (r.details as RapportSources["details"]) : undefined,
  };
}

// Accepte une reponse deja objet OU une chaine JSON (avec fences markdown
// eventuelles, pour rester retro-compatible avec l'ancien contrat).
export function parseInput(input: string | unknown): FinalResponse {
  let raw: unknown = input;

  if (input && typeof input === "string") {
    let text = input.trim();
    if (text.includes("```")) {
      const inner = text.split("```")[1];
      if (inner) text = inner.trim();
    }
    if (text.startsWith("json")) text = text.slice(4).trim();
    const start = text.indexOf("{");
    const end = text.lastIndexOf("}");
    if (start === -1 || end === -1) {
      return parseFinalResponse({});
    }
    try {
      raw = JSON.parse(text.slice(start, end + 1));
    } catch {
      return parseFinalResponse({});
    }
  }

  return parseFinalResponse(raw);
}
