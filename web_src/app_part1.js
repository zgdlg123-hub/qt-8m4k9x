
/* ==================== qt-8m4k9x V55.6 四页合一超级主驾驶舱 · 核心引擎 Part 1 ==================== */
const _RAW_INJECTED_REPO = "__REPO_FULL_NAME__";
const REPO = (() => {
  try {
    const h = String((typeof window !== "undefined" && window.location && window.location.hostname) || "");
    const p = String((typeof window !== "undefined" && window.location && window.location.pathname) || "").split("/").filter(Boolean);
    if (h.endsWith(".github.io") && p.length >= 1) {
      const owner = h.replace(/\.github\.io$/i, "");
      if (owner && p[0]) return `${owner}/${p[0]}`;
    }
  } catch (_) {}
  return (_RAW_INJECTED_REPO && !_RAW_INJECTED_REPO.includes("__") && !/\/D-WatchList$/i.test(_RAW_INJECTED_REPO))
    ? _RAW_INJECTED_REPO
    : "zgdlg123-hub/qt-8m4k9x";
})();
const INITIAL_DATA = __INITIAL_DATA_JSON__;
const EMBEDDED_TPL_VER_SHORT = "V58.40";
const DWL_RELEASE_BUNDLE_V1 = "V49.0_FOUR_IN_ONE_SUPER_COCKPIT";

let UPGRADE_BUSY = false;
const UPGRADE_PROTECTED_FILES = new Set([
  "stock_pool.json", "holdings.json", "trade_ledger.json",
  "holdings_journal.json", "forward_5d_watch.json", "laowang_history.json",
  "app_custom_icon.json", "docs/custom_app_icon.json",
  "docs/data.json", "docs/charts.json"
]);

const DEFAULT_STRATEGY_RULES = {"version":"V51.2_UNIFIED_COMBAT_V31_PURIFIED_SSOT","updated_at":"2026-12-29 20:00:00","description":"V58.1 全仓清零纯净单一真源（CYQ_V2 250日×120对数格×VWAP重心 + 6年405万行实证贴身巨套ov05>=24%且距首压<3.5%硬拦截 + 实时五档吃墙 + 第一屏P0~P4战区 + 十大策略池全链路1:1对齐）。","macro_gate_v48":{"enabled":true,"mode":"M1_CLIMAX3_ONLY_CRASH30_WARN","require_index_ma20":false,"freeze_hard_stop":false,"retreat_hard_stop":false,"climax3_hard_stop":true,"climax_up_ratio_min":58.0,"climax_zt_cnt_min":60,"crash_dt_hard_stop":false,"crash_dt_warn_min":30,"crash_dt_red_min":999,"ice_break_boost":true},"pools":{"S1A":{"name":"四核精锐·狙击主战","role":"main_sniper","enabled":true,"pool_types":["LOW_QI","DI_TO_QI","TU_DEEP","TU_6L","PRIME_QI"],"buy_floor_pct":-3.5,"limit_buy_pct":0.0,"direct_buy_hi_pct":1.0,"chase_ban_pct":1.5,"stop_pct":-3.0,"t1_close_stop_pct":-3.0,"nuke_stop_pct":-6.5,"be_arm_pct":4.0,"be_px_pct":0.3,"auc_tp_pct":2.0,"quick_tp_pct":4.0,"split_half_pct":4.0,"dragon_day_pct":5.0,"trail_dd_pct":-3.0,"tp_cap_pct":5.5,"max_hold_days":3,"dragon_max_days":12,"has_t1_buf":true,"avoid_weekday":"FRI","vr5_sweet_min":0.9,"vr5_sweet_max":3.0,"pos_pct_default":40,"max_upper_shd":0.35},"S1B":{"name":"正交高频启·四核2级","role":"main_freq","enabled":true,"pool_types":["ORTHO_QI"],"buy_floor_pct":-3.5,"limit_buy_pct":-1.2,"direct_buy_hi_pct":-0.8,"chase_ban_pct":1.5,"rel_sh_min_pct":-2.0,"min_turn_pct":2.0,"stop_pct":-3.0,"t1_close_stop_pct":-3.0,"nuke_stop_pct":-6.5,"be_arm_pct":4.0,"be_px_pct":0.3,"auc_tp_pct":2.0,"quick_tp_pct":4.0,"split_half_pct":4.0,"dragon_day_pct":5.0,"trail_dd_pct":-3.0,"tp_cap_pct":5.5,"max_hold_days":3,"dragon_max_days":10,"has_t1_buf":true,"avoid_weekday":"FRI","pos_pct_default":25},"S2":{"name":"首板纯锁·兼容持仓轨","role":"sniper_bonus_room_only","enabled":true,"buy_floor_pct":-3.5,"limit_buy_pct":-2.5,"direct_buy_hi_pct":-2.5,"chase_ban_pct":0.5,"stop_pct":-3.0,"t1_close_stop_pct":-3.0,"nuke_stop_pct":-6.5,"be_arm_pct":4.0,"be_px_pct":0.3,"auc_tp_pct":2.0,"quick_tp_pct":4.0,"split_half_pct":4.0,"dragon_day_pct":4.5,"trail_dd_pct":-3.0,"tp_cap_pct":6.0,"max_hold_days":3,"dragon_max_days":10,"has_t1_buf":true,"avoid_weekday":"MON","pos_pct_default":20,"quota_top_n":4,"hide_from_home_featured":false,"rel_sh_max_pct":0.5}},"sentiment_gate":{"breadth_green_min":40.0,"breadth_yellow_min":35.0,"breadth_freeze_max":0.0,"zt_prem_yellow_min":-1.0,"dt_cnt_yellow_min":12,"dt_cnt_red_min":999,"sec_big5_hot_min":4,"sec_zt_hot_min":4},"risk_modes":{"conservative":{"max_pos":3,"weights":{"SS":35,"S":33,"A":33,"B":25}},"balanced_pair":{"max_pos":3,"weights":{"SS":35,"S":33,"A":33,"B":25}},"aggressive":{"max_pos":2,"weights":{"SS":50,"S":25,"A":40,"B":25}}},"filters":{"near_res_max_pct":4.0,"min_avg_amt20_wan":3000.0,"loss_score_cap":null,"fatal_risk_score_cap":55,"s1_win_cap_pct":78.0,"s23_ov05_max_pct":25.0,"bull_ov05_max_pct":8.0,"bull_pos250_max_pct":45.0,"bull_mv_max_yi":80.0,"loss_policy":"warn_only","dip_real_space_min_pct":6.0},"vwap_guard":{"enabled":true,"start_hm":"10:30","drop_pct":0.8,"loss_only":true,"exempt_zt":true},"lw_noise_filter":{"mode":"extreme_veto_only","require_lw_before_buy":false,"extreme_outflow_pct":-6.0,"extreme_ap_outflow_pct":-5.5,"extreme_trap_mp_pct":5.0,"extreme_trap_ap_pct":-4.5,"extreme_trap_div_pct":-9.0,"soft_wash_no_penalty":true,"strict_ap_negative_veto":false,"t0_strict_ap_negative_veto":false,"dip_wash_exempt_enabled":true,"dip_wash_max_ap_outflow_pct":-4.5,"dip_wash_max_tot_outflow_pct":-5.5,"dip_wash_max_tot_outflow_wan":-1800.0,"dip_wash_trap_mp_pct":4.0,"dip_wash_trap_ap_pct":-3.5,"dip_wash_trap_div_pct":-7.5},"em_flow_veto":{"enabled":true,"dump_pct":-5.0,"huge_dump_wan":-2000.0,"huge_dump_pct":-4.0,"dual_neg_ban_crown":true,"crown_ban_unrescued_outflow":true,"dark_rescue_enabled":true,"dark_rescue_max_em_outflow_pct":-4.0,"dark_rescue_min_ap_pct":8.0,"dark_rescue_min_tot_pct":10.0,"dark_rescue_require_5d_pos":true,"dark_rescue_require_vwap_hold":true,"overheat_pct":15.0,"overheat_turn_pct":15.0,"dip_crown_protect_enabled":true,"dip_crown_max_chg_pct":0.5,"dip_crown_max_em_outflow_pct":-3.8,"dip_crown_require_5d_pos":true},"gap_sanctuary":{"enabled":true,"name":"跳空不补·五金圣杯","min_gap_pct":1.0,"hold_prev_high_tol_pct":0.0,"ov05_max_pct":18.0,"res_dist_min_pct":4.0,"pos250_max_pct":50.0,"winner_max_pct":70.0,"turn_min_pct":2.0,"turn_max_pct":8.0,"vr5_min":1.05,"vr5_max":2.1,"open_min_pct":-3.5,"open_max_pct":0.0,"close_stop_pct":-3.0,"hard_nuke_pct":-6.5,"auc_sell_pct":2.0,"tp_pct":4.0,"max_hold_days":3,"pos_pct_default":33,"pos_pct_2slot":50},"four_lines":{"enabled":true,"slots_default":3,"slots_focused":3,"ranking_mode":"R0_V480_TOP3_GOLDEN_MONOTONIC_100","ranking_note":"V48.0 分排合一唯一0~100战力总分：纯三线6年354组盲测总冠军参数(+492.9%/6年全红)，零K共振死锁，列表排最前=分最高=前3名锁定👑黄金1~3仓","exits":{"E4_30_50_2D":{"name":"E4收盘止损快刀(+5%冠军)","auc_sell_pct":2.5,"tp_pct":5.0,"hard_nuke_pct":-6.5,"close_stop_pct":-3.0,"max_hold_days":2,"zt_extend":true,"rule_cn":"次日竞价>=+2.5%跑 / 盘中+5.0%止盈 / 盘中只防-6.5%核 / 14:55收盘破-3.0%砍 / 满2日清(涨停顺延)"},"E3_45_45_2D":{"name":"E3防假摔宽损快刀","auc_sell_pct":2.0,"tp_pct":4.5,"hard_nuke_pct":-4.5,"close_stop_pct":null,"max_hold_days":2,"zt_extend":true,"rule_cn":"次日竞价>=+2.0%跑 / 盘中+4.5%止盈 / 盘中-4.5%宽损 / 满2日清(涨停顺延)"},"SW5_MA5_H35":{"name":"SW5卖半骑龙小波段(140万K实测冠军)","auc_sell_pct":7.0,"tp_pct":12.0,"split_half_pct":4.0,"trail_ma5":true,"hard_nuke_pct":-6.5,"close_stop_pct":-3.0,"max_hold_days":5,"zt_extend":true,"rule_cn":"冲+4.0%卖半抬保本 / 余半顺5日线拿5~10日小波段 / ATR自适应核损(-5%~-8.5%) / 14:55收破ATR收砍(-2.5%~-4.5%)(涨停顺延)","atr_adaptive_stop":true,"atr_nuke_mult":1.8,"atr_nuke_min_pct":5.0,"atr_nuke_max_pct":8.5,"atr_close_mult":0.9,"atr_close_min_pct":2.5,"atr_close_max_pct":4.5},"SW3_MA5_H35":{"name":"SW3三日快卖半保本(高胜零堵槽)","mech_full_tp_pct":7.0,"early_low_open_pct":-3.0,"early_break_open_pct":-0.5,"auc_sell_pct":7.0,"tp_pct":10.0,"split_half_pct":4.0,"trail_ma5":true,"hard_nuke_pct":-6.5,"close_stop_pct":-3.0,"max_hold_days":3,"zt_extend":true,"rule_cn":"冲+4.0%卖半抬保本(+0.3%) / 冲+7.0%机械挂单全清(涨停锁仓) / 低开<-3.0%且破开盘价-0.5%提前砍 / 余半最多拿3日(破5日线清) / ATR自适应核损(-5%~-8.5%) / 14:55收破ATR收砍(-2.5%~-4.5%)","atr_adaptive_stop":true,"atr_nuke_mult":1.8,"atr_nuke_min_pct":5.0,"atr_nuke_max_pct":8.5,"atr_close_mult":0.9,"atr_close_min_pct":2.5,"atr_close_max_pct":4.5},"SW2_MA5_H35":{"name":"SW2两日快卖半保本(T+2洗盘替补专仓)","mech_full_tp_pct":7.0,"early_low_open_pct":-3.0,"early_break_open_pct":-0.5,"auc_sell_pct":7.0,"tp_pct":10.0,"split_half_pct":4.0,"trail_ma5":true,"hard_nuke_pct":-6.5,"close_stop_pct":-3.0,"max_hold_days":2,"zt_extend":true,"rule_cn":"T+2替补专仓：冲+4.0%卖半抬保本(+0.3%) / 余半留半不封顶(常规回撤4.5%/反核&水下回撤6.5%移动止盈) / 低开<-3.0%破开盘价-0.5%提前砍 / 余半顺5日线最多拿2日 / ATR自适应核损(-5%~-8.5%) / 14:55收破ATR收砍(-2.5%~-4.5%)","atr_adaptive_stop":true,"atr_nuke_mult":1.8,"atr_nuke_min_pct":5.0,"atr_nuke_max_pct":8.5,"atr_close_mult":0.9,"atr_close_min_pct":2.5,"atr_close_max_pct":4.5},"FAST_T1":{"name":"FAST_T1次日快刀(低位大阴反包/高开接力专属)","auc_sell_pct":2.0,"tp_pct":4.0,"mech_full_tp_pct":4.0,"split_half_pct":2.0,"trail_ma5":false,"hard_nuke_pct":-6.5,"close_stop_pct":-3.0,"max_hold_days":1,"zt_extend":true,"rule_cn":"次日竞价>=+2.0%直接止盈 / 盘中冲+4.0%机械全清 / 次日收盘未封涨停清仓 / 盘中防-6.5%核 / 14:55破-3.0%砍(封涨停顺延)"}},"lines":{"P1_ZT_LOW":{"priority":3,"role":"main","role_cn":"主力3线·首板回踩","badge":"P1 首板回踩","name":"首板低开四金","buy_lo_pct":-2.5,"buy_hi_pct":-1.0,"weekdays":[1,2,3,4],"weekday_cn":"周一~周四主战(周五让槽P2)","need_k":0,"exit_code":"SW3_MA5_H35","win_cn":"V52轻盘冠军：纯首板+水下吃肉>=6%(收盘距压>=4%)+动态市值<=80亿+近套<=22%+60日涨<=25%+换手3~10%（注：P1暖市高开接力严格不设市值上限）","t0_cn":"纯首板(board_cnt=1且昨涨<9.5%且近3日仅1板·零二板混入) + 水下低吸真实距压>=6.0%(收盘距压>=4.0%) + 60日涨<=25% + 近套<=22% + 换手3~10% + 20日均额>=5000万","buy_cn":"周一~周四 09:25浅绿 -2.5%~-1.0% 🟢主战直买(10:15硬关窗)；微绿>-1%~0%仅10:15前🟡浅回踩可选，红开>+0.5%跳水禁接","win_pct":72.5,"elite_win_pct":74.4,"dd_pct":-7.2,"dd_cn":"水下真实吃肉空间>=6.0%(2:1盈亏比) + 松绑60日新高首板主升 · ⚡SW3三日卖半保本","play_style":"⚡3日卖半","play_cls":"ps-fast","screener":{"min_price":2.5,"min_avg_amt20_wan":5000.0,"min_amt_wan":4000.0,"gain60_max":25.0,"ov05_max":22.0,"turn_min":3.0,"turn_max":10.0,"quota_top_n":12,"min_zt90":0,"ban_new_high60":false,"near_res_min_pct":4.0,"dip_real_space_min_pct":6.0,"allow_scr_breakout_zt0":true,"breakout_scr_max":22.0,"strict_pure_first_board":true,"ban_prev_pct_ge":9.5,"max_zt_cnt3":1,"float_mv_max_yi":80.0},"sweet_lo_pct":-2.5,"sweet_hi_pct":-1.0,"near_res_veto_pct":4.0,"dip_real_space_min_pct":6.0},"P2_GAP_K3":{"priority":1,"role":"main","role_cn":"主力1线·跳空强势","badge":"P2 跳空强势","name":"跳空不补圣杯","buy_lo_pct":-3.5,"buy_hi_pct":0.0,"sweet_lo_pct":-3.0,"sweet_hi_pct":-0.5,"weekdays":[2,3,4,5],"weekday_cn":"周二~周五(避周一)","need_k":0,"elite_weekdays":[4,5],"elite_turn_max":6.0,"exit_code":"SW3_MA5_H35","win_cn":"V52轻盘真空版：零K锁+20日均额>=8000万+动态市值<=80亿+换手2~10%+总套牢ov60<=40%+近套<=18%","t0_cn":"跳空>=1.0%严不补昨高 + 强收盘>=0.60(前40%) + 水下真实距压>=6.0%(收盘距压>=4.0%) + 剔当日[攻]/[突]透支 + 年线<=50% + 获利<=70% + 近套<=18% + 20日均额>=8000万","buy_cn":"周二~周五 09:25绿开 -3.5%~0.0% 🟢主战直买(单票达标直买·零K共振死锁)；平开0~+0.5%仅10:30前🟡浅回踩可选，高开>+0.5%跳水禁接","win_pct":78.0,"elite_win_pct":82.1,"dd_pct":-8.0,"dd_cn":"高流动8000万提纯 + 周四五极品实胜82.1% · ⚡SW3三日卖半保本","play_style":"⚡3日卖半","play_cls":"ps-swing","elite_only_main":true,"screener":{"min_price":2.5,"min_avg_amt20_wan":8000.0,"min_amt_wan":6000.0,"gap_min_pct":1.0,"pos250_max":50.0,"winner_max":70.0,"ov05_max":18.0,"turn_min":2.0,"turn_max":10.0,"quota_top_n":12,"near_res_min_pct":4.0,"ban_gong_tu_today":true,"close_pos_min":0.6,"dip_real_space_min_pct":6.0,"float_mv_max_yi":80.0,"ov60_max_pct":40.0},"di5_elite_weekdays":[3,4,5],"near_res_veto_pct":4.0,"dip_real_space_min_pct":6.0},"P4_QUAD_K3":{"priority":2,"role":"main","role_cn":"主力2线·P3起势","badge":"P3 起势","name":"P3纯血起势","buy_lo_pct":-3.5,"buy_hi_pct":-1.0,"weekdays":[1,2,3,4,5],"weekday_cn":"全周全天候主战(仅高潮第3天/30跌停停手)","need_k":0,"exit_code":"SW3_MA5_H35","win_cn":"V52轻盘真空版：SCR>=14+20日均额>=6000万+动态市值<=80亿+换手2.5~9.0%+总套牢ov60<=40%+轻盘≤60亿&轻总压ov60≤35%加分排序","t0_cn":"阳线站均价(3.6~8.8%)+强收盘>=0.55+换手2.5~9.0%+20日均额>=6000万+动态市值<=80亿+ov60<=40%+净流>=0+水下吃肉>=6%(距压>=4%)+3~4灯+SCR>=14+量1.05~2.0x（叠近套<=12%标💎P3轻套四核）","buy_cn":"全周 09:25深浅绿 -3.5%~-1.0% 🟢主战直买(单票达标直买·零冰点/K锁)；微绿/平开≤+0.5%仅10:30前🟡浅回踩可选，高开>+0.5%跳水禁接","win_pct":77.2,"elite_win_pct":78.7,"dd_pct":-6.0,"dd_cn":"SCR>=14去死水真护城河 + 8000万高流动提纯 + 💎轻套四核 · ⚡SW3三日卖半","play_style":"⚡3日卖半","play_cls":"ps-swing","screener":{"min_price":2.5,"min_avg_amt20_wan":6000.0,"min_amt_wan":6000.0,"pos250_max":60.0,"gain60_max":35.0,"pct_min":3.6,"pct_max":8.8,"scr_min":14.0,"lights_min":3,"lights_max":4,"vr5_min":1.05,"vr5_max":2.0,"turn_min":2.5,"turn_max":9.0,"quota_top_n":12,"near_res_min_pct":4.0,"ban_gong_today":false,"require_pos_net_flow":true,"dip_real_space_min_pct":6.0,"amp20_min":0.0,"elite_ov05_max":12.0,"close_pos_min":0.55,"float_mv_max_yi":80.0,"ov60_max_pct":40.0},"sweet_lo_pct":-3.5,"sweet_hi_pct":-1.0,"near_res_veto_pct":4.0,"require_non_freeze":false,"dip_real_space_min_pct":6.0}},"weekday_schema":"ISO_1_TO_5","near_res_veto_pct":4.0,"dual_order_plan":{"enabled":false,"mode":"SINGLE_LIMIT_030","first_leg_pct":100,"second_leg_pct":0,"dip_offset_pct":0.0,"max_slip_pct":0.3,"rule_cn":"V48.0实盘定案：默认2主仓(或黄金3仓)掐尖；09:25竞价直入带🟢主战一次性限价挂单(滑点≤+0.3%)，平开≤+0.5%早盘浅回踩🟡不满仓可选接，高开>+0.5%跳水禁接，空槽顺延T+2洗盘替补(SW2两日)"},"dip_real_space_min_pct":6.0},"indicators_bible":[{"code":"LOW_QI","badge":"❖ 四核1·低灯启","win_pct":60.3,"win_cn":"60.3%~67.1%","dd_cn":"回撤-5.0% · PF 2.81","role":"叠加极强共振标","rule":"3~4灯升灯 + 2~3图[启] + 温和量1.1~2.0x + 无近底"},{"code":"DI_TO_QI","badge":"❖ 四核1·底转启","win_pct":60.3,"win_cn":"60.3%~67.1%","dd_cn":"回撤-5.0% · PF 2.81","role":"叠加极强共振标","rule":"近5日多图[底]后接力3~4灯[启] + 温和量1.1~2.0x"},{"code":"ORTHO_QI","badge":"❖ 四核2·正交启","win_pct":65.1,"win_cn":"65.1% (5日骑龙+67%)","dd_cn":"回撤-8.8% · 6/6年正","role":"正交高频共振","rule":"独立四图≥2图共振[启] + 换手≥2% + 上套≤16%(必挂-1.2%低吸)"},{"code":"TU_DEEP","badge":"❖ 四核3·强突","win_pct":60.4,"win_cn":"60.4%","dd_cn":"回撤-5.0% · PF 2.30","role":"强突深水回踩","rule":"2~3图升灯[突] + 避开2~3.2x毒药倍量 + 剔昨3↗今6突"},{"code":"PRIME_QI","badge":"❖ 四核4·纯启","win_pct":67.1,"win_cn":"67.1%","dd_cn":"回撤-5.0% · PF 2.69","role":"纯启补位精锐","rule":"3图满血纯[启] + 3~4灯升灯 + 换手≤5% + 获利≤65%光头阳"},{"code":"F05_LOCK","badge":"🔒 首板锁","win_pct":54.2,"win_cn":"54.2%","dd_cn":"回撤-3.3% · PF 3.95","role":"P1底层首板引擎","rule":"非一字纯首板 + 换手3~10% + 10日吸筹量比≥1.25 + 60日涨≤35%"},{"code":"ORTHO_12","badge":"🧩独立四图12单字","win_pct":0.0,"win_cn":"正6字/负6字","dd_cn":"零跨图抄作业","role":"全站图表语言","rule":"正6字(底/启/吸/推/突/攻)主攻 · 负6字(压/撤/落/雷/炸/破)排雷"}],"pre_launch_pool":{"enabled":true,"name":"🔭 预启动池（差一步进启动区）","max_items":16,"near_pct_gap_max":3.5,"near_vr5_gap_max":0.45,"near_lights_gap_max":1},"intraday_auto_screen":{"enabled":true,"interval_mins":15,"start_hm":"09:35","end_hm":"15:10","keep_dropped_with_old_tag":true,"protect_prev_day_pool":true},"unified_scoring_v43":{"enabled":true,"veto_score_cap":49,"hard_red_score_cap":39,"top1_badge":"👑黄金1仓","top2_badge":"🥈黄金2仓","top3_badge":"🥉黄金3仓","line_prior_bonus":{"P2_GAP_K3":6.0,"P4_QUAD_K3":3.5,"P1_ZT_LOW":1.5},"dual_sword_bonus":2.5,"thu_fri_p2_bonus":2.0,"dark_suck_bonus":3.5,"sweet_zone_bonus":2.5,"em_inflow_bonus":2.0,"scr_dense_optimal_max":12.0,"scr_medium_max":16.5,"top_direct_pick_n":5,"p2p4_dual_bonus":3.5,"p1p2_dual_bonus":2.0,"p4_elite_ov10_bonus":2.5,"golden_slot_ov05_max":15.0,"golden_slot_max_per_industry":1},"diag_6dim_v43":{"enabled":true,"scale_max":100,"single_track_100":true,"veto_red_cap":39,"veto_defect_cap":49,"grades":{"A_min":82,"B_min":68,"C_min":50},"dims_max":{"pos":20,"chip":20,"trend":15,"vol":15,"fund":15,"risk":15}},"buy_clock_lock_v431":{"enabled":true,"golden_start_hm":"09:25","golden_end_hm":"09:45","p1_cutoff_hm":"10:15","p2_p4_cutoff_hm":"10:30","diag_dip_cutoff_hm":"10:30","dead_water_veto_score_cap":49,"settlement_modes":[{"id":"GOLD_0925","name":"👑 09:25~09:45 黄金窗实盘价","tag":"09:25实盘定调 · 零水分主视角"},{"id":"PB_1030","name":"🔔 09:46~10:30 尾段回踩轻仓价","tag":"方案B尾段轻仓 · 避红开砸绿"},{"id":"DEAD_AFTER","name":"☠️ 10:30后 过时死水对照档","tag":"反面教材 · 验证过时阴跌必亏"},{"id":"LOW_THEORY","name":"📐 今日最低价低吸(理论上限)","tag":"最低价低吸 · 理论值"}]},"v451_cloud_turbo_detail":{"gh_actions_direct_qq":true,"em_fast_timeout_sec":1.3,"em_fail_circuit_breaker":3,"reuse_series_zero_copy":true,"four_lines_three_account_ui":true},"v454_dynamic_push_engine":{"enabled":true,"push_state_transitions":false,"dip_zones":{"upper_zone_ratio":0.5,"sweet_deep_zone_ratio":0.5,"break_below_tol_pct":-0.15,"v_recover_require_vwap":true,"surge_leave_band_pct":1.2},"hold_tiered_push":{"warn_loss_pct":-2.3,"vwap_loss_hm":"10:30","split_half_pct":4.0,"high_tp_pct":7.0,"mech_full_tp_pct":7.0,"early_low_open_pct":-3.0,"early_break_open_pct":-0.5,"nuke_stop_pct":-6.5,"tail_review_hm":"14:48","deepen_loss_pierce_step_pct":0.8,"deepen_loss_pierce_floor_pct":-1.5},"post_close_tomorrow_brief":{"enabled":false,"push_after_hm":"15:20","top_n":6},"inject_eastmoney_flow":true,"same_tick_batch_merge":true},"v457_avatar_auto_apk":{"enabled":true,"schema":"DWL_CUSTOM_ICON_V457","repo_icon_json":"app_custom_icon.json","web_icon_json":"docs/custom_app_icon.json","adaptive_canvas_dp":108,"safe_zone_dp":72,"separate_status_bar_small_icon":true,"monotonic_version_code":true,"android_app_version":"2.1.0"},"v469_compromise_2slot_engine":{"enabled":true,"gate_version":"Gate-V51.2","mode":"MAIN_AUCTION_OPT_MILD_PB_T2_BACKUP","primary_slots":3,"per_slot_pos_pct":33,"backup_slots":3,"auction_green_direct_priority":1,"mild_open_pullback_opt_max_pct":0.3,"red_open_jump_hard_ban_pct":0.5,"t2_wash_backup":{"enabled":true,"strict_after_t1":true,"t1_rel_close_min_pct":-4.5,"t1_rel_close_max_pct":5.0,"t1_vol_ratio_t0_max":1.05,"t2_buy_lo_pct":-3.5,"t2_buy_hi_pct":-1.0,"allow_ma5_support_dip":true,"exit_code":"SW2_MA5_H35","max_hold_days":2},"p2p4_dual_bonus":3.5,"p1p2_gap_first_board_bonus":2.0,"p1p2_strict_band":[-2.5,-1.0],"true_bull_retired":true},"v480_clean_slate_ssot":{"enabled":true,"gate_version":"Gate-V51.2","macro_plan":"PLAN_A_M1_PLUS_CHAMPION","zero_ice_hard_stop":true,"zero_ma20_hard_stop":true,"zero_k_resonance_deadlock":true,"unified_causal_resistance":true,"retired_legacy_blocks_purged":14,"pages_dom_signature":"v476StickyDualBar"},"v490_push_and_hunter_ssot":{"enabled":true,"three_line_fixed_push_nodes":["09:26_AUCTION_BRIEF_ONLY","15:20_DAILY_REVIEW_AND_TOMORROW_BRIEF"],"intraday_three_line_zone_push_retired":true,"true_bull_multi_round_push_retired":true,"android_legacy_sys1_sys2_push_retired":true,"android_is_loss_erroneous_filter_purged":true,"intraday_background_dual_duty":["DUTY_1_HOLDING_SW3_SW2_VWAP_DARKFLOW_BLACKSWAN_WITH_LOSS_PIERCE","DUTY_2_FULL_MAINBOARD_NON_ST_RIGHT_SIDE_HUNTER_4GATE_FALLBACK"],"deepen_loss_pierce_step_pct":0.8,"expanded_dilution_swan_keywords":["定增股上市","限售股上市","大额解禁","限售解禁","龙虎榜机构净卖","折价定增"],"radar_rules_ssot":"radar_rules_v1.json"},"v51_unified_combat_ssot":{"enabled":true,"pos_tier_low_max_g60":15.0,"pos_tier_mid_max_g60":35.0,"ov05_light_max":15.0,"p1_high_open_min_pct":1.0,"p1_high_open_max_pct":5.5,"p1_confirm_mult":1.015,"p1_confirm_max_chg_pct":6.2,"p1_warm_zt_min":45,"p1_warm_dt_max":15,"p1_relay_start_hm":"09:35","p1_relay_end_hm":"10:15","p1_relay_weekdays":[1,2,3,4],"plan_b_golden_start_hm":"09:25","plan_b_golden_end_hm":"09:45","p1_cutoff_hm":"10:15","p2_p3_cutoff_hm":"10:30","p2_tail_start_hm":"14:45","p2_tail_end_hm":"14:56","p2_tail_chg_min_pct":-4.0,"p2_tail_chg_max_pct":0.0,"p2_tail_shrink_max_ratio":0.95,"p3_lights_min":3,"p3_lights_max":4,"p3_high_pos_ban_g60":35.0,"vol_dump_lock_hm":"09:32","vol_dump_vr_min":1.8,"vol_dump_vwap_ratio":0.996,"vol_dump_outer_max":50.0,"high_open_outer_min":52.0,"high_open_hsl_max":10.0,"red_open_jump_ban_pct":0.5,"empty_hard_nuke_pct":-6.5,"empty_close_stop_pct":-3.0,"default_slots":3,"per_slot_pos_pct":33},"v31_purification_ssot":{"enabled":true,"updated_at":"2026-12-20 13:18:00 CST","default_slots":3,"per_slot_pos_pct":33,"p2_main_theme_rank_max":25.0,"p2_ov05_light_max":15.0,"p3_ban_weak_sector_rank_gt":75.0,"p3_ban_unlock_days":30,"p3_max_g60_pct":35.0,"p3_scr_min":14.0,"p1_dip_main_theme_rank_max":25.0,"ban_board_chase":true,"ban_high_freq_big_yin_main":true,"ban_tail_stealth_flow_main":true,"recommended_exit_scale":"SW3_V523_ATR_H40","evidence_report":"docs/lab_v31_new_modes_6y_report.txt"},"phase2_empirical_ssot":{"enabled":true,"updated_at":"2026-12-24 14:55:00 CST","shallow_low_open_gold":{"enabled":true,"card_title":"🌊 浅水低开金矿（09:25直买）","gap_min_pct":-3.0,"gap_max_pct":-0.3,"float_mv_max_yi":25.0,"ov05_max_pct":10.0,"res_dist_min_pct":4.0,"g60_max_pct":35.0,"min_price":3.0,"min_avg_amt20_wan":5000.0,"exclude_yest_zt":true,"exclude_yest_lianban":true,"exclude_yest_bomb":true,"buy_window":"09:25 直买（可选半仓分批防盘中回撤）","exit_rule":"V55.6 统一退出（+4.0%卖半抬+0.3%保本 / 余半留半不封顶·回撤4.5%或反核水下6.5%移动止盈 / ATR自适应核损）","oos_note":"阶段一实证：低位浅水低开+小微盘+轻套+足空间，09:25直买SW3退出"},"dual_core_gray_rules":{"enabled":true,"keep_all_stocks":true,"forbid_same_sector_laggard_filter":true,"forbid_top3_linear_cutoff":true,"above_gap_min_pct":1.5,"above_gap_max_pct":5.5,"under_gap_min_pct":-7.0,"under_gap_max_pct":-3.0,"g60_gray_gt_pct":35.0,"gray_on_m1_retreat":true,"gray_on_yest_bomb":true,"gray_labels":{"m1_retreat":"[灰·弱市退潮]","high_g60":"[灰·高位g60>35%]","yest_bomb":"[灰·信号日炸板]","heavy_mv":"[灰·重盘>80亿]","res_wall":"[灰·共振强墙<1ATR]","isolated_day":"[灰·孤立日<=3只]"},"resonance_clean_min_cnt":4,"resonance_badge":"🔥 多票共振日（OOS胜率80.5%）","micro_orderbook_display_only":true,"min_amt_wan":6000.0,"turn_max":12.0,"float_mv_gray_gt_yi":80.0,"gray_on_heavy_mv":true,"gray_on_resonance_wall":true,"resonance_wall_gray_max_atr":1.0,"gray_on_isolated_day":true,"isolated_day_max_cnt":3,"v522_g6_evidence":"G6_6Y_COMBO_+335.5%_OOS_+94.8%_DD_-17.3%_CALMAR_1.61_PLATEAU_9OF9"},"p2_sector_top3_only":{"enabled":true,"top_n":3,"keep_lone_sector":true,"exclude_style_tags":["昨日涨停","昨日连板","昨日触板","昨日首板","次新股","百元股","破净股","低价股","高价股","微盘股","ST板块","融资融券","深股通","沪股通","区域","北京","上海","广东","浙江","江苏","深圳","山东","四川","福建","湖南","湖北","河南","河北","安徽","陕西","重庆","天津","新疆","东北","西部","海南","A股","未知",""]},"home_combat_cards_8":[{"key":"P1_ZT_LOW","master":"THREE_LINE","sub":"P1_ZT_LOW","title":"🔥 P1 · 刚涨停过的票"},{"key":"P2_GAP_K3","master":"THREE_LINE","sub":"P2_GAP_K3","title":"🟢 P2 · 昨天大涨今天回调买"},{"key":"P4_QUAD_K3","master":"THREE_LINE","sub":"P4_QUAD_K3","title":"🌱 P3 · 刚开始涨的票"},{"key":"H_WARM_DEEP_SUP_SUCK","master":"HUNTER","sub":"H_WARM_DEEP_SUP_SUCK","title":"👑 猎手 · 温热深水错杀(严格)"},{"key":"AUCTION_DUAL","master":"AUCTION_DUAL","sub":"NONE","title":"⚡ 09:25 竞价双核(6年冠军)"},{"key":"DARK_INFLOW","master":"DARK_INFLOW","sub":"NONE","title":"🧲 水下暗吸 · 零预警优选"},{"key":"HOLD","master":"HOLD","sub":"NONE","title":"💰 我手里的股票(最多3只)"}],"p1p2_dual_badge":"💎P1+P2双响"},"v52_light_cap_ssot":{"enabled":true,"ui_version":"V52.6","evidence_champion":"E1_INTEGRATED_6Y_+247.9%_OOS_+92.2%_DD_-14.3%_6OF6_ALL_RED_DC1_80YI_GRAY","updated_at":"2026-12-24 14:55:00 CST","p1_dip":{"float_mv_max_yi":80.0},"p1_relay":{"float_mv_max_yi":null,"note":"严禁设市值上限（>200亿容量核心最赚）"},"p2_gap":{"min_avg_amt20_wan":8000.0,"float_mv_max_yi":80.0,"turn_max":10.0,"ov60_max_pct":40.0},"p3_qi":{"min_avg_amt20_wan":6000.0,"float_mv_max_yi":80.0,"turn_max":9.0,"ov60_max_pct":40.0},"smart_sort_policy":{"remove_p3_heavy_amt20_bonus":true,"p3_removed_bonus_threshold_wan":10000.0,"light_mv_bonus_max_yi":60.0,"light_mv_bonus_score":2.5,"light_ov60_bonus_max_pct":35.0,"light_ov60_bonus_score":2.0,"slot_priority":"THREE_LINE_FIRST_THEN_AUCTION_DUAL_HIGHLIGHT"},"auction_dual":{"min_amt_wan":6000.0,"turn_max":12.0,"gray_heavy_mv_gt_yi":80.0,"gray_heavy_mv_label":"[灰·重盘>80亿]","keep_all_no_delete":true},"hunter_warm_deep":{"min_avg_amt20_wan":5000.0,"float_mv_max_yi":80.0,"elite_light_mv_max_yi":60.0},"shallow_gold":{"float_mv_max_yi":25.0},"dark_inflow":{"float_mv_max_yi":40.0},"shadow_burst":{"min_amt_wan":6000.0,"float_mv_max_yi":80.0},"forbidden_negative_filters":["winner_min","sup60_min"]},"v521_vacuum_reswall_ssot":{"enabled":true,"vacuum_dist_min_pct":12.0,"resonance_wall_max_atr":1.0,"resonance_wall_r0_penalty":15.0,"zero_deletion_policy":true,"description":"V52.1 6年双盲终审微手术：M2a真真空(>=12%)优先置顶进前3仓 + M1d多源共振强墙(<1.0ATR)软沉底(r0-15·零删票)，现役B0门禁100%不动。"},"v523_atr_exit_ssot":{"enabled":true,"profile":"V52.3_STEADY_S2_X1_H40","atr_period":14,"nuke_atr_mult":1.8,"nuke_min_pct":5.0,"nuke_max_pct":8.5,"fallback_nuke_pct":-6.5,"close_atr_mult":0.9,"close_min_pct":2.5,"close_max_pct":4.5,"fallback_close_pct":-3.0,"split_half_pct":4.0,"be_px_pct":0.3,"mech_full_tp_pct":7.0,"x2_vol_forgive_enabled":false,"evidence_6y_oos":"6年合体+292.65%(OOS+87.22%/MaxDD-11.12%/Calmar2.30/6/6正年), 纯三线+236.03%(MaxDD-10.18%/Calmar2.20)"},"v525_s_tier_defense_ssot":{"enabled":true,"mode":"A_TIER_BADGE_AND_GRAY_DEFENSE","zero_deletion_policy":true,"up_s_tier":{"min_sector_zt_cnt":4,"min_market_up_ratio":40.0,"ban_loss_months":[1,4]},"under_s_tier":{"require_sh_low_open":true,"sh_open_max_pct":0.0,"min_market_up_ratio":40.0,"require_true_yang":true,"ban_loss_months":[1,4]},"price_band_hard_filter_enabled":false,"s_badge":"👑S级主攻","defense_badge":"⚪防守观望","evidence_6y_oos":"V52.5四层漏斗6年终审③号冠军：水上OOS 81.30%/PF4.53(6/6全胜)，水下OOS 84.83%/PF5.73(211笔)，全账户纯减法6年+79.3%/最大回撤21.1%/卡玛0.48(对比原版-84.1%/回撤88.5%)","preserve_raw_score_no_cap":true,"crown_s_tier_only":true,"aux_pools_defense_gate_enabled":true,"top_weather_banner_enabled":true,"review_split_tracking_enabled":true,"aux_pass_badge":"💧浅水达标"},"v526_cyq_dual_ruler_ssot":{"enabled":true,"version":"V52.6","note":"V52.6 上下双尺筹码与承接体系单一真源：前后端 CYQ_V2 算法 1:1 对齐，严禁跳过0~5%黄区","cyq_v2":{"lookback_days":250,"n_bins":120,"use_log_grid":true,"use_real_vwap":true,"active_band_lo_pct":-8.0,"active_band_hi_pct":15.0,"active_decay_mult":1.35,"deep_trap_pct":20.0,"deep_decay_mult":0.55,"turn_clip_min":0.002,"turn_clip_max":0.65},"upper_ruler":{"r1_scan_lo_pct":0.5,"r1_scan_hi_pct":35.0,"peak_w3_min_pct":4.0,"cum_ov_min_pct":15.0,"cluster_pct":1.5,"d_break_w_ov05":0.55,"d_break_w_ov510":0.35,"k_base_sup10_min_pct":10.0,"k_base_no_sup":1.2,"k_base_with_sup":1.0,"ma5_turn_floor":0.25},"lower_ruler":{"s1_lo_pct":-8.0,"s1_hi_pct":-0.5,"s1_peak_w3_min_pct":4.0,"hold_ret5_drop_warn_pct":55.0}},"plan_a_resonance_ssot":{"enabled":true,"name":"方案A · 稳健翻倍共振双核 (7年489万K实证 +139.3% / MaxDD -18.1%)","slots":2,"per_slot_pct":50,"resonance_min_cnt":2,"p2_ov05_max":12.0,"p2_g60_max":25.0,"p2_g5_max":20.0,"p2_bias20_max":20.0,"p2_fmv_max_yi":80.0,"p3_ov05_max":12.0,"p3_g60_max":15.0,"p3_g5_max":15.0,"p3_bias20_max":15.0,"p3_fmv_max_yi":25.0},"v53_kw_resonance_ssot":{"enabled":true,"version":"V53.0","name":"🔑 关键词共振(超短) · 马前炮[底→吸] + 新正交六灯 + 复活图4板块雷达","purified_pos_words":["底","伏","吸","启","底→启"],"purified_neg_words":["炸","破"],"banned_buy_words":["攻"],"ortho_lights_names":["位","势","量","筹","承","风"],"resonance_min_cnt":2,"slots_resonance":2,"per_slot_pct":50,"tracks":{"PRE_DI_TO_XI_SHALLOW":{"label":"🎯 马前炮·底→吸潜伏","buy_lo_pct":-3.5,"buy_hi_pct":-0.3,"mv_max_yi":30.0,"ov05_max":10.0,"space_min_pct":4.0,"sec_zt_min":4,"breadth_min_sec":40.0,"breadth_min_broad":55.0,"exit_code":"SW2","split_half_pct":3.5,"be_px_pct":0.3,"tp_full_pct":7.0,"hard_nuke_pct":-5.0,"close_stop_pct":-3.0,"max_days":2,"bench_txt":"6年+162.0%/2947笔胜率66~72%/均持1.8天(2026熊市主线版+6.4%)"},"DI_TO_QI_SHALLOW":{"label":"🔥 [底→启]浅水超短","buy_lo_pct":-3.5,"buy_hi_pct":-0.3,"mv_max_yi":30.0,"ov05_max":10.0,"space_min_pct":4.0,"lights_min_broad":4,"sec_zt_min":4,"breadth_min_sec":40.0,"breadth_min_broad":55.0,"exit_code":"SW3B","split_half_pct":3.0,"be_px_pct":0.2,"tp_full_pct":6.0,"hard_nuke_pct":-5.0,"close_stop_pct":-2.8,"max_days":3,"bench_txt":"6年+97.9%/胜率70~80%/回撤-3.9%~-12.5%/均持1.7~2.0天"},"DI_3CHART_GAPUP":{"label":"🚀 [底]3图共振反攻","buy_lo_pct":1.0,"buy_hi_pct":5.0,"mv_max_yi":40.0,"ov05_max":12.0,"sec_zt_min":4,"breadth_min":40.0,"exit_code":"SW3","split_half_pct":4.0,"be_px_pct":0.3,"tp_full_pct":7.5,"hard_nuke_pct":-6.0,"close_stop_pct":-3.0,"max_days":3,"bench_txt":"OOS胜率77.1%/PF3.37/均持2.1天(绿开偏波段20日+3.18%)"},"POS_DEEP_SW2":{"label":"⚡ 正字共振·深水错杀","buy_lo_pct":-7.0,"buy_hi_pct":-3.0,"g60_max":15.0,"ov05_max":12.0,"lights_min":3,"breadth_min":55.0,"exit_code":"SW2","split_half_pct":3.5,"be_px_pct":0.3,"tp_full_pct":7.0,"hard_nuke_pct":-5.0,"close_stop_pct":-3.0,"max_days":2,"bench_txt":"OOS胜率74.0%/PF3.68/均持1~2天"}}},"v556_exit_ssot":{"version":"V55.6","split_half_pct":4.0,"be_px_pct":0.3,"uncapped_runner":true,"trail_dd_default_pct":4.5,"trail_dd_antinuke_under_pct":6.5,"hard_nuke_antinuke_under_pct":-6.5,"chase_strict_tp_pct":4.0,"chase_strict_sl_pct":-3.0,"chase_strict_max_days":2},"v567_xushi_tail_ssot":{"enabled":true,"version":"V56.7","pool_key":"XUSHI_TAIL","title":"🌊 14:50 尾盘蓄势(3模式)","entry_window_hm":"14:50","buy_lo_pct":-0.3,"buy_hi_pct":0.3,"tp_lock_pct":3.5,"stop_close_pct":-3.0,"hard_nuke_pct":-6.5,"max_hold_days":2,"hold_tip_badge":"📌 T+1未大涨且不破底→多拿1天到T+2高抛","sell_rule":"T+1冲+3%~+4%高抛锁利；若T+1未大涨且未破买日最低价→多拿1天到T+2冲高卖；破底/-3%尾盘止损","bench_txt":"6年IS/OOS实证(B版)：6年T+2复利+74.0%(IS+19.9%/OOS+45.2%/PF1.64)·2026+15.5%·12月+5.2%(0跌停)","regime_switch":{"m3_dt_cnt_hard":35,"m3_dt_cnt_bear":20,"m1_t10_turn_3d_max":3.2,"m1_t10_g60_3d_max":48.0,"m1_require_zz1000_bull":true,"m1_top_n":3,"m2_dt_cnt_max":20,"m2_max_picks":8},"filters":{"close_max":100.0,"amt_yi_min":0.5,"m1_turn_max":8.0,"m1_g60_max":70.0,"m1_vr5_max":1.5,"m1_xs_ret_max":3.5,"m1_c_vs_vwap_max":1.2,"m2_turn_min":0.8,"m2_turn_max":8.0,"m2_g60_max":70.0,"slow_defensive_keywords":["银行","高速","公路","电力","水务","燃气","铁路","港口","航运","机场","煤炭","石油","保险"]},"m2_model":{"q95_m2":0.337898,"intercept":-0.028745,"feat_cols":["c_vs_vwap","close_pos","body_pct","lower_sh","upper_sh","turn_pct","vr5","xs_score","amt_yi","had_zt_20d","had_zt_5d","gain60","atr_pct","dist_ma5","dist_ma20","ov05","sup60","scr","winner","eff_res_dist","rs_peer","sec_avg_pct","sec_zt_cnt","up_ratio_pct","zt_cnt","small_vs_big_spread_pct","prev_1b_big_loss_pct","zz1000_pct"],"weights":{"c_vs_vwap":-0.054669,"close_pos":-0.064375,"body_pct":-0.046321,"lower_sh":-0.01991,"upper_sh":0.04519,"turn_pct":-0.101021,"vr5":0.050044,"xs_score":-0.070293,"amt_yi":-0.087435,"had_zt_20d":-0.018235,"had_zt_5d":-0.046613,"gain60":0.030793,"atr_pct":0.007229,"dist_ma5":-0.018292,"dist_ma20":0.125487,"ov05":0.029453,"sup60":0.018299,"scr":-0.006203,"winner":-0.019586,"eff_res_dist":0.008057,"rs_peer":-0.041873,"sec_avg_pct":0.020296,"sec_zt_cnt":0.02645,"up_ratio_pct":0.07661,"zt_cnt":0.042907,"small_vs_big_spread_pct":-0.070638,"prev_1b_big_loss_pct":0.04958,"zz1000_pct":0.053709},"mu":{"c_vs_vwap":0.104201,"close_pos":0.5196,"body_pct":0.281113,"lower_sh":0.867566,"upper_sh":0.956722,"turn_pct":1.490726,"vr5":0.906126,"xs_score":7.373008,"amt_yi":1.724269,"had_zt_20d":0.321472,"had_zt_5d":0.032718,"gain60":23.137514,"atr_pct":3.681102,"dist_ma5":0.179543,"dist_ma20":3.02431,"ov05":16.395044,"sup60":60.979012,"scr":10.739705,"winner":64.717804,"eff_res_dist":5.598725,"rs_peer":2.428225,"sec_avg_pct":0.203755,"sec_zt_cnt":0.910343,"up_ratio_pct":48.123543,"zt_cnt":49.05546,"small_vs_big_spread_pct":0.098314,"prev_1b_big_loss_pct":9.58626,"zz1000_pct":0.08444},"sd":{"c_vs_vwap":0.770541,"close_pos":0.276832,"body_pct":1.612036,"lower_sh":0.722553,"upper_sh":0.893164,"turn_pct":1.693355,"vr5":0.375964,"xs_score":6.879817,"amt_yi":3.367421,"had_zt_20d":0.74768,"had_zt_5d":0.192086,"gain60":15.386744,"atr_pct":1.440884,"dist_ma5":1.567439,"dist_ma20":3.372678,"ov05":10.006628,"sup60":20.312695,"scr":6.348917,"winner":19.228975,"eff_res_dist":4.61747,"rs_peer":3.731256,"sec_avg_pct":1.368991,"sec_zt_cnt":1.691021,"up_ratio_pct":18.891459,"zt_cnt":23.819773,"small_vs_big_spread_pct":0.798899,"prev_1b_big_loss_pct":8.906946,"zz1000_pct":1.005026}}}};
function getV526CyqDualRulerSsot() {
  const sr = (typeof getStrategyRules === 'function') ? getStrategyRules() : DEFAULT_STRATEGY_RULES;
  return (sr && sr.v526_cyq_dual_ruler_ssot) || DEFAULT_STRATEGY_RULES.v526_cyq_dual_ruler_ssot || {};
}

