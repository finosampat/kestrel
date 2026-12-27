import React from "react";
import { Activity, Radio, ShieldAlert, User } from "lucide-react";
import { KestrelLogo } from "@/components/layout/KestrelLogo";
import { Badge } from "@/components/ui/badge";
import { MarketStatus } from "@/types/market";

interface TopBarProps {
  status?: MarketStatus;
  wsConnected: boolean;
  activeView?: "workstation" | "backtesting";
  onNavigate?: (view: "workstation" | "backtesting") => void;
}

export const TopBar: React.FC<TopBarProps> = ({
  status,
  wsConnected,
  activeView = "workstation",
  onNavigate,
}) => {
  const isSimulated = status?.is_simulated ?? true;

  return (
    <header className="flex h-14 items-center justify-between border-b border-[#1E2B45] bg-[#0B1220] px-4">
      <div className="flex items-center gap-5">
        <KestrelLogo />
        <div className="hidden h-5 w-px bg-[#1E2B45] md:block" />
        <nav className="hidden items-center gap-2 md:flex">
          <button
            type="button"
            onClick={() => onNavigate?.("workstation")}
            className={`rounded-md px-2.5 py-1 text-xs font-medium transition-colors ${
              activeView === "workstation"
                ? "bg-[#162138] text-[#00D4AA] border border-[#00D4AA]/30"
                : "text-[#AAB7C4] hover:text-slate-100 hover:bg-[#111A2E]"
            }`}
          >
            Workstation
          </button>
          <button
            type="button"
            onClick={() => onNavigate?.("backtesting")}
            className={`rounded-md px-2.5 py-1 text-xs font-medium transition-colors ${
              activeView === "backtesting"
                ? "bg-[#162138] text-[#00D4AA] border border-[#00D4AA]/30"
                : "text-[#AAB7C4] hover:text-slate-100 hover:bg-[#111A2E]"
            }`}
          >
            Backtesting
          </button>
          <span
            className="rounded-md px-2.5 py-1 text-xs font-medium text-[#AAB7C4]/60 cursor-not-allowed"
            title="Scheduled for Phase 4"
          >
            Learning (Phase 4)
          </span>
          <span
            className="rounded-md px-2.5 py-1 text-xs font-medium text-[#AAB7C4]/60 cursor-not-allowed"
            title="Scheduled for Phase 6"
          >
            Paper Trading (Phase 6)
          </span>
        </nav>
      </div>

      <div className="flex items-center gap-3">
        {isSimulated && (
          <Badge variant="amber" className="gap-1.5" data-testid="simulated-data-badge">
            <ShieldAlert className="h-3 w-3" />
            SIMULATED DATA
          </Badge>
        )}

        <div className="hidden items-center gap-1.5 rounded border border-[#1E2B45] bg-[#111A2E] px-2.5 py-1 text-[11px] text-[#AAB7C4] sm:flex">
          <Activity className="h-3.5 w-3.5 text-[#00D4AA]" />
          <span>{status?.provider_name ?? "Deterministic Simulator"}</span>
          <span className="text-[#AAB7C4]/50">·</span>
          <span className="font-mono text-slate-200">{status?.latency_ms ?? 4}ms</span>
        </div>

        <div className="hidden items-center gap-1.5 text-[11px] text-[#AAB7C4] lg:flex">
          <Radio
            className={`h-3.5 w-3.5 ${wsConnected ? "text-[#00D4AA]" : "text-[#F0B44D]"}`}
          />
          <span>{wsConnected ? "WS Live" : "WS Reconnecting"}</span>
        </div>

        <div className="flex items-center gap-1.5 rounded-md border border-[#1E2B45] bg-[#111A2E] px-2.5 py-1 text-xs text-slate-200">
          <User className="h-3.5 w-3.5 text-[#00D4AA]" />
          <span className="hidden sm:inline">demo@kestrel.ai</span>
        </div>
      </div>
    </header>
  );
};
