#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
qt-8m4k9x 6年全主板全维度真实量化数据库引擎 (market_data_vault.py · V3.1)

全面本地化资产清单（ZSTD 高压缩 Parquet，6年全主板仅 ~110~150 MB）：
1. 【双轨合一 6年全主板 K 线主表】`kline_2019.parquet` ~ `kline_2026.parquet`
   - 精确分币不复权 OHLC(float64) + 前复权 OHLC(float32) + vol/amount/turn_hist/adj_factor + 严格因果 is_zt/is_dt/is_st_day。
2. 【个股企业档案、行业板块与核心财务基本面库】`stock_fundamentals.parquet`
   - 行业(industry)、地域(region)、概念标签(concepts)、上市日期(list_date)、总市值/流通市值/总股本/流通股本、
     PE_TTM / 动态PE / PB / PS、ROE(%)、毛利率(%)、净利率(%)、资产负债率(%)、营收同比(%)、净利同比(%)、营收/净利(亿)、
     财报亏损标记(is_loss)、低估值标记(is_low_val)、最新财报期(report_date)。
   - 双通道智能保鲜：每日用腾讯快照2秒更新估值/市值/亏损；每周(或全量建库)自动补刷行业/财务指标，且超时绝不覆盖清空已有行业与财务底稿。
3. 【6年预计算 35+ 项核心技术与筹码指标库】`indicators_2021.parquet` ~ `indicators_2026.parquet` + `latest_indicators_snapshot.parquet`
   - 均线与趋势：ma5/ma10/ma20/ma60/ma120/ma250/bbi/pos_250/gain60/amp20/atr14/atr_pct
   - 经典动能指标：macd_dif/macd_dea/macd_hist/kdj_k/kdj_d/kdj_j/rsi6/rsi14/boll_up/boll_mid/boll_dn
   - 量价与相对强弱：vr5/vr20/turn_pct/udv10/er10/rs_peer/alpha_id
   - V47.6 筹码与策略特征：winner/scr/ov05/ov60/sup60/lights/r0_score/eff_res_dist/sig_bits(纯三线历史信号位掩码)
4. 【7大基准指数 + 每日冰点情绪宽度表 + 完整交易日历】
   - `benchmarks_6y.parquet`（上证/深成/创业/沪深300/中证500/中证1000/上证50）
   - `market_breadth_6y.parquet`（每日涨跌家数、涨停/跌停/一字板数、全市场成交额、🔴大盘冰点红锁标记）
   - `trade_calendar_6y.parquet`（完整交易日历与星期几映射）
   - `stock_meta.parquet` & `manifest_meta.json`（全主板档案与四重真实性体检指纹）
5. 【“本地优先 + 当天补差”毫秒级直读器 `LocalMarketVault`】
   - 历史有的直接本地 Parquet 秒读，当天/近几日库里缺失的自动联网补齐短窗口并无缝拼接（含除权缩放），
     同时服务 `core_v98.py`（日常选股/盯盘）与全站 6 年历史验真引擎。