/* 6年全主板 (2021-01-04~2026-12-15 · 3281股 × 1442交易日) 真实零前视因果实测胜率真源 (Commit e3c7845) */
const HUNTER_6Y_BENCHMARKS_SSOT = {
  AUCTION_GAP_GRAB:   { id: 1, key: "AUCTION_GAP_GRAB",   shortCn: "🏆①竞价越峰", fullCn: "① 竞价爆量越峰(默认静音)", win6y: 42.9, oosWin: 45.6, plr: 0.98, n6y: 3213,  pushEligible: false, windowCn: "09:26~09:38" },
  OPEN_DEEP_V_FLASH:  { id: 2, key: "OPEN_DEEP_V_FLASH",  shortCn: "⚡②早盘深V", fullCn: "② 早盘深V秒拉(默认静音)", win6y: 45.0, oosWin: 46.3, plr: 0.89, n6y: 8981,  pushEligible: false, windowCn: "09:31~10:00" },
  BULLDOZER_W_BOTTOM: { id: 3, key: "BULLDOZER_W_BOTTOM", shortCn: "🚜③推土机W底", fullCn: "③ 推土机与W双底(默认静音)", win6y: 41.7, oosWin: 42.6, plr: 0.95, n6y: 37642, pushEligible: false, windowCn: "09:45~14:34" },
  COILED_BOX_BREAK:   { id: 4, key: "COILED_BOX_BREAK",   shortCn: "📦④窄箱破顶", fullCn: "④ 窄箱横盘破顶(默认静音)", win6y: 40.2, oosWin: 41.2, plr: 1.01, n6y: 22386, pushEligible: false, windowCn: "10:00~14:34" },
  NEAR_BOARD_IGNITE:  { id: 5, key: "NEAR_BOARD_IGNITE",  shortCn: "🔥临板点火", fullCn: "⑤ 临板倍量点火(默认静音)", win6y: 43.6, oosWin: 44.4, plr: 0.95, n6y: 9140,  pushEligible: false, windowCn: "09:35~14:30" },
  DEEP_WATER_PRY:     { id: 6, key: "DEEP_WATER_PRY",     shortCn: "💎深水撬板", fullCn: "⑥ 深水真撬板(默认静音)",   win6y: 43.9, oosWin: 43.9, plr: 0.72, n6y: 41,    pushEligible: false, windowCn: "09:40~14:25" },
  PRE_COIL_WHISTLE:   { id: 0, key: "PRE_COIL_WHISTLE",   shortCn: "🟡蓄势预备哨", fullCn: "🟡 窄箱蓄势预备哨(默认静音)", win6y: 41.2, oosWin: 42.5, plr: 1.01, n6y: 22386, pushEligible: false, windowCn: "09:50~14:30" },
  H_WARM_DEEP_SUP_SUCK: { id: 10, key: "H_WARM_DEEP_SUP_SUCK", shortCn: "👑深水错杀·严格", fullCn: "👑 温热深水错杀·严格(09:25开盘买·V3.1零未来验真)", win6y: 70.3, oosWin: 69.6, plr: 1.70, n6y: 1620, pushEligible: true, windowCn: "09:25~09:35", exitShort: "SW3", exitCn: "SW3(+4.0%卖半抬+0.3%保本/余半不封顶(回撤止盈)/ATR自适应止损)" },
  H_LOW_BIG_YIN_REV:  { id: 11, key: "H_LOW_BIG_YIN_REV",  shortCn: "⛔大阴反包(已封存)", fullCn: "⛔ 低位大阴反包(V3.1已封存·高频易面)", win6y: 67.1, oosWin: 67.1, plr: 1.76, n6y: 2074, pushEligible: false, windowCn: "09:25~10:15", exitShort: "FAST_T1", exitCn: "已封存 · 勿按此开新仓" },
  H_STRONG_ZHA_REV:   { id: 12, key: "H_STRONG_ZHA_REV",   shortCn: "⛔炸板反核(禁打板)", fullCn: "⛔ 强市炸板反核(V3.1已禁用·非手机散户)", win6y: 64.0, oosWin: 65.5, plr: 2.03, n6y: 480,  pushEligible: false, windowCn: "09:25~10:15", exitShort: "SW2", exitCn: "已禁用 · 禁止打板/抢板" },
  H_STRONG_FIRST_ZT_GRAB: { id: 13, key: "H_STRONG_FIRST_ZT_GRAB", shortCn: "⛔首板抢筹(禁打板)", fullCn: "⛔ 强市首板抢筹(V3.1已禁用·非手机散户)", win6y: 65.2, oosWin: 66.8, plr: 2.05, n6y: 520, pushEligible: false, windowCn: "09:25~10:15", exitShort: "SW2", exitCn: "已禁用 · 禁止打板/抢板" },
  H_FIRST_ZT_MA5_DIP: { id: 14, key: "H_FIRST_ZT_MA5_DIP", shortCn: "⚪首板回踩5日线", fullCn: "⚪ 首板回踩5日线(辅助观察·默认静音)", win6y: 59.5, oosWin: 58.2, plr: 1.27, n6y: 1350, pushEligible: false, windowCn: "09:35~14:30", exitShort: "SW3", exitCn: "SW3(+4.0%卖半抬+0.3%保本/余半不封顶(回撤止盈)/ATR自适应止损)" },
  H_STRONG_RESEAL:    { id: 15, key: "H_STRONG_RESEAL",    shortCn: "⛔低位强回封(禁打板)", fullCn: "⛔ 低位纯首板强回封(V3.1已禁用·禁止打板)", win6y: 71.8, oosWin: 71.8, plr: 2.79, n6y: 640,  pushEligible: false, windowCn: "09:35~14:45", exitShort: "SW3", exitCn: "已禁用 · 禁止打板/抢板" },
  MULTI_RESONANCE:    { id: 16, key: "MULTI_RESONANCE",    shortCn: "⚪多词共振(观察)", fullCn: "⚪ 多词共振(观察池虚拟对比·不主动推送)", win6y: 74.0, oosWin: 75.2, plr: 3.40, n6y: 420,  pushEligible: false, windowCn: "09:35~14:45", exitShort: "SW3", exitCn: "观察池对比 · 请以主力三线为准" },
  H_TAIL_STEALTH_FLOW: { id: 17, key: "H_TAIL_STEALTH_FLOW", shortCn: "💧水下资金流入", fullCn: "💧 尾盘水下但资金大量流入(观察池虚拟对比)", win6y: 46.8, oosWin: 45.2, plr: 0.62, n6y: 1200, pushEligible: false, windowCn: "14:40~14:55", exitShort: "FAST_T1", exitCn: "次日高开或脉冲卖(6年实测扣费负期望·仅观察)" },
  H_CHASE_MAINLINE_LIGHT: { id: 18, key: "H_CHASE_MAINLINE_LIGHT", shortCn: "⚡轻筹主线起爆", fullCn: "⚡ 低位轻筹主线起爆(6年485笔·OOS胜80.0%/PF6.56·大面2.9%)", win6y: 78.6, oosWin: 80.0, plr: 6.56, n6y: 485, pushEligible: true, windowCn: "09:35~14:30", exitShort: "SW2", exitCn: "SW2(+4%卖半抬+0.3%保本/余半不封顶(回撤止盈)/满2日必清)" },
  H_CHASE_DIP_REBOUND: { id: 19, key: "H_CHASE_DIP_REBOUND", shortCn: "🔥昨跌轻筹反包", fullCn: "🔥 昨跌今起·轻筹反包(6年252笔·OOS胜81.9%/PF8.51·大面4.0%)", win6y: 78.5, oosWin: 81.9, plr: 8.51, n6y: 252, pushEligible: true, windowCn: "09:35~14:30", exitShort: "SW2", exitCn: "SW2(+4%卖半抬+0.3%保本/余半不封顶(回撤止盈)/满2日必清)" },
  H_CHASE_1B_LIGHT: { id: 20, key: "H_CHASE_1B_LIGHT", shortCn: "👑首板轻筹接力", fullCn: "👑 低位首板·轻筹接力(6年71笔·OOS胜85.0%/PF5.99·大面4.2%)", win6y: 88.7, oosWin: 85.0, plr: 5.99, n6y: 71, pushEligible: true, windowCn: "09:35~14:30", exitShort: "SW2", exitCn: "SW2(+4%卖半抬+0.3%保本/余半不封顶(回撤止盈)/满2日必清)" }
};
const V499_ALLOWED_HUNTER_KEYS = new Set(["H_WARM_DEEP_SUP_SUCK", "H_CHASE_MAINLINE_LIGHT", "H_CHASE_DIP_REBOUND", "H_CHASE_1B_LIGHT", "H_FIRST_ZT_MA5_DIP", "MULTI_RESONANCE", "H_TAIL_STEALTH_FLOW"]);
const V499_LEGACY_JUNK_KEYS = new Set(["AUCTION_GAP_GRAB", "OPEN_DEEP_V_FLASH", "BULLDOZER_W_BOTTOM", "COILED_BOX_BREAK", "NEAR_BOARD_IGNITE", "DEEP_WATER_PRY", "PRE_COIL_WHISTLE", "H_LOW_BIG_YIN_REV", "H_STRONG_ZHA_REV", "H_STRONG_FIRST_ZT_GRAB", "H_STRONG_RESEAL"]);

const THREE_LINE_BENCHMARKS_SSOT = {
  ALL_3LINE:  { winPct: 60.7, label: "6年净胜60.7%" },
  P2_GAP_K3:  { shortCn: "👑P2跳空·黄金", fullCn: "P2 跳空不补(轻套6年黄金)", winPct: 64.6, eliteWinPct: 64.6, cutoffHm: "10:30", buyLo: -3.5, buyHi: 0.0 },
  P4_QUAD_K3: { shortCn: "⚡P3起势·控仓", fullCn: "P3 起势主线(3~4灯轻套控仓)", winPct: 62.6, eliteWinPct: 62.6, cutoffHm: "10:30", buyLo: -3.5, buyHi: -1.0 },
  P1_ZT_LOW:  { shortCn: "🥈P1首板·高开接力", fullCn: "P1 纯首板(温热高开+1.5%接力)", winPct: 74.6, eliteWinPct: 80.6, cutoffHm: "10:15", buyLo: -2.5, buyHi: -1.0 },
  DUAL_SWORD: { shortCn: "⚔️P1+P2双剑", fullCn: "P1+P2 双剑共振(严控轻套)", winPct: 68.5, eliteWinPct: 72.0, cutoffHm: "10:30", buyLo: -3.5, buyHi: -0.5 }
};

/* 扩充黑天鹅与定增/解禁/机构净卖硬雷正则（与 laowang_engine.py / hold_monitor.py 100% 同源） */
const HARD_BLACK_SWAN_RE_V49 = /立案|调查|违规|违法|退市|风险警示|\*ST|ST|财务造假|实控人被留置|冻结|清仓减持|大额减持|减持预披露|定增股上市|限售股上市|定增上市|大额解禁|限售解禁|巨额解禁|龙虎榜机构净卖|机构大额净卖|折价定增|业绩暴雷|巨亏预亏/;

/* 本地持久化 Key 契约（向下兼容历史 Key，确保升级零丢数） */
const KEY_PAT = "DWL_GITHUB_PAT";
const KEY_PP_TOKEN_V453 = "DWL_V453_PUSHPLUS_TOKEN";
const KEY_HOLD_MAP_LOCAL = "DWL_LOCAL_HOLDINGS_V45";
const KEY_RADAR_HOLD_COST = "DWL_FLOW_RADAR_HOLD_COST_V1";
const KEY_SOLD_TOMBS = "DWL_SOLD_TOMBSTONES_V45";
const KEY_UNSTAR_TOMBS_V50 = "DWL_V50_UNSTAR_TOMBS";
const KEY_PERM_DEL_V50 = "DWL_V50_PERM_DELETED";
const KEY_STAR_CODES = "DWL_STAR_POOL_CODES_V49";
const KEY_NAME_CACHE_V51 = "DWL_V51_STOCK_NAME_CACHE";
const KEY_DIAG_CODES = "DWL_DIAG_TEMP_POOL_V49";
const KEY_LEDGER_CACHE = "DWL_TRADE_LEDGER_CACHE_V49";
const KEY_JOURNAL_CACHE = "dwl_forward_journal_cache_v45";
const KEY_AUTO_POLL = "DWL_V49_AUTO_POLL_ON";
const KEY_VOICE_ON = "DWL_V49_VOICE_ON";

let STATE = (INITIAL_DATA && typeof INITIAL_DATA === "object") ? INITIAL_DATA : { version: "V49.0", rows: [] };
if (!Array.isArray(STATE.rows)) STATE.rows = [];
let CHARTS_MAP = {};
let ANCHOR_MAP = {}; // code -> { c, ma5, ma10, ma20, res, ov05, scr, amt20, g60, ind, name }
let SEARCH_DICT = []; // [{ code, name, py, ind, isMain }]

const V49 = {
  masterPool: "ALL",        // ALL | HOLD | URGENT | THREE_LINE | HUNTER | STAR | DIAG
  subCond: "NONE",          // NONE | P2_GAP_K3 | P4_QUAD_K3 | P1_ZT_LOW | DUAL_SWORD | AUCTION_GAP_GRAB | OPEN_DEEP_V_FLASH | BULLDOZER_W_BOTTOM | COILED_BOX_BREAK | NEAR_BOARD_IGNITE | DEEP_WATER_PRY | PRE_COIL_WHISTLE
  threeLineCohort: "ALL",   // ALL | T1_TODAY | T0_NEXT
  sortMode: "SMART",        // SMART | TIME | SCORE | CHG | FLOW
  focusCode: "",
  activePage: "radar",      // radar (作战雷达主页) | home (10大选股池副页) | detail (个股深度详情页)
  lastPoolOrder: [],        // 当前列表排序后的代码列表（供详情页 上一只/下一只 快速切换）
  leftChartTab: "fs",       // fs | dk | d30 | quad
  klineFull12Words: false,  // 默认精简核心关键点(底/伏/启/炸/破)，防满图文字重叠
  klineShowMa: false,       // V53.1 默认极简去均线，只留3.8%首压压力线与止损线
  hideGrayUnbuyable: false, // V53.2 一键隐藏所有灰显/防守/排雷不可买标的（只看可买模式）
  d15Span: "15d5m",         // 15d5m | 5d1m
  fineTrendCache: {},       // code_span -> { bars, ts, src }
  volRatioPeakMap: {},      // code -> peak intraday vol_ratio (first-wave memory)
  rightSideTab: "cyq",      // cyq | ob5
  autoPollOn: true,
  voiceOn: true,
  wakeLockObj: null,
  liveQt: {},               // code -> unified L1 + 4-tier + calibrated dark flow object
  fsCache: {},              // code -> { tradeDate, pts: [[hm, px, vwap, vol, amtWan]], flowPts: [[hm, mainNetWan, calDarkWan, actNetWan]], ts }
  klineCache: {},           // code -> { bars: [[ymd, o, c, h, l, vol, amt, hsl]], ts }
  cyqMemCache: {},          // code -> { dateKey, res }
  hunterArchive: {},        // code -> { code, name, ind, patterns: { KEY: { hitHm, hitTs, hitPx, hitChg, note, isWhistle } }, lastTs, lastHm, primaryKey }
  alertStream: [],          // [{ id, ts, hm, code, name, level, tag, msg, canAddPool }]
  holdingsMap: {},          // code -> { code, name, hold_cost, hold_peak, hold_half_sell_px, hold_date, exit_track, is_test, sold, updated_at }
  soldTombs: {},            // code -> timestamp
  unstarredTombs: {},       // code -> timestamp
  permDeletedSet: new Set(),
  starSet: new Set(),
  nameCache: {},            // V51: code -> { name, ind, ts } 持久化中文名与行业，防重启/首屏只显示代码
  lastCloseFlowCache: {},   // V51.1: code -> 上一交易日收盘资金缓存（周末/休市防归零）
  diagMap: {},              // code -> { code, name, addedTs, boardInfo }
  ledgerList: [],
  journalRecords: [],
  echartLeft: null,
  echartCyq: null,
  lastOrderPrices: [0, 0, 0, 0],
  audioCtx: null,
  speechCooldown: {},
  ppSentToday: {},
  yesterday3LineSnap: [],
  yesterdayHunterArchive: {},
  liveNewsItems: [],
  liveNewsRiskMap: {},
  liveNewsCatMap: {},
  standbyIgnitedSet: new Set(),
  dismissedTodaySet: new Set(),
  sentBuyAlertSet: new Set(),
  spaceLayerOn: true,
  zoomChartInst: null,
  lastMicroMeta: {},
  holdLossPierceMap: {},
  lastGearPrices: { buy: 0, sell: 0, buyQueue: 0, sellNorm: 0 }
};

/* ==================== 基础通用工具（兼容 V457 相册换图标引擎调用契约） ==================== */
function esc(s) {
  return String(s == null ? "" : s)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;")
    .replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}

function getBjNow() {
  const now = new Date();
  const utcMs = now.getTime() + now.getTimezoneOffset() * 60000;
  const bj = new Date(utcMs + 8 * 3600000);
  const y = bj.getFullYear();
  const m = String(bj.getMonth() + 1).padStart(2, "0");
  const d = String(bj.getDate()).padStart(2, "0");
  const hh = String(bj.getHours()).padStart(2, "0");
  const mm = String(bj.getMinutes()).padStart(2, "0");
  const ss = String(bj.getSeconds()).padStart(2, "0");
  return {
    dateObj: bj,
    ymd: `${y}-${m}-${d}`,
    ymdCompact: `${y}${m}${d}`,
    hm: `${hh}:${mm}`,
    hms: `${hh}:${mm}:${ss}`,
    full: `${y}-${m}-${d} ${hh}:${mm}:${ss}`,
    dayOfWeek: bj.getDay(),
    minutesOfDay: bj.getHours() * 60 + bj.getMinutes()
  };
}

/* ==================== V51 交易日历与名称缓存基础设施 ==================== */
const CN_HOLIDAYS_2026_V51 = new Set([
  "2026-01-01", "2026-01-02",
  "2026-02-16", "2026-02-17", "2026-02-18", "2026-02-19", "2026-02-20", "2026-02-23",
  "2026-04-06",
  "2026-05-01", "2026-05-04", "2026-05-05",
  "2026-06-19",
  "2026-09-25",
  "2026-10-01", "2026-10-02", "2026-10-05", "2026-10-06", "2026-10-07",
  "2027-01-01"
]);
const _WD_CN_V51 = ["周日", "周一", "周二", "周三", "周四", "周五", "周六"];

function _parseYmdUtcV51(ymd) {
  const m = String(ymd || "").match(/^(\d{4})-(\d{2})-(\d{2})$/);
  if (!m) return null;
  return new Date(Date.UTC(Number(m[1]), Number(m[2]) - 1, Number(m[3])));
}
function _fmtYmdUtcV51(dt) {
  const y = dt.getUTCFullYear();
  const m = String(dt.getUTCMonth() + 1).padStart(2, "0");
  const d = String(dt.getUTCDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}
function shiftYmdDaysV51(ymd, delta) {
  const dt = _parseYmdUtcV51(ymd);
  if (!dt) return String(ymd || "");
  dt.setUTCDate(dt.getUTCDate() + Number(delta || 0));
  return _fmtYmdUtcV51(dt);
}
function getWeekdayCnV51(ymd) {
  const dt = _parseYmdUtcV51(ymd);
  return dt ? _WD_CN_V51[dt.getUTCDay()] : "";
}
function isCnTradingDayV51(ymd) {
  const dt = _parseYmdUtcV51(ymd);
  if (!dt) return false;
  const dw = dt.getUTCDay();
  return dw >= 1 && dw <= 5 && !CN_HOLIDAYS_2026_V51.has(ymd);
}
function getNextTradingDayV51(ymd) {
  let cur = ymd;
  for (let i = 0; i < 20; i++) {
    cur = shiftYmdDaysV51(cur, 1);
    if (isCnTradingDayV51(cur)) return cur;
  }
  return shiftYmdDaysV51(ymd, 1);
}
function getLastTradingDayV51(ymd) {
  let cur = ymd;
  for (let i = 0; i < 20; i++) {
    cur = shiftYmdDaysV51(cur, -1);
    if (isCnTradingDayV51(cur)) return cur;
  }
  return shiftYmdDaysV51(ymd, -1);
}
function getPickAndPrepScheduleV51(bjOpt) {
  const bj = bjOpt || getBjNow();
  const todayIsTrade = isCnTradingDayV51(bj.ymd);
  const isPreOpenWorkday = Boolean(todayIsTrade && bj.hm < "09:25");
  const pickYmd = (todayIsTrade && !isPreOpenWorkday) ? bj.ymd : getLastTradingDayV51(bj.ymd);
  const prepYmd = getNextTradingDayV51(pickYmd);
  const pickWd = getWeekdayCnV51(pickYmd);
  const prepWd = getWeekdayCnV51(prepYmd);
  const pDt = _parseYmdUtcV51(pickYmd);
  const nDt = _parseYmdUtcV51(prepYmd);
  const gapDays = (pDt && nDt) ? Math.round((nDt - pDt) / 86400000) : 1;
  const isCrossWeekend = (gapDays >= 3 || prepWd === "周一");
  const prepPrefix = (prepYmd === bj.ymd) ? "今日" : (isCrossWeekend ? "下" : "明日");
  return {
    pickYmd,
    prepYmd,
    pickWd,
    prepWd,
    pickLabel: `${pickWd}(${pickYmd.slice(5)})`,
    prepLabel: `${prepPrefix}${prepWd}(${prepYmd.slice(5)})`,
    prepShort: prepWd,
    isTodayTrade: todayIsTrade,
    isPreOpenWorkday,
    isAfterCloseOrOffDay: (!todayIsTrade || bj.hm >= "15:00" || bj.hm < "09:25")
  };
}

let _nameCacheSaveTimerV51 = null;
function _isValidStockNameV51(s, code) {
  const t = String(s || "").trim();
  if (!t || /^\d{6}$/.test(t) || t === code || t === "A股" || t === "未知") return false;
  return true;
}
function _isValidIndV51(s) {
  const t = String(s || "").replace(/\(精准\)|（精准）/g, "").trim();
  if (!t || t === "-" || t === "A股" || t === "A股板块" || t === "未知" || t === "待识别" || t === "细分行业") return false;
  return true;
}
function saveStockNameCacheV51(code, name, ind) {
  const c = normalizeCode6(code);
  if (!c) return;
  if (!V49.nameCache || typeof V49.nameCache !== "object") V49.nameCache = {};
  const prev = V49.nameCache[c] || {};
  const nextName = _isValidStockNameV51(name, c) ? String(name).trim() : (prev.name || "");
  const cleanInd = String(ind || "").replace(/\(精准\)|（精准）/g, "").trim();
  const nextInd = _isValidIndV51(cleanInd) ? cleanInd : (prev.ind || "");
  if (!nextName && !nextInd) return;
  if (nextName === prev.name && nextInd === prev.ind) return;
  V49.nameCache[c] = { name: nextName, ind: nextInd, ts: Date.now() };
  if (ANCHOR_MAP[c]) {
    if (nextName && !_isValidStockNameV51(ANCHOR_MAP[c].name, c)) ANCHOR_MAP[c].name = nextName;
    if (nextInd && !_isValidIndV51(ANCHOR_MAP[c].ind)) ANCHOR_MAP[c].ind = nextInd;
  }
  if (V49.diagMap && V49.diagMap[c] && nextName && !_isValidStockNameV51(V49.diagMap[c].name, c)) {
    V49.diagMap[c].name = nextName;
  }
  if (_nameCacheSaveTimerV51) clearTimeout(_nameCacheSaveTimerV51);
  _nameCacheSaveTimerV51 = setTimeout(() => {
    try { localStorage.setItem(KEY_NAME_CACHE_V51, JSON.stringify(V49.nameCache)); } catch (_) {}
  }, 400);
}
function getStockDisplayNameV51(code, row, qt, anc) {
  const c = normalizeCode6(code);
  const r = row || findRowByCodeV49(c) || {};
  const q = qt || V49.liveQt[c] || {};
  const a = anc || ANCHOR_MAP[c] || {};
  const nc = (V49.nameCache && V49.nameCache[c]) || {};
  const dg = (V49.diagMap && V49.diagMap[c]) || {};
  const hd = (V49.holdingsMap && V49.holdingsMap[c]) || {};
  const hr = (V49.hunterArchive && V49.hunterArchive[c]) || {};
  const ad = (V49.auctionDualMap && V49.auctionDualMap[c]) || {};
  const sm = (V49.shadowMap && V49.shadowMap[c]) || {};
  const sb = (V49.shallowGoldMap && V49.shallowGoldMap[c]) || {};
  const di = (V49.darkInflowMap && V49.darkInflowMap[c]) || {};
  const kw = (V49.kwResonanceMap && V49.kwResonanceMap[c]) || {};
  const an = (V49.antiNukeLongLegMap && V49.antiNukeLongLegMap[c]) || {};
  const xs = (V49.xushiTailMap && V49.xushiTailMap[c]) || {};
  const cands = [q.name, r.name, a.name, nc.name, dg.name, hd.name, hr.name, ad.name, sm.name, sb.name, di.name, kw.name, an.name, xs.name];
  for (const s of cands) {
    if (_isValidStockNameV51(s, c)) return String(s).trim();
  }
  return c;
}
function getStockDisplayIndV51(code, row, qt, anc) {
  const c = normalizeCode6(code);
  const r = row || findRowByCodeV49(c) || {};
  const q = qt || V49.liveQt[c] || {};
  const a = anc || ANCHOR_MAP[c] || {};
  const nc = (V49.nameCache && V49.nameCache[c]) || {};
  const ad = (V49.auctionDualMap && V49.auctionDualMap[c]) || {};
  const sm = (V49.shadowMap && V49.shadowMap[c]) || {};
  const sb = (V49.shallowGoldMap && V49.shallowGoldMap[c]) || {};
  const di = (V49.darkInflowMap && V49.darkInflowMap[c]) || {};
  const kw = (V49.kwResonanceMap && V49.kwResonanceMap[c]) || {};
  const an = (V49.antiNukeLongLegMap && V49.antiNukeLongLegMap[c]) || {};
  const xs = (V49.xushiTailMap && V49.xushiTailMap[c]) || {};
  const cands = [q.ind, r.real_industry, a.ind, r.hy_name, nc.ind, ad.industry, sm.industry, sb.industry, di.industry, kw.ind, an.ind, xs.ind];
  for (const s of cands) {
    if (_isValidIndV51(s)) return String(s).replace(/\(精准\)|（精准）/g, "").trim();
  }
  return "A股";
}

let _toastTimerV49 = null;
function showToast(msg, tone = "info", ms = 2800) {
  const el = document.getElementById("v49Toast");
  if (!el) return;
  el.innerHTML = msg;
  el.style.borderColor = tone === "err" ? "rgba(255,77,90,0.8)" : (tone === "warn" ? "rgba(251,191,36,0.8)" : "rgba(248,207,92,0.75)");
  el.style.display = "block";
  if (_toastTimerV49) clearTimeout(_toastTimerV49);
  _toastTimerV49 = setTimeout(() => { el.style.display = "none"; }, ms);
}

function openModal(id) {
  const el = document.getElementById(id);
  if (el) el.classList.add("show");
}
function closeModal(id) {
  const el = document.getElementById(id);
  if (el) el.classList.remove("show");
}

function copyText(txt, tip = "已复制到剪贴板") {
  const s = String(txt == null ? "" : txt).trim();
  if (!s) return;
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(s).then(() => showToast(`✅ ${esc(tip)}：<b>${esc(s)}</b>`, "info", 2000)).catch(() => _fallbackCopy(s, tip));
  } else {
    _fallbackCopy(s, tip);
  }
}
function _fallbackCopy(s, tip) {
  try {
    const ta = document.createElement("textarea");
    ta.value = s;
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    document.execCommand("copy");
    document.body.removeChild(ta);
    showToast(`✅ ${esc(tip)}：<b>${esc(s)}</b>`, "info", 2000);
  } catch (_) {}
}

