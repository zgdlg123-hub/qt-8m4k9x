# 选股器 AI 同步手册（AGENTS.md）· 当前版本 V56.8

> 这是本系统**唯一的最新真相说明书**。Gemini / Gems / Jules / Antigravity 等任何 AI 在回答或修改前，必须先读本文件。
> 若与 `MAP.md`、`README.md`、旧聊天记忆或旧 Gemini「已保存的信息」冲突，**一律以本文件为准**（旧文档停留在 V51.2，仅作历史参考）。
> 最后更新：2026-12-28 ｜ 版本：V56.8
> 同步机制：GitHub 提交瞬间由 `.github/workflows/sync_ai_context_instant.yml` 触发 Apps Script V9.0 秒推（3~5 秒覆写云盘《选股器_AI同步手册（最新）》与可读源码索引），同时保留 1 分钟定时兜底。**AI 升级系统时只需更新本文件**，不要直接改云盘文档。

---

## 0. 基本信息（旧信息全部作废）
- **仓库**：`zgdlg123-hub/qt-8m4k9x`（公开库）。旧库 `D-WatchList` 已关闭归档，**不要再引用、不要再推送**。
- **线上驾驶舱**：https://zgdlg123-hub.github.io/qt-8m4k9x/
- **市场范围**：A 股主板非 ST 超短线（1~5 日）。
- **推送**：PushPlus 微信（001 选股群 + 个人告警）。
- **任何密钥/Token 绝不写进代码、文档、聊天记忆**，只放 GitHub Secrets 或 Colab/Apps Script 的「脚本属性」。

## 1. 时间口径（非常重要）
- `选出日` = 盘后收盘选出（signal_date，收盘价 = 选出收）。
- `买入日 / D1` = **次日 09:25 竞价开盘**按买入带成交（开盘就买的策略，买入日才是 D1）。
- `T+1 … T+4` = 买入日之后的每个交易日。盘中策略（严苛追击）买入当天即买入日。

## 2. 十大策略卡（主页 2×5 = 历史验真 2×5，名称 1 对 1）
| # | 卡片 | 内部 key | 买入带 | 关键条件 |
|---|---|---|---|---|
| 1 | 🔑 关键词共振·真低开提纯 | `KW_RESONANCE` | 09:25 严格 -5.0% ~ -1.5% | Db≤0.8 + 上影≤35% + 上证在 MA5 上（小盘牛市 up_r≥60%&小大盘差≥+0.5% 可豁免） |
| 2 | 🟢 P2·极品跳空双盾 | `THREE_LINE/P2_GAP_K3` | 09:25 强市(红≥55%) -3.5~+1.0% / 普市 -3.5~-0.3% | 市值≤80亿、ov05≤10%、Db≤1.0、MA5 |
| 3 | 🌱 P3·极品微盘双盾 | `THREE_LINE/P4_QUAD_K3` | 同 P2 | ≤25亿、g60≤15%、Db≤1.0 |
| 4 | ⚡ 09:25 竞价双核 | `AUCTION_DUAL` | 水上 +1.5~+5.5%；水下 强市 -7~+1.5% / 普市 -7~-3% | 上影≤35%，极阴转极阳解冻 |
| 5 | 🧲 水下暗吸·双尺S级 | `DARK_INFLOW` | 尾盘确认 | 观察层（实盘攒样本中），上尺 Db≤1.5 + 水下 B1 收脚 |
| 6 | 👑 盘中严苛追击 | `HUNTER` | 盘中 | 广度≥50% + 09:25红≥35% + 主线≥1 + 小大盘差≥-0.5%；退出 +4%/-3%/2日 |
| 7 | 💥 09:25 急跌反核 | `ANTI_NUKE_LONGLEG/AN_ANTI_NUKE` | 09:25 强市 -5~+1.0% / 普市 -5~-1.5% | 上影≤35%，极阴转极阳解冻，极阳兑现排雷 |
| 8 | 🦵 09:25 低吸大长腿 | `ANTI_NUKE_LONGLEG/LL_LONG_LEG` | 同上 | 近10日大阳 + 回撤 -18~-1.5% + 承接下影≥25% + Db≤0.8 |
| 9 | 🌊 14:50 尾盘蓄势(3模式) | `XUSHI_TAIL` | **当日 14:50 尾盘现价±0.3%** | **V56.7 新增**：通达信蓄势尾排底池 + 实时3日温度计 3 模式切换（M1慢牛抱团风口 / M2全池水下多因子反击 / M3恐慌空仓）；6年 T+2 复利 +74.0% (OOS +45.2%/PF 1.64)；**📌 T+1未大涨且未破买日最低价→多拿1天到T+2高抛** |
| 10 | 💰 我手里的股票 | `HOLD` | — | 持仓守护（最多 2~3 只） |

