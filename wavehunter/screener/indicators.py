"""基础技术指标计算（MA / MACD / 周线重采样）。"""
import pandas as pd


def add_ma(df: pd.DataFrame, windows=(5, 10, 20, 30, 60)) -> pd.DataFrame:
    df = df.copy()
    for w in windows:
        df[f"ma{w}"] = df["close"].rolling(w).mean()
    return df


def add_macd(df: pd.DataFrame, fast=12, slow=26, signal=9) -> pd.DataFrame:
    df = df.copy()
    ema_fast = df["close"].ewm(span=fast, adjust=False).mean()
    ema_slow = df["close"].ewm(span=slow, adjust=False).mean()
    df["dif"] = ema_fast - ema_slow
    df["dea"] = df["dif"].ewm(span=signal, adjust=False).mean()
    df["hist"] = 2 * (df["dif"] - df["dea"])
    return df


def to_weekly(df: pd.DataFrame) -> pd.DataFrame:
    w = df.copy()
    w["date"] = pd.to_datetime(w["date"])
    w = (
        w.set_index("date")
        .resample("W-FRI")
        .agg({"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"})
        .dropna()
        .reset_index()
    )
    return add_macd(w)
