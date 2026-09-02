"use client";

import { useEffect, useMemo, useRef } from "react";
import * as echarts from "echarts";
import type { FinalResponse } from "frontend_helpers/types";
import { parseInput } from "frontend_helpers/validate";
import { toEChartsOption } from "frontend_helpers/transforms";

interface AiChartProps {
  result: FinalResponse | string;
  className?: string;
}

// Affiche n'importe quel type de graphique recommande par le backend :
// les options ECharts sont construites depuis le JSON par frontend_helpers.
export default function AiChart({ result, className = "" }: AiChartProps) {
  const parsed = useMemo(() => parseInput(result), [result]);
  const chartRef = useRef<HTMLDivElement>(null);
  const instanceRef = useRef<echarts.ECharts | null>(null);

  const isEmpty = parsed.data.length === 0;

  useEffect(() => {
    if (!chartRef.current || isEmpty) return;
    if (!instanceRef.current) {
      instanceRef.current = echarts.init(chartRef.current);
    }
    instanceRef.current.setOption(toEChartsOption(parsed), true);

    const handleResize = () => instanceRef.current?.resize();
    window.addEventListener("resize", handleResize);
    return () => window.removeEventListener("resize", handleResize);
  }, [parsed, isEmpty]);

  return (
    <div
      className={`rounded-xl border border-zinc-200 bg-white p-4 dark:border-zinc-800 dark:bg-zinc-950 ${className}`}
    >
      <div className="mb-4 flex items-start justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold text-zinc-900 dark:text-zinc-100">
            {parsed.title}
          </h2>
          {parsed.description && (
            <p className="mt-1 text-sm text-zinc-500 dark:text-zinc-400">
              {parsed.description}
            </p>
          )}
        </div>
        {parsed.estimated && (
          <span className="shrink-0 rounded-full bg-amber-100 px-2.5 py-1 text-xs font-medium text-amber-700 dark:bg-amber-900/40 dark:text-amber-300">
            Estimation
          </span>
        )}
      </div>

      {parsed.warning && (
        <p className="mb-3 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-700 dark:border-amber-800 dark:bg-amber-900/20 dark:text-amber-300">
          {parsed.warning}
        </p>
      )}

      {isEmpty ? (
        <div className="flex h-80 w-full items-center justify-center rounded-lg border border-dashed border-zinc-300 text-sm text-zinc-400 dark:border-zinc-700 dark:text-zinc-500">
          Aucune donnée exploitable pour tracer un graphique.
        </div>
      ) : (
        <div ref={chartRef} className="h-80 w-full" />
      )}

      {parsed.sources && parsed.sources.length > 0 && (
        <div className="mt-4 border-t border-zinc-100 pt-3 dark:border-zinc-800">
          <p className="text-xs font-medium text-zinc-500 dark:text-zinc-400">
            Sources
          </p>
          <ul className="mt-1.5 space-y-1">
            {parsed.sources.map((source) => (
              <li key={source}>
                <a
                  href={source}
                  target="_blank"
                  rel="noreferrer"
                  className="text-xs text-zinc-500 underline-offset-2 hover:text-zinc-800 hover:underline dark:text-zinc-400 dark:hover:text-zinc-200"
                >
                  {source}
                </a>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
