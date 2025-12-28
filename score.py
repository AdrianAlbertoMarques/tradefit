from dataclasses import dataclass
from typing import Dict, List, Tuple


@dataclass
class ScoreResult:
    symbol: str
    score: int
    label: str
    reasons: List[str]
    warnings: List[str]
    components: Dict[str, int]
    metrics: Dict[str, float]


def label_from_score(score: int) -> str:
    if score >= 70:
        return "GREEN"
    if score >= 45:
        return "YELLOW"
    return "RED"


def clamp_int(x: float, lo: int, hi: int) -> int:
    return max(lo, min(hi, int(round(x))))


# -------------------------
# Componentes del score
# -------------------------

def score_liquidity(dv20: float) -> Tuple[int, str]:
    # dv20: promedio 20 días de (precio * volumen) en USD/día
    if dv20 < 5_000_000:
        return 0, "Liquidez muy baja (DV20 < $5M/día)."
    if dv20 < 10_000_000:
        return 8, "Liquidez baja (DV20 $5–10M/día)."
    if dv20 < 25_000_000:
        return 16, "Liquidez aceptable (DV20 $10–25M/día)."
    if dv20 < 75_000_000:
        return 24, "Buena liquidez (DV20 $25–75M/día)."
    return 30, "Alta liquidez (DV20 > $75M/día)."


def score_volatility(atr14_pct: float) -> Tuple[int, str]:
    """
    Swing: buscamos ATR% suficiente para que haya rango "operable",
    pero sin ser un ticker extremadamente loco.
    """
    pct = atr14_pct * 100.0

    if pct < 1.2:
        return 0, f"Volatilidad muy baja (ATR% {pct:.2f}%)."
    if pct < 2.0:
        return 10, f"Volatilidad moderada (ATR% {pct:.2f}%)."
    if pct < 3.5:
        return 18, f"Volatilidad útil (ATR% {pct:.2f}%)."
    if pct < 7.0:
        return 25, f"Volatilidad alta y útil (ATR% {pct:.2f}%)."
    return 18, f"Volatilidad muy alta (ATR% {pct:.2f}%), más riesgosa para swing."


def score_trend(
    ma20_gt_ma50: bool,
    ma50_gt_ma200: bool,
    slope_ma20: float,
    extended_pct: float
) -> Tuple[int, List[str], List[str]]:
    reasons: List[str] = []
    warnings: List[str] = []

    pts = 0

    if ma20_gt_ma50:
        pts += 8
        reasons.append("MA20 > MA50 (estructura favorable).")
    else:
        warnings.append("MA20 <= MA50 (estructura débil o en rango).")

    if ma50_gt_ma200:
        pts += 6
        reasons.append("MA50 > MA200 (tendencia de fondo favorable).")
    else:
        warnings.append("MA50 <= MA200 (tendencia de fondo no favorable).")

    # slope_ma20: positivo = MA20 subiendo (ej: 0.01 = +1% en ~10 días)
    if slope_ma20 > 0:
        pts += 6
        reasons.append("MA20 con pendiente positiva (momento favorable).")
    elif slope_ma20 < 0:
        warnings.append("MA20 con pendiente negativa (momento débil).")

    # extended_pct: distancia del precio a MA20 (0.06 = 6% arriba)
    if extended_pct > 0.08:
        pts -= 5
        warnings.append("Precio muy extendido sobre MA20 (>8%).")
    elif extended_pct > 0.05:
        pts -= 3
        warnings.append("Precio algo extendido sobre MA20 (>5%).")

    pts = clamp_int(pts, 0, 25)
    return pts, reasons, warnings


def score_risk(gap_risk60: float, chop_level: str) -> Tuple[int, List[str]]:
    pts = 0
    notes: List[str] = []

    # gaps (0–10)
    if gap_risk60 < 0.05:
        pts += 10
        notes.append("Pocos gaps grandes (gapRisk60 < 5%).")
    elif gap_risk60 < 0.12:
        pts += 6
        notes.append("Gaps moderados (gapRisk60 5–12%).")
    else:
        pts += 2
        notes.append("Muchos gaps grandes (gapRisk60 > 12%).")

    # chop (0–10)
    chop_level = chop_level.upper().strip()
    if chop_level == "LOW":
        pts += 10
        notes.append("Bajo 'chop' (movimiento más limpio).")
    elif chop_level == "MED":
        pts += 6
        notes.append("Chop moderado.")
    else:
        pts += 2
        notes.append("Chop alto (serrucho, difícil para swing).")

    pts = clamp_int(pts, 0, 20)
    return pts, notes


# -------------------------
# Evaluación completa
# -------------------------

def evaluate_symbol(symbol: str) -> ScoreResult:
    """
    Baja datos diarios (1 año), calcula métricas y devuelve ScoreResult.
    """
    from data import fetch_daily_ohlcv
    from metrics import compute_metrics

    symbol = symbol.upper().strip()
    df = fetch_daily_ohlcv(symbol, period="1y")
    m = compute_metrics(df)

    liq_pts, liq_reason = score_liquidity(float(m["dv20"]))
    vol_pts, vol_reason = score_volatility(float(m["atr14_pct"]))

    trend_pts, trend_reasons, trend_warnings = score_trend(
        ma20_gt_ma50=bool(m["ma20_gt_ma50"]),
        ma50_gt_ma200=bool(m["ma50_gt_ma200"]),
        slope_ma20=float(m["slope_ma20"]),
        extended_pct=float(m["extended_pct"]),
    )

    risk_pts, risk_notes = score_risk(
        gap_risk60=float(m["gap_risk60"]),
        chop_level=str(m["chop_level"]),
    )

    total = liq_pts + vol_pts + trend_pts + risk_pts
    total = clamp_int(total, 0, 100)

    reasons = [liq_reason, vol_reason] + trend_reasons + risk_notes
    warnings = trend_warnings

    components = {
        "liquidity": liq_pts,
        "volatility": vol_pts,
        "trend": trend_pts,
        "risk": risk_pts,
    }

    metrics_out = {
        "dv20": float(m["dv20"]),
        "atr14_pct": float(m["atr14_pct"]),
        "slope_ma20": float(m["slope_ma20"]),
        "extended_pct": float(m["extended_pct"]),
        "gap_risk60": float(m["gap_risk60"]),
        "last_close": float(m["last_close"]),
    }

    return ScoreResult(
        symbol=symbol,
        score=total,
        label=label_from_score(total),
        reasons=reasons,
        warnings=warnings,
        components=components,
        metrics=metrics_out,
    )


# -------------------------
# CLI simple para probar
# -------------------------

if __name__ == "__main__":
    sym = input("Ticker NYSE/Nasdaq (ej: AAPL): ").strip()
    res = evaluate_symbol(sym)

    print("\nRESULTADO")
    print(f"{res.symbol} -> Score {res.score} ({res.label})")

    print("\nRazones:")
    for r in res.reasons:
        print(f"- {r}")

    if res.warnings:
        print("\nAdvertencias:")
        for w in res.warnings:
            print(f"- {w}")

    print("\nComponentes:", res.components)
    print("Métricas (debug):", res.metrics)