- `DW_BOTH`（长腿+反核双响）= 分歧观望，已降级不主动买。
- 底栏筛选标签与 10 张卡 **严格一一对应（2×5布局）**，每张卡都有独立 `🔄刷本池`，另有 `⚡一键全刷新`、`🚀云端重选全池`。

## 3. 全局防守 / 解冻规则（V55.0~V55.4，6 年 IS 2021-23 / OOS 2024-26 双段验证）
- 小盘风格失血：`small_vs_big < -0.5%` → 灰显防守。
- 长上影避雷：`upper_sh > 35%` → 灰显（反核 / 竞价水下）。
- 双控A：昨日全市场上涨广度 <40% 且 今 09:25 红盘率 <35% → 防守；09:25 红盘率 ≥55% 自动解冻。
- 极阴转极阳：`svb < -0.5%` 且 09:25 红盘率 ≥65% → 解冻。
- 防过热：`svb > +1.5%` 且 09:25 ≥70% 且 开盘 > +0.5% → 拦截。
- 仓位：`had_crash10`（近10日洗透）S+ 50%，常规 25%。

## 4. 卖出规则
- 通用：+4% 卖半并把止损抬到 +0.3% 保本，余半**不封顶**。
- 反核 / 竞价水下：余半回撤 6.5% 移动止盈；硬损 -6.5%。
- 严苛追击：+4.0% / -3.0% / 最多持 2 日。
- **14:50 尾盘蓄势（第 10 池）**：T+1 冲 +3%~+4% 可高抛锁利；**若 T+1 未大涨且未破买入日最低价 → 多拿 1 天到 T+2 冲高卖**；放量破买日最低价 / 收跌 -3% 尾盘止损。

## 5. 已被 6 年数据否决的想法（**不要再提、不要再加**）
`bomb_rate<40%`、`weak_streak==2 解冻`、`RS5≥-8%`、`main_net_pct>0`、严苛追击快刀出场、固定止盈 +5.5%/+6%、严苛追击豁免昨日 svb、反核 `Db≤0.20` 弱市赦免、`昨普涨≥70%+今09:25<35%` 解冻。

## 6. 关键文件与 V56.6 Gemini 全链路排雷催化 × 持仓建议 × 全新实盘作战账本
- `gemini_news_intel.py` → `docs/gemini_news_intel.json`：**V56.6 实时资讯排雷 × 全天候/周末消息催化 × 持仓专属建议 × 15:20复盘引擎**（纯标准库，使用 GitHub Secret `GEMINI_API_KEY`；新增 `sector_telegraphs` 行业快讯、`weekend_or_sector_catalyst`、`hold_advice`、`GEMINI_EXTRA_CODES` 与周六/日 20:30 周末催化全扫）：
  - **严苛时效净噪**：短线龙虎榜/异动/炸板旧闻硬卡 `<=5天`、普通新闻 `<=14天`、常规公告 `<=10天`、已回复问询函 `<=14天`；仅持续性硬雷（净资产为负/退市/ST/立案/并购定增终止/大额减持/解禁/预亏）允许回溯 90 天；并直注当日 `lhb_mines_map` 龙虎榜真源与财联社/东财/新浪三源 7×24 快讯；
  - **默认零 429 高速推理**：默认关闭免费层必撞 429 的 `google_search`（可通过 `GEMINI_ENABLE_SEARCH=1` 随时开启），依托 Python 三源抓取 + 严格 JSON Schema 极速稳定输出，并禁止对 `DW_BOTH` 分歧票误打 `GOLD_CATALYST`；
  - **全天候 3 大实战场景**：① 09:26 竞价秒报与哨兵前置拦截 `RED_BLACK_SWAN`（禁挂买单、不删票）+ Top 3~5 竞价终审掐尖（推荐 1/2/3 仓）；② 15:20 盘后自动生成 300 字大白话复盘与明日盯盘口令（`generate_daily_ai_evening_brief`）；③ 盘中持仓急跌/逃顶告警 8 秒极速 AI 解因（`explain_holding_move_fast`）。
  - 严格输出 4 档（🔴硬黑天鹅 / 🟡警惕偏空 / ⚪无重大消息 / 🔥硬催化），**绝不删票**，仅挂牌于主页卡片、详情页与 09:25/15:20 微信战报，防黑天鹅且不漏大肉。
  - 前端同时支持「🤖问Gemini」/「🤖全池问Gemini」一键复制提示词给手机 Gemini 深析，以及可选本机 Key 现场直连重扫。