"""

import argparse
import hashlib
import json
import os
import random
import subprocess
import sys
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

VAULT_SCHEMA_VERSION = "DWL_MARKET_VAULT_V2.2"
START_WARMUP_DATE = "2019-06-01"
INDICATOR_START_DATE = "2021-01-01"


def _list_daily_kline_files(vault_dir: Path) -> list[Path]:
    """仅返回年度日线分片 kline_YYYY.parquet，彻底隔离 5 分钟线分片"""
    return sorted(
        p for p in vault_dir.glob("kline_*.parquet")
        if not p.name.startswith("kline_5m_")
    )

def _get_qq_chunks_6y() -> list[tuple[str, str]]:
    """动态生成至当年年底的腾讯 6 年 K 线分段（彻底防 2027+ 跨年截断）"""
    end_year = max(2026, datetime.now(timezone(timedelta(hours=8))).year)
    return [
        ("2025-01-01", f"{end_year}-12-31"),
        ("2023-01-01", "2025-01-25"),
        ("2021-01-01", "2023-01-25"),
        ("2019-06-01", "2021-01-25"),
    ]


QQ_CHUNKS_6Y = _get_qq_chunks_6y()

QQ_ENDPOINTS = (
    "https://web.ifzq.gtimg.cn/appstock/app/fqkline/get",
    "https://proxy.finance.qq.com/ifzqgtimg/appstock/app/fqkline/get",
)

BENCHMARK_SYMBOLS = [
    ("sh000001", "上证指数"),
    ("sz399001", "深证成指"),
    ("sz399006", "创业板指"),
    ("sh000300", "沪深300"),
    ("sh000905", "中证500"),
    ("sh000852", "中证1000"),
    ("sh000016", "上证50"),
]

KLINE_COLUMNS = [
    "code",
    "date",
    "open_raw",
    "high_raw",
    "low_raw",
    "close_raw",
    "open_qfq",
    "high_qfq",
    "low_qfq",
    "close_qfq",
    "vol",
    "amount",
    "turn_hist",
    "adj_factor",
    "is_zt",
    "is_dt",
    "is_st_day",
]

FUNDAMENTAL_COLUMNS = [
    "code",
    "symbol",
    "name",
    "exchange",
    "industry",
    "region",
    "concepts",
    "list_date",
    "total_mv",
    "float_mv",
    "total_shares",
    "float_shares",
    "capital",
    "pe_ttm",
    "pe_dyn",
    "pb",
    "ps_ttm",
    "roe",
    "gross_margin",
    "net_margin",
    "debt_ratio",
    "rev_yoy",
    "profit_yoy",
    "revenue_yi",
    "net_profit_yi",
    "is_loss",
    "is_low_val",
    "is_curr_st",
    "report_date",
    "updated_at",
]

INDICATOR_COLUMNS = [
    "code",
    "date",
    "ma5",
    "ma10",
    "ma20",
    "ma60",
    "ma120",
    "ma250",
    "bbi",
    "pos_250",
    "gain60",
    "amp20",
    "atr14",
    "atr_pct",
    "macd_dif",
    "macd_dea",
    "macd_hist",
    "kdj_k",
    "kdj_d",
    "kdj_j",
    "rsi6",
    "rsi14",
    "boll_up",
    "boll_mid",
    "boll_dn",
    "vr5",
    "vr20",
    "turn_pct",
    "udv10",
    "er10",
    "rs_peer",
    "alpha_id",
    "winner",
    "scr",
    "ov05",
    "ov60",
    "sup60",
    "lights",
    "r0_score",
    "eff_res_dist",
    "sig_bits",
]


def bj_now() -> datetime:
    return datetime.now(timezone.utc) + timedelta(hours=8)


def bj_now_str() -> str:
    return bj_now().strftime("%Y-%m-%d %H:%M:%S CST")


def has_pyarrow() -> bool:
    try:
        import pyarrow  # noqa: F401
        return True
    except ImportError:
        return False


def ensure_parquet_engine():
    if has_pyarrow():
        return
    print("📦 正在补齐 Parquet 引擎 (pyarrow)...", flush=True)
    subprocess.check_call(
        [sys.executable, "-m", "pip", "install", "--prefer-binary", "-q", "pyarrow"]
    )


def code_to_symbol(code: str) -> str:
    c = str(code or "").strip()
    if c.startswith(("sh", "sz", "bj")):
        return c
    if c.startswith(("6", "9")):
        return "sh" + c
    if c.startswith(("4", "8")):
        return "bj" + c
    return "sz" + c


def is_mainboard_code(code: str) -> bool:
    c = str(code or "").strip()
    return len(c) == 6 and c.startswith(("600", "601", "603", "605", "000", "001", "002", "003"))


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _safe_float(val, default=np.nan) -> float:
    try:
        if val in (None, "", "-", "--"):
            return float(default)
        f = float(val)
        return float(default) if (np.isnan(f) or np.isinf(f)) else f
    except Exception:
        return float(default)


def atomic_write_parquet(df: pd.DataFrame, target: Path):
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(target.suffix + ".tmp")
    if has_pyarrow():
        try:
            df.to_parquet(tmp, index=False, engine="pyarrow", compression="zstd", compression_level=9)
        except TypeError:
            df.to_parquet(tmp, index=False, engine="pyarrow", compression="zstd")
    else:
        df.to_pickle(tmp, compression="gzip")
    os.replace(tmp, target)


def read_table_safe(path: Path, columns=None, filters=None) -> pd.DataFrame:
    if has_pyarrow():
        try:
            return pd.read_parquet(path, columns=columns, filters=filters)
        except Exception:
            pass
    df = pd.read_pickle(path, compression="gzip")
    if filters:
        for col, op, val in filters:
            if op == "in" and col in df.columns:
                df = df[df[col].isin(val)]
    if columns is not None:
        df = df[[c for c in columns if c in df.columns]]
    return df.reset_index(drop=True)


def atomic_write_text(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def send_pushplus_alert(title: str, content: str):
    raw_token = os.environ.get("PUSHPLUS_TOKEN", "").strip()
    if not raw_token:
        return
    for tok in [t.strip() for t in raw_token.replace(";", ",").split(",") if t.strip()]:
        try:
            payload = json.dumps(
                {"token": tok, "title": title[:95], "content": content, "template": "markdown"},
                ensure_ascii=False,
            ).encode("utf-8")
            req = urllib.request.Request(
                "https://www.pushplus.plus/send",
                data=payload,
                headers={"Content-Type": "application/json; charset=utf-8"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                print("[PushPlus]", resp.read().decode("utf-8", errors="replace")[:120], flush=True)
        except Exception as exc:
            print(f"[warn] 微信通知跳过: {exc}", flush=True)


# ==============================================================================
# 网络抓取层（腾讯4段零截断K线 + 东财/腾讯双通道企业行业与基本面档案）
# ==============================================================================
_TLS = threading.local()


def _get_session():
    import requests
    from requests.adapters import HTTPAdapter

    sess = getattr(_TLS, "sess", None)
    if sess is None:
        sess = requests.Session()
        adapter = HTTPAdapter(pool_connections=48, pool_maxsize=48, max_retries=0)
        sess.mount("https://", adapter)
        sess.mount("http://", adapter)
        sess.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0.0.0 Safari/537.36",
                "Accept": "*/*",
                "Connection": "keep-alive",
            }
        )
        _TLS.sess = sess
    return sess


def fetch_qq_chunk_raw(symbol: str, start_d: str, end_d: str, qfq: bool, max_attempts: int = 5):
    fq_str = "qfq" if qfq else ""
    param = f"{symbol},day,{start_d},{end_d},640,{fq_str}"
    sess = _get_session()
    for attempt in range(max_attempts):
        url = QQ_ENDPOINTS[attempt % len(QQ_ENDPOINTS)]
        try:
            resp = sess.get(url, params={"param": param, "_r": str(random.randint(100000, 999999))}, timeout=(3.5, 7.5))
            if resp.status_code != 200:
                time.sleep(0.12 * (attempt + 1) + random.uniform(0.01, 0.08))
                continue
            js = resp.json()
            if not isinstance(js, dict) or js.get("code", 0) not in (0, "0", None):
                time.sleep(0.12 * (attempt + 1))
                continue
            d_wrap = js.get("data")
            if not isinstance(d_wrap, dict):
                time.sleep(0.12 * (attempt + 1))
                continue
            d_obj = d_wrap.get(symbol)
            if not isinstance(d_obj, dict):
                return [], True
            rows = d_obj.get("qfqday") if qfq else None
            if not rows:
                rows = d_obj.get("day") or []
            return (rows if isinstance(rows, list) else []), True
        except Exception:
            if attempt < max_attempts - 1:
                time.sleep(0.14 * (2 ** min(attempt, 3)) + random.uniform(0.01, 0.1))
                continue
    return [], False


def merge_qq_chunks_rows(chunks_newest_first, is_qfq: bool):
    merged = {}
    for raw_rows in chunks_newest_first:
        if not raw_rows:
            continue
        parsed = []
        for row in raw_rows:
            if not isinstance(row, (list, tuple)) or len(row) < 6:
                continue
            dt = str(row[0]).strip()[:10]
            if len(dt) != 10 or dt[4] != "-":
                continue
            try:
                o = float(row[1])
                c = float(row[2])
                h = float(row[3])
                l = float(row[4])
                v = float(row[5])
            except Exception:
                continue
            if o <= 0 or c <= 0 or h <= 0 or l <= 0:
                continue
            parsed.append([dt, o, c, h, l, max(0.0, v)])
        if not parsed:
            continue

        scale = 1.0
        if is_qfq and merged:
            ov_dates = [r[0] for r in parsed if r[0] in merged]
            if ov_dates:
                anchor = max(ov_dates)
                c_new = merged[anchor][2]
                c_old = next((r[2] for r in parsed if r[0] == anchor), 0.0)
                if c_old > 1e-6 and c_new > 1e-6:
                    ratio = c_new / c_old
                    if 0.05 < ratio < 20.0 and abs(ratio - 1.0) > 1e-4:
                        scale = ratio

        for dt, o, c, h, l, v in parsed:
            if dt in merged:
                continue
            if scale != 1.0:
                merged[dt] = [dt, o * scale, c * scale, h * scale, l * scale, v]
            else:
                merged[dt] = [dt, o, c, h, l, v]

    return [merged[k] for k in sorted(merged.keys())] if merged else []


def fetch_qq_series(symbol: str, chunks: list, qfq: bool, max_attempts: int = 5):
    chunks_rows = []
    any_net_fail = False
    probe_ipo_confirm = False
    for s_dt, e_dt in chunks:
        rows, net_ok = fetch_qq_chunk_raw(symbol, s_dt, e_dt, qfq=qfq, max_attempts=max_attempts)
        if not net_ok:
            any_net_fail = True
        if not rows:
            if probe_ipo_confirm and net_ok:
                break
            if chunks_rows and net_ok:
                probe_ipo_confirm = True
            continue
        probe_ipo_confirm = False
        chunks_rows.append(rows)
        if len(chunks) > 1:
            try:
                first_d = str(rows[0][0])[:10]
                if len(first_d) == 10:
                    if (datetime.strptime(first_d, "%Y-%m-%d") - datetime.strptime(s_dt, "%Y-%m-%d")).days > 60:
                        probe_ipo_confirm = True
            except Exception:
                pass

    if any_net_fail and not chunks_rows:
        return pd.DataFrame(), False
    merged_rows = merge_qq_chunks_rows(chunks_rows, is_qfq=qfq)
    if not merged_rows:
        return pd.DataFrame(), (not any_net_fail)
    data = [
        (r[0], r[1], r[3], r[4], r[2], r[5], ((r[1] + r[3] + r[4] + r[2]) * 0.25) * r[5] * 100.0, np.nan)
        for r in merged_rows
    ]
    df = pd.DataFrame(data, columns=["date", "open", "high", "low", "close", "vol", "amount", "turn_hist"])
    return df, (not any_net_fail)


def fetch_eastmoney_fundamentals_bulk(timeout_sec: float = 5.0) -> dict[str, dict]:
    """
    批量分页拉取全A股企业行业、地域、上市日、总/流通市值、股本、PE/PB/PS、ROE、毛利率、净利率、负债率、营收/净利增速！
    - 仅需 ~18~35 次分页请求（几秒完成），而非逐股爬3200次！
    - 若海外节点被限流，优雅返回空字典并保留历史已保存的行业与财务底稿，绝不报错阻断主流程。
    """
    sess = _get_session()
    hosts = [
        "https://push2.eastmoney.com",
        "https://82.push2.eastmoney.com",
        "https://48.push2.eastmoney.com",
        "https://29.push2.eastmoney.com",
        "https://64.push2.eastmoney.com",
        "https://18.push2.eastmoney.com",
    ]
    # f12代码 f14名称 f20总市值 f21流通市值 f23PB f9动态PE f115PETTM f100行业 f102地域 f103概念 f26上市日
    # f37ROE f38总股本 f39流通股本 f40营收 f41营收同比 f45净利润 f46净利同比 f49毛利率 f129净利率 f57资产负债率 f130PS
    fields = "f12,f14,f20,f21,f23,f9,f115,f100,f102,f103,f26,f37,f38,f39,f40,f41,f45,f46,f49,f129,f57,f130"
    base_params = {
        "pn": 1,
        "pz": 100,
        "po": 1,
        "np": 1,
        "fltt": 2,
        "invt": 2,
        "fid": "f12",
        "fs": "m:0+t:6,m:0+t:13,m:1+t:2",  # 精准只拉沪深主板(60xxxx/00xxxx)
        "fields": fields,
    }

    active_host = None
    first_data = None
    for h in hosts:
        try:
            r = sess.get(f"{h}/api/qt/clist/get", params=base_params, headers={"Referer": "https://quote.eastmoney.com/"}, timeout=timeout_sec)
            if r.status_code == 200:
                js = r.json()
                diff = ((js.get("data") or {}).get("diff")) or []
                if diff:
                    active_host = h
                    first_data = js.get("data") or {}
                    break
        except Exception:
            continue

    if not active_host or not first_data:
        print("ℹ️ 东财全量分页首跳不可达，直接切换新浪全行业兜底通道...", flush=True)
        return fetch_sina_industry_fallback(timeout_sec=timeout_sec)

    out: dict[str, dict] = {}

    def _parse_rows(diff_rows):
        for row in diff_rows or []:
            code = str(row.get("f12") or "").strip()
            if not is_mainboard_code(code):
                continue
            ld_raw = str(row.get("f26") or "").strip()
            list_date = f"{ld_raw[0:4]}-{ld_raw[4:6]}-{ld_raw[6:8]}" if (len(ld_raw) == 8 and ld_raw.isdigit()) else ""
            tot_mv = _safe_float(row.get("f20"), 0.0)
            flt_mv = _safe_float(row.get("f21"), 0.0)
            rev_raw = _safe_float(row.get("f40"), np.nan)
            np_raw = _safe_float(row.get("f45"), np.nan)
            out[code] = {
                "industry": "" if str(row.get("f100") or "") in ("-", "None") else str(row.get("f100") or "").strip(),
                "region": "" if str(row.get("f102") or "") in ("-", "None") else str(row.get("f102") or "").strip(),
                "concepts": "" if str(row.get("f103") or "") in ("-", "None") else str(row.get("f103") or "").strip(),
                "list_date": list_date,
                "total_mv": round(tot_mv / 1e8, 2) if tot_mv > 1e5 else round(tot_mv, 2),
                "float_mv": round(flt_mv / 1e8, 2) if flt_mv > 1e5 else round(flt_mv, 2),
                "total_shares": _safe_float(row.get("f38"), 0.0),
                "float_shares": _safe_float(row.get("f39"), 0.0),
                "pe_ttm": round(_safe_float(row.get("f115"), np.nan), 2) if not np.isnan(_safe_float(row.get("f115"))) else np.nan,
                "pe_dyn": round(_safe_float(row.get("f9"), np.nan), 2) if not np.isnan(_safe_float(row.get("f9"))) else np.nan,
                "pb": round(_safe_float(row.get("f23"), np.nan), 2) if not np.isnan(_safe_float(row.get("f23"))) else np.nan,
                "ps_ttm": round(_safe_float(row.get("f130"), np.nan), 2) if not np.isnan(_safe_float(row.get("f130"))) else np.nan,
                "roe": round(_safe_float(row.get("f37"), np.nan), 2) if not np.isnan(_safe_float(row.get("f37"))) else np.nan,
                "gross_margin": round(_safe_float(row.get("f49"), np.nan), 2) if not np.isnan(_safe_float(row.get("f49"))) else np.nan,
                "net_margin": round(_safe_float(row.get("f129"), np.nan), 2) if not np.isnan(_safe_float(row.get("f129"))) else np.nan,
                "debt_ratio": round(_safe_float(row.get("f57"), np.nan), 2) if not np.isnan(_safe_float(row.get("f57"))) else np.nan,
                "rev_yoy": round(_safe_float(row.get("f41"), np.nan), 2) if not np.isnan(_safe_float(row.get("f41"))) else np.nan,
                "profit_yoy": round(_safe_float(row.get("f46"), np.nan), 2) if not np.isnan(_safe_float(row.get("f46"))) else np.nan,
                "revenue_yi": round(rev_raw / 1e8, 2) if not np.isnan(rev_raw) else np.nan,
                "net_profit_yi": round(np_raw / 1e8, 2) if not np.isnan(np_raw) else np.nan,
            }

    _parse_rows(first_data.get("diff"))
    total_cnt = int(first_data.get("total") or len(out))
    actual_pz = max(1, min(100, len(first_data.get("diff") or []) or 100))
    total_pages = min(80, (total_cnt + actual_pz - 1) // actual_pz + 2)
    print(f"🏢 东财主页返回 total={total_cnt}，每页={actual_pz}，共需拉取 {total_pages} 页...", flush=True)
    def _fetch_em_page(params_dict):
        for _att in range(3):
            _h_use = active_host if _att == 0 else hosts[(hosts.index(active_host) + _att) % len(hosts)]
            try:
                _r = sess.get(f"{_h_use}/api/qt/clist/get", params=params_dict, headers={"Referer": "https://quote.eastmoney.com/"}, timeout=timeout_sec)
                if _r.status_code == 200:
                    _d = ((_r.json().get("data") or {}).get("diff")) or []
                    if _d:
                        return _r
            except Exception:
                pass
            time.sleep(0.08 * (_att + 1))
        return type("_DummyResp", (), {"status_code": 0})()
    for pn in range(2, total_pages + 1):
        try:
            p = dict(base_params)
            p["pn"] = pn
            r = _fetch_em_page(p)
            if r.status_code == 200:
                _parse_rows(((r.json().get("data") or {}).get("diff")) or [])
        except Exception:
            continue
    print(f"🏢 [通道1A] 东财主页分页拉取完成: {len(out)} 只", flush=True)
    # 通道1B：按沪主板/深主板分市场补扫，绕开单池深分页限流
    for market_fs in ("m:1+t:2", "m:0+t:6,m:0+t:13"):
        p1 = dict(base_params)
        p1["fs"] = market_fs
        p1["pn"] = 1
        r1 = _fetch_em_page(p1)
        if r1.status_code != 200:
            continue
        d1 = r1.json().get("data") or {}
        rows1 = d1.get("diff") or []
        _parse_rows(rows1)
        m_tot = int(d1.get("total") or len(rows1))
        m_pz = max(1, min(100, len(rows1) or 100))
        m_pages = min(45, (m_tot + m_pz - 1) // m_pz + 1)
        for _mpn in range(2, m_pages + 1):
            try:
                mp = dict(p1)
                mp["pn"] = _mpn
                mr = _fetch_em_page(mp)
                if mr.status_code == 200:
                    _parse_rows(((mr.json().get("data") or {}).get("diff")) or [])
            except Exception:
                continue
    ind_cnt_1 = sum(1 for v in out.values() if str(v.get("industry") or "").strip())
    print(f"🏢 [通道1] 东财分市场合并完成: {len(out)} 只（含行业 {ind_cnt_1} 只）", flush=True)

    # 通道2：若行业覆盖 < 3300 只，走东财行业板块反查（每板块仅1~3页，彻底绕开深分页风控）
    if ind_cnt_1 < 3300:
        try:
            bk_p = {
                "pn": 1, "pz": 120, "po": 1, "np": 1, "fltt": 2, "invt": 2,
                "fid": "f12", "fs": "m:90+t:2+f:!50", "fields": "f12,f14",
            }
            r_bk = _fetch_em_page(bk_p)
            bk_list = ((r_bk.json().get("data") or {}).get("diff") or []) if r_bk.status_code == 200 else []
            if bk_list:
                print(f"🧩 [通道2] 启动东财 {len(bk_list)} 个行业板块反查补全...", flush=True)
                def _fetch_one_bk(bk_item):
                    bk_code = str(bk_item.get("f12") or "").strip()
                    bk_name = str(bk_item.get("f14") or "").strip()
                    if not bk_code or not bk_name:
                        return []
                    got = []
                    for _bpn in (1, 2, 3):
                        bp = {
                            "pn": _bpn, "pz": 100, "po": 1, "np": 1, "fltt": 2, "invt": 2,
                            "fid": "f12", "fs": f"b:{bk_code}+f:!50", "fields": fields,
                        }
                        rb = _fetch_em_page(bp)
                        if rb.status_code != 200:
                            break
                        brows = ((rb.json().get("data") or {}).get("diff")) or []
                        if not brows:
                            break
                        for br in brows:
                            if not str(br.get("f100") or "").strip() or str(br.get("f100")) == "-":
                                br["f100"] = bk_name
                            got.append(br)
                        if len(brows) < 95:
                            break
                    return got

                with ThreadPoolExecutor(max_workers=6) as _ex_bk:
                    for _res_rows in _ex_bk.map(_fetch_one_bk, bk_list):
                        _parse_rows(_res_rows)
                ind_cnt_2 = sum(1 for v in out.values() if str(v.get("industry") or "").strip())
                print(f"🧩 [通道2] 东财板块反查完成: 总档案 {len(out)} 只（含行业 {ind_cnt_2} 只）", flush=True)
        except Exception as _bk_err:
            print(f"ℹ️ [通道2] 板块反查跳过: {_bk_err}", flush=True)

    # 通道3：新浪财经全行业分类兜底（海外节点0限流，彻底补齐 3300+ 全主板行业）
    ind_cnt_now = sum(1 for v in out.values() if str(v.get("industry") or "").strip())
    if ind_cnt_now < 3300:
        sina_map = fetch_sina_industry_fallback(timeout_sec=timeout_sec)
        merged_sina = 0
        for scode, srec in sina_map.items():
            sind = str(srec.get("industry") or "").strip()
            if not sind:
                continue
            if scode not in out:
                out[scode] = {"industry": sind}
                merged_sina += 1
            elif not str(out[scode].get("industry") or "").strip():
                out[scode]["industry"] = sind
                merged_sina += 1
        ind_cnt_final = sum(1 for v in out.values() if str(v.get("industry") or "").strip())
        print(f"🌐 [通道3] 新浪行业兜底补齐 +{merged_sina} 只 -> 最终含行业 {ind_cnt_final} 只", flush=True)
    return out


def fetch_sina_industry_fallback(timeout_sec: float = 6.0) -> dict[str, dict]:
    """新浪财经行业分类全量兜底通道（海外 GitHub Actions IP 常年直连无深分页限流）"""
    import re as _re
    sess = _get_session()
    sina_headers = {
        "Referer": "https://finance.sina.com.cn/",
        "Accept": "*/*",
    }
    nodes: list[tuple[str, str]] = []
    try:
        r_idx = sess.get(
            "https://vip.stock.finance.sina.com.cn/q/view/newSinaHy.php",
            headers=sina_headers,
            timeout=timeout_sec,
        )
        if r_idx.status_code == 200:
            raw_txt = r_idx.content.decode("gbk", errors="replace")
            for m in _re.finditer(r'"(new_[a-zA-Z0-9_]+)"\s*:\s*"([^"]+)"', raw_txt):
                node_key = m.group(1).strip()
                parts = m.group(2).split(",")
                ind_name = parts[1].strip() if len(parts) >= 2 else node_key
                if node_key and ind_name:
                    nodes.append((node_key, ind_name))
    except Exception as exc:
        print(f"ℹ️ [新浪行业] 行业目录获取异常: {exc}", flush=True)
        return {}

    if not nodes:
        return {}

    out: dict[str, dict] = {}
    def _fetch_node(pair):
        node_key, ind_name = pair
        found = []
        for page in range(1, 15):
            url = (
                "https://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/"
                f"Market_Center.getHQNodeData?page={page}&num=100&sort=symbol&asc=1&node={node_key}"
            )
            arr = None
            for _att in range(2):
                try:
                    rr = sess.get(url, headers=sina_headers, timeout=timeout_sec)
                    if rr.status_code == 200:
                        txt = rr.text.strip()
                        if not txt or txt == "null":
                            arr = []
                            break
                        arr = rr.json()
                        break
                except Exception:
                    time.sleep(0.15)
            if not arr or not isinstance(arr, list):
                break
            for item in arr:
                raw_code = str(item.get("code") or "").strip()
                if not raw_code:
                    sym = str(item.get("symbol") or "").strip()
                    raw_code = sym[2:] if len(sym) == 8 else sym
                if is_mainboard_code(raw_code):
                    found.append((raw_code, ind_name))
            if len(arr) < 95:
                break
        return found

    with ThreadPoolExecutor(max_workers=8) as ex:
        for res_list in ex.map(_fetch_node, nodes):
            for code, ind_name in res_list:
                if code not in out:
                    out[code] = {"industry": ind_name}

    print(f"🌐 [新浪行业兜底] 成功扫描 {len(nodes)} 个行业板块，命中沪深主板 {len(out)} 只", flush=True)
    return out


def build_or_update_fundamentals(
    vault_dir: Path,
    universe: list[dict],
    force_deep_refresh: bool = False,
) -> pd.DataFrame:
    """合并更新全主板企业档案、行业板块与财务基本面（绝不清空已保存的行业/概念/ROE底稿）"""
    fp = vault_dir / "stock_fundamentals.parquet"
    old_map: dict[str, dict] = {}
    if fp.exists():
        try:
            for r in read_table_safe(fp).to_dict(orient="records"):
                old_map[str(r.get("code") or "").strip()] = r
        except Exception:
            old_map = {}

    # 仅在首次建库、强制刷新、已有行业覆盖率<50% 或每周一自动深度补刷一次东财行业+财务
    has_ind_cnt = sum(1 for v in old_map.values() if str(v.get("industry") or "").strip())
    need_deep = force_deep_refresh or (has_ind_cnt < max(100, int(len(universe) * 0.97))) or (bj_now().weekday() == 0)
    em_map = fetch_eastmoney_fundamentals_bulk() if need_deep else {}

    now_s = bj_now_str()
    rows = []
    for q in universe:
        code = str(q["code"]).strip()
        prev = old_map.get(code) or {}
        em = em_map.get(code) or {}

        def _pick_str(k, fallback=""):
            v = str(em.get(k) or "").strip()
            if v and v not in ("-", "None", "nan"):
                return v
            pv = str(prev.get(k) or "").strip()
            if pv and pv not in ("-", "None", "nan"):
                return pv
            return fallback

        def _pick_num(k, qt_val=np.nan):
            ev = _safe_float(em.get(k), np.nan)
            if not np.isnan(ev) and ev != 0.0:
                return ev
            qv = _safe_float(qt_val, np.nan)
            if not np.isnan(qv) and qv != 0.0:
                return qv
            pv = _safe_float(prev.get(k), np.nan)
            return pv

        pe_ttm = _pick_num("pe_ttm", q.get("pe_ttm"))
        pb = _pick_num("pb", q.get("pb"))
        flt_mv = _pick_num("float_mv", q.get("float_mv"))
        tot_mv = _pick_num("total_mv", flt_mv)
        np_yi = _pick_num("net_profit_yi", np.nan)
        is_loss = bool(q.get("is_loss", False)) or (not np.isnan(pe_ttm) and pe_ttm < 0) or (not np.isnan(np_yi) and np_yi < 0)
        is_low_val = bool((not np.isnan(pe_ttm) and 0 < pe_ttm <= 35.0) and (not np.isnan(pb) and 0 < pb <= 3.5))

        rows.append(
            {
                "code": code,
                "symbol": q["symbol"],
                "name": str(q.get("name") or prev.get("name") or code).strip(),
                "exchange": "沪主板" if code.startswith("6") else "深主板",
                "industry": _pick_str("industry", ""),
                "region": _pick_str("region", ""),
                "concepts": _pick_str("concepts", ""),
                "list_date": _pick_str("list_date", ""),
                "total_mv": round(tot_mv, 2) if not np.isnan(tot_mv) else 0.0,
                "float_mv": round(flt_mv, 2) if not np.isnan(flt_mv) else 0.0,
                "total_shares": _pick_num("total_shares", 0.0) if not np.isnan(_pick_num("total_shares", 0.0)) else 0.0,
                "float_shares": _pick_num("float_shares", 0.0) if not np.isnan(_pick_num("float_shares", 0.0)) else 0.0,
                "capital": float(q.get("capital") or prev.get("capital") or 1.0),
                "pe_ttm": round(pe_ttm, 2) if not np.isnan(pe_ttm) else np.nan,
                "pe_dyn": round(_pick_num("pe_dyn", np.nan), 2) if not np.isnan(_pick_num("pe_dyn", np.nan)) else np.nan,
                "pb": round(pb, 2) if not np.isnan(pb) else np.nan,
                "ps_ttm": round(_pick_num("ps_ttm", np.nan), 2) if not np.isnan(_pick_num("ps_ttm", np.nan)) else np.nan,
                "roe": round(_pick_num("roe", np.nan), 2) if not np.isnan(_pick_num("roe", np.nan)) else np.nan,
                "gross_margin": round(_pick_num("gross_margin", np.nan), 2) if not np.isnan(_pick_num("gross_margin", np.nan)) else np.nan,
                "net_margin": round(_pick_num("net_margin", np.nan), 2) if not np.isnan(_pick_num("net_margin", np.nan)) else np.nan,
                "debt_ratio": round(_pick_num("debt_ratio", np.nan), 2) if not np.isnan(_pick_num("debt_ratio", np.nan)) else np.nan,
                "rev_yoy": round(_pick_num("rev_yoy", np.nan), 2) if not np.isnan(_pick_num("rev_yoy", np.nan)) else np.nan,
                "profit_yoy": round(_pick_num("profit_yoy", np.nan), 2) if not np.isnan(_pick_num("profit_yoy", np.nan)) else np.nan,
                "revenue_yi": round(_pick_num("revenue_yi", np.nan), 2) if not np.isnan(_pick_num("revenue_yi", np.nan)) else np.nan,
                "net_profit_yi": round(np_yi, 2) if not np.isnan(np_yi) else np.nan,
                "is_loss": is_loss,
                "is_low_val": is_low_val,
                "is_curr_st": bool(q.get("_is_curr_st", False)),
                "report_date": _pick_str("report_date", ""),
                "updated_at": now_s,
            }
        )

    df_f = pd.DataFrame(rows, columns=FUNDAMENTAL_COLUMNS).sort_values("code").reset_index(drop=True)
    atomic_write_parquet(df_f, fp)
    ind_ok = int((df_f["industry"].astype(str).str.len() > 0).sum())
    print(f"💾 已落盘 stock_fundamentals.parquet: {len(df_f)} 只（含行业档案 {ind_ok} 只）", flush=True)
    return df_f


# ==============================================================================
# 预计算 35+ 项技术、动能与筹码指标引擎（100% 复用 core_v98 唯一真源）
# ==============================================================================
def _calc_rsi_series(close_arr: np.ndarray, period: int) -> np.ndarray:
    s = pd.Series(close_arr, dtype=float)
    delta = s.diff()
    up = delta.clip(lower=0.0)
    dn = (-delta).clip(lower=0.0)
    ma_u = up.ewm(alpha=1.0 / period, adjust=False).mean()
    ma_d = dn.ewm(alpha=1.0 / period, adjust=False).mean()
    rs = ma_u / np.maximum(ma_d, 1e-9)
    return (100.0 - 100.0 / (1.0 + rs)).to_numpy(dtype=np.float32)


def compute_indicators_for_stock(
    v98,
    code: str,
    df_k: pd.DataFrame,
    idx_map: dict,
    peer_maps: dict,
    meta_info: dict,
    start_date: str = INDICATOR_START_DATE,
) -> pd.DataFrame:
    """单只股票全历史(含2019-06预热)计算 35+ 项经典指标 + V47.6 筹码/战力/信号位掩码，返回 start_date 起的紧凑表"""
    if df_k is None or len(df_k) < 30:
        return pd.DataFrame(columns=INDICATOR_COLUMNS)
    df_k = df_k.sort_values("date").drop_duplicates(subset=["date"], keep="last").reset_index(drop=True)
    n = len(df_k)
    df_qfq = pd.DataFrame(
        {
            "date": df_k["date"].astype(str),
            "open": df_k["open_qfq"].astype(np.float64),
            "high": df_k["high_qfq"].astype(np.float64),
            "low": df_k["low_qfq"].astype(np.float64),
            "close": df_k["close_qfq"].astype(np.float64),
            "vol": df_k["vol"].astype(np.float64),
            "amount": df_k["amount"].astype(np.float64),
            "turn_hist": df_k["turn_hist"].astype(np.float64),
        }
    )

    mv = float((meta_info or {}).get("float_mv") or 50.0)
    cap = float((meta_info or {}).get("capital") or 1.0)
    has_amt = bool((meta_info or {}).get("has_real_amt", False))
    peer_sym = "sh000300" if mv >= 300.0 else ("sh000905" if mv >= 100.0 else "sh000852")
    peer_map = peer_maps.get(peer_sym) or peer_maps.get("sh000852") or {}

    s = v98.compute_v10_series(
        df=df_qfq,
        idx_map=idx_map,
        peer_close_map=peer_map,
        peer_name=peer_sym,
        capital=cap,
        is_valid_mb=True,
        is_live_intraday=False,
        from_open=240,
        has_real_amount=has_amt,
        chip_lookback=2000,
    )

    C = s["C"]
    H = s["H"]
    L = s["L"]
    # 经典 MACD(12,26,9), KDJ(9,3,3), RSI(6,14), BOLL(20,2)
    e12 = pd.Series(C).ewm(span=12, adjust=False).mean().to_numpy()
    e26 = pd.Series(C).ewm(span=26, adjust=False).mean().to_numpy()
    dif = e12 - e26
    dea = pd.Series(dif).ewm(span=9, adjust=False).mean().to_numpy()
    macd_hist = (dif - dea) * 2.0

    low9 = pd.Series(L).rolling(9, min_periods=1).min().to_numpy()
    high9 = pd.Series(H).rolling(9, min_periods=1).max().to_numpy()
    rsv9 = np.where(high9 > low9 + 1e-6, (C - low9) / np.maximum(high9 - low9, 1e-6) * 100.0, 50.0)
    kdj_k = v98.tdx_sma(rsv9, 3, 1)
    kdj_d = v98.tdx_sma(kdj_k, 3, 1)
    kdj_j = 3.0 * kdj_k - 2.0 * kdj_d

    rsi6 = _calc_rsi_series(C, 6)
    rsi14 = _calc_rsi_series(C, 14)

    boll_mid = s["ma20"]
    std20 = pd.Series(C).rolling(20, min_periods=20).std(ddof=0).to_numpy()
    boll_up = boll_mid + 2.0 * std20
    boll_dn = boll_mid - 2.0 * std20

    # 信号位掩码: 1=P1, 2=P2, 4=P3起势(P4), 8=P1+P2双剑, 16=P2+P4双共振, 32=大盘冰点
    sig_bits = (
        (s["line_p1_zt_mask"].astype(np.int16) * 1)
        + (s["line_p2_gap_mask"].astype(np.int16) * 2)
        + (s["line_p4_quad_mask"].astype(np.int16) * 4)
        + (s["p1p2_dual_mask"].astype(np.int16) * 8)
        + (s["p2p4_dual_mask"].astype(np.int16) * 16)
        + (s["mkt_freeze"].astype(np.int16) * 32)
    )

    out = pd.DataFrame(
        {
            "code": str(code),
            "date": df_k["date"].astype(str),
            "ma5": np.asarray(s["ma5"], dtype=np.float32),
            "ma10": np.asarray(s["ma10"], dtype=np.float32),
            "ma20": np.asarray(s["ma20"], dtype=np.float32),
            "ma60": np.asarray(s["ma60"], dtype=np.float32),
            "ma120": np.asarray(s["m120"], dtype=np.float32),
            "ma250": np.asarray(s["m250"], dtype=np.float32),
            "bbi": np.asarray(s["bbi"], dtype=np.float32),
            "pos_250": np.asarray(s["pos_250"], dtype=np.float32),
            "gain60": np.asarray(s["gain60"], dtype=np.float32),
            "amp20": np.asarray(s["amp20"], dtype=np.float32),
            "atr14": np.asarray(s["atr14"], dtype=np.float32),
            "atr_pct": np.asarray(s["atr_pct"], dtype=np.float32),
            "macd_dif": dif.astype(np.float32),
            "macd_dea": dea.astype(np.float32),
            "macd_hist": macd_hist.astype(np.float32),
            "kdj_k": np.asarray(kdj_k, dtype=np.float32),
            "kdj_d": np.asarray(kdj_d, dtype=np.float32),
            "kdj_j": np.asarray(kdj_j, dtype=np.float32),
            "rsi6": rsi6,
            "rsi14": rsi14,
            "boll_up": np.asarray(boll_up, dtype=np.float32),
            "boll_mid": np.asarray(boll_mid, dtype=np.float32),
            "boll_dn": np.asarray(boll_dn, dtype=np.float32),
            "vr5": np.asarray(s["vr5"], dtype=np.float32),
            "vr20": np.asarray(s["vr20"], dtype=np.float32),
            "turn_pct": np.asarray(s["turn"], dtype=np.float32),
            "udv10": np.asarray(s["udv10_fast"], dtype=np.float32),
            "er10": np.asarray(s["er10"], dtype=np.float32),
            "rs_peer": np.asarray(s["rs_peer"], dtype=np.float32),
            "alpha_id": np.asarray(s["alpha_id"], dtype=np.float32),
            "winner": np.asarray(s["winner"], dtype=np.float32),
            "scr": np.asarray(s["scr"], dtype=np.float32),
            "ov05": np.asarray(s["ov05_fast"], dtype=np.float32),
            "ov60": np.asarray(s["ov60_fast"], dtype=np.float32),
            "sup60": np.asarray(s["sup60_fast"], dtype=np.float32),
            "lights": np.asarray(s["lights"], dtype=np.int8),
            "r0_score": np.asarray(s["r0_score_arr"], dtype=np.float32),
            "eff_res_dist": np.asarray(s["eff_res_dist_arr"], dtype=np.float32),
            "sig_bits": sig_bits,
        }
    )
    if start_date:
        out = out[out["date"] >= start_date].reset_index(drop=True)
    _round3 = ("ma5", "ma10", "ma20", "ma60", "ma120", "ma250", "bbi", "atr14", "macd_dif", "macd_dea", "macd_hist", "boll_up", "boll_mid", "boll_dn")
    _round2 = ("pos_250", "gain60", "amp20", "atr_pct", "kdj_k", "kdj_d", "kdj_j", "rsi6", "rsi14", "vr5", "vr20", "turn_pct", "udv10", "er10", "rs_peer", "alpha_id", "winner", "scr", "ov05", "ov60", "sup60", "r0_score", "eff_res_dist")
    for _c in _round3:
        out[_c] = np.round(out[_c].to_numpy(dtype=np.float32), 3).astype(np.float32)
    for _c in _round2:
        out[_c] = np.round(out[_c].to_numpy(dtype=np.float32), 2).astype(np.float32)
    return out[INDICATOR_COLUMNS]


def _build_idx_map_from_bench(bench_df: pd.DataFrame) -> tuple[dict, dict]:
    """纯本地从 benchmarks_6y.parquet 构造 core_v98 所需 idx_map 与 peer_maps（零网络！）"""
    peer_maps = {}
    if bench_df is None or bench_df.empty:
        return {}, {}
    for sym, g in bench_df.groupby("symbol"):
        gs = g.sort_values("date")
        peer_maps[str(sym)] = dict(zip(gs["date"].astype(str), gs["close"].astype(float)))

    sh = bench_df[bench_df["symbol"] == "sh000001"].sort_values("date").reset_index(drop=True)
    if sh.empty:
        return {}, peer_maps
    c = sh["close"].to_numpy(dtype=float)
    a = sh["amount"].to_numpy(dtype=float)
    if np.all(a <= 0):
        a = sh["vol"].to_numpy(dtype=float)
    ma_c20 = pd.Series(c).rolling(20, min_periods=20).mean().to_numpy()
    ma_a20 = pd.Series(a).rolling(20, min_periods=20).mean().to_numpy()
    ma_a5 = pd.Series(a).rolling(5, min_periods=5).mean().to_numpy()
    valid = (c > 0) & (a > 0) & (np.nan_to_num(ma_c20) > 0) & (np.nan_to_num(ma_a20) > 0)
    bull = np.where(valid, c >= ma_c20, True)
    has_vol = np.where(valid, (a >= ma_a20 * 0.92) | (a >= ma_a5 * 0.95), True)
    freeze = valid & (~bull) & (~has_vol)
    diverge = valid & ((bull & (~has_vol)) | ((~bull) & has_vol))
    prev_c = np.empty_like(c)
    prev_c[0] = c[0]
    prev_c[1:] = c[:-1]
    pct = np.where(valid & (prev_c > 0), (c - prev_c) / np.maximum(prev_c, 1e-6) * 100.0, 0.0)
    idx_map = {}
    for i, d in enumerate(sh["date"].astype(str)):
        idx_map[d] = (bool(valid[i]), bool(freeze[i]), bool(diverge[i]), float(pct[i]), float(c[i]))
    return idx_map, peer_maps


def rebuild_indicators_vault(
    vault_dir: Path,
    bench_df: pd.DataFrame,
    meta_by_code: dict,
    only_recent_year: str | None = None,
) -> int:
    """全量或增量预计算 35+ 项核心指标与筹码特征库并按年落盘"""
    import core_v98 as v98

    t0 = time.time()
    idx_map, peer_maps = _build_idx_map_from_bench(bench_df)
    year_files = _list_daily_kline_files(vault_dir)
    if not year_files:
        return 0

    # 增量模式仅加载近2年K线计算当年最新指标；全量模式加载全部年份算2021~最新全指标
    if only_recent_year:
        use_files = year_files[-2:] if len(year_files) >= 2 else year_files
        start_cut = f"{only_recent_year}-01-01"
    else:
        use_files = year_files
        start_cut = INDICATOR_START_DATE

    all_k = pd.concat([read_table_safe(fp) for fp in use_files], ignore_index=True)
    if all_k.empty:
        return 0
    all_k = all_k.sort_values(["code", "date"]).reset_index(drop=True)

    ind_buckets: dict[str, list[pd.DataFrame]] = {}
    latest_rows: list[pd.DataFrame] = []
    tot_codes = int(all_k["code"].nunique())
    done = 0

    for code, g in all_k.groupby("code", sort=False):
        done += 1
        try:
            idf = compute_indicators_for_stock(
                v98=v98,
                code=str(code),
                df_k=g,
                idx_map=idx_map,
                peer_maps=peer_maps,
                meta_info=meta_by_code.get(str(code)) or {},
                start_date=start_cut,
            )
            if idf.empty:
                continue
            latest_rows.append(idf.iloc[[-1]])
            _hy_key = idf["date"].str.slice(0, 4) + np.where(idf["date"].str.slice(5, 7) <= "06", "_H1", "_H2")
            for yr, yg in idf.groupby(_hy_key):
                ind_buckets.setdefault(str(yr), []).append(yg.copy())
        except Exception:
            continue
        if done % 600 == 0 or done == tot_codes:
            print(f"  🧮 指标预计算进度: {done}/{tot_codes} 只 ({time.time()-t0:.1f}s)", flush=True)

    for _old_ind in sorted(vault_dir.glob("indicators_*.parquet")):
        _stem_tag = _old_ind.stem.replace("indicators_", "")
        if len(_stem_tag) == 4 and _stem_tag.isdigit():
            try:
                _old_ind.unlink()
                print(f"🧹 已清理旧版整年大指标分片: {_old_ind.name}", flush=True)
            except Exception:
                pass
    total_ind_rows = 0
    for yr in sorted(ind_buckets.keys()):
        df_y = pd.concat(ind_buckets[yr], ignore_index=True)
        df_y = df_y.sort_values(["code", "date"]).drop_duplicates(subset=["code", "date"], keep="last").reset_index(drop=True)
        atomic_write_parquet(df_y, vault_dir / f"indicators_{yr}.parquet")
        total_ind_rows += len(df_y)
        print(f"💾 已落盘 indicators_{yr}.parquet: {df_y['code'].nunique()} 只 / {len(df_y):,} 行", flush=True)

    if latest_rows:
        snap = pd.concat(latest_rows, ignore_index=True).sort_values("code").reset_index(drop=True)
        atomic_write_parquet(snap, vault_dir / "latest_indicators_snapshot.parquet")
        print(f"⚡ 已落盘 latest_indicators_snapshot.parquet: {len(snap)} 只最新全指标快照", flush=True)
    return total_ind_rows


def compute_stock_flags(df: pd.DataFrame, is_curr_st: bool = False) -> pd.DataFrame:
    if df.empty:
        return df
    df = df.sort_values("date").drop_duplicates(subset=["date"], keep="last").reset_index(drop=True)
    h = df["high_raw"].to_numpy(dtype=np.float64)
    l = df["low_raw"].to_numpy(dtype=np.float64)
    c = df["close_raw"].to_numpy(dtype=np.float64)
    n = len(c)
    prev_c = np.zeros(n, dtype=np.float64)
    if n > 1:
        prev_c[1:] = c[:-1]

    zt_px = np.floor(prev_c * 1.10 * 100.0 + 0.5 + 1e-8) / 100.0
    dt_px = np.floor(prev_c * 0.90 * 100.0 + 0.5 + 1e-8) / 100.0
    zt5_px = np.floor(prev_c * 1.05 * 100.0 + 0.5 + 1e-8) / 100.0
    dt5_px = np.floor(prev_c * 0.95 * 100.0 + 0.5 + 1e-8) / 100.0

    is_zt = (prev_c > 0) & (c >= zt_px - 1e-4) & (np.abs(c - h) < 1e-4)
    is_dt = (prev_c > 0) & (c <= dt_px + 1e-4) & (np.abs(c - l) < 1e-4)

    high_pct = np.where(prev_c > 0, (h - prev_c) / np.maximum(prev_c, 0.001) * 100.0, 0.0)
    low_pct = np.where(prev_c > 0, (l - prev_c) / np.maximum(prev_c, 0.001) * 100.0, 0.0)
    max_abs = np.maximum(np.abs(high_pct), np.abs(low_pct))

    hit_5lim = (
        (prev_c >= 1.2)
        & (~is_zt)
        & (~is_dt)
        & (
            ((np.abs(c - zt5_px) < 1e-4) & (np.abs(c - h) < 1e-4))
            | ((np.abs(c - dt5_px) < 1e-4) & (np.abs(c - l) < 1e-4))
        )
    )
    is_st_day = np.zeros(n, dtype=bool)
    for k in range(n):
        w0 = max(0, k - 24)
        if np.max(max_abs[w0 : k + 1]) <= 5.55 and int(np.sum(hit_5lim[w0 : k + 1])) >= 2:
            is_st_day[k] = True
        elif k > 0 and is_st_day[k - 1] and max_abs[k] <= 5.55:
            is_st_day[k] = True

    if is_curr_st and n > 0:
        last_10_k = -1
        for k in range(n - 1, -1, -1):
            if max_abs[k] > 5.55:
                last_10_k = k
                break
        is_st_day[last_10_k + 1 :] = True

    df["is_zt"] = is_zt
    df["is_dt"] = is_dt
    df["is_st_day"] = is_st_day
    return df


def merge_dual_to_vault_df(code: str, df_qfq: pd.DataFrame, df_raw: pd.DataFrame, is_curr_st: bool = False) -> pd.DataFrame:
    if df_qfq is None or df_raw is None or df_qfq.empty or df_raw.empty:
        return pd.DataFrame(columns=KLINE_COLUMNS)
    q_sub = df_qfq.drop_duplicates(subset=["date"], keep="last").set_index("date")
    r_sub = df_raw.drop_duplicates(subset=["date"], keep="last").set_index("date")
    common_dates = sorted(q_sub.index.intersection(r_sub.index))
    if not common_dates:
        return pd.DataFrame(columns=KLINE_COLUMNS)

    q_al = q_sub.loc[common_dates]
    r_al = r_sub.loc[common_dates]
    c_raw = r_al["close"].to_numpy(dtype=np.float64)
    c_qfq = q_al["close"].to_numpy(dtype=np.float64)
    adj_f = np.where(c_raw > 1e-6, c_qfq / np.maximum(c_raw, 1e-6), 1.0)

    out = pd.DataFrame(
        {
            "code": str(code),
            "date": common_dates,
            "open_raw": r_al["open"].to_numpy(dtype=np.float64),
            "high_raw": r_al["high"].to_numpy(dtype=np.float64),
            "low_raw": r_al["low"].to_numpy(dtype=np.float64),
            "close_raw": c_raw,
            "open_qfq": q_al["open"].to_numpy(dtype=np.float64),
            "high_qfq": q_al["high"].to_numpy(dtype=np.float64),
            "low_qfq": q_al["low"].to_numpy(dtype=np.float64),
            "close_qfq": c_qfq.astype(np.float64),
            "vol": r_al["vol"].to_numpy(dtype=np.float64),
            "amount": r_al["amount"].to_numpy(dtype=np.float64),
            "turn_hist": r_al["turn_hist"].to_numpy(dtype=np.float32) if "turn_hist" in r_al.columns else np.full(len(common_dates), np.nan, dtype=np.float32),
            "adj_factor": adj_f.astype(np.float64),
        }
    )
    out = compute_stock_flags(out, is_curr_st=is_curr_st)
    return out[KLINE_COLUMNS]


def fetch_stock_dual_from_net(v98, symbol: str, chunks: list, max_attempts: int = 5, prefer_em: bool = True):
    df_qfq, df_raw = pd.DataFrame(), pd.DataFrame()
    has_real_amt = False
    ok_q, ok_r = True, True
    days_limit = 1950 if len(chunks) > 1 else 25

    if prefer_em and (v98 is not None) and (not v98.is_em_disabled()):
        secid = v98.symbol_to_secid(symbol)
        df_qfq = v98.fetch_em_kline(secid, limit=days_limit, fqt=1)
        if df_qfq is not None and not df_qfq.empty:
            df_raw = v98.fetch_em_kline(secid, limit=days_limit, fqt=0)
            has_real_amt = df_raw is not None and not df_raw.empty

    if df_qfq is None or df_raw is None or df_qfq.empty or df_raw.empty:
        df_qfq, ok_q = fetch_qq_series(symbol, chunks=chunks, qfq=True, max_attempts=max_attempts)
        df_raw, ok_r = fetch_qq_series(symbol, chunks=chunks, qfq=False, max_attempts=max_attempts)
        has_real_amt = False

    if df_qfq is None or df_raw is None or df_qfq.empty or df_raw.empty:
        return None, None, False, ("EMPTY_OK" if (ok_q and ok_r) else "NET_ERR")
    return df_qfq, df_raw, has_real_amt, "OK"


def build_benchmarks_df(max_attempts: int = 5) -> pd.DataFrame:
    frames = []
    for sym, name in BENCHMARK_SYMBOLS:
        df_idx, _ = fetch_qq_series(sym, chunks=QQ_CHUNKS_6Y, qfq=False, max_attempts=max_attempts)
        if df_idx is None or df_idx.empty:
            continue
        df_idx = df_idx.sort_values("date").drop_duplicates(subset=["date"], keep="last").reset_index(drop=True)
        c = df_idx["close"].to_numpy(dtype=np.float64)
        prev_c = np.empty_like(c)
        prev_c[0] = c[0]
        prev_c[1:] = c[:-1]
        pct = np.where(prev_c > 1e-6, (c / prev_c - 1.0) * 100.0, 0.0)
        frames.append(
            pd.DataFrame(
                {
                    "symbol": sym,
                    "name": name,
                    "date": df_idx["date"].astype(str),
                    "open": df_idx["open"].astype(np.float64),
                    "high": df_idx["high"].astype(np.float64),
                    "low": df_idx["low"].astype(np.float64),
                    "close": df_idx["close"].astype(np.float64),
                    "vol": df_idx["vol"].astype(np.float64),
                    "amount": df_idx["amount"].astype(np.float64),
                    "pct": np.round(pct, 3),
                }
            )
        )
    if not frames:
        return pd.DataFrame(columns=["symbol", "name", "date", "open", "high", "low", "close", "vol", "amount", "pct"])
    return pd.concat(frames, ignore_index=True)


def save_trade_calendar(vault_dir: Path, bench_df: pd.DataFrame):
    if bench_df is None or bench_df.empty:
        return
    sh = bench_df[bench_df["symbol"] == "sh000001"].sort_values("date").reset_index(drop=True)
    if sh.empty:
        return
    cal_rows = []
    dates = sh["date"].astype(str).tolist()
    for idx, d in enumerate(dates):
        try:
            wd = datetime.strptime(d[:10], "%Y-%m-%d").isoweekday()
        except Exception:
            wd = 1
        cal_rows.append(
            {
                "date": d,
                "year": d[:4],
                "month": d[:7],
                "weekday": wd,
                "prev_trade_date": dates[idx - 1] if idx > 0 else "",
                "next_trade_date": dates[idx + 1] if idx + 1 < len(dates) else "",
                "trade_idx": idx,
            }
        )
    atomic_write_parquet(pd.DataFrame(cal_rows), vault_dir / "trade_calendar_6y.parquet")


def compute_market_breadth_from_vault(vault_dir: Path, bench_df: pd.DataFrame) -> pd.DataFrame:
    year_files = _list_daily_kline_files(vault_dir)
    if not year_files:
        return pd.DataFrame()

    cols = ["code", "date", "close_raw", "open_raw", "high_raw", "low_raw", "amount", "is_zt", "is_dt", "is_st_day"]
    all_df = pd.concat([read_table_safe(fp, columns=cols) for fp in year_files], ignore_index=True)
    if all_df.empty:
        return pd.DataFrame()

    all_df = all_df.sort_values(["code", "date"]).reset_index(drop=True)
    all_df["prev_close"] = all_df.groupby("code")["close_raw"].shift(1)
    valid = all_df[all_df["prev_close"].notna() & (all_df["prev_close"] > 0)].copy()
    valid["pct"] = (valid["close_raw"] - valid["prev_close"]) / valid["prev_close"] * 100.0
    valid["is_up"] = valid["pct"] > 0.0
    valid["is_down"] = valid["pct"] < 0.0
    valid["is_flat"] = valid["pct"] == 0.0
    valid["is_oneword"] = (valid["high_raw"] - valid["low_raw"]).abs() <= np.maximum(0.01, valid["close_raw"] * 0.001)
    valid["zt_non_st"] = valid["is_zt"] & (~valid["is_st_day"])
    valid["dt_non_st"] = valid["is_dt"] & (~valid["is_st_day"])
    valid["zt_ow"] = valid["zt_non_st"] & valid["is_oneword"]
    valid["dt_ow"] = valid["dt_non_st"] & valid["is_oneword"]

    grp = valid.groupby("date", as_index=False).agg(
        total_cnt=("code", "count"),
        up_cnt=("is_up", "sum"),
        down_cnt=("is_down", "sum"),
        flat_cnt=("is_flat", "sum"),
        zt_cnt=("zt_non_st", "sum"),
        dt_cnt=("dt_non_st", "sum"),
        zt_oneword_cnt=("zt_ow", "sum"),
        dt_oneword_cnt=("dt_ow", "sum"),
        total_amount_yi=("amount", lambda s: float(np.nansum(s)) / 1e8),
    )
    grp["up_ratio"] = np.round(grp["up_cnt"] / np.maximum(grp["total_cnt"], 1) * 100.0, 2)
    grp["total_amount_yi"] = np.round(grp["total_amount_yi"], 2)
    grp["is_ice_point"] = (grp["dt_cnt"] >= 25) | (grp["up_ratio"] <= 30.0)

    if bench_df is not None and not bench_df.empty:
        sh = bench_df[bench_df["symbol"] == "sh000001"][["date", "close", "pct"]].rename(
            columns={"close": "sh_close", "pct": "sh_pct"}
        )
        zz = bench_df[bench_df["symbol"] == "sh000852"][["date", "close", "pct"]].rename(
            columns={"close": "zz1000_close", "pct": "zz1000_pct"}
        )
        grp = grp.merge(sh, on="date", how="left").merge(zz, on="date", how="left")

    return grp.sort_values("date").reset_index(drop=True)


def apply_ex_dividend_scales_to_history(vault_dir: Path, scale_map: dict, exclude_year: str) -> list:
    if not scale_map:
        return []
    touched_files = []
    for fp in _list_daily_kline_files(vault_dir):
        yr = fp.stem.replace("kline_", "")
        if yr == exclude_year:
            continue
        df_y = read_table_safe(fp)
        mask = df_y["code"].isin(scale_map.keys())
        if not mask.any():
            continue
        factors = df_y.loc[mask, "code"].map(scale_map).to_numpy(dtype=np.float64)
        for col in ("open_qfq", "high_qfq", "low_qfq", "close_qfq", "adj_factor"):
            _v = df_y[col].to_numpy(dtype=np.float64, copy=True); _v[mask.to_numpy(dtype=bool)] *= factors; df_y[col] = _v
        atomic_write_parquet(df_y, fp)
        touched_files.append(fp.name)
    return touched_files


def ensure_stock_meta_from_local(vault_dir: Path) -> bool:
    """V55.6 自愈：若迁移或增量包缺失 stock_meta.parquet，则直接由本地 kline_*.parquet + stock_fundamentals.parquet 零网络重建"""
    meta_path = vault_dir / "stock_meta.parquet"
    if meta_path.is_file():
        return True
    year_files = _list_daily_kline_files(vault_dir)
    if not year_files:
        return False
    fund_map = {}
    fund_path = vault_dir / "stock_fundamentals.parquet"
    if fund_path.is_file():
        fdf = read_table_safe(fund_path)
        if fdf is not None and not fdf.empty and "code" in fdf.columns:
            for r in fdf.to_dict(orient="records"):
                fund_map[str(r.get("code") or "").strip()[:6]] = r
    stats: dict[str, dict] = {}
    for fp in year_files:
        df = read_table_safe(fp, columns=["code", "date", "close_raw", "amount", "is_st_day"])
        if df is None or df.empty:
            continue
        df = df.sort_values(["code", "date"])
        for code, grp in df.groupby("code", sort=False):
            c = str(code).strip()[:6]
            if not c:
                continue
            d_first = str(grp["date"].iloc[0])
            d_last = str(grp["date"].iloc[-1])
            n_bars = int(len(grp))
            c_last = _safe_float(grp["close_raw"].iloc[-1], 0.0)
            c_prev = _safe_float(grp["close_raw"].iloc[-2], c_last) if n_bars >= 2 else c_last
            has_amt = bool((grp["amount"].fillna(0) > 0).any()) if "amount" in grp.columns else False
            is_st_last = bool(grp["is_st_day"].iloc[-1]) if "is_st_day" in grp.columns else False
            cur = stats.get(c)
            if cur is None:
                stats[c] = {
                    "first_date": d_first,
                    "last_date": d_last,
                    "total_bars": n_bars,
                    "close": c_last,
                    "prev_close": c_prev,
                    "has_real_amt": has_amt,
                    "is_curr_st": is_st_last,
                }
            else:
                if d_first < cur["first_date"]:
                    cur["first_date"] = d_first
                if d_last >= cur["last_date"]:
                    cur["prev_close"] = c_prev if n_bars >= 2 else cur["close"]
                    cur["close"] = c_last
                    cur["last_date"] = d_last
                    cur["is_curr_st"] = is_st_last
                cur["total_bars"] += n_bars
                cur["has_real_amt"] = cur["has_real_amt"] or has_amt
    if not stats:
        return False
    meta_rows = []
    for c, st in sorted(stats.items()):
        fr = fund_map.get(c) or {}
        sym = str(fr.get("symbol") or (("sh" if c.startswith("6") else "sz") + c))
        meta_rows.append({
            "code": c,
            "symbol": sym,
            "name": str(fr.get("name") or c),
            "float_mv": _safe_float(fr.get("float_mv"), 0.0),
            "capital": _safe_float(fr.get("capital"), 1.0) or 1.0,
            "close": float(st["close"]),
            "prev_close": float(st["prev_close"]),
            "is_curr_st": bool(fr.get("is_curr_st")) if "is_curr_st" in fr else bool(st["is_curr_st"]),
            "has_real_amt": bool(st["has_real_amt"]),
            "first_date": st["first_date"],
            "last_date": st["last_date"],
            "total_bars": int(st["total_bars"]),
        })
    meta_df = pd.DataFrame(meta_rows).sort_values("code").reset_index(drop=True)
    atomic_write_parquet(meta_df, meta_path)
    _v30_mark_changed(vault_dir)
    print(f"🛠️ [V55.6 自愈] 已从本地 K线+基本面重建 stock_meta.parquet: {len(meta_df)} 只", flush=True)
    return True


def _split_legacy_fund_flow_if_needed(vault_dir: Path) -> int:
    """V55.6 自愈：若存在超48MB旧单文件 fund_flow_daily.parquet，零网络按年拆分为 fund_flow_daily_YYYY.parquet 并清理旧文件"""
    ff_path = vault_dir / "fund_flow_daily.parquet"
    if not ff_path.is_file():
        return 0
    legacy_df = read_table_safe(ff_path)
    if legacy_df is None or legacy_df.empty or "trade_date" not in legacy_df.columns:
        return 0
    legacy_df = legacy_df.copy()
    legacy_df["_yr"] = legacy_df["trade_date"].astype(str).str.slice(0, 4)
    n_ff = 0
    for yr, grp in legacy_df.groupby("_yr"):
        if not str(yr).isdigit():
            continue
        yr_path = vault_dir / f"fund_flow_daily_{yr}.parquet"
        n_ff += _v30_merge_dedup_parquet(yr_path, grp.drop(columns=["_yr"]), ["trade_date", "code"], ["trade_date", "code"])
    if n_ff > 0:
        try:
            ff_path.unlink()
        except Exception:
            pass
        _v30_mark_changed(vault_dir)
        print(f"✂️ [V55.6 自愈] 已将旧单文件 fund_flow_daily.parquet 零网络按年拆分: {n_ff:,} 行", flush=True)
    return n_ff


def _load_vault_json_safe(path: Path, default):
    if not path.is_file():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def _record_vault_source_health(
    vault_dir: Path,
    module_key: str,
    status: str,
    primary_src: str,
    fallback_src: str = "",
    rows_fetched: int = 0,
    note: str = "",
) -> dict:
    """V3.2: 记录各数据源模块的真实拉取状态（OK / FALLBACK_OK / EMPTY_OR_BLOCKED），彻底防静默抓空"""
    sh_path = vault_dir / "source_health.json"
    cur = _load_vault_json_safe(sh_path, {})
    if not isinstance(cur, dict) or not cur:
        m_prev = _load_vault_json_safe(vault_dir / "manifest_meta.json", {})
        cur = dict(m_prev.get("source_health") or {}) if isinstance(m_prev, dict) else {}
    cur[str(module_key)] = {
        "status": str(status),
        "primary": str(primary_src),
        "fallback": str(fallback_src),
        "rows": int(rows_fetched or 0),
        "note": str(note or "")[:120],
        "updated_at": bj_now_str(),
    }
    try:
        atomic_write_text(sh_path, json.dumps(cur, ensure_ascii=False, indent=2) + "\n")
    except Exception:
        pass
    return cur


def _fetch_sina_kline_tail_raw(sess, code: str, datalen: int = 12, timeout_sec: float = 4.5) -> dict[str, float]:
    """拉取新浪不复权日K收盘价字典 {YYYY-MM-DD: close_raw}，用于除权日低成本双源对账"""
    sym = ("sh" if str(code).startswith(("6", "9")) else "sz") + str(code).zfill(6)
    url = (
        "https://money.finance.sina.com.cn/quotes_service/api/json_v2.php/"
        f"CN_MarketData.getKLineData?symbol={sym}&scale=240&ma=no&datalen={int(datalen)}"
    )
    try:
        r = sess.get(url, headers={"Referer": "https://finance.sina.com.cn/"}, timeout=timeout_sec)
        if r.status_code != 200:
            return {}
        arr = r.json()
        if not isinstance(arr, list):
            return {}
        out: dict[str, float] = {}
        for it in arr:
            if not isinstance(it, dict):
                continue
            d = str(it.get("day") or "")[:10]
            cl = _safe_float(it.get("close"), 0.0)
            if len(d) == 10 and cl > 0:
                out[d] = cl
        return out
    except Exception:
        return {}


def _fetch_sina_qfq_ratio_recent(sess, code: str, timeout_sec: float = 4.5) -> float | None:
    """尝试读取新浪前复权因子表 qfq.js 最近两次因子比值（容错降级，不可达返回 None）"""
    import re as _re_qfq
    sym = ("sh" if str(code).startswith(("6", "9")) else "sz") + str(code).zfill(6)
    url = f"https://finance.sina.com.cn/realstock/company/{sym}/qfq.js"
    try:
        r = sess.get(url, headers={"Referer": "https://finance.sina.com.cn/"}, timeout=timeout_sec)
        if r.status_code != 200:
            return None
        pairs = _re_qfq.findall(r'"(\d{4}-\d{2}-\d{2})"\s*:\s*"([0-9.]+)"', r.text)
        if len(pairs) < 2:
            return None
        pairs.sort(key=lambda x: x[0])
        f_prev = float(pairs[-2][1])
        f_last = float(pairs[-1][1])
        if f_prev > 1e-6 and f_last > 1e-6:
            return f_last / f_prev
    except Exception:
        pass
    return None


def reconcile_ex_dividend_with_sina(
    vault_dir: Path,
    ex_div_scales: dict[str, float],
    latest_mkt_date: str,
    tx_raw_by_code: dict[str, float] | None = None,
    max_check: int = 40,
) -> dict:
    """V3.2: 仅对当日发生除权的股票定向拉新浪日K/复权因子双源对账（零全市场耗时负担）"""
    if not ex_div_scales:
        return {}
    sess = _get_session()
    codes = sorted(ex_div_scales.keys())[:max_check]
    checked = 0
    matched = 0
    mismatches: list[dict] = []
    for c in codes:
        tx_ratio = float(ex_div_scales[c])
        sina_kl = _fetch_sina_kline_tail_raw(sess, c, datalen=10)
        sina_ratio = _fetch_sina_qfq_ratio_recent(sess, c)
        if not sina_kl and sina_ratio is None:
            continue
        checked += 1
        bad_reasons = []
        if sina_kl and isinstance(tx_raw_by_code, dict) and c in tx_raw_by_code:
            tx_c = float(tx_raw_by_code[c] or 0.0)
            sn_c = float(sina_kl.get(latest_mkt_date) or 0.0)
            if tx_c > 0 and sn_c > 0:
                pdiff = abs(tx_c - sn_c) / sn_c * 100.0
                if pdiff > 1.0:
                    bad_reasons.append(f"不复权价偏差{pdiff:.2f}%(腾{tx_c:.2f}/浪{sn_c:.2f})")
        if sina_ratio is not None and tx_ratio > 0:
            d1 = abs(tx_ratio - sina_ratio) / max(sina_ratio, 1e-6) * 100.0
            d2 = abs(tx_ratio - (1.0 / sina_ratio)) / max(1.0 / sina_ratio, 1e-6) * 100.0
            fdiff = min(d1, d2)
            if fdiff > 2.5:
                bad_reasons.append(f"复权因子偏差{fdiff:.2f}%(腾{tx_ratio:.4f}/浪{sina_ratio:.4f})")
        if bad_reasons:
            mismatches.append({"code": c, "tx_ratio": round(tx_ratio, 4), "reason": "; ".join(bad_reasons)})
        else:
            matched += 1

    rec = {
        "trade_date": latest_mkt_date,
        "updated_at": bj_now_str(),
        "ex_div_total": len(ex_div_scales),
        "checked_cnt": checked,
        "matched_cnt": matched,
        "mismatch_cnt": len(mismatches),
        "mismatches": mismatches[:10],
    }
    try:
        atomic_write_text(vault_dir / "ex_div_reconcile.json", json.dumps(rec, ensure_ascii=False, indent=2) + "\n")
    except Exception:
        pass
    print(
        f"🔍 [V3.2 除权双源对账] 当日除权 {len(ex_div_scales)} 只 | 新浪核验 {checked} 只 | 一致 {matched} 只 | 偏差 {len(mismatches)} 只",
        flush=True,
    )
    return rec


def _fetch_cninfo_market_risk_anns(sess, risk_kw_re, max_pages: int = 2) -> list[dict]:
    """V3.2: 巨潮资讯全主板硬雷公告兜底通道（东财公告接口限流/抓空时自动接管）"""
    import re as _re_cn
    now_dt = bj_now().date()
    se_date = f"{(now_dt - timedelta(days=5)).strftime('%Y-%m-%d')}~{now_dt.strftime('%Y-%m-%d')}"
    hdr = {
        "User-Agent": "Mozilla/5.0",
        "Referer": "https://www.cninfo.com.cn/new/commonUrl/pageOfSearch?url=disclosure/list/search",
        "X-Requested-With": "XMLHttpRequest",
    }
    rows: list[dict] = []
    for col, plate in (("sse", "sh"), ("szse", "sz")):
        for pg in range(1, max_pages + 1):
            try:
                r = sess.post(
                    "https://www.cninfo.com.cn/new/hisAnnouncement/query",
                    data={
                        "pageNum": str(pg),
                        "pageSize": "50",
                        "column": col,
                        "tabName": "fulltext",
                        "plate": plate,
                        "stock": "",
                        "searchkey": "",
                        "secid": "",
                        "category": "",
                        "trade": "",
                        "seDate": se_date,
                        "sortName": "",
                        "sortType": "",
                        "isHLtitle": "false",
                    },
                    headers=hdr,
                    timeout=7.0,
                )
                if r.status_code != 200:
                    break
                arr = (r.json() or {}).get("announcements") or []
                if not arr:
                    break
                for x in arr:
                    if not isinstance(x, dict):
                        continue
                    c = str(x.get("secCode") or "").strip()[:6]
                    if not is_mainboard_code(c):
                        continue
                    title = _re_cn.sub(r"<[^>]+>", "", str(x.get("announcementTitle") or "")).strip()
                    if not title or not risk_kw_re.search(title):
                        continue
                    raw_ts = x.get("announcementTime")
                    dt = now_dt.strftime("%Y-%m-%d")
                    try:
                        if raw_ts is not None:
                            sec = float(raw_ts) / 1000.0 if float(raw_ts) > 1e11 else float(raw_ts)
                            dt = datetime.fromtimestamp(sec, tz=timezone(timedelta(hours=8))).strftime("%Y-%m-%d")
                    except Exception:
                        pass
                    rows.append({
                        "trade_date": dt,
                        "code": c,
                        "name": str(x.get("secName") or "").strip(),
                        "event_type": "RISK_ANN",
                        "ratio_pct": 0.0,
                        "amount_wan": 0.0,
                        "summary": title[:48],
                    })
            except Exception:
                break
    return rows


def _fetch_sina_daily_flow_market_fallback(sess, today_ymd: str, max_pages: int = 30) -> list[dict]:
    """V3.2: 新浪全主板当日主力资金流兜底通道（东财 push2 抓空时写入独立的 fund_flow_sina_YYYY.parquet，严禁与东财四档混口径）"""
    hdr = {"User-Agent": "Mozilla/5.0", "Referer": "https://finance.sina.com.cn/"}
    out: list[dict] = []
    seen: set[str] = set()
    for pg in range(1, max_pages + 1):
        try:
            u = (
                "https://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/"
                f"MoneyFlow.ssl_bkzj_ssggzj?page={pg}&num=100&sort=r0_net&asc=0&bankuai=&shichang="
            )
            r = sess.get(u, headers=hdr, timeout=6.0)
            if r.status_code != 200:
                break
            arr = r.json()
            if not isinstance(arr, list) or not arr:
                break
            for it in arr:
                if not isinstance(it, dict):
                    continue
                sym = str(it.get("symbol") or "").strip()
                c6 = sym[-6:] if len(sym) >= 6 else ""
                if not is_mainboard_code(c6) or c6 in seen:
                    continue
                seen.add(c6)
                out.append({
                    "trade_date": today_ymd,
                    "code": c6,
                    "net_amount_wan": np.float32(_safe_float(it.get("netamount"), 0.0) / 10000.0),
                    "ratio_amount_pct": np.float32(_safe_float(it.get("ratioamount"), 0.0) * 100.0),
                    "r0_net_wan": np.float32(_safe_float(it.get("r0_net"), 0.0) / 10000.0),
                    "r0_ratio_pct": np.float32(_safe_float(it.get("r0_ratio"), 0.0) * 100.0),
                })
            if len(arr) < 95:
                break
        except Exception:
            break
    return out


def verify_vault_integrity(vault_dir: Path, write_report: bool = True) -> tuple[bool, dict, str]:
    ensure_stock_meta_from_local(vault_dir)
    now_str = bj_now_str()
    errors = []
    warnings = []
    year_files = _list_daily_kline_files(vault_dir)
    if not year_files:
        errors.append("缺少按年行情分片 kline_*.parquet")

    bench_path = vault_dir / "benchmarks_6y.parquet"
    meta_path = vault_dir / "stock_meta.parquet"
    breadth_path = vault_dir / "market_breadth_6y.parquet"
    fund_path = vault_dir / "stock_fundamentals.parquet"
    ind_files = sorted(vault_dir.glob("indicators_*.parquet"))

    if not bench_path.exists():
        errors.append("缺少大盘指数基准表 benchmarks_6y.parquet")
    if not meta_path.exists():
        errors.append("缺少股票基础档案表 stock_meta.parquet")

    total_rows = 0
    all_codes = set()
    all_dates = set()
    file_stats = []
    bad_ohlc_rows = 0
    nan_price_rows = 0
    extreme_jump_cnt = 0
    year_tail_qfq = {}

    for fp in year_files:
        df = read_table_safe(fp)
        rows_n = len(df)
        total_rows += rows_n
        codes_n = int(df["code"].nunique()) if rows_n else 0
        d_min = str(df["date"].min()) if rows_n else ""
        d_max = str(df["date"].max()) if rows_n else ""
        all_codes.update(df["code"].unique().tolist())
        all_dates.update(df["date"].unique().tolist())

        p_cols = ["open_raw", "high_raw", "low_raw", "close_raw", "open_qfq", "high_qfq", "low_qfq", "close_qfq"]
        if rows_n > 0 and all(c in df.columns for c in p_cols):
            nan_mask = df[p_cols].isna().any(axis=1) | (df["close_raw"] <= 0) | (df["close_qfq"] <= 0)
            nan_price_rows += int(nan_mask.sum())
            bad_hl = (df["high_raw"] < df["low_raw"] - 1e-4) | (df["high_raw"] < df["close_raw"] - 1e-4) | (df["low_raw"] > df["close_raw"] + 1e-4)
            bad_ohlc_rows += int(bad_hl.sum())

        if rows_n > 0:
            df_s = df.sort_values(["code", "date"])
            firsts = df_s.groupby("code", as_index=False).first()
            lasts = df_s.groupby("code", as_index=False).last()
            if year_tail_qfq:
                for row in firsts.itertuples(index=False):
                    prev_info = year_tail_qfq.get(row.code)
                    if prev_info is not None:
                        _, prev_q, _ = prev_info
                        if prev_q > 0 and row.close_qfq > 0:
                            ratio = float(row.close_qfq) / float(prev_q)
                            if ratio > 1.45 or ratio < 0.55:
                                extreme_jump_cnt += 1
            for row in lasts.itertuples(index=False):
                year_tail_qfq[row.code] = (row.date, float(row.close_qfq), float(row.close_raw))

        sz_mb = round(fp.stat().st_size / (1024 * 1024), 2)
        file_stats.append(
            {
                "file": fp.name,
                "rows": rows_n,
                "stocks": codes_n,
                "date_min": d_min,
                "date_max": d_max,
                "size_mb": sz_mb,
                "sha256": sha256_file(fp)[:16],
            }
        )

    if nan_price_rows > 0:
        errors.append(f"检测到 {nan_price_rows} 行空值或 <=0 异常价格记录")
    if bad_ohlc_rows > 0:
        errors.append(f"检测到 {bad_ohlc_rows} 行高低价倒挂脏数据")
    if extreme_jump_cnt > max(15, int(len(all_codes) * 0.02)):
        warnings.append(f"跨年衔接存在 {extreme_jump_cnt} 处超 45% 跳变（含长停牌复牌或疑似未校准除权）")

    bench_days = 0
    bench_min, bench_max = "", ""
    missing_cal_days = []
    if bench_path.exists():
        bdf = read_table_safe(bench_path)
        sh = bdf[bdf["symbol"] == "sh000001"].sort_values("date")
        bench_days = len(sh)
        if bench_days > 0:
            bench_min = str(sh["date"].iloc[0])
            bench_max = str(sh["date"].iloc[-1])
            sh_dates_21 = [d for d in sh["date"].tolist() if d >= "2021-01-01"]
            missing_cal_days = [d for d in sh_dates_21 if d not in all_dates]
            if len(missing_cal_days) > 3:
                errors.append(f"2021年以来相对上证交易日历缺失 {len(missing_cal_days)} 个交易日: {missing_cal_days[:5]}")

    breadth_days = len(read_table_safe(breadth_path)) if breadth_path.exists() else 0
    fund_cnt, ind_covered = 0, 0
    if fund_path.exists():
        fdf = read_table_safe(fund_path)
        fund_cnt = len(fdf)
        if "industry" in fdf.columns:
            ind_covered = int((fdf["industry"].astype(str).str.len() > 0).sum())

    ind_rows_total = sum(len(read_table_safe(fp, columns=["code"])) for fp in ind_files)
    _all_pq = list(vault_dir.glob("*.parquet"))
    total_size_mb = round(sum(f.stat().st_size for f in _all_pq) / (1024 * 1024), 2)
    max_file_mb = round(max((f.stat().st_size for f in _all_pq), default=0) / (1024 * 1024), 2)
    max_file_name = max(_all_pq, key=lambda f: f.stat().st_size).name if _all_pq else ""
    _drive_fit_tag = "全量兼容网盘直传" if max_file_mb <= 48.0 else "超48MB需拆分"
    if max_file_mb > 48.0:
        warnings.append(f"最大单分片 {max_file_name} ({max_file_mb:.2f} MB) 超过网盘中枢 48 MB 限制")
    passed = len(errors) == 0

    summary = {
        "schema_version": VAULT_SCHEMA_VERSION,
        "updated_at": now_str,
        "passed": passed,
        "stock_count": len(all_codes),
        "total_rows": total_rows,
        "trade_date_min": min(all_dates) if all_dates else "",
        "trade_date_max": max(all_dates) if all_dates else "",
        "trade_days_count": len(all_dates),
        "benchmark_days": bench_days,
        "benchmark_range": f"{bench_min}~{bench_max}",
        "breadth_days": breadth_days,
        "fundamentals_count": fund_cnt,
        "industry_covered_count": ind_covered,
        "indicator_shards": len(ind_files),
        "indicator_rows": ind_rows_total,
        "total_size_mb": total_size_mb,
        "max_file_mb": max_file_mb,
        "max_file_name": max_file_name,
        "nan_price_rows": nan_price_rows,
        "bad_ohlc_rows": bad_ohlc_rows,
        "extreme_jump_cnt": extreme_jump_cnt,
        "missing_calendar_days": len(missing_cal_days),
        "files": file_stats,
        "warnings": warnings,
        "errors": errors,
    }

    lines = [
        "# qt-8m4k9x V3.1 全维度6年真实量化数据库（四重真实性体检报告）",
        f"- 体检时间：{now_str}",
        f"- 最终判定：{'✅ PASS（100%真实健康，K线/基本面/指标全库可秒读）' if passed else '❌ FAIL（已熔断拦截，原库受保护）'}",
        f"- 行情覆盖：{summary['trade_date_min']} ~ {summary['trade_date_max']}（共 {summary['trade_days_count']} 个交易日）",
        f"- 全主板K线：{summary['stock_count']} 只股票 ｜ {summary['total_rows']:,} 行双轨K线 ｜ 总库压缩体积 **{total_size_mb:.2f} MB**",
        f"- 企业基本面与行业：共 {fund_cnt} 只（含行业分类 {ind_covered} 只 + 市值/PE/PB/ROE/营收净利增速/亏损标记）",
        f"- 预计算技术与筹码指标：{len(ind_files)} 个半年精简分片 ｜ {ind_rows_total:,} 行（最大单文件 `{max_file_name}` {max_file_mb:.2f} MB · {_drive_fit_tag}）",
        f"- 大盘基准与宽度：7大指数 {bench_days} 日（{summary['benchmark_range']}）｜ 每日冰点宽度表 {breadth_days} 日",
        f"- 四重门禁明细：缺日历={len(missing_cal_days)} ｜ 空/负价={nan_price_rows} ｜ 高低倒挂={bad_ohlc_rows} ｜ 跨年大跳变={extreme_jump_cnt}",
        "",
        "## 按年行情分片清单（ZSTD 压缩 Parquet）",
    ]
    for fs in file_stats:
        lines.append(
            f"- `{fs['file']}`：{fs['stocks']} 只 ｜ {fs['rows']:,} 行 ｜ {fs['date_min']}~{fs['date_max']} ｜ {fs['size_mb']:.2f} MB ｜ sha256:{fs['sha256']}"
        )
    # V3.1 全维度扩展资产表体检清单
    v30_globs = [
        "lhb_daily.parquet", "lhb_org.parquet",
        "events_unlock_reduce.parquet", "news_telegraph_daily.parquet",
        "fund_flow_daily_*.parquet", "fund_flow_daily.parquet", "fund_flow_sina_*.parquet", "auction_0925_daily.parquet",
        "popularity_daily.parquet",
        "bars5m_*.parquet", "kline_5m_*.parquet", "zt_quality_daily.parquet",
        "cb_risk_daily.parquet", "signal_slippage_journal.parquet",
        "sector_daily_6y.parquet", "zt_ladder_6y.parquet",
    ]
    v30_stats = []
    for pat in v30_globs:
        for p in sorted(vault_dir.glob(pat)):
            if not p.is_file():
                continue
            sz = p.stat().st_size / (1024.0 * 1024.0)
            rcnt = 0
            dmin, dmax = "", ""
            try:
                _dfv = read_table_safe(p)
                rcnt = len(_dfv)
                if "trade_date" in _dfv.columns and rcnt > 0:
                    _ds = _dfv["trade_date"].astype(str).dropna()
                    if len(_ds) > 0:
                        dmin, dmax = str(_ds.min())[:10], str(_ds.max())[:10]
            except Exception:
                pass
            v30_stats.append({"file": p.name, "rows": rcnt, "date_min": dmin, "date_max": dmax, "size_mb": round(sz, 2)})
            if sz > 50.0:
                warnings.append(f"V3.0 分片 {p.name} 体积 {sz:.2f} MB 超过 50MB 建议拆分")
    summary["v30_tables"] = v30_stats

    _prev_m_v32 = _load_vault_json_safe(vault_dir / "manifest_meta.json", {})
    _sh_map = _load_vault_json_safe(vault_dir / "source_health.json", {})
    if not _sh_map and isinstance(_prev_m_v32, dict):
        _sh_map = dict(_prev_m_v32.get("source_health") or {})
    _ex_rec = _load_vault_json_safe(vault_dir / "ex_div_reconcile.json", {})
    if not _ex_rec and isinstance(_prev_m_v32, dict):
        _ex_rec = dict(_prev_m_v32.get("ex_div_reconcile") or {})
    summary["source_health"] = _sh_map
    summary["ex_div_reconcile"] = _ex_rec
    for _mk, _mv in (_sh_map or {}).items():
        if isinstance(_mv, dict) and _mv.get("status") == "EMPTY_OR_BLOCKED":
            warnings.append(f"数据源[{_mk}] 本次抓取为空/疑似限流({_mv.get('primary', '')}: {_mv.get('note', '')})")
    if isinstance(_ex_rec, dict) and int(_ex_rec.get("mismatch_cnt") or 0) > 0:
        warnings.append(f"除权双源对账发现 {_ex_rec['mismatch_cnt']} 只偏差({_ex_rec.get('trade_date', '')})，请复核复权因子")
    if v30_stats:
        lines.append("")
        lines.append("## V3.0 全维度扩展资产表（ZSTD 压缩 Parquet · 单文件<50MB）")
        for vs in v30_stats:
            lines.append(f"- `{vs['file']}`：{vs['rows']:,} 行 ｜ {vs['date_min']}~{vs['date_max']} ｜ {vs['size_mb']:.2f} MB")

    if _sh_map or _ex_rec:
        lines.append("")
        lines.append("## 数据源健康状态与除权双源对账 (V3.2)")
        for _mk, _mv in sorted((_sh_map or {}).items()):
            if not isinstance(_mv, dict):
                continue
            _st_ic = "✅" if _mv.get("status") == "OK" else ("🟡" if _mv.get("status") == "FALLBACK_OK" else "🔴")
            _fb_s = f" -> 备源:{_mv['fallback']}" if _mv.get("fallback") else ""
            lines.append(
                f"- `{_mk}`：{_st_ic} {_mv.get('status')} | 主源:{_mv.get('primary', '')}{_fb_s} | 行数:{_mv.get('rows', 0)} | {_mv.get('note', '')}"
            )
        if isinstance(_ex_rec, dict) and _ex_rec.get("trade_date"):
            lines.append(
                f"- `除权双源对账({_ex_rec['trade_date']})`：除权 {_ex_rec.get('ex_div_total', 0)} 只 | 新浪核验 {_ex_rec.get('checked_cnt', 0)} 只 | 一致 {_ex_rec.get('matched_cnt', 0)} 只 | 偏差 {_ex_rec.get('mismatch_cnt', 0)} 只"
            )
    if warnings:
        lines.append("\n## 提示项")
        lines.extend(f"- [WARN] {w}" for w in warnings)
    if errors:
        lines.append("\n## 致命异常（已拦截）")
        lines.extend(f"- [FATAL] {e}" for e in errors)

    report_text = "\n".join(lines) + "\n"
    if write_report:
        atomic_write_text(vault_dir / "manifest_meta.json", json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
        atomic_write_text(Path("docs/vault_health_report.txt"), report_text)
    return passed, summary, report_text


# ==============================================================================
# 毫秒级“本地优先 + 当天补差”全维度加载器（LocalMarketVault V2.0）
# ==============================================================================
class LocalMarketVault:
    def __init__(self, vault_dir: str | Path):
        self.vault_dir = Path(vault_dir)
        self.manifest = {}
        self.meta_by_code: dict[str, dict] = {}
        self.fundamentals_by_code: dict[str, dict] = {}
        self.bench_by_sym: dict[str, pd.DataFrame] = {}
        self.breadth_df: pd.DataFrame = pd.DataFrame()
        self.calendar_df: pd.DataFrame = pd.DataFrame()
        self.latest_indicators_by_code: dict[str, dict] = {}
        self._kline_by_code: dict[str, pd.DataFrame] = {}
        self._recent_loaded = False
        self._recent_lock = threading.Lock()
        self._gap_checked = False
        self._gap_days_needed = 0

    @classmethod
    def auto_discover(cls, explicit_dir: str | None = None):
        candidates = []
        if explicit_dir:
            candidates.append(Path(explicit_dir))
        env_dir = os.environ.get("DWL_VAULT_DIR", "").strip()
        if env_dir:
            candidates.append(Path(env_dir))
        candidates.extend(
            [
                Path("market_data_vault"),
                
            ]
        )
        for p in candidates:
            if p.is_dir() and (p / "manifest_meta.json").exists() and _list_daily_kline_files(p):
                return cls(p)
        return None

    def load_metadata_and_benchmarks(self):
        m_path = self.vault_dir / "manifest_meta.json"
        if m_path.exists():
            self.manifest = json.loads(m_path.read_text(encoding="utf-8"))
        meta_path = self.vault_dir / "stock_meta.parquet"
        if meta_path.exists():
            for row in read_table_safe(meta_path).to_dict(orient="records"):
                self.meta_by_code[str(row["code"]).strip()] = row
        fund_path = self.vault_dir / "stock_fundamentals.parquet"
        if fund_path.exists():
            for row in read_table_safe(fund_path).to_dict(orient="records"):
                self.fundamentals_by_code[str(row["code"]).strip()] = row
        bench_path = self.vault_dir / "benchmarks_6y.parquet"
        if bench_path.exists():
            bdf = read_table_safe(bench_path)
            for sym, g in bdf.groupby("symbol"):
                self.bench_by_sym[str(sym)] = g.sort_values("date").reset_index(drop=True)
        breadth_path = self.vault_dir / "market_breadth_6y.parquet"
        if breadth_path.exists():
            self.breadth_df = read_table_safe(breadth_path)
        cal_path = self.vault_dir / "trade_calendar_6y.parquet"
        if cal_path.exists():
            self.calendar_df = read_table_safe(cal_path)
        snap_path = self.vault_dir / "latest_indicators_snapshot.parquet"
        if snap_path.exists():
            for row in read_table_safe(snap_path).to_dict(orient="records"):
                self.latest_indicators_by_code[str(row["code"]).strip()] = row
        return self

    def get_stock_fundamental(self, code: str) -> dict:
        c = str(code or "").strip()
        if c.startswith(("sh", "sz", "bj")):
            c = c[2:]
        return dict(self.fundamentals_by_code.get(c) or self.meta_by_code.get(c) or {})

    def get_fundamentals_df(self) -> pd.DataFrame:
        fp = self.vault_dir / "stock_fundamentals.parquet"
        return read_table_safe(fp) if fp.exists() else pd.DataFrame(columns=FUNDAMENTAL_COLUMNS)

    def get_stock_latest_indicators(self, code: str) -> dict:
        c = str(code or "").strip()
        if c.startswith(("sh", "sz", "bj")):
            c = c[2:]
        return dict(self.latest_indicators_by_code.get(c) or {})

    def load_indicators_years(self, years=None, codes=None) -> pd.DataFrame:
        files = sorted(self.vault_dir.glob("indicators_*.parquet"))
        if years:
            yr_set = {str(y) for y in years}
            files = [fp for fp in files if fp.stem.replace("indicators_", "").split("_")[0] in yr_set]
        if not files:
            return pd.DataFrame(columns=INDICATOR_COLUMNS)
        flt = [("code", "in", [str(c).strip() for c in codes])] if codes else None
        dfs = [read_table_safe(fp, filters=flt) for fp in files]
        dfs = [d for d in dfs if not d.empty]
        return pd.concat(dfs, ignore_index=True) if dfs else pd.DataFrame(columns=INDICATOR_COLUMNS)

    def preload_codes(self, codes: list[str] | set[str] | None = None, recent_years_only: int = 0):
        year_files = _list_daily_kline_files(self.vault_dir)
        if not year_files:
            return self
        if recent_years_only > 0 and len(year_files) > recent_years_only:
            year_files = year_files[-recent_years_only:]
        code_filter = set(str(c).strip() for c in codes) if codes else None
        frames = []
        for fp in year_files:
            flt = [("code", "in", list(code_filter))] if code_filter is not None else None
            df_y = read_table_safe(fp, filters=flt)
            if not df_y.empty:
                frames.append(df_y)
        if not frames:
            return self
        full = pd.concat(frames, ignore_index=True)
        full = full.sort_values(["code", "date"]).reset_index(drop=True)
        self._kline_by_code = {str(c): g.reset_index(drop=True) for c, g in full.groupby("code", sort=False)}
        return self

    def _ensure_recent_loaded(self, days: int):
        if self._recent_loaded:
            return
        with self._recent_lock:
            if self._recent_loaded:
                return
            recent_yrs = 2 if days <= 360 else 0
            self.preload_codes(codes=None, recent_years_only=recent_yrs)
            self._recent_loaded = True

    def _check_gap_once(self, qq_fetcher=None):
        """只花 0.2 秒查一次上证近 15 日日线，精确算出本地库距最新交易日还缺几天（0天=完全最新直接本地秒读！）"""
        if self._gap_checked:
            return self._gap_days_needed
        with self._recent_lock:
            if self._gap_checked:
                return self._gap_days_needed
            vault_max = str(self.manifest.get("trade_date_max") or "")
            gap_n = 0
            if vault_max and qq_fetcher is not None:
                try:
                    sh_tail = qq_fetcher("sh000001", days=20, qfq=False)
                    if sh_tail is not None and not sh_tail.empty:
                        tail_dates = sorted(str(d)[:10] for d in sh_tail["date"].tolist())
                        today_s = bj_now().strftime("%Y-%m-%d")
                        # 排除今天盘中未收盘日（今天由 live quote 实时拼接），只数“昨天及之前”漏掉的交易日
                        hist_newer = [d for d in tail_dates if vault_max < d < today_s]
                        gap_n = len(hist_newer)
                except Exception:
                    gap_n = 0
            self._gap_days_needed = gap_n
            self._gap_checked = True
            return gap_n

    def get_fresh_daily_kline(self, symbol: str, days: int = 280, qfq: bool = True, qq_fetcher=None):
        """
        核心方法（前面有的直接在数据库里拿，当天/近几日没有的去网上补短尾）：
        - 支持指数 (sh000001 等) 与全部主板个股；
        - 若本地库已是最新历史(gap=0)：0 网络请求，直接返回本地历史 DataFrame；
        - 若本地库落后 1~12 个交易日：仅向腾讯拉取最近 25 天短窗口并无缝拼接（含除权缩放），绝不重拉整年！
        """
        sym = code_to_symbol(symbol)
        # 1. 指数通道
        if sym in self.bench_by_sym:
            bdf = self.bench_by_sym[sym]
            if not bdf.empty:
                df_b = bdf[["date", "open", "high", "low", "close", "vol", "amount"]].copy()
                df_b["turn_hist"] = np.nan
                gap_n = self._check_gap_once(qq_fetcher=qq_fetcher)
                if gap_n > 0 and qq_fetcher is not None:
                    tail = qq_fetcher(sym, days=min(40, gap_n + 12), qfq=False)
                    if tail is not None and not tail.empty:
                        df_b = pd.concat([df_b, tail], ignore_index=True).drop_duplicates(subset=["date"], keep="last").sort_values("date").reset_index(drop=True)
                if days > 0 and len(df_b) > days:
                    df_b = df_b.iloc[-days:].reset_index(drop=True)
                return df_b, True, "本地6年库(指数直读)"

        # 2. 个股通道
        self._ensure_recent_loaded(days=days)
        df_q, df_r, has_amt = self.get_stock_dual_track(sym, days=days)
        df_base = df_q if qfq else df_r
        if df_base is None or df_base.empty:
            return None, False, ""

        gap_n = self._check_gap_once(qq_fetcher=qq_fetcher)
        if gap_n > 0 and gap_n <= 15 and qq_fetcher is not None:
            tail = qq_fetcher(sym, days=min(35, gap_n + 12), qfq=qfq)
            if tail is not None and not tail.empty:
                # 若 qfq 模式下重叠锚点发生除权，原地缩放历史副本无缝衔接
                if qfq:
                    ov = sorted(set(df_base["date"]).intersection(set(tail["date"])))
                    if ov:
                        anc = ov[-1]
                        c_old = float(df_base.loc[df_base["date"] == anc, "close"].iloc[0])
                        c_new = float(tail.loc[tail["date"] == anc, "close"].iloc[0])
                        if c_old > 1e-6 and c_new > 1e-6:
                            ratio = c_new / c_old
                            if 0.05 < ratio < 20.0 and abs(ratio - 1.0) > 1e-4:
                                for col in ("open", "high", "low", "close"):
                                    df_base[col] = df_base[col] * ratio
                df_base = pd.concat([df_base, tail], ignore_index=True).drop_duplicates(subset=["date"], keep="last").sort_values("date").reset_index(drop=True)
                if days > 0 and len(df_base) > days:
                    df_base = df_base.iloc[-days:].reset_index(drop=True)
                return df_base, has_amt, "本地6年库+近尾补鲜"
        elif gap_n > 15:
            return None, False, ""

        return df_base, has_amt, "本地6年库直读"

    def get_benchmark_close_map(self, symbol: str) -> dict:
        bdf = self.bench_by_sym.get(symbol)
        if bdf is None or bdf.empty:
            return {}
        return dict(zip(bdf["date"].astype(str), bdf["close"].astype(float)))

    def get_stock_dual_track(self, code: str, days: int = 1950):
        c = str(code).strip()
        if c.startswith(("sh", "sz", "bj")):
            c = c[2:]
        g = self._kline_by_code.get(c)
        if g is None or g.empty:
            return None, None, False
        if days > 0 and len(g) > days:
            g = g.iloc[-days:].reset_index(drop=True)
        df_qfq = pd.DataFrame(
            {
                "date": g["date"].astype(str),
                "open": np.round(g["open_qfq"].to_numpy(dtype=np.float64), 4),
                "high": np.round(g["high_qfq"].to_numpy(dtype=np.float64), 4),
                "low": np.round(g["low_qfq"].to_numpy(dtype=np.float64), 4),
                "close": np.round(g["close_qfq"].to_numpy(dtype=np.float64), 4),
                "vol": g["vol"].astype(np.float64),
                "amount": g["amount"].astype(np.float64),
                "turn_hist": g["turn_hist"].astype(np.float64),
            }
        )
        df_raw = pd.DataFrame(
            {
                "date": g["date"].astype(str),
                "open": g["open_raw"].astype(np.float64),
                "high": g["high_raw"].astype(np.float64),
                "low": g["low_raw"].astype(np.float64),
                "close": g["close_raw"].astype(np.float64),
                "vol": g["vol"].astype(np.float64),
                "amount": g["amount"].astype(np.float64),
                "turn_hist": g["turn_hist"].astype(np.float64),
            }
        )
        meta = self.meta_by_code.get(c) or {}
        has_real_amt = bool(meta.get("has_real_amt", False))
        return df_qfq, df_raw, has_real_amt


# ==============================================================================
# 主流程：全量建库 (--build) / 每日盘后增量保鲜 (--update) / 仅刷基本面 (--fundamentals-only)
# ==============================================================================
def _fetch_universe_quotes(v98):
    all_syms = v98.gen_mainboard_symbols()
    quotes = v98.fetch_qt_batch(all_syms, allow_pre_open=True)
    missing = [s for s in all_syms if s not in quotes]
    if len(quotes) < 2500 and missing:
        quotes.update(v98.fetch_qt_batch(missing, allow_pre_open=True))

    valid = []
    for _sym, q in quotes.items():
        nm = str(q.get("name") or "").upper().strip()
        code = str(q.get("code") or "").strip()
        if not is_mainboard_code(code):
            continue
        if not nm or "退" in nm or (nm.startswith("S") and not nm.startswith(("ST", "*ST"))):
            continue
        if float(q.get("close") or 0) <= 0 and float(q.get("prev_close") or 0) <= 0:
            continue
        qc = dict(q)
        qc["code"] = code
        qc["symbol"] = code_to_symbol(code)
        qc["_is_curr_st"] = "ST" in nm
        valid.append(qc)
    valid.sort(key=lambda x: x["code"])
    return valid


def run_full_build(vault_dir: Path, workers: int = 28, max_stocks: int = 0, build_indicators: bool = True) -> int:
    ensure_parquet_engine()
    import core_v98 as v98

    t0 = time.time()
    vault_dir.mkdir(parents=True, exist_ok=True)
    v98.probe_em_once()

    print(f"🚀 [VAULT V2 FULL BUILD] 开始构建全维度6年真实量化数据库 -> {vault_dir}", flush=True)
    bench_df = build_benchmarks_df(max_attempts=5)
    atomic_write_parquet(bench_df, vault_dir / "benchmarks_6y.parquet")
    save_trade_calendar(vault_dir, bench_df)
    print(f"✅ 7大基准指数与完整交易日历已落盘: {len(bench_df)} 行", flush=True)

    universe = _fetch_universe_quotes(v98)
    if max_stocks > 0:
        universe = universe[:max_stocks]
    print(f"📋 扫描目标全主板股票池: {len(universe)} 只 (workers={workers})", flush=True)

    # 同步采集全主板企业档案、行业板块与核心财务基本面
    build_or_update_fundamentals(vault_dir, universe, force_deep_refresh=True)

    year_buckets: dict[str, list[pd.DataFrame]] = {}
    meta_rows = []
    retry_list = []

    def _worker(q, attempts=5):
        code = q["code"]
        df_qfq, df_raw, has_amt, st = fetch_stock_dual_from_net(v98, q["symbol"], QQ_CHUNKS_6Y, max_attempts=attempts)
        if st != "OK":
            return (st, q, None, False)
        vdf = merge_dual_to_vault_df(code, df_qfq, df_raw, is_curr_st=q["_is_curr_st"])
        if vdf.empty:
            return ("EMPTY_OK", q, None, False)
        return ("OK", q, vdf, has_amt)

    def _consume(q, vdf, has_amt):
        vdf = vdf[vdf["date"] >= START_WARMUP_DATE].reset_index(drop=True)
        if vdf.empty:
            return
        for yr, g in vdf.groupby(vdf["date"].str.slice(0, 4)):
            year_buckets.setdefault(str(yr), []).append(g.copy())
        meta_rows.append(
            {
                "code": q["code"],
                "symbol": q["symbol"],
                "name": str(q.get("name") or q["code"]),
                "float_mv": float(q.get("float_mv") or 0.0),
                "capital": float(q.get("capital") or 1.0),
                "close": float(q.get("close") or 0.0),
                "prev_close": float(q.get("prev_close") or 0.0),
                "is_curr_st": bool(q["_is_curr_st"]),
                "has_real_amt": bool(has_amt),
                "first_date": str(vdf["date"].iloc[0]),
                "last_date": str(vdf["date"].iloc[-1]),
                "total_bars": int(len(vdf)),
            }
        )

    done_cnt = 0
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(_worker, q, 5) for q in universe]
        for fut in as_completed(futs):
            done_cnt += 1
            try:
                st, q, vdf, has_amt = fut.result()
            except Exception:
                continue
            if st == "OK" and vdf is not None:
                _consume(q, vdf, has_amt)
            elif st == "NET_ERR":
                retry_list.append(q)
            if done_cnt % 400 == 0 or done_cnt == len(universe):
                print(f"  ⏳ 建库进度: {done_cnt}/{len(universe)} (成功 {len(meta_rows)} / 待补拉 {len(retry_list)}) | {time.time()-t0:.1f}s", flush=True)

    if retry_list:
        print(f"🛟 启动第二轮冷静补拉: {len(retry_list)} 只 (workers=4)...", flush=True)
        time.sleep(0.6)
        with ThreadPoolExecutor(max_workers=4) as ex2:
            for fut in as_completed([ex2.submit(_worker, q, 6) for q in retry_list]):
                try:
                    st, q, vdf, has_amt = fut.result()
                    if st == "OK" and vdf is not None:
                        _consume(q, vdf, has_amt)
                except Exception:
                    continue

    for yr in sorted(year_buckets.keys()):
        df_yr = pd.concat(year_buckets[yr], ignore_index=True)
        df_yr = df_yr.sort_values(["code", "date"]).drop_duplicates(subset=["code", "date"], keep="last").reset_index(drop=True)
        atomic_write_parquet(df_yr, vault_dir / f"kline_{yr}.parquet")
        print(f"💾 已落盘 kline_{yr}.parquet: {df_yr['code'].nunique()} 只 / {len(df_yr):,} 行", flush=True)

    meta_df = pd.DataFrame(meta_rows).sort_values("code").reset_index(drop=True)
    atomic_write_parquet(meta_df, vault_dir / "stock_meta.parquet")
    meta_by_code = {str(r["code"]): r for r in meta_rows}

    breadth_df = compute_market_breadth_from_vault(vault_dir, bench_df)
    atomic_write_parquet(breadth_df, vault_dir / "market_breadth_6y.parquet")
    print(f"📊 每日冰点情绪宽度表已生成: {len(breadth_df)} 个交易日", flush=True)

    if build_indicators:
        print("🧮 开始全量预计算 6 年 35+ 项核心技术与筹码指标库...", flush=True)
        rebuild_indicators_vault(vault_dir, bench_df, meta_by_code, only_recent_year=None)

    passed, summary, report_text = verify_vault_integrity(vault_dir, write_report=True)
    print(report_text, flush=True)
    (vault_dir / ".changed").write_text("1", encoding="utf-8")
    elapsed = round(time.time() - t0, 1)

    send_pushplus_alert(
        f"{'✅' if passed else '❌'} 全维度6年量化数据库建成 ({summary['total_size_mb']:.1f}MB)",
        f"### {'✅ V2.0 全维度6年本地量化数据库建成' if passed else '❌ 行情库体检未通过'}\n\n"
        f"- **覆盖区间**：{summary['trade_date_min']} ~ {summary['trade_date_max']}（{summary['trade_days_count']} 交易日）\n"
        f"- **全主板K线**：{summary['stock_count']} 只 ｜ {summary['total_rows']:,} 行双轨K线\n"
        f"- **企业档案/财务**：{summary['fundamentals_count']} 只（含行业分类 {summary['industry_covered_count']} 只）\n"
        f"- **预计算技术/筹码指标**：{summary['indicator_shards']} 个年片 ｜ {summary['indicator_rows']:,} 行\n"
        f"- **总压缩体积**：**{summary['total_size_mb']:.2f} MB** ｜ **总耗时**：{elapsed} 秒\n\n"
        f"> 👉 从今天起，日常选股、诊股、6年回测与 GitHub 量化实验室全部直接本地秒读历史库，每天15:35自动增量保鲜！",
    )
    return 0 if passed else 1


def run_incremental_update(vault_dir: Path, workers: int = 28, lookback_days: int = 18, build_indicators: bool = True) -> int:
    ensure_parquet_engine()
    import core_v98 as v98

    t0 = time.time()
    changed_flag = vault_dir / ".changed"
    if changed_flag.exists():
        changed_flag.unlink()

    if not (vault_dir / "manifest_meta.json").exists() or not _list_daily_kline_files(vault_dir):
        print("⚠️ 未发现现有行情库，自动转为首次全量 V2 建库...", flush=True)
        return run_full_build(vault_dir, workers=workers, build_indicators=build_indicators)

    prev_manifest = json.loads((vault_dir / "manifest_meta.json").read_text(encoding="utf-8"))
    prev_max_date = str(prev_manifest.get("trade_date_max") or "")
    v98.probe_em_once()

    bench_df = build_benchmarks_df(max_attempts=5)
    # 盘后防日线归档延迟补齐：若已过15:05且实时收盘快照已有今日数据，自动补齐指数与基准交易日
    _now_inc = bj_now()
    _after_close_inc = (_now_inc.weekday() < 5 and (_now_inc.hour * 60 + _now_inc.minute) >= (15 * 60 + 5)) or (_now_inc.weekday() >= 5)
    if _after_close_inc:
        try:
            _b_qts = v98.fetch_qt_batch([sym for sym, _ in BENCHMARK_SYMBOLS], allow_pre_open=False)
            _extra_b = []
            for _sym, _nm in BENCHMARK_SYMBOLS:
                _bq = _b_qts.get(_sym)
                if not _bq:
                    continue
                _bqd = str(_bq.get("date") or "").strip()[:10]
                _bqc = float(_bq.get("close") or 0.0)
                if len(_bqd) == 10 and _bqc > 0.0 and float(_bq.get("vol") or 0.0) > 0.0:
                    _sub_b = bench_df[bench_df["symbol"] == _sym] if not bench_df.empty else pd.DataFrame()
                    _sub_max = str(_sub_b["date"].max()) if not _sub_b.empty else ""
                    if _bqd > _sub_max:
                        _bpc = float(_bq.get("prev_close") or _bqc)
                        _bpct = round(((_bqc / _bpc - 1.0) * 100.0), 3) if _bpc > 1e-6 else 0.0
                        _extra_b.append({
                            "symbol": _sym, "name": _nm, "date": _bqd,
                            "open": float(_bq.get("open") or _bqc), "high": float(_bq.get("high") or _bqc),
                            "low": float(_bq.get("low") or _bqc), "close": _bqc,
                            "vol": float(_bq.get("vol") or 0.0), "amount": float(_bq.get("amount") or 0.0),
                            "pct": _bpct,
                        })
            if _extra_b:
                bench_df = pd.concat([bench_df, pd.DataFrame(_extra_b)], ignore_index=True)
                bench_df = bench_df.sort_values(["symbol", "date"]).drop_duplicates(subset=["symbol", "date"], keep="last").reset_index(drop=True)
                print(f"⚡ [盘后快照自愈] 已从腾讯实时收盘快照补齐 {len(_extra_b)} 条最新指数收盘日线 ({_extra_b[0]['date']})", flush=True)
        except Exception as _bq_err:
            print(f"ℹ️ 指数收盘快照补齐跳过: {_bq_err}", flush=True)
    sh_dates = sorted(bench_df[bench_df["symbol"] == "sh000001"]["date"].tolist()) if not bench_df.empty else []
    latest_mkt_date = sh_dates[-1] if sh_dates else ""
    if not latest_mkt_date:
        print("❌ 无法获取上证最新交易日，中止本次增量更新以保护原库。", flush=True)
        return 1

    # 检查是否缺少基本面表或指标表（兼容从 V1 平滑无缝升级到 V2）
    _has_hy_ind = bool(list(vault_dir.glob("indicators_*_H*.parquet")))
    _ind_cov_now = int(prev_manifest.get("industry_covered_count") or 0)
    _stk_cnt_now = int(prev_manifest.get("stock_count") or 3000)
    _low_ind_cov = _ind_cov_now < max(100, int(_stk_cnt_now * 0.90))
    missing_v2_tables = (not (vault_dir / "stock_fundamentals.parquet").exists()) or _low_ind_cov or (build_indicators and not _has_hy_ind)
    if prev_max_date and latest_mkt_date <= prev_max_date and (not missing_v2_tables):
        print(f"⏭️ 全维度量化库已是最新交易日 ({prev_max_date})，无需重复更新。", flush=True)
        verify_vault_integrity(vault_dir, write_report=True)
        return 0

    print(f"🔄 [VAULT V2 INCREMENTAL] 同步更新 {prev_max_date} -> {latest_mkt_date}（仅补最新短窗口 + 自动校准除权）...", flush=True)
    atomic_write_parquet(bench_df, vault_dir / "benchmarks_6y.parquet")
    save_trade_calendar(vault_dir, bench_df)

    universe = _fetch_universe_quotes(v98)
    build_or_update_fundamentals(vault_dir, universe, force_deep_refresh=missing_v2_tables)

    cur_year = latest_mkt_date[:4]
    if prev_max_date and latest_mkt_date > prev_max_date:
        anchor_dt = datetime.strptime(prev_max_date, "%Y-%m-%d") - timedelta(days=lookback_days)
        start_inc = anchor_dt.strftime("%Y-%m-%d")
        inc_chunks = [(start_inc, latest_mkt_date)]

        cur_yr_path = vault_dir / f"kline_{cur_year}.parquet"
        df_cur_yr = read_table_safe(cur_yr_path) if cur_yr_path.exists() else pd.DataFrame(columns=KLINE_COLUMNS)

        old_anchor_map = {}
        for fp in _list_daily_kline_files(vault_dir)[-2:]:
            d_tmp = read_table_safe(fp, columns=["code", "date", "close_qfq", "close_raw"])
            if not d_tmp.empty:
                for row in d_tmp.sort_values("date").groupby("code", as_index=False).last().itertuples(index=False):
                    old_anchor_map[str(row.code)] = (str(row.date), float(row.close_qfq), float(row.close_raw))

        known_codes = set(old_anchor_map.keys())
        new_frames = []
        ex_div_scales: dict[str, float] = {}
        meta_updates = []
        retry_list = []

        def _inc_worker(q, attempts=4):
            code = q["code"]
            use_chunks = inc_chunks if (code in known_codes) else QQ_CHUNKS_6Y
            df_qfq, df_raw, has_amt, st = fetch_stock_dual_from_net(v98, q["symbol"], use_chunks, max_attempts=attempts)
            if st != "OK":
                return (st, q, None, has_amt)
            # 若盘后 fqkline 归档延迟尚未含 latest_mkt_date，而腾讯收盘快照已有今日真实成交，自动补齐今日行
            _qd_s = str(q.get("date") or "").strip()[:10]
            _qc_s = float(q.get("close") or 0.0)
            _qv_s = float(q.get("vol") or 0.0)
            if _qd_s == latest_mkt_date and _qc_s > 0.0 and _qv_s > 0.0 and (not q.get("is_pre_open")):
                _q_row = {
                    "date": _qd_s,
                    "open": float(q.get("open") or _qc_s),
                    "high": float(q.get("high") or _qc_s),
                    "low": float(q.get("low") or _qc_s),
                    "close": _qc_s,
                    "vol": _qv_s,
                    "amount": float(q.get("amount") or (_qc_s * _qv_s * 100.0)),
                    "turn_hist": float(q.get("turnover") or 0.0) if float(q.get("turnover") or 0.0) > 0 else np.nan,
                }
                if (df_raw is not None) and (not df_raw.empty) and str(df_raw["date"].max()) < _qd_s:
                    df_raw = pd.concat([df_raw, pd.DataFrame([_q_row])], ignore_index=True)
                if (df_qfq is not None) and (not df_qfq.empty) and str(df_qfq["date"].max()) < _qd_s:
                    df_qfq = pd.concat([df_qfq, pd.DataFrame([_q_row])], ignore_index=True)
            vdf = merge_dual_to_vault_df(code, df_qfq, df_raw, is_curr_st=q["_is_curr_st"])
            return ("OK", q, vdf, has_amt)

        def _consume_inc(q, vdf, has_amt):
            if vdf is None or vdf.empty:
                return
            code = q["code"]
            old_info = old_anchor_map.get(code)
            if old_info is not None:
                anc_date, old_qfq, _ = old_info
                hit_anc = vdf[vdf["date"] == anc_date]
                if not hit_anc.empty and old_qfq > 1e-6:
                    new_qfq = float(hit_anc["close_qfq"].iloc[0])
                    ratio = new_qfq / old_qfq
                    if 0.05 < ratio < 20.0 and abs(ratio - 1.0) > 5e-4:
                        ex_div_scales[code] = ratio
            new_frames.append(vdf)
            meta_updates.append((q, has_amt))

        with ThreadPoolExecutor(max_workers=workers) as ex:
            for fut in as_completed([ex.submit(_inc_worker, q, 4) for q in universe]):
                try:
                    st, q, vdf, has_amt = fut.result()
                except Exception:
                    continue
                if st == "OK" and vdf is not None and not vdf.empty:
                    _consume_inc(q, vdf, has_amt)
                elif st == "NET_ERR":
                    retry_list.append(q)

        if retry_list:
            with ThreadPoolExecutor(max_workers=4) as ex2:
                for fut in as_completed([ex2.submit(_inc_worker, q, 5) for q in retry_list]):
                    try:
                        st, q, vdf, has_amt = fut.result()
                        if st == "OK" and vdf is not None and not vdf.empty:
                            _consume_inc(q, vdf, has_amt)
                    except Exception:
                        continue

        if not new_frames:
            print("❌ 增量拉取结果为空，保留原库不做覆盖。", flush=True)
            return 1

        if ex_div_scales:
            print(f"✂️ 检测到 {len(ex_div_scales)} 只股票发生分红/除权，本地无损缩放历史前复权因子...", flush=True)
            if not df_cur_yr.empty:
                m_cur = df_cur_yr["code"].isin(ex_div_scales.keys())
                if m_cur.any():
                    facs = df_cur_yr.loc[m_cur, "code"].map(ex_div_scales).to_numpy(dtype=np.float64)
                    for col in ("open_qfq", "high_qfq", "low_qfq", "close_qfq", "adj_factor"):
                        _v = df_cur_yr[col].to_numpy(dtype=np.float64, copy=True); _v[m_cur.to_numpy(dtype=bool)] *= facs; df_cur_yr[col] = _v
            apply_ex_dividend_scales_to_history(vault_dir, ex_div_scales, exclude_year=cur_year)
            _tx_raw_chk = {q["code"]: float(q.get("close") or 0.0) for q, _ in meta_updates if q["code"] in ex_div_scales}
            reconcile_ex_dividend_with_sina(vault_dir, ex_div_scales, latest_mkt_date, tx_raw_by_code=_tx_raw_chk)

        inc_all = pd.concat(new_frames, ignore_index=True)
        inc_all = inc_all[inc_all["date"] >= START_WARMUP_DATE]
        st_lookup = {q["code"]: bool(q["_is_curr_st"]) for q in universe}
        for yr, g_new in inc_all.groupby(inc_all["date"].str.slice(0, 4)):
            yr_s = str(yr)
            yr_fp = vault_dir / f"kline_{yr_s}.parquet"
            old_df = df_cur_yr if yr_s == cur_year else (read_table_safe(yr_fp) if yr_fp.exists() else pd.DataFrame(columns=KLINE_COLUMNS))
            merged = pd.concat([old_df, g_new], ignore_index=True)
            merged = merged.sort_values(["code", "date"]).drop_duplicates(subset=["code", "date"], keep="last").reset_index(drop=True)
            rebuilt = [compute_stock_flags(cg.copy(), is_curr_st=st_lookup.get(str(cd), False)) for cd, cg in merged.groupby("code", sort=False)]
            merged_clean = pd.concat(rebuilt, ignore_index=True)[KLINE_COLUMNS]
            atomic_write_parquet(merged_clean, yr_fp)
            print(f"💾 已更新 kline_{yr_s}.parquet: {merged_clean['code'].nunique()} 只 / {len(merged_clean):,} 行", flush=True)

        meta_path = vault_dir / "stock_meta.parquet"
        old_meta = {str(r["code"]): r for r in read_table_safe(meta_path).to_dict(orient="records")} if meta_path.exists() else {}
        for q, has_amt in meta_updates:
            cd = q["code"]
            rec = old_meta.get(cd, {})
            rec.update(
                {
                    "code": cd,
                    "symbol": q["symbol"],
                    "name": str(q.get("name") or cd),
                    "float_mv": float(q.get("float_mv") or rec.get("float_mv") or 0.0),
                    "capital": float(q.get("capital") or rec.get("capital") or 1.0),
                    "close": float(q.get("close") or rec.get("close") or 0.0),
                    "prev_close": float(q.get("prev_close") or rec.get("prev_close") or 0.0),
                    "is_curr_st": bool(q["_is_curr_st"]),
                    "has_real_amt": bool(has_amt or rec.get("has_real_amt", False)),
                    "last_date": latest_mkt_date,
                }
            )
            rec.setdefault("first_date", start_inc)
            rec.setdefault("total_bars", 0)
            old_meta[cd] = rec
        atomic_write_parquet(pd.DataFrame(list(old_meta.values())).sort_values("code").reset_index(drop=True), meta_path)

        breadth_df = compute_market_breadth_from_vault(vault_dir, bench_df)
        atomic_write_parquet(breadth_df, vault_dir / "market_breadth_6y.parquet")

    meta_by_code = {str(r["code"]): r for r in read_table_safe(vault_dir / "stock_meta.parquet").to_dict(orient="records")} if (vault_dir / "stock_meta.parquet").exists() else {}
    if build_indicators:
        # 首次补全指标库时全量算 2021~最新；日常增量仅重算当年分片（耗时约 20 秒！）
        only_yr = None if not list(vault_dir.glob("indicators_*_H*.parquet")) else cur_year
        rebuild_indicators_vault(vault_dir, bench_df, meta_by_code, only_recent_year=only_yr)

    passed, summary, report_text = verify_vault_integrity(vault_dir, write_report=True)
    print(report_text, flush=True)
    if not passed:
        send_pushplus_alert(
            f"❌ 行情库增量体检未通过 ({latest_mkt_date})",
            f"### ❌ 6年行情库增量保鲜触发熔断\n\n- **日期**：{latest_mkt_date}\n- **异常**：{'; '.join(summary['errors'])}\n\n> 👉 已拦截上传保护云端旧库，回 Gemini 发 **「查报错」** 即可自动处理。",
        )
        return 1
    changed_flag.write_text("1", encoding="utf-8")
    print(f"✅ V2.1 增量保鲜/升级完成 ({prev_max_date} -> {latest_mkt_date} | 耗时 {time.time()-t0:.1f}s)", flush=True)
    if missing_v2_tables:
        _m_mb = summary.get("max_file_mb", 0)
        _m_nm = summary.get("max_file_name", "")
        send_pushplus_alert(
            f"✅ 6年库 V2.1 瘦身与全行业补齐完成 ({summary['total_size_mb']:.1f}MB)",
            f"### ✅ V2.1 升级圆满完成（100% 兼容网盘自动同步）\n\n"
            f"- **企业行业覆盖**：**{summary['industry_covered_count']} / {summary['fundamentals_count']}** 只（全主板分页已补齐）\n"
            f"- **指标分片瘦身**：{summary['indicator_shards']} 个半年精简分片 ｜ 最大单文件 **{_m_mb:.2f} MB** (`{_m_nm}`)\n"
            f"- **全库压缩体积**：**{summary['total_size_mb']:.2f} MB** ｜ 体检结果：**PASS**\n\n"
            f"> 👉 激活 V4.1 中枢脚本后，全部 K 线、基本面与 35+ 项历史指标将 100% 无损自动镜像进你的 Google 网盘！",
        )
    return 0


def run_fundamentals_only(vault_dir: Path) -> int:
    ensure_parquet_engine()
    import core_v98 as v98

    vault_dir.mkdir(parents=True, exist_ok=True)
    universe = _fetch_universe_quotes(v98)
    build_or_update_fundamentals(vault_dir, universe, force_deep_refresh=True)
    (vault_dir / ".changed").write_text("1", encoding="utf-8")
    if (vault_dir / "manifest_meta.json").exists():
        _p_ok, _p_sum, _ = verify_vault_integrity(vault_dir, write_report=True)
        _ic = int(_p_sum.get("industry_covered_count") or 0)
        _fc = int(_p_sum.get("fundamentals_count") or 0)
        _cp = round(_ic / max(_fc, 1) * 100.0, 1)
        send_pushplus_alert(
            f"✅ V2.2 全主板行业覆盖补齐完成 ({_ic}/{_fc} · {_cp}%)",
            f"### ✅ 6年量化库 V2.2 全行业三通道补齐完成\n\n"
            f"- **行业覆盖**：**{_ic} / {_fc}** 只（覆盖率 **{_cp}%**）\n"
            f"- **拉取通道**：东财分市场 + 行业板块反查 + 新浪行业兜底（0重复重算K线）\n\n"
            f"> 👉 新版 `stock_fundamentals.parquet` 与 `manifest_meta.json` 已更新，5 分钟内自动增量同步至网盘。",
        )
    if False:
        verify_vault_integrity(vault_dir, write_report=True)
    return 0



# ==============================================================================
# V3.0 全维度 5 大扩展资产表引擎（零破坏现有 kline/indicators 表结构，单文件 <50MB）
# ==============================================================================
def _v30_mark_changed(vault_dir: Path):
    try:
        (vault_dir / ".changed").write_text(bj_now_str() + "\n", encoding="utf-8")
    except Exception:
        pass


def _v30_merge_dedup_parquet(path: Path, new_df: pd.DataFrame, subset_cols: list[str], sort_cols: list[str] | None = None) -> int:
    if new_df is None or new_df.empty:
        return 0
    old_df = read_table_safe(path) if path.is_file() else pd.DataFrame()
    merged = pd.concat([old_df, new_df], ignore_index=True) if (old_df is not None and not old_df.empty) else new_df.copy()
    valid_sub = [c for c in subset_cols if c in merged.columns]
    if valid_sub:
        merged = merged.drop_duplicates(subset=valid_sub, keep="last")
    if sort_cols:
        valid_sort = [c for c in sort_cols if c in merged.columns]
        if valid_sort:
            merged = merged.sort_values(valid_sort).reset_index(drop=True)
    atomic_write_parquet(merged, path)
    return len(merged)


def sync_v30_lhb_tables(vault_dir: Path, backfill_6y: bool = False) -> tuple[int, int]:
    """V3.0 表1: lhb_daily.parquet & lhb_org.parquet（支持6年全历史回补 + 17:45 每日增量）"""
    ensure_parquet_engine()
    sess = _get_session()
    hdr = {"User-Agent": "Mozilla/5.0", "Referer": "https://data.eastmoney.com/"}
    lhb_path = vault_dir / "lhb_daily.parquet"
    org_path = vault_dir / "lhb_org.parquet"
    need_backfill_lhb = backfill_6y or (not lhb_path.is_file())
    need_backfill_org = backfill_6y or (not org_path.is_file())

    # 1) 龙虎榜主榜
    max_pages_lhb = 95 if need_backfill_lhb else 3
    lhb_rows = []
    for pg in range(1, max_pages_lhb + 1):
        try:
            url = (
                "https://datacenter-web.eastmoney.com/api/data/v1/get"
                f"?sortColumns=TRADE_DATE,SECURITY_CODE&sortTypes=-1,1&pageSize=500&pageNumber={pg}"
                "&reportName=RPT_DAILYBILLBOARD_DETAILSNEW"
                "&columns=SECURITY_CODE,SECURITY_NAME_ABBR,TRADE_DATE,CLOSE_PRICE,CHANGE_RATE,"
                "BILLBOARD_BUY_AMT,BILLBOARD_SELL_AMT,BILLBOARD_NET_AMT,TURNOVERRATE,EXPLANATION"
            )
            r = sess.get(url, headers=hdr, timeout=8.0)
            if r.status_code != 200:
                break
            data = (((r.json() or {}).get("result") or {}).get("data")) or []
            if not data:
                break
            stop_early = False
            for x in data:
                dt = str(x.get("TRADE_DATE") or "")[:10]
                if dt < "2021-01-01":
                    stop_early = True
                    continue
                code = str(x.get("SECURITY_CODE") or "").strip()[:6]
                if not is_mainboard_code(code):
                    continue
                lhb_rows.append({
                    "trade_date": dt,
                    "code": code,
                    "name": str(x.get("SECURITY_NAME_ABBR") or "").strip(),
                    "close": _safe_float(x.get("CLOSE_PRICE"), np.nan),
                    "change_pct": _safe_float(x.get("CHANGE_RATE"), np.nan),
                    "buy_amt_wan": round(_safe_float(x.get("BILLBOARD_BUY_AMT"), 0.0) / 10000.0, 2),
                    "sell_amt_wan": round(_safe_float(x.get("BILLBOARD_SELL_AMT"), 0.0) / 10000.0, 2),
                    "net_amt_wan": round(_safe_float(x.get("BILLBOARD_NET_AMT"), 0.0) / 10000.0, 2),
                    "turn_pct": _safe_float(x.get("TURNOVERRATE"), np.nan),
                    "reason": str(x.get("EXPLANATION") or "")[:64],
                })
            if stop_early:
                break
        except Exception:
            break

    n_lhb = _v30_merge_dedup_parquet(lhb_path, pd.DataFrame(lhb_rows), ["trade_date", "code"], ["trade_date", "code"]) if lhb_rows else 0

    # 2) 龙虎榜机构席位明细
    max_pages_org = 75 if need_backfill_org else 3
    org_rows = []
    for pg in range(1, max_pages_org + 1):
        try:
            url = (
                "https://datacenter-web.eastmoney.com/api/data/v1/get"
                f"?sortColumns=TRADE_DATE,SECURITY_CODE&sortTypes=-1,1&pageSize=500&pageNumber={pg}"
                "&reportName=RPT_ORGANIZATION_TRADE_DETAILS"
                "&columns=SECURITY_CODE,TRADE_DATE,BUY_AMT,SELL_AMT,NET_BUY_AMT"
            )
            r = sess.get(url, headers=hdr, timeout=8.0)
            if r.status_code != 200:
                break
            data = (((r.json() or {}).get("result") or {}).get("data")) or []
            if not data:
                break
            stop_early = False
            for x in data:
                dt = str(x.get("TRADE_DATE") or "")[:10]
                if dt < "2021-01-01":
                    stop_early = True
                    continue
                code = str(x.get("SECURITY_CODE") or "").strip()[:6]
                if not is_mainboard_code(code):
                    continue
                org_rows.append({
                    "trade_date": dt,
                    "code": code,
                    "name": str(x.get("SECURITY_NAME_ABBR") or "").strip(),
                    "org_buy_wan": round(_safe_float(x.get("BUY_AMT"), 0.0) / 10000.0, 2),
                    "org_sell_wan": round(_safe_float(x.get("SELL_AMT"), 0.0) / 10000.0, 2),
                    "org_net_wan": round(_safe_float(x.get("NET_BUY_AMT"), 0.0) / 10000.0, 2),
                    "org_buy_cnt": int(_safe_float(x.get("ORG_BUY_TIMES"), 0)),
                    "org_sell_cnt": int(_safe_float(x.get("ORG_SELL_TIMES"), 0)),
                })
            if stop_early:
                break
        except Exception:
            break

    n_org = _v30_merge_dedup_parquet(org_path, pd.DataFrame(org_rows), ["trade_date", "code"], ["trade_date", "code"]) if org_rows else 0
    _record_vault_source_health(
        vault_dir,
        "lhb_daily",
        "OK" if lhb_rows else "EMPTY_OR_BLOCKED",
        "eastmoney_datacenter",
        rows_fetched=len(lhb_rows),
        note="龙虎榜主榜+机构席位" if lhb_rows else "东财龙虎榜抓空或被限流",
    )
    if n_lhb > 0 or n_org > 0:
        _v30_mark_changed(vault_dir)
    print(f"🐉 [V3.0 龙虎榜] lhb_daily={n_lhb}行 | lhb_org={n_org}行", flush=True)
    return n_lhb, n_org


def sync_v30_events_and_news(vault_dir: Path, backfill_6y: bool = False, include_events: bool = True) -> tuple[int, int]:
    """V3.0 表2: events_unlock_reduce.parquet (6年解禁/减持/业绩预告) & news_telegraph_daily.parquet (财联社+东财7x24电报)"""
    ensure_parquet_engine()
    sess = _get_session()
    hdr = {"User-Agent": "Mozilla/5.0", "Referer": "https://data.eastmoney.com/"}
    ev_path = vault_dir / "events_unlock_reduce.parquet"
    nw_path = vault_dir / "news_telegraph_daily.parquet"
    n_ev, n_nw = 0, 0

    # C) 补齐缺失的 _re_mod 引用（确保 include_events=False 时也可用）
    import re as _re_mod  # noqa: F401
    if include_events:
        need_bf = backfill_6y or (not ev_path.is_file())
        ev_rows = []
        # A) 限售股解禁
        for pg in range(1, (25 if need_bf else 2) + 1):
            try:
                u = (
                    "https://datacenter-web.eastmoney.com/api/data/v1/get"
                    f"?sortColumns=FREE_DATE,SECURITY_CODE&sortTypes=-1,1&pageSize=500&pageNumber={pg}"
                    "&reportName=RPT_LIFT_STAGE&columns=SECURITY_CODE,SECURITY_NAME_ABBR,FREE_DATE,FREE_RATIO,LIFT_MARKET_CAP"
                )
                r = sess.get(u, headers=hdr, timeout=8.0)
                arr = (((r.json() or {}).get("result") or {}).get("data")) or []
                if not arr:
                    break
                for x in arr:
                    dt = str(x.get("FREE_DATE") or "")[:10]
                    c = str(x.get("SECURITY_CODE") or "").strip()[:6]
                    if dt < "2021-01-01" or not is_mainboard_code(c):
                        continue
                    ev_rows.append({
                        "trade_date": dt, "code": c, "name": str(x.get("SECURITY_NAME_ABBR") or "").strip(),
                        "event_type": "UNLOCK", "ratio_pct": round(_safe_float(x.get("FREE_RATIO"), 0.0) * 100.0, 2),
                        "amount_wan": round(_safe_float(x.get("LIFT_MARKET_CAP"), 0.0) / 10000.0, 1),
                        "summary": "限售股解禁",
                    })
            except Exception:
                break
        # B) 业绩预告
        for pg in range(1, (25 if need_bf else 2) + 1):
            try:
                u = (
                    "https://datacenter-web.eastmoney.com/api/data/v1/get"
                    f"?sortColumns=NOTICE_DATE,SECURITY_CODE&sortTypes=-1,1&pageSize=500&pageNumber={pg}"
                    "&reportName=RPT_PUBLIC_OP_NEWPREDICT&columns=SECURITY_CODE,SECURITY_NAME_ABBR,NOTICE_DATE,PREDICT_TYPE,ADD_AMP_LOWER"
                )
                r = sess.get(u, headers=hdr, timeout=8.0)
                arr = (((r.json() or {}).get("result") or {}).get("data")) or []
                if not arr:
                    break
                for x in arr:
                    dt = str(x.get("NOTICE_DATE") or "")[:10]
                    c = str(x.get("SECURITY_CODE") or "").strip()[:6]
                    if dt < "2021-01-01" or not is_mainboard_code(c):
                        continue
                    ev_rows.append({
                        "trade_date": dt, "code": c, "name": str(x.get("SECURITY_NAME_ABBR") or "").strip(),
                        "event_type": "EARNINGS", "ratio_pct": round(_safe_float(x.get("ADD_AMP_LOWER"), 0.0), 2),
                        "amount_wan": 0.0, "summary": str(x.get("PREDICT_TYPE") or "")[:36],
                    })
            except Exception:
                break
        if ev_rows:
            n_ev = _v30_merge_dedup_parquet(ev_path, pd.DataFrame(ev_rows), ["trade_date", "code", "event_type"], ["trade_date", "code"])
        # C) 硬雷公告（立案/问询函/监管函/减持/预亏/定增/配股/强赎）
        _risk_kw_re = _re_mod.compile(r"立案|调查|退市|风险警示|问询函|监管函|关注函|减持|预亏|巨亏|定增|配股|强赎|提前赎回")
        risk_rows = []
        for pg in range(1, (6 if need_bf else 4)):
            try:
                u_ann = (
                    "https://np-anotice-stock.eastmoney.com/api/security/ann"
                    f"?sr=-1&page_size=100&page_index={pg}&ann_type=A&client_source=web&f_node=0&s_node=0"
                )
                ra = sess.get(u_ann, headers=hdr, timeout=7.0)
                alist = (((ra.json() or {}).get("data") or {}).get("list")) or []
                if not alist:
                    break
                for x in alist:
                    title = str(x.get("title") or "").strip()
                    if not title or not _risk_kw_re.search(title):
                        continue
                    dt = str(x.get("notice_date") or "")[:10]
                    if dt < "2021-01-01":
                        continue
                    codes_x = x.get("codes") or []
                    for ci in codes_x:
                        c = str((ci or {}).get("stock_code") or "").strip()[:6]
                        nm = str((ci or {}).get("short_name") or "").strip()
                        if not is_mainboard_code(c):
                            continue
                        risk_rows.append({
                            "trade_date": dt, "code": c, "name": nm,
                            "event_type": "RISK_ANN", "ratio_pct": 0.0,
                            "amount_wan": 0.0, "summary": title[:48],
                        })
            except Exception:
                break
        _risk_src_status = "OK" if risk_rows else "EMPTY_OR_BLOCKED"
        _risk_fb = ""
        if not risk_rows:
            cn_risk_rows = _fetch_cninfo_market_risk_anns(sess, _risk_kw_re, max_pages=2)
            if cn_risk_rows:
                risk_rows.extend(cn_risk_rows)
                _risk_src_status = "FALLBACK_OK"
                _risk_fb = "cninfo_official"
                print(f"🛡️ [V3.2 巨潮官方兜底] 东财公告抓空，已切巨潮补齐 {len(cn_risk_rows)} 条硬雷公告", flush=True)
        _record_vault_source_health(
            vault_dir,
            "events_risk_ann",
            _risk_src_status,
            "eastmoney_anotice",
            fallback_src=_risk_fb,
            rows_fetched=len(risk_rows),
            note="硬雷公告入库" if risk_rows else "东财+巨潮均未抓到硬雷公告",
        )
        _record_vault_source_health(
            vault_dir,
            "events_unlock_earnings",
            "OK" if ev_rows else "EMPTY_OR_BLOCKED",
            "eastmoney_datacenter",
            rows_fetched=len(ev_rows),
            note="解禁与业绩预告" if ev_rows else "东财解禁/业绩预告抓空",
        )
        if risk_rows:
            n_rk = _v30_merge_dedup_parquet(ev_path, pd.DataFrame(risk_rows), ["trade_date", "code", "event_type", "summary"], ["trade_date", "code"])
            n_ev = max(n_ev, n_rk)

    # D) 每日归档新浪7x24（主源）+ 东财7x24（备源）
    today_ymd = bj_now().strftime("%Y-%m-%d")
    nw_rows = []
    _neg_re = _re_mod.compile(r"立案|调查|退市|减持|暴雷|巨亏|预亏|监管函|问询函|违约|关税|出口管制|整顿|强赎")
    _pos_re = _re_mod.compile(r"预增|回购|增持|中标|重大合同|政策利好|涨价|提价|获批|订单饱满")
    try:
        rs = sess.get("https://zhibo.sina.com.cn/api/zhibo/feed?page=1&page_size=60&zhibo_id=152", headers={"User-Agent": "Mozilla/5.0", "Referer": "https://finance.sina.com.cn/"}, timeout=6.0)
        s_list = ((((rs.json() or {}).get("result") or {}).get("data") or {}).get("feed") or {}).get("list") or []
        for x in s_list:
            txt_raw = str(x.get("rich_text") or "").strip()
            if not txt_raw:
                continue
            ctime = str(x.get("create_time") or "")
            dt = ctime[:10] if len(ctime) >= 10 and ctime[4:5] == "-" else today_ymd
            stag = "NEG" if _neg_re.search(txt_raw) else ("POS" if _pos_re.search(txt_raw) else "NEU")
            nw_rows.append({"trade_date": dt, "pub_time": ctime, "src": "新浪7x24", "title": txt_raw[:64], "content": txt_raw[:280], "sentiment": stag})
    except Exception:
        pass
    try:
        r2 = sess.get("https://np-listapi.eastmoney.com/comm/web/getNewsByColumns?client=web&biz=web_news_col&column=350&order=1&needInteractData=0&page_index=1&page_size=100", headers={"User-Agent": "Mozilla/5.0", "Referer": "https://kuaixun.eastmoney.com/"}, timeout=5.0)
        for x in ((((r2.json() or {}).get("data") or {}).get("list")) or []):
            title = str(x.get("title") or "").strip()[:80]
            content = str(x.get("summary") or "").strip()[:280]
            if not (title or content):
                continue
            txt = title + " " + content
            stag = "NEG" if _neg_re.search(txt) else ("POS" if _pos_re.search(txt) else "NEU")
            nw_rows.append({"trade_date": today_ymd, "pub_time": str(x.get("showTime") or ""), "src": "东财7x24", "title": title or content[:42], "content": content, "sentiment": stag})
    except Exception:
        pass
    if nw_rows:
        n_nw = _v30_merge_dedup_parquet(nw_path, pd.DataFrame(nw_rows), ["trade_date", "src", "title"], ["trade_date", "pub_time"])
    if n_ev > 0 or n_nw > 0:
        _v30_mark_changed(vault_dir)
    print(f"📰 [V3.1 事件与电报] events_unlock_reduce={n_ev}行 | news_telegraph_daily={n_nw}行", flush=True)
    return n_ev, n_nw


def sync_v30_fund_flow_daily(vault_dir: Path, backfill_120d: bool = False, workers: int = 20) -> int:
    """V3.0 表3: fund_flow_daily.parquet（支持近120日回补 + 15:35 每日全主板四档主力资金流永久累积）"""
    ensure_parquet_engine()
    sess = _get_session()
    ff_path = vault_dir / "fund_flow_daily.parquet"
    today_ymd = bj_now().strftime("%Y-%m-%d")
    rows = []

    has_any_ff = ff_path.is_file() or bool(list(vault_dir.glob("fund_flow_daily_*.parquet")))
    if backfill_120d or (not has_any_ff):
        meta_df = read_table_safe(vault_dir / "stock_meta.parquet")
        codes = [str(c).strip()[:6] for c in (meta_df["code"].tolist() if (meta_df is not None and not meta_df.empty and "code" in meta_df.columns) else []) if is_mainboard_code(str(c))]
        def _fetch_120d(c: str):
            secid = ("1." if c.startswith("6") else "0.") + c
            out = []
            try:
                u = f"https://push2his.eastmoney.com/api/qt/stock/fflow/daykline/get?lmt=120&klt=101&fields1=f1,f2,f3,f7&fields2=f51,f52,f53,f54,f55,f56,f57&secid={secid}"
                r = _get_session().get(u, headers={"User-Agent": "Mozilla/5.0"}, timeout=5.0)
                kl = (((r.json() or {}).get("data") or {}).get("klines")) or []
                for line in kl:
                    ps = str(line).split(",")
                    if len(ps) >= 7:
                        out.append({
                            "trade_date": ps[0][:10], "code": c,
                            "main_net_wan": np.float32(_safe_float(ps[1], 0.0) / 10000.0),
                            "small_net_wan": np.float32(_safe_float(ps[2], 0.0) / 10000.0),
                            "mid_net_wan": np.float32(_safe_float(ps[3], 0.0) / 10000.0),
                            "big_net_wan": np.float32(_safe_float(ps[4], 0.0) / 10000.0),
                            "super_net_wan": np.float32(_safe_float(ps[5], 0.0) / 10000.0),
                            "main_net_pct": np.float32(_safe_float(ps[6], 0.0)),
                        })
            except Exception:
                pass
            return out
        with ThreadPoolExecutor(max_workers=max(8, min(workers, 24))) as ex:
            for chunk in ex.map(_fetch_120d, codes):
                if chunk:
                    rows.extend(chunk)
    else:
        # 15:35 每日极速批量拉取全主板当日四档资金流
        for pg in range(1, 12):
            try:
                u = (
                    "https://push2.eastmoney.com/api/qt/clist/get"
                    f"?pn={pg}&pz=400&po=1&np=1&fltt=2&invt=2&fid=f62"
                    "&fs=m:0+t:6,m:0+t:13,m:1+t:2&fields=f12,f62,f66,f72,f78,f84,f184"
                )
                r = sess.get(u, headers={"User-Agent": "Mozilla/5.0"}, timeout=6.0)
                diff = (((r.json() or {}).get("data") or {}).get("diff")) or []
                if not diff:
                    break
                for d in diff:
                    c = str(d.get("f12") or "").strip()[:6]
                    if not is_mainboard_code(c):
                        continue
                    rows.append({
                        "trade_date": today_ymd, "code": c,
                        "main_net_wan": np.float32(_safe_float(d.get("f62"), 0.0) / 10000.0),
                        "super_net_wan": np.float32(_safe_float(d.get("f66"), 0.0) / 10000.0),
                        "big_net_wan": np.float32(_safe_float(d.get("f72"), 0.0) / 10000.0),
                        "mid_net_wan": np.float32(_safe_float(d.get("f78"), 0.0) / 10000.0),
                        "small_net_wan": np.float32(_safe_float(d.get("f84"), 0.0) / 10000.0),
                        "main_net_pct": np.float32(_safe_float(d.get("f184"), 0.0)),
                    })
                if len(diff) < 400:
                    break
            except Exception:
                break

    if rows:
        _record_vault_source_health(
            vault_dir,
            "fund_flow_daily",
            "OK",
            "eastmoney_push2",
            rows_fetched=len(rows),
            note="全主板4档主力资金流",
        )
    elif not backfill_120d:
        sina_fb = _fetch_sina_daily_flow_market_fallback(sess, today_ymd, max_pages=30)
        if sina_fb:
            yr_s = today_ymd[:4]
            n_sfb = _v30_merge_dedup_parquet(
                vault_dir / f"fund_flow_sina_{yr_s}.parquet",
                pd.DataFrame(sina_fb),
                ["trade_date", "code"],
                ["trade_date", "code"],
            )
            if n_sfb > 0:
                _v30_mark_changed(vault_dir)
            _record_vault_source_health(
                vault_dir,
                "fund_flow_daily",
                "FALLBACK_OK",
                "eastmoney_push2",
                fallback_src="sina_moneyflow",
                rows_fetched=len(sina_fb),
                note="东财4档抓空，已切新浪独立分片(不混口径)",
            )
            print(f"🛡️ [V3.2 资金流新浪兜底] 东财当日4档抓空，已写入 fund_flow_sina_{yr_s}.parquet ({len(sina_fb)} 只)", flush=True)
        else:
            _record_vault_source_health(
                vault_dir,
                "fund_flow_daily",
                "EMPTY_OR_BLOCKED",
                "eastmoney_push2",
                fallback_src="sina_moneyflow",
                rows_fetched=0,
                note="东财与新浪资金流均抓取为空",
            )

    # V55.6 按年拆分 fund_flow_daily_YYYY.parquet（单文件<25MB，满足云盘48MB上限）
    all_frames = []
    if ff_path.is_file():
        legacy_df = read_table_safe(ff_path)
        if legacy_df is not None and not legacy_df.empty:
            all_frames.append(legacy_df)
    if rows:
        all_frames.append(pd.DataFrame(rows))
    n_ff = 0
    if all_frames:
        merged_ff = pd.concat(all_frames, ignore_index=True)
        merged_ff["_yr"] = merged_ff["trade_date"].astype(str).str.slice(0, 4)
        for yr, grp in merged_ff.groupby("_yr"):
            if not str(yr).isdigit():
                continue
            yr_path = vault_dir / f"fund_flow_daily_{yr}.parquet"
            n_ff += _v30_merge_dedup_parquet(yr_path, grp.drop(columns=["_yr"]), ["trade_date", "code"], ["trade_date", "code"])
        if ff_path.is_file() and n_ff > 0:
            try:
                ff_path.unlink()
            except Exception:
                pass
        if n_ff > 0:
            _v30_mark_changed(vault_dir)
    print(f"💰 [V3.0 主力资金流·按年分片] fund_flow_daily_YYYY 合计={n_ff}行", flush=True)
    return n_ff


def _load_vault_mainboard_codes(vault_dir: Path, max_stocks: int = 0) -> list[str]:
    """从本地数据库读取全主板代码列表（零东财依赖）"""
    codes: list[str] = []
    for fname in ("stock_meta.parquet", "stock_fundamentals.parquet", "latest_indicators_snapshot.parquet"):
        p = vault_dir / fname
        if not p.is_file():
            continue
        df_m = read_table_safe(p, columns=["code"])
        if df_m is not None and not df_m.empty and "code" in df_m.columns:
            seen = set()
            for raw_c in df_m["code"].astype(str).tolist():
                c6 = raw_c.strip().zfill(6)[:6]
                if is_mainboard_code(c6) and c6 not in seen:
                    seen.add(c6)
                    codes.append(c6)
            if codes:
                break
    if max_stocks and max_stocks > 0:
        codes = codes[:max_stocks]
    return codes


def record_v30_auction_0925(vault_dir: Path, max_stocks: int = 0, dry_run: bool = False) -> int:
    """V3.1 表4A: auction_0925_daily.parquet（腾讯qt主源·零东财502·稳录全主板开盘幅/竞价额/买卖三档/委比/压单墙/外盘比）"""
    ensure_parquet_engine()
    sess = _get_session()
    today_ymd = bj_now().strftime("%Y-%m-%d")
    rec_ts = bj_now().strftime("%H:%M:%S")
    all_codes = _load_vault_mainboard_codes(vault_dir, max_stocks=max_stocks)
    if not all_codes:
        print("⚠️ [V3.1 09:25竞价] 本地无股票池元数据，跳过。", flush=True)
        return 0

    out_rows = []
    for i in range(0, len(all_codes), 80):
        grp = all_codes[i:i + 80]
        q_str = ",".join(("sh" if c.startswith("6") else "sz") + c for c in grp)
        txt = ""
        for _att in range(2):
            try:
                r = sess.get(f"https://qt.gtimg.cn/q={q_str}", timeout=6.0)
                r.encoding = "gbk"
                if r.status_code == 200 and "~" in r.text:
                    txt = r.text
                    break
            except Exception:
                time.sleep(0.25)
        if not txt:
            continue
        for line in txt.splitlines():
            if "~" not in line or '="' not in line:
                continue
            body = line.split('="', 1)[1].rsplit('"', 1)[0]
            p = body.split("~")
            if len(p) < 38:
                continue
            c = str(p[2] or "").strip()[:6]
            if not is_mainboard_code(c):
                continue
            nm = str(p[1] or "").strip()
            prev_c = _safe_float(p[4], 0.0)
            open_px = _safe_float(p[5], 0.0)
            if open_px <= 0:
                open_px = _safe_float(p[3], 0.0)
            if prev_c <= 0 or open_px <= 0:
                continue
            vol_hands = _safe_float(p[6], 0.0)
            outer_vol = _safe_float(p[7], 0.0)
            inner_vol = _safe_float(p[8], 0.0)
            b1p = _safe_float(p[9], 0.0)
            b1v, b2v, b3v = _safe_float(p[10], 0.0), _safe_float(p[12], 0.0), _safe_float(p[14], 0.0)
            a1p = _safe_float(p[19], 0.0)
            a1v, a2v, a3v = _safe_float(p[20], 0.0), _safe_float(p[22], 0.0), _safe_float(p[24], 0.0)
            raw_dt = str(p[30] or "").strip()
            q_ymd = f"{raw_dt[:4]}-{raw_dt[4:6]}-{raw_dt[6:8]}" if len(raw_dt) >= 8 and raw_dt[:8].isdigit() else today_ymd
            amt_wan = _safe_float(p[37], 0.0)
            if amt_wan <= 0 and vol_hands > 0:
                amt_wan = round(vol_hands * 100.0 * open_px / 10000.0, 2)
            bsum = b1v + b2v + b3v
            asum = a1v + a2v + a3v
            wb = ((bsum - asum) / (bsum + asum) * 100.0) if (bsum + asum) > 0 else 0.0
            out_r = (outer_vol / (outer_vol + inner_vol) * 100.0) if (outer_vol + inner_vol) > 0 else 50.0
            open_pct = (open_px - prev_c) / prev_c * 100.0
            out_rows.append({
                "trade_date": q_ymd, "rec_ts": rec_ts, "code": c, "name": nm,
                "prev_close": np.float32(prev_c), "open_px": np.float32(open_px),
                "open_pct": np.float32(round(open_pct, 2)), "auction_amt_wan": np.float32(round(amt_wan, 2)),
                "bid1_px": np.float32(b1p), "bid1_vol": np.int32(b1v), "bid2_vol": np.int32(b2v), "bid3_vol": np.int32(b3v),
                "ask1_px": np.float32(a1p), "ask1_vol": np.int32(a1v), "ask2_vol": np.int32(a2v), "ask3_vol": np.int32(a3v),
                "weibi_pct": np.float32(round(wb, 2)), "sell_wall_ratio": np.float32(round(asum / max(bsum, 1.0), 2)),
                "outer_ratio": np.float32(round(out_r, 2)),
            })
    if dry_run:
        sample_cols = list(out_rows[0].keys()) if out_rows else []
        print(f"🧪 [V3.1 09:25竞价五档·DRY-RUN] 本次验证抓取 {len(out_rows)}/{len(all_codes)} 只（不落盘脏数据），字段={sample_cols}", flush=True)
        return len(out_rows)
    n_auc = _v30_merge_dedup_parquet(vault_dir / "auction_0925_daily.parquet", pd.DataFrame(out_rows), ["trade_date", "code"], ["trade_date", "code"]) if out_rows else 0
    if n_auc > 0:
        _v30_mark_changed(vault_dir)
    print(f"⏰ [V3.1 09:25竞价五档·腾讯主源] auction_0925_daily={n_auc}行 (本次抓取 {len(out_rows)}/{len(all_codes)} 只)", flush=True)
    return n_auc


def sync_v30_kline_5m_daily(vault_dir: Path, workers: int = 24, backfill_days: int = 1, max_stocks: int = 0) -> int:
    """V3.1 表4B: bars5m_YYYY_H{1|2}.parquet（腾讯mkline主源·含累计VWAP分时均价线·支持回补近7日，避免与kline_*日线冲突）"""
    ensure_parquet_engine()
    codes = _load_vault_mainboard_codes(vault_dir, max_stocks=max_stocks)
    if not codes:
        print("⚠️ [V3.1 5分钟K线] 本地无股票池元数据，跳过。", flush=True)
        return 0
    lmt = 48 if backfill_days <= 1 else min(320, int(backfill_days) * 48)
    keep_n_days = max(1, int(backfill_days))

    def _fetch_5m_tx(c: str):
        sym = ("sh" if c.startswith("6") else "sz") + c
        out = []
        try:
            u = f"https://ifzq.gtimg.cn/appstock/app/kline/mkline?param={sym},m5,,{lmt}"
            r = _get_session().get(u, headers={"User-Agent": "Mozilla/5.0"}, timeout=6.0)
            js = r.json() or {}
            m5 = (((js.get("data") or {}).get(sym) or {}).get("m5")) or []
            if not m5:
                return out
            by_date: dict[str, list] = {}
            for bar in m5:
                if not isinstance(bar, (list, tuple)) or len(bar) < 6:
                    continue
                ts12 = str(bar[0] or "")
                if len(ts12) < 12 or not ts12[:12].isdigit():
                    continue
                dt = f"{ts12[:4]}-{ts12[4:6]}-{ts12[6:8]}"
                hm = f"{ts12[8:10]}:{ts12[10:12]}"
                by_date.setdefault(dt, []).append((hm, bar))
            target_dates = sorted(by_date.keys())[-keep_n_days:]
            for dt in target_dates:
                cum_pv = 0.0
                cum_v = 0.0
                for hm, bar in sorted(by_date[dt], key=lambda x: x[0]):
                    o = _safe_float(bar[1], 0.0)
                    cl = _safe_float(bar[2], 0.0)
                    hi = _safe_float(bar[3], 0.0)
                    lo = _safe_float(bar[4], 0.0)
                    vh = _safe_float(bar[5], 0.0)
                    typ = (o + cl + hi + lo) / 4.0 if (o > 0 and cl > 0) else cl
                    if vh > 0 and typ > 0:
                        cum_pv += typ * vh
                        cum_v += vh
                    vwap = (cum_pv / cum_v) if cum_v > 0 else cl
                    amt_w = (typ * vh * 100.0 / 10000.0) if (vh > 0 and typ > 0) else 0.0
                    out.append({
                        "trade_date": dt, "time_hm": hm, "code": c,
                        "open": np.float32(round(o, 3)), "close": np.float32(round(cl, 3)),
                        "high": np.float32(round(hi, 3)), "low": np.float32(round(lo, 3)),
                        "volume": np.int32(vh), "amount": np.float32(round(amt_w, 2)),
                        "vwap": np.float32(round(vwap, 3)),
                    })
        except Exception:
            pass
        return out

    rows = []
    with ThreadPoolExecutor(max_workers=max(8, min(workers, 24))) as ex:
        for chunk in ex.map(_fetch_5m_tx, codes):
            if chunk:
                rows.extend(chunk)
    if not rows:
        print("⚠️ [V3.1 5分钟K线] 本次未抓取到有效5m数据。", flush=True)
        return 0
    df_all = pd.DataFrame(rows)
    df_all["_shard"] = df_all["trade_date"].str.slice(0, 4) + "_" + np.where(df_all["trade_date"].str.slice(5, 7).astype(int) <= 6, "H1", "H2")
    total_5m = 0
    for sh_key, grp in df_all.groupby("_shard"):
        target = vault_dir / f"bars5m_{sh_key}.parquet"
        n_part = _v30_merge_dedup_parquet(
            target, grp.drop(columns=["_shard"]),
            ["trade_date", "time_hm", "code"], ["trade_date", "code", "time_hm"],
        )
        total_5m += n_part
        print(f"⏱️ [V3.1 5分钟K线+VWAP] {target.name}={n_part}行 (本次新增 {len(grp)} 行)", flush=True)
    if total_5m > 0:
        _v30_mark_changed(vault_dir)
    return total_5m


def _fmt_hms6(val) -> str:
    s = str(val or "").strip()
    if not s or not s.isdigit():
        return ""
    s6 = s.zfill(6)
    return f"{s6[:2]}:{s6[2:4]}"


def sync_v31_zt_quality_daily(vault_dir: Path, backfill_days: int = 1) -> int:
    """V3.1 表6: zt_quality_daily.parquet（涨停首封/末封/炸板次数/封单额/封成比/一字板/同题材涨停助攻数）"""
    ensure_parquet_engine()
    sess = _get_session()
    hdr = {"User-Agent": "Mozilla/5.0", "Referer": "https://quote.eastmoney.com/"}
    cal_df = read_table_safe(vault_dir / "trade_calendar_6y.parquet")
    today_ymd = bj_now().strftime("%Y-%m-%d")
    cand_dates: list[str] = []
    if cal_df is not None and not cal_df.empty:
        dcol = "trade_date" if "trade_date" in cal_df.columns else ("date" if "date" in cal_df.columns else "")
        if dcol:
            ds = sorted(str(x)[:10] for x in cal_df[dcol].dropna().tolist() if str(x)[:10] <= today_ymd)
            cand_dates = ds[-max(1, int(backfill_days)):]
    if not cand_dates:
        cur = bj_now().date()
        while len(cand_dates) < max(1, int(backfill_days)):
            if cur.isoweekday() <= 5:
                cand_dates.append(cur.strftime("%Y-%m-%d"))
            cur -= timedelta(days=1)
        cand_dates.sort()

    ut = "7eea3edcaed734bea9cbfc24409ed989"
    all_rows = []
    for d_str in cand_dates:
        ymd8 = d_str.replace("-", "")
        day_rows = []
        for status, ep in (("ZT", "getTopicZTPool"), ("ZB", "getTopicZBPool")):
            try:
                u = f"https://push2ex.eastmoney.com/{ep}?ut={ut}&dpt=wz.ztzt&Pageindex=0&pagesize=300&sort=fbt:asc&date={ymd8}"
                r = sess.get(u, headers=hdr, timeout=6.0)
                js = r.json() or {}
                pool = ((js.get("data") or {}).get("pool")) or []
                for x in pool:
                    c = str(x.get("c") or "").strip()[:6]
                    if not is_mainboard_code(c):
                        continue
                    amt = _safe_float(x.get("amount"), 0.0)
                    fund = _safe_float(x.get("fund"), 0.0)
                    fbt_hm = _fmt_hms6(x.get("fbt"))
                    lbt_hm = _fmt_hms6(x.get("lbt"))
                    zbc = int(_safe_float(x.get("zbc"), 0))
                    is_yz = bool(status == "ZT" and fbt_hm and fbt_hm <= "09:25" and zbc == 0)
                    hybk = str(x.get("hybk") or "").strip()
                    day_rows.append({
                        "trade_date": d_str, "code": c, "name": str(x.get("n") or "").strip(),
                        "status": status, "close_px": np.float32(round(_safe_float(x.get("p"), 0.0) / 1000.0, 2)),
                        "pct": np.float32(round(_safe_float(x.get("zdp"), 0.0), 2)),
                        "lb_cnt": np.int32(max(0, int(_safe_float(x.get("lbc"), 0)))),
                        "first_zt_hm": fbt_hm, "last_zt_hm": lbt_hm,
                        "bomb_cnt": np.int32(max(0, zbc)),
                        "is_yizi": bool(is_yz),
                        "amount_wan": np.float32(round(amt / 10000.0, 1)),
                        "float_mv_yi": np.float32(round(_safe_float(x.get("ltsz"), 0.0) / 1e8, 2)),
                        "seal_amt_wan": np.float32(round(fund / 10000.0, 1)),
                        "seal_to_amt_pct": np.float32(round(fund / max(amt, 1.0) * 100.0, 2)),
                        "turnover_pct": np.float32(round(_safe_float(x.get("hs"), 0.0), 2)),
                        "hybk": hybk, "hybk_zt_cnt": np.int32(0),
                    })
            except Exception:
                pass
        if day_rows:
            zt_by_hy: dict[str, int] = {}
            for rw in day_rows:
                if rw["status"] == "ZT" and rw["hybk"]:
                    zt_by_hy[rw["hybk"]] = zt_by_hy.get(rw["hybk"], 0) + 1
            for rw in day_rows:
                rw["hybk_zt_cnt"] = np.int32(zt_by_hy.get(rw["hybk"], 0))
            all_rows.extend(day_rows)
    _record_vault_source_health(
        vault_dir,
        "zt_quality_daily",
        "OK" if all_rows else "EMPTY_OR_BLOCKED",
        "eastmoney_push2ex",
        rows_fetched=len(all_rows),
        note="涨停炸板质量池" if all_rows else "东财涨停炸板池抓空",
    )
    if not all_rows:
        print("ℹ️ [V3.1 涨停质量] 本次无有效涨停/炸板池数据。", flush=True)
        return 0
    n_ztq = _v30_merge_dedup_parquet(vault_dir / "zt_quality_daily.parquet", pd.DataFrame(all_rows), ["trade_date", "code"], ["trade_date", "code"])
    if n_ztq > 0:
        _v30_mark_changed(vault_dir)
    print(f"🔥 [V3.1 涨停质量表] zt_quality_daily={n_ztq}行 (覆盖 {len({x['trade_date'] for x in all_rows})} 个交易日)", flush=True)
    return n_ztq


def sync_v31_cb_risk_daily(vault_dir: Path) -> int:
    """V3.1 表7: cb_risk_daily.parquet（在市可转债强赎/转股溢价排雷表）"""
    ensure_parquet_engine()
    sess = _get_session()
    hdr = {"User-Agent": "Mozilla/5.0", "Referer": "https://data.eastmoney.com/"}
    today_ymd = bj_now().strftime("%Y-%m-%d")
    cb_rows = []
    for pg in range(1, 4):
        try:
            u = (
                "https://datacenter-web.eastmoney.com/api/data/v1/get"
                f"?sortColumns=PUBLIC_START_DATE&sortTypes=-1&pageSize=500&pageNumber={pg}"
                "&reportName=RPT_BOND_CB_LIST"
                "&columns=SECURITY_CODE,CONVERT_STOCK_CODE,SECURITY_NAME_ABBR,TRANSFER_PRICE,REDEEM_TRIG_PRICE,DELIST_DATE,LISTING_DATE"
            )
            r = sess.get(u, headers=hdr, timeout=8.0)
            arr = (((r.json() or {}).get("result") or {}).get("data")) or []
            if not arr:
                break
            for x in arr:
                sc = str(x.get("CONVERT_STOCK_CODE") or "").strip()[:6]
                if not is_mainboard_code(sc):
                    continue
                delist_d = str(x.get("DELIST_DATE") or "")[:10]
                if delist_d and delist_d < today_ymd:
                    continue
                cb_rows.append({
                    "cb_code": str(x.get("SECURITY_CODE") or "").strip()[:6],
                    "code": sc,
                    "cb_name": str(x.get("SECURITY_NAME_ABBR") or "").strip(),
                    "transfer_price": np.float32(_safe_float(x.get("TRANSFER_PRICE"), 0.0)),
                    "redeem_trig_price": np.float32(_safe_float(x.get("REDEEM_TRIG_PRICE"), 0.0)),
                    "listing_date": str(x.get("LISTING_DATE") or "")[:10],
                    "delist_date": delist_d,
                    "trade_date": today_ymd,
                })
        except Exception:
            break
    _record_vault_source_health(
        vault_dir,
        "cb_risk_daily",
        "OK" if cb_rows else "EMPTY_OR_BLOCKED",
        "eastmoney_datacenter",
        rows_fetched=len(cb_rows),
        note="在市可转债排雷表" if cb_rows else "东财可转债列表抓空",
    )
    if not cb_rows:
        print("ℹ️ [V3.1 可转债排雷] 本次未抓取到有效在市转债。", flush=True)
        return 0
    df_cb = pd.DataFrame(cb_rows).drop_duplicates(subset=["cb_code"], keep="last").sort_values(["code", "cb_code"]).reset_index(drop=True)
    atomic_write_parquet(df_cb, vault_dir / "cb_risk_daily.parquet")
    _v30_mark_changed(vault_dir)
    print(f"💣 [V3.1 可转债排雷表] cb_risk_daily={len(df_cb)}行", flush=True)
    return len(df_cb)


def sync_v31_signal_slippage_journal(vault_dir: Path) -> int:
    """V3.1 表8: signal_slippage_journal.parquet（只读归档每日复盘+实盘交割账本+5日追踪，形成滑点闭环）"""
    ensure_parquet_engine()
    today_ymd = bj_now().strftime("%Y-%m-%d")
    rows = []

    # 1) 实盘交割账本 trade_ledger.json（严格只读）
    tl_p = Path("trade_ledger.json")
    if tl_p.is_file():
        try:
            tl = json.loads(tl_p.read_text(encoding="utf-8"))
            if isinstance(tl, list):
                for x in tl:
                    if not isinstance(x, dict) or x.get("is_test"):
                        continue
                    c = str(x.get("code") or "").strip()[:6]
                    bd = str(x.get("buy_date") or "")[:10]
                    if not c or not bd:
                        continue
                    rows.append({
                        "signal_date": bd, "exec_date": bd, "code": c, "name": str(x.get("name") or c),
                        "source_type": "LEDGER_LIVE", "strategy_line": str(x.get("pool_type") or ""),
                        "signal_ref_px": np.float32(0.0), "exec_open_px": np.float32(0.0),
                        "exec_open_pct": np.float32(0.0),
                        "real_buy_px": np.float32(_safe_float(x.get("buy_price"), 0.0)),
                        "real_sell_px": np.float32(_safe_float(x.get("sell_price"), 0.0)),
                        "slippage_pct": np.float32(0.0),
                        "real_net_pct": np.float32(_safe_float(x.get("net_pct"), _safe_float(x.get("gross_pct"), 0.0))),
                        "d1_pct": np.float32(np.nan), "d2_pct": np.float32(np.nan),
                        "d3_pct": np.float32(np.nan), "d5_pct": np.float32(np.nan),
                        "status": str(x.get("note") or "CLOSED")[:24], "trade_date": str(x.get("sell_date") or bd)[:10],
                    })
        except Exception:
            pass

    # 2) 每日自动复盘结算 docs/daily_review_history.json & docs/daily_review_latest.json（严格只读）
    for rev_fn in ("docs/daily_review_history.json", "docs/daily_review_latest.json"):
        rp = Path(rev_fn)
        if not rp.is_file():
            continue
        try:
            rd = json.loads(rp.read_text(encoding="utf-8"))
            rev_objs = rd if isinstance(rd, list) else ([rd] if isinstance(rd, dict) else [])
            for robj in rev_objs:
                if not isinstance(robj, dict):
                    continue
                rdate = str(robj.get("review_date") or robj.get("date") or today_ymd)[:10]
                for it in (robj.get("rows") or []):
                    if not isinstance(it, dict):
                        continue
                    c = str(it.get("code") or "").strip()[:6]
                    if not c:
                        continue
                    sdate = str(it.get("signal_date") or rdate)[:10]
                    rows.append({
                        "signal_date": sdate, "exec_date": rdate, "code": c, "name": str(it.get("name") or c),
                        "source_type": "REVIEW_T1", "strategy_line": str(it.get("line") or it.get("badge") or ""),
                        "signal_ref_px": np.float32(_safe_float(it.get("prev_close") or it.get("ref_close"), 0.0)),
                        "exec_open_px": np.float32(_safe_float(it.get("open_px"), 0.0)),
                        "exec_open_pct": np.float32(_safe_float(it.get("open_pct"), 0.0)),
                        "real_buy_px": np.float32(_safe_float(it.get("buy_px"), 0.0)),
                        "real_sell_px": np.float32(_safe_float(it.get("close_px"), 0.0)),
                        "slippage_pct": np.float32(0.0),
                        "real_net_pct": np.float32(_safe_float(it.get("pnl_pct"), 0.0)),
                        "d1_pct": np.float32(_safe_float(it.get("pnl_pct"), np.nan)),
                        "d2_pct": np.float32(np.nan), "d3_pct": np.float32(np.nan), "d5_pct": np.float32(np.nan),
                        "status": str(it.get("status") or it.get("verdict") or "")[:24], "trade_date": rdate,
                    })
        except Exception:
            pass

    # 3) 精品 5 日追踪 forward_5d_watch.json（严格只读）
    fw_p = Path("forward_5d_watch.json")
    if fw_p.is_file():
        try:
            fw = json.loads(fw_p.read_text(encoding="utf-8"))
            items = list(fw.values()) if isinstance(fw, dict) else (fw if isinstance(fw, list) else [])
            for it in items:
                if not isinstance(it, dict):
                    continue
                c = str(it.get("code") or "").strip()[:6]
                ed = str(it.get("entry_date") or it.get("signal_date") or "")[:10]
                if not c or not ed:
                    continue
                days = it.get("days") if isinstance(it.get("days"), dict) else {}
                rows.append({
                    "signal_date": ed, "exec_date": ed, "code": c, "name": str(it.get("name") or c),
                    "source_type": "FORWARD_5D", "strategy_line": str(it.get("line") or it.get("source") or ""),
                    "signal_ref_px": np.float32(_safe_float(it.get("entry_price"), 0.0)),
                    "exec_open_px": np.float32(0.0), "exec_open_pct": np.float32(0.0),
                    "real_buy_px": np.float32(_safe_float(it.get("entry_price"), 0.0)),
                    "real_sell_px": np.float32(_safe_float(it.get("last_price"), 0.0)),
                    "slippage_pct": np.float32(0.0),
                    "real_net_pct": np.float32(_safe_float(it.get("cum_pct"), 0.0)),
                    "d1_pct": np.float32(_safe_float(days.get("D1") or days.get("1"), np.nan)),
                    "d2_pct": np.float32(_safe_float(days.get("D2") or days.get("2"), np.nan)),
                    "d3_pct": np.float32(_safe_float(days.get("D3") or days.get("3"), np.nan)),
                    "d5_pct": np.float32(_safe_float(days.get("D5") or days.get("5"), np.nan)),
                    "status": "TRACKING", "trade_date": today_ymd,
                })
        except Exception:
            pass

    if not rows:
        print("ℹ️ [V3.1 滑点闭环表] 暂无复盘/交割/5日追踪记录。", flush=True)
        return 0
    n_sj = _v30_merge_dedup_parquet(vault_dir / "signal_slippage_journal.parquet", pd.DataFrame(rows), ["source_type", "signal_date", "code"], ["signal_date", "source_type", "code"])
    if n_sj > 0:
        _v30_mark_changed(vault_dir)
    print(f"🎯 [V3.1 信号滑点闭环表] signal_slippage_journal={n_sj}行", flush=True)
    return n_sj


def rebuild_v30_sector_and_zt_ladder(vault_dir: Path) -> tuple[int, int]:
    """V3.0 表5: 补齐缺失主板行业映射 + 生成 6 年每日行业指数 (sector_daily_6y.parquet) 与连板梯队 (zt_ladder_6y.parquet)"""
    ensure_parquet_engine()
    fund_path = vault_dir / "stock_fundamentals.parquet"
    fund_df = read_table_safe(fund_path) if fund_path.is_file() else pd.DataFrame()
    ind_map = {}
    if fund_df is not None and not fund_df.empty and "code" in fund_df.columns:
        ind_col = "industry" if "industry" in fund_df.columns else ("hy_name" if "hy_name" in fund_df.columns else "")
        if ind_col:
            for c, ind in zip(fund_df["code"].astype(str), fund_df[ind_col].fillna("").astype(str)):
                c6 = c.strip()[:6]
                if c6 and ind.strip() and ind.strip() not in ("--", "-", "nan", "None"):
                    ind_map[c6] = ind.strip()

    # 补齐缺失主板行业映射（三通道兜底：东财分市场 + 东财行业板块反查 + 新浪全量行业）
    try:
        total_fund = len(fund_df) if (fund_df is not None and not fund_df.empty) else 3370
        target_ind = int(total_fund * 0.985)
        filled = 0
        if len(ind_map) < target_ind:
            em_bulk = fetch_eastmoney_fundamentals_bulk(timeout_sec=6.0)
            for c, rec in (em_bulk or {}).items():
                c6 = str(c).strip()[:6]
                ind = str(rec.get("industry") or "").strip()
                if is_mainboard_code(c6) and ind and ind not in ("--", "-", "nan", "None") and (c6 not in ind_map):
                    ind_map[c6] = ind
                    filled += 1
        # 若仍不足 98%，再独立强制跑一次新浪行业兜底补缺口
        if len(ind_map) < target_ind:
            sina_bulk = fetch_sina_industry_fallback(timeout_sec=7.0)
            sina_added = 0
            for c, rec in (sina_bulk or {}).items():
                c6 = str(c).strip()[:6]
                ind = str(rec.get("industry") or "").strip()
                if is_mainboard_code(c6) and ind and ind not in ("--", "-", "nan", "None") and (c6 not in ind_map):
                    ind_map[c6] = ind
                    filled += 1
                    sina_added += 1
            if sina_added > 0:
                print(f"🌐 [V3.1 行业二次兜底] 新浪补齐 +{sina_added} 只", flush=True)
        # 通道4：仅针对仍缺失行业的 ~400 只主板股，并发直查东财 CompanySurvey(sshy) 与新浪公司资料行业页
        missing_codes = []
        if fund_df is not None and not fund_df.empty and "code" in fund_df.columns:
            for raw_c in fund_df["code"].astype(str).tolist():
                c6 = raw_c.strip().zfill(6)[:6]
                if is_mainboard_code(c6) and c6 not in ind_map:
                    missing_codes.append(c6)
        if missing_codes and len(missing_codes) <= 800:
            import re as _re_ind
            sess_c4 = _get_session()
            print(f"🎯 [通道4] 定向补查剩余 {len(missing_codes)} 只缺行业主板股...", flush=True)
            def _fetch_one_ind(c6: str) -> tuple[str, str]:
                pref = "SH" if c6.startswith("6") else "SZ"
                # 4A: Eastmoney CompanySurvey sshy
                try:
                    u1 = f"https://emweb.securities.eastmoney.com/PC_HSF10/CompanySurvey/PageAjax?code={pref}{c6}"
                    r1 = sess_c4.get(u1, headers={"Referer": "https://emweb.securities.eastmoney.com/"}, timeout=4.5)
                    if r1.status_code == 200:
                        js1 = r1.json() or {}
                        jbzl = js1.get("jbzl") or []
                        if jbzl and isinstance(jbzl, list):
                            s_hy = str(jbzl[0].get("INDUSTRY") or jbzl[0].get("sshy") or "").strip()
                            if not s_hy:
                                s_hy = str(jbzl[0].get("EM2016") or "").split("-")[-1].strip()
                            if s_hy and s_hy not in ("--", "-", "None", "nan"):
                                return c6, s_hy
                except Exception:
                    pass
                # 4B: Sina CorpOtherInfo industry table
                try:
                    u2 = f"https://stock.finance.sina.com.cn/corp/go.php/vCI_CorpOtherInfo/stockid/{c6}/menu_num/2.phtml"
                    r2 = sess_c4.get(u2, headers={"Referer": "https://finance.sina.com.cn/"}, timeout=4.5)
                    if r2.status_code == 200:
                        h_txt = r2.content.decode("gbk", errors="ignore")
                        m = _re_ind.search(r"所属行业.*?<td[^>]*>(.*?)</td>", h_txt, _re_ind.S)
                        if m:
                            val = _re_ind.sub(r"<[^>]+>", "", m.group(1)).strip()
                            if val and val not in ("--", "-", "暂无", "None"):
                                return c6, val
                except Exception:
                    pass
                return c6, ""
            c4_added = 0
            with ThreadPoolExecutor(max_workers=12) as _ex_c4:
                for c6, s_hy in _ex_c4.map(_fetch_one_ind, missing_codes):
                    if s_hy:
                        ind_map[c6] = s_hy
                        filled += 1
                        c4_added += 1
            print(f"🎯 [通道4] 定向补齐 +{c4_added}/{len(missing_codes)} 只", flush=True)
        if filled > 0 and fund_df is not None and not fund_df.empty and "industry" in fund_df.columns:
            fund_df["industry"] = fund_df.apply(
                lambda row: ind_map.get(str(row["code"]).strip()[:6], row["industry"])
                if (not str(row["industry"] or "").strip() or str(row["industry"]) in ("--", "-", "nan", "None"))
                else row["industry"],
                axis=1,
            )
            atomic_write_parquet(fund_df, fund_path)
            _v30_mark_changed(vault_dir)
            print(f"🏷️ [V3.1 行业补齐] 三通道新增补全 {filled} 只主板行业映射，总覆盖 {len(ind_map)}/{total_fund} 只 ({len(ind_map)/max(total_fund,1)*100:.1f}%)", flush=True)
        else:
            print(f"🏷️ [V3.1 行业检查] 当前覆盖 {len(ind_map)}/{total_fund} 只 ({len(ind_map)/max(total_fund,1)*100:.1f}%)", flush=True)
    except Exception as _ind_err:
        print(f"⚠️ [V3.1 行业补齐] 跳过异常: {_ind_err}", flush=True)

    # 基于现有 6 年 kline_*.parquet 零网络高速生成 sector_daily_6y 与 zt_ladder_6y
    kl_files = _list_daily_kline_files(vault_dir)
    if not kl_files:
        return 0, 0

    dfs = []
    for p in kl_files:
        d = read_table_safe(p, columns=["date", "code", "open_qfq", "high_qfq", "low_qfq", "close_qfq", "amount", "is_st_day"])
        if d is not None and not d.empty:
            if "is_st_day" in d.columns:
                d = d[~d["is_st_day"].fillna(False)].copy()
            d = d.rename(columns={"date": "trade_date", "open_qfq": "open", "high_qfq": "high", "low_qfq": "low", "close_qfq": "close"})
        if d is not None and not d.empty:
            dfs.append(d)
    if not dfs:
        return 0, 0
    full = pd.concat(dfs, ignore_index=True)
    full["trade_date"] = full["trade_date"].astype(str).str.slice(0, 10)
    full["code"] = full["code"].astype(str).str.slice(0, 6)
    full = full.sort_values(["code", "trade_date"]).reset_index(drop=True)
    full["prev_close"] = full.groupby("code")["close"].shift(1)
    full["pct"] = (full["close"] / full["prev_close"] - 1.0) * 100.0
    full["high_pct"] = (full["high"] / full["prev_close"] - 1.0) * 100.0
    full = full[full["prev_close"].notna() & (full["prev_close"] > 0)].copy()

    # 涨停 / 炸板 / 跌停 / 连板高度计算
    full["is_zt"] = full["pct"] >= 9.75
    full["is_bomb"] = (full["high_pct"] >= 9.75) & (~full["is_zt"])
    full["is_dt"] = full["pct"] <= -9.75
    full["is_up"] = full["pct"] > 0.0
    full["is_dn"] = full["pct"] < 0.0

    # 连板天数向量化计算
    zt_int = full["is_zt"].astype(int)
    grp_break = (zt_int == 0) | (full["code"] != full["code"].shift(1))
    streak_grp = grp_break.cumsum()
    full["lb_days"] = zt_int.groupby(streak_grp).cumsum()
    full["prev_lb"] = full.groupby("code")["lb_days"].shift(1).fillna(0).astype(int)

    # 1) zt_ladder_6y.parquet（含 V3.1 昨涨停/昨首板溢价率 + 中证1000/沪深300大小盘剪刀差体温计）
    full["open_pct"] = np.where((full["prev_close"] > 0) & (full["open"] > 0), (full["open"] / full["prev_close"] - 1.0) * 100.0, np.nan)
    full["prev_is_zt"] = full.groupby("code")["is_zt"].shift(1).fillna(False).astype(bool)
    full["prev_is_1b"] = (full.groupby("code")["lb_days"].shift(1).fillna(0).astype(int) == 1)

    zt_g = full.groupby("trade_date", sort=True)
    lad_df = pd.DataFrame({
        "trade_date": zt_g.size().index,
        "total_stocks": zt_g.size().values.astype(np.int32),
        "zt_cnt": zt_g["is_zt"].sum().values.astype(np.int32),
        "first_zt_cnt": zt_g["lb_days"].apply(lambda s: int((s == 1).sum())).values.astype(np.int32),
        "lianban_2_cnt": zt_g["lb_days"].apply(lambda s: int((s == 2).sum())).values.astype(np.int32),
        "lianban_3p_cnt": zt_g["lb_days"].apply(lambda s: int((s >= 3).sum())).values.astype(np.int32),
        "max_board": zt_g["lb_days"].max().values.astype(np.int32),
        "bomb_cnt": zt_g["is_bomb"].sum().values.astype(np.int32),
        "dt_cnt": zt_g["is_dt"].sum().values.astype(np.int32),
        "up_cnt": zt_g["is_up"].sum().values.astype(np.int32),
        "down_cnt": zt_g["is_dn"].sum().values.astype(np.int32),
    })
    denom_bomb = (lad_df["zt_cnt"] + lad_df["bomb_cnt"]).replace(0, np.nan)
    lad_df["bomb_rate_pct"] = (lad_df["bomb_cnt"] / denom_bomb * 100.0).fillna(0.0).round(2).astype(np.float32)
    lad_df["up_ratio_pct"] = (lad_df["up_cnt"] / lad_df["total_stocks"].replace(0, np.nan) * 100.0).fillna(0.0).round(2).astype(np.float32)
    prev_first = lad_df["first_zt_cnt"].shift(1).replace(0, np.nan)
    lad_df["promote_1to2_pct"] = (lad_df["lianban_2_cnt"] / prev_first * 100.0).fillna(0.0).clip(0, 100).round(2).astype(np.float32)

    pzt = full[full["prev_is_zt"]]
    if not pzt.empty:
        pzt_agg = pzt.groupby("trade_date").agg(
            prev_zt_cnt=("code", "count"),
            prev_zt_open_prem_pct=("open_pct", "mean"),
            prev_zt_close_prem_pct=("pct", "mean"),
            prev_zt_win_pct=("is_up", "mean"),
        ).reset_index()
        pzt_agg["prev_zt_cnt"] = pzt_agg["prev_zt_cnt"].astype(np.int32)
        pzt_agg["prev_zt_open_prem_pct"] = pzt_agg["prev_zt_open_prem_pct"].fillna(0.0).round(2).astype(np.float32)
        pzt_agg["prev_zt_close_prem_pct"] = pzt_agg["prev_zt_close_prem_pct"].fillna(0.0).round(2).astype(np.float32)
        pzt_agg["prev_zt_win_pct"] = (pzt_agg["prev_zt_win_pct"].fillna(0.0) * 100.0).round(2).astype(np.float32)
        lad_df = lad_df.merge(pzt_agg, on="trade_date", how="left")
    else:
        lad_df["prev_zt_cnt"] = np.int32(0)
        lad_df["prev_zt_open_prem_pct"] = np.float32(0.0)
        lad_df["prev_zt_close_prem_pct"] = np.float32(0.0)
        lad_df["prev_zt_win_pct"] = np.float32(0.0)

    p1b = full[full["prev_is_1b"]]
    if not p1b.empty:
        p1b_agg = p1b.groupby("trade_date").agg(
            prev_1b_open_prem_pct=("open_pct", "mean"),
            prev_1b_close_prem_pct=("pct", "mean"),
            prev_1b_big_loss_pct=("pct", lambda s: float((s <= -5.0).mean()) * 100.0),
        ).reset_index()
        for col in ("prev_1b_open_prem_pct", "prev_1b_close_prem_pct", "prev_1b_big_loss_pct"):
            p1b_agg[col] = p1b_agg[col].fillna(0.0).round(2).astype(np.float32)
        lad_df = lad_df.merge(p1b_agg, on="trade_date", how="left")
    else:
        lad_df["prev_1b_open_prem_pct"] = np.float32(0.0)
        lad_df["prev_1b_close_prem_pct"] = np.float32(0.0)
        lad_df["prev_1b_big_loss_pct"] = np.float32(0.0)

    # 大小盘剪刀差 = 中证1000(sh000852) - 沪深300(sh000300)
    lad_df["small_vs_big_spread_pct"] = np.float32(0.0)
    bench_path = vault_dir / "benchmarks_6y.parquet"
    if bench_path.is_file():
        bdf = read_table_safe(bench_path, columns=["symbol", "date", "pct"])
        if bdf is not None and not bdf.empty and {"symbol", "date", "pct"}.issubset(bdf.columns):
            bdf["date"] = bdf["date"].astype(str).str.slice(0, 10)
            s_1k = bdf[bdf["symbol"] == "sh000852"].set_index("date")["pct"].groupby(level=0).last()
            s_300 = bdf[bdf["symbol"] == "sh000300"].set_index("date")["pct"].groupby(level=0).last()
            if not s_1k.empty and not s_300.empty:
                spread = (s_1k - s_300).dropna().round(3)
                lad_df["small_vs_big_spread_pct"] = lad_df["trade_date"].map(spread).fillna(0.0).astype(np.float32)

    for _fc in ("prev_zt_cnt",):
        lad_df[_fc] = lad_df[_fc].fillna(0).astype(np.int32)
    for _fc in ("prev_zt_open_prem_pct", "prev_zt_close_prem_pct", "prev_zt_win_pct", "prev_1b_open_prem_pct", "prev_1b_close_prem_pct", "prev_1b_big_loss_pct"):
        lad_df[_fc] = lad_df[_fc].fillna(0.0).astype(np.float32)
    atomic_write_parquet(lad_df, vault_dir / "zt_ladder_6y.parquet")

    # 2) sector_daily_6y.parquet（含涨停占比与主线共振标记）
    full["industry"] = full["code"].map(ind_map).fillna("")
    sec_sub = full[full["industry"] != ""].copy()
    sec_df = pd.DataFrame()
    if not sec_sub.empty:
        sg = sec_sub.groupby(["trade_date", "industry"], sort=True)
        sec_df = sg.agg(
            stock_cnt=("code", "count"),
            avg_pct=("pct", "mean"),
            med_pct=("pct", "median"),
            up_ratio=("is_up", "mean"),
            zt_cnt=("is_zt", "sum"),
            total_amt_yi=("amount", lambda s: float(s.sum()) / 1e8),
        ).reset_index()
        sec_df["avg_pct"] = sec_df["avg_pct"].round(3).astype(np.float32)
        sec_df["med_pct"] = sec_df["med_pct"].round(3).astype(np.float32)
        sec_df["up_ratio"] = (sec_df["up_ratio"] * 100.0).round(2).astype(np.float32)
        sec_df["zt_cnt"] = sec_df["zt_cnt"].astype(np.int32)
        sec_df["total_amt_yi"] = sec_df["total_amt_yi"].round(2).astype(np.float32)
        sec_df["rank_pct"] = (sec_df.groupby("trade_date")["avg_pct"].rank(ascending=False, pct=True) * 100.0).round(2).astype(np.float32)
        day_tot_zt = sec_df.groupby("trade_date")["zt_cnt"].transform("sum").replace(0, 1)
        sec_df["zt_share_pct"] = (sec_df["zt_cnt"] / day_tot_zt * 100.0).round(2).astype(np.float32)
        sec_df["is_main_theme"] = ((sec_df["zt_cnt"] >= 3) & (sec_df["rank_pct"] <= 20.0)).astype(bool)
        atomic_write_parquet(sec_df, vault_dir / "sector_daily_6y.parquet")

    _v30_mark_changed(vault_dir)
    print(f"📊 [V3.1 行业主线与短线体温计] sector_daily_6y={len(sec_df)}行 | zt_ladder_6y={len(lad_df)}行", flush=True)
    return len(sec_df), len(lad_df)


def sync_v31_popularity_daily(vault_dir: Path, max_pages: int = 35) -> int:
    """V3.1 表6: popularity_daily.parquet（免费东财人气榜/热度榜，多主机容错+超时降级，抓不到绝不阻断主流程）"""
    ensure_parquet_engine()
    sess = _get_session()
    today_ymd = bj_now().strftime("%Y-%m-%d")
    headers_em = {
        "Referer": "https://guba.eastmoney.com/",
        "Origin": "https://guba.eastmoney.com",
        "Content-Type": "application/json",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    }
    hosts = [
        "https://emappdata.eastmoney.com/stockrank/getAllCurrentList",
        "https://emappdata.eastmoney.com/stockrank/getAllHisList",
    ]
    rows: list[dict] = []
    seen_codes: set[str] = set()
    active_url = ""
    for url in hosts:
        try:
            payload = {
                "appId": "appId01",
                "globalId": "786e4c21-70dc-435a-93bb-38d3092e0527",
                "marketType": "",
                "pageNo": 1,
                "pageSize": 100,
            }
            r = sess.post(url, json=payload, headers=headers_em, timeout=5.0)
            if r.status_code == 200:
                js = r.json() or {}
                data = js.get("data") or []
                if isinstance(data, list) and len(data) > 0:
                    active_url = url
                    break
        except Exception:
            continue

    if active_url:
        for pg in range(1, max_pages + 1):
            try:
                payload = {
                    "appId": "appId01",
                    "globalId": "786e4c21-70dc-435a-93bb-38d3092e0527",
                    "marketType": "",
                    "pageNo": pg,
                    "pageSize": 100,
                }
                r = sess.post(active_url, json=payload, headers=headers_em, timeout=5.0)
                if r.status_code != 200:
                    break
                data = (r.json() or {}).get("data") or []
                if not data or not isinstance(data, list):
                    break
                for item in data:
                    sc = str(item.get("sc") or "").strip().upper()
                    c6 = sc[-6:] if len(sc) >= 6 else ""
                    rk = int(_safe_float(item.get("rk"), 0))
                    if not is_mainboard_code(c6) or rk <= 0 or c6 in seen_codes:
                        continue
                    seen_codes.add(c6)
                    rows.append({"trade_date": today_ymd, "code": c6, "pop_rank": np.int32(rk), "source": "em_stockrank"})
                if len(data) < 90:
                    break
            except Exception:
                break

    # 降级通道：东财人气接口不可达时，用东财/新浪换手热度榜生成当日相对人气代理（标注 source）
    if len(rows) < 50:
        try:
            r_bak = sess.get(
                "https://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/"
                "Market_Center.getHQNodeData?page=1&num=100&sort=turnoverratio&asc=0&node=hs_a",
                headers={"Referer": "https://finance.sina.com.cn/"},
                timeout=6.0,
            )
            if r_bak.status_code == 200:
                arr = r_bak.json()
                if isinstance(arr, list) and arr:
                    rk_seq = 0
                    for item in arr:
                        c6 = str(item.get("code") or "").strip()[:6]
                        if not is_mainboard_code(c6) or c6 in seen_codes:
                            continue
                        rk_seq += 1
                        seen_codes.add(c6)
                        rows.append({"trade_date": today_ymd, "code": c6, "pop_rank": np.int32(rk_seq), "source": "sina_turnover_proxy"})
        except Exception:
            pass

    if not rows:
        print("ℹ️ [V3.1 人气热度榜] 本次多源接口暂不可达，已降级跳过不阻断主流程。", flush=True)
        return 0

    df_pop = pd.DataFrame(rows)
    n_tot = max(len(df_pop), 1)
    # pop_pct_rank: 100.0 = 当日全样本最热，0.0 = 最冷
    df_pop["pop_pct_rank"] = ((1.0 - (df_pop["pop_rank"].rank(method="min") - 1.0) / n_tot) * 100.0).round(2).astype(np.float32)
    df_pop = df_pop[["trade_date", "code", "pop_rank", "pop_pct_rank", "source"]].copy()
    n_saved = _v30_merge_dedup_parquet(
        vault_dir / "popularity_daily.parquet",
        df_pop,
        ["trade_date", "code"],
        ["trade_date", "pop_rank"],
    )
    if n_saved > 0:
        _v30_mark_changed(vault_dir)
    print(f"🔥 [V3.1 人气热度榜] popularity_daily={n_saved}行 (今日入库 {len(df_pop)} 只，source={df_pop['source'].iloc[0]})", flush=True)
    return n_saved


def sync_v31_sina_flow_backfill(vault_dir: Path, max_stocks: int = 0, workers: int = 6, num_days: int = 1200) -> int:
    """V3.1 独立扩展入口：新浪历史日线资金流分片回补（按年度分片 fund_flow_sina_YYYY.parquet，单文件<48MB，断点续传）"""
    ensure_parquet_engine()
    codes = _load_vault_mainboard_codes(vault_dir, max_stocks=max_stocks)
    if not codes:
        print("ℹ️ [新浪历史资金流] 本地无股票列表，跳过。", flush=True)
        return 0
    ckpt_path = vault_dir / "sina_flow_checkpoint.json"
    done_codes: set[str] = set()
    if ckpt_path.is_file():
        try:
            done_codes = set(json.loads(ckpt_path.read_text(encoding="utf-8")).get("done_codes") or [])
        except Exception:
            done_codes = set()
    todo = [c for c in codes if c not in done_codes]
    if not todo:
        print(f"✅ [新浪历史资金流] 全部 {len(codes)} 只已完成断点回补。", flush=True)
        return 0
    sess = _get_session()
    sina_headers = {"Referer": "https://finance.sina.com.cn/"}

    def _fetch_one(c6: str):
        sym = ("sh" if c6.startswith("6") else "sz") + c6
        url = (
            "https://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/"
            f"MoneyFlow.ssl_qsfx_lscjfb?page=1&num={num_days}&sort=opendate&asc=0&daima={sym}"
        )
        try:
            r = sess.get(url, headers=sina_headers, timeout=8.0)
            if r.status_code != 200:
                return c6, []
            arr = r.json()
            if not isinstance(arr, list) or not arr:
                return c6, []
            out = []
            for it in arr:
                d = str(it.get("opendate") or "")[:10]
                if len(d) != 10:
                    continue
                out.append({
                    "trade_date": d,
                    "code": c6,
                    "net_amount_wan": np.float32(_safe_float(it.get("netamount"), 0.0) / 10000.0),
                    "ratio_amount_pct": np.float32(_safe_float(it.get("ratioamount"), 0.0) * 100.0),
                    "r0_net_wan": np.float32(_safe_float(it.get("r0_net"), 0.0) / 10000.0),
                    "r0_ratio_pct": np.float32(_safe_float(it.get("r0_ratio"), 0.0) * 100.0),
                })
            return c6, out
        except Exception:
            return c6, []

    by_year: dict[str, list[dict]] = {}
    ok_cnt = 0
    with ThreadPoolExecutor(max_workers=max(1, min(workers, 10))) as ex:
        for c6, recs in ex.map(_fetch_one, todo):
            if recs:
                ok_cnt += 1
                done_codes.add(c6)
                for row in recs:
                    yr = row["trade_date"][:4]
                    if yr.isdigit() and 2019 <= int(yr) <= 2030:
                        by_year.setdefault(yr, []).append(row)

    total_rows = 0
    for yr, yr_rows in sorted(by_year.items()):
        df_yr = pd.DataFrame(yr_rows)
        n_yr = _v30_merge_dedup_parquet(
            vault_dir / f"fund_flow_sina_{yr}.parquet",
            df_yr,
            ["trade_date", "code"],
            ["trade_date", "code"],
        )
        total_rows += n_yr
    if ok_cnt > 0:
        ckpt_path.write_text(json.dumps({"done_codes": sorted(done_codes), "updated_at": bj_now_str()}, ensure_ascii=False), encoding="utf-8")
        _v30_mark_changed(vault_dir)
    print(f"💸 [新浪历史资金流探针/分片] 本批完成 {ok_cnt}/{len(todo)} 只，累计 {len(by_year)} 个年度分片 ({total_rows:,} 行)", flush=True)
    return total_rows


def run_v30_auction_0925(vault_dir: Path, max_stocks: int = 0, dry_run: bool = False) -> int:
    record_v30_auction_0925(vault_dir, max_stocks=max_stocks, dry_run=dry_run)
    if not dry_run:
        verify_vault_integrity(vault_dir, write_report=True)
    return 0


def run_v30_daily_1535(vault_dir: Path, workers: int = 28) -> int:
    rc = run_incremental_update(vault_dir, workers=workers, build_indicators=True)
    sync_v30_fund_flow_daily(vault_dir, backfill_120d=False, workers=workers)
    sync_v30_kline_5m_daily(vault_dir, workers=workers, backfill_days=1)
    sync_v31_zt_quality_daily(vault_dir, backfill_days=1)
    sync_v30_events_and_news(vault_dir, backfill_6y=False, include_events=True)
    sync_v31_cb_risk_daily(vault_dir)
    sync_v31_popularity_daily(vault_dir)
    rebuild_v30_sector_and_zt_ladder(vault_dir)
    sync_v31_signal_slippage_journal(vault_dir)
    verify_vault_integrity(vault_dir, write_report=True)
    return rc


def run_v30_lhb_events_1745(vault_dir: Path) -> int:
    sync_v30_lhb_tables(vault_dir, backfill_6y=False)
    sync_v30_events_and_news(vault_dir, backfill_6y=False, include_events=True)
    sync_v31_signal_slippage_journal(vault_dir)
    verify_vault_integrity(vault_dir, write_report=True)
    return 0


def run_v31_backfill(vault_dir: Path, workers: int = 24, max_stocks: int = 0) -> int:
    """一次性回补 V3.1 全部真数据增量表（10日涨停质量 + 7日5m/VWAP + 硬雷公告/新浪电报 + 可转债排雷 + 6年短线体温计 + 信号滑点闭环）"""
    ensure_stock_meta_from_local(vault_dir)
    _split_legacy_fund_flow_if_needed(vault_dir)
    sync_v31_zt_quality_daily(vault_dir, backfill_days=10)
    sync_v30_kline_5m_daily(vault_dir, workers=workers, backfill_days=7, max_stocks=max_stocks)
    sync_v30_events_and_news(vault_dir, backfill_6y=False, include_events=True)
    sync_v31_cb_risk_daily(vault_dir)
    sync_v31_popularity_daily(vault_dir)
    rebuild_v30_sector_and_zt_ladder(vault_dir)
    sync_v31_signal_slippage_journal(vault_dir)
    passed, _, report = verify_vault_integrity(vault_dir, write_report=True)
    print(report, flush=True)
    return 0 if passed else 1


def run_v30_backfill_all(vault_dir: Path, workers: int = 24) -> int:
    """一次性回补 V3.0+V3.1 全部扩展表"""
    sync_v30_lhb_tables(vault_dir, backfill_6y=True)
    sync_v30_events_and_news(vault_dir, backfill_6y=True, include_events=True)
    sync_v30_fund_flow_daily(vault_dir, backfill_120d=True, workers=workers)
    sync_v31_zt_quality_daily(vault_dir, backfill_days=10)
    sync_v30_kline_5m_daily(vault_dir, workers=workers, backfill_days=7)
    sync_v31_cb_risk_daily(vault_dir)
    sync_v31_popularity_daily(vault_dir)
    rebuild_v30_sector_and_zt_ladder(vault_dir)
    sync_v31_signal_slippage_journal(vault_dir)
    passed, _, report = verify_vault_integrity(vault_dir, write_report=True)
    print(report, flush=True)
    return 0 if passed else 1


def run_repair_missing_years(vault_dir: Path, workers: int = 28, max_stocks: int = 0) -> int:
    """自愈补建缺失的年度 K 线分片 (kline_YYYY.parquet) 与半年指标分片 (indicators_YYYY_H1/H2.parquet)"""
    ensure_parquet_engine()
    import core_v98 as v98

    t0 = time.time()
    vault_dir.mkdir(parents=True, exist_ok=True)
    bench_path = vault_dir / "benchmarks_6y.parquet"
    if not bench_path.exists():
        print("⚠️ 缺少 benchmarks_6y.parquet，先刷新基准指数与交易日历...", flush=True)
        bench_df = build_benchmarks_df(max_attempts=5)
        atomic_write_parquet(bench_df, bench_path)
        save_trade_calendar(vault_dir, bench_df)
    else:
        bench_df = read_table_safe(bench_path)

    sh_dates = sorted(bench_df[bench_df["symbol"] == "sh000001"]["date"].astype(str).tolist())
    req_years = sorted({d[:4] for d in sh_dates if d >= "2021-01-01"})
    req_halves = sorted({d[:4] + ("_H1" if d[5:7] <= "06" else "_H2") for d in sh_dates if d >= "2021-01-01"})

    missing_years = [yr for yr in req_years if not (vault_dir / f"kline_{yr}.parquet").exists() or (vault_dir / f"kline_{yr}.parquet").stat().st_size < 1024]
    missing_halves = [hy for hy in req_halves if not (vault_dir / f"indicators_{hy}.parquet").exists() or (vault_dir / f"indicators_{hy}.parquet").stat().st_size < 1024]

    print(f"🔧 [VAULT 自愈诊断] 缺失年度K线={missing_years} | 缺失半年指标={missing_halves}", flush=True)

    changed = False
    if missing_years:
        v98.probe_em_once()
        universe = _fetch_universe_quotes(v98)
        if not universe and (vault_dir / "stock_meta.parquet").exists():
            mdf = read_table_safe(vault_dir / "stock_meta.parquet")
            universe = [
                {
                    "code": str(r["code"]).zfill(6),
                    "symbol": str(r.get("symbol") or code_to_symbol(str(r["code"]).zfill(6))),
                    "name": str(r.get("name") or r["code"]),
                    "_is_curr_st": bool(r.get("is_curr_st", False)),
                }
                for _, r in mdf.iterrows()
            ]
        if max_stocks > 0:
            universe = universe[:max_stocks]

        # 合并连续缺失年份为 2 年一块，尽量减少请求次数
        missing_int = sorted(int(y) for y in missing_years)
        repair_chunks: list[tuple[str, str]] = []
        i = 0
        while i < len(missing_int):
            y_start = missing_int[i]
            y_end = y_start
            if i + 1 < len(missing_int) and missing_int[i + 1] == y_start + 1:
                y_end = missing_int[i + 1]
                i += 2
            else:
                i += 1
            repair_chunks.append((f"{y_start}-01-01", f"{y_end}-12-31"))
        # 最新的区块在前（与 merge_qq_chunks_rows 契约保持一致）
        repair_chunks.reverse()
        print(f"📡 [VAULT 自愈补建] 目标股票={len(universe)} 只 | 补拉区间={repair_chunks} | workers={workers}", flush=True)

        year_buckets: dict[str, list[pd.DataFrame]] = {yr: [] for yr in missing_years}
        retry_list = []

        def _worker(q, attempts=5):
            code = q["code"]
            df_qfq, df_raw, has_amt, st = fetch_stock_dual_from_net(v98, q["symbol"], repair_chunks, max_attempts=attempts)
            if st != "OK":
                return (st, q, None)
            vdf = merge_dual_to_vault_df(code, df_qfq, df_raw, is_curr_st=bool(q.get("_is_curr_st", False)))
            if vdf.empty:
                return ("EMPTY_OK", q, None)
            return ("OK", q, vdf)

        def _consume(vdf):
            for yr, g in vdf.groupby(vdf["date"].str.slice(0, 4)):
                yr_s = str(yr)
                if yr_s in year_buckets:
                    year_buckets[yr_s].append(g.copy())

        done_cnt = 0
        ok_cnt = 0
        with ThreadPoolExecutor(max_workers=workers) as ex:
            futs = [ex.submit(_worker, q, 5) for q in universe]
            for fut in as_completed(futs):
                done_cnt += 1
                try:
                    st, q, vdf = fut.result()
                except Exception:
                    continue
                if st == "OK" and vdf is not None:
                    _consume(vdf)
                    ok_cnt += 1
                elif st == "NET_ERR":
                    retry_list.append(q)
                if done_cnt % 500 == 0 or done_cnt == len(universe):
                    print(f"  ⏳ 缺失年份补拉进度: {done_cnt}/{len(universe)} (成功 {ok_cnt} / 待补拉 {len(retry_list)}) | {time.time()-t0:.1f}s", flush=True)

        if retry_list:
            print(f"🛟 启动第二轮冷静补拉: {len(retry_list)} 只 (workers=4)...", flush=True)
            time.sleep(0.6)
            with ThreadPoolExecutor(max_workers=4) as ex2:
                for fut in as_completed([ex2.submit(_worker, q, 6) for q in retry_list]):
                    try:
                        st, q, vdf = fut.result()
                        if st == "OK" and vdf is not None:
                            _consume(vdf)
                    except Exception:
                        continue

        for yr in sorted(missing_years):
            parts = year_buckets.get(yr) or []
            if not parts:
                print(f"❌ 缺失年份 kline_{yr}.parquet 补拉后仍为空！", flush=True)
                continue
            df_yr = pd.concat(parts, ignore_index=True)
            df_yr = df_yr.sort_values(["code", "date"]).drop_duplicates(subset=["code", "date"], keep="last").reset_index(drop=True)
            atomic_write_parquet(df_yr, vault_dir / f"kline_{yr}.parquet")
            print(f"💾 已自愈落盘 kline_{yr}.parquet: {df_yr['code'].nunique()} 只 / {len(df_yr):,} 行", flush=True)
            changed = True

        breadth_df = compute_market_breadth_from_vault(vault_dir, bench_df)
        atomic_write_parquet(breadth_df, vault_dir / "market_breadth_6y.parquet")
        print(f"📊 已重算每日冰点宽度表: {len(breadth_df)} 日", flush=True)

    if missing_halves:
        ensure_stock_meta_from_local(vault_dir)
        meta_by_code = {}
        if (vault_dir / "stock_meta.parquet").exists():
            mdf = read_table_safe(vault_dir / "stock_meta.parquet")
            for _, r in mdf.iterrows():
                meta_by_code[str(r["code"]).zfill(6)] = r.to_dict()
        miss_ind_years = sorted({h[:4] for h in missing_halves})
        latest_req_year = req_years[-1] if req_years else ""
        if miss_ind_years == [latest_req_year]:
            print(f"🧮 仅重算最新年份({latest_req_year})指标分片以补齐 {missing_halves}...", flush=True)
            rebuild_indicators_vault(vault_dir, bench_df, meta_by_code, only_recent_year=latest_req_year)
        else:
            print(f"🧮 全量重算指标分片以补齐 {missing_halves}...", flush=True)
            rebuild_indicators_vault(vault_dir, bench_df, meta_by_code, only_recent_year=None)
        changed = True

    passed, _, report_text = verify_vault_integrity(vault_dir, write_report=True)
    print(report_text, flush=True)
    if changed and passed:
        _v30_mark_changed(vault_dir)
    return 0 if passed else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="qt-8m4k9x V3.1 全维度6年真实量化数据库引擎")
    parser.add_argument("--vault-dir", default=os.environ.get("DWL_VAULT_DIR", "market_data_vault"))
    parser.add_argument("--build", action="store_true", help="全量冷启动建库 (2019-06 ~ 最新，含K线/基本面/35+项指标)")
    parser.add_argument("--update", action="store_true", help="盘后增量保鲜更新 + 自动除权校准 + 当年指标增量")
    parser.add_argument("--fundamentals-only", action="store_true", help="仅刷新企业行业/概念/财务基本面库")
    parser.add_argument("--verify", action="store_true", help="仅执行四重真实性体检")
    parser.add_argument("--repair-missing-years", action="store_true", help="自愈补建缺失年度K线与半年指标分片并四重体检")
    parser.add_argument("--auction-0925", action="store_true", help="V3.1 09:25:20 腾讯主源录制全主板竞价与五档委比/压单墙")
    parser.add_argument("--daily-1535", action="store_true", help="V3.1 15:35 日线+指标+资金流+5m/VWAP+涨停质量+硬雷+可转债+行业体温计+滑点闭环")
    parser.add_argument("--lhb-events-1745", action="store_true", help="V3.1 17:45 龙虎榜+机构+解禁减持/硬雷+电报+滑点闭环")
    parser.add_argument("--backfill-v30", action="store_true", help="V3.0+V3.1 一次性全量回补所有扩展表")
    parser.add_argument("--backfill-v31", action="store_true", help="V3.1 一次性回补涨停质量/5m+VWAP/硬雷公告/可转债/人气榜/6年体温计/滑点闭环")
    parser.add_argument("--backfill-sina-flow", action="store_true", help="V3.1 独立扩展：新浪历史日线资金流按年分片断点回补")
    parser.add_argument("--dry-run", action="store_true", help="仅做结构自检不落盘（用于非交易时段竞价录制演练）")
    parser.add_argument("--skip-indicators", action="store_true", help="跳过预计算指标分片")
    parser.add_argument("--workers", type=int, default=28)
    parser.add_argument("--max-stocks", type=int, default=0, help="调试用股票数上限，0=全主板")
    args = parser.parse_args()

    vdir = Path(args.vault_dir)
    if args.verify:
        ensure_parquet_engine()
        passed, _, report = verify_vault_integrity(vdir, write_report=True)
        print(report, flush=True)
        return 0 if passed else 1
    if args.repair_missing_years:
        return run_repair_missing_years(vdir, workers=args.workers, max_stocks=args.max_stocks)
    if args.auction_0925:
        return run_v30_auction_0925(vdir, max_stocks=args.max_stocks, dry_run=args.dry_run)
    if args.backfill_sina_flow:
        sync_v31_sina_flow_backfill(vdir, max_stocks=args.max_stocks, workers=min(args.workers, 8))
        return 0
    if args.daily_1535:
        return run_v30_daily_1535(vdir, workers=args.workers)
    if args.lhb_events_1745:
        return run_v30_lhb_events_1745(vdir)
    if args.backfill_v31:
        return run_v31_backfill(vdir, workers=args.workers, max_stocks=args.max_stocks)
    if args.backfill_v30:
        return run_v30_backfill_all(vdir, workers=args.workers)
    if args.fundamentals_only:
        return run_fundamentals_only(vdir)
    if args.build:
        return run_full_build(vdir, workers=args.workers, max_stocks=args.max_stocks, build_indicators=(not args.skip_indicators))
    if args.update:
        return run_incremental_update(vdir, workers=args.workers, build_indicators=(not args.skip_indicators))

    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
