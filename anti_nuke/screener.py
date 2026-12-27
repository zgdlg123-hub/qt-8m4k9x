"""
方案 A（稳健翻倍共振双核）选股与演示预览脚本
用法：
  python screener.py --demo   # 生成「多票共振日 (3只达标)」演示数据，验证 2 槽黄金仓 + SW3 挂单指令
"""

import argparse
import json
import os
from datetime import datetime, timedelta, timezone
_BJ_TZ = timezone(timedelta(hours=8))
from typing import Dict, List

from config import CFG
from order_advisor import enrich_items_with_advice

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
LATEST_JSON = os.path.join(OUTPUT_DIR, "latest.json")


def is_main_board(code: str) -> bool:
    return code.startswith(("600", "601", "603", "605", "000", "001", "002", "003"))


def run_demo_data() -> Dict:
    """
    方案 A 演示数据：模拟一个标准「🔥 多票共振日（3只达标 ≥ 2只）」，
    展示 黄金1仓(50%) + 黄金2仓(50%) + 替补#3 + 精确 SW3 条件单价位。
    """
    market = {
        "date": datetime.now(_BJ_TZ).strftime("%Y-%m-%d"),
        "scanned_at": datetime.now(_BJ_TZ).strftime("%H:%M:%S"),
        "mode": "演示预览 · 方案A共振日",
        "plan_name": CFG["plan_name"],
        "total_stocks": 3052,
        "temp": 46,
        "temp_label": "分歧回流",
        "limit_up_count": 48,
        "limit_down_count": 8,
        "circuit_breaker": False,
        "brake_active": False,
        "resonance_count": 3,
        "resonance_min": CFG["resonance_min_count"],
        "is_resonance_day": True,
        "note": "🔥 多票共振日演示（共 3 只达标 ≥ 2只）：按 09:25 实时委比/极轻套锁定前 2 名进黄金 1~2 仓（各50%），全部挂 SW3 机械条件单。",
    }

    items = [
        {
            "code": "002406", "name": "远东传动", "open": 8.20, "gap_pct": -1.68,
            "gap_bucket": "低开", "entity_pos": -1.7, "temperament": "低开抢筹",
            "track_label": "抢筹 +8", "board_role": "昨温和起势",
            "auction_amt_wan": 1850, "chengjie": 0.84, "k2": 0.92,
            "vol_ratio": 12.6, "weibi": 86.4, "fmv_yi": 22.1, "sector": "汽车零部件",
            "chip_ratio": 0.068, "chip_label": "极轻套✓",
            "ov05": 6.8, "g60": 8.4, "g5": 7.2, "bias20": 4.6, "space60": 11.5,
            "prev_pct": 5.4, "prev_turn": 4.8,
            "vol_ema_active": True, "vol_ema_ratio": 1.42,
            "score": 93, "hits": ["极品P3·微盘双盾"],
            "reasons": ["昨起势+5.4%+量比1.42x+换手4.8%+微盘22亿+ov05=6.8%"],
            "deep_wash": True, "status": "共振双核",
            "sell_plan": "V55.6: +4%卖半抬+0.3%保本 / 余半不封顶(回撤6.5%移动止盈)",
        },
        {
            "code": "002368", "name": "太极股份", "open": 22.10, "gap_pct": -2.42,
            "gap_bucket": "低开", "entity_pos": -2.4, "temperament": "低开抢筹",
            "track_label": "抢筹 +6", "board_role": "昨跳空不补",
            "auction_amt_wan": 4260, "chengjie": 0.66, "k2": 0.88,
            "vol_ratio": 15.2, "weibi": 78.2, "fmv_yi": 64.5, "sector": "新型工业化",
            "chip_ratio": 0.085, "chip_label": "筹码干净",
            "ov05": 8.5, "g60": 14.2, "g5": 9.8, "bias20": 7.9, "space60": 9.4,
            "prev_pct": 6.1, "prev_turn": 5.2,
            "vol_ema_active": True, "vol_ema_ratio": 1.35,
            "score": 88, "hits": ["极品P2·跳空双盾"],
            "reasons": ["昨跳空+1.8%不补缺+强收0.82+轻套ov05=8.5%+双盾通过"],
            "deep_wash": False, "status": "共振双核",
            "sell_plan": "V55.6: +4%卖半抬+0.3%保本 / 余半不封顶(回撤6.5%移动止盈)",
        },
        {
            "code": "000796", "name": "凯撒旅业", "open": 4.92, "gap_pct": -3.15,
            "gap_bucket": "低开", "entity_pos": -3.2, "temperament": "低开承接",
            "track_label": "深坑 +4", "board_role": "昨温和起势",
            "auction_amt_wan": 1240, "chengjie": 0.53, "k2": 0.64,
            "vol_ratio": 8.4, "weibi": 54.0, "fmv_yi": 23.4, "sector": "消费旅游",
            "chip_ratio": 0.104, "chip_label": "筹码干净",
            "ov05": 10.4, "g60": 11.2, "g5": 8.6, "bias20": 5.1, "space60": 8.8,
            "prev_pct": 4.9, "prev_turn": 3.9,
            "vol_ema_active": True, "vol_ema_ratio": 1.18,
            "score": 81, "hits": ["极品P3·微盘双盾"],
            "reasons": ["昨起势+4.9%+量比1.18x+换手3.9%+微盘23亿+ov05=10.4%"],
            "deep_wash": False, "status": "共振双核",
            "sell_plan": "V55.6: +4%卖半抬+0.3%保本 / 余半不封顶(回撤6.5%移动止盈)",
        },
    ]

    enriched = enrich_items_with_advice(items, market)
    return {"market": market, "items": enriched}


def save_output(payload: Dict) -> str:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    with open(LATEST_JSON, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return LATEST_JSON


def main():
    parser = argparse.ArgumentParser(description="方案 A 选股演示器")
    parser.add_argument("--demo", action="store_true", help="使用方案 A 共振日演示数据运行")
    args = parser.parse_args()

    payload = run_demo_data()
    path = save_output(payload)
    print(f"[OK] 已生成方案 A 演示结果: {path}")
    for idx, it in enumerate(payload["items"], 1):
        adv = it["advice"]
        print(
            f"  #{idx} [{adv['priority_label']}] {it['code']} {it['name']} | "
            f"挂买 ¥{adv['limit_price']:.2f} | 卖半 ¥{adv['sw3_half_price']:.2f} | "
            f"余半不封顶(回撤{adv.get('sw3_trail_dd_pct',6.5):.1f}%止盈) | 核损 ¥{adv['sw3_nuke_price']:.2f}"
        )


if __name__ == "__main__":
    main()
