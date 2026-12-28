
  // 3) V56.0 前端兜底自动合并：将 history_verify.json 最新交易日的待验备战票无缝合入主页池 + 加载 Gemini 实时资讯排雷！
  await mergeLatestHistoryVerifyIntoHomePoolsV556(false);
  if (typeof loadGeminiNewsIntelJsonV56 === "function") await loadGeminiNewsIntelJsonV56(false);
  if (typeof hydrateForwardLedgerPublicV565 === "function") await hydrateForwardLedgerPublicV565(false);
}

async function mergeLatestHistoryVerifyIntoHomePoolsV556(forceReload = false) {
  try {
    let hv = HV_STATE_V534 && HV_STATE_V534.data;
    if (!hv || forceReload) {
      const hResp = await fetchWithTimeoutV5124(`./history_verify.json?_=${Date.now()}`, { cache: "no-store" }, 5500);
      if (hResp && hResp.ok) {
        hv = await hResp.json();
        if (HV_STATE_V534) HV_STATE_V534.data = hv;
      }
    }
    const recs = hv && Array.isArray(hv.records) ? hv.records : [];
    if (!recs.length) return;
    let latDt = "";
    recs.forEach((r) => {
      const sd = String((r && r.signal_date) || "");
      if (sd > latDt) latDt = sd;
    });
    if (!latDt) return;
    const latRecs = recs.filter((r) => String((r && r.signal_date) || "") === latDt);
    if (!latRecs.length) return;
    V49.antiNukeLongLegMap = V49.antiNukeLongLegMap || {};
    V49.kwResonanceMap = V49.kwResonanceMap || {};
    V49.auctionDualMap = V49.auctionDualMap || {};
    V49.xushiTailMap = V49.xushiTailMap || {};
    const toPoolItem = (r, sk) => {
      const c = normalizeCode6(r.code);
      const px = Number(r.signal_close || 0);
      const bb = String(r.buy_band || "-5.0%~-1.5%");
      const pts = bb.split("~").map((x) => parseFloat(String(x).replace("%", "")));
      const blo = Number.isFinite(pts[0]) ? pts[0] : -5.0;
      const bhi = Number.isFinite(pts[1]) ? pts[1] : -1.5;
      const trS = String(r.track || "");
      const tk = trS.includes("双响") ? "DW_BOTH" : (trS.includes("大长腿") ? "LL_LONG_LEG" : (sk === "ANTI_NUKE_LONGLEG" ? "AN_ANTI_NUKE" : "UNDER_CHAMP"));
      return {
        code: c, name: String(r.name || c), ind: String(r.ind || "A股"),
        price: px, prev_close: px, chg: 0,
        float_mv: Number(r.float_mv || 0), ov05: Number(r.ov05 || 0), d_break: Number(r.d_break || 0),
        dist_res1_pct: 5.0, gain60: Number(r.g60 || 0), sector_zt_cnt: Number(r.sector_zt_cnt || 0),
        track_key: tk, track_label: trS || sk, tracks: [tk],
        buy_lo_pct: blo, buy_hi_pct: bhi,
        buy_lo_px: px > 0 ? Number((px * (1 + blo / 100)).toFixed(2)) : 0,
        buy_hi_px: px > 0 ? Number((px * (1 + bhi / 100)).toFixed(2)) : 0,
        buy_band: bb, exit_code: sk === "KW_RESONANCE" ? "SW2" : "SW3",
        stop_px: px > 0 ? Number((px * 0.935).toFixed(2)) : 0,
        half_px: px > 0 ? Number((px * 1.04).toFixed(2)) : 0,
        full_px: px > 0 ? Number((px * 1.07).toFixed(2)) : 0,
        sell_rule: "V56.3留半不封顶 · +4%卖半抬+0.3%保本 / 反核&水下回撤6.5%移动止盈",
        badges: [String(r.pos_tier || "🟡常规轻仓25%"), `📅${String(latDt || "").slice(5)}选·待15:05换批`, "⏳待次日09:25验真(红盘≥65%极阴转极阳自动解冻)"],
        is_gray: Boolean(r.is_defense), gray_reason: String(r.defense_reason || ""),
        signal_date: latDt, side: sk === "AUCTION_DUAL" ? "under" : undefined,
        upper_sh: r.upper_sh, had_crash10: Boolean(r.had_crash10),
        small_vs_big: r.small_vs_big, sh_above_ma5: r.sh_above_ma5
      };
    };
    latRecs.forEach((r) => {
      const c = normalizeCode6(r && r.code);
      if (!c) return;
      if (r.strategy === "ANTI_NUKE_LONGLEG" && !V49.antiNukeLongLegMap[c]) {
        const it = toPoolItem(r, "ANTI_NUKE_LONGLEG");
        V49.antiNukeLongLegMap[c] = it;
        if (STATE) {
          STATE.anti_nuke_longleg_pool = Array.isArray(STATE.anti_nuke_longleg_pool) ? STATE.anti_nuke_longleg_pool : [];
          if (!STATE.anti_nuke_longleg_pool.some((x) => normalizeCode6(x && x.code) === c)) STATE.anti_nuke_longleg_pool.push(it);
        }
      } else if (r.strategy === "KW_RESONANCE" && !V49.kwResonanceMap[c]) {
        const it = toPoolItem(r, "KW_RESONANCE");
        V49.kwResonanceMap[c] = it;
        if (STATE) {
          STATE.kw_resonance_pool = Array.isArray(STATE.kw_resonance_pool) ? STATE.kw_resonance_pool : [];
          if (!STATE.kw_resonance_pool.some((x) => normalizeCode6(x && x.code) === c)) STATE.kw_resonance_pool.push(it);
        }
      } else if (r.strategy === "XUSHI_TAIL" && !V49.xushiTailMap[c] && latDt === (typeof getBjNow === "function" ? getBjNow().ymd : "")) {
        const px = Number(r.signal_close || 0);
        const lpx = Number(r.buy_low_px || (px > 0 ? Number((px * 0.97).toFixed(2)) : 0));
        const trS = String(r.track || "🌊14:50尾盘蓄势");
        const tk = trS.includes("M1") ? "M1_CLUSTER" : (trS.includes("M2") ? "M2_DIP_MF" : "M3_DEFENSE");
        const it = {
          code: c, name: String(r.name || c), ind: String(r.ind || "A股"),
          price: px, prev_close: px, chg: Number(r.xs_ret || 0), low_px: lpx,
          float_mv: Number(r.float_mv || 0), ov05: Number(r.ov05 || 0), d_break: Number(r.d_break || 0),
          dist_res1_pct: Number(r.dist_res1_pct || 5.5), gain60: Number(r.g60 || 0),
          turn_pct: Number(r.turn_pct || 0), amt_yi: Number(r.amt_yi || 0),
          xs_score: Number(r.xs_score || 0), mf_score: Number(r.mf_score || 0),
          sector_zt_cnt: Number(r.sector_zt_cnt || 0), score: Number(r.score || 85),
          active_mode: String(r.active_mode || trS), mode_key: tk,
          track_key: tk, track_label: trS, tracks: [tk],
          buy_lo_pct: -0.3, buy_hi_pct: 0.3,
          buy_lo_px: px > 0 ? Number((px * 0.997).toFixed(2)) : 0,
          buy_hi_px: px > 0 ? Number((px * 1.003).toFixed(2)) : 0,
          ref_buy_px: px, buy_band: "14:50现价±0.3%", exit_code: "T1_T2_TAIL",
          stop_px: lpx, half_px: px > 0 ? Number((px * 1.035).toFixed(2)) : 0, full_px: px > 0 ? Number((px * 1.06).toFixed(2)) : 0,
          hold_tip_badge: "📌 T+1未大涨且不破底→多拿1天到T+2高抛",
          sell_rule: `T+1冲+3%~+4%高抛锁利；若T+1未大涨且未破买日最低价(${lpx.toFixed(2)})→多拿1天到T+2冲高卖；破底/-3%尾盘止损`,
          bench_txt: "6年IS/OOS实证(B版)：6年T+2复利+74.0%(OOS+45.2%/PF1.64)·12月+5.2%",
          is_gray: Boolean(r.is_defense), gray_reason: String(r.defense_reason || ""),
          signal_date: latDt
        };
        V49.xushiTailMap[c] = it;
        if (STATE) {
          STATE.xushi_tail_pool = Array.isArray(STATE.xushi_tail_pool) ? STATE.xushi_tail_pool : [];
          if (!STATE.xushi_tail_pool.some((x) => normalizeCode6(x && x.code) === c)) STATE.xushi_tail_pool.push(it);
        }
      } else if (r.strategy === "AUCTION_DUAL" && !V49.auctionDualMap[c]) {
        const it = toPoolItem(r, "AUCTION_DUAL");
        V49.auctionDualMap[c] = it;
        if (STATE) {
          STATE.auction_dual_core = (STATE.auction_dual_core && typeof STATE.auction_dual_core === "object") ? STATE.auction_dual_core : { items: [] };
          STATE.auction_dual_core.items = Array.isArray(STATE.auction_dual_core.items) ? STATE.auction_dual_core.items : [];
          if (!STATE.auction_dual_core.items.some((x) => normalizeCode6(x && x.code) === c)) STATE.auction_dual_core.items.push(it);
        }
      }
    });
    if (typeof renderFilterCabinCountsV49 === "function") renderFilterCabinCountsV49();
    if (typeof renderLeftPoolCardsV49 === "function") renderLeftPoolCardsV49(false);
  } catch (_) {}
}

async function hydrateMissingStockNamesOnBootV51() {
  try {
    const allCodes = getUnifiedUniverseCodesV49();
    const missing = allCodes.filter((c) => {
      const nm = getStockDisplayNameV51(c);
      const ind = getStockDisplayIndV51(c);
      return nm === c || ind === "A股";
    }).slice(0, 60);
    if (missing.length) {
      const [l1Map, emMap] = await Promise.all([
        fetchTencentL1Batch(missing),
        fetchEastmoney4TierBatch(missing)
      ]);
      missing.forEach((c) => {
        if ((l1Map && l1Map[c]) || (emMap && emMap[c])) {
          mergeFourSourceQuoteV49(c, l1Map && l1Map[c], emMap && emMap[c]);
        }
      });
    }
    // V51.1 休市/周末顺手为缺收盘资金的标的（如自选/搜诊池前12只）补齐上交易日真实资金
    if (getPickAndPrepScheduleV51().isAfterCloseOrOffDay) {
      const flowMiss = allCodes.filter((c) => {
        const r = findRowByCodeV49(c);
        const lw = r && r.lw_3layer;
        if (lw && lw.has_lw && (Math.abs(Number(lw.mp_wan || 0)) > 0.01 || Math.abs(Number(lw.ap_wan || 0)) > 0.01)) {
          mergeFourSourceQuoteV49(c, null, null);
          return false;
        }
        const q = V49.liveQt[c] || {};
        return Math.abs(Number(q.mingWan || 0)) < 0.01 && Math.abs(Number(q.calDarkWan || 0)) < 0.01;
      }).slice(0, 12);
      if (flowMiss.length) {
        await Promise.all(flowMiss.map(async (c) => {
          const cf = await fetchEastmoneyLastCloseFlowV51(c);
          if (cf) mergeFourSourceQuoteV49(c, null, cf);
        }));
      }
    }
    renderLeftPoolCardsV49(false);
    if (V49.focusCode) refreshRightCabinLiveHeaderAndOb5V49();
  } catch (_) {}
}

async function bootV49SuperCockpit() {
  loadLocalPersistenceV49();
  try { if (typeof bootV457CustomAppIconOnLoad === "function") bootV457CustomAppIconOnLoad(); } catch (_) {}

  const btnAuto = document.getElementById("btnAutoPoll");
  if (btnAuto) {
    btnAuto.classList.toggle("on", V49.autoPollOn);
    btnAuto.textContent = V49.autoPollOn ? "⚡自动:开" : "⏸自动:关";
  }
  const btnVoice = document.getElementById("btnVoiceAlert");
  if (btnVoice) {
    btnVoice.classList.toggle("on", V49.voiceOn);
    btnVoice.textContent = V49.voiceOn ? "🔊语音" : "🔇静音";
  }

  bindOmniSearchEventsV49();

  // 支持 ?code=XXXXXX / #code=XXXXXX 深链秒开定位（微信通知与跨模块直达）
  const params = new URLSearchParams(location.search || "");
  const hashMatch = String(location.hash || "").match(/code=(\d{6})/);
  const incomingCode = normalizeCode6(params.get("code") || (hashMatch && hashMatch[1]) || "");
  const incomingCost = Number(params.get("cost") || 0);
  if (incomingCode && incomingCost > 0 && !V49.soldTombs[incomingCode] && !V49.holdingsMap[incomingCode]) {
    V49.holdingsMap[incomingCode] = {
      code: incomingCode, name: incomingCode, hold_cost: incomingCost, hold_peak: incomingCost,
      hold_half_sell_px: null, hold_date: getBjNow().ymd, exit_track: "SW3_MA5_H35", is_test: false, sold: false, updated_at: getBjNow().full
    };
    persistLocalHoldingsAndLedgerV49();
  }

  const allInit = getUnifiedUniverseCodesV49();
  if (incomingCode) {
    if (!allInit.includes(incomingCode)) {
      V49.diagMap[incomingCode] = { code: incomingCode, name: incomingCode, addedTs: Date.now() };
    }
    V49.focusCode = incomingCode;
  } else {
    const savedFocus = normalizeCode6(localStorage.getItem("DWL_RADAR_LAST_FOCUS_CODE") || "");
    const openHold0 = Object.keys(V49.holdingsMap).find(c => !V49.holdingsMap[c].sold);
    V49.focusCode = openHold0 || (allInit.includes(savedFocus) ? savedFocus : (allInit[0] || "600519"));
  }

  renderAllV49();
  syncStickyOffsetsV49(); TradingClockSchedulerV49.start();
  // V51 启动无条件立即补齐缺失中文名与行业（休市/周末同样执行，杜绝首屏只显示代码）
  hydrateMissingStockNamesOnBootV51();
  // 静默拉取影子选股池并注入主驾驶舱「⚔️影子选股」标签（零侵入现役池）
  try { if (typeof loadShadowArenaDataV513 === "function") loadShadowArenaDataV513(false); } catch (_) {}

  // 窗口尺寸 / Fold8 折叠展开自适应重排 ECharts + 筹码盘口并排/标签切换
  let resizeTimer = null;
  let lastRenderW = window.innerWidth || 720;
  window.addEventListener("resize", () => {
    if (resizeTimer) clearTimeout(resizeTimer);
    resizeTimer = setTimeout(() => {
      syncStickyOffsetsV49();
      syncChartTabButtonsV49();
      if (V49.echartLeft) V49.echartLeft.resize();
      if (V49.echartCyq) V49.echartCyq.resize();
      const curW = window.innerWidth || 720;
      const crossedBand = (lastRenderW < 680 && curW >= 680) || (lastRenderW >= 680 && curW < 680);
      if (V49.focusCode && (crossedBand || Math.abs(curW - lastRenderW) > 40)) {
        lastRenderW = curW;
        if (V49.leftChartTab === "fs" && V49.fsCache[V49.focusCode] && V49.fsCache[V49.focusCode].pts) {
          renderLeftTriIntradayChartV49(V49.focusCode);
        } else if (V49.leftChartTab !== "fs" && V49.leftChartTab !== "cyq") {
          renderActiveLeftMainChartV49(V49.focusCode);
        }
        if (V49.cyqMemCache[V49.focusCode] && V49.cyqMemCache[V49.focusCode].res) {
          renderRight300dCyqChartV49(V49.focusCode);
        }
        renderRightOb5PaneV49(V49.focusCode);
      }
    }, 150);
  });
  if (typeof enforceTradingDayCacheHygieneV5114 === "function") {
    await enforceTradingDayCacheHygieneV5114(false);
  }

  document.addEventListener("visibilitychange", () => {
    updateTopClockAndMacroPillsV49();
    if (document.visibilityState === "visible") {
      if (typeof enforceTradingDayCacheHygieneV5114 === "function") {
        enforceTradingDayCacheHygieneV5114(true).catch(() => {});
      }
      if (typeof checkAppVersionFreshnessV5114 === "function") {
        checkAppVersionFreshnessV5114(false).catch(() => {});
      }
      if (V49.autoPollOn) pollWatchPoolNow(false);
    }
  });

  await hydrateAnchorLiteAndLatestDataV49();
  if (typeof updateDataFreshnessPillV5114 === "function") updateDataFreshnessPillV5114();
  if (typeof checkAppVersionFreshnessV5114 === "function") {
    checkAppVersionFreshnessV5114(true).catch(() => {});
    setInterval(() => {
      if (document.visibilityState === "visible") checkAppVersionFreshnessV5114(false).catch(() => {});
    }, 600000);
  }
  syncStickyOffsetsV49(); /* V51.23: 取消开屏0.7s静默重扫猎手，避免一打开网页就与手动刷新撞车卡死 */
  if (incomingCode) {
    await selectFocusStockV49(V49.focusCode, true);
  } else {
    openHomePageV50(false);
    await selectFocusStockV49(V49.focusCode, false);
  }
  pollWatchPoolNow(false);
  if (getPat()) syncCloudHoldingsAndLedger(true).catch(() => {});
}

/* ==================== V51.14 永久防旧缓存四重引擎（交易日自动清临时缓存 + 实时优先判定 + 顶部新鲜度状态灯 + 新版网页自动热检） ==================== */
const DWL_APP_BUILD_VER_V5114 = "V56.8";
const DWL_LAST_TRADING_YMD_KEY_V5114 = "DWL_V5114_LAST_TRADING_YMD";
let _lastVerCheckTsV5114 = 0;

function getGlobalDataFreshnessV5114() {
  const sch = (typeof getPickAndPrepScheduleV51 === "function") ? getPickAndPrepScheduleV51() : { pickYmd: getBjNow().ymd };
  const targetYmd = String(sch.pickYmd || getBjNow().ymd || "").slice(0, 10);
  const stateDate = String((STATE && (STATE.trade_date || STATE.asof || STATE.date || STATE.gen_date || STATE.updated_at)) || "").slice(0, 10);
  const shadowDate = String((window.__SHADOW_ARENA_CACHE && window.__SHADOW_ARENA_CACHE.last_date) || "").slice(0, 10);
  const anchorDate = String((window.__ANCHOR_META_V5114 && window.__ANCHOR_META_V5114.date) || "").slice(0, 10);
  const dates = [stateDate, shadowDate, anchorDate].filter(d => /^\d{4}-\d{2}-\d{2}$/.test(d));
  const latestBackendDate = dates.length ? dates.sort().slice(-1)[0] : "";
  const isBackendStale = Boolean(latestBackendDate && targetYmd && latestBackendDate < targetYmd);
  return { targetYmd, stateDate, shadowDate, anchorDate, latestBackendDate, isBackendStale };
}

function updateDataFreshnessPillV5114() {
  const pill = document.getElementById("dataFreshnessPillV5114");
  const txt = document.getElementById("dataFreshnessTxtV5114");
  if (!pill || !txt) return;
  const fr = getGlobalDataFreshnessV5114();
  const _schFr = (typeof getPickAndPrepScheduleV51 === "function") ? getPickAndPrepScheduleV51() : null;
  if (_schFr && _schFr.isPreOpenWorkday) {
    pill.className = "status-pill ok num";
    txt.textContent = `🌙 盘前锁定昨收(${_schFr.pickYmd.slice(5)}) · 09:25切今日`;
    return;
  }
  if (fr.isBackendStale) {
    pill.className = "status-pill warn num";
    txt.textContent = `🟡 实时优先 · 后端截至${fr.latestBackendDate.slice(5)} · 点强刷`;
  } else if (fr.latestBackendDate) {
    pill.className = "status-pill ok num";
    txt.textContent = `🟢 实时直连 · 后端同步${fr.latestBackendDate.slice(5)}`;
  } else {
    pill.className = "status-pill num";
    txt.textContent = `🟢 实时优先 · 点清缓存`;
  }
}

async function clearEphemeralCachesOnlyV5114() {
  // 严格只清理临时行情/K线/筹码底仓缓存，绝不碰个人资产（持仓/交割账本/自选/观察池统计/PushPlus/皮肤/图标）
  try {
    if (V49) {
      V49.klineCache = {};
      V49.minCache = {};
    }
  } catch (_) {}
  try {
    const db = (typeof openCyqIdbV49 === "function") ? await openCyqIdbV49() : null;
    if (db && typeof CYQ_IDB_STORE !== "undefined") {
      await new Promise((resolve) => {
        try {
          const tx = db.transaction(CYQ_IDB_STORE, "readwrite");
          tx.objectStore(CYQ_IDB_STORE).clear();
          tx.oncomplete = () => resolve(true);
          tx.onerror = () => resolve(false);
        } catch (_) { resolve(false); }
      });
    }
  } catch (_) {}
}

async function enforceTradingDayCacheHygieneV5114(rehydrateOnRollover) {
  try {
    const sch = (typeof getPickAndPrepScheduleV51 === "function") ? getPickAndPrepScheduleV51() : { pickYmd: getBjNow().ymd };
    const curYmd = String(sch.pickYmd || getBjNow().ymd || "").slice(0, 10);
    if (!curYmd) return false;
    const prevYmd = localStorage.getItem(DWL_LAST_TRADING_YMD_KEY_V5114) || "";
    if (prevYmd && prevYmd !== curYmd) {
      await clearEphemeralCachesOnlyV5114();
      localStorage.setItem(DWL_LAST_TRADING_YMD_KEY_V5114, curYmd);
      if (rehydrateOnRollover) {
        await hydrateAnchorLiteAndLatestDataV49();
        try {
          const sResp = await fetch("./shadow_arena_state.json?t=" + Date.now(), { cache: "no-store" });
          if (sResp.ok) window.__SHADOW_ARENA_CACHE = await sResp.json();
        } catch (_) {}
        updateDataFreshnessPillV5114();
        if (typeof renderAllV49 === "function") renderAllV49();
        if (typeof showToast === "function") showToast(`🔄 已跨交易日(${curYmd.slice(5)})，自动清空旧临时缓存并拉取最新数据`, "ok");
      }
      return true;
    }
    if (!prevYmd) localStorage.setItem(DWL_LAST_TRADING_YMD_KEY_V5114, curYmd);
  } catch (_) {}
  return false;
}

async function checkAppVersionFreshnessV5114(force) {
  const now = Date.now();
  if (!force && now - _lastVerCheckTsV5114 < 180000) return false;
  _lastVerCheckTsV5114 = now;
  try {
    const resp = await fetchWithTimeoutV5124(`./index.html?_vchk=${now}`, { cache: "no-store" }, 5000);
    if (!resp.ok) return false;
    const html = await resp.text();
    const m = html.match(/DWL_APP_BUILD_VER_V5114\s*=\s*["']([^"']+)["']/);
    if (m && m[1] && m[1] !== DWL_APP_BUILD_VER_V5114) {
      const pill = document.getElementById("appVersionUpdatePillV5114");
      const txt = document.getElementById("appVersionUpdateTxtV5114");
      if (pill && txt) {
        txt.textContent = `🆕 新版 ${m[1]} 已就绪 · 点此强刷`;
        pill.style.display = "inline-flex";
      }
      return true;
    }
  } catch (_) {}
  return false;
}

function reloadLatestAppVersionV5114() {
  try {
    const url = new URL(window.location.href);
    url.searchParams.set("_v", String(Date.now()));
    window.location.replace(url.toString());
  } catch (_) {
    window.location.reload();
  }
}

async function forceHardRefreshDataV5114() {
  if (typeof showToast === "function") showToast("🧹 正在清空临时缓存并重拉最新快照与实时行情…", "info");
  await clearEphemeralCachesOnlyV5114();
  await hydrateAnchorLiteAndLatestDataV49();
  try {
    const sResp = await fetch("./shadow_arena_state.json?t=" + Date.now(), { cache: "no-store" });
    if (sResp.ok) window.__SHADOW_ARENA_CACHE = await sResp.json();
  } catch (_) {}
  const hasNewVer = await checkAppVersionFreshnessV5114(true);
  updateDataFreshnessPillV5114();
  if (typeof pollWatchPoolNow === "function") await pollWatchPoolNow(true);
  if (V49 && V49.focusCode && typeof selectFocusStockV49 === "function") {
    await selectFocusStockV49(V49.focusCode, true);
  }
  if (typeof showToast === "function") {
    showToast(hasNewVer ? "🆕 检测到新版网页，点顶部金色胶囊立即强刷！" : "✅ 临时缓存已清空，已同步最新实时行情与快照", "ok");
  }
}

/* ==================== V51.18 极速帧级记忆化引擎（消除单次点击重复重算500次导致手机卡死，切标签<30ms丝滑响应） ==================== */
const _v5118MemoStores = { uv: new Map(), sc: new Map(), rul: new Map(), diq: new Map() };
function invalidateEvalMemoV5118() {
  _v5118MemoStores.uv.clear();
  _v5118MemoStores.sc.clear();
  _v5118MemoStores.rul.clear();
  _v5118MemoStores.diq.clear();
}
function _buildMemoKeyV5118(code) {
  const c = normalizeCode6(code);
  const qt = (V49 && V49.liveQt && V49.liveQt[c]) || {};
  const h = (V49 && V49.holdingsMap && V49.holdingsMap[c]) || null;
  const _cyqTs = (V49 && V49.cyqMemCache && V49.cyqMemCache[c] && V49.cyqMemCache[c].ts) || 0;
  return `${c}|${qt.updatedMs || 0}|${qt.price || 0}|${qt.calDarkWan || 0}|${V49 ? (V49.liveDarkScanTs || 0) : 0}|${_cyqTs}|${h ? (h.hold_cost + ":" + (h.sold ? 1 : 0)) : 0}`;
}
function _wrapEvalMemoV5118(fnName, bucketName) {
  const origFn = window[fnName];
  if (typeof origFn !== "function" || origFn.__v5118Wrapped) return;
  const store = _v5118MemoStores[bucketName];
  const wrapped = function (code) {
    const now = Date.now();
    const key = _buildMemoKeyV5118(code);
    const hit = store.get(key);
    if (hit && (now - hit.ts) < 1800) return hit.val;
    const val = origFn.apply(this, arguments);
    if (store.size > 360) store.clear();
    store.set(key, { ts: now, val });
    return val;
  };
  wrapped.__v5118Wrapped = true;
  window[fnName] = wrapped;
  try {
    if (fnName === "evalUnifiedBuyVerdictV51") evalUnifiedBuyVerdictV51 = wrapped;
    else if (fnName === "computeUnifiedScore100") computeUnifiedScore100 = wrapped;
    else if (fnName === "getEffectiveRulerForStock") getEffectiveRulerForStock = wrapped;
    else if (fnName === "isDarkInflowQualifiedStrictV5111") isDarkInflowQualifiedStrictV5111 = wrapped;
  } catch (_) {}
}
setTimeout(() => {
  _wrapEvalMemoV5118("getEffectiveRulerForStock", "rul");
  _wrapEvalMemoV5118("evalUnifiedBuyVerdictV51", "uv");
  _wrapEvalMemoV5118("computeUnifiedScore100", "sc");
  _wrapEvalMemoV5118("isDarkInflowQualifiedStrictV5111", "diq");
}, 0);

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", bootV49SuperCockpit);
} else {
  bootV49SuperCockpit();
}

