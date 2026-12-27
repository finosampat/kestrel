"""Tool-grounded AI narrative synthesizer.

Strictly for narrative synthesis grounded in deterministic indicator, pattern, signal,
and calibrated ML outputs. NEVER performs candlestick pattern detection and NEVER
fabricates prices.
"""

from __future__ import annotations

import hashlib

AI_NARRATIVE_DISCLAIMER = (
    "Tool-grounded narrative synthesized exclusively from deterministic indicators, "
    "rule-based candlestick detections, and calibrated historical statistics. "
    "Not financial advice and not a guarantee of future results."
)

GROUNDED_MODEL_NAME = "kestrel-grounded-synthesizer-v1"


def synthesize_grounded_explanation(
    symbol: str,
    timeframe: str,
    is_simulated: bool,
    source_code: str,
    latest_bar: dict | None,
    latest_indicator: dict | None,
    recent_detections: list[dict],
    active_signals: list[dict],
    ml_score: dict | None,
    knowledge_sources: list[dict],
    question: str = "",
) -> dict:
    """Build a strictly grounded narrative brief citing only verified deterministic inputs."""
    prompt_fingerprint = hashlib.sha256(
        f"{symbol}|{timeframe}|{source_code}|{question.strip()}".encode()
    ).hexdigest()

    bullish_factors: list[str] = []
    bearish_risks: list[str] = []
    citations: list[dict] = [
        {"title": ks["title"], "source_type": ks["source_type"], "uri": ks.get("uri", "")}
        for ks in knowledge_sources
    ]

    close_px = latest_bar.get("close") if latest_bar else None
    bar_ts = latest_bar.get("timestamp") if latest_bar else "N/A"

    if latest_indicator:
        rsi = latest_indicator.get("rsi_14")
        macd_hist = latest_indicator.get("macd_hist")
        ema9 = latest_indicator.get("ema_9")
        ema21 = latest_indicator.get("ema_21")
        rvol = latest_indicator.get("relative_volume")
        adx = latest_indicator.get("adx_14")

        if rsi is not None:
            if rsi < 40:
                bullish_factors.append(f"RSI(14) at {rsi:.1f} indicates oversold/mean-reversion zone.")
            elif rsi > 65:
                bearish_risks.append(f"RSI(14) at {rsi:.1f} indicates stretched/overbought momentum.")
            else:
                bullish_factors.append(f"RSI(14) at {rsi:.1f} sits in neutral momentum territory.")

        if ema9 is not None and ema21 is not None:
            if ema9 > ema21:
                bullish_factors.append(f"Short-term trend aligned bullish: EMA(9) ${ema9:.2f} > EMA(21) ${ema21:.2f}.")
            else:
                bearish_risks.append(f"Short-term trend tilted bearish: EMA(9) ${ema9:.2f} < EMA(21) ${ema21:.2f}.")

        if macd_hist is not None:
            if macd_hist > 0:
                bullish_factors.append(f"MACD histogram positive ({macd_hist:+.3f}).")
            else:
                bearish_risks.append(f"MACD histogram negative ({macd_hist:+.3f}).")

        if rvol is not None and rvol >= 1.25:
            bullish_factors.append(f"Elevated participation with RVOL={rvol:.2f}x 20-bar average.")
        if adx is not None and adx < 18:
            bearish_risks.append(f"ADX(14) at {adx:.1f} signals weak/sideways trend conviction.")

    for det in recent_detections[:3]:
        msg = (
            f"Deterministic rule detected {det['pattern_name']} ({det['direction']}) "
            f"at {str(det['candle_timestamp'])[:10]} (rule v{det.get('rule_version_number', 1)}, "
            f"conf {int(float(det['confidence']) * 100)}%)."
        )
        if det["direction"] == "bullish":
            bullish_factors.append(msg)
        else:
            bearish_risks.append(msg)

    lead_signal = active_signals[0] if active_signals else None
    signal_sentence = ""
    if lead_signal:
        signal_sentence = (
            f" Most recent deterministic signal is {lead_signal['direction'].upper()} "
            f"({lead_signal.get('pattern_name', 'pattern')}) with entry ${float(lead_signal['entry_price']):.2f}, "
            f"stop ${float(lead_signal['stop_loss']):.2f}, target ${float(lead_signal['target_price']):.2f} "
            f"(R:R {float(lead_signal['risk_reward']):.2f})."
        )

    ml_sentence = ""
    if ml_score is not None:
        prob_pct = float(ml_score["calibrated_probability"]) * 100.0
        ml_sentence = f" Calibrated walk-forward ML ranking probability: {prob_pct:.1f}% (historical research estimate only)."

    prov_tag = "SIMULATED DATA" if is_simulated else f"LIVE FEED ({source_code})"
    price_part = f"last close ${float(close_px):.2f} ({bar_ts[:10]})" if close_px is not None else "no bar close available"
    summary = (
        f"[{prov_tag}] Grounded technical brief for {symbol} ({timeframe}) at {price_part}."
        f"{signal_sentence}{ml_sentence}"
    )
    if question.strip():
        summary += f" Research focus: \"{question.strip()}\"."

    return {
        "symbol": symbol,
        "timeframe": timeframe,
        "is_simulated": is_simulated,
        "source_code": source_code,
        "model_name": GROUNDED_MODEL_NAME,
        "prompt_hash": prompt_fingerprint,
        "summary": summary,
        "bullish_factors": bullish_factors or ["No strong deterministic bullish confluence on latest bar."],
        "bearish_risks": bearish_risks or ["No strong deterministic bearish risk flags on latest bar."],
        "ml_score": ml_score,
        "citations": citations,
        "disclaimer": AI_NARRATIVE_DISCLAIMER,
    }
