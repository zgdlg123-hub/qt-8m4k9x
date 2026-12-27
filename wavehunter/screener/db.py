"""行情数据读取适配层（只读对接 qt-8m4k9x GitHub Release Parquet 数据库）。

严格保证：
1. 只读拉取，绝不修改主仓库 qt-8m4k9x 任何文件。
2. 自动打印实际文件名与列名，兼容常见前复权/标准列名。
"""
import glob
import json
from pathlib import Path
import pandas as pd


def load_manifest(vault_dir: str) -> dict:
    p = Path(vault_dir) / "manifest_meta.json"
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {}


def load_stock_meta(vault_dir: str) -> dict[str, str]:
    """返回 {code: name} 映射。"""
    p = Path(vault_dir) / "stock_meta.parquet"
    if not p.exists():
        return {}
    df = pd.read_parquet(p)
    print(f"[stock_meta.parquet] rows={len(df)}, cols={list(df.columns)}")
    code_col = next((c for c in ("code", "stock_code", "ts_code", "symbol", "secid") if c in df.columns), None)
    name_col = next((c for c in ("name", "stock_name", "sec_name") if c in df.columns), None)
    if not code_col:
        return {}
    names = df[name_col].astype(str) if name_col else ""
    return dict(zip(df[code_col].astype(str), names))


def iter_daily_bars(vault_dir: str, limit: int = 500):
    """合并近3年 Parquet 分片并按股票代码去重产出 (code, DataFrame)，避免跨年重复扫描。

    统一输出列: ['date', 'open', 'high', 'low', 'close', 'volume', 'amount', 'turnover']
    """
    all_kline = sorted(
        f for f in glob.glob(str(Path(vault_dir) / "kline_*.parquet"))
        if not Path(f).name.startswith("kline_5m_")
    )
    # 仅取最近3年分片（约720个交易日 >= limit=500），彻底消除8年重复计数
    files = all_kline[-3:] if len(all_kline) > 3 else all_kline
    print(f"[kline_*.parquet] using {len(files)}/{len(all_kline)} files: {[Path(f).name for f in files]}")
    if not files:
        all_files = sorted(str(Path(f).name) for f in Path(vault_dir).glob("*"))
        print(f"[vault_dir] all files: {all_files}")
        return

    candidates = {
        "code": ("code", "stock_code", "ts_code", "symbol", "secid", "ticker"),
        "date": ("date", "trade_date", "dt", "day", "time", "datetime"),
        "open": ("open", "open_qfq", "qfq_open", "o"),
        "high": ("high", "high_qfq", "qfq_high", "h"),
        "low": ("low", "low_qfq", "qfq_low", "l"),
        "close": ("close", "close_qfq", "qfq_close", "adj_close", "c"),
        "volume": ("volume", "vol", "v"),
        "amount": ("amount", "amt", "money"),
        "turnover": ("turnover", "turnover_rate", "turn"),
    }
    keep_cols = ["code", "date", "open", "high", "low", "close", "volume", "amount", "turnover"]
    frames = []
    for idx, fp in enumerate(files):
        df = pd.read_parquet(fp)
        if df.empty:
            continue
        lower_to_orig = {str(c).lower(): c for c in df.columns}
        col_map = {}
        for target, cands in candidates.items():
            for cand in cands:
                if cand in lower_to_orig:
                    orig = lower_to_orig[cand]
                    if orig != target:
                        col_map[orig] = target
                    break
        df = df.rename(columns=col_map)
        if "code" not in df.columns:
            df = df.reset_index()
            lower_to_orig = {str(c).lower(): c for c in df.columns}
            for target, cands in (("code", candidates["code"]), ("date", candidates["date"])):
                if target not in df.columns:
                    for cand in cands:
                        if cand in lower_to_orig:
                            df = df.rename(columns={lower_to_orig[cand]: target})
                            break
        if "code" not in df.columns or "date" not in df.columns or "close" not in df.columns:
            print(f"[SKIP {Path(fp).name}] missing required cols, got: {list(df.columns)}")
            continue
        present = [c for c in keep_cols if c in df.columns]
        frames.append(df[present])

    if not frames:
        return
    merged = pd.concat(frames, ignore_index=True)
    merged["code"] = merged["code"].astype(str)
    merged["date"] = merged["date"].astype(str).str.slice(0, 10)
    merged = merged.drop_duplicates(subset=["code", "date"], keep="last")

    for code, g in merged.groupby("code", sort=False):
        g = g.sort_values("date")
        if limit and len(g) > limit:
            g = g.iloc[-limit:]
        yield str(code), g.reset_index(drop=True)
