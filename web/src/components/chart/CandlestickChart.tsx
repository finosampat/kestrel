import React, { useEffect, useRef, useState } from "react";
import {
  ColorType,
  CrosshairMode,
  IChartApi,
  ISeriesApi,
  SeriesMarker,
  Time,
  UTCTimestamp,
  createChart,
} from "lightweight-charts";
import { Candle, DetectedPattern, IndicatorPoint } from "@/types/market";
import { OverlayState } from "@/store/useDashboardStore";
import { formatPrice, formatVolume } from "@/lib/utils";

interface CandlestickChartProps {
  symbol: string;
  bars: Candle[];
  indicators: IndicatorPoint[];
  detections: DetectedPattern[];
  overlays: OverlayState;
}

export const CandlestickChart: React.FC<CandlestickChartProps> = ({
  symbol,
  bars,
  indicators,
  detections,
  overlays,
}) => {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const candleSeriesRef = useRef<ISeriesApi<"Candlestick"> | null>(null);
  const volumeSeriesRef = useRef<ISeriesApi<"Histogram"> | null>(null);
  const overlaySeriesRef = useRef<Record<string, ISeriesApi<"Line">>>({});

  const [hovered, setHovered] = useState<Candle | null>(null);

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;

    const chart = createChart(el, {
      layout: {
        background: { type: ColorType.Solid, color: "#0B1220" },
        textColor: "#AAB7C4",
        fontFamily: "Inter, system-ui, sans-serif",
      },
      grid: {
        vertLines: { color: "#162138" },
        horzLines: { color: "#162138" },
      },
      crosshair: {
        mode: CrosshairMode.Normal,
        vertLine: { color: "#00D4AA", width: 1, style: 2, labelBackgroundColor: "#111A2E" },
        horzLine: { color: "#00D4AA", width: 1, style: 2, labelBackgroundColor: "#111A2E" },
      },
      rightPriceScale: {
        borderColor: "#1E2B45",
      },
      timeScale: {
        borderColor: "#1E2B45",
        timeVisible: true,
        secondsVisible: false,
      },
      width: el.clientWidth || 800,
      height: el.clientHeight || 460,
    });

    const candleSeries = chart.addCandlestickSeries({
      upColor: "#16C784",
      downColor: "#EA3943",
      borderUpColor: "#16C784",
      borderDownColor: "#EA3943",
      wickUpColor: "#16C784",
      wickDownColor: "#EA3943",
    });

    const volumeSeries = chart.addHistogramSeries({
      priceFormat: { type: "volume" },
      priceScaleId: "volume",
    });
    chart.priceScale("volume").applyOptions({
      scaleMargins: { top: 0.8, bottom: 0 },
    });

    chartRef.current = chart;
    candleSeriesRef.current = candleSeries;
    volumeSeriesRef.current = volumeSeries;

    const ro = new ResizeObserver(() => {
      if (containerRef.current && chartRef.current) {
        chartRef.current.applyOptions({
          width: containerRef.current.clientWidth,
          height: containerRef.current.clientHeight,
        });
      }
    });
    ro.observe(el);

    return () => {
      ro.disconnect();
      overlaySeriesRef.current = {};
      chart.remove();
      chartRef.current = null;
      candleSeriesRef.current = null;
      volumeSeriesRef.current = null;
    };
  }, []);

  useEffect(() => {
    const candleSeries = candleSeriesRef.current;
    const volumeSeries = volumeSeriesRef.current;
    const chart = chartRef.current;
    if (!candleSeries || !volumeSeries || !chart || bars.length === 0) return;

    const candleData = bars.map((b) => ({
      time: b.time as UTCTimestamp,
      open: b.open,
      high: b.high,
      low: b.low,
      close: b.close,
    }));

    const volumeData = bars.map((b) => ({
      time: b.time as UTCTimestamp,
      value: b.volume,
      color: b.close >= b.open ? "rgba(22, 199, 132, 0.32)" : "rgba(234, 57, 67, 0.32)",
    }));

    candleSeries.setData(candleData);
    volumeSeries.setData(volumeData);

    // Map time -> Candle for crosshair OHLCV readout
    const byTime = new Map<number, Candle>();
    for (const b of bars) byTime.set(b.time, b);

    const handleCrosshair = (param: { time?: Time }) => {
      if (typeof param.time === "number") {
        setHovered(byTime.get(param.time) ?? null);
      } else {
        setHovered(null);
      }
    };
    chart.subscribeCrosshairMove(handleCrosshair);
    chart.timeScale().fitContent();

    return () => {
      chart.unsubscribeCrosshairMove(handleCrosshair);
    };
  }, [bars]);

  // Apply pattern markers (bullish below candles, bearish above candles)
  useEffect(() => {
    const candleSeries = candleSeriesRef.current;
    if (!candleSeries) return;
    if (detections.length === 0) {
      candleSeries.setMarkers([]);
      return;
    }

    const sorted = [...detections].sort((a, b) => a.time - b.time);
    const markers: SeriesMarker<Time>[] = sorted.map((d) => {
      const isBull = d.direction === "bullish";
      const isBear = d.direction === "bearish";
      return {
        time: d.time as UTCTimestamp,
        position: isBull ? "belowBar" : "aboveBar",
        color: isBull ? "#16C784" : isBear ? "#EA3943" : "#F0B44D",
        shape: isBull ? "arrowUp" : isBear ? "arrowDown" : "circle",
        text: d.pattern_name,
      };
    });
    candleSeries.setMarkers(markers);
  }, [detections]);

  // Apply indicator line overlays (EMA 9/21/50/200, BB, VWAP)
  useEffect(() => {
    const chart = chartRef.current;
    if (!chart) return;

    // Remove previous overlay series
    for (const key of Object.keys(overlaySeriesRef.current)) {
      try {
        chart.removeSeries(overlaySeriesRef.current[key]);
      } catch {
        // ignore if already removed
      }
    }
    overlaySeriesRef.current = {};

    if (indicators.length === 0) return;

    const addLine = (
      key: string,
      color: string,
      extractor: (pt: IndicatorPoint) => number | null | undefined,
      lineStyle = 0
    ) => {
      const pts = indicators
        .map((pt) => {
          const val = extractor(pt);
          return val !== null && val !== undefined
            ? { time: pt.time as UTCTimestamp, value: val }
            : null;
        })
        .filter((x): x is { time: UTCTimestamp; value: number } => x !== null);
      if (pts.length === 0) return;
      const s = chart.addLineSeries({
        color,
        lineWidth: 1,
        lineStyle,
        priceLineVisible: false,
        lastValueVisible: false,
      });
      s.setData(pts);
      overlaySeriesRef.current[key] = s;
    };

    if (overlays.ema9) addLine("ema9", "#00D4AA", (p) => p.ema_9);
    if (overlays.ema21) addLine("ema21", "#F0B44D", (p) => p.ema_21);
    if (overlays.ema50) addLine("ema50", "#60A5FA", (p) => p.ema_50);
    if (overlays.ema200) addLine("ema200", "#C084FC", (p) => p.ema_200);
    if (overlays.vwap) addLine("vwap", "#AAB7C4", (p) => p.vwap, 2);
    if (overlays.bb) {
      addLine("bb_upper", "rgba(170, 183, 196, 0.5)", (p) => p.bb_upper, 2);
      addLine("bb_middle", "rgba(170, 183, 196, 0.35)", (p) => p.bb_middle, 1);
      addLine("bb_lower", "rgba(170, 183, 196, 0.5)", (p) => p.bb_lower, 2);
    }
  }, [indicators, overlays]);

  const activeBar = hovered ?? (bars.length > 0 ? bars[bars.length - 1] : null);

  return (
    <div className="relative flex flex-1 flex-col overflow-hidden rounded-lg border border-[#1E2B45] bg-[#0B1220]">
      {/* OHLCV Crosshair Legend */}
      <div className="flex flex-wrap items-center gap-3 border-b border-[#1E2B45]/80 bg-[#111A2E]/70 px-3 py-1.5 font-mono text-[11px] text-[#AAB7C4]">
        <span className="font-semibold text-slate-100">{symbol}</span>
        {activeBar && (
          <>
            <span>
              O <strong className="text-slate-200">{formatPrice(activeBar.open)}</strong>
            </span>
            <span>
              H <strong className="text-slate-200">{formatPrice(activeBar.high)}</strong>
            </span>
            <span>
              L <strong className="text-slate-200">{formatPrice(activeBar.low)}</strong>
            </span>
            <span>
              C{" "}
              <strong
                className={
                  activeBar.close >= activeBar.open ? "text-[#16C784]" : "text-[#EA3943]"
                }
              >
                {formatPrice(activeBar.close)}
              </strong>
            </span>
            <span>
              Vol <strong className="text-slate-200">{formatVolume(activeBar.volume)}</strong>
            </span>
          </>
        )}
      </div>

      <div
        ref={containerRef}
        className="h-[440px] w-full flex-1 min-h-[360px]"
        data-testid="candlestick-chart-container"
      />
    </div>
  );
};