/* V56.8 三重永久密钥保险箱（localStorage + 400天Cookie + 独立IndexedDB，输一次永不丢失） */
const _VAULT_IDB_NAME_V568 = "DWL_SECRET_VAULT_V568";
const _VAULT_COOKIE_PREFIX_V568 = "dwl_v568_";
function _writeVaultCookieV568(key, val) {
  try {
    const ck = _VAULT_COOKIE_PREFIX_V568 + encodeURIComponent(key);
    const sec = (typeof location !== "undefined" && location.protocol === "https:") ? "; Secure" : "";
    if (val) {
      document.cookie = `${ck}=${encodeURIComponent(val)}; max-age=34560000; path=/; SameSite=Lax${sec}`;
    } else {
      document.cookie = `${ck}=; max-age=0; path=/; SameSite=Lax${sec}`;
    }
  } catch (_) {}
}
function _readVaultCookieV568(key) {
  try {
    const ck = _VAULT_COOKIE_PREFIX_V568 + encodeURIComponent(key) + "=";
    const parts = String(document.cookie || "").split(";");
    for (let i = 0; i < parts.length; i++) {
      const p = parts[i].trim();
      if (p.indexOf(ck) === 0) return decodeURIComponent(p.slice(ck.length));
    }
  } catch (_) {}
  return "";
}
function _writeVaultIdbV568(key, val) {
  try {
    if (typeof indexedDB === "undefined") return;
    const req = indexedDB.open(_VAULT_IDB_NAME_V568, 1);
    req.onupgradeneeded = (e) => {
      try { e.target.result.createObjectStore("kv"); } catch (_) {}
    };
    req.onsuccess = (e) => {
      try {
        const db = e.target.result;
        const tx = db.transaction("kv", "readwrite");
        if (val) tx.objectStore("kv").put(String(val), key);
        else tx.objectStore("kv").delete(key);
      } catch (_) {}
    };
  } catch (_) {}
}
function _hydrateVaultIdbV568() {
  try {
    if (typeof indexedDB === "undefined") return;
    const req = indexedDB.open(_VAULT_IDB_NAME_V568, 1);
    req.onupgradeneeded = (e) => {
      try { e.target.result.createObjectStore("kv"); } catch (_) {}
    };
    req.onsuccess = (e) => {
      try {
        const db = e.target.result;
        const keys = [KEY_PAT, KEY_PP_TOKEN_V453, (typeof GEMINI_LOCAL_KEY_LS_V56 !== "undefined" ? GEMINI_LOCAL_KEY_LS_V56 : "dwl_v56_local_gemini_api_key")];
        const tx = db.transaction("kv", "readonly");
        const st = tx.objectStore("kv");
        keys.forEach((k) => {
          const r = st.get(k);
          r.onsuccess = () => {
            const v = String(r.result || "").trim();
            let lsV = "";
            try { lsV = String(localStorage.getItem(k) || "").trim(); } catch (_) {}
            if (v && !lsV) {
              try { localStorage.setItem(k, v); } catch (_) {}
              _writeVaultCookieV568(k, v);
            } else if (!v && lsV) {
              _writeVaultIdbV568(k, lsV);
              _writeVaultCookieV568(k, lsV);
            }
          };
        });
      } catch (_) {}
    };
  } catch (_) {}
}
function setVaultSecretV568(key, rawVal) {
  const v = String(rawVal || "").trim();
  try {
    if (v) localStorage.setItem(key, v);
    else localStorage.removeItem(key);
  } catch (_) {}
  _writeVaultCookieV568(key, v);
  _writeVaultIdbV568(key, v);
}
function getVaultSecretV568(key) {
  let v = "";
  try { v = String(localStorage.getItem(key) || "").trim(); } catch (_) {}
  if (!v) {
    v = String(_readVaultCookieV568(key) || "").trim();
    if (v) {
      try { localStorage.setItem(key, v); } catch (_) {}
      _writeVaultIdbV568(key, v);
    }
  }
  return v;
}
function sanitizePat(raw) {
  return String(raw || "").trim().replace(/^Bearer\s+/i, "").replace(/\s+/g, "");
}
function getPat() {
  return sanitizePat(getVaultSecretV568(KEY_PAT));
}
setTimeout(_hydrateVaultIdbV568, 50);
function requirePat() {
  if (!getPat()) {
    showToast("⚠️ 请先在设置中绑定 GitHub 云端同步钥匙", "warn", 3200);
    openSettingsModal();
    return false;
  }
  return true;
}

async function ghReq(path, method = "GET", body = null) {
  const pat = getPat();
  if (!pat) throw new Error("未绑定GitHub钥匙");
  if (!REPO || REPO.indexOf("/") === -1) throw new Error("仓库标识未就绪");
  const suf = path ? "/" + path.replace(/^\/+/, "") : "";
  const sep = suf.includes("?") ? "&" : "?";
  const url = `https://api.github.com/repos/${REPO}${suf}${method === "GET" ? sep + "_=" + Date.now() : ""}`;
  const opts = {
    method,
    headers: { "Authorization": "Bearer " + pat, "Accept": "application/vnd.github+json" }
  };
  if (body) {
    opts.headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(body);
  }
  const resp = await fetch(url, opts);
  if (resp.status === 204) return {};
  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) {
    const err = new Error(data.message || ("GitHub HTTP " + resp.status));
    err.status = resp.status;
    throw err;
  }
  return data;
}

async function ghGetTextRaw(filePath) {
  const pat = getPat();
  const cleanPath = String(filePath || "").replace(/^\/+/, "");
  if (pat && REPO && REPO.indexOf("/") !== -1) {
    const rawResp = await fetch(`https://api.github.com/repos/${REPO}/contents/${cleanPath}?ref=main&_=${Date.now()}`, {
      headers: { "Authorization": "Bearer " + pat, "Accept": "application/vnd.github.raw" },
      cache: "no-store"
    });
    if (!rawResp.ok) {
      const e = new Error("HTTP " + rawResp.status);
      e.status = rawResp.status;
      throw e;
    }
    return await rawResp.text();
  }
  const localResp = await fetch(`./${cleanPath.replace(/^docs\//, "")}?_=${Date.now()}`, { cache: "no-store" });
  if (!localResp.ok) throw new Error("HTTP " + localResp.status);
  return await localResp.text();
}

function saveLocalRollbackSnapshot(snap) {
  try {
    const k = "DWL_ROLLBACK_SNAPSHOTS_V40";
    const arr = JSON.parse(localStorage.getItem(k) || "[]");
    arr.unshift(Object.assign({ ts: Date.now() }, snap || {}));
    localStorage.setItem(k, JSON.stringify(arr.slice(0, 5)));
  } catch (_) {}
}
function showCloudTracker(msg) { showToast(msg, "info", 4200); }
function hideCloudTracker() {}

function safeCloneStateForPersistJs(srcObj) {
  const seen = new WeakSet();
  return JSON.parse(JSON.stringify(srcObj || {}, (k, v) => {
    if (k && (k.startsWith("_dom") || k.startsWith("_echart"))) return undefined;
    if (typeof v === "object" && v !== null) {
      if (seen.has(v)) return undefined;
      seen.add(v);
    }
    return v;
  }));
}

/* ==================== 股票板块识别与主板/全板块物理边界引擎 ==================== */
function normalizeCode6(raw) {
  const m = String(raw || "").trim().match(/(\d{6})/);
  return m ? m[1] : "";
}

function classifyStockBoardV49(code, nameOpt) {
  const c = normalizeCode6(code);
  const nm = String(nameOpt || (ANCHOR_MAP[c] && ANCHOR_MAP[c].name) || "").trim().toUpperCase();
  const isSt = nm.includes("ST");
  if (/^(688|689)/.test(c)) {
    return { code: c, boardKey: "STAR_20", boardCn: isSt ? "科创ST·20cm" : "科创20cm", limitPct: 20.0, isMainboard: false, isSt, isMainboardNonSt: false, secid: "1." + c, qtPref: "sh" + c };
  }
  if (/^(300|301)/.test(c)) {
    return { code: c, boardKey: "CHINEXT_20", boardCn: isSt ? "创业ST·20cm" : "创业20cm", limitPct: 20.0, isMainboard: false, isSt, isMainboardNonSt: false, secid: "0." + c, qtPref: "sz" + c };
  }
  if (/^(4|8|920)/.test(c)) {
    return { code: c, boardKey: "BSE_30", boardCn: "北交30cm", limitPct: 30.0, isMainboard: false, isSt, isMainboardNonSt: false, secid: "0." + c, qtPref: "bj" + c };
  }
  const isSh = /^(6|5)/.test(c);
  const isMainPrefix = /^(600|601|603|605|000|001|002|003)/.test(c);
  if (isSt) {
    return { code: c, boardKey: "ST_5", boardCn: "风险ST·5cm", limitPct: 5.0, isMainboard: isMainPrefix, isSt: true, isMainboardNonSt: false, secid: (isSh ? "1." : "0.") + c, qtPref: (isSh ? "sh" : "sz") + c };
  }
  return {
    code: c,
    boardKey: "MAIN_10",
    boardCn: "主板10cm",
    limitPct: 10.0,
    isMainboard: isMainPrefix,
    isSt: false,
    isMainboardNonSt: isMainPrefix,
    secid: (isSh ? "1." : "0.") + c,
    qtPref: (isSh ? "sh" : "sz") + c
  };
}

/* ==================== SSOT 策略规则读取器与 Gate-V48.0/V49.0 核心策略函数 ==================== */
function getStrategyRules() {
  if (STATE && STATE.strategy_rules && typeof STATE.strategy_rules === "object" && Object.keys(STATE.strategy_rules).length > 5) {
    return STATE.strategy_rules;
  }
  return DEFAULT_STRATEGY_RULES;
}

function getPoolRule(poolKey) {
  const sr = getStrategyRules();
  const pools = (sr && sr.pools) || {};
  const fl = (sr && sr.four_lines && sr.four_lines.lines) || (sr && sr.four_lines_v45 && sr.four_lines_v45.lines) || {};
  if (fl[poolKey]) return fl[poolKey];
  if (pools[poolKey]) return pools[poolKey];
  return fl.P2_GAP_K3 || pools.SYS1_QUAD || { buy_lo_pct: -3.5, buy_hi_pct: 0.0, stop_pct: -6.5, tp_half_pct: 3.5, tp_full_pct: 7.0 };
}

function getV51CombatSsot() {
  const sr = getStrategyRules();
  const def = (DEFAULT_STRATEGY_RULES && DEFAULT_STRATEGY_RULES.v51_unified_combat_ssot) || {};
  const live = (sr && sr.v51_unified_combat_ssot) || {};
  return Object.assign({}, def, live);
}

function getV31PurificationSsot() {
  const sr = getStrategyRules();
  const def = (DEFAULT_STRATEGY_RULES && DEFAULT_STRATEGY_RULES.v31_purification_ssot) || {};
  const live = (sr && sr.v31_purification_ssot) || {};
  return Object.assign({}, def, live);
}

function getV525STierDefenseSsot() {
  const sr = (typeof STRATEGY_RULES !== "undefined" && STRATEGY_RULES) ? STRATEGY_RULES : DEFAULT_STRATEGY_RULES;
  return (sr && sr.v525_s_tier_defense_ssot) || (DEFAULT_STRATEGY_RULES && DEFAULT_STRATEGY_RULES.v525_s_tier_defense_ssot) || {};
}

function getV521VacuumReswallSsot() {
  const sr = getStrategyRules();
  const def = (DEFAULT_STRATEGY_RULES && DEFAULT_STRATEGY_RULES.v521_vacuum_reswall_ssot) || {};
  const live = (sr && sr.v521_vacuum_reswall_ssot) || {};
  return Object.assign({ enabled: true, vacuum_dist_min_pct: 12.0, resonance_wall_max_atr: 1.0, resonance_wall_r0_penalty: 15.0 }, def, live);
}

function classifyPosTierV51(g60) {
  const v51 = getV51CombatSsot();
  const lowMax = Number(v51.pos_tier_low_max_g60 ?? 15.0);
  const midMax = Number(v51.pos_tier_mid_max_g60 ?? 35.0);
  const gv = Number(g60 ?? 0);
  if (gv < lowMax) {
    return { tier: "LOW", cls: "pos-low", badge: "🟢低位", short: "低位", fullBadge: `🟢低位(${gv.toFixed(1)}%)` };
  }
  if (gv < midMax) {
    return { tier: "MID", cls: "pos-mid", badge: "🟡中位", short: "中位", fullBadge: `🟡中位(${gv.toFixed(1)}%)` };
  }
  return { tier: "HIGH", cls: "pos-high", badge: "🔴高位", short: "高位", fullBadge: `🔴高位(${gv.toFixed(1)}%)` };
}

function getVwapGuardRule() {
  const sr = getStrategyRules();
  return (sr && sr.vwap_guard) || { enabled: true, break_tol_pct: -0.4, hard_nuke_pct: -6.5, tail_check_hm: "14:55", tail_stop_pct: -3.0 };
}

function getV523AtrExitSsot() {
  const sr = getStrategyRules();
  return (sr && sr.v523_atr_exit_ssot) || {
    enabled: true, profile: "V52.3_STEADY_S2_X1_H40", atr_period: 14,
    nuke_atr_mult: 1.8, nuke_min_pct: 5.0, nuke_max_pct: 8.5, fallback_nuke_pct: -6.5,
    close_atr_mult: 0.9, close_min_pct: 2.5, close_max_pct: 4.5, fallback_close_pct: -3.0,
    split_half_pct: 4.0, be_px_pct: 0.3, mech_full_tp_pct: 7.0
  };
}

function getV523AtrExitPcts(row, exitTrack = "SW3_MA5_H35") {
  const c523 = getV523AtrExitSsot();
  const isFast = String(exitTrack || "").includes("FAST_T1");
  const rawAtr = Number((row && (row.atr_pct ?? (row.four_lines && row.four_lines.plan && row.four_lines.plan.atr_pct))) || 0);
  const hasAtr = Boolean(c523.enabled !== false && Number.isFinite(rawAtr) && rawAtr > 0.1);
  const nukePct = hasAtr
    ? -Number(Math.min(Number(c523.nuke_max_pct || 8.5), Math.max(Number(c523.nuke_min_pct || 5.0), rawAtr * Number(c523.nuke_atr_mult || 1.8))).toFixed(2))
    : Number(c523.fallback_nuke_pct ?? -6.5);
  const closeStopPct = hasAtr
    ? -Number(Math.min(Number(c523.close_max_pct || 4.5), Math.max(Number(c523.close_min_pct || 2.5), rawAtr * Number(c523.close_atr_mult || 0.9))).toFixed(2))
    : Number(c523.fallback_close_pct ?? -3.0);
  const halfPct = isFast ? 2.0 : Number(c523.split_half_pct ?? 4.0);
  const bePct = Number(c523.be_px_pct ?? 0.3);
  const fullPct = isFast ? 4.0 : Number(c523.mech_full_tp_pct ?? 7.0);
  return { nukePct, closeStopPct, halfPct, bePct, fullPct, atrPct: hasAtr ? Number(rawAtr.toFixed(2)) : null, isAdaptive: hasAtr };
}

function isPromoted2B(row) {
  if (!row) return false;
  if (Boolean(row.promoted_2b)) return true;
  if (Number(row.board_cnt || 0) >= 2 && String(row.fl_line || "").includes("P1")) return true;
  if (Number(row.zt_cnt3 || 0) >= 2 && String(row.group || "").includes("首板")) return true;
  return false;
}

/* 分阶段四源校准暗盘洗盘豁免与诱多排雷双轨引擎（保留函数名对齐 audit_ssot.py 第8关） */
function evalLwDualTrackJs(qt, row, isDipBuyStage = false) {
  const sr = getStrategyRules();
  const nf = (sr && sr.lw_noise_filter) || {};
  const exemptOn = nf.dip_wash_exempt_enabled !== false;
  const calDarkWan = Number((qt && qt.calDarkWan) ?? (row && row.lw_3layer && row.lw_3layer.ap_wan) ?? 0);
  const mingWan = Number((qt && qt.mingWan) ?? (row && row.lw_3layer && row.lw_3layer.mp_wan) ?? 0);
  const chg = Number((qt && qt.chg) ?? (row && row.change_pct) ?? 0);
  const outerR = Number((qt && qt.outerRatio) ?? 50);

  // 明拉暗砸诱多红牌：明盘大额拉升而校准暗盘巨额出逃
  if (!(qt && qt.isLimitUpSealed) && chg < 9.5 && mingWan >= 2500 && calDarkWan <= -2200 && (calDarkWan - mingWan) <= -5000) {
    return { tier: "red", exempt: false, label: "🚨明拉暗砸诱多", detail: `明盘+${Math.round(mingWan)}万 / 校准暗盘${Math.round(calDarkWan)}万，主力借拉高派发` };
  }
  // 明洗暗吸真拆单夺冠
  if (calDarkWan >= 800 && mingWan <= 0 && outerR >= 51.5) {
    return { tier: "crown", exempt: true, label: "👑明洗暗吸拆单", detail: `明盘洗盘${Math.round(mingWan)}万 / 暗盘净吸+${Math.round(calDarkWan)}万` };
  }
  // T+1 / T+2 水下浅绿缩量洗盘豁免
  if (exemptOn && isDipBuyStage && chg <= 0.5 && chg >= -3.8 && calDarkWan >= -1200 && outerR >= 47.5) {
    return { tier: "wash_exempt", exempt: true, label: "🛡️水下洗盘豁免", detail: `水下浅绿缩量回踩（校准暗盘${Math.round(calDarkWan)}万未恐慌），享受T+1/T+2洗盘豁免` };
  }
  if (calDarkWan <= -3500 && chg < 0) {
    return { tier: "red", exempt: false, label: "🚨水下暗盘出逃", detail: `校准暗盘净流出${Math.round(calDarkWan)}万且股价走弱` };
  }
  return {
    tier: calDarkWan >= 300 ? "green" : "neutral",
    exempt: false,
    label: calDarkWan >= 300 ? "🔴四源资金净流入" : "⚪资金中性平衡",
    detail: `明盘${mingWan >= 0 ? "+" : ""}${Math.round(mingWan)}万 · 校准暗盘${calDarkWan >= 0 ? "+" : ""}${Math.round(calDarkWan)}万`
  };
}

/* 一策一尺推荐退出纪律解析（FAST_T1 / SW2_MA5_H35 / SW3_MA5_H35） */
function getRecommendedExitTrackV50(code) {
  const c = normalizeCode6(code);
  const h = V49.holdingsMap[c];
  if (h && !h.sold && h.exit_track) return String(h.exit_track);
  const row = findRowByCodeV49(c);
  if (row && String(row.pool_cohort || "") === "T2_WASH_BACKUP") return "SW2_MA5_H35";
  if (row && detectCohortV49(row) === "T1_TODAY" && detectThreeLineKeyV49(row) === "P1_ZT_LOW") {
    const v51 = (typeof getV51UnifiedSsot === "function") ? getV51UnifiedSsot() : {};
    const g60 = Number(row.gain_60d ?? row.g60 ?? 0);
    const lowMaxG60 = Number(v51.pos_tier_low_max_g60 ?? 15.0);
    const hiMin = Number(v51.p1_high_open_min_pct ?? 1.0);
    const hiMax = Number(v51.p1_high_open_max_pct ?? 5.5);
    const qt = V49.liveQt[c] || {};
    const prevC = Number(row.fl_signal_close || row.sys2_signal_close || row.prev_close || qt.prevClose || 0);
    const openPx = Number(qt.open || row.open || 0);
    const openPct = (prevC > 0 && openPx > 0) ? ((openPx - prevC) / prevC) * 100 : Number(row.day_open_pct ?? 0);
    if (g60 < lowMaxG60 && openPct >= hiMin && openPct <= hiMax) return "FAST_T1";
  }
  return "SW3_MA5_H35";
}

function formatExitTrackShortV50(trackId) {
  if (trackId === "FAST_T1") return "FAST_T1次日快刀";
  if (trackId === "SW2_MA5_H35") return "SW2两日快转";
  return "SW3三日卖半";
}

/* 实盘持仓 SW3 / SW2 / FAST_T1 机械退出与破均线风控引擎 */
function evalHoldingGuardV278(code, holdObj, qt, row) {
  const h = holdObj || V49.holdingsMap[code];
  if (!h || !(Number(h.hold_cost) > 0)) return null;
  const cost = Number(h.hold_cost);
  const px = Number((qt && qt.price) || (row && row.price) || cost);
  const openPx = Number((qt && qt.open) || (row && row.day_open) || px);
  const prevClose = Number((qt && qt.prevClose) || (row && row.prev_close) || cost);
  const vwap = Number((qt && qt.vwap) || (row && row.live_vwap) || px);
  const pnlPct = ((px - cost) / cost) * 100;
  const openChg = prevClose > 0 ? ((openPx - prevClose) / prevClose) * 100 : 0;
  const dropFromOpen = openPx > 0 ? ((px - openPx) / openPx) * 100 : 0;
  const halfDone = Number(h.hold_half_sell_px || 0) > 0;
  const vg = getVwapGuardRule();
  const pr = getPoolRule((row && row.fl_line) || "P2_GAP_K3");
  const exitTrack = (h && h.exit_track) || getRecommendedExitTrackV50(code);
  const bj = getBjNow();
  const board = classifyStockBoardV49(code, (qt && qt.name) || (row && row.name) || h.name);
  const ztPx = prevClose > 0 ? Number((prevClose * (1 + board.limitPct / 100)).toFixed(2)) : 0;
  const isSealedZt = ztPx > 0 && px >= ztPx - 0.01;

  const isFastT1 = exitTrack === "FAST_T1";
  const isSw2 = exitTrack === "SW2_MA5_H35";
  const ep523 = getV523AtrExitPcts(row, exitTrack);
  const halfPx = Number((cost * (1 + ep523.halfPct / 100)).toFixed(2));
  const fullPx = Number((cost * (1 + ep523.fullPct / 100)).toFixed(2));
  const stopPx = halfDone ? Number((cost * (1 + ep523.bePct / 100)).toFixed(2)) : Number((cost * (1 + ep523.nukePct / 100)).toFixed(2));
  const tailStopPx = Number((cost * (1 + ep523.closeStopPct / 100)).toFixed(2));

  let level = "HOLD_SAFE";
  let badge = "🛡️持仓安全";
  let actionCn = isFastT1
    ? `⚡FAST_T1次日快刀：竞价>=+2%(${halfPx.toFixed(2)})可直跑，盘中冲+4%(${fullPx.toFixed(2)})全清，次日尾盘未涨停清仓，破${ep523.closeStopPct.toFixed(1)}%尾盘砍`
    : (halfDone
      ? `🔥已卖半锁利(保本线 ${stopPx.toFixed(2)} / +0.3%)，余半取消+7%封顶滚大肉：涨停绝不卖，高点回撤4.5%或尾盘破5日线移动止盈`
      : `${isSw2 ? "SW2两日启动·" : ""}守ATR核线 ${stopPx.toFixed(2)}(${ep523.nukePct.toFixed(1)}%)，冲 ${halfPx.toFixed(2)}(+${ep523.halfPct.toFixed(1)}%) 卖半抬保本，余半不封顶滚大肉`);

  // 1) 硬雷一票避险（即使 T+0 当日不可卖也提示风险避险）
  const swanTxt = String((row && row.black_swan) || (row && (row.bad_red_reasons || []).join(" ")) || "");
  if (swanTxt && HARD_BLACK_SWAN_RE_V49.test(swanTxt)) {
    return { level: "URGENT_SELL", badge: "☠️硬雷立即避险", actionCn: `命中硬黑天鹅(${swanTxt.slice(0, 22)})，无条件反抽离场`, pnlPct, cost, halfPx, fullPx, stopPx, pr };
  }
  // 1b) T+0 买入当日锁仓保护（A股当日买入不可卖出，严禁乱报今日必卖警报）
  if (h.hold_date && h.hold_date === bj.ymd) {
    const lwT0 = evalLwDualTrackJs(qt, row, false);
    if (px < vwap * 0.996 && lwT0.tier === "red") {
      return { level: "WARN_FLOW", badge: "🟠T+0破均暗盘流出(禁补仓)", actionCn: `今日新仓(${cost.toFixed(2)})破均价线(${vwap.toFixed(2)})且${lwT0.label}；T+0不可卖出，严禁补仓摊平，明早严盯低开破位纪律`, pnlPct, cost, halfPx, fullPx, stopPx, pr };
    }
    if (isSealedZt) {
      return { level: "HOLD_ZT", badge: "🔥T+0封板锁仓", actionCn: `今日新仓已封涨停(${px.toFixed(2)})，锁仓享受溢价，明日开盘按纪律执行`, pnlPct, cost, halfPx, fullPx, stopPx, pr };
    }
    return { level: "HOLD_SAFE", badge: "🛡️T+0当日锁仓(明日可执行卖点)", actionCn: `A股T+0规则当日买入不可卖；明日执行参考：止损${stopPx.toFixed(2)}(${ep523.nukePct.toFixed(1)}%) / ${isFastT1 ? `快刀+2%=${halfPx.toFixed(2)} / +4%=${fullPx.toFixed(2)}` : `卖半+${ep523.halfPct.toFixed(1)}%=${halfPx.toFixed(2)} / 全清+7%=${fullPx.toFixed(2)}`}`, pnlPct, cost, halfPx, fullPx, stopPx, pr };
  }
  // 2) 盘中 ATR 自适应核线（或卖半后破 +0.3% 保本线）
  if (halfDone && px <= stopPx) {
    return { level: "URGENT_SELL", badge: "🚨破+0.3%保本清余仓", actionCn: `已卖半余仓回破保本价 ${stopPx.toFixed(2)}，机械止盈余仓绝不坐过山车`, pnlPct, cost, halfPx, fullPx, stopPx, pr };
  }
  if (!halfDone && pnlPct <= ep523.nukePct) {
    return { level: "URGENT_SELL", badge: `🚨触${ep523.nukePct.toFixed(1)}%ATR核损`, actionCn: `现价跌破ATR自适应核线${ep523.nukePct.toFixed(1)}%(${stopPx.toFixed(2)})，无条件机械止损保本金`, pnlPct, cost, halfPx, fullPx, stopPx, pr };
  }
  // 3) 低开 <-3.0% 且跌破开盘价 -0.5% 提前砍
  if (openChg <= -3.0 && dropFromOpen <= -0.5 && px < vwap) {
    return { level: "URGENT_SELL", badge: "🚨恶劣低开破开盘砍", actionCn: `低开${openChg.toFixed(1)}%且破开盘-0.5%未站均价线(${vwap.toFixed(2)})，按${isFastT1 ? "FAST_T1" : (isSw2 ? "SW2" : "SW3")}纪律提前止损`, pnlPct, cost, halfPx, fullPx, stopPx, pr };
  }
  // 4) 14:48+ 尾盘收破 ATR 自适应收盘防守线机械砍
  const tailChkHm = (vg.tail_check_hm && vg.tail_check_hm < "14:48") ? vg.tail_check_hm : "14:48";
  if (bj.hm >= tailChkHm && bj.hm <= "15:05" && pnlPct <= ep523.closeStopPct) {
    return { level: "URGENT_SELL", badge: `🚨尾盘破${ep523.closeStopPct.toFixed(1)}%ATR砍`, actionCn: `尾盘(${bj.hm})浮亏${pnlPct.toFixed(2)}%破${ep523.closeStopPct.toFixed(1)}%防守线(${tailStopPx.toFixed(2)})，机械出局不隔夜`, pnlPct, cost, halfPx, fullPx, stopPx, pr };
  }
  if (isSealedZt) {
    return { level: "HOLD_ZT", badge: "🔥封死涨停锁仓格局", actionCn: `已封涨停(${px.toFixed(2)})锁仓享受溢价，一旦炸板且跌破均价线立即兑现`, pnlPct, cost, halfPx, fullPx, stopPx, pr };
  }
  if (isFastT1) {
    if (pnlPct >= 4.0) {
      return { level: "TAKE_PROFIT_FULL", badge: "💰FAST_T1达+4%全清", actionCn: `浮盈+${pnlPct.toFixed(2)}%已达FAST_T1目标(${fullPx.toFixed(2)})且未封板，次日快刀全清落袋`, pnlPct, cost, halfPx, fullPx, stopPx, pr };
    }
    if (bj.hm >= "09:25" && bj.hm <= "09:35" && pnlPct >= 2.0) {
      return { level: "TAKE_PROFIT_FULL", badge: "⚡FAST_T1竞价+2%快跑", actionCn: `竞价窗口浮盈+${pnlPct.toFixed(2)}%达到+2.0%(${halfPx.toFixed(2)})，按FAST_T1次日快刀直接止盈`, pnlPct, cost, halfPx, fullPx, stopPx, pr };
    }
    if (h.hold_date && h.hold_date < bj.ymd && bj.hm >= "14:48" && bj.hm <= "15:05") {
      return { level: "TAKE_PROFIT_FULL", badge: "⏰FAST_T1次日收盘清仓", actionCn: `FAST_T1持仓已到次日尾盘且未封涨停，按纪律机械清仓腾槽`, pnlPct, cost, halfPx, fullPx, stopPx, pr };
    }
  } else {
    // V53.7 留半不封顶滚大肉（6年IS/OOS双段实证 · 收益翻倍/PF4.0/大肉暴增25倍）：
    // 5) 未卖半前冲 +4.0% 立即卖半抬 +0.3% 保本；已卖半后取消 +7% 封顶，涨停绝不卖，自高点回撤 4.5% 移动止盈！
    const _peakHoldPx = Math.max(Number(h.hold_peak_px || 0), px, cost);
    const _peakGainPct = cost > 0 ? ((_peakHoldPx - cost) / cost) * 100 : pnlPct;
    const _ddFromPeakPct = _peakHoldPx > 0 ? ((px - _peakHoldPx) / _peakHoldPx) * 100 : 0;
    if (!halfDone && pnlPct >= ep523.halfPct) {
      return { level: "TAKE_PROFIT_HALF", badge: `🟡达+${ep523.halfPct.toFixed(1)}%卖半抬保本`, actionCn: `浮盈+${pnlPct.toFixed(2)}%已达${halfPx.toFixed(2)}，立即卖出一半并将余仓止损抬至${(cost * 1.003).toFixed(2)}，余半取消+7%封顶坐主升浪！`, pnlPct, cost, halfPx, fullPx, stopPx, pr };
    }
    if (halfDone && _peakGainPct >= 7.0 && _ddFromPeakPct <= -4.5) {
      return { level: "TAKE_PROFIT_FULL", badge: "💰余半移动止盈全清", actionCn: `余半曾冲高至${_peakHoldPx.toFixed(2)}(+${_peakGainPct.toFixed(1)}%)，现自高点回撤${_ddFromPeakPct.toFixed(1)}%触-4.5%移动止盈线，全清落袋大肉！`, pnlPct, cost, halfPx, fullPx, stopPx, pr };
    }
    if (halfDone && pnlPct >= 7.0) {
      const _trailPx = Number((_peakHoldPx * 0.955).toFixed(2));
      return { level: "HOLD_SAFE", badge: `🚀余半坐浪+${pnlPct.toFixed(1)}%(不封顶)`, actionCn: `已卖半保本，余半正在吃大肉(高点${_peakHoldPx.toFixed(2)})！不封顶格局：涨停不卖，跌破移动止盈${_trailPx.toFixed(2)}(回撤4.5%)或尾盘破5日线再清！`, pnlPct, cost, halfPx, fullPx, stopPx, pr };
    }
    // 6b) 尾盘跌破5日均线离场（对齐 hold_monitor.py SW3_BREAK_MA5_TAIL）
    const ma5Px = Number((row && row.ma5) || (ANCHOR_MAP[code] && ANCHOR_MAP[code].ma5) || 0);
    if (ma5Px > 0 && px < ma5Px * 0.998 && bj.hm >= "14:48" && bj.hm <= "15:05") {
      return { level: "URGENT_SELL", badge: "📉尾盘破5日线离场", actionCn: `尾盘现价(${px.toFixed(2)})有效跌破5日均线(${ma5Px.toFixed(2)})，趋势支撑走弱果断离场腾槽`, pnlPct, cost, halfPx, fullPx, stopPx, pr };
    }
    // 6c) 满周期尾盘清仓腾槽（SW2=2个交易日 / SW3=3个交易日，跳过周末近似估算）
    if (h.hold_date && h.hold_date < bj.ymd && bj.hm >= "14:40" && bj.hm <= "15:05") {
      let _td = 0;
      const _dCur = new Date(`${h.hold_date}T00:00:00Z`);
      const _dEnd = new Date(`${bj.ymd}T00:00:00Z`);
      while (_dCur < _dEnd && _td < 30) {
        _dCur.setUTCDate(_dCur.getUTCDate() + 1);
        const _wd = _dCur.getUTCDay();
        if (_wd !== 0 && _wd !== 6) _td++;
      }
      const _maxD = isSw2 ? 2 : 3;
      if (_td >= _maxD) {
        return { level: "TAKE_PROFIT_FULL", badge: `⏰满${_td}/${_maxD}日尾盘清仓腾槽`, actionCn: `已满${isSw2 ? "SW2" : "SW3"} ${ _maxD }日快周转周期且未封涨停，14:55前清仓腾出黄金槽位`, pnlPct, cost, halfPx, fullPx, stopPx, pr };
      }
    }
  }
  // 7) 破分时均价线 + 四源暗盘出逃预警
  const lw = evalLwDualTrackJs(qt, row, false);
  if (px < vwap * 0.994 && lw.tier === "red") {
    level = "WARN_FLOW";
    badge = "⚠️破均线且暗盘流出";
    actionCn = `现价弱于均价线(${vwap.toFixed(2)})且${lw.label}，反抽均价线无量优先减仓防守`;
  }
  return { level, badge, actionCn, pnlPct, cost, halfPx, fullPx, stopPx, pr };
}