/* ==================== qt-8m4k9x V55.6 第三步：左右独立4模式复制截图 × 页内三合一账本复盘 × 单文件原子升级 × 无缝路由引擎 ==================== */

V49.shareState = {
  scope: "single",       // 'pool' | 'single'
  mode: "text_detail",   // 'text_detail' | 'text_min' | 'img_detail' | 'img_min'
  lastText: "",
  lastDataUrl: "",
  lastFileStem: "DWL_V49_Export"
};
V49.ledgerTab = "journal"; // 'journal' | 'settlement' | 'watch5d'
V49.editingLedgerId = "";
V49.forwardPayloadCache = null;
V49.dailyReviewCache = null;

/* ==================== 一、左右两侧独立「4 模式复制 & 2x Retina 高清截图」引擎 ==================== */
function getOrderedActivePoolCodesV49() {
  const domCards = Array.from(document.querySelectorAll("#leftPoolList .stk-card2[data-code]"));
  if (domCards.length > 0) {
    return domCards.map(el => normalizeCode6(el.getAttribute("data-code"))).filter(Boolean);
  }
  return filterCodesByActiveCabinV49(V49.masterPool, V49.subCond, V49.threeLineCohort);
}

function getActiveConditionMetaV49(scope) {
  if (scope === "single") {
    const c = normalizeCode6(V49.focusCode);
    const sc = c ? computeUnifiedScore100(c) : { condTag: "单股研判", score: 0, grade: "--" };
    const row = findRowByCodeV49(c) || {};
    const qt = V49.liveQt[c] || {};
    const anc = ANCHOR_MAP[c] || {};
    const nm = String(qt.name || row.name || anc.name || c).trim();
    return {
      title: `${nm} (${c}) · 单股实战战报`,
      condName: sc.condTag,
      winInfo: `综合评分 ${sc.score}分 (${sc.grade})`,
      fileStem: `DWL_${c}_${getBjNow().ymdCompact}`
    };
  }
  if (V49.subCond && V49.subCond !== "NONE") {
    if (THREE_LINE_BENCHMARKS_SSOT[V49.subCond]) {
      const b = THREE_LINE_BENCHMARKS_SSOT[V49.subCond];
      return { title: `${b.fullCn} 条件池`, condName: b.shortCn, winInfo: `6年实测参考胜率 ${b.winPct}%`, fileStem: `DWL_${V49.subCond}_${getBjNow().ymdCompact}` };
    }
    if (HUNTER_6Y_BENCHMARKS_SSOT[V49.subCond]) {
      const b = HUNTER_6Y_BENCHMARKS_SSOT[V49.subCond];
      return { title: `${b.fullCn} 猎手池`, condName: b.shortCn, winInfo: `6年${b.win6y}% / 近3年样本外${b.oosWin}%`, fileStem: `DWL_${V49.subCond}_${getBjNow().ymdCompact}` };
    }
  }
  const masterMeta = {
    ALL:        { title: "🌐 全站总池汇总", condName: "全站总池", winInfo: "M1+满火力主战" },
    HOLD:       { title: "💼 实盘持仓风控池", condName: "实盘在持", winInfo: "SW3/SW2 机械纪律守护" },
    URGENT:     { title: "🚨 急警与卖点池", condName: "风控急警", winInfo: "破均线/硬雷/止盈止损优先" },
    THREE_LINE: { title: `🎯 三线选股总池 (${V49.threeLineCohort === "T1_TODAY" ? "今吸T+1" : (V49.threeLineCohort === "T0_NEXT" ? "明备T0" : "全部")})`, condName: "纯三线主战", winInfo: "6年Walk-Forward净胜率 60.7%" },
    HUNTER:     { title: "📡 盘中猎手命中总池", condName: "右侧真资金猎手", winInfo: "近3年样本外胜率 41.2%~46.3%" },
    STAR:       { title: "⭐ 长期自选盯盘池", condName: "自选重点", winInfo: "3s全并发四源暗盘跟踪" },
    DIAG:       { title: "🩺 搜诊与OCR看诊池", condName: "全板块搜诊", winInfo: "10cm/20cm/30cm/ST自适应标尺" }
  };
  const m = masterMeta[V49.masterPool] || masterMeta.ALL;
  return { title: m.title, condName: m.condName, winInfo: m.winInfo, fileStem: `DWL_POOL_${V49.masterPool}_${getBjNow().ymdCompact}` };
}

function collectStockExportItemV49(code) {
  const c = normalizeCode6(code);
  const row = findRowByCodeV49(c) || {};
  const qt = V49.liveQt[c] || {};
  const anc = ANCHOR_MAP[c] || {};
  const cyq = (V49.cyqMemCache[c] && V49.cyqMemCache[c].res) || null;
  const h = (V49.holdingsMap[c] && !V49.holdingsMap[c].sold) ? V49.holdingsMap[c] : null;
  const nm = String(qt.name || row.name || anc.name || (V49.diagMap[c] && V49.diagMap[c].name) || (h && h.name) || c).trim();
  const board = classifyStockBoardV49(c, nm);
  const ind = String(qt.ind || row.real_industry || anc.ind || row.hy_name || "A股").replace(/\(精准\)/g, "").trim();
  const px = Number(qt.price || row.price || anc.c || 0);
  const prevC = Number(qt.prevClose || row.prev_close || anc.c || px);
  const chg = prevC > 0 && px > 0 ? ((px - prevC) / prevC) * 100 : Number(qt.chg || row.change_pct || 0);
  const sc = computeUnifiedScore100(c);
  const rul = getEffectiveRulerForStock(c);
  const outR = Number(qt.outerRatio ?? 50);
  const actW = Number(qt.activeNetWan ?? 0);
  const mingW = Number(qt.mingWan ?? (row.lw_3layer && row.lw_3layer.mp_wan) ?? 0);
  const darkW = Number(qt.calDarkWan ?? (row.lw_3layer && row.lw_3layer.ap_wan) ?? 0);
  const vwap = Number(qt.vwap || row.live_vwap || px);
  const ov05 = Number((cyq && cyq.ov05Pct) ?? anc.ov05 ?? row.ov05_pct ?? 15);
  const sup010 = Number((cyq && cyq.sup010Pct) ?? (row.deep_audit && row.deep_audit.sup010_pct) ?? -1);
  const winner = Number((cyq && cyq.winnerPct) ?? row.winner ?? 55);
  const scr = Number((cyq && cyq.scr) ?? anc.scr ?? row.scr ?? 18);
  const resPx = Number((cyq && cyq.firstResPx) || rul.fullPx || (px * 1.038));
  const distRes = px > 0 && resPx > 0 ? ((resPx - px) / px) * 100 : 6.0;
  return {
    code: c, name: nm, board, ind, px, prevC, chg, vwap,
    outR, actW, mingW, darkW, ov05, sup010, winner, scr, resPx, distRes,
    sc, rul, cyq
  };
}

function buildExportTextV49(scope, mode) {
  const codes = scope === "single"
    ? [normalizeCode6(V49.focusCode)].filter(Boolean)
    : getOrderedActivePoolCodesV49();
  if (!codes.length) return "";
  const items = codes.map(collectStockExportItemV49);

  // ② 文字·极简版：严格纯净每行仅「股票名称 6位代码」，零多余杂字！
  if (mode === "text_min") {
    return items.map(it => `${it.name} ${it.code}`).join("\n");
  }

  // ① 文字·详细版（V51.5 说人话版：完整写出买入价格区间、涨跌百分比、止损/卖半/止盈价格与百分比）
  const meta = getActiveConditionMetaV49(scope);
  const bj = getBjNow();
  const e3 = (STATE && STATE.e3_emotion_gate) || {};
  const _fmtPctDiff = (target, base) => (target > 0 && base > 0) ? `${target >= base ? "+" : ""}${((target / base - 1) * 100).toFixed(1)}%` : "--";
  const _getBandInfo = (it) => {
    const uv = (typeof evalUnifiedBuyVerdictV51 === "function") ? evalUnifiedBuyVerdictV51(it.code) : null;
    const bs = (uv && uv.buyBandSpec) || null;
    const lo = (bs && bs.loPx > 0) ? Number(bs.loPx) : (it.rul.anchorPx > 0 ? Number((it.rul.anchorPx * 0.992).toFixed(2)) : 0);
    const hi = (bs && bs.hiPx > 0) ? Number(bs.hiPx) : (it.rul.anchorPx > 0 ? Number((it.rul.anchorPx * 1.008).toFixed(2)) : 0);
    const baseP = (it.px > 0 && Number.isFinite(it.chg) && (1 + it.chg / 100) > 0.5) ? (it.px / (1 + it.chg / 100)) : it.px;
    const pctTag = (bs && bs.pctTag) ? String(bs.pctTag) : (lo > 0 && hi > 0 && baseP > 0 ? `${_fmtPctDiff(lo, baseP)}~${_fmtPctDiff(hi, baseP)}` : "");
    const pxRange = (lo > 0 && hi > 0) ? `${lo.toFixed(2)}~${hi.toFixed(2)}元` : (it.rul.anchorPx > 0 ? `${it.rul.anchorPx.toFixed(2)}元` : "--");
    const winTxt = (bs && bs.windowLabel) ? String(bs.windowLabel) : "开盘确认";
    return { lo, hi, pxRange, pctTag, winTxt, baseP };
  };
  const header = [
    `【双核驾驶舱 V56.3 · ${meta.title}】`,
    `时间：${bj.full} ｜ ${meta.winInfo} ｜ 共 ${items.length} 只`,
    `大盘环境：${e3.label || "正常交易"} ｜ 纪律：早盘P1最晚10:15，P2/P3最晚10:30`
  ].join("\n");

  const blocks = items.map((it, idx) => {
    const pxStr = it.px > 0 ? `${it.px.toFixed(2)}元 (${it.chg >= 0 ? "+" : ""}${it.chg.toFixed(2)}%)` : "--";
    const bd = _getBandInfo(it);
    const refPx = it.rul.anchorPx > 0 ? it.rul.anchorPx : it.px;
    const stopStr = it.rul.stopPx > 0 ? `${it.rul.stopPx.toFixed(2)}元 (${_fmtPctDiff(it.rul.stopPx, refPx)})` : "--";
    const halfStr = it.rul.halfPx > 0 ? `${it.rul.halfPx.toFixed(2)}元 (${_fmtPctDiff(it.rul.halfPx, refPx)})` : "--";
    const fullStr = it.rul.fullPx > 0 ? `${it.rul.fullPx.toFixed(2)}元 (${_fmtPctDiff(it.rul.fullPx, refPx)})` : "--";
    const actPlain = String(it.sc.line3Action || "").replace(/<[^>]+>/g, "").replace(/^③\s*[^：]+：/, "").trim();
    const _cExp = (typeof getUnifiedChipAndResV51 === "function") ? getUnifiedChipAndResV51(it.code) : null;
    const _dualTxt = _cExp ? `好不好拉：${_cExp.dBreakPlain || _cExp.dBreakGrade}(需${_cExp.dBreak.toFixed(1)}天换手) ｜ 往下承接：${_cExp.supPlain || "脚下悬空"} ｜ 格局：${_cExp.qPlain || _cExp.qCn} ｜ 第一道墙 ${_cExp.resPx > 0 ? _cExp.resPx.toFixed(2) + "元" : "--"} / 脚下地板 ${_cExp.sup1Px > 0 ? _cExp.sup1Px.toFixed(2) + "元" : "无"}` : `上方套牢盘 ${it.ov05.toFixed(1)}%`;
    return [
      `${idx + 1}. ${it.name} (${it.code}) ｜ ${it.ind || "A股"} ｜ 现价 ${pxStr} ｜ 综合 ${it.sc.score}分(${it.sc.grade})`,
      `   - 怎么买：${bd.pxRange}${bd.pctTag ? " (" + bd.pctTag + ")" : ""} ｜ 时间窗：${bd.winTxt}`,
      `   - 怎么卖：跌破 ${stopStr} 止损 ｜ 涨到 ${halfStr} 先卖一半 ｜ 目标压力 ${fullStr} 全清`,
      `   - 资金与筹码：均价 ${it.vwap > 0 ? it.vwap.toFixed(2) + "元" : "--"} ｜ 主动买盘占比 ${it.outR.toFixed(0)}% ｜ 主力明盘 ${it.mingW >= 0 ? "+" : ""}${Math.round(it.mingW)}万 / 暗盘 ${it.darkW >= 0 ? "+" : ""}${Math.round(it.darkW)}万`,
      `   - 筹码双尺：${_dualTxt}`,
      `   - 操作提醒：${it.sc.actTag} · ${actPlain}`
    ].join("\n");
  });

  return header + "\n\n" + blocks.join("\n\n");
}

/* 原生 2x Retina Canvas 圆角矩形与自动换行辅助器（零第三方 CDN 依赖） */
function _cvRoundRect(ctx, x, y, w, h, r) {
  const rad = Math.min(r, w / 2, h / 2);
  ctx.beginPath();
  ctx.moveTo(x + rad, y);
  ctx.arcTo(x + w, y, x + w, y + h, rad);
  ctx.arcTo(x + w, y + h, x, y + h, rad);
  ctx.arcTo(x, y + h, x, y, rad);
  ctx.arcTo(x, y, x + w, y, rad);
  ctx.closePath();
}

function _cvWrapLines(ctx, text, maxW) {
  const raw = String(text || "");
  const out = [];
  let cur = "";
  for (let i = 0; i < raw.length; i++) {
    const ch = raw[i];
    if (ctx.measureText(cur + ch).width > maxW && cur.length > 0) {
      out.push(cur);
      cur = ch;
    } else {
      cur += ch;
    }
  }
  if (cur) out.push(cur);
  return out;
}

function _loadImageAsync(dataUrl) {
  return new Promise((resolve) => {
    if (!dataUrl || typeof dataUrl !== "string") return resolve(null);
    const img = new Image();
    img.onload = () => resolve(img);
    img.onerror = () => resolve(null);
    img.src = dataUrl;
  });
}

/* 生成 2x Retina 黑金战报图 / 极简名片榜图 */
async function buildExportCanvasDataUrlV49(scope, mode) {
  const codes = scope === "single"
    ? [normalizeCode6(V49.focusCode)].filter(Boolean)
    : getOrderedActivePoolCodesV49();
  if (!codes.length) return "";
  const items = codes.slice(0, 48).map(collectStockExportItemV49);
  const meta = getActiveConditionMetaV49(scope);
  const bj = getBjNow();
  const DPR = 2;
  const FONT = '-apple-system, BlinkMacSystemFont, "PingFang SC", "Microsoft YaHei", sans-serif';

  // ==================== ④ 图片·极简版（清爽黑金名片榜：仅印条件题头与大字「股票名称 + 6位代码」） ====================
  if (mode === "img_min") {
    const cols = items.length === 1 ? 1 : 2;
    const W = 680;
    const rowsCnt = Math.ceil(items.length / cols);
    const cardH = items.length === 1 ? 96 : 68;
    const H = 126 + rowsCnt * (cardH + 10) + 38;
    const cv = document.createElement("canvas");
    cv.width = W * DPR;
    cv.height = H * DPR;
    const ctx = cv.getContext("2d");
    ctx.scale(DPR, DPR);

    const bgGrad = ctx.createLinearGradient(0, 0, W, H);
    bgGrad.addColorStop(0, "#070910");
    bgGrad.addColorStop(1, "#0d1220");
    ctx.fillStyle = bgGrad;
    ctx.fillRect(0, 0, W, H);

    ctx.strokeStyle = "rgba(248, 207, 92, 0.58)";
    ctx.lineWidth = 2;
    _cvRoundRect(ctx, 10, 10, W - 20, H - 20, 16);
    ctx.stroke();

    // 仅印条件题头
    ctx.fillStyle = "#f8cf5c";
    ctx.font = `900 22px ${FONT}`;
    ctx.fillText(`⚡ ${meta.title}`, 28, 52);
    ctx.fillStyle = "#d8d0be";
    ctx.font = `700 13px ${FONT}`;
    ctx.fillText(`${meta.winInfo}  ｜  ${bj.ymd} ${bj.hm}  ｜  共 ${items.length} 只`, 28, 78);

    ctx.strokeStyle = "rgba(248, 207, 92, 0.25)";
    ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(28, 96); ctx.lineTo(W - 28, 96); ctx.stroke();

    const padX = 28, gap = 12;
    const cellW = cols === 1 ? (W - padX * 2) : Math.floor((W - padX * 2 - gap) / 2);
    items.forEach((it, idx) => {
      const r = Math.floor(idx / cols);
      const c = idx % cols;
      const x = padX + c * (cellW + gap);
      const y = 112 + r * (cardH + 10);

      ctx.fillStyle = "#121827";
      _cvRoundRect(ctx, x, y, cellW, cardH, 11);
      ctx.fill();
      ctx.strokeStyle = "rgba(248, 207, 92, 0.34)";
      ctx.lineWidth = 1.2;
      ctx.stroke();

      ctx.fillStyle = "#fbf8f0";
      ctx.font = `900 ${cols === 1 ? 30 : 22}px ${FONT}`;
      ctx.fillText(it.name, x + 18, y + (cols === 1 ? 58 : 43));

      ctx.fillStyle = "#f8cf5c";
      ctx.font = `900 ${cols === 1 ? 26 : 19}px ${FONT}`;
      const cdW = ctx.measureText(it.code).width;
      ctx.fillText(it.code, x + cellW - cdW - 18, y + (cols === 1 ? 57 : 42));
    });

    ctx.fillStyle = "#8c95a6";
    ctx.font = `700 11px ${FONT}`;
    ctx.fillText("双核驾驶舱 V52.3 · 黑金极简名片榜", 28, H - 20);
    return cv.toDataURL("image/png");
  }

  // ==================== ③ 图片·详细版（左栏：当前条件池全景汇总表长图） ====================
  if (scope === "pool") {
    const W = 860;
    const rowH = 66;
    const H = 142 + items.length * rowH + 46;
    const cv = document.createElement("canvas");
    cv.width = W * DPR;
    cv.height = H * DPR;
    const ctx = cv.getContext("2d");
    ctx.scale(DPR, DPR);

    ctx.fillStyle = "#06080f";
    ctx.fillRect(0, 0, W, H);
    ctx.strokeStyle = "rgba(248, 207, 92, 0.6)";
    ctx.lineWidth = 2;
    _cvRoundRect(ctx, 8, 8, W - 16, H - 16, 14);
    ctx.stroke();

    // 顶部黑金抬头
    const hdGrad = ctx.createLinearGradient(16, 16, W - 16, 92);
    hdGrad.addColorStop(0, "rgba(248,207,92,0.18)");
    hdGrad.addColorStop(1, "rgba(18,23,37,0.92)");
    ctx.fillStyle = hdGrad;
    _cvRoundRect(ctx, 16, 16, W - 32, 78, 11);
    ctx.fill();

    ctx.fillStyle = "#f8cf5c";
    ctx.font = `900 22px ${FONT}`;
    ctx.fillText(`⚡ ${meta.title} · 全景实战汇总表`, 30, 48, W - 60);
    ctx.fillStyle = "#d8d0be";
    ctx.font = `700 12.5px ${FONT}`;
    ctx.fillText(`${meta.winInfo} ｜ 时间：${bj.full} ｜ 纪律：V55.6 +4.0%卖半抬+0.3%保本 · 余半不封顶(回撤4.5%/6.5%止盈)`, 30, 75, W - 60);

    // 表头
    const thY = 104;
    ctx.fillStyle = "#131929";
    _cvRoundRect(ctx, 16, thY, W - 32, 30, 7);
    ctx.fill();
    ctx.fillStyle = "#f8cf5c";
    ctx.font = `800 12px ${FONT}`;
    const _fmtPctC = (target, base) => (target > 0 && base > 0) ? `${target >= base ? "+" : ""}${((target / base - 1) * 100).toFixed(1)}%` : "--";
    const colsX = [24, 58, 206, 314, 496, 688];
    ["#", "股票 / 代码 / 行业", "现价 / 涨跌", "买入价格区间 (幅度)", "止损 / 先卖一半 / 目标", "资金与现在怎么做"].forEach((t, i) => {
      ctx.fillText(t, colsX[i], thY + 20);
    });

    items.forEach((it, idx) => {
      const y = 140 + idx * rowH;
      ctx.fillStyle = idx % 2 === 0 ? "#0c101a" : "#101624";
      _cvRoundRect(ctx, 16, y, W - 32, rowH - 4, 8);
      ctx.fill();

      ctx.fillStyle = "#8c95a6";
      ctx.font = `800 13px ${FONT}`;
      ctx.fillText(String(idx + 1), colsX[0], y + 36);

      ctx.fillStyle = "#fbf8f0";
      ctx.font = `900 15px ${FONT}`;
      ctx.fillText(it.name, colsX[1], y + 26);
      ctx.fillStyle = "#94a3b8";
      ctx.font = `700 11.5px ${FONT}`;
      ctx.fillText(`${it.code} · ${(it.ind || "A股").slice(0, 6)} · ${it.sc.score}分`, colsX[1], y + 47);

      const pColor = it.chg > 0 ? "#ff4d5a" : (it.chg < 0 ? "#22e58b" : "#fbf8f0");
      ctx.fillStyle = pColor;
      ctx.font = `900 15px ${FONT}`;
      ctx.fillText(it.px > 0 ? `${it.px.toFixed(2)}元` : "--", colsX[2], y + 26);
      ctx.font = `800 12px ${FONT}`;
      ctx.fillText(it.px > 0 ? `${it.chg >= 0 ? "+" : ""}${it.chg.toFixed(2)}%` : "--%", colsX[2], y + 47);

      // 买入价格区间 + 百分比幅度（说人话！）
      const uvC = (typeof evalUnifiedBuyVerdictV51 === "function") ? evalUnifiedBuyVerdictV51(it.code) : null;
      const bsC = (uvC && uvC.buyBandSpec) || null;
      const loC = (bsC && bsC.loPx > 0) ? Number(bsC.loPx) : (it.rul.anchorPx > 0 ? Number((it.rul.anchorPx * 0.992).toFixed(2)) : 0);
      const hiC = (bsC && bsC.hiPx > 0) ? Number(bsC.hiPx) : (it.rul.anchorPx > 0 ? Number((it.rul.anchorPx * 1.008).toFixed(2)) : 0);
      const baseC = (it.px > 0 && Number.isFinite(it.chg) && (1 + it.chg / 100) > 0.5) ? (it.px / (1 + it.chg / 100)) : it.px;
      const bandPxStr = (loC > 0 && hiC > 0) ? `${loC.toFixed(2)}~${hiC.toFixed(2)}元` : "--";
      const bandPctStr = (bsC && bsC.pctTag) ? String(bsC.pctTag) : (loC > 0 && hiC > 0 && baseC > 0 ? `${_fmtPctC(loC, baseC)}~${_fmtPctC(hiC, baseC)}` : "");
      ctx.fillStyle = "#22e58b";
      ctx.font = `900 13px ${FONT}`;
      ctx.fillText(bandPxStr, colsX[3], y + 26, 174);
      ctx.fillStyle = "#86efac";
      ctx.font = `700 11.5px ${FONT}`;
      ctx.fillText(bandPctStr || "开盘确认后低吸", colsX[3], y + 47, 174);

      // 止损 / 先卖一半 / 目标压力（全部带百分比！）
      const refC = it.rul.anchorPx > 0 ? it.rul.anchorPx : it.px;
      ctx.fillStyle = "#ff4d5a";
      ctx.font = `800 11.5px ${FONT}`;
      ctx.fillText(`止损 ${it.rul.stopPx > 0 ? it.rul.stopPx.toFixed(2) : "--"}(${_fmtPctC(it.rul.stopPx, refC)})`, colsX[4], y + 26, 184);
      ctx.fillStyle = "#38bdf8";
      ctx.fillText(`卖半 ${it.rul.halfPx > 0 ? it.rul.halfPx.toFixed(2) : "--"} ｜ 压 ${it.rul.fullPx > 0 ? it.rul.fullPx.toFixed(2) : "--"}`, colsX[4], y + 47, 184);

      // 资金与操作指令
      ctx.fillStyle = it.darkW >= 0 ? "#ff4d5a" : "#22e58b";
      ctx.font = `800 11.5px ${FONT}`;
      ctx.fillText(`暗盘${it.darkW >= 0 ? "+" : ""}${Math.round(it.darkW)}万 · 买盘${it.outR.toFixed(0)}%`, colsX[5], y + 26, W - colsX[5] - 24);
      ctx.fillStyle = "#f8cf5c";
      ctx.font = `800 11.5px ${FONT}`;
      ctx.fillText(it.sc.actTag, colsX[5], y + 47, W - colsX[5] - 24);
    });

    ctx.fillStyle = "#8c95a6";
    ctx.font = `700 11px ${FONT}`;
    ctx.fillText("双核驾驶舱 V52.3 · 清晰买卖区间汇总表（百分比相对昨收或买入价计算，仅供参考）", 24, H - 18);
    return cv.toDataURL("image/png");
  }

  // ==================== ③ 图片·详细版（右栏：单股「总评 + 四要素尺 + 当前走势主图 + 300日筹码峰」同屏战报图） ====================
  const it = items[0];
  const W = 860, H = 820;
  const cv = document.createElement("canvas");
  cv.width = W * DPR;
  cv.height = H * DPR;
  const ctx = cv.getContext("2d");
  ctx.scale(DPR, DPR);

  ctx.fillStyle = "#06080f";
  ctx.fillRect(0, 0, W, H);
  ctx.strokeStyle = "rgba(248, 207, 92, 0.65)";
  ctx.lineWidth = 2;
  _cvRoundRect(ctx, 8, 8, W - 16, H - 16, 16);
  ctx.stroke();

  // 1) 顶部身份头
  ctx.fillStyle = "#101625";
  _cvRoundRect(ctx, 18, 18, W - 36, 78, 12);
  ctx.fill();
  ctx.fillStyle = "#fbf8f0";
  ctx.font = `900 26px ${FONT}`;
  ctx.fillText(`${it.name}  ${it.code}`, 34, 54, W - 310);
  ctx.fillStyle = "#f8cf5c";
  ctx.font = `800 12.5px ${FONT}`;
  ctx.fillText(`${it.board.boardCn} ｜ ${it.ind || "A股"} ｜ ${it.sc.condTag} ｜ 生成时间 ${bj.full}`, 34, 80, W - 68);

  const pCol = it.chg > 0 ? "#ff4d5a" : (it.chg < 0 ? "#22e58b" : "#fbf8f0");
  ctx.fillStyle = pCol;
  ctx.font = `900 28px ${FONT}`;
  const pxTxt = it.px > 0 ? `${it.px.toFixed(2)}  (${it.chg >= 0 ? "+" : ""}${it.chg.toFixed(2)}%)` : "--";
  const pxW = ctx.measureText(pxTxt).width;
  ctx.fillText(pxTxt, W - pxW - 34, 62);

  // 2) 0~100 圆形评级章 + 3句大白话总评
  ctx.fillStyle = "#0c101b";
  _cvRoundRect(ctx, 18, 106, W - 36, 146, 12);
  ctx.fill();
  ctx.strokeStyle = "rgba(248,207,92,0.25)";
  ctx.lineWidth = 1;
  ctx.stroke();

  // 评分圆环
  const cx = 74, cy = 179, cr = 38;
  ctx.beginPath(); ctx.arc(cx, cy, cr, 0, Math.PI * 2);
  ctx.strokeStyle = "rgba(148,163,184,0.2)"; ctx.lineWidth = 7; ctx.stroke();
  ctx.beginPath(); ctx.arc(cx, cy, cr, -Math.PI / 2, -Math.PI / 2 + (Math.PI * 2 * it.sc.score / 100));
  ctx.strokeStyle = it.sc.color; ctx.lineWidth = 7; ctx.stroke();
  ctx.fillStyle = it.sc.color;
  ctx.font = `900 22px ${FONT}`;
  const scStr = String(it.sc.score);
  ctx.fillText(scStr, cx - ctx.measureText(scStr).width / 2, cy + 4);
  ctx.font = `800 11px ${FONT}`;
  ctx.fillText(it.sc.grade, cx - ctx.measureText(it.sc.grade).width / 2, cy + 20);

  const plainLines = [
    it.sc.line1Flow.replace(/<[^>]+>/g, ""),
    it.sc.line2Space.replace(/<[^>]+>/g, ""),
    it.sc.line3Action.replace(/<[^>]+>/g, "")
  ];
  ctx.fillStyle = "#e2e8f0";
  ctx.font = `700 12.5px ${FONT}`;
  let curY = 132;
  plainLines.forEach((ln) => {
    const wrapped = _cvWrapLines(ctx, ln, W - 175).slice(0, 2);
    wrapped.forEach((wl) => {
      ctx.fillText(wl, 132, curY);
      curY += 19;
    });
    curY += 4;
  });

  // 3) 四要素风控挂单格
  const boxY = 262, boxH = 74, boxGap = 10;
  const boxW = Math.floor((W - 36 - boxGap * 3) / 4);
  const boxes = [
    { k: it.rul.anchorLabel, v: it.rul.anchorPx, col: "#22e58b" },
    { k: it.rul.stopLabel, v: it.rul.stopPx, col: "#ff4d5a" },
    { k: it.rul.halfLabel, v: it.rul.halfPx, col: "#f8cf5c" },
    { k: it.rul.fullLabel, v: it.rul.fullPx, col: "#38bdf8" }
  ];
  boxes.forEach((b, idx) => {
    const bx = 18 + idx * (boxW + boxGap);
    ctx.fillStyle = "#111726";
    _cvRoundRect(ctx, bx, boxY, boxW, boxH, 10);
    ctx.fill();
    ctx.strokeStyle = "rgba(248,207,92,0.28)";
    ctx.stroke();
    ctx.fillStyle = "#94a3b8";
    ctx.font = `800 11.5px ${FONT}`;
    ctx.fillText(b.k.slice(0, 14), bx + 14, boxY + 25);
    ctx.fillStyle = b.col;
    ctx.font = `900 21px ${FONT}`;
    ctx.fillText(b.v > 0 ? b.v.toFixed(2) : "--", bx + 14, boxY + 56);
  });

  // 4) 下半部并排同屏双图：左「当前走势主图」+ 右「300日对数筹码峰分布图」
  const chY = 348, chH = 424;
  const leftW = 505, rightW = W - 36 - leftW - 12;
  ctx.fillStyle = "#090d16";
  _cvRoundRect(ctx, 18, chY, leftW, chH, 12); ctx.fill();
  _cvRoundRect(ctx, 18 + leftW + 12, chY, rightW, chH, 12); ctx.fill();

  const tabTitles = { fs: "⚡ 三联分时微结构", dk: "🕯️ 前复权日K & 三图指标", d30: "📈 15日精细走势", cyq: "📊 300日筹码峰 & 五档盘口" };
  ctx.fillStyle = "#f8cf5c";
  ctx.font = `900 13px ${FONT}`;
  ctx.fillText(tabTitles[V49.leftChartTab] || "⚡ 实时主走势图", 32, chY + 24);
  ctx.fillText("📊 300日对数筹码峰 & 3.8%首压", 32 + leftW + 12, chY + 24);

  // 优先直接合成当前 ECharts 2x 实例快照；若离线或未挂载则走原生高精度 Canvas 绘图兜底
  let leftChartImg = null, rightCyqImg = null;
  try {
    if (V49.echartLeft) leftChartImg = await _loadImageAsync(V49.echartLeft.getDataURL({ pixelRatio: 2, backgroundColor: "#090d16" }));
  } catch (_) {}
  try {
    if (V49.echartCyq && V49.rightSideTab === "cyq") rightCyqImg = await _loadImageAsync(V49.echartCyq.getDataURL({ pixelRatio: 2, backgroundColor: "#090d16" }));
  } catch (_) {}

  if (leftChartImg) {
    ctx.drawImage(leftChartImg, 24, chY + 34, leftW - 12, chH - 44);
  } else {
    // 原生走势曲线兜底（保证 Playwright 无外网或首帧未加载 ECharts 时同样绘出清晰曲线）
    const pts = (V49.fsCache[it.code] && V49.fsCache[it.code].pts) || [];
    const kBars = (V49.klineCache[it.code] && V49.klineCache[it.code].bars) || [];
    const series = pts.length > 2 ? pts.map(p => p[1]) : (kBars.length > 2 ? kBars.slice(-40).map(b => b[2]) : [it.prevC || 10, it.px || 10.2]);
    const minV = Math.min(...series), maxV = Math.max(...series, minV + 0.01);
    ctx.strokeStyle = "#f8cf5c"; ctx.lineWidth = 2; ctx.beginPath();
    series.forEach((v, i) => {
      const sx = 36 + (i / Math.max(1, series.length - 1)) * (leftW - 36);
      const sy = chY + chH - 36 - ((v - minV) / (maxV - minV)) * (chH - 90);
      if (i === 0) ctx.moveTo(sx, sy); else ctx.lineTo(sx, sy);
    });
    ctx.stroke();
  }

  const rx0 = 18 + leftW + 12;
  if (rightCyqImg) {
    ctx.drawImage(rightCyqImg, rx0 + 6, chY + 34, rightW - 12, chH - 72);
  } else {
    // 原生 120 格筹码峰绘制兜底
    const cyq = it.cyq;
    if (cyq && Array.isArray(cyq.weights) && cyq.weights.length) {
      const maxW = Math.max(0.001, ...cyq.weights);
      const plotH = chH - 84;
      cyq.weights.forEach((w, idx) => {
        const py = chY + 38 + plotH - (idx / cyq.weights.length) * plotH;
        const barLen = (w / maxW) * (rightW - 44);
        const p = cyq.prices[idx];
        ctx.fillStyle = p <= it.px * 1.001 ? "rgba(255,77,90,0.78)" : "rgba(56,189,248,0.65)";
        ctx.fillRect(rx0 + 18, py, barLen, Math.max(1.5, plotH / cyq.weights.length));
      });
    } else {
      ctx.fillStyle = "#94a3b8";
      ctx.font = `700 12px ${FONT}`;
      ctx.fillText(`获利盘 ${it.winner.toFixed(1)}% · 近0~5%套牢 ${it.ov05.toFixed(1)}%`, rx0 + 20, chY + 180);
      ctx.fillText(`3.8%因果首压 ${it.resPx.toFixed(2)} (+${it.distRes.toFixed(1)}%)`, rx0 + 20, chY + 206);
    }
  }
  ctx.fillStyle = "#cbd5e1";
  ctx.font = `800 11px ${FONT}`;
  ctx.fillText(`获利:${it.winner.toFixed(1)}%  近套:${it.ov05.toFixed(1)}%  SCR:${it.scr.toFixed(1)}  距压:+${it.distRes.toFixed(1)}%`, rx0 + 14, chY + chH - 14);

  ctx.fillStyle = "#8c95a6";
  ctx.font = `700 11px ${FONT}`;
  ctx.fillText("双核驾驶舱 V52.3 · 单股同屏实战战报（总评 + 四要素风控尺 + 主走势 + 300日对数筹码峰）", 24, H - 18);
  return cv.toDataURL("image/png");
}

