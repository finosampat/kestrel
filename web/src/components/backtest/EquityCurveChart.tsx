import React, { useCallback, useEffect, useRef } from "react";
import { RotateCcw } from "lucide-react";
import { ColorType, createChart, IChartApi, UTCTimestamp } from "lightweight-charts";
import { EquityPoint } from "@/types/backtest";

interface EquityCurveChartProps {
  points: EquityPoint[];
}

export const EquityCurveChart: React.FC<EquityCurveChartProps> = ({ points }) => {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const chartRef = useRef<IChartApi | null>(null);

  const resetChartView = useCallback(() => {
    const chart = chartRef.current;
    if (!chart) return;
    chart.priceScale("right").applyOptions({ autoScale: true });
    chart.timeScale().fitContent();
  }, []);

  useEffect(() => {
    const el = containerRef.current;
    if (!el || points.length === 0) return;

    const chart = createChart(el, {
      layout: {
        background: { type: ColorType.Solid, color: "#0B1220" },
        textColor: "#AAB7C4",
        fontSize: 11,
      },
      grid: {
        vertLines: { color: "#152038" },
        horzLines: { color: "#152038" },
      },
      rightPriceScale: {
        borderColor: "#1E2B45",
        autoScale: true,
        scaleMargins: { top: 0.1, bottom: 0.1 },
      },
      timeScale: {
        borderColor: "#1E2B45",
        timeVisible: true,
        lockVisibleTimeRangeOnResize: true,
        rightOffset: 2,
      },
      height: el.clientHeight || 220,
      width: el.clientWidth || 640,
    });
    chartRef.current = chart;

    const series = chart.addAreaSeries({
      lineColor: "#00D4AA",
      topColor: "rgba(0, 212, 170, 0.28)",
      bottomColor: "rgba(0, 212, 170, 0.01)",
      lineWidth: 2,
    });

    // Deduplicate and sort strictly ascending by time
    const byTime = new Map<number, number>();
    for (const pt of points) {
      byTime.set(pt.time, pt.equity);
    }
    const sorted = Array.from(byTime.entries())
      .sort((a, b) => a[0] - b[0])
      .map(([time, value]) => ({ time: time as UTCTimestamp, value }));

    if (sorted.length > 0) {
      series.setData(sorted);
      chart.priceScale("right").applyOptions({ autoScale: true });
      chart.timeScale().fitContent();
    }

    const ro = new ResizeObserver(() => {
      if (containerRef.current && chartRef.current) {
        const nextW = containerRef.current.clientWidth;
        const nextH = containerRef.current.clientHeight;
        if (nextW > 0 && nextH > 0) {
          chartRef.current.applyOptions({ width: nextW, height: nextH });
          chartRef.current.priceScale("right").applyOptions({ autoScale: true });
        }
      }
    });
    ro.observe(el);

    return () => {
      ro.disconnect();
      chart.remove();
      chartRef.current = null;
    };
  }, [points]);

  if (points.length === 0) {
    return (
      <div className="flex h-[220px] items-center justify-center rounded border border-[#1E2B45] bg-[#0B1220] text-xs text-[#AAB7C4]">
        No equity curve points available for this run.
      </div>
    );
  }

  return (
    <div className="relative w-full">
      <button
        type="button"
        onClick={resetChartView}
        title="Reset equity curve X & Y scale to min/max"
        aria-label="Reset equity curve scale"
        className="absolute right-2 top-2 z-10 inline-flex items-center gap-1 rounded border border-[#1E2B45] bg-[#0B1220]/90 px-2 py-0.5 text-[10px] font-medium text-[#AAB7C4] transition-colors hover:border-[#00D4AA]/60 hover:text-[#00D4AA]"
      >
        <RotateCcw className="h-3 w-3" />
        <span>Reset</span>
      </button>
      <div
        ref={containerRef}
        className="h-[220px] sm:h-[260px] w-full rounded border border-[#1E2B45] overflow-hidden"
      />
    </div>
  );
};
