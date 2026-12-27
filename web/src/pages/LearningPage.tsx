import React, { useMemo, useState } from "react";
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  createColumnHelper,
  flexRender,
  getCoreRowModel,
  getFilteredRowModel,
  getSortedRowModel,
  SortingState,
  useReactTable,
} from "@tanstack/react-table";
import {
  AlertTriangle,
  ArrowUpDown,
  Check,
  ChevronDown,
  ChevronRight,
  RefreshCw,
  ShieldAlert,
  Sparkles,
  X,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { kestrelApi } from "@/lib/api";
import { ConditionalCell, HypotheticalTrade, StrategyProposal } from "@/types/learning";
import { RegisteredModel } from "@/types/models";

const EMPTY_TRADES: HypotheticalTrade[] = [];
const EMPTY_PROPOSALS: StrategyProposal[] = [];
const EMPTY_MODELS: RegisteredModel[] = [];

const columnHelper = createColumnHelper<HypotheticalTrade>();

const SPLIT_OPTIONS = [
  { value: "out_of_sample", label: "Out-of-Sample" },
  { value: "validation", label: "Validation" },
  { value: "train", label: "Train" },
  { value: "all", label: "All Splits" },
] as const;

export const LearningPage: React.FC = React.memo(() => {
  const queryClient = useQueryClient();
  const [splitType, setSplitType] = useState<string>("all");
  const [selectedCell, setSelectedCell] = useState<{
    patternSlug: string;
    patternName: string;
    regimeBucket: string;
    regimeLabel: string;
  } | null>(null);
  const [globalFilter, setGlobalFilter] = useState<string>("");
  const [sorting, setSorting] = useState<SortingState>([{ id: "entry_at", desc: true }]);
  const [expandedProposalId, setExpandedProposalId] = useState<number | null>(null);
  const [trainStatus, setTrainStatus] = useState<string | null>(null);

  const { data: heatmap } = useQuery({
    queryKey: ["learning-heatmap", splitType],
    queryFn: () => kestrelApi.getLearningHeatmap(splitType),
    placeholderData: keepPreviousData,
  });

  const { data: tradesData } = useQuery({
    queryKey: [
      "learning-trades",
      splitType,
      selectedCell?.regimeBucket ?? "",
      selectedCell?.patternSlug ?? "",
    ],
    queryFn: () =>
      kestrelApi.getHypotheticalTrades({
        splitType,
        regime: selectedCell?.regimeBucket,
        patternSlug: selectedCell?.patternSlug,
      }),
    placeholderData: keepPreviousData,
  });
  const trades = tradesData ?? EMPTY_TRADES;

  const { data: proposalsData } = useQuery({
    queryKey: ["strategy-proposals"],
    queryFn: () => kestrelApi.getStrategyProposals("all"),
  });
  const proposals = proposalsData ?? EMPTY_PROPOSALS;

  const { data: registeredModelsData } = useQuery({
    queryKey: ["models"],
    queryFn: () => kestrelApi.getModels(),
  });
  const registeredModels = registeredModelsData ?? EMPTY_MODELS;

  const trainModelMutation = useMutation({
    mutationFn: () => kestrelApi.trainModel(),
    onSuccess: (model) => {
      const oosAuc = model.evaluations.out_of_sample?.roc_auc;
      setTrainStatus(
        `Registered ${model.version}${oosAuc != null ? ` (OOS ROC-AUC ${oosAuc.toFixed(3)})` : ""}`
      );
      queryClient.invalidateQueries({ queryKey: ["models"] });
      queryClient.invalidateQueries({ queryKey: ["model-score"] });
    },
    onError: (err: Error) => {
      setTrainStatus(`Training failed: ${err.message}`);
    },
  });

  const generateMutation = useMutation({
    mutationFn: () => kestrelApi.generateStrategyProposals(heatmap?.run_id ?? undefined),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["strategy-proposals"] });
    },
  });

  const approveMutation = useMutation({
    mutationFn: (id: number) => kestrelApi.approveStrategyProposal(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["strategy-proposals"] });
      queryClient.invalidateQueries({ queryKey: ["strategies"] });
    },
  });

  const rejectMutation = useMutation({
    mutationFn: (id: number) => kestrelApi.rejectStrategyProposal(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["strategy-proposals"] });
    },
  });

  const cellLookup = useMemo(() => {
    const map = new Map<string, ConditionalCell>();
    for (const c of heatmap?.cells ?? []) {
      map.set(`${c.pattern_slug}::${c.regime_bucket}`, c);
    }
    return map;
  }, [heatmap]);

  const columns = useMemo(
    () => [
      columnHelper.accessor("entry_at", {
        header: "Date",
        cell: (info) => <span className="font-mono text-[#AAB7C4]">{info.getValue().slice(0, 10)}</span>,
      }),
      columnHelper.accessor("ticker", {
        header: "Sym",
        cell: (info) => <span className="font-mono font-semibold text-slate-100">{info.getValue()}</span>,
      }),
      columnHelper.accessor((row) => row.pattern_name ?? row.pattern_slug ?? "—", {
        id: "pattern",
        header: "Pattern",
        cell: (info) => <span className="text-slate-200">{info.getValue()}</span>,
      }),
      columnHelper.accessor((row) => row.regime_label ?? row.regime_bucket ?? "Sideways", {
        id: "regime",
        header: "Regime",
        cell: (info) => <span className="text-[11px] text-[#AAB7C4]">{info.getValue()}</span>,
      }),
      columnHelper.accessor("entry_price", {
        header: "Entry",
        cell: (info) => <span className="font-mono text-slate-200">${info.getValue().toFixed(2)}</span>,
      }),
      columnHelper.accessor((row) => row.r_multiple ?? 0, {
        id: "r_multiple",
        header: "R-Mult",
        cell: (info) => {
          const val = info.getValue();
          return (
            <span className={`font-mono font-semibold ${val >= 0 ? "text-[#16C784]" : "text-[#EA3943]"}`}>
              {val >= 0 ? "+" : ""}
              {val.toFixed(2)}R
            </span>
          );
        },
      }),
      columnHelper.accessor("pnl", {
        header: "PnL",
        cell: (info) => {
          const val = info.getValue();
          return (
            <span className={`font-mono ${val >= 0 ? "text-[#16C784]" : "text-[#EA3943]"}`}>
              {val >= 0 ? "+" : ""}${val.toFixed(0)}
            </span>
          );
        },
      }),
    ],
    []
  );

  const table = useReactTable({
    data: trades,
    columns,
    state: { sorting, globalFilter },
    onSortingChange: setSorting,
    onGlobalFilterChange: setGlobalFilter,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
    getFilteredRowModel: getFilteredRowModel(),
  });

  const cellStyle = (cell?: ConditionalCell) => {
    if (!cell) return "bg-[#0B1220]/70 text-[#AAB7C4]/40 border-[#1E2B45]/50";
    if (cell.expectancy > 0) {
      return "bg-[#16C784]/15 text-[#16C784] border-[#16C784]/35 hover:bg-[#16C784]/25";
    }
    if (cell.expectancy < 0) {
      return "bg-[#EA3943]/15 text-[#EA3943] border-[#EA3943]/35 hover:bg-[#EA3943]/25";
    }
    return "bg-[#162138] text-slate-200 border-[#1E2B45]";
  };

  const renderStatusBadge = (p: StrategyProposal) => {
    if (p.status === "approved") return <Badge variant="bullish">APPROVED</Badge>;
    if (p.status === "rejected") return <Badge variant="bearish">REJECTED</Badge>;
    return <Badge variant="amber">PENDING REVIEW</Badge>;
  };

  const kpis = heatmap?.kpis ?? {
    sample_size: 0,
    win_rate: 0,
    expectancy_r: 0,
    profit_factor: 0,
  };

  return (
    <div className="flex-1 overflow-y-auto bg-[#0B1220] p-4 lg:p-6 text-slate-100 space-y-5">
      {/* Header + Split Selector */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-base font-semibold text-slate-100">
              Learning &amp; Conditional Performance
            </h1>
            {(heatmap?.is_simulated ?? true) && (
              <Badge variant="amber" className="gap-1">
                <ShieldAlert className="h-3 w-3" />
                SIMULATED DATA
              </Badge>
            )}
          </div>
          <p className="mt-0.5 text-xs text-[#AAB7C4]">
            Pattern × Volatility/Trend Regime evaluation and human-in-the-loop strategy proposal
            governance.
          </p>
        </div>

        <div className="flex items-center gap-1.5" aria-label="Evaluation split selector">
          {SPLIT_OPTIONS.map((opt) => (
            <button
              key={opt.value}
              type="button"
              onClick={() => {
                setSplitType(opt.value);
                setSelectedCell(null);
              }}
              className={`rounded-md px-2.5 py-1.5 text-xs font-medium transition-colors ${
                splitType === opt.value
                  ? "bg-[#00D4AA] text-[#0B1220] font-semibold"
                  : "border border-[#1E2B45] bg-[#111A2E] text-[#AAB7C4] hover:text-slate-100"
              }`}
            >
              {opt.label}
            </button>
          ))}
        </div>
      </div>

      {/* Research Disclaimer */}
      <div className="flex items-start gap-2.5 rounded-lg border border-[#F0B44D]/35 bg-[#F0B44D]/10 px-3.5 py-2.5 text-xs text-[#F0B44D]">
        <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
        <span>
          {heatmap?.disclaimer ??
            "Conditional performance and strategy proposals are computed from historical/simulated backtest data for research only and do not guarantee future results."}
        </span>
      </div>

      {/* KPI Strip */}
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <div className="rounded-lg border border-[#1E2B45] bg-[#111A2E] p-3.5">
          <div className="text-[11px] uppercase tracking-wider text-[#AAB7C4]">Win Rate</div>
          <div className="mt-1 font-mono text-xl font-bold text-slate-100">
            {kpis.win_rate.toFixed(1)}%
          </div>
        </div>
        <div className="rounded-lg border border-[#1E2B45] bg-[#111A2E] p-3.5">
          <div className="text-[11px] uppercase tracking-wider text-[#AAB7C4]">Expectancy</div>
          <div
            className={`mt-1 font-mono text-xl font-bold ${
              kpis.expectancy_r >= 0 ? "text-[#16C784]" : "text-[#EA3943]"
            }`}
          >
            {kpis.expectancy_r >= 0 ? "+" : ""}
            {kpis.expectancy_r.toFixed(2)}R
          </div>
        </div>
        <div className="rounded-lg border border-[#1E2B45] bg-[#111A2E] p-3.5">
          <div className="text-[11px] uppercase tracking-wider text-[#AAB7C4]">Profit Factor</div>
          <div className="mt-1 font-mono text-xl font-bold text-[#00D4AA]">
            {kpis.profit_factor.toFixed(2)}
          </div>
        </div>
        <div className="rounded-lg border border-[#1E2B45] bg-[#111A2E] p-3.5">
          <div className="text-[11px] uppercase tracking-wider text-[#AAB7C4]">Sample Size</div>
          <div className="mt-1 font-mono text-xl font-bold text-slate-100">
            {kpis.sample_size}
          </div>
        </div>
      </div>

      {/* Conditional Performance Heatmap */}
      <section className="rounded-lg border border-[#1E2B45] bg-[#0F172A] p-4">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-xs font-semibold uppercase tracking-wider text-[#00D4AA]">
              Conditional Performance Heatmap (Pattern × Volatility/Trend Regime)
            </h2>
            <p className="text-[11px] text-[#AAB7C4]">
              Click any populated cell to filter the hypothetical trade table below.
            </p>
          </div>
          {selectedCell && (
            <button
              type="button"
              onClick={() => setSelectedCell(null)}
              className="inline-flex items-center gap-1 rounded border border-[#00D4AA]/40 bg-[#00D4AA]/15 px-2 py-1 text-[11px] text-[#00D4AA]"
            >
              Filter: {selectedCell.patternName} · {selectedCell.regimeLabel}
              <X className="h-3 w-3" />
            </button>
          )}
        </div>

        <div className="overflow-x-auto">
          <table className="w-full border-separate border-spacing-1 text-xs">
            <thead>
              <tr className="text-[11px] text-[#AAB7C4]">
                <th className="py-1.5 pr-3 text-left font-medium">Pattern</th>
                {(heatmap?.regimes ?? []).map((reg) => (
                  <th key={reg.bucket} className="px-2 py-1.5 text-center font-medium">
                    {reg.label}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {(heatmap?.patterns ?? []).length === 0 ? (
                <tr>
                  <td colSpan={6} className="py-6 text-center text-xs text-[#AAB7C4]">
                    No conditional performance cells for this split yet. Run a walk-forward backtest
                    or switch to All Splits.
                  </td>
                </tr>
              ) : (
                (heatmap?.patterns ?? []).map((pat) => (
                  <tr key={pat.slug}>
                    <td className="whitespace-nowrap py-1 pr-3 font-medium text-slate-200">
                      {pat.name}
                    </td>
                    {(heatmap?.regimes ?? []).map((reg) => {
                      const cell = cellLookup.get(`${pat.slug}::${reg.bucket}`);
                      const isSelected =
                        selectedCell?.patternSlug === pat.slug &&
                        selectedCell?.regimeBucket === reg.bucket;
                      return (
                        <td key={reg.bucket} className="p-0.5">
                          <button
                            type="button"
                            disabled={!cell}
                            onClick={() =>
                              cell &&
                              setSelectedCell(
                                isSelected
                                  ? null
                                  : {
                                      patternSlug: pat.slug,
                                      patternName: pat.name,
                                      regimeBucket: reg.bucket,
                                      regimeLabel: reg.label,
                                    }
                              )
                            }
                            className={`w-full rounded border px-2 py-2 text-center font-mono text-[11px] transition-colors ${cellStyle(
                              cell
                            )} ${isSelected ? "ring-1 ring-[#00D4AA]" : ""}`}
                          >
                            {cell ? (
                              <>
                                <div className="font-semibold">
                                  {cell.expectancy >= 0 ? "+" : ""}
                                  {cell.expectancy.toFixed(2)}R
                                </div>
                                <div className="text-[10px] opacity-80">
                                  n={cell.sample_size} · {cell.win_rate.toFixed(0)}%
                                </div>
                              </>
                            ) : (
                              <span>—</span>
                            )}
                          </button>
                        </td>
                      );
                    })}
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </section>

      {/* Bottom 2-column grid: Hypothetical Trade Table (TanStack Table) + Strategy Proposal Queue */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
        {/* Hypothetical Trade Table */}
        <section className="rounded-lg border border-[#1E2B45] bg-[#0F172A] p-4 xl:col-span-7">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-xs font-semibold uppercase tracking-wider text-[#AAB7C4]">
              Hypothetical Trade Table ({table.getRowModel().rows.length})
            </h2>
            <input
              type="text"
              value={globalFilter}
              onChange={(e) => setGlobalFilter(e.target.value)}
              placeholder="Filter ticker, pattern, regime..."
              className="w-56 rounded border border-[#1E2B45] bg-[#0B1220] px-2.5 py-1 text-xs text-slate-100 placeholder:text-[#AAB7C4]/50"
            />
          </div>

          <div className="overflow-x-auto max-h-[420px] overflow-y-auto">
            <table className="w-full text-left text-xs">
              <thead className="sticky top-0 bg-[#0F172A] border-b border-[#1E2B45] text-[10px] uppercase text-[#AAB7C4]">
                {table.getHeaderGroups().map((hg) => (
                  <tr key={hg.id}>
                    {hg.headers.map((header) => (
                      <th
                        key={header.id}
                        onClick={header.column.getToggleSortingHandler()}
                        className="cursor-pointer select-none py-2 pr-3 hover:text-slate-100"
                      >
                        <span className="inline-flex items-center gap-1">
                          {flexRender(header.column.columnDef.header, header.getContext())}
                          <ArrowUpDown className="h-3 w-3 opacity-50" />
                        </span>
                      </th>
                    ))}
                  </tr>
                ))}
              </thead>
              <tbody className="divide-y divide-[#1E2B45]/60">
                {table.getRowModel().rows.slice(0, 80).map((row) => (
                  <tr key={row.id} className="hover:bg-[#111A2E]">
                    {row.getVisibleCells().map((cell) => (
                      <td key={cell.id} className="py-2 pr-3">
                        {flexRender(cell.column.columnDef.cell, cell.getContext())}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        {/* Strategy Proposal Queue */}
        <section className="rounded-lg border border-[#1E2B45] bg-[#0F172A] p-4 xl:col-span-5">
          <div className="mb-3 flex items-center justify-between gap-2">
            <h2 className="text-xs font-semibold uppercase tracking-wider text-[#00D4AA]">
              Strategy Proposal Queue ({proposals.length})
            </h2>
            <Button
              size="sm"
              variant="secondary"
              className="gap-1.5"
              onClick={() => generateMutation.mutate()}
              disabled={generateMutation.isPending}
            >
              {generateMutation.isPending ? (
                <RefreshCw className="h-3 w-3 animate-spin" />
              ) : (
                <Sparkles className="h-3 w-3" />
              )}
              Generate
            </Button>
          </div>

          <div className="space-y-3 max-h-[420px] overflow-y-auto pr-1">
            {proposals.length === 0 ? (
              <p className="py-6 text-center text-xs text-[#AAB7C4]">
                No proposals queued. Click Generate to synthesize deterministic proposals from the
                latest backtest run.
              </p>
            ) : (
              proposals.map((p) => {
                const isExpanded = expandedProposalId === p.id;
                const rationale = String(
                  p.evidence_summary?.rationale ?? "Deterministic conditional performance finding."
                );
                return (
                  <div
                    key={p.id}
                    className="rounded-lg border border-[#1E2B45] bg-[#111A2E] p-3 text-xs space-y-2"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <span className="font-mono text-[10px] text-[#AAB7C4]">
                          PROP-{String(p.id).padStart(3, "0")}
                        </span>
                        <h3 className="font-semibold text-slate-100">{p.title}</h3>
                      </div>
                      {renderStatusBadge(p)}
                    </div>

                    <p className="text-[11px] text-[#AAB7C4]">{rationale}</p>

                    <div className="flex flex-wrap items-center gap-2 pt-1">
                      <button
                        type="button"
                        onClick={() => setExpandedProposalId(isExpanded ? null : p.id)}
                        className="inline-flex items-center gap-1 rounded border border-[#1E2B45] bg-[#0B1220] px-2 py-1 text-[11px] text-[#AAB7C4] hover:text-slate-100"
                      >
                        {isExpanded ? (
                          <ChevronDown className="h-3 w-3" />
                        ) : (
                          <ChevronRight className="h-3 w-3" />
                        )}
                        Inspect Diff
                      </button>

                      {p.status === "pending_review" && (
                        <>
                          <Button
                            size="sm"
                            className="h-7 gap-1 px-2.5 text-[11px]"
                            onClick={() => approveMutation.mutate(p.id)}
                            disabled={approveMutation.isPending}
                          >
                            <Check className="h-3 w-3" />
                            Approve
                          </Button>
                          <Button
                            size="sm"
                            variant="secondary"
                            className="h-7 gap-1 px-2.5 text-[11px] text-[#EA3943] border-[#EA3943]/40 hover:bg-[#EA3943]/10"
                            onClick={() => rejectMutation.mutate(p.id)}
                            disabled={rejectMutation.isPending}
                          >
                            <X className="h-3 w-3" />
                            Reject
                          </Button>
                        </>
                      )}
                    </div>

                    {isExpanded && (
                      <pre className="mt-2 overflow-x-auto rounded border border-[#1E2B45] bg-[#0B1220] p-2.5 font-mono text-[10px] text-[#00D4AA]">
                        {JSON.stringify(p.proposed_diff, null, 2)}
                      </pre>
                    )}
                  </div>
                );
              })
            )}
          </div>
        </section>
      </div>

      {/* Phase 5: Calibrated ML Model Registry & Walk-Forward Evaluations */}
      <section className="rounded-lg border border-[#1E2B45] bg-[#0F172A] p-4">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-xs font-semibold uppercase tracking-wider text-[#00D4AA]">
              Calibrated ML Model Registry (Walk-Forward L2 Logistic + Platt)
            </h2>
            <p className="text-[11px] text-[#AAB7C4]">
              Chronological train / validation / out-of-sample evaluations. Used only for probabilistic ranking, never for pattern detection.
            </p>
          </div>
          <div className="flex items-center gap-2">
            {trainStatus && (
              <span className="font-mono text-[11px] text-[#00D4AA]">{trainStatus}</span>
            )}
            <Button
              size="sm"
              variant="secondary"
              className="h-7 gap-1 px-2.5 text-[11px]"
              onClick={() => trainModelMutation.mutate()}
              disabled={trainModelMutation.isPending}
            >
              <RefreshCw className={`h-3 w-3 ${trainModelMutation.isPending ? "animate-spin" : ""}`} />
              {trainModelMutation.isPending ? "Training..." : "Train Walk-Forward Model"}
            </Button>
          </div>
        </div>

        {registeredModels.length === 0 ? (
          <p className="text-xs text-[#AAB7C4]">No calibrated models registered yet.</p>
        ) : (
          <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
            {(["train", "validation", "out_of_sample"] as const).map((splitKey) => {
              const latest = registeredModels[0];
              const ev = latest.evaluations[splitKey];
              if (!ev) return null;
              return (
                <div
                  key={splitKey}
                  className="rounded-md border border-[#1E2B45] bg-[#111A2E] p-3 text-xs"
                >
                  <div className="mb-2 flex items-center justify-between">
                    <span className="font-semibold uppercase tracking-wider text-slate-100">
                      {splitKey.replace("_", " ")}
                    </span>
                    <Badge variant={splitKey === "out_of_sample" ? "teal" : "default"}>
                      {latest.version} · n={ev.sample_size}
                    </Badge>
                  </div>
                  <dl className="grid grid-cols-2 gap-y-1 font-mono text-[11px]">
                    <dt className="text-[#AAB7C4]">ROC-AUC</dt>
                    <dd className="text-right text-[#00D4AA]">{ev.roc_auc.toFixed(3)}</dd>
                    <dt className="text-[#AAB7C4]">Brier Score</dt>
                    <dd className="text-right text-slate-100">{ev.brier_score.toFixed(4)}</dd>
                    <dt className="text-[#AAB7C4]">Calibration ECE</dt>
                    <dd className="text-right text-slate-100">{ev.ece.toFixed(4)}</dd>
                    <dt className="text-[#AAB7C4]">Accuracy</dt>
                    <dd className="text-right text-slate-100">{(ev.accuracy * 100).toFixed(1)}%</dd>
                  </dl>
                </div>
              );
            })}
          </div>
        )}
      </section>
    </div>
  );
});