/* 三线 T+1 竞价/开盘买点与今明严格分舱判定（对齐 audit_ssot.py 第5/8关 + 6年新实证阈值） */
function getOpenDecisionBreakdown(code, row, qt) {
  const c = normalizeCode6(code);
  const lineKey = detectThreeLineKeyV49(row);
  const pr = getPoolRule(lineKey || "P2_GAP_K3");
  const bj = getBjNow();
  const sch = getPickAndPrepScheduleV51(bj);
  const cohort = detectCohortV49(row);
  const cutoffHm = lineKey === "P1_ZT_LOW" ? "10:15" : "10:30";
  const anc = ANCHOR_MAP[c] || {};
  const prevC = Number((row && (row.fl_signal_close || row.sys2_signal_close || row.prev_close)) || (qt && qt.prevClose) || anc.c || 0);
  const px = Number((qt && qt.price) || (row && row.price) || 0);
  const chg = prevC > 0 && px > 0 ? ((px - prevC) / prevC) * 100 : Number((qt && qt.chg) || 0);
  const buyLo = Number(pr.buy_lo_pct ?? (lineKey === "P1_ZT_LOW" ? -2.5 : -3.5));
  const buyHi = Number(pr.buy_hi_pct ?? (lineKey === "P1_ZT_LOW" ? -1.0 : 0.0));
  const buyBandLoPx = prevC > 0 ? Number((prevC * (1 + buyLo / 100)).toFixed(2)) : 0;
  const buyBandHiPx = prevC > 0 ? Number((prevC * (1 + buyHi / 100)).toFixed(2)) : 0;
  const ov05 = Number((row && ((row.deep_audit && row.deep_audit.ov_0_5_pct) ?? row.ov05_pct)) ?? anc.ov05 ?? 99);
  const g60 = Number((row && (row.gain60 ?? (row.deep_audit && row.deep_audit.gain60))) ?? anc.g60 ?? 0);
  const lightsN = Number((row && row.lights) || 0);

  if (cohort === "T0_NEXT") {
    const _exMd = String((row && row.exec_date) || "").slice(5, 10);
    return {
      allowTodayBuy: false,
      codeTag: "LOCKED_T0_TOMORROW",
      orderMode: "NO_BUY",
      buyBandLoPx,
      buyBandHiPx,
      confirmPx: 0,
      shortBadge: _exMd ? `🔒备战${_exMd}` : "🔒次日备战",
      reasonCn: `今日新选T0备战票（买带 ${buyBandLoPx > 0 ? buyBandLoPx.toFixed(2) + "~" + buyBandHiPx.toFixed(2) : `${buyLo}%~${buyHi}%`}），严禁今日盘中提前买，锁定${_exMd || "次一交易日"} 09:25 核验入带。`
    };
  }

  const v51Pre = getV51CombatSsot();
  const _midMaxPre = Number(v51Pre.pos_tier_mid_max_g60 ?? 35.0);
  const _p3BanPre = Number(v51Pre.p3_high_pos_ban_g60 ?? 35.0);
  const _p3LMaxPre = Number(v51Pre.p3_lights_max ?? 4);
  if (sch.isPreOpenWorkday && cohort === "T1_TODAY") {
    if (lineKey === "P1_ZT_LOW" && g60 >= _midMaxPre) {
      return {
        allowTodayBuy: false, codeTag: "HIGH_POS_P1_BAN", orderMode: "NO_BUY",
        buyBandLoPx, buyBandHiPx, confirmPx: 0,
        shortBadge: "🚫高位首板弃(大面32%)",
        reasonCn: `近60日涨幅${g60.toFixed(1)}%≥${_midMaxPre.toFixed(0)}%，6年高位首板大面率32.2%/PF仅0.76，按新选股条件直接弃买。`
      };
    }
    if (lineKey === "P4_QUAD_K3" && g60 >= _p3BanPre) {
      return {
        allowTodayBuy: false, codeTag: "P3_HIGH_POS_BAN", orderMode: "NO_BUY",
        buyBandLoPx, buyBandHiPx, confirmPx: 0,
        shortBadge: "🚫高位P3弃(大面28%)",
        reasonCn: `P3近60日涨幅${g60.toFixed(1)}%≥${_p3BanPre.toFixed(0)}%，6年实测大面率28.0%/IS PF仅0.97，按V51.2提纯纪律弃买。`
      };
    }
    if (lineKey === "P4_QUAD_K3" && lightsN > _p3LMaxPre) {
      return {
        allowTodayBuy: false, codeTag: "P3_OVERHEAT_LIGHTS_BAN", orderMode: "NO_BUY",
        buyBandLoPx, buyBandHiPx, confirmPx: 0,
        shortBadge: "⚪P3满灯过热弃(PF0.81)",
        reasonCn: `P3亮${lightsN}灯（5~6灯满灯过热6年PF仅0.81/大面20.6%），按新选股条件仅做3~4灯起势，满灯弃买。`
      };
    }
    return {
      allowTodayBuy: false,
      codeTag: "PRE_OPEN_WAIT",
      orderMode: "WAIT_AUCTION",
      buyBandLoPx,
      buyBandHiPx,
      confirmPx: 0,
      shortBadge: "⏳今日09:25备战",
      reasonCn: `${sch.pickLabel}严选，今日(${bj.ymd.slice(5)})尚未开盘（买带 ${buyBandLoPx > 0 ? buyBandLoPx.toFixed(2) + "~" + buyBandHiPx.toFixed(2) : `${buyLo}%~${buyHi}%`}），等待 09:25 集合竞价落定后按方案B/高开确认执行。`
    };
  }

  const openPx = Number((qt && qt.open) || (row && row.open) || 0);
  const openPct = (prevC > 0 && openPx > 0) ? ((openPx - prevC) / prevC) * 100 : chg;
  if (chg >= 9.5 || (qt && qt.isLimitUpSealed)) {
    const _wasP1HighOpen = (lineKey === "P1_ZT_LOW" && openPct >= 1.0 && openPct <= 5.5);
    return {
      allowTodayBuy: false,
      codeTag: "LIMIT_UP_SEALED",
      orderMode: "NO_BUY",
      buyBandLoPx,
      buyBandHiPx,
      confirmPx: 0,
      shortBadge: "🚀已封涨停(勿追)",
      reasonCn: _wasP1HighOpen
        ? `当前已封涨停(+${chg.toFixed(2)}%)，今日早盘高开+${openPct.toFixed(2)}%符合低位温热高开接力路径；现已封板不追买。`
        : `当前已封涨停(+${chg.toFixed(2)}%)，今日已错失买点不追板。`
    };
  }
  if (openPct > 0.5 && chg <= 0.0) {
    return {
      allowTodayBuy: false, codeTag: "RED_OPEN_JUMP_BAN", orderMode: "NO_BUY",
      buyBandLoPx, buyBandHiPx, confirmPx: 0,
      shortBadge: "🔴高开跳水禁接",
      reasonCn: `09:25红开+${openPct.toFixed(2)}%后盘中砸绿至${chg.toFixed(2)}%，严禁跳水接刀(6年OOS PF仅0.38~0.56)`
    };
  }
  const v51 = getV51CombatSsot();
  const _lowMax51 = Number(v51.pos_tier_low_max_g60 ?? 15.0);
  const _midMax51 = Number(v51.pos_tier_mid_max_g60 ?? 35.0);
  const _ovLight51 = Number(v51.ov05_light_max ?? 15.0);
  const _p3BanG60 = Number(v51.p3_high_pos_ban_g60 ?? 35.0);
  const _p3LightsMax = Number(v51.p3_lights_max ?? 4);
  const _p1ZtMin = Number(v51.p1_warm_zt_min ?? 45);
  const _p1DtMax = Number(v51.p1_warm_dt_max ?? 15);
  const _p1HoMin = Number(v51.p1_high_open_min_pct ?? 1.0);
  const _p1HoMax = Number(v51.p1_high_open_max_pct ?? 5.5);
  const _p1CfMult = Number(v51.p1_confirm_mult ?? 1.015);
  const _p1CfMaxChg = Number(v51.p1_confirm_max_chg_pct ?? 6.2);
  const _p1RelayStart = String(v51.p1_relay_start_hm || "09:35");
  const _hoOuterMin = Number(v51.high_open_outer_min ?? 52.0);
  const _planBEnd = String(v51.plan_b_golden_end_hm || "09:45");
  const _vdHm = String(v51.vol_dump_lock_hm || "09:32");
  const _vdVr = Number(v51.vol_dump_vr_min ?? 1.8);
  const _vdVwR = Number(v51.vol_dump_vwap_ratio ?? 0.996);
  const _vdOut = Number(v51.vol_dump_outer_max ?? 50.0);

  if (lineKey === "P1_ZT_LOW" && g60 >= _midMax51) {
    return {
      allowTodayBuy: false, codeTag: "HIGH_POS_P1_BAN", orderMode: "NO_BUY",
      buyBandLoPx, buyBandHiPx, confirmPx: 0,
      shortBadge: "🚫高位首板弃(大面32%)",
      reasonCn: `近60日涨幅${g60.toFixed(1)}%≥${_midMax51.toFixed(0)}%，6年高位首板大面率32.2%/PF仅0.76，按新选股条件直接弃买。`
    };
  }
  if (lineKey === "P4_QUAD_K3" && g60 >= _p3BanG60) {
    return {
      allowTodayBuy: false, codeTag: "P3_HIGH_POS_BAN", orderMode: "NO_BUY",
      buyBandLoPx, buyBandHiPx, confirmPx: 0,
      shortBadge: "🚫高位P3弃(大面28%)",
      reasonCn: `P3近60日涨幅${g60.toFixed(1)}%≥${_p3BanG60.toFixed(0)}%，6年实测大面率28.0%/IS PF仅0.97，按V51.2提纯纪律弃买。`
    };
  }
  if (lineKey === "P4_QUAD_K3" && lightsN > _p3LightsMax) {
    return {
      allowTodayBuy: false, codeTag: "P3_OVERHEAT_LIGHTS_BAN", orderMode: "NO_BUY",
      buyBandLoPx, buyBandHiPx, confirmPx: 0,
      shortBadge: "⚪P3满灯过热弃(PF0.81)",
      reasonCn: `P3亮${lightsN}灯（5~6灯满灯过热6年PF仅0.81/大面20.6%），按新选股条件仅做3~4灯起势，满灯弃买。`
    };
  }

  // V51.2 P1 纯首板温热/强市低位高开合法接力口（全参数直读 v51_unified_combat_ssot）
  if (lineKey === "P1_ZT_LOW" && openPct >= _p1HoMin && openPct <= _p1HoMax && chg > 0.5) {
    const e3 = (STATE && STATE.e3_emotion_gate) || {};
    const mb = (STATE && STATE.market_breadth) || {};
    const _ztC = Number(e3.zt_cnt ?? mb.zt_cnt ?? mb.limit_up_cnt ?? 0);
    const _dtC = Number(e3.dt_cnt ?? mb.dt_cnt ?? mb.limit_down_cnt ?? 0);
    const _allowBuy = (e3.allow_buy !== false);
    const _dow = new Date(Date.now() + 8 * 3600000).getUTCDay(); // 1..4 = Mon..Thu
    const _lowP1 = Number((qt && qt.low) || 0);
    const _touchedZero = (_lowP1 > 0 && prevC > 0 && _lowP1 <= prevC * 1.0005);
    if (_touchedZero) {
      return {
        allowTodayBuy: false, codeTag: "RED_OPEN_JUMP_BAN", orderMode: "NO_BUY",
        buyBandLoPx, buyBandHiPx, confirmPx: 0,
        shortBadge: "🔴高开跳水禁接",
        reasonCn: `高开+${openPct.toFixed(2)}%后盘中已回踩至0%昨收(${prevC.toFixed(2)})，触发当日拉黑禁接(6年PF仅0.56)`
      };
    }
    if (_allowBuy && _ztC >= _p1ZtMin && _dtC < _p1DtMax && g60 < _lowMax51 && ov05 <= _ovLight51 && chg <= _p1CfMaxChg) {
      const _confirmPx = openPx > 0 ? Number((openPx * _p1CfMult).toFixed(2)) : 0;
      const _cfPctLbl = `+${((_p1CfMult - 1) * 100).toFixed(1)}%`;
      if (_dow === 5) {
        return {
          allowTodayBuy: false,
          codeTag: "P1_STRONG_HIGH_OPEN_WAIT",
          orderMode: "COND_CONFIRM",
          buyBandLoPx, buyBandHiPx, confirmPx: _confirmPx,
          shortBadge: "🟡周五高开观察",
          reasonCn: `周五温热低位高开(+${openPct.toFixed(2)}%)：6年测试周一~周四高开${_cfPctLbl}确认OOS胜率74.6%/PF3.65/大面13.6%，周五样本偏少仅轻仓观察或等P2尾盘窗`
        };
      }
      const _vwapP1 = Number((qt && qt.vwap) || 0);
      const _outerP1 = Number((qt && qt.outerRatio) ?? 50);
      const _p1TimeReady = (bj.hm >= _p1RelayStart || bj.hm < "09:25" || bj.hm >= "15:00");
      const _p1FlowOk = (_vwapP1 <= 0 || px >= _vwapP1 * 0.998) && _outerP1 >= _hoOuterMin;
      if (_confirmPx > 0 && px >= _confirmPx && _p1TimeReady && _p1FlowOk) {
        return {
          allowTodayBuy: true,
          codeTag: "P1_HIGH_OPEN_RELAY",
          orderMode: "DIRECT_NOW",
          buyBandLoPx, buyBandHiPx, confirmPx: _confirmPx,
          shortBadge: `🔥P1破${_cfPctLbl}确认可买`,
          reasonCn: `P1高开(+${openPct.toFixed(2)}%)已过${_p1RelayStart}体检：稳站均价黄线+外盘${_outerP1.toFixed(0)}%(>=${_hoOuterMin.toFixed(0)}%)且突破确认价${_confirmPx.toFixed(2)}(open×${_p1CfMult.toFixed(3)})，6年OOS胜88.1%/PF7.95/大面5.6%(低位)`
        };
      }
      return {
        allowTodayBuy: false,
        codeTag: "P1_STRONG_HIGH_OPEN_WAIT",
        orderMode: "COND_CONFIRM",
        buyBandLoPx, buyBandHiPx, confirmPx: _confirmPx,
        shortBadge: `⚡高开设${_cfPctLbl}条件单`,
        reasonCn: `P1温热低位高开(+${openPct.toFixed(2)}%)取消09:25盲买，须${_p1RelayStart}后站稳均价黄线+外盘>=${_hoOuterMin.toFixed(0)}%并触及确认价${_confirmPx.toFixed(2)}(open×${_p1CfMult.toFixed(3)})再买；砸回0%立即取消`
      };
    }
  }
  if (chg > 0.5) {
    return {
      allowTodayBuy: false, codeTag: "RED_OPEN_ABANDON", orderMode: "NO_BUY",
      buyBandLoPx, buyBandHiPx, confirmPx: 0,
      shortBadge: "🚫红开>+0.5%弃接",
      reasonCn: `涨幅+${chg.toFixed(2)}%超出+0.5%禁接红线，纪律弃买防追高吃面`
    };
  }
  if (bj.hm >= "14:35" && bj.hm <= "14:44") {
    return {
      allowTodayBuy: false, codeTag: "TAIL_1435_SNEAK_BAN", orderMode: "NO_BUY",
      buyBandLoPx, buyBandHiPx, confirmPx: 0,
      shortBadge: "🔒14:35禁偷袭",
      reasonCn: "14:35~14:44尾盘偷袭禁区，屏蔽假突破脉冲，P2缩量窗须等14:45后"
    };
  }
  const _p2TailLoHm = String(v51.p2_tail_start_hm || "14:45");
  const _p2TailHiHm = String(v51.p2_tail_end_hm || "14:56");
  const _p2TailChgLo = Number(v51.p2_tail_chg_min_pct ?? -4.0);
  const _p2TailChgHi = Number(v51.p2_tail_chg_max_pct ?? 0.0);
  if (lineKey === "P2_GAP_K3" && bj.hm >= _p2TailLoHm && bj.hm <= _p2TailHiHm) {
    const ma10Px = Number((row && row.ma10) || anc.ma10 || 0);
    if (ov05 <= _ovLight51 && chg >= _p2TailChgLo && chg <= _p2TailChgHi && (ma10Px <= 0 || px >= ma10Px * 0.995)) {
      return {
        allowTodayBuy: true, codeTag: "P2_TAIL_SHRINK_WIN", orderMode: "TAIL_P2",
        buyBandLoPx, buyBandHiPx, confirmPx: 0,
        shortBadge: "🟢P2尾盘守MA10买",
        reasonCn: `${_p2TailLoHm}~${_p2TailHiHm} P2轻套(ov${ov05.toFixed(1)}%)缩量绿盘(${chg.toFixed(2)}%)稳守MA10(${ma10Px > 0 ? ma10Px.toFixed(2) : "--"})黄金窗(OOS胜69.6%/PF2.88/大面仅3.4%)`
      };
    }
  }
  if (bj.hm > cutoffHm && bj.hm < "15:00") {
    return {
      allowTodayBuy: false, codeTag: "CLOCK_LOCKED", orderMode: "NO_BUY",
      buyBandLoPx, buyBandHiPx, confirmPx: 0,
      shortBadge: `⏰${cutoffHm}已关窗`,
      reasonCn: `已过${cutoffHm}买点时钟锁，午后死水回踩一律撤单不接`
    };
  }
  // V50.0 6年实证最优选：放量破均出货锁（量比>=1.8[含首波记忆] & 现价<均价×0.996 & 外盘<50%，09:32起生效；反包站稳均线且外盘>=52%自动解锁）
  const _vrNowV50 = Number((qt && (qt.vr || qt.volRatio)) || (row && row.vol_ratio) || 0);
  if (_vrNowV50 > 0) {
    const _prevPk = Number(V49.volRatioPeakMap[code] || 0);
    if (_vrNowV50 > _prevPk) V49.volRatioPeakMap[code] = _vrNowV50;
  }
  const _vrEffV50 = Math.max(_vrNowV50, Number(V49.volRatioPeakMap[code] || 0));
  const _vwapV50 = Number((qt && qt.vwap) || 0);
  const _outerV50 = Number((qt && qt.outerRatio) ?? 50);
  if (bj.hm >= _vdHm && _vrEffV50 >= _vdVr && _vwapV50 > 0 && px > 0 && px < _vwapV50 * _vdVwR && _outerV50 < _vdOut) {
    return {
      allowTodayBuy: false,
      codeTag: "VOL_BREAK_VWAP_LOCK",
      orderMode: "NO_BUY",
      buyBandLoPx, buyBandHiPx, confirmPx: 0,
      shortBadge: "🔴放量破均出货·禁接",
      reasonCn: `触发V50.0放量破均出货锁：量比${_vrEffV50.toFixed(2)}(>=${_vdVr.toFixed(1)}含首波记忆)+压在均价(${_vwapV50.toFixed(2)})下方+外盘${_outerV50.toFixed(0)}%(<${_vdOut.toFixed(0)}%)，被拦样本6年大面25.8%/PF仅0.33；反包站稳均价且外盘>=${_hoOuterMin.toFixed(0)}%自动解锁`
    };
  }
  if (chg >= buyLo && chg <= buyHi + 0.3) {
    if (ov05 > _ovLight51) {
      return {
        allowTodayBuy: false,
        codeTag: "HEAVY_TRAP_DEMOTE",
        orderMode: "WAIT_DIP",
        buyBandLoPx, buyBandHiPx, confirmPx: 0,
        shortBadge: `⚠️近套>${_ovLight51.toFixed(0)}%降级观察`,
        reasonCn: `虽落入[${buyLo}%, ${buyHi}%]价格带，但近0~5%套牢盘${ov05.toFixed(1)}%>${_ovLight51.toFixed(0)}%偏重，按新选股条件降级观察不主攻`
      };
    }
    const _isLateDipStage = (bj.hm > _planBEnd && bj.hm <= cutoffHm);
    if (lineKey === "P1_ZT_LOW") {
      const _p1Pos = classifyPosTierV51(g60);
      return {
        allowTodayBuy: true,
        codeTag: "IN_DIP_BAND",
        orderMode: "DIRECT_NOW",
        buyBandLoPx, buyBandHiPx, confirmPx: 0,
        shortBadge: _p1Pos.tier === "LOW"
          ? (_isLateDipStage ? "🟡P1低位尾段轻仓" : "🟢P1低位水下买")
          : (_isLateDipStage ? "🟡P1中位尾段极轻" : "🟡P1中位水下试错"),
        reasonCn: _p1Pos.tier === "LOW"
          ? `当前${chg.toFixed(2)}%落入P1低位[${buyLo}%, ${buyHi}%]带（6年低位双段胜62.2%/62.3%，PF1.60），支持SW3/FAST_T1`
          : `当前${chg.toFixed(2)}%落入P1中位(${g60.toFixed(1)}%)水下带（6年中位FAST_T1胜50.5%/PF1.09，严禁追高开），仅极轻仓FAST_T1试错`
      };
    }
    if (lineKey === "P4_QUAD_K3") {
      return {
        allowTodayBuy: true,
        codeTag: "IN_DIP_BAND",
        orderMode: "DIRECT_NOW",
        buyBandLoPx, buyBandHiPx, confirmPx: 0,
        shortBadge: _isLateDipStage ? "🟡P3尾段轻仓观察" : "🟡P3轻套控仓买",
        reasonCn: _isLateDipStage
          ? `当前${chg.toFixed(2)}%落入P3带但已过09:25~09:45黄金窗，属09:46~10:30尾段回踩（开盘<=+0.5%且已过放量破均体检），建议减半仓位谨慎买`
          : `当前${chg.toFixed(2)}%落入P3[${buyLo}%, ${buyHi}%]买带且${lightsN || "3~4"}灯·近套${ov05.toFixed(1)}%≤15%，OOS胜62.6%/PF1.29，支持控仓挂买`
      };
    }
    return {
      allowTodayBuy: true,
      codeTag: "IN_DIP_BAND",
      orderMode: "DIRECT_NOW",
      buyBandLoPx, buyBandHiPx, confirmPx: 0,
      shortBadge: _isLateDipStage ? "🟡P2尾段轻仓买" : "🟢P2轻套黄金买",
      reasonCn: _isLateDipStage
        ? `当前${chg.toFixed(2)}%落入P2带但已过09:25~09:45一步到位黄金窗(6年E0回撤-13.8%)，属09:46~10:30尾段回踩（已过红开禁接与放量破均锁），建议轻仓/半仓或等14:45尾盘守MA10窗`
        : `当前${chg.toFixed(2)}%精准落入P2黄金买带[${buyLo}%, ${buyHi}%]且近套${ov05.toFixed(1)}%≤15%，6年OOS胜64.6%/PF1.89(${cutoffHm}前限价直买)`
    };
  }
  if (chg < buyLo) {
    return {
      allowTodayBuy: false, codeTag: "DEEP_BREAK_WAIT", orderMode: "WAIT_DIP",
      buyBandLoPx, buyBandHiPx, confirmPx: 0,
      shortBadge: "⚠️破下沿等企稳",
      reasonCn: `跌幅${chg.toFixed(2)}%深于买带下沿${buyLo}%(${buyBandLoPx > 0 ? buyBandLoPx.toFixed(2) : "--"})，须站回分时均价线且外盘>=52%再看`
    };
  }
  return {
    allowTodayBuy: false, codeTag: "WAIT_DIP", orderMode: "WAIT_DIP",
    buyBandLoPx, buyBandHiPx, confirmPx: 0,
    shortBadge: `⏳挂带${buyLo}%~${buyHi}%等接`,
    reasonCn: `当前${chg.toFixed(2)}%在买带上方，可按带内${buyBandLoPx > 0 ? buyBandLoPx.toFixed(2) + "~" + buyBandHiPx.toFixed(2) : `${buyHi}%`}挂限价单静候回踩，不追价`
  };
}

/* 动态四要素价格尺（对齐P2黄金/P1高开接力/P3轻套/6年S·A猎手真实买价与退出尺） */
function getEffectiveRulerForStock(code) {
  const c = normalizeCode6(code);
  const row = findRowByCodeV49(c);
  const qt = V49.liveQt[c] || {};
  const anc = ANCHOR_MAP[c] || {};
  const hold = V49.holdingsMap[c];
  const board = classifyStockBoardV49(c, qt.name || (row && row.name) || anc.name);
  const px = Number(qt.price || (row && row.price) || anc.c || 0);
  const prevC = Number(qt.prevClose || (row && row.prev_close) || anc.c || px);
  const vwap = Number(qt.vwap || (row && row.live_vwap) || px);
  const ma5 = Number(anc.ma5 || (row && row.ma5_px) || 0);
  const lineKey = detectThreeLineKeyV49(row);
  const pr = getPoolRule(lineKey || "P2_GAP_K3");
  const hRec = V49.hunterArchive && V49.hunterArchive[c];
  const od = lineKey ? getOpenDecisionBreakdown(c, row, qt) : null;
  const recTrack = getRecommendedExitTrackV50(c);
  const isFastT1R = recTrack === "FAST_T1";
  const isSw2R = recTrack === "SW2_MA5_H35";

  // 统一 3.8% 因果压力尺（优先取260日实算/后端/盘前缓存的单一真源）
  const _uc51 = (typeof getUnifiedChipAndResV51 === "function") ? getUnifiedChipAndResV51(c) : null;
  const rawRes = _uc51 ? _uc51.resPx : Number((row && row.deep_audit && row.deep_audit.first_res_px) || anc.res || (row && row.res_price) || 0);
  const causalResPx = rawRes > px * 1.005 ? rawRes : (px > 0 ? Number((px * 1.038).toFixed(2)) : 0);

  const _ep523R = getV523AtrExitPcts(row, recTrack);
  if (hold && Number(hold.hold_cost) > 0 && !hold.sold) {
    const cost = Number(hold.hold_cost);
    const halfDone = Number(hold.hold_half_sell_px || 0) > 0;
    const stopPctH = board.limitPct >= 20 ? -8.5 : (board.isSt ? -4.5 : _ep523R.nukePct);
    const stopPx = halfDone ? Number((cost * 1.003).toFixed(2)) : Number((cost * (1 + stopPctH / 100)).toFixed(2));
    const halfPctH = isFastT1R ? 2.0 : (board.limitPct >= 20 ? 5.0 : _ep523R.halfPct);
    const halfPx = Number((cost * (1 + halfPctH / 100)).toFixed(2));
    const fullPx = isFastT1R
      ? Number((cost * 1.040).toFixed(2))
      : Number((Math.max(cost * (board.limitPct >= 20 ? 1.10 : 1.07), causalResPx || 0)).toFixed(2));
    return {
      isHolding: true,
      board,
      px,
      anchorLabel: "💼 持仓成本锚",
      anchorPx: Number(cost.toFixed(2)),
      anchorSub: px > 0 ? `浮盈 ${(((px - cost) / cost) * 100 >= 0 ? "+" : "") + (((px - cost) / cost) * 100).toFixed(2)}%` : "已记持仓",
      stopLabel: halfDone ? "🛡️ +0.3%保本线" : `🔴 ATR核损(${stopPctH.toFixed(1)}%)`,
      stopPx,
      halfLabel: isFastT1R ? "⚡ +2.0%竞价快跑" : `🟡 +${halfPctH.toFixed(1)}%卖半价`,
      halfPx,
      fullLabel: isFastT1R ? "💰 FAST_T1 +4.0%全清" : `💰 首压/+${board.limitPct >= 20 ? "10" : "7"}%全清${isSw2R ? "(SW2)" : ""}`,
      fullPx,
      isFastT1: isFastT1R
    };
  }

  // 空仓视角：V58.0 修复次日备战票(T0_NEXT)错拿昨收prevC当基准价的Bug！今日新选明早买必须以今日收盘px为基准
  const _cohortR = (typeof detectCohortV49 === "function") ? detectCohortV49(row) : "";
  const _isT0BaseR = Boolean(_cohortR === "T0_NEXT" || (row && String(row.fl_signal_date || "").slice(0, 10) === getBjNow().ymd));
  const baseClose = _isT0BaseR
    ? Number(px || (row && (row.price || row.close || row.fl_signal_close)) || prevC)
    : Number((row && (row.fl_signal_close || row.sys2_signal_close)) || prevC || px);
  const openPx = Number(qt.open || (row && row.open) || 0);
  const scale = board.limitPct === 20 ? 1.35 : (board.limitPct === 30 ? 1.6 : (board.isSt ? 0.65 : 1.0));
  const v51R = getV51CombatSsot();
  const _exCfgR = ((getStrategyRules().four_lines || {}).exits || {})[recTrack] || {};
  const _baseNukePct = _ep523R.isAdaptive ? _ep523R.nukePct : Number(_exCfgR.hard_nuke_pct ?? v51R.empty_hard_nuke_pct ?? -6.5);
  const _baseCloseStopPct = _ep523R.isAdaptive ? _ep523R.closeStopPct : Number(_exCfgR.close_stop_pct ?? v51R.empty_close_stop_pct ?? -3.0);
  const stopPct = _baseNukePct * scale;
  const closeStopPct = _baseCloseStopPct * scale;

  let anchorLabel = "🎯 参考买价";
  let anchorPx = baseClose > 0 ? Number((baseClose * (1 - 2.0 * scale / 100)).toFixed(2)) : 0;
  let anchorSub = "点即复制";

  if (od && (od.codeTag === "P1_HIGH_OPEN_RELAY" || od.codeTag === "P1_STRONG_HIGH_OPEN_WAIT")) {
    anchorPx = od.confirmPx > 0 ? od.confirmPx : (openPx > 0 ? Number(openPx.toFixed(2)) : px);
    anchorLabel = od.codeTag === "P1_HIGH_OPEN_RELAY" ? "🔥 高开确认买价" : "⚡ 条件触发买价";
    anchorSub = "open×1.015 · 破0%昨收弃";
  } else if (od && od.codeTag === "P2_TAIL_SHRINK_WIN") {
    anchorPx = px > 0 ? Number(px.toFixed(2)) : baseClose;
    anchorLabel = "🟢 尾盘低吸买价";
    anchorSub = "14:45~14:56 缩量吸 · 大面3.3%";
  } else if (lineKey) {
    const loPct = Number(pr.buy_lo_pct ?? (lineKey === "P1_ZT_LOW" ? -2.5 : -3.5)) * scale;
    const hiPct = Number(pr.buy_hi_pct ?? (lineKey === "P1_ZT_LOW" ? -1.0 : 0.0)) * scale;
    const loPx = baseClose > 0 ? Number((baseClose * (1 + loPct / 100)).toFixed(2)) : 0;
    const hiPx = baseClose > 0 ? Number((baseClose * (1 + hiPct / 100)).toFixed(2)) : 0;
    anchorPx = (loPx > 0 && hiPx > 0) ? Number(((loPx + hiPx) / 2).toFixed(2)) : 0;
    anchorLabel = lineKey === "P2_GAP_K3"
      ? "👑 P2参考买价"
      : (lineKey === "P4_QUAD_K3" ? "⚡ P3参考买价" : "🟡 P1水下买价");
    anchorSub = (loPx > 0 && hiPx > 0) ? `买带 ${loPx.toFixed(2)}~${hiPx.toFixed(2)}` : "点即复制";
  } else if (hRec && hRec.primaryKey) {
    const pk = hRec.primaryKey;
    if (pk === "H_FIRST_ZT_MA5_DIP") {
      anchorPx = ma5 > 0 ? Number(ma5.toFixed(2)) : (px > 0 ? Number(px.toFixed(2)) : 0);
      anchorLabel = "✅ 回踩MA5买价";
      anchorSub = "守5日线承接吸 · SW3";
    } else if (pk === "H_CHASE_MAINLINE_LIGHT" || pk === "H_CHASE_DIP_REBOUND" || pk === "H_CHASE_1B_LIGHT") {
      anchorPx = px > 0 ? Number(px.toFixed(2)) : (vwap || baseClose);
      anchorLabel = "⚡ 盘中起爆追价";
      anchorSub = "严控≤+5.0% · 守均价线 · SW2两日";
    } else if (pk === "H_WARM_DEEP_SUP_SUCK") {
      anchorPx = px > 0 ? Number(px.toFixed(2)) : (openPx || baseClose);
      anchorLabel = "👑 深水错杀买价";
      anchorSub = "09:25~10:15 均线支撑 · SW3";
    } else {
      anchorPx = vwap > 0 ? Number(vwap.toFixed(2)) : px;
      anchorLabel = "🔥 均价参考买价";
      anchorSub = "守分时均线 · SW3";
    }
  } else if (V49.kwResonanceMap && V49.kwResonanceMap[c]) {
    const _kwR = V49.kwResonanceMap[c];
    const _kwRef = Number(_kwR.prev_close || _kwR.price || baseClose || px || 0);
    const _kwLo = Number(_kwR.buy_lo_px || (_kwRef > 0 ? _kwRef * (1 + Number(_kwR.buy_lo_pct || -3.5) / 100) : 0));
    const _kwHi = Number(_kwR.buy_hi_px || (_kwRef > 0 ? _kwRef * (1 + Number(_kwR.buy_hi_pct || -0.3) / 100) : 0));
    anchorPx = (_kwLo > 0 && _kwHi > 0) ? Number(((_kwLo + _kwHi) / 2).toFixed(2)) : (_kwRef || px);
    anchorLabel = "🔑 共振参考买价";
    anchorSub = (_kwLo > 0 && _kwHi > 0) ? `09:25真低开买带 ${_kwLo.toFixed(2)}~${_kwHi.toFixed(2)} · 留半不封顶` : "09:25 关键词共振超短";
  } else if (V49.xushiTailMap && V49.xushiTailMap[c]) {
    const _xsR = V49.xushiTailMap[c];
    const _xsRef = Number(_xsR.ref_buy_px || _xsR.price || _xsR.prev_close || baseClose || px || 0);
    anchorPx = _xsRef || px;
    anchorLabel = "🌊 14:50尾盘买价";
    anchorSub = "14:50现价买 · 📌T+1未大涨不破底→拿至T+2高抛";
  } else if (V49.antiNukeLongLegMap && V49.antiNukeLongLegMap[c]) {
    const _anR = V49.antiNukeLongLegMap[c];
    const _anRef = Number(_anR.prev_close || _anR.price || baseClose || px || 0);
    const _anLo = Number(_anR.buy_lo_px || (_anRef > 0 ? _anRef * 0.95 : 0));
    const _anHi = Number(_anR.buy_hi_px || (_anRef > 0 ? _anRef * 0.985 : 0));
    anchorPx = Number(_anR.ref_buy_px || ((_anLo > 0 && _anHi > 0) ? Number(((_anLo + _anHi) / 2).toFixed(2)) : (_anRef || px)));
    anchorLabel = "🦵 反核长腿买价";
    anchorSub = (_anLo > 0 && _anHi > 0) ? `09:25真低开买带 ${_anLo.toFixed(2)}~${_anHi.toFixed(2)} · 留半不封顶` : "09:25 低开承接";
  } else if (V49.auctionDualMap && V49.auctionDualMap[c]) {
    const _adR = V49.auctionDualMap[c];
    const _adRef = Number(_adR.price || _adR.prev_close || baseClose || px || 0);
    const _adLo = Number(_adR.buy_lo_px || (_adRef > 0 ? _adRef * (_adR.side === "under" ? 0.93 : 1.015) : 0));
    const _adHi = Number(_adR.buy_hi_px || (_adRef > 0 ? _adRef * (_adR.side === "under" ? 0.97 : 1.055) : 0));
    anchorPx = (_adLo > 0 && _adHi > 0) ? Number(((_adLo + _adHi) / 2).toFixed(2)) : (_adRef || px);
    anchorLabel = _adR.side === "under" ? "🌊 竞价水下买价" : "⚡ 竞价水上买价";
    anchorSub = (_adLo > 0 && _adHi > 0) ? `09:25买带 ${_adLo.toFixed(2)}~${_adHi.toFixed(2)}` : "09:25 竞价买带";
  } else if (V49.shallowGoldMap && V49.shallowGoldMap[c]) {
    const _sgR = V49.shallowGoldMap[c];
    const _sgRef = Number(_sgR.prev_close || _sgR.price || baseClose || px || 0);
    const _sgLo = Number(_sgR.buy_lo_px || (_sgRef > 0 ? _sgRef * 0.97 : 0));
    const _sgHi = Number(_sgR.buy_hi_px || (_sgRef > 0 ? _sgRef * 0.997 : 0));
    anchorPx = (_sgLo > 0 && _sgHi > 0) ? Number(((_sgLo + _sgHi) / 2).toFixed(2)) : (_sgRef || px);
    anchorLabel = "🌊 浅水低吸买价";
    anchorSub = (_sgLo > 0 && _sgHi > 0) ? `09:25买带 ${_sgLo.toFixed(2)}~${_sgHi.toFixed(2)}` : "09:25 浅水低开直买";
  } else if (V49.shadowMap && V49.shadowMap[c]) {
    const _shR = V49.shadowMap[c];
    const _shLo = Number(_shR.buy_lo_px || 0);
    const _shHi = Number(_shR.buy_hi_px || 0);
    anchorPx = (_shLo > 0 && _shHi > 0) ? Number(((_shLo + _shHi) / 2).toFixed(2)) : (Number(_shR.prev_close || px || 0));
    anchorLabel = "🧪 影子模拟买价";
    anchorSub = (_shLo > 0 && _shHi > 0) ? `模拟买带 ${_shLo.toFixed(2)}~${_shHi.toFixed(2)} · 暂勿实盘` : "仅模拟观察·暂勿实盘";
  } else {
    anchorPx = (vwap > 0 && px > 0) ? Number(Math.min(px, vwap).toFixed(2)) : (baseClose > 0 ? Number((baseClose * (1 - 2.0 * scale / 100)).toFixed(2)) : 0);
    anchorLabel = "⭐ 均线参考买价";
    anchorSub = "贴均线低吸不追高 · 点复制";
  }

  const stopPx = anchorPx > 0 ? Number((anchorPx * (1 + stopPct / 100)).toFixed(2)) : 0;
  const closeStopPx = anchorPx > 0 ? Number((anchorPx * (1 + closeStopPct / 100)).toFixed(2)) : 0;
  const _isVacWidenHalf = Boolean(!isFastT1R && _uc51 && _uc51.dBreak < 0.6 && _uc51.distResPct >= 10.0);
  const _halfBasePctR = isFastT1R ? 2.0 : (_isVacWidenHalf ? 6.0 : _ep523R.halfPct);
  const halfPx = anchorPx > 0 ? Number((anchorPx * (1 + (_halfBasePctR * scale) / 100)).toFixed(2)) : 0;
  const fullTarget = anchorPx > 0 ? Number((anchorPx * (1 + ((isFastT1R ? 4.0 : 7.0) * scale) / 100)).toFixed(2)) : 0;
  const _isNearWallFront = Boolean(!isFastT1R && anchorPx > 0 && causalResPx > anchorPx * 1.045 && causalResPx <= anchorPx * 1.068);
  const fullPx = isFastT1R ? fullTarget : (_isNearWallFront ? Number((causalResPx * 0.995).toFixed(2)) : (causalResPx > px * 1.005 ? causalResPx : (causalResPx > halfPx ? causalResPx : fullTarget)));
  const realSpacePct = anchorPx > 0 && fullPx > 0 ? ((fullPx - anchorPx) / anchorPx) * 100 : 0;

  return {
    isHolding: false,
    board,
    px,
    anchorLabel,
    anchorPx,
    anchorSub,
    stopLabel: `🔴 止损底线(${stopPct.toFixed(1)}%)`,
    stopPx,
    closeStopPx,
    closeStopPct,
    halfLabel: isFastT1R ? "⚡ 竞价快跑(+2.0%)" : `🟡 卖半保本(+${(_halfBasePctR * scale).toFixed(1)}%)`,
    halfPx,
    fullLabel: isFastT1R ? "💰 快刀全清(+4.0%)" : `🚀 首压/余半不封顶(+${realSpacePct.toFixed(1)}%)`,
    fullPx,
    isFastT1: isFastT1R,
    isVacuumWidenHalf: _isVacWidenHalf,
    isNearWallFront: _isNearWallFront
  };
}