async function openShareExportModalV49(scope = "single", defaultMode = "text_detail") {
  V49.shareState.scope = scope === "pool" ? "pool" : "single";
  V49.shareState.mode = defaultMode || "text_detail";
  const meta = getActiveConditionMetaV49(V49.shareState.scope);
  V49.shareState.lastFileStem = meta.fileStem;
  const titleEl = document.getElementById("shareModalTitle");
  if (titleEl) titleEl.textContent = `📋📸 ${meta.title} · 4 模式复制与 2x 高清截图`;
  openModal("shareExportModal");
  await switchShareExportModeV49(V49.shareState.mode);
}

async function switchShareExportModeV49(mode) {
  V49.shareState.mode = mode;
  document.querySelectorAll("#shareExportModal [data-smode]").forEach((b) => {
    b.classList.toggle("active", b.getAttribute("data-smode") === mode);
  });
  const txtWrap = document.getElementById("shareTextWrap");
  const imgWrap = document.getElementById("shareImgWrap");
  const isImg = mode === "img_detail" || mode === "img_min";

  if (!isImg) {
    if (txtWrap) txtWrap.style.display = "block";
    if (imgWrap) imgWrap.style.display = "none";
    const txt = buildExportTextV49(V49.shareState.scope, mode);
    V49.shareState.lastText = txt;
    const ta = document.getElementById("shareTextOutput");
    if (ta) ta.value = txt || "当前无标的";
  } else {
    if (txtWrap) txtWrap.style.display = "none";
    if (imgWrap) imgWrap.style.display = "block";
    const box = document.getElementById("shareImgPreviewBox");
    if (box) box.innerHTML = `<div style="padding:36px;color:var(--gold);font-weight:800;">🎨 正在合成 2x Retina 高清黑金图像…</div>`;
    const dataUrl = await buildExportCanvasDataUrlV49(V49.shareState.scope, mode);
    V49.shareState.lastDataUrl = dataUrl;
    if (box) {
      box.innerHTML = dataUrl
        ? `<img id="shareRenderedImg" src="${dataUrl}" alt="2x高清黑金战报">`
        : `<div style="padding:30px;color:var(--txt-3);">当前池暂无可生成图像的标的</div>`;
    }
  }
}

function copyActiveShareTextV49() {
  const ta = document.getElementById("shareTextOutput");
  const txt = (ta && ta.value) || V49.shareState.lastText || "";
  if (!txt) return showToast("当前无内容可复制", "warn");
  copyText(txt, V49.shareState.mode === "text_min" ? "纯净极简名单已复制" : "详细实战战报已复制");
}

