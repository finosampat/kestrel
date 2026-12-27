import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, RotateCcw, Send, ShieldAlert } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { kestrelApi } from "@/lib/api";
import { formatPrice } from "@/lib/utils";

const CORE_TICKERS = ["AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "TSLA"];

export const PaperTradingPage: React.FC = () => {
  const queryClient = useQueryClient();
  const [symbol, setSymbol] = useState("AAPL");
  const [side, setSide] = useState<"buy" | "sell">("buy");
  const [orderType, setOrderType] = useState<"market" | "limit">("market");
  const [quantity, setQuantity] = useState("10");
  const [limitPrice, setLimitPrice] = useState("");
  const [feedback, setFeedback] = useState<string | null>(null);

  const { data: accounts = [] } = useQuery({
    queryKey: ["paper-accounts"],
    queryFn: kestrelApi.getPaperAccounts,
  });
  const activeAccount = accounts[0];

  const { data: positions = [] } = useQuery({
    queryKey: ["paper-positions", activeAccount?.id],
    queryFn: () => kestrelApi.getPaperPositions(activeAccount?.id),
    enabled: Boolean(activeAccount?.id),
  });

  const { data: trades = [] } = useQuery({
    queryKey: ["paper-trades", activeAccount?.id],
    queryFn: () => kestrelApi.getPaperTrades(activeAccount?.id),
    enabled: Boolean(activeAccount?.id),
  });

  const { data: auditLogs = [] } = useQuery({
    queryKey: ["audit-logs"],
    queryFn: () => kestrelApi.getAuditLogs(15),
  });

  const invalidatePaper = () => {
    queryClient.invalidateQueries({ queryKey: ["paper-accounts"] });
    queryClient.invalidateQueries({ queryKey: ["paper-positions"] });
    queryClient.invalidateQueries({ queryKey: ["paper-trades"] });
    queryClient.invalidateQueries({ queryKey: ["audit-logs"] });
  };

  const orderMutation = useMutation({
    mutationFn: (payload: {
      symbol: string;
      side: "buy" | "sell";
      order_type: "market" | "limit";
      quantity: number;
      limit_price?: number;
      account_id?: number;
    }) => kestrelApi.submitPaperOrder(payload),
    onSuccess: (res) => {
      setFeedback(
        `${res.order.side.toUpperCase()} ${res.order.quantity} ${res.order.symbol} — ${res.order.status.toUpperCase()}${
          res.trade ? ` @ ${formatPrice(res.trade.fill_price)}` : ""
        }`
      );
      invalidatePaper();
    },
    onError: (err: Error) => {
      setFeedback(`Order rejected: ${err.message}`);
    },
  });

  const resetMutation = useMutation({
    mutationFn: (accountId: number) => kestrelApi.resetPaperAccount(accountId),
    onSuccess: () => {
      setFeedback("Paper account reset to $100,000.00 virtual cash.");
      invalidatePaper();
    },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const qty = Number(quantity);
    if (!Number.isFinite(qty) || qty <= 0) {
      setFeedback("Enter a valid positive share quantity.");
      return;
    }
    orderMutation.mutate({
      symbol,
      side,
      order_type: orderType,
      quantity: qty,
      limit_price: orderType === "limit" && limitPrice ? Number(limitPrice) : undefined,
      account_id: activeAccount?.id,
    });
  };

  return (
    <div className="flex flex-1 flex-col gap-4 overflow-y-auto p-4 lg:p-5">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-lg font-semibold text-slate-100">
              Paper Trading & Execution Desk
            </h1>
            <Badge variant="amber" className="gap-1">
              <ShieldAlert className="h-3 w-3" />
              SIMULATED PAPER PORTFOLIO
            </Badge>
          </div>
          <p className="mt-0.5 text-xs text-[#AAB7C4]">
            Simulated order routing with slippage/commission modeling, mark-to-market positions, and full audit trail.
          </p>
        </div>

        {activeAccount && (
          <Button
            size="sm"
            variant="secondary"
            className="gap-1.5 text-xs"
            onClick={() => resetMutation.mutate(activeAccount.id)}
            disabled={resetMutation.isPending}
          >
            <RotateCcw className="h-3.5 w-3.5" />
            Reset $100k Portfolio
          </Button>
        )}
      </div>

      {/* Disclaimer */}
      <div className="flex items-start gap-2.5 rounded-lg border border-[#F0B44D]/35 bg-[#F0B44D]/10 px-3.5 py-2.5 text-xs text-[#F0B44D]">
        <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
        <span>
          {activeAccount?.disclaimer ??
            "Paper trading executes simulated orders against historical/simulated or delayed market prices with virtual cash only. Paper performance does not guarantee live brokerage execution or future results."}
        </span>
      </div>

      {/* KPI Strip */}
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <div className="rounded-lg border border-[#1E2B45] bg-[#111A2E] p-3.5">
          <div className="text-[11px] uppercase tracking-wider text-[#AAB7C4]">Total Equity</div>
          <div className="mt-1 font-mono text-xl font-bold text-slate-100">
            {formatPrice(activeAccount?.equity ?? 100000)}
          </div>
        </div>
        <div className="rounded-lg border border-[#1E2B45] bg-[#111A2E] p-3.5">
          <div className="text-[11px] uppercase tracking-wider text-[#AAB7C4]">Cash Balance</div>
          <div className="mt-1 font-mono text-xl font-bold text-[#00D4AA]">
            {formatPrice(activeAccount?.cash_balance ?? 100000)}
          </div>
        </div>
        <div className="rounded-lg border border-[#1E2B45] bg-[#111A2E] p-3.5">
          <div className="text-[11px] uppercase tracking-wider text-[#AAB7C4]">Positions Value</div>
          <div className="mt-1 font-mono text-xl font-bold text-slate-100">
            {formatPrice(activeAccount?.positions_value ?? 0)}
          </div>
        </div>
        <div className="rounded-lg border border-[#1E2B45] bg-[#111A2E] p-3.5">
          <div className="text-[11px] uppercase tracking-wider text-[#AAB7C4]">Unrealized P&amp;L</div>
          <div
            className={`mt-1 font-mono text-xl font-bold ${
              (activeAccount?.unrealized_pnl ?? 0) >= 0 ? "text-[#16C784]" : "text-[#EA3943]"
            }`}
          >
            {(activeAccount?.unrealized_pnl ?? 0) >= 0 ? "+" : ""}
            {formatPrice(activeAccount?.unrealized_pnl ?? 0)} (
            {(activeAccount?.total_return_pct ?? 0).toFixed(2)}%)
          </div>
        </div>
      </div>

      {/* Main Grid: Order Ticket + Open Positions */}
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-12">
        {/* Order Ticket */}
        <section className="rounded-lg border border-[#1E2B45] bg-[#0F172A] p-4 xl:col-span-4">
          <h2 className="mb-3 text-xs font-semibold uppercase tracking-wider text-[#00D4AA]">
            Paper Order Ticket
          </h2>
          <form onSubmit={handleSubmit} className="space-y-3 text-xs">
            <div>
              <label className="mb-1 block text-[11px] text-[#AAB7C4]">Symbol</label>
              <select
                value={symbol}
                onChange={(e) => setSymbol(e.target.value)}
                className="w-full rounded border border-[#1E2B45] bg-[#0B1220] px-2.5 py-2 font-mono text-xs text-slate-100 focus:border-[#00D4AA] focus:outline-none"
              >
                {CORE_TICKERS.map((t) => (
                  <option key={t} value={t}>
                    {t}
                  </option>
                ))}
              </select>
            </div>

            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                onClick={() => setSide("buy")}
                className={`rounded border py-1.5 font-semibold transition-colors ${
                  side === "buy"
                    ? "border-[#16C784] bg-[#16C784]/20 text-[#16C784]"
                    : "border-[#1E2B45] bg-[#0B1220] text-[#AAB7C4]"
                }`}
              >
                BUY
              </button>
              <button
                type="button"
                onClick={() => setSide("sell")}
                className={`rounded border py-1.5 font-semibold transition-colors ${
                  side === "sell"
                    ? "border-[#EA3943] bg-[#EA3943]/20 text-[#EA3943]"
                    : "border-[#1E2B45] bg-[#0B1220] text-[#AAB7C4]"
                }`}
              >
                SELL
              </button>
            </div>

            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="mb-1 block text-[11px] text-[#AAB7C4]">Order Type</label>
                <select
                  value={orderType}
                  onChange={(e) => setOrderType(e.target.value as "market" | "limit")}
                  className="w-full rounded border border-[#1E2B45] bg-[#0B1220] px-2.5 py-2 text-xs text-slate-100"
                >
                  <option value="market">Market</option>
                  <option value="limit">Limit</option>
                </select>
              </div>
              <div>
                <label className="mb-1 block text-[11px] text-[#AAB7C4]">Quantity (Shares)</label>
                <input
                  type="number"
                  min="1"
                  step="1"
                  value={quantity}
                  onChange={(e) => setQuantity(e.target.value)}
                  className="w-full rounded border border-[#1E2B45] bg-[#0B1220] px-2.5 py-2 font-mono text-xs text-slate-100"
                />
              </div>
            </div>

            {orderType === "limit" && (
              <div>
                <label className="mb-1 block text-[11px] text-[#AAB7C4]">Limit Price ($)</label>
                <input
                  type="number"
                  step="0.01"
                  value={limitPrice}
                  onChange={(e) => setLimitPrice(e.target.value)}
                  placeholder="e.g. 125.00"
                  className="w-full rounded border border-[#1E2B45] bg-[#0B1220] px-2.5 py-2 font-mono text-xs text-slate-100"
                />
              </div>
            )}

            <Button
              type="submit"
              className="w-full gap-1.5"
              disabled={orderMutation.isPending}
            >
              <Send className="h-3.5 w-3.5" />
              {orderMutation.isPending
                ? "Executing..."
                : `Submit Paper ${side.toUpperCase()} Order`}
            </Button>

            {feedback && (
              <p className="rounded border border-[#1E2B45] bg-[#111A2E] px-2.5 py-2 font-mono text-[11px] text-[#00D4AA]">
                {feedback}
              </p>
            )}
          </form>
        </section>

        {/* Open Positions */}
        <section className="rounded-lg border border-[#1E2B45] bg-[#0F172A] p-4 xl:col-span-8">
          <h2 className="mb-3 text-xs font-semibold uppercase tracking-wider text-[#00D4AA]">
            Open Paper Positions ({positions.length})
          </h2>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-[#1E2B45] text-[11px] text-[#AAB7C4]">
                  <th className="py-2 pr-3">Symbol</th>
                  <th className="py-2 pr-3">Qty</th>
                  <th className="py-2 pr-3">Avg Entry</th>
                  <th className="py-2 pr-3">Mark</th>
                  <th className="py-2 pr-3">Market Value</th>
                  <th className="py-2 pr-3">Unrealized P&amp;L</th>
                  <th className="py-2 text-right">Action</th>
                </tr>
              </thead>
              <tbody>
                {positions.length === 0 ? (
                  <tr>
                    <td colSpan={7} className="py-6 text-center text-[#AAB7C4]">
                      No open paper positions. Submit a buy order to open one.
                    </td>
                  </tr>
                ) : (
                  positions.map((pos) => (
                    <tr key={pos.id} className="border-b border-[#1E2B45]/60 font-mono">
                      <td className="py-2 pr-3 font-semibold text-slate-100">{pos.symbol}</td>
                      <td className="py-2 pr-3 text-slate-200">{pos.quantity}</td>
                      <td className="py-2 pr-3 text-slate-200">{formatPrice(pos.avg_entry_price)}</td>
                      <td className="py-2 pr-3 text-slate-200">{formatPrice(pos.mark_price)}</td>
                      <td className="py-2 pr-3 text-slate-100">{formatPrice(pos.market_value)}</td>
                      <td
                        className={`py-2 pr-3 font-semibold ${
                          pos.unrealized_pnl >= 0 ? "text-[#16C784]" : "text-[#EA3943]"
                        }`}
                      >
                        {pos.unrealized_pnl >= 0 ? "+" : ""}
                        {formatPrice(pos.unrealized_pnl)} ({pos.unrealized_pnl_pct.toFixed(2)}%)
                      </td>
                      <td className="py-2 text-right">
                        <Button
                          size="sm"
                          variant="secondary"
                          className="h-6 px-2 text-[10px]"
                          onClick={() =>
                            orderMutation.mutate({
                              symbol: pos.symbol,
                              side: "sell",
                              order_type: "market",
                              quantity: pos.quantity,
                              account_id: activeAccount?.id,
                            })
                          }
                        >
                          Close
                        </Button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </section>
      </div>

      {/* Bottom Grid: Simulated Trade Ledger + Audit Log */}
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-12">
        <section className="rounded-lg border border-[#1E2B45] bg-[#0F172A] p-4 xl:col-span-7">
          <h2 className="mb-3 text-xs font-semibold uppercase tracking-wider text-[#00D4AA]">
            Simulated Trade Ledger ({trades.length})
          </h2>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-[#1E2B45] text-[11px] text-[#AAB7C4]">
                  <th className="py-1.5 pr-3">Filled At</th>
                  <th className="py-1.5 pr-3">Symbol</th>
                  <th className="py-1.5 pr-3">Side</th>
                  <th className="py-1.5 pr-3">Qty</th>
                  <th className="py-1.5 pr-3">Fill Price</th>
                  <th className="py-1.5">Commission</th>
                </tr>
              </thead>
              <tbody>
                {trades.slice(0, 15).map((t) => (
                  <tr key={t.id} className="border-b border-[#1E2B45]/50 font-mono text-[11px]">
                    <td className="py-1.5 pr-3 text-[#AAB7C4]">{t.filled_at.slice(0, 19).replace("T", " ")}</td>
                    <td className="py-1.5 pr-3 font-semibold text-slate-100">{t.symbol}</td>
                    <td className="py-1.5 pr-3">
                      <Badge variant={t.side === "buy" ? "bullish" : "bearish"}>
                        {t.side.toUpperCase()}
                      </Badge>
                    </td>
                    <td className="py-1.5 pr-3 text-slate-200">{t.quantity}</td>
                    <td className="py-1.5 pr-3 text-slate-100">{formatPrice(t.fill_price)}</td>
                    <td className="py-1.5 text-[#AAB7C4]">{formatPrice(t.commission)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <section className="rounded-lg border border-[#1E2B45] bg-[#0F172A] p-4 xl:col-span-5">
          <h2 className="mb-3 text-xs font-semibold uppercase tracking-wider text-[#00D4AA]">
            Governance &amp; Audit Trail ({auditLogs.length})
          </h2>
          <div className="flex max-h-64 flex-col gap-2 overflow-y-auto">
            {auditLogs.map((log) => (
              <div
                key={log.id}
                className="rounded border border-[#1E2B45] bg-[#111A2E] px-2.5 py-2 font-mono text-[10px]"
              >
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-[#00D4AA]">{log.action}</span>
                  <span className="text-[#AAB7C4]">{log.created_at.slice(0, 19).replace("T", " ")}</span>
                </div>
                <div className="mt-0.5 text-[#AAB7C4]">
                  {log.entity_type} #{log.entity_id} · {JSON.stringify(log.payload)}
                </div>
              </div>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
};
