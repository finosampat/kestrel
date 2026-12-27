import React, { useEffect, useRef } from "react";
import { ColorType, createChart, UTCTimestamp } from "lightweight-charts";
import { EquityPoint } from "@/types/backtest";

interface EquityCurveChartProps {
  points: EquityPoint[];
}

export const EquityCurveChart: React.FC<EquityCurveChartProps> = ({ points }) => {
  const containerRef = useRef<HTMLDivElement | null>(null);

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
      rightPriceScale: { borderColor: "#1E2B45" },
      timeScale: { borderColor: "#1E2B45", timeVisible: true },
      height: 220,
      width: el.clientWidth || 640,
    });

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
      chart.timeScale().fitContent();
    }

    const onResize = () => {
      if (containerRef.current) {
        chart.applyOptions({ width: containerRef.current.clientWidth });
      }
    };
    window.addEventListener("resize", onResize);
    return () => {
      window.removeEventListener("resize", onResize);
      chart.remove();
    };
  }, [points]);

  if (points.length === 0) {
    return (
      <div className="flex h-[220px] items-center justify-center rounded border border-[#1E2B45] bg-[#0B1220] text-xs text-[#AAB7C4]">
        No equity curve points available for this run.
      </div>
    );
  }

  return <div ref={containerRef} className="w-full rounded border border-[#1E2B45] overflow-hidden" />;
};