function downloadActiveShareTxtV49() {
  const ta = document.getElementById("shareTextOutput");
  const txt = (ta && ta.value) || V49.shareState.lastText || "";
  if (!txt) return showToast("当前无内容可下载", "warn");
  const fn = `${V49.shareState.lastFileStem}_${V49.shareState.mode}.txt`;
  const blob = new Blob([txt], { type: "text/plain;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = fn;
  document.body.appendChild(a);
  a.click();
  setTimeout(() => { a.remove(); URL.revokeObjectURL(url); }, 400);
  showToast(`💾 已下载 <b>${esc(fn)}</b>`, "info", 2200);
}

function saveExportImageToAlbumOrDownloadV49() {
  const dataUrl = V49.shareState.lastDataUrl;
  if (!dataUrl || !dataUrl.startsWith("data:image/png;base64,")) {
    return showToast("图像尚未生成完毕", "warn");
  }
  const fn = `${V49.shareState.lastFileStem}_${V49.shareState.mode}.png`;
  // 1) 原生安卓 APP 一键直存系统相册 (MediaStore Pictures/双核驾驶舱)
  if (window.AndroidBridge && typeof window.AndroidBridge.saveBase64Image === "function") {
    try {
      window.AndroidBridge.saveBase64Image(dataUrl, fn);
      showToast(`📲 已直存手机系统相册：<b>Pictures/双核驾驶舱/${esc(fn)}</b>`, "info", 3200);
      return;
    } catch (_) {}
  }
  // 2) 浏览器直接触发 PNG 下载（移动端也可直接长按预览图发微信）
  const a = document.createElement("a");
  a.href = dataUrl;
  a.download = fn;
  document.body.appendChild(a);
  a.click();
  setTimeout(() => { a.remove(); }, 400);
  showToast(`📸 已导出 2x 高清 PNG：<b>${esc(fn)}</b>`, "info", 2600);
}

/* ==================== ⚔️ 影子擂台抽屉：V51.2现役 vs 6条V51.3影子线同源选股+实时竞价检测+一键看诊 ==================== */
window.__SHADOW_ARENA_CACHE = null;
window.__SHADOW_ARENA_QUOTES = {};
window.__SHADOW_ARENA_TAB = "picks";
window.__SHADOW_ARENA_ACC_IDX = 1;

function openShadowArenaModalV513(defaultTab) {
  if (defaultTab && ["picks", "rank", "holdings"].includes(defaultTab)) {
    window.__SHADOW_ARENA_TAB = defaultTab;
  }
  openModal("shadowArenaModal");
  switchShadowArenaTabV513(window.__SHADOW_ARENA_TAB);
  loadShadowArenaDataV513(false);
}

function switchShadowArenaTabV513(tab) {
  window.__SHADOW_ARENA_TAB = ["picks", "rank", "holdings"].includes(tab) ? tab : "picks";
  document.querySelectorAll("#shadowArenaTabs .m4-tab").forEach((b) => {
    b.classList.toggle("active", b.dataset.shdtab === window.__SHADOW_ARENA_TAB);
  });
  renderShadowArenaBodyV513();
}

function selectShadowArenaAccountV513(idx) {
  window.__SHADOW_ARENA_ACC_IDX = Number(idx) || 0;
  renderShadowArenaBodyV513();
}

async function loadShadowArenaDataV513(force) {
  const bodyEl = document.getElementById("shadowArenaBody");
  const metaEl = document.getElementById("shadowArenaMetaBar");
  if (!window.__SHADOW_ARENA_CACHE || force) {
    if (bodyEl && !window.__SHADOW_ARENA_CACHE) {
      bodyEl.innerHTML = `<div style="padding:20px;text-align:center;color:var(--txt-3);">⏳ 正在拉取最新 7 账户影子选股与收益账本…</div>`;
    }
    try {
      const resp = await fetchWithTimeoutV5124("./shadow_arena_state.json?t=" + Date.now(), { cache: "no-store" }, 6000);
      if (!resp.ok) throw new Error("HTTP " + resp.status);
      window.__SHADOW_ARENA_CACHE = await resp.json();
    } catch (e) {
      if (metaEl) metaEl.textContent = "⚠️ 暂未读取到 shadow_arena_state.json（请等待每日 15:50 首次结算完成）";
      if (bodyEl) bodyEl.innerHTML = `<div style="padding:18px;text-align:center;color:var(--warn);">拉取失败：${esc(e.message)}</div>`;
      return;
    }
  }
  const st = window.__SHADOW_ARENA_CACHE;
  const accs = (st && st.accounts) || [];
  if (metaEl && st) {
    metaEl.innerHTML = `最新交易日 <b>${esc(st.last_date || "--")}</b> ｜ 统计区间 <b>${esc(st.start_date || "--")} ~ ${esc(st.last_date || "--")}</b>（${Number(st.trading_days || 0)}日） ｜ 统一纪律：${esc(st.discipline || "3仓33% | M1+ | SW3")} ｜ 更新：${esc(st.generated_at || "")}`;
  }
  const allCodes = [];
  const shdMap = {};
  accs.forEach((a, aIdx) => {
    (a.tomorrow_watchlist || []).forEach((w) => {
      const c = normalizeCode6(w && w.code);
      if (!c) return;
      allCodes.push(c);
      const key = "SHD_" + aIdx;
      if (!shdMap[c]) {
        shdMap[c] = {
          code: c, name: w.name || c, industry: w.industry || "",
          phase: w.phase || a.name || "", phase_type: w.phase_type || (a.mode === "avoid_alert" ? "avoid" : (a.mode === "observe_only" ? "observe" : "buy")),
          mode: a.mode || "", avoid_reason: w.avoid_reason || "",
          prev_close: Number(w.prev_close || 0), buy_band: w.buy_band || "",
          buy_lo_px: Number(w.buy_lo_px || 0), buy_hi_px: Number(w.buy_hi_px || 0),
          op_lo: Number(w.op_lo || 0), op_hi: Number(w.op_hi || 0),
          meta: w.meta || "", metaByKey: {}, accKeys: [], tracks: []
        };
      }
      if (w.meta) shdMap[c].metaByKey[key] = w.meta;
      if (!shdMap[c].accKeys.includes(key)) shdMap[c].accKeys.push(key);
      if (w.track && !shdMap[c].tracks.includes(w.track)) shdMap[c].tracks.push(w.track);
    });
    (a.open_positions || []).forEach((p) => { if (p && p.code) allCodes.push(p.code); });
  });
  V49.shadowMap = shdMap;
  const adMap = {};
  const _stateAdItems = (STATE && STATE.auction_dual_core && Array.isArray(STATE.auction_dual_core.items) && STATE.auction_dual_core.items.length)
    ? STATE.auction_dual_core.items : null;
  const adItems = _stateAdItems || ((st && st.auction_dual_core && Array.isArray(st.auction_dual_core.items)) ? st.auction_dual_core.items : []);
  adItems.forEach((w) => {
    const c = normalizeCode6(w && w.code);
    if (!c) return;
    allCodes.push(c);
    const _prev = (V49.auctionDualMap && V49.auctionDualMap[c]) || null;
    if (!_stateAdItems && _prev && Array.isArray(_prev.gray_reasons) && _prev.gray_reasons.length >= (Array.isArray(w.gray_reasons) ? w.gray_reasons.length : 0)) {
      adMap[c] = Object.assign({}, w, { code: c, is_gray: _prev.is_gray, gray_reasons: _prev.gray_reasons });
    } else {
      adMap[c] = Object.assign({}, w, { code: c });
    }
  });
  if (Object.keys(adMap).length > 0 || _stateAdItems) V49.auctionDualMap = adMap;
  if (typeof mergeLatestHistoryVerifyIntoHomePoolsV556 === "function") mergeLatestHistoryVerifyIntoHomePoolsV556(false);
  if (typeof renderFilterCabinCountsV49 === "function") renderFilterCabinCountsV49();
  renderShadowArenaBodyV513();
  try { if (V49 && V49.focusCode && typeof renderPhasePanoramaCardV513 === "function") renderPhasePanoramaCardV513(V49.focusCode); } catch (_) {}
  const uniqCodes = Array.from(new Set(allCodes));
  if (uniqCodes.length && typeof fetchTencentL1Batch === "function") {
    try {
      const [l1Map, emMap] = await Promise.all([
        fetchTencentL1Batch(uniqCodes),
        (typeof fetchEastmoney4TierBatch === "function") ? fetchEastmoney4TierBatch(uniqCodes) : Promise.resolve({})
      ]);
      window.__SHADOW_ARENA_QUOTES = l1Map || {};
      if (typeof mergeFourSourceQuoteV49 === "function") {
        uniqCodes.forEach((c) => {
          const q = mergeFourSourceQuoteV49(c, l1Map && l1Map[c], emMap && emMap[c]);
          if (shdMap[c] && q && q.name) shdMap[c].name = q.name;
        });
      }
      renderShadowArenaBodyV513();
      if ((V49.masterPool === "SHADOW" || V49.masterPool === "AUCTION_DUAL" || Object.keys(adMap).length > 0) && typeof renderLeftPoolCardsV49 === "function") {
        renderLeftPoolCardsV49(false);
      }
    } catch (_) {}
  }
}

async function inspectShadowStockV513(code, name) {
  const c = normalizeCode6(code);
  if (!c) return;
  const retTab = window.__SHADOW_ARENA_TAB || "picks";
  const retAccIdx = Number(window.__SHADOW_ARENA_ACC_IDX) || 0;
  window.__RETURN_TO_SHADOW_MODAL = { tab: retTab, accIdx: retAccIdx };
  closeModal("shadowArenaModal");
  if (V49.shadowMap && V49.shadowMap[c]) {
    V49.masterPool = "SHADOW";
    V49.subCond = (retTab === "picks" && V49.shadowMap[c].accKeys.includes("SHD_" + retAccIdx)) ? ("SHD_" + retAccIdx) : "NONE";
    if (typeof renderFilterCabinCountsV49 === "function") renderFilterCabinCountsV49();
    if (typeof renderLeftPoolCardsV49 === "function") renderLeftPoolCardsV49(false);
    await selectFocusStockV49(c, true);
  } else if (typeof registerDiagStocksBatchV49 === "function") {
    await registerDiagStocksBatchV49([{ code: c, name: String(name || c) }], false);
    if (typeof updateDetailBackBtnLabelV50 === "function") updateDetailBackBtnLabelV50();
  }
}

async function importShadowAccountToDiagV513(accIdx) {
  const st = window.__SHADOW_ARENA_CACHE;
  const acc = st && st.accounts && st.accounts[accIdx];
  if (!acc) return;
  const list = (acc.tomorrow_watchlist || []).map((w) => ({ code: w.code, name: w.name || w.code }));
  if (!list.length) return showToast("⚠️ 该影子账户当前暂无候选股", "warn", 2200);
  window.__RETURN_TO_SHADOW_MODAL = null;
  closeModal("shadowArenaModal");
  V49.masterPool = "SHADOW";
  V49.subCond = "SHD_" + Number(accIdx || 0);
  if (typeof renderFilterCabinCountsV49 === "function") renderFilterCabinCountsV49();
  if (typeof renderLeftPoolCardsV49 === "function") renderLeftPoolCardsV49(false);
  openHomePageV50(false);
  showToast(`⚔️ 已切到主界面【${esc(acc.name)}】(${list.length}只)，点击任意卡片看详情后可直返本池`, "info", 2800);
}

function renderShadowArenaBodyV513() {
  const bodyEl = document.getElementById("shadowArenaBody");
  if (!bodyEl) return;
  const st = window.__SHADOW_ARENA_CACHE;
  if (!st || !Array.isArray(st.accounts) || !st.accounts.length) return;
  const accs = st.accounts;
  const quotes = window.__SHADOW_ARENA_QUOTES || {};
  const tab = window.__SHADOW_ARENA_TAB || "picks";

  if (tab === "rank") {
    let rowsHtml = accs.map((a, idx) => {
      const s = a.summary || {};
      const retCls = Number(s.tot_ret_pct || 0) >= 0 ? "color:var(--up);font-weight:800;" : "color:var(--dn);font-weight:800;";
      const badge = a.mode === "live_paper"
        ? `<span style="background:rgba(248,207,92,0.18);color:var(--gold);padding:1px 5px;border-radius:4px;font-size:10px;margin-right:4px;">🧪仅模拟·暂勿实盘</span>`
        : (a.mode === "avoid_alert"
          ? `<span style="background:rgba(239,68,68,0.2);color:#fca5a5;padding:1px 5px;border-radius:4px;font-size:10px;margin-right:4px;">🚫绝对禁买</span>`
          : `<span style="background:rgba(148,163,184,0.18);color:var(--txt-2);padding:1px 5px;border-radius:4px;font-size:10px;margin-right:4px;">👀只看不买</span>`);
      return `<tr style="border-bottom:1px solid var(--border-sub);cursor:pointer;" onclick="window.__SHADOW_ARENA_ACC_IDX=${idx};switchShadowArenaTabV513('picks');">
        <td style="padding:7px 4px;">${badge}<b>${esc(a.name)}</b></td>
        <td style="padding:7px 4px;text-align:right;">${Number(s.equity || 100000).toFixed(0)}</td>
        <td style="padding:7px 4px;text-align:right;${retCls}">${Number(s.tot_ret_pct || 0) >= 0 ? "+" : ""}${Number(s.tot_ret_pct || 0).toFixed(2)}%</td>
        <td style="padding:7px 4px;text-align:right;color:var(--dn);">${Number(s.max_dd_pct || 0).toFixed(2)}%</td>
        <td style="padding:7px 4px;text-align:right;">${Number(s.closed_trades || 0)}笔 / ${Number(s.win_rate_pct || 0).toFixed(0)}%</td>
        <td style="padding:7px 4px;text-align:right;">${Number(s.pf || 0).toFixed(2)}</td>
        <td style="padding:7px 4px;text-align:right;">${Number(s.open_count || 0)}持 / ${(a.tomorrow_watchlist || []).length}选</td>
      </tr>`;
    }).join("");
    bodyEl.innerHTML = `
      <div style="overflow-x:auto;margin-bottom:10px;">
        <table style="width:100%;border-collapse:collapse;font-size:11.5px;">
          <thead>
            <tr style="border-bottom:1px solid var(--border);color:var(--txt-3);text-align:right;">
              <th style="text-align:left;padding:6px 4px;">模拟账户（点击直达选股池）</th>
              <th style="padding:6px 4px;">净值</th>
              <th style="padding:6px 4px;">累计收益</th>
              <th style="padding:6px 4px;">最大回撤</th>
              <th style="padding:6px 4px;">笔数/胜率</th>
              <th style="padding:6px 4px;">PF</th>
              <th style="padding:6px 4px;">在持/候选</th>
            </tr>
          </thead>
          <tbody>${rowsHtml}</tbody>
        </table>
      </div>
      <div style="border:1px solid var(--border-sub);border-radius:10px;overflow:hidden;background:var(--inset);padding:6px;">
        <div style="font-size:11px;color:var(--txt-3);margin-bottom:4px;">📈 6大资金相态 × 💥双击起爆模拟净值与避雷统计图（每日 15:50 自动刷新）</div>
        <img src="./shadow_arena_chart.png?t=${Date.now()}" alt="影子擂台净值对照图" style="width:100%;height:auto;border-radius:6px;display:block;" onerror="this.style.display='none'">
      </div>`;
    return;
  }

  if (tab === "holdings") {
    const blocks = accs.map((a) => {
      const s = a.summary || {};
      const ops = a.open_positions || [];
      const cls = (a.recent_closed || []).slice(-5).reverse();
      const opHtml = ops.length ? ops.map((p) => {
        const q = quotes[p.code] || null;
        const livePx = (q && Number(q.price) > 0) ? Number(q.price) : Number(p.last_px || 0);
        const liveFlt = (livePx > 0 && Number(p.buy_px) > 0) ? ((livePx / Number(p.buy_px) - 1) * 100 - 0.8) : Number(p.float_pct || 0);
        const fc = liveFlt >= 0 ? "color:var(--up);" : "color:var(--dn);";
        return `<div style="display:flex;justify-content:space-between;align-items:center;padding:6px 8px;background:var(--card-2);border-radius:8px;margin-top:5px;gap:8px;flex-wrap:wrap;">
          <div>
            <b>${esc(p.name)}</b> <span style="color:var(--txt-3);">${esc(p.code)}</span>
            <span style="font-size:10.5px;color:var(--gold);margin-left:4px;">${esc(p.track)}</span>
            <div style="font-size:11px;color:var(--txt-3);margin-top:2px;">买日 ${esc(p.buy_date)} ｜ 买价 ${Number(p.buy_px).toFixed(2)} ｜ 现价 ${livePx.toFixed(2)} ｜ 持${Number(p.hold_days || 0)}天 ｜ 止损 ${Number(p.stop_px || 0).toFixed(2)} / +4.0% ${Number(p.tp_half_px || 0).toFixed(2)} / +7% ${Number(p.tp_full_px || 0).toFixed(2)}</div>
          </div>
          <div style="display:flex;align-items:center;gap:8px;">
            <span style="font-weight:800;${fc}">${liveFlt >= 0 ? "+" : ""}${liveFlt.toFixed(2)}%</span>
            <button type="button" class="t-btn" onclick="inspectShadowStockV513('${esc(p.code)}','${esc(p.name)}')">🔍看诊</button>
          </div>
        </div>`;
      }).join("") : `<div style="font-size:11px;color:var(--txt-3);margin-top:4px;">当前空仓</div>`;

      const clHtml = cls.length ? cls.map((t) => {
        const fc = Number(t.net_pct || 0) >= 0 ? "color:var(--up);" : "color:var(--dn);";
        return `<div style="display:flex;justify-content:space-between;font-size:11px;padding:3px 0;border-bottom:1px dashed var(--border-sub);gap:6px;">
          <span>${esc(t.buy_date)}→${esc(t.sell_date)} <b>${esc(t.name)}</b>(${esc(t.code)}) · 持${Number(t.hold_days || 0)}天</span>
          <span><b style="${fc}">${Number(t.net_pct || 0) >= 0 ? "+" : ""}${Number(t.net_pct || 0).toFixed(2)}%</b> <span style="color:var(--txt-3);">(${esc(t.reason || "")})</span></span>
        </div>`;
      }).join("") : `<div style="font-size:11px;color:var(--txt-3);">暂无已平仓记录</div>`;

      return `<div style="border:1px solid var(--border-sub);border-radius:10px;padding:9px 10px;margin-bottom:9px;background:var(--inset);">
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;">
          <b>${esc(a.name)}</b>
          <span style="font-size:11px;color:var(--txt-2);">累计 <b>${Number(s.tot_ret_pct || 0) >= 0 ? "+" : ""}${Number(s.tot_ret_pct || 0).toFixed(2)}%</b> ｜ 胜率 ${Number(s.win_rate_pct || 0).toFixed(0)}% ｜ PF ${Number(s.pf || 0).toFixed(2)}</span>
        </div>
        ${opHtml}
        <div style="margin-top:7px;padding-top:6px;border-top:1px solid var(--border-sub);">
          <div style="font-size:10.5px;color:var(--txt-3);margin-bottom:3px;">最近已平仓交割（最多展示近5笔）</div>
          ${clHtml}
        </div>
      </div>`;
    }).join("");
    bodyEl.innerHTML = blocks;
    return;
  }

  const curIdx = Math.max(0, Math.min(accs.length - 1, Number(window.__SHADOW_ARENA_ACC_IDX) || 0));
  const curAcc = accs[curIdx];
  const curSum = curAcc.summary || {};
  const pillsHtml = accs.map((a, idx) => {
    const active = idx === curIdx;
    const s = a.summary || {};
    const cnt = (a.tomorrow_watchlist || []).length;
    const isAvoid = a.mode === "avoid_alert";
    const isLive = a.mode === "live_paper";
    const stStyle = active
      ? (isAvoid ? "background:linear-gradient(135deg,#ef4444,#b91c1c);color:#fff;border-color:#f87171;font-weight:800;" : "background:var(--gold-grad);color:var(--gold-on);border-color:var(--gold);font-weight:800;")
      : (isAvoid ? "background:rgba(239,68,68,0.10);color:#fca5a5;border-color:rgba(239,68,68,0.32);" : "background:var(--card-2);color:var(--txt-2);border-color:var(--border-sub);");
    const extraTxt = isLive ? ` · ${Number(s.tot_ret_pct || 0) >= 0 ? "+" : ""}${Number(s.tot_ret_pct || 0).toFixed(1)}%` : "";
    return `<button type="button" onclick="selectShadowArenaAccountV513(${idx})" style="border:1px solid;border-radius:8px;padding:5px 8px;font-size:11px;cursor:pointer;${stStyle}">${esc(a.name)} (${cnt}只${extraTxt})</button>`;
  }).join("");

  const wl = curAcc.tomorrow_watchlist || [];
  let cardsHtml = "";
  if (curSum.m1_blocked_tomorrow) {
    cardsHtml = `<div style="padding:14px;border-radius:10px;background:rgba(239,68,68,0.12);border:1px solid rgba(239,68,68,0.4);color:#fca5a5;">🛑 触发 M1+ 连续 3 日高潮情绪总闸，明日按统一纪律禁开新仓。</div>`;
  } else if (!wl.length) {
    cardsHtml = `<div style="padding:18px;text-align:center;color:var(--txt-3);">今日【${esc(curAcc.name)}】无符合条件的新增候选股（空仓管住手即赚钱）。</div>`;
  } else {
    cardsHtml = wl.map((w, i) => {
      const q = quotes[w.code] || null;
      const livePx = q && Number(q.price) > 0 ? Number(q.price) : 0;
      const pc = Number(w.prev_close || (q && q.prevClose) || 0);
      const rawPct = q ? (q.chg != null ? q.chg : (q.pct != null ? q.pct : null)) : null;
      const livePct = (rawPct !== null && Number.isFinite(Number(rawPct)))
        ? Number(rawPct)
        : ((livePx > 0 && pc > 0) ? ((livePx / pc - 1) * 100) : null);
      const openPx = q && Number(q.open) > 0 ? Number(q.open) : 0;
      const loPx = Number(w.buy_lo_px || 0);
      const hiPx = Number(w.buy_hi_px || 0);
      let statusHtml = "";
      if (w.phase_type === "avoid" || curAcc.mode === "avoid_alert") {
        statusHtml = `<span style="font-size:10.5px;padding:2px 6px;border-radius:5px;background:rgba(239,68,68,0.22);color:#fca5a5;font-weight:800;">🚫 绝对禁买·避雷红牌</span>`;
      } else if (w.phase_type === "observe" || curAcc.mode === "observe_only") {
        statusHtml = `<span style="font-size:10.5px;padding:2px 6px;border-radius:5px;background:rgba(148,163,184,0.18);color:var(--txt-2);font-weight:700;">👀 只看不买·观察池</span>`;
      } else {
        statusHtml = `<span style="font-size:10.5px;padding:2px 6px;border-radius:5px;background:rgba(248,207,92,0.16);color:var(--gold);">🧪 模拟备战09:25买带</span>`;
        if (openPx > 0 && pc > 0 && Number.isFinite(Number(w.op_lo)) && Number.isFinite(Number(w.op_hi))) {
          const opPct = (openPx / pc - 1) * 100;
          if (opPct >= Number(w.op_lo) && opPct <= Number(w.op_hi)) {
            statusHtml = `<span style="font-size:10.5px;padding:2px 6px;border-radius:5px;background:rgba(34,229,139,0.22);color:#4ade80;font-weight:800;">🧪 开盘${opPct >= 0 ? "+" : ""}${opPct.toFixed(2)}%·模拟入带(暂勿实盘)</span>`;
          } else if (opPct > Number(w.op_hi)) {
            statusHtml = `<span style="font-size:10.5px;padding:2px 6px;border-radius:5px;background:rgba(239,68,68,0.18);color:#fca5a5;">🚫 开盘${opPct >= 0 ? "+" : ""}${opPct.toFixed(2)}%·超上沿弃买</span>`;
          } else {
            statusHtml = `<span style="font-size:10.5px;padding:2px 6px;border-radius:5px;background:rgba(251,191,36,0.16);color:var(--warn);">⚪ 开盘${opPct >= 0 ? "+" : ""}${opPct.toFixed(2)}%·低于下沿</span>`;
          }
        }
      }
      const pctSuffix = (livePct !== null && Number.isFinite(livePct)) ? ` (${livePct >= 0 ? "+" : ""}${livePct.toFixed(2)}%)` : "";
      const pctColor = (livePct !== null && livePct < 0) ? "var(--dn)" : "var(--up)";
      const liveTxt = livePx > 0
        ? `<span style="font-weight:800;color:${pctColor};">${livePx.toFixed(2)}${pctSuffix}</span>`
        : `<span style="color:var(--txt-3);">昨收 ${pc > 0 ? pc.toFixed(2) : "--"}</span>`;
      const bandPxTxt = (loPx > 0 && hiPx > 0) ? `买带价 <b>${loPx.toFixed(2)} ~ ${hiPx.toFixed(2)}</b>` : "";
      return `<div style="display:flex;justify-content:space-between;align-items:center;padding:8px 10px;border:1px solid var(--border-sub);border-radius:10px;background:var(--card-2);margin-bottom:7px;gap:8px;flex-wrap:wrap;">
        <div style="min-width:210px;flex:1;">
          <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;">
            <span style="color:var(--gold);font-weight:800;">#${i + 1}</span>
            <b style="font-size:13px;">${esc(w.name)}</b>
            <span style="color:var(--txt-3);font-family:monospace;">${esc(w.code)}</span>
            ${w.industry ? `<span style="font-size:10.5px;color:var(--txt-3);background:var(--inset);padding:1px 5px;border-radius:4px;">${esc(w.industry)}</span>` : ""}
            <span style="font-size:10.5px;color:var(--blue);background:rgba(56,189,248,0.12);padding:1px 5px;border-radius:4px;">${esc(w.track)}</span>
            ${statusHtml}
          </div>
          <div style="font-size:11px;color:var(--txt-2);margin-top:4px;">
            ${w.phase_type === "avoid"
              ? `<span style="color:#fca5a5;font-weight:700;">🚨 ${esc(w.avoid_reason || "避雷预警·建议回避")}</span>`
              : `买带 <b>${esc(w.buy_band || "")}</b> ${bandPxTxt ? "｜ " + bandPxTxt : ""}`}
            ${w.fund_score != null ? ` ｜ 资金<b>${Number(w.fund_score).toFixed(1)}</b>/5 · ${esc(w.trend_stage || "")} · ${esc(w.mtf || "")}` : (w.meta ? ` ｜ ${esc(w.meta)}` : "")}
          </div>
          ${Array.isArray(w.signals_today) && w.signals_today.length ? `<div style="display:flex;flex-wrap:wrap;gap:4px;margin-top:4px;">${w.signals_today.map((sg) => `<span style="font-size:10px;padding:1px 5px;border-radius:4px;border:1px solid ${String(sg).includes("卖") || String(sg).includes("空") ? "rgba(34,229,139,0.55);color:#4ade80;background:rgba(34,229,139,0.10)" : "rgba(255,77,90,0.55);color:#fda4af;background:rgba(255,77,90,0.12)"};">${esc(sg)}</span>`).join("")}</div>` : ""}
        </div>
        <div style="display:flex;align-items:center;gap:8px;">
          <div style="text-align:right;font-size:12px;">${liveTxt}</div>
          <button type="button" class="t-btn" onclick="inspectShadowStockV513('${esc(w.code)}','${esc(w.name)}')">🔍看诊</button>
        </div>
      </div>`;
    }).join("");
  }

  bodyEl.innerHTML = `
    <div style="display:flex;flex-wrap:wrap;gap:6px;margin-bottom:10px;">${pillsHtml}</div>
    <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;padding:7px 10px;border-radius:9px;background:var(--inset);border:1px solid var(--border);margin-bottom:9px;">
      <div style="font-size:11.5px;line-height:1.5;">
        <b>${esc(curAcc.name)}</b> ${curAcc.badge ? `<span style="font-size:10px;padding:1px 6px;border-radius:4px;margin-left:4px;background:${curAcc.mode === "avoid_alert" ? "rgba(239,68,68,0.2);color:#fca5a5" : (curAcc.mode === "live_paper" ? "rgba(248,207,92,0.2);color:var(--gold)" : "rgba(148,163,184,0.2);color:var(--txt-2)")};">${esc(curAcc.badge)}</span>` : ""}
        ${curAcc.mode === "live_paper"
          ? ` ｜ 累计 <b style="color:${Number(curSum.tot_ret_pct || 0) >= 0 ? "var(--up)" : "var(--dn)"};">${Number(curSum.tot_ret_pct || 0) >= 0 ? "+" : ""}${Number(curSum.tot_ret_pct || 0).toFixed(2)}%</b> ｜ 回撤 ${Number(curSum.max_dd_pct || 0).toFixed(2)}% ｜ 胜率 ${Number(curSum.win_rate_pct || 0).toFixed(0)}% ｜ PF ${Number(curSum.pf || 0).toFixed(2)}<div style="font-size:10.8px;color:#fbbf24;margin-top:2px;">⚠️ 权限标注：唯一允许影子模拟开仓（近3月模拟回撤偏大，当前仅作测试验证，暂勿真钱跟买）。</div>`
          : (curAcc.desc ? `<div style="font-size:10.8px;color:var(--txt-3);margin-top:2px;">${esc(curAcc.desc)}</div>` : "")}
      </div>
      <button type="button" class="t-btn" onclick="importShadowAccountToDiagV513(${curIdx})">📥 切到主页面浏览该池</button>
    </div>
    ${cardsHtml}`;
}

function computeLocalPhasePanoramaV515(code) {
  const c = normalizeCode6(code);
  const kc = (V49 && V49.klineCache && V49.klineCache[c] && Array.isArray(V49.klineCache[c].bars)) ? V49.klineCache[c].bars : [];
  if (kc.length < 20) return null;
  const qt = (V49 && V49.liveQt && V49.liveQt[c]) || {};
  const n = kc.length;
  const closes = kc.map(b => Number(b[2] || 0));
  const highs = kc.map(b => Number(b[3] || 0));
  const lows = kc.map(b => Number(b[4] || 0));
  const vols = kc.map(b => Number(b[5] || 0));
  const lastC = Number(qt.price || closes[n - 1] || 0);
  const prevC = Number(qt.prevClose || closes[n - 2] || lastC);
  const ma = (arr, p, endIdx) => {
    const s = Math.max(0, endIdx - p + 1);
    let sum = 0, cnt = 0;
    for (let i = s; i <= endIdx; i++) { sum += arr[i]; cnt++; }
    return cnt > 0 ? sum / cnt : 0;
  };
  const ma5 = ma(closes, 5, n - 1);
  const ma10 = ma(closes, 10, n - 1);
  const ma20 = ma(closes, 20, n - 1);
  const ma60 = ma(closes, 60, n - 1);
  const ma20Prev = ma(closes, 20, Math.max(0, n - 6));
  const v5 = ma(vols, 5, n - 1);
  const v20 = ma(vols, 20, n - 1);
  const sup20 = Math.min(...lows.slice(-20));
  const _ucPan = (typeof getUnifiedChipAndResV51 === "function") ? getUnifiedChipAndResV51(c) : null;
  const res20 = (_ucPan && _ucPan.resPx > 0) ? _ucPan.resPx : Math.max(...highs.slice(-20));
  const ret3 = n >= 4 && closes[n - 4] > 0 ? (lastC - closes[n - 4]) / closes[n - 4] : 0;
  const ret1 = prevC > 0 ? (lastC - prevC) / prevC : 0;
  const vr = v20 > 0 ? (vols[n - 1] / v20) : 1.0;

  // 多周期共振 (日/周/月)
  const dayBull = lastC >= ma5 && ma5 >= ma10;
  const wkBull = lastC >= ma20 && ma20 >= ma20Prev * 0.995;
  const moBull = lastC >= ma60;
  const mtf = `${moBull ? "月多" : "月空"} ${wkBull ? "周多" : "周空"} ${dayBull ? "日多" : "日空"}`;

  // 趋势 6 阶段定位
  let trend_stage = "⑥关注";
  if (lastC >= ma5 && ma5 >= ma10 && ma10 >= ma20 && ret3 >= 0.03) trend_stage = "②上涨";
  else if (lastC >= ma20 && ret3 >= 0.01 && vr >= 1.1) trend_stage = "①吸拉";
  else if (lastC >= ma20 && ret1 < -0.02 && vr >= 1.5) trend_stage = "③兑现";
  else if (lastC < ma10 && lastC >= ma20 * 0.97 && ret3 < 0) trend_stage = "④派落";
  else if (lastC < ma20 && ma5 < ma20) trend_stage = "⑤下跌";

  // 资金与承接估算
  const mingW = Number(qt.mingWan || qt.mainNetWan || 0);
  const darkW = Number(qt.calDarkWan || (V49.darkInflowMap && V49.darkInflowMap[c] && V49.darkInflowMap[c].calDarkWan) || 0);
  const fundRaw = 2.5 + (mingW > 0 ? 1.0 : (mingW < 0 ? -0.8 : 0)) + (darkW > 0 ? 1.0 : (darkW < 0 ? -0.8 : 0)) + (dayBull ? 0.5 : -0.3);
  const fund_score = Math.max(0, Math.min(5, Number(fundRaw.toFixed(1))));
  const control_lvl = (fund_score >= 4.0 && wkBull) ? "高度" : (fund_score >= 2.8 ? "中度" : "偏散");
  const cp = Number(Math.max(0.2, Math.min(9.9, (v5 / Math.max(1, v20)) * (lastC >= ma10 ? 3.8 : 1.8))).toFixed(2));
  const eps_i = Number(Math.max(0.05, Math.min(2.5, (res20 > lastC ? (res20 - lastC) / Math.max(0.01, lastC) * 4.0 : 0.25))).toFixed(2));

  // 相态归类
  let phase_id = "neutral", phase = "⚪中性观察", phase_type = "neutral", avoid_reason = "";
  if (ret1 < -0.035 && vr >= 1.8 && lastC < ma10) {
    phase_id = "cashout"; phase = "🔴放量派发"; phase_type = "avoid"; avoid_reason = "放量下跌跌破短期均线，警惕资金派发";
  } else if (!moBull && !wkBull && ret3 < -0.04) {
    phase_id = "frog"; phase = "🟠阴跌走弱"; phase_type = "avoid"; avoid_reason = "月周均空头排列且近3日持续走弱，暂勿接飞刀";
  } else if (dayBull && wkBull && fund_score >= 3.5 && ret1 >= 0.015) {
    phase_id = "burst"; phase = "🔥多头起势"; phase_type = "buy";
  } else if (wkBull && fund_score >= 3.2) {
    phase_id = "observe"; phase = "🔵蓄势承接"; phase_type = "observe";
  }

  const signals_today = [];
  if (ma5 >= ma10 && ma10 >= ma20) signals_today.push({ t: "多头排列", k: "buy" });
  if (v5 >= v20 * 1.15) signals_today.push({ t: "量多头", k: "buy" });
  if (lastC >= ma5 && closes[n - 2] < ma5) signals_today.push({ t: "MA买入", k: "buy" });
  if (mingW > 500 && darkW > 0) signals_today.push({ t: "明暗双正", k: "buy" });
  if (ret1 < -0.02 && vr >= 1.5) signals_today.push({ t: "放量走弱", k: "sell" });
  if (lastC < ma20 && closes[n - 2] >= ma20) signals_today.push({ t: "破20日线", k: "sell" });

  return {
    phase_id, phase, phase_type, avoid_reason, trend_stage,
    fund_score, control_lvl, mtf,
    support: Number(sup20.toFixed(2)),
    resistance: Number(res20.toFixed(2)),
    ep3: Number(ret3.toFixed(3)),
    eps_i, cp,
    signals_today, signals_3d: [],
    _isRealtimeLocal: true
  };
}

function renderPhasePanoramaCardV513(code) {
  const box = document.getElementById("rdPhasePanoramaCardV513");
  if (!box) return;
  const c = normalizeCode6(code || (V49 && V49.focusCode));
  const st = window.__SHADOW_ARENA_CACHE;
  const _schP = (typeof getPickAndPrepScheduleV51 === "function") ? getPickAndPrepScheduleV51() : null;
  const _stDate = String((st && st.last_date) || "").slice(0, 10);
  const _stIsStale = Boolean(_stDate && _schP && _schP.pickYmd && _stDate < _schP.pickYmd);
  const _remotePano = (st && st.phase_panorama && c) ? st.phase_panorama[c] : null;
  const _localPano = computeLocalPhasePanoramaV515(c);
  const pano = _stIsStale ? (_localPano || _remotePano) : (_remotePano || _localPano);
  const _showStaleDateTag = Boolean(!pano?._isRealtimeLocal && _stIsStale && _stDate);
  if (!pano) {
    box.innerHTML = c ? `<div style="padding:8px 11px;border-radius:10px;background:rgba(12,15,23,0.75);border:1px solid var(--border-sub);font-size:11px;color:var(--txt-3);">🧭 趋势全景 & 资金相态：正在拉取 ${esc(c)} 日线实时合成中…</div>` : "";
    return;
  }
  const isAvoid = pano.phase_type === "avoid";
  const isBuy = pano.phase_type === "buy";
  const borderCol = isAvoid ? "rgba(239,68,68,0.52)" : (isBuy ? "rgba(248,207,92,0.48)" : "rgba(148,163,184,0.26)");
  const badgeBg = isAvoid ? "rgba(239,68,68,0.22);color:#fca5a5" : (isBuy ? "rgba(248,207,92,0.22);color:var(--gold)" : "rgba(56,189,248,0.16);color:#7dd3fc");
  const rawPerm = pano.phase_id === "burst"
    ? (pano._isRealtimeLocal ? `<span style="padding:2px 6px;border-radius:5px;font-size:10px;font-weight:700;background:rgba(56,189,248,0.14);color:#7dd3fc;border:1px solid rgba(56,189,248,0.32);">⚡实时日线全景</span>` : `<span style="padding:2px 6px;border-radius:5px;font-size:10px;font-weight:700;background:rgba(248,207,92,0.16);color:var(--gold);border:1px solid rgba(248,207,92,0.35);">🧪 仅模拟测试·暂勿实盘</span>`)
    : (pano.phase_type === "observe"
      ? `<span style="padding:2px 6px;border-radius:5px;font-size:10px;font-weight:700;background:rgba(148,163,184,0.16);color:var(--txt-2);border:1px solid rgba(148,163,184,0.3);">👀 只看不买·观察池</span>`
      : (pano.phase_id === "trap" || pano.phase_id === "cashout"
        ? `<span style="padding:2px 6px;border-radius:5px;font-size:10px;font-weight:800;background:rgba(239,68,68,0.24);color:#fecaca;border:1px solid rgba(239,68,68,0.5);">🚫 绝对禁买·持仓逃命</span>`
        : (pano.phase_id === "frog"
          ? `<span style="padding:2px 6px;border-radius:5px;font-size:10px;font-weight:700;background:rgba(239,68,68,0.16);color:#fca5a5;border:1px solid rgba(239,68,68,0.38);">🚫 禁买·慢跌避雷</span>`
          : (String(pano.phase || "").includes("中性观察") ? (pano._isRealtimeLocal ? `<span style="padding:2px 6px;border-radius:5px;font-size:10px;background:rgba(56,189,248,0.12);color:#7dd3fc;">⚡实时日线全景</span>` : "") : `<span style="padding:2px 6px;border-radius:5px;font-size:10px;background:rgba(148,163,184,0.12);color:var(--txt-3);">⚪ 中性观察</span>`))));
  const permTag = rawPerm;
  const stages = ["①吸拉", "②上涨", "③兑现", "④派落", "⑤下跌", "⑥关注"];
  const stageHtml = stages.map((sg) => {
    const on = sg === pano.trend_stage;
    const cls = on
      ? (isAvoid ? "border:1px solid #f87171;background:rgba(239,68,68,0.22);color:#fecaca;font-weight:800;" : "border:1px solid var(--gold);background:rgba(248,207,92,0.18);color:var(--gold);font-weight:800;")
      : "border:1px solid var(--border-sub);background:rgba(255,255,255,0.02);color:var(--txt-3);";
    return `<span style="padding:3px 6px;border-radius:6px;font-size:10.5px;text-align:center;${cls}">${sg}</span>`;
  }).join("");

  const _normTechSigV5117 = (raw) => String(raw || "")
    .replace(/BIAS买入/g, "BIAS超跌").replace(/BIAS卖出/g, "BIAS偏高")
    .replace(/MA买入/g, "均线金叉").replace(/MA卖出/g, "均线转弱")
    .replace(/SAR买入/g, "SAR转强").replace(/SAR卖出/g, "SAR转弱")
    .replace(/KDJ买入/g, "KDJ低位").replace(/KDJ卖出/g, "KDJ超买")
    .replace(/MACD买入/g, "MACD金叉").replace(/MACD卖出/g, "MACD死叉")
    .replace(/RSI买入/g, "RSI超卖").replace(/RSI卖出/g, "RSI超买")
    .replace(/BOLL买入/g, "布林下沿").replace(/BOLL卖出/g, "布林触顶")
    .replace(/CCI买入/g, "CCI低位").replace(/CCI卖出/g, "CCI过热");
  const sigTodayHtml = (pano.signals_today || []).map((s) => {
    const isSell = s.k === "sell";
    return `<span style="font-size:10.5px;padding:2px 6px;border-radius:5px;font-weight:700;border:1px solid ${isSell ? "#22e58b;color:#4ade80;background:rgba(34,229,139,0.14)" : "#ff4d5a;color:#fda4af;background:rgba(255,77,90,0.16)"};">${esc(_normTechSigV5117(s.t))}</span>`;
  }).join("");
  const sig3dHtml = (pano.signals_3d || []).map((s) => {
    const isSell = s.k === "sell";
    return `<span style="font-size:10px;padding:2px 6px;border-radius:5px;border:1px dashed ${isSell ? "rgba(34,229,139,0.55);color:#86efac" : "rgba(255,77,90,0.55);color:#fda4af"};">${esc(_normTechSigV5117(s.t))}</span>`;
  }).join("");

  const avoidBanner = isAvoid && pano.avoid_reason
    ? `<div style="margin-top:6px;padding:6px 8px;border-radius:7px;background:rgba(239,68,68,0.16);border:1px solid rgba(239,68,68,0.45);color:#fecaca;font-size:11px;font-weight:700;">🚨 避雷提醒：${esc(pano.avoid_reason)}</div>`
    : "";

  box.innerHTML = `
    <details style="padding:7px 11px;border-radius:10px;background:rgba(12,15,23,0.84);border:1px solid ${borderCol};font-size:11.5px;">
      <summary style="cursor:pointer;list-style:none;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;">
        <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;">
          <b style="color:var(--txt-2);">🧭 影子辅助因子（Ep3/SAR/RSI · 仅参考不参与下单）</b>
          <span style="padding:2px 7px;border-radius:6px;font-weight:800;font-size:10.8px;background:${badgeBg};">${esc(pano.phase)}</span>
          ${isAvoid ? `<span style="padding:2px 6px;border-radius:5px;font-size:10.5px;font-weight:800;background:rgba(239,68,68,0.18);color:#fca5a5;border:1px solid rgba(239,68,68,0.45);">🚨避雷提醒</span>` : ""}
          ${_showStaleDateTag ? `<span style="padding:2px 6px;border-radius:5px;font-size:10px;font-weight:700;background:rgba(245,158,11,0.16);color:var(--warn);border:1px solid rgba(245,158,11,0.38);">⚠️截至${esc(_stDate.slice(5))}收盘</span>` : ""}
        </div>
        <span style="font-size:10.6px;color:var(--txt-3);font-weight:700;">点击展开 ▾</span>
      </summary>
      <div style="margin-top:8px;padding-top:7px;border-top:1px solid var(--border-sub);">
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;">
          <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;">${permTag}</div>
          <div style="font-size:11px;color:var(--txt-2);">
            资金 <b style="color:var(--gold);">${Number(pano.fund_score || 0).toFixed(1)}</b>/5 · 控盘<b>${esc(pano.control_lvl || "--")}</b> · <b>${esc(pano.mtf || "")}</b>
          </div>
        </div>
        ${avoidBanner}
        <div style="display:grid;grid-template-columns:repeat(6,1fr);gap:4px;margin-top:7px;">${stageHtml}</div>
        <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:6px;margin-top:6px;font-size:10.8px;color:var(--txt-3);">
          <span>影子参考支撑 <b style="color:#4ade80;">${Number(pano.support || 0).toFixed(2)}</b> ｜ 影子参考压力 <b style="color:#fda4af;">${Number(pano.resistance || 0).toFixed(2)}</b>（实盘以主图 CYQ_V2 首压为准）</span>
          <span>Ep3: <b>${Number(pano.ep3 || 0) >= 0 ? "+" : ""}${Number(pano.ep3 || 0).toFixed(3)}</b> · 阻力ε: <b>${Number(pano.eps_i || 0).toFixed(2)}</b> · 承接Cp: <b>${Number(pano.cp || 0).toFixed(2)}</b></span>
        </div>
        <div style="margin-top:7px;padding-top:6px;border-top:1px solid var(--border-sub);">
          <div style="font-size:10.5px;color:var(--txt-3);margin-bottom:4px;">单项技术因子参考（实框=当日 / 虚框=近3日 · 最终买卖只看上方「买不买」总结论）：</div>
          <div style="display:flex;flex-wrap:wrap;gap:5px;">
            ${sigTodayHtml || `<span style="font-size:10.5px;color:var(--txt-3);">当日无实框触发</span>`}
            ${sig3dHtml}
          </div>
        </div>
      </div>
    </details>`;
}