// V53.7 同花顺傻瓜挂单法引擎（彻底解决“不会挂单/总买不到/买贵了”痛点）
function buildFoolproofOrderGuideV537(code) {
  const c = normalizeCode6(code);
  const row = findRowByCodeV49(c) || {};
  const qt = V49.liveQt[c] || {};
  const anc = ANCHOR_MAP[c] || {};
  const px = Number(qt.price || row.price || anc.c || 0);
  const prevC = Number(qt.prevClose || row.prev_close || anc.c || px);
  const lineKey = detectThreeLineKeyV49(row);
  const hRec = (V49.hunterArchive && V49.hunterArchive[c]) || null;
  const kwRec = (V49.kwResonanceMap && V49.kwResonanceMap[c]) || null;
  const anRec = (V49.antiNukeLongLegMap && V49.antiNukeLongLegMap[c]) || null;
  const xsRec = (V49.xushiTailMap && V49.xushiTailMap[c]) || null;
  const adRec = (V49.auctionDualMap && V49.auctionDualMap[c]) || null;
  const diRec = (V49.darkInflowMap && V49.darkInflowMap[c]) || null;

  // 0) 🌊 14:50 尾盘蓄势（当日尾盘买入，T+1冲高卖 / T+1未大涨未破底多拿1天到T+2高抛）
  if (xsRec && !xsRec.is_gray && !lineKey && !kwRec && !anRec && !adRec) {
    const xsPx = px > 0 ? Number((px * 1.003).toFixed(2)) : Number(xsRec.buy_hi_px || xsRec.price || 0);
    const xsLow = Number(xsRec.low_px || (xsPx > 0 ? xsPx * 0.97 : 0));
    const xsTp = xsPx > 0 ? Number((xsPx * 1.035).toFixed(2)) : 0;
    return {
      mode: "TAIL_XUSHI",
      orderPx: xsPx,
      shortTip: `📱 14:50尾盘挂「卖二价」${xsPx > 0 ? xsPx.toFixed(2) : "--"} 元稳成交 ｜ 📌 T+1冲+${xsTp > 0 ? xsTp.toFixed(2) : "3.5%"}锁利，未大涨不破底(${xsLow.toFixed(2)})→多拿1天到T+2高抛`,
      detailSteps: [
        `① <b>几点买</b>：14:48 ~ 14:55 确认模式非M3恐慌、股价未拉飞时按「卖二价」<b>${xsPx > 0 ? xsPx.toFixed(2) : "--"} 元</b>稳成交。`,
        `② <b>T+1怎么卖</b>：次日(T+1)冲高 <b>+3%~+4%（约 ${xsTp > 0 ? xsTp.toFixed(2) : "--"} 元）</b> 可高抛锁利；若放量跌破买日最低价 <b>${xsLow.toFixed(2)} 元</b> 或尾盘破 -3% 止损。`,
        `③ <b>📌 T+1→T+2 拿稳提醒</b>：如果 T+1 没大涨、也没破买日最低价（${xsLow.toFixed(2)} 元），<b>不要急着割肉，多拿 1 天到 T+2 冲高高抛</b>！`
      ]
    };
  }

  // 1) 盘中严苛追击（实时拉升腰部）
  if (hRec && String(hRec.primaryKey || "").startsWith("H_CHASE_")) {
    const chasePx = px > 0 ? Number((px * 1.003).toFixed(2)) : 0;
    const maxPx = prevC > 0 ? Number((prevC * 1.05).toFixed(2)) : chasePx;
    const limPx = (chasePx > 0 && maxPx > 0) ? Math.min(chasePx, maxPx) : chasePx;
    return {
      mode: "CHASE",
      orderPx: limPx,
      shortTip: `📱 傻瓜挂单：点同花顺「卖二价」挂 ${limPx > 0 ? limPx.toFixed(2) : "--"} 元（现价+0.3%秒成交 · 严禁高过 ${maxPx > 0 ? maxPx.toFixed(2) : "--"} 元追飞）`,
      detailSteps: [
        `① <b>挂多少钱</b>：直接挂 <b>${limPx > 0 ? limPx.toFixed(2) : "--"} 元</b>（现价+0.3% / 同花顺点「卖二价」），既能 1 秒成交又不会扫飞。`,
        `② <b>封顶红线</b>：绝不挂高于 <b>${maxPx > 0 ? maxPx.toFixed(2) : "--"} 元（+5.0%）</b>，已经冲飞就放过不追！`,
        `③ <b>卖出拿大肉</b>：买后涨 +4% 卖半把止损抬到 +0.3% 保本，余半涨停绝不卖、高点回撤 4.5% 再清！`
      ]
    };
  }

  // 2) 尾盘暗吸双轨（当日14:45~14:56确认买；15:00收盘后已过窗，仅复盘不挂单）
  if (diRec && !lineKey && !kwRec && !anRec && !adRec) {
    const _schTailV584 = (typeof getPickAndPrepScheduleV51 === "function") ? getPickAndPrepScheduleV51() : null;
    if (_schTailV584 && _schTailV584.isAfterCloseOrOffDay) {
      return {
        mode: "TAIL_CLOSED",
        orderPx: 0,
        shortTip: `🌙 今日已过尾盘窗（仅复盘 · 明盘中实时重扫新票，勿拿今日价挂单）`,
        detailSteps: [
          `① <b>已过买入窗口</b>：暗吸双轨为当日实时扫盘 → 当日 14:45~14:56 尾盘确认买入，收盘后不再挂单。`,
          `② <b>明日做法</b>：明天盘中打开本池会自动实时重扫全新的 A深水 / B中阳明洗 标的。`
        ]
      };
    }
    const tailPx = px > 0 ? Number((px * 1.002).toFixed(2)) : 0;
    return {
      mode: "TAIL",
      orderPx: tailPx,
      shortTip: `📱 傻瓜挂单：14:45~14:56 挂「卖二价」${tailPx > 0 ? tailPx.toFixed(2) : "--"} 元稳成交（别挂买三以下，容易漏单）`,
      detailSteps: [
        `① <b>几点挂</b>：14:45 ~ 14:56 确认全天暗吸稳定、未跌破水下底线时下单。`,
        `② <b>挂多少钱</b>：直接挂 <b>${tailPx > 0 ? tailPx.toFixed(2) : "--"} 元</b>（卖一/卖二价，比现价高 1~2 分钱），1 分钟稳成交不漏单。`
      ]
    };
  }

  // 3) 隔夜低吸 / 竞价双核（09:25 集合竞价核心学问！）
  let loPx = 0, hiPx = 0, bandTxt = "-3.5%~-0.3%", isAbove = false;
  if (anRec) {
    loPx = Number(anRec.buy_lo_px || (prevC * 0.95));
    hiPx = Number(anRec.buy_hi_px || (prevC * 0.985));
    bandTxt = anRec.buy_band || "-5.0%~-1.5%";
  } else if (kwRec) {
    loPx = Number(kwRec.buy_lo_px || (prevC * 0.95));
    hiPx = Number(kwRec.buy_hi_px || (prevC * 0.985));
    bandTxt = kwRec.buy_band || "-5.0%~-1.5%";
  } else if (adRec) {
    isAbove = adRec.side === "above";
    loPx = Number(adRec.buy_lo_px || (prevC * (isAbove ? 1.015 : 0.93)));
    hiPx = Number(adRec.buy_hi_px || (prevC * (isAbove ? 1.055 : 0.97)));
    bandTxt = adRec.buy_band || (isAbove ? "+1.5%~+5.5%" : "-7.0%~-3.0%");
  } else if (lineKey) {
    const pr = getPoolRule(lineKey);
    const loPct = Number(pr.buy_lo_pct ?? -3.5);
    const hiPct = Number(pr.buy_hi_pct ?? -0.3);
    loPx = prevC > 0 ? Number((prevC * (1 + loPct / 100)).toFixed(2)) : 0;
    hiPx = prevC > 0 ? Number((prevC * (1 + hiPct / 100)).toFixed(2)) : 0;
    bandTxt = `${loPct.toFixed(1)}%~${hiPct.toFixed(1)}%`;
  } else if (prevC > 0) {
    loPx = Number((prevC * 0.965).toFixed(2));
    hiPx = Number((prevC * 0.992).toFixed(2));
    bandTxt = "-3.5%~-0.8%";
  }

  loPx = Number(loPx.toFixed(2));
  hiPx = Number(hiPx.toFixed(2));
  const chaseOpenPx = (qt.open > 0 && qt.open >= loPx && qt.open <= hiPx)
    ? Math.min(hiPx, Number((Number(qt.open) * 1.005).toFixed(2)))
    : hiPx;

  return {
    mode: isAbove ? "AUCTION_ABOVE" : "AUCTION_DIP",
    loPx,
    hiPx,
    orderPx: hiPx,
    shortTip: `📱 傻瓜挂单：09:24 直接挂买带上限 ${hiPx > 0 ? hiPx.toFixed(2) : "--"} 元（按实际开盘价成交绝不买贵 · 开超上限自动放弃）｜ 09:26 可挂 ${chaseOpenPx > 0 ? chaseOpenPx.toFixed(2) : "--"} 元抢筹`,
    detailSteps: [
      `① <b>为什么总买不到？</b>因为你挂了买带下限/中间价！A 股 09:25 集合竞价实行<b>「统一按开盘价成交」</b>。`,
      `② <b>09:23~09:24:30 稳买法（最推荐）</b>：看同花顺虚拟开盘价落在 <b>${loPx.toFixed(2)}~${hiPx.toFixed(2)} 元（${bandTxt}）</b> 内，<b>直接挂买带上限 ${hiPx.toFixed(2)} 元买入</b>！只要开盘价是低开的（如 ${((loPx + hiPx) / 2).toFixed(2)} 元），交易所照样按低开价成交并退差价，<b>100% 稳买到且绝不买贵</b>；若高开超 ${hiPx.toFixed(2)} 元会自动不成交，完美防追高！`,
      `③ <b>09:25:05~09:29 确认后买法（更稳）</b>：先等 09:25 确认顶部「09:25竞价红盘率」达标、且开盘价落在买带内，立刻在 09:26 挂 <b>开盘价+0.5%（最高不超 ${hiPx.toFixed(2)} 元）</b>，09:30 开盘第 1 秒稳抢成交！`,
      `④ <b>拿大肉卖法</b>：买后涨 +4% 卖半把止损抬到 +0.3% 保本，余半不封顶（涨停绝不卖，高点回撤 4.5% 移动止盈）！`
    ]
  };
}

/* ==================== Bug 1 根治：深水真撬板 & 水下暗吸 4 道防飞刀铁闸（防华东重机误报） ==================== */
function evalUnderwaterAntiKnife4Gates(code, qt, ancOpt, rowOpt) {
  const c = normalizeCode6(code);
  const anc = ancOpt || ANCHOR_MAP[c] || {};
  const row = rowOpt || findRowByCodeV49(c) || {};
  const px = Number((qt && qt.price) || row.price || anc.c || 0);
  const prevC = Number((qt && qt.prevClose) || row.prev_close || anc.c || px);
  const vwap = Number((qt && qt.vwap) || row.live_vwap || px);
  const chg = prevC > 0 && px > 0 ? ((px - prevC) / prevC) * 100 : Number((qt && qt.chg) || 0);
  const lowPx = Number((qt && qt.low) || row.day_low || px);
  const lowPct = prevC > 0 && lowPx > 0 ? ((lowPx - prevC) / prevC) * 100 : chg;
  const outerR = Number((qt && qt.outerRatio) ?? 50);
  const actW = Number((qt && qt.activeNetWan) ?? 0);
  const g60 = Number(anc.g60 ?? row.gain60 ?? 0);
  const ma5 = Number(anc.ma5 || row.ma5_px || 0);
  const ma10 = Number(anc.ma10 || 0);
  const ov05 = Number((V49.cyqMemCache[c] && V49.cyqMemCache[c].res && V49.cyqMemCache[c].res.ov05Pct) ?? anc.ov05 ?? row.ov05_pct ?? 20);
  const resPx = Number((V49.cyqMemCache[c] && V49.cyqMemCache[c].res && V49.cyqMemCache[c].res.firstResPx) || (row.deep_audit && row.deep_audit.first_res_px) || anc.res || (px * 1.038));
  const netSpaceToResPct = px > 0 && resPx > px ? ((resPx - px) / px) * 100 : 0;

  // 检测昨日跌停或放量大阴跌破 MA5·MA10
  const kBars = (V49.klineCache[c] && V49.klineCache[c].bars) || [];
  let yestLimitDownOrBigYinBreak = false;
  if (kBars.length >= 3) {
    const bjYmd = getBjNow().ymd;
    const lastIdx = String(kBars[kBars.length - 1][0]) === bjYmd ? kBars.length - 2 : kBars.length - 1;
    if (lastIdx >= 1) {
      const yb = kBars[lastIdx];
      const pb = kBars[lastIdx - 1];
      const yOpen = Number(yb[1]), yClose = Number(yb[2]), pClose = Number(pb[2]);
      const yChg = pClose > 0 ? ((yClose - pClose) / pClose) * 100 : 0;
      const yBody = yOpen > 0 ? ((yClose - yOpen) / yOpen) * 100 : 0;
      const yVol = Number(yb[5] || 0), pVol = Number(pb[5] || 0);
      if (yChg <= -9.3) yestLimitDownOrBigYinBreak = true;
      if ((yChg <= -4.5 || yBody <= -4.2) && pVol > 0 && yVol >= pVol * 1.25 && ma5 > 0 && ma10 > 0 && yClose < ma5 && yClose < ma10) {
        yestLimitDownOrBigYinBreak = true;
      }
    }
  } else if (ma5 > 0 && ma10 > 0 && prevC < ma5 * 0.975 && prevC < ma10 * 0.975 && g60 >= 28) {
    yestLimitDownOrBigYinBreak = true;
  }

  const isDeepRebound = lowPct <= -7.2 && (chg - lowPct) >= 1.5;

  // 【铁闸 1】近60日涨幅 >=45% 或 昨日跌停/放量大阴跌破MA5·MA10 高位退潮破位股 -> 一票否决所有水下买点！
  if (g60 >= 45.0 || yestLimitDownOrBigYinBreak) {
    const why = g60 >= 45.0 ? `近60日已涨+${g60.toFixed(1)}%(>=45%)` : "昨日跌停/放量大阴破MA5·MA10退潮破位";
    return {
      passed: false,
      isFishingKnifeTrap: true,
      grayObserveOnly: false,
      pushEligible: false,
      badge: isDeepRebound ? "☠️ 高位退潮开板钓鱼·严禁接刀" : "☠️ 高位退潮破位·禁接飞刀",
      reason: `${why}，一票否决一切水下暗吸与撬板，开板反弹属诱多钓鱼盘！`
    };
  }

  // 【铁闸 4】扩充黑天鹅（定增上市/限售解禁/机构净卖/立案减持）与 M1+ 高潮第3天及 14:35 尾盘偷袭一票否决
  const swanStr = `${row.black_swan || ""} ${(row.bad_red_reasons || []).join(" ")} ${(qt && qt.noticeTitle) || ""}`;
  if (HARD_BLACK_SWAN_RE_V49.test(swanStr)) {
    return {
      passed: false,
      isFishingKnifeTrap: true,
      grayObserveOnly: false,
      pushEligible: false,
      badge: "☠️ 定增解禁/硬雷否决",
      reason: "命中定增股上市/大额解禁/机构净卖/立案减持硬雷，严禁水下接刀"
    };
  }
  const e3 = (STATE && STATE.e3_emotion_gate) || {};
  if (e3.is_climax3 || e3.allow_buy === false) {
    return { passed: false, isFishingKnifeTrap: false, grayObserveOnly: true, pushEligible: false, badge: "🛑 M1+高潮3天总闸锁死", reason: "触发M1+连续3日高潮退潮总闸，暂停水下开仓" };
  }
  if (getBjNow().hm >= "14:50") {
    return { passed: false, isFishingKnifeTrap: false, grayObserveOnly: true, pushEligible: false, badge: "⏰ 14:50尾盘禁偷袭", reason: "14:50后最后10分钟锁防尾盘偷袭做线" };
  }

  // 【铁闸 2】强制过300日对数筹码峰与3.8%因果压力尺：近0~5%套牢 <=16% 且 距首压真实净空间 >=6.0%
  if (ov05 > 16.0 || netSpaceToResPct < 6.0) {
    return {
      passed: false,
      isFishingKnifeTrap: false,
      grayObserveOnly: true,
      pushEligible: false,
      badge: "🧱 套牢重或距压<6%空间窄",
      reason: `近0~5%套牢盘${ov05.toFixed(1)}%(需<=16%)，距3.8%因果首压净空间${netSpaceToResPct.toFixed(1)}%(需>=6.0%)`
    };
  }

  // 【铁闸 3】必须放量站上分时均价黄线 (px >= vwap) 且 真实外盘主动买比 >=52%、主动净买差 actW > 0 才允许报企稳
  if (!(px > 0 && vwap > 0 && px >= vwap) || outerR < 52.0 || actW <= 0) {
    return {
      passed: false,
      isFishingKnifeTrap: false,
      grayObserveOnly: true,
      pushEligible: false,
      badge: "⚪ 水下观察·未站稳均价线",
      reason: `需站上均价黄线(${vwap > 0 ? vwap.toFixed(2) : "--"})且外盘>=52%(现${outerR.toFixed(1)}%)、主动净买>0(现${Math.round(actW)}万)`
    };
  }

  return {
    passed: true,
    isFishingKnifeTrap: false,
    grayObserveOnly: false,
    pushEligible: false, // 深水撬板默认永不主动推微信
    badge: "💎 四闸全过·站上均线真企稳",
    reason: `60日涨+${g60.toFixed(1)}%低位安全 · 近套${ov05.toFixed(1)}%距压+${netSpaceToResPct.toFixed(1)}% · 站稳VWAP外盘${outerR.toFixed(1)}%净买+${Math.round(actW)}万`
  };
}

/* ==================== Bug 2 & Bug 3 根治：IndexedDB 260日对数筹码底仓缓存 + 零未定义变量增量日切引擎 ==================== */
const CYQ_IDB_NAME = "DWL_V49_CYQ_VAULT";
const CYQ_IDB_STORE = "cyq_prebase_260d";
let _cyqIdbProm = null;

function openCyqIdbV49() {
  if (_cyqIdbProm) return _cyqIdbProm;
  _cyqIdbProm = new Promise((resolve) => {
    if (typeof indexedDB === "undefined") return resolve(null);
    try {
      const req = indexedDB.open(CYQ_IDB_NAME, 1);
      req.onupgradeneeded = (e) => {
        const db = e.target.result;
        if (!db.objectStoreNames.contains(CYQ_IDB_STORE)) {
          db.createObjectStore(CYQ_IDB_STORE, { keyPath: "id" });
        }
      };
      req.onsuccess = (e) => resolve(e.target.result);
      req.onerror = () => resolve(null);
    } catch (_) {
      resolve(null);
    }
  });
  return _cyqIdbProm;
}

async function idbGetCyqBase(code) {
  const db = await openCyqIdbV49();
  if (!db) return null;
  return new Promise((resolve) => {
    try {
      const tx = db.transaction(CYQ_IDB_STORE, "readonly");
      const req = tx.objectStore(CYQ_IDB_STORE).get(code);
      req.onsuccess = () => resolve(req.result || null);
      req.onerror = () => resolve(null);
    } catch (_) { resolve(null); }
  });
}

async function idbPutCyqBase(rec) {
  const db = await openCyqIdbV49();
  if (!db || !rec || !rec.id) return;
  try {
    const tx = db.transaction(CYQ_IDB_STORE, "readwrite");
    tx.objectStore(CYQ_IDB_STORE).put(rec);
  } catch (_) {}
}

/* 预计算截止 endIdxExclusive (即 T-1 收盘) 的 120 格对数筹码底仓（彻底修复旧 StockDoctor usePre/optPreBase 未定义 Bug） */
function buildPrecomputedCyqBase(bars, endIdxExclusive) {
  if (!Array.isArray(bars) || bars.length < 15) return null;
  const cfg = (typeof getV526CyqDualRulerSsot === "function") ? (getV526CyqDualRulerSsot().cyq_v2 || {}) : {};
  const lookback = Number(cfg.lookback_days || 250);
  const STEPS = Number(cfg.n_bins || 120);
  const actLo = Number(cfg.active_band_lo_pct ?? -8.0) / 100.0;
  const actHi = Number(cfg.active_band_hi_pct ?? 15.0) / 100.0;
  const actMult = Number(cfg.active_decay_mult ?? 1.35);
  const deepPct = Number(cfg.deep_trap_pct ?? 20.0) / 100.0;
  const deepMult = Number(cfg.deep_decay_mult ?? 0.55);
  const tMin = Number(cfg.turn_clip_min ?? 0.002);
  const tMax = Number(cfg.turn_clip_max ?? 0.65);

  const endIdx = Math.max(1, Math.min(bars.length, Number(endIdxExclusive ?? (bars.length - 1))));
  const startIdx = Math.max(0, endIdx - lookback);
  let minP = Infinity, maxP = -Infinity;
  for (let i = startIdx; i < bars.length; i++) {
    const hi = Number(bars[i][3] || 0), lo = Number(bars[i][4] || 0);
    if (lo > 0 && lo < minP) minP = lo;
    if (hi > 0 && hi > maxP) maxP = hi;
  }
  minP = Math.max(0.05, minP * 0.985);
  maxP = Math.max(minP * 1.05, maxP * 1.015);
  const logMin = Math.log(minP), logMax = Math.log(maxP);
  const logStep = (logMax - logMin) / (STEPS - 1);
  const prices = new Array(STEPS);
  const grid = new Array(STEPS).fill(0);
  for (let j = 0; j < STEPS; j++) prices[j] = Math.exp(logMin + j * logStep);

  let grid5dAgo = null;
  const snapIdx = endIdx - 5;
  for (let i = startIdx; i < endIdx; i++) {
    const b = bars[i];
    const o = Number(b[1] || b[2] || 0);
    const c = Number(b[2] || 0), h = Math.max(Number(b[3] || c), c), l = Math.min(Number(b[4] || c), c);
    if (c <= 0) continue;
    const rawHsl = Number(b[7] != null ? b[7] : 2.5);
    const turn = Math.min(tMax, Math.max(tMin, (isFinite(rawHsl) && rawHsl > 0 ? rawHsl : 2.5) / 100.0));
    for (let j = 0; j < STEPS; j++) {
      const rel = (prices[j] - c) / c;
      const mult = (rel >= actLo && rel <= actHi) ? actMult : (rel > deepPct ? deepMult : 1.0);
      const rem = Math.max(0.05, Math.min(0.999, 1.0 - turn * mult));
      grid[j] *= rem;
    }
    const vol = Number(b[5] || 0), amt = Number(b[6] || 0);
    let vwap = (amt > 0 && vol > 0) ? (amt / (vol * 100.0)) : 0;
    if (!(vwap >= l && vwap <= h)) vwap = (o + h + l + c) / 4.0;

    if (h - l < 0.0001 * c) {
      const idx = Math.max(0, Math.min(STEPS - 1, Math.round((Math.log(c) - logMin) / logStep)));
      grid[idx] += turn;
    } else {
      const iLo = Math.max(0, Math.floor((Math.log(Math.max(minP, l)) - logMin) / logStep));
      const iHi = Math.min(STEPS - 1, Math.ceil((Math.log(Math.min(maxP, h)) - logMin) / logStep));
      let wSum = 0;
      const ws = [];
      for (let j = iLo; j <= iHi; j++) {
        const p = prices[j];
        const w = p <= vwap
          ? Math.max(0.1, (p - l) / Math.max(0.0001, vwap - l))
          : Math.max(0.1, (h - p) / Math.max(0.0001, h - vwap));
        ws.push(w);
        wSum += w;
      }
      if (wSum > 0) {
        for (let k = 0; k < ws.length; k++) grid[iLo + k] += turn * (ws[k] / wSum);
      }
    }
    if (i === snapIdx) {
      let t5 = 0;
      for (let j = 0; j < STEPS; j++) t5 += grid[j];
      if (t5 > 0) grid5dAgo = grid.map(v => v / t5);
    }
  }
  const lastHistDate = String((bars[endIdx - 1] && bars[endIdx - 1][0]) || "");
  return { endIdx, startIdx, minP, maxP, logMin, logStep, steps: STEPS, prices, grid, grid5dAgo, lastHistDate, v526: true };
}

function computeCYQAtIndex(bars, targetIdx, optPreBase = null) {
  if (!Array.isArray(bars) || !bars.length) return null;
  const ssot = (typeof getV526CyqDualRulerSsot === "function") ? getV526CyqDualRulerSsot() : {};
  const cyqC = ssot.cyq_v2 || {};
  const upC = ssot.upper_ruler || {};
  const dnC = ssot.lower_ruler || {};
  const actLo = Number(cyqC.active_band_lo_pct ?? -8.0) / 100.0;
  const actHi = Number(cyqC.active_band_hi_pct ?? 15.0) / 100.0;
  const actMult = Number(cyqC.active_decay_mult ?? 1.35);
  const deepPct = Number(cyqC.deep_trap_pct ?? 20.0) / 100.0;
  const deepMult = Number(cyqC.deep_decay_mult ?? 0.55);
  const tMin = Number(cyqC.turn_clip_min ?? 0.002);
  const tMax = Number(cyqC.turn_clip_max ?? 0.65);

  const tIdx = Math.max(0, Math.min(bars.length - 1, Number(targetIdx ?? (bars.length - 1))));
  const usePre = Boolean(
    optPreBase && optPreBase.v526 === true &&
    Array.isArray(optPreBase.grid) &&
    Array.isArray(optPreBase.prices) &&
    typeof optPreBase.endIdx === "number" &&
    optPreBase.endIdx <= tIdx + 1 &&
    optPreBase.endIdx >= Math.max(1, tIdx - 2)
  );

  const base = usePre ? optPreBase : buildPrecomputedCyqBase(bars, tIdx);
  if (!base) return null;
  const STEPS = base.steps;
  const prices = base.prices;
  const grid = base.grid.slice();
  const logMin = base.logMin;
  const logStep = base.logStep;

  for (let i = base.endIdx; i <= tIdx; i++) {
    const b = bars[i];
    if (!b) continue;
    const o = Number(b[1] || b[2] || 0);
    const c = Number(b[2] || 0), h = Math.max(Number(b[3] || c), c), l = Math.min(Number(b[4] || c), c);
    if (c <= 0) continue;
    const rawHsl = Number(b[7] != null ? b[7] : 2.5);
    const turn = Math.min(tMax, Math.max(tMin, (isFinite(rawHsl) && rawHsl > 0 ? rawHsl : 2.5) / 100.0));
    for (let j = 0; j < STEPS; j++) {
      const rel = (prices[j] - c) / c;
      const mult = (rel >= actLo && rel <= actHi) ? actMult : (rel > deepPct ? deepMult : 1.0);
      grid[j] *= Math.max(0.05, Math.min(0.999, 1.0 - turn * mult));
    }
    const vol = Number(b[5] || 0), amt = Number(b[6] || 0);
    let vwap = (amt > 0 && vol > 0) ? (amt / (vol * 100.0)) : 0;
    if (!(vwap >= l && vwap <= h)) vwap = (o + h + l + c) / 4.0;
    const iLo = Math.max(0, Math.floor((Math.log(Math.max(base.minP, l)) - logMin) / logStep));
    const iHi = Math.min(STEPS - 1, Math.ceil((Math.log(Math.min(base.maxP, h)) - logMin) / logStep));
    if (iHi <= iLo) {
      grid[iLo] += turn;
    } else {
      let wSum = 0;
      const ws = [];
      for (let j = iLo; j <= iHi; j++) {
        const p = prices[j];
        const w = p <= vwap
          ? Math.max(0.1, (p - l) / Math.max(0.0001, vwap - l))
          : Math.max(0.1, (h - p) / Math.max(0.0001, h - vwap));
        ws.push(w);
        wSum += w;
      }
      if (wSum > 0) {
        for (let k = 0; k < ws.length; k++) grid[iLo + k] += turn * (ws[k] / wSum);
      }
    }
  }

  let tot = 0;
  for (let j = 0; j < STEPS; j++) tot += grid[j];
  if (tot <= 0) return null;
  for (let j = 0; j < STEPS; j++) grid[j] /= tot;

  const curBar = bars[tIdx];
  const curPx = Number(curBar[2] || 0);
  let winSum = 0, ov05 = 0, ov510 = 0, ov512 = 0, sup08 = 0, sup010 = 0, peakIdx = 0, peakVal = -1;
  let c15 = prices[0], c85 = prices[STEPS - 1], acc = 0, got15 = false, got85 = false;

  const w3 = new Array(STEPS).fill(0);
  const smooth = new Array(STEPS).fill(0);
  for (let j = 0; j < STEPS; j++) {
    const p = prices[j], w = grid[j];
    acc += w;
    if (!got15 && acc >= 0.15) { c15 = p; got15 = true; }
    if (!got85 && acc >= 0.85) { c85 = p; got85 = true; }
    if (p <= curPx * 1.001) winSum += w;
    if (p > curPx && p <= curPx * 1.05) ov05 += w;
    if (p > curPx * 1.05 && p <= curPx * 1.10) ov510 += w;
    if (p > curPx * 1.05 && p <= curPx * 1.12) ov512 += w;
    if (p >= curPx * 0.92 && p <= curPx) sup08 += w;
    if (p >= curPx * 0.90 && p <= curPx) sup010 += w;
    w3[j] = (grid[j - 1] || 0) + w + (grid[j + 1] || 0);
    smooth[j] = 0.15 * (grid[j - 2] || 0) + 0.2 * (grid[j - 1] || 0) + 0.3 * w + 0.2 * (grid[j + 1] || 0) + 0.15 * (grid[j + 2] || 0);
    if (smooth[j] > peakVal) { peakVal = smooth[j]; peakIdx = j; }
  }
  const scr = (c85 + c15) > 0 ? ((c85 - c15) / (c85 + c15)) * 100 : 18.0;

  // 上尺 R1（取消+3.8%盲区，从+0.5%自下而上扫描）与 R2
  const r1Lo = curPx * (1 + Number(upC.r1_scan_lo_pct ?? 0.5) / 100);
  const r1Hi = curPx * (1 + Number(upC.r1_scan_hi_pct ?? 35.0) / 100);
  const pkMin = Number(upC.peak_w3_min_pct ?? 4.0) / 100;
  const cumMin = Number(upC.cum_ov_min_pct ?? 15.0) / 100;
  let r1Cand = 0, r1Src = "", r2Cand = 0, r2W = 0, cumUp = 0;
  for (let j = 0; j < STEPS; j++) {
    const p = prices[j];
    if (p < r1Lo || p > r1Hi) continue;
    cumUp += grid[j];
    const isLocMax = (j === 0 || smooth[j] >= smooth[j - 1]) && (j === STEPS - 1 || smooth[j] >= smooth[j + 1]);
    if (w3[j] >= pkMin && isLocMax) {
      const edgePx = Math.max(r1Lo, prices[Math.max(0, j - 1)]);
      if (r1Cand === 0) { r1Cand = edgePx; r1Src = "筹码峰下沿"; }
      else if (p >= r1Cand * 1.018 && w3[j] > r2W) { r2W = w3[j]; r2Cand = p; }
    }
    if (r1Cand === 0 && cumUp >= cumMin) { r1Cand = p; r1Src = "累计套牢>=15%"; }
  }

  // 下尺 S1（-0.5%~-8%首个有效筹码峰上沿）
  const s1Lo = curPx * (1 + Number(dnC.s1_lo_pct ?? -8.0) / 100);
  const s1Hi = curPx * (1 + Number(dnC.s1_hi_pct ?? -0.5) / 100);
  let sup1Cand = 0;
  for (let j = STEPS - 1; j >= 0; j--) {
    const p = prices[j];
    if (p < s1Lo || p > s1Hi) continue;
    const isLocMax = (j === 0 || smooth[j] >= smooth[j - 1]) && (j === STEPS - 1 || smooth[j] >= smooth[j + 1]);
    if (w3[j] >= pkMin && isLocMax) {
      sup1Cand = Math.min(s1Hi, prices[Math.min(STEPS - 1, j + 1)]);
      break;
    }
  }

  // D_break 突破阻抗比
  let sumTurn5 = 0, cntTurn5 = 0;
  for (let k = Math.max(0, tIdx - 4); k <= tIdx; k++) {
    const hVal = Number(bars[k][7] || 0);
    if (hVal > 0) { sumTurn5 += hVal; cntTurn5++; }
  }
  const ma5Turn = Math.max(cntTurn5 > 0 ? (sumTurn5 / cntTurn5) : 2.5, Number(upC.ma5_turn_floor ?? 0.25));
  const ov05Pct = Number((ov05 * 100).toFixed(1));
  const ov510Pct = Number((ov510 * 100).toFixed(1));
  const sup08Pct = Number((sup08 * 100).toFixed(1));
  const sup010Pct = Number((sup010 * 100).toFixed(1));
  const kBase = sup010Pct < Number(upC.k_base_sup10_min_pct ?? 10.0) ? Number(upC.k_base_no_sup ?? 1.2) : Number(upC.k_base_with_sup ?? 1.0);
  const dBreakCalc = Number((((Number(upC.d_break_w_ov05 ?? 0.55) * ov05Pct + Number(upC.d_break_w_ov510 ?? 0.35) * ov510Pct) * kBase) / ma5Turn).toFixed(2));

  // 低位主峰5日留存率 ret5 + 底峰锁仓承接 A + 单日放量收脚 B1 + 假止跌
  let lowPkIdx = -1, lowPkVal = -1;
  for (let j = 0; j < STEPS; j++) {
    if (prices[j] <= curPx * 1.02 && smooth[j] > lowPkVal) { lowPkVal = smooth[j]; lowPkIdx = j; }
  }
  let ret5Pct = 0, biasLowPk = 0;
  if (lowPkIdx >= 0) {
    biasLowPk = Number((((curPx - prices[lowPkIdx]) / Math.max(prices[lowPkIdx], 0.01)) * 100).toFixed(1));
    let wNow = 0, wPrev = 0;
    for (let j = Math.max(0, lowPkIdx - 2); j <= Math.min(STEPS - 1, lowPkIdx + 2); j++) {
      wNow += grid[j];
      if (base.grid5dAgo) wPrev += (base.grid5dAgo[j] || 0);
    }
    ret5Pct = (base.grid5dAgo && wPrev > 1e-4) ? Number(Math.min(100, (wNow / wPrev) * 100).toFixed(1)) : (wNow >= 0.08 ? 85.0 : 0.0);
  }

  const _c6 = normalizeCode6(bars._code || "");
  const anc = ANCHOR_MAP[_c6] || {};
  const _rowC = (typeof findRowByCodeV49 === "function" ? findRowByCodeV49(_c6) : null) || {};
  const _v526Res1 = Number(_rowC.res1_px || anc.res1 || 0);
  const _v526Res2 = Number(_rowC.res2_px || anc.res2 || 0);
  const _v526Sup1 = Number(_rowC.sup1_px || anc.sup1 || 0);
  const _v526Type = String(_rowC.res1_type || anc.r1_type || r1Src || "");
  const firstResPx = Number((r1Cand >= r1Lo ? r1Cand : (_v526Res1 > curPx * 1.005 ? _v526Res1 : (anc.res && anc.res >= curPx * 1.005 ? anc.res : curPx * 1.068))).toFixed(2));
  const res2Px = Number((r2Cand > firstResPx * 1.01 ? r2Cand : (_v526Res2 > firstResPx ? _v526Res2 : firstResPx * 1.06)).toFixed(2));
  const sup1Px = Number((sup1Cand > 0 ? sup1Cand : (_v526Sup1 > 0 && _v526Sup1 < curPx ? _v526Sup1 : 0)).toFixed(2));
  const distToResPct = curPx > 0 ? ((firstResPx - curPx) / curPx) * 100 : 6.8;

  const dBreak = dBreakCalc;
  // V57.5 6年可成交证真：废除被低换手除爆的老版Db>1.8铁板，改由纯贴身套牢ov05 + 距首压判定
  const dBreakIsIron = Boolean(ov05Pct >= 24.0 && distToResPct < 3.5);
  const dBreakGrade = dBreakIsIron ? "🔴巨量贴身墙" : (ov05Pct <= 5.0 ? "🟢轻套好拉" : (ov05Pct <= 12.0 ? "🟡中度套牢" : "🟠套牢偏重"));
  const dBreakPlain = dBreakIsIron ? "🔴贴身巨量套牢墙" : (ov05Pct <= 5.0 ? "🟢轻套好拉" : (ov05Pct <= 12.0 ? "🟡中度阻力" : "🟠上方套牢偏重"));

  return {
    curPx: Number(curPx.toFixed(2)),
    winnerPct: Number((winSum * 100).toFixed(1)),
    ov05Pct,
    ov510Pct,
    ov512Pct: Number((ov512 * 100).toFixed(1)),
    ma5Turn: Number(ma5Turn.toFixed(1)),
    sup08Pct,
    sup010Pct,
    scr: Number(scr.toFixed(1)),
    mainPeakPx: Number(prices[peakIdx].toFixed(2)),
    c15: Number(c15.toFixed(2)),
    c85: Number(c85.toFixed(2)),
    firstResPx,
    res2Px,
    sup1Px,
    res1Type: _v526Type,
    distToResPct: Number(distToResPct.toFixed(1)),
    dBreak,
    dBreakGrade,
    dBreakPlain,
    dBreakIsIron,
    ret5Pct,
    turnSrc: String(bars._turnSrc || "CYQ_V2真换手"),
    prices,
    weights: grid,
    usedIdbCache: usePre
  };
}
/* ==================== Bug 3 根治：3秒腾讯 L1 + 东财四档 Promise.all 全并发行情与四源校准暗盘 ==================== */
function loadJsonpScript(url, timeoutMs = 2600) {
  return new Promise((resolve, reject) => {
    const s = document.createElement("script");
    let done = false;
    const timer = setTimeout(() => {
      if (done) return;
      done = true;
      if (s.parentNode) s.parentNode.removeChild(s);
      reject(new Error("timeout"));
    }, timeoutMs);
    s.src = url;
    s.async = true;
    s.onload = () => {
      if (done) return;
      done = true;
      clearTimeout(timer);
      if (s.parentNode) s.parentNode.removeChild(s);
      resolve(true);
    };
    s.onerror = () => {
      if (done) return;
      done = true;
      clearTimeout(timer);
      if (s.parentNode) s.parentNode.removeChild(s);
      reject(new Error("script_error"));
    };
    document.head.appendChild(s);
  });
}

