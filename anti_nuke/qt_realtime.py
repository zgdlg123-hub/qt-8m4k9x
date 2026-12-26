"""
腾讯免费批量行情引擎（qt.gtimg.cn）
特性：
  - 不限流、免 Token、全市场 ~3,100 只沪深主板股票并发扫完仅需 ~1.5~3 秒
  - 直接返回：昨收、今开、现价、竞价/成交额(万)、流通市值(亿)、量比、五档买卖量(精确委比)
  - 支持 09:20 / 09:23 / 09:25 多点采样计算竞价轨迹（抢筹/强拉/深坑/打压/走平）
"""

import json
import os
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List, Optional, Tuple

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CODE_CACHE = os.path.join(BASE_DIR, "data", "main_board_codes.json")


def is_main_board_code(code: str) -> bool:
    return code.startswith(("600", "601", "603", "605", "000", "001", "002", "003"))


def to_tx_symbol(code: str) -> str:
    if code.startswith(("sh", "sz")):
        return code
    return f"sh{code}" if code.startswith("6") else f"sz{code}"


def load_main_board_symbols(refresh: bool = False) -> List[str]:
    """
    获取全市场沪深主板股票代码列表（优先读本地缓存，缓存不存在或 refresh=True 时拉取一次）。
    """
    os.makedirs(os.path.dirname(CODE_CACHE), exist_ok=True)
    if not refresh and os.path.exists(CODE_CACHE):
        with open(CODE_CACHE, "r", encoding="utf-8") as f:
            syms = json.load(f)
            if syms:
                return syms

    syms = []
    # 渠道1: 上交所/深交所官方证券名录（不走东财，不限流）
    try:
        import akshare as ak
        for fn, col_c, col_n in [
            (lambda: ak.stock_info_sh_name_code(symbol="主板A股"), "证券代码", "证券简称"),
            (lambda: ak.stock_info_sz_name_code(symbol="A股列表"), "A股代码", "A股简称"),
        ]:
            try:
                df = fn()
                for _, row in df.iterrows():
                    code = str(row.get(col_c, "")).zfill(6)
                    name = str(row.get(col_n, ""))
                    if is_main_board_code(code) and "ST" not in name and "退" not in name:
                        syms.append(to_tx_symbol(code))
            except Exception:
                pass
    except Exception:
        pass

    # 渠道2: akshare 通用名录兜底
    if not syms:
        try:
            import akshare as ak
            df = ak.stock_info_a_code_name()
            for _, row in df.iterrows():
                code = str(row.get("code", "")).zfill(6)
                name = str(row.get("name", ""))
                if is_main_board_code(code) and "ST" not in name and "退" not in name:
                    syms.append(to_tx_symbol(code))
        except Exception:
            pass

    syms = sorted(set(syms))
    if syms:
        with open(CODE_CACHE, "w", encoding="utf-8") as f:
            json.dump(syms, f)
        return syms

    # 兜底内置活跃样本（离线也能跑）
    fallback = [
        "sz002368", "sz000795", "sz000888", "sz000796", "sz002583", "sz002406",
        "sz002338", "sz002724", "sh600376", "sz002268", "sh601360", "sz002467",
        "sz000721", "sh600797", "sz002139", "sh600877", "sz002017", "sz002101",
    ]
    return fallback