/* ==================== 二、页内整合「📒 账本&复盘」三合一极速抽屉（永久账本改价/清测试单 + 昨选4时段&猎手结算 + 精品5日追踪） ==================== */
openLedgerDrawer = function (defaultTab) {
  if (defaultTab && ["journal", "settlement", "watch5d"].includes(defaultTab)) {
    V49.ledgerTab = defaultTab;
  }
  openModal("ledgerDrawerModal");
  switchLedgerTabV49(V49.ledgerTab);
};

async function switchLedgerTabV49(tab) {
  V49.ledgerTab = ["journal", "settlement", "watch5d"].includes(tab) ? tab : "journal";
  document.querySelectorAll("#ledgerDrawerModal [data-ldgtab]").forEach((b) => {
    b.classList.toggle("active", b.getAttribute("data-ldgtab") === V49.ledgerTab);
  });
  document.getElementById("ldgPaneJournal").style.display = V49.ledgerTab === "journal" ? "block" : "none";
  document.getElementById("ldgPaneSettlement").style.display = V49.ledgerTab === "settlement" ? "block" : "none";
  document.getElementById("ldgPaneWatch5d").style.display = V49.ledgerTab === "watch5d" ? "block" : "none";

  if (V49.ledgerTab === "journal") {
    renderLedgerDrawerBodyV49();
  } else if (V49.ledgerTab === "settlement") {
    await renderSettlementTabV49();
  } else if (V49.ledgerTab === "watch5d") {
    await renderWatch5dTabV49();
  }
}

/* 覆写升级 Tab 1：支持单笔改买入/卖出价/日期/测试标记重算、单笔删除、一键清理全部测试单 */
renderLedgerDrawerBodyV49 = function () {
  const kpiEl = document.getElementById("ledgerKpiSummary");
  const openEl = document.getElementById("ledgerOpenHoldBox");
  const closedEl = document.getElementById("ledgerClosedListBox");
  if (!kpiEl || !openEl || !closedEl) return;

  const realTrades = V49.ledgerList.filter(t => !t.is_test);
  const testCnt = V49.ledgerList.length - realTrades.length;
  const winCnt = realTrades.filter(t => Number(t.net_pct || 0) > 0).length;
  const winRate = realTrades.length ? ((winCnt / realTrades.length) * 100).toFixed(1) : "0.0";
  const sumNet = realTrades.reduce((s, t) => s + Number(t.net_pct || 0), 0);
  const avgNet = realTrades.length ? (sumNet / realTrades.length) : 0;
  const openCodes = Object.keys(V49.holdingsMap).filter(c => V49.holdingsMap[c] && !V49.holdingsMap[c].sold);

  kpiEl.innerHTML = `
    <div class="d5-item"><div style="font-size:10px;color:var(--txt-3);">当前在持</div><div style="font-size:15px;font-weight:900;color:var(--blue);">${openCodes.length} 只</div></div>
    <div class="d5-item"><div style="font-size:10px;color:var(--txt-3);">有效实盘交割</div><div style="font-size:15px;font-weight:900;">${realTrades.length} 笔${testCnt > 0 ? `<span style="font-size:10px;color:var(--warn);">(剔${testCnt}测试)</span>` : ""}</div></div>
    <div class="d5-item"><div style="font-size:10px;color:var(--txt-3);">实盘扣费胜率</div><div style="font-size:15px;font-weight:900;color:var(--gold);">${winRate}%</div></div>
    <div class="d5-item"><div style="font-size:10px;color:var(--txt-3);">均盈 / 累计净收益</div><div class="${sumNet >= 0 ? "up" : "dn"}" style="font-size:13.5px;font-weight:900;">${avgNet >= 0 ? "+" : ""}${avgNet.toFixed(2)}% / ${sumNet >= 0 ? "+" : ""}${sumNet.toFixed(1)}%</div></div>
  `;

  openEl.innerHTML = openCodes.length
    ? openCodes.map((c) => {
        const h = V49.holdingsMap[c];
        const hg = evalHoldingGuardV278(c, h, V49.liveQt[c], findRowByCodeV49(c));
        return `<div style="display:flex;justify-content:space-between;align-items:center;gap:8px;padding:7px 9px;background:var(--inset);border:1px solid var(--border-sub);border-radius:8px;margin-bottom:5px;font-size:12px;">
          <div onclick="closeModal('ledgerDrawerModal');selectFocusStockV49('${c}',true)" style="cursor:pointer;">
            <b>${esc(h.name)}</b> <span style="color:var(--txt-3);">${c}</span> · 成本 <b>${h.hold_cost}</b>
            <span class="${hg.pnlPct >= 0 ? "up" : "dn"}" style="font-weight:900;margin-left:6px;">${hg.pnlPct >= 0 ? "+" : ""}${hg.pnlPct.toFixed(2)}%</span>
            <span style="font-size:10.5px;color:var(--gold);margin-left:5px;">${esc(hg.badge)}</span>
          </div>
          <div style="display:flex;gap:5px;align-items:center;"><button type="button" class="pill-btn gold-act" onclick="closeModal('ledgerDrawerModal');openHoldEditModalForCurrent('${c}')">✏️改/平仓</button><button type="button" class="pill-btn" style="border-color:rgba(239,68,68,0.5);color:#fca5a5;" onclick="deleteHoldingDirectlyV564(event,'${c}',true)">🗑️删除</button></div>
        </div>`;
      }).join("")
    : `<div style="padding:12px;color:var(--txt-3);font-size:11.5px;background:var(--inset);border-radius:8px;display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;"><span>当前暂无实盘持仓股票</span><button type="button" class="pill-btn gold-act" onclick="closeModal('ledgerDrawerModal');openAddHoldingModalV564(event)">➕ 立即录入一笔持仓</button></div>`;

  if (!V49.ledgerList.length) {
    closedEl.innerHTML = `<div style="padding:16px;color:var(--txt-3);font-size:11.5px;text-align:center;">尚无平仓交割记录</div>`;
    return;
  }

  closedEl.innerHTML = V49.ledgerList.map((t, idx) => {
    const id = String(t.id || idx);
    const net = Number(t.net_pct || 0);
    const isEd = V49.editingLedgerId === id;
    const editBox = isEd ? `
      <div style="margin-top:7px;padding:8px;background:var(--card-2);border:1px solid var(--border);border-radius:8px;">
        <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(105px,1fr));gap:6px;margin-bottom:6px;">
          <div><div style="font-size:10px;color:var(--txt-3);">买入价</div><input type="number" step="0.001" id="edLdgBp" class="f-inp num" value="${Number(t.buy_price || 0)}"></div>
          <div><div style="font-size:10px;color:var(--txt-3);">卖出价</div><input type="number" step="0.001" id="edLdgSp" class="f-inp num" value="${Number(t.sell_price || 0)}"></div>
          <div><div style="font-size:10px;color:var(--txt-3);">买入日</div><input type="text" id="edLdgBd" class="f-inp num" value="${esc(t.buy_date || "")}"></div>
          <div><div style="font-size:10px;color:var(--txt-3);">卖出日</div><input type="text" id="edLdgSd" class="f-inp num" value="${esc(t.sell_date || "")}"></div>
        </div>
        <input type="text" id="edLdgNt" class="f-inp" value="${esc(t.note || "")}" placeholder="交割复盘备注" style="margin-bottom:6px;">
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;">
          <label style="display:inline-flex;align-items:center;gap:5px;font-size:11px;color:var(--warn);font-weight:800;cursor:pointer;">
            <input type="checkbox" id="edLdgTest" ${t.is_test ? "checked" : ""}> 🧪 测试单(不计入实盘胜率)
          </label>
          <div style="display:flex;gap:5px;">
            <button type="button" class="pill-btn" onclick="toggleEditLedgerItemV49('')">取消</button>
            <button type="button" class="pill-btn gold-act" onclick="saveEditedLedgerItemV49('${esc(id)}')">💾 保存重算同步</button>
          </div>
        </div>
      </div>` : "";

    return `<div style="padding:7px 8px;border-bottom:1px solid var(--border-sub);font-size:11.5px;">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
        <div onclick="closeModal('ledgerDrawerModal');selectFocusStockV49('${esc(t.code)}',true)" style="cursor:pointer;">
          <b>${esc(t.name || t.code)}</b> <span style="color:var(--txt-3);">${esc(t.code)}</span>
          ${t.is_test ? `<span style="color:var(--warn);font-size:10px;font-weight:900;">[🧪测试单]</span>` : ""}
          <div style="font-size:10.3px;color:var(--txt-3);">${esc(t.buy_date || "")} 买${t.buy_price} → ${esc(t.sell_date || "")} 卖${t.sell_price} · ${esc(t.note || "")}</div>
        </div>
        <div style="display:flex;align-items:center;gap:6px;">
          <span class="${net >= 0 ? "up" : "dn"}" style="font-weight:900;font-size:13px;">${net >= 0 ? "+" : ""}${net.toFixed(2)}%</span>
          <button type="button" class="pill-btn" onclick="toggleEditLedgerItemV49('${esc(id)}')">✏️改价</button>
          <button type="button" class="pill-btn" onclick="deleteSingleLedgerItemV49('${esc(id)}')" title="删除该记录">🗑️</button>
        </div>
      </div>
      ${editBox}
    </div>`;
  }).join("");
};

function toggleEditLedgerItemV49(id) {
  V49.editingLedgerId = (V49.editingLedgerId === id) ? "" : String(id || "");
  renderLedgerDrawerBodyV49();
}

function saveEditedLedgerItemV49(id) {
  const item = V49.ledgerList.find((t, idx) => String(t.id || idx) === String(id));
  if (!item) return;
  const bp = Number(document.getElementById("edLdgBp").value);
  const sp = Number(document.getElementById("edLdgSp").value);
  if (!(bp > 0) || !(sp > 0)) return showToast("⚠️ 买入价与卖出价必须大于0", "warn");
  item.buy_price = Number(bp.toFixed(3));
  item.sell_price = Number(sp.toFixed(3));
  item.buy_date = String(document.getElementById("edLdgBd").value || item.buy_date || "").trim();
  item.sell_date = String(document.getElementById("edLdgSd").value || item.sell_date || "").trim();
  item.note = String(document.getElementById("edLdgNt").value || "").trim();
  item.is_test = Boolean(document.getElementById("edLdgTest").checked);
  const gross = Number((((item.sell_price - item.buy_price) / item.buy_price) * 100).toFixed(2));
  item.gross_pct = gross;
  item.net_pct = Number((gross - 0.20).toFixed(2));
  V49.editingLedgerId = "";
  persistLocalHoldingsAndLedgerV49();
  renderLedgerDrawerBodyV49();
  showToast(`✅ 已重算 ${esc(item.name)} 净收益 ${item.net_pct >= 0 ? "+" : ""}${item.net_pct.toFixed(2)}%`, "info", 2400);
  atomicPushThreeLedgersToGithubV49(`chore(ledger): 修正交割记录 ${item.code}`);
}

function deleteSingleLedgerItemV49(id) {
  const before = V49.ledgerList.length;
  V49.ledgerList = V49.ledgerList.filter((t, idx) => String(t.id || idx) !== String(id));
  if (V49.ledgerList.length === before) return;
  persistLocalHoldingsAndLedgerV49();
  renderLedgerDrawerBodyV49();
  showToast("🗑️ 已删除该条交割记录", "info", 2000);
  atomicPushThreeLedgersToGithubV49("chore(ledger): 删除误录交割记录");
}

function purgeAllTestLedgerItemsV49() {
  const testCnt = V49.ledgerList.filter(t => Boolean(t.is_test)).length;
  if (!testCnt) return showToast("当前账本纯净，无测试单需清理", "info", 2000);
  V49.ledgerList = V49.ledgerList.filter(t => !t.is_test);
  persistLocalHoldingsAndLedgerV49();
  renderLedgerDrawerBodyV49();
  showToast(`🧹 已一键清理 ${testCnt} 笔测试单（实盘交割记录100%受保护）`, "info", 2600);
  atomicPushThreeLedgersToGithubV49(`chore(ledger): 一键清理${testCnt}笔测试单`);
}

/* Tab 2：📊 昨选 4 时段动态结算 & 今日猎手命中溢价自检 */
async function renderSettlementTabV49() {
  const box = document.getElementById("settlementBodyBox");
  if (!box) return;
  if (!V49.dailyReviewCache) {
    try {
      const r = await fetchWithTimeoutV5124(`./daily_review_latest.json?_=${Date.now()}`, { cache: "no-store" }, 5000);
      if (r.ok) V49.dailyReviewCache = await r.json();
    } catch (_) {}
  }

  // 1) 昨选 T+1 四时段结算 (09:25 竞价开盘 / 10:15 P1锁窗 / 10:30 P2·P3锁窗 / 现价·收盘终审)
  const t1Rows = (STATE.rows || []).filter(r => r && r.code && detectCohortV49(r) === "T1_TODAY");
  const revRows = (V49.dailyReviewCache && Array.isArray(V49.dailyReviewCache.rows)) ? V49.dailyReviewCache.rows : [];

  let t1Html = "";
  if (t1Rows.length > 0) {
    t1Html = t1Rows.map((r) => {
      const c = normalizeCode6(r.code);
      const qt = V49.liveQt[c] || {};
      const baseC = Number(r.fl_signal_close || r.sys2_signal_close || r.prev_close || qt.prevClose || 0);
      const openPx = Number(qt.open || r.day_open || 0);
      const hiPx = Number(qt.high || r.day_high || 0);
      const curPx = Number(qt.price || r.price || 0);
      const openPct = (baseC > 0 && openPx > 0) ? ((openPx - baseC) / baseC) * 100 : Number(r.day_open_pct || 0);
      const hiPct = (baseC > 0 && hiPx > 0) ? ((hiPx - baseC) / baseC) * 100 : 0;
      const curPct = (baseC > 0 && curPx > 0) ? ((curPx - baseC) / baseC) * 100 : Number(qt.chg || 0);
      const lineKey = detectThreeLineKeyV49(r) || "P2_GAP_K3";
      const tb = THREE_LINE_BENCHMARKS_SSOT[lineKey] || THREE_LINE_BENCHMARKS_SSOT.P2_GAP_K3;
      const in0925Band = openPct >= tb.buyLo && openPct <= tb.buyHi + 0.3;
      const estPnlFromOpen = (in0925Band && openPx > 0 && curPx > 0) ? (((curPx - openPx) / openPx) * 100) : null;

      return `<div style="padding:8px 10px;background:var(--inset);border:1px solid var(--border-sub);border-radius:9px;cursor:pointer;" onclick="closeModal('ledgerDrawerModal');selectFocusStockV49('${c}',true)">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap;">
          <div><b>${esc(r.name)}</b> <span style="color:var(--txt-3);">${c}</span> · <span style="color:var(--gold);">${tb.shortCn}</span></div>
          <span class="bdg ${in0925Band ? "gold-b" : ""}">${in0925Band ? "✅09:25竞价精准入带" : `⚪开盘${openPct >= 0 ? "+" : ""}${openPct.toFixed(2)}%未进带`}</span>
        </div>
        <div class="d5-badge-row" style="margin-top:6px;">
          <span class="d5-cell">①09:25开: <b>${openPx > 0 ? openPx.toFixed(2) : "--"}</b>(${openPct >= 0 ? "+" : ""}${openPct.toFixed(2)}%)</span>
          <span class="d5-cell">②${tb.cutoffHm}锁窗: <b>${in0925Band ? "有效成交" : "纪律弃接"}</b></span>
          <span class="d5-cell">③日内最高: <b class="up">${hiPx > 0 ? hiPx.toFixed(2) : "--"}(+${hiPct.toFixed(2)}%)</b></span>
          <span class="d5-cell">④现价终审: <b class="${curPct >= 0 ? "up" : "dn"}">${curPx > 0 ? curPx.toFixed(2) : "--"}(${estPnlFromOpen !== null ? "浮盈" + (estPnlFromOpen >= 0 ? "+" : "") + estPnlFromOpen.toFixed(2) + "%" : curPct.toFixed(2) + "%"})</b></span>
        </div>
      </div>`;
    }).join("");
  } else if (revRows.length > 0) {
    t1Html = revRows.map((rr) => `
      <div style="padding:8px 10px;background:var(--inset);border:1px solid var(--border-sub);border-radius:9px;cursor:pointer;" onclick="closeModal('ledgerDrawerModal');selectFocusStockV49('${esc(rr.code)}',true)">
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <span><b>${esc(rr.name)}</b> (${esc(rr.code)}) · <span style="color:var(--gold);">${esc(rr.strategy_line || "")}</span></span>
          <span>${esc(rr.hit_label || "")}</span>
        </div>
        <div style="font-size:11px;color:var(--txt-2);margin-top:4px;">09:25开 ${rr.open_px}(${rr.open_pct}%) ｜ 最高 ${rr.high_px}(+${rr.high_pct}%) ｜ 收盘 ${rr.close_px} ｜ ${esc(rr.review_note || "")}</div>
      </div>
    `).join("");
  } else {
    t1Html = `<div style="padding:12px;color:var(--txt-3);font-size:11.5px;background:var(--inset);border-radius:8px;">今日暂无昨选 T+1 待结算标的</div>`;
  }

  // 2) 今日盘中猎手命中溢价自检汇总
  const hCodes = Object.keys(V49.hunterArchive);
  let premSum = 0, premWin = 0, premCnt = 0;
  const hCards = hCodes.map((c) => {
    const rec = V49.hunterArchive[c];
    const pObj = (rec.patterns && rec.patterns[rec.primaryKey]) || Object.values(rec.patterns || {})[0] || {};
    const hitPx = Number(pObj.hitPx || 0);
    const curPx = Number((V49.liveQt[c] && V49.liveQt[c].price) || hitPx);
    const prem = (hitPx > 0 && curPx > 0) ? (((curPx - hitPx) / hitPx) * 100) : 0;
    if (rec.primaryKey !== "PRE_COIL_WHISTLE" && hitPx > 0) {
      premCnt++;
      premSum += prem;
      if (prem >= 0) premWin++;
    }
    const bench = HUNTER_6Y_BENCHMARKS_SSOT[rec.primaryKey] || {};
    return `<div style="padding:7px 10px;background:var(--inset);border:1px solid var(--border-sub);border-radius:8px;display:flex;justify-content:space-between;align-items:center;cursor:pointer;" onclick="closeModal('ledgerDrawerModal');selectFocusStockV49('${c}',true)">
      <div>
        <span style="color:var(--gold);font-weight:900;">${esc(bench.shortCn || rec.primaryKey)}</span>
        <b>${esc(rec.name)}</b> (${c}) · <span style="font-size:10.8px;color:var(--txt-3);">${esc(pObj.hitHm || rec.lastHm)} 触发@${hitPx > 0 ? hitPx.toFixed(2) : "--"}</span>
      </div>
      <div class="${prem >= 0 ? "up" : "dn"}" style="font-weight:900;">溢价 ${prem >= 0 ? "+" : ""}${prem.toFixed(2)}%</div>
    </div>`;
  }).join("");

  const avgPremStr = premCnt > 0 ? `${(premSum / premCnt) >= 0 ? "+" : ""}${(premSum / premCnt).toFixed(2)}%` : "--%";
  const winPremStr = premCnt > 0 ? `${((premWin / premCnt) * 100).toFixed(1)}%` : "--%";

  box.innerHTML = `
    <div>
      <div style="font-size:12.4px;font-weight:900;color:var(--gold);margin-bottom:6px;">⏰ 一、昨选三线 T+1 四时段动态结算（09:25开盘 → 10:15/10:30锁窗 → 日内峰值 → 现价终审）</div>
      <div style="display:flex;flex-direction:column;gap:6px;">${t1Html}</div>
    </div>
    <div>
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;margin-bottom:6px;">
        <span style="font-size:12.4px;font-weight:900;color:var(--dn);">📡 二、今日盘中猎手命中溢价自检结算（共 ${hCodes.length} 只）</span>
        <span style="font-size:11.2px;font-weight:800;color:var(--txt-2);">触发后正溢价率: <b class="gold">${winPremStr}</b> ｜ 均溢价: <b class="up">${avgPremStr}</b></span>
      </div>
      <div style="display:flex;flex-direction:column;gap:5px;">
        ${hCards || `<div style="padding:12px;color:var(--txt-3);font-size:11.5px;background:var(--inset);border-radius:8px;">今日盘中暂无已触发的猎手记录（交易时段 6s/15s 双通道自动归档）</div>`}
      </div>
    </div>
  `;
}

