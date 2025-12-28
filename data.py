import pandas as pd
import yfinance as yf

def fetch_daily_ohlcv(symbol: str, period: str = "1y") -> pd.DataFrame:
    """
    Devuelve OHLCV diario con columnas:
    Open, High, Low, Close, Volume
    """
    symbol = symbol.upper().strip()
    df = yf.download(symbol, period=period, interval="1d", auto_adjust=False, progress=False)

    if df is None or df.empty:
        raise ValueError(f"No pude bajar datos para {symbol}. ¿Ticker válido NYSE/Nasdaq?")

    # Normalizamos columnas y limpiamos
    df = df[["Open", "High", "Low", "Close", "Volume"]].copy()
    df.dropna(inplace=True)
    return df
