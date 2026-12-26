import React, { useState } from "react";
import { RefreshCw, SlidersHorizontal } from "lucide-react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { kestrelApi } from "@/lib/api";
import { cn, formatNumber, formatPrice } from "@/lib/utils";
import { useDashboardStore } from "@/store/useDashboardStore";
import {
  DetectedPattern,
  IndicatorPoint,
  PatternRule,
  TradingSignal,
} from "@/types/market";

interface RightAnalysisPanelProps {
  symbol: string;
  signals: TradingSignal[];
  detections: DetectedPattern[];
  latestIndicator: IndicatorPoint | null | undefined;
  rules: PatternRule[];
  onScan: () => void;
  isScanning: boolean;
}

export const RightAnalysisPanel: React.FC<RightAnalysisPanelProps> = ({
  symbol,
  signals,
  detections,
  latestIndicator,
  rules,
  onScan,
  isScanning,
}) => {
  const queryClient = useQueryClient();
  const { rightTab, setRightTab } = useDashboardStore();
  const [editingRuleId, setEditingRuleId] = useState<number | null>(null);
  const [paramDraft, setParamDraft] = useState<string>("{}");
  const [versionNotes, setVersionNotes] = useState<string>("");

  const createVersionMutation = useMutation({
    mutationFn: async ({
      ruleId,
      params,
      notes,
    }: {
      ruleId: number;
      params: Record<string, unknown>;
      notes: string;
    }) => kestrelApi.createRuleVersion(ruleId, params, notes),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["pattern-rules"] });
      setEditingRuleId(null);
      setVersionNotes("");
    },
  });

  return (
    <aside className="flex w-full flex-col border-l border-[#1E2B45] bg-[#0B1220] lg:w-80 xl:w-96 lg:shrink-0">
      {/* Tabs Header */}
      <div className="flex items-center justify-between border-b border-[#1E2B45] px-3 py-2">
        <div className="flex items-center gap-1" role="tablist">
          {(["signals", "analysis", "rules"] as const).map((tab) => (
            <button
              key={tab}
              type="button"
              role="tab"
              aria-selected={rightTab === tab}
              onClick={() => setRightTab(tab)}
              className={cn(
                "rounded px-2.5 py-1 text-xs font-medium capitalize transition-colors",
                rightTab === tab
                  ? "bg-[#162138] text-[#00D4AA] border border-[#00D4AA]/40"
                  : "text-[#AAB7C4] hover:text-slate-100"
              )}
            >
              {tab}
            </button>
          ))}
        </div>
        <Button size="sm" variant="secondary" onClick={onScan} disabled={isScanning}>
          <RefreshCw className={cn("mr-1.5 h-3 w-3", isScanning && "animate-spin")} />
          Scan
        </Button>
      </div>

      {/* Tab Body */}
      <div className="flex-1 overflow-y-auto p-3">
        {rightTab === "signals" && (
          <div className="flex flex-col gap-3">
            <div className="flex items-center justify-between">
              <h3 className="text-[11px] font-semibold uppercase tracking-wider text-[#AAB7C4]">
                Deterministic Signals ({signals.length})
              </h3>
              <span className="font-mono text-[10px] text-[#AAB7C4]">{symbol}</span>
            </div>

            {signals.length === 0 ? (
              <div className="rounded-md border border-[#1E2B45] bg-[#111A2E] p-3 text-xs text-[#AAB7C4]">
                No active deterministic signals for {symbol} on this timeframe yet. Click{" "}
                <strong className="text-slate-200">Scan</strong> to evaluate all 27 patterns.
              </div>
            ) : (
              signals.slice(0, 10).map((sig) => {
                const isBull = sig.direction === "bullish";
                return (
                  <div
                    key={sig.id}
                    className="rounded-md border border-[#1E2B45] bg-[#111A2E] p-2.5"
                  >
                    <div className="mb-1.5 flex items-center justify-between">
                      <div className="flex items-center gap-1.5">
                        <Badge variant={isBull ? "bullish" : "bearish"}>
                          {sig.direction.toUpperCase()}
                        </Badge>
                        <span className="text-xs font-semibold text-slate-100">
                          {sig.pattern_name ?? "Pattern Signal"}
                        </span>
                      </div>
                      <span className="font-mono text-[11px] text-[#00D4AA]">
                        R:R {sig.risk_reward.toFixed(2)}
                      </span>
                    </div>
                    <div className="grid grid-cols-3 gap-2 font-mono text-[11px]">
                      <div>
                        <span className="block text-[10px] text-[#AAB7C4]">Entry</span>
                        <span className="text-slate-100">{formatPrice(sig.entry_price)}</span>
                      </div>
                      <div>
                        <span className="block text-[10px] text-[#AAB7C4]">Stop</span>
                        <span className="text-[#EA3943]">{formatPrice(sig.stop_loss)}</span>
                      </div>
                      <div>
                        <span className="block text-[10px] text-[#AAB7C4]">Target</span>
                        <span className="text-[#16C784]">{formatPrice(sig.target_price)}</span>
                      </div>
                    </div>
                    <div className="mt-1.5 flex items-center justify-between text-[10px] text-[#AAB7C4]">
                      <span>Conf: {Math.round(sig.confidence * 100)}%</span>
                      <span>{new Date(sig.signal_timestamp).toISOString().slice(0, 10)}</span>
                    </div>
                  </div>
                );
              })
            )}

            {/* Detection History */}
            <div className="mt-2 border-t border-[#1E2B45] pt-3">
              <h3 className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-[#AAB7C4]">
                Detection History ({detections.length})
              </h3>
              <div className="flex flex-col gap-1.5">
                {detections.slice(0, 15).map((det) => (
                  <div
                    key={det.id}
                    className="flex items-center justify-between rounded border border-[#1E2B45]/70 bg-[#111A2E]/70 px-2.5 py-1.5 text-xs"
                  >
                    <div>
                      <span className="font-medium text-slate-100">{det.pattern_name}</span>
                      <span className="ml-1.5 font-mono text-[10px] text-[#AAB7C4]">
                        v{det.rule_version_number}
                      </span>
                    </div>
                    <div className="flex items-center gap-2">
                      <Badge
                        variant={
                          det.direction === "bullish"
                            ? "bullish"
                            : det.direction === "bearish"
                              ? "bearish"
                              : "amber"
                        }
                      >
                        {det.direction}
                      </Badge>
                      <span className="font-mono text-[10px] text-[#AAB7C4]">
                        {new Date(det.candle_timestamp).toISOString().slice(0, 10)}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {rightTab === "analysis" && (
          <div className="flex flex-col gap-3">
            <h3 className="text-[11px] font-semibold uppercase tracking-wider text-[#AAB7C4]">
              Technical Telemetry — {symbol}
            </h3>
            <div className="rounded-md border border-[#1E2B45] bg-[#111A2E] p-3">
              <dl className="grid grid-cols-2 gap-y-2 text-xs">
                {[
                  ["EMA 9", formatPrice(latestIndicator?.ema_9)],
                  ["EMA 21", formatPrice(latestIndicator?.ema_21)],
                  ["EMA 50", formatPrice(latestIndicator?.ema_50)],
                  ["EMA 200", formatPrice(latestIndicator?.ema_200)],
                  ["BB Upper", formatPrice(latestIndicator?.bb_upper)],
                  ["BB Middle", formatPrice(latestIndicator?.bb_middle)],
                  ["BB Lower", formatPrice(latestIndicator?.bb_lower)],
                  ["VWAP", formatPrice(latestIndicator?.vwap)],
                  ["RSI (14)", formatNumber(latestIndicator?.rsi_14, 2)],
                  ["MACD Line", formatNumber(latestIndicator?.macd_line, 3)],
                  ["MACD Signal", formatNumber(latestIndicator?.macd_signal, 3)],
                  ["ATR (14)", formatNumber(latestIndicator?.atr_14, 3)],
                  ["ADX (14)", formatNumber(latestIndicator?.adx_14, 2)],
                  [
                    "Relative Vol",
                    latestIndicator?.relative_volume != null
                      ? `${latestIndicator.relative_volume.toFixed(2)}x`
                      : "—",
                  ],
                ].map(([label, value]) => (
                  <React.Fragment key={label}>
                    <dt className="text-[#AAB7C4]">{label}</dt>
                    <dd className="text-right font-mono font-semibold text-slate-100">{value}</dd>
                  </React.Fragment>
                ))}
              </dl>
            </div>
            <p className="rounded border border-[#F0B44D]/30 bg-[#F0B44D]/10 p-2.5 text-[11px] text-[#F0B44D]">
              All candlestick detections and technical indicators are strictly deterministic (no LLM
              pattern detection). Historical/simulated signals are never guaranteed results.
            </p>
          </div>
        )}

        {rightTab === "rules" && (
          <div className="flex flex-col gap-2">
            <div className="flex items-center justify-between">
              <h3 className="text-[11px] font-semibold uppercase tracking-wider text-[#AAB7C4]">
                Immutable Pattern Rules ({rules.length})
              </h3>
              <SlidersHorizontal className="h-3.5 w-3.5 text-[#00D4AA]" />
            </div>

            {rules.map((rule) => {
              const isEditing = editingRuleId === rule.id;
              return (
                <div
                  key={rule.id}
                  className="rounded-md border border-[#1E2B45] bg-[#111A2E] p-2.5 text-xs"
                >
                  <div className="flex items-center justify-between gap-2">
                    <div className="min-w-0">
                      <span className="font-semibold text-slate-100">{rule.pattern_name}</span>
                      <span className="ml-1.5 font-mono text-[10px] text-[#00D4AA]">
                        v{rule.active_version?.version_number ?? 1}
                      </span>
                    </div>
                    <Badge
                      variant={
                        rule.direction === "bullish"
                          ? "bullish"
                          : rule.direction === "bearish"
                            ? "bearish"
                            : "amber"
                      }
                    >
                      {rule.candle_count}c
                    </Badge>
                  </div>

                  {!isEditing ? (
                    <div className="mt-1.5 flex items-center justify-between">
                      <code className="truncate text-[10px] text-[#AAB7C4]">
                        {JSON.stringify(rule.active_version?.parameters ?? {})}
                      </code>
                      <button
                        type="button"
                        onClick={() => {
                          setEditingRuleId(rule.id);
                          setParamDraft(
                            JSON.stringify(rule.active_version?.parameters ?? {}, null, 2)
                          );
                        }}
                        className="ml-2 shrink-0 text-[10px] font-medium text-[#00D4AA] hover:underline"
                      >
                        New Version
                      </button>
                    </div>
                  ) : (
                    <div className="mt-2 flex flex-col gap-1.5">
                      <textarea
                        rows={4}
                        value={paramDraft}
                        onChange={(e) => setParamDraft(e.target.value)}
                        className="w-full rounded border border-[#1E2B45] bg-[#0B1220] p-1.5 font-mono text-[11px] text-slate-100 focus:border-[#00D4AA] focus:outline-none"
                      />
                      <input
                        type="text"
                        placeholder="Version notes..."
                        value={versionNotes}
                        onChange={(e) => setVersionNotes(e.target.value)}
                        className="w-full rounded border border-[#1E2B45] bg-[#0B1220] px-2 py-1 text-[11px] text-slate-100"
                      />
                      <div className="flex justify-end gap-1.5">
                        <Button
                          size="sm"
                          variant="ghost"
                          onClick={() => setEditingRuleId(null)}
                        >
                          Cancel
                        </Button>
                        <Button
                          size="sm"
                          variant="default"
                          onClick={() => {
                            try {
                              const parsed = JSON.parse(paramDraft);
                              createVersionMutation.mutate({
                                ruleId: rule.id,
                                params: parsed,
                                notes: versionNotes || "Updated threshold version",
                              });
                            } catch {
                              // invalid JSON
                            }
                          }}
                        >
                          Save Immutable v{(rule.active_version?.version_number ?? 1) + 1}
                        </Button>
                      </div>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>
    </aside>
  );
};