- `strategy_rules.json`：策略参数单一真源（SSOT）。
- `watch_dashboard.py`：选股+盯盘主引擎 → 生成 `docs/data.json` 并编译网页。
- `web_src/`：模块化前端源码（`shell.html` + `styles.css` + `app_part1~7.js`）。改完运行 `python scripts/build_web_from_src.py --write-template` 拼装到 `dashboard_template.html`，`docs/index.html` 是编译产物。
- `build_history_verify.py` → `docs/history_verify.json`：60 日历史验真（同时回填最新交易日备战票到 `docs/data.json`）。
- `core_v98.py` 指标库；`hold_monitor.py` 持仓守护；`market_data_vault.py` 6 年行情库（同步 Release + 云盘）。
- `audit_ssot.py`：89 项门禁；`.github/scripts/mobile_qa_robot.py`：手机端自动验收。
- **V56.8 四大史诗级实盘根源修复（2026-12-28 盘中热修）**：
  1. **全A股实时广度直连 & 彻底废除池内抽样伪造 13% 红盘率**：新增 `refreshLiveMarketBreadthV568()` 盘中每 30 秒通过东财全A股指数 (`1.000001+0.399001` 约 5000 家涨跌统计 + 主板涨跌停 + 板块梯队) 实时更新广度，物理删除 `getLive0925OpenBreadthV536()` 里用池内低吸股抽样伪造 13% 导致双控A误停火全拦周一好票的灾难 Bug；新增 `evalLivePoolDefenseV568()` 与 `buildLive0925VerifyBadgeV568()` 统一驱动 `evalUnifiedBuyVerdictV51`、`classifyUnifiedTierV52` 与卡片渲染，彻底消除周五静态 `is_gray` 锁死周一可买好票及周一盘中仍傻显示「⏳待次日09:25验真」的问题（同时修复 `dBreak===0` 零套牢被误拒 Bug）。
  2. **盘中猎手 & AI 盯盘诊股台全面复活**：`runHunterPulse6s` / `fetchHunterCandidateSeedsV49` 统一升级 `fetchEastmoneyJsonWithJsonpV51` 防移动端 CORS 失败；`evalV496VerifiedHunters` / `scanHunterTodayRetroV49` / `runHunterDeepAudit15s` 全面改读全A股实时广度与板块涨停梯队，并在东财4档资金流超时未返回时不再误杀腾讯L1达标好票；开屏 4.5s 自动补扫猎手；`AI 盯盘诊股台` 修复切页残留 class，无自选/持仓时支持一键导入今日策略池标的。
  3. **全站总池 (ALL) 净池防串货**：`filterCodesByActiveCabinV49` 物理禁止把历史旧自选 (`starSet`) 与旧诊股 (`diagMap`) 混入全站总池（保留在各自专属标签页）；`hydrateShadowArenaV511` 改为整表替换 `auctionDualMap`，杜绝隔日旧票累积。
  4. **已平仓幽灵持仓与误提醒双端清零**：前端 `enforceLedgerFreshStartEpochV566` + `isHoldingActiveV500` 自动清退启新日(`2026-12-27`)前本地 `localStorage` 残留僵尸持仓并交叉核对 `ledgerList` 已平仓记录；后端 `hold_monitor.py` 同步校验 `holdings_journal.json["reset_at"]` 并自动清理 `hold_alert_state.json` 已平仓僵尸键，彻底根治已卖股票继续弹微信/语音提醒。
- **实盘作战账本启新基准（V56.6）**：2026-12-27 已按用户指令物理清空此前所有旧交割历史，`trade_ledger.json` 与 `holdings_journal.json` 自 2026-12-27 起作为全新实盘账本重新记录，前端同步硬拦截 2026-12-27 之前的旧缓存记录防复活。
- **个人资产文件禁止 AI 改动**（除用户明确指令外）：`holdings.json`、`holdings_journal.json`、`trade_ledger.json`、`paper_trade_ledger.json`、`stock_pool.json`、`app_custom_icon.json`、`user_control_panel.json`。

## 7. 任何 AI 修改代码的铁律
1. 改策略参数前必须先做 **6 年 IS/OOS 双段验证**，OOS 胜率/均盈/PF 不能变差，否则不改。
2. 每次改动必须**同步所有版本号**（顶栏、防守横幅、标题、导出文字、`audit_ssot.py` 允许列表），并更新本文件顶部版本。版本号避开以 4 结尾。
3. 推送前必须 `python audit_ssot.py` 通过（89/89）。
4. 推送后等 GitHub Actions 跑完，核对线上 `docs/data.json` 与页面，确认没有被 `--watch` 覆盖。
5. 不确定用户意图时先问，不要乱改。