async function fetchTencentL1Batch(codes) {
  const clean = Array.from(new Set((codes || []).map(normalizeCode6).filter(Boolean)));
  if (!clean.length) return {};
  const out = {};
  const chunks = [];
  for (let i = 0; i < clean.length; i += 45) chunks.push(clean.slice(i, i + 45));

  await Promise.all(chunks.map(async (grp) => {
    const qStr = grp.map(c => classifyStockBoardV49(c).qtPref).join(",");
    try {
      await loadJsonpScript(`https://qt.gtimg.cn/q=${qStr}&_=${Date.now()}`, 2500);
      grp.forEach((c) => {
        const pref = classifyStockBoardV49(c).qtPref;
        const raw = window["v_" + pref];
        if (!raw || typeof raw !== "string") return;
        const p = raw.split("~");
        if (p.length < 45) return;
        const price = Number(p[3] || 0);
        const prevClose = Number(p[4] || 0);
        const open = Number(p[5] || 0);
        const volHands = Number(p[6] || 0);
        const outerHands = Number(p[7] || 0);
        const innerHands = Number(p[8] || 0);
        const high = Number(p[33] || price);
        const low = Number(p[34] || price);
        const amtWan = Number(p[37] || 0);
        const hsl = Number(p[38] || 0);
        // 严守 f6/(f5*100) 等价成交额/成交股数均价护栏
        let vwap = (volHands > 0 && amtWan > 0) ? (amtWan * 10000) / (volHands * 100) : price;
        if (high > 0 && low > 0 && (vwap > high * 1.005 || vwap < low * 0.995)) {
          vwap = (high + low + 2 * price) / 4;
        }
        const totOI = outerHands + innerHands;
        const outerRatio = totOI > 0 ? (outerHands / totOI) * 100 : 50.0;
        const activeNetWan = (outerHands - innerHands) * 100 * (vwap || price) / 10000;

        const bids = [], asks = [];
        let bid5Vol = 0, ask5Vol = 0;
        for (let k = 0; k < 5; k++) {
          const bv = Number(p[10 + k * 2] || 0);
          const av = Number(p[20 + k * 2] || 0);
          bids.push({ px: Number(p[9 + k * 2] || 0), vol: bv });
          asks.push({ px: Number(p[19 + k * 2] || 0), vol: av });
          bid5Vol += bv;
          ask5Vol += av;
        }
        const tot5Vol = bid5Vol + ask5Vol;
        const bidAskRatio5 = tot5Vol > 0 ? Number((((bid5Vol - ask5Vol) / tot5Vol) * 100).toFixed(1)) : null;
        const ask1Px = asks[0] ? Number(asks[0].px || 0) : 0;
        const ask2Px = asks[1] ? Number(asks[1].px || 0) : 0;
        const rawTime = String(p[30] || "");
        const tradeDate = rawTime.length >= 8 ? `${rawTime.slice(0, 4)}-${rawTime.slice(4, 6)}-${rawTime.slice(6, 8)}` : "";
        if (tradeDate && /^\d{4}-\d{2}-\d{2}$/.test(tradeDate) && (!V49._liveMarketTradeDateV5839 || tradeDate > V49._liveMarketTradeDateV5839)) {
          V49._liveMarketTradeDateV5839 = tradeDate;
        }
        const _peRaw5839 = (p[39] !== undefined && p[39] !== null && String(p[39]).trim() !== "") ? Number(p[39]) : NaN;
        const peTtm = (Number.isFinite(_peRaw5839) && _peRaw5839 !== 0) ? _peRaw5839 : null;

        out[c] = {
          code: c,
          name: String(p[1] || "").trim(),
          price,
          prevClose,
          open,
          high,
          low,
          chg: (() => { const _r = (p[32] !== undefined && p[32] !== null && String(p[32]).trim() !== "") ? Number(p[32]) : NaN; return Number.isFinite(_r) ? _r : (prevClose > 0 && price > 0 ? ((price - prevClose) / prevClose) * 100 : 0); })(),
          isSuspended: price <= 0 && volHands <= 0,
          volHands,
          outerHands,
          innerHands,
          outerRatio: Number(outerRatio.toFixed(1)),
          activeNetWan: Number(activeNetWan.toFixed(1)),
          amtWan,
          hsl,
          pe: Number(p[39] || 0),
          peTtm,
          floatMv: Number(p[44] || 0),
          vwap: Number((vwap || price).toFixed(3)),
          bids,
          asks,
          bid5Vol,
          ask5Vol,
          bidAskRatio5,
          ask1Px,
          ask2Px,
          tradeDate: tradeDate || getBjNow().ymd
        };
      });
    } catch (_) {}
  }));
  return out;
}

/* V57.6 统一免费腾讯五档卖压与吃墙秒数计算器（修正低价股比值失真：绝对吃墙时间硬判定） */
function fmtWallTimeV576(sec) {
  if (sec == null || !Number.isFinite(Number(sec))) return "";
  const s = Math.max(0, Math.round(Number(sec)));
  return s >= 120 ? `${Math.round(s / 60)}分` : `${s}s`;
}

function computeOrderBookWallV575(qt, amtWan, vr, isSealed) {
  const q = qt || {};
  const bid5V = Number(q.bid5Vol || 0), ask5V = Number(q.ask5Vol || 0);
  const hasBook5 = (bid5V + ask5V) > 0 && Array.isArray(q.asks) && q.asks.length >= 3;
  if (!hasBook5) {
    return { hasBook5: false, askBidRatio5: null, wallEatSec: null, wallTimeStr: "", wallTag: "", labelPlain: "五档待拉取" };
  }
  const askBidRatio5 = ask5V / Math.max(1, bid5V);
  const ask3AmtWan = q.asks.slice(0, 3).reduce((sum, a) => sum + (Number(a.px || 0) * Number(a.vol || 0) * 100 / 10000), 0);
  const hm = (typeof getBjNow === "function") ? getBjNow().hm : "10:30";
  const [hh, mm] = String(hm || "10:30").split(":").map(Number);
  const t = (hh || 0) * 60 + (mm || 0);
  const openMins = t <= 570 ? 5 : (t <= 690 ? Math.max(5, t - 570) : (t < 780 ? 120 : (t <= 900 ? Math.max(125, 120 + (t - 780)) : 240)));
  const effAmtWan = Number(amtWan != null ? amtWan : (q.amtWan || 0));
  const amtPerSecWan = openMins > 0 ? (effAmtWan / (openMins * 60)) : 0;
  const wallEatSec = amtPerSecWan > 0.01 ? Math.round(ask3AmtWan / amtPerSecWan) : null;
  const wallTimeStr = fmtWallTimeV576(wallEatSec);
  const effVr = Number(vr != null ? vr : (q.vr || q.vr5 || 1.0));
  let wallTag = "";
  let labelPlain = `五档均衡 ${askBidRatio5.toFixed(1)}x`;
  if (!isSealed) {
    // 绝对卖墙硬判定：不管卖5/买5比值多低，只要吃穿卖1~3要>=180s(3分钟)就是死墙难破！
    if (wallEatSec != null && wallEatSec >= 180) {
      wallTag = "HEAVY";
      labelPlain = `🧱卖墙难破 ${askBidRatio5.toFixed(1)}x·吃墙${wallTimeStr}`;
    } else if (askBidRatio5 >= 1.8 && effVr < 2.0 && (wallEatSec == null || wallEatSec >= 120)) {
      wallTag = "HEAVY";
      labelPlain = `🧱卖墙难破 ${askBidRatio5.toFixed(1)}x${wallTimeStr ? `·吃墙${wallTimeStr}` : ""}`;
    } else if (askBidRatio5 >= 1.8 && (effVr >= 2.5 || (wallEatSec != null && wallEatSec < 45))) {
      wallTag = "EAT";
      labelPlain = `⚡吃墙破局 ${askBidRatio5.toFixed(1)}x${wallTimeStr ? `·约${wallTimeStr}` : ""}`;
    } else if (askBidRatio5 <= 1.15 && (wallEatSec == null || wallEatSec <= 60)) {
      wallTag = "LIGHT";
      labelPlain = `🟢盘口轻 ${askBidRatio5.toFixed(1)}x${wallTimeStr ? `·${wallTimeStr}` : ""}`;
    } else if (wallEatSec != null && wallEatSec > 60) {
      wallTag = "MID";
      labelPlain = `⚠️卖压偏厚 ${askBidRatio5.toFixed(1)}x·约${wallTimeStr}`;
    } else if (wallTimeStr) {
      labelPlain = `五档中性 ${askBidRatio5.toFixed(1)}x·约${wallTimeStr}`;
    }
  } else {
    labelPlain = "已封板";
  }
  return { hasBook5: true, askBidRatio5, wallEatSec, wallTimeStr, wallTag, labelPlain };
}

/* 东财 push2 四档资金流并发拉取（严禁使用禁用均价字段，均价一律走 f6/(f5*100) 区间护栏） */
async function fetchEastmoney4TierBatch(codes) {
  const clean = Array.from(new Set((codes || []).map(normalizeCode6).filter(Boolean)));
  if (!clean.length) return {};
  const fields = "f12,f14,f2,f3,f5,f6,f8,f9,f10,f15,f16,f17,f18,f62,f66,f72,f78,f84,f100";
  const out = {};
  const chunks = [];
  for (let i = 0; i < clean.length; i += 45) chunks.push(clean.slice(i, i + 45));
  await Promise.all(chunks.map(async (grp) => {
    const secids = grp.map(c => classifyStockBoardV49(c).secid).join(",");
    const hosts = ["push2.eastmoney.com", "82.push2.eastmoney.com"];
    let js = null;
    for (let h = 0; h < hosts.length; h++) {
      const url = `https://${hosts[h]}/api/qt/ulist.np/get?fltt=2&invt=2&fields=${fields}&secids=${secids}&_=${Date.now()}`;
      try {
        const res = await fetchEastmoneyJsonWithJsonpV51(url, 3200);
        if (res && res.data && Array.isArray(res.data.diff)) { js = res; break; }
      } catch (_) {}
    }
    try {
      const diff = (js && js.data && js.data.diff) || [];
      diff.forEach((d) => {
        const c = normalizeCode6(d.f12);
        if (!c) return;
        const f5 = Number(d.f5 || 0), f6 = Number(d.f6 || 0);
        const px = Number(d.f2 || 0), hi = Number(d.f15 || px), lo = Number(d.f16 || px);
        let emVwap = (f5 > 0 && f6 > 0) ? (f6 / (f5 * 100)) : px;
        if (hi > 0 && lo > 0 && (emVwap > hi * 1.005 || emVwap < lo * 0.995)) emVwap = (hi + lo + 2 * px) / 4;
        out[c] = {
          code: c,
          name: String(d.f14 || "").trim(),
          vr: Number(d.f10 || 1.0),
          ind: String(d.f100 || "").trim(),
          emVwap: Number((emVwap || px).toFixed(3)),
          mainNetWan: Number(d.f62 || 0) / 10000,   // 超大+大单净额(万)
          superNetWan: Number(d.f66 || 0) / 10000,  // 超大单(万)
          bigNetWan: Number(d.f72 || 0) / 10000,    // 大单(万)
          midNetWan: Number(d.f78 || 0) / 10000,    // 中单(万)
          smallNetWan: Number(d.f84 || 0) / 10000   // 小单(万)
        };
      });
    } catch (_) {}
  }));
  return out;
}

/* V51.1 周末/休市兜底：东财历史日级资金接口（24/7可用），避免 push2 502 或休市归零 */
async function fetchEastmoneyLastCloseFlowV51(code) {
  const c = normalizeCode6(code);
  if (!c) return null;
  if (!V49.lastCloseFlowCache) V49.lastCloseFlowCache = {};
  if (V49.lastCloseFlowCache[c] && (Date.now() - (V49.lastCloseFlowCache[c]._ts || 0) < 30 * 60 * 1000)) {
    return V49.lastCloseFlowCache[c];
  }
  const b = classifyStockBoardV49(c);
  const url = `https://push2his.eastmoney.com/api/qt/stock/fflow/daykline/get?lmt=2&klt=101&secid=${b.secid}&fields1=f1,f2,f3,f7&fields2=f51,f52,f53,f54,f55,f56&_=${Date.now()}`;
  try {
    const ctrl = new AbortController();
    const tid = setTimeout(() => ctrl.abort(), 2800);
    const resp = await fetch(url, { signal: ctrl.signal, cache: "no-store" });
    clearTimeout(tid);
    const js = await resp.json();
    const klines = (js && js.data && Array.isArray(js.data.klines)) ? js.data.klines : [];
    if (!klines.length) return null;
    const sp = String(klines[klines.length - 1] || "").split(",");
    if (sp.length < 6) return null;
    const ymd = String(sp[0] || "").trim();
    const res = {
      code: c,
      ymd,
      mainNetWan: Number((Number(sp[1] || 0) / 10000).toFixed(1)),
      smallNetWan: Number((Number(sp[2] || 0) / 10000).toFixed(1)),
      midNetWan: Number((Number(sp[3] || 0) / 10000).toFixed(1)),
      bigNetWan: Number((Number(sp[4] || 0) / 10000).toFixed(1)),
      superNetWan: Number((Number(sp[5] || 0) / 10000).toFixed(1)),
      flowDateTag: ymd.length >= 10 ? `${ymd.slice(5)}收盘` : "上交易日收盘",
      _ts: Date.now()
    };
    V49.lastCloseFlowCache[c] = res;
    return res;
  } catch (_) {
    return null;
  }
}

/* 融合腾讯五档内外盘 + 东财四档挂单 + VWAP 双向验伪生成自研四源校准暗盘 */
function mergeFourSourceQuoteV49(code, l1, em) {
  const prev = V49.liveQt[code] || {};
  const base = Object.assign({}, prev, l1 || {});
  const emHasFlow = Boolean(em && (
    Math.abs(Number(em.mainNetWan || 0)) > 0.01 ||
    Math.abs(Number(em.superNetWan || 0)) > 0.01 ||
    Math.abs(Number(em.bigNetWan || 0)) > 0.01 ||
    Math.abs(Number(em.midNetWan || 0)) > 0.01 ||
    Math.abs(Number(em.smallNetWan || 0)) > 0.01
  ));
  if (em) {
    if (!base.name && em.name) base.name = em.name;
    if (em.vr > 0) base.vr = em.vr;
    if (em.ind && em.ind !== "-") base.ind = em.ind;
    if (!(base.vwap > 0) && em.emVwap > 0) base.vwap = em.emVwap;
    if (emHasFlow) {
      base.mainNetWan = Number((em.mainNetWan || 0).toFixed(1));
      base.superNetWan = Number((em.superNetWan || 0).toFixed(1));
      base.bigNetWan = Number((em.bigNetWan || 0).toFixed(1));
      base.midNetWan = Number((em.midNetWan || 0).toFixed(1));
      base.smallNetWan = Number((em.smallNetWan || 0).toFixed(1));
      if (em.flowDateTag) base.flowDateTag = em.flowDateTag;
      else if (typeof getPickAndPrepScheduleV51 === "function" && !getPickAndPrepScheduleV51().isAfterCloseOrOffDay) base.flowDateTag = "";
    }
  }

  // V51.1 休市/周末防归零护栏：非交易时段若东财实时无资金(502/0)，自动锁用上交易日真实收盘明暗盘
  const schM = (typeof getPickAndPrepScheduleV51 === "function")
    ? getPickAndPrepScheduleV51()
    : { isAfterCloseOrOffDay: false, pickLabel: "上交易日" };
  base._hasEmFlow = emHasFlow;
  if (schM.isAfterCloseOrOffDay && !emHasFlow) {
    const rowRef = (typeof findRowByCodeV49 === "function") ? findRowByCodeV49(code) : null;
    const lw3 = rowRef && rowRef.lw_3layer;
    const lwHas = Boolean(lw3 && lw3.has_lw && (Math.abs(Number(lw3.mp_wan || 0)) > 0.01 || Math.abs(Number(lw3.ap_wan || 0)) > 0.01));
    if (lwHas) {
      base.mainNetWan = Number(lw3.mp_wan || 0);
      base.mingWan = Number(lw3.mp_wan || 0);
      base.calDarkWan = Number(lw3.ap_wan || 0);
      base.flowDateTag = `${schM.pickLabel}收盘`;
      base.updatedMs = Date.now();
      V49.liveQt[code] = base;
      saveStockNameCacheV51(code, base.name, base.ind);
      return base;
    }
    const diRef = V49.darkInflowMap && V49.darkInflowMap[code];
    if (diRef && (Math.abs(Number(diRef.ming_wan || 0)) > 0.01 || Math.abs(Number(diRef.an_wan || diRef.total_inflow_wan || 0)) > 0.01)) {
      const _diMing = Number(diRef.ming_wan || 0);
      const _diDark = Number(diRef.an_wan ?? diRef.total_inflow_wan ?? 0);
      base.mainNetWan = _diMing;
      base.mingWan = _diMing;
      base.calDarkWan = _diDark;
      base.flowDateTag = `${schM.pickLabel}收盘`;
      base.updatedMs = Date.now();
      V49.liveQt[code] = base;
      saveStockNameCacheV51(code, base.name, base.ind);
      return base;
    }
    const prevHas = (Math.abs(Number(prev.mingWan || 0)) > 0.01 || Math.abs(Number(prev.calDarkWan || 0)) > 0.01);
    if (prevHas) {
      base.mainNetWan = Number(prev.mainNetWan ?? prev.mingWan ?? 0);
      base.mingWan = Number(prev.mingWan ?? 0);
      base.midNetWan = Number(prev.midNetWan ?? 0);
      base.calDarkWan = Number(prev.calDarkWan ?? 0);
      base.flowDateTag = prev.flowDateTag || `${schM.pickLabel}收盘`;
      base.updatedMs = Date.now();
      V49.liveQt[code] = base;
      saveStockNameCacheV51(code, base.name, base.ind);
      return base;
    }
  }

  const mingWan = Number(base.mainNetWan ?? prev.mingWan ?? 0);
  const actWan = Number(base.activeNetWan ?? 0);
  const midWan = Number(base.midNetWan ?? 0);
  const px = Number(base.price || 0);
  const vwap = Number(base.vwap || px);
  const vwapFactor = (px > 0 && vwap > 0) ? (px >= vwap ? 1.08 : 0.88) : 1.0;

  // 四源校准暗盘：主动扫单净额(55%) + 中单拆单吸筹修正(25%) + 明盘大单真伪折算(20%) × VWAP站位系数
  const _chgPct = Number(base.chg ?? 0);
  const _ask1Vol = (base.asks && base.asks[0]) ? Number(base.asks[0].vol || 0) : -1;
  const _bid1Vol = (base.bids && base.bids[0]) ? Number(base.bids[0].vol || 0) : 0;
  const _isLimitUpSealed = (_chgPct >= 9.5 && (_ask1Vol === 0 || _bid1Vol > 0)) || (_ask1Vol === 0 && _bid1Vol > 0 && _chgPct >= 4.7);
  base.isLimitUpSealed = _isLimitUpSealed;
  let calDarkWan = _isLimitUpSealed
    ? ((mingWan * 0.72 + Math.max(-800, midWan * 0.45) * 0.28 + Math.max(0, actWan) * 0.15) * 1.06)
    : ((actWan * 0.55 + Math.max(-1800, midWan * 0.45) * 0.25 + mingWan * 0.20) * vwapFactor);
  // 防假挂单诱多验伪：若东财大单表面正流入但腾讯真实外盘<47%且现价破VWAP，判定为被动挂单诱多，校准暗盘折为负值
  if (mingWan > 800 && Number(base.outerRatio || 50) < 47.0 && px < vwap) {
    calDarkWan = -Math.abs(actWan || mingWan * 0.45);
  }
  base.mingWan = Number(mingWan.toFixed(1));
  base.calDarkWan = Number(calDarkWan.toFixed(1));
  base.updatedMs = Date.now();
  V49.liveQt[code] = base;
  saveStockNameCacheV51(code, base.name, base.ind);
  return base;
}

let _watchPollInFlight = false;
async function pollWatchPoolNow(isManual = false) {
  if (_watchPollInFlight && !isManual) return;
  const _schPollV5115 = (typeof getPickAndPrepScheduleV51 === "function") ? getPickAndPrepScheduleV51() : null;
  if (_schPollV5115 && _schPollV5115.isPreOpenWorkday) {
    // 09:25 开盘前不拉盘前归零盘口，保留上一交易日完整收盘价与资金
    if (isManual) {
      if (typeof hydrateAnchorLiteAndLatestDataV49 === "function") await hydrateAnchorLiteAndLatestDataV49();
      if (typeof renderAllV49 === "function") renderAllV49();
      if (typeof showToast === "function") showToast(`🌙 09:25开盘前：当前展示上一交易日(${_schPollV5115.pickYmd.slice(5)})收盘数据，09:25后刷新切当日实时`, "info", 2800);
    }
    return;
  }
  _watchPollInFlight = true;
  const _pollWdV5124 = setTimeout(() => { _watchPollInFlight = false; }, 8000);
  try {
    const codesSet = new Set();
    if (V49.focusCode) codesSet.add(V49.focusCode);
    Object.keys(V49.holdingsMap).forEach(c => { if (!V49.holdingsMap[c].sold) codesSet.add(c); });
    (STATE.rows || []).forEach(r => { if (r && r.code) codesSet.add(normalizeCode6(r.code)); });
    V49.starSet.forEach(c => codesSet.add(c));
    Object.keys(V49.diagMap).forEach(c => codesSet.add(c));
    Object.keys(V49.hunterArchive).slice(0, 40).forEach(c => codesSet.add(c));
    Object.keys(V49.darkInflowMap || {}).slice(0, 25).forEach(c => codesSet.add(c));
    Object.keys(V49.shallowGoldMap || {}).slice(0, 30).forEach(c => codesSet.add(c));
    Object.keys(V49.auctionDualMap || {}).slice(0, 30).forEach(c => codesSet.add(c));
    Object.keys(V49.kwResonanceMap || {}).slice(0, 30).forEach(c => codesSet.add(c));
    Object.keys(V49.antiNukeLongLegMap || {}).slice(0, 30).forEach(c => codesSet.add(c));
    Object.keys(V49.xushiTailMap || {}).slice(0, 20).forEach(c => codesSet.add(c));
    if (typeof getEtfT0ListV51 === "function") getEtfT0ListV51().forEach(x => codesSet.add(x.code));

    const codes = Array.from(codesSet).filter(Boolean).slice(0, 200);
    if (!codes.length) return;

    // V51.24 带硬超时熔断的双通道并发拉取，杜绝单次慢请求永久锁死 _watchPollInFlight
    const _rCapV5124 = (p, ms) => Promise.race([Promise.resolve(p).catch(() => ({})), new Promise((r) => setTimeout(() => r({}), ms))]);
    const [l1Map, emMap] = await Promise.all([
      _rCapV5124(fetchTencentL1Batch(codes), 4000),
      _rCapV5124(fetchEastmoney4TierBatch(codes), 3500)
    ]);
    codes.forEach(c => mergeFourSourceQuoteV49(c, l1Map[c], emMap[c]));

    // 巡检实盘持仓风控 + 四轨主战实时买点哨兵，并刷新提醒舱/列表/详情盘口
    checkHoldingsLiveAlertsV49();
    checkFourTrackLiveBuyAlertsV50();
    if (typeof maybeAutoPushNextDayPoolV50 === "function") maybeAutoPushNextDayPoolV50();
    renderAlertRiskCabinV49();
    renderFilterCabinCountsV49();
    renderLeftPoolCardsV49(false);
    if (V49.focusCode) {
      refreshRightCabinLiveHeaderAndOb5V49();
      if (V49.leftChartTab === "fs") loadIntradayTwoStageRace(V49.focusCode, true);
    }
    if (isManual) showToast("⚡ 已完成全池腾讯五档 + 东财四档并发刷新", "info", 1800);
  } finally {
    clearTimeout(_pollWdV5124);
    _watchPollInFlight = false;
  }
}

/* ==================== Bug 3 根治：分时图 Promise.any 两阶段极速竞速引擎 ==================== */
async function fetchTencentMinFast(code) {
  const b = classifyStockBoardV49(code);
  const ctrl = new AbortController();
  const tid = setTimeout(() => ctrl.abort(), 2200);
  const resp = await fetch(`https://web.ifzq.gtimg.cn/appstock/app/minute/query?code=${b.qtPref}&_=${Date.now()}`, { signal: ctrl.signal });
  clearTimeout(tid);
  const js = await resp.json();
  const node = js && js.data && js.data[b.qtPref];
  const arr = node && node.data && node.data.data;
  if (!Array.isArray(arr) || !arr.length) throw new Error("empty_tx_min");
  const prevC = Number((node.qt && node.qt[b.qtPref] && node.qt[b.qtPref][4]) || (V49.liveQt[code] && V49.liveQt[code].prevClose) || 0);
  let prevCumVol = 0, prevCumAmt = 0;
  const pts = arr.map((line) => {
    const sp = String(line).trim().split(/\s+/);
    const rawHm = sp[0] || "0930";
    const hm = `${rawHm.slice(0, 2)}:${rawHm.slice(2, 4)}`;
    const px = Number(sp[1] || 0);
    const cumVol = Number(sp[2] || 0);
    const cumAmt = Number(sp[3] || 0);
    const dVol = Math.max(0, cumVol - prevCumVol);
    const dAmt = Math.max(0, cumAmt - prevCumAmt);
    prevCumVol = cumVol;
    prevCumAmt = cumAmt;
    const vwap = cumVol > 0 && cumAmt > 0 ? cumAmt / (cumVol * 100) : px;
    return [hm, px, Number(vwap.toFixed(3)), dVol, Number((dAmt / 10000).toFixed(2))];
  });
  return { src: "腾讯极速源", prevClose: prevC, pts };
}

let _jsonpSeqV51 = 0;
function fetchJsonpV51(url, cbParam = "cb", timeoutMs = 4500) {
  return new Promise((resolve, reject) => {
    const cbName = `__dwl_jp_${Date.now()}_${++_jsonpSeqV51}`;
    const sep = url.includes("?") ? "&" : "?";
    const s = document.createElement("script");
    let done = false;
    const cleanup = (isLateGuard = false) => {
      if (isLateGuard) {
        window[cbName] = () => {};
        setTimeout(() => { try { delete window[cbName]; } catch (_) { window[cbName] = undefined; } }, 15000);
      } else {
        try { delete window[cbName]; } catch (_) { window[cbName] = undefined; }
      }
      if (s.parentNode) s.parentNode.removeChild(s);
    };
    const tid = setTimeout(() => {
      if (done) return;
      done = true;
      cleanup(true);
      reject(new Error("jsonp_timeout"));
    }, timeoutMs);
    window[cbName] = (data) => {
      if (done) return;
      done = true;
      clearTimeout(tid);
      cleanup(false);
      resolve(data);
    };
    s.onerror = () => {
      if (done) return;
      done = true;
      clearTimeout(tid);
      cleanup(true);
      reject(new Error("jsonp_error"));
    };
    s.async = true;
    s.src = `${url}${sep}${cbParam}=${cbName}`;
    document.head.appendChild(s);
  });
}

let _emFetchFastSkipUntilV5119 = 0;
async function fetchEastmoneyJsonWithJsonpV51(url, timeoutMs = 3600) {
  const now = Date.now();
  if (now >= _emFetchFastSkipUntilV5119) {
    try {
      const ctrl = new AbortController();
      const tid = setTimeout(() => ctrl.abort(), Math.min(2000, timeoutMs));
      const resp = await fetch(url, { signal: ctrl.signal, cache: "no-store" });
      clearTimeout(tid);
      if (resp.ok) {
        const js = await resp.json();
        if (js && js.data) return js;
      }
      _emFetchFastSkipUntilV5119 = Date.now() + 60000;
    } catch (_) {
      _emFetchFastSkipUntilV5119 = Date.now() + 60000;
    }
  }
  return await fetchJsonpV51(url, "cb", Math.min(3200, timeoutMs));
}

async function fetchWithTimeoutV5124(url, opts = {}, timeoutMs = 6000) {
  const ctrl = new AbortController();
  const tid = setTimeout(() => ctrl.abort(), timeoutMs);
  try {
    return await fetch(url, Object.assign({}, opts || {}, { signal: ctrl.signal }));
  } finally {
    clearTimeout(tid);
  }
}

async function fetchLocalDataJsonSafeV5119(timeoutMs = 6000) {
  try {
    const resp = await fetchWithTimeoutV5124(`./data.json?_=${Date.now()}`, { cache: "no-store" }, timeoutMs);
    if (resp && resp.ok) {
      const freshData = await resp.json();
      if (freshData && Array.isArray(freshData.rows)) {
        STATE = freshData;
        return { ok: true, updated: true };
      }
    }
    return { ok: false, updated: false };
  } catch (_) {
    return { ok: false, updated: false };
  }
}

async function fetchEastmoneyMinFast(code) {
  const c = normalizeCode6(code);
  const b = classifyStockBoardV49(c);
  const url = `https://push2.eastmoney.com/api/qt/stock/trends2/get?secid=${b.secid}&fields1=f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f11,f12,f13&fields2=f51,f52,f53,f54,f55,f56,f57,f58&iscr=0&ndays=1&_=${Date.now()}`;
  const js = await fetchEastmoneyJsonWithJsonpV51(url, 4200);
  if (js && js.data && js.data.code && normalizeCode6(js.data.code) !== c) throw new Error("code_mismatch");
  const tr = js && js.data && js.data.trends;
  if (!Array.isArray(tr) || !tr.length) throw new Error("empty_em_min");
  const prevC = Number(js.data.prePrice || 0);
  const pts = tr.map((rowStr) => {
    const sp = String(rowStr).split(",");
    const hm = (sp[0] || "").slice(-5);
    const px = Number(sp[2] || 0);
    const vol = Number(sp[5] || 0);
    const amt = Number(sp[6] || 0);
    const avg = Number(sp[7] || px);
    return [hm, px, Number((avg || px).toFixed(3)), vol, Number((amt / 10000).toFixed(2))];
  });
  return { src: "东财极速源", prevClose: prevC, pts };
}

async function fetchEastmoneyFlowOverlay(code) {
  const c = normalizeCode6(code);
  const b = classifyStockBoardV49(c);
  const url = `https://push2.eastmoney.com/api/qt/stock/fflow/kline/get?lmt=0&klt=1&secid=${b.secid}&fields1=f1,f2,f3,f7&fields2=f51,f52,f53,f54,f55,f56&_=${Date.now()}`;
  const js = await fetchEastmoneyJsonWithJsonpV51(url, 4200);
  if (js && js.data && js.data.code && normalizeCode6(js.data.code) !== c) return [];
  const kl = js && js.data && js.data.klines;
  if (!Array.isArray(kl) || !kl.length) return [];
  return kl.map((s) => {
    const sp = String(s).split(",");
    const hm = (sp[0] || "").slice(-5);
    const mainW = Number(sp[1] || 0) / 10000;
    const midW = Number(sp[3] || 0) / 10000;
    const calW = mainW * 0.65 + midW * 0.35;
    return [hm, Number(mainW.toFixed(1)), Number(calW.toFixed(1))];
  });
}

let _fsRaceSeq = 0;
async function loadIntradayTwoStageRace(code, silentRefresh = false) {
  const c = normalizeCode6(code);
  if (!c) return;
  const reqId = ++_fsRaceSeq;
  const t0 = performance.now();
  const noteEl = document.getElementById("leftChartSubNote");

  try {
    // 第一阶段：Promise.any 双源极速竞速（150~300ms 先出分时现价/均价黄线/量柱！）
    const fastRes = await Promise.any([fetchTencentMinFast(c), fetchEastmoneyMinFast(c)]);
    if (reqId !== _fsRaceSeq && c === V49.focusCode) return;
    const prevRec = V49.fsCache[c] || {};
    V49.fsCache[c] = {
      prevClose: fastRes.prevClose || (V49.liveQt[c] && V49.liveQt[c].prevClose) || 0,
      pts: fastRes.pts,
      flowPts: prevRec.flowPts || [],
      ts: Date.now()
    };
    const ms1 = Math.round(performance.now() - t0);
    if (noteEl && c === V49.focusCode && V49.leftChartTab === "fs") {
      noteEl.textContent = `⚡${fastRes.src} ${ms1}ms首屏 · 资金流叠加中…`;
    }
    if (c === V49.focusCode && V49.leftChartTab === "fs") {
      renderLeftTriIntradayChartV49(c);
    }

    // 第二阶段：异步叠加东财四档分钟主力&校准暗盘曲线（不阻塞看图）
    fetchEastmoneyFlowOverlay(c).then((flowPts) => {
      if (!V49.fsCache[c]) return;
      if (Array.isArray(flowPts) && flowPts.length) {
        V49.fsCache[c].flowPts = flowPts;
        if (c === V49.focusCode && V49.leftChartTab === "fs") {
          renderLeftTriIntradayChartV49(c);
          if (noteEl) noteEl.textContent = `⚡${fastRes.src} ${ms1}ms首屏 · 四源资金已叠加`;
        }
      } else if (noteEl && c === V49.focusCode && V49.leftChartTab === "fs") {
        noteEl.textContent = `⚡${fastRes.src} ${ms1}ms · L1内外盘实时驱动`;
      }
    }).catch(() => {});
  } catch (_) {
    if (c === V49.focusCode && V49.leftChartTab === "fs") {
      if (noteEl && !silentRefresh) noteEl.textContent = "分时源暂忙，已切换为当前股L1快照";
      renderLeftTriIntradayChartV49(c);
    }
  }
}

/* 拉取 280 日前复权日 K 并联动 IndexedDB 260 日筹码底仓秒算 */
async function fetchDailyKline280dV49(code, forceRefresh = false) {
  const c = normalizeCode6(code);
  if (!c) return [];
  if (!forceRefresh && V49.klineCache[c] && (Date.now() - V49.klineCache[c].ts < 180000)) {
    return V49.klineCache[c].bars;
  }
  const b = classifyStockBoardV49(c);
  // 东财前复权日 K(含CORS防拦截JSONP兜底) + 腾讯前复权日 K Promise.any 双源竞速
  const pEm = (async () => {
    const url = `https://push2his.eastmoney.com/api/qt/stock/kline/get?secid=${b.secid}&fields1=f1,f2,f3,f4,f5,f6&fields2=f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61&klt=101&fqt=1&end=20500101&lmt=280&_=${Date.now()}`;
    const js = await fetchEastmoneyJsonWithJsonpV51(url, 4800);
    if (js && js.data && js.data.code && normalizeCode6(js.data.code) !== c) throw new Error("em_k_code_mismatch");
    const kl = js && js.data && js.data.klines;
    if (!Array.isArray(kl) || kl.length < 15) throw new Error("em_k_empty");
    const out = kl.map((s) => {
      const sp = String(s).split(",");
      return [sp[0], Number(sp[1]), Number(sp[2]), Number(sp[3]), Number(sp[4]), Number(sp[5]), Number(sp[6]), Math.max(0.1, Number(sp[10] || 0))];
    });
    out._turnSrc = "东财真实换手";
    return out;
  })();

  const pTx = (async () => {
    const ctrl = new AbortController();
    const tid = setTimeout(() => ctrl.abort(), 4500);
    const url = `https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param=${b.qtPref},day,,,280,qfq&_=${Date.now()}`;
    const resp = await fetch(url, { signal: ctrl.signal });
    clearTimeout(tid);
    const js = await resp.json();
    const node = js && js.data && js.data[b.qtPref];
    const kl = (node && (node.qfqday || node.day)) || [];
    if (!Array.isArray(kl) || kl.length < 15) throw new Error("tx_k_empty");
    const _ancTx = ANCHOR_MAP[c] || {};
    const _rowTx = (typeof findRowByCodeV49 === "function" ? findRowByCodeV49(c) : null) || {};
    const _qtTx = (V49.liveQt && V49.liveQt[c]) || {};
    const _mvYi = Number(_qtTx.mvYi || _qtTx.floatMvYi || _rowTx.mv || _ancTx.mv || 0);
    const _refPx = Number(_qtTx.price || _rowTx.price || _ancTx.c || (kl[kl.length - 1] && kl[kl.length - 1][2]) || 0);
    const _floatHands = (_mvYi > 0 && _refPx > 0) ? ((_mvYi * 1e8 / _refPx) / 100.0) : 0;
    const _vols = kl.map((a) => Math.max(0, Number(a[5] || 0)));
    const _recent20 = _vols.slice(-20).filter((v) => v > 0);
    const _avgVol20 = _recent20.length ? (_recent20.reduce((s, v) => s + v, 0) / _recent20.length) : 0;
    const _refHsl = Number(_qtTx.hsl || _rowTx.turnover || _rowTx.hsl || 0);
    const _baseTurn = (_refHsl > 0.2 && _refHsl < 45) ? _refHsl : 2.2;
    const out = kl.map((a) => {
      const volH = Math.max(0, Number(a[5] || 0));
      let estTurn = 1.0;
      if (_floatHands > 0 && volH > 0) {
        estTurn = Math.min(65.0, Math.max(0.15, (volH / _floatHands) * 100.0));
      } else if (_avgVol20 > 0 && volH > 0) {
        estTurn = Math.min(35.0, Math.max(0.2, (volH / _avgVol20) * _baseTurn));
      }
      return [String(a[0]), Number(a[1]), Number(a[2]), Number(a[3]), Number(a[4]), volH, 0, Number(estTurn.toFixed(2))];
    });
    out._turnSrc = _floatHands > 0 ? "腾讯流通股本换算" : "腾讯20日均量缩放";
    return out;
  })();

  try {
    const bars = await Promise.any([pEm, pTx]);
    bars._code = c;
    V49.klineCache[c] = { bars, ts: Date.now() };
    return bars;
  } catch (_) {
    return (V49.klineCache[c] && V49.klineCache[c].bars) || [];
  }
}