def _fetch_chunk(symbols: List[str], timeout: float = 5.0) -> List[Dict]:
    url = "http://qt.gtimg.cn/q=" + ",".join(symbols)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    raw = urllib.request.urlopen(req, timeout=timeout).read().decode("gbk", errors="ignore")
    out = []
    for line in raw.strip().splitlines():
        if "~" not in line:
            continue
        p = line.split("~")
        if len(p) < 46:
            continue
        try:
            name = p[1].strip()
            code = p[2].strip()
            if not code or "ST" in name or "退" in name:
                continue
            cur = float(p[3] or 0)
            prev_c = float(p[4] or 0)
            op = float(p[5] or 0)
            if prev_c <= 0:
                continue
            # 集合竞价 9:15~9:24 期间今开字段可能为 0，用现价/买一价兜底
            eff_open = op if op > 0 else cur
            if eff_open <= 0:
                continue

            b_vols = [int(float(p[i] or 0)) for i in (10, 12, 14, 16, 18)]
            s_vols = [int(float(p[i] or 0)) for i in (20, 22, 24, 26, 28)]
            b_sum, s_sum = sum(b_vols), sum(s_vols)
            tot_bs = b_sum + s_sum
            weibi = round((b_sum - s_sum) / tot_bs * 100.0, 1) if tot_bs > 0 else 0.0

            amt_wan = float(p[37] or 0)
            fmv_yi = float(p[44] or 0)
            vol_ratio = float(p[49] or 1.0) if len(p) > 49 and p[49] else 1.0
            gap_pct = round((eff_open - prev_c) / prev_c * 100.0, 2)
            cur_pct = round((cur - prev_c) / prev_c * 100.0, 2) if cur > 0 else gap_pct

            out.append({
                "code": code,
                "tx_symbol": to_tx_symbol(code),
                "name": name,
                "open": eff_open,
                "price": cur if cur > 0 else eff_open,
                "prev_close": prev_c,
                "gap_pct": gap_pct,
                "cur_pct": cur_pct,
                "auction_amt_wan": round(amt_wan, 1),
                "fmv_yi": round(fmv_yi, 2),
                "vol_ratio": round(vol_ratio, 2),
                "weibi": weibi,
                "bid5_vol": b_sum,
                "ask5_vol": s_sum,
            })
        except Exception:
            continue
    return out


def scan_market_tencent(
    symbols: Optional[List[str]] = None,
    chunk_size: int = 60,
    max_workers: int = 16,
) -> Tuple[List[Dict], float]:
    """
    并发扫描沪深主板实时行情快照。
    返回 (行情列表, 耗时秒数)。
    """
    if symbols is None:
        symbols = load_main_board_symbols()
    t0 = time.perf_counter()
    chunks = [symbols[i: i + chunk_size] for i in range(0, len(symbols), chunk_size)]
    rows: List[Dict] = []

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futs = [pool.submit(_fetch_chunk, ch) for ch in chunks]
        for fut in as_completed(futs):
            try:
                rows.extend(fut.result())
            except Exception:
                pass

    elapsed = round(time.perf_counter() - t0, 2)
    return rows, elapsed


def classify_trajectory(gap_920: Optional[float], gap_923: Optional[float], gap_925: float, weibi_925: float) -> Tuple[str, float]:
    """
    根据 09:20 / 09:23 / 09:25 三次采样估算竞价轨迹与加分：
      - 尾盘急拉且委比 >= 70% -> 抢筹 +9
      - 尾盘急拉 >= 1.2%       -> 强拉 +8
      - 先挖深坑(9:23 < 9:20)后拉起 -> 深坑 +5
      - 尾盘下压 <= -1.0%      -> 打压 (0)
      - 其余                   -> 走平 (0)
    """
    if gap_920 is None:
        return "—", 0.0
    g23 = gap_923 if gap_923 is not None else gap_920
    tail_lift = gap_925 - g23
    full_lift = gap_925 - gap_920

    if tail_lift >= 1.0 and weibi_925 >= 70.0:
        return "抢筹 +9", 9.0
    if tail_lift >= 1.2 or full_lift >= 2.0:
        return "强拉 +8", 8.0
    if g23 < gap_920 - 0.8 and gap_925 > g23 + 0.5:
        return "深坑 +5", 5.0
    if tail_lift <= -1.0:
        return "打压", 0.0
    return "走平", 0.0


if __name__ == "__main__":
    data, sec = scan_market_tencent()
    print(f"[OK] 腾讯批量扫完 {len(data)} 只主板股票，耗时 {sec} 秒")
    if data:
        sample = sorted(data, key=lambda x: x["auction_amt_wan"], reverse=True)[:5]
        for s in sample:
            print(
                f"  {s['code']} {s['name']:4s} | gap {s['gap_pct']:+6.2f}% | "
                f"额 {s['auction_amt_wan']:8.0f}万 | 流通 {s['fmv_yi']:6.1f}亿 | 委比 {s['weibi']:+5.1f}%"
            )
