# D-WatchList 免费资金数据库（`flow_db/`）

100% 免费、免注册、零付费 Token。统一用 **轻量 CSV / JSONL** 存放，自动同步 **GitHub 仓库 → 本地电脑 → Google 云盘**。

## 目录说明

| 文件夹 / 文件 | 数据源（免费实测深度） | 更新频率 | 用途 |
| --- | --- | --- | --- |
| `daily_sina/{code}.csv` | 新浪历史资金流（**2010-03-01 起，16年**） | 工作日 15:35 | 6年+长期资金流回测主力表 |
| `daily_eastmoney/{code}.csv` | 东财 `push2his`（**近120交易日** + 每日追加） | 工作日 15:35 | 与新浪做**口径交叉对比** |
| `daily_margin/{code}.csv` | 东财融资融券（**2010-03-31 起**） | 工作日 15:35 | 观察杠杆资金增减 |
| `daily_lhb/lhb_history.csv` | 东财龙虎榜净额（**2004-06-25 起**） | 工作日 15:35 | 记录机构/游资净买卖 |
| `ticks_summary/{code}.csv` | `pytdx` 历史逐笔重建（**2015 起可拉**） | 按需本地运行 | 还原真实**外盘比、大单净额、VWAP** |
| `intraday_blackbox/YYYY-MM.jsonl` | 盘中5源黑匣子（每交易日 5 次） | 09:25/10:00/13:05/14:50/15:25 | 累积同口径明暗盘 + **T+1/T+3 盈亏回填** |
| `manifest.json` | 索引汇总 | 每次更新自动刷新 | 记录覆盖文件数、行数、起止日期 |

## 常用命令（本机执行）

```powershell
# 1) 回补当前持仓 + 选股池 6 年新浪资金流 + 东财 120 日 + 融资融券 + 龙虎榜
python scripts/flow_db_manager.py backfill-history --start 2020-01-01

# 2) 指定股票回补
python scripts/flow_db_manager.py backfill-history --codes 600519,000001 --start 2020-01-01

# 3) 用 pytdx 历史逐笔重建盘中主动买卖/大单净额
python scripts/flow_db_manager.py backfill-ticks --codes 002255,600468 --dates 2026-12-17,2026-12-18

# 4) 查看汇总与「新浪 vs 东财」方向一致率
python scripts/flow_db_manager.py stats
```

> 提醒：不同网站对“主力/大单”的定义不同，本库把新浪与东财**分开存表**，绝不混算。