/* Tab 3：🎯 精品股 D1~D5 五日滚动追踪（直读 docs/forward_payload.json / forward_5d_watch.json + 实时行情热叠） */
async function renderWatch5dTabV49() {
  const box = document.getElementById("watch5dBodyBox");
  if (!box) return;
  if (!V49.forwardPayloadCache) {
    try {
      const r = await fetchWithTimeoutV5124(`./forward_payload.json?_=${Date.now()}`, { cache: "no-store" }, 5000);
      if (r.ok) V49.forwardPayloadCache = await r.json();
    } catch (_) {}
    if (!V49.forwardPayloadCache && getPat()) {
      try {
        const wRaw = await ghGetTextRaw("forward_5d_watch.json");
        V49.forwardPayloadCache = { watch_db: JSON.parse(wRaw || "{}") };
      } catch (_) {}
    }
  }

  const wdb = (V49.forwardPayloadCache && V49.forwardPayloadCache.watch_db) || {};
  let active = Array.isArray(wdb.active) ? wdb.active.slice() : [];
  const stats = wdb.archived_stats || { total_done: 0, win_5d: 0, sum_5d_pct: 0 };

  // 若云端5日池尚未写入，自动以当前三线精品股构建实时 D1 视图兜底
  if (!active.length) {
    (STATE.rows || []).filter(r => detectThreeLineKeyV49(r)).forEach((r) => {
      const c = normalizeCode6(r.code);
      active.push({
        code: c, name: r.name, system: THREE_LINE_BENCHMARKS_SSOT[detectThreeLineKeyV49(r)].shortCn,
        entry_date: r.fl_signal_date || STATE.trade_date || getBjNow().ymd,
        entry_price: Number(r.fl_signal_close || r.price || 0),
        days: {}, cum_pct: 0, max_cum_pct: 0, last_price: Number(r.price || 0)
      });
    });
  }

  const doneN = Number(stats.total_done || 0);
  const win5Rate = doneN > 0 ? ((Number(stats.win_5d || 0) / doneN) * 100).toFixed(1) : "--";
  const avg5Pct = doneN > 0 ? (Number(stats.sum_5d_pct || 0) / doneN).toFixed(2) : "--";

  const cardsHtml = active.length ? active.map((rec) => {
    const c = normalizeCode6(rec.code);
    const qt = V49.liveQt[c] || {};
    const entryPx = Number(rec.entry_price || 0);
    const curPx = Number(qt.price || rec.last_price || entryPx);
    const cumPct = (entryPx > 0 && curPx > 0) ? (((curPx - entryPx) / entryPx) * 100) : Number(rec.cum_pct || 0);
    const dayKeys = Object.keys(rec.days || {}).sort().slice(0, 5);
    const dCells = [0, 1, 2, 3, 4].map((dIdx) => {
      const dk = dayKeys[dIdx];
      if (!dk) return `<span class="d5-cell" style="color:var(--txt-3);">D${dIdx + 1}: 待走</span>`;
      const dp = Number((rec.days[dk] && rec.days[dk].pct) || 0);
      return `<span class="d5-cell ${dp >= 0 ? "up" : "dn"}">D${dIdx + 1}: ${dp >= 0 ? "+" : ""}${dp.toFixed(1)}%</span>`;
    }).join("");

    return `<div style="padding:8px 10px;background:var(--inset);border:1px solid var(--border-sub);border-radius:9px;cursor:pointer;" onclick="closeModal('ledgerDrawerModal');selectFocusStockV49('${c}',true)">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap;">
        <div>
          <b>${esc(rec.name)}</b> <span style="color:var(--txt-3);">${c}</span>
          <span class="bdg gold-b" style="margin-left:4px;">${esc(rec.system || "精选三线")}</span>
          <span style="font-size:10.5px;color:var(--txt-3);margin-left:4px;">入选 ${esc(rec.entry_date)} @ ${entryPx > 0 ? entryPx.toFixed(2) : "--"}</span>
        </div>
        <div class="${cumPct >= 0 ? "up" : "dn"}" style="font-weight:900;font-size:13.5px;">累计 ${cumPct >= 0 ? "+" : ""}${cumPct.toFixed(2)}%</div>
      </div>
      <div class="d5-badge-row">${dCells}</div>
    </div>`;
  }).join("") : `<div style="padding:16px;text-align:center;color:var(--txt-3);font-size:11.5px;">当前暂无5日滚动追踪活跃标的</div>`;

  box.innerHTML = `
    <div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:7px;">
      <div class="d5-item"><div style="font-size:10px;color:var(--txt-3);">活跃追踪(满5日自动毕业)</div><div style="font-size:15px;font-weight:900;color:var(--blue);">${active.length} 只</div></div>
      <div class="d5-item"><div style="font-size:10px;color:var(--txt-3);">已满5日毕业胜率</div><div style="font-size:15px;font-weight:900;color:var(--gold);">${win5Rate}% (${doneN}只)</div></div>
      <div class="d5-item"><div style="font-size:10px;color:var(--txt-3);">5日毕业均收益</div><div style="font-size:15px;font-weight:900;" class="up">${avg5Pct}%</div></div>
    </div>
    <div style="display:flex;flex-direction:column;gap:6px;">${cardsHtml}</div>
  `;
}

/* ==================== 三、7套高定主题高亮 & 单文件原子升级导入（100% 物理保护个人持仓/账本/图标资产） ==================== */
function _syncActiveSkinButtonsV49() {
  const cur = document.documentElement.getAttribute("data-theme") || "obsidian_gold";
  document.querySelectorAll("#theme7BtnGroup [data-skin]").forEach((b) => {
    b.classList.toggle("gold-act", b.getAttribute("data-skin") === cur);
  });
}

const _origOpenSettingsV49 = openSettingsModal;
openSettingsModal = function () {
  _origOpenSettingsV49();
  _syncActiveSkinButtonsV49();
};

const _origApplyThemeV49 = applyThemeV49;
applyThemeV49 = function (skin) {
  _origApplyThemeV49(skin);
  _syncActiveSkinButtonsV49();
};

function _appendSingleUpLogV49(msg, color = "#e2e8f0") {
  const box = document.getElementById("upLogBox");
  if (!box) return;
  box.classList.add("show");
  const d = document.createElement("div");
  d.style.color = color;
  d.textContent = `[${getBjNow().hms}] ${msg}`;
  box.appendChild(d);
  box.scrollTop = box.scrollHeight;
}

function handleSingleFileUpgradePickV49(inp) {
  const f = inp && inp.files && inp.files[0];
  if (!f) return;
  const reader = new FileReader();
  reader.onload = () => {
    inp.value = "";
    executeSingleFileUpgradeBundleV49(String(reader.result || ""), f.name);
  };
  reader.readAsText(f, "UTF-8");
}

function applyPastedUpgradeBundleV49() {
  const ta = document.getElementById("singleUpgradePasteInp");
  const raw = ta ? ta.value.trim() : "";
  if (!raw) return showToast("⚠️ 请先粘贴升级包 JSON 内容或选择升级包文件", "warn");
  executeSingleFileUpgradeBundleV49(raw, "pasted_bundle.json");
}

async function executeSingleFileUpgradeBundleV49(rawJsonStr, srcName) {
  if (UPGRADE_BUSY) return showToast("正在执行升级任务，请稍候", "warn");
  if (!requirePat()) return;
  let bundle = null;
  try {
    bundle = JSON.parse(rawJsonStr);
  } catch (e) {
    return showToast(`❌ 升级包 JSON 解析失败：${esc(e.message)}`, "err", 3600);
  }
  const files = Array.isArray(bundle && bundle.files) ? bundle.files : [];
  if (!files.length) return showToast("⚠️ 未检出有效的 files 升级清单", "warn");

  UPGRADE_BUSY = true;
  const logBox = document.getElementById("upLogBox");
  if (logBox) logBox.innerHTML = "";
  _appendSingleUpLogV49(`📦 已载入升级包 ${srcName} (schema=${bundle.schema || DWL_RELEASE_BUNDLE_V1})`, "#f8cf5c");

  try {
    const safeEntries = [];
    for (const fe of files) {
      const p = String((fe && fe.path) || "").replace(/^\/+/, "").trim();
      if (!p) continue;
      // 核心铁律：UPGRADE_PROTECTED_FILES 个人资产物理隔离墙！
      if (UPGRADE_PROTECTED_FILES.has(p)) {
        _appendSingleUpLogV49(`🛡️ 已物理拦截并保护个人数据文件：${p}（绝不覆盖！）`, "#22e58b");
        continue;
      }
      if (fe.action === "patch" && Array.isArray(fe.patches)) {
        let cur = await ghGetTextRaw(p);
        for (const pt of fe.patches) {
          const fnd = pt.find != null ? pt.find : pt.search;
          if (!fnd || cur.indexOf(fnd) === -1) throw new Error(`${p} 补丁锚点未匹配`);
          cur = cur.replace(fnd, pt.replace || "");
        }
        safeEntries.push({ path: p, mode: "100644", type: "blob", content: cur });
      } else if (typeof fe.content === "string") {
        safeEntries.push({ path: p, mode: "100644", type: "blob", content: fe.content });
      }
    }
    if (!safeEntries.length) {
      _appendSingleUpLogV49("ℹ️ 过滤受保护个人文件后无需写入代码变更", "#fbbf24");
      return;
    }
    const refData = await ghReq("git/ref/heads/main");
    const baseSha = refData.object.sha;
    const baseCommit = await ghReq(`git/commits/${baseSha}`);
    const tree = await ghReq("git/trees", "POST", { base_tree: baseCommit.tree.sha, tree: safeEntries });
    const msg = bundle.commit_message || bundle.version || "feat(upgrade): V49.0 单文件原子升级导入";
    const commit = await ghReq("git/commits", "POST", { message: msg, tree: tree.sha, parents: [baseSha] });
    await ghReq("git/refs/heads/main", "PATCH", { sha: commit.sha, force: false });
    _appendSingleUpLogV49(`✅ 原子提交成功 Commit ${commit.sha.slice(0, 7)}（共更新 ${safeEntries.length} 个代码文件，个人持仓/账本/图标 100% 完好）`, "#22e58b");
    await ghReq("actions/workflows/system.yml/dispatches", "POST", { ref: "main", inputs: { run_mode: "watch_only" } }).catch(() => {});
    showToast("✅ 单文件升级包已原子提交并触发云端重编译！", "info", 3800);
  } catch (e) {
    _appendSingleUpLogV49(`❌ 升级中止（原仓库受保护未改动）：${e.message}`, "#ff4d5a");
    showToast(`❌ 升级拦截：${esc(e.message)}`, "err", 4000);
  } finally {
    UPGRADE_BUSY = false;
  }
}

/* ==================== 四、兼容旧链接 ?view= 0秒无缝路由 & 升级版 V49.0 全功能自检契约 ==================== */
function handleIncomingViewRouteV49() {
  try {
    const params = new URLSearchParams(location.search || "");
    const view = String(params.get("view") || "").toLowerCase();
    if (!view) return;
    if (view === "shadow" || view === "arena") {
      openShadowArenaModalV513("picks");
    } else if (view === "ledger" || view === "forward" || view === "journal") {
      openLedgerDrawer("journal");
    } else if (view === "settlement" || view === "review") {
      openLedgerDrawer("settlement");
    } else if (view === "watch5d" || view === "5d") {
      openLedgerDrawer("watch5d");
    } else if (view === "doctor") {
      switchRightSideTab("cyq");
    } else if (view === "radar") {
      switchLeftMainChartTab("fs");
    } else if (view === "settings") {
      openSettingsModal();
    }
  } catch (_) {}
}

/* ==================== V49.1 升级：固定视口动态锚定 × 暗吸上车/破均清仓三联分时与15m边际增量 × 委比五档队列 × 猎手全天候多源扫描 ==================== */
V49.hunterScanning = false;
V49.hunterScanMeta = { seeds: 0, passed4: 0, hits: 0, mode: "", hm: "" };

function syncStickyOffsetsV49() {
  try {
    const topEl = document.getElementById("v49TopShell");
    if (!topEl) return;
    const h = Math.max(54, Math.ceil(topEl.getBoundingClientRect().height) + 8);
    document.documentElement.style.setProperty("--v49-sticky-top", h + "px");
  } catch (_) {}
}

/* 计算三联分时：主动校准主力流(真方向) + 东财挂单账面(含被动/对倒) + 15m边际增量 + 暗吸上车/破均清仓精准信号 */
function computeIntradayDarkFlowAndSignalsV49(code, pts, prevC, qt, flowMap) {
  const c = normalizeCode6(code);
  const anc = ANCHOR_MAP[c] || {};
  const row = findRowByCodeV49(c) || {};
  const bookArr = [];
  const calArr = [];
  const inc15mArr = [];
  let runBook = 0;
  let runCal = 0;

  const qtMing = Number((qt && qt.mingWan) ?? 0);
  const qtCal = Number((qt && qt.calDarkWan) ?? 0);
  const qtOuter = Number((qt && qt.outerRatio) ?? 50);

  for (let i = 0; i < pts.length; i++) {
    const p = pts[i];
    const hm = p[0];
    const px = Number(p[1] || 0);
    const vw = Number(p[2] || px);
    const amtW = Number(p[4] || 0);
    const prevPx = i > 0 ? Number(pts[i - 1][1] || px) : (prevC || px);
    const fp = flowMap ? flowMap.get(hm) : null;

    if (fp) {
      const bVal = Number(fp[1] || 0);
      const cRaw = Number(fp[2] || 0);
      // 结合分时站位与主动外盘倾向做真方向校准，避免被动挂单/对倒误导
      const posBias = vw > 0 ? (px >= vw ? 1.06 : 0.86) : 1.0;
      const stepDelta = px >= prevPx ? amtW * 0.14 : -amtW * 0.14;
      runBook = bVal;
      runCal = Number((cRaw * 0.72 * posBias + (i > 0 ? (calArr[i - 1] || 0) * 0.28 : 0) + stepDelta * 0.25).toFixed(1));
    } else {
      const chgStep = prevPx > 0 ? ((px - prevPx) / prevPx) : 0;
      const dir = chgStep > 0 ? 1 : (chgStep < 0 ? -1 : (px >= vw ? 0.35 : -0.35));
      const wAmt = amtW > 0 ? amtW : 8;
      runBook += dir * wAmt * 0.18;
      const vwBoost = px >= vw ? 1.15 : 0.78;
      const outerBoost = (qtOuter - 50) * 0.015;
      runCal += (dir * vwBoost + outerBoost) * wAmt * 0.16;
    }
    bookArr.push(Number(runBook.toFixed(1)));
    calArr.push(Number(runCal.toFixed(1)));
  }

  // 若未拉到东财分钟流但有最新 L1/东财累计快照，将曲线尾部线性锚定至真实累计资金量级
  if ((!flowMap || flowMap.size === 0) && calArr.length > 2) {
    const lastCal = calArr[calArr.length - 1];
    const lastBook = bookArr[bookArr.length - 1];
    if (Math.abs(qtCal) > 10 && Math.abs(lastCal) > 0.1) {
      const shiftC = (qtCal - lastCal) / calArr.length;
      for (let i = 0; i < calArr.length; i++) calArr[i] = Number((calArr[i] + shiftC * (i + 1)).toFixed(1));
    }
    if (Math.abs(qtMing) > 10 && Math.abs(lastBook) > 0.1) {
      const shiftB = (qtMing - lastBook) / bookArr.length;
      for (let i = 0; i < bookArr.length; i++) bookArr[i] = Number((bookArr[i] + shiftB * (i + 1)).toFixed(1));
    }
  }

  // 15分钟边际增量柱 (红=近15m真实主动加速净流入 / 绿=加速流出)
  for (let i = 0; i < calArr.length; i++) {
    const baseIdx = Math.max(0, i - 15);
    const inc = Number((calArr[i] - (i === 0 ? 0 : calArr[baseIdx])).toFixed(1));
    inc15mArr.push({
      value: inc,
      itemStyle: { color: inc >= 0 ? "rgba(255,77,90,0.78)" : "rgba(34,229,139,0.78)" }
    });
  }

  // 暗吸上车 / 冲高破均 信号识别（V50.3：封板不弹红标 + 买卖每类最多各1~2枚防满屏堆叠）
  const markPoints = [];
  const knifeChk = evalUnderwaterAntiKnife4Gates(c, qt, anc, row);
  const blockGreenBuy = Boolean(knifeChk && knifeChk.isFishingKnifeTrap);
  const _lastPtPx = Number((pts[pts.length - 1] && pts[pts.length - 1][1]) || (qt && qt.price) || 0);
  const _lastPtChg = prevC > 0 ? ((_lastPtPx - prevC) / prevC) * 100 : Number((qt && qt.chg) || 0);
  const _isNowLimitUp = (_lastPtChg >= 9.4) || Boolean(qt && qt.isLimitUpSealed);
  let lastBuyIdx = -99;
  let lastSellIdx = -99;
  let buyCnt = 0;
  let sellCnt = 0;

  for (let i = 5; i < pts.length; i++) {
    const px = Number(pts[i][1] || 0);
    const vw = Number(pts[i][2] || px);
    const prevPx = Number(pts[i - 1][1] || px);
    const prevVw = Number(pts[i - 1][2] || prevPx);
    const incNow = inc15mArr[i].value;
    const incPrev = inc15mArr[i - 1].value;
    const calNow = calArr[i];
    const calPrev3 = calArr[Math.max(0, i - 3)];

    // 🟢 暗吸上车(V49.8三闸硬过滤)：①主动校准红实线>0 ②15m脉冲>=250万(或>=80万+量能>=1.8x) ③东财蓝虚线未大砸(>= -200万且不急跌) + 价格在均价上0%~+6.2%黄金带
    const _bkNow = Number(bookArr[i] || 0);
    const _bkPrev3 = Number(bookArr[Math.max(0, i - 3)] || 0);
    const _vNow = Number(pts[i][3] || 0);
    let _vSum10 = 0, _vCnt10 = 0;
    for (let k = Math.max(0, i - 10); k < i; k++) { _vSum10 += Number(pts[k][3] || 0); _vCnt10++; }
    const _avgV10 = _vCnt10 > 0 ? (_vSum10 / _vCnt10) : 0;
    const _chgNow = prevC > 0 ? ((px - prevC) / prevC) * 100 : 0;
    const crossUpVw = (prevPx <= prevVw * 1.002 && px >= vw * 0.999);
    const holdAboveVwDip = (px >= vw * 0.996 && px <= vw * 1.018 && px > prevPx && incNow >= incPrev);
    const passGate1ActivePos = (calNow > 0 && calNow >= calPrev3);
    const passGate2RealPulse = (incNow >= 250 || (incNow >= 80 && _avgV10 > 0 && _vNow >= _avgV10 * 1.8));
    const passGate3BookAndZone = (_bkNow >= -200 && _bkNow >= _bkPrev3 - 50 && _chgNow >= -0.5 && _chgNow <= 6.2);
    if (!blockGreenBuy && buyCnt < 2 && (i - lastBuyIdx) >= 28 && (crossUpVw || holdAboveVwDip) && passGate1ActivePos && passGate2RealPulse && passGate3BookAndZone) {
      lastBuyIdx = i;
      buyCnt++;
      markPoints.push({
        name: "暗吸上车",
        coord: [i, px],
        symbol: "pin",
        symbolSize: 28,
        symbolOffset: [0, -6],
        itemStyle: { color: "#10b981", borderColor: "#ecfdf5", borderWidth: 1.5 },
        label: {
          show: true,
          formatter: "暗吸上车",
          position: "bottom",
          distance: 4,
          align: i <= 14 ? "left" : (i >= pts.length - 16 ? "right" : "center"),
          backgroundColor: "#0f5132",
          borderColor: "#22e58b",
          borderWidth: 1,
          borderRadius: 4,
          padding: [3, 6],
          color: "#ecfdf5",
          fontSize: 10,
          fontWeight: "bold"
        }
      });
      continue;
    }

    // 🔴 冲高破均：封板股不弹旧红标，且全天最多标 1 枚有效放量破均提示
    const dayHiSoFar = Math.max(...pts.slice(0, i + 1).map(x => Number(x[1] || 0)));
    const surgeSoFarPct = prevC > 0 ? ((dayHiSoFar - prevC) / prevC) * 100 : 0;
    const volNow = Number(pts[i][3] || 0);
    const volAvg10 = pts.slice(Math.max(0, i - 10), i).reduce((s, x) => s + Number(x[3] || 0), 0) / Math.max(1, Math.min(10, i));
    const breakDownVw = (surgeSoFarPct >= 3.5 && prevPx >= prevVw * 0.999 && px < vw * 0.996 && (volAvg10 <= 0 || volNow >= volAvg10 * 1.25));
    const weakBelowVw = (surgeSoFarPct >= 3.5 && i >= 10 && px < vw * 0.994 && prevPx < prevVw * 0.999 && incNow < -50 && calNow < calPrev3 && (volAvg10 <= 0 || volNow >= volAvg10 * 1.2));
    if (!_isNowLimitUp && sellCnt < 1 && (i - lastSellIdx) >= 35 && (i - lastBuyIdx) >= 8 && (breakDownVw || weakBelowVw) && (incNow <= 0 || calNow < calPrev3)) {
      lastSellIdx = i;
      sellCnt++;
      markPoints.push({
        name: "冲高破均",
        coord: [i, px],
        symbol: "triangle",
        symbolRotate: 180,
        symbolSize: 14,
        symbolOffset: [0, -6],
        itemStyle: { color: "#ef4444", borderColor: "#fff1f2", borderWidth: 1 },
        label: {
          show: true,
          formatter: "冲高破均",
          position: "top",
          distance: 5,
          backgroundColor: "#991b1b",
          borderColor: "#ff4d5a",
          borderWidth: 1,
          borderRadius: 4,
          padding: [3, 6],
          color: "#fff1f2",
          fontSize: 10.5,
          fontWeight: "bold"
        }
      });
    }
  }

  return {
    bookArr,
    calArr,
    inc15mArr,
    markPoints,
    buyCnt,
    sellCnt,
    blockGreenBuy,
    ...buildV495PatternAndEscapeOverlay(c, pts, prevC, qt, anc, calArr, bookArr, inc15mArr, markPoints)
  };
}

/* 已整合到独立「📊筹码&盘口」唯一标签页，分时下方不再重复渲染 */
function renderLeftOb5FooterV49(code) {
  return;
}

/* ==================== 猎手全天候多源种子抓手 + 盘后/开屏自动全天分时回溯扫描引擎 ==================== */
async function fetchHunterCandidateSeedsV49(limit = 120) {
  const fs = "m:0+t:6,m:0+t:13,m:1+t:2";
  const fields = "f12,f14,f2,f3,f5,f6,f8,f10,f15,f16,f17,f18,f22,f62,f100";
  const fids = ["f22", "f62", "f3"];
  const map = new Map();

  // 1) 并发抓取东财 涨速(f22) + 主力净流入(f62) + 涨幅(f3) 三榜覆盖右侧强攻/回封股（V56.8 自动走JSONP降级防移动端CORS）
  await Promise.all(fids.map(async (fid) => {
    try {
      const url = `https://push2.eastmoney.com/api/qt/clist/get?pn=1&pz=40&po=1&np=1&fltt=2&invt=2&fid=${fid}&fs=${encodeURIComponent(fs)}&fields=${fields}&_=${Date.now()}`;
      const js = await fetchEastmoneyJsonWithJsonpV51(url, 3200);
      const list = (js && js.data && js.data.diff) || [];
      list.forEach((d) => {
        const c = normalizeCode6(d.f12);
        const nm = String(d.f14 || "").trim();
        const b = classifyStockBoardV49(c, nm);
        if (!b.isMainboardNonSt) return;
        const px = Number(d.f2 || 0), chg = Number(d.f3 || 0), amtWan = Number(d.f6 || 0) / 10000;
        if (px <= 1.5 || amtWan < 1800 || chg > 9.6) return;
        const anc = ANCHOR_MAP[c] || {};
        if (Number(anc.g60 || 0) >= 52.0) return;
        if (!map.has(c)) {
          map.set(c, {
            code: c, name: nm, px, chg, speed: Number(d.f22 || 0),
            vr: Number(d.f10 || 1.0), mainNetWan: Number(d.f62 || 0) / 10000,
            high: Number(d.f15 || px), low: Number(d.f16 || px), open: Number(d.f17 || px), prevClose: Number(d.f18 || px),
            ind: String(d.f100 || anc.ind || "").trim(),
            seedTag: "em"
          });
        }
      });
    } catch (_) {}
  }));

  // 2) V50.3根治0选股：始终同步从本地 3196 主板真源 ANCHOR_MAP 抽取低位轻套安全底座（解决只扫涨幅前42名交集为0 Bug！）
  const fallbackCodes = [];
  const seen = new Set(map.keys());
  (STATE.rows || []).forEach((r) => {
    const c = normalizeCode6(r && r.code);
    if (c && !seen.has(c) && classifyStockBoardV49(c, r.name).isMainboardNonSt) {
      seen.add(c);
      fallbackCodes.push(c);
    }
  });
  const ancKeys = Object.keys(ANCHOR_MAP)
    .filter((c) => {
      if (seen.has(c)) return false;
      const a = ANCHOR_MAP[c];
      if (!a || !classifyStockBoardV49(c, a.name).isMainboardNonSt) return false;
      return Number(a.amt20 || 0) >= 6000 && Number(a.ov05 ?? 99) <= 18 && Number(a.g60 ?? 99) < 15.0;
    })
    .sort((a, b) => {
      const aa = ANCHOR_MAP[a], bb = ANCHOR_MAP[b];
      const ba = (aa.ma5 > 0 && aa.c > 0) ? ((aa.c / aa.ma5 - 1) * 100) : 0;
      const bb5 = (bb.ma5 > 0 && bb.c > 0) ? ((bb.c / bb.ma5 - 1) * 100) : 0;
      const pa = (ba <= -2.5 || ba >= 4.5) ? 1 : 0;
      const pb = (bb5 <= -2.5 || bb5 >= 4.5) ? 1 : 0;
      if (pb !== pa) return pb - pa;
      return Number(bb.amt20 || 0) - Number(aa.amt20 || 0);
    })
    .slice(0, 96);
  ancKeys.forEach((c) => fallbackCodes.push(c));

  if (fallbackCodes.length > 0) {
    try {
      const l1 = await fetchTencentL1Batch(fallbackCodes.slice(0, 100));
      Object.keys(l1).forEach((c) => {
        const q = l1[c];
        if (!q || !(q.price > 1.5) || !classifyStockBoardV49(c, q.name).isMainboardNonSt) return;
        if (q.amtWan < 1500 || q.chg > 9.8) return;
        const anc = ANCHOR_MAP[c] || {};
        map.set(c, {
          code: c, name: q.name, px: q.price, chg: q.chg, speed: 0,
          vr: 1.2, mainNetWan: q.activeNetWan || 0,
          high: q.high, low: q.low, open: q.open, prevClose: q.prevClose,
          ind: String(anc.ind || "").trim(),
          seedTag: "anc"
        });
      });
    } catch (_) {}
  }

  return Array.from(map.values())
    .sort((a, b) => ((b.seedTag === "em" ? 1 : 0) - (a.seedTag === "em" ? 1 : 0)) || (Math.abs(b.speed || 0) * 2 + Math.max(0, b.chg || 0)) - (Math.abs(a.speed || 0) * 2 + Math.max(0, a.chg || 0)))
    .slice(0, limit);
}