async function getOrCompute300dCyqFast(code, forceRebuild = false) {
  const c = normalizeCode6(code);
  const bars = await fetchDailyKline280dV49(c, forceRebuild);
  if (!bars || bars.length < 15) return null;

  // 若盘中有最新实时价，将最后一根 T0 K 线动态拼接/更新
  const qt = V49.liveQt[c];
  const workBars = bars.slice();
  workBars._code = c;
  workBars._turnSrc = bars._turnSrc || "东财真实换手";
  if (qt && qt.price > 0 && qt.tradeDate) {
    const last = workBars[workBars.length - 1];
    const fallbackTurn = Math.max(0.2, Number(last[7] || 1.0));
    if (String(last[0]) === qt.tradeDate) {
      workBars[workBars.length - 1] = [
        qt.tradeDate,
        qt.open || last[1],
        qt.price,
        Math.max(qt.high || qt.price, last[3]),
        Math.min(qt.low || qt.price, last[4] > 0 ? last[4] : qt.price),
        qt.volHands || last[5],
        (qt.amtWan || 0) * 10000 || last[6],
        qt.hsl > 0 ? qt.hsl : fallbackTurn
      ];
    } else if (qt.tradeDate > String(last[0])) {
      workBars.push([qt.tradeDate, qt.open || qt.price, qt.price, qt.high || qt.price, qt.low || qt.price, qt.volHands || 0, (qt.amtWan || 0) * 10000, qt.hsl > 0 ? qt.hsl : fallbackTurn]);
    }
  }

  const t1Idx = Math.max(1, workBars.length - 1);
  const expectedHistDate = String(workBars[t1Idx - 1][0] || "");
  let preBase = null;
  if (!forceRebuild) {
    const cached = await idbGetCyqBase(c);
    if (cached && cached.lastHistDate === expectedHistDate && cached.endIdx === t1Idx) {
      preBase = cached;
    }
  }
  if (!preBase) {
    preBase = buildPrecomputedCyqBase(workBars, t1Idx);
    if (preBase) {
      idbPutCyqBase(Object.assign({ id: c }, preBase));
    }
  }
  const cyqRes = computeCYQAtIndex(workBars, workBars.length - 1, preBase);
  if (cyqRes) {
    V49.cyqMemCache[c] = { dateKey: expectedHistDate, res: cyqRes, ts: Date.now() };
    if (typeof invalidateEvalMemoV5118 === "function") invalidateEvalMemoV5118();
  }
  return cyqRes;
}

/* ==================== Bug 4 根治：盘中猎手 6s脉冲快扫 + 15s全维精验 + 🟡蓄势预备哨 + 0.1s合成音 + 微信合并直推 ==================== */
function playSynthChimeV49(mode = "hunter") {
  if (!V49.voiceOn) return;
  try {
    const Ctx = window.AudioContext || window.webkitAudioContext;
    if (!Ctx) return;
    if (!V49.audioCtx) V49.audioCtx = new Ctx();
    const ctx = V49.audioCtx;
    if (ctx.state === "suspended") ctx.resume().catch(() => {});
    const now = ctx.currentTime;
    const freqs = mode === "risk" ? [880, 620] : (mode === "whistle" ? [587.33, 740] : [523.25, 783.99]);
    freqs.forEach((f, idx) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = mode === "risk" ? "sawtooth" : "triangle";
      osc.frequency.setValueAtTime(f, now + idx * 0.09);
      gain.gain.setValueAtTime(0.001, now + idx * 0.09);
      gain.gain.exponentialRampToValueAtTime(0.16, now + idx * 0.09 + 0.02);
      gain.gain.exponentialRampToValueAtTime(0.0001, now + idx * 0.09 + 0.18);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(now + idx * 0.09);
      osc.stop(now + idx * 0.09 + 0.20);
    });
  } catch (_) {}
}

function speakBriefV49(text, cooldownKey, cooldownMs = 90000) {
  if (!V49.voiceOn || typeof speechSynthesis === "undefined") return;
  const now = Date.now();
  if (cooldownKey && V49.speechCooldown[cooldownKey] && (now - V49.speechCooldown[cooldownKey] < cooldownMs)) return;
  if (cooldownKey) V49.speechCooldown[cooldownKey] = now;
  try {
    const u = new SpeechSynthesisUtterance(String(text || ""));
    u.lang = "zh-CN";
    u.rate = 1.1;
    speechSynthesis.speak(u);
  } catch (_) {}
}

let _hunterCandidateQueue = [];
let _hunterPulseBusy = false;
let _hunterAuditBusy = false;

function evalPeRiskV5839(peRaw, ymdStr) {
  const pe = (peRaw !== undefined && peRaw !== null && peRaw !== "" && peRaw !== "-") ? Number(peRaw) : NaN;
  if (!Number.isFinite(pe) || pe === 0 || pe > 0) {
    return { blocked: false, microLoss: false, peTtm: (Number.isFinite(pe) && pe !== 0) ? pe : null, reason: "" };
  }
  const bj = (typeof getBjNow === "function") ? getBjNow() : { ymd: new Date(Date.now() + 8 * 3600 * 1000).toISOString().slice(0, 10) };
  const ymd = String(ymdStr || bj.ymd || "");
  const mo = Number(ymd.slice(5, 7) || 0);
  const dy = Number(ymd.slice(8, 10) || 0);
  const isHiWin = (mo === 1 || mo === 4 || (mo === 12 && dy >= 20));
  if (pe >= -20.0) return { blocked: true, microLoss: false, peTtm: pe, reason: `深亏排雷(PE=${pe.toFixed(1)})` };
  if (isHiWin && pe >= -50.0) return { blocked: true, microLoss: false, peTtm: pe, reason: `业绩季中亏排雷(PE=${pe.toFixed(1)})` };
  return { blocked: false, microLoss: true, peTtm: pe, reason: "" };
}

