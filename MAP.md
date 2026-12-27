> ⚠️ **最新版本 V55.6 的唯一真相说明书请看 [AGENTS.md](./AGENTS.md)**。本文件以下内容停留在 V51.2，仅作历史参考；仓库已迁移为 `zgdlg123-hub/qt-8m4k9x`，旧库 D-WatchList 已作废。

# D-WatchList V51.2 × V3.1 提纯版全栈工程定位地图 (MAP.md)
> 架构版本：`V51.2_UNIFIED_COMBAT_SSOT` × `V3.1 提纯新规` × `四页合一超级驾驶舱` ｜ 纯三线（P1纯首板回踩&高开接力 / P2跳空强势&尾盘MA10缩量 / P3起势）＋ 独立全主板猎手 ｜ 6年全维度本地量化数据库 V3.1 ｜ 纯 PushPlus 微信推送（001选股群 + 个人告警）

## 一、核心策略与单一真源（SSOT）
- **配置真源**：`strategy_rules.json`（策略与风控全栈单一真源，前后端内置兜底与 `audit_ssot.py` 字节级对齐）、`radar_rules_v1.json`（主力资金雷达与独立猎手规则）、`doctor_rules_v1.json`（300日筹码深诊规则）。
- **M1+ 科学情绪总闸 (`macro_gate_v48`)**：废除大盘破 20 日线与涨家 `<35%` 普通冰点一刀切红锁；仅拦截「连续 3 日高潮接棒」与「全市场跌停 `>=30` 家极端股灾」，弱市分歧照常水下低吸。
- **V51.2 统一作战 SSOT (`v51_unified_combat_ssot`)**：
  - **低中位分级**：低位 `g60 <= 15%`、中位 `15% < g60 <= 35%`、轻套 `ov05 <= 15%`，P3 起势高位 `g60 > 35%` 硬拦截。
  - **P1 高开合法接力窗**：暖市/强市（涨停 `>=45` 且跌停 `<=15`）下，周一~四 `09:35~10:15` 开放 `+1.0%~+5.5%` 高开确认接力（放量确认 `1.015x`、追高封顶 `+6.2%`）。
  - **放量破均出货锁**：`09:32` 起，量比 `>=1.8` + 破均价线（`<=0.996`）+ 外盘比 `<50%` 触发防出货锁。
  - **买点时钟锁与尾盘窗**：早盘黄金窗 `09:25~09:45`，P1 `10:15` 关窗，P2/P3 `10:30` 关窗；P2 新增 `14:45~14:56` 缩量（`<=0.95`）守 MA10 尾盘窗（`-4.0%~0%`）。
  - **SW3/SW2 V52.3 稳健派统一退出**：`+4.0%` 卖半抬 `+0.3%` 保本，`+7.0%` 机械全清，低开 `<-3%` 破开盘 `-0.5%` 提前砍，盘中 ATR 自适应核损（`1.8×ATR`，限 `-5.0%~-8.5%`），`14:55` 收破 ATR 自适应收砍（`0.9×ATR`，限 `-2.5%~-4.5%`）。
- **V3.1 提纯新规 (`v31_purification_ssot`)**：默认 **3 仓 33%/席**；P2/P1 低吸强主线前 `25%`、P2 退潮炸板率 `<=40%`；P3 剔弱板块（排名 `>75%`）与近 `30` 日解禁股；严禁打板追高与高频大阴主仓。
- **V52.5 分级主攻×防守灰显 (`v525_s_tier_defense_ssot`)**：6年全主板③号冠军配方（不限股价，纯减法6年+79.3%/最大回撤21.1%）；追强线=行业涨停≥4+大盘上涨≥40%+1/4月避亏损，水下暗吸=大盘低开错杀+大盘上涨≥40%+真阳线+1/4月避亏损；**两把尺子解耦**（保留个股原分不封顶，但皇冠/优先可买区仅限 🔥S级主攻，非S级自动灰显沉底且防守日0皇冠），全链路对齐网页顶部气象条、09:26秒报、15:20分轨复盘与前瞻模拟盘。

