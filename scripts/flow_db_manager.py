#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
D-WatchList 免费资金数据库管理器 (flow_db_manager.py)
100% 免费数据源 · 零 Token · 本地/GitHub/Google 云盘三端可同步

数据表（统一存放于 flow_db/ 下，使用轻量 CSV，兼容所有工具与 Apps Script 文本镜像）：
  1) flow_db/daily_sina/{code}.csv       — 新浪历史日线资金流（实测可回溯至 2010-03-01，16 年！）
  2) flow_db/daily_eastmoney/{code}.csv  — 东财历史日线资金流（最近 120 交易日 + 每日 15:35 追加，用于口径对比）
  3) flow_db/daily_margin/{code}.csv     — 东财融资融券明细（实测可回溯至 2010-03-31）
  4) flow_db/daily_lhb/lhb_history.csv   — 东财龙虎榜净额（实测可回溯至 2004-06-25）
  5) flow_db/ticks_summary/{code}.csv    — pytdx 历史逐笔重建的盘中明暗盘/外盘比/大单净额（2015 起可拉）
  6) flow_db/intraday_blackbox/YYYY-MM.jsonl — 盘中 5 源明暗盘黑匣子录制（由 record_5src_blackbox.py 写入）
  7) flow_db/manifest.json               — 数据库索引、更新时间、口径说明、覆盖行数
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
FLOW_DB = ROOT / "flow_db"
SINA_DIR = FLOW_DB / "daily_sina"
EM_DIR = FLOW_DB / "daily_eastmoney"
MARGIN_DIR = FLOW_DB / "daily_margin"
LHB_DIR = FLOW_DB / "daily_lhb"
TICKS_DIR = FLOW_DB / "ticks_summary"
MANIFEST_PATH = FLOW_DB / "manifest.json"

BJ_TZ = timezone(timedelta(hours=8))
HEADERS_EM = {"User-Agent": "Mozilla/5.0", "Referer": "https://quote.eastmoney.com/"}
HEADERS_SINA = {"User-Agent": "Mozilla/5.0", "Referer": "https://finance.sina.com.cn/"}

SINA_COLS = [
    "date", "close", "chg_ratio", "turnover",
    "net_yuan", "net_ratio",
    "r0_yuan", "r1_yuan", "r2_yuan", "r3_yuan",
    "r0_net_yuan", "r1_net_yuan", "r2_net_yuan", "r3_net_yuan",
]
EM_COLS = [
    "date", "main_net_yuan", "small_net_yuan", "mid_net_yuan",
    "big_net_yuan", "super_net_yuan",
    "main_pct", "small_pct", "mid_pct", "big_pct", "super_pct",
    "close", "chg_pct",
]
MARGIN_COLS = ["date", "rzye_yuan", "rzmre_yuan", "rzche_yuan", "rzjme_yuan", "rqye_yuan"]
LHB_COLS = ["date", "code", "name", "billboard_net_yuan", "reason"]
TICK_SUM_COLS = [
    "date", "tick_cnt", "buy_vol", "sell_vol", "neutral_vol",
    "outer_ratio", "big_net_yuan", "total_amt_yuan", "vwap",
]


def _bj_now() -> datetime:
    return datetime.now(BJ_TZ)


def _norm_code(raw: object) -> str:
    s = str(raw or "").strip()
    if len(s) >= 6:
        s = s[-6:]
    s = s.zfill(6)
    if len(s) == 6 and s.isdigit() and s.startswith(("000", "001", "002", "003", "600", "601", "603", "605")):
        return s
    return ""


def _prefix_sina(code: str) -> str:
    return ("sh" if code.startswith(("5", "6", "9")) else "sz") + code


def _secid_em(code: str) -> str:
    return ("1." if code.startswith(("5", "6", "9")) else "0.") + code


