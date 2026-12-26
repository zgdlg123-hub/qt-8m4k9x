"""
SQLite 持久化数据库（data/auction.db）：
  1. auction_snapshots : 每日 09:20 / 09:23 / 09:25 竞价原始快照（用于轨迹采样与未来零偏差回测）
  2. b_pool_picks      : 每日 B 池出票记录 + 盘后自动回填当日收/次日高/次日低/次日收
  3. daily_market_mood : 每日情绪温度、涨跌停数、熔断标记
  4. daily_k_cache     : 6 年腾讯前复权日 K 本地缓存（秒级回测调参）
"""

import json
import os
import sqlite3
from typing import Dict, List, Optional

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "data", "auction.db")


def get_conn() -> sqlite3.Connection:
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = get_conn()
    cur = conn.cursor()
    cur.executescript("""
    CREATE TABLE IF NOT EXISTS auction_snapshots (
        trade_date TEXT NOT NULL,
        slot TEXT NOT NULL,           -- '0920' / '0923' / '0925'
        code TEXT NOT NULL,
        name TEXT,
        open_price REAL,
        prev_close REAL,
        gap_pct REAL,
        auction_amt_wan REAL,
        fmv_yi REAL,
        vol_ratio REAL,
        weibi REAL,
        PRIMARY KEY (trade_date, slot, code)
    );

    CREATE TABLE IF NOT EXISTS b_pool_picks (
        trade_date TEXT NOT NULL,
        rank INTEGER NOT NULL,
        code TEXT NOT NULL,
        name TEXT,
        open_price REAL,
        gap_pct REAL,
        chengjie REAL,
        k2 REAL,
        vol_ratio REAL,
        weibi REAL,
        temperament TEXT,
        track_label TEXT,
        chip_ratio REAL,
        chip_label TEXT,
        vol_ema_active INTEGER,
        score INTEGER,
        hits_json TEXT,
        deep_wash INTEGER,
        d0_close REAL,
        d0_ret_pct REAL,
        d1_high REAL,
        d1_low REAL,
        d1_close REAL,
        d1_high_pct REAL,
        d1_low_pct REAL,
        d1_ret_pct REAL,
        PRIMARY KEY (trade_date, code)
    );

    CREATE TABLE IF NOT EXISTS daily_market_mood (
        trade_date TEXT PRIMARY KEY,
        total_stocks INTEGER,
        temp INTEGER,
        temp_label TEXT,
        limit_up INTEGER,
        limit_down INTEGER,
        circuit_breaker INTEGER
    );

    CREATE TABLE IF NOT EXISTS daily_k_cache (
        symbol TEXT NOT NULL,
        trade_date TEXT NOT NULL,
        open REAL,
        high REAL,
        low REAL,
        close REAL,
        volume REAL,
        pct_chg REAL,
        PRIMARY KEY (symbol, trade_date)
    );
    """)
    conn.commit()
    conn.close()


def save_snapshots(trade_date: str, slot: str, rows: List[Dict]) -> int:
    conn = get_conn()
    cur = conn.cursor()
    cur.executemany(
        """
        INSERT OR REPLACE INTO auction_snapshots
        (trade_date, slot, code, name, open_price, prev_close, gap_pct, auction_amt_wan, fmv_yi, vol_ratio, weibi)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                trade_date, slot, r["code"], r["name"], r["open"], r["prev_close"],
                r["gap_pct"], r["auction_amt_wan"], r["fmv_yi"], r["vol_ratio"], r["weibi"],
            )
            for r in rows
        ],
    )
    conn.commit()
    n = len(rows)
    conn.close()
    return n


def get_slot_gap_map(trade_date: str, slot: str) -> Dict[str, float]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT code, gap_pct FROM auction_snapshots WHERE trade_date=? AND slot=?",
        (trade_date, slot),
    )
    res = {row["code"]: float(row["gap_pct"]) for row in cur.fetchall()}
    conn.close()
    return res


def save_picks(trade_date: str, market: Dict, items: List[Dict]) -> None:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT OR REPLACE INTO daily_market_mood
        (trade_date, total_stocks, temp, temp_label, limit_up, limit_down, circuit_breaker)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            trade_date, market.get("total_stocks", 0), market.get("temp", 50),
            market.get("temp_label", ""), market.get("limit_up_count", 0),
            market.get("limit_down_count", 0), int(bool(market.get("circuit_breaker", False))),
        ),
    )
    cur.execute("DELETE FROM b_pool_picks WHERE trade_date=?", (trade_date,))
    for idx, it in enumerate(items, 1):
        cur.execute(
            """
            INSERT OR REPLACE INTO b_pool_picks
            (trade_date, rank, code, name, open_price, gap_pct, chengjie, k2, vol_ratio, weibi,
             temperament, track_label, chip_ratio, chip_label, vol_ema_active, score, hits_json, deep_wash)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                trade_date, idx, it["code"], it["name"], it.get("open", 0), it["gap_pct"],
                it.get("chengjie", 0), it.get("k2", 0), it["vol_ratio"], it["weibi"],
                it["temperament"], it.get("track_label", "—"),
                it.get("chip_ratio", 0.25), it.get("chip_label", "中性"),
                int(bool(it.get("vol_ema_active", True))),
                it["score"], json.dumps(it["hits"], ensure_ascii=False), int(bool(it["deep_wash"])),
            ),
        )
    conn.commit()
    conn.close()


def upsert_daily_k(symbol: str, bars: List[Dict]) -> int:
    conn = get_conn()
    cur = conn.cursor()
    cur.executemany(
        """
        INSERT OR REPLACE INTO daily_k_cache
        (symbol, trade_date, open, high, low, close, volume, pct_chg)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                symbol, b["date"], b["open"], b["high"], b["low"],
                b["close"], b.get("volume", 0.0), b.get("pct_chg", 0.0),
            )
            for b in bars
        ],
    )
    conn.commit()
    conn.close()
    return len(bars)


def load_daily_k(symbol: str) -> List[Dict]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT trade_date, open, high, low, close, volume, pct_chg FROM daily_k_cache WHERE symbol=? ORDER BY trade_date ASC",
        (symbol,),
    )
    rows = [
        {
            "date": r["trade_date"], "open": r["open"], "high": r["high"],
            "low": r["low"], "close": r["close"], "volume": r["volume"], "pct_chg": r["pct_chg"],
        }
        for r in cur.fetchall()
    ]
    conn.close()
    return rows


if __name__ == "__main__":
    init_db()
    print(f"[OK] SQLite 数据库已初始化: {DB_PATH}")