## 二、核心代码与四页合一超级驾驶舱
- `core_v98.py`：选股指标、筹码结构、3.8% 统一因果压力位、四重纯首板与 2 连板隔离、V51.2/V3.1 参数读取核心库。
- `watch_dashboard.py`：三线选股与盯盘主引擎，生成 `docs/data.json`、`docs/daily_anchor_lite.json`（3,100+ 主板轻锚点）并编译 `dashboard_template.html` → `docs/index.html`。
- `dashboard_template.html` → `docs/index.html`：**四页合一超级驾驶舱**（集主驾驶舱、FlowRadar 主力资金雷达、StockDoctor 300日筹码深诊、三合一实盘账本与7套主题于一体；`docs/radar.html`、`docs/doctor.html`、`docs/forward.html` 仅保留 0 秒无缝跳转兼容壳）。
- `laowang_engine.py` + `laowang_history.json`：分阶段明暗盘洗盘豁免与资金校准引擎。
- `forward_tracker.py`：实盘持仓永久台账（`holdings_journal.json`）与每日精品 5 日滚动追踪池（`docs/forward_payload.json`）。
- `hold_monitor.py`：云端锁屏微信守护（PushPlus 唯一推送通道）：盘中双责守护（① 在持 SW3/SW2 + 破均出逃 + 定增解禁黑天鹅；② 全主板非 ST 独立猎手 4 道硬闸兜底）。
- `audit_ssot.py` + `.github/scripts/web_fuse_guard.py` + `.github/scripts/mobile_qa_robot.py`：SSOT 回归打假门禁、网页编译熔断守卫、Playwright 三视口（390×844 / 372×844 / 884×960）真机验收。

## 三、6年全维度本地量化数据库 V3.1 与量化实验室（全面停用 Colab）
- `market_data_vault.py` + `.github/workflows/market_vault_sync.yml`：6年全主板 K 线、财务基本面、5分钟 K 线、涨停质量/天梯、行业主线、解禁减持/可转债排雷、信号滑点日志；发布至 GitHub Release `market-data-6y-vault` 并与 Google 云盘 `06_6年真实行情数据库` 双认证原子同步。
- `quick_lab_6y.py` + `.github/workflows/quick_lab_6y.yml`：GitHub 全自动 6 年量化实验室（直读本地 Parquet 库，自动输出 TXT 战报与高清 4 联图 `docs/quick_lab_6y_chart.png` 并直推微信）。
- `scripts/flow_db_manager.py` + `.github/workflows/flow_db_daily.yml`：免费多源资金数据库（新浪/东财/两融/龙虎榜）每日 15:35 增量入库。
- `.github/scripts/record_5src_blackbox.py` + `.github/workflows/record_5src_blackbox.yml`：盘中 5 源资金黑匣子录制器。

## 四、全自动无人值守流水线与受保护资产
- `.github/workflows/system.yml`：盘前/盘中/盘后定时选股与网页保鲜、SSOT 门禁与熔断发布。
- `.github/workflows/auto_brief_and_review.yml`：09:26 竞价秒报（`.github/scripts/auction_brief_0926.py`）与 15:20 自动盘后复盘账本（`.github/scripts/daily_review_1520.py`）。
- `.github/workflows/hold_monitor.yml`：交易日盘中高频微信守护（PushPlus）。
- `.github/workflows/mobile_qa_guard.yml`：Playwright 手机模拟自动验收。
- `.github/workflows/notify_wechat.yml` + `.github/scripts/notify_wechat.py`：PushPlus 微信告警中心（静默常规成功回执，仅推工作流报错、APK 编译直链、手动量化回测战报）。
- `.github/workflows/build_apk.yml` + `android_app/build_android_project.py`：云端自动编译安卓双核驾驶舱 APK。
- **个人受保护资产（严禁覆盖清空）**：`holdings.json`、`stock_pool.json`、`trade_ledger.json`、`holdings_journal.json`、`user_control_panel.json`、`app_custom_icon.json`。
