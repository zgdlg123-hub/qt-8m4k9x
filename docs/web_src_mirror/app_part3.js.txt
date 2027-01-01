
  if (battleEl) {
    const us43 = (getStrategyRules().unified_scoring_v43 || {});
    const goldOvMax = Number(us43.golden_slot_ov05_max ?? 15.0);
    const maxPerInd = Math.max(1, Number(us43.golden_slot_max_per_industry ?? 1));
    const battleChips = [];
    const seenDipInd = {};
    const t1Rows = (STATE.rows || []).filter(r => r && r.code && detectCohortV49(r) === "T1_TODAY" && !isExpiredT1PickV50(r));
    t1Rows.sort((a, b) => {
      const oa = Number((a.deep_audit && a.deep_audit.ov_0_5_pct) ?? a.ov05_pct ?? 99);
      const ob = Number((b.deep_audit && b.deep_audit.ov_0_5_pct) ?? b.ov05_pct ?? 99);
      const la = oa <= goldOvMax ? 1 : 0;
      const lb = ob <= goldOvMax ? 1 : 0;
      if (la !== lb) return lb - la;
      return Number((b.four_lines && b.four_lines.r0_score) || 0) - Number((a.four_lines && a.four_lines.r0_score) || 0);
    });

    t1Rows.forEach((r) => {
      const c = normalizeCode6(r.code);
      const qt = V49.liveQt[c] || {};
      const anc = ANCHOR_MAP[c] || {};
      const od = getOpenDecisionBreakdown(c, r, qt);
      const lk = detectThreeLineKeyV49(r);
      const ov05 = Number((r.deep_audit && r.deep_audit.ov_0_5_pct) ?? r.ov05_pct ?? anc.ov05 ?? 99);
      const indKey = String(qt.ind || r.real_industry || anc.ind || r.hy_name || "").replace(/\(精准\)|（精准）|行业|\s+/g, "").trim();
      const recExit = formatExitTrackShortV50(getRecommendedExitTrackV50(c));
      if (od.codeTag === "IN_DIP_BAND") {
        if (ov05 > goldOvMax) return;
        if (indKey && (seenDipInd[indKey] || 0) >= maxPerInd) return;
        if (indKey) seenDipInd[indKey] = (seenDipInd[indKey] || 0) + 1;
        if (lk === "P2_GAP_K3" || lk === "P4_QUAD_K3") battleChips.push(`<span class="arc-chip buy" onclick="selectFocusStockV49('${c}', true)">🟢P2/P3水下 <b>${esc(r.name)}</b> <span style="color:var(--ok);">${esc(od.shortBadge)}</span> <span style="color:var(--gold);font-size:10.2px;">·${esc(recExit)}</span></span>`);
      } else if (lk === "P1_ZT_LOW" && (od.codeTag === "P1_HIGH_OPEN_RELAY" || od.codeTag === "P1_STRONG_HIGH_OPEN_WAIT")) {
        /* P1高开接力已下架 */
      } else if (lk === "P2_GAP_K3" && od.codeTag === "P2_TAIL_SHRINK_WIN") {
        battleChips.push(`<span class="arc-chip buy" onclick="selectFocusStockV49('${c}', true)">🟢P2尾盘14:50 <b>${esc(r.name)}</b> <span style="color:var(--ok);">P2尾盘大面3%</span> <span style="color:var(--gold);font-size:10.2px;">·SW3三日卖半</span></span>`);
      }
    });

    const saHunterKeys = new Set(["H_WARM_DEEP_SUP_SUCK", "H_LOW_BIG_YIN_REV", "H_STRONG_ZHA_REV", "H_STRONG_FIRST_ZT_GRAB", "H_STRONG_RESEAL"]);
    Object.keys(V49.hunterArchive || {}).forEach((c) => {
      const hRec = V49.hunterArchive[c];
      if (!hRec || !saHunterKeys.has(hRec.primaryKey)) return;
      const uvH = evalUnifiedBuyVerdictV51(c);
      if (!uvH.canBuyNow) return;
      const hb = HUNTER_6Y_BENCHMARKS_SSOT[hRec.primaryKey] || {};
      const nm = getStockDisplayNameV51(c, findRowByCodeV49(c), V49.liveQt[c], ANCHOR_MAP[c]);
      const exS = formatExitTrackShortV50(getRecommendedExitTrackV50(c));
      battleChips.push(`<span class="arc-chip buy" onclick="selectFocusStockV49('${c}', true)">👑S/A+猎手 <b>${esc(nm)}</b> <span style="color:var(--gold);">${esc(hb.shortCn || hRec.primaryKey)}</span> <span style="color:var(--txt-2);font-size:10.2px;">·${esc(exS)}</span></span>`);
    });

    const _schArc = getPickAndPrepScheduleV51();
    if (_schArc.isAfterCloseOrOffDay) {
      const prepRows = (STATE.rows || []).filter(r => r && r.code && detectCohortV49(r) === "T0_NEXT" && (detectThreeLineKeyV49(r) === "P2_GAP_K3" || detectThreeLineKeyV49(r) === "P4_QUAD_K3"));
      const prepCnt = prepRows.length;
      const prepSummary = prepRows.slice(0, 3).map((r) => {
        const lk = detectThreeLineKeyV49(r);
        const lkNm = lk === "P1_ZT_LOW" ? "P1首板" : (lk === "P2_GAP_K3" ? "P2跳空" : "P3微盘");
        return `<span class="arc-chip buy" style="cursor:pointer;" onclick="selectFocusStockV49('${normalizeCode6(r.code)}', true)">${lkNm} <b>${esc(r.name)}</b></span>`;
      }).join("");
      battleEl.innerHTML = `<span class="arc-lbl buy">🔵${_schArc.prepLabel}新选(${prepCnt})</span>${prepSummary || `<span style="font-size:11.2px;color:var(--txt-2);">当前已休市 · 暂无P2/P3新选</span>`}<span style="font-size:10.6px;color:var(--txt-3);">（含P2跳空/P3微盘 · ${_schArc.prepShort} 09:25 核验开盘入带）</span><button type="button" class="pill-btn" style="padding:1px 7px;font-size:10.4px;" onclick="setMasterFilterV49('THREE_LINE')">🎯看P2/P3池(${prepCnt})</button>`;
    } else if (battleChips.length) {
      battleEl.innerHTML = `<span class="arc-lbl buy">🚀四轨发车(${battleChips.length})</span>${battleChips.slice(0, 10).join("")}`;
    } else {
      battleEl.innerHTML = `<span class="arc-lbl buy">🚀主战发车(0)</span><span style="font-size:11.2px;color:var(--txt-3);">主战轨道今日暂无可买发车标（1P2/P3水下 / 2S·A+独立猎手 / 3P2尾盘14:50守MA10）</span><button type="button" class="pill-btn" style="padding:1px 7px;font-size:10.4px;" onclick="setMasterFilterV49('THREE_LINE')">🎯P2/P3双盾池</button><button type="button" class="pill-btn" style="padding:1px 7px;font-size:10.4px;" onclick="setMasterFilterV49('HUNTER')">📡S/A独立猎手</button>`;
    }
  }

  if (streamEl) {
    // 补充今日 09:25 昨选 T+1 入低吸甜区票到提醒条
    const t1InBandChips = [];
    (STATE.rows || []).forEach((r) => {
      if (!r || !r.code || detectCohortV49(r) !== "T1_TODAY") return;
      const c = normalizeCode6(r.code);
      const od = getOpenDecisionBreakdown(c, r, V49.liveQt[c]);
      if (od.allowTodayBuy) {
        t1InBandChips.push(`<span class="arc-chip buy" onclick="selectFocusStockV49('${c}', true)">🎯T+1入带 <b>${esc(r.name)}</b> <span style="color:var(--dn);">${esc(od.shortBadge)}</span></span>`);
      }
    });

    const recentStream = V49.alertStream.slice(0, 8).map((it) => {
      const inStar = V49.starSet.has(it.code);
      const addBtn = (!inStar && it.canAddPool)
        ? `<button type="button" class="mini-add-btn" onclick="event.stopPropagation();quickAddHunterToStarV49('${it.code}')">➕入池</button>`
        : "";
      return `<span class="arc-chip ${esc(it.level || "")}" onclick="selectFocusStockV49('${it.code}', true)">
        <span style="color:var(--txt-3);font-size:10px;">${esc(it.hm)}</span>
        <span style="color:var(--gold);">${esc(it.tag)}</span>
        <b>${esc(it.name)}</b>
        <span style="font-size:10.6px;color:var(--txt-2);">${esc(String(it.msg || "").slice(0, 26))}</span>
        ${addBtn}
      </span>`;
    }).join("");

    const bodyHtml = (t1InBandChips.join("") + recentStream) || `<span style="font-size:11.2px;color:var(--txt-3);">盘中 10s全市场急涨快扫 + 18s全维精验自动巡航中（命中严苛起爆/09:25昨选入带将0.1s响铃置顶）</span>`;
    streamEl.innerHTML = `<span class="arc-lbl stream" onclick="openAlertStreamModal()" style="cursor:pointer;">🔔实时哨舱(${V49.alertStream.length}) ▾</span>${bodyHtml}`;
  }
  if (typeof renderLiveSurgeStripV569 === "function") renderLiveSurgeStripV569();
}

function getXushiTailLatestSigDateV570() {
  const xm = V49.xushiTailMap || {};
  let maxDt = String(
    (V49.xushiTailMeta && (V49.xushiTailMeta.trade_date || V49.xushiTailMeta.signal_date)) ||
    (STATE && STATE.xushi_tail_meta && (STATE.xushi_tail_meta.trade_date || STATE.xushi_tail_meta.signal_date)) || ""
  ).slice(0, 10);
  Object.values(xm).forEach((it) => {
    const sd = String((it && it.signal_date) || "").slice(0, 10);
    if (sd && sd > maxDt) maxDt = sd;
  });
  return maxDt;
}

function getLiveRadarCountsV570() {
  const s = Array.isArray(V49.liveSurgeListV569) ? V49.liveSurgeListV569 : [];
  const p = Array.isArray(V49.livePullbackListV570) ? V49.livePullbackListV570 : [];
  const u = Array.isArray(V49.liveUnsealListV570) ? V49.liveUnsealListV570 : [];
  const uniq = new Set([...s, ...p, ...u].map((x) => x.code));
  return { surge: s.length, pull: p.length, unseal: u.length, total: uniq.size };
}

function updateLiveSurgeRadarBadgeV570() {
  const el = document.getElementById("liveSurgeRadarFabBadgeV570");
  if (!el) return;
  el.textContent = String(getLiveRadarCountsV570().total || 0);
}

function openLiveSurgeRadarPageV570(tab = null, fromDetailBack = false, fromPopState = false) {
  if (V49.activePage === "home") window.__POOL_SCROLL_Y = window.scrollY || 0;
  window.__RETURN_TO_RADAR_V570 = false;
  window.__RETURN_TO_AI_DESK = false;
  window.__RETURN_TO_HISTORY_V534 = false;
  if (tab) V49.radarTabV570 = tab;
  if (!V49.radarTabV570) V49.radarTabV570 = "ALL";
  V49.activePage = "radar";
  document.body.classList.remove("v50-page-home", "v50-page-detail", "v50-page-aidesk", "v50-page-history");
  document.body.classList.add("v50-page-radar");
  if (typeof syncBottomDockV5826 === "function") syncBottomDockV5826();
  if (!fromPopState && window.history && window.history.pushState) {
    try { window.history.pushState({ page: "radar" }, "", "#radar"); } catch (_) {}
  }
  renderOpenFundMonitorCabinV586();
  renderLiveSurgeRadarPageV570(false);
  const targetY = fromDetailBack ? Number(window.__RADAR_SCROLL_Y || 0) : 0;
  window.scrollTo({ top: targetY > 0 ? targetY : 0, behavior: "instant" });
  if (typeof pollOpenFundMonitor3sV586 === "function") pollOpenFundMonitor3sV586(true);
  if (typeof pollAuctionZtPredictV5816 === "function") pollAuctionZtPredictV5816(false);
  if (typeof refreshSectorPanoramaV5817 === "function") refreshSectorPanoramaV5817(false);
  if (typeof runHunterPulse6s === "function") runHunterPulse6s(true);
}

function switchRadarTabV570(tab) {
  V49.radarTabV570 = tab || "ALL";
  renderLiveSurgeRadarPageV570(false);
  if (V49.radarTabV570 === "AUCTION_ZT" && typeof pollAuctionZtPredictV5816 === "function") {
    pollAuctionZtPredictV5816(true);
  }
}

function openStockFromRadarV570(code) {
  const c = normalizeCode6(code);
  if (!c) return;
  window.__RADAR_SCROLL_Y = window.scrollY || 0;
  window.__RETURN_TO_RADAR_V570 = true;
  window.__RETURN_TO_AI_DESK = false;
  window.__RETURN_TO_HISTORY_V534 = false;
  selectFocusStockV49(c, true);
  if (typeof syncBottomDockV5826 === "function") syncBottomDockV5826();
}

function _fmtWanSignedV570(val) {
  const n = Number(val || 0);
  return Math.abs(n) >= 10000
    ? `${n > 0 ? "+" : ""}${(n / 10000).toFixed(2)}亿`
    : `${n > 0 ? "+" : ""}${Math.round(n)}万`;
}

/* ==================== V58.6 🎯 3秒VIP开盘资金监控舱 × 分情况双轨进场引擎 ==================== */
const KEY_OPEN_FUND_PINS_V586 = "DWL_OPEN_FUND_PINS_V586";
const KEY_OPEN_FUND_DISMISS_V586 = "DWL_OPEN_FUND_DISMISS_V586";

function _loadTodayOpenFundStoreV586(key) {
  try {
    const bj = (typeof getBjNow === "function") ? getBjNow() : { ymd: "" };
    const raw = JSON.parse(localStorage.getItem(key) || "{}");
    if (raw && raw.ymd === bj.ymd && Array.isArray(raw.codes)) return raw.codes;
  } catch (_) {}
  return [];
}

function _saveTodayOpenFundStoreV586(key, codes) {
  try {
    const bj = (typeof getBjNow === "function") ? getBjNow() : { ymd: "" };
    const uniq = Array.from(new Set((codes || []).map(normalizeCode6).filter(Boolean))).slice(0, 20);
    localStorage.setItem(key, JSON.stringify({ ymd: bj.ymd, codes: uniq }));
  } catch (_) {}
}

function pinCodeToOpenFundMonitorV586(ev, code, srcLabel = "手动盯盘") {
  if (ev && ev.stopPropagation) ev.stopPropagation();
  const c = normalizeCode6(code);
  if (!c) return;
  const pins = _loadTodayOpenFundStoreV586(KEY_OPEN_FUND_PINS_V586);
  if (!pins.includes(c)) {
    pins.unshift(c);
    _saveTodayOpenFundStoreV586(KEY_OPEN_FUND_PINS_V586, pins);
  }
  const dis = _loadTodayOpenFundStoreV586(KEY_OPEN_FUND_DISMISS_V586).filter((x) => x !== c);
  _saveTodayOpenFundStoreV586(KEY_OPEN_FUND_DISMISS_V586, dis);
  if (!V49.openFundSrcHintV586) V49.openFundSrcHintV586 = {};
  V49.openFundSrcHintV586[c] = srcLabel;
  if (typeof showToast === "function") showToast(`🎯 已将 ${c} 加入顶部 3秒VIP开盘资金监控舱`, "ok", 2200);
  pollOpenFundMonitor3sV586(true);
}

function removeOpenFundMonitorCodeV586(ev, code) {
  if (ev && ev.stopPropagation) ev.stopPropagation();
  const c = normalizeCode6(code);
  if (!c) return;
  const pins = _loadTodayOpenFundStoreV586(KEY_OPEN_FUND_PINS_V586).filter((x) => x !== c);
  _saveTodayOpenFundStoreV586(KEY_OPEN_FUND_PINS_V586, pins);
  const dis = _loadTodayOpenFundStoreV586(KEY_OPEN_FUND_DISMISS_V586);
  if (!dis.includes(c)) {
    dis.push(c);
    _saveTodayOpenFundStoreV586(KEY_OPEN_FUND_DISMISS_V586, dis);
  }
  renderOpenFundMonitorCabinV586();
}

function promptAddOpenFundCodeV586() {
  const inp = window.prompt("输入 6 位主板股票代码加入 3 秒开盘资金监控舱（如 605006）：");
  if (!inp) return;
  const c = normalizeCode6(inp);
  if (!c || c.length !== 6) {
    if (typeof showToast === "function") showToast("⚠️ 请输入有效的 6 位股票代码", "warn", 2200);
    return;
  }
  pinCodeToOpenFundMonitorV586(null, c, "➕手动");
}

function classifyGrayTierV587(isGray, reasonInput, rec) {
  if (!isGray) return { tier: "MAIN", badge: "", shortReason: "" };
  const rParts = [];
  if (Array.isArray(reasonInput)) rParts.push(...reasonInput);
  else if (reasonInput) rParts.push(String(reasonInput));
  if (rec) {
    if (Array.isArray(rec.v525_reasons)) rParts.push(...rec.v525_reasons);
    if (Array.isArray(rec.gray_reasons)) rParts.push(...rec.gray_reasons);
    if (rec.gray_reason) rParts.push(String(rec.gray_reason));
    if (rec.v525_gray_reason) rParts.push(String(rec.v525_gray_reason));
  }
  const txt = rParts.map((x) => String(x || "").trim()).filter(Boolean).join(" · ");
  const hasHardKw = /Db=|偏重|重套|贴身|铁板|共振强墙|强压|强墙|重盘|>80亿|大盘|M1|M3|恐慌|空仓|退潮|股灾|失血|孤立日|跌停|禁买|熔断|高位|解禁|黑天鹅|死墙|换手/i.test(txt);
  const hasHardStruct = Boolean(rec && rec.is_resonance_wall === true);
  const isSectorOnly = !hasHardKw && !hasHardStruct && /同行业涨停|板块\d*涨停|缺板块|非S级|孤立/.test(txt);
  if (isSectorOnly) {
    const mZt = txt.match(/(\d+)\s*(?:<4家|涨停)/);
    const ztLbl = mZt ? `${mZt[1]}涨停` : "缺主线";
    return { tier: "SOFT_GRAY", badge: `🟡软灰·缺板块(${ztLbl})`, shortReason: `仅缺昨日板块涨停(${ztLbl})` };
  }
  let hardShort = "结构硬伤";
  const mDb = txt.match(/Db=([0-9.]+)/i);
  if (mDb) hardShort = `重套Db${mDb[1]}`;
  else if (/共振强墙|强墙|强压/.test(txt)) hardShort = "共振强墙";
  else if (/重盘|>80亿/.test(txt)) hardShort = "重盘>80亿";
  else if (/M1|M3|恐慌|空仓|退潮|股灾|失血/.test(txt)) hardShort = "大盘防守";
  else if (/孤立日/.test(txt)) hardShort = "孤立日";
  else if (/贴身|铁板|重套/.test(txt)) hardShort = "贴身重套";
  else if (txt) hardShort = txt.replace(/^\[?灰[·:]?/, "").slice(0, 14);
  return { tier: "HARD_GRAY", badge: `⛔硬灰·${hardShort}`, shortReason: txt || hardShort };
}

function collectOpenFundMonitorTargetsV586() {
  if (typeof syncSafePoolsFromStateV515 === "function") syncSafePoolsFromStateV515();
  const dismissed = new Set(_loadTodayOpenFundStoreV586(KEY_OPEN_FUND_DISMISS_V586));
  const pins = _loadTodayOpenFundStoreV586(KEY_OPEN_FUND_PINS_V586);
  const targets = new Map();
  const skippedHardGray = new Set();
  const addTarget = (code, rec, poolName, bandLo, bandHi, side, isGray, grayReason, exitRule, forcePin = false) => {
    const c = normalizeCode6(code);
    if (!c || dismissed.has(c)) return;
    const nm = String((rec && rec.name) || (ANCHOR_MAP[c] && ANCHOR_MAP[c].name) || c).trim();
    if (!classifyStockBoardV49(c, nm).isMainboardNonSt) return;
    const gCls = forcePin ? { tier: "MAIN", badge: "", shortReason: "" } : classifyGrayTierV587(Boolean(isGray), grayReason, rec);
    // V58.7 硬伤灰（重套Db>0.8 / 强墙 / 重盘>80亿 / M1股灾）彻底不自动进3秒VIP监控舱
    if (!forcePin && gCls.tier === "HARD_GRAY") {
      if (!targets.has(c)) skippedHardGray.add(c);
      return;
    }
    skippedHardGray.delete(c);
    if (!targets.has(c)) {
      targets.set(c, {
        code: c, name: nm,
        ind: String((rec && (rec.ind || rec.industry)) || (ANCHOR_MAP[c] && ANCHOR_MAP[c].ind) || "主板").trim(),
        pools: [poolName],
        bandLo: Number(bandLo ?? -5.0),
        bandHi: Number(bandHi ?? 1.0),
        side: side || "UNDER",
        poolGray: gCls.tier !== "MAIN",
        grayTier: gCls.tier,
        grayBadge: gCls.badge,
        grayReason: gCls.shortReason,
        exitRule: exitRule || "卖:+4%卖半/保本/余半追踪",
        isPinned: Boolean(forcePin),
        refClose: Number((rec && (rec.price || rec.prev_close)) || (ANCHOR_MAP[c] && ANCHOR_MAP[c].c) || 0)
      });
    } else {
      const ex = targets.get(c);
      if (!ex.pools.includes(poolName)) ex.pools.push(poolName);
      if (gCls.tier === "MAIN") {
        ex.poolGray = false;
        ex.grayTier = "MAIN";
        ex.grayBadge = "";
        ex.grayReason = "";
      }
      if (forcePin) ex.isPinned = true;
    }
  };
  // 1) 手动/雷达加钉标的优先置顶（不受硬灰拦截，允许自由加盯）
  pins.forEach((c) => {
    const row = (typeof findRowByCodeV49 === "function") ? findRowByCodeV49(c) : null;
    const src = (V49.openFundSrcHintV586 && V49.openFundSrcHintV586[c]) || "⭐手盯";
    addTarget(c, row || { code: c }, src, -5.0, 5.5, "BOTH", false, "", "卖:+4%卖半/余半不封顶", true);
  });
  // 2) 自动装入当日精选备战池（严格保留各池原标签 6 年实证买带 + 卖出规则；自动剔除硬灰，软灰降级标注原因）
  Object.values(V49.kwResonanceMap || {}).forEach((r) => {
    const lo = Number(r.buy_lo_pct ?? 1.0), hi = Number(r.buy_hi_pct ?? 5.0);
    addTarget(r.code, r, "🔑关键词", lo, hi, hi > 0.5 && lo >= 0 ? "UP" : "UNDER", r.is_gray, r.gray_reason, "卖:+4%卖半/余半追踪");
  });
  ((STATE && Array.isArray(STATE.rows)) ? STATE.rows : []).forEach((r) => {
    const lk = (typeof detectThreeLineKeyV49 === "function") ? detectThreeLineKeyV49(r) : "";
    if (lk === "P2_GAP_K3") addTarget(r.code, r, "🟢P2跳空", -3.5, 1.0, "BOTH", r.v525_is_gray, r.v525_reasons, "卖:+4%卖半/保本/余半不封顶");
    else if (lk === "P4_QUAD_K3") addTarget(r.code, r, "🌱P3微盘", -3.5, 1.0, "BOTH", r.v525_is_gray, r.v525_reasons, "卖:+4%卖半/保本/余半不封顶");
  });
  if (!(STATE && STATE.auction_dual_core && STATE.auction_dual_core.is_stale)) {
    Object.values(V49.auctionDualMap || {}).forEach((r) => {
      const isUp = String(r.side || "").toLowerCase() === "above" || String(r.side || "").toLowerCase() === "up";
      addTarget(r.code, r, "⚡竞价双核", isUp ? 1.5 : -7.0, isUp ? 5.5 : -3.0, isUp ? "UP" : "UNDER", r.is_gray || r.v525_is_gray, r.gray_reason || r.v525_reasons, "卖:+4%卖半/余半追踪");
    });
  }
  Object.values(V49.antiNukeLongLegMap || {}).forEach((r) => {
    addTarget(r.code, r, "💥反核长腿", r.buy_lo_pct ?? -5.0, r.buy_hi_pct ?? -1.5, "UNDER", r.is_gray, r.gray_reason, "卖:反核6.5%回撤止盈");
  });
  Object.values(V49.xushiTailMap || {}).forEach((r) => {
    addTarget(r.code, r, "🌊尾盘蓄势", -2.0, 2.5, "BOTH", r.is_gray, r.gray_reason, "卖:T+1不破底拿至T+2");
  });
  const _qualDark = (typeof filterCodesByActiveCabinV49 === "function") ? filterCodesByActiveCabinV49("DARK_INFLOW", "NONE", "ALL") : [];
  _qualDark.forEach((c) => {
    const r = V49.darkInflowMap && V49.darkInflowMap[c];
    if (r) addTarget(c, r, "🧲暗吸双轨", -3.5, 2.5, r.tier_key === "FLAT_RED" ? "BOTH" : "UNDER", r.is_gray, r.gray_reason, "卖:+4%卖半/余半追踪");
  });
  V49.openFundHardGraySkippedV587 = skippedHardGray.size;
  return Array.from(targets.values()).slice(0, 18);
}

let _ofmPollBusyV586 = false;
let _ofmLastEmMsV586 = 0;

async function pollOpenFundMonitor3sV586(force = false) {
  if (_ofmPollBusyV586 && !force) return;
  const targets = collectOpenFundMonitorTargetsV586();
  if (!targets.length) {
    V49.openFundMonitorItemsV586 = [];
    renderOpenFundMonitorCabinV586();
    return;
  }
  _ofmPollBusyV586 = true;
  if (!Array.isArray(V49.openFundMonitorItemsV586) || !V49.openFundMonitorItemsV586.length) {
    V49.openFundMonitorItemsV586 = targets.map((tg) => {
      const qt = (V49.liveQt && V49.liveQt[tg.code]) || {};
      const px = Number(qt.price || tg.refClose || 0);
      const prevC = Number(qt.prevClose || tg.refClose || px || 0);
      const chg = (px > 0 && prevC > 0) ? ((px - prevC) / prevC * 100) : Number(qt.chg || 0);
      const bandStr = `${tg.bandLo >= 0 ? "+" : ""}${tg.bandLo.toFixed(1)}% ~ ${tg.bandHi >= 0 ? "+" : ""}${tg.bandHi.toFixed(1)}%`;
      return {
        code: tg.code, name: tg.name, ind: tg.ind, pools: tg.pools, poolGray: tg.poolGray, grayTier: tg.grayTier, grayBadge: tg.grayBadge, grayReason: tg.grayReason,
        bandLo: tg.bandLo, bandHi: tg.bandHi, bandStr, exitRule: tg.exitRule, isPinned: tg.isPinned,
        px, prevC, openPx: Number(qt.open || px || 0), vwap: Number(qt.vwap || px || 0), chg, openPct: chg, fromOpenPct: 0, vwapBias: 0,
        weibi5: null, dOuter15s: null, dNetAmt15s: null, wallThinning: false, wb: { hasBook5: false, wallTag: "", labelPlain: "拉取五档中" },
        mingW: 0, calDarkW: 0, state: "WAIT", stateBadge: "⏳ 正在接入3秒VIP盘口…", stateReason: `原带[${bandStr}] · ${tg.exitRule}`,
        stateColor: "#93c5fd", stateBg: "rgba(59,130,246,0.14)", stateBd: "rgba(59,130,246,0.45)", buyOrderPx: px > 0 ? Number((px * 1.003).toFixed(2)) : 0
      };
    });
    renderOpenFundMonitorCabinV586();
  }
  try {
    const codes = targets.map((t) => t.code);
    const nowMs = Date.now();
    const needEm = force || (nowMs - _ofmLastEmMsV586 >= 9000);
    if (needEm) _ofmLastEmMsV586 = nowMs;
    const _rTo = (p, ms) => Promise.race([Promise.resolve(p).catch(() => ({})), new Promise((r) => setTimeout(() => r({}), ms))]);
    const [l1Map, emMap] = await Promise.all([
      (typeof fetchTencentL1Batch === "function") ? _rTo(fetchTencentL1Batch(codes), 2000) : Promise.resolve({}),
      (needEm && typeof fetchEastmoney4TierBatch === "function") ? _rTo(fetchEastmoney4TierBatch(codes), 1500) : Promise.resolve({})
    ]);
    if (!V49.openFundHistV586) V49.openFundHistV586 = {};
    if (!V49.openFundAlertedV586) V49.openFundAlertedV586 = {};
    const bj = (typeof getBjNow === "function") ? getBjNow() : { ymd: "", hm: "15:00", hms: "15:00:00" };
    const sch = (typeof getPickAndPrepScheduleV51 === "function") ? getPickAndPrepScheduleV51(bj) : { isTodayTrade: false, isAfterCloseOrOffDay: true };
    const isAuctionWin = Boolean(sch.isTodayTrade && bj.hm >= "09:25" && bj.hm < "09:30");
    const isLiveOpenWin = Boolean(sch.isTodayTrade && bj.hm >= "09:30" && bj.hm < "15:00");
    const isOffHours = Boolean(!isAuctionWin && !isLiveOpenWin);

    const out = [];
    const freshBuyAlerts = [];
    targets.forEach((tg) => {
      const c = tg.code;
      const l1 = l1Map && l1Map[c];
      const em = emMap && emMap[c];
      if (l1 && typeof mergeFourSourceQuoteV49 === "function") mergeFourSourceQuoteV49(c, l1, em);
      const qt = (V49.liveQt && V49.liveQt[c]) || l1 || {};
      const px = Number(qt.price || tg.refClose || 0);
      const prevC = Number(qt.prevClose || tg.refClose || px || 0);
      const openPx = Number(qt.open || px || 0);
      const vwap = Number(qt.vwap || px || 0);
      const chg = (px > 0 && prevC > 0) ? ((px - prevC) / prevC * 100) : Number(qt.chg || 0);
      const openPct = (openPx > 0 && prevC > 0) ? ((openPx - prevC) / prevC * 100) : chg;
      const fromOpenPct = (px > 0 && openPx > 0) ? ((px - openPx) / openPx * 100) : 0;
      const vwapBias = (px > 0 && vwap > 0) ? ((px - vwap) / vwap * 100) : 0;
      const isSealed = chg >= 9.5;
      const wb = (typeof computeOrderBookWallV575 === "function") ? computeOrderBookWallV575(qt, qt.amtWan, qt.vr || 1.2, isSealed) : { hasBook5: false, wallTag: "", labelPlain: "待五档", askBidRatio5: 1, wallEatSec: null };
      const ask3W = Array.isArray(qt.asks) ? qt.asks.slice(0, 3).reduce((s, a) => s + (Number(a.px || 0) * Number(a.vol || 0) * 100 / 10000), 0) : 0;
      const bid3W = Array.isArray(qt.bids) ? qt.bids.slice(0, 3).reduce((s, b) => s + (Number(b.px || 0) * Number(b.vol || 0) * 100 / 10000), 0) : 0;
      const weibi5 = qt.bidAskRatio5 != null ? Number(qt.bidAskRatio5) : ((bid3W + ask3W) > 0 ? Number(((bid3W - ask3W) / (bid3W + ask3W) * 100).toFixed(1)) : null);

      // 维护约 15 秒滑窗 (5帧 × 3秒) 计算真实 15s Δ外盘比例 / Δ净买额 / 卖墙啃薄变化
      const hist = V49.openFundHistV586[c] || [];
      const curOutH = Number(qt.outerHands || 0);
      const curInH = Number(qt.innerHands || 0);
      let dOuter15s = null, dNetAmt15s = null, wallThinning = false;
      if (isLiveOpenWin && (curOutH > 0 || curInH > 0)) {
        const ref = hist.find((h) => (nowMs - h.ts) >= 8000 && (nowMs - h.ts) <= 35000) || hist[0];
        if (ref && (nowMs - ref.ts) >= 2500) {
          const dOut = Math.max(0, curOutH - ref.outH);
          const dIn = Math.max(0, curInH - ref.inH);
          if (dOut + dIn >= 80) {
            dOuter15s = Number((dOut / (dOut + dIn) * 100).toFixed(0));
            dNetAmt15s = Number((((dOut - dIn) * px * 100) / 10000).toFixed(0));
          }
          if (ref.ask3W > 20 && ask3W < ref.ask3W * 0.85 && px >= ref.px) wallThinning = true;
        }
        hist.push({ ts: nowMs, px, outH: curOutH, inH: curInH, ask3W });
        if (hist.length > 8) hist.shift();
        V49.openFundHistV586[c] = hist;
      }

      // V58.7 两层串联门禁（第一层：原标签6年实证买带+软硬灰分层+原卖出规则；第二层：5m实证双轨资金确认+砸-1.5%硬取消）
      let state = "WAIT";
      let stateBadge = "⏳ 等开盘表态";
      let stateReason = "";
      let stateColor = "#93c5fd";
      let stateBg = "rgba(59,130,246,0.14)";
      let stateBd = "rgba(59,130,246,0.45)";
      const isLowOpen = openPct < 0;
      const isSoftGray = tg.grayTier === "SOFT_GRAY";
      const bandStr = `${tg.bandLo >= 0 ? "+" : ""}${tg.bandLo.toFixed(1)}% ~ ${tg.bandHi >= 0 ? "+" : ""}${tg.bandHi.toFixed(1)}%`;
      const inBand = tg.isPinned ? true : (openPct >= tg.bandLo - 0.25 && openPct <= tg.bandHi + 0.25);
      const ask2Px = Number(qt.ask2Px || 0);
      const buyOrderPx = (ask2Px > 0 && ask2Px >= px) ? ask2Px : (px > 0 ? Number((px * 1.003).toFixed(2)) : 0);

      if (isOffHours) {
        // 盘后预演：严禁误拿今日开盘价当明早开盘！严格按每只票原标签买带 + 软硬灰分层 + 原卖出规则一票一策展示
        state = "WAIT";
        if (isSoftGray) {
          stateBadge = `🌙 盘后预演 · 🟡软灰候补(${tg.grayReason || "缺板块"})`;
          stateReason = `原带[${bandStr}] · 明早落带且09:30强资金确认仅可轻仓试错（脱带放弃/砸-1.5%取消）· ${tg.exitRule}`;
          stateColor = "#fde68a"; stateBg = "rgba(245,158,11,0.14)"; stateBd = "rgba(245,158,11,0.52)";
        } else if (tg.bandLo >= 0) {
          stateBadge = "🌙 盘后预演 · 🟢主攻水上等VWAP";
          stateReason = `原带[${bandStr}] · 09:25禁盲买，09:30落带收阳站稳均价线进场（低开/超带放弃·砸-1.5%取消）· ${tg.exitRule}`;
        } else if (tg.bandHi <= 0) {
          stateBadge = "🌙 盘后预演 · 🟢主攻水下双轨低吸";
          stateReason = `原带[${bandStr}] · 09:25落带强委比可先半仓，09:30收阳站VWAP补满（脱带放弃·砸-1.5%取消）· ${tg.exitRule}`;
        } else {
          stateBadge = "🌙 盘后预演 · 🟢主攻带内双轨备战";
          stateReason = `原带[${bandStr}] · 低开落带双轨/高开落带等09:30VWAP确认（超${tg.bandHi >= 0 ? "+" : ""}${tg.bandHi.toFixed(1)}%脱带放弃·砸-1.5%取消）· ${tg.exitRule}`;
        }
      } else if (isAuctionWin) {
        if (isSealed) {
          state = "CANCEL"; stateBadge = "🔒 涨停封死·不可追"; stateReason = "竞价已封涨停，放弃不追";
        } else if (!inBand) {
          state = "OUT_BAND"; stateBadge = "⚪ 脱带放弃·严守原标签";
          stateReason = `竞价${openPct >= 0 ? "+" : ""}${openPct.toFixed(1)}%超出原池实证买带[${bandStr}]，按原策略纪律放弃`;
        } else if (isSoftGray) {
          state = "WAIT"; stateBadge = "🟡 软灰禁盲买·等09:30强确认";
          stateReason = `${tg.grayBadge}，虽落原带[${bandStr}]，须等09:30资金强确认再轻仓试错`;
        } else if (isLowOpen && weibi5 != null && weibi5 >= 20 && wb.wallTag !== "HEAVY") {
          state = "BID_HALF"; stateBadge = "⚡ 竞价极强·先半仓底仓";
          stateReason = `落入原带[${bandStr}]且五档委比+${weibi5.toFixed(0)}%无卖墙，09:25先半仓，09:30资金确认补满 · ${tg.exitRule}`;
        } else if (!isLowOpen) {
          state = "WAIT"; stateBadge = "⏳ 高开禁盲买·等09:30VWAP";
          stateReason = `落入原带[${bandStr}]，高开实证09:25盲买大面22%，等09:30站稳均价线再进场`;
        } else {
          state = "WAIT"; stateBadge = "⏳ 竞价落带·等开盘资金";
          stateReason = `竞价${openPct >= 0 ? "+" : ""}${openPct.toFixed(1)}%在原带[${bandStr}]内，09:30开盘3秒实时盯资金定买卖`;
        }
      } else {
        // 09:30 ~ 15:00 盘中实时两层串联状态机
        const isDumping = (fromOpenPct <= -1.5) || (vwapBias <= -1.2 && dOuter15s != null && dOuter15s < 45);
        const isDeadWall = (wb.wallTag === "HEAVY" && fromOpenPct < 0.3);
        const upChgCap = tg.isPinned ? 5.5 : Math.min(5.5, tg.bandHi + 1.5);
        if (isSealed) {
          state = "CANCEL"; stateBadge = "🔒 已封板·勿追"; stateReason = "已封涨停板，不再提示进场";
        } else if (!inBand) {
          state = "OUT_BAND"; stateBadge = "⚪ 开盘脱带·严守原标签放弃";
          stateReason = `今日开盘${openPct >= 0 ? "+" : ""}${openPct.toFixed(1)}%未落入原池买带[${bandStr}]，宁可错过不破原策略纪律`;
        } else if (isDumping || isDeadWall) {
          state = "CANCEL"; stateBadge = "🔴 资金派发·硬取消";
          stateReason = fromOpenPct <= -1.5
            ? `较开盘已砸${fromOpenPct.toFixed(1)}%(≤-1.5%硬取消，实证避开60%大面)`
            : (isDeadWall ? `五档死卖墙(${wb.labelPlain})压顶不涨，取消买入` : `破均价线且15s主动买仅${dOuter15s}%，防接飞刀`);
        } else {
          const reqOuter = isSoftGray ? 60 : (isLowOpen ? 55 : 58);
          const flowPass = (dOuter15s == null ? !isSoftGray : dOuter15s >= reqOuter) && wb.wallTag !== "HEAVY";
          const lowConfirm = isLowOpen && px >= openPx && vwapBias >= -0.3 && vwapBias <= 1.5 && fromOpenPct <= 2.2 && flowPass;
          const upConfirm = !isLowOpen && px >= openPx && vwapBias >= 0.0 && vwapBias <= 1.8 && chg <= upChgCap && flowPass;
          const tooFar = (isLowOpen && fromOpenPct > 2.2) || vwapBias > 1.8 || (!isLowOpen && chg > upChgCap);
          if (lowConfirm || upConfirm) {
            if (isSoftGray) {
              state = "SOFT_TRY";
              stateBadge = "🟡 软灰转强·仅可轻仓试错";
              stateReason = `${tg.grayBadge}但原带内收阳站VWAP${dOuter15s != null ? `·15s主动买${dOuter15s}%` : ""} · 严控轻仓 · ${tg.exitRule}`;
            } else {
              state = "BUY_NOW";
              stateBadge = isLowOpen ? "🟢 资金确认·主攻低吸/补满" : "🟢 资金确认·主攻站稳VWAP";
              stateReason = `落原带[${bandStr}]且收阳(${fromOpenPct >= 0 ? "+" : ""}${fromOpenPct.toFixed(1)}%) · 贴均价(${vwapBias >= 0 ? "+" : ""}${vwapBias.toFixed(1)}%)${dOuter15s != null ? ` · 15s买${dOuter15s}%` : ""}${wallThinning ? " · 卖墙正吃薄!" : ""} · ${tg.exitRule}`;
              if (!V49.openFundAlertedV586[c]) {
                V49.openFundAlertedV586[c] = nowMs;
                freshBuyAlerts.push({ code: c, name: tg.name, chg, buyOrderPx, stateBadge });
              }
            }
          } else if (tooFar && px >= openPx) {
            state = "PULLBACK"; stateBadge = `🟡 冲高远离·等回踩${vwap.toFixed(2)}`;
            stateReason = `偏离均价+${vwapBias.toFixed(1)}%/超上限+${upChgCap.toFixed(1)}%，防追高，回踩均价线${vwap.toFixed(2)}不破再买`;
          } else {
            state = "WAIT"; stateBadge = isSoftGray ? "🟡 软灰盯盘·等15s买≥60%" : "⏳ 3秒盯盘·等资金翻多";
            stateReason = px < openPx
              ? `暂在开盘价下方(${fromOpenPct.toFixed(1)}%)，等翻红站稳均价${vwap.toFixed(2)}再动手`
              : `原带[${bandStr}]内等15s主动买盘确认与五档承接(${wb.labelPlain})`;
          }
        }
      }

      if (state === "BUY_NOW") { stateColor = "#86efac"; stateBg = "rgba(16,185,129,0.20)"; stateBd = "rgba(52,211,153,0.85)"; }
      else if (state === "BID_HALF") { stateColor = "#fef08a"; stateBg = "rgba(245,158,11,0.20)"; stateBd = "rgba(250,204,21,0.82)"; }
      else if (state === "SOFT_TRY") { stateColor = "#fde68a"; stateBg = "rgba(245,158,11,0.18)"; stateBd = "rgba(245,158,11,0.72)"; }
      else if (state === "PULLBACK") { stateColor = "#fde047"; stateBg = "rgba(234,179,8,0.14)"; stateBd = "rgba(234,179,8,0.55)"; }
      else if (state === "OUT_BAND") { stateColor = "#cbd5e1"; stateBg = "rgba(100,116,139,0.16)"; stateBd = "rgba(148,163,184,0.42)"; }
      else if (state === "CANCEL") { stateColor = "#fca5a5"; stateBg = "rgba(239,68,68,0.14)"; stateBd = "rgba(239,68,68,0.5)"; }

      out.push({
        code: c, name: tg.name, ind: tg.ind, pools: tg.pools, poolGray: tg.poolGray, grayTier: tg.grayTier, grayBadge: tg.grayBadge, grayReason: tg.grayReason,
        bandLo: tg.bandLo, bandHi: tg.bandHi, bandStr, exitRule: tg.exitRule, isPinned: tg.isPinned,
        px, prevC, openPx, vwap, chg, openPct, fromOpenPct, vwapBias,
        weibi5, dOuter15s, dNetAmt15s, wallThinning, wb,
        mingW: Number(qt.mingWan || 0), calDarkW: Number(qt.calDarkWan || 0),
        state, stateBadge, stateReason, stateColor, stateBg, stateBd, buyOrderPx
      });
    });

    const rankMap = { BUY_NOW: 0, BID_HALF: 1, SOFT_TRY: 2, PULLBACK: 3, WAIT: 4, OUT_BAND: 5, CANCEL: 6 };
    out.sort((a, b) => {
      const ra = rankMap[a.state] ?? 4, rb = rankMap[b.state] ?? 4;
      if (ra !== rb) return ra - rb;
      if (a.isPinned !== b.isPinned) return a.isPinned ? -1 : 1;
      const ga = a.grayTier === "MAIN" ? 0 : 1, gb = b.grayTier === "MAIN" ? 0 : 1;
      if (ga !== gb) return ga - gb;
      return (Number(b.dOuter15s || 0) - Number(a.dOuter15s || 0)) || (b.chg - a.chg);
    });
    V49.openFundMonitorItemsV586 = out;
    V49.openFundMonitorHmsV586 = bj.hms;
    renderOpenFundMonitorCabinV586();
    if (typeof renderLiveSurgeStripV569 === "function") renderLiveSurgeStripV569();

    // 新触发 🟢 BUY_NOW 立即发专属响铃 + Toast（防骚扰：每只股只响一次）
    if (freshBuyAlerts.length > 0 && !V49.radarStrongAlertMutedV572) {
      try {
        const AudioCtx = window.AudioContext || window.webkitAudioContext;
        if (AudioCtx) {
          const ctx = new AudioCtx();
          [880, 1175, 1568].forEach((freq, idx) => {
            const osc = ctx.createOscillator();
            const gain = ctx.createGain();
            osc.type = "triangle"; osc.frequency.value = freq;
            gain.gain.setValueAtTime(0.001, ctx.currentTime + idx * 0.11);
            gain.gain.exponentialRampToValueAtTime(0.28, ctx.currentTime + idx * 0.11 + 0.02);
            gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + idx * 0.11 + 0.10);
            osc.connect(gain); gain.connect(ctx.destination);
            osc.start(ctx.currentTime + idx * 0.11); osc.stop(ctx.currentTime + idx * 0.11 + 0.12);
          });
        }
      } catch (_) {}
      const msg = `🎯开盘资金确认进场：${freshBuyAlerts.slice(0, 2).map((x) => `${x.name}(卖二≤${x.buyOrderPx.toFixed(2)})`).join(" / ")}`;
      if (typeof showToast === "function") showToast(msg, "ok", 7500);
    }
  } finally {
    _ofmPollBusyV586 = false;
  }
}

function renderOpenFundMonitorCabinV586() {
  const el = document.getElementById("openFundMonitorCabinV586");
  if (!el) return;
  const items = Array.isArray(V49.openFundMonitorItemsV586) ? V49.openFundMonitorItemsV586 : [];
  const hms = V49.openFundMonitorHmsV586 || "";
  const buyCnt = items.filter((x) => x.state === "BUY_NOW" || x.state === "BID_HALF").length;
  const softCnt = items.filter((x) => x.grayTier === "SOFT_GRAY").length;
  const mainCnt = items.length - softCnt;
  const waitCnt = items.filter((x) => x.state === "WAIT" || x.state === "PULLBACK" || x.state === "SOFT_TRY").length;
  const cancelCnt = items.filter((x) => x.state === "CANCEL" || x.state === "OUT_BAND").length;
  const hardSkipped = Number(V49.openFundHardGraySkippedV587 || 0);
  const bj = (typeof getBjNow === "function") ? getBjNow() : { hm: "15:00" };
  const sch = (typeof getPickAndPrepScheduleV51 === "function") ? getPickAndPrepScheduleV51(bj) : { isTodayTrade: false };
  const liveTag = (sch.isTodayTrade && bj.hm >= "09:24" && bj.hm < "15:00")
    ? `🟢 3秒VIP实时监控中 · ${hms}`
    : `🌙 盘后预演 · 明早09:25自动启动3秒VIP盯盘${hms ? ` (${hms})` : ""}`;

  const cardsHtml = items.length ? items.map((it) => {
    const chgCls = it.chg > 0 ? "up" : (it.chg < 0 ? "dn" : "");
    const chgStr = `${it.chg >= 0 ? "+" : ""}${it.chg.toFixed(2)}%`;
    const isSoft = it.grayTier === "SOFT_GRAY";
    const poolTags = it.pools.slice(0, 2).map((p) => `<span class="radar-badge" style="background:rgba(148,163,184,0.14);color:#e2e8f0;border:1px solid rgba(148,163,184,0.32);">${esc(p)}</span>`).join("");
    const bandPill = it.bandStr
      ? `<span class="radar-badge" style="background:rgba(56,189,248,0.14);color:#7dd3fc;border:1px solid rgba(56,189,248,0.36);">原带${esc(it.bandStr)}</span>`
      : "";
    const tierPill = isSoft
      ? `<span class="radar-badge" style="background:rgba(245,158,11,0.20);color:#fde68a;border:1px solid rgba(245,158,11,0.58);font-weight:800;">${esc(it.grayBadge || "🟡软灰·缺板块")}</span>`
      : `<span class="radar-badge" style="background:rgba(16,185,129,0.18);color:#6ee7b7;border:1px solid rgba(52,211,153,0.5);font-weight:800;">${it.isPinned ? "⭐手盯" : "🟢有效主攻"}</span>`;
    const dOutPill = it.dOuter15s != null
      ? `<span class="radar-badge" style="background:${it.dOuter15s >= 60 ? "rgba(16,185,129,0.2)" : (it.dOuter15s < 45 ? "rgba(239,68,68,0.2)" : "rgba(56,189,248,0.16)")};color:${it.dOuter15s >= 60 ? "#86efac" : (it.dOuter15s < 45 ? "#fca5a5" : "#7dd3fc")};border:1px solid rgba(148,163,184,0.32);">15s主动买${it.dOuter15s}%${it.dNetAmt15s != null ? `(${it.dNetAmt15s >= 0 ? "+" : ""}${it.dNetAmt15s}万)` : ""}</span>`
      : "";
    const wbPill = it.wb && it.wb.hasBook5
      ? `<span class="radar-badge" style="background:rgba(15,23,42,0.55);color:${it.wb.wallTag === "HEAVY" ? "#fca5a5" : (it.wb.wallTag === "LIGHT" || it.wb.wallTag === "EAT" ? "#6ee7b7" : "#fde68a")};border:1px solid rgba(148,163,184,0.3);">${esc(it.wb.labelPlain)}${it.wallThinning ? "↓正吃薄" : ""}</span>`
      : "";
    const orderStrip = (it.state === "BUY_NOW" || it.state === "BID_HALF" || it.state === "SOFT_TRY")
      ? `<div style="margin-top:4px;padding:4px 7px;border-radius:6px;background:${it.stateBg};border:1px solid ${it.stateBd};color:${it.stateColor};font-size:10.6px;font-weight:900;">${esc(it.stateBadge)} ｜ 挂单≤<b>${it.buyOrderPx.toFixed(2)}元</b>（${esc(it.stateReason)}）</div>`
      : `<div style="margin-top:4px;padding:3px 7px;border-radius:6px;background:${it.stateBg};border:1px solid ${it.stateBd};color:${it.stateColor};font-size:10.3px;font-weight:800;">${esc(it.stateBadge)} · ${esc(it.stateReason)}</div>`;
    const cardToneSt = (it.state === "CANCEL" || it.state === "OUT_BAND")
      ? "opacity:0.58;border-style:dashed;"
      : (isSoft ? "border-left:3.5px solid #f59e0b;border-style:dashed;background:linear-gradient(145deg,rgba(245,158,11,0.08),rgba(15,23,42,0.92));" : "border-left:3.5px solid #10b981;");
    return `<div class="radar-card" style="border-color:${it.stateBd};${cardToneSt}" onclick="openStockFromRadarV570('${it.code}')">
      <div class="radar-card-top">
        <div style="min-width:0;display:flex;align-items:baseline;gap:4px;">
          <span class="radar-card-nm">${esc(it.name)}</span>
          <span class="radar-card-code">${it.code}</span>
        </div>
        <div style="display:flex;align-items:center;gap:5px;">
          <span style="font-size:11px;font-weight:800;color:var(--txt-2);">${it.px > 0 ? it.px.toFixed(2) : "--"}</span>
          <span class="radar-card-chg ${chgCls}">${chgStr}</span>
        </div>
      </div>
      <div class="radar-card-mid">${poolTags}${tierPill}${bandPill}${renderZtGenePillHtmlV5819(it.code)}${dOutPill}${wbPill}</div>
      <div class="radar-card-bot">
        <span>较开盘 <b class="${it.fromOpenPct >= 0 ? "up" : "dn"}">${it.fromOpenPct >= 0 ? "+" : ""}${it.fromOpenPct.toFixed(1)}%</b> · 距均价 <b>${it.vwapBias >= 0 ? "+" : ""}${it.vwapBias.toFixed(1)}%</b>(${it.vwap > 0 ? it.vwap.toFixed(2) : "--"})</span>
        <span>${it.weibi5 != null ? `委比 <b>${it.weibi5 >= 0 ? "+" : ""}${it.weibi5.toFixed(0)}%</b>` : `明盘 ${_fmtWanSignedV570(it.mingW)}`}</span>
      </div>
      ${orderStrip}
      <div class="radar-card-acts" style="flex-wrap:wrap;gap:4px;">
        <button type="button" class="radar-act-btn" onclick="openBrokerAppWithCodeV50(event,'${it.code}','ths')" style="color:#fda4af;border-color:rgba(244,63,94,0.45);">📈同花顺</button>
        <button type="button" class="radar-act-btn" onclick="openBrokerAppWithCodeV50(event,'${it.code}','tdx')" style="color:#86efac;border-color:rgba(34,197,94,0.45);">💹通达信</button>
        <button type="button" class="radar-act-btn" onclick="removeOpenFundMonitorCodeV586(event,'${it.code}')" style="color:#94a3b8;border-color:rgba(148,163,184,0.35);">✕移除</button>
        <span style="font-size:10px;color:var(--txt-3);font-weight:700;margin-left:auto;">看筹码详情 ›</span>
      </div>
    </div>`;
  }).join("") : `<div style="padding:10px;text-align:center;font-size:11px;color:var(--txt-3);">当前备战池暂无有效主攻/软灰标的（硬灰已自动滤除），可点右上「➕加股票」或在下方雷达卡片点「➕盯资金」加入 3 秒 VIP 监控</div>`;

  el.innerHTML = `<div style="padding:10px;border-radius:12px;background:linear-gradient(135deg,rgba(14,165,233,0.12),rgba(16,185,129,0.08));border:1px solid rgba(56,189,248,0.58);">
    <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;margin-bottom:8px;">
      <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;">
        <span style="font-size:12.6px;font-weight:900;color:#7dd3fc;">🎯 3秒VIP开盘资金监控舱 (${items.length}只 · 🟢主攻${mainCnt} / 🟡软灰${softCnt})</span>
        <span style="font-size:10.3px;padding:1px 7px;border-radius:99px;background:rgba(16,185,129,0.2);color:#86efac;border:1px solid rgba(52,211,153,0.5);font-weight:800;">🟢可买/半仓 ${buyCnt}</span>
        <span style="font-size:10.3px;padding:1px 7px;border-radius:99px;background:rgba(59,130,246,0.16);color:#93c5fd;border:1px solid rgba(59,130,246,0.4);font-weight:800;">⏳观察 ${waitCnt}</span>
        <span style="font-size:10.3px;padding:1px 7px;border-radius:99px;background:rgba(239,68,68,0.16);color:#fca5a5;border:1px solid rgba(239,68,68,0.4);font-weight:800;">🔴取消/脱带 ${cancelCnt}</span>
        ${hardSkipped > 0 ? `<span title="结构硬伤灰（如重套Db>0.8/强墙/重盘/M1股灾）已自动滤除，若盘中爆量反拉由下方雷达临时抓出" style="font-size:10.1px;padding:1px 7px;border-radius:99px;background:rgba(100,116,139,0.22);color:#cbd5e1;border:1px solid rgba(148,163,184,0.38);font-weight:700;">⛔已自动滤除硬灰 ${hardSkipped}只</span>` : ""}
      </div>
      <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;">
        <span style="font-size:10.2px;color:#cbd5e1;font-weight:700;">${liveTag}</span>
        <button type="button" class="pill-btn" onclick="promptAddOpenFundCodeV586()" style="padding:2px 8px;font-size:10.4px;border-color:rgba(56,189,248,0.55);color:#7dd3fc;">➕加股票</button>
        <button type="button" class="pill-btn" onclick="pollOpenFundMonitor3sV586(true)" style="padding:2px 8px;font-size:10.4px;border-color:rgba(52,211,153,0.55);color:#6ee7b7;">🔄刷一帧</button>
      </div>
    </div>
    <div class="radar-grid">${cardsHtml}</div>
  </div>`;
}

// ==================== V58.19 涨停基因纯展示标志（零改分/零删票 · 2026全年51.4万行PIT实证：封板率3~11x / 大面率同步2~5x） ====================
function getZtGeneMetaV5819(code, rowOpt = null) {
  const c = normalizeCode6(code);
  if (!c) return null;
  const row = rowOpt || ((typeof findRowByCodeV49 === "function") ? findRowByCodeV49(c) : null) || {};
  const anc = (typeof ANCHOR_MAP !== "undefined" && ANCHOR_MAP[c]) ? ANCHOR_MAP[c] : {};
  let zt60 = (row.zt60 != null ? Number(row.zt60) : (anc.zt60 != null ? Number(anc.zt60) : null));
  let zt20 = (row.zt20 != null ? Number(row.zt20) : (anc.zt20 != null ? Number(anc.zt20) : null));
  let maxLb60 = (row.max_lb60 != null ? Number(row.max_lb60) : (anc.max_lb60 != null ? Number(anc.max_lb60) : 0));
  const g60 = Number(row.gain60 ?? row.g60 ?? anc.g60 ?? 0);

  if (zt60 == null) {
    const cyqEntry = (V49.cyqCache && V49.cyqCache[c]) || null;
    const rawBars = (cyqEntry && Array.isArray(cyqEntry.bars) && cyqEntry.bars.length >= 21)
      ? cyqEntry.bars
      : ((row.chart && Array.isArray(row.chart.kline) && row.chart.kline.length >= 21) ? row.chart.kline : null);
    if (rawBars && rawBars.length >= 21) {
      const bj = (typeof getBjNow === "function") ? getBjNow() : { hm: "15:00" };
      const endIdx = (bj.hm >= "09:15" && bj.hm < "15:00") ? rawBars.length - 1 : rawBars.length;
      const startIdx = Math.max(1, endIdx - 60);
      let cnt60 = 0, cnt20 = 0, curStreak = 0, bestStreak = 0;
      for (let i = startIdx; i < endIdx; i++) {
        const bPrev = rawBars[i - 1], bCur = rawBars[i];
        const pc = Number(Array.isArray(bPrev) ? bPrev[2] : (bPrev && (bPrev.close ?? bPrev.c)) || 0);
        const cc = Number(Array.isArray(bCur) ? bCur[2] : (bCur && (bCur.close ?? bCur.c)) || 0);
        const isZt = (pc > 0 && cc > 0) ? (((cc - pc) / pc * 100) >= 9.5) : false;
        if (isZt) {
          cnt60++;
          if (i >= endIdx - 20) cnt20++;
          curStreak++;
          if (curStreak > bestStreak) bestStreak = curStreak;
        } else {
          curStreak = 0;
        }
      }
      zt60 = cnt60; zt20 = cnt20; maxLb60 = bestStreak;
    }
  }
  if (zt60 == null || !isFinite(zt60)) return null;
  if (zt60 >= 5 && g60 >= 40) {
    return { key: "HIGH_RISK", label: "⚠️高标慎追", style: "background:rgba(239,68,68,0.2);color:#fca5a5;border:1px solid rgba(248,113,113,0.55);", title: `近60日涨停${zt60}次且60日涨幅+${g60.toFixed(0)}%（实证大面率30%，勿盲追）`, zt60, maxLb60 };
  }
  if (zt60 >= 3 || (zt20 != null && zt20 >= 2) || maxLb60 >= 2) {
    return { key: "STRONG", label: `🧬强板${zt60}次`, style: "background:rgba(249,115,22,0.18);color:#fdba74;border:1px solid rgba(249,115,22,0.52);", title: `近60日涨停${zt60}次${maxLb60 >= 2 ? `/最高${maxLb60}连板` : ""}（封板率3~5倍但大面率同步翻倍，严守止损）`, zt60, maxLb60 };
  }
  if (zt60 >= 1) {
    return { key: "HAS", label: `⚡有板${zt60}次`, style: "background:rgba(248,207,92,0.14);color:#fde68a;border:1px solid rgba(248,207,92,0.42);", title: `近60日涨停${zt60}次（具首板记忆，弹性适中）`, zt60, maxLb60 };
  }
  return { key: "NONE", label: "🐢稳健无板", style: "background:rgba(148,163,184,0.12);color:#94a3b8;border:1px solid rgba(148,163,184,0.28);", title: "近60日0涨停（波动小、实证低大面稳健股性）", zt60: 0, maxLb60: 0 };
}

function renderZtGenePillHtmlV5819(code, rowOpt = null) {
  const m = getZtGeneMetaV5819(code, rowOpt);
  if (!m) return "";
  return `<span class="radar-badge" title="${esc(m.title)}" style="${m.style}">${esc(m.label)}</span>`;
}

// ==================== V58.16 🔥竞价冲板预测引擎（单池双小标签：🔥首板冲板 / 👑连板弱转强 × 🚀高开抢筹 / 🪝低开反核） ====================
const KEY_AUC_ZT_LOCK_V5816 = "DWL_V5816_AUC_ZT_LOCKED";
let _aucZtPollBusyV5816 = false;

function _getTodayYmdV5816() {
  const bj = (typeof getBjNow === "function") ? getBjNow() : { ymd: "" };
  return String(bj.ymd || new Date().toISOString().slice(0, 10)).slice(0, 10);
}

function _loadLockedAucZtV5816() {
  try {
    const raw = JSON.parse(localStorage.getItem(KEY_AUC_ZT_LOCK_V5816) || "null");
    if (raw && raw.ymd === _getTodayYmdV5816() && Array.isArray(raw.items)) return raw;
  } catch (_) {}
  return null;
}

function _saveLockedAucZtV5816(items, meta) {
  try {
    localStorage.setItem(KEY_AUC_ZT_LOCK_V5816, JSON.stringify({
      ymd: _getTodayYmdV5816(),
      lockedAt: (typeof getBjNow === "function") ? getBjNow().hms : "",
      meta: meta || {},
      items: Array.isArray(items) ? items : []
    }));
  } catch (_) {}
}

function _collectYestZtGeneSetV5816() {
  const ztSet = new Set();
  const strongSet = new Set();
  try {
    ((STATE && Array.isArray(STATE.rows)) ? STATE.rows : []).forEach((r) => {
      const c = normalizeCode6(r && r.code);
      if (!c) return;
      strongSet.add(c);
      const lk = (typeof detectThreeLineKeyV49 === "function") ? detectThreeLineKeyV49(r) : "";
      if (lk === "P1_ZT_LOW" || r.is_zt || Number(r.pct || r.chg || 0) >= 9.4) ztSet.add(c);
    });
    const yzArr = (STATE && (STATE.yesterday_zt_codes || STATE.yest_zt_codes)) || [];
    if (Array.isArray(yzArr)) yzArr.forEach((x) => { const c = normalizeCode6(x); if (c) { ztSet.add(c); strongSet.add(c); } });
    Object.keys(V49.kwResonanceMap || {}).forEach((c) => strongSet.add(c));
    Object.keys(V49.auctionDualMap || {}).forEach((c) => strongSet.add(c));
    Object.keys(V49.antiNukeLongLegMap || {}).forEach((c) => { ztSet.add(c); strongSet.add(c); });
    Object.keys(V49.xushiTailMap || {}).forEach((c) => strongSet.add(c));
    Object.keys(V49.darkInflowMap || {}).forEach((c) => strongSet.add(c));
  } catch (_) {}
  return { ztSet, strongSet };
}

function setAuctionZtSubFilterV5816(sub) {
  V49.aucZtSubFilterV5816 = sub || "ALL";
  renderLiveSurgeRadarPageV570(false);
}

function pinAllAucZtTopToVipV5816() {
  const list = Array.isArray(V49.aucZtPredictListV5816) ? V49.aucZtPredictListV5816 : [];
  const top = list.slice(0, 5);
  if (!top.length) {
    if (typeof showToast === "function") showToast("当前暂无可加钉的竞价冲板标的", "warn", 2000);
    return;
  }
  top.forEach((it) => {
    if (typeof pinCodeToOpenFundMonitorV586 === "function") {
      pinCodeToOpenFundMonitorV586(null, it.code, it.geneKey === "CONSEC" ? "👑连板弱转强" : "🔥首板冲板");
    }
  });
  if (typeof showToast === "function") showToast(`🎯 已将前 ${top.length} 只竞价冲板预测票送入 3秒VIP监控舱（09:30防核盯盘）`, "ok", 2800);
}

async function pollAuctionZtPredictV5816(force = false) {
  if (_aucZtPollBusyV5816 && !force) return;
  _aucZtPollBusyV5816 = true;
  const _wd = setTimeout(() => { _aucZtPollBusyV5816 = false; }, 6500);
  try {
    const bj = (typeof getBjNow === "function") ? getBjNow() : { ymd: "", hm: "15:00", hms: "15:00:00" };
    const sch = (typeof getPickAndPrepScheduleV51 === "function") ? getPickAndPrepScheduleV51(bj) : { isTodayTrade: false };
    const isTrade = Boolean(sch.isTodayTrade);
    const hm = String(bj.hm || "15:00");
    const phase = (!isTrade || hm < "09:15" || hm >= "15:00")
      ? "PREVIEW"
      : (hm < "09:20" ? "FAKE_WATCH" : (hm < "09:25" ? "REAL_BID" : (hm < "09:30" ? "LOCK_ORDER" : "POST_TRACK")));

    if (!V49.auc0915HighV5816) V49.auc0915HighV5816 = {};
    if (!V49.auc0920SnapV5816) V49.auc0920SnapV5816 = {};
    if (!V49.auc0924SnapV5816) V49.auc0924SnapV5816 = {};

    const lockedStore = _loadLockedAucZtV5816();
    // 09:30 之后若已有今早 09:25 锁定名单，则仅刷新锁定标的实时追踪价，不篡改早盘预测名单
    const _rTo = (p, ms) => Promise.race([Promise.resolve(p).catch(() => null), new Promise((r) => setTimeout(() => r(null), ms))]);
    if (phase === "POST_TRACK" && lockedStore && lockedStore.items && lockedStore.items.length > 0) {
      const codes = lockedStore.items.map((x) => x.code);
      const l1Map = (typeof fetchTencentL1Batch === "function") ? (await _rTo(fetchTencentL1Batch(codes), 2200) || {}) : {};
      const updated = lockedStore.items.map((it) => {
        const q = l1Map[it.code] || (V49.liveQt && V49.liveQt[it.code]) || {};
        const livePx = Number(q.price || it.px || 0);
        const liveChg = (q.chg != null && isFinite(Number(q.chg))) ? Number(q.chg) : it.chg;
        const liveVwap = Number(q.vwap || livePx || 0);
        const hitZt = liveChg >= 9.5;
        const dumpFromOpen = (livePx > 0 && it.px > 0) ? ((livePx - it.px) / it.px * 100) : 0;
        return {
          ...it,
          livePx, liveChg, liveVwap, hitZt,
          aboveVwap: liveVwap > 0 && livePx >= liveVwap * 0.998,
          dumpWarn: dumpFromOpen <= -1.5,
          dumpFromOpen: Number(dumpFromOpen.toFixed(1))
        };
      });
      V49.aucZtPredictListV5816 = updated;
      V49.aucZtMetaV5816 = { phase, locked: true, lockedAt: lockedStore.lockedAt || "09:25", hms: bj.hms, srcNote: "09:25已锁定 · 盘中实盘追踪" };
      if (V49.activePage === "radar" && V49.radarTabV570 === "AUCTION_ZT") renderLiveSurgeRadarPageV570(true);
      return;
    }

    // 1) 双源采集种子：东财全市场竞价/活跃榜 (f6成交额 + f3涨幅 + f10量比) + 本地高活性/昨板/备战池兜底
    const fs = "m:0+t:6,m:0+t:13,m:1+t:2";
    const fields = "f12,f14,f2,f3,f5,f6,f8,f10,f15,f16,f17,f18,f62,f100";
    const ts = Date.now();
    const uAmt = `https://push2.eastmoney.com/api/qt/clist/get?pn=1&pz=100&po=1&np=1&fltt=2&invt=2&fid=f6&fs=${encodeURIComponent(fs)}&fields=${fields}&_=${ts}`;
    const uChg = `https://push2.eastmoney.com/api/qt/clist/get?pn=1&pz=80&po=1&np=1&fltt=2&invt=2&fid=f3&fs=${encodeURIComponent(fs)}&fields=${fields}&_=${ts + 1}`;
    const uVr = `https://push2.eastmoney.com/api/qt/clist/get?pn=1&pz=60&po=1&np=1&fltt=2&invt=2&fid=f10&fs=${encodeURIComponent(fs)}&fields=${fields}&_=${ts + 2}`;

    const [rAmt, rChg, rVr] = (typeof fetchEastmoneyJsonWithJsonpV51 === "function")
      ? await Promise.all([
          _rTo(fetchEastmoneyJsonWithJsonpV51(uAmt, 2200), 2300),
          _rTo(fetchEastmoneyJsonWithJsonpV51(uChg, 2200), 2300),
          _rTo(fetchEastmoneyJsonWithJsonpV51(uVr, 2200), 2300)
        ])
      : [null, null, null];

    const seedMap = new Map();
    const ingestEm = (res) => {
      const diff = res && res.data && Array.isArray(res.data.diff) ? res.data.diff : [];
      diff.forEach((d) => {
        const c = normalizeCode6(d.f12);
        const nm = String(d.f14 || "").trim();
        if (!c || !classifyStockBoardV49(c, nm).isMainboardNonSt) return;
        const px = Number(d.f2 || d.f17 || 0);
        const prevC = Number(d.f18 || (ANCHOR_MAP[c] && ANCHOR_MAP[c].c) || 0);
        const chg = (d.f3 != null && isFinite(Number(d.f3))) ? Number(d.f3) : (px > 0 && prevC > 0 ? (px - prevC) / prevC * 100 : 0);
        const amtWan = Number(d.f6 || 0) / 10000;
        const vr = Number(d.f10 || 1.0);
        const ind = String(d.f100 || (ANCHOR_MAP[c] && ANCHOR_MAP[c].ind) || "").trim();
        if (!seedMap.has(c)) {
          seedMap.set(c, { code: c, name: nm, px, prevC, chg, amtWan, vr, ind, fromEm: true });
        }
      });
    };
    ingestEm(rAmt);
    ingestEm(rChg);
    ingestEm(rVr);

    const { ztSet, strongSet } = _collectYestZtGeneSetV5816();
    // 兜底装入备战池 + 昨板/活跃池 + 全市场小中盘高活性锚点，确保东财被代理拦截时腾讯五档仍可独立出池
    strongSet.forEach((c) => {
      if (seedMap.has(c)) return;
      const anc = ANCHOR_MAP[c] || {};
      const nm = String(anc.name || (typeof getStockDisplayNameV51 === "function" ? getStockDisplayNameV51(c) : c) || c).trim();
      if (!classifyStockBoardV49(c, nm).isMainboardNonSt) return;
      seedMap.set(c, { code: c, name: nm, px: Number(anc.c || 0), prevC: Number(anc.c || 0), chg: 0, amtWan: 0, vr: 1, ind: String(anc.ind || "").trim(), fromEm: false });
    });
    if (seedMap.size < 40 && ANCHOR_MAP) {
      const ancCands = Object.keys(ANCHOR_MAP)
        .filter((c) => !seedMap.has(c) && classifyStockBoardV49(c, ANCHOR_MAP[c].name || "").isMainboardNonSt && Number(ANCHOR_MAP[c].amt20 || 0) >= 12000 && Number(ANCHOR_MAP[c].mv || 999) <= 220)
        .sort((a, b) => Number(ANCHOR_MAP[b].amt20 || 0) - Number(ANCHOR_MAP[a].amt20 || 0))
        .slice(0, 45);
      ancCands.forEach((c) => {
        const anc = ANCHOR_MAP[c];
        seedMap.set(c, { code: c, name: String(anc.name || c), px: Number(anc.c || 0), prevC: Number(anc.c || 0), chg: 0, amtWan: 0, vr: 1, ind: String(anc.ind || "").trim(), fromEm: false });
      });
    }

    // 精选前 55 只候选送腾讯 L1 批量五档精验（实时价 + 五档委比 + 吃墙速度 + 竞价真实额）
    const preList = Array.from(seedMap.values())
      .filter((x) => x.prevC >= 3.0 || !x.fromEm)
      .sort((a, b) => {
        const pa = (a.chg >= -5.5 && a.chg <= 6.8 ? 1000 : 0) + (ztSet.has(a.code) ? 300 : 0) + Math.min(500, a.amtWan / 20);
        const pb = (b.chg >= -5.5 && b.chg <= 6.8 ? 1000 : 0) + (ztSet.has(b.code) ? 300 : 0) + Math.min(500, b.amtWan / 20);
        return pb - pa;
      })
      .slice(0, 55);

    const txCodes = preList.map((x) => x.code);
    const l1Map = (txCodes.length && typeof fetchTencentL1Batch === "function") ? (await _rTo(fetchTencentL1Batch(txCodes), 2300) || {}) : {};

    // 统计板块竞价活跃共振数
    const secActiveCnt = {};
    const merged = preList.map((sd) => {
      const c = sd.code;
      const q = l1Map[c] || {};
      const anc = ANCHOR_MAP[c] || {};
      const prevC = Number(q.prevClose || sd.prevC || anc.c || 0);
      const px = Number(q.price || q.open || sd.px || 0);
      const openPx = Number(q.open || px || 0);
      const chg = (px > 0 && prevC > 0) ? ((px - prevC) / prevC * 100) : sd.chg;
      const amtWan = Math.max(Number(q.amtWan || 0), Number(sd.amtWan || 0));
      const amt20Wan = Math.max(3000, Number(anc.amt20 || 12000));
      const burstPct = (amtWan / amt20Wan) * 100; // 竞价/当前成交额占近20日均额%
      const ind = String(sd.ind || anc.ind || "主板").trim();
      const nm = String(q.name || sd.name || anc.name || c).trim();
      if (chg >= 1.5 && chg <= 9.6 && burstPct >= 3.0 && ind && ind !== "主板") {
        secActiveCnt[ind] = (secActiveCnt[ind] || 0) + 1;
      }
      return { c, nm, ind, px, openPx, prevC, chg, amtWan, amt20Wan, burstPct, vr: Number(q.vr || sd.vr || 1), q, anc };
    });

    // 2) 维护 09:15~09:20 假拉峰值 & 09:20→09:25 不可撤单抢筹轨迹
    const scored = [];
    merged.forEach((m) => {
      if (!m.px || m.px < 3.0 || !m.prevC) return;
      if (m.chg > 6.6 || m.chg < -5.8) return; // 实证硬红线：严禁追 >+6.5% 伪一字(大面36.6%) 与 <-5.8% 深水核按钮
      const c = m.c;
      if (phase === "FAKE_WATCH") {
        V49.auc0915HighV5816[c] = Math.max(Number(V49.auc0915HighV5816[c] || -99), m.chg);
      }
      if (phase === "REAL_BID" && !V49.auc0920SnapV5816[c]) {
        V49.auc0920SnapV5816[c] = { chg: m.chg, px: m.px, amtWan: m.amtWan, hm };
      }
      if (hm >= "09:24" && hm < "09:25" && !V49.auc0924SnapV5816[c]) {
        V49.auc0924SnapV5816[c] = { chg: m.chg, px: m.px };
      }

      const hi0915 = V49.auc0915HighV5816[c];
      const is0919CancelTrap = (hi0915 != null && hi0915 >= 7.5 && (hi0915 - m.chg) >= 3.0);
      const snap0920 = V49.auc0920SnapV5816[c];
      const delta0920 = snap0920 ? Number((m.chg - snap0920.chg).toFixed(2)) : null;
      const snap0924 = V49.auc0924SnapV5816[c];
      const tailDump = snap0924 ? ((m.chg - snap0924.chg) <= -1.2) : false;

      // 五档盘口承接与卖墙
      const wb = (typeof computeOrderBookWallV575 === "function")
        ? computeOrderBookWallV575(m.q, m.amtWan, m.vr, m.chg >= 9.5)
        : { hasBook5: false, wallTag: "", labelPlain: "待五档" };
      const ask3W = Array.isArray(m.q.asks) ? m.q.asks.slice(0, 3).reduce((s, a) => s + (Number(a.px || 0) * Number(a.vol || 0) * 100 / 10000), 0) : 0;
      const bid3W = Array.isArray(m.q.bids) ? m.q.bids.slice(0, 3).reduce((s, b) => s + (Number(b.px || 0) * Number(b.vol || 0) * 100 / 10000), 0) : 0;
      const weibi5 = m.q.bidAskRatio5 != null ? Number(m.q.bidAskRatio5) : ((bid3W + ask3W) > 0 ? Number(((bid3W - ask3W) / (bid3W + ask3W) * 100).toFixed(1)) : null);

      // 硬过滤（直接毙掉 57.8% 高开骗炮与 47.1% 低开砸盘 + V58.24 竞价筹码防撞墙净身硬滤！）
      if (is0919CancelTrap || tailDump) return;
      if (wb.wallTag === "HEAVY") return; // 五档死卖墙一票否决
      const ov05Auc = Number(m.anc.ov05 ?? 12);
      const sup08Auc = Number(m.anc.sup08 ?? 15);
      const res1Auc = Number(m.anc.res1 ?? 0);
      const liveDistRes1Auc = (res1Auc > 0 && m.px > 0) ? ((res1Auc - m.px) / m.px * 100) : 99;
      if (ov05Auc > 18.0) return; // 上方贴身重套 >18%（实证封板率断崖跌至60.7%）直接 Pass
      if (res1Auc > 0 && liveDistRes1Auc > 0 && liveDistRes1Auc < 2.2) return; // 开盘即顶死上方筹码墙(<2.2%)直接 Pass
      if (sup08Auc < 5.0 && ov05Auc > 15.0) return; // 下方底垫悬空+上方有压直接 Pass
      const mv = Number(m.anc.mv || 60);
      const minAmtWan = (phase === "LOCK_ORDER" || phase === "REAL_BID" || phase === "FAKE_WATCH")
        ? (mv <= 40 ? 600 : (mv <= 100 ? 1200 : 2000))
        : (mv <= 40 ? 2500 : 4500);
      const minBurst = (phase === "LOCK_ORDER" || phase === "REAL_BID" || phase === "FAKE_WATCH") ? 3.5 : 8.0;
      if (m.amtWan < minAmtWan && m.burstPct < minBurst) return;

      const isHighOpen = m.chg >= 1.5;
      const isYestZt = ztSet.has(c);
      const hasStrongGene = isYestZt || strongSet.has(c);
      // 低开反核必须有承接（防无量阴跌飞刀）：要么有09:20勾头>=+0.6%，要么委比>=+15%且爆量/强基因
      if (!isHighOpen) {
        const hookOk = (delta0920 != null && delta0920 >= 0.6);
        const bidOk = (weibi5 != null && weibi5 >= 12);
        if (!hookOk && !bidOk && !hasStrongGene) return;
        if (delta0920 != null && delta0920 <= -0.8) return; // 低开继续砸盘直接毙掉(47.1%大面)
      } else {
        if (delta0920 != null && delta0920 <= -0.9) return; // 高开09:20后回落砸盘直接毙掉(57.8%大面)
      }

      // 100分科学冲板预测分（严格按2026实证权重）
      // ① 爆量占昨比 (30分)
      const normBurst = (phase === "LOCK_ORDER" || phase === "REAL_BID" || phase === "FAKE_WATCH") ? m.burstPct : (m.burstPct * 0.25);
      const scBurst = Math.min(30, Math.round(normBurst >= 10 ? 30 : (normBurst >= 6 ? 24 : (normBurst >= 4 ? 18 : normBurst * 4))));
      // ② 09:20→09:25 不可撤单抢筹斜率 + 黄金区间 (25分)
      let scSlope = 14;
      if (delta0920 != null) {
        scSlope = delta0920 >= 1.5 ? 25 : (delta0920 >= 0.6 ? 21 : (delta0920 >= 0 ? 16 : 6));
      } else if (isHighOpen && m.chg >= 2.5 && m.chg <= 5.8) {
        scSlope = 19;
      } else if (!isHighOpen && weibi5 != null && weibi5 >= 20) {
        scSlope = 20;
      }
      // ③ 五档委比与卖墙轻重 (20分)
      let scBook = 10;
      if (weibi5 != null) scBook = weibi5 >= 35 ? 20 : (weibi5 >= 18 ? 16 : (weibi5 >= 0 ? 11 : 4));
      if (wb.wallTag === "LIGHT" || wb.wallTag === "EAT") scBook = Math.min(20, scBook + 3);
      // ④ 板块竞价共振 + CYQ_V2 筹码真空 (25分)
      const secCnt = secActiveCnt[m.ind] || 0;
      const scSec = secCnt >= 3 ? 13 : (secCnt >= 2 ? 9 : 3);
      const ov05 = Number(m.anc.ov05 ?? 12);
      const isVac = Number(m.anc.vac || 0) === 1;
      const isRwall = Number(m.anc.rwall || 0) === 1;
      const g60 = Number(m.anc.g60 ?? 15);
      let scChip = isVac ? 12 : (ov05 <= 6 ? 10 : (ov05 <= 12 ? 7 : 3));
      if (isRwall) scChip = Math.max(0, scChip - 10);
      if (g60 >= 45) scChip = Math.max(0, scChip - 5);

      const totalScore = Math.max(30, Math.min(99, scBurst + scSlope + scBook + scSec + scChip));
      const geneKey = isYestZt ? "CONSEC" : "FIRST";
      const geneBadge = isYestZt ? "👑连板弱转强" : "🔥首板冲板";
      const shapeKey = isHighOpen ? "HIGH" : "LOW";
      const shapeBadge = isHighOpen ? "🚀高开抢筹" : "🪝低开反核";
      const ask2Px = Number(m.q.ask2Px || 0);
      const limitOrderPx = isHighOpen
        ? Number((Math.min(ask2Px > 0 ? ask2Px : m.px * 1.006, m.px * 1.006)).toFixed(2))
        : Number((ask2Px > 0 && ask2Px >= m.px ? ask2Px : m.px * 1.005).toFixed(2));
      const orderTip = isHighOpen
        ? `09:25~30 挂≤${limitOrderPx.toFixed(2)}元（建议先半仓，09:35站稳VWAP补满，防高开核按钮）`
        : `09:25~30 挂≤${limitOrderPx.toFixed(2)}元（实证低开反核次开均+2.82%，性价比最高）`;

      scored.push({
        code: c, name: m.nm, ind: m.ind, px: m.px, prevC: m.prevC, chg: Number(m.chg.toFixed(2)),
        amtWan: Math.round(m.amtWan), burstPct: Number(m.burstPct.toFixed(1)),
        weibi5, wbLabel: wb.labelPlain || "待五档", wbTag: wb.wallTag || "",
        delta0920, snap0920Chg: snap0920 ? Number(snap0920.chg.toFixed(1)) : null,
        secCnt, ov05: Number(ov05.toFixed(1)), isVac, isRwall, g60: Number(g60.toFixed(1)),
        geneKey, geneBadge, shapeKey, shapeBadge, score: totalScore,
        limitOrderPx, orderTip
      });
    });

    scored.sort((a, b) => b.score - a.score || b.burstPct - a.burstPct);
    const finalTop = scored.slice(0, 8);
    V49.aucZtPredictListV5816 = finalTop;
    const srcUsed = seedMap.size > 0 && Array.from(seedMap.values()).some((x) => x.fromEm) ? "东财全市场+腾讯五档" : "腾讯五档兜底精扫";
    V49.aucZtMetaV5816 = { phase, locked: phase === "LOCK_ORDER", lockedAt: phase === "LOCK_ORDER" ? bj.hms : "", hms: bj.hms, srcNote: srcUsed };

    // 09:25:00~09:29:59 首次定格锁定并持久化 + 专属提醒响铃！
    if (phase === "LOCK_ORDER" && finalTop.length > 0 && !lockedStore) {
      _saveLockedAucZtV5816(finalTop, V49.aucZtMetaV5816);
      if (!V49.radarStrongAlertMutedV572) {
        try {
          const AudioCtx = window.AudioContext || window.webkitAudioContext;
          if (AudioCtx) {
            const ctx = new AudioCtx();
            [1046, 1318, 1568, 2093].forEach((freq, idx) => {
              const osc = ctx.createOscillator();
              const gain = ctx.createGain();
              osc.type = "triangle"; osc.frequency.value = freq;
              gain.gain.setValueAtTime(0.001, ctx.currentTime + idx * 0.09);
              gain.gain.exponentialRampToValueAtTime(0.28, ctx.currentTime + idx * 0.09 + 0.02);
              gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + idx * 0.09 + 0.085);
              osc.connect(gain); gain.connect(ctx.destination);
              osc.start(ctx.currentTime + idx * 0.09); osc.stop(ctx.currentTime + idx * 0.09 + 0.10);
            });
          }
        } catch (_) {}
        if (typeof showToast === "function") {
          showToast(`🔥 09:25竞价冲板预测已定格 (${finalTop.length}只)：${finalTop.slice(0, 3).map((x) => `${x.name}(${x.score}分)`).join(" / ")} · 请在09:25~30挂单`, "ok", 9000);
        }
      }
    }
    if (V49.activePage === "radar") renderLiveSurgeRadarPageV570(true);
  } finally {
    clearTimeout(_wd);
    _aucZtPollBusyV5816 = false;
  }
}

function renderAuctionZtPredictTabV5816() {
  const list = Array.isArray(V49.aucZtPredictListV5816) ? V49.aucZtPredictListV5816 : [];
  const meta = V49.aucZtMetaV5816 || { phase: "PREVIEW", hms: "", srcNote: "准备扫描" };
  const sub = V49.aucZtSubFilterV5816 || "ALL";
  const phaseBanner = {
    FAKE_WATCH: { txt: "⚠️ 09:15~09:20 撤单监测期（只抓假拉撤单黑名单，09:20后真资金进场，09:25准点定格挂单）", clr: "#fde047", bd: "rgba(234,179,8,0.5)", bg: "rgba(234,179,8,0.12)" },
    REAL_BID: { txt: "⚡ 09:20~09:25 不可撤单真金白银期（实时追踪抢筹斜率与低开勾头，09:25:05自动定格响铃！）", clr: "#7dd3fc", bd: "rgba(56,189,248,0.55)", bg: "rgba(14,165,233,0.14)" },
    LOCK_ORDER: { txt: "🔥 09:25~09:30 黄金挂单5分钟！名单已锁定（单池双标：🔥首板冲板 / 👑连板弱转强 · 实证卡死≤+6.5%防大面）", clr: "#86efac", bd: "rgba(52,211,153,0.7)", bg: "rgba(16,185,129,0.18)" },
    POST_TRACK: { txt: `📡 今早 ${meta.lockedAt || "09:25"} 竞价预测已锁定 · 盘中实时追踪封板与防核状态`, clr: "#a5f3fc", bd: "rgba(34,211,238,0.5)", bg: "rgba(6,182,212,0.12)" },
    PREVIEW: { txt: "🌙 非竞价时段预演（实时按实证模型扫描全市场强承接标的 · 交易日 09:20 锁底稿，09:25:05 准点定格响铃出单）", clr: "#cbd5e1", bd: "rgba(148,163,184,0.38)", bg: "rgba(15,23,42,0.55)" }
  }[meta.phase] || { txt: "🔥 竞价冲板预测引擎就绪", clr: "#cbd5e1", bd: "rgba(148,163,184,0.35)", bg: "rgba(15,23,42,0.5)" };

  const cntFirst = list.filter((x) => x.geneKey === "FIRST").length;
  const cntConsec = list.filter((x) => x.geneKey === "CONSEC").length;
  const cntHigh = list.filter((x) => x.shapeKey === "HIGH").length;
  const cntLow = list.filter((x) => x.shapeKey === "LOW").length;

  const filtered = list.filter((x) => {
    if (sub === "FIRST") return x.geneKey === "FIRST";
    if (sub === "CONSEC") return x.geneKey === "CONSEC";
    if (sub === "HIGH") return x.shapeKey === "HIGH";
    if (sub === "LOW") return x.shapeKey === "LOW";
    return true;
  });

  const subBtns = [
    ["ALL", `全部 (${list.length})`],
    ["FIRST", `🔥首板冲板 (${cntFirst})`],
    ["CONSEC", `👑连板弱转强 (${cntConsec})`],
    ["HIGH", `🚀高开抢筹 (${cntHigh})`],
    ["LOW", `🪝低开反核 (${cntLow})`]
  ].map(([k, lbl]) => {
    const act = sub === k;
    return `<button type="button" onclick="setAuctionZtSubFilterV5816('${k}')" style="padding:3px 9px;border-radius:999px;font-size:10.8px;font-weight:800;cursor:pointer;border:1px solid ${act ? "#f97316" : "rgba(148,163,184,0.32)"};background:${act ? "rgba(249,115,22,0.22)" : "rgba(15,23,42,0.5)"};color:${act ? "#ffedd5" : "var(--txt-2)"};">${lbl}</button>`;
  }).join("");

  const cardsHtml = filtered.length ? filtered.map((it) => {
    const dispChg = (it.liveChg != null) ? it.liveChg : it.chg;
    const dispPx = (it.livePx != null && it.livePx > 0) ? it.livePx : it.px;
    const chgCls = dispChg > 0 ? "up" : (dispChg < 0 ? "dn" : "");
    const geneStyle = it.geneKey === "CONSEC"
      ? "background:rgba(245,158,11,0.2);color:#fde047;border:1px solid rgba(250,204,21,0.55);"
      : "background:rgba(239,68,68,0.18);color:#fca5a5;border:1px solid rgba(248,113,113,0.55);";
    const shapeStyle = it.shapeKey === "LOW"
      ? "background:rgba(16,185,129,0.2);color:#6ee7b7;border:1px solid rgba(52,211,153,0.55);"
      : "background:rgba(56,189,248,0.18);color:#7dd3fc;border:1px solid rgba(56,189,248,0.5);";
    const slopeTxt = it.delta0920 != null
      ? `09:20→25 <b class="${it.delta0920 >= 0 ? "up" : "dn"}">${it.snap0920Chg >= 0 ? "+" : ""}${it.snap0920Chg}%→${it.chg >= 0 ? "+" : ""}${it.chg}% (${it.delta0920 >= 0 ? "+" : ""}${it.delta0920}%)</b>`
      : `开盘/现涨 <b class="${it.chg >= 0 ? "up" : "dn"}">${it.chg >= 0 ? "+" : ""}${it.chg}%</b>`;
    const postBadge = it.hitZt
      ? `<span class="radar-badge" style="background:rgba(239,68,68,0.26);color:#fecaca;border:1px solid #ef4444;">🎯 已封涨停!</span>`
      : (it.dumpWarn ? `<span class="radar-badge" style="background:rgba(239,68,68,0.24);color:#fca5a5;border:1px solid #f87171;">🚨 较开盘砸${it.dumpFromOpen}%·防核撤单</span>` : "");
    return `<div class="radar-card" style="border-color:${it.shapeKey === "LOW" ? "rgba(52,211,153,0.58)" : "rgba(249,115,22,0.55)"};" onclick="openStockFromRadarV570('${it.code}')">
      <div class="radar-card-top">
        <div style="min-width:0;display:flex;align-items:baseline;gap:5px;flex-wrap:wrap;">
          <span class="radar-card-nm">${esc(it.name)}</span>
          <span class="radar-card-code">${it.code}</span>
          <span style="font-size:10px;color:var(--txt-3);">${esc(it.ind)}</span>
        </div>
        <div style="display:flex;align-items:center;gap:6px;">
          <span style="padding:1px 6px;border-radius:6px;font-size:10.5px;font-weight:900;background:rgba(248,207,92,0.18);color:#fde68a;border:1px solid rgba(248,207,92,0.5);">冲板 ${it.score}分</span>
          <span style="font-size:11.2px;font-weight:800;color:var(--txt-2);">${dispPx > 0 ? dispPx.toFixed(2) : "--"}</span>
          <span class="radar-card-chg ${chgCls}">${dispChg >= 0 ? "+" : ""}${dispChg.toFixed(2)}%</span>
        </div>
      </div>
      <div class="radar-card-mid">
        <span class="radar-badge" style="${geneStyle}">${it.geneBadge}</span>
        <span class="radar-badge" style="${shapeStyle}">${it.shapeBadge}</span>
        ${renderZtGenePillHtmlV5819(it.code)}
        <span class="radar-badge" style="background:rgba(148,163,184,0.15);color:#e2e8f0;border:1px solid rgba(148,163,184,0.3);">爆量占昨 ${it.burstPct}% (${it.amtWan >= 10000 ? (it.amtWan / 10000).toFixed(2) + "亿" : it.amtWan + "万"})</span>
        ${it.secCnt >= 2 ? `<span class="radar-badge" style="background:rgba(249,115,22,0.18);color:#fdba74;border:1px solid rgba(249,115,22,0.45);">🔥板块共振(${it.secCnt}只)</span>` : ""}
        ${it.isVac ? `<span class="radar-badge" style="background:rgba(16,185,129,0.18);color:#6ee7b7;border:1px solid rgba(52,211,153,0.45);">👑真真空无墙</span>` : ""}
        ${postBadge}
      </div>
      <div class="radar-card-bot">
        <span>${slopeTxt} · 贴身套牢 <b>${it.ov05}%</b></span>
        <span>${it.weibi5 != null ? `委比 <b>${it.weibi5 >= 0 ? "+" : ""}${it.weibi5.toFixed(0)}%</b> · ` : ""}${esc(it.wbLabel)}</span>
      </div>
      <div style="margin-top:4px;padding:4px 8px;border-radius:6px;background:rgba(16,185,129,0.14);border:1px solid rgba(52,211,153,0.45);color:#a7f3d0;font-size:10.6px;font-weight:800;">
        📌 ${esc(it.orderTip)}
      </div>
      <div class="radar-card-acts" style="flex-wrap:wrap;gap:4px;">
        <button type="button" class="radar-act-btn" onclick="openBrokerAppWithCodeV50(event,'${it.code}','ths')" style="color:#fda4af;border-color:rgba(244,63,94,0.45);">📈同花顺</button>
        <button type="button" class="radar-act-btn" onclick="openBrokerAppWithCodeV50(event,'${it.code}','tdx')" style="color:#86efac;border-color:rgba(34,197,94,0.45);">💹通达信</button>
        <button type="button" class="radar-act-btn" onclick="pinCodeToOpenFundMonitorV586(event,'${it.code}','${it.geneBadge}')" style="color:#7dd3fc;border-color:rgba(56,189,248,0.45);">➕盯资金</button>
        <span style="font-size:10px;color:var(--txt-3);font-weight:700;margin-left:auto;">看筹码详情 ›</span>
      </div>
    </div>`;
  }).join("") : `<div style="padding:18px;text-align:center;font-size:11.6px;color:var(--txt-3);background:rgba(15,23,42,0.45);border-radius:10px;border:1px dashed rgba(148,163,184,0.28);">当前暂无同时满足「爆量占昨比 + 无死卖墙 + ≤+6.5%防大面」的竞价冲板票（宁缺毋滥，点右上「🔄立即扫盘」刷新）</div>`;

  return `<div style="width:100%;display:flex;flex-direction:column;gap:8px;">
    <div style="padding:9px 12px;border-radius:10px;background:${phaseBanner.bg};border:1px solid ${phaseBanner.bd};color:${phaseBanner.clr};font-size:11.4px;font-weight:800;display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;">
      <span>${phaseBanner.txt}</span>
      <span style="font-size:10.2px;opacity:0.9;">数据源：${esc(meta.srcNote || "")} ${meta.hms ? "· " + meta.hms : ""}</span>
    </div>
    <div style="display:flex;align-items:center;justify-content:space-between;gap:6px;flex-wrap:wrap;">
      <div style="display:flex;align-items:center;gap:5px;flex-wrap:wrap;">${subBtns}</div>
      <div style="display:flex;align-items:center;gap:5px;flex-wrap:wrap;">
        <button type="button" class="pill-btn" onclick="pinAllAucZtTopToVipV5816()" style="padding:3px 9px;font-size:10.5px;border-color:rgba(56,189,248,0.55);color:#7dd3fc;">🎯前5全送3秒监控(防核)</button>
        <button type="button" class="pill-btn gold-act" onclick="pollAuctionZtPredictV5816(true)" style="padding:3px 9px;font-size:10.5px;">🔄立即扫盘</button>
      </div>
    </div>
    <div class="radar-grid">${cardsHtml}</div>
  </div>`;
}

// ==================== V58.17 板块资金全景雷达（加速榜TOP8 + 三榜TOP6 + 资金异动LIVE卡片墙 + 成分股钻取弹窗） ====================
let _secPanoBusyV5817 = false;

function _fmtYiV5817(yuanOrWan, isWan = true) {
  const w = isWan ? Number(yuanOrWan || 0) : (Number(yuanOrWan || 0) / 10000);
  const s = w >= 0 ? "+" : "-";
  const a = Math.abs(w);
  return a >= 10000 ? `${s}${(a / 10000).toFixed(2)}亿` : `${s}${Math.round(a)}万`;
}

function setSecPanoScopeV5817(scope) {
  V49.secPanoScopeV5817 = scope || "ALL";
  if (V49.activePage === "radar") renderLiveSurgeRadarPageV570(true);
}

function toggleSecPanoRank3V5817() {
  V49.secPanoShowRank3V5817 = !V49.secPanoShowRank3V5817;
  if (V49.activePage === "radar") renderLiveSurgeRadarPageV570(true);
}

function toggleSecPanoFoldV5817() {
  V49.secPanoFoldedV5817 = !V49.secPanoFoldedV5817;
  if (V49.activePage === "radar") renderLiveSurgeRadarPageV570(true);
}

function _unwrapEmDiffV5821(res) {
  const d = res && res.data && res.data.diff;
  if (!d) return [];
  return Array.isArray(d) ? d : Object.values(d);
}

function closeSectorConstituentsModalV5817() {
  const m = document.getElementById("sectorConstituentsModalV5817");
  if (!m) return;
  m.classList.remove("show");
  m.style.display = "none";
}

function _buildSecPanoFallbackFromRadarV5817() {
  const hot = (V49.radarMetaV572 && Array.isArray(V49.radarMetaV572.hotSectors)) ? V49.radarMetaV572.hotSectors : [];
  const surgeAll = [...(V49.liveSurgeListV569 || []), ...(V49.livePullbackListV570 || []), ...(V49.liveUnsealListV570 || [])];
  const map = new Map();
  hot.forEach((h) => {
    const nm = String(h.ind || "").trim();
    if (!nm) return;
    map.set(nm, { code: "", name: nm, type: "IND", chg: 0, netWan: 0, netPct: 0, ztCnt: Number(h.secZt || 0), surgeCnt: Number(h.surgeCnt || 0), spd: 0, vr: 1.0, leadName: "", isFallback: true });
  });
  surgeAll.forEach((x) => {
    const nm = String(x.ind || "").trim();
    if (!nm) return;
    if (!map.has(nm)) map.set(nm, { code: "", name: nm, type: "IND", chg: 0, netWan: 0, netPct: 0, ztCnt: 0, surgeCnt: 0, spd: 0, vr: 1.0, leadName: x.name || "", isFallback: true });
    const it = map.get(nm);
    it.netWan += Number(x.mingWan || x.mainNetWan || 0);
    it.chg = Math.max(it.chg, Number(x.chg || 0));
    it.surgeCnt = (it.surgeCnt || 0) + 1;
    if (!it.leadName && x.name) it.leadName = x.name;
  });
  // V58.21 兜底再加一层：如果东财与雷达都暂空，用 ANCHOR_MAP(3200主板)按行业聚合前12热门行业，保证永不白屏
  if (map.size < 4 && typeof ANCHOR_MAP !== "undefined" && ANCHOR_MAP) {
    const cntMap = {};
    Object.values(ANCHOR_MAP).forEach((a) => {
      const ind = String((a && a.ind) || "").trim();
      if (!ind || ind === "主板" || ind === "细分行业") return;
      cntMap[ind] = (cntMap[ind] || 0) + 1;
    });
    Object.entries(cntMap)
      .sort((a, b) => b[1] - a[1])
      .slice(0, 12)
      .forEach(([ind, cnt]) => {
        if (!map.has(ind)) {
          map.set(ind, { code: "", name: ind, type: "IND", chg: 0, netWan: 0, netPct: 0, ztCnt: 0, surgeCnt: 0, spd: 0, vr: 1.0, leadName: `${cnt}只成分股`, isFallback: true });
        }
      });
  }
  return Array.from(map.values()).map((it) => {
    const sc = Math.max(40, Math.min(95, 48 + (it.ztCnt || 0) * 5 + (it.surgeCnt || 0) * 3 + (it.netWan > 0 ? 12 : 0)));
    return { ...it, accScore: Number(sc.toFixed(1)) };
  }).sort((a, b) => b.accScore - a.accScore);
}

async function refreshSectorPanoramaV5817(force = false) {
  if (_secPanoBusyV5817 && !force) return;
  _secPanoBusyV5817 = true;
  const _wd = setTimeout(() => { _secPanoBusyV5817 = false; }, 6000);
  try {
    const _rTo = (p, ms) => Promise.race([Promise.resolve(p).catch(() => null), new Promise((r) => setTimeout(() => r(null), ms))]);
    const fields = "f12,f14,f2,f3,f8,f10,f22,f62,f184,f128,f140,f136,f104,f105";
    const ts = Date.now();
    const uInd = `https://push2.eastmoney.com/api/qt/clist/get?pn=1&pz=80&po=1&np=1&fltt=2&invt=2&fid=f62&fs=m%3A90%2Bt%3A2&fields=${fields}&_=${ts}`;
    const uCon = `https://push2.eastmoney.com/api/qt/clist/get?pn=1&pz=80&po=1&np=1&fltt=2&invt=2&fid=f62&fs=m%3A90%2Bt%3A3&fields=${fields}&_=${ts + 1}`;
    const uIndDn = `https://push2.eastmoney.com/api/qt/clist/get?pn=1&pz=20&po=0&np=1&fltt=2&invt=2&fid=f62&fs=m%3A90%2Bt%3A2&fields=${fields}&_=${ts + 2}`;
    const uConDn = `https://push2.eastmoney.com/api/qt/clist/get?pn=1&pz=20&po=0&np=1&fltt=2&invt=2&fid=f62&fs=m%3A90%2Bt%3A3&fields=${fields}&_=${ts + 3}`;

    const [rInd, rCon, rIndDn, rConDn] = (typeof fetchEastmoneyJsonWithJsonpV51 === "function")
      ? await Promise.all([
          _rTo(fetchEastmoneyJsonWithJsonpV51(uInd, 2600), 2700),
          _rTo(fetchEastmoneyJsonWithJsonpV51(uCon, 2600), 2700),
          _rTo(fetchEastmoneyJsonWithJsonpV51(uIndDn, 2400), 2500),
          _rTo(fetchEastmoneyJsonWithJsonpV51(uConDn, 2400), 2500)
        ])
      : [null, null, null, null];

    const hotMap = {};
    ((V49.radarMetaV572 && V49.radarMetaV572.hotSectors) || []).forEach((h) => {
      if (h && h.ind) hotMap[String(h.ind).trim()] = Number(h.secZt || 0);
    });

    const parseSec = (res, type) => {
      const diff = _unwrapEmDiffV5821(res);
      return diff.map((d) => {
        const nm = String(d.f14 || "").trim();
        if (!nm || /昨日|连板|百元|含B|含H|MSCI|富时|标普|标准普尔|融资融券|融券|转融|深股通|沪股通|HS300|沪深300|深成500|上证50|上证180|上证380|中证|创业板|科创板|北证|基金重仓|基金减仓|机构重仓|社保重仓|QFII|券商重仓|疑似减持|减持|增持|回购计划|股份回购|小盘股|中盘股|大盘股|微盘股|大盘价值|大盘成长|小盘价值|小盘成长|低价股|高价股|破净|ST板块|退市|新股|次新股|预盈|预增|预亏|预减|股权激励|质押|定增|解禁|送转|高送转|分红|含可转债|可转债|AB股|AH股|PPP|宁组合|茅指数|中特估|价值股|红利股|低市盈率|央国企改革|国企改革|高股息|破发|触板/.test(nm)) return null;
        const netWan = Number(d.f62 || 0) / 10000;
        const chg = Number(d.f3 || 0);
        const netPct = Number(d.f184 || 0);
        const spd = Number(d.f22 || 0);
        const vr = Number(d.f10 || 1.0);
        // V58.22 严禁用「上涨家数×0.12」冒充真实涨停家数！只认全市场真实涨停池 hotMap 精确聚合值
        const ztCnt = Number(hotMap[nm] || 0);
        const accScore = Math.max(20, Math.min(99,
          42 + Math.min(26, Math.max(0, netWan / 28000 * 26)) +
          Math.min(18, Math.max(0, chg * 3.2)) +
          Math.min(8, Math.max(0, ztCnt * 1.4)) +
          Math.min(6, Math.max(0, spd * 30))
        ));
        return {
          code: String(d.f12 || "").trim(),
          name: nm, type, chg, netWan, netPct, spd, vr, ztCnt,
          upCnt: Number(d.f104 || 0), dnCnt: Number(d.f105 || 0),
          leadName: String(d.f128 || "").trim(),
          leadCode: normalizeCode6(d.f140 || ""),
          leadChg: Number(d.f136 || 0),
          accScore: Number(accScore.toFixed(1)),
          isFallback: false
        };
      }).filter(Boolean);
    };

    const byKey = new Map();
    [...parseSec(rInd, "IND"), ...parseSec(rCon, "CON"), ...parseSec(rIndDn, "IND"), ...parseSec(rConDn, "CON")].forEach((x) => {
      const k = `${x.type}:${x.name}`;
      if (!byKey.has(k)) byKey.set(k, x);
    });
    const list = Array.from(byKey.values());
    const bj = (typeof getBjNow === "function") ? getBjNow() : { hms: "" };
    if (list.length > 0) {
      V49.secPanoListV5817 = list;
      V49.secPanoSrcV5817 = "东财实时板块接口";
      V49.secPanoHmsV5817 = bj.hms;
    } else {
      V49.secPanoListV5817 = _buildSecPanoFallbackFromRadarV5817();
      V49.secPanoSrcV5817 = "雷达/涨停池聚合兜底";
      V49.secPanoHmsV5817 = bj.hms;
    }
    if (V49.activePage === "radar" && V49.radarTabV570 !== "VIP" && V49.radarTabV570 !== "AUCTION_ZT") {
      renderLiveSurgeRadarPageV570(true);
    }
  } finally {
    clearTimeout(_wd);
    _secPanoBusyV5817 = false;
  }
}

async function openSectorConstituentsModalV5817(secCode, secName, secType) {
  const modal = document.getElementById("sectorConstituentsModalV5817");
  const titleEl = document.getElementById("scModalTitleV5817");
  const metaEl = document.getElementById("scModalMetaV5817");
  const bodyEl = document.getElementById("scModalBodyV5817");
  if (!modal || !bodyEl) return;
  modal.style.zIndex = "500";
  modal.classList.add("show");
  modal.style.display = "flex";
  if (titleEl) titleEl.innerHTML = `${esc(secName)} <span class="v5817-type ${secType === "IND" ? "ind" : ""}">${secType === "IND" ? "行业" : "概念"}</span>`;
  if (metaEl) metaEl.textContent = "正在拉取该板块领涨/领跌成分股…";
  bodyEl.innerHTML = `<div style="padding:18px;text-align:center;color:var(--txt-3);">📡 实时加载 ${esc(secName)} 成分股中…</div>`;

  let ups = [], dns = [], srcTxt = "";
  const _rTo = (p, ms) => Promise.race([Promise.resolve(p).catch(() => null), new Promise((r) => setTimeout(() => r(null), ms))]);
  try {
    if (secCode && typeof fetchEastmoneyJsonWithJsonpV51 === "function") {
      const fs = `b:${secCode}`;
      const fields = "f12,f14,f2,f3,f6,f62";
      const ts = Date.now();
      const uUp = `https://push2.eastmoney.com/api/qt/clist/get?pn=1&pz=12&po=1&np=1&fltt=2&invt=2&fid=f3&fs=${encodeURIComponent(fs)}&fields=${fields}&_=${ts}`;
      const uDn = `https://push2.eastmoney.com/api/qt/clist/get?pn=1&pz=12&po=0&np=1&fltt=2&invt=2&fid=f3&fs=${encodeURIComponent(fs)}&fields=${fields}&_=${ts + 1}`;
      const [rUp, rDn] = await Promise.all([_rTo(fetchEastmoneyJsonWithJsonpV51(uUp, 1900), 2100), _rTo(fetchEastmoneyJsonWithJsonpV51(uDn, 1900), 2100)]);
      const mapSt = (res) => _unwrapEmDiffV5821(res).map((d) => ({
        code: normalizeCode6(d.f12), name: String(d.f14 || "").trim(),
        px: Number(d.f2 || 0), chg: Number(d.f3 || 0),
        netWan: Number(d.f62 || 0) / 10000
      })).filter((x) => x.code && x.px > 0);
      ups = mapSt(rUp).slice(0, 8);
      dns = mapSt(rDn).slice(0, 8);
      srcTxt = (ups.length || dns.length) ? "东财板块实时成分股" : "";
    }
    // V58.21 手机/代理防卡死双保险：东财超时或为空时，自动从本地雷达 + STATE.rows + ANCHOR_MAP(3200主板)匹配同行业股并直拉腾讯L1实时行情！
    if (!ups.length && !dns.length) {
      const uniq = new Map();
      const matchInd = (ind) => {
        const s = String(ind || "").trim();
        return s && secName && (s.includes(secName) || secName.includes(s));
      };
      [...(V49.liveSurgeListV569 || []), ...(V49.livePullbackListV570 || []), ...(V49.liveUnsealListV570 || [])]
        .filter((x) => x && matchInd(x.ind))
        .forEach((x) => {
          const c = normalizeCode6(x.code);
          if (c && !uniq.has(c)) uniq.set(c, { code: c, name: x.name || c, px: Number(x.px || 0), chg: Number(x.chg || 0), netWan: Number(x.mingWan || x.mainNetWan || 0) });
        });
      ((STATE && Array.isArray(STATE.rows)) ? STATE.rows : [])
        .filter((r) => r && matchInd(r.ind || r.industry))
        .forEach((r) => {
          const c = normalizeCode6(r.code);
          if (c && !uniq.has(c)) uniq.set(c, { code: c, name: r.name || c, px: Number(r.price || 0), chg: Number(r.pct || r.chg || 0), netWan: Number(r.lw_ming_wan || 0) });
        });
      if (uniq.size < 16 && typeof ANCHOR_MAP !== "undefined" && ANCHOR_MAP) {
        const ancHits = Object.entries(ANCHOR_MAP)
          .filter(([c, a]) => a && matchInd(a.ind) && !uniq.has(c))
          .sort((a, b) => Number(b[1].amt20 || 0) - Number(a[1].amt20 || 0))
          .slice(0, 16 - uniq.size);
        ancHits.forEach(([c, a]) => {
          uniq.set(c, { code: c, name: String(a.name || (typeof getStockDisplayNameV51 === "function" ? getStockDisplayNameV51(c) : c) || c), px: Number(a.c || 0), chg: 0, netWan: 0 });
        });
      }
      const cands = Array.from(uniq.values()).slice(0, 16);
      if (cands.length && typeof fetchTencentL1Batch === "function") {
        const l1 = await _rTo(fetchTencentL1Batch(cands.map((x) => x.code)), 2100) || {};
        cands.forEach((it) => {
          const q = l1[it.code];
          if (q && Number(q.price || 0) > 0) {
            it.px = Number(q.price);
            if (q.chg != null && isFinite(Number(q.chg))) it.chg = Number(q.chg);
            if (q.name) it.name = String(q.name);
            if (q.mingWan != null) it.netWan = Number(q.mingWan);
          }
        });
        srcTxt = "腾讯L1实时成分股兜底";
      } else {
        srcTxt = "本地行业池匹配兜底";
      }
      const sorted = cands.sort((a, b) => b.chg - a.chg);
      ups = sorted.filter((x) => x.chg >= 0).slice(0, 8);
      dns = sorted.filter((x) => x.chg < 0).reverse().slice(0, 8);
    }
  } catch (e) {
    srcTxt = "加载异常，已自动保护";
  }

  if (metaEl) metaEl.textContent = srcTxt ? `${srcTxt} · 涨${ups.length} / 跌${dns.length}` : "暂无实时成分股数据";
  const mkRow = (s, isUp) => `<div style="display:flex;align-items:center;justify-content:space-between;gap:8px;padding:7px 8px;border-radius:7px;background:rgba(255,255,255,0.04);margin-bottom:5px;cursor:pointer;" onclick="closeSectorConstituentsModalV5817();openStockFromRadarV570('${esc(s.code)}')">
    <div style="min-width:0;">
      <div><b style="color:var(--txt-1);font-size:12.8px;">${esc(s.name)}</b> <span style="font-size:10.3px;color:var(--txt-3);">${esc(s.code)}</span></div>
      <div style="font-size:10.4px;color:var(--txt-3);">现价 ${s.px > 0 ? s.px.toFixed(2) : "--"}${s.netWan ? ` · 主力 ${_fmtYiV5817(s.netWan, true)}` : ""}</div>
      <div style="display:flex;gap:5px;margin-top:4px;flex-wrap:wrap;">
        <button type="button" class="radar-act-btn" onclick="openBrokerAppWithCodeV50(event,'${esc(s.code)}','ths')" style="padding:2px 6px;font-size:10px;color:#fda4af;">同花顺</button>
        <button type="button" class="radar-act-btn" onclick="openBrokerAppWithCodeV50(event,'${esc(s.code)}','tdx')" style="padding:2px 6px;font-size:10px;color:#86efac;">通达信</button>
        <button type="button" class="radar-act-btn" onclick="pinCodeToOpenFundMonitorV586(event,'${esc(s.code)}','📡${esc(secName.slice(0,4))}')" style="padding:2px 6px;font-size:10px;color:#7dd3fc;">＋盯资金</button>
      </div>
    </div>
    <div style="font-size:14.5px;font-weight:900;color:${isUp ? "#ff4d5a" : "#22e58b"};white-space:nowrap;">${s.chg >= 0 ? "+" : ""}${s.chg.toFixed(2)}%</div>
  </div>`;

  bodyEl.innerHTML = `<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:10px;">
    <div style="background:#0a101b;border:1px solid rgba(148,163,184,0.16);border-radius:10px;padding:9px;">
      <div style="font-size:11.8px;font-weight:900;color:#ff4d5a;margin-bottom:6px;padding-bottom:4px;border-bottom:1px dashed rgba(148,163,184,0.18);">📈 领涨 / 强势成分股 (${ups.length})</div>
      ${ups.length ? ups.map((s) => mkRow(s, true)).join("") : `<div style="padding:12px;text-align:center;color:var(--txt-3);font-size:11px;">该板块当前暂无领涨主板股（或属于概念板块需等东财恢复）</div>`}
    </div>
    <div style="background:#0a101b;border:1px solid rgba(148,163,184,0.16);border-radius:10px;padding:9px;">
      <div style="font-size:11.8px;font-weight:900;color:#22e58b;margin-bottom:6px;padding-bottom:4px;border-bottom:1px dashed rgba(148,163,184,0.18);">📉 领跌 / 回调避雷股 (${dns.length})</div>
      ${dns.length ? dns.map((s) => mkRow(s, false)).join("") : `<div style="padding:12px;text-align:center;color:var(--txt-3);font-size:11px;">该板块当前暂无领跌主板股</div>`}
    </div>
  </div>`;
}

function renderSectorPanoramaHtmlV5817() {
  if (V49.secPanoShowRank3V5817 === undefined) V49.secPanoShowRank3V5817 = true;
  if (V49.secPanoFoldedV5817 === undefined) V49.secPanoFoldedV5817 = false;
  const scope = V49.secPanoScopeV5817 || "ALL";
  const allList = (Array.isArray(V49.secPanoListV5817) && V49.secPanoListV5817.length)
    ? V49.secPanoListV5817
    : _buildSecPanoFallbackFromRadarV5817();
  const list = allList.filter((x) => scope === "ALL" || x.type === scope);
  const folded = Boolean(V49.secPanoFoldedV5817);
  const showRank3 = Boolean(V49.secPanoShowRank3V5817);
  const srcNote = V49.secPanoSrcV5817 || "正在同步板块数据";
  const hms = V49.secPanoHmsV5817 || "";
  const rkCls = (i) => (i === 0 ? "r1" : (i === 1 ? "r2" : (i === 2 ? "r3" : "")));
  const tTag = (t) => `<span class="v5817-type ${t === "IND" ? "ind" : ""}">${t === "IND" ? "行业" : "概念"}</span>`;

  const top8 = [...list].sort((a, b) => b.accScore - a.accScore).slice(0, 8);
  const gain6 = [...list].sort((a, b) => b.chg - a.chg).slice(0, 6);
  const zt6 = [...list].sort((a, b) => b.ztCnt - a.ztCnt || b.chg - a.chg).slice(0, 6);
  const flow6 = [...list].sort((a, b) => b.netWan - a.netWan).slice(0, 6);
  // 资金异动精选：前4流入 + 前4流出/拉高出货
  const inTop = [...list].filter((x) => x.netWan > 0).sort((a, b) => Math.abs(b.netWan) - Math.abs(a.netWan)).slice(0, 4);
  const outTop = [...list].filter((x) => x.netWan < 0).sort((a, b) => Math.abs(b.netWan) - Math.abs(a.netWan)).slice(0, 4);
  const faList = [...inTop, ...outTop];

  const top8Html = top8.map((it, i) => `
    <div class="v5817-acc-card" onclick="openSectorConstituentsModalV5817('${esc(it.code)}','${esc(it.name)}','${it.type}')">
      <div style="display:flex;align-items:center;justify-content:space-between;gap:5px;margin-bottom:4px;">
        <div style="display:flex;align-items:center;gap:5px;min-width:0;">
          <span class="v5817-rk ${rkCls(i)}">${i + 1}</span>
          ${tTag(it.type)}
          <span style="font-size:12px;font-weight:900;color:#f8fafc;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${esc(it.name)}</span>
        </div>
        <span style="font-size:14px;font-weight:900;color:#f8cf5c;">${it.accScore.toFixed(1)}</span>
      </div>
      <div style="display:flex;flex-wrap:wrap;gap:3px 7px;font-size:10px;color:#94a3b8;">
        <span>净入 <b style="color:${it.netWan >= 0 ? "#ff4d5a" : "#22e58b"};">${_fmtYiV5817(it.netWan, true)}</b></span>
        <span>涨停 <b style="color:#e2e8f0;">${it.ztCnt}家</b></span>
        <span>涨 <b style="color:${it.chg >= 0 ? "#ff4d5a" : "#22e58b"};">${it.chg >= 0 ? "+" : ""}${it.chg.toFixed(2)}%</b></span>
      </div>
      <div class="v5817-bar-bg"><div class="v5817-bar-fg" style="width:${Math.min(100, it.accScore)}%;"></div></div>
    </div>`).join("");

  const mkRankRows = (arr, mode) => arr.map((it, i) => {
    const val = mode === "GAIN"
      ? `<span style="color:${it.chg >= 0 ? "#ff4d5a" : "#22e58b"};font-weight:900;">${it.chg >= 0 ? "+" : ""}${it.chg.toFixed(2)}%</span>`
      : (mode === "ZT"
        ? (it.ztCnt > 0 ? `<span style="color:#ff4d5a;font-weight:900;">${it.ztCnt} 涨停</span>` : `<span style="color:#fda4af;font-weight:800;">涨${it.upCnt || 0}家</span>`)
        : `<span style="color:${it.netWan >= 0 ? "#f8cf5c" : "#22e58b"};font-weight:900;">${_fmtYiV5817(it.netWan, true)}</span>`);
    const sub = mode === "GAIN"
      ? `净入 ${_fmtYiV5817(it.netWan, true)}${it.leadName ? ` · 领涨 ${esc(it.leadName)}` : ""}`
      : (mode === "ZT"
        ? `${it.leadName ? `龙头 ${esc(it.leadName)} · ` : ""}涨幅 ${it.chg >= 0 ? "+" : ""}${it.chg.toFixed(2)}%`
        : `涨幅 ${it.chg >= 0 ? "+" : ""}${it.chg.toFixed(2)}% · 净占比 ${it.netPct >= 0 ? "+" : ""}${it.netPct.toFixed(2)}%`);
    return `<div class="v5817-rc-row" onclick="openSectorConstituentsModalV5817('${esc(it.code)}','${esc(it.name)}','${it.type}')">
      <div style="display:flex;align-items:center;gap:6px;min-width:0;">
        <span class="v5817-rk ${rkCls(i)}">${i + 1}</span>
        <div style="min-width:0;">
          <div style="display:flex;align-items:center;gap:4px;">${tTag(it.type)}<span style="font-size:11.6px;font-weight:800;color:#f8fafc;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${esc(it.name)}</span></div>
          <div style="font-size:9.8px;color:#8090aa;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${sub}</div>
        </div>
      </div>
      <div style="font-size:12px;white-space:nowrap;">${val}</div>
    </div>`;
  }).join("");

  const faHtml = faList.map((it, idx) => {
    const isIn = it.netWan >= 0;
    const isAbsorb = isIn && it.chg <= 0.3;
    const isDump = !isIn && it.chg >= 0.8;
    const lbl = isIn ? "主力抢筹" : (isDump ? "拉高出货" : "主力出逃");
    const pill = isAbsorb
      ? `<span class="v5817-fa-pill abs">逆势吸筹</span>`
      : (isIn && it.netPct >= 4.0
        ? `<span class="v5817-fa-pill big">超大单主买</span>`
        : (isDump ? `<span class="v5817-fa-pill run">主力出逃</span>` : ""));
    return `<div class="v5817-fa-card ${isIn ? "inflow" : "outflow"}" onclick="openSectorConstituentsModalV5817('${esc(it.code)}','${esc(it.name)}','${it.type}')">
      <div style="display:flex;align-items:center;justify-content:space-between;font-size:10.4px;font-weight:800;">
        <span style="color:${isIn ? "#f8cf5c" : "#94a3b8"};">${String(idx + 1).padStart(2, "0")} ${lbl}</span>
        <span style="color:${it.chg >= 0 ? "#ff4d5a" : "#22e58b"};">${it.chg >= 0 ? "+" : ""}${it.chg.toFixed(2)}%</span>
      </div>
      <div style="display:flex;align-items:center;gap:5px;">
        <span style="font-size:13px;font-weight:900;color:#f8fafc;">${esc(it.name)}</span>${tTag(it.type)}
      </div>
      <div style="font-size:17px;font-weight:900;color:${isIn ? "#ff4d5a" : "#22e58b"};">${_fmtYiV5817(it.netWan, true)}</div>
      <div style="display:flex;align-items:center;gap:5px;flex-wrap:wrap;font-size:10px;color:#8090aa;">
        <span>净占比 ${it.netPct >= 0 ? "+" : ""}${it.netPct.toFixed(2)}%</span>${pill}
        <span style="margin-left:auto;">点看个股 ›</span>
      </div>
    </div>`;
  }).join("");

  const secTab = V49.secPanoTabV5826 || "FLOW";
  const tabBodyHtml = secTab === "ACC"
    ? `<div class="v5817-top8-grid">${top8Html || `<div style="padding:10px;color:#8090aa;font-size:11px;">正在同步全市场板块加速榜…</div>`}</div>`
    : (secTab === "RANK"
      ? `<div class="v5817-rank3-grid">
          <div class="v5817-rank-col"><div class="v5817-rc-hd"><span>📈 板块涨幅排行榜</span><span class="v5817-badge">TOP 6</span></div>${mkRankRows(gain6, "GAIN")}</div>
          <div class="v5817-rank-col"><div class="v5817-rc-hd"><span>🔥 涨停数量排名榜</span><span class="v5817-badge hot">TOP 6</span></div>${mkRankRows(zt6, "ZT")}</div>
          <div class="v5817-rank-col"><div class="v5817-rc-hd"><span>💰 资金净入排行榜</span><span class="v5817-badge gold">TOP 6</span></div>${mkRankRows(flow6, "FLOW")}</div>
        </div>`
      : `<div class="v5817-fa-grid">${faHtml || `<div style="padding:10px;color:#8090aa;font-size:11px;">正在同步板块主力抢筹与出逃…</div>`}</div>`);

  return `<div class="v5817-sec-panel" style="border-radius:20px;">
    <div class="v5817-sec-hd">
      <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;">
        <span class="v5817-sec-title">📡 板块风口舱</span>
        <span class="v5817-badge live">● LIVE</span>
        <span style="font-size:10px;color:#8090aa;">${hms ? hms + " · " : ""}点卡片看成分股</span>
      </div>
      <div style="display:flex;align-items:center;gap:5px;flex-wrap:wrap;">
        <div class="v5817-seg">
          <button type="button" class="${secTab === "FLOW" ? "active" : ""}" onclick="switchSecPanoTabV5826('FLOW')">💰抢筹vs出逃</button>
          <button type="button" class="${secTab === "ACC" ? "active" : ""}" onclick="switchSecPanoTabV5826('ACC')">🔥加速TOP8</button>
          <button type="button" class="${secTab === "RANK" ? "active" : ""}" onclick="switchSecPanoTabV5826('RANK')">📈涨幅/涨停</button>
        </div>
        <div class="v5817-seg">
          <button type="button" class="${scope === "ALL" ? "active" : ""}" onclick="setSecPanoScopeV5817('ALL')">全部</button>
          <button type="button" class="${scope === "IND" ? "active" : ""}" onclick="setSecPanoScopeV5817('IND')">行业</button>
          <button type="button" class="${scope === "CON" ? "active" : ""}" onclick="setSecPanoScopeV5817('CON')">概念</button>
        </div>
        <button type="button" class="pill-btn" onclick="toggleSecPanoFoldV5817()" style="padding:2px 7px;font-size:10.2px;">${folded ? "▾展开" : "▴收起"}</button>
        <button type="button" class="pill-btn" onclick="refreshSectorPanoramaV5817(true)" style="padding:2px 7px;font-size:10.2px;border-color:rgba(52,211,153,0.45);color:#6ee7b7;">🔄</button>
      </div>
    </div>
    ${folded ? "" : `<div class="v5817-scroll-wrap"><div class="v5817-scroll-inner">${tabBodyHtml}</div></div>`}
  </div>`;
}

function switchSecPanoTabV5826(tab) {
  V49.secPanoTabV5826 = tab || "FLOW";
  if (typeof renderLiveSurgeRadarPageV570 === "function") renderLiveSurgeRadarPageV570(true);
}

// ==================== V58.26 底部拇指Dock同步 + 全市场极速搜股 + 纯前端一键截图 ====================
function syncBottomDockV5826() {
  const dockMain = document.getElementById("v5826DockMain");
  const dockDetail = document.getElementById("v5826DockDetail");
  if (!dockMain || !dockDetail) return;
  const page = V49.activePage || "radar";
  const isDetail = page === "detail";
  dockMain.style.display = isDetail ? "none" : "flex";
  dockDetail.style.display = isDetail ? "flex" : "none";
  const bDyn = document.getElementById("v5826DockBtnDyn");
  const bSta = document.getElementById("v5826DockBtnSta");
  if (bDyn) bDyn.classList.toggle("on", page === "radar");
  if (bSta) bSta.classList.toggle("on", page === "home");
}

function openQuickSearchModalV5826() {
  const m = document.getElementById("v5826QuickSearchModal");
  if (!m) return;
  m.classList.add("open");
  const inp = document.getElementById("v5826QuickSearchInput");
  if (inp) { inp.value = ""; setTimeout(() => inp.focus(), 60); }
  renderQuickSearchResultsV5826("");
}

function closeQuickSearchModalV5826() {
  const m = document.getElementById("v5826QuickSearchModal");
  if (m) m.classList.remove("open");
}

let _qsTimerV5832 = 0;
let _qsSeqV5832 = 0;

function submitQuickSearchV5832() {
  const inp = document.getElementById("v5826QuickSearchInput");
  const raw = String((inp && inp.value) || "").trim();
  if (!raw) {
    if (inp) inp.focus();
    return;
  }
  const kw = raw.toUpperCase();
  if (/^\d{6}$/.test(kw)) {
    closeQuickSearchModalV5826();
    openStockFromRadarV570(kw);
    return;
  }
  const first = document.querySelector("#v5826QuickSearchRes .v5826-sr-row[data-code]");
  if (first) {
    first.click();
    return;
  }
  renderQuickSearchResultsV5826(raw, true);
}

function _renderQsListHtmlV5832(box, kw, hits, loadingMsg) {
  const exact6 = /^\d{6}$/.test(kw);
  const hasExact = hits.some((h) => h.c === kw);
  const directHtml = (exact6 && !hasExact)
    ? `<div class="v5826-sr-row" data-code="${kw}" onclick="closeQuickSearchModalV5826();openStockFromRadarV570('${kw}')"><span><b>直达代码 ${kw}</b> <span style="color:var(--txt-3);">拉取实时行情与300日筹码</span></span><span style="color:var(--gold);font-weight:900;">进详情 ›</span></div>`
    : "";
  const statusHtml = loadingMsg
    ? `<div style="padding:6px 10px;font-size:11px;color:var(--txt-3);">${loadingMsg}</div>`
    : "";
  const rowsHtml = hits.slice(0, 16).map((h) => {
    const rightTxt = h.chg != null
      ? `${h.chg >= 0 ? "+" : ""}${Number(h.chg).toFixed(2)}%`
      : (h.tag || "进详情");
    const rightClr = h.chg != null
      ? (h.chg >= 0 ? "var(--up)" : "var(--dn)")
      : "var(--gold)";
    return `<div class="v5826-sr-row" data-code="${h.c}" onclick="closeQuickSearchModalV5826();openStockFromRadarV570('${h.c}')"><span><b style="color:var(--txt-1);">${esc(h.name)}</b> <span style="color:var(--txt-3);font-size:11px;">${h.c} · ${esc(h.ind)}</span></span><span style="color:${rightClr};font-weight:900;white-space:nowrap;">${rightTxt} ›</span></div>`;
  }).join("");
  box.innerHTML = directHtml + statusHtml + (rowsHtml || (!directHtml && !loadingMsg ? `<div style="padding:14px;text-align:center;color:var(--txt-3);font-size:12px;">未找到“${esc(kw)}”，请试试股票简称、拼音首字母或 6 位代码</div>` : ""));
}

async function _fetchRemoteSuggestV5832(q) {
  const out = [];
  // 1) 东方财富全 A 股联想（支持中文/代码/拼音首字母）
  try {
    const cb = "_qsEmCb" + Date.now() + Math.floor(Math.random() * 999);
    const emRows = await new Promise((resolve) => {
      let done = false;
      const finish = (arr) => { if (done) return; done = true; try { delete window[cb]; } catch (_) {} resolve(arr || []); };
      window[cb] = (res) => {
        const tbl = (res && res.QuotationCodeTable && res.QuotationCodeTable.Data) || [];
        const mapped = tbl.filter((d) => d && /^\d{6}$/.test(String(d.Code || ""))).slice(0, 12).map((d) => ({
          c: String(d.Code),
          name: String(d.Name || d.Code),
          ind: String(d.SecurityTypeName || "A股"),
          chg: null,
          tag: "全市场联想"
        }));
        finish(mapped);
      };
      if (typeof loadJsonpScript === "function") {
        loadJsonpScript(`https://searchapi.eastmoney.com/api/suggest/get?input=${encodeURIComponent(q)}&type=14&token=D43BF722C8E33BDC906FB84D85E326E8&count=12&cb=${cb}`, 1800).catch(() => finish([]));
      } else {
        finish([]);
      }
      setTimeout(() => finish([]), 1900);
    });
    emRows.forEach((x) => out.push(x));
  } catch (_) {}
  if (out.length) return out;
  // 2) 腾讯 Smartbox 备用联想（防运营商拦截）
  try {
    const txRows = await new Promise((resolve) => {
      let done = false;
      const finish = (arr) => { if (done) return; done = true; resolve(arr || []); };
      const s = document.createElement("script");
      s.src = `https://smartbox.gtimg.cn/s3/?t=all&q=${encodeURIComponent(q)}`;
      s.onload = () => {
        try {
          const raw = String(window.v_hint || "");
          const arr = raw.split("^").map((seg) => seg.split("~")).filter((p) => p.length >= 3 && (p[0] === "sh" || p[0] === "sz" || p[0] === "bj") && /^\d{6}$/.test(p[1])).slice(0, 12).map((p) => ({
            c: p[1],
            name: String(p[2] || p[1]).replace(/\\u([\da-fA-F]{4})/g, (_, g) => String.fromCharCode(parseInt(g, 16))),
            ind: p[0].toUpperCase(),
            chg: null,
            tag: "全市场联想"
          }));
          finish(arr);
        } catch (_) { finish([]); }
        try { s.remove(); } catch (_) {}
      };
      s.onerror = () => { try { s.remove(); } catch (_) {} finish([]); };
      document.head.appendChild(s);
      setTimeout(() => { try { s.remove(); } catch (_) {} finish([]); }, 1800);
    });
    txRows.forEach((x) => out.push(x));
  } catch (_) {}
  return out;
}

function renderQuickSearchResultsV5826(q, immediate = false) {
  const box = document.getElementById("v5826QuickSearchRes");
  if (!box) return;
  const raw = String(q || "").trim();
  const kw = raw.toUpperCase();
  const hits = [];
  const seen = new Set();
  const add = (code, name, ind, chg, tag) => {
    const c = String(code || "").padStart(6, "0");
    if (!c || seen.has(c)) return;
    if (kw && !c.includes(kw) && !String(name || "").toUpperCase().includes(kw)) return;
    seen.add(c);
    hits.push({ c, name: name || c, ind: ind || "主板", chg, tag: tag || "" });
  };
  (V49.liveSurgeListV569 || []).forEach((x) => add(x.code, x.name, x.ind, x.chg, ""));
  ((typeof DATA !== "undefined" && DATA && Array.isArray(DATA.rows)) ? DATA.rows : []).forEach((x) => add(x.code, x.name, x.real_industry || x.hy_name, x.pct, ""));
  if (typeof _v5831LoadDynLog === "function") {
    try { _v5831LoadDynLog().forEach((x) => add(x.code, x.name, x.ind, x.lastChg, "留痕")); } catch (_) {}
  }
  if (typeof ANCHOR_MAP === "object" && ANCHOR_MAP) {
    for (const c of Object.keys(ANCHOR_MAP)) {
      if (hits.length >= 24 && !kw) break;
      const a = ANCHOR_MAP[c] || {};
      add(c, a.name || c, a.ind || "主板", null, "");
    }
  }
  if (!kw) {
    clearTimeout(_qsTimerV5832);
    _renderQsListHtmlV5832(box, "", hits, "");
    return;
  }
  _renderQsListHtmlV5832(box, kw, hits, "🔍 正在全 A 股实时联想…");
  clearTimeout(_qsTimerV5832);
  const mySeq = ++_qsSeqV5832;
  const runRemote = async () => {
    const remote = await _fetchRemoteSuggestV5832(raw);
    if (mySeq !== _qsSeqV5832) return;
    const merged = [];
    const mSeen = new Set();
    const push = (it) => {
      if (!it || !it.c || mSeen.has(it.c)) return;
      mSeen.add(it.c);
      merged.push(it);
    };
    hits.forEach(push);
    remote.forEach(push);
    _renderQsListHtmlV5832(box, kw, merged, "");
  };
  if (immediate) runRemote();
  else _qsTimerV5832 = setTimeout(runRemote, 120);
}

function captureElementSnapshotV5826(el, titleName) {
  try {
    if (!el) return;
    const rect = el.getBoundingClientRect();
    const w = Math.max(320, Math.min(1400, Math.round(rect.width)));
    const h = Math.max(180, Math.min(2400, Math.round(rect.height)));
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    const canvas = document.createElement("canvas");
    canvas.width = w * dpr;
    canvas.height = h * dpr;
    const ctx = canvas.getContext("2d");
    ctx.scale(dpr, dpr);
    ctx.fillStyle = "#080d1a";
    ctx.fillRect(0, 0, w, h);
    ctx.strokeStyle = "rgba(250,204,21,0.45)";
    ctx.lineWidth = 2;
    ctx.strokeRect(4, 4, w - 8, h - 8);
    ctx.fillStyle = "#fde047";
    ctx.font = "bold 15px sans-serif";
    ctx.fillText(`⚡ 双核驾驶舱 V58.26 · ${titleName || "实盘快照"} · ${new Date().toLocaleTimeString("zh-CN")}`, 16, 28);
    const lines = String(el.innerText || "").split(/\n+/).map((s) => s.trim()).filter(Boolean).slice(0, 32);
    ctx.fillStyle = "#e2e8f0";
    ctx.font = "13px sans-serif";
    let y = 56;
    for (const ln of lines) {
      if (y > h - 18) break;
      ctx.fillText(ln.slice(0, Math.floor((w - 32) / 11)), 16, y);
      y += 22;
    }
    const a = document.createElement("a");
    a.download = `qt8_${String(titleName || "snap").replace(/[^\w\u4e00-\u9fa5]/g, "")}_${Date.now().toString().slice(-4)}.png`;
    a.href = canvas.toDataURL("image/png");
    a.click();
    if (typeof showToast === "function") showToast(`📷 已保存【${titleName || "快照"}】高清截图`, "ok", 2200);
  } catch (e) {
    if (typeof showToast === "function") showToast("截图失败: " + String(e.message || e), "warn", 2200);
  }
}

function captureCardSnapshotV5826(ev, btn, name) {
  if (ev) ev.stopPropagation();
  const card = btn ? btn.closest(".radar-card, .stock-card, .v50-card, .s-card") : null;
  captureElementSnapshotV5826(card || document.body, name || "个股卡片");
}

function captureFullPageSnapshotV5826() {
  const target = document.getElementById(V49.activePage === "detail" ? "rightDetailCabin" : (V49.activePage === "home" ? "homeScreenV50" : "liveSurgeRadarPageV570")) || document.body;
  captureElementSnapshotV5826(target, V49.activePage === "detail" ? "个股量化详情" : "驾驶舱全屏");
}

// ==================== V58.22 板块主线软加权(零删票/不一刀切) + Top 3 精选傻瓜执行单 ====================
function evalSectorWindV5822(ind, it = null) {
  const sInd = String(ind || "").trim();
  const list = Array.isArray(V49.secPanoListV5817) ? V49.secPanoListV5817 : [];
  if (sInd && list.length) {
    const top8Acc = [...list].sort((a, b) => b.accScore - a.accScore).slice(0, 8);
    const top6In = [...list].filter((x) => x.netWan > 5000).sort((a, b) => b.netWan - a.netWan).slice(0, 6);
    const top6Out = [...list].filter((x) => x.netWan < -10000).sort((a, b) => a.netWan - b.netWan).slice(0, 6);
    const hit = (arr) => arr.find((x) => x.name === sInd || sInd.includes(x.name) || x.name.includes(sInd));
    const tw = hit(top6In) || hit(top8Acc);
    if (tw && tw.netWan >= 0) {
      return {
        wind: "TAILWIND", delta: 12,
        secName: tw.name, netTxt: _fmtYiV5817(tw.netWan, true),
        badgeHtml: `<span class="radar-badge" style="background:rgba(249,115,22,0.22);color:#fed7aa;border:1px solid rgba(251,146,60,0.65);font-weight:900;">🔥顺风主线(${esc(tw.name.slice(0, 5))}${_fmtYiV5817(tw.netWan, true)})</span>`
      };
    }
    const hw = hit(top6Out);
    if (hw) {
      return {
        wind: "HEADWIND", delta: -12,
        secName: hw.name, netTxt: _fmtYiV5817(hw.netWan, true),
        badgeHtml: `<span class="radar-badge" style="background:rgba(100,116,139,0.24);color:#fca5a5;border:1px solid rgba(248,113,113,0.45);">⚠️逆风板块出逃(${_fmtYiV5817(hw.netWan, true)})</span>`
      };
    }
  }
  const dOut = Number((it && it.radarDOuterR) || 0);
  const isStrongSelf = Boolean(it && (it.radarTier === "TRUE" || dOut >= 72));
  if (isStrongSelf) {
    return {
      wind: "INDEPENDENT", delta: 0,
      secName: sInd || "独立", netTxt: "",
      badgeHtml: `<span class="radar-badge" style="background:rgba(56,189,248,0.16);color:#7dd3fc;border:1px solid rgba(56,189,248,0.48);">⚡独立强攻(无板块助攻·轻仓)</span>`
    };
  }
  return { wind: "NEUTRAL", delta: 0, secName: sInd || "", netTxt: "", badgeHtml: "" };
}

function getPreSealAlertV5823(code) {
  try {
    const _tdKey = "v5823_pre_seal_" + new Date().toISOString().slice(0, 10);
    if (!V49._preSealMapV5823) {
      V49._preSealMapV5823 = JSON.parse(localStorage.getItem(_tdKey) || "{}") || {};
    }
    return V49._preSealMapV5823[String(code || "")] || null;
  } catch (_) {
    return null;
  }
}

function getZtCatchListV5823(allItems) {
  const arr = Array.isArray(allItems) ? allItems : [];
  const uniq = new Map();
  arr.forEach((it) => {
    if (!it || !it.code || uniq.has(it.code)) return;
    if (it.chg >= 9.4 || it.radarTier === "SEALED" || it.radarTier === "FAKE") return;
    // V58.23/V58.25 抓涨停纯净铁律：墙前隐藏 / 滞涨与资金背离踢出 / 方案A甜点 / 2帧防钓鱼确认
    if (it.radarWallState === "BLOCKED" || it.radarStallWall || it.radarWallTag === "HEAVY" || it.radarFundDiverge) return;
    if (Number(it.mainNetWan || 0) <= -500) return;
    const ov05 = Number(it.radarOv05 ?? 12);
    const g60 = Number(it.radarG60 ?? 15);
    const tr = Number(it.tr ?? 0);
    if (ov05 > 18.0 || g60 >= 35.0 || tr > 15.0) return;
    const isBroken = it.radarWallState === "BROKEN";
    const isClearOk = it.radarTier === "TRUE" || (it.radarVwapBias != null && it.radarVwapBias >= -1.0 && it.radarVwapBias <= 2.2 && Number(it.chg || 0) >= -2.5 && Number(it.chg || 0) <= 6.8);
    if (!isBroken && !isClearOk) return;
    const sw = evalSectorWindV5822(it.ind, it);
    const sc = Number(it.radarEvScore || 50) + (isBroken ? 16 : 0) + (it.radarTier === "TRUE" ? 14 : 0) + (tr > 0 && tr <= 8.0 ? 8 : 0) + sw.delta;
    uniq.set(it.code, { it, sw, sc });
  });
  return Array.from(uniq.values())
    .sort((a, b) => b.sc - a.sc || Number(b.it.radarDOuterR || 0) - Number(a.it.radarDOuterR || 0))
    .map((x) => x.it);
}

function renderZtCatchTabV5823(allItems) {
  const arr = Array.isArray(allItems) ? allItems : [];
  const ztList = getZtCatchListV5823(arr);
  const sealedHit = [];
  const seenS = new Set();
  arr.forEach((it) => {
    if (!it || !it.code || seenS.has(it.code)) return;
    if (it.chg >= 9.5 || it.radarTier === "SEALED") {
      const rec = getPreSealAlertV5823(it.code);
      if (rec) { seenS.add(it.code); sealedHit.push({ it, rec }); }
    }
  });
  const hdHtml = `<div style="margin-bottom:10px;padding:10px 12px;border-radius:12px;background:linear-gradient(135deg,rgba(16,185,129,0.14),rgba(15,23,42,0.88));border:1px solid rgba(52,211,153,0.45);">
    <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:6px;">
      <span style="font-size:13px;font-weight:900;color:#86efac;">🎯 抓涨停纯净战区 (${ztList.length}只) · 方案A实证封板率73.2%</span>
      <span style="font-size:10.5px;color:#cbd5e1;">硬过滤: 贴套≤18% · 60日&lt;35% · 换手≤15%锁仓 · 🧱墙前隐藏 / 🚀破墙+0.8%秒放行</span>
    </div>
  </div>`;
  const bodyHtml = ztList.length
    ? `<div class="radar-grid">${ztList.map((it) => renderRadarCardHtmlV570(it, "surge")).join("")}</div>`
    : `<div class="radar-empty">当前暂无满足「无顶墙/已破墙 + 贴套≤18% + 换手≤15%锁仓」的纯净冲板标的，盘中每10秒自动扫描…（撞墙票已自动隐藏防接飞刀）</div>`;
  const hitHtml = sealedHit.length
    ? `<div style="margin-top:12px;padding:9px 11px;border-radius:10px;background:rgba(34,197,94,0.10);border:1px solid rgba(34,197,94,0.38);">
        <div style="font-size:11.5px;font-weight:900;color:#86efac;margin-bottom:6px;">✅ 今日曾提前提醒并成功封板复盘 (${sealedHit.length}只)</div>
        <div style="display:flex;flex-wrap:wrap;gap:6px;">${sealedHit.map(({ it, rec }) => `<button type="button" onclick="openStockFromRadarV570('${it.code}')" style="padding:3px 8px;border-radius:8px;font-size:11px;font-weight:800;cursor:pointer;background:rgba(15,23,42,0.72);color:#e2e8f0;border:1px solid rgba(52,211,153,0.45);">${esc(it.name)}(${it.code}) · 提醒@${rec.hm} ${rec.chg >= 0 ? "+" : ""}${Number(rec.chg).toFixed(1)}% → 已封板</button>`).join("")}</div>
      </div>`
    : "";
  return hdHtml + bodyHtml + hitHtml;
}

function renderRadarTop3PickZoneV5822(allItems, meta) {
  const arr = Array.isArray(allItems) ? allItems : [];
  const mood = (meta && meta.marketMood) || "ROTATE";
  const isEbb = mood === "EBB";
  const uniq = new Map();
  arr.forEach((it) => {
    if (!it || !it.code || uniq.has(it.code)) return;
    if (it.chg >= 9.4 || it.radarTier === "SEALED" || it.radarTier === "FAKE") return;
    if (it.radarWallTag === "HEAVY" || it.radarWallState === "BLOCKED" || it.radarStallWall) return;
    const sw = evalSectorWindV5822(it.ind, it);
    const baseSc = Number(it.radarEvScore || 50) + (it.radarTier === "TRUE" ? 18 : 0) + (it.radarPrio === 0 ? 16 : (it.radarPrio === 1 ? 10 : 0));
    const adjSc = Math.max(10, Math.min(99, Math.round(baseSc + sw.delta)));
    uniq.set(it.code, { it, sw, adjSc });
  });
  const top3 = Array.from(uniq.values())
    .sort((a, b) => b.adjSc - a.adjSc || Number(b.it.radarDOuterR || 0) - Number(a.it.radarDOuterR || 0))
    .slice(0, 3);
  if (!top3.length) return "";

  const medals = ["🥇 第1顺位", "🥈 第2顺位", "🥉 第3顺位"];
  const cards = top3.map((row, idx) => {
    const it = row.it, sw = row.sw;
    const px = Number(it.px || 0);
    const vwap = Number(it.vwap || px || 0);
    const vwapBias = (px > 0 && vwap > 0) ? ((px - vwap) / vwap * 100) : 0;
    const limitPx = Number(it.radarLimitPx || (px > 0 ? px * 1.005 : 0));
    const stopPx = px > 0 ? (px * 0.97).toFixed(2) : "--";
    const halfPx = px > 0 ? (px * 1.04).toFixed(2) : "--";
    const posGuide = isEbb
      ? "冰点轻仓≤15%"
      : (sw.wind === "TAILWIND" ? "主线顺风可半仓/1/3仓" : (sw.wind === "HEADWIND" ? "逆风板块极轻仓≤10%" : "独立强攻轻仓≤20%"));
    const buyGuide = vwapBias <= 1.5
      ? `🟢 <b>贴均价起爆</b>：挂卖二 ≤ <b>${limitPx.toFixed(2)}元</b>（${posGuide}）`
      : `🟡 <b>已离均价+${vwapBias.toFixed(1)}%别追高</b>：挂均价 <b>${vwap.toFixed(2)}元</b> 等回踩，不回踩不买`;
    const whyParts = [];
    if (sw.wind === "TAILWIND") whyParts.push(`🔥${sw.secName}顺风(${sw.netTxt})`);
    else if (sw.wind === "HEADWIND") whyParts.push(`⚠️${sw.secName}出逃(${sw.netTxt})`);
    else whyParts.push(`⚡独立强资金`);
    if (it.radarDOuterR != null) whyParts.push(`10s主动买${Number(it.radarDOuterR).toFixed(0)}%`);
    if (it.radarWallTag === "LIGHT" || it.radarWallTag === "EAT") whyParts.push(it.radarWallTag === "LIGHT" ? "盘口轻" : "正吃墙");
    if (it.aboveVwap) whyParts.push("站稳均价");

    const hitBadgeHtml = (typeof getTodayDynHitBadgeHtmlV5839 === "function") ? getTodayDynHitBadgeHtmlV5839(it.code, it) : "";
    const hitChainTop3 = (typeof getTodayDynHitChainHtmlV5834 === "function") ? getTodayDynHitChainHtmlV5834(it.code, it) : "";
    return `<div class="radar-card" style="border-color:${idx === 0 ? "rgba(250,204,21,0.85)" : "rgba(52,211,153,0.55)"};background:linear-gradient(180deg,rgba(19,28,46,0.96),rgba(11,16,28,0.98));" onclick="openStockFromRadarV570('${it.code}')">
      <div class="radar-card-top">
        <div style="display:flex;align-items:center;gap:5px;min-width:0;flex-wrap:wrap;">
          <span style="padding:1px 6px;border-radius:5px;font-size:10px;font-weight:900;background:${idx === 0 ? "rgba(250,204,21,0.24)" : "rgba(56,189,248,0.18)"};color:${idx === 0 ? "#fef08a" : "#7dd3fc"};">${medals[idx]}</span>
          <span class="radar-card-nm">${esc(it.name)}</span>
          <span class="radar-card-code">${it.code}</span>
          ${hitBadgeHtml}
        </div>
        <div style="display:flex;align-items:center;gap:5px;">
          <span style="font-size:10.5px;font-weight:900;color:#fde68a;">${row.adjSc}分</span>
          <span class="radar-card-chg ${it.chg >= 0 ? "up" : "dn"}">${it.chg >= 0 ? "+" : ""}${Number(it.chg || 0).toFixed(2)}%</span>
        </div>
      </div>
      <div class="radar-card-mid">${sw.badgeHtml}${renderZtGenePillHtmlV5819(it.code)}<span class="radar-badge" style="background:rgba(148,163,184,0.14);color:#cbd5e1;border:1px solid rgba(148,163,184,0.3);">${esc(whyParts.join(" · "))}</span></div>
      ${hitChainTop3}
      <div style="margin-top:4px;padding:5px 8px;border-radius:7px;background:${vwapBias <= 1.5 ? "rgba(16,185,129,0.16)" : "rgba(234,179,8,0.14)"};border:1px solid ${vwapBias <= 1.5 ? "rgba(52,211,153,0.55)" : "rgba(250,204,21,0.48)"};color:${vwapBias <= 1.5 ? "#a7f3d0" : "#fef08a"};font-size:10.8px;line-height:1.45;">
        <div>${buyGuide}</div>
        <div style="font-size:10px;color:#cbd5e1;margin-top:2px;">🛡️ 买完纪律：跌破 <b>${stopPx}元(-3%)</b> 止损 ｜ 涨到 <b>${halfPx}元(+4%)</b> 卖半余半保本</div>
      </div>
      <div class="radar-card-acts" style="flex-wrap:wrap;gap:4px;">
        <button type="button" class="radar-act-btn" onclick="openBrokerAppWithCodeV50(event,'${it.code}','ths')" style="color:#fda4af;border-color:rgba(244,63,94,0.45);">📈同花顺</button>
        <button type="button" class="radar-act-btn" onclick="openBrokerAppWithCodeV50(event,'${it.code}','tdx')" style="color:#86efac;border-color:rgba(34,197,94,0.45);">💹通达信</button>
        <button type="button" class="radar-act-btn" onclick="openPaperTradeModalV5831(event,'${it.code}','${esc(it.name)}',${Number(it.px || 0)},'🥇精选Top3')" style="color:#fde68a;border-color:rgba(245,158,11,0.55);">🎮模拟</button>
        <button type="button" class="radar-act-btn" onclick="pinCodeToOpenFundMonitorV586(event,'${it.code}','🥇精选Top3')" style="color:#6ee7b7;border-color:rgba(52,211,153,0.55);font-weight:900;">➕盯资金</button>
        <span style="font-size:10px;color:var(--txt-3);font-weight:700;margin-left:auto;">看筹码详情 ›</span>
      </div>
    </div>`;
  }).join("");

  return `<div style="margin-bottom:10px;padding:10px;border-radius:12px;background:linear-gradient(135deg,rgba(250,204,21,0.10),rgba(16,185,129,0.08));border:1px solid rgba(250,204,21,0.55);">
    <div style="display:flex;align-items:center;justify-content:space-between;gap:6px;flex-wrap:wrap;margin-bottom:8px;">
      <span style="font-size:12.4px;font-weight:900;color:#fef08a;">🎯 此刻最精选 Top ${top3.length}（主线软加权 · 独立强牛照样上榜 · 零删票）</span>
      <span style="font-size:10.2px;color:#cbd5e1;">${isEbb ? "🧊退潮冰点期·严格轻仓" : "贴均价可扫卖二 · 离均价远等回踩 · 其余全部活票见下方"}</span>
    </div>
    <div class="radar-grid">${cards}</div>
  </div>`;
}

function copyRadarPoolForGeminiV570() {
  const curTab = V49.radarTabV570 || "ALL";
  const s = Array.isArray(V49.liveSurgeListV569) ? V49.liveSurgeListV569 : [];
  const p = Array.isArray(V49.livePullbackListV570) ? V49.livePullbackListV570 : [];
  const u = Array.isArray(V49.liveUnsealListV570) ? V49.liveUnsealListV570 : [];
  let arr = [];
  let label = "全部异动";
  if (curTab === "AUCTION_ZT") {
    arr = Array.isArray(V49.aucZtPredictListV5816) ? V49.aucZtPredictListV5816 : [];
    label = "🔥竞价冲板预测";
  } else if (curTab === "SURGE") { arr = s; label = "⚡全市场急涨"; }
  else if (curTab === "PULL") { arr = p; label = "🌊水下拉升"; }
  else if (curTab === "UNSEAL") { arr = u; label = "🪝水下开板"; }
  else {
    const seen = new Set();
    [...s, ...p, ...u].forEach((x) => {
      if (x && x.code && !seen.has(x.code)) { seen.add(x.code); arr.push(x); }
    });
  }
  if (!arr.length) {
    if (typeof showToast === "function") showToast("当前异动池为空，请等待每10秒扫盘", "warn", 2000);
    return;
  }
  const top = arr.slice(0, 15);
  const lines = [
    `请帮我联网批量分析以下 ${top.length} 只 A 股【${label}】实时异动标的（只做消息催化、主线板块、黑天鹅排雷与真伪拉升分级）：`,
    ""
  ];
  top.forEach((it, i) => {
    const qt = (V49.liveQt && V49.liveQt[it.code]) || {};
    const darkW = (qt.calDarkWan != null && Number.isFinite(Number(qt.calDarkWan))) ? Number(qt.calDarkWan) : null;
    const g = (typeof getGeminiIntelForCodeV56 === "function") ? getGeminiIntelForCodeV56(it.code) : null;
    const flowTxt = `明盘${_fmtWanSignedV570(it.mainNetWan)}${darkW !== null ? `/暗盘${_fmtWanSignedV570(darkW)}` : ""}`;
    const gTxt = g ? ` ｜ AI初评:${g.badge}(${g.summary})` : "";
    lines.push(`${i + 1}. ${it.name}(${it.code}·${it.ind || "主板"}) 现价${Number(it.px || 0).toFixed(2)} ${it.chg >= 0 ? "+" : ""}${Number(it.chg || 0).toFixed(2)}% 涨速${it.speed > 0 ? "+" : ""}${Number(it.speed || 0).toFixed(2)}% 距低+${Number(it.reboundPct || 0).toFixed(2)}% ${flowTxt}${gTxt}`);
  });
  lines.push("", "请按【🔥真逻辑急拉前3 / 🟡跟风冲高防回落 / 🔴有公告雷或出货诱多】极简输出。");
  if (typeof _copyPromptCleanV56 === "function") {
    _copyPromptCleanV56(lines.join("\n"), `${label} ${top.length}只异动股Gemini分析词`);
  } else if (typeof copyText === "function") {
    copyText(lines.join("\n"), `${label} 异动池`);
  }
}

function renderRadarCardHtmlV570(it, kind) {
  const chgCls = it.chg >= 0 ? "up" : "dn";
  const chgStr = `${it.chg >= 0 ? "+" : ""}${Number(it.chg || 0).toFixed(2)}%`;
  const amtStr = it.amtWan >= 10000 ? `${(it.amtWan / 10000).toFixed(2)}亿` : `${Math.round(it.amtWan || 0)}万`;
  const mingVal = Number(it.mainNetWan || 0);
  const mingStr = _fmtWanSignedV570(mingVal);
  const mingCls = mingVal >= 0 ? "up" : "dn";
  const qt = (V49.liveQt && V49.liveQt[it.code]) || null;
  const hasDark = Boolean(qt && qt.calDarkWan != null && Number.isFinite(Number(qt.calDarkWan)));
  const darkVal = hasDark ? Number(qt.calDarkWan) : 0;
  const darkHtml = hasDark
    ? `<span>暗盘 <b class="${darkVal >= 0 ? "up" : "dn"}">${_fmtWanSignedV570(darkVal)}</b></span>`
    : "";
  const badges = [];
  const isSealedCard = it.chg >= 9.5 || it.radarTier === "SEALED";
  if (isSealedCard) {
    badges.push(`<span class="radar-badge sealed">已封板</span>`);
  }
  const trackMapV573 = {
    DT_REV: `<span class="radar-badge" style="background:rgba(244,63,94,0.2);color:#fda4af;border:1px solid rgba(251,113,133,0.45);">🛟跌停反核</span>`,
    DEEP_V: `<span class="radar-badge" style="background:rgba(14,165,233,0.2);color:#7dd3fc;border:1px solid rgba(56,189,248,0.45);">🌊深水V反</span>`,
    SHALLOW_W: `<span class="radar-badge" style="background:rgba(45,212,191,0.18);color:#5eead4;border:1px solid rgba(45,212,191,0.4);">💧浅水转强</span>`,
    WATER_UP: `<span class="radar-badge" style="background:rgba(249,115,22,0.18);color:#fdba74;border:1px solid rgba(251,146,60,0.4);">⚡水上起爆</span>`,
  };
  if (it.radarTrack && trackMapV573[it.radarTrack]) badges.push(trackMapV573[it.radarTrack]);
  const spdVal = Number(it.speed || 0);
  if (!isSealedCard && spdVal > 0.2) {
    badges.push(`<span class="radar-badge surge">⚡涨速 +${spdVal.toFixed(2)}%</span>`);
  } else if (!isSealedCard && spdVal <= -0.3) {
    badges.push(`<span class="radar-badge" style="background:rgba(239,68,68,0.2);color:#fca5a5;border:1px solid rgba(248,113,113,0.5);">📉回落 ${spdVal.toFixed(2)}%</span>`);
  }
  if (kind === "pull" || (it.radarTrack === "DEEP_V" && it.reboundPct > 0)) {
    badges.push(`<span class="radar-badge pull">距低 +${Number(it.reboundPct || 0).toFixed(1)}%</span>`);
  }
  if (kind === "unseal" || it.radarTrack === "DT_REV") {
    badges.push(`<span class="radar-badge unseal">距跌停 +${Number(it.offLimitPct || 0).toFixed(1)}%</span>`);
  }
  if (it.aboveVwap) {
    badges.push(`<span class="radar-badge vwap">站上均价</span>`);
  }
  const fMapV572 = {
    MAIN: `<span class="radar-badge" style="background:rgba(239,68,68,0.22);color:#fca5a5;border:1px solid rgba(248,113,113,0.5);">🔥合力主线</span>`,
    ROTATE: `<span class="radar-badge" style="background:rgba(56,189,248,0.18);color:#7dd3fc;border:1px solid rgba(56,189,248,0.45);">🔄轮动启动</span>`,
    LONE: `<span class="radar-badge" style="background:rgba(148,163,184,0.18);color:#cbd5e1;border:1px solid rgba(148,163,184,0.4);">🧊冷门孤狼</span>`,
  };
  if (it.radarFlowTag && fMapV572[it.radarFlowTag]) badges.push(fMapV572[it.radarFlowTag]);
  if (it.radarLeaderTag === "LEAD") badges.push(`<span class="radar-badge" style="background:rgba(250,204,21,0.2);color:#fde047;border:1px solid rgba(250,204,21,0.5);">👑领涨</span>`);
  else if (it.radarLeaderTag === "FOLLOW") badges.push(`<span class="radar-badge" style="background:rgba(100,116,139,0.2);color:#94a3b8;border:1px solid rgba(100,116,139,0.35);">🔗后排</span>`);
  if (it.radarVolTag === "BIG") badges.push(`<span class="radar-badge" style="background:rgba(16,185,129,0.18);color:#6ee7b7;border:1px solid rgba(52,211,153,0.45);">⚡放量${Number(it.vr || 0).toFixed(1)}</span>`);
  else if (it.radarVolTag === "LIGHT_LOCK") badges.push(`<span class="radar-badge" style="background:rgba(56,189,248,0.16);color:#7dd3fc;border:1px solid rgba(56,189,248,0.45);">🔒锁筹轻推</span>`);
  else if (it.radarVolTag === "LOW") badges.push(`<span class="radar-badge" style="background:rgba(245,158,11,0.14);color:#fde68a;border:1px solid rgba(251,191,36,0.35);">⚠️缩量${Number(it.vr || 0).toFixed(1)}</span>`);
  else if (it.radarVolTag === "LOCK") badges.push(`<span class="radar-badge" style="background:rgba(148,163,184,0.18);color:#e2e8f0;border:1px solid rgba(148,163,184,0.4);">🔒锁筹封板</span>`);
  if (it.radarResonance === "HOLD") badges.push(`<span class="radar-badge" style="background:rgba(234,179,8,0.25);color:#fef08a;border:1px solid rgba(250,204,21,0.7);">💼持仓</span>`);
  else if (it.radarResonance === "POOL") badges.push(`<span class="radar-badge" style="background:rgba(168,85,247,0.25);color:#e9d5ff;border:1px solid rgba(192,132,252,0.65);">⭐池内共振</span>`);
  else if (it.radarResonance === "STAR") badges.push(`<span class="radar-badge" style="background:rgba(59,130,246,0.22);color:#bfdbfe;border:1px solid rgba(96,165,250,0.55);">★自选</span>`);
  const _prioBadgeMapV579 = {
    0: `<span class="radar-badge" style="background:linear-gradient(90deg,rgba(250,204,21,0.34),rgba(34,197,94,0.28));color:#fef08a;border:1px solid rgba(250,204,21,0.9);font-weight:900;">🎯P0王炸共振</span>`,
    1: `<span class="radar-badge" style="background:rgba(16,185,129,0.28);color:#86efac;border:1px solid rgba(52,211,153,0.85);font-weight:900;">🚀P1马前炮·点火</span>`,
    2: `<span class="radar-badge" style="background:rgba(249,115,22,0.28);color:#fed7aa;border:1px solid rgba(251,146,60,0.8);font-weight:900;">⚡P2主升加速</span>`,
  };
  if (it.radarPrio != null && _prioBadgeMapV579[it.radarPrio]) badges.unshift(_prioBadgeMapV579[it.radarPrio]);
  if (it.radarMonsterWatch) badges.unshift(`<span class="radar-badge" style="background:rgba(168,85,247,0.28);color:#e9d5ff;border:1px solid rgba(192,132,252,0.85);font-weight:900;">🟣P3妖王撬板哨</span>`);
  if (it.radarDOuterR != null) badges.push(`<span class="radar-badge" style="background:rgba(56,189,248,0.14);color:#7dd3fc;border:1px solid rgba(56,189,248,0.4);">10s主动买${Number(it.radarDOuterR).toFixed(0)}%</span>`);
  const _wTimeStr = (it.radarWallEatSec != null && Number.isFinite(Number(it.radarWallEatSec)))
    ? `·${Number(it.radarWallEatSec) >= 120 ? Math.round(Number(it.radarWallEatSec) / 60) + "分" : Math.round(Number(it.radarWallEatSec)) + "s"}`
    : "";
  if (it.radarWallTag === "HEAVY") badges.push(`<span class="radar-badge" style="background:rgba(239,68,68,0.22);color:#fca5a5;border:1px solid rgba(248,113,113,0.55);">🧱卖墙难破 ${Number(it.radarAskBidR || 0).toFixed(1)}x${_wTimeStr}</span>`);
  else if (it.radarWallTag === "EAT") badges.push(`<span class="radar-badge" style="background:rgba(249,115,22,0.22);color:#fed7aa;border:1px solid rgba(251,146,60,0.6);">⚡吃墙破局 ${Number(it.radarAskBidR || 0).toFixed(1)}x${_wTimeStr}</span>`);
  else if (it.radarWallTag === "MID") badges.push(`<span class="radar-badge" style="background:rgba(245,158,11,0.16);color:#fde68a;border:1px solid rgba(251,191,36,0.45);">⚠️卖压偏厚 ${Number(it.radarAskBidR || 0).toFixed(1)}x${_wTimeStr}</span>`);
  else if (it.radarWallTag === "LIGHT") badges.push(`<span class="radar-badge" style="background:rgba(16,185,129,0.16);color:#6ee7b7;border:1px solid rgba(52,211,153,0.45);">🟢盘口轻 ${Number(it.radarAskBidR || 0).toFixed(1)}x${_wTimeStr}</span>`);
  // V58.23/V58.25 筹码上下体检 + 动态防撞墙 + 2帧防钓鱼确认 + 良性洗盘分离 + 锁仓防炸板 + 曾提前提醒持久留痕
  if (!isSealedCard && it.radarConfirmPending) {
    badges.unshift(`<span class="radar-badge" style="background:rgba(250,204,21,0.22);color:#fef08a;border:1px solid rgba(250,204,21,0.7);font-weight:900;">👀点火确认中(${Number(it.radarConfirmCnt || 1)}/${Number(it.radarConfirmNeed || 2)}·防钓鱼)</span>`);
  } else if (!isSealedCard && it.radarTier === "TRUE" && Number(it.radarConfirmCnt || 0) >= 2) {
    badges.unshift(`<span class="radar-badge" style="background:rgba(16,185,129,0.28);color:#86efac;border:1px solid rgba(52,211,153,0.9);font-weight:900;">✅${it.radarConfirmCnt}帧续力确认</span>`);
  }
  if (!isSealedCard && it.radarBenignWash) {
    badges.push(`<span class="radar-badge" style="background:rgba(56,189,248,0.18);color:#7dd3fc;border:1px solid rgba(56,189,248,0.55);font-weight:800;">🔄强势洗盘·均线有撑</span>`);
  }
  const _ePlan5837 = String(it.radarEntryPlan || "WATCH");
  const _isGreenPlanCard5839 = (_ePlan5837 === "BURST_IGNITE" || _ePlan5837 === "LOW_IGNITE" || _ePlan5837 === "DIP_READY" || _ePlan5837 === "CONT_PUSH" || _ePlan5837 === "BREAKOUT_RIGHT");
  if (!isSealedCard && it.radarBurstNewPad) {
    badges.unshift(`<span class="radar-badge" style="background:rgba(249,115,22,0.26);color:#fed7aa;border:1px solid rgba(251,146,60,0.85);font-weight:900;">🔥爆量建新底(量比${Number(it.vr || 0).toFixed(1)})</span>`);
  }
  if (!isSealedCard && _isGreenPlanCard5839 && Number(it.radarDynHitCnt || 0) >= 2) {
    badges.unshift(`<span class="radar-badge" style="background:rgba(16,185,129,0.32);color:#a7f3d0;border:1px solid rgba(52,211,153,0.95);font-weight:900;">🟢双层共振·${it.radarDynHitCnt}次确认</span>`);
  }
  if (!isSealedCard && it.radarMicroLoss) {
    badges.push(`<span class="radar-badge" style="background:rgba(245,158,11,0.18);color:#fde68a;border:1px solid rgba(251,191,36,0.55);font-weight:800;">⚠️极微亏${it.radarPeTtm != null ? `(PE${Number(it.radarPeTtm).toFixed(0)})` : ""}</span>`);
  }
  if (!isSealedCard && it.radarSeedFundFirst) {
    badges.unshift(`<span class="radar-badge" style="background:rgba(14,165,233,0.22);color:#7dd3fc;border:1px solid rgba(56,189,248,0.68);font-weight:900;">💧资金在价先</span>`);
  }
  if (!isSealedCard && it.radarWallState === "BROKEN") {
    badges.unshift(`<span class="radar-badge" style="background:rgba(16,185,129,0.26);color:#86efac;border:1px solid rgba(52,211,153,0.85);font-weight:900;">🚀强资金真破墙·压变撑</span>`);
  } else if (!isSealedCard && it.radarWallState === "BLOCKED") {
    const _blkLbl = Number(it.radarLiveDistRes1 || 0) <= 0 ? `🧱初破未稳·待+0.8%` : `🧱顶铁墙禁追(距压+${Number(it.radarLiveDistRes1 || 0).toFixed(1)}%)`;
    badges.unshift(`<span class="radar-badge" style="background:rgba(239,68,68,0.24);color:#fca5a5;border:1px solid rgba(248,113,113,0.75);font-weight:900;">${_blkLbl}</span>`);
  } else if (!isSealedCard && it.radarWallState === "PAPER_NEAR") {
    badges.push(`<span class="radar-badge" style="background:rgba(56,189,248,0.18);color:#7dd3fc;border:1px solid rgba(56,189,248,0.5);font-weight:800;">⚡薄压逼近(轻筹易破)</span>`);
  }
  if (!isSealedCard && it.radarBoxBroken) {
    badges.unshift(`<span class="radar-badge" style="background:rgba(16,185,129,0.24);color:#6ee7b7;border:1px solid rgba(52,211,153,0.8);font-weight:900;">⚡放量破横盘箱体</span>`);
  } else if (!isSealedCard && it.radarDormant) {
    badges.push(`<span class="radar-badge" style="background:rgba(148,163,184,0.20);color:#cbd5e1;border:1px solid rgba(148,163,184,0.5);">🧊横盘休眠·托而不攻</span>`);
  }
  const _sup08V = Number(it.radarSup08 ?? -1);
  if (_sup08V >= 25.0) badges.push(`<span class="radar-badge" style="background:rgba(16,185,129,0.16);color:#6ee7b7;border:1px solid rgba(52,211,153,0.45);">🛡️厚底垫${_sup08V.toFixed(0)}%</span>`);
  else if (_sup08V >= 0 && _sup08V < 10.0 && !it.radarBurstNewPad) badges.push(`<span class="radar-badge" style="background:rgba(239,68,68,0.16);color:#fca5a5;border:1px solid rgba(248,113,113,0.45);">⚠️薄底垫${_sup08V.toFixed(0)}%</span>`);
  const _ov05V = Number(it.radarOv05 ?? -1);
  if (_ov05V >= 0 && _ov05V <= 8.0) badges.push(`<span class="radar-badge" style="background:rgba(16,185,129,0.14);color:#6ee7b7;border:1px solid rgba(52,211,153,0.4);">🪶轻筹${_ov05V.toFixed(0)}%</span>`);
  if (it.radarChipRatio != null && Number(it.radarChipRatio) >= 2.0) badges.push(`<span class="radar-badge" style="background:rgba(56,189,248,0.14);color:#7dd3fc;border:1px solid rgba(56,189,248,0.4);">⚖️多空比${Number(it.radarChipRatio).toFixed(1)}</span>`);
  const _trV = Number(it.tr || 0);
  if (!isSealedCard && _trV > 0 && _trV <= 8.0) badges.push(`<span class="radar-badge" style="background:rgba(56,189,248,0.16);color:#7dd3fc;border:1px solid rgba(56,189,248,0.45);">🔒锁仓轻拉${_trV.toFixed(1)}%</span>`);
  else if (!isSealedCard && _trV > (it.radarBurstNewPad ? 25.0 : 18.0)) badges.push(`<span class="radar-badge" style="background:rgba(239,68,68,0.18);color:#fca5a5;border:1px solid rgba(248,113,113,0.5);">⚠️爆量易炸${_trV.toFixed(1)}%</span>`);
  const _preSealRec = getPreSealAlertV5823(it.code);
  if (_preSealRec) {
    badges.unshift(`<span class="radar-badge" style="background:rgba(34,197,94,0.26);color:#86efac;border:1px solid rgba(52,211,153,0.85);font-weight:900;">✅曾提前提醒(${_preSealRec.hm} ${_preSealRec.chg >= 0 ? "+" : ""}${Number(_preSealRec.chg).toFixed(1)}%)</span>`);
  }
  const _liveDr = Number(it.radarLiveDistRes1 ?? it.radarDRes ?? 0);
  const _drTxt = _liveDr <= 0 ? "已过首压" : `实时距压+${_liveDr.toFixed(1)}%`;
  const posMetaTxt = `60日${Number(it.radarG60 || 0) >= 0 ? "+" : ""}${Number(it.radarG60 || 0).toFixed(0)}% · ${_drTxt}`;
  const evScoreVal = Number(it.radarEvScore || 0);
  const rTier = it.radarTier || "WATCH";
  let verdictHtml = "";
  const _dipPx5837 = Number(it.radarDipTargetPx || 0);
  if (rTier === "SEALED") {
    verdictHtml = `<div style="margin-top:4px;padding:3px 7px;border-radius:6px;background:rgba(148,163,184,0.12);border:1px solid rgba(148,163,184,0.35);font-size:10.2px;color:#cbd5e1;font-weight:700;">🔒已封板(仅作板块情绪锚) · 不可追买</div>`;
  } else if (rTier === "FAKE") {
    const fTxt = (Array.isArray(it.radarFakeReasons) && it.radarFakeReasons.length) ? it.radarFakeReasons.slice(0, 2).join(" · ") : "高危诱多/脉冲";
    verdictHtml = `<div style="margin-top:4px;padding:3px 7px;border-radius:6px;background:rgba(239,68,68,0.14);border:1px solid rgba(248,113,113,0.45);font-size:10.3px;color:#fca5a5;font-weight:800;">🔴骗炮隔离：${esc(fTxt)}</div>`;
  } else if (_ePlan5837 === "BURST_IGNITE") {
    verdictHtml = `<div style="margin-top:4px;padding:4px 7px;border-radius:6px;background:rgba(16,185,129,0.24);border:1px solid rgba(251,146,60,0.9);font-size:10.6px;color:#fef08a;font-weight:900;">🔥爆量反核/建新底启动·${evScoreVal}分｜卖二扫货≤<b>${Number(it.radarLimitPx || it.px).toFixed(2)}</b>(破均线-2.5%损)</div>`;
  } else if (_ePlan5837 === "DIP_READY") {
    verdictHtml = `<div style="margin-top:4px;padding:4px 7px;border-radius:6px;background:rgba(16,185,129,0.24);border:1px solid rgba(52,211,153,0.9);font-size:10.6px;color:#86efac;font-weight:900;">🧲回踩均线企稳·低吸买点已到！｜参考≤<b>${Number(it.radarLimitPx || it.px).toFixed(2)}</b>(破均线-1.5%损)</div>`;
  } else if (_ePlan5837 === "LOW_IGNITE") {
    const sTxt = it.radarIsSTier ? "🔥09:25早盘抢板" : (Number(it.chg || 0) < 0 ? "🌊水下起爆脚下" : "🎯起爆脚下·建底仓30~40%");
    verdictHtml = `<div style="margin-top:4px;padding:4px 7px;border-radius:6px;background:rgba(16,185,129,0.18);border:1px solid ${it.radarIsSTier ? "rgba(250,204,21,0.85)" : "rgba(52,211,153,0.65)"};font-size:10.5px;color:${it.radarIsSTier ? "#fef08a" : "#6ee7b7"};font-weight:800;">${sTxt}·${evScoreVal}分｜卖二扫货≤<b>${Number(it.radarLimitPx || it.px).toFixed(2)}</b>(+4%卖半/-2.5%损)</div>`;
  } else if (_ePlan5837 === "CONT_PUSH") {
    const _cTag = Number(it.radarDynHitCnt || 0) >= 2 ? `${it.radarDynHitCnt}次确认` : "放量突破";
    verdictHtml = `<div style="margin-top:4px;padding:4px 7px;border-radius:6px;background:rgba(16,185,129,0.22);border:1px solid rgba(52,211,153,0.88);font-size:10.5px;color:#86efac;font-weight:900;">🚀高位持续强推(${_cTag}·均线紧跟)·${evScoreVal}分｜顺势轻仓≤<b>${Number(it.radarLimitPx || it.px).toFixed(2)}</b></div>`;
  } else if (_ePlan5837 === "BREAKOUT_RIGHT") {
    verdictHtml = `<div style="margin-top:4px;padding:4px 7px;border-radius:6px;background:rgba(16,185,129,0.20);border:1px solid rgba(52,211,153,0.75);font-size:10.5px;color:#6ee7b7;font-weight:800;">🚀真破墙右侧·轻仓跟进｜参考≤<b>${Number(it.radarLimitPx || it.px).toFixed(2)}</b>(回破压线即走)</div>`;
  } else if (_ePlan5837 === "WAIT_DIP") {
    verdictHtml = `<div style="margin-top:4px;padding:4px 7px;border-radius:6px;background:rgba(245,158,11,0.16);border:1px solid rgba(251,191,36,0.62);font-size:10.4px;color:#fde68a;font-weight:800;">🧲离均线偏远/待二次确认｜勿追单次脉冲，等回踩均线 <b>${_dipPx5837 > 0 ? _dipPx5837.toFixed(2) : "--"}</b> 元</div>`;
  } else if (_ePlan5837 === "OVERHIGH_SKIP") {
    verdictHtml = `<div style="margin-top:4px;padding:3px 7px;border-radius:6px;background:rgba(239,68,68,0.14);border:1px solid rgba(248,113,113,0.48);font-size:10.3px;color:#fca5a5;font-weight:800;">🚫临近涨停空间不足 / 远离均线悬空·空仓禁追</div>`;
  } else if (rTier === "TRUE") {
    const sTxt = it.radarIsSTier ? "🔥09:25早盘抢板" : (Number(it.chg || 0) < 0 ? "🌊水下抢跑" : "🟢真起爆");
    verdictHtml = `<div style="margin-top:4px;padding:4px 7px;border-radius:6px;background:rgba(16,185,129,0.18);border:1px solid rgba(52,211,153,0.58);font-size:10.5px;color:#6ee7b7;font-weight:800;">${sTxt}·${evScoreVal}分｜卖二扫货≤<b>${Number(it.radarLimitPx || it.px).toFixed(2)}</b>(+4%卖半/-3%损/2日)</div>`;
  } else if (Array.isArray(it.radarMissing) && it.radarMissing.length) {
    verdictHtml = `<div style="margin-top:4px;padding:3px 7px;border-radius:6px;background:rgba(245,158,11,0.10);border:1px solid rgba(251,191,36,0.35);font-size:10.2px;color:#fde68a;">🟡验真差：${esc(it.radarMissing.slice(0, 3).join(" / "))}</div>`;
  }
  if (!isSealedCard && rTier !== "FAKE" && Array.isArray(it.radarSoftNotes) && it.radarSoftNotes.length) {
    verdictHtml += `<div style="margin-top:3px;padding:2.5px 7px;border-radius:6px;background:rgba(56,189,248,0.10);border:1px solid rgba(56,189,248,0.32);font-size:10px;color:#7dd3fc;">💡节奏提示：${esc(it.radarSoftNotes.slice(0, 2).join(" · "))}</div>`;
  }
  const hitChainHtml = (typeof getTodayDynHitChainHtmlV5834 === "function") ? getTodayDynHitChainHtmlV5834(it.code, it) : "";
  const cardDimStyle = (rTier === "FAKE" || rTier === "SEALED") ? ' style="opacity:0.68;border-style:dashed;"' : "";
  const aiStrip = (typeof buildGeminiIntelCardStripV56 === "function") ? buildGeminiIntelCardStripV56(it.code) : "";
  const indStr = it.ind ? esc(it.ind.slice(0, 6)) : "主板";
  const hitBadgeSimple = (typeof getTodayDynHitBadgeHtmlV5839 === "function") ? getTodayDynHitBadgeHtmlV5839(it.code, it) : "";
  const compactBadges = badges.slice(0, 4);
  return `<div class="radar-card kind-${kind}"${cardDimStyle} onclick="openStockFromRadarV570('${it.code}')" title="点击进入 ${esc(it.name)}(${it.code}) 300日筹码与详情">
    <div class="radar-card-top">
      <div style="min-width:0;display:flex;align-items:center;gap:4px;flex-wrap:wrap;">
        <span class="radar-card-nm">${esc(it.name)}</span>
        <span class="radar-card-code">${it.code}</span>
        ${hitBadgeSimple}
      </div>
      <div style="display:flex;align-items:center;gap:5px;">
        ${isSealedCard
          ? `<span style="font-size:10px;font-weight:900;padding:1px 6px;border-radius:99px;background:rgba(148,163,184,0.2);color:#e2e8f0;">🔒已封板</span>`
          : `<span style="font-size:10px;font-weight:900;padding:1px 6px;border-radius:99px;background:rgba(255,255,255,0.08);color:${evScoreVal >= 80 ? "#86efac" : (evScoreVal >= 55 ? "#fde047" : "#fca5a5")};">${evScoreVal}分</span>`}
        <span class="radar-card-chg ${chgCls}">${chgStr}</span>
      </div>
    </div>
    <div class="radar-card-mid">${compactBadges.join("")}${(evalSectorWindV5822(it.ind, it).badgeHtml || "")}</div>
    <div class="radar-card-bot">
      <span>${indStr} · 额 ${amtStr} · ${posMetaTxt}</span>
      <span style="display:inline-flex;gap:6px;align-items:center;"><span>明盘 <b class="${mingCls}">${mingStr}</b></span>${darkHtml}</span>
    </div>
    ${hitChainHtml}
    ${verdictHtml}
    ${aiStrip}
    <div class="radar-card-acts" style="flex-wrap:wrap;gap:4px;">
      <button type="button" class="radar-act-btn" onclick="openBrokerAppWithCodeV50(event,'${it.code}','ths')" style="color:#fda4af;border-color:rgba(244,63,94,0.45);" title="复制代码并直达同花顺">📈同花顺</button>
      <button type="button" class="radar-act-btn" onclick="openBrokerAppWithCodeV50(event,'${it.code}','tdx')" style="color:#86efac;border-color:rgba(34,197,94,0.45);" title="复制代码并直达通达信">💹通达信</button>
      <button type="button" class="radar-act-btn" onclick="openPaperTradeModalV5831(event,'${it.code}','${esc(it.name)}',${Number(it.px || 0)},'⚡动态雷达')" style="color:#fde68a;border-color:rgba(245,158,11,0.58);background:rgba(245,158,11,0.16);font-weight:900;">🎮模拟</button>
      <button type="button" class="radar-act-btn" onclick="pinCodeToOpenFundMonitorV586(event,'${it.code}','⚡雷达')" style="color:#6ee7b7;border-color:rgba(52,211,153,0.55);font-weight:900;">➕盯资金</button>
      <span style="font-size:10px;color:var(--txt-3);font-weight:700;margin-left:auto;">进详情 ›</span>
    </div>
  </div>`;
}

function renderLiveSurgeRadarPageV570(preserveScroll = false) {
  const _scModalOpen = document.getElementById("sectorConstituentsModalV5817");
  // V58.21 手机端防吞点击/防卡死：弹窗打开期间暂停后台重绘 DOM，避免手指点成分股时节点被刷新掉！
  if (preserveScroll && _scModalOpen && _scModalOpen.style.display === "flex") return;
  const savedScrollY = preserveScroll ? (window.scrollY || 0) : null;
  const _oldSw = document.querySelector("#radarContentV570 .v5817-scroll-wrap");
  const _savedHScroll = (preserveScroll && _oldSw) ? _oldSw.scrollLeft : 0;
  const tabsEl = document.getElementById("radarTabsV570");
  const contentEl = document.getElementById("radarContentV570");
  const statusEl = document.getElementById("radarStatusBadgeV570");
  if (!tabsEl || !contentEl) return;
  const s = Array.isArray(V49.liveSurgeListV569) ? V49.liveSurgeListV569 : [];
  const p = Array.isArray(V49.livePullbackListV570) ? V49.livePullbackListV570 : [];
  const u = Array.isArray(V49.liveUnsealListV570) ? V49.liveUnsealListV570 : [];
  const cnt = getLiveRadarCountsV570();
  const hms = V49.liveSurgeHmsV569 || "";
  if (statusEl) statusEl.textContent = V49.radarNetWarnV574 ? `⚠️网络波动·保持上帧 ${hms}` : (hms ? `自动每10秒扫盘 · ${hms}` : "自动每10秒实时扫盘中");
  const curTab = V49.radarTabV570 || "ALL";
  const vipCabinEl = document.getElementById("openFundMonitorCabinV586");
  const vipCnt = (V49.openFundMonitorItemsV586 && Array.isArray(V49.openFundMonitorItemsV586))
    ? V49.openFundMonitorItemsV586.length
    : (vipCabinEl ? vipCabinEl.querySelectorAll(".ofm-card, .radar-card").length : 0);
  const aucZtList = Array.isArray(V49.aucZtPredictListV5816) ? V49.aucZtPredictListV5816 : [];
  const ztCatchCnt5823 = getZtCatchListV5823([...s, ...p, ...u]).length;
  const tabDefs = [
    ["ALL", "全部异动", cnt.total],
    ["AUCTION_ZT", "🔥竞价冲板预测", aucZtList.length || "·"],
    ["ZT_CATCH", "🎯抓涨停", ztCatchCnt5823],
    ["SURGE", "⚡全市场急涨", cnt.surge],
    ["PULL", "🌊水下拉升", cnt.pull],
    ["UNSEAL", "🪝水下开板", cnt.unseal],
    ["VIP", "🎯3秒VIP监控", vipCnt || "·"],
  ];
  tabsEl.innerHTML = tabDefs.map(([k, lbl, n]) =>
    `<button type="button" class="radar-tab ${curTab === k ? "active" : ""}" onclick="switchRadarTabV570('${k}')">${lbl}<span class="rt-cnt">${n}</span></button>`
  ).join("");
  if (vipCabinEl) {
    vipCabinEl.style.display = (curTab === "VIP") ? "block" : "none";
  }
  contentEl.style.display = (curTab === "VIP") ? "none" : "flex";
  if (curTab === "VIP") {
    if (savedScrollY !== null && savedScrollY > 0) window.scrollTo({ top: savedScrollY, behavior: "instant" });
    return;
  }
  if (curTab === "AUCTION_ZT") {
    contentEl.innerHTML = renderAuctionZtPredictTabV5816();
    if (savedScrollY !== null && savedScrollY > 0) window.scrollTo({ top: savedScrollY, behavior: "instant" });
    return;
  }
  if (curTab === "ZT_CATCH") {
    const secPanoHtml5823 = (typeof renderSectorPanoramaHtmlV5817 === "function") ? renderSectorPanoramaHtmlV5817() : "";
    contentEl.innerHTML = renderZtCatchTabV5823([...s, ...p, ...u]) + secPanoHtml5823;
    if (savedScrollY !== null && savedScrollY > 0) window.scrollTo({ top: savedScrollY, behavior: "instant" });
    return;
  }
  const curTier = V49.radarTierFilterV571 || "ALL";
  const curFlow = V49.radarFlowFilterV572 || "ALL";
  const curSec = V49.radarSecFilterV572 || "";
  const muted = Boolean(V49.radarStrongAlertMutedV572);
  const meta = V49.radarMetaV572 || { marketMood: "ROTATE", mbUpR: 50, mbDtCnt: 0, hotSectors: [] };
  const moodMap = {
    HOT: { txt: "🔥主升合力", bd: "rgba(239,68,68,0.55)", bg: "rgba(239,68,68,0.16)", fg: "#fca5a5" },
    ROTATE: { txt: "🔄电风扇轮动", bd: "rgba(56,189,248,0.5)", bg: "rgba(56,189,248,0.14)", fg: "#7dd3fc" },
    EBB: { txt: "🧊退潮冰点", bd: "rgba(245,158,11,0.5)", bg: "rgba(245,158,11,0.16)", fg: "#fde047" },
  };
  const mm = moodMap[meta.marketMood] || moodMap.ROTATE;
  const hotSecHtml = (meta.hotSectors || []).map((hs) => {
    const act = curSec === hs.ind;
    return `<button type="button" onclick="toggleRadarSecFilterV572('${esc(hs.ind)}')" style="padding:2px 7px;border-radius:999px;font-size:10.3px;font-weight:800;cursor:pointer;border:1px solid ${act ? "#f97316" : "rgba(148,163,184,0.3)"};background:${act ? "rgba(249,115,22,0.22)" : "rgba(15,23,42,0.45)"};color:${act ? "#fed7aa" : "var(--txt-2)"};">${esc(hs.ind.slice(0, 6))} 涨停${hs.secZt}/急${hs.surgeCnt}</button>`;
  }).join("");
  const flowBtns = [
    ["MAIN", "🔥合力"],
    ["ROTATE", "🔄轮动"],
    ["LONE", "🧊孤狼"],
  ].map(([k, lbl]) => {
    const act = curFlow === k;
    return `<button type="button" onclick="toggleRadarFlowFilterV572('${k}')" style="padding:2px 7px;border-radius:999px;font-size:10.3px;font-weight:800;cursor:pointer;border:1px solid ${act ? "#38bdf8" : "rgba(148,163,184,0.28)"};background:${act ? "rgba(56,189,248,0.2)" : "rgba(15,23,42,0.4)"};color:${act ? "#e0f2fe" : "var(--txt-2)"};">${lbl}</button>`;
  }).join("");
  const moodBarHtml = `<div style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:6px;padding:7px 10px;margin-bottom:8px;border-radius:10px;background:rgba(15,23,42,0.55);border:1px solid rgba(148,163,184,0.2);">
    <div style="display:flex;flex-wrap:wrap;align-items:center;gap:5px;">
      <span style="padding:2px 8px;border-radius:999px;font-size:10.8px;font-weight:900;border:1px solid ${mm.bd};background:${mm.bg};color:${mm.fg};">${mm.txt} · 广度${Number(meta.mbUpR || 0).toFixed(0)}%/跌停${Number(meta.mbDtCnt || 0)}</span>
      ${flowBtns}
      ${hotSecHtml}
      ${(curFlow !== "ALL" || curSec) ? `<button type="button" onclick="clearRadarExtraFiltersV572()" style="padding:2px 7px;border-radius:999px;font-size:10px;font-weight:800;cursor:pointer;border:1px solid rgba(148,163,184,0.35);background:transparent;color:var(--txt-3);">清除筛选</button>` : ""}
    </div>
    <button type="button" onclick="toggleRadarStrongAlertMuteV572()" style="padding:2px 8px;border-radius:999px;font-size:10.3px;font-weight:800;cursor:pointer;border:1px solid ${muted ? "rgba(148,163,184,0.35)" : "rgba(34,197,94,0.6)"};background:${muted ? "rgba(30,41,59,0.5)" : "rgba(34,197,94,0.18)"};color:${muted ? "var(--txt-3)" : "#86efac"};">${muted ? "🔕强提醒已静音" : "🔔真起爆强提醒:开"}</button>
  </div>`;
  const trueList = Array.isArray(V49.radarTrueAlertListV572) ? V49.radarTrueAlertListV572 : [];
  const trueBannerHtml = trueList.length ? `<div style="margin-bottom:8px;padding:8px 12px;border-radius:10px;background:rgba(16,185,129,0.18);border:1px solid rgba(52,211,153,0.7);color:#a7f3d0;font-size:11.5px;font-weight:900;display:flex;align-items:center;justify-content:space-between;gap:8px;">
    <span>🚨 🟢真起爆强提醒 (${trueList.length}只)：${trueList.slice(0, 4).map((x) => `${esc(x.name)}(${x.chg >= 0 ? "+" : ""}${Number(x.chg || 0).toFixed(1)}%)`).join(" · ")}</span>
    <span style="font-size:10px;color:#6ee7b7;white-space:nowrap;">每次扫盘持续响铃提醒</span>
  </div>` : "";
  const tierMeta = {
    TRUE: { lbl: "🟢真起爆", bd: "#22c55e", bg: "rgba(34,197,94,0.22)", fg: "#86efac" },
    WATCH: { lbl: "🟡准起爆", bd: "#eab308", bg: "rgba(234,179,8,0.22)", fg: "#fde047" },
    SEALED: { lbl: "🔒已封板", bd: "#94a3b8", bg: "rgba(148,163,184,0.24)", fg: "#e2e8f0" },
    FAKE: { lbl: "🔴骗炮/派发", bd: "#ef4444", bg: "rgba(239,68,68,0.22)", fg: "#fca5a5" },
  };
  const mkTierPill = (tier, icon, n) => {
    const m = tierMeta[tier];
    const active = curTier === tier;
    return `<button type="button" onclick="toggleRadarTierFilterV571('${tier}')" title="点击只看${m.lbl}（再次点击显示全部）" style="display:inline-flex;align-items:center;gap:2px;padding:1px 6px;border-radius:999px;font-size:10.5px;font-weight:800;cursor:pointer;line-height:1.35;border:1px solid ${active ? m.bd : "rgba(148,163,184,0.28)"};background:${active ? m.bg : "rgba(15,23,42,0.45)"};color:${active ? m.fg : "var(--txt-2)"};">${icon}${n}</button>`;
  };
  const _isWallBlocked5824 = (x) => Boolean(x && x.radarTier !== "SEALED" && (x.radarPeBlocked || x.radarRedSwan || x.radarHardReject || x.radarThinPad || x.radarHeavyOv || x.radarWallState === "BLOCKED" || x.radarStallWall || x.radarWallTag === "HEAVY" || x.radarFundDiverge));
  const actionTop = (Array.isArray(V49.radarActionTopListV579) ? V49.radarActionTopListV579 : []).filter((x) => !_isWallBlocked5824(x) && !x.radarDormant);
  const dipSniperTop = (Array.isArray(V49.radarDipSniperTopListV5837) ? V49.radarDipSniperTopListV5837 : []).filter((x) => !_isWallBlocked5824(x) && !x.radarDormant);
  const _allRadarNow5831 = [...actionTop, ...dipSniperTop, ...s, ...p, ...u];
  if (typeof recordDynamicPicksV5831 === "function") {
    try { recordDynamicPicksV5831(_allRadarNow5831); } catch (_) {}
  }
  if (typeof syncOffboardDynWallStateV5836 === "function") {
    try { syncOffboardDynWallStateV5836(_allRadarNow5831); } catch (_) {}
  }
  if (typeof syncOffboardPendingAndAutoRefreshV5838 === "function") {
    try { syncOffboardPendingAndAutoRefreshV5838(_allRadarNow5831); } catch (_) {}
  }
  const _pendWatchCnt5839 = (typeof _v5836LoadPending === "function") ? Object.keys(_v5836LoadPending()).length : 0;
  const _buyZoneHtml5837 = actionTop.length
    ? `<div class="v5839-green-decision-box" style="margin-bottom:10px;padding:11px 11px 9px;border-radius:14px;background:linear-gradient(135deg,rgba(16,185,129,0.20),rgba(56,189,248,0.08));border:1.5px solid rgba(52,211,153,0.88);box-shadow:0 0 18px rgba(16,185,129,0.18);">
        <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:8px;flex-wrap:wrap;">
          <span style="font-size:13px;font-weight:900;color:#86efac;">🟢 雷达亮绿 · 五维力学可买 (${actionTop.length}只)</span>
          <span style="font-size:10.4px;color:#fef08a;font-weight:700;">双层共振(多次确认)置顶 · 爆量建底 / 低位起爆 / 回踩企稳 / 高位持续强推</span>
        </div>
        <div class="radar-grid">${actionTop.map((it) => renderRadarCardHtmlV570(it, it.radarTrack === "DT_REV" ? "unseal" : (it.chg < 0 ? "pull" : "surge"))).join("")}</div>
      </div>`
    : `<div class="v5839-idle-decision-bar" style="margin-bottom:10px;padding:10px 12px;border-radius:14px;background:rgba(15,23,42,0.58);border:1px solid rgba(148,163,184,0.28);display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;">
        <span style="font-size:12px;font-weight:900;color:var(--txt-1);">⏸ 雷达静默 · 当前 <b>0</b> 只满足五维力学买点（空仓等亮绿，绝不追单次脉冲）</span>
        <span style="font-size:10.6px;color:var(--txt-3);font-weight:700;">${_pendWatchCnt5839 > 0 ? `🤫 后台静默初捕观察 ${_pendWatchCnt5839} 只 · 达标自动亮绿` : "每10秒全市场力学扫盘 · 修正口径A已前置排雷"}</span>
      </div>`;
  const _dipZoneHtml5837 = dipSniperTop.length
    ? `<div style="margin-bottom:10px;padding:9px 10px 8px;border-radius:14px;background:linear-gradient(135deg,rgba(245,158,11,0.12),rgba(56,189,248,0.08));border:1px solid rgba(251,191,36,0.58);">
        <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:7px;flex-wrap:wrap;">
          <span style="font-size:12.2px;font-weight:900;color:#fde68a;">🧲 强股低吸狙击区 (${dipSniperTop.length}只) · 离均线偏远或待二次确认，等回踩自动进绿灯</span>
          <span style="font-size:10.2px;color:#7dd3fc;font-weight:700;">按距分时均线由近到远排序</span>
        </div>
        <div class="radar-grid">${dipSniperTop.map((it) => renderRadarCardHtmlV570(it, it.chg < 0 ? "pull" : "surge")).join("")}</div>
      </div>`
    : "";
  const actionZoneHtml = _buyZoneHtml5837 + _dipZoneHtml5837;
  const secs = [];
  const pushSec = (show, title, sub, arr, kind, emptyTxt) => {
    if (!show) return;
    const baseArr = arr.filter((x) => (curFlow === "ALL" || x.radarFlowTag === curFlow) && (!curSec || x.ind === curSec));
    const wallBlockedCnt = baseArr.filter((x) => _isWallBlocked5824(x)).length;
    const cleanArr = baseArr.filter((x) => !_isWallBlocked5824(x));
    const tCnt = cleanArr.filter(x => x.radarTier === "TRUE").length;
    const wCnt = cleanArr.filter(x => x.radarTier === "WATCH" || !x.radarTier).length;
    const sCnt = baseArr.filter(x => x.radarTier === "SEALED").length;
    const fCnt = baseArr.filter(x => x.radarTier === "FAKE").length;
    const statPill = `<span style="display:inline-flex;align-items:center;gap:4px;margin-left:6px;vertical-align:middle;">${mkTierPill("TRUE", "🟢", tCnt)}${mkTierPill("WATCH", "🟡", wCnt)}${mkTierPill("SEALED", "🔒", sCnt)}${mkTierPill("FAKE", "🔴", fCnt)}${curTier !== "ALL" ? `<button type="button" onclick="toggleRadarTierFilterV571('ALL')" style="padding:1px 6px;border-radius:999px;font-size:10px;font-weight:800;cursor:pointer;border:1px solid rgba(148,163,184,0.35);background:transparent;color:var(--txt-3);">全部</button>` : ""}</span>`;
    // V58.34/V58.39 全动态池统一净身：前置口径A排雷 + 薄底垫(爆量建新底豁免) / 重套牢 / 铁墙与冰山滞涨 / 资金背离
    let filtered = curTier === "ALL"
      ? (kind === "unseal"
          ? [...cleanArr.filter(x => x.radarMonsterWatch || x.radarTier === "TRUE"), ...cleanArr.filter(x => !x.radarMonsterWatch && x.radarTier !== "SEALED").slice(0, 6)]
          : [...cleanArr.filter(x => x.radarTier === "TRUE" || x.radarMonsterWatch), ...cleanArr.filter(x => (x.radarTier === "WATCH" || !x.radarTier) && !x.radarMonsterWatch).slice(0, 8)])
      : (curTier === "SEALED" || curTier === "FAKE" ? baseArr : cleanArr).filter(x => (x.radarTier || "WATCH") === curTier);
    const hiddenNoiseCnt = curTier === "ALL" ? Math.max(0, baseArr.length - filtered.length) : 0;
    const wallHintStr = wallBlockedCnt > 0 ? `已硬排除 <b>${wallBlockedCnt}</b> 只不利/死墙/背离股，` : "";
    const foldHintHtml = (hiddenNoiseCnt > 0 || wallBlockedCnt > 0) ? `<div style="margin-top:6px;font-size:10.5px;color:var(--txt-3);text-align:center;">${wallHintStr}共折叠 ${hiddenNoiseCnt} 只观察或封板票（放量破墙+0.8%或爆量建底自动放行 · 点上方 <b>🟡 / 🔒 / 🔴</b> 可查看）</div>` : "";
    const tierEmptyTxt = curTier !== "ALL" && baseArr.length ? `当前暂无 ${tierMeta[curTier].lbl} 标的，点击上方标签可切回全部` : ((curFlow !== "ALL" || curSec) && arr.length ? "当前情绪/板块筛选下暂无标的，点「清除筛选」查看全部" : emptyTxt);
    const forceOpenObs = Boolean(V49.radarObserveExpandedV5839 || curTier !== "ALL" || curFlow !== "ALL" || curSec || curTab !== "ALL");
    const obsToggleBtn = `<button type="button" onclick="toggleRadarObserveExpandV5839()" style="padding:2px 9px;border-radius:999px;font-size:10.5px;font-weight:900;cursor:pointer;border:1px solid rgba(56,189,248,0.62);background:rgba(56,189,248,0.16);color:#7dd3fc;">${forceOpenObs ? "🙈 收起观察池·只看Top3" : `👁️ 展开异动观察池 (${filtered.length}只)`}</button>`;
    const body = !forceOpenObs
      ? `<div style="padding:8px 10px;border-radius:9px;background:rgba(15,23,42,0.45);border:1px dashed rgba(148,163,184,0.28);font-size:11px;color:var(--txt-2);display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;"><span>💡 <b>极简出手模式</b>：平时只需盯上方「🎯此刻最精选 Top 3」下单即可，下方 ${filtered.length} 只异动观察票默认收起防干扰</span>${obsToggleBtn}</div>`
      : (filtered.length
          ? `<div class="radar-grid">${filtered.map((it) => renderRadarCardHtmlV570(it, kind)).join("")}</div>${foldHintHtml}`
          : `<div class="radar-empty">${tierEmptyTxt}${foldHintHtml}</div>`);
    secs.push(`<div class="radar-sec-hd"><span>${title} (${filtered.length}${(curTier !== "ALL" || curFlow !== "ALL" || curSec || hiddenNoiseCnt > 0) ? `/${baseArr.length}` : ""}) ${statPill}</span><span style="display:inline-flex;align-items:center;gap:6px;">${obsToggleBtn}</span></div>${body}`);
  };
  if (curTab === "ALL") {
    const seen = new Set();
    const merged = [];
    [...s, ...p, ...u].forEach((it) => {
      const c = String((it && it.code) || "");
      if (!c || seen.has(c)) return;
      seen.add(c);
      merged.push(it);
    });
    pushSec(true, "⚡ 全部异动", "单池合流去重 · 修正口径A已前置排雷 · 手机宽卡排布", merged, "surge", "暂未扫到干净过关的异动标的，盘中每10秒自动刷新…");
  } else {
    pushSec(curTab === "SURGE", "⚡ 全市场急涨", "主板非ST · 优先按资金占比+多空筹码比+吃墙速度排", s, "surge", "暂未扫到干净过关的急涨标的，盘中每10秒自动刷新…");
    pushSec(curTab === "PULL", "🌊 水下拉升", "水下未翻红/爆量反核优先置顶 · 已涨停自动折叠", p, "pull", "暂未扫到符合条件的水下拉升标的，盘中每10秒自动刷新…");
    pushSec(curTab === "UNSEAL", "🪝 水下开板 / 撬板", "🟣妖王撬板哨与🔥爆量反核置顶观察", u, "unseal", "暂未扫到撬板/开板标的，盘中每10秒自动刷新…");
  }
  // V58.39 双层黄金前置布局：第1层「🟢唯一力学绿灯决策区 + 🧲低吸狙击区」→ 第2层「📌今日多次确认轨迹(提到前面+双层共振联动)」→ 第3层「⚡全部异动(不折叠)」→ 板块风口舱（彻底移除打架的旧版Top3！）
  const _stickyStrip5831 = (typeof renderStickyDynLogStripV5831 === "function") ? renderStickyDynLogStripV5831(_allRadarNow5831, actionTop) : "";
  const secPanoHtml5817 = (typeof renderSectorPanoramaHtmlV5817 === "function") ? renderSectorPanoramaHtmlV5817() : "";
  contentEl.innerHTML = actionZoneHtml + _stickyStrip5831 + moodBarHtml + secs.join("") + secPanoHtml5817;
  if (_savedHScroll > 0) {
    const _newSw = contentEl.querySelector(".v5817-scroll-wrap");
    if (_newSw) _newSw.scrollLeft = _savedHScroll;
  }
  if (savedScrollY !== null && savedScrollY > 0) {
    window.scrollTo({ top: savedScrollY, behavior: "instant" });
  }
}

function toggleRadarObserveExpandV5839() {
  V49.radarObserveExpandedV5839 = !V49.radarObserveExpandedV5839;
  renderLiveSurgeRadarPageV570();
}

function toggleRadarTierFilterV571(tier) {
  const cur = V49.radarTierFilterV571 || "ALL";
  V49.radarTierFilterV571 = (tier === "ALL" || cur === tier) ? "ALL" : tier;
  renderLiveSurgeRadarPageV570();
}

function toggleRadarFlowFilterV572(flow) {
  const cur = V49.radarFlowFilterV572 || "ALL";
  V49.radarFlowFilterV572 = (flow === "ALL" || cur === flow) ? "ALL" : flow;
  renderLiveSurgeRadarPageV570();
}

function toggleRadarSecFilterV572(ind) {
  V49.radarSecFilterV572 = (V49.radarSecFilterV572 === ind) ? "" : ind;
  renderLiveSurgeRadarPageV570();
}

function clearRadarExtraFiltersV572() {
  V49.radarFlowFilterV572 = "ALL";
  V49.radarSecFilterV572 = "";
  renderLiveSurgeRadarPageV570();
}

function toggleRadarStrongAlertMuteV572() {
  V49.radarStrongAlertMutedV572 = !V49.radarStrongAlertMutedV572;
  renderLiveSurgeRadarPageV570();
}

function triggerRadarTrueStrongAlertV572(trueList) {
  if (!Array.isArray(trueList) || !trueList.length || V49.radarStrongAlertMutedV572) return;
  // V58.35 边缘触发去重（解决同一只横盘股每10秒反复响铃骚扰）：
  // 仅当：①首次进TRUE / ②距上次提醒>=60s且价格创新高>=+1.0% / ③新发生🚀真破墙或⚡破横盘箱体跃迁 时才响铃！
  if (!V49._alertedEdgeMapV5835) V49._alertedEdgeMapV5835 = {};
  const nowA = Date.now();
  const freshList = trueList.filter((x) => {
    if (!x || !x.code || x.radarDormant || x.radarHardReject || x.radarEntryPlan === "OVERHIGH_SKIP") return false;
    const prev = V49._alertedEdgeMapV5835[x.code];
    const px = Number(x.px || 0);
    const isWallBrk = x.radarWallState === "BROKEN";
    const isBoxBrk = Boolean(x.radarBoxBroken);
    const isDipRdy = x.radarEntryPlan === "DIP_READY";
    if (!prev) {
      V49._alertedEdgeMapV5835[x.code] = { ts: nowA, px, wallBrk: isWallBrk, boxBrk: isBoxBrk, dipRdy: isDipRdy };
      return true;
    }
    const newBreakout = (isWallBrk && !prev.wallBrk) || (isBoxBrk && !prev.boxBrk) || (isDipRdy && !prev.dipRdy);
    const newHighStep = (nowA - prev.ts >= 60000) && px > 0 && prev.px > 0 && (px >= prev.px * 1.01) && Number(x.chg || 0) <= 6.0;
    if (newBreakout || newHighStep) {
      V49._alertedEdgeMapV5835[x.code] = { ts: nowA, px: Math.max(px, prev.px), wallBrk: prev.wallBrk || isWallBrk, boxBrk: prev.boxBrk || isBoxBrk, dipRdy: prev.dipRdy || isDipRdy };
      return true;
    }
    return false;
  });
  if (!freshList.length) return;
  // V58.5/V58.37 精准分音效：P0急促3连 / 回踩企稳与低位起爆清脆双音 / P2单鸣 / P3低沉警示
  const topPrio = Math.min(...freshList.map((x) => Number(x.radarPrio ?? 3)));
  const hasP0 = topPrio === 0;
  const hasDip = freshList.some((x) => x.radarEntryPlan === "DIP_READY");
  const hasLow = freshList.some((x) => x.radarEntryPlan === "LOW_IGNITE");
  const hasP1 = topPrio === 1 || hasDip || hasLow;
  const hasP3 = topPrio === 3;
  try {
    if (navigator && typeof navigator.vibrate === "function") {
      navigator.vibrate(hasP0 ? [220, 80, 220, 80, 260] : (hasP1 ? [180, 90, 180] : [160]));
    }
  } catch (_) {}
  try {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (AudioCtx) {
      const ctx = new AudioCtx();
      const freqs = hasP0 ? [1047, 1319, 1568] : (hasP1 ? [988, 1319] : (hasP3 ? [392, 330] : [1175]));
      const wave = hasP0 ? "sawtooth" : (hasP3 ? "square" : "triangle");
      freqs.forEach((freq, idx) => {
        const osc = ctx.createOscillator();
        const gain = ctx.createGain();
        osc.type = wave;
        osc.frequency.value = freq;
        gain.gain.setValueAtTime(0.001, ctx.currentTime + idx * 0.13);
        gain.gain.exponentialRampToValueAtTime(hasP0 ? 0.30 : 0.22, ctx.currentTime + idx * 0.13 + 0.02);
        gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + idx * 0.13 + 0.12);
        osc.connect(gain);
        gain.connect(ctx.destination);
        osc.start(ctx.currentTime + idx * 0.13);
        osc.stop(ctx.currentTime + idx * 0.13 + 0.14);
      });
    }
  } catch (_) {}
  const hasBrk = freshList.some((x) => x.radarWallState === "BROKEN" || x.radarBoxBroken);
  const tag = hasDip
    ? "🧲回踩均线企稳·低吸买点"
    : (hasLow
      ? "🎯低位起爆脚下·建底仓"
      : (hasBrk ? "🚀真破墙/破箱体" : (hasP0 ? "🎯P0王炸点火" : (hasP3 ? "🟣P3妖王撬板哨" : "⚡强主升确认"))));
  const msg = `${tag}(${freshList.length}只)：${freshList.slice(0, 3).map((x) => `${x.name} ${x.chg >= 0 ? "+" : ""}${Number(x.chg || 0).toFixed(1)}%`).join(" · ")}`;
  if (typeof showToast === "function") showToast(msg, "ok", 7000);
  try {
    if (typeof Notification !== "undefined" && Notification.permission === "granted") {
      new Notification(tag, { body: msg });
    }
  } catch (_) {}
}

function renderLiveSurgeStripV569() {
  const el = document.getElementById("arcLiveSurgeStrip");
  if (!el) return;
  const actionList = Array.isArray(V49.radarActionTopListV579) ? V49.radarActionTopListV579 : [];
  const ofmList = Array.isArray(V49.openFundMonitorItemsV586) ? V49.openFundMonitorItemsV586 : [];
  const ofmBuyCnt = ofmList.filter((x) => x.state === "BUY_NOW" || x.state === "BID_HALF").length;
  const list = Array.isArray(V49.liveSurgeListV569) ? V49.liveSurgeListV569 : [];
  const cnt = getLiveRadarCountsV570();
  const hms = V49.liveSurgeHmsV569 || "";
  const hasAction = actionList.length > 0 || ofmBuyCnt > 0;
  const lbl = `<span class="arc-lbl" style="background:${hasAction ? "rgba(16,185,129,0.24)" : "rgba(249,115,22,0.16)"};color:${hasAction ? "#86efac" : "#fdba74"};border:1px solid ${hasAction ? "rgba(52,211,153,0.75)" : "rgba(249,115,22,0.45)"};cursor:pointer;font-weight:900;" onclick="openLiveSurgeRadarPageV570('ALL')" title="点击进入盘中作战总控台（3秒开盘资金监控舱 × 全市场马前炮雷达）">${ofmBuyCnt > 0 ? `🎯资金买点(${ofmBuyCnt})` : (actionList.length > 0 ? `👑雷达主攻(${actionList.length})` : "🎯作战雷达")}${hms ? `·${hms.slice(0, 5)}` : ""}</span>`;
  const showArr = hasAction ? actionList.slice(0, 5) : list.slice(0, 6);
  if (!showArr.length) {
    el.innerHTML = `${lbl}<span style="font-size:11.2px;color:var(--txt-3);">全自动直扫沪深主板中…</span><span class="arc-chip" style="border-color:rgba(249,115,22,0.55);color:#fdba74;cursor:pointer;font-weight:900;" onclick="openLiveSurgeRadarPageV570('ALL')">进主战场 ${cnt.total} ›</span>`;
    return;
  }
  const pTagMap = { 0: "🎯P0", 1: "🚀P1", 2: "⚡P2", 3: "🟣P3" };
  const chips = showArr.map((it) => {
    const isAct = Number(it.radarPrio ?? 9) <= 4;
    const pTag = isAct ? `<span style="font-weight:900;color:${it.radarPrio === 4 ? "#e9d5ff" : "#fef08a"};">${pTagMap[it.radarPrio] || ""}</span>` : "";
    const spdStr = it.speed > 0 ? `⚡+${it.speed.toFixed(1)}%` : "";
    const chgCls = it.chg >= 0 ? "up" : "dn";
    const chgStr = `${it.chg >= 0 ? "+" : ""}${it.chg.toFixed(1)}%`;
    const limBtn = (isAct && it.radarTier === "TRUE" && it.radarLimitPx > 0)
      ? `<span style="font-size:9.8px;color:#86efac;font-weight:800;">≤${Number(it.radarLimitPx).toFixed(2)}</span><span onclick="openBrokerAppWithCodeV50(event,'${it.code}','ths')" style="margin-left:2px;padding:0 4px;border-radius:4px;background:rgba(244,63,94,0.22);color:#fda4af;border:1px solid rgba(244,63,94,0.5);font-size:9.6px;font-weight:900;" title="一键复制并直达同花顺">同花顺</span>`
      : (it.ind ? `<span style="color:var(--txt-3);font-size:10px;">${esc(it.ind.slice(0, 4))}</span>` : "");
    const bdCol = isAct ? (it.radarPrio === 4 ? "rgba(192,132,252,0.65)" : "rgba(52,211,153,0.68)") : "rgba(249,115,22,0.35)";
    const bgCol = isAct ? (it.radarPrio === 4 ? "rgba(168,85,247,0.14)" : "rgba(16,185,129,0.14)") : "rgba(249,115,22,0.08)";
    return `<span class="arc-chip" style="border-color:${bdCol};background:${bgCol};" onclick="selectFocusStockV49('${it.code}', true)" title="点击看诊 ${esc(it.name)}(${it.code})">
      ${pTag}<b>${esc(it.name)}</b>
      ${spdStr ? `<span style="color:#fdba74;font-weight:900;">${spdStr}</span>` : ""}
      <span class="${chgCls}" style="font-weight:800;">${chgStr}</span>
      ${limBtn}
    </span>`;
  }).join("");
  el.innerHTML = `${lbl}${chips}<span class="arc-chip" style="border-color:rgba(52,211,153,0.65);background:rgba(16,185,129,0.18);color:#86efac;font-weight:900;cursor:pointer;" onclick="openLiveSurgeRadarPageV570('ALL')">进主战场 ${cnt.total} ›</span>`;
}

function quickAddHunterToStarV49(code) {
  const c = normalizeCode6(code);
  if (!c) return;
  V49.starSet.add(c);
  try { localStorage.setItem(KEY_STAR_CODES, JSON.stringify(Array.from(V49.starSet))); } catch (_) {}
  renderAlertRiskCabinV49();
  renderFilterCabinCountsV49();
  if (V49.focusCode === c) refreshRightCabinLiveHeaderAndOb5V49();
  showToast(`⭐ 已将 ${c} 加入长期自选监控池`, "info", 2000);
  if (getPat()) atomicPushThreeLedgersToGithubV49(`chore(pool): 盘中猎手好票一键入自选池 ${c}`);
}

/* ==================== 第三顺位：双排条件总池筛选舱（含今吸T+1 / 明备T0 硬隔离切换 & 6年真实胜率） ==================== */
function getUnifiedUniverseCodesV49() {
  const set = new Set();
  Object.keys(V49.holdingsMap).forEach(c => { if (!V49.holdingsMap[c].sold) set.add(c); });
  (STATE.rows || []).forEach(r => {
    const c = normalizeCode6(r && r.code);
    if (!c) return;
    // 自动选股池严格锁死主板非ST（手动自选/在持除外）
    const b = classifyStockBoardV49(c, r.name);
    if (b.isMainboardNonSt || V49.holdingsMap[c] || V49.starSet.has(c)) set.add(c);
  });
  Object.keys(V49.hunterArchive).forEach(c => {
    if (classifyStockBoardV49(c, V49.hunterArchive[c].name).isMainboardNonSt) set.add(c);
  });
  V49.starSet.forEach(c => set.add(c));
  Object.keys(V49.diagMap).forEach(c => set.add(c));
  (V49.yesterday3LineSnap || []).forEach(x => { const c = normalizeCode6(x && x.code); if (c) set.add(c); });
  Object.keys(V49.yesterdayHunterArchive || {}).forEach(c => { const nc = normalizeCode6(c); if (nc) set.add(nc); });
  Object.keys(V49.auctionDualMap || {}).forEach(c => { const nc = normalizeCode6(c); if (nc) set.add(nc); });
  Object.keys(V49.shallowGoldMap || {}).forEach(c => { const nc = normalizeCode6(c); if (nc) set.add(nc); });
  Object.keys(V49.darkInflowMap || {}).forEach(c => { const nc = normalizeCode6(c); if (nc) set.add(nc); });
  Object.keys(V49.kwResonanceMap || {}).forEach(c => { const nc = normalizeCode6(c); if (nc) set.add(nc); });
  Object.keys(V49.antiNukeLongLegMap || {}).forEach(c => { const nc = normalizeCode6(c); if (nc) set.add(nc); });
  Object.keys(V49.xushiTailMap || {}).forEach(c => { const nc = normalizeCode6(c); if (nc) set.add(nc); });
  return Array.from(set);
}

function isUrgentOrSellCodeV49(c) {
  const h = V49.holdingsMap[c];
  const row = findRowByCodeV49(c);
  const qt = V49.liveQt[c] || {};
  if (h && !h.sold) {
    const hg = evalHoldingGuardV278(c, h, qt, row);
    if (hg && (hg.level === "URGENT_SELL" || hg.level.includes("PROFIT") || hg.level === "WARN_FLOW")) return true;
  }
  const sc = computeUnifiedScore100(c);
  return sc.fused;
}

function syncSafePoolsFromStateV515() {
  const sgMap = {};
  const dMap = {};
  ((STATE && Array.isArray(STATE.shallow_gold_pool)) ? STATE.shallow_gold_pool : []).forEach((it) => {
    const c = normalizeCode6(it && it.code);
    if (c) sgMap[c] = it;
  });
  const hasVerifiedLiveDark = Boolean(V49.liveDarkScanTs && V49.liveDarkInflowMap && typeof V49.liveDarkInflowMap === "object");
  if (hasVerifiedLiveDark) {
    Object.keys(V49.liveDarkInflowMap).forEach((c) => {
      const rec = V49.liveDarkInflowMap[c];
      if (!rec) return;
      rec.dual_resonance_safe = Boolean(sgMap[c]);
      dMap[c] = rec;
    });
  } else {
    ((STATE && Array.isArray(STATE.dark_inflow_pool)) ? STATE.dark_inflow_pool : []).forEach((it) => {
      const c = normalizeCode6(it && it.code);
      if (c) dMap[c] = it;
    });
  }
  V49.shallowGoldMap = sgMap;
  V49.darkInflowMap = dMap;
  // V58.3 启动时静默预热暗吸候选(仅数只)的300日筹码缓存，确保手机与电脑无需滚动即刻算出完全一致的压力空间与合格只数
  const _dkCodesBoot = Object.keys(dMap);
  if (_dkCodesBoot.length > 0 && !V49._dkCyqPrewarmedV583 && typeof getOrCompute300dCyqFast === "function") {
    V49._dkCyqPrewarmedV583 = _dkCodesBoot.join(",");
    Promise.allSettled(_dkCodesBoot.slice(0, 12).map((dc) => getOrCompute300dCyqFast(dc, false))).then(() => {
      try { renderFilterCabinCountsV49(); renderLeftPoolCardsV49(false); } catch (_) {}
    });
  }
  if (STATE && STATE.auction_dual_core && typeof STATE.auction_dual_core === "object") {
    const am = {};
    if (!STATE.auction_dual_core.is_stale && Array.isArray(STATE.auction_dual_core.items)) {
      STATE.auction_dual_core.items.forEach((it) => {
        const c = normalizeCode6(it && it.code);
        if (c) am[c] = it;
      });
    }
    V49.auctionDualMap = am;
    V49.auctionDualMeta = STATE.auction_dual_core;
  }
  const kwMap = {};
  ((STATE && Array.isArray(STATE.kw_resonance_pool)) ? STATE.kw_resonance_pool : []).forEach((it) => {
    const c = normalizeCode6(it && it.code);
    if (c) kwMap[c] = it;
  });
  V49.kwResonanceMap = kwMap;
  V49.kwResonanceMeta = (STATE && STATE.kw_resonance_meta) || { version: "V53.3", count: Object.keys(kwMap).length, clean_cnt: Object.values(kwMap).filter(x => !x.is_gray).length, is_resonance_day: false };
  const anllMap = {};
  ((STATE && Array.isArray(STATE.anti_nuke_longleg_pool)) ? STATE.anti_nuke_longleg_pool : []).forEach((it) => {
    const c = normalizeCode6(it && it.code);
    if (c) anllMap[c] = it;
  });
  V49.antiNukeLongLegMap = anllMap;
  V49.antiNukeLongLegMeta = (STATE && STATE.anti_nuke_longleg_meta) || { version: "V53.3", count: Object.keys(anllMap).length, clean_cnt: Object.values(anllMap).filter(x => !x.is_gray).length, is_resonance_day: false };
  const xsMap = {};
  const _xsRefYmd = String((STATE && STATE.trade_date) || (typeof getBjNow === "function" ? getBjNow().ymd : "")).slice(0, 10);
  ((STATE && Array.isArray(STATE.xushi_tail_pool)) ? STATE.xushi_tail_pool : []).forEach((it) => {
    const c = normalizeCode6(it && it.code);
    if (!c) return;
    const _sd = String((it && it.signal_date) || "").slice(0, 10);
    if (_xsRefYmd && _sd && _sd < _xsRefYmd) return; // 仅过滤比最新交易日更老的跨日旧票（午夜00:00后保留上交易日尾盘信号至次日14:42替换）
    xsMap[c] = it;
  });
  V49.xushiTailMap = xsMap;
  V49.xushiTailMeta = (STATE && STATE.xushi_tail_meta) || { version: "V56.8", count: Object.keys(xsMap).length, clean_cnt: Object.values(xsMap).filter(x => !x.is_gray).length, active_mode: "待14:38/14:42快扫", mode_key: "M3_DEFENSE" };
}

function filterCodesByActiveCabinV49(masterKey, subKey, cohortMode, includeExpired = false) {
  const applyExp = (arr) => {
    if (includeExpired || typeof filterExpiredPicksV514 !== "function") return arr;
    return filterExpiredPicksV514(arr, masterKey).codes;
  };
  if (!V49.shallowGoldMap || !V49.darkInflowMap || !V49.kwResonanceMap || !V49.antiNukeLongLegMap || !V49.xushiTailMap) syncSafePoolsFromStateV515();
  if (masterKey === "XUSHI_TAIL") {
    const xm = V49.xushiTailMap || {};
    const xcodes = Object.keys(xm);
    if (!subKey || subKey === "NONE") return xcodes;
    return xcodes.filter((c) => {
      const rec = xm[c];
      return rec && (rec.track_key === subKey || rec.mode_key === subKey || (Array.isArray(rec.tracks) && rec.tracks.includes(subKey)));
    });
  }
  if (masterKey === "ANTI_NUKE_LONGLEG") {
    const am = V49.antiNukeLongLegMap || {};
    const acodes = Object.keys(am);
    if (!subKey || subKey === "NONE") return acodes;
    return acodes.filter((c) => {
      const rec = am[c];
      if (!rec) return false;
      if (subKey === "LL_LONG_LEG") {
        return rec.track_key === "LL_LONG_LEG" || rec.track_key === "DW_BOTH" || (Array.isArray(rec.tracks) && rec.tracks.includes("LL_LONG_LEG")) || String(rec.track_label || "").includes("大长腿") || String(rec.track_label || "").includes("双响");
      }
      if (subKey === "AN_ANTI_NUKE") {
        return rec.track_key === "AN_ANTI_NUKE" || (Array.isArray(rec.tracks) && rec.tracks.includes("AN_ANTI_NUKE") && rec.track_key !== "DW_BOTH") || String(rec.track_label || "").includes("急跌反核");
      }
      return rec.track_key === subKey || (Array.isArray(rec.tracks) && rec.tracks.includes(subKey));
    });
  }
  if (masterKey === "KW_RESONANCE") {
    const km = V49.kwResonanceMap || {};
    const kcodes = Object.keys(km);
    if (!subKey || subKey === "NONE") return kcodes;
    return kcodes.filter((c) => {
      const rec = km[c];
      return rec && (rec.track_key === subKey || (Array.isArray(rec.tracks) && rec.tracks.includes(subKey)));
    });
  }
  if (masterKey === "DARK_INFLOW") {
    const dm = V49.darkInflowMap || {};
    const rawCodes = Object.keys(dm);
    const qualified = rawCodes.filter((c) => {
      if (typeof isDarkInflowQualifiedStrictV5111 === "function") {
        return isDarkInflowQualifiedStrictV5111(c).ok;
      }
      return true;
    });
    V49.darkFilteredOutCnt = Math.max(0, rawCodes.length - qualified.length);
    if (!subKey || subKey === "NONE") return qualified;
    return qualified.filter((c) => {
      const rec = dm[c];
      return rec && rec.tier_key === subKey;
    });
  }
  if (masterKey === "AUCTION_DUAL") {
    const am = V49.auctionDualMap || {};
    const acodes = Object.keys(am);
    const matched = (!subKey || subKey === "NONE")
      ? acodes
      : acodes.filter((c) => {
          const rec = am[c];
          return rec && Array.isArray(rec.tier_keys) && rec.tier_keys.includes(subKey);
        });
    return applyExp(matched);
  }
  if (masterKey === "SHADOW") {
    const sm = V49.shadowMap || {};
    const scodes = Object.keys(sm);
    if (!subKey || subKey === "NONE") {
      return scodes.filter((c) => {
        const rec = sm[c];
        return rec && Array.isArray(rec.accKeys) && rec.accKeys.length > 0;
      });
    }
    return scodes.filter((c) => {
      const rec = sm[c];
      return rec && Array.isArray(rec.accKeys) && rec.accKeys.includes(subKey);
    });
  }
  const all = getUnifiedUniverseCodesV49();
  return applyExp(all.filter((c) => {
    const row = findRowByCodeV49(c);
    const h = (V49.holdingsMap[c] && !V49.holdingsMap[c].sold) ? V49.holdingsMap[c] : null;
    if (V49.dismissedTodaySet && V49.dismissedTodaySet.has(c) && !h && masterKey !== "HOLD") return false;
    if (V49.permDeletedSet && V49.permDeletedSet.has(c) && !h && masterKey !== "HOLD" && !masterKey.startsWith("YEST_")) return false;
    const lineKey = detectThreeLineKeyV49(row);
    const cohort = detectCohortV49(row);
    const hRec = V49.hunterArchive[c];

    if (masterKey === "HOLD") return Boolean(h);
    if (masterKey === "STAR") return V49.starSet.has(c);
    if (masterKey === "DIAG") return Boolean(V49.diagMap[c]);
    if (masterKey === "YEST_3LINE") return (V49.yesterday3LineSnap || []).some(x => normalizeCode6(x && x.code) === c);
    if (masterKey === "YEST_HUNTER") return Boolean(V49.yesterdayHunterArchive && V49.yesterdayHunterArchive[c]);
    if (masterKey === "YEST_ALL") return (V49.yesterday3LineSnap || []).some(x => normalizeCode6(x && x.code) === c) || Boolean(V49.yesterdayHunterArchive && V49.yesterdayHunterArchive[c]);
    const _isDarkQualAll = Boolean(
      V49.darkInflowMap && V49.darkInflowMap[c] &&
      (typeof isDarkInflowQualifiedStrictV5111 !== "function" || isDarkInflowQualifiedStrictV5111(c).ok)
    );
    const isSpecialActivePool = Boolean(
      (V49.auctionDualMap && V49.auctionDualMap[c]) ||
      _isDarkQualAll ||
      (V49.kwResonanceMap && V49.kwResonanceMap[c]) ||
      (V49.antiNukeLongLegMap && V49.antiNukeLongLegMap[c]) ||
      (V49.xushiTailMap && V49.xushiTailMap[c])
    );
    // V56.8 彻底净化全站总池(ALL)：严禁把历史旧自选(starSet)与旧诊股(diagMap)混入全站策略池！自选与诊股保留在专属标签页
    const isProtectedActive = Boolean(h || hRec || isSpecialActivePool);
    const isPlanALine = Boolean(row && (lineKey === "P2_GAP_K3" || lineKey === "P4_QUAD_K3") && !isExpiredT1PickV50(row));
    if (!isProtectedActive && !isPlanALine) return false;
    if (masterKey === "URGENT") return isUrgentOrSellCodeV49(c);
    if (masterKey === "THREE_LINE") {
      if (subKey === "LW_STANDBY_ONLY") return isLwStandbyPoolRowV497(c, row);
      if (subKey === "PRE_LAUNCH_ONLY") return isPreLaunchWatchOnlyV497(c, row);
      if (subKey === "PRE_LAUNCH_STANDBY") return isStandbyOrPreLaunchRowV496(c, row);
      if (!row || isExpiredT1PickV50(row)) return false;
      if ((lineKey !== "P2_GAP_K3" && lineKey !== "P4_QUAD_K3") || !classifyStockBoardV49(c, row && row.name).isMainboardNonSt) return false;
      if (cohortMode === "T1_TODAY" && cohort !== "T1_TODAY") return false;
      if (cohortMode === "T0_NEXT" && cohort !== "T0_NEXT") return false;
      if (subKey === "DUAL_SWORD") return isDualSwordRowV49(row);
      if (subKey && subKey !== "NONE" && THREE_LINE_BENCHMARKS_SSOT[subKey]) return lineKey === subKey;
      return true;
    }
    if (masterKey === "HUNTER") {
      if (!hRec || !classifyStockBoardV49(c, hRec.name).isMainboardNonSt) return false;
      if (subKey && subKey !== "NONE" && HUNTER_6Y_BENCHMARKS_SSOT[subKey]) {
        return Boolean(hRec.patterns && hRec.patterns[subKey]);
      }
      return true;
    }
    // masterKey === "ALL" 时若点了第二排具体条件也直接过滤
    if (subKey && subKey !== "NONE") {
      if (subKey === "DUAL_SWORD") return isDualSwordRowV49(row);
      if (THREE_LINE_BENCHMARKS_SSOT[subKey]) return lineKey === subKey;
      if (HUNTER_6Y_BENCHMARKS_SSOT[subKey]) return Boolean(hRec && hRec.patterns && hRec.patterns[subKey]);
    }
    return true;
  }));
}

function renderFilterCabinCountsV49() {
  const r1 = document.getElementById("filterRow1Master");
  const r2 = document.getElementById("filterRow2Sub");
  const r3 = document.getElementById("filterRow3Hunter");
  const r4 = document.getElementById("filterRow4Yesterday");
  if (!r1) return;
  if (!V49._cohortAutoInitDone && (STATE.rows || []).length > 0) {
    V49._cohortAutoInitDone = true;
    const _schInit = getPickAndPrepScheduleV51();
    const _bjInit = getBjNow();
    if (((!_schInit.isTodayTrade) || (_bjInit.hm >= "15:00")) && V49.threeLineCohort === "ALL") {
      if (filterCodesByActiveCabinV49("THREE_LINE", "NONE", "T0_NEXT").length > 0) {
        V49.threeLineCohort = "T0_NEXT";
      }
    }
  }

  const cntAll = filterCodesByActiveCabinV49("ALL", "NONE", "ALL").length;
  const cntHold = filterCodesByActiveCabinV49("HOLD", "NONE", "ALL").length;
  const cntUrg = filterCodesByActiveCabinV49("URGENT", "NONE", "ALL").length;
  const cnt3L = filterCodesByActiveCabinV49("THREE_LINE", "NONE", V49.threeLineCohort).length;
  const cntT1 = filterCodesByActiveCabinV49("THREE_LINE", "NONE", "T1_TODAY").length;
  const cntT0 = filterCodesByActiveCabinV49("THREE_LINE", "NONE", "T0_NEXT").length;
  const cntHunt = filterCodesByActiveCabinV49("HUNTER", "NONE", "ALL").length;
  const cntStar = filterCodesByActiveCabinV49("STAR", "NONE", "ALL").length;
  const cntDiag = filterCodesByActiveCabinV49("DIAG", "NONE", "ALL").length;
  const cntAucDual = filterCodesByActiveCabinV49("AUCTION_DUAL", "NONE", "ALL").length;
  const cntKwRes = filterCodesByActiveCabinV49("KW_RESONANCE", "NONE", "ALL").length;
  const cntAnll = filterCodesByActiveCabinV49("ANTI_NUKE_LONGLEG", "NONE", "ALL").length;
  const cntAnOnly = filterCodesByActiveCabinV49("ANTI_NUKE_LONGLEG", "AN_ANTI_NUKE", "ALL").length;
  const cntLlOnly = filterCodesByActiveCabinV49("ANTI_NUKE_LONGLEG", "LL_LONG_LEG", "ALL").length;
  const cntXushi = filterCodesByActiveCabinV49("XUSHI_TAIL", "NONE", "ALL").length;
  if (typeof syncAllStaticPoolsToCaptureLogV5839 === "function") syncAllStaticPoolsToCaptureLogV5839(false);
  const cntShadow = filterCodesByActiveCabinV49("SHADOW", "NONE", "ALL").length;
  const cntLwStandby = filterCodesByActiveCabinV49("THREE_LINE", "LW_STANDBY_ONLY", "ALL").length;
  const cntYA = filterCodesByActiveCabinV49("YEST_ALL", "NONE", "ALL").length;
  const actLwStandby = (V49.masterPool === "THREE_LINE" && V49.subCond === "LW_STANDBY_ONLY") ? "active" : "";
  const scanTxt = V49.hunterScanning ? "⏳扫描中…" : "🔄扫今日猎手";

  const _schCab = getPickAndPrepScheduleV51();
  const _t1LblCab = _schCab.isTodayTrade ? `🎯今日${getBjNow().ymd.slice(5)}(${cntT1})` : `🎯上日${_schCab.pickYmd.slice(5)}(${cntT1})`;
  const _t0RowCab = (STATE.rows || []).find(x => detectCohortV49(x) === "T0_NEXT" && x.exec_date);
  const _t0MdCab = (_t0RowCab && _t0RowCab.exec_date) ? String(_t0RowCab.exec_date).slice(5, 10) : (_schCab.isTodayTrade && !_schCab.isPreOpenWorkday ? getNextTradingDayV51(getBjNow().ymd).slice(5) : _schCab.prepYmd.slice(5));

  const cntP2Tab = filterCodesByActiveCabinV49("THREE_LINE", "P2_GAP_K3", V49.threeLineCohort).length;
  const cntP3Tab = filterCodesByActiveCabinV49("THREE_LINE", "P4_QUAD_K3", V49.threeLineCohort).length;
  const cntDiTab = filterCodesByActiveCabinV49("DARK_INFLOW", "NONE", "ALL").length;
  r1.innerHTML = `
    <button type="button" class="f-pill ${V49.masterPool === "ALL" && V49.subCond === "NONE" ? "active" : ""}" onclick="setMasterFilterV49('ALL')">🌐全站总池(${cntAll})</button>
    <button type="button" class="f-pill ${V49.masterPool === "KW_RESONANCE" ? "active" : ""}" id="btnKwResonanceTab" onclick="setMasterFilterV49('KW_RESONANCE')" style="border-color:rgba(52,211,153,0.62);color:#6ee7b7;">🔑关键词共振(${cntKwRes})</button>
    <button type="button" class="f-pill ${V49.masterPool === "THREE_LINE" && V49.subCond === "P2_GAP_K3" ? "active" : ""}" onclick="setSubCondFilterV49('THREE_LINE','P2_GAP_K3')" style="border-color:rgba(34,197,94,0.58);color:#86efac;">🟢P2跳空(${cntP2Tab})</button>
    <button type="button" class="f-pill ${V49.masterPool === "THREE_LINE" && V49.subCond === "P4_QUAD_K3" ? "active" : ""}" onclick="setSubCondFilterV49('THREE_LINE','P4_QUAD_K3')" style="border-color:rgba(168,85,247,0.58);color:#d8b4fe;">🌱P3微盘(${cntP3Tab})</button>
    <button type="button" class="f-pill ${V49.masterPool === "AUCTION_DUAL" ? "active" : ""}" id="btnAuctionDualTab" onclick="setMasterFilterV49('AUCTION_DUAL')" style="border-color:rgba(248,207,92,0.58);color:var(--gold);">⚡竞价双核(${cntAucDual})</button>
    <button type="button" class="f-pill ${V49.masterPool === "HUNTER" ? "active" : ""}" onclick="setMasterFilterV49('HUNTER')" style="border-color:rgba(234,179,8,0.58);color:#fde047;">👑严苛追击(${cntHunt})</button>
    <button type="button" class="f-pill ${V49.masterPool === "ANTI_NUKE_LONGLEG" && V49.subCond === "AN_ANTI_NUKE" ? "active" : ""}" id="btnAntiNukeOnlyTab" onclick="setSubCondFilterV49('ANTI_NUKE_LONGLEG','AN_ANTI_NUKE')" style="border-color:rgba(249,115,22,0.68);color:#fdba74;">💥急跌反核(${cntAnOnly})</button>
    <button type="button" class="f-pill ${V49.masterPool === "ANTI_NUKE_LONGLEG" && V49.subCond === "LL_LONG_LEG" ? "active" : ""}" id="btnLongLegOnlyTab" onclick="setSubCondFilterV49('ANTI_NUKE_LONGLEG','LL_LONG_LEG')" style="border-color:rgba(251,191,36,0.62);color:#fde68a;">🦵低吸大长腿(${cntLlOnly})</button>
    <button type="button" class="f-pill ${V49.masterPool === "XUSHI_401" ? "active" : ""}" id="btnXushi401TabV5839" onclick="setMasterFilterV49('XUSHI_401')" style="border-color:rgba(245,158,11,0.75);color:#fde68a;font-weight:900;">🎯尾盘狙击(${typeof getXushi401HitCountV5839 === "function" ? getXushi401HitCountV5839() : "⚡"})</button>
    <button type="button" class="f-pill ${V49.masterPool === "HOLD" ? "active" : ""}" onclick="setMasterFilterV49('HOLD')" style="border-color:rgba(239,68,68,0.58);color:#fca5a5;">💰持仓(${cntHold})</button>
    <button type="button" class="f-pill ${V49.masterPool === "STAR" ? "active" : ""}" onclick="setMasterFilterV49('STAR')">⭐自选(${cntStar})</button>
    <button type="button" class="f-pill ${V49.masterPool === "DIAG" ? "active" : ""}" onclick="setMasterFilterV49('DIAG')">🩺新诊(${cntDiag})</button>
    <button type="button" class="pill-btn gold-act" id="btnRefreshAllPoolsV517" onclick="refreshAllPoolsV517()" style="border-color:rgba(248,207,92,0.85);background:rgba(248,207,92,0.18);color:#fde68a;font-weight:900;">${V49.allRefreshing ? "⏳全池刷新中…" : "⚡一键全刷新"}</button>
    <button type="button" class="pill-btn" id="btnRefreshGeminiNewsV56" onclick="triggerGeminiNewsIntelRefreshV56()" style="border-color:rgba(99,102,241,0.72);background:rgba(99,102,241,0.16);color:#c7d2fe;font-weight:900;">${V49.geminiRefreshing ? "⏳AI扫新闻中…" : "🤖AI扫新闻"}</button>
    <button type="button" class="pill-btn gold-act" id="btnRefreshThreeLine" onclick="refreshAllPoolsV517()" style="display:none;">🔄刷新双核</button>
    <button type="button" class="pill-btn gold-act" id="btnCloudRescreenV5121" onclick="triggerCloudWorkflowV49('screen_and_watch')" style="border-color:rgba(168,85,247,0.65);color:#d8b4fe;">🚀云端重选全池</button>
  `;
  if (r2) {
    if (V49.masterPool === "XUSHI_401") { r2.innerHTML = (typeof renderXushi401SubBarV5839 === "function") ? renderXushi401SubBarV5839() : ""; r2.style.display = r2.innerHTML ? "flex" : "none"; } else if (V49.masterPool === "XUSHI_TAIL") {
      const xsMeta = V49.xushiTailMeta || (STATE && STATE.xushi_tail_meta) || {};
      const xsMode = String(xsMeta.active_mode || "待14:50扫描");
      const xsClean = Number(xsMeta.clean_cnt ?? Object.values(V49.xushiTailMap || {}).filter(x => !x.is_gray).length);
      const xsTurn3d = xsMeta.t10_turn_3d != null ? `3日换手${Number(xsMeta.t10_turn_3d).toFixed(2)}%` : "";
      const xsG603d = xsMeta.t10_g60_3d != null ? `g60 ${Number(xsMeta.t10_g60_3d).toFixed(1)}%` : "";
      const xsDt = xsMeta.dt_cnt != null ? `跌停${xsMeta.dt_cnt}家` : "";
      const xsThermoTxt = [xsTurn3d, xsG603d, xsDt].filter(Boolean).join(" · ");
      const xsTodayYmd = getBjNow().ymd;
      const xsSigDt = getXushiTailLatestSigDateV570();
      const xsIsToday = Boolean(xsSigDt && xsSigDt === xsTodayYmd);
      const xsDatePill = xsSigDt
        ? (xsIsToday
            ? `<span class="f-pill" style="border-color:rgba(52,211,153,0.68);background:rgba(16,185,129,0.16);color:#6ee7b7;cursor:default;">🟢 今日${xsSigDt.slice(5)}已重算</span>`
            : `<span class="f-pill" style="border-color:rgba(251,191,36,0.62);background:rgba(245,158,11,0.14);color:#fde68a;cursor:default;" title="当前展示的是上一个交易日云端28维特征选股结果；14:48会自动重算，也可点右侧云端重算立即更新">📅 上日${xsSigDt.slice(5)}信号·待14:48重算</span>`)
        : `<span class="f-pill" style="border-color:rgba(148,163,184,0.45);color:#cbd5e1;cursor:default;">⏳ 待14:48云端扫描</span>`;
      const xsBanner = xsClean > 0
        ? `<span class="v50-res-banner" style="background:rgba(6,182,212,0.20);border-color:rgba(6,182,212,0.65);color:#67e8f9;">🌊 ${esc(xsMode)}${xsThermoTxt ? ` (${esc(xsThermoTxt)})` : ""}</span>`
        : `<span class="f-pill" style="border-color:rgba(148,163,184,0.45);color:#cbd5e1;cursor:default;">🛡️ ${esc(xsMode)}${xsThermoTxt ? ` (${esc(xsThermoTxt)})` : ""}</span>`;
      const xsTiers = [
        { k: "M1_CLUSTER", lbl: "🔥M1慢牛抱团", tip: "3日换手<3.2% + g60<48% + 中证1000多头 -> 跟随原版硬排雷前3", st: "border-color:rgba(249,115,22,0.62);color:#fdba74;" },
        { k: "M2_DIP_MF", lbl: "💎M2全池水下", tip: "高位轮动/过热自动切换 -> 全池弹性洁净多因子Top5%水下反击", st: "border-color:rgba(6,182,212,0.62);color:#67e8f9;" },
        { k: "M3_DEFENSE", lbl: "🛡️M3恐慌防守", tip: "跌停≥35或跌停≥20且中证1000破MA20 -> 灰显空仓观望参考", st: "border-color:rgba(148,163,184,0.45);color:#94a3b8;" }
      ];
      const xsBtns = xsTiers.map((t) => {
        const cnt = filterCodesByActiveCabinV49("XUSHI_TAIL", t.k, "ALL").length;
        const act = V49.subCond === t.k ? "active" : "";
        return `<button type="button" class="f-pill ${act}" style="${act ? "" : t.st}" title="${t.tip}" onclick="setSubCondFilterV49('XUSHI_TAIL','${t.k}')">${t.lbl}(${cnt})</button>`;
      }).join("");
      r2.innerHTML = `
        <span class="sub-lbl" style="color:#67e8f9;font-weight:800;">[🌊14:50尾盘蓄势 · 📌T+1未大涨不破底→拿至T+2高抛]</span>
        ${xsDatePill}
        ${xsBanner}
        <button type="button" class="f-pill ${V49.subCond === "NONE" ? "active" : ""}" onclick="setMasterFilterV49('XUSHI_TAIL')">全部(${cntXushi})</button>
        ${xsBtns}
        <button type="button" class="pill-btn gold-act" onclick="refreshSinglePoolV534('XUSHI_TAIL')" style="margin-left:auto;border-color:rgba(6,182,212,0.68);color:#67e8f9;" title="拉取最新云端文件并同步盘中实时均价/破底状态">🔄刷行情+快筛</button>
        <button type="button" class="pill-btn gold-act" onclick="setMasterFilterV49('XUSHI_401')" style="border-color:rgba(245,158,11,0.72);color:#fde68a;">📊蓄势401实时选</button><button type="button" class="pill-btn" onclick="triggerXushiTailCloudRescreenV570()" style="border-color:rgba(168,85,247,0.68);color:#d8b4fe;" title="立即触发云端Python重算今日28维尾盘蓄势选股，约1~2分钟写回">🚀云端重算今日</button>
        <button type="button" class="pill-btn" onclick="openHistoryVerifyPageV534('XUSHI_TAIL')" style="border-color:rgba(52,211,153,0.55);color:#6ee7b7;">📜回看本池历史</button>
      `;
      r2.style.display = "flex";
    } else if (V49.masterPool === "ANTI_NUKE_LONGLEG") {
      const anMeta = V49.antiNukeLongLegMeta || (STATE && STATE.anti_nuke_longleg_meta) || {};
      const anClean = Number(anMeta.clean_cnt ?? Object.values(V49.antiNukeLongLegMap || {}).filter(x => !x.is_gray).length);
      const anResDay = Boolean(anMeta.is_resonance_day || anClean >= 2);
      const anTiers = [
        { k: "DW_BOTH", lbl: "⚠️分歧双响(观望)", tip: "同时满足大长腿与急跌反核=剧烈分歧(6年OOS 33.3%/-2.99%)，V55.3已降级观望不主动买", st: "border-color:rgba(148,163,184,0.45);color:#94a3b8;" },
        { k: "LL_LONG_LEG", lbl: "🦵低吸大长腿", tip: "近10日大阳活跃 + 回撤(-18%~-1.5%) + 承接下影≥25% + Db≤0.8", st: "border-color:rgba(249,115,22,0.65);color:#fdba74;" },
        { k: "AN_ANTI_NUKE", lbl: "💥急跌反核标", tip: "昨急跌≤-4%或2日连跌≤-5.5% + 上影≤35% + 极阴转极阳解冻 + 极阳兑现排雷", st: "border-color:rgba(56,189,248,0.62);color:#7dd3fc;" }
      ];
      const anBtns = anTiers.map((t) => {
        const cnt = filterCodesByActiveCabinV49("ANTI_NUKE_LONGLEG", t.k, "ALL").length;
        const act = V49.subCond === t.k ? "active" : "";
        return `<button type="button" class="f-pill ${act}" style="${act ? "" : t.st}" title="${t.tip}" onclick="setSubCondFilterV49('ANTI_NUKE_LONGLEG','${t.k}')">${t.lbl}(${cnt})</button>`;
      }).join("");
      const anBanner = anResDay
        ? `<span class="v50-res-banner">🔥 共振日(高亮${anClean}只≥2 · 2槽×50%)</span>`
        : `<span class="f-pill" style="border-color:rgba(148,163,184,0.4);color:#94a3b8;cursor:default;">⚪ ${anClean === 1 ? "孤立日(仅1只·观望)" : "防守观望(广度<40%暂不买)"}</span>`;
      r2.innerHTML = `
        <span class="sub-lbl" style="color:#fdba74;font-weight:800;">[🦵反核大长腿 · 09:25强市-5%~+1.0% / 普市-5%~-1.5%]</span>
        ${anBanner}
        <button type="button" class="f-pill ${V49.subCond === "NONE" ? "active" : ""}" onclick="setMasterFilterV49('ANTI_NUKE_LONGLEG')">全部(${cntAnll})</button>
        ${anBtns}
        <button type="button" class="pill-btn gold-act" onclick="refreshSinglePoolV534('ANTI_NUKE_LONGLEG')" style="margin-left:auto;border-color:rgba(249,115,22,0.65);color:#fdba74;">🔄刷新反核长腿</button>
        <button type="button" class="pill-btn" onclick="openHistoryVerifyPageV534('ANTI_NUKE_LONGLEG')" style="border-color:rgba(52,211,153,0.55);color:#6ee7b7;">📜回看本池历史</button>
      `;
      r2.style.display = "flex";
    } else if (V49.masterPool === "KW_RESONANCE") {
      const kwMeta = V49.kwResonanceMeta || (STATE && STATE.kw_resonance_meta) || {};
      const kwClean = Number(kwMeta.clean_cnt ?? Object.values(V49.kwResonanceMap || {}).filter(x => !x.is_gray).length);
      const kwResDay = Boolean(kwMeta.is_resonance_day || kwClean >= 2);
      const kwTiers = [
        { k: "PRE_DI_TO_XI_SHALLOW", lbl: "🎯马前炮[底→吸](SW2)", tip: "提前潜伏！近6日出底+今日缩量温和吸筹(未拉大阳) ｜ 次日09:25浅水-3.5%~-0.3% ｜ 6年+162.0%/均持1.8天", st: "border-color:rgba(52,211,153,0.72);color:#6ee7b7;" },
        { k: "DI_TO_QI_SHALLOW", lbl: "🔥[底→启]浅水(SW2/3B)", tip: "09:25 -3.5%~-0.3% ｜ 市值≤30亿·ov05≤10% ｜ 6年+97.9%/胜率70~80%/均持1.7~2天", st: "border-color:rgba(248,207,92,0.6);color:#fde68a;" },
        { k: "DI_3CHART_GAPUP", lbl: "🚀[底]3图高开(SW3)", tip: "09:25 +1.0%~+5.0% ｜ 行业涨停≥4 ｜ OOS胜77.1%/PF3.37 (绿开偏波段20日+3.18%)", st: "border-color:rgba(56,189,248,0.6);color:#7dd3fc;" },
        { k: "POS_DEEP_SW2", lbl: "⚡阶梯共振·深水(SW2)", tip: "09:25 -7.0%~-3.0% ｜ 5日三图集齐+低位g60<15% ｜ OOS胜75.2%/PF2.81", st: "border-color:rgba(167,139,250,0.6);color:#c4b5fd;" }
      ];
      const kwBtns = kwTiers.map((t) => {
        const cnt = filterCodesByActiveCabinV49("KW_RESONANCE", t.k, "ALL").length;
        const act = V49.subCond === t.k ? "active" : "";
        return `<button type="button" class="f-pill ${act}" style="${act ? "" : t.st}" title="${t.tip}" onclick="setSubCondFilterV49('KW_RESONANCE','${t.k}')">${t.lbl}(${cnt})</button>`;
      }).join("");
      const kwResBanner = kwResDay
        ? `<span class="v50-res-banner">🔥 共振日(高亮${kwClean}只≥2 · 2槽×50%满火力)</span>`
        : `<span class="f-pill" style="border-color:rgba(148,163,184,0.4);color:#94a3b8;cursor:default;">⚪ ${kwClean === 1 ? "孤立日(仅1只·轻仓试错)" : "防守日(高亮0只·观望)"}</span>`;
      r2.innerHTML = `
        <span class="sub-lbl" style="color:#6ee7b7;font-weight:800;">[🔑关键词共振超短·1~3天必清]</span>
        ${kwResBanner}
        <button type="button" class="f-pill ${V49.subCond === "NONE" ? "active" : ""}" onclick="setMasterFilterV49('KW_RESONANCE')">全部共振(${cntKwRes})</button>
        ${kwBtns}
        <button type="button" class="pill-btn gold-act" onclick="refreshSinglePoolV534('KW_RESONANCE')" style="margin-left:auto;border-color:rgba(52,211,153,0.65);color:#6ee7b7;">🔄刷新共振</button>
        <button type="button" class="pill-btn" onclick="openHistoryVerifyPageV534('KW_RESONANCE')" style="border-color:rgba(52,211,153,0.55);color:#6ee7b7;">📜回看本池历史</button>
      `;
      r2.style.display = "flex";
    } else if (V49.masterPool === "THREE_LINE") {
      const cntP2Sub = filterCodesByActiveCabinV49("THREE_LINE", "P2_GAP_K3", V49.threeLineCohort).length;
      const cntP3Sub = filterCodesByActiveCabinV49("THREE_LINE", "P4_QUAD_K3", V49.threeLineCohort).length;
      const histStrat3L = (V49.subCond === "P4_QUAD_K3") ? "P4_QUAD_K3" : "P2_GAP_K3";
      r2.innerHTML = `
        <span class="sub-lbl" style="color:var(--gold);font-weight:800;">[🎯P2+P3 方案A共振双核]</span>
        <button type="button" class="f-pill ${V49.subCond === "NONE" ? "active" : ""}" onclick="setMasterFilterV49('THREE_LINE')">全部P2+P3(${cnt3L})</button>
        <button type="button" class="f-pill ${V49.subCond === "P2_GAP_K3" ? "active" : ""}" onclick="setSubCondFilterV49('THREE_LINE','P2_GAP_K3')">🟢P2跳空双盾(${cntP2Sub})</button>
        <button type="button" class="f-pill ${V49.subCond === "P4_QUAD_K3" ? "active" : ""}" onclick="setSubCondFilterV49('THREE_LINE','P4_QUAD_K3')">🌱P3微盘双盾(${cntP3Sub})</button>
        <button type="button" class="pill-btn gold-act" onclick="refreshSinglePoolV534('THREE_LINE')" style="margin-left:auto;">🔄刷新P2/P3</button>
        <button type="button" class="pill-btn" onclick="openHistoryVerifyPageV534('${histStrat3L}')" style="border-color:rgba(52,211,153,0.55);color:#6ee7b7;">📜回看本池历史</button>
      `;
      r2.style.display = "flex";
    } else if (V49.masterPool === "AUCTION_DUAL") {
      const st = window.__SHADOW_ARENA_CACHE;
      const adObj = (st && st.auction_dual_core) || {};
      const sigD = adObj.signal_date || (st && st.last_date) || "--";
      const tiers = [
        { k: "ABOVE_CHAMP", lbl: "🔥水上冠军(+10%)", tip: "+1.5~+5.5% ｜ OOS 67.2%/PF3.24 ｜ Q4 84.0%", st: "border-color:rgba(248,207,92,0.55);color:var(--gold);" },
        { k: "ABOVE_ALLROUND", lbl: "🔥水上全能(SW3/T+1)", tip: "+1.5~+5.5% ｜ OOS 70.7%/PF2.35 ｜ Q4 81.6%", st: "border-color:rgba(251,146,60,0.55);color:#fdba74;" },
        { k: "UNDER_CHAMP", lbl: "🌊水下冠军/稳健", tip: "-7.0~-3.0% ｜ +10%/SW3 ｜ Q4 72.7~75.9%", st: "border-color:rgba(56,189,248,0.55);color:#7dd3fc;" },
        { k: "UNDER_RUNNER", lbl: "🌊水下亚军(+10%)", tip: "-7.0~-3.0% ｜ OOS 53.0%/PF1.67 ｜ Q4 71.2%", st: "border-color:rgba(45,212,191,0.52);color:#5eead4;" },
      ];
      const tBtns = tiers.map((t) => {
        const cnt = filterCodesByActiveCabinV49("AUCTION_DUAL", t.k, "ALL").length;
        const act = V49.subCond === t.k ? "active" : "";
        return `<button type="button" class="f-pill ${act}" style="${act ? "" : t.st}" title="${t.tip}" onclick="setSubCondFilterV49('AUCTION_DUAL','${t.k}')">${t.lbl}(${cnt})</button>`;
      }).join("");
      const actAllAd = (V49.subCond === "NONE") ? "active" : "";
      const _dcMeta = V49.auctionDualMeta || (STATE && STATE.auction_dual_core) || {};
      const _dcCleanCnt = Number(_dcMeta.clean_cnt ?? Object.values(V49.auctionDualMap || {}).filter(x => !x.is_gray).length);
      const _dcIsRes = Boolean(_dcMeta.is_multi_resonance || _dcCleanCnt >= 4);
      const _dcResHtml = _dcIsRes ? `<span class="v50-res-banner">🔥 多票共振日（OOS胜率80.5% · 高亮${_dcCleanCnt}只）</span>` : "";
      r2.innerHTML = `
        <span class="sub-lbl" style="color:var(--gold);font-weight:800;">[⚡09:25竞价双核·${esc(sigD)}]</span>
        ${_dcResHtml}
        <button type="button" class="f-pill ${actAllAd}" onclick="setMasterFilterV49('AUCTION_DUAL')">全部双核(${cntAucDual})</button>
        ${tBtns}
        <button type="button" class="pill-btn gold-act" onclick="refreshAuctionDualPoolV5125()" style="margin-left:auto;border-color:rgba(248,207,92,0.72);color:var(--gold);">${V49.auctionDualRefreshing ? "⏳刷新双核中…" : "🔄刷新竞价双核"}</button>
        <button type="button" class="pill-btn" onclick="openHistoryVerifyPageV534('AUCTION_DUAL')" style="border-color:rgba(52,211,153,0.55);color:#6ee7b7;">📜回看本池历史</button>
      `;
      r2.style.display = "flex";
    } else if (V49.masterPool === "SHADOW") {
      const st = window.__SHADOW_ARENA_CACHE;
      const allAccs = (st && Array.isArray(st.accounts)) ? st.accounts : [];
      const subBtns = allAccs.map((a, idx) => {
        const key = "SHD_" + idx;
        const cnt = filterCodesByActiveCabinV49("SHADOW", key, "ALL").length;
        const shortNm = String(a.name || key).split("(")[0].replace(/^[A-G]_/, "");
        const act = V49.subCond === key ? "active" : "";
        const isLive = a.mode === "live_paper";
        const isAvoid = a.mode === "avoid_alert";
        const roleTag = isLive ? "仅模拟·暂勿买" : (isAvoid ? "禁买·避雷" : "只看不买");
        const pillStyle = isAvoid
          ? (act ? "border-color:#f87171;background:rgba(239,68,68,0.28);color:#fecaca;" : "border-color:rgba(239,68,68,0.42);color:#fca5a5;")
          : (isLive
            ? (act ? "" : "border-color:rgba(248,207,92,0.5);color:var(--gold);")
            : "");
        return `<button type="button" class="f-pill ${act}" style="${pillStyle}" onclick="setSubCondFilterV49('SHADOW','${key}')">${esc(shortNm)}(${cnt} · ${roleTag})</button>`;
      }).join("");
      const actAllShd = (V49.subCond === "NONE") ? "active" : "";
      const lastD = (st && st.last_date) ? st.last_date : "--";
      r2.innerHTML = `
        <span class="sub-lbl" style="color:var(--gold);font-weight:800;">[🧪盈利影子·💥双击起爆·${esc(lastD)}]</span>
        <button type="button" class="f-pill ${actAllShd}" onclick="setMasterFilterV49('SHADOW')">全部盈利影子(${cntShadow})</button>
        ${subBtns}
        <button type="button" class="pill-btn gold-act" onclick="openShadowArenaModalV513('rank')">📊 盈利影子模拟&避雷统计</button>
      `;
      r2.style.display = "flex";
    } else if (V49.masterPool === "DARK_INFLOW") {
      syncSafePoolsFromStateV515();
      const cntDiAll = filterCodesByActiveCabinV49("DARK_INFLOW", "NONE", "ALL").length;
      const cntDiUw = filterCodesByActiveCabinV49("DARK_INFLOW", "UNDERWATER", "ALL").length;
      const cntDiFr = filterCodesByActiveCabinV49("DARK_INFLOW", "FLAT_RED", "ALL").length;
      const cutCnt = Number(V49.darkFilteredOutCnt || 0);
      const obsCnt = (typeof getDarkObsLedgerV5111 === "function") ? getDarkObsLedgerV5111().length : 0;
      r2.innerHTML = `
        <span class="sub-lbl" style="color:#7dd3fc;font-weight:800;">[🧲暗吸双轨·6年牛熊提纯]</span>
        <button type="button" class="f-pill ${V49.subCond === "NONE" ? "active" : ""}" onclick="setMasterFilterV49('DARK_INFLOW')">合格(${cntDiAll})</button>
        <button type="button" class="f-pill ${V49.subCond === "UNDERWATER" ? "active" : ""}" style="${V49.subCond === "UNDERWATER" ? "" : "border-color:rgba(14,165,233,0.55);color:#7dd3fc;"}" onclick="setSubCondFilterV49('DARK_INFLOW','UNDERWATER')">💎A深水-7~-3%(${cntDiUw})</button>
        <button type="button" class="f-pill ${V49.subCond === "FLAT_RED" ? "active" : ""}" style="${V49.subCond === "FLAT_RED" ? "" : "border-color:rgba(34,197,94,0.55);color:#86efac;"}" onclick="setSubCondFilterV49('DARK_INFLOW','FLAT_RED')">🟢B中阳明洗暗吸(${cntDiFr})</button>
        <button type="button" class="pill-btn gold-act" onclick="scanDarkInflowLiveV517(true)" style="margin-left:auto;border-color:rgba(14,165,233,0.7);color:#7dd3fc;">${V49.darkScanning ? "⏳正在扫描全主板…" : "📡重扫水下暗吸"}</button>
        <button type="button" class="pill-btn" onclick="openHistoryVerifyPageV534('DARK_INFLOW')" style="border-color:rgba(52,211,153,0.55);color:#6ee7b7;">📜回看本池历史</button>
        <button type="button" class="pill-btn gold-act" onclick="openDarkObsModalV5111()" style="border-color:rgba(248,207,92,0.72);color:#fde68a;">📊 次日观察池(${obsCnt})</button>
        ${cutCnt > 0 ? `<span style="font-size:10.5px;color:var(--txt-3);padding:2px 6px;">🛡️已自动筛掉 ${cutCnt} 只预警/低分票</span>` : ""}
      `;
      r2.style.display = "flex";
    } else if (V49.masterPool === "HOLD") { r2.innerHTML = `<span class="sub-lbl" style="color:#fca5a5;font-weight:900;">[💰我的实盘持仓管理 · 共 ${cntHold} 只]</span><button type="button" class="f-pill active" style="background:var(--gold-grad);color:var(--gold-on);font-weight:900;" onclick="openAddHoldingModalV564(event)">➕ 录入新持仓</button><button type="button" class="f-pill" onclick="openLedgerDrawer('journal')" style="border-color:rgba(56,189,248,0.55);color:#7dd3fc;">📒 实盘账本与交割</button><button type="button" class="pill-btn gold-act" onclick="refreshSinglePoolV534('HOLD')" style="margin-left:auto;">🔄 刷新持仓行情</button>`; r2.style.display = "flex"; } else {
      r2.innerHTML = "";
      r2.style.display = "none";
    }
  }
  if (r4) { r4.innerHTML = ""; r4.style.display = "none"; }
  if (r3) {
    if (V49.masterPool === "HUNTER") {
      const subHunt = ["H_CHASE_MAINLINE_LIGHT", "H_CHASE_DIP_REBOUND", "H_CHASE_1B_LIGHT", "H_WARM_DEEP_SUP_SUCK", "H_FIRST_ZT_MA5_DIP"].map((k) => {
        const b = HUNTER_6Y_BENCHMARKS_SSOT[k];
        if (!b) return "";
        const n = filterCodesByActiveCabinV49("HUNTER", k, "ALL").length;
        const act = V49.subCond === k ? "active" : "";
        const subMeta = k.startsWith("H_CHASE_") ? `OOS${b.oosWin}%·SW2` : (k === "H_WARM_DEEP_SUP_SUCK" ? "S级·SW3" : "辅助观察");
        return `<button type="button" class="f-pill ${act}" onclick="setSubCondFilterV49('HUNTER','${k}')">${b.shortCn}(${n}) <span class="wr-sub">${subMeta}</span></button>`;
      }).join("");
      const actHuntAll = (V49.subCond === "NONE") ? "active" : "";
      r3.style.display = "flex";
      r3.innerHTML = `<span class="fc-grp-tag">[👑6年实证严苛追击&深水]</span>${subHunt}<button type="button" class="f-pill ${actHuntAll}" id="btnHunterSummaryTag" onclick="setMasterFilterV49('HUNTER')">全部(${cntHunt})</button><button type="button" class="pill-btn gold-act" id="btnManualHunterScan" onclick="scanHunterTodayRetroV49(true)" style="margin-left:auto;">${scanTxt}</button><button type="button" class="pill-btn" onclick="openHistoryVerifyPageV534('CHASE_STRICT')" style="border-color:rgba(52,211,153,0.55);color:#6ee7b7;">📜回看本池历史</button>`;
    } else {
      r3.innerHTML = "";
      r3.style.display = "none";
    }
  }
  const clrBtn = document.getElementById("btnClearDiagPool");
  if (clrBtn) clrBtn.style.display = (V49.masterPool === "DIAG" && cntDiag > 0) ? "inline-block" : "none";

  // 云端 6 年全维度实证精简 6 卡（仅剔除云端V52.6B+本地7年双重证实亏钱的 P1首板 与 独立浅水金矿[基因已并入P3]，完整保留全部双段正期望主战卡）
  const gridEl = document.getElementById("v50StrategyCardsGrid");
  if (gridEl) {
    const cntP2 = filterCodesByActiveCabinV49("THREE_LINE", "P2_GAP_K3", V49.threeLineCohort).length;
    const cntP3 = filterCodesByActiveCabinV49("THREE_LINE", "P4_QUAD_K3", V49.threeLineCohort).length;
    const cntPlanA = filterCodesByActiveCabinV49("THREE_LINE", "NONE", V49.threeLineCohort).length;
    const cntDeepSup = filterCodesByActiveCabinV49("HUNTER", "H_WARM_DEEP_SUP_SUCK", V49.threeLineCohort).length;
    const resTagP23 = cntPlanA >= 2 ? `🔥共振日(${cntPlanA}只≥2)` : (cntPlanA === 1 ? `⚪孤立日(1只·慎)` : `⚪0只观望`);
    const cards = [
      (() => {
        const _km = V49.kwResonanceMeta || (STATE && STATE.kw_resonance_meta) || {};
        const _kVals = Object.values(V49.kwResonanceMap || {});
        const _kCnt = _kVals.length;
        const _kClean = _kVals.filter(x => !evalLivePoolDefenseV568(x, null, "KW").isDef).length;
        const _kRes = Boolean(_km.is_resonance_day || _kClean >= 2);
        const _kStat = _kRes
          ? `🔥共振日(${_kClean}只≥2·2槽50%) · 马前炮6年+162%/均持1.8天`
          : `马前炮6年+162%/胜66~80% · 高亮${_kClean}/灰${Math.max(0, _kCnt - _kClean)}`;
        return { m: "KW_RESONANCE", s: "NONE", rKey: "KW_RESONANCE", dot: "#34d399", tierBadge: "🏆主力层", tierTone: "main", act: V49.masterPool === "KW_RESONANCE", ttl: "🔑 关键词共振 · 真低开提纯", cnt: _kCnt, rule: "真低开[-5.0~-1.5%] + Db≤0.8 + 上影≤35% + MA5/中小盘独立牛", stat: "6年双段实证: IS 92.1% · OOS 94.1% · 60天100%" };
      })(),
      { m: "THREE_LINE", s: "P2_GAP_K3", rKey: "P2_GAP_K3", dot: "#f59e0b", tierBadge: "🏆主力层", tierTone: "main", act: V49.masterPool === "THREE_LINE" && V49.subCond === "P2_GAP_K3", ttl: "🟢 P2 · 极品跳空双盾", cnt: cntP2, rule: "强市[-3.5~+1.0%]/普市[-3.5~-0.3%] · Db≤1.0 · MA5/中小盘独立牛", stat: `6年OOS 86.4%/PF34.6 · ${resTagP23}` },
      { m: "THREE_LINE", s: "P4_QUAD_K3", rKey: "P4_QUAD_K3", dot: "#a855f7", tierBadge: "🏆主力层", tierTone: "main", act: V49.masterPool === "THREE_LINE" && V49.subCond === "P4_QUAD_K3", ttl: "🌱 P3 · 极品微盘双盾", cnt: cntP3, rule: "强市[-3.5~+1.0%]/普市[-3.5~-0.3%] · ≤25亿 · Db≤1.0 · 独立牛豁免", stat: `6年OOS 87.5%/PF8.1 · 60天86.7% · ${resTagP23}` },
      (() => {
        const _adMap = V49.auctionDualMap || {};
        const _adVals = Object.values(_adMap);
        const _adCnt = _adVals.length;
        const _dcMeta = V49.auctionDualMeta || (STATE && STATE.auction_dual_core) || {};
        const _cleanCnt = Number(_dcMeta.clean_cnt ?? _adVals.filter(x => !x.is_gray).length);
        const _isRes = Boolean(_dcMeta.is_multi_resonance || _cleanCnt >= 4);
        const _statTxt = _isRes
          ? `🔥 多票共振日 · 强市[-7~+1.5%]+极阴转极阳(OOS 82.6%/PF7.9)`
          : `6年水下OOS 82.6%/PF7.91/大面9.3% · 亮${_cleanCnt}/灰${Math.max(0, _adCnt - _cleanCnt)}`;
        return { m: "AUCTION_DUAL", s: "NONE", rKey: "AUCTION_DUAL", dot: "#f59e0b", tierBadge: "🏆主力层", tierTone: "main", act: V49.masterPool === "AUCTION_DUAL", ttl: "⚡ 09:25 竞价双核(6年冠军)", cnt: _adCnt, rule: "水下强市[-7~+1.5%]/普市[-7~-3%] + 上影≤35% + 极阴转极阳解冻", stat: _statTxt };
      })(),
      { m: "HUNTER", s: "NONE", rKey: "HUNTER", dot: "#eab308", tierBadge: "🏆主力层", tierTone: "main", act: V49.masterPool === "HUNTER", ttl: "👑 盘中严苛追击 & 深水猎手", cnt: filterCodesByActiveCabinV49("HUNTER", "NONE", V49.threeLineCohort).length, rule: "广度≥50%+09:25≥35%+主线≥1+小盘≥-0.5% · 支持手机实时扫池", stat: "6年OOS 86.3%/PF14.1/大面3.5% · 留半不封顶滚大肉" },
      (() => {
        const _anOnlyCodes = filterCodesByActiveCabinV49("ANTI_NUKE_LONGLEG", "AN_ANTI_NUKE", "ALL");
        const _anOnlyClean = _anOnlyCodes.filter(c => !(V49.antiNukeLongLegMap[c] && evalLivePoolDefenseV568(V49.antiNukeLongLegMap[c], null, "AN").isDef)).length;
        return { m: "ANTI_NUKE_LONGLEG", s: "AN_ANTI_NUKE", rKey: "AN_ANTI_NUKE", dot: "#f97316", tierBadge: "🏆主力层", tierTone: "main", act: V49.masterPool === "ANTI_NUKE_LONGLEG" && V49.subCond === "AN_ANTI_NUKE", ttl: "💥 09:25 急跌反核", cnt: _anOnlyCodes.length, rule: "强市[-5~+1%]/普市[-5~-1.5%] + 上影≤35% + 极阴转极阳解冻", stat: `6年OOS 91.2%/PF19.0/大肉37.4% · 亮${_anOnlyClean}/灰${Math.max(0, _anOnlyCodes.length - _anOnlyClean)}` };
      })(),
      (() => {
        const _llOnlyCodes = filterCodesByActiveCabinV49("ANTI_NUKE_LONGLEG", "LL_LONG_LEG", "ALL");
        const _llOnlyClean = _llOnlyCodes.filter(c => !(V49.antiNukeLongLegMap[c] && evalLivePoolDefenseV568(V49.antiNukeLongLegMap[c], null, "AN").isDef)).length;
        return { m: "ANTI_NUKE_LONGLEG", s: "LL_LONG_LEG", rKey: "LL_LONG_LEG", dot: "#fbbf24", tierBadge: "🏆主力层", tierTone: "main", act: V49.masterPool === "ANTI_NUKE_LONGLEG" && V49.subCond === "LL_LONG_LEG", ttl: "🦵 09:25 低吸大长腿", cnt: _llOnlyCodes.length, rule: "近10日大阳+回撤(-18~-1.5%)+承接下影≥25% · Db≤0.8", stat: `6年IS 93.3%/OOS 86.4%/PF4.2 · 亮${_llOnlyClean}/灰${Math.max(0, _llOnlyCodes.length - _llOnlyClean)}` };
      })(),
      (() => {
        const _x401Cnt = (typeof getXushi401HitCountV5839 === "function") ? getXushi401HitCountV5839() : "⚡";
        return { m: "XUSHI_401", s: "NONE", rKey: "XUSHI_401", dot: "#f59e0b", tierBadge: "🎯次日高抛", tierTone: "main", act: V49.masterPool === "XUSHI_401", ttl: "🎯 尾盘黄金狙击(次日高抛)", cnt: _x401Cnt, rule: "每日最多5只精品 · P1买红真空大中盘 → P2~P4买绿低吸 · 自动踢灰卡与死卖墙", stat: "14:45尾盘买 · 次日挂+1.5%高抛(P4挂+1.0%)" };
      })(),
      (() => {
        const holdUrgCnt = cntHold > 0
          ? Object.keys(V49.holdingsMap || {}).filter((c) => {
              const hh = V49.holdingsMap[c];
              if (!hh || hh.sold) return false;
              const hg = evalHoldingGuardV278(c, hh, V49.liveQt[c] || {}, findRowByCodeV49(c));
              return Boolean(hg && (hg.level === "URGENT_SELL" || String(hg.level || "").includes("PROFIT") || hg.level === "WARN_FLOW"));
            }).length
          : 0;
        return { m: "HOLD", s: "NONE", rKey: "HOLD", dot: "#ef4444", tierBadge: "💼实盘仓", tierTone: "hold", act: V49.masterPool === "HOLD", ttl: "💰 我手里的股票(最多2~3只)", cnt: cntHold, rule: "🔥留半不封顶 · +4%卖半抬保本 · 余半涨停不卖(回撤4.5%/反核&水下6.5%)", stat: `${holdUrgCnt > 0 ? `🚨 ${holdUrgCnt}只触预警` : "🛡️ 全部在安全区内"}` };
      })()
    ];
    const laneF = V49.staticLaneFilterV5828 || "ALL";
    const laneBarHtml = `<div class="v5828-lane-bar" style="grid-column:1/-1;">
      <button type="button" class="v5828-lp ${laneF === "ALL" ? "on" : ""}" onclick="setStaticLaneFilterV5828('ALL')">全部 9 池</button>
      <button type="button" class="v5828-lp am ${laneF === "lane-am" ? "on" : ""}" onclick="setStaticLaneFilterV5828('lane-am')">🌅 明早09:25 (6)</button>
      <button type="button" class="v5828-lp pm ${laneF === "lane-pm" ? "on" : ""}" onclick="setStaticLaneFilterV5828('lane-pm')">🌇 今日14:50 (1)</button>
      <button type="button" class="v5828-lp lv ${laneF === "lane-lv" ? "on" : ""}" onclick="setStaticLaneFilterV5828('lane-lv')">⚡ 盘中&持仓 (2)</button>
    </div>`;
    gridEl.innerHTML = laneBarHtml + cards.map(cd => {
      const tbSt = cd.tierTone === "main"
        ? "background:rgba(248,207,92,0.16);color:#fde68a;border:1px solid rgba(248,207,92,0.45);"
        : (cd.tierTone === "obs"
          ? "background:rgba(56,189,248,0.14);color:#7dd3fc;border:1px solid rgba(56,189,248,0.42);"
          : "background:rgba(239,68,68,0.14);color:#fca5a5;border:1px solid rgba(239,68,68,0.42);");
      const tbHtml = cd.tierBadge ? `<span style="font-size:9.6px;font-weight:800;padding:1px 5px;border-radius:99px;white-space:nowrap;${tbSt}">${cd.tierBadge}</span>` : "";
      const isThisRef = Boolean(V49.singleRefreshingKey === cd.rKey || (cd.rKey === "DARK_INFLOW" && V49.darkScanning) || (cd.rKey === "HUNTER" && V49.hunterScanning) || (cd.rKey === "AUCTION_DUAL" && V49.auctionDualRefreshing));
      const isPmPool = (cd.m === "XUSHI_TAIL" || cd.m === "DARK_INFLOW" || cd.m === "XUSHI_401");
      const isHoldPool = (cd.m === "HOLD");
      const isLivePool = (cd.m === "HUNTER");
      const laneCls = isHoldPool ? "lane-hd" : (isLivePool ? "lane-lv" : (isPmPool ? "lane-pm" : "lane-am"));
      const laneMatch = (laneF === "ALL") || (laneF === laneCls) || (laneF === "lane-lv" && (laneCls === "lane-lv" || laneCls === "lane-hd"));
      if (!laneMatch) return "";
      const whenLbl = isHoldPool ? "💼安全护航" : (isLivePool ? "⚡盘中联动" : (isPmPool ? "🌇今日14:50" : "🌅明早09:25"));
      const linkLbl = isHoldPool ? "最高优先" : (isLivePool ? "双向共振" : (isPmPool ? "尾盘潜伏" : (cd.m === "KW_RESONANCE" || cd.m === "AUCTION_DUAL" ? "→P0王炸" : "→3秒VIP")));
      const hitCls = Number(cd.cnt || 0) > 0 ? "v5827-has-hit" : "v5827-is-empty";
      const refBtnHtml = isHoldPool ? `<button type="button" onclick="openAddHoldingModalV564(event)" title="直接录入一笔实盘持仓" class="v5827-mini-btn add">➕</button>` : "";
      return `
      <div class="v50-scard v5827-scard ${laneCls} ${hitCls} ${cd.act ? "active" : ""}" title="${esc(cd.rule)} | ${esc(cd.stat)}" onclick="${cd.s !== "NONE" ? `setSubCondFilterV49('${cd.m}','${cd.s}')` : `setMasterFilterV49('${cd.m}')`}">
        <div class="v5827-sc-top">
          <span class="v5827-sc-nm">${cd.ttl}</span>
          <span style="display:inline-flex;align-items:center;gap:4px;flex-shrink:0;">
            ${refBtnHtml}
            <span class="v5827-sc-cnt">${cd.cnt}</span>
          </span>
        </div>
        <div class="v5827-sc-sub">
          <span class="v5827-when ${laneCls}">${whenLbl}</span>
          <span class="v5827-link">${linkLbl}</span>
        </div>
      </div>
    `;
    }).join("");
  }
}

let _tabSwitchRafV5118 = 0;
function setStaticLaneFilterV5828(lane) {
  V49.staticLaneFilterV5828 = lane || "ALL";
  if (typeof renderFilterCabinCountsV49 === "function") renderFilterCabinCountsV49();
}
function _scheduleTabRenderV5118() {
  if (_tabSwitchRafV5118) cancelAnimationFrame(_tabSwitchRafV5118);
  _tabSwitchRafV5118 = requestAnimationFrame(() => {
    _tabSwitchRafV5118 = 0;
    try { renderFilterCabinCountsV49(); } catch (e) { console.warn("[V51.25] renderFilterCabinCountsV49 err:", e); }
    try { renderLeftPoolCardsV49(true); } catch (e) { console.warn("[V51.25] renderLeftPoolCardsV49 err:", e); }
  });
}

function setMasterFilterV49(mKey) {
  V49.masterPool = mKey;
  V49.subCond = "NONE";
  _scheduleTabRenderV5118();
}

function setSubCondFilterV49(parentMaster, sKey) {
  if (V49.subCond === sKey) {
    V49.subCond = "NONE";
  } else {
    V49.masterPool = parentMaster;
    V49.subCond = sKey;
  }
  _scheduleTabRenderV5118();
}

function setPoolSortV49(mode) {
  V49.sortMode = mode || "SMART";
  renderLeftPoolCardsV49(false);
}

function clearDiagPoolV49() {
  V49.diagMap = {};
  try { localStorage.removeItem(KEY_DIAG_CODES); } catch (_) {}
  renderFilterCabinCountsV49();
  renderLeftPoolCardsV49(true);
  showToast("🧹 已清空临时新诊池", "info", 1800);
}

function toggleStarFromCardV50(ev, code) {
  if (ev) ev.stopPropagation();
  const c = normalizeCode6(code);
  if (!c) return;
  const bj = getBjNow();
  if (V49.starSet.has(c)) {
    V49.starSet.delete(c);
    if (!V49.unstarredTombs) V49.unstarredTombs = {};
    V49.unstarredTombs[c] = Date.now();
    showToast(`已从⭐自选移出 ${c}`, "info", 1800);
  } else {
    V49.starSet.add(c);
    saveStockNameCacheV51(c, getStockDisplayNameV51(c), getStockDisplayIndV51(c));
    if (V49.unstarredTombs) delete V49.unstarredTombs[c];
    if (V49.permDeletedSet) V49.permDeletedSet.delete(c);
    if (V49.dismissedTodaySet) {
      V49.dismissedTodaySet.delete(c);
      try { localStorage.setItem(`DWL_V50_DISMISSED_${bj.ymd}`, JSON.stringify(Array.from(V49.dismissedTodaySet))); } catch (_) {}
    }
    showToast(`⭐ 已加入长期自选池 ${c}`, "info", 1800);
  }
  try {
    localStorage.setItem(KEY_STAR_CODES, JSON.stringify(Array.from(V49.starSet)));
    localStorage.setItem(KEY_UNSTAR_TOMBS_V50, JSON.stringify(V49.unstarredTombs || {}));
    localStorage.setItem(KEY_PERM_DEL_V50, JSON.stringify(Array.from(V49.permDeletedSet || [])));
  } catch (_) {}
  renderFilterCabinCountsV49();
  renderLeftPoolCardsV49(false);
  if (V49.focusCode === c) refreshRightCabinLiveHeaderAndOb5V49();
}

function quickBuyStockFromCardV50(ev, code) {
  if (ev) ev.stopPropagation();
  const c = normalizeCode6(code);
  if (!c) return;
  openHoldEditModalForCurrent(c);
}

function copyCodeRawV50(code) {
  const c = normalizeCode6(code);
  if (!c) return false;
  let ok = false;
  try {
    const ta = document.createElement("textarea");
    ta.value = c;
    ta.style.position = "fixed";
    ta.style.left = "-9999px";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    if (typeof ta.focus === "function") ta.focus();
    if (typeof ta.select === "function") ta.select();
    if (typeof document.execCommand === "function") ok = Boolean(document.execCommand("copy"));
    if (typeof document.body.removeChild === "function") document.body.removeChild(ta);
  } catch (_) {}
  try {
    if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
      navigator.clipboard.writeText(c).catch(() => {});
      ok = true;
    }
  } catch (_) {}
  return ok;
}

function openBrokerAppWithCodeV50(ev, code, broker) {
  if (ev && typeof ev.stopPropagation === "function") ev.stopPropagation();
  const c = normalizeCode6(code);
  if (!c) return;
  copyCodeRawV50(c);
  const lbl = broker === "tdx" ? "通达信" : "同花顺";
  const isMob = /Android|iPhone|iPad|Mobile/i.test((navigator && navigator.userAgent) || "");
  if (isMob) {
    if (typeof showToast === "function") showToast(`📋 已复制 ${c}，正在拉起${lbl}（打开后直接粘贴下单）`, "info", 2800);
    const scheme = broker === "tdx" ? `tdx://stock?code=${c}` : `amihexin://stock?code=${c}`;
    setTimeout(() => {
      try {
        const a = document.createElement("a");
        a.href = scheme;
        a.style.display = "none";
        document.body.appendChild(a);
        if (typeof a.click === "function") a.click();
        if (typeof document.body.removeChild === "function") document.body.removeChild(a);
      } catch (_) {
        try { window.location.href = scheme; } catch (__) {}
      }
    }, 120);
  } else {
    if (typeof showToast === "function") showToast(`📋 已复制代码 ${c}，切到电脑端${lbl}直接 Ctrl+V 即可下单`, "info", 2800);
  }
}

function openRiskAuditDetailModalV50(ev, code) {
  if (ev && typeof ev.stopPropagation === "function") ev.stopPropagation();
  const c = normalizeCode6(code);
  if (!c) return;
  const row = findRowByCodeV49(c) || {};
  const qt = V49.liveQt[c] || {};
  const anc = ANCHOR_MAP[c] || {};
  const sc = computeUnifiedScore100(c);
  const uv = evalUnifiedBuyVerdictV51(c);
  const chip = uv.chip;
  const isHold = Boolean(V49.holdingsMap[c] && !V49.holdingsMap[c].sold);
  const nm = getStockDisplayNameV51(c, row, qt, anc);

  const distRes = chip.distResPct;
  const g60 = chip.g60;
  const ov05 = chip.ov05;
  const scr = chip.scr;
  const amt20 = chip.amt20;
  const outerR = uv.outerR;
  const calDarkW = uv.calDarkW;

  const metricDetailFor = (label) => {
    if (label.includes("定增解禁")) return String(row.black_swan || (row.bad_red_reasons || []).join("、") || "未检出立案/退市/巨额解禁");
    if (label.includes("高位退潮飞刀")) return `60日涨幅 ${g60.toFixed(1)}%（阈值<45%）`;
    if (label.includes("暗盘分歧")) return `校准暗盘 ${calDarkW >= 0 ? "+" : ""}${Math.round(calDarkW)}万 · 外盘 ${outerR.toFixed(1)}%（仅参考，不硬拦截）`;
    if (label.includes("头顶重套")) return `近0~5%套牢 ${ov05 < 99 ? ov05.toFixed(1) + "%" : "--"}（${chip.ovSource}） · 距首压 ${distRes >= 0 ? "+" : ""}${distRes.toFixed(1)}%（${chip.resPx > 0 ? chip.resPx.toFixed(2) + "元" : "--"}）`;
    if (label.includes("二连板")) return isPromoted2B(row) ? "已晋级2连板，按纯首板规则隔离" : "非2连板越界";
    if (label.includes("ST")) return /ST|\*ST/i.test(nm) ? "ST/退市风险警示" : "正常主板非ST";
    if (label.includes("财报业绩")) return row.is_loss ? "最新财报亏损（仅扣2分提醒，不误杀）" : "未见亏损标记";
    if (label.includes("筹码发散")) return `SCR ${scr > 0 ? scr.toFixed(1) : "--"}（阈值<=22）`;
    if (label.includes("交投清淡")) return `20日均额 ${amt20 > 0 ? Math.round(amt20) + "万" : "--"}（阈值>=6000万）`;
    return "";
  };

  const badRows = [];
  const okRows = [];
  // V51 SSOT 唯一裁判官：严禁再因 hRec 残留直接跳过拦截！
  if (!isHold) {
    if (uv.failReasons && uv.failReasons.length > 0) {
      uv.failReasons.forEach((fr) => {
        badRows.push(`<div class="audit-row-item bad"><div><b>🚫 ${esc(fr.label)}</b> <span class="v51-src-pill ${fr.verifiedTag === "6年实证" ? "s6y" : "stape"}">${esc(fr.verifiedTag)}</span><div style="color:var(--txt-2);font-size:10.8px;margin-top:2px;">当前：<b>${esc(fr.curVal)}</b> ｜ 门槛：${esc(fr.ruleVal)}</div></div><span style="color:#fca5a5;font-weight:900;white-space:nowrap;">拦截</span></div>`);
      });
    } else if (uv.verdictTone === "ban") {
      badRows.push(`<div class="audit-row-item bad"><div><b>${esc(uv.verdictBadge || "⛔ 命中风控禁买")}</b><div style="color:var(--txt-2);font-size:10.8px;margin-top:2px;">${esc(uv.verdictSummary || "命中风控排雷拦截，严禁买入")}</div></div><span style="color:#fca5a5;font-weight:900;white-space:nowrap;">禁买</span></div>`);
    } else if (uv.canBuyNow) {
      okRows.push(`<div class="audit-row-item ok"><div><b>🟢 买点符合条件 · ${esc(uv.verdictBadge)}</b><div style="color:var(--txt-2);font-size:10.8px;margin-top:2px;">${esc(uv.verdictSummary)}</div></div><span style="color:var(--dn);font-weight:900;white-space:nowrap;">通过</span></div>`);
    } else if (uv.verdictTone === "lock") {
      okRows.push(`<div class="audit-row-item warn"><div><b>🔒 ${esc(uv.verdictBadge)}（未到买窗）</b><div style="color:var(--txt-2);font-size:10.8px;margin-top:2px;">${esc(uv.verdictSummary)}</div></div><span style="color:#fde68a;font-weight:900;white-space:nowrap;">待窗</span></div>`);
    } else {
      okRows.push(`<div class="audit-row-item warn"><div><b>${esc(uv.verdictBadge)}</b><div style="color:var(--txt-2);font-size:10.8px;margin-top:2px;">${esc(uv.verdictSummary)}</div></div><span style="color:#fde68a;font-weight:900;white-space:nowrap;">观察</span></div>`);
    }
    (uv.passItems || []).forEach((pi) => {
      okRows.push(`<div class="audit-row-item ok"><div><b>✅ ${esc(pi.label)}</b> <span class="v51-src-pill ${pi.verifiedTag === "6年实证" ? "s6y" : "stape"}">${esc(pi.verifiedTag)}</span><div style="color:var(--txt-3);font-size:10.6px;margin-top:1px;">当前：${esc(pi.curVal)} ｜ 门槛：${esc(pi.ruleVal)}</div></div><span style="color:var(--dn);font-weight:900;white-space:nowrap;">达标</span></div>`);
    });
  }

  (sc.risks9 || []).forEach((rk) => {
    const det = metricDetailFor(rk.label);
    if (rk.hit) {
      const cls = rk.level === "red" ? "bad" : "warn";
      const badgeTxt = rk.level === "red" ? "🚨硬排雷" : "⚠️仅提醒";
      const badgeCol = rk.level === "red" ? "#fca5a5" : "#fde68a";
      badRows.push(`<div class="audit-row-item ${cls}"><div><b>${esc(rk.label)}</b><div style="color:var(--txt-2);font-size:10.8px;margin-top:2px;">${esc(det)}</div></div><span style="color:${badgeCol};font-weight:900;white-space:nowrap;">${badgeTxt}</span></div>`);
    } else {
      okRows.push(`<div class="audit-row-item ok"><div><b>✅ ${esc(rk.label.replace(/^⚠️/, ""))}</b><div style="color:var(--txt-3);font-size:10.6px;margin-top:1px;">${esc(det)}</div></div><span style="color:var(--dn);font-weight:900;white-space:nowrap;">安全</span></div>`);
    }
  });

  const titleEl = document.getElementById("riskAuditModalTitle");
  if (titleEl) {
    const _ttlSuffix = (!isHold && (uv.verdictTone === "ban" || badRows.length > 0))
      ? `⛔ 触发排雷拦截(${badRows.length}项)`
      : `${sc.score}分`;
    titleEl.textContent = `🔍 ${nm} (${c}) 排雷与买点合规明细 · ${_ttlSuffix}`;
  }
  const bodyEl = document.getElementById("riskAuditModalBody");
  if (bodyEl) {
    bodyEl.innerHTML = `
      <div class="audit-sec-box">
        <div style="font-weight:900;color:#fca5a5;">❌ 未通过 / 触发排雷提醒（${badRows.length} 项）</div>
        ${badRows.length ? badRows.join("") : '<div class="audit-row-item ok"><div>✅ 当前无排雷拦截或硬禁买项</div></div>'}
      </div>
      <div class="audit-sec-box">
        <div style="font-weight:900;color:var(--dn);">✅ 已通过的排雷与选股条件（${okRows.length} 项）</div>
        ${okRows.join("")}
      </div>
      <div style="font-size:10.6px;color:var(--txt-3);line-height:1.45;">
        注：标「6年实证」为 2021~2026 全主板样本内外回测验证红线；标「盘口防坑」为实时均线/开盘/换手/外盘防诱多辅助（非日K回测）；「⚠️仅提醒」项不硬杀。
      </div>
    `;
  }
  const footEl = document.getElementById("riskAuditModalFoot");
  if (footEl) {
    footEl.innerHTML = `
      <button type="button" class="card-act-btn broker-ths" style="flex:1;padding:6px 10px;" onclick="openBrokerAppWithCodeV50(event,'${c}','ths')">📈 复制并去同花顺下单</button>
      <button type="button" class="card-act-btn broker-tdx" style="flex:1;padding:6px 10px;" onclick="openBrokerAppWithCodeV50(event,'${c}','tdx')">💹 复制并去通达信下单</button>
      <button type="button" class="btn btn-gold" style="padding:6px 12px;" onclick="closeModal('riskAuditDetailModal');selectFocusStockV49('${c}',true);">进完整详情页 ›</button>
    `;
  }
  const modal = document.getElementById("riskAuditDetailModal");
  if (modal) modal.classList.add("show");
}

function openResWallDetailV521(ev, code) {
  if (ev && typeof ev.stopPropagation === "function") ev.stopPropagation();
  const c = normalizeCode6(code);
  if (!c) return;
  const row = findRowByCodeV49(c) || {};
  const qt = V49.liveQt[c] || {};
  const anc = ANCHOR_MAP[c] || {};
  const chip = getUnifiedChipAndResV51(c);
  const v521 = getV521VacuumReswallSsot();
  const nm = getStockDisplayNameV51(c, row, qt, anc);
  const srcs = (chip.res1Sources && chip.res1Sources.length) ? chip.res1Sources : [chip.res1Type || "第一有效阻力墙"];
  const titleEl = document.getElementById("riskAuditModalTitle");
  if (titleEl) titleEl.textContent = `📊 ${nm} (${c}) 筹码白话说明（好不好拉 & 有没有底）`;
  const bodyEl = document.getElementById("riskAuditModalBody");
  if (bodyEl) {
    const _dbCls = chip.dBreakIsIron ? "bad" : (chip.ov05 <= 5.0 || chip.isTrueVacuum ? "ok" : "warn");
    const _supCls = chip.sup1Px > 0 ? "ok" : "warn";
    const _spaceAdvice = chip.dBreakIsIron
      ? "现价上方 0~5% 贴身套牢盘 ≥24% 且距第一道压力墙不足 3.5%，一拉即遇密集解套砸盘，系统已自动硬拦截禁买。"
      : (chip.isTrueVacuum
        ? "上方距第一道有效压力墙 ≥12%（真真空无墙），拉升通道干净，回踩买带或突破起爆时盈亏比最佳。"
        : (chip.ov05 <= 5.0
          ? "贴身 0~5% 套牢盘 ≤5%（6年验证轻套甜区），抛压很轻，结合实时五档卖压与大盘广度按纪律执行即可。"
          : "上方存在中度套牢筹码，拉升至第一道压力墙附近容易遇阻震荡，注意按墙前/卖半纪律锁定利润。"));
    bodyEl.innerHTML = `
      <div class="audit-sec-box">
        <div style="font-weight:900;color:var(--gold);">① 上方贴身套牢重不重？（6年可成交实证口径）</div>
        <div class="audit-row-item ${_dbCls}">
          <div>
            <b>${esc(chip.dBreakPlain || chip.dBreakGrade)}（近0~5%套牢 ${chip.ov05.toFixed(1)}%）</b>
            <div style="color:var(--txt-3);font-size:10.8px;margin-top:2px;">
              贴身0~5%浅套 <b>${chip.ov05.toFixed(1)}%</b> ｜ 再往上5~10%套牢 <b>${(chip.ov510 || 0).toFixed(1)}%</b> ｜ 近5日均换手 <b>${(chip.ma5Turn || 0).toFixed(1)}%</b>。<br/>
              标准：≤5%=🟢轻套甜区 ｜ 5~12%=🟡中度阻力 ｜ &gt;12%=🟠上方偏重 ｜ <b>≥24%且距首压&lt;3.5%=🔴贴身巨量套牢墙(系统禁买)</b>。
            </div>
          </div>
        </div>
        <div style="font-weight:900;color:var(--gold);margin-top:6px;">② 上方压力墙在哪？（涨到哪容易遇阻回落）</div>
        <div class="audit-row-item ok">
          <div><b>第一道压力墙</b><div style="color:var(--txt-3);font-size:10.8px;">来源：${esc(srcs.join(" + "))}（涨到这里最先遇到解套盘）</div></div>
          <span style="color:#fdba74;font-weight:900;">${chip.resPx > 0 ? chip.resPx.toFixed(2) + "元" : "--"} (${chip.distResPct >= 0 ? "+" : ""}${chip.distResPct.toFixed(1)}%)</span>
        </div>
        <div class="audit-row-item ok">
          <div><b>上方主套牢山</b><div style="color:var(--txt-3);font-size:10.8px;">筹码图上蓝条最长、套人最多的核心成本山头</div></div>
          <span style="color:#7dd3fc;font-weight:900;">${chip.res2Px > 0 ? chip.res2Px.toFixed(2) + "元" : "上方无明显套牢山"}</span>
        </div>
        <div style="font-weight:900;color:var(--gold);margin-top:6px;">③ 脚下有没有支撑地板？</div>
        <div class="audit-row-item ${_supCls}">
          <div>
            <b>${chip.sup1Px > 0 ? "🟢脚下有筹码地板支撑" : "⚪脚下暂未形成明显地板峰"}</b>
            <div style="color:var(--txt-3);font-size:10.8px;margin-top:2px;">
              脚下 -8%~0% 获利底仓 <b>${chip.sup08.toFixed(1)}%</b> ｜ 低位主峰近5天留存率 <b>${chip.ret5Pct.toFixed(0)}%</b>（持仓期间跌破55%预警派发）。
            </div>
          </div>
          <span style="color:#6ee7b7;font-weight:900;">${chip.sup1Px > 0 ? "地板 " + chip.sup1Px.toFixed(2) + "元" : "无地板支撑"}</span>
        </div>
        <div style="font-weight:900;color:var(--gold);margin-top:6px;">④ 空间裁决与操作建议</div>
        <div class="audit-row-item ${_dbCls}">
          <div>
            <b>${chip.isTrueVacuum ? "👑真真空无墙（空间≥12%）" : esc(chip.dBreakPlain || chip.dBreakGrade)}</b>
            <div style="color:var(--txt-2);font-size:11px;margin-top:3px;line-height:1.5;">${_spaceAdvice}</div>
          </div>
        </div>
      </div>
    `;
  }
  const footEl = document.getElementById("riskAuditModalFoot");
  if (footEl) {
    footEl.innerHTML = `<button type="button" class="btn btn-gold" style="flex:1;padding:6px 12px;" onclick="closeModal('riskAuditDetailModal');selectFocusStockV49('${c}',true);">查看详情与筹码图 ›</button>`;
  }
  const modal = document.getElementById("riskAuditDetailModal");
  if (modal) modal.classList.add("show");
}

function deleteStockFromCardV50(ev, code) {
  if (ev) ev.stopPropagation();
  const c = normalizeCode6(code);
  if (!c) return;
  const h = (V49.holdingsMap[c] && !V49.holdingsMap[c].sold) ? V49.holdingsMap[c] : null;
  if (h) {
    openHoldEditModalForCurrent(c);
    return showToast("💼 该股当前在实盘持仓中，已为你打开平仓/误录抹除窗口，确认平仓或抹除即可彻底移出", "warn", 3600);
  }

  const bj = getBjNow();
  if (V49.starSet.has(c)) {
    V49.starSet.delete(c);
    try { localStorage.setItem(KEY_STAR_CODES, JSON.stringify(Array.from(V49.starSet))); } catch (_) {}
  }
  if (V49.diagMap[c]) {
    delete V49.diagMap[c];
    try { localStorage.setItem(KEY_DIAG_CODES, JSON.stringify(V49.diagMap)); } catch (_) {}
  }
  if (V49.hunterArchive && V49.hunterArchive[c]) {
    delete V49.hunterArchive[c];
    persistHunterArchiveTodayV49();
  }
  if (!V49.unstarredTombs) V49.unstarredTombs = {};
  V49.unstarredTombs[c] = Date.now();
  if (!V49.dismissedTodaySet) V49.dismissedTodaySet = new Set();
  V49.dismissedTodaySet.add(c);
  if (!V49.permDeletedSet) V49.permDeletedSet = new Set();
  V49.permDeletedSet.add(c);
  try {
    localStorage.setItem(KEY_UNSTAR_TOMBS_V50, JSON.stringify(V49.unstarredTombs));
    localStorage.setItem(`DWL_V50_DISMISSED_${bj.ymd}`, JSON.stringify(Array.from(V49.dismissedTodaySet)));
    localStorage.setItem(KEY_PERM_DEL_V50, JSON.stringify(Array.from(V49.permDeletedSet)));
  } catch (_) {}
  const row = findRowByCodeV49(c);
  if (row) row.user_added = false;
  if (V49.focusCode === c) V49.focusCode = "";
  renderFilterCabinCountsV49();
  renderLeftPoolCardsV49(false);
  showToast(`🗑️ 已彻底删除 ${c}（刷新不再复活）`, "info", 2000);
  if (getPat() && REPO && REPO.indexOf("/") !== -1) {
    atomicPushThreeLedgersToGithubV49(`chore(pool): 删除标的 ${c}`);
  }
}

function getStockTimingBadgeV50(it, row, hRec) {
  if (it.isHold) return { text: "💼实盘在持", cls: "tm-hold" };
  if ((it.uv && it.uv.verdictTone === "ban") || (it.tierInfo && it.tierInfo.tier === 8)) return { text: "🔴排雷禁买", cls: "tm-skip" };
  if ((it.uv && it.uv.verdictTone === "defense") || (it.tierInfo && it.tierInfo.tier === 7)) return { text: "⚪防守观望(暂不买)", cls: "tm-skip" };
  const sch = getPickAndPrepScheduleV51();
  const bj = getBjNow();
  const mins = Number(bj.minutesOfDay || 0);
  const isTradeDay = !!sch.isTodayTrade;
  const adRec = (V49.auctionDualMap && V49.auctionDualMap[it.code]) || null;
  const kwRec = (V49.kwResonanceMap && V49.kwResonanceMap[it.code]) || null;
  const anRec = (V49.antiNukeLongLegMap && V49.antiNukeLongLegMap[it.code]) || null;
  const xsRec = (V49.xushiTailMap && V49.xushiTailMap[it.code]) || null;
  const adSigDate = (window.__SHADOW_ARENA_CACHE && window.__SHADOW_ARENA_CACHE.auction_dual_core && window.__SHADOW_ARENA_CACHE.auction_dual_core.signal_date) || "";
  if (xsRec && !adRec && !kwRec && !anRec) {
    return { text: (isTradeDay && mins >= 880 && mins <= 900) ? "🟢14:50尾盘买点" : "🌊14:50尾盘买·T+1/T+2", cls: (isTradeDay && mins >= 880 && mins <= 900) ? "tm-now" : "tm-next" };
  }
  if (kwRec && !adRec) {
    return { text: (sch.isAfterCloseOrOffDay || mins >= 900) ? `🔵${sch.prepShort}09:25共振买带` : "🟢09:25共振买带", cls: (sch.isAfterCloseOrOffDay || mins >= 900) ? "tm-next" : "tm-now" };
  }
  if (anRec && !adRec) {
    return { text: (sch.isAfterCloseOrOffDay || mins >= 900) ? `🔵${sch.prepShort}09:25反核低吸` : "🟢09:25反核低吸", cls: (sch.isAfterCloseOrOffDay || mins >= 900) ? "tm-next" : "tm-now" };
  }

  // 1) 扫今日猎手（独立猎手实时盘口）
  if (hRec) {
    if (it.uv && it.uv.canBuyNow && isTradeDay && mins >= 555 && mins < 900) {
      return { text: "🟢今日现在买(猎手)", cls: "tm-now" };
    }
    if (sch.isAfterCloseOrOffDay || mins >= 900) {
      return { text: `🔵${sch.prepShort}09:25复核(猎手)`, cls: "tm-next" };
    }
    return { text: "⚪今日观望(未到点)", cls: "tm-skip" };
  }
  // 2) 主战三线昨选（今日做）
  if (it.cohort === "T1_TODAY" && it.lineRank > 0) {
    if (sch.isAfterCloseOrOffDay || mins >= 900) {
      return { text: "⚪已过期(昨选作废)", cls: "tm-skip" };
    }
    if (it.qualTier === 2) return { text: "🟢今日现在买(昨选入带)", cls: "tm-yest-buy" };
    if (it.qualTier === 1) return { text: "⏳今日待买(等入带)", cls: "tm-wait" };
    return { text: "⚪今日放弃(未入带)", cls: "tm-skip" };
  }
  // 3) 主战三线今选（明日做）
  if (it.cohort === "T0_NEXT" && it.lineRank > 0) {
    if (isPreLaunchWatchOnlyV497(it.code, row)) return { text: `⚪${sch.pickWd}选·观察`, cls: "tm-skip" };
    return { text: `🔵${sch.prepShort}09:25买(今选备战)`, cls: "tm-next" };
  }
  // 4) 09:25 竞价双核专属时间标签（严格区分昨选今日做 vs 今日盘后新选明日做）
  if (adRec) {
    const isForTomorrow = Boolean(adSigDate && adSigDate >= bj.ymd);
    if (isForTomorrow || !isTradeDay) {
      return { text: `🔵${sch.prepShort}09:25买(卡开盘带)`, cls: "tm-next" };
    }
    const qt = (V49.liveQt && V49.liveQt[it.code]) || {};
    const pc = Number(qt.prevClose || adRec.prev_close || 0);
    const op = Number(qt.open || qt.price || 0);
    const opPct = (pc > 0 && op > 0) ? ((op - pc) / pc * 100) : null;
    const tks = Array.isArray(adRec.tier_keys) ? adRec.tier_keys : [];
    const inAbv = (tks.includes("ABOVE_CHAMP") || tks.includes("ABOVE_ALLROUND")) && opPct != null && opPct >= 1.5 && opPct <= 5.5;
    const inUnd = (tks.includes("UNDER_CHAMP") || tks.includes("UNDER_RUNNER")) && opPct != null && opPct >= -7.0 && opPct <= -3.0;
    if (mins < 555) return { text: "⏳今早09:25卡开盘带", cls: "tm-wait" };
    if (mins >= 555 && mins <= 585) {
      if (inAbv || inUnd) return { text: "🟢今日现在买(09:25进带)", cls: "tm-now" };
      return { text: "⚪今早未进带(观望)", cls: "tm-skip" };
    }
    if (mins > 585 && mins < 900) {
      if (inAbv || inUnd) return { text: "✅今早09:25已命中", cls: "tm-yest-buy" };
      return { text: "⚪今早未进带(已过窗)", cls: "tm-skip" };
    }
    return { text: "⚪已收盘(昨选作废)", cls: "tm-skip" };
  }
  if (V49.darkInflowMap && V49.darkInflowMap[it.code]) {
    const _diOk = (it.uv && it.uv.verdictTone === "buy");
    return { text: _diOk ? "🧲水下暗吸·真流入" : "🧲水下暗吸·观察", cls: _diOk ? "tm-now" : "tm-wait" };
  }
  if (V49.shallowGoldMap && V49.shallowGoldMap[it.code]) {
    const _sgItem = V49.shallowGoldMap[it.code];
    const _sgSigD = String((_sgItem && _sgItem.signal_date) || "").slice(0, 10);
    const _sgIsPrep = Boolean(!isTradeDay || mins < 565 || mins >= 900 || (_sgSigD && _sgSigD >= bj.ymd));
    return _sgIsPrep
      ? { text: `🔵${sch.prepShort}09:25浅水直买`, cls: "tm-next" }
      : { text: "🌊浅水金矿·09:25直买", cls: "tm-now" };
  }
  if (V49.shadowMap && V49.shadowMap[it.code]) {
    const _shItem = V49.shadowMap[it.code];
    const _shAvoid = (_shItem.phase_type === "avoid" || _shItem.mode === "avoid_alert");
    return _shAvoid ? { text: "🚫影子避雷红牌", cls: "tm-skip" } : { text: "🧪盈利影子·仅模拟", cls: "tm-wait" };
  }
  if (V49.starSet.has(it.code)) return { text: "⭐自选盯盘", cls: "tm-wait" };
  return { text: "🩺即时搜诊", cls: "tm-wait" };
}

/* ==================== 第四顺位左栏：双列居中战报卡（昨选/今选清晰标明 · 买入/删除直达） ==================== */

/* ==================== V52.3 同源梯队排序 × 天花板限价买单引擎（软件总池 = 8大分池 = 微信推送） ==================== */
function calcThsCeilingBuyOrderV52(qt, buyHiPx, curPx, openPx, waitingPullback = false, todayYmd = "") {
  const qDate = String((qt && qt.tradeDate) || "").slice(0, 10);
  const isTodayQuote = !todayYmd || !qDate || qDate === todayYmd;
  const effCur = Number(curPx > 0 ? curPx : ((qt && (qt.price || qt.open)) || 0));
  const effOpen = Number(openPx > 0 ? openPx : ((qt && qt.open) || effCur));
  const hiPx = Number(buyHiPx > 0 ? Number(buyHiPx).toFixed(2) : 0);

  if (waitingPullback || (hiPx > 0 && effCur > hiPx + 0.005)) {
    if (hiPx <= 0) return null;
    const ambushPx = Number(Math.max(0.01, hiPx - 0.01).toFixed(2));
    return { mode: "ambush", px: ambushPx, label: `埋伏限价 ${ambushPx.toFixed(2)}元` };
  }
  const ask2 = (isTodayQuote && qt && Number(qt.ask2Px || 0) > 0) ? Number(qt.ask2Px) : 0;
  const baseRef = effOpen > 0 ? effOpen : effCur;
  const ask2OrBuf = (ask2 > 0 && ask2 >= baseRef) ? ask2 : (baseRef > 0 ? Number((baseRef * 1.004).toFixed(2)) : hiPx);
  const rawCeil = Math.max(baseRef, ask2OrBuf);
  let ceilPx = (hiPx > 0 && rawCeil > 0) ? Math.min(rawCeil, hiPx) : Math.max(rawCeil, hiPx);
  if (baseRef > 0 && hiPx > 0 && baseRef <= hiPx && ceilPx < baseRef) ceilPx = baseRef;
  ceilPx = Number(Math.max(0.01, ceilPx).toFixed(2));
  if (!(ceilPx > 0)) return null;
  return { mode: "direct", px: ceilPx, label: `限价买 ${ceilPx.toFixed(2)}元` };
}

function getHunterGradeRankV52(hRec) {
  if (!hRec || !hRec.primaryKey) return 0;
  const pk = String(hRec.primaryKey);
  if (pk === "H_WARM_DEEP_SUP_SUCK" || pk === "H_LOW_BIG_YIN_REV" || pk === "H_STRONG_RESEAL") return 3; // S级
  if (pk === "H_STRONG_ZHA_REV" || pk === "H_STRONG_FIRST_ZT_GRAB") return 2; // A+级
  return 1; // A级
}

function evalEffectiveAdGrayV532(adRec, chip) {
  const rawReasons = (adRec && Array.isArray(adRec.gray_reasons)) ? adRec.gray_reasons.filter(Boolean) : [];
  const rawIsGray = Boolean(adRec && (adRec.is_gray || rawReasons.length > 0));
  if (!rawIsGray) return { isGray: false, reasons: [], softWallDowngraded: false, softNote: "" };
  // V53.2 统一压力唯一标尺（CYQ_V2）：仅因旧版 [灰·共振强墙<1ATR] 单项灰显，且实盘 CYQ_V2 证明筹码极轻（Db<=1.0天 且 近套<=8% 且非铁板）时，降级为轻压提醒，不再误杀禁买
  const onlyResWall = rawReasons.length > 0 && rawReasons.every(r => /共振强墙/.test(String(r)));
  const cyqLightEasy = Boolean(
    chip && !chip.dBreakIsIron &&
    Number.isFinite(chip.ov05) && chip.ov05 <= 8.0
  );
  if (onlyResWall && cyqLightEasy) {
    return {
      isGray: false,
      reasons: [],
      softWallDowngraded: true,
      softNote: `均线轻压(CYQ筹码极轻易破·Db=${chip.dBreak.toFixed(2)}天)`
    };
  }
  // V56.8 仅因昨日弱市退潮/小盘失血灰显：普通弱市红盘>=55%解冻；小盘失血严格卡>=65%极阴转极阳解冻（与core_v98.py 100%对齐）
  const onlySvbBleed = rawReasons.length > 0 && rawReasons.every(r => /小盘.*失血/.test(String(r)));
  const onlyWeakMkt = rawReasons.length > 0 && rawReasons.every(r => /弱市|退潮|广度|小盘.*失血/.test(String(r)));
  const ouAd = (typeof getLive0925OpenBreadthV536 === "function") ? getLive0925OpenBreadthV536() : { valid: false, ratio: null };
  const needRatioAd = onlySvbBleed ? 65.0 : 55.0;
  const _ov05Ad = (chip && Number.isFinite(chip.ov05)) ? chip.ov05 : Number((adRec && adRec.ov05 != null) ? adRec.ov05 : 15);
  if (onlyWeakMkt && ouAd.valid && ouAd.ratio >= needRatioAd && _ov05Ad <= 15.0 && !(chip && chip.dBreakIsIron)) {
    return { isGray: false, reasons: [], softWallDowngraded: false, softNote: onlySvbBleed ? "🔥极阴转极阳(≥65%)自动解冻" : "🔥今日全A股强反抽自动解冻" };
  }
  return { isGray: true, reasons: rawReasons, softWallDowngraded: false, softNote: "" };
}

function classifyUnifiedTierV52(it, ctx) {
  const { bj, sch, isTailWindow, todayYmd } = ctx;
  const row = it.row || {};
  const qt = it.qt || {};
  const adRec = it.adRec || null;
  const sgRec = it.sgRec || null;
  const diRec = it.diRec || null;
  const hRec = it.hRec || null;
  const uv = it.uv || {};
  const od = it.od || null;

  const qDate = String(qt.tradeDate || "").slice(0, 10);
  const _minsV523 = Number(bj.minutesOfDay || 0);
  const _isLiveTradeWinV523 = Boolean(sch.isTodayTrade && _minsV523 >= 565 && _minsV523 < 900);
  const _adSigDateV523 = String((adRec && adRec.signal_date) || (STATE && STATE.auction_dual_core && STATE.auction_dual_core.signal_date) || (window.__SHADOW_ARENA_CACHE && window.__SHADOW_ARENA_CACHE.auction_dual_core && window.__SHADOW_ARENA_CACHE.auction_dual_core.signal_date) || "").slice(0, 10);
  const _sgSigDateV523 = String((sgRec && sgRec.signal_date) || "").slice(0, 10);
  const _isNextDayPrepV523 = Boolean(
    (it.lineKey && it.cohort === "T0_NEXT") ||
    (adRec && !it.lineKey && _adSigDateV523 && _adSigDateV523 >= todayYmd) ||
    (sgRec && !it.lineKey && _sgSigDateV523 && _sgSigDateV523 >= todayYmd)
  );
  const hasTodayQuote = Boolean(_isLiveTradeWinV523 && !_isNextDayPrepV523 && Number(qt.open || qt.price || 0) > 0 && (!qDate || qDate === todayYmd));
  const pc = Number(it.prevC || 0);
  const op = Number(qt.open || qt.price || 0);
  const openPct = (hasTodayQuote && pc > 0 && op > 0) ? ((op - pc) / pc) * 100 : null;
  const liveWeibi = hasTodayQuote ? (qt.bidAskRatio5 != null ? Number(qt.bidAskRatio5) : (sgRec && sgRec.bid_ask_ratio_5 != null ? Number(sgRec.bid_ask_ratio_5) : null)) : null;

  // 竞价双核灰显解析（V53.2 统一按 CYQ_V2 唯一压力标尺裁决）
  const _adGrayEffT = evalEffectiveAdGrayV532(adRec, uv && uv.chip);
  const adGrayReasons = _adGrayEffT.reasons;
  const adIsGray = _adGrayEffT.isGray;
  const adOnlyWeakMarket = Boolean(
    adIsGray &&
    adGrayReasons.length === 1 &&
    /弱市|退潮/.test(String(adGrayReasons[0])) &&
    Number(adRec.g60 || it.g60 || 0) <= 35.0 &&
    !adRec.yest_bomb
  );
  const adTks = (adRec && Array.isArray(adRec.tier_keys)) ? adRec.tier_keys : [];
  const adInAbove = Boolean(adRec && (adTks.includes("ABOVE_CHAMP") || adTks.includes("ABOVE_ALLROUND")) && openPct != null && openPct >= 1.5 && openPct <= 5.5);
  const adInUnder = Boolean(adRec && (adTks.includes("UNDER_CHAMP") || adTks.includes("UNDER_RUNNER")) && openPct != null && openPct >= -7.0 && openPct <= -3.0);
  const adInBand = adInAbove || adInUnder;

  // 浅水低开金矿实时校验
  const sgInBand = Boolean(sgRec && openPct != null && openPct >= -3.0 && openPct < -0.3);
  const sgNegOb = Boolean(sgRec && hasTodayQuote && liveWeibi != null && liveWeibi < 0);
  const sgPosOb = Boolean(sgRec && hasTodayQuote && sgInBand && liveWeibi != null && liveWeibi > 0);

  // 双响判定 & 尾盘 P2 判定
  const isDualP1P2 = Boolean(row.is_p1p2_dual && (it.lineKey === "P1_ZT_LOW" || it.lineKey === "P2_GAP_K3"));
  const isP2Tail = Boolean(it.lineKey === "P2_GAP_K3" && od && /TAIL|尾盘/.test(String(od.codeTag || od.shortBadge || "")));
  const isHardBan = Boolean(
    uv.verdictTone === "ban" &&
    !it.sameIndDup &&
    !(adOnlyWeakMarket && !it.lineKey && !hRec)
  );

  // 1. 💼 在持
  if (it.isHold) {
    const hg = evalHoldingGuardV278(it.code, it.holdObj, qt, row) || {};
    const lv = String(hg.level || "");
    const holdUrgRank = (lv === "URGENT_SELL" || lv === "WARN_FLOW") ? 0 : (lv.includes("PROFIT") ? 1 : 2);
    return {
      tier: 1, effSortTier: 1, prioBucket: 0, subRole: "HOLD",
      badge: "💼 在持", badgeStyle: "background:rgba(250,204,21,0.18);color:#fde047;border:1px solid rgba(250,204,21,0.55);font-weight:900;",
      holdUrgRank, holdPnlPct: Number(hg.pnlPct || 0),
      adInBand, adIsGray, adGrayCnt: adGrayReasons.length, adScore: Number((adRec && adRec.score) || 0),
      sgInBand, sgPosOb, sgNegOb, liveWeibi, sgScore: Number((sgRec && sgRec.score) || 0),
      isDualP1P2, distToBandPct: 999, limitOrder: null
    };
  }

  // 8. ⛔ 排雷·不买（硬风控 / 浅水负委比砸盘 / 浅水高危CASHOUT·TRAP·暴跌<=-5%·分<50 / 双核2+灰显或自身硬伤）
  const _evSgV523 = sgRec && typeof getStockEvalTagsV514 === "function" ? getStockEvalTagsV514(it.code, row, qt) : null;
  const _sgRiskTagsV523 = (_evSgV523 && Array.isArray(_evSgV523.riskTags)) ? _evSgV523.riskTags : [];
  const _sgPctV523 = Number(it.chg != null ? it.chg : (sgRec && sgRec.pct != null ? sgRec.pct : 0));
  const _sgScoreV523 = Number((it.sc && it.sc.score != null) ? it.sc.score : 60);
  const sgDangerBan = Boolean(sgRec && (
    _sgRiskTagsV523.includes("CASHOUT") ||
    _sgRiskTagsV523.includes("TRAP") ||
    _sgPctV523 <= -5.0 ||
    _sgScoreV523 < 50
  ));
  const _v526HardRedT = Boolean(uv && uv.chip && uv.chip.dBreakIsIron);
  const _lowScoreBanT = Boolean(_sgScoreV523 < 50 && !it.isHold);
  const adHardGray = Boolean(adIsGray && !adOnlyWeakMarket);
  if (isHardBan || _v526HardRedT || _lowScoreBanT || sgNegOb || sgDangerBan || (adHardGray && !it.lineKey && !hRec && !diRec)) {
    return {
      tier: 8, effSortTier: 8, prioBucket: 2, subRole: sgNegOb ? "SG_NEG_OB" : "BAN",
      badge: "⛔ 排雷·不买", badgeStyle: "background:rgba(239,68,68,0.16);color:#fca5a5;border:1px solid rgba(239,68,68,0.45);font-weight:900;",
      holdUrgRank: 9, holdPnlPct: 0,
      adInBand, adIsGray, adGrayCnt: Math.max(adGrayReasons.length, adHardGray ? 2 : 0), adScore: Number((adRec && adRec.score) || 0),
      sgInBand, sgPosOb, sgNegOb, liveWeibi, sgScore: Number((sgRec && sgRec.score) || 0),
      isDualP1P2, distToBandPct: 999, limitOrder: null
    };
  }

  // 7a. ⚪ V52.5/V56.8 非S级防守观望（皇冠与优先可买区归S级主攻专属；实时解冻与evalLivePoolDefenseV568完全同步，绝不让周五静态is_gray锁死周一好票！）
  const _v525RecT = (adRec && adRec.v525_tier) ? adRec : ((diRec && diRec.v525_tier) ? diRec : ((sgRec && sgRec.v525_tier) ? sgRec : (it.row || null)));
  const _effMbT = (typeof getEffectiveMarketBreadthV568 === "function") ? getEffectiveMarketBreadthV568() : { up_ratio: 50, prev_up_ratio: 50, isLive: false };
  const _ouObjT = (typeof getLive0925OpenBreadthV536 === "function") ? getLive0925OpenBreadthV536() : { valid: false, ratio: null };
  const _isLiveUnfreezeT = Boolean((_ouObjT.valid && _ouObjT.ratio >= 55.0) || (_effMbT.isLive && Number(_effMbT.up_ratio || 0) >= 55.0));
  const _v525WeakDay = Boolean(Number(_effMbT.up_ratio ?? 50) < 40.0 && !_isLiveUnfreezeT);
  const _v526IronT = Boolean(uv && uv.chip && uv.chip.dBreakIsIron);
  const _v525RawRsnsT = (_v525RecT && Array.isArray(_v525RecT.v525_reasons)) ? _v525RecT.v525_reasons.filter(Boolean) : [];
  const _v525OnlyResWallT = Boolean(_adGrayEffT.softWallDowngraded && _v525RawRsnsT.length > 0 && _v525RawRsnsT.every(r => /共振强墙/.test(String(r))));
  const _kwLiveDefT = it.kwRec ? evalLivePoolDefenseV568(it.kwRec, uv && uv.chip, "KW").isDef : false;
  const _anLiveDefT = it.anRec ? evalLivePoolDefenseV568(it.anRec, uv && uv.chip, "AN").isDef : false;
  const _v525IsDefenseT = Boolean(
    _v526IronT ||
    (uv && uv.verdictTone === "defense") ||
    _kwLiveDefT ||
    _anLiveDefT ||
    (it.xsRec && it.xsRec.is_gray) ||
    (_v525RecT && _v525RecT.v525_is_gray === true && !_v525OnlyResWallT && !_isLiveUnfreezeT) ||
    (hRec && _v525WeakDay)
  );
  const _hasStockHardDefectDefT = Boolean(
    _v526IronT ||
    (it.anRec && (it.anRec.track_key === "DW_BOTH" || /上影|铁板|高位|g60|炸板|分歧|DW_BOTH|极阳兑现|跌停|黑天鹅|禁买|排雷|破位/.test(String(it.anRec.gray_reason || "")))) ||
    (it.kwRec && /上影|铁板|高位|g60|炸板|分歧|极阳兑现|跌停|黑天鹅|禁买|排雷|破位/.test(String(it.kwRec.gray_reason || "")))
  );
  if (_v525IsDefenseT) {
    return {
      tier: 7, effSortTier: 7, prioBucket: 2, subRole: _hasStockHardDefectDefT ? "V525_DEFENSE" : "MACRO_DEFENSE_CLEAN",
      badge: _hasStockHardDefectDefT ? "⚪ 防守观望" : "🛡️ 大盘防守·空仓观望",
      badgeStyle: "background:rgba(148,163,184,0.18);color:#cbd5e1;border:1px solid rgba(148,163,184,0.42);font-weight:800;",
      holdUrgRank: 9, holdPnlPct: 0,
      adInBand, adIsGray: Boolean(adIsGray), adGrayCnt: Math.max(1, adGrayReasons.length), adScore: Number((adRec && adRec.score) || 0),
      sgInBand, sgPosOb: false, sgNegOb, liveWeibi, sgScore: Number((sgRec && sgRec.score) || 0),
      isDualP1P2, distToBandPct: 999, limitOrder: null
    };
  }

  // 7b. 🛡️ 仅大盘弱（竞价双核自身无硬伤、仅前日大盘退潮/小盘失血）
  if (adOnlyWeakMarket && !it.lineKey && !hRec && !diRec && !sgPosOb) {
    return {
      tier: 7, effSortTier: 7, prioBucket: 2, subRole: "MACRO_DEFENSE_CLEAN",
      badge: "🛡️ 大盘防守·空仓观望", badgeStyle: "background:rgba(148,163,184,0.18);color:#cbd5e1;border:1px solid rgba(148,163,184,0.42);font-weight:800;",
      holdUrgRank: 9, holdPnlPct: 0,
      adInBand, adIsGray: true, adGrayCnt: 1, adScore: Number((adRec && adRec.score) || 0),
      sgInBand, sgPosOb, sgNegOb, liveWeibi, sgScore: Number((sgRec && sgRec.score) || 0),
      isDualP1P2, distToBandPct: 999, limitOrder: null
    };
  }

  // 6b. ⭐ 备选·同业第2（严禁压入红色禁买区！）
  if (it.sameIndDup) {
    const bandHi = Number((uv && uv.bandHiPx) || 0);
    return {
      tier: 6, effSortTier: 6, prioBucket: 1, subRole: "SAME_IND_2",
      badge: "⭐ 备选·同业第2", badgeStyle: "background:rgba(245,158,11,0.16);color:#fde68a;border:1px solid rgba(245,158,11,0.48);font-weight:800;",
      holdUrgRank: 9, holdPnlPct: 0,
      adInBand, adIsGray, adGrayCnt: adGrayReasons.length, adScore: Number((adRec && adRec.score) || 0),
      sgInBand, sgPosOb, sgNegOb, liveWeibi, sgScore: Number((sgRec && sgRec.score) || 0),
      isDualP1P2, distToBandPct: 500,
      limitOrder: (hasTodayQuote && bandHi > 0) ? calcThsCeilingBuyOrderV52(qt, bandHi, it.px, op, true, todayYmd) : null
    };
  }

  // 2. 🥇 T1·首选（仅交易日09:25~15:00且非次日备战批：竞价双核无风险高亮已落带 OR 💎P1+P2双响合规已落带）
  const adCleanInBand = Boolean(hasTodayQuote && adRec && !adIsGray && adInBand);
  const dualP1P2BuyNow = Boolean(hasTodayQuote && isDualP1P2 && uv.canBuyNow);
  if (adCleanInBand || dualP1P2BuyNow) {
    const hiPx = adCleanInBand
      ? Number(adRec.buy_hi_px || (pc > 0 ? pc * (adInAbove ? 1.055 : 0.97) : 0))
      : Number((uv && uv.bandHiPx) || 0);
    return {
      tier: 2, effSortTier: 2, prioBucket: 0, subRole: adCleanInBand ? "T1_DUAL_CORE" : "T1_P1P2",
      badge: "🥇 T1·首选", badgeStyle: "background:linear-gradient(135deg,rgba(16,185,129,0.24),rgba(250,204,21,0.22));color:#6ee7b7;border:1px solid rgba(250,204,21,0.72);font-weight:900;",
      holdUrgRank: 9, holdPnlPct: 0,
      adInBand, adIsGray: false, adGrayCnt: 0, adScore: Number((adRec && adRec.score) || 0),
      sgInBand, sgPosOb, sgNegOb, liveWeibi, sgScore: Number((sgRec && sgRec.score) || 0),
      isDualP1P2, distToBandPct: 0,
      limitOrder: calcThsCeilingBuyOrderV52(qt, hiPx, it.px, op, false, todayYmd)
    };
  }

  // 3. 🥈 T2·主力（已落买带且过风控的 P2/P3/P1/独立猎手）
  if (hasTodayQuote && (it.lineKey || hRec) && uv.canBuyNow && !isP2Tail) {
    const hiPx = it.lineKey
      ? Number((uv && uv.bandHiPx) || 0)
      : Number(pc > 0 ? pc * (openPct != null && openPct < 0 ? 0.98 : 1.004) : it.px);
    return {
      tier: 3, effSortTier: 3, prioBucket: 0, subRole: hRec ? "T2_HUNTER" : "T2_3LINE",
      badge: "🥈 T2·主力", badgeStyle: "background:rgba(16,185,129,0.20);color:#6ee7b7;border:1px solid rgba(16,185,129,0.58);font-weight:900;",
      holdUrgRank: 9, holdPnlPct: 0,
      adInBand, adIsGray, adGrayCnt: adGrayReasons.length, adScore: Number((adRec && adRec.score) || 0),
      sgInBand, sgPosOb, sgNegOb, liveWeibi, sgScore: Number((sgRec && sgRec.score) || 0),
      isDualP1P2, distToBandPct: 0,
      limitOrder: calcThsCeilingBuyOrderV52(qt, hiPx, it.px, op, false, todayYmd)
    };
  }

  // 4. 🥉 T3·补仓（09:25已落 -3.0%~-0.3% 且 五档委比>0% 的浅水低开金矿）
  if (sgPosOb) {
    const hiPx = Number(sgRec.buy_hi_px || (pc > 0 ? pc * 0.997 : 0));
    return {
      tier: 4, effSortTier: 4, prioBucket: 0, subRole: "T3_SHALLOW",
      badge: "🥉 T3·补仓", badgeStyle: "background:rgba(6,182,212,0.18);color:#67e8f9;border:1px solid rgba(34,211,238,0.55);font-weight:900;",
      holdUrgRank: 9, holdPnlPct: 0,
      adInBand, adIsGray, adGrayCnt: adGrayReasons.length, adScore: Number((adRec && adRec.score) || 0),
      sgInBand: true, sgPosOb: true, sgNegOb: false, liveWeibi, sgScore: Number((sgRec && sgRec.score) || 0),
      isDualP1P2, distToBandPct: 0,
      limitOrder: calcThsCeilingBuyOrderV52(qt, hiPx, it.px, op, false, todayYmd)
    };
  }

  // 5. ⏰ T4·尾盘（暗吸双轨 A深水/B中阳明洗 + P2尾盘MA10缩量；14:45~14:56置顶变绿，15:00收盘后切已过尾盘窗）
  if (diRec || isP2Tail) {
    const _schTailV584 = (typeof getPickAndPrepScheduleV51 === "function") ? getPickAndPrepScheduleV51() : null;
    const _isAfterCloseTailV584 = Boolean(_schTailV584 && _schTailV584.isAfterCloseOrOffDay);
    const _canTailBuyNow = Boolean(_isLiveTradeWinV523 && isTailWindow);
    const hiPx = Number(it.px > 0 ? it.px * 1.004 : 0);
    return {
      tier: 5, effSortTier: _canTailBuyNow ? 1.5 : (_isAfterCloseTailV584 ? 7 : 5), prioBucket: _canTailBuyNow ? 0 : (_isAfterCloseTailV584 ? 2 : 1), subRole: _isAfterCloseTailV584 ? "T4_CLOSED" : "T4_TAIL",
      badge: _isAfterCloseTailV584 ? "🌙 已过尾盘窗" : (isTailWindow ? "🟢 T4·尾盘窗" : "⏰ T4·等尾盘"),
      badgeStyle: _isAfterCloseTailV584
        ? "background:rgba(148,163,184,0.16);color:#cbd5e1;border:1px solid rgba(148,163,184,0.42);font-weight:800;"
        : (isTailWindow
          ? "background:rgba(16,185,129,0.24);color:#6ee7b7;border:1px solid rgba(16,185,129,0.68);font-weight:900;"
          : "background:rgba(59,130,246,0.18);color:#93c5fd;border:1px solid rgba(59,130,246,0.52);font-weight:800;"),
      holdUrgRank: 9, holdPnlPct: 0,
      adInBand, adIsGray, adGrayCnt: adGrayReasons.length, adScore: Number((adRec && adRec.score) || 0),
      sgInBand, sgPosOb, sgNegOb, liveWeibi, sgScore: Number((sgRec && sgRec.score) || 0),
      isDualP1P2, distToBandPct: 99,
      limitOrder: _canTailBuyNow ? calcThsCeilingBuyOrderV52(qt, hiPx, it.px, op, false, todayYmd) : null
    };
  }

  // 6. ⭐ 备选·好票（价格在买带上方等回踩 / 盘前盘后无今日竞价或平开的浅水/双核/三线/猎手干净票）
  const bandHi = Number((uv && uv.bandHiPx) || (adRec && adRec.buy_hi_px) || (sgRec && sgRec.buy_hi_px) || 0);
  const aboveBandWait = Boolean((it.lineKey || (adRec && !adIsGray)) && bandHi > 0 && it.px > bandHi + 0.005 && hasTodayQuote);
  const distToBandPct = (bandHi > 0 && it.px > 0) ? Math.abs((it.px - bandHi) / bandHi * 100) : 99;
  return {
    tier: 6, effSortTier: 6, prioBucket: 1, subRole: aboveBandWait ? "PULLBACK" : "STANDBY",
    badge: aboveBandWait ? "⭐ 备选·等回踩" : "⭐ 备选·好票",
    badgeStyle: "background:rgba(245,158,11,0.16);color:#fde68a;border:1px solid rgba(245,158,11,0.48);font-weight:800;",
    holdUrgRank: 9, holdPnlPct: 0,
    adInBand, adIsGray, adGrayCnt: adGrayReasons.length, adScore: Number((adRec && adRec.score) || 0),
    sgInBand, sgPosOb, sgNegOb, liveWeibi, sgScore: Number((sgRec && sgRec.score) || 0),
    isDualP1P2, distToBandPct,
    limitOrder: aboveBandWait ? calcThsCeilingBuyOrderV52(qt, bandHi, it.px, op, true, todayYmd) : null
  };
}

function compareWithinPoolV52(a, b, poolHint) {
  const tA = a.tierInfo || {};
  const tB = b.tierInfo || {};
  if (poolHint === "HOLD") {
    if (tA.holdUrgRank !== tB.holdUrgRank) return tA.holdUrgRank - tB.holdUrgRank;
    return (tA.holdPnlPct - tB.holdPnlPct) || (b.sc.score - a.sc.score);
  }
  if (poolHint === "AUCTION_DUAL") {
    const gA = tA.adIsGray ? 1 : 0;
    const gB = tB.adIsGray ? 1 : 0;
    if (gA !== gB) return gA - gB;
    if (gA === 0) {
      const ibA = tA.adInBand ? 1 : 0;
      const ibB = tB.adInBand ? 1 : 0;
      if (ibA !== ibB) return ibB - ibA;
      return (tB.adScore - tA.adScore) || (b.sc.score - a.sc.score);
    }
    if (tA.adGrayCnt !== tB.adGrayCnt) return tA.adGrayCnt - tB.adGrayCnt;
    return (tB.adScore - tA.adScore) || (b.sc.score - a.sc.score);
  }
  if (poolHint === "DARK_INFLOW") {
    const sA = (a.diRec && a.diRec.v525_is_s) ? 1 : 0;
    const sB = (b.diRec && b.diRec.v525_is_s) ? 1 : 0;
    if (sA !== sB) return sB - sA;
    const drA = (a.diRec && a.diRec.dual_resonance_safe) ? 1 : 0;
    const drB = (b.diRec && b.diRec.dual_resonance_safe) ? 1 : 0;
    if (drA !== drB) return drB - drA;
    if (b.darkAlphaScore !== a.darkAlphaScore) return b.darkAlphaScore - a.darkAlphaScore;
    return b.sc.score - a.sc.score;
  }
  if (poolHint === "HUNTER") {
    if (tA.prioBucket !== tB.prioBucket) return tA.prioBucket - tB.prioBucket;
    if (b.hunterGradeRank !== a.hunterGradeRank) return b.hunterGradeRank - a.hunterGradeRank;
    return b.sc.score - a.sc.score;
  }
  // THREE_LINE & 默认可见指标同源序：V52.5 核心皇冠S级主攻置顶 -> 梯队 -> 双响 -> 真真空 -> 轻套 -> 综合分
  const _sTierA = ((a.adRec && a.adRec.v525_is_s) || (a.diRec && a.diRec.v525_is_s) || (a.row && a.row.v525_is_s)) ? 1 : 0;
  const _sTierB = ((b.adRec && b.adRec.v525_is_s) || (b.diRec && b.diRec.v525_is_s) || (b.row && b.row.v525_is_s)) ? 1 : 0;
  if (_sTierA !== _sTierB) return _sTierB - _sTierA;
  if (tA.prioBucket !== tB.prioBucket) return tA.prioBucket - tB.prioBucket;
  if (tA.prioBucket === 1) {
    const srA = tA.subRole === "PULLBACK" ? 0 : (tA.subRole === "SAME_IND_2" ? 1 : 2);
    const srB = tB.subRole === "PULLBACK" ? 0 : (tB.subRole === "SAME_IND_2" ? 1 : 2);
    if (srA !== srB) return srA - srB;
    if (srA === 0 && tA.distToBandPct !== tB.distToBandPct) return tA.distToBandPct - tB.distToBandPct;
  }
  const dA = tA.isDualP1P2 ? 1 : 0;
  const dB = tB.isDualP1P2 ? 1 : 0;
  if (dA !== dB) return dB - dA;
  const vacA = a.isTrueVacuum ? 1 : 0;
  const vacB = b.isTrueVacuum ? 1 : 0;
  if (vacA !== vacB) return vacB - vacA;
  const ltA = a.isLightTrap ? 1 : 0;
  const ltB = b.isLightTrap ? 1 : 0;
  if (ltA !== ltB) return ltB - ltA;
  const effA = Number.isFinite(a.effScoreV521) ? a.effScoreV521 : a.sc.score;
  const effB = Number.isFinite(b.effScoreV521) ? b.effScoreV521 : b.sc.score;
  if (effB !== effA) return effB - effA;
  return b.lineRank - a.lineRank;
}

function comparePoolItemsV52(a, b, masterPool, sortMode) {
  const tA = a.tierInfo || { effSortTier: 6, prioBucket: 1 };
  const tB = b.tierInfo || { effSortTier: 6, prioBucket: 1 };

  // 手动临时排序模式：保持【可买 / 备选 / 灰显排雷】三大分区不乱，组内按用户所选指标重排（彻底取消早返回拦截）
  if (sortMode && sortMode !== "SMART") {
    if (a.isHold !== b.isHold) return a.isHold ? -1 : 1;
    if (tA.prioBucket !== tB.prioBucket) return tA.prioBucket - tB.prioBucket;
    if (sortMode === "SCORE") return (b.sc.score - a.sc.score) || (tA.effSortTier - tB.effSortTier);
    if (sortMode === "CHG") return (b.chg - a.chg) || (b.sc.score - a.sc.score);
    if (sortMode === "FLOW") return (b.flowW - a.flowW) || (b.sc.score - a.sc.score);
    if (sortMode === "TIME") return (b.trigTs - a.trigTs) || (b.sc.score - a.sc.score);
    if (sortMode === "DARK_ALPHA") return (b.darkAlphaScore - a.darkAlphaScore) || (b.sc.score - a.sc.score);
  }

  // 分池专属同源排序
  if (masterPool === "HOLD") return compareWithinPoolV52(a, b, "HOLD");
  if (masterPool === "AUCTION_DUAL") {
    if (a.isHold !== b.isHold) return a.isHold ? -1 : 1;
    return compareWithinPoolV52(a, b, "AUCTION_DUAL");
  }
  if (masterPool === "DARK_INFLOW") {
    if (a.isHold !== b.isHold) return a.isHold ? -1 : 1;
    return compareWithinPoolV52(a, b, "DARK_INFLOW");
  }
  if (masterPool === "HUNTER") {
    if (a.isHold !== b.isHold) return a.isHold ? -1 : 1;
    return compareWithinPoolV52(a, b, "HUNTER");
  }
  if (masterPool === "THREE_LINE") {
    if (a.isHold !== b.isHold) return a.isHold ? -1 : 1;
    return compareWithinPoolV52(a, b, "THREE_LINE");
  }

  // 总池 ALL（及其他综合视图）：严格按 1 -> 8 梯队顺序排列，同梯队内复用对应分池顺序
  if (tA.effSortTier !== tB.effSortTier) return tA.effSortTier - tB.effSortTier;
  if (tA.tier === 1) return compareWithinPoolV52(a, b, "HOLD");
  if (tA.tier === 2) {
    const isAdA = tA.subRole === "T1_DUAL_CORE" ? 0 : 1;
    const isAdB = tB.subRole === "T1_DUAL_CORE" ? 0 : 1;
    if (isAdA !== isAdB) return isAdA - isAdB;
    return isAdA === 0 ? compareWithinPoolV52(a, b, "AUCTION_DUAL") : compareWithinPoolV52(a, b, "THREE_LINE");
  }
  if (tA.tier === 3) {
    const is3A = a.lineRank > 0 ? 0 : 1;
    const is3B = b.lineRank > 0 ? 0 : 1;
    if (is3A !== is3B) return is3A - is3B;
    return is3A === 0 ? compareWithinPoolV52(a, b, "THREE_LINE") : compareWithinPoolV52(a, b, "HUNTER");
  }
  if (tA.tier === 5) return compareWithinPoolV52(a, b, "DARK_INFLOW");
  if (tA.tier === 7) return compareWithinPoolV52(a, b, "AUCTION_DUAL");
  if (tA.tier === 8) {
    if (a.adRec && b.adRec) return compareWithinPoolV52(a, b, "AUCTION_DUAL");
    return b.sc.score - a.sc.score;
  }
  return compareWithinPoolV52(a, b, "THREE_LINE");
}

function renderLeftPoolCardsV49(autoSelectFirst = false) { if (V49.masterPool === "XUSHI_401" && typeof renderXushi401WorkspaceV5839 === "function") { renderXushi401WorkspaceV5839(); return; }
  if (V49.masterPool === "XUSHI_401" && typeof renderXushi401WorkbenchV5839 === "function") {
    const _l401 = document.getElementById("leftPoolList");
    const _t401 = document.getElementById("leftPoolTitle");
    if (_l401) renderXushi401WorkbenchV5839(_l401, _t401);
    return;
  }
  const listEl = document.getElementById("leftPoolList");
  const titleEl = document.getElementById("leftPoolTitle");
  if (!listEl) return;

  const bj = getBjNow();
  const sch = getPickAndPrepScheduleV51(bj);
  const minsNow = Number(bj.minutesOfDay || 0);
  const isTailWindow = Boolean(sch.isTodayTrade && minsNow >= 885 && minsNow <= 896);
  const tierCtx = { bj, sch, isTailWindow, todayYmd: bj.ymd };

  const rawCodes = filterCodesByActiveCabinV49(V49.masterPool, V49.subCond, V49.threeLineCohort, true);
  const _expInfoV514 = (typeof filterExpiredPicksV514 === "function")
    ? filterExpiredPicksV514(rawCodes, V49.masterPool)
    : { codes: rawCodes, hiddenCnt: 0 };
  const codes = _expInfoV514.codes;
  V49._expiredHiddenCntV514 = _expInfoV514.hiddenCnt || 0;
  const items = codes.map((c) => {
    const row = findRowByCodeV49(c) || {};
    const qt = V49.liveQt[c] || {};
    const anc = ANCHOR_MAP[c] || {};
    const h = (V49.holdingsMap[c] && !V49.holdingsMap[c].sold) ? V49.holdingsMap[c] : null;
    const hRec = V49.hunterArchive[c] || null;
    const sc = computeUnifiedScore100(c);
    const adRec = (V49.auctionDualMap && V49.auctionDualMap[c]) || null;
    const kwRec = (V49.kwResonanceMap && V49.kwResonanceMap[c]) || null;
    const anRec = (V49.antiNukeLongLegMap && V49.antiNukeLongLegMap[c]) || null;
    const xsRec = (V49.xushiTailMap && V49.xushiTailMap[c]) || null;
    const smRec = (V49.shadowMap && V49.shadowMap[c]) || null;
    const sgRec = (V49.shallowGoldMap && V49.shallowGoldMap[c]) || null;
    const diRec = (V49.darkInflowMap && V49.darkInflowMap[c]) || null;
    const px = Number(qt.price || row.price || (kwRec && kwRec.price) || (anRec && anRec.price) || (xsRec && xsRec.price) || (diRec && diRec.price) || (sgRec && sgRec.price) || anc.c || (adRec && adRec.prev_close) || (smRec && smRec.prev_close) || 0);
    const prevC = Number(qt.prevClose || row.prev_close || (kwRec && kwRec.prev_close) || (anRec && anRec.prev_close) || (xsRec && xsRec.prev_close) || (diRec && diRec.prev_close) || (sgRec && sgRec.prev_close) || anc.c || (adRec && adRec.prev_close) || (smRec && smRec.prev_close) || px);
    const vwap = Number(qt.vwap || row.live_vwap || px);
    const chg = prevC > 0 && px > 0 ? ((px - prevC) / prevC) * 100 : Number(qt.chg || row.change_pct || 0);
    const trigTs = (hRec && hRec.lastTs) || (V49.diagMap[c] && V49.diagMap[c].addedTs) || 0;
    const flowW = Number(qt.calDarkWan ?? (row.lw_3layer && row.lw_3layer.ap_wan) ?? 0);
    const lineKey = detectThreeLineKeyV49(row);
    const _us43 = (getStrategyRules().unified_scoring_v43 || {});
    const _goldOvMax = Number(_us43.golden_slot_ov05_max ?? 15.0);
    const _uc = getUnifiedChipAndResV51(c);
    const uv = evalUnifiedBuyVerdictV51(c);
    const ov05 = _uc.ov05;
    const g60 = _uc.g60;
    const isLightTrap = ov05 <= _goldOvMax;
    const hsl = Number(qt.hsl ?? row.turnover ?? row.hsl ?? 0);
    const resPx = _uc.resPx;
    const distRes = _uc.distResPct;
    const cohort = detectCohortV49(row);
    const lineRank = lineKey === "P2_GAP_K3" ? 3 : (lineKey === "P4_QUAD_K3" ? 2 : (lineKey === "P1_ZT_LOW" ? 1 : 0));
    const od = (!h && lineKey) ? getOpenDecisionBreakdown(c, row, qt) : null;
    const qualTier = uv.qualTier;
    const _da = diRec ? calcDarkAlphaScoreV518(c, row, qt, diRec, px, vwap, chg, hsl, ov05, distRes, g60, sc.score) : null;

    return {
      code: c,
      name: getStockDisplayNameV51(c, row, qt, anc),
      ind: getStockDisplayIndV51(c, row, qt, anc),
      row, qt, holdObj: h, hRec, adRec, kwRec, anRec, xsRec, sgRec, diRec, od, lineKey,
      px, prevC, chg, g60,
      isHold: Boolean(h),
      cohort,
      trigTs,
      flowW,
      lineRank,
      hunterGradeRank: getHunterGradeRankV52(hRec),
      ov05,
      distRes,
      resPx,
      res2Px: _uc.res2Px,
      distResAtr: _uc.distResAtr,
      res1Type: _uc.res1Type,
      isTrueVacuum: _uc.isTrueVacuum,
      isResonanceWall: _uc.isResonanceWall,
      dBreak: _uc.dBreak, dBreakGrade: _uc.dBreakGrade, dBreakIsIron: _uc.dBreakIsIron, sup1Px: _uc.sup1Px,
      obWall: (typeof computeOrderBookWallV575 === "function") ? computeOrderBookWallV575(qt, qt && qt.amtWan, (qt && (qt.vr || qt.vr5)) || (row && row.vr5) || 1.0, Number((qt && qt.chg) || 0) >= 9.5) : null,
      isLowPxLoom: Boolean(px > 0 && px < 2.5),
      effScoreV521: sc.score - (_uc.isResonanceWall ? Number(getV521VacuumReswallSsot().resonance_wall_r0_penalty ?? 15.0) : 0) - (_uc.dBreakIsIron ? 25 : 0) - (((typeof computeOrderBookWallV575 === "function") && computeOrderBookWallV575(qt, qt && qt.amtWan, (qt && (qt.vr || qt.vr5)) || (row && row.vr5) || 1.0, Number((qt && qt.chg) || 0) >= 9.5).wallTag === "HEAVY") ? 12 : 0) - ((px > 0 && px < 2.5 && xsRec) ? 8 : 0),
      isLightTrap,
      darkAlpha: _da,
      darkAlphaScore: _da ? _da.total : -1,
      qualTier,
      hsl,
      uv,
      sc
    };
  });

  // 同板块第2顺延检查：完全基于卡片可见指标（双响 > V52.1真真空置顶 > 轻套 > V52.1共振强墙沉底后有效分 > 线级），顺延进 ⭐备选·同业第2，严禁压入红牌禁买区
  const _maxPerInd = Number(((getStrategyRules().unified_scoring_v43 || {}).golden_slot_max_per_industry) ?? 1);
  const _seenIndCnt = {};
  const preRank = items.slice().sort((a, b) => {
    const dA = (a.row && a.row.is_p1p2_dual) ? 1 : 0;
    const dB = (b.row && b.row.is_p1p2_dual) ? 1 : 0;
    if (dA !== dB) return dB - dA;
    if (b.qualTier !== a.qualTier) return b.qualTier - a.qualTier;
    const vacA = a.isTrueVacuum ? 1 : 0;
    const vacB = b.isTrueVacuum ? 1 : 0;
    if (vacA !== vacB) return vacB - vacA;
    const lA = a.isLightTrap ? 1 : 0;
    const lB = b.isLightTrap ? 1 : 0;
    if (lA !== lB) return lB - lA;
    const effA = Number.isFinite(a.effScoreV521) ? a.effScoreV521 : a.sc.score;
    const effB = Number.isFinite(b.effScoreV521) ? b.effScoreV521 : b.sc.score;
    return (effB - effA) || (b.lineRank - a.lineRank);
  });
  for (const it of preRank) {
    if (!it.isHold && it.cohort === "T1_TODAY" && it.lineRank > 0 && it.qualTier >= 1) {
      const _ik = String(it.ind || "").replace(/（精准）|\(精准\)|行业/g, "").trim();
      if (_ik && _ik !== "A股" && _ik !== "未知" && _ik !== "待识别") {
        const _curCnt = _seenIndCnt[_ik] || 0;
        if (_curCnt >= _maxPerInd) {
          it.sameIndDup = true;
        } else {
          _seenIndCnt[_ik] = _curCnt + 1;
        }
      }
    }
  }

  items.forEach((it) => {
    it.tierInfo = classifyUnifiedTierV52(it, tierCtx);
  });

  items.sort((a, b) => {
    const base = comparePoolItemsV52(a, b, V49.masterPool, V49.sortMode);
    if (base !== 0) {
      const ba = a.tierInfo ? a.tierInfo.prioBucket : 1;
      const bb = b.tierInfo ? b.tierInfo.prioBucket : 1;
      if (ba === 2 && bb === 2) {
        const _gt = (x) => {
          if (x.dBreakIsIron || (x.tierInfo && x.tierInfo.tier === 8)) return 2;
          const rec = (x.kwRec && x.kwRec.is_gray) ? x.kwRec : ((x.anRec && x.anRec.is_gray) ? x.anRec : ((x.xsRec && x.xsRec.is_gray) ? x.xsRec : x.row));
          const c = classifyGrayTierV587(true, rec && rec.v525_reasons, rec);
          return c.tier === "SOFT_GRAY" ? 0 : 1;
        };
        const ga = _gt(a), gb = _gt(b);
        if (ga !== gb) return ga - gb;
      }
    }
    return base;
  });

  const _isAfterCloseTitleV523 = Boolean(sch.isAfterCloseOrOffDay || Number(bj.minutesOfDay || 0) >= 900);
  const poolNames = {
    ALL: "🌐 全站总池", HOLD: "💼 实盘持仓", URGENT: "🚨 急警与卖点",
    KW_RESONANCE: "🔑 关键词共振·超短核武（底→吸马前炮6年+162% · 底→启浅水胜70~80% · 删毒药[攻]）",
    ANTI_NUKE_LONGLEG: "🦵 09:25 反核大长腿（近10日大阳+回撤长下影/昨急跌反核 · CYQ_V2 Db≤1.8 + 广度≥40%保护）",
    XUSHI_TAIL: "🌊 14:50 尾盘蓄势（3模式实时动态切换B版 · M1慢牛抱团/M2全池水下/M3恐慌空仓 · 📌T+1未大涨不破底→拿至T+2高抛）",
    THREE_LINE: _isAfterCloseTitleV523 ? "🎯 明日备战股票" : "🎯 今天可以看的股票", AUCTION_DUAL: "⚡ 09:25 竞价双核（轻盘≤80亿高亮 · 额≥6000万/换≤12% · 六项灰显置底）", DARK_INFLOW: "🧲 暗吸双轨（V52.3 · 6年牛熊终审 A深水/B低位明洗暗吸 · 14:45尾盘确认）", SHADOW: "🧪 盈利影子·💥双击起爆（仅模拟测试·观察池·避雷红牌）", HUNTER: "👀 观察池（模拟对比）", STAR: "⭐ 我收藏的股票", DIAG: "🩺 临时查的股票",
    YEST_3LINE: "📅 昨日三线汇总", YEST_HUNTER: "📅 昨日猎手汇总", YEST_ALL: "📅 昨日总汇总"
  };
  const kwSubNames = {
    PRE_DI_TO_XI_SHALLOW: "🎯马前炮·底→吸潜伏(-3.5~-0.3%·SW2)",
    DI_TO_QI_SHALLOW: "🔥[底→启]浅水超短(-3.5~-0.3%·SW2/3B)",
    DI_3CHART_GAPUP: "🚀[底]3图共振反攻(+1~+5%·SW3)",
    POS_DEEP_SW2: "⚡阶梯共振·深水错杀(-7~-3%·SW2)"
  };
  const kwSubLabel = (V49.masterPool === "KW_RESONANCE" && kwSubNames[V49.subCond]) ? kwSubNames[V49.subCond] : "";
  const shadowSubLabel = (V49.masterPool === "SHADOW" && V49.subCond && V49.subCond.startsWith("SHD_") && window.__SHADOW_ARENA_CACHE && window.__SHADOW_ARENA_CACHE.accounts)
    ? ((window.__SHADOW_ARENA_CACHE.accounts[Number(V49.subCond.slice(4))] || {}).name || "")
    : "";
  const aucDualSubNames = {
    ABOVE_CHAMP: "🔥水上冠军·量+KDJ+CCI(+10%)",
    ABOVE_ALLROUND: "🔥水上全能·量+阳3+KDJ(SW3/T+1)",
    UNDER_CHAMP: "🌊水下冠军(+10%) / 水下稳健(SW3)",
    UNDER_RUNNER: "🌊水下亚军·BIAS+MACD(+10%)"
  };
  const aucDualSubLabel = (V49.masterPool === "AUCTION_DUAL" && aucDualSubNames[V49.subCond]) ? aucDualSubNames[V49.subCond] : "";
  const subLabel = V49.subCond !== "NONE"
    ? " · " + (kwSubLabel || aucDualSubLabel || shadowSubLabel || (THREE_LINE_BENCHMARKS_SSOT[V49.subCond] && THREE_LINE_BENCHMARKS_SSOT[V49.subCond].shortCn) || (HUNTER_6Y_BENCHMARKS_SSOT[V49.subCond] && HUNTER_6Y_BENCHMARKS_SSOT[V49.subCond].shortCn) || "")
    : "";
  if (titleEl) titleEl.textContent = `${poolNames[V49.masterPool] || "股票池"}${subLabel} (${items.length})`;

  if (!items.length) {
    V49.lastPoolOrder = [];
    const _hm = V49.hunterScanMeta || {}; const _hTip = V49.masterPool === "HUNTER" ? `<br><span style="color:var(--gold);">${V49.hunterScanning ? "⏳ 正在全主板扫描通过四道防飞刀铁闸的猎手标的…" : (_hm.seeds > 0 ? `最近已扫全主板活跃 ${_hm.seeds} 只（过四闸 ${_hm.passed4} 只 · 入池 ${_hm.hits} 只 · ${_hm.mode} ${_hm.hm}）` : "盘中自动6s/15s巡航，盘后支持一键回溯今日盘面")}</span><br><button type="button" class="pill-btn gold-act" style="margin-top:8px;padding:5px 10px;" onclick="scanHunterTodayRetroV49(true)">🔄 立即扫描今日全主板猎手</button>` : ""; const _extraTipV517 = V49.masterPool === "DARK_INFLOW"
      ? `<br><span style="font-size:11px;color:#7dd3fc;">点击下方按钮直接用本机国内网络秒扫全主板 -10%~+2% 明暗盘双正标的</span><br><button type="button" class="pill-btn gold-act" style="margin-top:8px;padding:6px 12px;border-color:rgba(14,165,233,0.75);color:#7dd3fc;" onclick="scanDarkInflowLiveV517(true)">📡 立即本机直扫全主板水下暗吸</button>`
      : "";
    const _expHidden = Number(V49._expiredHiddenCntV514 || 0);
    const _expTipV5112 = _expHidden > 0
      ? `<br><span style="color:#fbbf24;font-weight:800;">🕒 当前有 ${_expHidden} 只过时/已收盘失效标的被自动隐藏（等待新批次更新）</span><br><button type="button" class="pill-btn gold-act" style="margin-top:8px;padding:6px 12px;border-color:rgba(248,207,92,0.75);color:#fde68a;" onclick="toggleShowExpiredPicksV5112()">👁️ 显示这 ${_expHidden} 只已过期标的</button>`
      : "";
    const _holdEmptyV564 = V49.masterPool === "HOLD" ? `<div style="margin-top:10px;"><button type="button" class="btn btn-gold" style="padding:8px 16px;font-size:13px;" onclick="openAddHoldingModalV564(event)">➕ 立即录入一笔持仓（代码/名称 + 成本价）</button></div>` : ""; listEl.innerHTML = `<div style="grid-column:1 / -1;padding:26px 12px;text-align:center;color:var(--txt-3);font-size:12px;line-height:1.65;">${V49.masterPool === "HOLD" ? "<b style='color:#fde68a;font-size:13.5px;'>当前还没有记录实盘持仓股</b><br>点下方按钮输入任意股票代码/名称和买入成本即可开始守护" : "当前筛选条件下暂无标的<br>可在上方切换总池，或在下方筛选栏搜诊框输入任意股票代码/名称/贴截图看诊"}${_holdEmptyV564}${_expTipV5112}${_hTip}${_extraTipV517}</div>`;
    return;
  }

  V49.lastPoolOrder = items.map(x => x.code);
  if ((autoSelectFirst || !V49.focusCode) && !items.some(x => x.code === V49.focusCode)) {
    selectFocusStockV49(items[0].code, false);
    return;
  }

  const _expBarV514 = (V49._expiredHiddenCntV514 > 0 || V49.showExpiredPicksV514)
    ? `<div style="grid-column:1/-1;display:flex;justify-content:space-between;align-items:center;padding:5px 10px;border-radius:8px;background:rgba(15,23,42,.55);border:1px solid rgba(148,163,184,.2);font-size:11px;color:var(--txt-3);margin-bottom:2px;">`
      + `<span>🧹 ${V49.showExpiredPicksV514 ? "当前已展开已过买点窗口的旧票（仅供复盘）" : `已自动隐藏 <b>${V49._expiredHiddenCntV514}</b> 只已过今日买点窗口的旧票`}</span>`
      + `<button type="button" class="pill-btn" style="padding:2px 8px;font-size:10.5px;" onclick="V49.showExpiredPicksV514=!V49.showExpiredPicksV514;renderLeftPoolCardsV49(false);">${V49.showExpiredPicksV514 ? "🙈 重新隐藏旧票" : "👁️ 临时查看"}</button>`
      + `</div>`
    : "";
  const _getPrioBucketV518 = (it) => (it.tierInfo ? it.tierInfo.prioBucket : (it.isHold ? 0 : (it.qualTier === 0 ? 2 : 1)));
  let _hiddenGrayCntV532 = 0;
  const _displayItemsV532 = V49.hideGrayUnbuyable
    ? items.filter((it) => {
        const isHide = Boolean(!it.isHold && _getPrioBucketV518(it) === 2);
        if (isHide) _hiddenGrayCntV532++;
        return !isHide;
      })
    : items;

  if (V49.hideGrayUnbuyable && _displayItemsV532.length === 0 && _hiddenGrayCntV532 > 0) {
    V49.lastPoolOrder = [];
    listEl.innerHTML = `${_expBarV514}<div style="grid-column:1 / -1;padding:26px 14px;text-align:center;color:var(--txt-2);font-size:12px;line-height:1.75;background:rgba(15,23,42,0.52);border:1px dashed rgba(148,163,184,0.34);border-radius:10px;">
      <div style="font-size:13.5px;font-weight:900;color:#fde68a;margin-bottom:4px;">🙈「只看可买」模式下当前暂无可买标的</div>
      <div style="color:var(--txt-3);">当前池内共 <b>${_hiddenGrayCntV532}</b> 只标的均处于灰显防守观望或排雷拦截区，已为您自动静音防误买（弱市空仓管住手也是盈利）。</div>
      <button type="button" class="pill-btn gold-act" style="margin-top:10px;padding:6px 14px;" onclick="toggleHideGrayV532()">👁️ 显示全部（含 ${_hiddenGrayCntV532} 只灰显/排雷票）</button>
    </div>`;
    return;
  }

  const _hideGrayBarV532 = (V49.hideGrayUnbuyable && _hiddenGrayCntV532 > 0)
    ? `<div style="grid-column:1/-1;display:flex;justify-content:space-between;align-items:center;padding:5px 10px;border-radius:8px;background:rgba(16,185,129,0.10);border:1px solid rgba(16,185,129,0.36);font-size:11px;color:#a7f3d0;margin-bottom:2px;">`
      + `<span>🙈 只看可买模式：已隐藏 <b>${_hiddenGrayCntV532}</b> 只灰显防守 / 排雷禁买标的</span>`
      + `<button type="button" class="pill-btn" style="padding:2px 8px;font-size:10.5px;" onclick="toggleHideGrayV532()">👁️ 展开全部</button>`
      + `</div>`
    : "";

  const _bCntV518 = [0, 0, 0];
  _displayItemsV532.forEach((it) => { _bCntV518[_getPrioBucketV518(it)]++; });
  let _lastBucketV518 = -1;
  let _sgBuySeqV52 = 0;
  const _showGroupHdrV518 = (V49.masterPool !== "HOLD" && _displayItemsV532.length > 0);
  listEl.innerHTML = _expBarV514 + _hideGrayBarV532 + _displayItemsV532.map((it, idx) => {
    const _ti = it.tierInfo || { tier: 6, prioBucket: 1, badge: "⭐ 备选·好票", badgeStyle: "", limitOrder: null };
    const _pbV518 = _ti.prioBucket;
    let _grpHdrHtmlV518 = "";
    if (_showGroupHdrV518 && _pbV518 !== _lastBucketV518) {
      _lastBucketV518 = _pbV518;
      if (_pbV518 === 0) {
        _grpHdrHtmlV518 = `<div style="grid-column:1/-1;display:flex;justify-content:space-between;align-items:center;padding:5px 10px;border-radius:8px;background:rgba(16,185,129,0.13);border:1px solid rgba(16,185,129,0.42);font-size:11.5px;font-weight:800;color:#6ee7b7;margin:2px 0;"><span>🟢 优先可买区（共 ${_bCntV518[0]} 只 · 与微信推送100%同序）</span><span style="font-size:10.5px;font-weight:700;opacity:0.9;">按 💼在持 → 🥇T1 → 🥈T2 → 🥉T3</span></div>`;
      } else if (_pbV518 === 1) {
        _grpHdrHtmlV518 = `<div style="grid-column:1/-1;display:flex;justify-content:space-between;align-items:center;padding:5px 10px;border-radius:8px;background:rgba(245,158,11,0.11);border:1px solid rgba(245,158,11,0.38);font-size:11.5px;font-weight:800;color:#fde68a;margin:4px 0 2px;"><span>⭐ 备选 / 尾盘观察区（共 ${_bCntV518[1]} 只）</span><span style="font-size:10.5px;font-weight:700;opacity:0.9;">含等回踩 / 同业第2 / 尾盘暗吸</span></div>`;
      } else {
        _grpHdrHtmlV518 = `<div style="grid-column:1/-1;display:flex;justify-content:space-between;align-items:center;padding:5px 10px;border-radius:8px;background:rgba(245,158,11,0.10);border:1px solid rgba(245,158,11,0.42);font-size:11.5px;font-weight:800;color:#fde68a;margin:4px 0 2px;"><span>🟡 软灰候补 / ⛔ 硬灰高危沉底区（共 ${_bCntV518[2]} 只）</span><span style="font-size:10.5px;font-weight:700;opacity:0.92;">琥珀暖色=仅缺板块(轻仓候补) · 深冷暗灰=结构硬伤(已剔除监控舱)</span></div>`;
      }
    }
    let _badgeLbl = _ti.badge;
    const _prioPillV518 = `<span class="sc2-tag" style="${_ti.badgeStyle}">${_badgeLbl}</span>`;
    const _limitPxPillV52 = (_ti.limitOrder && _ti.tier <= 6 && _ti.tier !== 1)
      ? `<span class="sc2-tag" style="${_ti.limitOrder.mode === "direct" ? "background:rgba(16,185,129,0.22);color:#6ee7b7;border:1px solid rgba(16,185,129,0.62);font-weight:900;" : "background:rgba(245,158,11,0.18);color:#fde68a;border:1px solid rgba(245,158,11,0.52);font-weight:800;"}">🎯${_ti.limitOrder.label}</span>`
      : "";
    const actCls = it.code === V49.focusCode ? "active" : "";
    const pCls = it.chg > 0 ? "up" : (it.chg < 0 ? "dn" : "");
    const pxStr = it.px > 0 ? it.px.toFixed(2) : "--";
    const chgStr = it.px > 0 ? `${it.chg >= 0 ? "+" : ""}${it.chg.toFixed(2)}%` : "--%";
    const row = findRowByCodeV49(it.code) || {};
    const anc = ANCHOR_MAP[it.code] || {};
    const qt = V49.liveQt[it.code] || {};
    const hRec = (V49.hunterArchive && V49.hunterArchive[it.code]) || null;
    const lineKey = detectThreeLineKeyV49(row);
    const rul = getEffectiveRulerForStock(it.code);
    const _rSegM = computeRulerLinearSegmentsV5127(it.px, rul, it.uv);
    const barPos = _rSegM.ratio;
    const miniBarBgStyle = _rSegM.valid
      ? `background:linear-gradient(90deg, rgba(255,77,90,0.65) 0%, rgba(255,77,90,0.65) ${_rSegM.p1.toFixed(1)}%, rgba(34,229,139,0.82) ${_rSegM.p1.toFixed(1)}%, rgba(34,229,139,0.82) ${_rSegM.p2.toFixed(1)}%, rgba(248,207,92,0.78) ${_rSegM.p2.toFixed(1)}%, rgba(248,207,92,0.78) ${_rSegM.p3.toFixed(1)}%, rgba(56,189,248,0.78) ${_rSegM.p3.toFixed(1)}%);`
      : "";
    const distRes = Number(it.distRes || 0);
    const lightsNum = Number(row.lights ?? 0);
    const mingW = Number(qt.mingWan ?? (row.lw_3layer && row.lw_3layer.mp_wan) ?? 0);
    const rkStr = String(idx + 1).padStart(2, "0");
    const _adRowChk = (V49.auctionDualMap && V49.auctionDualMap[it.code]) || null;
    const _adGrayEffC = evalEffectiveAdGrayV532(_adRowChk, it.uv && it.uv.chip);
    const _isDualGray = _adGrayEffC.isGray;
    const _v525Rec = (_adRowChk && _adRowChk.v525_tier) ? _adRowChk : ((it.diRec && it.diRec.v525_tier) ? it.diRec : ((it.sgRec && it.sgRec.v525_tier) ? it.sgRec : row));
    const _v525IsS = Boolean(_v525Rec && _v525Rec.v525_is_s === true);
    const _v525RawRsnsC = (_v525Rec && Array.isArray(_v525Rec.v525_reasons)) ? _v525Rec.v525_reasons.filter(Boolean) : [];
    const _v525OnlyResWallC = Boolean(_adGrayEffC.softWallDowngraded && _v525RawRsnsC.length > 0 && _v525RawRsnsC.every(r => /共振强墙/.test(String(r))));
    const _v525IsGray = Boolean(!it.isHold && _v525Rec && _v525Rec.v525_is_gray === true && !_v525OnlyResWallC);
    const _isMacroDefCleanCard = Boolean(!it.isHold && _ti.tier === 7 && _ti.subRole === "MACRO_DEFENSE_CLEAN" && !(it.uv && it.uv.verdictTone === "ban"));
    const _isHardBanCardV568 = Boolean(!it.isHold && (_ti.tier === 8 || (it.uv && it.uv.verdictTone === "ban") || it.dBreakIsIron));
    const _isBlockedCardV532 = Boolean(!it.isHold && (_ti.tier >= 7 || (it.uv && it.uv.verdictTone === "ban") || _isDualGray || _v525IsGray));
    // V58.7 主界面三档分色统一：🟡软灰(琥珀暖色·仅缺板块) vs ⛔硬灰(深冷暗灰·结构硬伤)
    const _anyPoolGrayV587 = Boolean(!it.isHold && (_isBlockedCardV532 || (it.kwRec && it.kwRec.is_gray) || (it.anRec && it.anRec.is_gray) || (it.xsRec && it.xsRec.is_gray)));
    const _grayRecV587 = (it.kwRec && it.kwRec.is_gray) ? it.kwRec : ((it.anRec && it.anRec.is_gray) ? it.anRec : ((it.xsRec && it.xsRec.is_gray) ? it.xsRec : (_adRowChk && _isDualGray ? _adRowChk : _v525Rec)));
    const _grayTierV587 = _isHardBanCardV568
      ? { tier: "HARD_GRAY", badge: it.dBreakIsIron ? "⛔硬灰·贴身巨套" : "⛔硬灰·排雷禁买", shortReason: "排雷禁买" }
      : classifyGrayTierV587(_anyPoolGrayV587, _v525RawRsnsC, _grayRecV587);
    const dimCls = _grayTierV587.tier === "SOFT_GRAY"
      ? "v587-soft-gray"
      : (_grayTierV587.tier === "HARD_GRAY"
        ? "is-dimmed v587-hard-gray"
        : (_isMacroDefCleanCard ? "is-dimmed v50-gray-row v50-defense-row" : ""));
    const actTxt = it.uv ? it.uv.verdictBadge : (it.qualTier === 0 ? `⚪不符合 · ${it.sc.actTag}` : it.sc.actTag);
    const actBadgeCls = it.qualTier === 0 ? "act-sell" : (it.uv && it.uv.verdictTone === "buy" ? "act-buy" : (it.uv && it.uv.verdictTone === "lock" ? "act-lock" : it.sc.actCls));
    const endLbl = rul.isFastT1 ? "目标" : "首压";
    const tmBdg = getStockTimingBadgeV50(it, row, hRec);
    const inStar = V49.starSet.has(it.code);
    const recTrack = getRecommendedExitTrackV50(it.code);
  const exitPill = (!it.isHold && (lineKey || hRec))
      ? `<span class="sc2-tag" style="background:rgba(56,189,248,0.12);color:#7dd3fc;border:1px solid rgba(56,189,248,0.34);">📏${formatExitTrackShortV50(recTrack)}</span>`
      : "";
    const v31Badges = [];
    if (!it.isHold && lineKey) {
      const v31 = (typeof getV31PurificationSsot === "function") ? getV31PurificationSsot() : {};
      const e3g = (typeof DATA !== "undefined" && DATA && DATA.e3_emotion_gate) || {};
      const mb = (typeof DATA !== "undefined" && DATA && DATA.market_breadth) || {};
      const indRankPct = Number(row.ind_rank_pct ?? row.sector_rank_pct ?? NaN);
      const topMax = Number(v31.p2_main_theme_rank_max ?? 25.0);
      const weakMin = Number(v31.p3_ban_weak_sector_rank_gt ?? 75.0);
      if (row.weak_ind_warn || (Number.isFinite(indRankPct) && indRankPct > weakMin)) {
        v31Badges.push('<span class="sc2-tag act-sell">🚫弱行业排雷</span>');
      } else if (Number.isFinite(indRankPct) && indRankPct > 0 && indRankPct <= topMax) {
        v31Badges.push('<span class="sc2-tag act-buy">🔥行业前25%</span>');
      }
      if (e3g.is_climax3) {
        v31Badges.push('<span class="sc2-tag act-sell">⛔高潮3日停开</span>');
      } else if (lineKey === "P2_GAP_K3" && Number(mb.dt_cnt ?? e3g.dt_cnt ?? 99) < 15 && !e3g.is_retreat) {
        v31Badges.push('<span class="sc2-tag act-buy">🌤非退潮</span>');
      }
      const _riskObj = (V49.liveNewsRiskMap && V49.liveNewsRiskMap[it.code]) || row.news_risk || "";
      const _riskTxt = [typeof _riskObj === "string" ? _riskObj : JSON.stringify(_riskObj || ""), String(row.black_swan || ""), Array.isArray(row.bad_red_reasons) ? row.bad_red_reasons.join(" ") : ""].join(" ");
      if (/解禁|限售股上市|定增股上市|unlock/i.test(_riskTxt)) {
        v31Badges.push('<span class="sc2-tag act-sell">⚠️30天解禁雷</span>');
      }
      if (it.isTrueVacuum) {
        v31Badges.push(`<span class="sc2-tag" onclick="openResWallDetailV521(event,'${it.code}')" title="点击查看第一有效阻力墙" style="cursor:pointer;background:rgba(245,158,11,0.18);color:#fde68a;border:1px solid rgba(245,158,11,0.45);">👑真真空无墙(+${Number(it.distRes || 0).toFixed(1)}%)</span>`);
      } else if (it.isResonanceWall) {
        v31Badges.push(`<span class="sc2-tag" onclick="openResWallDetailV521(event,'${it.code}')" title="点击查看多源共振强墙明细" style="cursor:pointer;background:rgba(239,68,68,0.16);color:#fca5a5;border:1px solid rgba(239,68,68,0.45);">🧱多源共振强墙(距${Number(it.distResAtr || 0).toFixed(1)}ATR·已沉底)</span>`);
      }
      if (it.isLightTrap) {
        v31Badges.push('<span class="sc2-tag" style="background:rgba(16,185,129,0.14);color:#6ee7b7;border:1px solid rgba(16,185,129,0.38);">💎轻套≤15%</span>');
      }
      if (lineKey === "P4_QUAD_K3") {
        const scrVal = Number(row.scr ?? anc.scr ?? 0);
        const scrMin = Number(v31.p3_scr_min ?? 14.0);
        if (scrVal >= scrMin) v31Badges.push('<span class="sc2-tag" style="background:rgba(168,85,247,0.14);color:#d8b4fe;border:1px solid rgba(168,85,247,0.38);">📊SCR达标</span>');
        else if (scrVal > 0) v31Badges.push(`<span class="sc2-tag act-wait">⚠️SCR<${scrMin}</span>`);
      }
    }
    // V52.6 全股票统一透出大白话双尺标签（V53.2：禁买/灰显防守卡不再亮绿色催买标签，避免一边喊不买一边喊轻松好拉）
    if (it.uv && it.uv.chip && it.uv.chip.isBreakoutRevived && !_isHardBanCardV568) {
      v31Badges.push(`<span class="sc2-tag" onclick="openResWallDetailV521(event,'${it.code}')" style="cursor:pointer;background:linear-gradient(90deg,rgba(245,158,11,0.34),rgba(34,197,94,0.28));color:#fef08a;border:1px solid rgba(251,191,36,0.85);font-weight:900;">⚡突破复活(冲穿铁板)</span>`);
    }
    if (it.dBreakIsIron) {
      v31Badges.push(`<span class="sc2-tag act-sell" onclick="openResWallDetailV521(event,'${it.code}')" style="cursor:pointer;">🔴贴身巨套(近套${Number(it.ov05 || 0).toFixed(0)}%)</span>`);
    } else if (!_isHardBanCardV568 && Number.isFinite(it.ov05) && it.ov05 < 99) {
      const _ovStyle = it.ov05 <= 5.0 ? "background:rgba(34,197,94,0.14);color:#86efac;border:1px solid rgba(34,197,94,0.38);" : (it.ov05 <= 12.0 ? "background:rgba(245,158,11,0.14);color:#fde68a;border:1px solid rgba(245,158,11,0.38);" : "background:rgba(249,115,22,0.16);color:#fdba74;border:1px solid rgba(249,115,22,0.42);");
      const _ovShortPlain = it.ov05 <= 5.0 ? "🟢轻套好拉" : (it.ov05 <= 12.0 ? "🟡中套阻力" : "🟠套牢偏重");
      v31Badges.push(`<span class="sc2-tag" onclick="openResWallDetailV521(event,'${it.code}')" style="cursor:pointer;${_ovStyle}">${_ovShortPlain}(近套${Number(it.ov05).toFixed(0)}%)</span>`);
    }
    // V57.8 全站10池首页卡片透出实时五档吃墙状态 + 低价织布机警示
    if (it.obWall && it.obWall.hasBook5 && !it.isHold) {
      if (it.obWall.wallTag === "HEAVY") {
        v31Badges.push(`<span class="sc2-tag act-sell" title="卖1~3吃墙>=3分钟，建议避开死墙">${esc(it.obWall.labelPlain)}</span>`);
      } else if (it.obWall.wallTag === "EAT") {
        v31Badges.push(`<span class="sc2-tag" style="background:rgba(249,115,22,0.18);color:#fed7aa;border:1px solid rgba(251,146,60,0.5);">${esc(it.obWall.labelPlain)}</span>`);
      } else if (it.obWall.wallTag === "LIGHT" && !_isHardBanCardV568) {
        v31Badges.push(`<span class="sc2-tag" style="background:rgba(16,185,129,0.14);color:#6ee7b7;border:1px solid rgba(52,211,153,0.4);">${esc(it.obWall.labelPlain)}</span>`);
      }
    }
    if (it.isLowPxLoom && !it.isHold) {
      v31Badges.push(`<span class="sc2-tag act-wait" title="股价低于2.5元，单跳幅度大且易成低价织布机">⚠️低价织布机(&lt;2.5元)</span>`);
    }
    if (!it.isHold && _v525Rec && _v525Rec.v525_tier) {
      const _v525Cfg = (typeof getV525STierDefenseSsot === "function") ? getV525STierDefenseSsot() : {};
      if (_v525IsS) {
        const _sztTag = Number(_v525Rec.v525_sec_zt || 0) >= 4 ? `·行业${Number(_v525Rec.v525_sec_zt)}板` : "";
        v31Badges.unshift(`<span class="sc2-tag" style="background:linear-gradient(90deg,rgba(245,158,11,0.34),rgba(234,88,12,0.30));color:#fef08a;border:1px solid rgba(251,191,36,0.88);box-shadow:0 0 8px rgba(251,191,36,0.26);font-weight:900;">${esc(_v525Cfg.s_badge || "👑S级主攻")}${_sztTag}</span>`);
      } else if (_v525Rec.v525_tier === "AUX_OK" || _v525Rec.v525_is_aux_ok === true) {
        v31Badges.unshift(`<span class="sc2-tag" style="background:rgba(6,182,212,0.14);color:#67e8f9;border:1px solid rgba(34,211,238,0.42);font-weight:800;">${esc(_v525Cfg.aux_pass_badge || "💧浅水达标")}</span>`);
      } else if (_v525IsGray) {
        const _cleanRsns = _adGrayEffC.softWallDowngraded ? _v525RawRsnsC.filter(r => !/共振强墙/.test(String(r))) : _v525RawRsnsC;
        const _rsn = _cleanRsns.length ? _cleanRsns.slice(0, 2).join(" / ") : "非S级·建议观望";
        const _gStyle = _grayTierV587.tier === "SOFT_GRAY"
          ? "background:rgba(245,158,11,0.20);color:#fde68a;border:1px solid rgba(245,158,11,0.60);font-weight:800;"
          : "background:rgba(100,116,139,0.22);color:#cbd5e1;border:1px solid rgba(148,163,184,0.42);font-weight:800;";
        const _gLbl = _grayTierV587.badge || `${_v525Cfg.defense_badge || "⚪防守观望"} · ${_rsn}`;
        v31Badges.unshift(`<span class="sc2-tag v50-gray-pill" style="${_gStyle}">${esc(_gLbl)}</span>`);
      }
    } else if (!it.isHold && _grayTierV587.tier !== "MAIN" && _grayTierV587.badge) {
      const _gStyle2 = _grayTierV587.tier === "SOFT_GRAY"
        ? "background:rgba(245,158,11,0.20);color:#fde68a;border:1px solid rgba(245,158,11,0.60);font-weight:800;"
        : "background:rgba(100,116,139,0.22);color:#fca5a5;border:1px solid rgba(239,68,68,0.42);font-weight:800;";
      v31Badges.unshift(`<span class="sc2-tag v50-gray-pill" style="${_gStyle2}">${esc(_grayTierV587.badge)}</span>`);
    }
    const v31BadgesHtml = v31Badges.join("");
    const kwV53Pills = [];
    const _kwBList = (it.kwRec && Array.isArray(it.kwRec.badges) && it.kwRec.badges.length)
      ? it.kwRec.badges
      : (Array.isArray(row.kw_v53_badges) ? row.kw_v53_badges : []);
    _kwBList.slice(0, 3).forEach((kb) => {
      const s = String(kb || "");
      const isWarn = s.includes("⚠️") || s.includes("🚫") || s.includes("⛔");
      const st = isWarn
        ? "background:rgba(239,68,68,0.16);color:#fca5a5;border:1px solid rgba(239,68,68,0.48);font-weight:800;"
        : "background:rgba(52,211,153,0.14);color:#6ee7b7;border:1px solid rgba(52,211,153,0.46);font-weight:800;";
      kwV53Pills.push(`<span class="sc2-tag" style="${st}">${esc(s)}</span>`);
    });
    const _orthoL = Number((it.kwRec && it.kwRec.ortho_lights) ?? row.ortho_lights ?? 0);
    if (_orthoL > 0) {
      kwV53Pills.push(`<span class="sc2-tag" style="background:rgba(248,207,92,0.14);color:#fde68a;border:1px solid rgba(248,207,92,0.42);">💡新六灯 ${_orthoL}/6</span>`);
    }
    const kwV53PillsHtml = kwV53Pills.join("");
    // V58.28 静态单股卡顶部「四合一作战签」（来源池 + 今天还是明天买 + 动态选股联动灯 + 📷单卡截图）
    const _srcPoolLbl5828 = it.isHold ? "💰实盘持仓"
      : (it.xsRec ? "🌊尾盘蓄势"
        : (it.diRec ? "🧲暗吸双轨"
          : (it.anRec ? "💥09:25反核/长腿"
            : (it.kwRec ? "🔑关键词共振"
              : (_adRowChk ? "⚡09:25竞价双核"
                : (lineKey === "P2_GAP_K3" ? "🟢P2跳空" : (lineKey === "P4_QUAD_K3" ? "🌱P3微盘" : "👑盘中猎手")))))));
    const _isPmBuy5828 = Boolean(it.xsRec || it.diRec);
    const _whenBuyLbl5828 = it.isHold ? "💼实盘护航中"
      : (_isPmBuy5828 ? "🌇今日 14:50 尾盘买"
        : (tmBdg && tmBdg.text ? tmBdg.text : "🌅明早 09:25 竞价买"));
    const _dynMatch5828 = (V49.liveSurgeListV569 || []).find((x) => x && x.code === it.code);
    const _dynPill5828 = _dynMatch5828
      ? (_dynMatch5828.radarTier === "TRUE"
        ? `<span class="v5828-b-dyn hot">🔥动态已点火(${_dynMatch5828.radarEvScore || 85}分)</span>`
        : (_dynMatch5828.radarWallState === "BLOCKED"
          ? `<span class="v5828-b-dyn wall">🧱动态提示撞墙</span>`
          : `<span class="v5828-b-dyn wait">⚡动态监测中</span>`))
      : `<span class="v5828-b-dyn wait">${_isPmBuy5828 ? "📌尾盘潜伏" : "🔗自动进3秒VIP"}</span>`;
    return `${_grpHdrHtmlV518}<div class="stk-card2 ${actCls} ${dimCls}" data-code="${it.code}" onclick="selectFocusStockV49('${it.code}', true)">
      <div class="v5828-battle-bar" onclick="event.stopPropagation()">
        <span class="v5828-b-pool ${_isPmBuy5828 ? "pm" : ""}">${_srcPoolLbl5828}</span>
        <span class="v5828-b-when">${esc(_whenBuyLbl5828)}</span>
        ${_dynPill5828}
        <button type="button" class="v5827-mini-btn sim-btn" onclick="openPaperTradeModalV5831(event,'${it.code}','${esc(it.name)}',${Number(it.px || (it.qt && it.qt.price) || 0)},'${esc(_srcPoolLbl5828)}')" title="一键虚拟模拟买入/卖出（独立账本，不动实盘）">🎮模拟</button>
        <button type="button" class="v5827-mini-btn" onclick="captureCardSnapshotV5826(event,this,'${esc(it.name)}')" title="截取该股高清卡片图">📷</button>
      </div>
      <div class="v50-card-center">
        <div class="v50-card-hd">
          <span class="v50-rk">${rkStr}</span>
          ${_prioPillV518}
          <span class="sc2-nm">${esc(it.name)}</span>
          <span class="sc2-cd">${it.code}</span>
          <span class="sc2-ind">${esc(it.ind || "A股")}</span>
          <span class="sc2-px ${pCls}">${pxStr} <span style="font-size:11.6px;">${chgStr}</span></span>
        </div>
        <div class="v50-card-badges">
          ${_limitPxPillV52}
          <span class="v50-tm-bdg ${tmBdg.cls}">${tmBdg.text}</span>
          <span class="v51-pos-bdg ${classifyPosTierV51(it.uv ? it.uv.chip.g60 : 0).cls}">${classifyPosTierV51(it.uv ? it.uv.chip.g60 : 0).fullBadge}</span>
          <span class="sc2-tag cond">${esc(it.sc.condTag)} · ${_isHardBanCardV568 ? "⛔个股硬雷·禁买" : (_grayTierV587.tier === "SOFT_GRAY" ? `🟡软灰候补(${it.sc.score}分)` : (_grayTierV587.tier === "HARD_GRAY" ? "⛔硬灰观望" : (_isMacroDefCleanCard ? `🛡️大盘防守·空仓观望(个股${it.sc.score}分)` : (_isBlockedCardV532 ? "⚪防守观望" : `综合${it.sc.score}分`))))}</span>
          <span class="sc2-tag ${actBadgeCls} audit-click" onclick="openRiskAuditDetailModalV50(event,'${it.code}')" title="点击查看具体符合项与排雷拦截明细">🔍 ${esc(actTxt)}</span>
          ${exitPill}
          ${v31BadgesHtml}
          ${kwV53PillsHtml}
          ${(it.xsRec) ? `<span class="sc2-tag" style="${it.xsRec.is_gray ? "background:rgba(148,163,184,0.14);color:#cbd5e1;border:1px solid rgba(148,163,184,0.38);" : "background:rgba(6,182,212,0.18);color:#67e8f9;border:1px solid rgba(6,182,212,0.58);font-weight:900;"}">📌 T+1未大涨且不破底→拿至T+2</span>` : ''}
          ${(row.unified_badge && row.unified_badge.tier_badge) ? `<span class="sc2-tag act-wait">${esc(row.unified_badge.tier_badge)}</span>` : ''}
          ${(row.is_p1p2_dual && (lineKey === "P1_ZT_LOW" || lineKey === "P2_GAP_K3")) ? '<span class="v50-p1p2-pill">💎P1+P2双响</span>' : ''}
          ${(it.hsl > 0 && it.hsl < 1.8) ? '<span class="sc2-tag act-lock">🐢偏慢热</span>' : ''}
          ${(!it.isHold && it.cohort === "T1_TODAY" && it.lineRank > 0 && !it.isLightTrap) ? '<span class="sc2-tag act-wait">⚠️近套>15%</span>' : ''}
          ${it.sameIndDup ? '<span class="sc2-tag act-wait">⭐备选·同业第2</span>' : ''}
        </div>
        <div class="v50-ruler-wrap">
          <div class="v50-mini-bar" style="width:100%;${miniBarBgStyle}" title="${esc(rul.anchorLabel)} ${rul.anchorPx} · 损${rul.stopPx} · 半${rul.halfPx} · 压${rul.fullPx}">
            <div class="v50-mini-dot" style="left:${barPos.toFixed(1)}%;"></div>
          </div>
          <div class="v50-ruler-pxs">
            <span>损 ${rul.stopPx > 0 ? rul.stopPx.toFixed(2) : "--"}</span>
            <span style="color:var(--txt-2);font-weight:900;">${rul.isHolding ? `成本 ${rul.anchorPx}` : `买价 ${rul.anchorPx > 0 ? rul.anchorPx.toFixed(2) : "--"}`}</span>
            <span>半 ${rul.halfPx > 0 ? rul.halfPx.toFixed(2) : "--"}</span>
            <span>${endLbl} ${rul.fullPx > 0 ? rul.fullPx.toFixed(2) : "--"}</span>
          </div>
        </div>
        <div class="v50-meta-line" style="justify-content:center;">
          <span>距首压 <b style="color:var(--blue);">${distRes >= 0 ? "+" : ""}${distRes.toFixed(1)}%</b></span>
          <span>近套 <b style="color:${it.ov05 <= 15 ? "var(--dn)" : "var(--warn)"};">${it.ov05 < 99 ? it.ov05.toFixed(1) + "%" : "--"}</b></span>
          ${it.hsl > 0 ? `<span>换 ${it.hsl.toFixed(1)}%</span>` : ""}
          ${lightsNum > 0 ? `<span>${_orthoL > 0 ? `新${_orthoL}灯` : `${lightsNum}灯`}</span>` : (_orthoL > 0 ? `<span>新${_orthoL}灯</span>` : "")}
          ${mingW !== 0 ? `<span class="${mingW >= 0 ? "up" : "dn"}">明${mingW >= 0 ? "+" : ""}${Math.round(mingW)}万</span>` : ""}
        </div>
        ${(!it.isHold && (!_isBlockedCardV532 || _isMacroDefCleanCard) && typeof buildFoolproofOrderGuideV537 === "function") ? (() => {
          const og = buildFoolproofOrderGuideV537(it.code);
          if (!og || !og.orderPx) return "";
          if (_isMacroDefCleanCard) {
            return `<details class="v569-def-ref-details" onclick="event.stopPropagation();">
              <summary class="v569-def-ref-toggle">👁️ 查看参考价（系统不推荐）</summary>
              <div class="v569-def-ref-body" onclick="event.stopPropagation();copyText('${og.orderPx.toFixed(2)}','参考挂单价 ${og.orderPx.toFixed(2)} 元')" title="系统处于大盘防守，此价格仅供手动参考">
                🛡️大盘防守参考价（系统不推荐 · 空仓观望）：${esc(og.shortTip)} <span style="display:inline-block;margin-left:4px;padding:0 5px;border-radius:4px;background:rgba(148,163,184,0.24);color:#e2e8f0;font-weight:900;">点此复制 ${og.orderPx.toFixed(2)}</span>
              </div>
            </details>`;
          }
          return `<div onclick="event.stopPropagation();copyText('${og.orderPx.toFixed(2)}','挂单上限价 ${og.orderPx.toFixed(2)} 元')" title="点击一键复制挂单价格到同花顺" style="margin-top:6px;padding:5px 8px;border-radius:7px;background:rgba(248,207,92,0.11);border:1px solid rgba(248,207,92,0.42);font-size:10.8px;color:#fde68a;line-height:1.45;text-align:left;cursor:pointer;">
            ${esc(og.shortTip)} <span style="display:inline-block;margin-left:4px;padding:0 5px;border-radius:4px;background:rgba(248,207,92,0.22);color:#fff;font-weight:900;">点此复制 ${og.orderPx.toFixed(2)}</span>
          </div>`;
        })() : ""}
        ${(V49.kwResonanceMap && V49.kwResonanceMap[it.code]) ? (() => {
          const kw = V49.kwResonanceMap[it.code];
          const kwDef = evalLivePoolDefenseV568(kw, it.uv && it.uv.chip, "KW");
          const isG = Boolean(kwDef.isDef);
          const vBdg = buildLive0925VerifyBadgeV568(kw, qt, bj, sch);
          const bdC = isG ? "rgba(148,163,184,0.38)" : "rgba(52,211,153,0.52)";
          const bgC = isG ? "rgba(148,163,184,0.08)" : "rgba(16,185,129,0.10)";
          const secTag = Number(kw.sector_zt_cnt || 0) > 0 ? ` · 行业涨停<b>${kw.sector_zt_cnt}</b>家` : "";
          const grayHtml = (isG && kwDef.reason) ? `<div style="margin-bottom:3px;"><span class="v50-gray-pill">${esc(kwDef.reason)}</span></div>` : (kwDef.unfrozen ? `<div style="margin-bottom:3px;"><span style="display:inline-block;padding:1px 6px;border-radius:99px;font-size:10.5px;font-weight:900;background:rgba(16,185,129,0.22);border:1px solid rgba(52,211,153,0.65);color:#6ee7b7;">🔥今日全市场强反抽自动解冻</span></div>` : "");
          const _kwWinBdg = buildSignalWindowBadgeV569(kw.signal_date || (STATE && STATE.kw_resonance_meta && STATE.kw_resonance_meta.trade_date), false, bj, sch);
          return `<div style="margin-top:6px;padding:6px 8px;border-radius:7px;background:${bgC};border:1px solid ${bdC};font-size:11px;color:var(--txt-2);line-height:1.5;text-align:left;">
            ${grayHtml}
            <div>${_kwWinBdg}<b style="color:#6ee7b7;">🔑 ${esc(kw.track_label || "关键词共振超短")}</b> <span style="display:inline-block;padding:1px 6px;border-radius:99px;font-size:10.5px;font-weight:800;margin-left:4px;${vBdg.style}">${esc(vBdg.text)}</span> ｜ 新六灯 <b>${Number(kw.ortho_lights || 0)}/6</b> · 市值 <b>${Number(kw.float_mv || 0).toFixed(1)}亿</b> · 近套 <b>${Number(kw.ov05 || 0).toFixed(1)}%</b>${secTag}</div>
            <div>09:25买带 <b>${esc(kw.buy_band || "")}</b>（目标价 <b>${Number(kw.buy_lo_px || 0).toFixed(2)}~${Number(kw.buy_hi_px || 0).toFixed(2)}</b>）｜ 损 <b>${Number(kw.stop_px || 0).toFixed(2)}</b> · 半 <b>${Number(kw.half_px || 0).toFixed(2)}</b> · 清 <b>${Number(kw.full_px || 0).toFixed(2)}</b></div>
            <div style="color:var(--txt-3);font-size:10.5px;">卖法：${esc(kw.sell_rule || "")} ｜ 实测：${esc(kw.bench_txt || "")}</div>
          </div>`;
        })() : ""}
        ${(V49.xushiTailMap && V49.xushiTailMap[it.code]) ? (() => {
          const xs = V49.xushiTailMap[it.code];
          const isG = Boolean(xs.is_gray);
          const bdC = isG ? "rgba(148,163,184,0.38)" : "rgba(6,182,212,0.56)";
          const bgC = isG ? "rgba(148,163,184,0.08)" : "rgba(6,182,212,0.09)";
          const modePillSt = xs.mode_key === "M1_CLUSTER"
            ? "background:rgba(249,115,22,0.18);border:1px solid rgba(249,115,22,0.52);color:#fdba74;"
            : (xs.mode_key === "M2_DIP_MF"
              ? "background:rgba(6,182,212,0.18);border:1px solid rgba(6,182,212,0.55);color:#67e8f9;"
              : "background:rgba(148,163,184,0.16);border:1px solid rgba(148,163,184,0.45);color:#cbd5e1;");
          const posPill = isG
            ? `<span style="display:inline-block;padding:1px 7px;border-radius:99px;font-size:10.5px;font-weight:800;margin:0 4px 3px 0;background:rgba(148,163,184,0.16);border:1px solid rgba(148,163,184,0.45);color:#cbd5e1;">⚪防守空仓0%</span>`
            : `<span style="display:inline-block;padding:1px 7px;border-radius:99px;font-size:10.5px;font-weight:800;margin:0 4px 3px 0;background:rgba(248,207,92,0.16);border:1px solid rgba(248,207,92,0.48);color:#fde68a;">🟡常规轻仓25%</span>`;
          const holdTipPill = `<span style="display:inline-block;padding:1px 7px;border-radius:99px;font-size:10.5px;font-weight:900;margin:0 4px 3px 0;background:rgba(16,185,129,0.18);border:1px solid rgba(16,185,129,0.55);color:#6ee7b7;">${esc(xs.hold_tip_badge || "📌 T+1未大涨且不破底→多拿1天到T+2高抛")}</span>`;
          const xsCardDt = String(xs.signal_date || (V49.xushiTailMeta && V49.xushiTailMeta.signal_date) || (V49.xushiTailMeta && V49.xushiTailMeta.trade_date) || "");
          const xsDtPill = buildSignalWindowBadgeV569(xsCardDt, true, bj, sch);
          const _qPx = Number((qt && (qt.price || qt.px)) || 0);
          const _qVwap = Number((qt && qt.vwap) || 0);
          const _qChg = Number((qt && qt.chg) || 0);
          const _xsLowNum = Number(xs.low_px || xs.stop_px || 0);
          let xsLivePill = "";
          if (_qPx > 0) {
            if (_xsLowNum > 0 && _qPx < _xsLowNum) {
              xsLivePill = `<span style="display:inline-block;padding:1px 7px;border-radius:99px;font-size:10.5px;font-weight:900;margin:0 4px 3px 0;background:rgba(239,68,68,0.18);border:1px solid rgba(239,68,68,0.55);color:#fca5a5;">⚠️实时破底${_xsLowNum.toFixed(2)}·偏离</span>`;
            } else if (_qVwap > 0 && _qPx >= _qVwap && _qChg >= -0.5) {
              xsLivePill = `<span style="display:inline-block;padding:1px 7px;border-radius:99px;font-size:10.5px;font-weight:900;margin:0 4px 3px 0;background:rgba(34,197,94,0.16);border:1px solid rgba(34,197,94,0.52);color:#86efac;">🟢实时站上均价·有效</span>`;
            } else if (_qChg <= -3.0) {
              xsLivePill = `<span style="display:inline-block;padding:1px 7px;border-radius:99px;font-size:10.5px;font-weight:800;margin:0 4px 3px 0;background:rgba(249,115,22,0.18);border:1px solid rgba(249,115,22,0.52);color:#fdba74;">🟠深水回撤${_qChg.toFixed(1)}%·观望</span>`;
            } else {
              xsLivePill = `<span style="display:inline-block;padding:1px 7px;border-radius:99px;font-size:10.5px;font-weight:800;margin:0 4px 3px 0;background:rgba(148,163,184,0.16);border:1px solid rgba(148,163,184,0.42);color:#cbd5e1;">⚪实时震荡${_qChg >= 0 ? "+" : ""}${_qChg.toFixed(1)}%</span>`;
            }
          }
          const grayHtml = (isG && xs.gray_reason) ? `<div style="margin-bottom:3px;"><span class="v50-gray-pill">${esc(xs.gray_reason)}</span></div>` : "";
          const lowPxS = Number(xs.low_px || xs.stop_px || 0).toFixed(2);
          return `<div style="margin-top:6px;padding:7px 9px;border-radius:8px;background:${bgC};border:1px solid ${bdC};font-size:11px;color:var(--txt-2);line-height:1.55;text-align:left;">
            ${grayHtml}
            <div>${xsDtPill}${xsLivePill}<span style="display:inline-block;padding:1px 7px;border-radius:99px;font-size:10.5px;font-weight:900;margin:0 4px 3px 0;${modePillSt}">${esc(xs.track_label || "🌊14:50尾盘蓄势")}</span>${posPill}${holdTipPill}</div>
            <div>14:50尾盘买带 <b>${esc(xs.buy_band || "14:50现价±0.3%")}</b>（目标价 <b>${Number(xs.buy_lo_px || xs.price || 0).toFixed(2)}~${Number(xs.buy_hi_px || xs.price || 0).toFixed(2)}</b>）｜ 蓄势分 <b>${Number(xs.xs_score || 0).toFixed(1)}</b> · 模型分 <b>${Number(xs.mf_score || 0) >= 0 ? "+" : ""}${Number(xs.mf_score || 0).toFixed(3)}</b> · 底价止损 <b>${lowPxS}</b></div>
            <div style="color:var(--txt-3);font-size:10.5px;">卖法：${esc(xs.sell_rule || "T+1冲+3%~+4%高抛锁利；若T+1未大涨且未破底→多拿1天到T+2冲高卖")} ｜ 实测：${esc(xs.bench_txt || "6年T+2复利+74.0%/OOS+45.2%/PF1.64")}</div>
          </div>`;
        })() : ""}
        ${(V49.antiNukeLongLegMap && V49.antiNukeLongLegMap[it.code]) ? (() => {
          const an = V49.antiNukeLongLegMap[it.code];
          const anDef = evalLivePoolDefenseV568(an, it.uv && it.uv.chip, "AN");
          const isG = Boolean(anDef.isDef);
          const vBdg = buildLive0925VerifyBadgeV568(an, qt, bj, sch);
          const bdC = isG ? "rgba(148,163,184,0.38)" : "rgba(249,115,22,0.52)";
          const bgC = isG ? "rgba(148,163,184,0.08)" : "rgba(249,115,22,0.09)";
          const rawBdgs = (Array.isArray(an.badges) ? an.badges : []).filter(b => !/待次日09:25验真/.test(String(b))).slice(0, 2);
          const bdgHtml = rawBdgs.map(b => `<span style="display:inline-block;padding:1px 6px;border-radius:99px;font-size:10.5px;font-weight:800;margin:0 4px 3px 0;background:rgba(249,115,22,0.16);border:1px solid rgba(249,115,22,0.48);color:#fdba74;">${esc(b)}</span>`).join("")
            + `<span style="display:inline-block;padding:1px 6px;border-radius:99px;font-size:10.5px;font-weight:800;margin:0 4px 3px 0;${vBdg.style}">${esc(vBdg.text)}</span>`;
          const grayHtml = (isG && anDef.reason) ? `<div style="margin-bottom:3px;"><span class="v50-gray-pill">${esc(anDef.reason)}</span></div>` : (anDef.unfrozen ? `<div style="margin-bottom:3px;"><span style="display:inline-block;padding:1px 6px;border-radius:99px;font-size:10.5px;font-weight:900;background:rgba(16,185,129,0.22);border:1px solid rgba(52,211,153,0.65);color:#6ee7b7;">🔥今日全市场强反抽自动解冻</span></div>` : "");
          const _anWinBdg = buildSignalWindowBadgeV569(an.signal_date || (STATE && STATE.anti_nuke_longleg_meta && STATE.anti_nuke_longleg_meta.trade_date), false, bj, sch);
          return `<div style="margin-top:6px;padding:6px 8px;border-radius:7px;background:${bgC};border:1px solid ${bdC};font-size:11px;color:var(--txt-2);line-height:1.5;text-align:left;">
            ${grayHtml}
            <div>${_anWinBdg}${bdgHtml || `<b style="color:#fdba74;">🦵 ${esc(an.track_label || "反核大长腿")}</b>`}</div>
            <div>09:25买带 <b>${esc(an.buy_band || "-6.5%~-0.3%")}</b>（目标价 <b>${Number(an.buy_lo_px || 0).toFixed(2)}~${Number(an.buy_hi_px || 0).toFixed(2)}</b>）｜ 市值 <b>${Number(an.float_mv || 0).toFixed(1)}亿</b> · Db <b>${Number(an.d_break || 0).toFixed(2)}天</b></div>
            <div style="color:var(--txt-3);font-size:10.5px;">卖法：${esc(an.sell_rule || "SW3")} ｜ 口径：${esc(an.bench_txt || "")}</div>
          </div>`;
        })() : ""}
        ${(V49.shallowGoldMap && V49.shallowGoldMap[it.code]) ? (() => {
          const sg = V49.shallowGoldMap[it.code];
          const _isLiveCardV523 = Boolean(sch.isTodayTrade && Number(bj.minutesOfDay || 0) >= 565 && Number(bj.minutesOfDay || 0) < 900);
          const obTxt = _isLiveCardV523
            ? ((sg.bid_ask_ratio_5 != null) ? `五档委比 <b>${Number(sg.bid_ask_ratio_5) >= 0 ? "+" : ""}${Number(sg.bid_ask_ratio_5).toFixed(1)}%</b>` : "五档委比 <b>⏳等09:25</b>")
            : "五档委比 <b>⏳等09:25</b>";
          const amtTxt = (sg.auc_amt_wan != null && Number(sg.auc_amt_wan) > 0)
            ? `竞价额 <b>${Number(sg.auc_amt_wan).toFixed(0)}万</b>`
            : ((sg.day_amt_wan != null && Number(sg.day_amt_wan) > 0) ? `昨/今成交额 <b>${Number(sg.day_amt_wan).toFixed(0)}万</b>` : "");
          const microStr = [obTxt, amtTxt].filter(Boolean).join(" · ");
          return `<div style="margin-top:6px;padding:6px 8px;border-radius:7px;background:rgba(14,165,233,0.09);border:1px solid rgba(14,165,233,0.45);font-size:11px;color:var(--txt-2);line-height:1.5;">
            <div><span style="color:#7dd3fc;font-weight:800;">🌊 浅水低开金矿（09:25直买）</span> ｜ 市值 <b>${Number(sg.float_mv || 0).toFixed(1)}亿</b> · ov05 <b>${Number(sg.ov05 || 0).toFixed(1)}%</b> · 压力空间 <b>${Number(sg.res_dist_pct || 0).toFixed(1)}%</b></div>
            <div>买带 <b>${Number(sg.buy_lo_px || 0).toFixed(2)}~${Number(sg.buy_hi_px || 0).toFixed(2)}</b> (-3.0%~-0.3%) ｜ ${microStr ? `参考：${microStr} ｜ ` : ""}SW3机械退出</div>
          </div>`;
        })() : ""}
        ${(V49.darkInflowMap && V49.darkInflowMap[it.code]) ? (() => {
          const di = V49.darkInflowMap[it.code];
          const isUw = di.tier_key === "UNDERWATER";
          const bdClr = isUw ? "rgba(14,165,233,0.48)" : "rgba(34,197,94,0.45)";
          const bgClr = isUw ? "rgba(14,165,233,0.10)" : "rgba(34,197,94,0.09)";
          const tClr = isUw ? "#7dd3fc" : "#4ade80";
          const da = it.darkAlpha || null;
          const daClr = da ? (da.total >= 70 ? "#fde68a" : (da.total >= 55 ? "#7dd3fc" : "#94a3b8")) : "#94a3b8";
          const daBg = da ? (da.total >= 70 ? "rgba(248,207,92,0.18)" : (da.total >= 55 ? "rgba(14,165,233,0.18)" : "rgba(148,163,184,0.14)")) : "rgba(148,163,184,0.14)";
          const daBd = da ? (da.total >= 70 ? "rgba(248,207,92,0.58)" : (da.total >= 55 ? "rgba(14,165,233,0.48)" : "rgba(148,163,184,0.35)")) : "rgba(148,163,184,0.35)";
          const daBadge = da ? `<span style="display:inline-block;padding:1px 6px;border-radius:99px;background:${daBg};border:1px solid ${daBd};color:${daClr};font-weight:800;margin-left:6px;">暗吸优选 ${da.total.toFixed(1)}分</span>` : "";
          const daLine = da ? `<div style="margin-top:2px;font-size:10.3px;color:var(--txt-3);">吸筹 <b>${da.sFlow}</b>/30 ｜ 筹空 <b>${da.sChip}</b>/25 ｜ 安全 <b>${da.sSafe}</b>/20 ｜ 盘口 <b>${da.sMicro}</b>/10 ｜ 6年因子 <b>${da.sFac >= 0 ? "+" : ""}${da.sFac}</b>${da.pen > 0 ? ` ｜ <span style="color:#fca5a5;">罚-${da.pen}</span>` : ""}</div>` : "";
          return `<div style="margin-top:6px;padding:6px 8px;border-radius:7px;background:${bgClr};border:1px solid ${bdClr};font-size:11px;color:var(--txt-2);line-height:1.5;text-align:left;">
            <div>${di.dual_resonance_safe ? '<span style="display:inline-block;padding:1px 6px;border-radius:99px;background:rgba(248,207,92,0.2);border:1px solid rgba(248,207,92,0.65);color:#fde68a;font-weight:800;margin-right:4px;">👑双重共振</span>' : ''}<b style="color:${tClr};">${esc(di.tier_label || "💎水下暗吸")}</b>${daBadge}${di.deep_drop_warn ? ' <span style="color:#fbbf24;font-weight:800;">⚠️急跌<-5%留意</span>' : ''}</div>
            ${(() => {
              const _qDi = (V49.liveQt && V49.liveQt[it.code]) || {};
              const _mW = Math.round(Number(_qDi.mingWan != null ? _qDi.mingWan : (_qDi.mainNetWan != null ? _qDi.mainNetWan : (di.ming_wan || 0))));
              const _dW = Math.round(Number(_qDi.calDarkWan != null ? _qDi.calDarkWan : (di.an_wan || 0)));
              const _oR = _qDi.outerRatio != null ? ` ｜ 外盘<b>${Number(_qDi.outerRatio).toFixed(0)}%</b>` : "";
              return `<div>明盘 <b class="${_mW >= 0 ? "up" : "dn"}">${_mW >= 0 ? "+" : ""}${_mW}万</b> ｜ 四源暗盘 <b class="${_dW >= 0 ? "up" : "dn"}">${_dW >= 0 ? "+" : ""}${_dW}万</b>${_oR}（占成交 <b>${di.inflow_ratio_pct}%</b> ｜ 市值${di.float_mv ?? "--"}亿）</div>`;
            })()}
            ${daLine}
          </div>`;
        })() : ""}
        ${(V49.masterPool !== "SHADOW" && V49.auctionDualMap && V49.auctionDualMap[it.code]) ? (() => {
          const ad = V49.auctionDualMap[it.code];
          const _vBdgAd = buildLive0925VerifyBadgeV568(ad, qt, bj, sch);
          const bHtml = (ad.badges || []).filter(b => !/待次日09:25验真/.test(String(b))).map((b) => {
            const isUp = String(b).includes("水上");
            const st = isUp
              ? "background:rgba(248,207,92,0.18);border:1px solid rgba(248,207,92,0.58);color:#fde68a;"
              : "background:rgba(56,189,248,0.16);border:1px solid rgba(56,189,248,0.55);color:#7dd3fc;";
            return `<span style="display:inline-block;padding:1px 6px;border-radius:99px;font-size:10.5px;font-weight:800;margin:0 4px 3px 0;${st}">${esc(b)}</span>`;
          }).join("") + `<span style="display:inline-block;padding:1px 6px;border-radius:99px;font-size:10.5px;font-weight:800;margin:0 4px 3px 0;${_vBdgAd.style}">${esc(_vBdgAd.text)}</span>`;
          const _adSigD = String(ad.signal_date || (STATE && STATE.auction_dual_core && STATE.auction_dual_core.signal_date) || "").slice(0, 10);
          const _adWinBdg = buildSignalWindowBadgeV569(_adSigD, false, bj, sch);
          const _isLiveAd = Boolean(sch.isTodayTrade && Number(bj.minutesOfDay || 0) >= 565 && Number(bj.minutesOfDay || 0) < 900 && !(_adSigD && _adSigD >= bj.ymd));
          const openPx = _isLiveAd ? Number(qt.open || 0) : 0;
          const pc0 = Number(qt.prevClose || ad.prev_close || 0);
          const openPct = (_isLiveAd && openPx > 0 && pc0 > 0) ? ((openPx - pc0) / pc0) * 100 : null;
          const hitNow = _isLiveAd && openPct !== null && (
            (ad.side === "above" && openPct >= 1.5 && openPct <= 5.5) ||
            (ad.side === "under" && openPct >= -7.0 && openPct <= -3.0) ||
            (ad.side === "both" && ((openPct >= 1.5 && openPct <= 5.5) || (openPct >= -7.0 && openPct <= -3.0)))
          );
          const _sideNeedTxt = ad.side === "under" ? "明早需水下 -7.0%~-3.0%" : (ad.side === "above" ? "明早需水上 +1.5%~+5.5%" : "明早需水上 +1.5%~+5.5% 或 水下 -7.0%~-3.0%");
          const hitBadge = !_isLiveAd
            ? `<span style="color:var(--txt-3);">⏳等明日09:25开盘落入买带（${_sideNeedTxt}）</span>`
            : (hitNow
              ? `<span style="color:#4ade80;font-weight:800;">⚡竞价已命中(${openPct >= 0 ? "+" : ""}${openPct.toFixed(2)}%)</span>`
              : (openPct !== null ? `<span style="color:var(--txt-3);">今开 ${openPct >= 0 ? "+" : ""}${openPct.toFixed(2)}% (未落入买带)</span>` : `<span style="color:var(--txt-3);">⏳等09:25开盘落入买带</span>`));
          const pxStr2 = (ad.buy_lo_px > 0 && ad.buy_hi_px > 0) ? `目标价 <b>${Number(ad.buy_lo_px).toFixed(2)}~${Number(ad.buy_hi_px).toFixed(2)}</b>` : "";
          const wrapBorder = ad.side === "under" ? "rgba(56,189,248,0.45)" : "rgba(248,207,92,0.48)";
          const wrapBg = ad.side === "under" ? "rgba(14,165,233,0.09)" : "rgba(248,207,92,0.09)";
          const grayPills = (_adGrayEffC.isGray && _adGrayEffC.reasons.length)
            ? `<div style="margin-bottom:3px;">${_adGrayEffC.reasons.map(gr => `<span class="v50-gray-pill">${esc(String(gr).replace(/\[灰·昨炸板套牢\]/g, "[灰·信号日炸板]"))}</span>`).join("")}</div>`
            : (_adGrayEffC.softWallDowngraded ? `<div style="margin-bottom:3px;"><span class="sc2-tag" style="background:rgba(245,158,11,0.14);color:#fde68a;border:1px solid rgba(245,158,11,0.38);">⚠️${esc(_adGrayEffC.softNote)}</span></div>` : "");
          const obR = (_isLiveAd && ad.bid_ask_ratio_5 != null) ? `五档委比 ${Number(ad.bid_ask_ratio_5) >= 0 ? "+" : ""}${Number(ad.bid_ask_ratio_5).toFixed(1)}%` : "";
          const aucW = (ad.auc_amt_wan != null && Number(ad.auc_amt_wan) > 0)
            ? `竞价额 ${Number(ad.auc_amt_wan).toFixed(0)}万`
            : ((ad.day_amt_wan != null && Number(ad.day_amt_wan) > 0) ? `昨/今成交额 ${Number(ad.day_amt_wan).toFixed(0)}万` : "");
          const refMicro = [obR, aucW].filter(Boolean).join(" · ");
          return `<div style="margin-top:6px;padding:6px 8px;border-radius:7px;background:${_adGrayEffC.isGray ? "rgba(148,163,184,0.08)" : wrapBg};border:1px solid ${_adGrayEffC.isGray ? "rgba(148,163,184,0.36)" : wrapBorder};font-size:11px;color:var(--txt-2);line-height:1.5;">
            ${grayPills}
            <div>${_adWinBdg}${bHtml}</div>
            <div>09:25买带 <b>${esc(ad.buy_band || "")}</b>${pxStr2 ? ` ｜ ${pxStr2}` : ""} ｜ ${hitBadge}</div>
            <div style="color:var(--txt-3);font-size:10.5px;">卖法：${esc(ad.sell_rule || "")} ｜ 实测：${esc(ad.bench_txt || "")}${refMicro ? ` ｜ 参考：${refMicro}` : ""}</div>
          </div>`;
        })() : ""}
        ${(V49.masterPool === "SHADOW" && V49.shadowMap && V49.shadowMap[it.code]) ? (() => {
          const sr = V49.shadowMap[it.code];
          const phLbl = sr.phase || (sr.tracks || []).join(" / ") || "资金相态";
          const isAvoid = sr.phase_type === "avoid" || sr.mode === "avoid_alert";
          const isObs = sr.phase_type === "observe" || sr.mode === "observe_only";
          if (isAvoid) {
            return `<div style="margin-top:6px;padding:6px 8px;border-radius:7px;background:rgba(239,68,68,0.14);border:1px solid rgba(239,68,68,0.48);font-size:11px;color:#fecaca;line-height:1.45;text-align:left;">
              <span style="font-weight:800;color:#fca5a5;">🚫 绝对禁买 · ${esc(phLbl)}</span>
              <span style="margin-left:6px;font-size:10.5px;color:#fca5a5;">（避雷红牌 · 持仓注意逃命）</span>
              ${sr.avoid_reason ? `<div style="color:#fecaca;margin-top:2px;">避雷依据：${esc(sr.avoid_reason)}</div>` : ""}
            </div>`;
          }
          if (isObs) {
            return `<div style="margin-top:6px;padding:5px 8px;border-radius:7px;background:rgba(148,163,184,0.12);border:1px solid rgba(148,163,184,0.34);font-size:11px;color:var(--txt-2);line-height:1.45;text-align:left;">
              <span style="font-weight:800;color:var(--txt-2);">👀 只看不买·观察池 · ${esc(phLbl)}</span>
              <span style="margin-left:4px;color:var(--txt-3);">（熊市期未过双正门禁，严禁开仓）</span>
            </div>`;
          }
          const pxBand = (sr.buy_lo_px > 0 && sr.buy_hi_px > 0) ? `模拟买带价 <b>${Number(sr.buy_lo_px).toFixed(2)}~${Number(sr.buy_hi_px).toFixed(2)}</b>` : "";
          return `<div style="margin-top:6px;padding:5px 8px;border-radius:7px;background:rgba(248,207,92,0.10);border:1px solid rgba(248,207,92,0.38);font-size:11px;color:var(--txt-2);line-height:1.45;text-align:left;">
            <span style="color:var(--gold);font-weight:800;">🧪 仅模拟测试·暂勿实盘 · ${esc(phLbl)}</span>
            ${sr.buy_band ? ` ｜ 09:25开盘 <b>${esc(sr.buy_band)}</b>` : ""}${pxBand ? ` ｜ ${pxBand}` : ""}
          </div>`;
        })() : ""}
        ${typeof buildGeminiIntelCardStripV56 === "function" ? buildGeminiIntelCardStripV56(it.code) : ""}
        ${buildV496CardExtraStripHtml(it.code, _isBlockedCardV532)}
      </div>
      <div class="v50-card-actions">
        ${(!it.isHold && V49.masterPool === "SHADOW")
          ? `<button type="button" class="card-act-btn" onclick="event.stopPropagation();showToast('🧪 盈利影子仅模拟追踪，暂勿实盘买入','info',2200);" style="${(V49.shadowMap && V49.shadowMap[it.code] && (V49.shadowMap[it.code].phase_type === "avoid" || V49.shadowMap[it.code].mode === "avoid_alert")) ? "background:rgba(239,68,68,0.18);border-color:rgba(239,68,68,0.45);color:#fca5a5;" : "background:rgba(148,163,184,0.16);border-color:rgba(148,163,184,0.42);color:#cbd5e1;cursor:default;"}">${(V49.shadowMap && V49.shadowMap[it.code] && (V49.shadowMap[it.code].phase_type === "avoid" || V49.shadowMap[it.code].mode === "avoid_alert")) ? "🚫避雷禁买" : "🧪仅模拟·暂勿买"}</button>`
          : ((!it.isHold && (_ti.tier === 8 || (it.uv && it.uv.verdictTone === "ban") || it.dBreakIsIron || (it.sc && it.sc.score < 50)))
            ? `<button type="button" class="card-act-btn" onclick="openRiskAuditDetailModalV50(event,'${it.code}')" style="background:rgba(239,68,68,0.16);border-color:rgba(239,68,68,0.45);color:#fca5a5;font-weight:900;" title="命中硬风控排雷，点看具体原因">⛔禁买</button>`
            : ((!it.isHold && (_ti.tier === 7 || (it.uv && it.uv.verdictTone === "defense")))
              ? `<button type="button" class="card-act-btn" onclick="openRiskAuditDetailModalV50(event,'${it.code}')" style="background:rgba(148,163,184,0.16);border-color:rgba(148,163,184,0.42);color:#cbd5e1;font-weight:800;" title="大盘或环境防守观望，暂不下单，点看明细">👀观望</button>`
              : (it.isHold ? `<button type="button" class="card-act-btn buy" onclick="quickBuyStockFromCardV50(event,'${it.code}')">✏️改成本</button><button type="button" class="card-act-btn" style="background:rgba(248,207,92,0.16);border-color:rgba(248,207,92,0.52);color:#fde68a;" onclick="openHoldSellQuickForCodeV564(event,'${it.code}')">💰平仓</button>` : `<button type="button" class="card-act-btn buy" onclick="quickBuyStockFromCardV50(event,'${it.code}')">🟢买入</button>`)))}
        <button type="button" class="card-act-btn" onclick="copyStockForGeminiV56(event,'${it.code}')" style="background:rgba(99,102,241,0.14);border-color:rgba(99,102,241,0.48);color:#c7d2fe;" title="复制该股全部量化指标+公告给手机Gemini深析">🤖问Gemini</button>
        <button type="button" class="card-act-btn broker-ths" onclick="openBrokerAppWithCodeV50(event,'${it.code}','ths')" title="复制代码并前往同花顺下单">📈同花顺</button>
        <button type="button" class="card-act-btn broker-tdx" onclick="openBrokerAppWithCodeV50(event,'${it.code}','tdx')" title="复制代码并前往通达信下单">💹通达信</button>
        <button type="button" class="card-act-btn star ${inStar ? "starred" : ""}" onclick="toggleStarFromCardV50(event,'${it.code}')">${inStar ? "⭐已自选" : "⭐加自选"}</button>
        ${it.isHold ? `<button type="button" class="card-act-btn del" onclick="deleteHoldingDirectlyV564(event,'${it.code}',false)">🗑️删持仓</button>` : `<button type="button" class="card-act-btn del" onclick="deleteStockFromCardV50(event,'${it.code}')">🗑️删除</button>`}
        <span class="v50-detail-btn">进详情 ›</span>
      </div>
    </div>`;
  }).join("");
}

function toggleHideGrayV532() {
  V49.hideGrayUnbuyable = !V49.hideGrayUnbuyable;
  const btn = document.getElementById("btnToggleHideGrayV532");
  if (btn) {
    btn.textContent = V49.hideGrayUnbuyable ? "👁️显示全部" : "🙈只看可买";
    btn.classList.toggle("gold-act", V49.hideGrayUnbuyable);
  }
  renderLeftPoolCardsV49(false);
  if (typeof showToast === "function") {
    showToast(V49.hideGrayUnbuyable ? "🙈 已开启「只看可买」，灰显防守/排雷票已静音隐藏" : "👁️ 已恢复显示全部标的（含灰显防守/排雷区）", "info", 1800);
  }
}

/* ==================== 双页跳转引擎：主页选股总览 <-> 个股全宽深度详情页 ==================== */
function updateDetailBackBtnLabelV50() {
  const btn = document.getElementById("btnDetailBackHome");
  if (!btn) return;
  if (window.__RETURN_TO_HISTORY_V534) {
    btn.textContent = "← 返回历史验真";
    return;
  }
  if (window.__RETURN_TO_RADAR_V570) {
    btn.textContent = "← 返回异动雷达";
    return;
  }
  if (window.__RETURN_TO_AI_DESK) {
    btn.textContent = "← 返回AI诊股台";
    return;
  }
  if (window.__RETURN_TO_SHADOW_MODAL) {
    btn.textContent = "← 返回影子擂台";
    return;
  }
  const map = {
    SHADOW: "← 返回影子选股",
    THREE_LINE: "← 返回三线选股",
    HOLD: "← 返回持仓",
    HUNTER: "← 返回猎手池",
    STAR: "← 返回自选",
    DIAG: "← 返回新诊池",
    YEST_ALL: "← 返回昨日回顾",
    ALL: "← 返回选股主页"
  };
  btn.textContent = map[V49.masterPool] || "← 返回选股主页";
}

function updateDetailPoolPosBadgeV50() {
  const el = document.getElementById("detailPoolPosBadge");
  if (el) {
    const list = V49.lastPoolOrder || [];
    const idx = list.indexOf(V49.focusCode);
    el.textContent = idx >= 0 ? `当前池第 ${idx + 1} / ${list.length} 只` : "个股深度详情舱";
  }
  updateDetailBackBtnLabelV50();
}

const KEY_AI_DESK_BACKUP_V526 = "DWL_AI_DESK_LOCKED_V526";
let _aiDeskAutoOnV526 = true;
let _aiDeskPollTimerV526 = null;
let _aiDeskRefreshingV526 = false;

function syncAiDeskPersistenceV526(loadFirst = false) {
  if (!V49) return [];
  if (!V49.diagMap || typeof V49.diagMap !== "object") V49.diagMap = {};
  if (loadFirst) {
    try {
      const bak = JSON.parse(localStorage.getItem(KEY_AI_DESK_BACKUP_V526) || "{}") || {};
      Object.keys(bak).forEach((k) => {
        const c = normalizeCode6(k);
        if (c && !V49.diagMap[c] && !(V49.permDeletedSet && V49.permDeletedSet.has(c))) {
          V49.diagMap[c] = bak[k];
        }
      });
    } catch (_) {}
  }
  try {
    localStorage.setItem(KEY_DIAG_CODES, JSON.stringify(V49.diagMap));
    localStorage.setItem(KEY_AI_DESK_BACKUP_V526, JSON.stringify(V49.diagMap));
  } catch (_) {}
  const codes = Object.keys(V49.diagMap).filter(c => normalizeCode6(c));
  const bdg = document.getElementById("aiDiagFabBadge");
  if (bdg) bdg.textContent = String(codes.length);
  return codes;
}

function getAiDeskCodesV526() {
  const codes = syncAiDeskPersistenceV526(true);
  codes.sort((a, b) => Number((V49.diagMap[b] && V49.diagMap[b].addedTs) || 0) - Number((V49.diagMap[a] && V49.diagMap[a].addedTs) || 0));
  return codes;
}

function openAiDiagDeskFromFabV526(fromDetailBack = false) {
  window.__RETURN_TO_AI_DESK = false;
  window.__RETURN_TO_RADAR_V570 = false;
  V49.activePage = "aidesk";
  document.body.classList.remove("v50-page-home", "v50-page-detail", "v50-page-history", "v50-page-radar");
  document.body.classList.add("v50-page-aidesk");
  window.scrollTo({ top: 0, behavior: "instant" });
  renderAiDeskCardsV526();
  refreshAiDeskLiveAndCyqV526(false);
  startAiDeskAutoPollV526();
}

function openStockFromAiDeskV526(code) {
  const c = normalizeCode6(code);
  if (!c) return;
  stopAiDeskAutoPollV526();
  window.__RETURN_TO_AI_DESK = true;
  selectFocusStockV49(c, true);
}

function removeStockFromAiDeskV526(ev, code) {
  if (ev) ev.stopPropagation();
  const c = normalizeCode6(code);
  if (!c) return;
  if (V49.diagMap && V49.diagMap[c]) delete V49.diagMap[c];
  try {
    const bak = JSON.parse(localStorage.getItem(KEY_AI_DESK_BACKUP_V526) || "{}") || {};
    delete bak[c];
    localStorage.setItem(KEY_AI_DESK_BACKUP_V526, JSON.stringify(bak));
    localStorage.setItem(KEY_DIAG_CODES, JSON.stringify(V49.diagMap || {}));
  } catch (_) {}
  syncAiDeskPersistenceV526(false);
  renderAiDeskCardsV526();
  if (typeof renderFilterCabinCountsV49 === "function") renderFilterCabinCountsV49();
  showToast(`已从 AI 盯盘诊股台移除 ${c}`, "info", 1600);
}

function importStarAndHoldToAiDeskV526() {
  const add = [];
  const seen = new Set();
  const pushOne = (code, name) => {
    const c = normalizeCode6(code);
    if (!c || seen.has(c)) return;
    seen.add(c);
    add.push({ code: c, name: name || (ANCHOR_MAP[c] && ANCHOR_MAP[c].name) || c });
  };
  if (V49.holdingsMap) {
    Object.keys(V49.holdingsMap).forEach((k) => {
      if (isHoldingActiveV500(k)) pushOne(k, V49.holdingsMap[k].name);
    });
  }
  if (V49.starSet) {
    Array.from(V49.starSet).forEach((k) => pushOne(k));
  }
  let srcLabel = "自选/持仓股";
  if (!add.length) {
    srcLabel = "今日主战策略池标的";
    [V49.antiNukeLongLegMap, V49.kwResonanceMap, V49.xushiTailMap, V49.auctionDualMap, V49.hunterArchive].forEach((mp) => {
      if (!mp) return;
      Object.keys(mp).forEach((k) => {
        if (add.length < 12) pushOne(k, mp[k] && mp[k].name);
      });
    });
  }
  if (!add.length) return showToast("当前暂无持仓、自选或策略池标的", "warn", 1800);
  add.forEach((it) => {
    if (!V49.diagMap[it.code]) V49.diagMap[it.code] = { code: it.code, name: it.name || it.code, addedTs: Date.now() };
  });
  syncAiDeskPersistenceV526(false);
  renderAiDeskCardsV526();
  refreshAiDeskLiveAndCyqV526(true);
  showToast(`✅ 已同步 ${add.length} 只${srcLabel}进 AI 盯盘诊股台`, "info", 2200);
}

async function submitAiDeskAddV526() {
  const inp = document.getElementById("aiDeskAddInput");
  if (!inp) return;
  const raw = inp.value.trim();
  if (!raw) return showToast("请输入股票代码或名称（支持空格批量添加）", "warn", 1800);
  const tokens = raw.split(/[\s,;，；、|\n]+/).map(s => s.trim()).filter(Boolean);
  const found = [];
  for (const tk of tokens.slice(0, 30)) {
    const m6 = tk.match(/^(\d{6})$/);
    if (m6) {
      const anc = ANCHOR_MAP[m6[1]];
      found.push({ code: m6[1], name: (anc && anc.name) || m6[1] });
      continue;
    }
    const hitLocal = (typeof SEARCH_DICT !== "undefined" && Array.isArray(SEARCH_DICT))
      ? SEARCH_DICT.find(x => x.name === tk || x.code === tk || x.name.includes(tk))
      : null;
    if (hitLocal) {
      found.push({ code: hitLocal.code, name: hitLocal.name });
      continue;
    }
    try {
      const cb = "_dwlAiDeskCb" + Math.floor(Math.random() * 1e6);
      await new Promise((resolve) => {
        window[cb] = (res) => {
          const arr = (res && res.QuotationCodeTable && res.QuotationCodeTable.Data) || [];
          const hit = arr.find(x => /^(0|3|6|8|4|9)/.test(String(x.Code || "")));
          if (hit) found.push({ code: normalizeCode6(hit.Code), name: hit.Name || hit.Code });
          delete window[cb];
          resolve();
        };
        loadJsonpScript(`https://searchapi.eastmoney.com/api/suggest/get?input=${encodeURIComponent(tk)}&type=14&token=D43BF722C8E33BDC906FB84D85E326E8&count=5&cb=${cb}`, 1800).catch(resolve);
      });
    } catch (_) {}
  }
  if (!found.length) return showToast("未识别到有效股票代码或名称", "warn", 1800);
  inp.value = "";
  found.forEach((it) => {
    const c = normalizeCode6(it.code);
    if (c) V49.diagMap[c] = { code: c, name: it.name || c, addedTs: Date.now() };
  });
  syncAiDeskPersistenceV526(false);
  renderAiDeskCardsV526();
  await refreshAiDeskLiveAndCyqV526(true);
  showToast(`✅ 已添加 ${found.length} 只股票至 AI 盯盘诊股台（已永久保存）`, "info", 2200);
}
