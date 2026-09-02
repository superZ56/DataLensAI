// Formatage de nombres : millions (M), milliards (B), milliers (K).
export function formatNumber(value: number, decimals = 1): string {
  if (!Number.isFinite(value)) return "-";
  return new Intl.NumberFormat("fr-FR", {
    maximumFractionDigits: decimals,
  }).format(value);
}

// Abrege un grand nombre : 1 250 000 -> "1,25 M".
export function formatCompact(value: number, decimals = 1): string {
  if (!Number.isFinite(value)) return "-";
  const abs = Math.abs(value);
  if (abs >= 1_000_000_000) return `${trim(value / 1_000_000_000, decimals)} B`;
  if (abs >= 1_000_000) return `${trim(value / 1_000_000, decimals)} M`;
  if (abs >= 1_000) return `${trim(value / 1_000, decimals)} K`;
  return formatNumber(value, decimals);
}

// Echelle choisie automatiquement pour les axes (evite les e et les decimales longues).
export function formatAxis(value: number): string {
  if (!Number.isFinite(value)) return "-";
  if (value === 0) return "0";
  const abs = Math.abs(value);
  if (abs >= 1_000_000) return `${trim(value / 1_000_000, 1)}M`;
  if (abs >= 1_000) return `${trim(value / 1_000, 1)}K`;
  if (abs >= 100) return formatNumber(value, 0);
  return formatNumber(value, 1);
}

export function formatValue(value: number, unit?: string): string {
  const compact = formatCompact(value);
  return unit ? `${compact} ${unit}` : compact;
}

function trim(value: number, decimals: number): string {
  const fixed = value.toFixed(decimals);
  return fixed.replace(/\.0+$/, "");
}
