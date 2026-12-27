"""
方案 A（稳健翻倍派 · 7年全市场 489 万根 K 线穷举冠军）配置与阈值参数
====================================================================
实证战绩（2020~2026 3,052 只沪深主板，严苛双边 0.80% 摩擦，2 槽×50%，SW3 机械退出）：
  - 7 年总收益：+139.3%（年化 +13.9%），最大回撤仅 -18.1%，实盘胜率 58.4%~62.0%
  - 孤立日（仅1只达标）：胜率 48.1%~48.4%，EV 为负 -> 铁律空仓观望！
  - 多票共振日（≥2只同时达标）：胜率 69.4%~75.9%，PF 3.02~5.09，EV +2.09%~+2.87% -> 开火！
"""

CFG = {
    # 方案版本与仓位配置（2 槽 × 50%）
    "plan_name": "方案A · 稳健翻倍共振双核",
    "max_slots": 2,
    "per_slot_pct": 0.50,
    "resonance_min_count": 2,      # 核心铁律：当天 ≥ 2 只达标才开火，1 只为孤立日观望！
    "display_top_n": 6,            # 页面最多展示前 6 只（前 2 名为黄金 1~2 仓）

    # 通用前置硬闸
    "price_min": 2.5,              # 开盘价下限 (元)
    "price_max": 150.0,            # 开盘价上限 (元)
    "fmv_min_yi": 5.0,             # 流通市值下限 (亿)
    "fmv_max_yi": 80.0,            # 双核最大流通市值上限 (亿，P2≤80亿 / P3≤25亿)
    "min_avg_amt20_wan": 3000.0,   # 近 20 日日均成交额下限 (万，防僵尸股)
    "gap_min": -6.5,               # 低开区间下限 (%)
    "gap_max": -0.3,               # 低开区间上限 (%)
    "ov05_max_pct": 12.0,          # 上方 5% 筹码套牢极致轻套红线 (%)
    "space60_min_pct": 4.0,        # 距 60 日高点吃肉空间下限 (%)

    # 引擎 ①：极品 P2 · 跳空双盾
    "p2_fmv_max_yi": 80.0,
    "p2_gap_up_min_pct": 1.0,      # 昨日开盘相对前日最高跳空 >= 1.0%
    "p2_close_pos_min": 0.60,      # 昨日收盘强度 >= 0.60
    "p2_g60_max": 25.0,            # 60日涨幅 <= 25%
    "p2_g5_max": 20.0,             # 防大面盾1：5日涨幅 < 20%
    "p2_bias20_max": 20.0,         # 防大面盾2：开盘偏离 MA20 < 20%

    # 引擎 ②：极品 P3 · 微盘双盾
    "p3_fmv_max_yi": 25.0,         # 微盘纯血上限 (7年单引擎 +110.6%, 2022/2026熊市全红)
    "p3_pct_min": 3.6,             # 昨日温和起势阳下限 (%)
    "p3_pct_max": 8.8,             # 昨日温和起势阳上限 (%)
    "p3_close_pos_min": 0.55,      # 昨日强收盘 >= 0.55
    "p3_vr5_min": 1.05,            # 昨日相对5日均量下限
    "p3_vr5_max": 2.00,            # 昨日相对5日均量上限（剔除爆量出货）
    "p3_turn_min": 2.5,            # 昨日换手率下限 (%)
    "p3_turn_max": 9.0,            # 昨日换手率上限 (%)
    "p3_g60_max": 15.0,            # 60日低位 <= 15%
    "p3_g5_max": 15.0,             # 防大面盾1：5日涨幅 < 15%
    "p3_bias20_max": 15.0,         # 防大面盾2：开盘偏离 MA20 < 15%

    # 09:25 实时盘口气质与掐尖排序阈值
    "temper_gap_threshold": -0.5,
    "weibi_grab_chip": 70.0,       # 委比 >= 70% -> 低开抢筹
    "weibi_support": 40.0,         # 委比 40~70% -> 低开承接

    # V55.6 统一退出纪律参数（完全对齐 qt-8m4k9x V55.6 反核真源）
    "buy_slip_max_pct": 0.3,       # 09:25 挂单上浮 +0.3% 防踏空
    "sw3_split_half_pct": 4.0,     # 冲 +4.0% 卖一半
    "sw3_breakeven_pct": 0.3,      # 卖半后余半保本止损线 +0.3%
    "sw3_trail_dd_pct": 6.5,       # 卖半后余半留半不封顶，最高点回撤 -6.5% 移动止盈
    "sw3_close_stop_pct": -3.0,    # 14:55 收盘破 -3.0% 止损
    "sw3_hard_nuke_pct": -6.5,     # 盘中硬核损 -6.5%
    "sw3_max_hold_days": 3,        # 未卖半最多拿 3 个交易日

    # 极端股灾熔断阈值（不设 MA20 一刀切禁仓，7年实证 MA20 一刀切会错杀底部共振大肉）
    "circuit_breaker_limit_down": 30,

    # 兼容保留字段（旧模块/回测脚本引用）
    "cap_b": 16,
    "min_amt_wan": 100.0,
    "chip_lookback_days": 60,
    "chip_upper_band_pct": 0.10,
    "chip_clean_threshold": 0.22,
    "chip_hard_max": 0.30,
    "chip_heavy_threshold": 0.45,
    "vol_ema_fast": 5,
    "vol_ema_slow": 60,
    "risk_max_20d_gain": 85.0,
    "risk_max_5d_gain": 20.0,
    "risk_max_bias20": 20.0,
    "ll_active_lookback": 10,
    "ll_big_yang_pct": 6.0,
    "ll_lower_shadow_min": 0.25,
    "ll_pullback_from_high": 0.0,
    "ll_pullback_max_depth": -18.0,
    "ll_vol_ratio_min": 3.0,
    "an_drop_pct": -4.0,
    "an_strong_trend_20d": 25.0,
    "an_strong_yang_pct": 3.5,
    "an_gap_min": -6.5,
    "an_weibi_min": 30.0,
    "dw_require_both_hits": True,
    "dw_gap_max": -2.5,
    "dw_weibi_min": 70.0,
    "dw_chengjie_min": 0.70,
    "dw_vr_min": 15.0,
    "score_base": 18.0,
    "score_hit_long_leg": 16.0,
    "score_hit_anti_nuke": 22.0,
    "score_gap_depth_coef": 2.6,
    "score_gap_depth_cap": 6.5,
    "score_vr_log_coef": 3.5,
    "score_grab_chip_bonus": 8.0,
    "score_track_weight": 0.9,
    "score_temp_coef": 0.08,
    "score_chip_clean_bonus": 4.0,
    "score_chip_heavy_penalty": -5.0,
    "score_vol_ema_bonus": 3.0,
}
