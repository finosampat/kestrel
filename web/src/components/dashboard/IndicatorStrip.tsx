import React from "react";
import { IndicatorPoint } from "@/types/market";
import { formatNumber, formatPrice } from "@/lib/utils";

interface IndicatorStripProps {
  latest: IndicatorPoint | null | undefined;
}

export const IndicatorStrip: React.FC<IndicatorStripProps> = ({ latest }) => {
  const items = [
    { label: "RSI (14)", value: formatNumber(latest?.rsi_14, 1) },
    { label: "MACD", value: formatNumber(latest?.macd_line, 2) },
    { label: "MACD Hist", value: formatNumber(latest?.macd_hist, 2) },
    {
      label: "RVOL",
      value: latest?.relative_volume != null ? `${latest.relative_volume.toFixed(2)}x` : "—",
    },
    { label: "VWAP", value: formatPrice(latest?.vwap) },
    { label: "ATR (14)", value: formatNumber(latest?.atr_14, 2) },
    { label: "ADX (14)", value: formatNumber(latest?.adx_14, 1) },
  ];

  return (
    <div className="grid grid-cols-2 gap-2 rounded-lg border border-[#1E2B45] bg-[#111A2E] p-2.5 sm:grid-cols-4 xl:grid-cols-7">
      {items.map((item) => (
        <div key={item.label} className="flex flex-col">
          <span className="text-[10px] font-medium uppercase tracking-wider text-[#AAB7C4]">
            {item.label}
          </span>
          <span className="font-mono text-xs font-semibold text-slate-100">{item.value}</span>
        </div>
      ))}
    </div>
  );
};
