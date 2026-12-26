import React, { useState } from "react";
import { Plus, Search, X } from "lucide-react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { kestrelApi } from "@/lib/api";
import { cn, formatPct, formatPrice } from "@/lib/utils";
import { useDashboardStore } from "@/store/useDashboardStore";
import { Quote, TIMEFRAMES, Watchlist } from "@/types/market";

interface WatchlistSidebarProps {
  watchlist?: Watchlist;
  liveQuotes: Record<string, Quote>;
}

export const WatchlistSidebar: React.FC<WatchlistSidebarProps> = ({
  watchlist,
  liveQuotes,
}) => {
  const queryClient = useQueryClient();
  const {
    selectedSymbol,
    setSelectedSymbol,
    timeframe,
    setTimeframe,
    directionFilter,
    setDirectionFilter,
  } = useDashboardStore();
  const [searchQuery, setSearchQuery] = useState("");

  const { data: searchResults = [] } = useQuery({
    queryKey: ["symbols-search", searchQuery],
    queryFn: () => kestrelApi.searchSymbols(searchQuery),
    enabled: searchQuery.trim().length >= 1,
  });

  const addMutation = useMutation({
    mutationFn: (ticker: string) =>
      kestrelApi.addSymbolToWatchlist(watchlist!.id, ticker),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["watchlists"] });
      setSearchQuery("");
    },
  });

  const removeMutation = useMutation({
    mutationFn: (ticker: string) =>
      kestrelApi.removeSymbolFromWatchlist(watchlist!.id, ticker),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["watchlists"] });
    },
  });

  return (
    <aside className="flex w-full flex-col gap-3 border-r border-[#1E2B45] bg-[#0B1220] p-3 lg:w-64 lg:shrink-0">
      {/* Watchlist Header & S&P 500 Search */}
      <div className="flex flex-col gap-2">
        <div className="flex items-center justify-between">
          <h2 className="text-[11px] font-semibold uppercase tracking-wider text-[#AAB7C4]">
            {watchlist?.name ?? "Watchlist"}
          </h2>
          <span className="text-[10px] font-mono text-[#AAB7C4]/70">
            {watchlist?.items.length ?? 0} symbols
          </span>
        </div>

        <div className="relative">
          <Search className="pointer-events-none absolute left-2.5 top-2 h-3.5 w-3.5 text-[#AAB7C4]" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Add S&P 500 ticker..."
            aria-label="Search S&P 500 symbols"
            className="w-full rounded-md border border-[#1E2B45] bg-[#111A2E] py-1.5 pl-8 pr-2 text-xs text-slate-100 placeholder-[#AAB7C4]/60 focus:border-[#00D4AA] focus:outline-none"
          />
          {searchQuery.trim().length > 0 && searchResults.length > 0 && (
            <div className="absolute left-0 right-0 top-9 z-30 max-h-48 overflow-y-auto rounded-md border border-[#1E2B45] bg-[#111A2E] shadow-xl">
              {searchResults.map((sym) => (
                <button
                  key={sym.ticker}
                  type="button"
                  onClick={() => {
                    if (watchlist) addMutation.mutate(sym.ticker);
                    setSelectedSymbol(sym.ticker);
                  }}
                  className="flex w-full items-center justify-between px-2.5 py-1.5 text-left text-xs hover:bg-[#162138]"
                >
                  <div>
                    <span className="font-mono font-semibold text-slate-100">{sym.ticker}</span>
                    <span className="ml-2 text-[11px] text-[#AAB7C4] truncate">{sym.name}</span>
                  </div>
                  <Plus className="h-3.5 w-3.5 text-[#00D4AA]" />
                </button>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Watchlist Items */}
      <div className="flex max-h-72 flex-col gap-1 overflow-y-auto lg:max-h-[340px]">
        {(watchlist?.items ?? []).map((item) => {
          const q = liveQuotes[item.ticker] ?? item.quote;
          const isSelected = selectedSymbol === item.ticker;
          const pct = q?.change_pct ?? 0;
          const isUp = pct >= 0;

          return (
            <div
              key={item.ticker}
              onClick={() => setSelectedSymbol(item.ticker)}
              role="button"
              tabIndex={0}
              onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") setSelectedSymbol(item.ticker);
              }}
              className={cn(
                "group flex items-center justify-between rounded-md border px-2.5 py-2 transition-colors cursor-pointer",
                isSelected
                  ? "border-[#00D4AA]/60 bg-[#162138]"
                  : "border-transparent bg-[#111A2E]/60 hover:border-[#1E2B45] hover:bg-[#111A2E]"
              )}
            >
              <div className="min-w-0">
                <div className="flex items-center gap-1.5">
                  <span className="font-mono text-xs font-bold text-slate-100">
                    {item.ticker}
                  </span>
                </div>
                <p className="truncate text-[10px] text-[#AAB7C4]">{item.name}</p>
              </div>
              <div className="flex items-center gap-2 text-right">
                <div>
                  <div className="font-mono text-xs font-medium text-slate-100">
                    {formatPrice(q?.last_price)}
                  </div>
                  <div
                    className={cn(
                      "font-mono text-[10px] font-semibold",
                      isUp ? "text-[#16C784]" : "text-[#EA3943]"
                    )}
                  >
                    {formatPct(pct)}
                  </div>
                </div>
                {watchlist && watchlist.items.length > 1 && (
                  <button
                    type="button"
                    aria-label={`Remove ${item.ticker}`}
                    onClick={(e) => {
                      e.stopPropagation();
                      removeMutation.mutate(item.ticker);
                    }}
                    className="opacity-0 group-hover:opacity-100 text-[#AAB7C4] hover:text-slate-100 transition-opacity"
                  >
                    <X className="h-3 w-3" />
                  </button>
                )}
              </div>
            </div>
          );
        })}
      </div>

      {/* Timeframe Quick Selector */}
      <div className="border-t border-[#1E2B45] pt-3">
        <h3 className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-[#AAB7C4]">
          Timeframe
        </h3>
        <div className="grid grid-cols-4 gap-1">
          {TIMEFRAMES.map((tf) => (
            <button
              key={tf}
              type="button"
              onClick={() => setTimeframe(tf)}
              className={cn(
                "rounded border py-1 font-mono text-[11px] font-medium transition-colors",
                timeframe === tf
                  ? "border-[#00D4AA] bg-[#00D4AA]/15 text-[#00D4AA]"
                  : "border-[#1E2B45] bg-[#111A2E] text-[#AAB7C4] hover:text-slate-100"
              )}
            >
              {tf}
            </button>
          ))}
        </div>
      </div>

      {/* Pattern Direction Filters */}
      <div className="border-t border-[#1E2B45] pt-3">
        <h3 className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-[#AAB7C4]">
          Pattern Filter
        </h3>
        <div className="grid grid-cols-2 gap-1">
          {(["all", "bullish", "bearish", "neutral"] as const).map((dir) => (
            <button
              key={dir}
              type="button"
              onClick={() => setDirectionFilter(dir)}
              className={cn(
                "rounded border px-2 py-1 text-[11px] font-medium capitalize transition-colors",
                directionFilter === dir
                  ? "border-[#00D4AA] bg-[#00D4AA]/15 text-[#00D4AA]"
                  : "border-[#1E2B45] bg-[#111A2E] text-[#AAB7C4] hover:text-slate-100"
              )}
            >
              {dir}
            </button>
          ))}
        </div>
      </div>
    </aside>
  );
};
