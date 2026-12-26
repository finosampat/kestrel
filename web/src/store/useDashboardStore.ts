import { create } from "zustand";
import { Timeframe } from "@/types/market";

export interface OverlayState {
  ema9: boolean;
  ema21: boolean;
  ema50: boolean;
  ema200: boolean;
  bb: boolean;
  vwap: boolean;
}

interface DashboardState {
  selectedSymbol: string;
  timeframe: Timeframe;
  directionFilter: "all" | "bullish" | "bearish" | "neutral";
  selectedPatternSlug: string | null;
  rightTab: "signals" | "analysis" | "rules";
  overlays: OverlayState;
  setSelectedSymbol: (symbol: string) => void;
  setTimeframe: (tf: Timeframe) => void;
  setDirectionFilter: (dir: "all" | "bullish" | "bearish" | "neutral") => void;
  setSelectedPatternSlug: (slug: string | null) => void;
  setRightTab: (tab: "signals" | "analysis" | "rules") => void;
  toggleOverlay: (key: keyof OverlayState) => void;
}

export const useDashboardStore = create<DashboardState>((set) => ({
  selectedSymbol: "AAPL",
  timeframe: "1d",
  directionFilter: "all",
  selectedPatternSlug: null,
  rightTab: "signals",
  overlays: {
    ema9: true,
    ema21: true,
    ema50: false,
    ema200: false,
    bb: false,
    vwap: false,
  },
  setSelectedSymbol: (selectedSymbol) => set({ selectedSymbol }),
  setTimeframe: (timeframe) => set({ timeframe }),
  setDirectionFilter: (directionFilter) => set({ directionFilter }),
  setSelectedPatternSlug: (selectedPatternSlug) => set({ selectedPatternSlug }),
  setRightTab: (rightTab) => set({ rightTab }),
  toggleOverlay: (key) =>
    set((state) => ({
      overlays: { ...state.overlays, [key]: !state.overlays[key] },
    })),
}));
