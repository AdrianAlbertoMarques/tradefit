import numpy as np
import pandas as pd


def sma(series: pd.Series, n: int) -> pd.Series:
    """Simple Moving Average."""
    return series.rolling(n).mean()


def atr(df: pd.DataFrame, n: int = 14) -> pd.Series:
    """
    ATR clásico usando True Range:
    TR = max(High-Low, abs(High-prevClose), abs(Low-prevClose))
    """
    high = df["High"]
    low = df["Low"]
    close = df["Close"]
    prev_close = close.shift(1)

    tr = pd.concat(
        [
            (high - low),
            (high - prev_close).abs(),
            (low - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)

    return tr.rolling(n).mean()


def _to_float(x) -> float:
    """
    Convierte a float de forma robusta aunque venga como Series de 1 elemento.
    """
    if isinstance(x, pd.Series):
        return float(x.iloc[0])
    return float(x)


def compute_metrics(df: pd.DataFrame) -> dict:
    """
    df: OHLCV diario con columnas Open/High/Low/Close/Volume, index fecha.
    Devuelve métricas necesarias para el score swing.
    """
    if df is None or df.empty:
        raise ValueError("DataFrame vacío: no hay datos para calcular métricas.")

    # Para MA200 y ventanas, necesitamos ~1 año de datos
    if len(df) < 220:
        raise ValueError("Necesito ~1 año de datos (mínimo ~220 días hábiles).")

    close = df["Close"]
    vol = df["Volume"]

    # 1) Liquidez: dollar volume promedio 20 días
    dv = close * vol  # dollar volume diario
    dv20 = _to_float(dv.tail(20).mean())

    # 2) Volatilidad: ATR14% (ATR/Precio)
    atr14 = atr(df, 14)
    atr14_last = _to_float(atr14.iloc[-1])
    last_close = _to_float(close.iloc[-1])
    atr14_pct = atr14_last / last_close if last_close != 0 else 0.0

    # 3) Tendencia/estructura: MAs + pendiente MA20
    ma20 = sma(close, 20)
    ma50 = sma(close, 50)
    ma200 = sma(close, 200)

    ma20_last = _to_float(ma20.iloc[-1])
    ma50_last = _to_float(ma50.iloc[-1])
    ma200_last = _to_float(ma200.iloc[-1])

    ma20_gt_ma50 = ma20_last > ma50_last
    ma50_gt_ma200 = ma50_last > ma200_last

    # Pendiente de MA20: cambio relativo en 10 días
    ma20_prev = _to_float(ma20.iloc[-11])
    slope_ma20 = (ma20_last / ma20_prev) - 1.0 if ma20_prev != 0 else 0.0

    # Extensión: distancia del precio a MA20
    extended_pct = (last_close / ma20_last) - 1.0 if ma20_last != 0 else 0.0

    # 4) Riesgo de gaps: % de días (últimos 60) con gap absoluto > 3%
    open_ = df["Open"]
    prev_close = close.shift(1)
    gap_pct = (open_ / prev_close - 1.0).abs()
    gap_risk60 = _to_float((gap_pct.tail(60) > 0.03).mean())

    # 5) "Chop" proxy 60: frecuencia de cambios de dirección del close (sube/baja)
    delta = close.diff()
    sign = np.sign(delta)
    sign_change = (sign * sign.shift(1) < 0).astype(int)  # cambio de signo (sube→baja o baja→sube)
    chop60 = _to_float(sign_change.tail(60).mean())  # 0..1

    if chop60 < 0.25:
        chop_level = "LOW"
    elif chop60 < 0.40:
        chop_level = "MED"
    else:
        chop_level = "HIGH"

    return {
        "dv20": dv20,
        "atr14_pct": atr14_pct,
        "ma20_gt_ma50": ma20_gt_ma50,
        "ma50_gt_ma200": ma50_gt_ma200,
        "slope_ma20": slope_ma20,
        "extended_pct": extended_pct,
        "gap_risk60": gap_risk60,
        "chop_level": chop_level,
        "last_close": last_close,
    }