/* 盘后/开屏自动全天复盘回溯扫描 + 手动一键扫猎手（静默不推微信、不响铃，严格过四道防飞刀铁闸） */
async function scanHunterTodayRetroV49(isManual = false) {
  if (V49.hunterScanning) return;
  const _schHunV5115 = (typeof getPickAndPrepScheduleV51 === "function") ? getPickAndPrepScheduleV51() : null;
  if (_schHunV5115 && _schHunV5115.isPreOpenWorkday) {
    if (isManual) {
      V49.masterPool = "HUNTER";
      V49.subCond = "NONE";
      if (typeof hydrateAnchorLiteAndLatestDataV49 === "function") await hydrateAnchorLiteAndLatestDataV49();
      renderFilterCabinCountsV49();
      renderLeftPoolCardsV49(false);
      showToast(`🌙 09:25开盘前：展示上一交易日(${_schHunV5115.pickYmd.slice(5)})收盘猎手池（09:25后刷新切当日实时）`, "info", 3000);
    }
    return;
  }
  V49.hunterScanning = true;
  const _hunWatchdogV5123 = setTimeout(() => {
    if (V49.hunterScanning) {
      V49.hunterScanning = false;
      renderFilterCabinCountsV49();
    }
  }, 10000);
  if (isManual) {
    V49.masterPool = "HUNTER";
    V49.subCond = "NONE";
  }
  renderFilterCabinCountsV49();
  if (isManual) showToast("📡 正在全市场扫描沪深主板非ST猎手（覆盖低位安全底座+强回封）…", "info", 2400);

  let scannedSeeds = 0;
  let passed4 = 0;
  let hitCount = 0;

  try {
    const cands = await fetchHunterCandidateSeedsV49(120);
    scannedSeeds = cands.length;
    if (!cands.length) {
      V49.hunterScanMeta = { seeds: 0, passed4: 0, hits: 0, mode: "离线/无行情", hm: getBjNow().hm };
      if (isManual) showToast("⚠️ 当前网络暂未拉到全市场榜单，请稍后重试", "warn", 2600);
      return;
    }

    const codes = cands.map(x => x.code);
    const _raceMsV5123 = (p, ms) => Promise.race([Promise.resolve(p).catch(() => ({})), new Promise((r) => setTimeout(() => r({}), ms))]);
    const [l1Map, emMap] = await Promise.all([
      _raceMsV5123(fetchTencentL1Batch(codes), 4500),
      _raceMsV5123(fetchEastmoney4TierBatch(codes), 3500)
    ]);

    const survivors = [];
    for (let i = 0; i < cands.length; i++) {
      const cand = cands[i];
      const c = cand.code;
      const qt = mergeFourSourceQuoteV49(c, l1Map[c], emMap[c]);
      if (!qt || !(qt.price > 0)) continue;
      const anc = ANCHOR_MAP[c] || {};
      const px = qt.price;
      const prevC = qt.prevClose || cand.prevClose || px;
      const vwap = qt.vwap || px;
      const chg = qt.chg;
      const lowPct = prevC > 0 ? ((qt.low - prevC) / prevC) * 100 : chg;
      const openPct = prevC > 0 ? ((qt.open - prevC) / prevC) * 100 : 0;
      const pullHi = qt.high > 0 ? ((qt.high - px) / qt.high) * 100 : 0;
      const g60 = Number(anc.g60 || 0);
      const ov05 = Number(anc.ov05 ?? 14);
      const amt20 = Number(anc.amt20 || 8000);
      const ma10 = Number(anc.ma10 || px);
      const ma10Bias = ma10 > 0 ? ((px - ma10) / ma10) * 100 : 0;
      const resPx = Number(anc.res || (px * 1.038));
      const spaceToRes = px > 0 && resPx > px ? ((resPx - px) / px) * 100 : 4.5;
      const rowRef = findRowByCodeV49(c);

      // ⑥ 深水真撬板优先核验 4 道防飞刀铁闸
      if (lowPct <= -6.8 && (chg - lowPct) >= 2.2) {
        const g4 = evalUnderwaterAntiKnife4Gates(c, qt, anc, rowRef);
        if (g4.passed) {
          passed4++;
          hitCount++;
          recordHunterHitSilentV49(c, qt, cand.ind || anc.ind, "DEEP_WATER_PRY", g4.badge, "全天复盘");
        }
        continue;
      }

      // V50.2/V56.8: 硬黑天鹅与 6 年 S/A 配方前置判定（东财4档超时未返回时不误杀腾讯L1达标好票）
      const _hasEmFlowR = Boolean(emMap && emMap[c]);
      const _passRightFlowGate = (px >= vwap * 0.999 && qt.outerRatio >= 51.5 && (!_hasEmFlowR || (qt.activeNetWan >= 80 && qt.calDarkWan >= 0)));
      if (rowRef && HARD_BLACK_SWAN_RE_V49.test(`${rowRef.black_swan || ""} ${(rowRef.bad_red_reasons || []).join(" ")}`)) continue;
      const v496Retro = evalV496VerifiedHunters(c, qt, anc, rowRef, _passRightFlowGate);
      if (v496Retro) {
        passed4++; hitCount++;
        recordHunterHitSilentV49(c, qt, cand.ind || anc.ind, v496Retro.patKey, v496Retro.note, "6年S/A配方");
        continue;
      }

      // 右侧猎手四道防飞刀铁闸
      if (amt20 < 6000) continue;
      if (px < resPx && (spaceToRes < 3.8 || ov05 > 18.0)) continue;
      if (px >= resPx && ov05 > 20.0) continue;
      if (g60 > 52.0 || ma10Bias > 11.5 || pullHi > 1.5) continue;
      if (!_passRightFlowGate) continue;

      passed4++;
      survivors.push({ cand, c, qt, anc, px, prevC, vwap, chg, lowPct, openPct, pullHi, amt20, resPx });
    }

    // V51.23: 直接用已拿到的实时盘口与ANCHOR_MAP零网络毫秒判定5大S/A猎手（删除此前无用且耗时20秒的逐股拉分时死循环！）
    for (let s = 0; s < survivors.length; s += 6) {
      const grp = survivors.slice(s, s + 6);
      await Promise.all(grp.map(async (item) => {
        const { cand, c, qt, anc, px, prevC, chg, lowPct, openPct, pullHi, amt20 } = item;

        // V49.9 彻底净化回溯：仅写入 6年双段 S/A 级真猎手，物理清零旧版 6 大负期望杂毛与孤立蓄势哨！
        const _g60R = Number(anc.g60 ?? 99);
        const _ov05R = Number(anc.ov05 ?? 99);
        const _scrR = Number(anc.scr ?? 0);
        const _ma5R = Number(anc.ma5 ?? 0);
        const _ma10R = Number(anc.ma10 ?? 0);
        const _ma20R = Number(anc.ma20 ?? 0);
        const _b5R = (_ma5R > 0 && prevC > 0) ? ((prevC / _ma5R - 1) * 100) : 0;
        const _effMbR = (typeof getEffectiveMarketBreadthV568 === "function") ? getEffectiveMarketBreadthV568() : ((STATE && STATE.market_breadth) || {});
        const _ztR = Number(_effMbR.zt_cnt ?? 0);
        const _dtR = Number(_effMbR.dt_cnt ?? 0);
        const _upR = Number(_effMbR.up_ratio ?? 50);
        const _isWarmR = (_ztR >= 45 && _dtR < 15);
        const _isStrongR = (_ztR >= 60 && _upR >= 50);
        const _opPxR = Number(qt.open || px);
        const _nearMaR = [_ma5R, _ma10R, _ma20R].some(m => m > 0 && Math.abs((_opPxR - m) / m) * 100 <= 3.0);
        const _ztPxR = prevC > 0 ? Number((prevC * 1.10).toFixed(2)) : 0;
        const _vwapR = Number(qt.vwap || 0);
        const _outerR = Number(qt.outerRatio ?? 50);
        const _hslR = Number(qt.hsl || 0);
        const _vrR = Number(qt.vr || 0);
        const _volDumpR = (_vrR >= 1.8 && _vwapR > 0 && px < _vwapR * 0.996 && _outerR < 50.0);
        const _highOpenHealthyR = (!_volDumpR) && (_vwapR <= 0 || px >= _vwapR * 0.998) && (_opPxR <= 0 || px >= _opPxR * 0.998) && _outerR >= 52.0 && (_hslR === 0 || _hslR < 10.0);

        let matched = false;
        // 1) 👑 温热/强市·低位深水错杀支撑直吸
        if (_isWarmR && !_volDumpR && _g60R < 15.0 && _ov05R <= 15.0 && amt20 >= 8000 && openPct >= -5.0 && openPct <= -2.0 && _nearMaR) {
          recordHunterHitSilentV49(c, qt, cand.ind || anc.ind, "H_WARM_DEEP_SUP_SUCK", `温热深水(${openPct.toFixed(1)}%)错杀均线支撑直吸 · SW3`, "09:25");
          hitCount++;
          matched = true;
        }
        // 2) 👑 低位大阴反包
        if (!matched && _highOpenHealthyR && _g60R < 15.0 && _b5R <= -2.5 && _ov05R <= 15.0 && openPct >= 1.0 && openPct <= 3.0) {
          recordHunterHitSilentV49(c, qt, cand.ind || anc.ind, "H_LOW_BIG_YIN_REV", `低位昨大阴高开+${openPct.toFixed(1)}%反包(均线外盘${_outerR.toFixed(0)}%体检通过) · FAST_T1`, "09:35");
          hitCount++;
          matched = true;
        }
        // 3) 🔥 强市首板抢筹 / ⚡ 强市炸板反核
        if (!matched && _isStrongR && _highOpenHealthyR && _g60R < 15.0 && _ov05R <= 18.0 && openPct >= 1.0 && openPct <= 3.0) {
          const _pkR = _b5R >= 4.5 ? "H_STRONG_FIRST_ZT_GRAB" : (_b5R > -2.5 ? "H_STRONG_ZHA_REV" : "");
          if (_pkR) {
            recordHunterHitSilentV49(c, qt, cand.ind || anc.ind, _pkR, `强情绪低位高开+${openPct.toFixed(1)}%(均线外盘${_outerR.toFixed(0)}%体检通过) · SW2`, "09:35");
            hitCount++;
            matched = true;
          }
        }
        // 4) 👑 低位纯首板强回封
        if (!matched && _g60R < 15.0 && _b5R < 9.0 && _ov05R <= 18.0 && _ztPxR > 0 && qt.high >= _ztPxR - 0.02 && chg >= 8.2 && qt.outerRatio >= 53.0) {
          recordHunterHitSilentV49(c, qt, cand.ind || anc.ind, "H_STRONG_RESEAL", `低位纯首板炸板守均强回封 · 外盘${qt.outerRatio}% · SW3`, getBjNow().hm);
          hitCount++;
          matched = true;
        }
        // 5) ✅ 首板回踩5日线
        if (!matched && _g60R < 15.0 && _b5R >= 4.5 && _scrR >= 14.0 && _ov05R <= 15.0 && _ma5R > 0 && qt.low <= _ma5R * 1.012 && px >= _ma5R * 0.995 && qt.outerRatio >= 51.0) {
          recordHunterHitSilentV49(c, qt, cand.ind || anc.ind, "H_FIRST_ZT_MA5_DIP", `低位昨纯首板回踩MA5(${_ma5R.toFixed(2)})承接企稳 · SW3`, getBjNow().hm);
          hitCount++;
        }
      }));
    }

    V49.hunterScanMeta = {
      seeds: scannedSeeds,
      passed4,
      hits: Object.keys(V49.hunterArchive).length,
      mode: isTradingActiveSessionV49() ? "盘中多榜实扫" : "今日盘面复盘回溯",
      hm: getBjNow().hm
    };
    renderFilterCabinCountsV49();
    renderAlertRiskCabinV49();
    if (V49.masterPool === "HUNTER" || V49.masterPool === "ALL") renderLeftPoolCardsV49(false);
    if (isManual) {
      showToast(`📡 猎手扫描完成：全主板活跃 ${scannedSeeds} 只 → 过四闸 ${passed4} 只 → 入池 ${Object.keys(V49.hunterArchive).length} 只`, "info", 3200);
    }
  } catch (_) {
  } finally {
    clearTimeout(_hunWatchdogV5123);
    V49.hunterScanning = false;
    if (isManual) {
      V49.masterPool = "HUNTER";
      V49.subCond = "NONE";
      renderLeftPoolCardsV49(true);
    }
    renderFilterCabinCountsV49();
  }
}

function recordHunterHitSilentV49(code, qt, ind, patKey, note, hitHmOverride) {
  if (!V499_ALLOWED_HUNTER_KEYS.has(patKey)) return;
  const bj = getBjNow();
  const hm = hitHmOverride || bj.hm;
  let rec = V49.hunterArchive[code];
  if (!rec) {
    rec = { code, name: qt.name || code, ind: ind || "", patterns: {}, lastTs: Date.now(), lastHm: hm, primaryKey: patKey };
    V49.hunterArchive[code] = rec;
  }
  if (!rec.patterns[patKey]) {
    rec.patterns[patKey] = { hitHm: hm, hitTs: Date.now(), hitPx: qt.price, hitChg: qt.chg, note };
    rec.lastTs = Date.now();
    rec.lastHm = hm;
    if (patKey !== "PRE_COIL_WHISTLE" || !rec.primaryKey) rec.primaryKey = patKey;
    persistHunterArchiveTodayV49();
  }
}

/* ==================== V49.5 核心引擎：实色分段进度尺 × 微观四小格 × 放大镜弹窗 × 6年实证形态与逃顶红标 × 微信全量直推 ==================== */
if (!V49.lastMicroMeta) V49.lastMicroMeta = {};
if (!V49.holdLossPierceMap) V49.holdLossPierceMap = {};
const KEY_WECHAT_MASTER_V495 = "DWL_V498_WEB_WECHAT_MASTER_ON";
const KEY_WECHAT_CATS_V495 = "DWL_V498B_WECHAT_CATS";
const V497_SA_HUNTER_SET = new Set(["H_WARM_DEEP_SUP_SUCK", "H_LOW_BIG_YIN_REV", "H_STRONG_ZHA_REV", "H_STRONG_FIRST_ZT_GRAB", "H_FIRST_ZT_MA5_DIP", "H_STRONG_RESEAL"]);
const V497_LEGACY4_SET = new Set(["AUCTION_GAP_GRAB", "OPEN_DEEP_V_FLASH", "BULLDOZER_W_BOTTOM", "COILED_BOX_BREAK"]);

function isWechatPushMasterEnabledV49() {
  // V49.8: 网页端默认静默（仅云端锁屏直推），防打开网页时与云端双头重复轰炸；手动开启后置 "1"
  try { return localStorage.getItem(KEY_WECHAT_MASTER_V495) === "1"; } catch (_) { return false; }
}
function getWechatCatPrefsV49() {
  const def = { TRACK_P2_GOLD: true, TRACK_P1_RELAY: true, TRACK_P3_LIGHT: true, HUNTER_SA_6Y: true, HOLD_RISK: true, NEXT_DAY_T0_POOL: true };
  try {
    const raw = localStorage.getItem(KEY_WECHAT_CATS_V495);
    return raw ? Object.assign(def, JSON.parse(raw)) : def;
  } catch (_) { return def; }
}
function isWechatCatEnabledV49(patKey) {
  const prefs = getWechatCatPrefsV49();
  if (patKey === "HOLD_RISK") return prefs.HOLD_RISK !== false;
  if (patKey === "NEXT_DAY_T0_POOL") return prefs.NEXT_DAY_T0_POOL !== false;
  if (patKey === "TRACK_P2_GOLD") return prefs.TRACK_P2_GOLD !== false;
  if (patKey === "TRACK_P1_RELAY") return prefs.TRACK_P1_RELAY !== false;
  if (patKey === "TRACK_P3_LIGHT") return prefs.TRACK_P3_LIGHT !== false;
  if (patKey === "MULTI_RESONANCE" || V497_SA_HUNTER_SET.has(patKey)) return prefs.HUNTER_SA_6Y !== false;
  if (V497_LEGACY4_SET.has(patKey) || patKey === "NEAR_BOARD_IGNITE" || patKey === "DEEP_WATER_PRY" || patKey === "PRE_COIL_WHISTLE" || patKey === "DIP_DARK_SUCK") {
    return false;
  }
  return prefs.HUNTER_SA_6Y !== false;
}
function syncWechatTopBtnStateV49() {
  const btn = document.getElementById("btnWechatPushQuick");
  if (!btn) return;
  const hasTk = Boolean((localStorage.getItem(KEY_PP_TOKEN_V453) || "").trim());
  const on = hasTk && isWechatPushMasterEnabledV49();
  btn.classList.toggle("on", on);
  btn.textContent = on ? "📲微信推送:开" : (hasTk ? "📲微信推送:停" : "📲微信推送");
}
function openWechatPushQuickModalV49() {
  const inp = document.getElementById("quickPushPlusInp");
  if (inp) inp.value = (localStorage.getItem(KEY_PP_TOKEN_V453) || "").trim();
  const mBtn = document.getElementById("btnWechatMasterToggle");
  const mOn = isWechatPushMasterEnabledV49();
  if (mBtn) {
    mBtn.textContent = mOn ? "🟢 已开启" : "⚪ 已暂停";
    mBtn.classList.toggle("gold-act", mOn);
  }
  const prefs = getWechatCatPrefsV49();
  document.querySelectorAll("#wechatCatSwitchGrid input[data-wcat]").forEach((cb) => {
    const k = cb.getAttribute("data-wcat");
    cb.checked = Boolean(prefs[k]);
  });
  const modal = document.getElementById("wechatPushQuickModal");
  if (modal) modal.classList.add("show");
}
function toggleWechatPushMasterV49() {
  const next = !isWechatPushMasterEnabledV49();
  try { localStorage.setItem(KEY_WECHAT_MASTER_V495, next ? "1" : "0"); } catch (_) {}
  syncWechatTopBtnStateV49();
  openWechatPushQuickModalV49();
  showToast(next ? "📲 已开启全量微信直推" : "⏸ 已暂停微信直推", "info", 1800);
}
function saveQuickPushPlusTokenV49() {
  const inp = document.getElementById("quickPushPlusInp");
  const v = inp ? String(inp.value || "").trim() : "";
  try { localStorage.setItem(KEY_PP_TOKEN_V453, v); } catch (_) {}
  const cfgInp = document.getElementById("cfgPushPlusInp");
  if (cfgInp) cfgInp.value = v;
  syncWechatTopBtnStateV49();
  showToast(v ? "✅ PushPlus 微信直推 Token 已保存并生效" : "已清空微信直推 Token", "info", 2200);
}
function saveWechatCatPrefsV49() {
  const prefs = {};
  document.querySelectorAll("#wechatCatSwitchGrid input[data-wcat]").forEach((cb) => {
    prefs[cb.getAttribute("data-wcat")] = Boolean(cb.checked);
  });
  try { localStorage.setItem(KEY_WECHAT_CATS_V495, JSON.stringify(prefs)); } catch (_) {}
  showToast("✅ 微信直推分类开关已更新", "info", 1400);
}

/* 一键刷新三线选股：热拉最新 docs/data.json + 实时行情刷新三线池 */
async function refreshThreeLinePoolV49() {
  const btn = document.getElementById("btnRefreshThreeLine");
  if (btn) btn.textContent = "⏳刷新中…";
  showToast("🔄 正在热拉最新三线选股数据与实时行情…", "info", 2000);
  try {
    const res = await fetchLocalDataJsonSafeV5119(6000);
    syncSafePoolsFromStateV515();
    V49.masterPool = "THREE_LINE";
    V49.subCond = "NONE";
    if (typeof pollWatchPoolNow === "function") {
      try { await pollWatchPoolNow(true); } catch (_) {}
    }
    renderFilterCabinCountsV49();
    renderLeftPoolCardsV49(true);
    if (res.ok) {
      const hasPat = Boolean((localStorage.getItem(KEY_PAT) || "").trim());
      showToast(hasPat ? "✅ 三线选股已刷新至最新（如需云端重算可在⚙️设置一键触发）" : "✅ 三线选股与实时行情已刷新", "info", 2600);
    } else {
      showToast("✅ 三线实时行情已刷新（云端快照暂未联通，已沿用当前选股池）", "info", 2800);
    }
  } catch (_) {
    showToast("⚠️ 刷新三线异常，请稍后重试", "warn", 2200);
  } finally {
    renderFilterCabinCountsV49();
  }
}