/* 10秒脉冲快扫：全自动静默抓全市场沪深主板非 ST 急速上涨异动候选（自动排除 300/301/688/4/8/920 及 ST） */
async function runHunterPulse6s(forceRun = false) {
  if (_hunterPulseBusy || (!forceRun && !isTradingActiveSessionV49())) return;
  _hunterPulseBusy = true;
  const _hpWdV5124 = setTimeout(() => { _hunterPulseBusy = false; }, 6000);
  try {
    const fs = "m:0+t:6,m:0+t:13,m:1+t:2";
    const fields = "f12,f14,f2,f3,f5,f6,f8,f9,f10,f15,f16,f17,f18,f22,f62,f100";
    const _tsNow = Date.now();
    const urlSpd = `https://push2.eastmoney.com/api/qt/clist/get?pn=1&pz=80&po=1&np=1&fltt=2&invt=2&fid=f22&fs=${encodeURIComponent(fs)}&fields=${fields}&_=${_tsNow}`;
    const urlAmp = `https://push2.eastmoney.com/api/qt/clist/get?pn=1&pz=100&po=1&np=1&fltt=2&invt=2&fid=f7&fs=${encodeURIComponent(fs)}&fields=${fields}&_=${_tsNow + 1}`;
    // V58.5/V58.39 「量在价先 + 爆量反核」提前种子入口（覆盖水下爆量启动如天普股份与低位放量马前炮）
    const urlVr = `https://push2.eastmoney.com/api/qt/clist/get?pn=1&pz=80&po=1&np=1&fltt=2&invt=2&fid=f10&fs=${encodeURIComponent(fs)}&fields=${fields}&_=${_tsNow + 2}`;
    // V58.37 新增「资金在价先」主力净流入前80暗流入口（专抓涨幅 -1.8%~+3.0% 尚未大拉但主力已先吃货的低位起爆票！）
    const urlFund = `https://push2.eastmoney.com/api/qt/clist/get?pn=1&pz=80&po=1&np=1&fltt=2&invt=2&fid=f62&fs=${encodeURIComponent(fs)}&fields=${fields}&_=${_tsNow + 3}`;
    const [rSpd, rAmp, rVr, rFund] = await Promise.allSettled([
      fetchEastmoneyJsonWithJsonpV51(urlSpd, 3200),
      fetchEastmoneyJsonWithJsonpV51(urlAmp, 3200),
      fetchEastmoneyJsonWithJsonpV51(urlVr, 3200),
      fetchEastmoneyJsonWithJsonpV51(urlFund, 3200)
    ]);
    const listSpd = (rSpd.status === "fulfilled" && rSpd.value && rSpd.value.data && rSpd.value.data.diff) || [];
    const listAmp = (rAmp.status === "fulfilled" && rAmp.value && rAmp.value.data && rAmp.value.data.diff) || [];
    const listVr = (rVr.status === "fulfilled" && rVr.value && rVr.value.data && rVr.value.data.diff) || [];
    const listFund = (rFund.status === "fulfilled" && rFund.value && rFund.value.data && rFund.value.data.diff) || [];
    const allMap = new Map();
    const cands = [];
    const parseItem = (d) => {
      const c = normalizeCode6(d.f12);
      const nm = String(d.f14 || "").trim();
      const b = classifyStockBoardV49(c, nm);
      if (!b.isMainboardNonSt) return null; // 严格锁死沪深主板非 ST
      // V58.39 修正版口径A前置排雷：全年剔深亏(-20<=PE<0)，1/4/12月下旬剔中重亏(-50<=PE<0)，极微亏(PE<-50)保留标徽章
      const peEval = evalPeRiskV5839(d.f9);
      if (peEval.blocked) return null;
      const gPre = (typeof getGeminiIntelForCodeV56 === "function") ? getGeminiIntelForCodeV56(c) : null;
      if (gPre && (gPre.level === "RED_BLACK_SWAN" || /硬雷|净资产为负|立案|退市|暴雷/.test(String(gPre.badge || "")))) return null;
      const px = Number(d.f2 || 0), chg = Number(d.f3 || 0);
      const volHand = Number(d.f5 || 0), amt = Number(d.f6 || 0), amtWan = amt / 10000;
      const spd = Number(d.f22 || 0), tr = Number(d.f8 || 0);
      const high = Number(d.f15 || px), low = Number(d.f16 || px), open = Number(d.f17 || px), prevClose = Number(d.f18 || px);
      if (px <= 1.5 || amtWan < 1500) return null;
      const vwap = volHand > 0 ? amt / (volHand * 100) : 0;
      const reboundPct = (prevClose > 0 && low > 0) ? ((px - low) / prevClose * 100) : 0;
      const limitDnPx = prevClose > 0 ? prevClose * 0.90 : 0;
      const offLimitPct = (limitDnPx > 0 && px > 0) ? ((px / limitDnPx - 1) * 100) : 0;
      const anc = ANCHOR_MAP[c] || {};
      return {
        code: c, name: nm, px, chg, speed: spd, amtWan, tr,
        vr: Number(d.f10 || 1.0), mainNetWan: Number(d.f62 || 0) / 10000,
        peTtm: peEval.peTtm,
        high, low, open, prevClose, vwap, aboveVwap: vwap > 0 && px >= vwap,
        reboundPct, offLimitPct,
        ind: String(d.f100 || anc.ind || "").trim(),
        seedTag: "em"
      };
    };
    listSpd.forEach((d) => {
      const it = parseItem(d);
      if (!it) return;
      allMap.set(it.code, it);
      const anc = ANCHOR_MAP[it.code] || {};
      if (it.amtWan >= 1800 && it.chg <= 9.4 && Number(anc.g60 || 0) < 52.0) cands.push(it);
    });
    listAmp.forEach((d) => {
      const it = parseItem(d);
      if (!it) return;
      if (!allMap.has(it.code)) allMap.set(it.code, it);
    });
    listVr.forEach((d) => {
      const it = parseItem(d);
      if (!it) return;
      const isDeepBurst = it.vr >= 3.0 && it.amtWan >= 5000 && it.chg >= -9.8 && it.chg <= 8.2;
      if ((isDeepBurst || (it.chg >= -3.5 && it.chg <= 3.5)) && !allMap.has(it.code)) {
        it.seedTag = "em_vr";
        allMap.set(it.code, it);
      }
    });
    listFund.forEach((d) => {
      const it = parseItem(d);
      if (!it) return;
      if (it.chg >= -1.8 && it.chg <= 3.2 && it.mainNetWan >= 500 && it.amtWan >= 2500) {
        const prev = allMap.get(it.code);
        if (!prev) {
          it.seedTag = "em_fund";
          allMap.set(it.code, it);
        } else {
          prev.seedFundFirst = true;
        }
      }
    });
    // V58.3 海外代理/无痕网络东财 push2 受限自动切腾讯 L1 批量扫主板活跃池兜底（彻底消灭电脑端异动雷达0只）
    if (allMap.size === 0 && typeof fetchTencentL1Batch === "function") {
      try {
        const seedSet = new Set();
        Object.keys(V49.darkInflowMap || {}).forEach((c) => seedSet.add(c));
        Object.keys(V49.kwResonanceMap || {}).forEach((c) => seedSet.add(c));
        ((STATE && STATE.rows) || []).forEach((r) => { if (r && r.code) seedSet.add(normalizeCode6(r.code)); });
        Object.keys(ANCHOR_MAP || {})
          .filter((c) => classifyStockBoardV49(c, (ANCHOR_MAP[c] && ANCHOR_MAP[c].name) || "").isMainboardNonSt)
          .sort((a, b) => Number((ANCHOR_MAP[b] && ANCHOR_MAP[b].amt20) || 0) - Number((ANCHOR_MAP[a] && ANCHOR_MAP[a].amt20) || 0))
          .slice(0, 240)
          .forEach((c) => seedSet.add(c));
        const txMap = await fetchTencentL1Batch(Array.from(seedSet).slice(0, 250));
        if (!V49._txRadarPrevPxMapV583) V49._txRadarPrevPxMapV583 = {};
        const prevPxM = V49._txRadarPrevPxMapV583;
        Object.keys(txMap || {}).forEach((c) => {
          const q = txMap[c];
          if (!q || !(q.price > 1.5) || !(q.amtWan >= 1500)) return;
          if (!classifyStockBoardV49(c, q.name).isMainboardNonSt) return;
          const prevC = Number(q.prevClose || q.price);
          const vwap = Number(q.vwap || q.price);
          const reboundPct = (prevC > 0 && q.low > 0) ? ((q.price - q.low) / prevC * 100) : 0;
          const limitDnPx = prevC > 0 ? prevC * 0.90 : 0;
          const offLimitPct = (limitDnPx > 0 && q.price > 0) ? ((q.price / limitDnPx - 1) * 100) : 0;
          const lastTickPx = Number(prevPxM[c] || 0);
          prevPxM[c] = q.price;
          const tickSpd = (lastTickPx > 0 && prevC > 0) ? (((q.price - lastTickPx) / prevC) * 100) : Number(Math.max(0, reboundPct * 0.22).toFixed(2));
          const anc = ANCHOR_MAP[c] || {};
          const it = {
            code: c, name: q.name, px: q.price, chg: q.chg, speed: Number(tickSpd.toFixed(2)),
            amtWan: q.amtWan, tr: q.hsl || 0, vr: 1.2, mainNetWan: q.activeNetWan || 0,
            high: q.high, low: q.low, open: q.open, prevClose: prevC, vwap,
            aboveVwap: vwap > 0 && q.price >= vwap, reboundPct, offLimitPct,
            ind: String(anc.ind || "").trim(), seedTag: "tx"
          };
          allMap.set(c, it);
          if (it.amtWan >= 1800 && it.chg <= 9.4 && Number(anc.g60 || 0) < 52.0) cands.push(it);
        });
      } catch (_) {}
    }
    const allItems = Array.from(allMap.values());
    if (allItems.length === 0) {
      // V57.4 防画面消失：接口偶发空响应/抖动时保留上一帧，绝不清空列表
      V49.radarNetWarnV574 = true;
      if (V49.activePage === "radar" && typeof renderLiveSurgeRadarPageV570 === "function") renderLiveSurgeRadarPageV570(true);
      return;
    }
    V49.radarNetWarnV574 = false;
    // V57.4 四轨全覆盖防脉冲状态机（修复旧版锁死 chg 2.0~6.5 漏杀天普/东华的Bug）
    if (!V49.radarPulseStreakV571) V49.radarPulseStreakV571 = {};
    const prevStreak = V49.radarPulseStreakV571;
    const nextStreak = {};
    const indSurgeCnt = {};
    allItems.forEach((it) => {
      it.pbFromHi = it.high > 0 ? Math.max(0, (it.high - it.px) / it.high * 100) : 9.9;
      it.lowPct = (it.prevClose > 0 && it.low > 0) ? ((it.low / it.prevClose - 1) * 100) : 0;
      if (it.speed >= 0.8 && it.chg >= 1.5 && it.ind) {
        indSurgeCnt[it.ind] = (indSurgeCnt[it.ind] || 0) + 1;
      }
      const inDtStreak = it.lowPct <= -9.5 && it.chg >= -5.0 && it.aboveVwap && it.pbFromHi <= 1.5;
      const inDeepVStreak = it.lowPct <= -3.0 && it.reboundPct >= 2.5 && it.chg >= -3.5 && it.chg <= 5.5 && it.aboveVwap && it.pbFromHi <= 1.0;
      const inShallowStreak = it.lowPct <= -1.0 && it.reboundPct >= 2.0 && it.chg >= -0.5 && it.chg <= 5.5 && it.aboveVwap && it.pbFromHi <= 0.8;
      const inWaterStreak = it.aboveVwap && it.pbFromHi <= 0.8 && it.chg >= 2.0 && it.chg <= 8.5;
      if (inDtStreak || inDeepVStreak || inShallowStreak || inWaterStreak) {
        nextStreak[it.code] = Math.min(99, (prevStreak[it.code] || 0) + 1);
      }
    });
    V49.radarPulseStreakV571 = nextStreak;
    // V57.6/V58.37/V58.39 全候选池免费腾讯五档盘口卖压验真（优先保送「资金在价先」与「爆量建新底(天普类)」票，不被挤出五档名额！）
    const surgeRaw = allItems.filter((it) => (it.speed > 0 || it.chg >= 2.0 || (it.vr >= 3.0 && it.amtWan >= 5000 && it.reboundPct >= 1.5) || ((it.seedTag === "em_fund" || it.seedFundFirst) && it.mainNetWan >= 500 && it.chg >= -1.8 && it.chg <= 3.2)) && !(it.px < 2.2 && it.amtWan < 5000));
    const pullRaw = allItems.filter((it) => it.prevClose > 0 && it.low > 0 && it.low <= it.prevClose * 0.985 && (it.reboundPct >= 2.0 || it.speed >= 0.8 || (it.vr >= 3.0 && it.amtWan >= 5000 && it.reboundPct >= 1.2)) && !(it.px < 2.2 && it.amtWan < 5000));
    const unsealRaw = allItems.filter((it) => it.prevClose > 0 && it.low > 0 && it.amtWan >= 2000 && it.low <= it.prevClose * 0.905 && it.px > it.prevClose * 0.91);
    const _wallUniqueMap = new Map();
    [...surgeRaw, ...pullRaw, ...unsealRaw].forEach((x) => {
      if (x && x.chg < 9.5 && x.chg > -9.5 && !_wallUniqueMap.has(x.code)) _wallUniqueMap.set(x.code, x);
    });
    const _wallAll5837 = Array.from(_wallUniqueMap.values());
    const _burstCodes5839 = _wallAll5837
      .filter((x) => x.vr >= 3.0 && x.amtWan >= 5000)
      .sort((a, b) => (b.vr - a.vr) || (b.amtWan - a.amtWan))
      .slice(0, 24)
      .map((x) => x.code);
    const _fundFirstCodes5837 = _wallAll5837
      .filter((x) => (x.seedTag === "em_fund" || x.seedFundFirst) && x.chg <= 3.5)
      .sort((a, b) => (b.mainNetWan - a.mainNetWan))
      .slice(0, 28)
      .map((x) => x.code);
    const _spdWallCodes5837 = _wallAll5837
      .sort((a, b) => (b.speed - a.speed) || (b.reboundPct - a.reboundPct) || (b.amtWan - a.amtWan))
      .slice(0, 72)
      .map((x) => x.code);
    const _dynWatchCodes5838 = (typeof getTodayDynWatchCodesV5838 === "function") ? getTodayDynWatchCodesV5838(36) : [];
    const _wallCodes = Array.from(new Set([..._burstCodes5839, ..._fundFirstCodes5837, ..._dynWatchCodes5838, ..._spdWallCodes5837])).slice(0, 120);
    if (_wallCodes.length && typeof fetchTencentQuotes === "function") {
      try {
        const wQt = await _rCapV5124(fetchTencentQuotes(_wallCodes), 2600, "radar_wall");
        if (wQt && typeof wQt === "object") {
          V49.liveQt = V49.liveQt || {};
          Object.keys(wQt).forEach((k) => {
            if (wQt[k]) V49.liveQt[k] = Object.assign({}, V49.liveQt[k] || {}, wQt[k]);
          });
        }
      } catch (_) {}
    }
    const _bjHM = (typeof getBjNow === "function") ? getBjNow().hm : "10:30";
    const _calcOpenMins = (hm) => {
      const [hh, mm] = String(hm || "10:30").split(":").map(Number);
      const t = (hh || 0) * 60 + (mm || 0);
      if (t <= 570) return 5;
      if (t <= 690) return Math.max(5, t - 570);
      if (t < 780) return 120;
      if (t <= 900) return Math.max(125, 120 + (t - 780));
      return 240;
    };
    const _openMinsNow = _calcOpenMins(_bjHM);
    const effMbR = (typeof getEffectiveMarketBreadthV568 === "function") ? getEffectiveMarketBreadthV568() : { up_ratio: 50, dt_cnt: 0, sector_zt_map: {} };
    const mbUpR = Number(effMbR.up_ratio ?? 50);
    const mbDtCnt = Number(effMbR.dt_cnt_nonst ?? effMbR.dt_cnt ?? 0);
    const mbSecZt = effMbR.sector_zt_map || {};
    const bjNowR = (typeof getBjNow === "function") ? getBjNow() : { hm: "10:00" };
    // V58.5 117.6万行5m实证动态门槛：彻底取消10:15锁死，仅对诱多高发段(10:30~11:30)收紧贴线要求；成交额按时段动态缩放
    const _isChopMidV585 = bjNowR.hm >= "10:30" && bjNowR.hm < "11:30";
    const _minAmtFloorV585 = bjNowR.hm < "10:00" ? 1500 : (bjNowR.hm < "11:30" ? 2500 : 3500);
    if (!V49.radarPrevSnapV585) V49.radarPrevSnapV585 = {};
    const _prevSnapMapV585 = V49.radarPrevSnapV585;
    const _nowTsV585 = Date.now();
    const _openSecV585 = Math.max(60, _openMinsNow * 60);
    // V57.2 实时市场情绪、热门板块Top5、领涨身位与池内共振
    const indLeaderMap = {};
    allItems.forEach((it) => {
      if (!it.ind) return;
      const cur = indLeaderMap[it.ind];
      if (!cur || it.chg > cur.chg) indLeaderMap[it.ind] = it;
    });
    const sectorScoreMap = {};
    Object.keys(mbSecZt).forEach((k) => {
      const zt = Number(mbSecZt[k] || 0);
      if (zt > 0) sectorScoreMap[k] = { ind: k, secZt: zt, surgeCnt: Number(indSurgeCnt[k] || 0), score: zt * 3 + Number(indSurgeCnt[k] || 0) };
    });
    Object.keys(indSurgeCnt).forEach((k) => {
      const sc = Number(indSurgeCnt[k] || 0);
      if (!sectorScoreMap[k]) sectorScoreMap[k] = { ind: k, secZt: Number(mbSecZt[k] || 0), surgeCnt: sc, score: Number(mbSecZt[k] || 0) * 3 + sc };
    });
    const hotSectors = Object.values(sectorScoreMap).sort((a, b) => b.score - a.score || b.secZt - a.secZt).slice(0, 5);
    const marketMood = (mbUpR < 35.0 || mbDtCnt >= 20) ? "EBB" : ((mbUpR >= 55.0 && mbDtCnt < 8 && hotSectors.some((x) => x.secZt >= 3)) ? "HOT" : "ROTATE");
    V49.radarMetaV572 = { marketMood, mbUpR, mbDtCnt, hotSectors };
    const poolRows = (typeof STATE !== "undefined" && STATE && Array.isArray(STATE.rows)) ? STATE.rows : [];
    const poolCodeSet = new Set(poolRows.map((r) => normalizeCode6(r.code || r.symbol || "")));
    const holdCodeSet = new Set((typeof getActiveHoldingsV49 === "function" ? getActiveHoldingsV49() : (Array.isArray(V49.holdings) ? V49.holdings : [])).map((h) => normalizeCode6(h.code || "")));
    const starCodeSet = new Set(Array.isArray(V49.starCodes) ? V49.starCodes.map((c) => normalizeCode6(c)) : []);
    // V57.3 四轨并行(跌停反核/深水V反/浅水转强/水上起爆) + 剔除自身真共振 + 4档硬分层 + 100分透明期望收益分
    const enrichRadarVerdict = (it, kind) => {
      const anc = ANCHOR_MAP[it.code] || {};
      const g60 = Number(anc.g60 ?? 0);
      const ov05 = Number(anc.ov05 ?? 15);
      const dBreak = Number(anc.d_brk ?? anc.d_break ?? 0.5);
      const dRes = Number(anc.d_res1 ?? anc.dist_res1_pct ?? 5.0);
      const res1Px = Number(anc.res1 ?? 0);
      const sup08 = Number(anc.sup08 ?? 12.0);
      const liveDistRes1 = (res1Px > 0 && it.px > 0) ? Number((((res1Px - it.px) / it.px) * 100).toFixed(2)) : dRes;
      const qt = (V49.liveQt && V49.liveQt[it.code]) || {};
      const hasDark = qt.calDarkWan != null && Number.isFinite(Number(qt.calDarkWan));
      const darkW = hasDark ? Number(qt.calDarkWan) : 0;
      const outerR = qt.outerRatio != null ? Number(qt.outerRatio) : null;
      // V58.5/V58.28 10秒微差分显微镜（增加放量滞涨撞墙侦测）
      const _outH = Number(qt.outerHands ?? 0);
      const _inH = Number(qt.innerHands ?? 0);
      const _pSnap = _prevSnapMapV585[it.code];
      let dOuterRatio = null;
      let pulseMult = null;
      let dPxPct10s = null;
      if (_pSnap && (_nowTsV585 - _pSnap.ts) >= 4000 && (_nowTsV585 - _pSnap.ts) <= 60000) {
        const dtSec = (_nowTsV585 - _pSnap.ts) / 1000.0;
        const dOut = Math.max(0, _outH - Number(_pSnap.outH || 0));
        const dIn = Math.max(0, _inH - Number(_pSnap.inH || 0));
        if (dOut + dIn >= 20) dOuterRatio = Number(((dOut / (dOut + dIn)) * 100).toFixed(1));
        const dAmt = Math.max(0, Number(it.amtWan || 0) - Number(_pSnap.amtWan || 0));
        const avgPerSec = Number(it.amtWan || 0) / _openSecV585;
        if (avgPerSec > 0.05 && dAmt >= 0) pulseMult = Number(((dAmt / dtSec) / avgPerSec).toFixed(2));
        if (_pSnap.px > 0 && it.px > 0) dPxPct10s = Number((((it.px - _pSnap.px) / _pSnap.px) * 100).toFixed(2));
      }
      _prevSnapMapV585[it.code] = { outH: _outH, inH: _inH, amtWan: Number(it.amtWan || 0), px: Number(it.px || 0), ts: _nowTsV585 };
      const vwapBias = (it.vwap > 0 && it.px > 0) ? ((it.px / it.vwap - 1) * 100) : 0;
      const gIntel = (typeof getGeminiIntelForCodeV56 === "function") ? getGeminiIntelForCodeV56(it.code) : null;
      const hasRedSwan = Boolean(gIntel && (gIntel.level === "RED_BLACK_SWAN" || /硬雷|净资产为负|立案|退市|暴雷/.test(String(gIntel.badge || ""))));
      const _peCand5839 = (it.peTtm != null && Number.isFinite(Number(it.peTtm))) ? Number(it.peTtm) : ((qt.peTtm != null && Number.isFinite(Number(qt.peTtm))) ? Number(qt.peTtm) : null);
      const _peEval5839 = evalPeRiskV5839(_peCand5839);
      const isPeBlockedV5839 = Boolean(_peEval5839.blocked);
      const isMicroLossV5839 = Boolean(_peEval5839.microLoss);
      const peTtmVal5839 = _peEval5839.peTtm;
      const lowPct = (it.prevClose > 0 && it.low > 0) ? ((it.low / it.prevClose - 1) * 100) : 0;
      const isSealed = it.chg >= 9.5;
      // V57.4/V57.5 五档盘口卖压与吃墙秒数（免费腾讯五档·与详情页统一）
      const _wbR = computeOrderBookWallV575(qt, it.amtWan, it.vr, isSealed);
      const askBidRatio5 = _wbR.askBidRatio5;
      const wallEatSec = _wbR.wallEatSec;
      const wallTag = _wbR.wallTag;
      const _g60MissingR = anc.g60 == null;
      const _ev514R = (typeof getStockEvalTagsV514 === "function") ? getStockEvalTagsV514(it.code, findRowByCodeV49(it.code) || {}, qt) : null;
      const _hitCashoutR = Boolean(_ev514R && Array.isArray(_ev514R.riskTags) && _ev514R.riskTags.includes("CASHOUT"));
      const isLowPriceJunkV5838 = !isSealed && it.px > 0 && it.px < 3.5;
      const isLoomDead = !isSealed && (isLowPriceJunkV5838 || it.amtWan < _minAmtFloorV585);
      const isLightChipShrink = !isSealed && !isLoomDead && it.amtWan >= _minAmtFloorV585 && it.px >= 3.5 && it.vr > 0 && it.vr < 1.2 && ov05 <= 8.0 && wallTag !== "HEAVY" && (wallEatSec == null || wallEatSec <= 90);
      const _bjNow5836 = new Date(Date.now() + 8 * 3600 * 1000);
      const _bjHr5836 = _bjNow5836.getUTCHours();
      const _bjHm5836 = `${String(_bjHr5836).padStart(2, "0")}:${String(_bjNow5836.getUTCMinutes()).padStart(2, "0")}`;
      const _isAfternoonV5836 = _bjHr5836 >= 13;
      // V58.39 废除6.8%/7.6%死百分比一刀切：改为「距涨停不足1.8%物理空间(>8.2%) 或 大幅远离分时均线悬空」
      const hasLimitRoomV5839 = !isSealed && it.chg <= 8.2;
      const isOverextendedV585 = !isSealed && (it.chg > 8.2 || vwapBias >= (_isAfternoonV5836 ? 4.2 : 3.5));
      const isDeltaDumpingV585 = (dOuterRatio != null && dOuterRatio < 45.0);
      const isSelfZt = it.chg >= 9.85;
      const isSelfSurge = it.speed >= 0.8 && it.chg >= 1.5;
      const otherSecZt = Math.max(0, Number(mbSecZt[it.ind] || 0) - (isSelfZt ? 1 : 0));
      const otherSecSurge = Math.max(0, Number(indSurgeCnt[it.ind] || 0) - (isSelfSurge ? 1 : 0));
      const indRes = (otherSecZt >= 1) || (otherSecSurge >= 1);
      const flowTag = (otherSecZt >= 2 || otherSecSurge >= 3) ? "MAIN" : (indRes ? "ROTATE" : "LONE");
      const leaderObj = it.ind ? indLeaderMap[it.ind] : null;
      const leaderTag = (leaderObj && indRes) ? (leaderObj.code === it.code ? "LEAD" : "FOLLOW") : "";
      const volTag = isSealed ? (it.vr > 0 && it.vr < 1.2 ? "LOCK" : "") : (it.vr >= 1.8 ? "BIG" : (isLightChipShrink ? "LIGHT_LOCK" : (it.vr > 0 && it.vr < 1.2 ? "LOW" : "")));
      const resonance = holdCodeSet.has(it.code) ? "HOLD" : (poolCodeSet.has(it.code) ? "POOL" : (starCodeSet.has(it.code) ? "STAR" : ""));
      const streak = Number(nextStreak[it.code] || 0);
      let track = "WATER_UP";
      if (lowPct <= -9.5 || kind === "unseal") track = "DT_REV";
      else if (lowPct <= -3.0 && it.reboundPct >= 2.5) track = "DEEP_V";
      else if (lowPct <= -1.0 && it.reboundPct >= 2.0) track = "SHALLOW_W";
      // V58.5 骗炮硬隔离（解除水下/跌停撬板“全天累计外盘<50%”致命误杀，改看10秒Δ外盘主动砸盘！）
      const fakeReasons = [];
      if (hasRedSwan) fakeReasons.push("公告硬雷");
      if (isPeBlockedV5839) fakeReasons.push(_peEval5839.reason);
      if (_hitCashoutR) fakeReasons.push("高位兑现(-1.55%红牌)");
      // V58.34/V58.38/V58.39 科学五维盘口力学引擎：
      // ① 资金占成交额无量纲验真 + 午后反转放宽
      // ② 新增「爆量建新底通道(天普股份通道)」：量比>=3(或10s脉冲>=3x)+额>=5000万+上方轻筹ov05<=8%+无铁墙+主动买盘>=62%+站均线 -> 豁免静态薄底垫、支持水下爆量启动！
      // ③ 修正版口径A：全年剔深亏(-20<=PE<0)，1/4/12月下旬剔中重亏(-50<=PE<0)，极微亏(PE<-50)保留并挂标
      const _amtBase5834 = Math.max(Number(it.amtWan || 0), 1000);
      const mainFlowPct = Number(((Number(it.mainNetWan || 0) / _amtBase5834) * 100).toFixed(2));
      const darkFlowPct = hasDark ? Number(((darkW / _amtBase5834) * 100).toFixed(2)) : 0;
      const isFundDivergeV5825 = !isSealed && (
        (mainFlowPct <= -3.0 && Number(it.mainNetWan || 0) <= -150) ||
        (hasDark && darkFlowPct <= -2.5 && darkW <= -120)
      );
      const hasPosFundV5825 = (
        (Number(it.mainNetWan || 0) > 0 && mainFlowPct >= 0.3) ||
        (hasDark && darkW > 0 && darkFlowPct >= 0.4) ||
        (Number(it.mainNetWan || 0) >= 150) ||
        (!isFundDivergeV5825 && it.aboveVwap && dOuterRatio != null && dOuterRatio >= 65.0 && mainFlowPct >= -2.0)
      );
      if (!_g60MissingR && g60 >= 60.0 && (it.tr > 18.0 || isFundDivergeV5825)) fakeReasons.push(`高位放量派发(60日${g60.toFixed(0)}%/换${it.tr.toFixed(0)}%)`);
      if (ov05 >= 24.0 && dRes < 3.5) fakeReasons.push(`贴身巨套ov05=${ov05.toFixed(0)}%`);
      if (isOverextendedV585) fakeReasons.push(it.chg > 8.2 ? `距涨停空间不足(${it.chg.toFixed(1)}%)` : `远离均线悬空(偏均+${vwapBias.toFixed(1)}%)`);
      // 良性洗盘与真骗炮分离：仍在均价线上方 + 明盘净流入>0 + 仍红盘 + 非主动砸盘 -> 良性换手洗盘，绝不误判骗炮！
      const isBenignWashV5825 = !isSealed && track !== "DT_REV" && it.pbFromHi > 1.2 && it.aboveVwap && Number(it.mainNetWan || 0) > 0 && it.chg > 0 && !isDeltaDumpingV585 && !isFundDivergeV5825;
      if (isFundDivergeV5825) fakeReasons.push(`资金背离(明盘${mainFlowPct.toFixed(1)}%/暗${darkFlowPct.toFixed(1)}%)`);
      if (track === "DT_REV") {
        if (it.chg < -5.0 && it.vr < 1.5 && (pulseMult == null || pulseMult < 2.0)) fakeReasons.push("弱撬板缩量");
        if (it.pbFromHi > 2.5) fakeReasons.push(`撬板回落${it.pbFromHi.toFixed(1)}%`);
        if (isDeltaDumpingV585) fakeReasons.push(`10s净砸盘(Δ外${dOuterRatio.toFixed(0)}%)`);
      } else {
        if (it.pbFromHi > 1.2 && !isBenignWashV5825) fakeReasons.push(`破线回落${it.pbFromHi.toFixed(1)}%`);
        if (isDeltaDumpingV585) fakeReasons.push(`10s净砸盘(Δ外${dOuterRatio.toFixed(0)}%)`);
        else if (track === "WATER_UP" && hasDark && outerR != null && outerR < 50.0 && dOuterRatio == null) fakeReasons.push(`外盘弱${outerR.toFixed(0)}%`);
      }
      if (hasDark && it.mainNetWan > 0 && darkW < -100 && darkFlowPct <= -1.2) fakeReasons.push("明拉暗出");
      // V58.36 墙体三态防抖 + 铁墙/薄纸墙分离
      const isStallAtWallV5823 = !isSealed && pulseMult != null && pulseMult >= 2.5 && dPxPct10s != null && dPxPct10s < 0.15 && dOuterRatio != null && dOuterRatio < 60.0;
      const isInWallZoneV5836 = !isSealed && res1Px > 0 && liveDistRes1 > -0.8 && liveDistRes1 < 2.0;
      const isPaperWallV5836 = !isSealed && isInWallZoneV5836 && ov05 < 8.0 && sup08 >= 15.0 && !isStallAtWallV5823 && wallTag !== "HEAVY" && (wallTag === "LIGHT" || (wallTag === "EAT" && wallEatSec != null && wallEatSec <= 25));
      const isWallBrokenV5823 = !isSealed && res1Px > 0 && it.px >= res1Px * 1.008 && wallTag !== "HEAVY" && (dOuterRatio == null || dOuterRatio >= 62.0) && it.pbFromHi <= 0.7 && it.tr <= 18.0 && !isStallAtWallV5823 && hasPosFundV5825;
      const isWallBlockedV5823 = !isSealed && !isWallBrokenV5823 && isInWallZoneV5836 && !isPaperWallV5836;
      const radarWallState = isWallBrokenV5823 ? "BROKEN" : (isWallBlockedV5823 ? "BLOCKED" : (isPaperWallV5836 ? "PAPER_NEAR" : "CLEAR"));
      // V58.39 爆量建新底通道（天普股份类：暴跌断崖后当日历史级爆量换手吃光筹码 + 上方极轻套牢 + 站均线 + 主动买盘强）
      const isBurstNewPadV5839 = !isSealed && !isLowPriceJunkV5838 && !hasRedSwan && !isPeBlockedV5839 && !_hitCashoutR
        && !isFundDivergeV5825 && !isDeltaDumpingV585 && wallTag !== "HEAVY" && !isWallBlockedV5823 && !isStallAtWallV5823
        && it.amtWan >= 5000 && ov05 <= 8.0
        && (it.vr >= 3.0 || (pulseMult != null && pulseMult >= 3.0))
        && (hasPosFundV5825 || (it.aboveVwap && (dOuterRatio == null || dOuterRatio >= 62.0)))
        && (it.aboveVwap || vwapBias >= -0.8)
        && it.pbFromHi <= 1.5 && it.tr <= 25.0;
      const _trCap5839 = isBurstNewPadV5839 ? 25.0 : 18.0;
      const radarPadTag = sup08 >= 25.0 ? "THICK" : ((sup08 >= 10.0 || isBurstNewPadV5839) ? "MID" : "THIN");
      const radarChipRatio = Number((sup08 / Math.max(ov05, 1.0)).toFixed(2));
      const isThinPadV5834 = !isSealed && sup08 < 10.0 && !isBurstNewPadV5839;
      const isHeavyOvV5834 = !isSealed && (ov05 > 20.0 || (ov05 > 15.0 && sup08 < ov05 * 1.15));
      const isHeavyWallV5834 = !isSealed && !isWallBrokenV5823 && (wallTag === "HEAVY" || isStallAtWallV5823 || isWallBlockedV5823);
      const rejectReasons5834 = [];
      if (isPeBlockedV5839) rejectReasons5834.push(_peEval5839.reason);
      if (isLowPriceJunkV5838) rejectReasons5834.push(`低价磨人股(${it.px.toFixed(2)}元<3.5)`);
      if (isThinPadV5834) rejectReasons5834.push(`薄底垫(${sup08.toFixed(0)}%<10%)`);
      if (isHeavyOvV5834) rejectReasons5834.push(`重套牢(ov${ov05.toFixed(0)}%/比${radarChipRatio.toFixed(1)})`);
      if (isHeavyWallV5834) rejectReasons5834.push(isStallAtWallV5823 ? "冰山放量滞涨" : (wallTag === "HEAVY" ? "五档死墙难破" : (liveDistRes1 <= 0 ? "初破未站稳+0.8%" : `贴铁墙禁追(+${liveDistRes1.toFixed(1)}%)`)));
      if (isFundDivergeV5825) rejectReasons5834.push(`资金背离(${mainFlowPct.toFixed(1)}%)`);
      const radarHardReject = !isSealed && (rejectReasons5834.length > 0 || fakeReasons.length > 0);
      if (isStallAtWallV5823) fakeReasons.push("放量滞涨·冰山墙");
      // V58.35/V58.36 自基准「横盘休眠 ↔ 放量破箱体复活」3~5分钟滑动窗
      if (!V49._pxWinMapV5835) V49._pxWinMapV5835 = {};
      const _winArr5835 = (V49._pxWinMapV5835[it.code] || []).filter((x) => (_nowTsV585 - x.ts) <= 300000);
      const _prevWinHi5835 = _winArr5835.length ? Math.max(..._winArr5835.map((x) => x.px)) : it.px;
      if (it.px > 0 && (!_winArr5835.length || (_nowTsV585 - _winArr5835[_winArr5835.length - 1].ts) >= 8000)) {
        _winArr5835.push({ ts: _nowTsV585, px: it.px });
      }
      V49._pxWinMapV5835[it.code] = _winArr5835.slice(-40);
      const _winSpanMs5835 = _winArr5835.length >= 2 ? (_winArr5835[_winArr5835.length - 1].ts - _winArr5835[0].ts) : 0;
      const _winHi5835 = _winArr5835.length ? Math.max(..._winArr5835.map((x) => x.px)) : it.px;
      const _winLo5835 = _winArr5835.length ? Math.min(..._winArr5835.map((x) => x.px)) : it.px;
      const _minStep5835 = Math.max(0.03, it.px * 0.005);
      const isBoxBrokenV5835 = !isSealed && _winSpanMs5835 >= 120000 && it.px > _prevWinHi5835 && (pulseMult != null && pulseMult >= 1.5) && (dOuterRatio == null || dOuterRatio >= 60.0);
      const isDormantLoomV5835 = !isSealed && !isBoxBrokenV5835 && _winSpanMs5835 >= 180000 && (_winHi5835 - _winLo5835) <= _minStep5835 && (pulseMult == null || pulseMult < 1.0) && (it.speed <= 0.12) && (dPxPct10s == null || dPxPct10s <= 0.05);
      const _hasLivePulse5835 = !isDormantLoomV5835;
      // V58.36 缩量锁仓轻拉真豁免
      const isLockChipLightPullV5836 = !isSealed && !isLoomDead && it.amtWan >= _minAmtFloorV585 && it.px >= 2.5
        && it.vr >= 0.5 && wallTag !== "HEAVY" && (wallEatSec == null || wallEatSec <= 90)
        && ((ov05 <= 10.0 && sup08 >= 15.0) || radarChipRatio >= 2.0)
        && hasPosFundV5825 && (it.speed >= 0.4 || (dOuterRatio != null && dOuterRatio >= 60.0) || it.chg >= 1.5);
      const _hasVolIgnite = !isDormantLoomV5835 && (isBurstNewPadV5839 || it.vr >= 1.35 || (pulseMult != null && pulseMult >= 2.0) || isLightChipShrink || isLockChipLightPullV5836 || isBoxBrokenV5835 || isWallBrokenV5823);
      const _p1VwapCap5836 = _isAfternoonV5836 ? 2.4 : 2.0;
      const _p2VwapCap5836 = _isAfternoonV5836 ? 3.8 : 2.8;
      // V58.39 废除水下-3%与水上4.5%/6.2%死百分比：低位/水下爆量走P1，水上持续推升(留>=1.8%板空间)走P2
      const rawP1Ignite = !isSealed && !isLoomDead && !isDormantLoomV5835 && !isOverextendedV585 && !isDeltaDumpingV585 && !isFundDivergeV5825 && !hasRedSwan && !isPeBlockedV5839 && !_hitCashoutR && !_g60MissingR
        && (hasPosFundV5825 || isBurstNewPadV5839)
        && !isThinPadV5834 && !isHeavyOvV5834 && !isHeavyWallV5834
        && (track !== "DT_REV" || isBurstNewPadV5839) && it.tr <= _trCap5839 && wallTag !== "HEAVY"
        && it.chg >= (isBurstNewPadV5839 ? -9.2 : -5.0) && it.chg < 5.0
        && vwapBias >= -1.0 && vwapBias <= _p1VwapCap5836
        && it.pbFromHi <= (isBurstNewPadV5839 ? 1.2 : 0.75) && _hasVolIgnite
        && (!_isChopMidV585 || it.vr >= 1.5 || isLockChipLightPullV5836 || isBurstNewPadV5839 || (pulseMult != null && pulseMult >= 2.2));
      const rawP2Accel = !isSealed && hasLimitRoomV5839 && !isLoomDead && !isDormantLoomV5835 && !isOverextendedV585 && !isDeltaDumpingV585 && !isFundDivergeV5825 && hasPosFundV5825 && !hasRedSwan && !isPeBlockedV5839 && !_hitCashoutR && !_g60MissingR
        && !isThinPadV5834 && !isHeavyOvV5834 && !isHeavyWallV5834
        && (track !== "DT_REV" || isBurstNewPadV5839) && it.tr <= _trCap5839 && wallTag !== "HEAVY"
        && it.chg >= 5.0 && it.chg <= 8.2
        && vwapBias >= -0.2 && vwapBias <= _p2VwapCap5836
        && it.pbFromHi <= 0.85 && (_hasVolIgnite || isWallBrokenV5823);
      // V58.36/V58.39 打通「连续2帧防钓鱼确认」与「今日多次确认轨迹(>=2次)」
      if (!V49._igniteConfirmMapV5825) V49._igniteConfirmMapV5825 = {};
      const _needFrames5825 = (_bjHm5836 >= "09:30" && _bjHm5836 < "09:33") ? 3 : 2;
      const _dynHitCnt5839 = (typeof getTodayDynHitCountV5839 === "function") ? getTodayDynHitCountV5839(it.code) : ((typeof hasTodayDynConfirmedV5836 === "function" && hasTodayDynConfirmedV5836(it.code)) ? 2 : 0);
      const _dynConfirmed5836 = _dynHitCnt5839 >= 2;
      let radarConfirmCnt = 0;
      let radarConfirmPending = false;
      if (rawP1Ignite || rawP2Accel) {
        const _prevC = V49._igniteConfirmMapV5825[it.code];
        const _pushedUp5835 = _prevC ? (it.px > _prevC.firstPx || isBoxBrokenV5835 || isWallBrokenV5823 || _dynConfirmed5836) : _dynConfirmed5836;
        if (_dynConfirmed5836) {
          radarConfirmCnt = Math.max(_needFrames5825, Number((_prevC && _prevC.cnt) || 0));
          V49._igniteConfirmMapV5825[it.code] = { cnt: radarConfirmCnt, firstPx: (_prevC && _prevC.firstPx) || it.px, lastTs: _nowTsV585 };
        } else if (_prevC && (_nowTsV585 - _prevC.lastTs) <= 65000 && _pushedUp5835 && (dOuterRatio == null || dOuterRatio >= 60.0)) {
          const _dtSinceLast = _nowTsV585 - _prevC.lastTs;
          const _nextCnt = _dtSinceLast >= 7000 ? (_prevC.cnt + 1) : _prevC.cnt;
          V49._igniteConfirmMapV5825[it.code] = { cnt: _nextCnt, firstPx: _prevC.firstPx, lastTs: _nowTsV585 };
          radarConfirmCnt = _nextCnt;
        } else if (!_prevC || (_nowTsV585 - _prevC.lastTs) > 65000 || it.px < _prevC.firstPx * 0.997) {
          V49._igniteConfirmMapV5825[it.code] = { cnt: 1, firstPx: it.px, lastTs: _nowTsV585 };
          radarConfirmCnt = 1;
        } else {
          // 价格原地趴着未推升：维持在第1帧等待，不升级为确认！
          radarConfirmCnt = 1;
        }
        radarConfirmPending = radarConfirmCnt < _needFrames5825;
      } else {
        delete V49._igniteConfirmMapV5825[it.code];
      }
      const isP1Ignite = rawP1Ignite && !radarConfirmPending;
      const isP2Accel = rawP2Accel && !radarConfirmPending;
      const isMonsterUnsealWatch = !isSealed && track === "DT_REV" && !hasRedSwan && !isPeBlockedV5839 && !isDeltaDumpingV585 && (!isThinPadV5834 || isBurstNewPadV5839)
        && it.amtWan >= 4000 && it.offLimitPct >= 0.5 && it.offLimitPct <= 3.5 && wallTag !== "HEAVY" && it.pbFromHi <= 2.5;
      const isSTierBurst = isP1Ignite;
      // V58.36/V58.39 软硬分层：missing 只装真正硬门槛；softNotes 装节奏提醒（不撤绿灯！）
      const missing = [];
      const softNotes = [];
      if (!isSealed) {
        if (isPeBlockedV5839) missing.push(_peEval5839.reason);
        if (radarConfirmPending) missing.push(`防钓鱼确认中(${radarConfirmCnt}/${_needFrames5825}帧·等实质推升)`);
        if (isDormantLoomV5835) missing.push(`横盘休眠·托而不攻(待放量破${_winHi5835.toFixed(2)})`);
        if (isThinPadV5834) missing.push(`薄底垫排除(sup08=${sup08.toFixed(0)}%<10%)`);
        if (isHeavyOvV5834) missing.push(`上方重套排除(ov05=${ov05.toFixed(0)}%/筹码比${radarChipRatio.toFixed(1)})`);
        if (!hasPosFundV5825 && !isFundDivergeV5825 && !isBurstNewPadV5839) missing.push("明暗盘尚未转净流入");
        if (isWallBlockedV5823) missing.push(liveDistRes1 <= 0 ? `初破压力未站稳+0.8%(距压${liveDistRes1.toFixed(1)}%)` : `顶铁墙无空间(距压+${liveDistRes1.toFixed(1)}%<2.0%·待破墙)`);
        if (isStallAtWallV5823) missing.push("冰山墙放量滞涨");
        if (_g60MissingR) missing.push("次新缺60日锚(MNAR高危)");
        if (isLoomDead) missing.push(it.amtWan < _minAmtFloorV585 ? `成交低于时段门槛(${Math.round(it.amtWan)}万<${_minAmtFloorV585}万)` : `低价织布机(${it.px.toFixed(2)}元/换${it.tr.toFixed(1)}%)`);
        if (wallTag === "HEAVY") missing.push(`卖墙难破(${askBidRatio5.toFixed(1)}x/${fmtWallTimeV576(wallEatSec) || "厚"})`);
        if (it.tr > _trCap5839) missing.push(`爆量易炸(换手${it.tr.toFixed(1)}%>${_trCap5839}%)`);
        if (isOverextendedV585) missing.push(it.chg > 8.2 ? `距涨停空间不足(${it.chg.toFixed(1)}%)` : `远离均线悬空(偏均+${vwapBias.toFixed(1)}%)`);
        if (!isP1Ignite && !isP2Accel && !isMonsterUnsealWatch) {
          if (track === "DT_REV") {
            if (it.offLimitPct > 3.5) missing.push(`已拉离跌停+${it.offLimitPct.toFixed(1)}%(实证大面50%)`);
            else if (it.amtWan < 4000) missing.push(`撬板额不足(${Math.round(it.amtWan)}万<4000万)`);
            else missing.push("待卖墙松动/主动买确认");
          } else {
            if (vwapBias > _p1VwapCap5836 && it.chg <= 3.2) missing.push(`偏离均线+${vwapBias.toFixed(1)}%>${_p1VwapCap5836}%`);
            if (vwapBias > _p2VwapCap5836) missing.push(`偏离均线+${vwapBias.toFixed(1)}%>${_p2VwapCap5836}%`);
            if (!_hasVolIgnite && !isDormantLoomV5835) missing.push(`量能不足(量比${it.vr.toFixed(1)}·非锁仓轻拉)`);
          }
        }
        // 软提示（保留绿灯，温柔提醒买点节奏）
        if (isPaperWallV5836) softNotes.push(`薄压逼近(${liveDistRes1 >= 0 ? "+" : ""}${liveDistRes1.toFixed(1)}%·轻筹易破)`);
        if (_isAfternoonV5836 && vwapBias > 2.6 && vwapBias <= _p2VwapCap5836) softNotes.push(`午后略偏均线+${vwapBias.toFixed(1)}%(宜分批/等小回踩)`);
        if (isLockChipLightPullV5836 && it.vr < 1.35) softNotes.push(`缩量锁仓轻拉(量比${it.vr.toFixed(1)}·已豁免)`);
        if (flowTag === "LONE" && (isP1Ignite || isP2Accel)) softNotes.push("独立强攻(无板块助攻·勿满仓)");
      }
      // V58.34/V58.35 100分期望收益分（去 g60 一刀切 + 强化多空筹码博弈比 + 吃墙效率 + 破横盘箱体加分）
      let evScore = 30;
      if (isP1Ignite) evScore += 32;
      else if (isP2Accel) evScore += 24;
      else if (isMonsterUnsealWatch) evScore += 18;
      if (vwapBias >= -1.0 && vwapBias <= 1.0) evScore += 10;
      else if (vwapBias >= 3.5) evScore -= 16;
      else if (vwapBias >= 2.0) evScore -= 6;
      if (radarChipRatio >= 2.5) evScore += 9;
      else if (radarChipRatio >= 1.5) evScore += 5;
      else if (radarChipRatio < 0.8) evScore -= 8;
      if (ov05 <= 8.0) evScore += 6;
      else if (ov05 >= 18.0) evScore -= 10;
      if (dRes >= 12.0) evScore += 6;
      if (flowTag === "MAIN") evScore += 10;
      else if (flowTag === "ROTATE") evScore += 5;
      if (leaderTag === "LEAD" && !isSealed) evScore += 4;
      if (it.pbFromHi <= 0.4) evScore += 4;
      if (wallTag === "LIGHT" || wallTag === "EAT") evScore += 6;
      else if (wallTag === "HEAVY") evScore -= 16;
      if (dOuterRatio != null && dOuterRatio >= 65.0) evScore += 6;
      if (pulseMult != null && pulseMult >= 2.5) evScore += 5;
      if (isBoxBrokenV5835) evScore += 8;
      if (isDormantLoomV5835) evScore -= 20;
      if (isLoomDead) evScore -= 12;
      if (resonance) evScore += 5;
      if (!isSealed && it.tr > 0 && it.tr <= 8.0) evScore += 6;
      else if (!isSealed && it.tr > 18.0) evScore -= 12;
      if (isWallBrokenV5823) evScore += 10;
      else if (isWallBlockedV5823) evScore -= 18;
      if (sup08 >= 25.0) evScore += 6;
      else if (sup08 < 10.0) evScore -= 14;
      evScore = Math.max(0, Math.min(100, Math.round(evScore)));
      const tier = isSealed ? "SEALED" : (fakeReasons.length > 0 ? "FAKE" : ((isP1Ignite || isP2Accel) ? "TRUE" : "WATCH"));
      // V58.35 防评分倒挂：真起爆(80~98) / 横盘休眠封顶<=45 / 撞墙、薄底垫、重套牢封顶<=39 / 骗炮与资金背离封顶<=25
      if (tier === "FAKE" || isFundDivergeV5825) {
        evScore = Math.min(evScore, 25);
      } else if (isHeavyWallV5834 || isThinPadV5834 || isHeavyOvV5834) {
        evScore = Math.min(evScore, 39);
      } else if (isDormantLoomV5835) {
        evScore = Math.min(evScore, 45);
      } else if (tier === "TRUE") {
        evScore = Math.max(80, Math.min(98, evScore + 12));
      } else if (tier === "SEALED") {
        evScore = 95;
      }
      // V58.28 封板前提前提醒持久留痕（记录当日首次触发 TRUE 的时间与涨幅，收盘后变灰也可复盘验收！）
      if (tier === "TRUE" && !isSealed) {
        try {
          const _tdKey = "v5823_pre_seal_" + new Date().toISOString().slice(0, 10);
          if (!V49._preSealMapV5823) {
            V49._preSealMapV5823 = JSON.parse(localStorage.getItem(_tdKey) || "{}") || {};
          }
          if (!V49._preSealMapV5823[it.code]) {
            const _dNow = new Date();
            const _hmStr = `${String(_dNow.getHours()).padStart(2, "0")}:${String(_dNow.getMinutes()).padStart(2, "0")}`;
            V49._preSealMapV5823[it.code] = { hm: _hmStr, chg: Number(it.chg || 0), wallBroken: isWallBrokenV5823 };
            localStorage.setItem(_tdKey, JSON.stringify(V49._preSealMapV5823));
          }
        } catch (_) {}
      }
      const _ask2P = Number(qt.ask2Px || 0);
      const _rawSweepPx = (_ask2P > 0 && _ask2P >= it.px) ? _ask2P : (it.px * (isP1Ignite ? 1.004 : 1.006));
      const _maxCapPx = it.prevClose > 0 ? (it.chg < 0 ? it.prevClose * 0.998 : it.prevClose * 1.068) : _rawSweepPx;
      const limPx = Number(Math.min(_rawSweepPx, _maxCapPx).toFixed(2));
      // V58.5 黄金优先级金字塔(P0~P3 全响铃)：P0池内王炸 > P1全市场马前炮刚点火 > P2强主升加速 > P3妖王撬板哨
      let radarPrio = 5;
      if (resonance && (isP1Ignite || isP2Accel || isMonsterUnsealWatch)) {
        radarPrio = 0; // P0 池内/持仓/自选双重王炸点火
      } else if (isP1Ignite) {
        radarPrio = 1; // P1 全市场马前炮·刚点火
      } else if (isP2Accel) {
        radarPrio = 2; // P2 全市场强主升·加速冲板
      } else if (isMonsterUnsealWatch) {
        radarPrio = 3; // P3 全市场妖王撬板哨(0.5~3.5%·>=4000万)
      } else if (tier === "SEALED") {
        radarPrio = 6;
      } else if (tier === "FAKE") {
        radarPrio = 7;
      }
      let surgePower = evScore * 0.4;
      if (dOuterRatio != null && dOuterRatio >= 65) surgePower += Math.min(14, (dOuterRatio - 50) * 0.35);
      if (pulseMult != null && pulseMult >= 2.0) surgePower += Math.min(12, pulseMult * 2.2);
      if (wallTag === "EAT" || (wallEatSec != null && wallEatSec < 45)) surgePower += 14;
      else if (wallTag === "LIGHT") surgePower += 8;
      else if (wallTag === "HEAVY") surgePower -= 15;
      if (mainFlowPct >= 3.0 && (!hasDark || darkW >= 0)) surgePower += 10;
      else if (mainFlowPct >= 1.2 && (!hasDark || darkW >= 0)) surgePower += 5;
      if (it.speed >= 1.5) surgePower += 8;
      if (flowTag === "MAIN" && leaderTag === "LEAD") surgePower += 8;
      else if (flowTag === "MAIN") surgePower += 4;
      const isSeedFundFirst5837 = Boolean(it.seedTag === "em_fund" || it.seedFundFirst);
      if (isSeedFundFirst5837 && it.chg <= 3.2 && hasPosFundV5825) surgePower += 7;
      surgePower = Math.round(surgePower * 10) / 10;
      // V58.37 动态池四态精准入场引擎 + 分时均线回踩企稳自动侦测（彻底解开“等123确认就涨太高”死结！）
      if (!V49._vwapDipTrackV5837) V49._vwapDipTrackV5837 = {};
      const _dipTargetPx5837 = it.vwap > 0 ? Number((it.vwap * 1.005).toFixed(2)) : Number((it.px * 0.99).toFixed(2));
      const _prevDip5837 = V49._vwapDipTrackV5837[it.code];
      const _isStrongForDip5837 = !isSealed && !radarHardReject && !isDormantLoomV5835 && (tier === "TRUE" || _dynConfirmed5836 || (evScore >= 68 && hasPosFundV5825));
      if (_isStrongForDip5837 && (vwapBias >= 1.5 || it.chg >= 3.5)) {
        V49._vwapDipTrackV5837[it.code] = {
          sawExtend: true,
          peakChg: Math.max(Number((_prevDip5837 && _prevDip5837.peakChg) || 0), it.chg),
          minBiasAfter: _prevDip5837 ? Math.min(Number(_prevDip5837.minBiasAfter ?? vwapBias), vwapBias) : vwapBias,
          minPxAfter: _prevDip5837 ? Math.min(Number(_prevDip5837.minPxAfter || it.px), it.px) : it.px,
          ts: _nowTsV585
        };
      } else if (_prevDip5837 && _prevDip5837.sawExtend && (_nowTsV585 - _prevDip5837.ts) <= 3600000) {
        _prevDip5837.minBiasAfter = Math.min(Number(_prevDip5837.minBiasAfter ?? vwapBias), vwapBias);
        _prevDip5837.minPxAfter = Math.min(Number(_prevDip5837.minPxAfter || it.px), it.px);
        _prevDip5837.ts = _nowTsV585;
      }
      const _curDip5837 = V49._vwapDipTrackV5837[it.code];
      const _turnedUp5837 = (dPxPct10s != null && dPxPct10s > 0) || (dOuterRatio != null && dOuterRatio >= 60.0) || (_curDip5837 && it.px > _curDip5837.minPxAfter);
      const isVwapDipBuyReadyV5837 = Boolean(
        _curDip5837 && _curDip5837.sawExtend && !isSealed && hasLimitRoomV5839 && !radarHardReject && !isDormantLoomV5835 && !isWallBlockedV5823
        && !isDeltaDumpingV585 && hasPosFundV5825
        && vwapBias >= -0.3 && vwapBias <= 1.25 && it.chg >= -2.0 && it.chg <= 8.2
        && _turnedUp5837
      );
      // V58.39 五维盘口力学入场决策（彻底告别死百分比一刀切）：
      // ① BURST_IGNITE：爆量建新底/反核启动（水下水上通吃，专抓天普股份类爆量真换手）
      // ② DIP_READY：强股回踩分时均线企稳再拐头
      // ③ LOW_IGNITE：低位(<5%)真起爆贴均线
      // ④ CONT_PUSH：水上>=5%但距板有空间(<=8.2%) + 贴均线(<=2.4%) + 必须拿出持续推升硬证明(多次确认>=2次或破墙/破箱体)，严禁一次性脉冲追高！
      // ⑤ BREAKOUT_RIGHT：放量破墙站稳+0.8%
      const _vwapHardCap5839 = _isAfternoonV5836 ? 3.8 : 3.2;
      let radarEntryPlan = "WATCH";
      if (isSealed || tier === "FAKE" || radarHardReject || isDormantLoomV5835 || isWallBlockedV5823 || isPeBlockedV5839 || hasRedSwan) {
        radarEntryPlan = "BLOCKED";
      } else if (!hasLimitRoomV5839 || vwapBias > _vwapHardCap5839) {
        radarEntryPlan = "OVERHIGH_SKIP";
      } else if (isBurstNewPadV5839 && !radarConfirmPending && vwapBias <= 2.8 && it.pbFromHi <= 1.2 && (it.chg < 5.0 || _dynHitCnt5839 >= 2 || isWallBrokenV5823)) {
        radarEntryPlan = "BURST_IGNITE";
      } else if (isVwapDipBuyReadyV5837) {
        radarEntryPlan = "DIP_READY";
      } else if (tier === "TRUE" && it.chg < 5.0 && vwapBias <= 2.0) {
        radarEntryPlan = "LOW_IGNITE";
      } else if (it.chg >= 5.0 && hasLimitRoomV5839 && vwapBias <= 2.4 && it.pbFromHi <= 0.85 && hasPosFundV5825 && (_dynHitCnt5839 >= 2 || isWallBrokenV5823 || (isBoxBrokenV5835 && tier === "TRUE"))) {
        radarEntryPlan = "CONT_PUSH";
      } else if (isWallBrokenV5823 && !radarConfirmPending && tier === "TRUE" && hasLimitRoomV5839 && vwapBias <= 2.8 && it.chg >= 0.8 && (it.low < res1Px * 1.008 || isBoxBrokenV5835)) {
        radarEntryPlan = "BREAKOUT_RIGHT";
      } else if ((tier === "TRUE" || _dynConfirmed5836 || (evScore >= 68 && hasPosFundV5825)) && hasLimitRoomV5839 && (vwapBias > 2.0 || (it.chg >= 5.0 && _dynHitCnt5839 < 2))) {
        radarEntryPlan = "WAIT_DIP";
      }
      if (isBurstNewPadV5839) softNotes.unshift(`爆量建新底(量比${it.vr.toFixed(1)}·轻筹${ov05.toFixed(0)}%)`);
      if (isMicroLossV5839 && peTtmVal5839 != null) softNotes.push(`⚠️极微亏(PE=${peTtmVal5839.toFixed(0)}·亏损<2%市值)`);
      return Object.assign({}, it, { radarTier: tier, radarTrack: track, radarEvScore: evScore, radarPrio, radarSurgePower: surgePower, radarIsSTier: isSTierBurst, radarMonsterWatch: isMonsterUnsealWatch, radarWallTag: wallTag, radarAskBidR: askBidRatio5, radarWallEatSec: wallEatSec, radarFakeReasons: fakeReasons, radarMissing: missing, radarSoftNotes: softNotes, radarPaperWall: isPaperWallV5836, radarLockChipExempt: isLockChipLightPullV5836, radarSeedFundFirst: isSeedFundFirst5837, radarEntryPlan, radarDipTargetPx: _dipTargetPx5837, radarDipBuyReady: isVwapDipBuyReadyV5837, radarStreak: streak, radarLimitPx: limPx, radarG60: g60, radarOv05: ov05, radarSup08: sup08, radarPadTag, radarChipRatio, radarMainFlowPct: mainFlowPct, radarDarkFlowPct: darkFlowPct, radarHardReject, radarRejectReason: rejectReasons5834.join(" · "), radarThinPad: isThinPadV5834, radarHeavyOv: isHeavyOvV5834, radarHeavyWall: isHeavyWallV5834, radarDormant: isDormantLoomV5835, radarDormantHi: _winHi5835, radarBoxBroken: isBoxBrokenV5835, radarLivePulseOk: _hasLivePulse5835, radarRes1Px: res1Px, radarLiveDistRes1: liveDistRes1, radarWallState, radarStallWall: isStallAtWallV5823, radarConfirmCnt, radarConfirmNeed: _needFrames5825, radarConfirmPending, radarBenignWash: isBenignWashV5825, radarFundDiverge: isFundDivergeV5825, radarHasPosFund: hasPosFundV5825, radarDb: dBreak, radarDRes: liveDistRes1, radarSecZt: otherSecZt, radarSecSurge: otherSecSurge, radarFlowTag: flowTag, radarLeaderTag: leaderTag, radarVolTag: volTag, radarResonance: resonance, radarDOuterR: dOuterRatio, radarPulseMult: pulseMult, radarVwapBias: Number(vwapBias.toFixed(2)), radarPeTtm: peTtmVal5839, radarPeBlocked: isPeBlockedV5839, radarMicroLoss: isMicroLossV5839, radarRedSwan: hasRedSwan, radarBurstNewPad: isBurstNewPadV5839, radarDynHitCnt: _dynHitCnt5839 });
    };
    const _radarTierSort = (a, b) => {
      const pa = Number(a.radarPrio ?? 5), pb = Number(b.radarPrio ?? 5);
      if (pa !== pb) return pa - pb;
      if ((b.radarSurgePower || 0) !== (a.radarSurgePower || 0)) return (b.radarSurgePower || 0) - (a.radarSurgePower || 0);
      if ((b.radarEvScore || 0) !== (a.radarEvScore || 0)) return (b.radarEvScore || 0) - (a.radarEvScore || 0);
      return (b.speed - a.speed) || (b.chg - a.chg);
    };
    const _keepCleanPe5839 = (x) => Boolean(x && !x.radarPeBlocked && !x.radarRedSwan);
    const surgeTop = surgeRaw.map((it) => enrichRadarVerdict(it, "surge")).filter(_keepCleanPe5839);
    surgeTop.sort(_radarTierSort);
    const pullTop = pullRaw.map((it) => enrichRadarVerdict(it, "pull")).filter(_keepCleanPe5839);
    pullTop.sort(_radarTierSort);
    const unsealTop = unsealRaw.map((it) => enrichRadarVerdict(it, "unseal")).filter(_keepCleanPe5839);
    unsealTop.sort(_radarTierSort);
    V49.liveSurgeListV569 = surgeTop.slice(0, 24);
    V49.livePullbackListV570 = pullTop.slice(0, 24);
    V49.liveUnsealListV570 = unsealTop.slice(0, 24);
    V49.liveSurgeHmsV569 = getBjNow().hms;
    // V57.9/V58.39 跨三池聚合「唯一力学可买决策区 + 强股低吸狙击区」：
    // ① 唯一绿灯可买区（BURST_IGNITE / LOW_IGNITE / DIP_READY / CONT_PUSH / BREAKOUT_RIGHT），双层共振(多次确认>=2次)置顶！
    // ② 强股低吸狙击区（WAIT_DIP，远离均线或>=5%尚未多次确认的强股，等回踩均线自动升级进绿灯）
    const _isGreenPlan5839 = (p) => (p === "BURST_IGNITE" || p === "LOW_IGNITE" || p === "DIP_READY" || p === "CONT_PUSH" || p === "BREAKOUT_RIGHT");
    const _actionMapV579 = new Map();
    const _dipMapV5837 = new Map();
    [...surgeTop, ...pullTop, ...unsealTop].forEach((x) => {
      if (_isGreenPlan5839(x.radarEntryPlan)) {
        const prev = _actionMapV579.get(x.code);
        if (!prev || _radarTierSort(x, prev) < 0) _actionMapV579.set(x.code, x);
      } else if (x.radarEntryPlan === "WAIT_DIP") {
        const prev = _dipMapV5837.get(x.code);
        if (!prev || _radarTierSort(x, prev) < 0) _dipMapV5837.set(x.code, x);
      }
    });
    const _actionSort5839 = (a, b) => {
      const ra = Number(a.radarDynHitCnt || 0) >= 2 ? 0 : 1;
      const rb = Number(b.radarDynHitCnt || 0) >= 2 ? 0 : 1;
      if (ra !== rb) return ra - rb;
      if (Number(b.radarDynHitCnt || 0) !== Number(a.radarDynHitCnt || 0)) return Number(b.radarDynHitCnt || 0) - Number(a.radarDynHitCnt || 0);
      return _radarTierSort(a, b);
    };
    const actionTopV579 = Array.from(_actionMapV579.values()).sort(_actionSort5839).slice(0, 8);
    const dipSniperTopV5837 = Array.from(_dipMapV5837.values()).sort((a, b) => (a.radarVwapBias - b.radarVwapBias) || _radarTierSort(a, b)).slice(0, 6);
    V49.radarActionTopListV579 = actionTopV579;
    V49.radarDipSniperTopListV5837 = dipSniperTopV5837;
    // V58.39 精准响铃：仅对过关五大力学绿灯或妖王撬板的标的响铃，绝不对一次性脉冲追高盲喊！
    const trueAlerts = actionTopV579.filter((x) => _isGreenPlan5839(x.radarEntryPlan) || x.radarMonsterWatch);
    V49.radarTrueAlertListV572 = trueAlerts;
    if (trueAlerts.length > 0 && typeof triggerRadarTrueStrongAlertV572 === "function") {
      triggerRadarTrueStrongAlertV572(trueAlerts);
    }
    // V57.7 观察级·妖王撬板哨（仅轻提示观察那1.4%地天板苗子，绝不混入🟢真起爆）
    const monsterAlerts = unsealTop.filter((x) => x.radarMonsterWatch);
    if (monsterAlerts.length > 0 && !V49.radarStrongAlertMutedV572) {
      if (!V49._monsterWatchCdV577) V49._monsterWatchCdV577 = {};
      const nowMw = Date.now();
      const freshMw = monsterAlerts.filter((x) => !V49._monsterWatchCdV577[x.code] || (nowMw - V49._monsterWatchCdV577[x.code] >= 120000));
      if (freshMw.length > 0) {
        freshMw.forEach((x) => { V49._monsterWatchCdV577[x.code] = nowMw; });
        if (typeof playSynthChimeV49 === "function") playSynthChimeV49("whistle");
        if (typeof showToast === "function") showToast(`🟣妖王撬板哨(仅观察·勿盲买)：${freshMw.slice(0, 2).map((x) => `${x.name}(${x.chg >= 0 ? "+" : ""}${x.chg.toFixed(1)}%)`).join(" / ")}`, "info", 4200);
      }
    }
    if (typeof updateLiveSurgeRadarBadgeV570 === "function") updateLiveSurgeRadarBadgeV570();
    if (typeof renderLiveSurgeStripV569 === "function") renderLiveSurgeStripV569();
    if (V49.activePage === "radar" && typeof renderLiveSurgeRadarPageV570 === "function") renderLiveSurgeRadarPageV570(true);

    const multiSeeds = await fetchHunterCandidateSeedsV49(48);
    const mergedMap = new Map();
    cands.forEach((x) => { if (!mergedMap.has(x.code)) mergedMap.set(x.code, x); });
    multiSeeds.forEach((x) => { if (!mergedMap.has(x.code)) mergedMap.set(x.code, x); });
    _hunterCandidateQueue = Array.from(mergedMap.values()).slice(0, 48);
  } catch (_) {
  } finally {
    clearTimeout(_hpWdV5124);
    _hunterPulseBusy = false;
  }
}