def _upsert_csv(path: Path, cols: list[str], new_rows: list[dict], key_fields: tuple[str, ...]) -> int:
    """按主键去重合并写入 CSV，保持按主键升序，幂等无重复。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    merged: dict[tuple[str, ...], dict] = {}
    if path.exists():
        try:
            with path.open("r", encoding="utf-8", newline="") as f:
                for row in csv.DictReader(f):
                    k = tuple(str(row.get(kf, "")) for kf in key_fields)
                    if any(k):
                        merged[k] = row
        except Exception:
            pass
    for row in new_rows:
        k = tuple(str(row.get(kf, "")) for kf in key_fields)
        if any(k):
            merged[k] = {c: row.get(c, "") for c in cols}
    ordered = [merged[k] for k in sorted(merged.keys())]
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(ordered)
    return len(ordered)


def collect_active_codes(extra_codes: list[str] | None = None) -> list[str]:
    """收集默认目标股票池：holdings + docs/data.json + stock_pool.json + 额外指定代码"""
    codes: list[str] = []
    seen: set[str] = set()

    def _add(c_raw: object) -> None:
        c = _norm_code(c_raw)
        if c and c not in seen:
            seen.add(c)
            codes.append(c)

    for c in (extra_codes or []):
        _add(c)

    hp = ROOT / "holdings.json"
    if hp.exists():
        try:
            hd = json.loads(hp.read_text(encoding="utf-8"))
            if isinstance(hd, dict):
                for k in hd.keys():
                    _add(k)
        except Exception:
            pass

    dp = ROOT / "docs/data.json"
    if dp.exists():
        try:
            dd = json.loads(dp.read_text(encoding="utf-8"))
            for r in (dd.get("rows") or []):
                if isinstance(r, dict):
                    _add(r.get("code"))
        except Exception:
            pass

    sp = ROOT / "stock_pool.json"
    if sp.exists():
        try:
            sd = json.loads(sp.read_text(encoding="utf-8"))
            if isinstance(sd, list):
                for it in sd:
                    if isinstance(it, dict):
                        _add(it.get("code"))
        except Exception:
            pass

    return codes


def fetch_sina_daily_flow(code: str, start_date: str = "2020-01-01", num: int = 2000) -> list[dict]:
    url = (
        "https://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/"
        f"MoneyFlow.ssl_qsfx_lscjfb?page=1&num={num}&sort=opendate&asc=0&daima={_prefix_sina(code)}"
    )
    try:
        r = requests.get(url, headers=HEADERS_SINA, timeout=12)
        if r.status_code != 200 or not r.text.strip().startswith("["):
            return []
        arr = json.loads(r.text)
    except Exception:
        return []
    out: list[dict] = []
    for x in arr:
        dt = str(x.get("opendate") or "")[:10]
        if not dt or (start_date and dt < start_date):
            continue
        out.append({
            "date": dt,
            "close": x.get("trade", ""),
            "chg_ratio": x.get("changeratio", ""),
            "turnover": x.get("turnover", ""),
            "net_yuan": x.get("netamount", ""),
            "net_ratio": x.get("ratioamount", ""),
            "r0_yuan": x.get("r0", ""),
            "r1_yuan": x.get("r1", ""),
            "r2_yuan": x.get("r2", ""),
            "r3_yuan": x.get("r3", ""),
            "r0_net_yuan": x.get("r0_net", ""),
            "r1_net_yuan": x.get("r1_net", ""),
            "r2_net_yuan": x.get("r2_net", ""),
            "r3_net_yuan": x.get("r3_net", ""),
        })
    return out


def fetch_em_daily_flow(code: str, lmt: int = 0) -> list[dict]:
    url = (
        "https://push2his.eastmoney.com/api/qt/stock/fflow/daykline/get"
        f"?lmt={lmt}&klt=101&secid={_secid_em(code)}"
        "&fields1=f1,f2,f3,f7&fields2=f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61,f62,f63,f64,f65"
    )
    try:
        j = requests.get(url, headers=HEADERS_EM, timeout=10).json()
        kl = ((j or {}).get("data") or {}).get("klines") or []
    except Exception:
        return []
    out: list[dict] = []
    for ln in kl:
        p = str(ln).split(",")
        if len(p) < 13:
            continue
        out.append({
            "date": p[0][:10],
            "main_net_yuan": p[1],
            "small_net_yuan": p[2],
            "mid_net_yuan": p[3],
            "big_net_yuan": p[4],
            "super_net_yuan": p[5],
            "main_pct": p[6],
            "small_pct": p[7],
            "mid_pct": p[8],
            "big_pct": p[9],
            "super_pct": p[10],
            "close": p[11],
            "chg_pct": p[12],
        })
    return out


def fetch_em_margin(code: str, page_size: int = 200) -> list[dict]:
    url = (
        "https://datacenter-web.eastmoney.com/api/data/v1/get"
        f"?sortColumns=DATE&sortTypes=-1&pageSize={page_size}&pageNumber=1"
        "&reportName=RPTA_WEB_RZRQ_GGMX"
        "&columns=DATE,SCODE,RZYE,RZMRE,RZCHE,RZJME,RQYE"
        f"&filter=(SCODE%3D%22{code}%22)"
    )
    try:
        j = requests.get(url, headers=HEADERS_EM, timeout=10).json()
        rows = ((j or {}).get("result") or {}).get("data") or []
    except Exception:
        return []
    out: list[dict] = []
    for x in rows:
        dt = str(x.get("DATE") or "")[:10]
        if not dt:
            continue
        out.append({
            "date": dt,
            "rzye_yuan": x.get("RZYE", ""),
            "rzmre_yuan": x.get("RZMRE", ""),
            "rzche_yuan": x.get("RZCHE", ""),
            "rzjme_yuan": x.get("RZJME", ""),
            "rqye_yuan": x.get("RQYE", ""),
        })
    return out


def fetch_em_lhb_latest(page_size: int = 120) -> list[dict]:
    url = (
        "https://datacenter-web.eastmoney.com/api/data/v1/get"
        f"?sortColumns=TRADE_DATE,SECURITY_CODE&sortTypes=-1,1&pageSize={page_size}&pageNumber=1"
        "&reportName=RPT_DAILYBILLBOARD_DETAILSNEW"
        "&columns=SECURITY_CODE,SECURITY_NAME_ABBR,TRADE_DATE,BILLBOARD_NET_AMT,EXPLANATION"
    )
    try:
        j = requests.get(url, headers=HEADERS_EM, timeout=10).json()
        rows = ((j or {}).get("result") or {}).get("data") or []
    except Exception:
        return []
    out: list[dict] = []
    for x in rows:
        c = _norm_code(x.get("SECURITY_CODE"))
        dt = str(x.get("TRADE_DATE") or "")[:10]
        if not c or not dt:
            continue
        out.append({
            "date": dt,
            "code": c,
            "name": str(x.get("SECURITY_NAME_ABBR") or ""),
            "billboard_net_yuan": x.get("BILLBOARD_NET_AMT", ""),
            "reason": str(x.get("EXPLANATION") or "").replace(",", "；"),
        })
    return out


def backfill_pytdx_ticks(codes: list[str], dates: list[str], big_yuan_threshold: float = 200000.0) -> int:
    """使用 pytdx 下载历史逐笔成交并重建每日外盘比/大单净额/VWAP（2015年起可拉）。"""
    try:
        from pytdx.hq import TdxHq_API
        from pytdx.config.hosts import hq_hosts
    except ImportError:
        print("[flow_db] 未安装 pytdx，跳过逐笔重建。", flush=True)
        return 0

    api = TdxHq_API(raise_exception=False)
    connected = None
    for name, ip, port in hq_hosts[:35]:
        try:
            if api.connect(ip, port, time_out=3):
                connected = (name, ip, port)
                break
        except Exception:
            pass
    if not connected:
        print("[flow_db] pytdx 无可用行情服务器。", flush=True)
        return 0
    print(f"[flow_db] pytdx 已连接 {connected}", flush=True)

    saved_days = 0
    try:
        for code in codes:
            mkt = 1 if code.startswith(("5", "6", "9")) else 0
            new_rows: list[dict] = []
            for d_str in dates:
                d_int = int(d_str.replace("-", ""))
                all_ticks: list[dict] = []
                start = 0
                while start < 20000:
                    chunk = api.get_history_transaction_data(mkt, code, start, 2000, d_int)
                    if not chunk:
                        break
                    all_ticks.extend(chunk)
                    if len(chunk) < 2000:
                        break
                    start += 2000
                if not all_ticks:
                    continue
                buy_vol = sell_vol = neu_vol = 0.0
                big_net = tot_amt = tot_vol = 0.0
                for t in all_ticks:
                    px = float(t.get("price") or 0.0)
                    vol_lot = float(t.get("vol") or 0.0)
                    bs = int(t.get("buyorsell", 2))
                    amt = px * vol_lot * 100.0
                    tot_amt += amt
                    tot_vol += vol_lot * 100.0
                    if bs == 0:
                        buy_vol += vol_lot
                        if amt >= big_yuan_threshold:
                            big_net += amt
                    elif bs == 1:
                        sell_vol += vol_lot
                        if amt >= big_yuan_threshold:
                            big_net -= amt
                    else:
                        neu_vol += vol_lot
                io_sum = buy_vol + sell_vol
                new_rows.append({
                    "date": d_str,
                    "tick_cnt": len(all_ticks),
                    "buy_vol": int(buy_vol),
                    "sell_vol": int(sell_vol),
                    "neutral_vol": int(neu_vol),
                    "outer_ratio": round((buy_vol / io_sum * 100.0) if io_sum > 0 else 50.0, 2),
                    "big_net_yuan": round(big_net, 1),
                    "total_amt_yuan": round(tot_amt, 1),
                    "vwap": round((tot_amt / tot_vol) if tot_vol > 0 else 0.0, 3),
                })
                saved_days += 1
            if new_rows:
                _upsert_csv(TICKS_DIR / f"{code}.csv", TICK_SUM_COLS, new_rows, ("date",))
    finally:
        try:
            api.disconnect()
        except Exception:
            pass
    return saved_days


def write_manifest(codes: list[str], mode: str) -> dict:
    FLOW_DB.mkdir(parents=True, exist_ok=True)

    def _dir_stats(d: Path) -> dict:
        if not d.exists():
            return {"files": 0, "rows": 0, "min_date": "", "max_date": ""}
        files = sorted(d.glob("*.csv"))
        total_rows = 0
        min_d, max_d = "", ""
        for fp in files:
            try:
                with fp.open("r", encoding="utf-8", newline="") as f:
                    lines = [ln for ln in f if ln.strip()]
                if len(lines) <= 1:
                    continue
                total_rows += len(lines) - 1
                d_first = lines[1].split(",", 1)[0][:10]
                d_last = lines[-1].split(",", 1)[0][:10]
                if len(d_first) == 10 and (not min_d or d_first < min_d):
                    min_d = d_first
                if len(d_last) == 10 and (not max_d or d_last > max_d):
                    max_d = d_last
            except Exception:
                pass
        return {"files": len(files), "rows": total_rows, "min_date": min_d, "max_date": max_d}

    bb_dir = FLOW_DB / "intraday_blackbox"
    bb_files = sorted(bb_dir.glob("*.jsonl")) if bb_dir.exists() else []
    bb_snaps = 0
    for bf in bb_files:
        try:
            bb_snaps += sum(1 for ln in bf.read_text(encoding="utf-8").splitlines() if ln.strip())
        except Exception:
            pass

    manifest = {
        "schema": "DWL_FREE_FLOW_DB_V1",
        "updated_at": _bj_now().strftime("%Y-%m-%d %H:%M:%S CST"),
        "last_mode": mode,
        "tracked_codes_last_run": len(codes),
        "tables": {
            "daily_sina": _dir_stats(SINA_DIR),
            "daily_eastmoney": _dir_stats(EM_DIR),
            "daily_margin": _dir_stats(MARGIN_DIR),
            "daily_lhb": _dir_stats(LHB_DIR),
            "ticks_summary": _dir_stats(TICKS_DIR),
            "intraday_blackbox": {"files": len(bb_files), "snapshots": bb_snaps},
        },
        "notes": {
            "sina_vs_eastmoney": "新浪与东财大单阈值口径不同，不可直接混算；双表并存用于交叉对比与独立回测。",
            "free_sources": "100% 免费免注册（新浪历史资金流 / 东财 push2his / 东财融资融券 / 东财龙虎榜 / pytdx 逐笔 / 盘中5源录制）。",
        },
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest


def cmd_sync(codes: list[str], start_date: str, sina_num: int, em_lmt: int, include_margin: bool, mode: str) -> int:
    print(f"[flow_db] mode={mode} | target_codes={len(codes)} | start={start_date}", flush=True)
    sina_ok = em_ok = mg_ok = 0
    for idx, c in enumerate(codes, 1):
        sr = fetch_sina_daily_flow(c, start_date=start_date, num=sina_num)
        if sr:
            _upsert_csv(SINA_DIR / f"{c}.csv", SINA_COLS, sr, ("date",))
            sina_ok += 1
        er = fetch_em_daily_flow(c, lmt=em_lmt)
        if er:
            _upsert_csv(EM_DIR / f"{c}.csv", EM_COLS, er, ("date",))
            em_ok += 1
        if include_margin:
            mr = fetch_em_margin(c, page_size=200 if mode == "backfill-history" else 20)
            if mr:
                _upsert_csv(MARGIN_DIR / f"{c}.csv", MARGIN_COLS, mr, ("date",))
                mg_ok += 1
        if idx % 10 == 0 or idx == len(codes):
            print(f"  progress {idx}/{len(codes)} | sina={sina_ok} em={em_ok} margin={mg_ok}", flush=True)
        time.sleep(0.15)

    lhb_rows = fetch_em_lhb_latest(page_size=200 if mode == "backfill-history" else 120)
    lhb_total = _upsert_csv(LHB_DIR / "lhb_history.csv", LHB_COLS, lhb_rows, ("date", "code")) if lhb_rows else 0
    manifest = write_manifest(codes, mode)
    print(f"[flow_db] DONE | sina_ok={sina_ok} em_ok={em_ok} margin_ok={mg_ok} lhb_total={lhb_total}", flush=True)
    print(json.dumps(manifest["tables"], ensure_ascii=False, indent=2), flush=True)
    return 0


def cmd_stats() -> int:
    codes = collect_active_codes()
    manifest = write_manifest(codes, "stats")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    # 计算新浪 vs 东财在共同日期上的方向一致率
    same_dir = total_cmp = 0
    for fp in sorted(EM_DIR.glob("*.csv")) if EM_DIR.exists() else []:
        sp = SINA_DIR / fp.name
        if not sp.exists():
            continue
        em_map = {}
        with fp.open("r", encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                try:
                    em_map[r["date"]] = float(r["main_net_yuan"])
                except Exception:
                    pass
        with sp.open("r", encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                d = r.get("date", "")
                if d in em_map:
                    try:
                        sv = float(r["net_yuan"])
                        ev = em_map[d]
                        if abs(sv) > 0 and abs(ev) > 0:
                            total_cmp += 1
                            if (sv > 0) == (ev > 0):
                                same_dir += 1
                    except Exception:
                        pass
    if total_cmp > 0:
        print(f"\n[交叉核对] 新浪净流入 vs 东财主力净流入 共同样本 {total_cmp} 股·日，同向率 = {same_dir / total_cmp * 100:.1f}%")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="D-WatchList 免费资金数据库管理器")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_b = sub.add_parser("backfill-history", help="回补新浪6年+/东财120日/融资融券/龙虎榜")
    p_b.add_argument("--codes", default="", help="逗号分隔股票代码，留空自动使用持仓+主战池+stock_pool")
    p_b.add_argument("--start", default="2020-01-01", help="新浪起始日期 YYYY-MM-DD")
    p_b.add_argument("--num", type=int, default=2000, help="新浪拉取条数上限")

    p_d = sub.add_parser("update-daily", help="每日15:35增量追加（供 GitHub Actions 自动调用）")
    p_d.add_argument("--codes", default="", help="逗号分隔额外股票代码")

    p_t = sub.add_parser("backfill-ticks", help="用 pytdx 历史逐笔重建盘中明暗盘汇总")
    p_t.add_argument("--codes", required=True, help="逗号分隔股票代码")
    p_t.add_argument("--dates", required=True, help="逗号分隔交易日 YYYY-MM-DD")

    sub.add_parser("stats", help="刷新 manifest.json 并输出新浪vs东财同向率统计")

    args = p.parse_args()
    if args.cmd == "backfill-history":
        extra = [x.strip() for x in args.codes.split(",") if x.strip()]
        codes = collect_active_codes(extra)
        return cmd_sync(codes, start_date=args.start, sina_num=args.num, em_lmt=0, include_margin=True, mode="backfill-history")
    if args.cmd == "update-daily":
        extra = [x.strip() for x in args.codes.split(",") if x.strip()]
        codes = collect_active_codes(extra)
        cut = (_bj_now() - timedelta(days=30)).strftime("%Y-%m-%d")
        return cmd_sync(codes, start_date=cut, sina_num=25, em_lmt=10, include_margin=True, mode="update-daily")
    if args.cmd == "backfill-ticks":
        codes = [_norm_code(x) for x in args.codes.split(",") if _norm_code(x)]
        dates = [x.strip()[:10] for x in args.dates.split(",") if len(x.strip()) >= 10]
        n = backfill_pytdx_ticks(codes, dates)
        write_manifest(codes, "backfill-ticks")
        print(f"[flow_db] pytdx 逐笔重建完成，共写入 {n} 个股·日。", flush=True)
        return 0
    if args.cmd == "stats":
        return cmd_stats()
    return 1


if __name__ == "__main__":
    sys.exit(main())