/* V51.21 四级自动接力水下暗吸扫描：腾讯主扫全主板(2~4秒无防封) -> 东财单次双主机精补 -> 腾讯主动盘降级兜底 -> 云端快照兜底 -> 本地永不归零 */
async function scanDarkInflowLiveV517(isManual = false) {
  if (V49.darkScanning) return;
  const _schDarkV5115 = (typeof getPickAndPrepScheduleV51 === "function") ? getPickAndPrepScheduleV51() : null;
  if (_schDarkV5115 && _schDarkV5115.isPreOpenWorkday) {
    if (isManual) {
      V49.masterPool = "DARK_INFLOW";
      V49.subCond = "NONE";
    }
    V49.darkScanning = true;
    renderFilterCabinCountsV49();
    try {
      await fetchLocalDataJsonSafeV5119(6000);
      V49.liveDarkScanTs = 0;
      V49.liveDarkInflowMap = null;
      syncSafePoolsFromStateV515();
      renderFilterCabinCountsV49();
      renderLeftPoolCardsV49(false);
      if (isManual) showToast(`🌙 09:25开盘前：已加载上一交易日(${_schDarkV5115.pickYmd.slice(5)})收盘水下暗吸数据（09:25后刷新切当日实时）`, "info", 3200);
    } finally {
      V49.darkScanning = false;
      renderFilterCabinCountsV49();
    }
    return;
  }
  V49.darkScanning = true;
  const _darkWatchdogV5123 = setTimeout(() => {
    if (V49.darkScanning) {
      V49.darkScanning = false;
      renderFilterCabinCountsV49();
    }
  }, 10000);
  if (isManual) {
    V49.masterPool = "DARK_INFLOW";
    V49.subCond = "NONE";
  }
  renderFilterCabinCountsV49();
  if (isManual) showToast("📡 四级接力极速直扫中（约 2~5 秒）…", "info", 2200);

  const newsExSet = new Set(((STATE && Array.isArray(STATE.news_excluded_codes)) ? STATE.news_excluded_codes : []).map(normalizeCode6));
  const lhbMineObj = (STATE && STATE.lhb_mines_map && typeof STATE.lhb_mines_map === "object") ? STATE.lhb_mines_map : {};
  const steadySet = new Set(Object.keys(V49.shallowGoldMap || {}));

  try {
    // 第1级（主通道）：从本地 ANCHOR_MAP 提取低中位非ST主板代码池，直接用腾讯 qt.gtimg.cn 极速批量扫（绕开东财28页限流！）
    const codePoolSet = new Set();
    ((STATE && Array.isArray(STATE.dark_inflow_pool)) ? STATE.dark_inflow_pool : []).forEach((it) => {
      const c = normalizeCode6(it && it.code);
      if (c && (c.startsWith("60") || c.startsWith("00"))) codePoolSet.add(c);
    });
    Object.keys(ANCHOR_MAP || {}).forEach((c) => {
      if (!(c.startsWith("60") || c.startsWith("00"))) return;
      const anc = ANCHOR_MAP[c];
      if (!anc) return;
      const nm = String(anc.name || "");
      if (nm.toUpperCase().includes("ST") || nm.includes("退")) return;
      const g60 = Number(anc.g60 != null ? anc.g60 : (anc.gain60 != null ? anc.gain60 : 0));
      if (Number.isFinite(g60) && g60 >= 15) return;
      codePoolSet.add(c);
    });
    // V51.23: 按活跃成交额(amt20)优选前450只低中位主板活跃股（剔除僵尸小票），10次腾讯JSONP约1.5秒扫完绝不卡死
    const scanCodes = Array.from(codePoolSet)
      .filter((c) => !newsExSet.has(c) && !lhbMineObj[c])
      .sort((a, b) => Number((ANCHOR_MAP[b] && ANCHOR_MAP[b].amt20) || 0) - Number((ANCHOR_MAP[a] && ANCHOR_MAP[a].amt20) || 0))
      .slice(0, 450);

    const tqAll = {};
    const scanDeadline = Date.now() + 5500;
    const chunkSize = 45;
    const chunks = [];
    for (let i = 0; i < scanCodes.length; i += chunkSize) chunks.push(scanCodes.slice(i, i + chunkSize));
    for (let w = 0; w < chunks.length; w += 5) {
      if (Date.now() > scanDeadline) break;
      const wave = chunks.slice(w, w + 5);
      const resArr = await Promise.all(wave.map((grp) => Promise.race([
        fetchTencentL1Batch(grp).catch(() => ({})),
        new Promise((r) => setTimeout(() => r({}), 2800))
      ])));
      resArr.forEach((m) => {
        if (m && typeof m === "object") Object.assign(tqAll, m);
      });
    }

    const scannedCnt = Object.keys(tqAll).length;

    // 第3级（云端快照兜底）+ 第4级（本地不归零）：若本机连腾讯都不通（<100只），自动切云端 data.json 快照
    if (scannedCnt < 100) {
      const cloudRes = await fetchLocalDataJsonSafeV5119(6000);
      const cloudCnt = (STATE && Array.isArray(STATE.dark_inflow_pool)) ? STATE.dark_inflow_pool.length : 0;
      if (cloudRes.ok && cloudCnt > 0) {
        V49.liveDarkScanTs = 0;
        V49.liveDarkInflowMap = null;
        syncSafePoolsFromStateV515();
        renderFilterCabinCountsV49();
        renderLeftPoolCardsV49(isManual);
        if (isManual) showToast(`☁️ 本机行情暂不可达，已自动切换云端最新快照（共 ${cloudCnt} 只）`, "info", 3200);
      } else {
        const keepCnt = Object.keys(V49.darkInflowMap || {}).length;
        if (isManual) showToast(`⚠️ 网络暂断，已保留上一轮有效数据（共 ${keepCnt} 只，绝不清零）`, "warn", 3200);
      }
      return;
    }

    // 用腾讯实时数据做第一轮硬初筛（-10%~+2%、换手<=15%、市值15~600亿、外盘主动买盘占优）
    const preCands = [];
    Object.keys(tqAll).forEach((c) => {
      const tq = tqAll[c];
      if (!tq) return;
      const nm = String(tq.name || "").trim();
      if (!nm || nm.toUpperCase().includes("ST") || nm.includes("退")) return;
      const px = Number(tq.price || 0);
      const pct = Number(tq.chg || 99);
      const amtW = Number(tq.amtWan || 0);
      const hsl = Number(tq.hsl || 99);
      const mv = Number(tq.floatMv || 0);
      const outerR = Number(tq.outerRatio || 50);
      const actNetW = Number(tq.activeNetWan || 0);

      // V51.4 6年牛熊双盲铁闸: 仅放行 流派A(-7%~-3%) / 流派B(+2%~+5%) + 换手2%~6.5% + g60<15%
      const _isBandA = (pct >= -7.0 && pct <= -3.0);
      const _isBandB = (pct >= 2.0 && pct <= 5.0);
      if (px < 2.50 || !(_isBandA || _isBandB) || !(hsl >= 2.0 && hsl <= 6.5)) return;
      if (mv > 0 && !(mv >= 15 && mv <= 600)) return;
      const effMv = mv > 0 ? mv : 60;
      const minAmtW = effMv < 35 ? 1200 : (effMv < 100 ? 2000 : 4000);
      if (amtW < minAmtW) return;

      const anc = (typeof ANCHOR_MAP === "object" && ANCHOR_MAP[c]) ? ANCHOR_MAP[c] : null;
      const g60Raw = anc ? (anc.g60 != null ? Number(anc.g60) : (anc.gain60 != null ? Number(anc.gain60) : 0)) : 0;
      const gain60 = Number.isFinite(g60Raw) ? g60Raw : 0;
      if (gain60 >= 15) return;

      preCands.push({
        code: c, tq, effMv, minAmtW, gain60,
        preScore: (outerR - 47) * 2.5 + Math.min(25, (actNetW / Math.max(1, amtW)) * 100) + (pct <= 0 ? 4 : 0)
      });
    });

    preCands.sort((a, b) => b.preScore - a.preScore);
    const top50 = preCands.slice(0, 50);

    // 第1级精补：仅对前40只发1次东财四档请求（3.5秒硬超时，超时秒切第2级腾讯主动盘兜底！）
    let emMap = {};
    if (top50.length && typeof fetchEastmoney4TierBatch === "function") {
      try {
        emMap = await Promise.race([
          fetchEastmoney4TierBatch(top50.slice(0, 40).map(x => x.code)).catch(() => ({})),
          new Promise((r) => setTimeout(() => r({}), 3500))
        ]);
      } catch (_) { emMap = {}; }
    }
    const emHitCnt = Object.keys(emMap || {}).length;
    const isDegradedTencentOnly = (top50.length > 0 && emHitCnt < Math.min(3, top50.length));

    const verifiedHits = [];
    top50.forEach((item) => {
      const c = item.code;
      const tq = item.tq;
      const em = emMap[c] || null;
      const q4 = (typeof mergeFourSourceQuoteV49 === "function") ? mergeFourSourceQuoteV49(c, tq, em) : (V49.liveQt[c] || {});
      const px = Number(q4.price || tq.price || 0);
      const prevC = Number(q4.prevClose || tq.prevClose || px);
      const pct = Number(q4.chg != null ? q4.chg : tq.chg);
      const amtW = Number(q4.amtWan || tq.amtWan || 0);
      const hsl = Number(q4.hsl || tq.hsl || 0);
      const mv = item.effMv;
      const pe = Number(tq.pe || -1);
      const trueOuter = Number(q4.outerRatio != null ? q4.outerRatio : tq.outerRatio);

      // V51.4 严格执行 6 年牛熊双盲铁闸（绝不拿旧规则票混充）
      const _ucPre = (typeof getUnifiedChipAndResV51 === "function") ? getUnifiedChipAndResV51(c) : { ov05: 99, distResPct: 0, g60: item.gain60 };
      if (Number.isFinite(Number(_ucPre.ov05)) && Number(_ucPre.ov05) > 15.0) return;
      const _ancChk = (typeof ANCHOR_MAP === "object" && ANCHOR_MAP[c]) ? ANCHOR_MAP[c] : null;
      const _ma5Chk = _ancChk ? Number(_ancChk.ma5 || 0) : 0;
      const _hiNow = Number(q4.high || tq.high || px);
      const _loNow = Number(q4.low || tq.low || px);
      const _closePos = (_hiNow > _loNow) ? ((px - _loNow) / (_hiNow - _loNow)) : 0.5;

      let trueMing = 0;
      let trueDark = 0;
      if (!em || isDegradedTencentOnly) return; // 东财四档缺失时宁缺毋滥，绝不伪造明洗暗吸
      trueMing = Number(q4.mingWan != null ? q4.mingWan : (em.mainNetWan || 0));
      trueDark = Number(q4.calDarkWan != null ? q4.calDarkWan : (em.midNetWan || 0));

      const _hitA = (pct >= -7.0 && pct <= -3.0) && (trueMing > 0 && trueDark > 0) && (_ma5Chk <= 0 || px >= _ma5Chk);
      const _hitB = (pct >= 2.0 && pct <= 5.0) && (trueMing <= 0 && trueDark > 0) && (_closePos >= 0.60);
      if (!(_hitA || _hitB)) return;

      const totInW = Math.round((_hitA ? (trueMing + trueDark) : trueDark) * 10) / 10;
      const inflowRatio = amtW > 0 ? Math.round((totInW / amtW) * 1000) / 10 : 0;
      const mvAbsorb = mv > 0 ? Math.round((totInW / (mv * 10000)) * 100000) / 1000 : 0;
      const tierKey = _hitA ? "UNDERWATER" : "FLAT_RED";
      const tierLabel = _hitA ? "💎A·深水明暗双正" : "🟢B·低位明洗暗吸";
      const sFund = (pe > 0 && pe <= 40) ? 25 : (pe > 0 ? 18 : 12);
      const sLiq = amtW >= item.minAmtW * 1.8 ? 25 : 18;
      const safeSc = Math.min(100, sFund + sLiq + (item.gain60 <= 15 ? 25 : 18) + (hsl <= 8 ? 22 : 15));

      const anc = (typeof ANCHOR_MAP === "object" && ANCHOR_MAP[c]) ? ANCHOR_MAP[c] : null;
      const indName = String((em && em.ind) || (anc && anc.ind) || (q4 && q4.ind) || "A股").trim() || "A股";
      const rec = {
        code: c,
        name: String(tq.name || c).trim(),
        industry: indName,
        price: Math.round(px * 100) / 100,
        prev_close: Math.round(prevC * 100) / 100,
        pct: Math.round(pct * 100) / 100,
        tier_key: tierKey,
        tier_label: tierLabel,
        deep_drop_warn: pct < -5.0,
        dual_resonance_safe: steadySet.has(c),
        ming_wan: Math.round(trueMing * 10) / 10,
        an_wan: Math.round(trueDark * 10) / 10,
        total_inflow_wan: totInW,
        amt_wan: Math.round(amtW * 10) / 10,
        inflow_ratio_pct: inflowRatio,
        mv_absorb_pct: mvAbsorb,
        outer_ratio: Math.round(trueOuter * 10) / 10,
        hsl: Math.round(hsl * 100) / 100,
        stop_px: Math.round(px * 0.97 * 100) / 100,
        target_px: Math.round(px * 1.03 * 100) / 100,
        float_mv: Math.round(mv * 10) / 10,
        gain60: Math.round(item.gain60 * 10) / 10,
        safety_score: safeSc,
        signal_date: getBjNow().ymd,
        live_scanned: true,
        fallback_source: isDegradedTencentOnly ? "腾讯主动盘兜底" : "腾讯+东财四源"
      };
      const rowRef = findRowByCodeV49(c);
      const _uc = (typeof getUnifiedChipAndResV51 === "function") ? getUnifiedChipAndResV51(c) : { ov05: 20, distResPct: 3.8, g60: item.gain60 };
      const _scObj = (typeof computeUnifiedScore100 === "function") ? computeUnifiedScore100(c) : { score: 55 };
      const _da = (typeof calcDarkAlphaScoreV518 === "function")
        ? calcDarkAlphaScoreV518(c, rowRef, V49.liveQt[c], rec, px, (V49.liveQt[c] && V49.liveQt[c].vwap) || px, pct, hsl, _uc.ov05, _uc.distResPct, _uc.g60 || item.gain60, _scObj.score)
        : null;
      rec._alpha = _da ? _da.total : safeSc;
      verifiedHits.push(rec);
    });

    verifiedHits.sort((a, b) => {
      if ((b._alpha || 0) !== (a._alpha || 0)) return (b._alpha || 0) - (a._alpha || 0);
      if (b.mv_absorb_pct !== a.mv_absorb_pct) return b.mv_absorb_pct - a.mv_absorb_pct;
      return b.inflow_ratio_pct - a.inflow_ratio_pct;
    });

    const topHits = verifiedHits.slice(0, 25);
    const liveMap = {};
    topHits.forEach((r) => { liveMap[r.code] = r; });
    V49.liveDarkInflowMap = liveMap;
    V49.liveDarkScanTs = Date.now();
    if (STATE && typeof STATE === "object") STATE.dark_inflow_pool = topHits;
    syncSafePoolsFromStateV515();
    if (typeof snapshotCurrentDarkToObsV5111 === "function") snapshotCurrentDarkToObsV5111(false);
    renderFilterCabinCountsV49();
    renderLeftPoolCardsV49(isManual);
    if (isManual) {
      const qualCodes = filterCodesByActiveCabinV49("DARK_INFLOW", "NONE", "ALL");
      const uwCnt = qualCodes.filter((c) => V49.darkInflowMap[c] && V49.darkInflowMap[c].tier_key === "UNDERWATER").length;
      const frCnt = qualCodes.length - uwCnt;
      const cutCnt = Number(V49.darkFilteredOutCnt || 0);
      if (qualCodes.length === 0) {
        showToast(`✅ 已扫完主板 ${scannedCnt} 只，当前严格暗吸条件命中 0 只（非网络故障）`, "info", 3400);
      } else if (isDegradedTencentOnly) {
        showToast(`✅ 腾讯直扫完成（东财限流已切腾讯主动盘兜底）：合格 ${qualCodes.length} 只（💎水下 ${uwCnt} / 🟢微红 ${frCnt}）`, "info", 3800);
      } else {
        showToast(`✅ 四源暗吸严筛完成（扫${scannedCnt}只）：合格 ${qualCodes.length} 只（💎水下 ${uwCnt} / 🟢微红 ${frCnt}，踢除${cutCnt}只预警/低分）`, "info", 3600);
      }
    }
  } catch (_) {
    const keepCnt = Object.keys(V49.darkInflowMap || {}).length;
    if (isManual) showToast(`⚠️ 直扫异常，已保留原池 ${keepCnt} 只（绝不清零）`, "warn", 2600);
  } finally {
    clearTimeout(_darkWatchdogV5123);
    V49.darkScanning = false;
    renderFilterCabinCountsV49();
  }
}

/* V51.8 独立刷新浅水低开金矿池 */
async function refreshShallowGoldPoolV518() {
  showToast("🌊 正在拉取最新浅水低开金矿池与实时盘口…", "info", 1800);
  try {
    const res = await fetchLocalDataJsonSafeV5119(6000);
    V49.masterPool = "SHALLOW_GOLD";
    V49.subCond = "NONE";
    syncSafePoolsFromStateV515();
    if (typeof pollWatchPoolNow === "function") {
      try { await pollWatchPoolNow(true); } catch (_) {}
    }
    renderFilterCabinCountsV49();
    renderLeftPoolCardsV49(true);
    const cnt = Object.keys(V49.shallowGoldMap || {}).length;
    showToast(res.ok ? `✅ 浅水低开金矿已刷新：当前 ${cnt} 只` : `✅ 浅水金矿实时盘口已刷新：当前 ${cnt} 只（云端快照暂未联通）`, "info", 2400);
  } catch (_) {
    showToast("⚠️ 刷新浅水低开金矿异常，请稍后重试", "warn", 2000);
  }
}

/* V51.25 独立刷新 09:25 竞价双核池与实时盘口 */
async function refreshAuctionDualPoolV5125() {
  if (V49.auctionDualRefreshing) return;
  V49.auctionDualRefreshing = true;
  const _adWd = setTimeout(() => {
    if (V49.auctionDualRefreshing) {
      V49.auctionDualRefreshing = false;
      try { renderFilterCabinCountsV49(); } catch (_) {}
    }
  }, 10000);
  V49.masterPool = "AUCTION_DUAL";
  try { renderFilterCabinCountsV49(); } catch (_) {}
  showToast("⚡ 正在刷新 09:25 竞价双核池与实时行情…", "info", 1800);
  try {
    if (typeof loadShadowArenaDataV513 === "function") {
      await loadShadowArenaDataV513(true);
    }
    const cnt = filterCodesByActiveCabinV49("AUCTION_DUAL", "NONE", "ALL").length;
    renderFilterCabinCountsV49();
    renderLeftPoolCardsV49(true);
    showToast(`✅ 09:25 竞价双核已刷新：当前 ${cnt} 只`, "info", 2400);
  } catch (_) {
    showToast("⚠️ 刷新竞价双核异常，请稍后重试", "warn", 2200);
  } finally {
    clearTimeout(_adWd);
    V49.auctionDualRefreshing = false;
    try { renderFilterCabinCountsV49(); } catch (_) {}
  }
}

/* V51.9 一键全刷新（防并发重入 + 先扫池再全量补齐实时五档盘口） */
async function refreshAllPoolsV517() {
  if (V49.allRefreshing) return;
  const _schAllV5115 = (typeof getPickAndPrepScheduleV51 === "function") ? getPickAndPrepScheduleV51() : null;
  if (_schAllV5115 && _schAllV5115.isPreOpenWorkday) {
    V49.allRefreshing = true;
    renderFilterCabinCountsV49();
    try {
      if (typeof hydrateAnchorLiteAndLatestDataV49 === "function") await hydrateAnchorLiteAndLatestDataV49();
      try {
        const sResp = await fetch("./shadow_arena_state.json?t=" + Date.now(), { cache: "no-store" });
        if (sResp.ok) window.__SHADOW_ARENA_CACHE = await sResp.json();
      } catch (_) {}
      V49.liveDarkScanTs = 0;
      V49.liveDarkInflowMap = null;
      syncSafePoolsFromStateV515();
      if (typeof updateDataFreshnessPillV5114 === "function") updateDataFreshnessPillV5114();
      renderFilterCabinCountsV49();
      renderLeftPoolCardsV49(false);
      if (V49.focusCode && typeof refreshRightCabinLiveHeaderAndOb5V49 === "function") refreshRightCabinLiveHeaderAndOb5V49();
      showToast(`🌙 09:25开盘前：已同步上一交易日(${_schAllV5115.pickYmd.slice(5)})完整收盘数据（09:25开盘后点刷新自动切今日实时）`, "ok", 3400);
    } finally {
      V49.allRefreshing = false;
      renderFilterCabinCountsV49();
    }
    return;
  }
  V49.allRefreshing = true;
  const _allWatchdogV5123 = setTimeout(() => {
    V49.allRefreshing = false;
    V49.hunterScanning = false;
    V49.darkScanning = false;
    renderFilterCabinCountsV49();
  }, 12000);
  renderFilterCabinCountsV49();
  showToast("⚡ 正在一键全刷新全部 10 大策略池 + 实时行情 + 筹码…", "info", 2600);
  try {
    const _withTimeoutV5119 = (p, ms = 6500) => Promise.race([
      Promise.resolve(p).catch(() => {}),
      new Promise((r) => setTimeout(r, ms))
    ]);
    await _withTimeoutV5119(fetchLocalDataJsonSafeV5119(3500), 4000);
    if (typeof refreshLiveMarketBreadthV568 === "function") {
      await _withTimeoutV5119(refreshLiveMarketBreadthV568(true), 3800);
    }
    // V53.3 同步刷新 shadow_arena_state.json（覆盖 09:25 竞价双核）与 anchor_lite
    try {
      const sResp = await _withTimeoutV5119(fetch("./shadow_arena_state.json?t=" + Date.now(), { cache: "no-store" }), 3500);
      if (sResp && sResp.ok) {
        window.__SHADOW_ARENA_CACHE = await sResp.json();
        if (typeof hydrateShadowArenaV511 === "function") hydrateShadowArenaV511();
      }
    } catch (_) {}
    if (typeof hydrateAnchorLiteAndLatestDataV49 === "function") {
      await _withTimeoutV5119(hydrateAnchorLiteAndLatestDataV49(), 4500);
    }
    syncSafePoolsFromStateV515();
    await _withTimeoutV5119(scanDarkInflowLiveV517(false), 6500);
    V49.darkScanning = false;
    if (typeof scanHunterTodayRetroV49 === "function") {
      await _withTimeoutV5119(scanHunterTodayRetroV49(false), 5500);
      V49.hunterScanning = false;
    }
    syncSafePoolsFromStateV515();
    if (typeof pollWatchPoolNow === "function") {
      await _withTimeoutV5119(pollWatchPoolNow(true), 4500);
    }
    if (typeof loadHistoryVerifyDataV534 === "function") {
      _withTimeoutV5119(loadHistoryVerifyDataV534(true), 3000);
    }
    renderFilterCabinCountsV49();
    renderLeftPoolCardsV49(false);
    if (V49.focusCode && typeof refreshRightCabinLiveHeaderAndOb5V49 === "function") refreshRightCabinLiveHeaderAndOb5V49();
    const kwCnt = Object.keys(V49.kwResonanceMap || {}).length;
    const p2Cnt = filterCodesByActiveCabinV49("THREE_LINE", "P2_GAP_K3", V49.threeLineCohort).length;
    const p3Cnt = filterCodesByActiveCabinV49("THREE_LINE", "P4_QUAD_K3", V49.threeLineCohort).length;
    const anCnt = Object.keys(V49.antiNukeLongLegMap || {}).length;
    const xsCnt = Object.keys(V49.xushiTailMap || {}).length;
    const adCnt = Object.keys(V49.auctionDualMap || {}).length;
    const diCnt = filterCodesByActiveCabinV49("DARK_INFLOW", "NONE", "ALL").length;
    const hCnt = filterCodesByActiveCabinV49("HUNTER", "NONE", "ALL").length;
    const holdCnt = Object.values(V49.holdingsMap || {}).filter(x => x && !x.sold).length;
    showToast(`✅ 全10池+历史账本已刷新：关键词${kwCnt} · P2:${p2Cnt} · P3:${p3Cnt} · 双核${adCnt} · 暗吸${diCnt} · 追击${hCnt} · 反核${anCnt} · 蓄势${xsCnt} · 持仓${holdCnt}`, "ok", 3800);
  } finally {
    clearTimeout(_allWatchdogV5123);
    V49.allRefreshing = false;
    V49.hunterScanning = false;
    V49.darkScanning = false;
    renderFilterCabinCountsV49();
  }
}

/* 空间&猎手图层开关 + 日K精简/全12字切换 */
function toggleSpaceLayerV49() {
  V49.spaceLayerOn = !V49.spaceLayerOn;
  const btn = document.getElementById("btnToggleSpaceLayer");
  if (btn) {
    btn.textContent = V49.spaceLayerOn ? "📐空间&猎手图层:开" : "📐空间&猎手图层:关";
    btn.classList.toggle("gold-act", V49.spaceLayerOn);
  }
  if (V49.focusCode && V49.leftChartTab === "fs") {
    renderLeftTriIntradayChartV49(V49.focusCode);
  }
}

function toggleKline12WordsV50() {
  V49.klineFull12Words = !V49.klineFull12Words;
  const btn = document.getElementById("btnToggleKline12Words");
  if (btn) {
    btn.textContent = V49.klineFull12Words ? "🏷️全字:开" : "🏷️全字:关";
    btn.classList.toggle("gold-act", V49.klineFull12Words);
  }
  if (V49.focusCode && V49.leftChartTab === "dk") {
    renderActiveLeftMainChartV49(V49.focusCode);
  }
}

function toggleKlineMaLinesV53() {
  V49.klineShowMa = !V49.klineShowMa;
  const btn = document.getElementById("btnToggleKlineMa");
  if (btn) {
    btn.textContent = V49.klineShowMa ? "📈均线:开" : "📈均线:关";
    btn.classList.toggle("gold-act", V49.klineShowMa);
  }
  if (V49.focusCode && V49.leftChartTab === "dk") {
    renderActiveLeftMainChartV49(V49.focusCode);
  }
}

/* 实色4段进度尺 + 当前价位高亮发光胶囊 + 微观四小格实时渲染 */
/* V51.27 全站唯一线性四色价位标尺真源（外卡与详情页1:1严格同源，零坐标扭曲） */
function computeRulerLinearSegmentsV5127(px, rul, uv) {
  const stopPx = Number((rul && rul.stopPx) || 0);
  const anchorPx = Number((rul && rul.anchorPx) || 0);
  const halfPx = Number((rul && rul.halfPx) || 0);
  const fullPx = Number((rul && rul.fullPx) || 0);
  if (!(stopPx > 0 && fullPx > stopPx)) {
    return { valid: false, ratio: 50, p1: 25, p2: 50, p3: 80, tickBuy: 35, tickHalf: 75, tickRes: 96 };
  }
  const span = Math.max(0.01, fullPx - stopPx);
  const toPct = (v) => Math.max(0, Math.min(100, ((v - stopPx) / span) * 100));
  const ratio = (px > 0) ? Math.max(2, Math.min(98, toPct(px))) : 50;

  if (rul && rul.isHolding) {
    const pCost = Math.max(4, Math.min(82, toPct(Math.max(stopPx, anchorPx))));
    const pHalf = Math.max(pCost + 4, Math.min(94, toPct(Math.max(anchorPx, halfPx))));
    const pRes = Math.max(pHalf + 2, 96);
    return { valid: true, ratio, p1: pCost, p2: pHalf, p3: pRes, tickBuy: pCost, tickHalf: pHalf, tickRes: pRes };
  }

  const bs = (uv && uv.buyBandSpec) || {};
  const rawLo = Number(bs.loPx) > 0 ? Number(bs.loPx) : anchorPx;
  const rawHi = Number(bs.hiPx) > 0 ? Number(bs.hiPx) : anchorPx;
  const buyLo = Math.max(stopPx, Math.min(rawLo, rawHi));
  const buyHi = Math.max(buyLo, Math.max(rawLo, rawHi));

  let p1 = toPct(buyLo);
  let p2 = toPct(buyHi);
  const pHalf = Math.max(p2 + 2, Math.min(96, toPct(Math.max(buyHi, halfPx))));
  // 若真实买带极窄(<6%)，围绕买带中心对称保底6%肉眼可见宽度，绝不侵入卖半区
  if (p2 - p1 < 6) {
    const mid = (p1 + p2) / 2;
    p1 = Math.max(2, mid - 3);
    p2 = Math.min(pHalf - 1, p1 + 6);
    p1 = Math.max(2, p2 - 6);
  }
  const p3 = Math.max(p2 + 1, Math.min(96, pHalf));
  return { valid: true, ratio, p1, p2, p3, tickBuy: (p1 + p2) / 2, tickHalf: p3, tickRes: 96 };
}

function updateRulerVisualSegmentsAndMicro4V49(code, px, rul, qt) {
  const stopPx = Number(rul.stopPx || 0);
  const buyPx = Number(rul.anchorPx || 0);
  const halfPx = Number(rul.halfPx || 0);
  const fullPx = Number(rul.fullPx || 0);
  const thumb = document.getElementById("rdProgThumb");
  const pill = document.getElementById("rdProgCurPill");
  const ordBoxes = document.querySelectorAll(".order4-grid .ord-box");
  ordBoxes.forEach(b => b.classList.remove("ord-hit"));

  if (px > 0 && stopPx > 0 && fullPx > stopPx) {
    const uvR = evalUnifiedBuyVerdictV51(code);
    const seg = computeRulerLinearSegmentsV5127(px, rul, uvR);
    const wStop = seg.p1;
    const wBuy = Math.max(0, seg.p2 - seg.p1);
    const wHalf = Math.max(0, seg.p3 - seg.p2);
    const wRes = Math.max(0, 100 - seg.p3);

    const setW = (id, pct) => { const el = document.getElementById(id); if (el) el.style.width = `${pct.toFixed(1)}%`; };
    const setL = (id, pct) => { const el = document.getElementById(id); if (el) el.style.left = `${pct.toFixed(1)}%`; };
    setW("rdSegStop", wStop); setW("rdSegBuy", wBuy); setW("rdSegHalf", wHalf); setW("rdSegRes", wRes);
    setL("rdTickBuy", seg.tickBuy); setL("rdTickHalf", seg.tickHalf); setL("rdTickRes", seg.tickRes);

    const ratio = seg.ratio;
    let zoneCls = "zone-buy", zoneTxt = `🟢达标可买 ${px.toFixed(2)}`, hitOrdIdx = 0;
    if (rul.isHolding) {
      if (px <= stopPx * 1.008) {
        zoneCls = "zone-stop"; zoneTxt = `🔴逼近止损 ${px.toFixed(2)}`; hitOrdIdx = 1;
      } else if (px >= fullPx * 0.992) {
        zoneCls = "zone-res"; zoneTxt = `🔵触达目标 ${px.toFixed(2)}`; hitOrdIdx = 3;
      } else if (px >= halfPx * 0.995) {
        zoneCls = "zone-half"; zoneTxt = `🟡达卖半线 ${px.toFixed(2)}`; hitOrdIdx = 2;
      } else {
        zoneCls = "zone-buy"; zoneTxt = `💼持仓安全 ${px.toFixed(2)}`; hitOrdIdx = 0;
      }
    } else if (uvR.verdictTone === "ban") {
      zoneCls = "zone-stop"; zoneTxt = `🚫禁止买 ${px.toFixed(2)}`; hitOrdIdx = -1;
    } else if (uvR.verdictTone === "lock") {
      zoneCls = "zone-half"; zoneTxt = `🔒${uvR.sch.prepShort}备战 ${px.toFixed(2)}`; hitOrdIdx = -1;
    } else if (uvR.canBuyNow) {
      zoneCls = "zone-buy"; zoneTxt = `🟢达标可买 ${px.toFixed(2)}`; hitOrdIdx = 0;
    } else if (px <= stopPx * 1.008) {
      zoneCls = "zone-stop"; zoneTxt = `🔴逼近止损 ${px.toFixed(2)}`; hitOrdIdx = 1;
    } else {
      zoneCls = "zone-half"; zoneTxt = `🟡观察等待 ${px.toFixed(2)}`; hitOrdIdx = -1;
    }
    if (thumb) {
      thumb.style.left = `${ratio.toFixed(1)}%`;
      thumb.className = `prog-thumb ${zoneCls}`;
    }
    if (pill) {
      pill.className = `prog-cur-pill ${zoneCls}`;
      pill.textContent = zoneTxt;
    }
    if (hitOrdIdx >= 0 && ordBoxes[hitOrdIdx]) ordBoxes[hitOrdIdx].classList.add("ord-hit");
  } else if (pill) {
    pill.className = "prog-cur-pill zone-buy";
    pill.textContent = px > 0 ? `现价 ${px.toFixed(2)}` : "现价待同步";
  }

  // 更新微观四小格
  const vwap = Number(qt.vwap || px || 0);
  const hiPx = Number(qt.high || px || 0);
  const distHi = (hiPx > 0 && px > 0) ? (((px - hiPx) / hiPx) * 100) : 0;
  const aboveVw = px >= vwap * 0.999;
  const setTxt = (id, t, cls) => {
    const el = document.getElementById(id);
    if (!el) return;
    el.textContent = t;
    if (cls !== undefined) el.className = cls;
  };
  setTxt("m4VwapVal", vwap > 0 ? `${vwap.toFixed(2)} ${aboveVw ? "▲站稳" : "▼水下"}` : "--", `micro4-v ${aboveVw ? "up" : "dn"}`);
  setTxt("m4VwapSub", `均价差 ${vwap > 0 ? (((px - vwap) / vwap) * 100 >= 0 ? "+" : "") + (((px - vwap) / vwap) * 100).toFixed(2) : "--"}% · 距日高 ${distHi.toFixed(1)}%`);

  const calW = Number(qt.calDarkWan || 0);
  const mingW = Number(qt.mingWan || 0);
  const midW = Number(qt.midNetWan ?? qt.midWan ?? 0);
  const _ftag = qt.flowDateTag ? ` · ${qt.flowDateTag}` : "";
  setTxt("m4FlowVal", `${calW >= 0 ? "+" : ""}${Math.round(calW)}万`, `micro4-v ${calW >= 0 ? "up" : "dn"}`);
  setTxt("m4FlowSub", `东财明盘 ${mingW >= 0 ? "+" : ""}${Math.round(mingW)}万 · 中单 ${midW >= 0 ? "+" : ""}${Math.round(midW)}万${_ftag}`);
