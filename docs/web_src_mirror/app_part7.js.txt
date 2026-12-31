
    <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap;">
      <div style="display:flex;gap:5px;flex-wrap:wrap;">${pills}</div>
      <div style="display:flex;gap:5px;flex-wrap:wrap;">
        <button type="button" class="pill-btn" onclick="purgeAllTestLedgerItemsV49()">🧹清测试单</button>
        <button type="button" class="pill-btn gold-act" onclick="toggleManualLedgerAddBoxV565()">＋补录一笔</button>
      </div>
    </div>

    <div id="manualLedgerAddBoxV565" style="display:none;background:var(--inset);padding:9px;border-radius:9px;border:1px solid var(--border);">
      <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(100px,1fr));gap:6px;margin-bottom:7px;">
        <input type="text" id="mlCodeInp565" class="f-inp num" placeholder="代码 如600519">
        <input type="text" id="mlNameInp565" class="f-inp" placeholder="名称(选填)">
        <input type="number" step="0.001" id="mlBuyPxInp565" class="f-inp num" placeholder="买入价">
        <input type="number" step="0.001" id="mlSellPxInp565" class="f-inp num" placeholder="卖出价">
        <input type="date" id="mlDateInp565" class="f-inp num" value="${getBjNow().ymd}">
      </div>
      <div style="display:flex;gap:6px;">
        <input type="text" id="mlNoteInp565" class="f-inp" placeholder="备注（如：实盘止盈/止损）" style="flex:1;">
        <button type="button" class="btn btn-gold" onclick="submitManualLedgerEntryV565()">💾 写入账本</button>
      </div>
    </div>

    <div style="display:flex;flex-direction:column;gap:6px;">${listHtml}</div>
  `;
}

function toggleManualLedgerAddBoxV565() {
  const b = document.getElementById("manualLedgerAddBoxV565");
  if (b) b.style.display = b.style.display === "none" ? "block" : "none";
}

function submitManualLedgerEntryV565() {
  const c = normalizeCode6(document.getElementById("mlCodeInp565").value);
  const nm = String(document.getElementById("mlNameInp565").value || getStockDisplayNameV51(c) || c).trim();
  const bp = Number(document.getElementById("mlBuyPxInp565").value);
  const sp = Number(document.getElementById("mlSellPxInp565").value);
  const dt = String(document.getElementById("mlDateInp565").value || getBjNow().ymd).trim();
  const note = String(document.getElementById("mlNoteInp565").value || "手工补录交割").trim();
  if (!c || !(bp > 0) || !(sp > 0)) return showToast("⚠️ 请填写 6 位代码、买入价与卖出价", "warn", 2200);
  const gross = Number((((sp - bp) / bp) * 100).toFixed(2));
  const net = Number((gross - 0.20).toFixed(2));
  V49.ledgerList.unshift({
    id: `TRD_${Date.now()}_${c}`, code: c, name: nm,
    buy_date: dt, buy_price: Number(bp.toFixed(3)), sell_date: dt, sell_price: Number(sp.toFixed(3)),
    gross_pct: gross, net_pct: net, is_test: false, note, closed_at: getBjNow().full
  });
  persistLocalHoldingsAndLedgerV49();
  renderLedgerDrawerBodyV49();
  renderClosedLedgerTabV565();
  showToast(`✅ 已补录交割 ${esc(nm)}(${c})：净${net >= 0 ? "+" : ""}${net.toFixed(2)}%`, "ok", 2600);
  if (getPat() && REPO && REPO.indexOf("/") !== -1) atomicPushThreeLedgersToGithubV49(`chore(ledger): 手工补录交割 ${c}`);
}

toggleEditLedgerItemV49 = function (id) {
  V49.editingLedgerId = (V49.editingLedgerId === id) ? "" : String(id || "");
  renderClosedLedgerTabV565();
};

saveEditedLedgerItemV49 = function (id) {
  const item = (V49.ledgerList || []).find((t, idx) => String(t.id || idx) === String(id));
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
  renderClosedLedgerTabV565();
  showToast(`✅ 已重算 ${esc(item.name)} 净收益 ${item.net_pct >= 0 ? "+" : ""}${item.net_pct.toFixed(2)}%`, "ok", 2400);
  if (getPat() && REPO && REPO.indexOf("/") !== -1) atomicPushThreeLedgersToGithubV49(`chore(ledger): 修正交割记录 ${item.code}`);
};

deleteSingleLedgerItemV49 = function (id) {
  const before = (V49.ledgerList || []).length;
  V49.ledgerDelTombs[String(id)] = Date.now();
  _saveLedgerDelTombsV565();
  V49.ledgerList = (V49.ledgerList || []).filter((t, idx) => String(t.id || idx) !== String(id));
  if (V49.ledgerList.length === before) return;
  persistLocalHoldingsAndLedgerV49();
  renderLedgerDrawerBodyV49();
  renderClosedLedgerTabV565();
  showToast("🗑️ 已删除该条交割记录（不会再复活）", "info", 2200);
  if (getPat() && REPO && REPO.indexOf("/") !== -1) atomicPushThreeLedgersToGithubV49("chore(ledger): 删除误录交割记录");
};

purgeAllTestLedgerItemsV49 = function () {
  const tests = (V49.ledgerList || []).filter(t => Boolean(t.is_test));
  if (!tests.length) return showToast("当前账本纯净，无测试单需清理", "info", 2000);
  tests.forEach((t, idx) => { V49.ledgerDelTombs[String(t.id || idx)] = Date.now(); });
  _saveLedgerDelTombsV565();
  V49.ledgerList = (V49.ledgerList || []).filter(t => !t.is_test);
  persistLocalHoldingsAndLedgerV49();
  renderLedgerDrawerBodyV49();
  renderClosedLedgerTabV565();
  showToast(`🧹 已清理 ${tests.length} 笔测试单`, "ok", 2400);
  if (getPat() && REPO && REPO.indexOf("/") !== -1) atomicPushThreeLedgersToGithubV49(`chore(ledger): 一键清理${tests.length}笔测试单`);
};

async function renderAiBriefTomorrowTabV565() {
  const box = document.getElementById("watch5dBodyBox");
  if (!box) return;
  box.innerHTML = `<div style="padding:18px;text-align:center;color:var(--txt-3);font-size:12px;">⏳ 正在同步最新 15:20 AI 盘后复盘与明日备战清单…</div>`;
  try {
    const r = await fetchWithTimeoutV5124(`./daily_review_latest.json?_=${Date.now()}`, { cache: "no-store" }, 4500);
    if (r && r.ok) V49.dailyReviewCache = await r.json();
  } catch (_) {}

  const dr = V49.dailyReviewCache || {};
  const aiBrief = dr.ai_evening_brief || null;
  const mb = (STATE && STATE.market_breadth) || {};
  const e3 = (STATE && STATE.e3_emotion_gate) || {};
  const sch = getPickAndPrepScheduleV51();

  const aiHtml = aiBrief ? `
    <div style="padding:10px 12px;border-radius:10px;background:rgba(99,102,241,0.10);border:1px solid rgba(99,102,241,0.42);font-size:11.6px;line-height:1.65;">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap;margin-bottom:5px;">
        <b style="color:#c7d2fe;">🤖 Gemini 15:20 盘后大白话总复盘 (${esc(dr.review_date || STATE.trade_date || "")})</b>
        <span style="font-size:10px;color:var(--txt-3);">${esc(aiBrief.model || "Gemini")} · ${esc(dr.generated_at || "")}</span>
      </div>
      ${aiBrief.market_summary ? `<div>📌 <b>盘面定性</b>：${esc(aiBrief.market_summary)}</div>` : ""}
      ${aiBrief.review_lesson ? `<div>🎯 <b>复盘总结</b>：${esc(aiBrief.review_lesson)}</div>` : ""}
      ${aiBrief.tomorrow_plan ? `<div style="margin-top:4px;padding:6px 8px;border-radius:7px;background:rgba(248,207,92,0.12);border:1px solid rgba(248,207,92,0.38);color:#fde68a;"><b>⚡ ${esc(sch.prepLabel)} 09:25 行动口令</b>：${esc(aiBrief.tomorrow_plan)}</div>` : ""}
      ${aiBrief.risk_alert ? `<div style="margin-top:4px;color:#fca5a5;">🚨 <b>风险红灯</b>：${esc(aiBrief.risk_alert)}</div>` : ""}
    </div>
  ` : `
    <div style="padding:10px 12px;border-radius:10px;background:var(--inset);border:1px solid var(--border-sub);font-size:11.5px;line-height:1.6;">
      <div style="font-weight:900;color:var(--gold);margin-bottom:4px;">🌡️ 最新市场气象 (${esc(STATE.trade_date || "--")})</div>
      <div>全市场上涨广度 <b>${mb.up_ratio != null ? Number(mb.up_ratio).toFixed(1) + "%" : "--"}</b> ｜ 涨停 <b>${mb.zt_cnt ?? "--"}</b> 家 / 跌停 <b>${mb.dt_cnt ?? "--"}</b> 家 ｜ ${esc(e3.label || "正常")}</div>
      <div style="font-size:10.8px;color:var(--txt-3);margin-top:3px;">下一个交易日 15:20 收盘后，此处会自动生成 Gemini 大白话盘后复盘与次日 09:25 盯盘口令。</div>
    </div>
  `;

  const prepList = [];
  const seenP = new Set();
  const pushPrep = (c, nm, tag, band, isGray, grayRsn) => {
    const code6 = normalizeCode6(c);
    if (!code6 || seenP.has(code6)) return;
    seenP.add(code6);
    prepList.push({ code: code6, name: nm || getStockDisplayNameV51(code6), tag, band: band || "", isGray: Boolean(isGray), grayRsn: grayRsn || "" });
  };
  Object.values(V49.kwResonanceMap || {}).forEach(x => pushPrep(x.code, x.name, "🔑关键词共振", x.buy_band, x.is_gray, x.gray_reason));
  Object.values(V49.antiNukeLongLegMap || {}).forEach(x => pushPrep(x.code, x.name, x.track_label || "🦵反核大长腿", x.buy_band, x.is_gray, x.gray_reason));
  Object.values(V49.xushiTailMap || {}).forEach(x => pushPrep(x.code, x.name, x.track_label || "🌊14:50尾盘蓄势", x.buy_band, x.is_gray, x.gray_reason));
  Object.values(V49.auctionDualMap || {}).forEach(x => pushPrep(x.code, x.name, x.track_label || "⚡竞价双核", x.buy_band, x.is_gray, x.gray_reason));
  (STATE.rows || []).filter(r => r && detectThreeLineKeyV49(r)).forEach(r => pushPrep(r.code, r.name, detectThreeLineKeyV49(r), "", r.v525_is_gray, (r.v525_reasons || [])[0] || ""));

  const prepHtml = prepList.length ? prepList.slice(0, 15).map((it) => {
    const g = (typeof getGeminiIntelForCodeV56 === "function") ? getGeminiIntelForCodeV56(it.code) : null;
    const gTag = g ? `<span style="font-size:10px;padding:1px 5px;border-radius:4px;font-weight:800;${g.verdict === "RED_BLACK_SWAN" ? "background:rgba(239,68,68,0.22);color:#fca5a5;" : (g.verdict === "YELLOW_CAUTION" ? "background:rgba(245,158,11,0.18);color:#fde68a;" : "background:rgba(99,102,241,0.14);color:#c7d2fe;")}">${esc(g.badge || "")}</span>` : "";
    return `<div onclick="closeModal('ledgerDrawerModal');selectFocusStockV49('${it.code}',true)" style="cursor:pointer;padding:7px 9px;background:var(--inset);border:1px solid ${it.isGray ? "rgba(148,163,184,0.25)" : "rgba(248,207,92,0.36)"};border-radius:8px;display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap;font-size:11.5px;">
      <div style="display:flex;align-items:center;gap:5px;flex-wrap:wrap;">
        <b>${esc(it.name)}</b> <span style="color:var(--txt-3);">${it.code}</span>
        <span style="font-size:10.4px;color:var(--gold);">${esc(it.tag)}</span>
        ${gTag}
      </div>
      <div style="font-size:10.8px;color:${it.isGray ? "var(--txt-3)" : "#6ee7b7"};">
        ${it.band ? `买带 ${esc(it.band)}` : ""}${it.isGray ? ` · ⚪防守(${esc(it.grayRsn.slice(0, 12) || "观望")})` : " · 🟢主攻"}
      </div>
    </div>`;
  }).join("") : `<div style="padding:14px;text-align:center;color:var(--txt-3);font-size:11.5px;background:var(--inset);border-radius:8px;">当前暂无明日备战池标的（弱市空仓也是策略）</div>`;

  box.innerHTML = `
    ${aiHtml}
    <div>
      <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap;margin-bottom:6px;">
        <span style="font-size:12px;font-weight:900;color:var(--gold);">🎯 ${esc(sch.prepLabel)} 09:25 备战池速览（共 ${prepList.length} 只 · 含 AI 排雷标）</span>
        <button type="button" class="pill-btn gold-act" onclick="closeModal('ledgerDrawerModal');openHistoryVerifyPageV534('ALL')">📊 打开 60 天策略历史验真 ›</button>
      </div>
      <div style="display:flex;flex-direction:column;gap:5px;">${prepHtml}</div>
    </div>
  `;
}

const _origOpenAddV564 = openAddHoldingModalV564;
openAddHoldingModalV564 = function (ev) {
  _origOpenAddV564(ev);
  const shInp = document.getElementById("holdSharesInp");
  if (shInp) shInp.value = "";
};

const _origOpenEditV564 = openHoldEditModalForCurrent;
openHoldEditModalForCurrent = function (optCode) {
  _origOpenEditV564(optCode);
  const c = normalizeCode6(optCode || V49._holdModalCode || V49.focusCode);
  const h = (c && V49.holdingsMap[c] && !V49.holdingsMap[c].sold) ? V49.holdingsMap[c] : null;
  const shInp = document.getElementById("holdSharesInp");
  if (shInp) shInp.value = (h && Number(h.shares) > 0) ? String(h.shares) : "";
};

saveHoldingUnifiedV49 = async function () {
  const stkInp = document.getElementById("holdStockInput");
  const rawStk = stkInp ? stkInp.value.trim() : "";
  let c = normalizeCode6(V49._holdModalCode || rawStk || V49.focusCode);
  let resolvedName = "";
  if (rawStk) {
    const mIn = rawStk.match(/(\d{6})/);
    if (!mIn || (V49._holdModalCode && mIn[1] !== V49._holdModalCode)) {
      const hit = await resolveStockInputForHoldV564(rawStk);
      if (hit && hit.code) { c = hit.code; resolvedName = hit.name || ""; }
    } else if (mIn) {
      c = mIn[1];
    }
  }
  const cost = Number(document.getElementById("holdCostInp").value);
  if (!c) return showToast("⚠️ 请先输入 6 位股票代码或股票名称", "warn", 2400);
  if (!(cost > 0)) return showToast("⚠️ 请输入有效的买入成本价", "warn", 2200);
  V49._holdModalCode = c;
  V49.focusCode = c;

  const qt = V49.liveQt[c] || {};
  const row = findRowByCodeV49(c) || {};
  const anc = ANCHOR_MAP[c] || {};
  const bj = getBjNow();
  const halfPx = Number(document.getElementById("holdHalfPxInp").value || 0);
  const peakPx = Number(document.getElementById("holdPeakPxInp").value || qt.price || cost);
  const sharesVal = Math.max(0, Math.round(Number((document.getElementById("holdSharesInp") && document.getElementById("holdSharesInp").value) || 0)));
  const dtInp = document.getElementById("holdDateInp");
  const holdDate = (dtInp && /^\d{4}-\d{2}-\d{2}$/.test(dtInp.value)) ? dtInp.value : ((V49.holdingsMap[c] && V49.holdingsMap[c].hold_date) || bj.ymd);
  const finalName = resolvedName || getStockDisplayNameV51(c, row, qt, anc);

  delete V49.soldTombs[c];
  if (V49.unstarredTombs) delete V49.unstarredTombs[c];
  if (V49.permDeletedSet) V49.permDeletedSet.delete(c);
  if (V49.dismissedTodaySet) V49.dismissedTodaySet.delete(c);
  try {
    localStorage.setItem(KEY_UNSTAR_TOMBS_V50, JSON.stringify(V49.unstarredTombs || {}));
    localStorage.setItem(KEY_PERM_DEL_V50, JSON.stringify(Array.from(V49.permDeletedSet || [])));
    localStorage.setItem(`DWL_V50_DISMISSED_${bj.ymd}`, JSON.stringify(Array.from(V49.dismissedTodaySet || [])));
  } catch (_) {}
  V49.holdingsMap[c] = {
    code: c,
    name: finalName,
    hold_cost: Number(cost.toFixed(3)),
    shares: sharesVal,
    hold_peak: Number(Math.max(cost, peakPx).toFixed(3)),
    hold_half_sell_px: halfPx > 0 ? Number(halfPx.toFixed(3)) : null,
    hold_date: holdDate,
    exit_track: document.getElementById("holdExitTrackSel").value || "SW3_MA5_H35",
    is_test: Boolean(document.getElementById("holdIsTestChk").checked),
    sold: false,
    updated_at: bj.full
  };
  if (row && row.code) row.hold_cost = Number(cost.toFixed(3));
  saveStockNameCacheV51(c, finalName, getStockDisplayIndV51(c, row, qt, anc));
  persistLocalHoldingsAndLedgerV49();
  closeModal("holdEditModal");
  renderAllV49();
  if (typeof renderLedgerDrawerBodyV49 === "function") renderLedgerDrawerBodyV49();

  const hasPat = Boolean(getPat() && REPO && REPO.indexOf("/") !== -1);
  showToast(`✅ 已记入持仓 ${esc(finalName)}(${c}) · 成本 ${cost.toFixed(2)}元${sharesVal > 0 ? ` · ${sharesVal}股` : ""}${hasPat ? "（同步云端中…）" : "（已存本机；实盘账本已更新）"}`, "ok", 3200);
  if (hasPat) atomicPushThreeLedgersToGithubV49(`chore(hold): 记持仓/改成本 ${c} @ ${cost}`);

  if (!V49.liveQt[c] || !V49.liveQt[c].price || finalName === c) {
    fetchTencentL1Batch([c]).then((l1) => {
      if (l1 && l1[c]) {
        mergeFourSourceQuoteV49(c, l1[c], null);
        if (V49.holdingsMap[c] && !V49.holdingsMap[c].sold) {
          if (l1[c].name) V49.holdingsMap[c].name = l1[c].name;
          if (l1[c].price > 0) V49.holdingsMap[c].hold_peak = Math.max(Number(V49.holdingsMap[c].hold_peak || 0), Number(l1[c].price));
          persistLocalHoldingsAndLedgerV49();
          renderAllV49();
          if (typeof renderLedgerDrawerBodyV49 === "function") renderLedgerDrawerBodyV49();
        }
      }
    }).catch(() => {});
  }
};

async function triggerGeminiNewsIntelRefreshV56() {
  if (V49.geminiRefreshing) return;
  V49.geminiRefreshing = true;
  renderFilterCabinCountsV49();
  try {
    await loadGeminiNewsIntelJsonV56(true);
    const hasPat = Boolean((typeof getPat === "function" && getPat()) || (() => { try { return (typeof KEY_PAT !== "undefined" ? localStorage.getItem(KEY_PAT) : "") || localStorage.getItem("dwl_gh_pat"); } catch (_) { return ""; } })());
    if (hasPat) {
      try {
        await ghReq("actions/workflows/system.yml/dispatches", "POST", { ref: "main", inputs: { run_mode: "watch_only", force_gemini_news: true } });
        showToast("🤖 已同步最新 AI 公告研判，并已触发云端强制重扫全池新闻（约 1 分钟后自动更新）", "ok", 4200);
      } catch (_) {
        showToast("🤖 已拉取最新云端 Gemini 公告新闻研判结果", "ok", 2600);
      }
    } else {
      const cnt = Object.keys(V49.geminiIntelMap || {}).length;
      showToast(`🤖 已同步最新云端 Gemini 公告新闻研判（覆盖 ${cnt} 只标的）`, "ok", 2600);
    }
  } finally {
    V49.geminiRefreshing = false;
    renderFilterCabinCountsV49();
  }
}

window.runV49SuperCockpitSelfCheck = function () {
  const reqIds = [
    "v49TopShell", "liveAlertRiskCabin", "dualRowFilterCabin", "v49MainGrid",
    "leftPoolList", "rightDetailCabin", "shareExportModal", "ledgerDrawerModal",
    "settingsToolboxModal", "holdEditModal", "btnLeftCopy4", "btnLeftSnap4", "btnRightCopy4", "btnRightSnap4"
  ];
  const domOk = reqIds.every(id => Boolean(document.getElementById(id)));
  const fakeKnife = evalUnderwaterAntiKnife4Gates("002685", { price: 9.2, prevClose: 10.0, low: 9.0, vwap: 9.35, outerRatio: 48, activeNetWan: -200 }, { g60: 52.0, ov05: 22.0, res: 9.6 }, {});
  const knifeBlockedOk = fakeKnife.passed === false && fakeKnife.isFishingKnifeTrap === true && fakeKnife.badge.includes("严禁接刀");
  const singleTimerOk = TradingClockSchedulerV49.timerId !== null;
  const themes7Ok = document.querySelectorAll("#theme7BtnGroup [data-skin]").length === 4;
  const copy4FnsOk = typeof openShareExportModalV49 === "function" && typeof buildExportTextV49 === "function" && typeof buildExportCanvasDataUrlV49 === "function";
  const ledger3TabsOk = document.querySelectorAll("#ledgerDrawerModal [data-ldgtab]").length >= 3;
  return {
    version: EMBEDDED_TPL_VER_SHORT,
    domOk,
    knifeBlockedOk,
    singleTimerOk,
    themes7Ok,
    copy4FnsOk,
    ledger3TabsOk,
    allPassed: Boolean(domOk && knifeBlockedOk && singleTimerOk && themes7Ok && copy4FnsOk && ledger3TabsOk)
  };
};

/* ==================== V56.6 全新实盘账本启新(清历史旧账) × Gemini 选股池&持仓股随时消息催化与建议 ==================== */
const LEDGER_FRESH_EPOCH_V566 = "2026-12-27_FRESH_START";
const LEDGER_MIN_VALID_DATE_V566 = "2026-12-27";
const KEY_LEDGER_EPOCH_DONE_V566 = "DWL_LEDGER_FRESH_EPOCH_V566";

function _isLedgerTradeAfterResetV566(t) {
  if (!t || typeof t !== "object") return false;
  const d = String(t.sell_date || t.closed_at || t.buy_date || "").slice(0, 10);
  if (!d) return false;
  return d >= LEDGER_MIN_VALID_DATE_V566;
}

function enforceLedgerFreshStartEpochV566() {
  try {
    const done = localStorage.getItem(KEY_LEDGER_EPOCH_DONE_V566);
    const beforeLen = Array.isArray(V49.ledgerList) ? V49.ledgerList.length : 0;
    const filtered = (Array.isArray(V49.ledgerList) ? V49.ledgerList : []).filter(_isLedgerTradeAfterResetV566);
    if (done !== LEDGER_FRESH_EPOCH_V566 || filtered.length !== beforeLen) {
      V49.ledgerList = filtered;
      V49.journalRecords = (Array.isArray(V49.journalRecords) ? V49.journalRecords : []).filter(r => r && (r.status === "OPEN" || _isLedgerTradeAfterResetV566(r)));
      V49.forwardPayloadCache = null;
      try { localStorage.setItem(KEY_LEDGER_CACHE, JSON.stringify(V49.ledgerList)); } catch (_) {}
      try { localStorage.removeItem(KEY_JOURNAL_CACHE); } catch (_) {}
      try { localStorage.setItem(KEY_LEDGER_EPOCH_DONE_V566, LEDGER_FRESH_EPOCH_V566); } catch (_) {}
    }
    // V56.8 幽灵已平仓持仓彻底清零：自动清退启新日(2026-12-27)前残留的本地持仓缓存，杜绝已卖股票继续弹预警！
    const resetCutoff = String((STATE && STATE.holdings_journal && STATE.holdings_journal.reset_at) || LEDGER_MIN_VALID_DATE_V566).slice(0, 10);
    let purgedHold = false;
    if (V49.holdingsMap && typeof V49.holdingsMap === "object") {
      Object.keys(V49.holdingsMap).forEach((c) => {
        const h = V49.holdingsMap[c];
        const hd = String((h && (h.hold_date || h.updated_at)) || "").slice(0, 10);
        if (!h || h.sold || (hd && /^\d{4}-\d{2}-\d{2}$/.test(hd) && hd < resetCutoff) || !isHoldingActiveV500(c)) {
          delete V49.holdingsMap[c];
          if (typeof _holdAlertMemo === "object" && _holdAlertMemo) delete _holdAlertMemo[c];
          purgedHold = true;
        }
      });
    }
    try {
      const rawLocalH = JSON.parse(localStorage.getItem(KEY_HOLD_MAP_LOCAL) || "{}") || {};
      let localDirty = false;
      Object.keys(rawLocalH).forEach((c) => {
        const it = rawLocalH[c];
        const hd = String((it && (it.hold_date || it.updated_at)) || "").slice(0, 10);
        if (!it || it.sold || (hd && /^\d{4}-\d{2}-\d{2}$/.test(hd) && hd < resetCutoff)) {
          delete rawLocalH[c];
          localDirty = true;
        }
      });
      if (localDirty || purgedHold) {
        localStorage.setItem(KEY_HOLD_MAP_LOCAL, JSON.stringify(rawLocalH));
        localStorage.removeItem(KEY_RADAR_HOLD_COST);
      }
    } catch (_) {}
  } catch (_) {}
}

function clearAllClosedLedgerV566() {
  const cnt = (V49.ledgerList || []).length;
  if (!cnt) return showToast("当前交割账本已经是空的（全新账本）", "info", 2000);
  if (!window.confirm(`确认清空全部 ${cnt} 条已平仓历史交割记录吗？（绝不删除当前在持仓位）`)) return;
  (V49.ledgerList || []).forEach((t, idx) => {
    if (V49.ledgerDelTombs) V49.ledgerDelTombs[String((t && t.id) || idx)] = Date.now();
  });
  if (typeof _saveLedgerDelTombsV565 === "function") _saveLedgerDelTombsV565();
  V49.ledgerList = [];
  V49.journalRecords = (V49.journalRecords || []).filter(r => r && r.status === "OPEN");
  persistLocalHoldingsAndLedgerV49();
  renderLedgerDrawerBodyV49();
  renderClosedLedgerTabV565();
  showToast("🧹 已清空全部历史交割记录，账本重新启新！", "ok", 2600);
  if (getPat() && REPO && REPO.indexOf("/") !== -1) atomicPushThreeLedgersToGithubV49("chore(ledger): 清空历史交割启新账本");
}

const _origHydrateFwdV566 = hydrateForwardLedgerPublicV565;
hydrateForwardLedgerPublicV565 = async function (force = false) {
  enforceLedgerFreshStartEpochV566();
  await _origHydrateFwdV566(force);
  const before = (V49.ledgerList || []).length;
  V49.ledgerList = (V49.ledgerList || []).filter(_isLedgerTradeAfterResetV566);
  if (V49.ledgerList.length !== before) {
    try { localStorage.setItem(KEY_LEDGER_CACHE, JSON.stringify(V49.ledgerList)); } catch (_) {}
  }
  return V49.ledgerList.length;
};

async function fetchLiveStockNewsAndAnnsClientV566(code, name, ind) {
  const c = normalizeCode6(code);
  const anns = [];
  const secTeles = [];
  const stkTeles = [];
  const nmClean = String(name || "").replace(/\*/g, "").replace(/ST/g, "").trim();
  const indClean = String(ind || "").replace(/\(.*?\)|（.*?）|行业|Ⅱ|Ⅰ|概念/g, "").trim();

  try {
    const uAnn = `https://np-anotice-stock.eastmoney.com/api/security/ann?sr=-1&page_size=6&page_index=1&ann_type=A&client_source=web&stock_list=${c}&f_node=0&s_node=0&_=${Date.now()}`;
    const r = await fetchWithTimeoutV5124(uAnn, { cache: "no-store" }, 3500);
    if (r && r.ok) {
      const j = await r.json();
      const arr = (j && j.data && Array.isArray(j.data.list)) ? j.data.list : [];
      arr.slice(0, 6).forEach((it) => {
        const dt = String(it.notice_date || "").slice(0, 10);
        const tt = String(it.title || "").trim();
        if (tt) anns.push({ date: dt, title: tt.slice(0, 86) });
      });
    }
  } catch (_) {}

  try {
    let list = Array.isArray(V49.liveNewsItems) && V49.liveNewsItems.length ? V49.liveNewsItems : [];
    if (!list.length) {
      const uTel = `https://np-listapi.eastmoney.com/comm/web/getNewsByColumns?client=web&biz=web_news_col&column=350&order=1&needInteractData=0&page_index=1&page_size=50&_=${Date.now()}`;
      const r2 = await fetchWithTimeoutV5124(uTel, { cache: "no-store" }, 3500);
      if (r2 && r2.ok) {
        const j2 = await r2.json();
        const rawL = (j2 && j2.data && j2.data.list) || [];
        list = rawL.map(x => ({
          src: "东财7x24",
          date: String(x.showTime || "").slice(0, 16),
          title: String(x.title || x.summary || "").trim().slice(0, 64),
          text: `${x.title || ""} ${x.summary || ""}`.slice(0, 320)
        }));
        if (list.length) V49.liveNewsItems = list;
      }
    }
    const catRe = /利好|政策|补贴|规划|突破|涨价|缺货|订单|景气|获批|大会|发布|央行|发改委|工信部|国务院|重磅|大涨|超预期|催化|降准|降息|万亿|爆发|提价|立案|暴雷|停产|关税|制裁/;
    list.forEach((it) => {
      const txt = String(it.text || it.title || "");
      if ((c && txt.includes(c)) || (nmClean.length >= 2 && txt.includes(nmClean))) {
        if (stkTeles.length < 3) stkTeles.push({ src: it.src || "7x24", date: it.date || "", title: it.title || txt.slice(0, 64) });
      } else if (indClean.length >= 2 && txt.includes(indClean) && catRe.test(txt)) {
        if (secTeles.length < 3) secTeles.push({ src: it.src || "行业快讯", date: it.date || "", title: it.title || txt.slice(0, 64) });
      }
    });
  } catch (_) {}

  return { anns, stkTeles, secTeles };
}

function buildLocalQuickCatalystIntelV566(code, name, ind, bundle, isHold) {
  const c = normalizeCode6(code);
  const anns = (bundle && bundle.anns) || [];
  const stkT = (bundle && bundle.stkTeles) || [];
  const secT = (bundle && bundle.secTeles) || [];
  const hardRe = /立案调查|涉嫌违法违规|退市风险警示|终止上市|净资产为负|实控人.*留置|破产重整|财务造假|业绩.*大额亏损|预亏/;
  const warnRe = /减持计划|拟减持|限售股上市流通|股票交易异常波动|严重异常波动|监管工作函|关注函|问询函|终止.*发行|终止.*收购/;
  const posRe = /业绩预增|扭亏为盈|重大合同|中标|回购股份|增持计划|战略合作|获得.*订单|涨价|资产注入|并购重组|获批|定点通知|政策|补贴|超预期|突破/;
  const negGuard = /不存在|未涉及|不构成|终止减持|取消减持|辟谣|澄清.*不实|完成减持/;
  const risks = [], cats = [];
  let verdict = "NEUTRAL";
  anns.forEach((a) => {
    const t = a.title || "";
    if (negGuard.test(t)) return;
    if (hardRe.test(t)) { verdict = "RED_BLACK_SWAN"; risks.push(`${a.date} ${t.slice(0, 36)}`); }
    else if (warnRe.test(t)) { if (verdict !== "RED_BLACK_SWAN") verdict = "YELLOW_CAUTION"; risks.push(`${a.date} ${t.slice(0, 36)}`); }
    else if (posRe.test(t)) { cats.push(`${a.date} ${t.slice(0, 36)}`); }
  });
  stkT.concat(secT).forEach((x) => {
    const t = x.title || "";
    if (posRe.test(t) && cats.length < 2) cats.push(`[${x.src}] ${t.slice(0, 42)}`);
  });
  if (verdict === "NEUTRAL" && cats.length) verdict = "GOLD_CATALYST";
  const wkCat = secT.length ? secT[0].title.slice(0, 56) : (cats.length ? cats[0].slice(0, 56) : "无");
  const badge = verdict === "RED_BLACK_SWAN" ? "🔴公告硬雷警惕"
    : (verdict === "YELLOW_CAUTION" ? "🟡异动/事件警惕"
    : (verdict === "GOLD_CATALYST" ? "🔥消息/行业催化" : "⚪近期无硬雷"));
  const summary = verdict === "RED_BLACK_SWAN" ? `最新公告检出高危风险：${risks[0] || "请立即核查"}`
    : (verdict === "GOLD_CATALYST" ? `检出最新消息催化：${cats[0] || wkCat}`
    : (verdict === "YELLOW_CAUTION" ? `需留意近端事件：${risks[0] || "关注盘口承接"}`
    : `已即时核查近端${anns.length}条公告/${stkT.length + secT.length}条快讯，暂未见实质硬雷与突发大催化`));
  const action_hint = verdict === "RED_BLACK_SWAN" ? "命中硬雷坚决不碰，等风险出清再看"
    : (verdict === "GOLD_CATALYST" ? "消息面有催化加持，按09:25买带择优低吸"
    : "纯技术与筹码博弈，严格按量化买带执行");
  const hold_advice = verdict === "RED_BLACK_SWAN" ? "持仓遇硬雷优先趁反抽离场避险，严禁补仓"
    : (verdict === "GOLD_CATALYST" ? "消息催化加分！持仓拿住格局，冲+4%卖半余半不封顶"
    : (verdict === "YELLOW_CAUTION" ? "持仓警惕短期分歧，冲高压力位先锁半利，破止损果断走"
    : "消息平稳无硬雷，持仓严守V55.6止损/+4%卖半/5日线纪律"));
  return {
    code: c, name: name || c, verdict, badge,
    theme_core: "分支",
    catalyst_stage: cats.length ? "周末/突发催化" : "无",
    summary, risks: risks.slice(0, 2), catalysts: cats.slice(0, 2),
    weekend_or_sector_catalyst: wkCat,
    action_hint, hold_advice, is_holding: Boolean(isHold),
    announcements: anns.slice(0, 5), news: stkT.slice(0, 3), sector_telegraphs: secT.slice(0, 3),
    source_mode: "live_client_scan", search_grounded: false, model: "实时公告+7x24快扫",
    analyzed_at: `${getBjNow().ymd} ${getBjNow().hm}`
  };
}

buildGeminiIntelCardStripV56 = function (code, forceHoldMode = false) {
  const c = normalizeCode6(code);
  const h = (V49.holdingsMap && V49.holdingsMap[c] && !V49.holdingsMap[c].sold) ? V49.holdingsMap[c] : null;
  const isHold = Boolean(forceHoldMode || h);
  const g = getGeminiIntelForCodeV56(c);

  if (!g || !g.verdict) {
    if (!isHold) return "";
    return `<div onclick="event.stopPropagation()" style="margin-top:6px;padding:7px 9px;border-radius:8px;background:rgba(99,102,241,0.10);border:1px dashed rgba(129,140,248,0.52);font-size:11px;color:#e2e8f0;line-height:1.5;text-align:left;display:flex;align-items:center;justify-content:space-between;gap:6px;flex-wrap:wrap;">
      <span>🤖 <b style="color:#c7d2fe;">Gemini 持仓消息催化与建议</b>：暂未纳入云端批次，点右侧随时体检</span>
      <span style="display:flex;gap:4px;flex-wrap:wrap;">
        <button type="button" class="pill-btn gold-act" style="padding:2px 7px;font-size:10.4px;" onclick="liveRescanStockWithGeminiV56('${c}',event)">⚡ 立即AI体检</button>
        <button type="button" class="pill-btn" style="padding:2px 7px;font-size:10.4px;border-color:rgba(99,102,241,0.6);color:#c7d2fe;" onclick="copyStockForGeminiV56(event,'${c}')">📋 问Gemini</button>
      </span>
    </div>`;
  }

  const v = String(g.verdict);
  let bg = "rgba(99,102,241,0.10)", bd = "rgba(99,102,241,0.36)", tc = "#c7d2fe";
  if (v === "RED_BLACK_SWAN") { bg = "rgba(239,68,68,0.16)"; bd = "rgba(239,68,68,0.62)"; tc = "#fca5a5"; }
  else if (v === "YELLOW_CAUTION") { bg = "rgba(245,158,11,0.14)"; bd = "rgba(245,158,11,0.52)"; tc = "#fde68a"; }
  else if (v === "GOLD_CATALYST") { bg = "rgba(16,185,129,0.15)"; bd = "rgba(52,211,153,0.58)"; tc = "#6ee7b7"; }

  const srcTag = g.source_mode === "gemini_api"
    ? `🤖 Gemini${g.search_grounded ? "·联网" : ""}`
    : (g.source_mode === "live_client_scan" ? "⚡ 实时快扫" : "🤖 公告催化");
  // V58.28 前端 48 小时过期拦截：超过 48 小时的旧研判自动标灰提示过期，点右侧🔄强制重拉最新
  let _isStale48h = false;
  if (g.analyzed_at) {
    const _parsedTs = Date.parse(String(g.analyzed_at).replace(" ", "T") + "+08:00");
    if (Number.isFinite(_parsedTs) && (Date.now() - _parsedTs) > 48 * 3600 * 1000) _isStale48h = true;
  }
  const ts = g.analyzed_at ? ` · ${String(g.analyzed_at).slice(5, 16)}${_isStale48h ? " (⚠️超48h已过期·请点刷)" : ""}` : "";
  if (_isStale48h && v !== "RED_BLACK_SWAN") {
    bg = "rgba(100,116,139,0.10)"; bd = "rgba(148,163,184,0.28)"; tc = "#94a3b8";
  }

  const wkCat = String(g.weekend_or_sector_catalyst || "").trim();
  const catArr = Array.isArray(g.catalysts) ? g.catalysts.filter(Boolean) : [];
  const catDisplay = catArr.length ? catArr.join("；") : ((wkCat && wkCat !== "无") ? wkCat : "");
  const catLine = catDisplay
    ? `<div style="margin-top:3px;font-size:10.8px;color:#6ee7b7;">🔥 <b>消息催化</b>：${esc(catDisplay)}</div>`
    : "";

  const riskArr = Array.isArray(g.risks) ? g.risks.filter(Boolean) : [];
  const riskLine = riskArr.length
    ? `<div style="margin-top:2px;font-size:10.6px;color:#fca5a5;">⚠️ <b>风险提示</b>：${esc(riskArr.join("；"))}</div>`
    : "";

  const adviceTxt = isHold ? String(g.hold_advice || g.action_hint || "") : String(g.action_hint || "");
  const adviceLbl = isHold ? "💼 持仓建议" : "🎯 操盘建议";
  const adviceLine = adviceTxt
    ? `<div style="margin-top:3px;padding:3px 6px;border-radius:5px;background:rgba(248,207,92,0.11);border:1px solid rgba(248,207,92,0.32);font-size:10.8px;color:#fde68a;"><b>${adviceLbl}</b>：${esc(adviceTxt)}</div>`
    : "";

  return `<div onclick="event.stopPropagation()" style="margin-top:6px;padding:7px 9px;border-radius:8px;background:${bg};border:1px solid ${bd};font-size:11px;color:var(--txt-2);line-height:1.48;text-align:left;">
    <div style="display:flex;align-items:center;justify-content:space-between;gap:5px;flex-wrap:wrap;">
      <span style="display:inline-flex;align-items:center;gap:4px;flex-wrap:wrap;">
        <b style="color:${tc};">${esc(g.badge || "🤖Gemini研判")}</b>
        ${g.theme_core ? `<span style="padding:0 5px;border-radius:4px;font-size:9.8px;font-weight:800;background:rgba(248,207,92,0.14);color:#fde68a;border:1px solid rgba(248,207,92,0.36);">${esc(g.theme_core)}</span>` : ""}
        ${(g.catalyst_stage && g.catalyst_stage !== "无") ? `<span style="padding:0 5px;border-radius:4px;font-size:9.8px;font-weight:800;background:${g.catalyst_stage === "见光死预警" ? "rgba(239,68,68,0.18);color:#fca5a5;border:1px solid rgba(239,68,68,0.45)" : "rgba(16,185,129,0.18);color:#6ee7b7;border:1px solid rgba(16,185,129,0.45)"};">${esc(g.catalyst_stage)}</span>` : ""}
      </span>
      <span style="display:inline-flex;align-items:center;gap:4px;">
        <span style="font-size:9.8px;color:var(--txt-3);">${srcTag}${esc(ts)}</span>
        <button type="button" class="pill-btn" style="padding:1px 5px;font-size:9.8px;" onclick="liveRescanStockWithGeminiV56('${c}',event)" title="随时重扫该股最新消息催化与建议">🔄刷</button>
      </span>
    </div>
    <div style="margin-top:3px;color:var(--txt-1);">${esc(g.summary || "")}</div>
    ${catLine}
    ${riskLine}
    ${adviceLine}
  </div>`;
};

const _origRenderDetailGeminiV566 = renderDetailGeminiIntelBoxV56;
renderDetailGeminiIntelBoxV56 = function (code) {
  const box = document.getElementById("rdGeminiIntelBoxV56");
  if (!box) return;
  const c = normalizeCode6(code);
  const g = getGeminiIntelForCodeV56(c);
  const h = (V49.holdingsMap && V49.holdingsMap[c] && !V49.holdingsMap[c].sold) ? V49.holdingsMap[c] : null;
  if (!g) {
    box.innerHTML = `<div style="padding:9px 11px;border-radius:10px;background:rgba(99,102,241,0.10);border:1px solid rgba(99,102,241,0.42);font-size:11.4px;color:#e2e8f0;display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;">
      <span>🤖 <b>Gemini 实时消息催化与${h ? "持仓" : "操盘"}建议</b>：该股暂未扫描，点击右侧随时体检（支持周末/盘中/盘后）</span>
      <span style="display:flex;gap:5px;flex-wrap:wrap;">
        <button type="button" class="pill-btn gold-act" onclick="liveRescanStockWithGeminiV56('${c}',event)">⚡ 立即扫描AI催化与建议</button>
        <button type="button" class="pill-btn" style="border-color:rgba(99,102,241,0.6);color:#c7d2fe;" onclick="copyStockForGeminiV56(event,'${c}')">📋 复制问手机Gemini</button>
      </span>
    </div>`;
    return;
  }
  _origRenderDetailGeminiV566(c);
  const wkCat = String(g.weekend_or_sector_catalyst || "").trim();
  const hAdv = String(g.hold_advice || "").trim();
  const extraParts = [];
  if (wkCat && wkCat !== "无") {
    extraParts.push(`<div style="margin-top:4px;color:#6ee7b7;">📡 <b>周末/行业最新催化</b>：${esc(wkCat)}</div>`);
  }
  if (h && hAdv) {
    extraParts.push(`<div style="margin-top:5px;padding:6px 8px;border-radius:7px;background:rgba(248,207,92,0.14);border:1px solid rgba(248,207,92,0.45);color:#fef08a;">💼 <b>Gemini 持仓专属建议（成本 ${Number(h.hold_cost).toFixed(2)}元）</b>：${esc(hAdv)}</div>`);
  } else if (hAdv) {
    extraParts.push(`<div style="margin-top:4px;color:#93c5fd;">💼 <b>买入后持仓应对</b>：${esc(hAdv)}</div>`);
  }
  if (extraParts.length && box.firstElementChild) {
    const div = document.createElement("div");
    div.innerHTML = extraParts.join("");
    const btns = box.firstElementChild.lastElementChild;
    if (btns) box.firstElementChild.insertBefore(div, btns);
    else box.firstElementChild.appendChild(div);
  }
};

liveRescanStockWithGeminiV56 = async function (code, ev) {
  if (ev && typeof ev.stopPropagation === "function") ev.stopPropagation();
  const c = normalizeCode6(code);
  if (!c) return;
  const nm = getStockDisplayNameV51(c);
  const ind = getStockDisplayIndV51(c);
  const h = (V49.holdingsMap && V49.holdingsMap[c] && !V49.holdingsMap[c].sold) ? V49.holdingsMap[c] : null;
  const qt = (V49.liveQt && V49.liveQt[c]) || {};
  const curPx = Number(qt.price || (h && h.hold_cost) || 0);
  const pnlStr = (h && Number(h.hold_cost) > 0 && curPx > 0) ? `${(((curPx - Number(h.hold_cost)) / Number(h.hold_cost)) * 100).toFixed(2)}%` : "未知";

  let localKey = getVaultSecretV568(GEMINI_LOCAL_KEY_LS_V56);
  const hasPat = Boolean(typeof getPat === "function" && getPat() && REPO && REPO.indexOf("/") !== -1);

  showToast(`🤖 正在为【${esc(nm)}】抓取最新公告与周末/盘中7x24消息催化…`, "info", 2600);
  const liveBundle = await fetchLiveStockNewsAndAnnsClientV566(c, nm, ind);

  if (!localKey) {
    const quickIntel = buildLocalQuickCatalystIntelV566(c, nm, ind, liveBundle, Boolean(h));
    const existingG = getGeminiIntelForCodeV56(c);
    V49.geminiIntelMap = V49.geminiIntelMap || {};
    if (!existingG || existingG.source_mode !== "gemini_api" || quickIntel.verdict !== "NEUTRAL") {
      V49.geminiIntelMap[c] = Object.assign({}, existingG || {}, quickIntel);
    }
    if (typeof renderLeftPoolCardsV49 === "function") renderLeftPoolCardsV49(false);
    if (typeof renderLedgerDrawerBodyV49 === "function") renderLedgerDrawerBodyV49();
    if (V49.focusCode === c) renderDetailGeminiIntelBoxV56(c);

    if (hasPat) {
      const holdCodes = Object.keys(V49.holdingsMap || {}).filter(k => V49.holdingsMap[k] && !V49.holdingsMap[k].sold);
      const extraStr = Array.from(new Set([c].concat(holdCodes))).join(",");
      try {
        await ghReq("actions/workflows/system.yml/dispatches", "POST", {
          ref: "main",
          inputs: { run_mode: "watch_only", force_gemini_news: true, extra_codes: extraStr }
        });
        showToast(`☁️ 已先呈现【${esc(nm)}】实时公告快扫，并已触发云端 Gemini 深度分析（约 55 秒自动回写）`, "ok", 4200);
        [55000, 95000].forEach((ms) => {
          setTimeout(async () => {
            await loadGeminiNewsIntelJsonV56(true);
            if (typeof renderLedgerDrawerBodyV49 === "function") renderLedgerDrawerBodyV49();
          }, ms);
        });
      } catch (_) {
        showToast(`✅ 【${esc(nm)}】实时公告+7x24催化快扫完成（在⚙️设置填入本机Gemini Key可3秒直连深度研判）`, "info", 3600);
      }
    } else {
      await loadGeminiNewsIntelJsonV56(true);
      showToast(`✅ 【${esc(nm)}】实时公告+7x24快扫完成（绑GitHub钥匙或填本机Gemini Key可随时解锁AI深评）`, "info", 3800);
    }
    return;
  }

  const box = document.getElementById("rdGeminiIntelBoxV56");
  if (box && V49.focusCode === c) {
    box.innerHTML = `<div style="padding:10px;border-radius:10px;background:rgba(99,102,241,0.12);border:1px solid rgba(99,102,241,0.45);font-size:11.6px;color:#c7d2fe;">⏳ 正在直连 Gemini 深度分析【${esc(nm)}(${c})】最新公告、周末/行业催化与${h ? "持仓" : "操盘"}建议…</div>`;
  }
  try {
    const schema = {
      type: "object",
      properties: {
        verdict: { type: "string", enum: ["RED_BLACK_SWAN", "YELLOW_CAUTION", "NEUTRAL", "GOLD_CATALYST"] },
        theme_core: { type: "string", enum: ["真主线", "分支", "杂毛"] },
        catalyst_stage: { type: "string", enum: ["周末/突发催化", "新催化", "持续发酵", "见光死预警", "无"] },
        badge: { type: "string" },
        summary: { type: "string" },
        risks: { type: "array", items: { type: "string" } },
        catalysts: { type: "array", items: { type: "string" } },
        weekend_or_sector_catalyst: { type: "string" },
        action_hint: { type: "string" },
        hold_advice: { type: "string" }
      },
      required: ["verdict", "badge", "theme_core", "catalyst_stage", "summary", "risks", "catalysts", "weekend_or_sector_catalyst", "action_hint", "hold_advice"]
    };
    const oldG = getGeminiIntelForCodeV56(c) || {};
    const annsSeed = liveBundle.anns.length ? liveBundle.anns : ((oldG && Array.isArray(oldG.announcements)) ? oldG.announcements.slice(0, 5) : []);
    const holdCtx = h ? `【当前实盘持仓】成本=${h.hold_cost}元，买入日=${h.hold_date || "--"}，现价=${curPx}元，浮盈=${pnlStr}。请重点给出持仓应对建议(hold_advice)！` : "当前未持仓（选股池/观察标的）。";
    const promptTxt = `当前北京时间：${getBjNow().ymd} ${getBjNow().hm}。请研判 A股 ${nm}(${c} · ${ind})。${holdCtx}\n最新公告=${JSON.stringify(annsSeed)}\n个股快讯=${JSON.stringify(liveBundle.stkTeles)}\n所属行业最新快讯(含周末政策/涨价)=${JSON.stringify(liveBundle.secTeles)}\n仅输出合法JSON对象，重点写清周末/突发消息催化(weekend_or_sector_catalyst、catalysts)、风险排查(risks)、买前建议(action_hint)和持仓建议(hold_advice)。`;
    const attempts = [
      { model: "gemini-helium", tools: [{ type: "google_search" }] },
      { model: "gemini-helium", tools: null },
      { model: "gemini-3.5-flash-lite", tools: null },
      { model: "gemini-3.1-flash-lite", tools: null }
    ];
    let j = null, usedModel = "gemini-helium", usedSearch = false, lastStatus = 0;
    for (const att of attempts) {
      const payload = {
        model: att.model,
        store: false,
        generation_config: { thinking_level: "minimal" },
        system_instruction: "你是A股主板超短线风控与资讯催化官。结合最新公告、个股/行业快讯及周末政策，准确识别黑天鹅排雷与消息催化，并结合V55.6(+4%卖半抬+0.3%保本/余半不封顶/ATR止损)给出买前建议与持仓专属建议。绝不编造消息，只用大白话输出合法JSON。",
        input: promptTxt,
        ...(att.tools ? { tools: att.tools } : { response_format: { type: "text", mime_type: "application/json", schema } })
      };
      const resp = await fetch("https://generativelanguage.googleapis.com/v1/interactions", {
        method: "POST",
        headers: { "Content-Type": "application/json", "x-goog-api-key": localKey },
        body: JSON.stringify(payload)
      });
      if (resp.ok) { j = await resp.json(); usedModel = att.model; usedSearch = Boolean(att.tools); break; }
      lastStatus = resp.status;
      if (resp.status === 401 || resp.status === 403) break;
    }
    if (!j) throw new Error(`HTTP ${lastStatus || 500}`);
    let txt = "";
    for (const st of (j.steps || [])) {
      if (st && st.type === "model_output") {
        for (const p of (st.content || [])) { if (p && p.type === "text" && p.text) txt += p.text; }
      }
    }
    if (!txt && j.output_text) txt = String(j.output_text);
    const cleanedTxt = String(txt || "").replace(/^```(?:json)?\s*|\s*```$/g, "").trim();
    let parsed = null;
    try { parsed = JSON.parse(cleanedTxt); } catch (_) { const jm = cleanedTxt.match(/\{[\s\S]*\}/); if (jm) parsed = JSON.parse(jm[0]); }
    if (!parsed || typeof parsed !== "object") throw new Error("返回JSON格式无效");
    const merged = Object.assign({}, oldG, parsed, {
      code: c, name: nm, is_holding: Boolean(h),
      announcements: annsSeed, news: liveBundle.stkTeles, sector_telegraphs: liveBundle.secTeles,
      source_mode: "gemini_api", search_grounded: usedSearch,
      model: usedModel, analyzed_at: `${getBjNow().ymd} ${getBjNow().hm}`
    });
    V49.geminiIntelMap = V49.geminiIntelMap || {};
    V49.geminiIntelMap[c] = merged;
    if (V49.focusCode === c) renderDetailGeminiIntelBoxV56(c);
    if (typeof renderLeftPoolCardsV49 === "function") renderLeftPoolCardsV49(false);
    if (typeof renderLedgerDrawerBodyV49 === "function") renderLedgerDrawerBodyV49();
    showToast(`✅ 【${esc(nm)}】Gemini 实时催化与建议已更新：${esc(merged.badge)}`, "ok", 3000);
  } catch (e) {
    const quickFb = buildLocalQuickCatalystIntelV566(c, nm, ind, liveBundle, Boolean(h));
    V49.geminiIntelMap = V49.geminiIntelMap || {};
    V49.geminiIntelMap[c] = quickFb;
    if (V49.focusCode === c) renderDetailGeminiIntelBoxV56(c);
    if (typeof renderLeftPoolCardsV49 === "function") renderLeftPoolCardsV49(false);
    if (typeof renderLedgerDrawerBodyV49 === "function") renderLedgerDrawerBodyV49();
    showToast(`⚠️ Gemini直连失败(${esc(e.message)})，已切换实时公告快扫`, "warn", 3200);
  }
};

triggerGeminiNewsIntelRefreshV56 = async function (onlyHoldings = false) {
  if (V49.geminiRefreshing) return;
  V49.geminiRefreshing = true;
  renderFilterCabinCountsV49();
  try {
    const holdCodes = Object.keys(V49.holdingsMap || {}).filter(c => V49.holdingsMap[c] && !V49.holdingsMap[c].sold);
    const localKey = getVaultSecretV568(GEMINI_LOCAL_KEY_LS_V56);
    const hasPat = Boolean(typeof getPat === "function" && getPat() && REPO && REPO.indexOf("/") !== -1);

    if (onlyHoldings && holdCodes.length && localKey) {
      showToast(`🤖 正在现场直连 Gemini 逐只体检 ${holdCodes.length} 只持仓股消息催化与建议…`, "info", 3200);
      for (const hc of holdCodes.slice(0, 6)) {
        await liveRescanStockWithGeminiV56(hc);
      }
      return;
    }

    await loadGeminiNewsIntelJsonV56(true);
    for (const hc of holdCodes.slice(0, 6)) {
      const g = getGeminiIntelForCodeV56(hc);
      if (!g || g.source_mode !== "gemini_api") {
        const nm = getStockDisplayNameV51(hc);
        const ind = getStockDisplayIndV51(hc);
        const lb = await fetchLiveStockNewsAndAnnsClientV566(hc, nm, ind);
        V49.geminiIntelMap = V49.geminiIntelMap || {};
        V49.geminiIntelMap[hc] = buildLocalQuickCatalystIntelV566(hc, nm, ind, lb, true);
      }
    }
    if (typeof renderLeftPoolCardsV49 === "function") renderLeftPoolCardsV49(false);
    if (typeof renderLedgerDrawerBodyV49 === "function") renderLedgerDrawerBodyV49();

    if (hasPat) {
      try {
        await ghReq("actions/workflows/system.yml/dispatches", "POST", {
          ref: "main",
          inputs: {
            run_mode: "watch_only",
            force_gemini_news: true,
            extra_codes: holdCodes.join(",")
          }
        });
        showToast(`🤖 已触发云端 Gemini 强制重扫全池${holdCodes.length ? `+${holdCodes.length}只持仓股` : ""}最新消息催化与建议（约 1 分钟自动刷新）`, "ok", 4500);
        [55000, 95000].forEach((ms) => {
          setTimeout(async () => {
            await loadGeminiNewsIntelJsonV56(true);
            if (typeof renderLedgerDrawerBodyV49 === "function") renderLedgerDrawerBodyV49();
          }, ms);
        });
      } catch (_) {
        showToast("🤖 已拉取最新云端 Gemini 催化研判结果", "ok", 2600);
      }
    } else {
      const cnt = Object.keys(V49.geminiIntelMap || {}).length;
      showToast(`🤖 已同步云端催化(${cnt}只)并完成持仓即时公告快扫（绑GitHub钥匙或填本机Key可随时触发云端全扫）`, "ok", 3800);
    }
  } finally {
    V49.geminiRefreshing = false;
    renderFilterCabinCountsV49();
  }
};

const _origBuildPromptV566 = buildGeminiPromptForStockV56;
buildGeminiPromptForStockV56 = function (code) {
  const c = normalizeCode6(code);
  const h = (V49.holdingsMap && V49.holdingsMap[c] && !V49.holdingsMap[c].sold) ? V49.holdingsMap[c] : null;
  if (!h) return _origBuildPromptV566(c);
  const nm = getStockDisplayNameV51(c);
  const ind = getStockDisplayIndV51(c);
  const qt = (V49.liveQt && V49.liveQt[c]) || {};
  const px = Number(qt.price || h.hold_cost || 0);
  const pnl = Number(h.hold_cost) > 0 && px > 0 ? (((px - Number(h.hold_cost)) / Number(h.hold_cost)) * 100).toFixed(2) : "0.00";
  const g = getGeminiIntelForCodeV56(c);
  return [
    `请帮我联网深度评估我当前【实盘持仓股：${nm} (${c}) · ${ind}】的最新消息催化（含周末/盘中政策与行业动态）、黑天鹅排雷和下一步操作建议：`,
    `- 持仓状态：买入日 ${h.hold_date || "--"} ｜ 成本 ${Number(h.hold_cost).toFixed(2)}元 ｜ 现价 ${px.toFixed(2)}元 ｜ 实时浮盈 ${Number(pnl) >= 0 ? "+" : ""}${pnl}%${h.hold_half_sell_px ? ` ｜ 已在${h.hold_half_sell_px}元卖半` : ""}`,
    g ? `- 系统当前AI评价：${g.badge}（${g.summary}）` : "",
    `请用大白话分 3 点回答：① 周末/近期有没有行业政策、公告订单、涨价等好消息催化？② 有没有减持、解禁、立案、业绩预亏等隐患？③ 结合我的持仓成本和 V55.6（+4%卖半抬+0.3%保本、余半不封顶、ATR止损）纪律，下个交易日该格局拿住、冲高卖半还是趁反抽离场？`
  ].filter(Boolean).join("\n");
};

const _origRenderLedgerBodyV566 = renderLedgerDrawerBodyV49;
renderLedgerDrawerBodyV49 = function () {
  enforceLedgerFreshStartEpochV566();
  _origRenderLedgerBodyV566();
  const openEl = document.getElementById("ledgerOpenHoldBox");
  if (!openEl) return;
  const openCodes = Object.keys(V49.holdingsMap || {}).filter(c => V49.holdingsMap[c] && !V49.holdingsMap[c].sold);
  if (!openCodes.length) return;
  const cards = Array.from(openEl.children);
  openCodes.forEach((c, idx) => {
    const card = cards[idx];
    if (!card || card.querySelector(".v566-hold-gemini-slot")) return;
    const slot = document.createElement("div");
    slot.className = "v566-hold-gemini-slot";
    slot.innerHTML = buildGeminiIntelCardStripV56(c, true);
    const btnRow = card.lastElementChild;
    if (btnRow) card.insertBefore(slot, btnRow);
    else card.appendChild(slot);
  });
  if (!openEl.querySelector(".v566-hold-ai-bar")) {
    const bar = document.createElement("div");
    bar.className = "v566-hold-ai-bar";
    bar.style.cssText = "display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap;padding:6px 9px;margin-bottom:8px;border-radius:8px;background:rgba(99,102,241,0.12);border:1px solid rgba(129,140,248,0.42);font-size:11px;color:#c7d2fe;";
    bar.innerHTML = `<span>🤖 <b>持仓股 Gemini 消息催化 & 操盘建议</b>（周末/盘中/盘后随时可刷）</span>
      <button type="button" class="pill-btn gold-act" onclick="triggerGeminiNewsIntelRefreshV56(true)">⚡ 刷新持仓AI催化与建议</button>`;
    openEl.insertBefore(bar, openEl.firstChild);
  }
};

const _origRenderClosedTabV566 = renderClosedLedgerTabV565;
renderClosedLedgerTabV565 = function () {
  enforceLedgerFreshStartEpochV566();
  _origRenderClosedTabV566();
  const box = document.getElementById("settlementBodyBox");
  if (!box || box.querySelector(".v566-fresh-banner")) return;
  const b = document.createElement("div");
  b.className = "v566-fresh-banner";
  b.style.cssText = "display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap;padding:6px 10px;border-radius:8px;background:rgba(16,185,129,0.10);border:1px solid rgba(52,211,153,0.38);font-size:11px;color:#6ee7b7;";
  b.innerHTML = `<span>🆕 <b>全新实盘账本（2026-12-27 启新）</b> · 历史旧买卖记录已彻底清零，从此笔起纯粹记录你的新战绩</span>
    <button type="button" class="pill-btn" style="border-color:rgba(239,68,68,0.5);color:#fca5a5;" onclick="clearAllClosedLedgerV566()">🗑️ 清空交割</button>`;
  box.insertBefore(b, box.firstChild);
};

setTimeout(enforceLedgerFreshStartEpochV566, 30);

/* ==================== V58.31 动态选股每日捕捉留痕 + 收益验证台 + 独立虚拟模拟交易终端 ==================== */
const DYN_PICK_LOG_KEY_V5831 = "DWL_V5831_DYN_PICK_LOG";
const DYN_PICK_PENDING_KEY_V5836 = "DWL_V5836_DYN_PENDING";
const PAPER_STATE_KEY_V5831 = "DWL_V5831_PAPER_STATE";
let _paperActiveTabV5831 = "order";
let _paperPrefillV5831 = { code: "", name: "", px: 0, pool: "" };

function _v5831BjParts() {
  try {
    const bj = (typeof getBjNow === "function") ? getBjNow() : null;
    if (bj && bj.ymd && bj.hms) return { ymd: bj.ymd, hms: bj.hms };
  } catch (_) {}
  const d = new Date(Date.now() + 8 * 3600 * 1000);
  const iso = d.toISOString();
  return { ymd: iso.slice(0, 10), hms: iso.slice(11, 19) };
}

function _v5831LoadDynLog() {
  try {
    const raw = localStorage.getItem(DYN_PICK_LOG_KEY_V5831);
    const arr = raw ? JSON.parse(raw) : [];
    return Array.isArray(arr) ? arr : [];
  } catch (_) { return []; }
}

function _v5831SaveDynLog(arr) {
  try { localStorage.setItem(DYN_PICK_LOG_KEY_V5831, JSON.stringify((arr || []).slice(0, 600))); } catch (_) {}
}

function _v5836LoadPending() {
  try {
    const { ymd } = _v5831BjParts();
    const raw = localStorage.getItem(DYN_PICK_PENDING_KEY_V5836);
    const obj = raw ? JSON.parse(raw) : {};
    if (!obj || typeof obj !== "object" || Array.isArray(obj)) return {};
    const out = {};
    Object.keys(obj).forEach((k) => {
      if (obj[k] && obj[k].date === ymd) out[k] = obj[k];
    });
    return out;
  } catch (_) { return {}; }
}

function _v5836SavePending(obj) {
  try { localStorage.setItem(DYN_PICK_PENDING_KEY_V5836, JSON.stringify(obj || {})); } catch (_) {}
}

function hasTodayDynConfirmedV5836(code) {
  const c = String(code || "");
  if (!c) return false;
  const { ymd } = _v5831BjParts();
  return _v5831LoadDynLog().some((r) => r.date === ymd && String(r.code) === c && Array.isArray(r.events) && r.events.length >= 2);
}

// V58.38 严格交易时段门禁：仅 09:25~11:30 与 13:00~14:57 允许写入新捕捉事件（杜绝午休与15:00盘后污染日志）
function _v5838IsDynEventWindow(hmsStr) {
  const hm = String(hmsStr || "").slice(0, 5);
  return (hm >= "09:25" && hm <= "11:30") || (hm >= "13:00" && hm <= "14:57");
}

function getTodayDynWatchCodesV5838(limit = 36) {
  const { ymd } = _v5831BjParts();
  const out = [];
  const seen = new Set();
  const addC = (c) => {
    const s = String(c || "");
    if (!s || seen.has(s)) return;
    seen.add(s);
    out.push(s);
  };
  const pend = _v5836LoadPending();
  Object.keys(pend).forEach(addC);
  _v5831LoadDynLog().forEach((r) => {
    if (r && r.date === ymd && !r.sealedDone && Array.isArray(r.events) && r.events.length >= 2) addC(r.code);
  });
  return out.slice(0, limit);
}

function _v5834NormEvents(r) {
  if (Array.isArray(r.events) && r.events.length) return r.events;
  return [{
    seq: 1,
    hm: String(r.firstTime || "--:--"),
    px: Number(r.firstPx || 0),
    chg: Number(r.firstChg || 0),
    relPct: 0,
    kind: "FIRST",
    lbl: "首捕"
  }];
}

function _v5834SeqBadge(n) {
  const m = ["①", "②", "③", "④", "⑤", "⑥", "⑦", "⑧", "⑨", "⑩"];
  return m[n - 1] || `#${n}`;
}

function _v5834RenderEventChainHtml(r, compact = false) {
  const evs = _v5834NormEvents(r);
  const show = compact ? evs.slice(-3) : evs.slice(0, 8);
  const parts = show.map((ev) => {
    const num = _v5834SeqBadge(ev.seq || 1);
    const rel = Number(ev.relPct || 0);
    const relStr = ev.seq > 1 ? `(${rel >= 0 ? "+" : ""}${rel.toFixed(1)}%)` : "";
    const ico = ev.kind === "PUSH" ? "📈"
      : (ev.kind === "DIP_HOLD" ? "🛡️"
      : (ev.kind === "WALL_HIT" ? "🧱"
      : (ev.kind === "WALL_BREAK" ? "🚀"
      : (ev.kind === "SEALED" ? "🔒"
      : (ev.kind === "REIGNITE" ? "🔄" : "")))));
    const clr = ev.kind === "WALL_HIT" ? "var(--warn)"
      : (ev.kind === "SEALED" ? "#fbbf24"
      : (ev.kind === "WALL_BREAK" ? "var(--dn)"
      : (ev.kind === "DIP_HOLD" ? "var(--blue)" : (ev.seq > 1 && rel > 0 ? "var(--up)" : "var(--txt-1)"))));
    return `<span style="display:inline-flex;align-items:center;gap:1px;padding:1px 5px;border-radius:6px;background:rgba(148,163,184,0.12);color:${clr};font-weight:800;white-space:nowrap;">${num}${compact ? "" : esc(ev.hm) + " "}${Number(ev.px || 0).toFixed(2)}${relStr}${ico}</span>`;
  });
  return parts.join(`<span style="color:var(--txt-3);font-size:9.5px;">→</span>`);
}

function getTodayDynHitChainHtmlV5834(code, liveIt = null) {
  const c = String(code || "");
  if (!c) return "";
  const { ymd } = _v5831BjParts();
  const rec = _v5831LoadDynLog().find((r) => r.date === ymd && String(r.code) === c);
  if (!rec) return "";
  const evs = _v5834NormEvents(rec);
  // V58.36 仅展示二次转正(>=2次)后的轨迹，首捕静默观察不露面
  if (evs.length < 2) return "";
  const lastPx = Number((liveIt && liveIt.px) || rec.lastPx || rec.firstPx || 0);
  const firstPx = Number(rec.firstPx || lastPx || 1);
  const curRel = firstPx > 0 ? ((lastPx - firstPx) / firstPx) * 100 : 0;
  const brokeFirst = lastPx < firstPx * 0.999;
  const isWallNow = Boolean(
    (liveIt && (liveIt.radarHeavyWall || liveIt.radarWallState === "BLOCKED" || liveIt.radarStallWall || liveIt.radarWallTag === "HEAVY")) ||
    (!liveIt && rec.wallPaused)
  );
  const isBrokenNow = Boolean(liveIt && (liveIt.radarWallState === "BROKEN" || liveIt.radarBoxBroken));
  const isFakeNow = Boolean(liveIt && (liveIt.radarFundDiverge || liveIt.radarTier === "FAKE"));
  const isDormantNow = Boolean(liveIt && liveIt.radarDormant);
  const hasMissingNow = Boolean(liveIt && liveIt.radarTier !== "TRUE" && liveIt.radarTier !== "SEALED" && Array.isArray(liveIt.radarMissing) && liveIt.radarMissing.length > 0);

  const _ePlan5837 = String((liveIt && liveIt.radarEntryPlan) || "");
  const _dipPx5837 = Number((liveIt && liveIt.radarDipTargetPx) || 0);
  let statusBadge = "";
  if (isFakeNow) {
    statusBadge = `<span style="padding:1px 6px;border-radius:99px;font-size:9.8px;font-weight:900;background:rgba(239,68,68,0.22);color:var(--up);border:1px solid rgba(248,113,113,0.6);">🔴背离/骗炮·禁买</span>`;
  } else if (isWallNow) {
    const wNote = rec.wallReason ? `(${esc(rec.wallReason)})` : "";
    statusBadge = `<span style="padding:1px 6px;border-radius:99px;font-size:9.8px;font-weight:900;background:rgba(245,158,11,0.22);color:var(--warn);border:1px solid rgba(245,158,11,0.65);">🧱遇墙暂停·禁追买${wNote}</span>`;
  } else if (isDormantNow) {
    statusBadge = `<span style="padding:1px 6px;border-radius:99px;font-size:9.8px;font-weight:900;background:rgba(148,163,184,0.22);color:var(--txt-2);border:1px solid rgba(148,163,184,0.5);">🧊横盘休眠·待突破</span>`;
  } else if (brokeFirst) {
    statusBadge = `<span style="padding:1px 6px;border-radius:99px;font-size:9.8px;font-weight:900;background:rgba(239,68,68,0.18);color:var(--up);border:1px solid rgba(248,113,113,0.45);">⚠️跌破首捕(${curRel.toFixed(1)}%)</span>`;
  } else if (_ePlan5837 === "OVERHIGH_SKIP") {
    statusBadge = `<span style="padding:1px 6px;border-radius:99px;font-size:9.8px;font-weight:900;background:rgba(239,68,68,0.18);color:var(--up);border:1px solid rgba(248,113,113,0.5);">🚫已涨高·空仓勿追</span>`;
  } else if (_ePlan5837 === "DIP_READY") {
    statusBadge = `<span style="padding:1px 6px;border-radius:99px;font-size:9.8px;font-weight:900;background:rgba(16,185,129,0.28);color:var(--dn);border:1px solid rgba(52,211,153,0.85);">🧲回踩均线·低吸买点!</span>`;
  } else if (isBrokenNow) {
    statusBadge = `<span style="padding:1px 6px;border-radius:99px;font-size:9.8px;font-weight:900;background:rgba(16,185,129,0.26);color:var(--dn);border:1px solid rgba(52,211,153,0.8);">🚀真破墙·加速确认</span>`;
  } else if (_ePlan5837 === "WAIT_DIP") {
    statusBadge = `<span style="padding:1px 6px;border-radius:99px;font-size:9.8px;font-weight:800;background:rgba(245,158,11,0.18);color:var(--gold);border:1px solid rgba(245,158,11,0.55);">🧲勿追红柱·等回踩${_dipPx5837 > 0 ? _dipPx5837.toFixed(2) : "均线"}</span>`;
  } else if (hasMissingNow) {
    statusBadge = `<span style="padding:1px 6px;border-radius:99px;font-size:9.8px;font-weight:800;background:rgba(245,158,11,0.16);color:var(--gold);border:1px solid rgba(245,158,11,0.45);">⚠️暂缓入场(见下方验真)</span>`;
  } else if (rec.confirmedEntry) {
    statusBadge = `<span style="padding:1px 6px;border-radius:99px;font-size:9.8px;font-weight:900;background:rgba(16,185,129,0.22);color:var(--dn);border:1px solid rgba(52,211,153,0.55);">${_ePlan5837 === "LOW_IGNITE" ? "🎯起爆脚下·建底仓" : (rec.entryKind === "DIP_HOLD" ? "✅回踩承接·可入场" : (rec.entryKind === "WALL_BREAK" ? "🚀破墙确认·可入场" : "✅连推确认·可入场"))}</span>`;
  } else {
    statusBadge = `<span style="padding:1px 6px;border-radius:99px;font-size:9.8px;font-weight:800;background:rgba(245,158,11,0.16);color:var(--gold);border:1px solid rgba(245,158,11,0.4);">👀二次观察</span>`;
  }
  return `<div class="v5834-hit-chain">
    <div style="display:flex;align-items:center;justify-content:space-between;gap:4px;flex-wrap:wrap;margin-bottom:3px;">
      <span style="font-size:10px;font-weight:900;color:var(--txt-2);">🔥 第${evs.length}次捕捉轨迹</span>
      ${statusBadge}
    </div>
    <div style="display:flex;align-items:center;flex-wrap:wrap;gap:3px;font-size:10px;">${_v5834RenderEventChainHtml(rec, false)}</div>
  </div>`;
}

function recordDynamicPicksV5831(list) {
  if (!Array.isArray(list) || !list.length) return;
  const { ymd, hms } = _v5831BjParts();
  const hmNow = hms.slice(0, 5);
  const inEventWin = _v5838IsDynEventWindow(hms);
  const afterClose = hmNow >= "15:00";
  const nowMs = Date.now();
  const log = _v5831LoadDynLog();
  const pending = _v5836LoadPending();
  let changed = false;
  let pendChanged = false;
  list.forEach((it) => {
    if (!it || !it.code) return;
    const code = String(it.code);
    const px = Number(it.px || it.price || 0);
    if (!(px > 0)) return;
    const chg = Number(it.chg || 0);
    const tier = String(it.radarTier || "WATCH");
    const isSealedNow = tier === "SEALED" || chg >= 9.5;
    const idx = log.findIndex((r) => r.date === ymd && r.code === code);
    const isWallNow = Boolean(it.radarHeavyWall || it.radarWallState === "BLOCKED" || it.radarStallWall || it.radarWallTag === "HEAVY");
    const isBreakNow = Boolean(it.radarWallState === "BROKEN" || it.radarBoxBroken);
    const posFund = Boolean(it.radarHasPosFund || Number(it.mainNetWan || 0) > 0);
    // V58.38 盘中交易时段外（午休11:31~12:59 / 盘后14:58+）：绝不新建或追加事件，盘后仅更新收盘价！
    if (!inEventWin) {
      if (idx >= 0 && afterClose) {
        const r = log[idx];
        if (r.lastPx !== px || r.closePx !== px) {
          r.lastPx = px;
          r.lastChg = chg;
          r.lastTime = "15:00";
          r.closePx = px;
          if (px > Number(r.peakPx || 0)) r.peakPx = px;
          if (!r.lowPx || px < Number(r.lowPx)) r.lowPx = px;
          changed = true;
        }
      }
      return;
    }
    // V58.36/V58.38 二阶转正降噪：首次干净命中静默存 pending（拒录 <3.5元低价股 与 已封板票）；二次实质确认时补齐 ①首捕 → ②确认！
    if (idx === -1) {
      const pend = pending[code];
      if (!pend) {
        if (isSealedNow || px < 3.5 || tier === "FAKE" || it.radarHardReject || it.radarDormant || isWallNow) return;
        const pool = it.radarIsSTier ? "🔥09:25早盘抢板" : (it.radarTrack === "DT_REV" ? "🪝撬板观察" : (chg < 0 ? "🌊水下拉升" : "⚡急涨异动"));
        const sup08 = Number(it.radarSup08 ?? 12);
        const ov05 = Number(it.radarOv05 ?? 10);
        const chipRatio = Number(it.radarChipRatio ?? (sup08 / Math.max(ov05, 1)));
        pending[code] = {
          date: ymd,
          firstTime: hmNow,
          code,
          name: String(it.name || code),
          ind: String(it.ind || "主板"),
          pool,
          seedTag: String(it.radarSeedFundFirst ? "em_fund" : (it.seedTag || "em")),
          tier,
          score: Number(it.radarEvScore || 0),
          firstPx: px,
          peakPx: px,
          lowPx: px,
          firstChg: chg,
          sup08,
          ov05,
          chipRatio,
          wallTag: String(it.radarWallTag || "LIGHT"),
          mainFlowPct: Number(it.radarMainFlowPct ?? 0),
          g60: Number(it.radarG60 ?? 0),
          firstEpoch: nowMs,
          lastSeenEpoch: nowMs
        };
        pendChanged = true;
        return;
      }
      if (px > Number(pend.peakPx || 0)) { pend.peakPx = px; pendChanged = true; }
      if (!pend.lowPx || px < Number(pend.lowPx)) { pend.lowPx = px; pendChanged = true; }
      pend.lastSeenEpoch = nowMs;
      if (tier === "FAKE" || it.radarFundDiverge || it.radarThinPad || it.radarHeavyOv || px < 3.5) {
        delete pending[code];
        pendChanged = true;
        return;
      }
      if (isSealedNow || it.radarHardReject || it.radarDormant || isWallNow) return;
      const firstPx = Number(pend.firstPx || px);
      if (px < firstPx * 0.985) return;
      const dtFirst = nowMs - Number(pend.firstEpoch || 0);
      const minPushStep = Math.max(0.03, firstPx * 0.003);
      let promoKind = "";
      let promoLbl = "";
      if (isBreakNow && px > firstPx && dtFirst >= 20000) {
        promoKind = "WALL_BREAK";
        promoLbl = "🚀破墙";
      } else if (dtFirst >= 25000 && (px - firstPx) >= minPushStep && posFund) {
        promoKind = "PUSH";
        promoLbl = "📈推升";
      } else if (dtFirst >= 25000 && px >= firstPx * 0.999 && Number(pend.lowPx || px) < firstPx * 0.995 && it.aboveVwap && posFund) {
        promoKind = "DIP_HOLD";
        promoLbl = "🛡️回踩承接";
      } else if (dtFirst >= 150000 && (px - firstPx) >= minPushStep && posFund) {
        promoKind = "REIGNITE";
        promoLbl = "🔄再启动";
      }
      if (!promoKind) return;
      const relFromFirst = firstPx > 0 ? Number((((px - firstPx) / firstPx) * 100).toFixed(2)) : 0;
      const eVwapBias = Number(it.radarVwapBias ?? (it.vwap > 0 ? (((px / it.vwap) - 1) * 100) : 0));
      log.unshift({
        date: ymd,
        firstTime: pend.firstTime,
        lastTime: hmNow,
        code,
        name: String(it.name || pend.name || code),
        ind: String(it.ind || pend.ind || "主板"),
        pool: pend.pool,
        seedTag: String(it.radarSeedFundFirst ? "em_fund" : (pend.seedTag || it.seedTag || "em")),
        tier: tier === "TRUE" ? "TRUE" : pend.tier,
        score: Math.max(Number(pend.score || 0), Number(it.radarEvScore || 0)),
        firstPx,
        peakPx: Math.max(Number(pend.peakPx || px), px),
        lowPx: Math.min(Number(pend.lowPx || px), px),
        lastPx: px,
        closePx: 0,
        firstChg: Number(pend.firstChg || 0),
        lastChg: chg,
        sup08: Number(pend.sup08 ?? 12),
        ov05: Number(pend.ov05 ?? 10),
        chipRatio: Number(pend.chipRatio ?? 1.2),
        wallTag: String(it.radarWallTag || pend.wallTag || "LIGHT"),
        mainFlowPct: Number(it.radarMainFlowPct ?? pend.mainFlowPct ?? 0),
        g60: Number(pend.g60 ?? 0),
        events: [
          { seq: 1, hm: pend.firstTime, px: firstPx, chg: Number(pend.firstChg || 0), relPct: 0, kind: "FIRST", lbl: "首捕" },
          { seq: 2, hm: hmNow, px, chg, relPct: relFromFirst, kind: promoKind, lbl: promoLbl }
        ],
        confirmedEntry: true,
        entryPx: px,
        entryChg: chg,
        entryVwapBias: Number(eVwapBias.toFixed(2)),
        maxDrawdownPct: 0,
        entryTime: hmNow,
        entryKind: promoKind,
        entryPlan: String(it.radarEntryPlan || (chg <= 4.5 ? "LOW_IGNITE" : (chg > 6.2 ? "OVERHIGH_SKIP" : "WAIT_DIP"))),
        sealedDone: false,
        wallPaused: false,
        wallReason: "",
        lastEventEpoch: nowMs,
        lastSeenEpoch: nowMs,
        hits: 2
      });
      delete pending[code];
      changed = true;
      pendChanged = true;
    } else {
      const r = log[idx];
      r.events = _v5834NormEvents(r);
      const prevSeen = Number(r.lastSeenEpoch || 0);
      const prevEvMs = Number(r.lastEventEpoch || 0);
      const lastEv = r.events[r.events.length - 1];
      const dtEv = nowMs - prevEvMs;
      const dtSeen = nowMs - prevSeen;
      const relFromFirst = r.firstPx > 0 ? Number((((px - r.firstPx) / r.firstPx) * 100).toFixed(2)) : 0;
      const baseEntryPx = Number(r.entryPx || r.firstPx || 0);
      if (baseEntryPx > 0) {
        const curDd = Number((((px - baseEntryPx) / baseEntryPx) * 100).toFixed(2));
        if (curDd < Number(r.maxDrawdownPct ?? 0)) { r.maxDrawdownPct = curDd; changed = true; }
      }
      if (r.lastPx !== px || r.lastChg !== chg || r.lastTime !== hmNow) {
        r.lastPx = px;
        r.lastChg = chg;
        r.lastTime = hmNow;
        if (px > Number(r.peakPx || 0)) r.peakPx = px;
        if (!r.lowPx || px < Number(r.lowPx)) r.lowPx = px;
        if (Number(it.radarEvScore || 0) > Number(r.score || 0)) r.score = Number(it.radarEvScore || 0);
        if (tier === "TRUE") r.tier = "TRUE";
        changed = true;
      }
      r.lastSeenEpoch = nowMs;
      // V58.38 已封板冻结机制：封板前捕捉的票涨停时仅打1枚 🔒封板 终点勋章并冻结，彻底杜绝8连刷REIGNITE！
      if (r.sealedDone) return;
      if (isSealedNow) {
        r.sealedDone = true;
        r.wallPaused = false;
        r.wallReason = "";
        if (lastEv.kind !== "SEALED" && r.events.length < 10) {
          r.events.push({ seq: r.events.length + 1, hm: hmNow, px, chg, relPct: relFromFirst, kind: "SEALED", lbl: "🔒封板" });
          r.hits = r.events.length;
          r.lastEventEpoch = nowMs;
        }
        changed = true;
        return;
      }
      // 1) 实时遇墙状态同步
      if (isWallNow) {
        const wReason = it.radarStallWall
          ? "冰山滞涨"
          : (it.radarWallTag === "HEAVY"
            ? "五档死墙"
            : (Number(it.radarLiveDistRes1 || 0) <= 0 ? "初破未稳+0.8%" : `距压+${Number(it.radarLiveDistRes1 || 0).toFixed(1)}%`));
        if (!r.wallPaused || r.wallReason !== wReason) {
          r.wallPaused = true;
          r.wallReason = wReason;
          changed = true;
        }
        if (dtEv >= 28000 && lastEv.kind !== "WALL_HIT" && r.events.length < 10) {
          r.events.push({ seq: r.events.length + 1, hm: hmNow, px, chg, relPct: relFromFirst, kind: "WALL_HIT", lbl: "🧱遇墙" });
          r.hits = r.events.length;
          r.lastEventEpoch = nowMs;
          changed = true;
        }
        return;
      }
      // 2) 遇墙后真破墙/破箱体复活
      if (isBreakNow) {
        if (r.wallPaused) {
          r.wallPaused = false;
          r.wallReason = "";
          changed = true;
        }
        if (dtEv >= 28000 && lastEv.kind !== "WALL_BREAK" && r.events.length < 10) {
          r.events.push({ seq: r.events.length + 1, hm: hmNow, px, chg, relPct: relFromFirst, kind: "WALL_BREAK", lbl: "🚀破墙" });
          r.hits = r.events.length;
          r.lastEventEpoch = nowMs;
          if (!r.confirmedEntry && px > Number(r.firstPx || 0)) {
            r.confirmedEntry = true;
            r.entryPx = px;
            r.entryChg = chg;
            r.entryTime = hmNow;
            r.entryKind = "WALL_BREAK";
          }
          changed = true;
        }
        return;
      }
      if (r.wallPaused && !isWallNow) {
        r.wallPaused = false;
        r.wallReason = "";
        changed = true;
      }
      // 3) 干净状态下，防1分钱碎刷与原地平价刷REIGNITE：所有向上节点均须走出实质台阶 >= max(0.03元, 上次价*0.3%)
      if (tier === "FAKE" || it.radarHardReject || it.radarDormant) return;
      if (dtEv >= 28000 && r.events.length < 10) {
        const minPushStep = Math.max(0.03, Number(lastEv.px || px) * 0.003);
        let newKind = "";
        let newLbl = "";
        if ((px - Number(lastEv.px || 0)) >= minPushStep && posFund) {
          newKind = "PUSH";
          newLbl = "📈推升";
        } else if (
          (Number(lastEv.px || 0) - px) >= Math.max(0.02, px * 0.002) &&
          px > Number(r.firstPx || 0) &&
          it.aboveVwap &&
          posFund &&
          !(lastEv.kind === "DIP_HOLD" && Math.abs(px - Number(lastEv.px || 0)) < minPushStep)
        ) {
          newKind = "DIP_HOLD";
          newLbl = "🛡️回踩承接";
        } else if (dtSeen >= 90000 && (px - Number(lastEv.px || 0)) >= minPushStep && px > Number(r.firstPx || 0) && posFund) {
          newKind = "REIGNITE";
          newLbl = "🔄再启动";
        }
        if (newKind) {
          const seq = r.events.length + 1;
          r.events.push({
            seq,
            hm: hmNow,
            px,
            chg,
            relPct: relFromFirst,
            kind: newKind,
            lbl: newLbl
          });
          r.hits = r.events.length;
          r.lastEventEpoch = nowMs;
          if (!r.confirmedEntry && px > Number(r.firstPx || 0) && (!Array.isArray(it.radarMissing) || !it.radarMissing.length || tier === "TRUE")) {
            r.confirmedEntry = true;
            r.entryPx = px;
            r.entryChg = chg;
            r.entryTime = hmNow;
            r.entryKind = newKind;
          }
          changed = true;
        }
      }
    }
  });
  if (changed) _v5831SaveDynLog(log);
  if (pendChanged) _v5836SavePending(pending);
}

// V58.36/V58.38 掉出前40榜的已转正老票：持续实时盯铁墙/破墙/封板冻结，并受交易时段门禁约束！
function syncOffboardDynWallStateV5836(liveList) {
  const { ymd, hms } = _v5831BjParts();
  const hmNow = hms.slice(0, 5);
  const inEventWin = _v5838IsDynEventWindow(hms);
  const afterClose = hmNow >= "15:00";
  const nowMs = Date.now();
  const liveSet = new Set((liveList || []).filter((x) => x && x.code).map((x) => String(x.code)));
  const qMap = (typeof V49 !== "undefined" && V49 && V49.liveQt && typeof V49.liveQt === "object") ? V49.liveQt : null;
  if (!qMap) return;
  const ancMap = (typeof ANCHOR_MAP !== "undefined" && ANCHOR_MAP && typeof ANCHOR_MAP === "object") ? ANCHOR_MAP : {};
  const log = _v5831LoadDynLog();
  let changed = false;
  log.forEach((r) => {
    if (!r || r.date !== ymd || liveSet.has(String(r.code))) return;
    r.events = _v5834NormEvents(r);
    if (r.events.length < 2) return;
    const qt = qMap[r.code];
    if (!qt) return;
    const px = Number(qt.price || qt.px || 0);
    if (!(px > 0)) return;
    const prevClose = Number(qt.prevClose || qt.yclose || 0);
    const chg = qt.chg != null ? Number(qt.chg) : (prevClose > 0 ? Number((((px - prevClose) / prevClose) * 100).toFixed(2)) : Number(r.lastChg || 0));
    const baseEntryPx = Number(r.entryPx || r.firstPx || 0);
    if (baseEntryPx > 0) {
      const curDd = Number((((px - baseEntryPx) / baseEntryPx) * 100).toFixed(2));
      if (curDd < Number(r.maxDrawdownPct ?? 0)) { r.maxDrawdownPct = curDd; changed = true; }
    }
    if (r.lastPx !== px || r.lastChg !== chg || (afterClose && r.closePx !== px)) {
      r.lastPx = px;
      r.lastChg = chg;
      r.lastTime = afterClose ? "15:00" : hmNow;
      if (afterClose) r.closePx = px;
      if (px > Number(r.peakPx || 0)) r.peakPx = px;
      if (!r.lowPx || px < Number(r.lowPx)) r.lowPx = px;
      changed = true;
    }
    if (!inEventWin || r.sealedDone) return;
    const lastEv = r.events[r.events.length - 1];
    const relFromFirst = r.firstPx > 0 ? Number((((px - r.firstPx) / r.firstPx) * 100).toFixed(2)) : 0;
    if (chg >= 9.5) {
      r.sealedDone = true;
      r.wallPaused = false;
      r.wallReason = "";
      if (lastEv.kind !== "SEALED" && r.events.length < 10) {
        r.events.push({ seq: r.events.length + 1, hm: hmNow, px, chg, relPct: relFromFirst, kind: "SEALED", lbl: "🔒封板" });
        r.hits = r.events.length;
        r.lastEventEpoch = nowMs;
      }
      changed = true;
      return;
    }
    const anc = ancMap[r.code] || {};
    const res1Px = Number(anc.res1 || 0);
    const ov05 = Number(anc.ov05 ?? r.ov05 ?? 15);
    const sup08 = Number(anc.sup08 ?? r.sup08 ?? 12);
    const liveDistRes1 = res1Px > 0 ? Number((((res1Px - px) / px) * 100).toFixed(2)) : 99;
    const wb = (typeof computeOrderBookWallV575 === "function")
      ? computeOrderBookWallV575(qt, Number(qt.amtWan || 0), Number(qt.vr || 1), false)
      : { wallTag: "LIGHT", wallEatSec: null };
    const isInWallZone = res1Px > 0 && liveDistRes1 > -0.8 && liveDistRes1 < 2.0;
    const isPaperWall = isInWallZone && ov05 < 8.0 && sup08 >= 15.0 && wb.wallTag !== "HEAVY" && (wb.wallTag === "LIGHT" || (wb.wallTag === "EAT" && wb.wallEatSec != null && wb.wallEatSec <= 25));
    const isBroken = res1Px > 0 && px >= res1Px * 1.008 && wb.wallTag !== "HEAVY";
    const isIronWall = !isBroken && (wb.wallTag === "HEAVY" || (isInWallZone && !isPaperWall));
    const dtEv = nowMs - Number(r.lastEventEpoch || 0);
    if (isIronWall) {
      const wReason = wb.wallTag === "HEAVY" ? "五档死墙" : (liveDistRes1 <= 0 ? "初破未稳+0.8%" : `距压+${liveDistRes1.toFixed(1)}%`);
      if (!r.wallPaused || r.wallReason !== wReason) {
        r.wallPaused = true;
        r.wallReason = wReason;
        changed = true;
      }
      if (dtEv >= 28000 && lastEv.kind !== "WALL_HIT" && r.events.length < 10) {
        r.events.push({ seq: r.events.length + 1, hm: hmNow, px, chg, relPct: relFromFirst, kind: "WALL_HIT", lbl: "🧱遇墙" });
        r.hits = r.events.length;
        r.lastEventEpoch = nowMs;
        changed = true;
      }
    } else if (isBroken) {
      const wasPaused = Boolean(r.wallPaused);
      if (r.wallPaused) {
        r.wallPaused = false;
        r.wallReason = "";
        changed = true;
      }
      if ((wasPaused || dtEv >= 28000) && lastEv.kind !== "WALL_BREAK" && r.events.length < 10) {
        r.events.push({ seq: r.events.length + 1, hm: hmNow, px, chg, relPct: relFromFirst, kind: "WALL_BREAK", lbl: "🚀破墙" });
        r.hits = r.events.length;
        r.lastEventEpoch = nowMs;
        changed = true;
      }
    } else if (r.wallPaused) {
      r.wallPaused = false;
      r.wallReason = "";
      changed = true;
    }
  });
  if (changed) _v5831SaveDynLog(log);
}

// V58.38 掉榜静默草稿及时转正（防联域股份首捕后掉榜错过+2%~+5%早段确认）+ 定时全量现价/收盘/T+1回填触发器
let _lastAutoDynPriceSyncMsV5838 = 0;
function syncOffboardPendingAndAutoRefreshV5838(liveList) {
  const { ymd, hms } = _v5831BjParts();
  const hmNow = hms.slice(0, 5);
  const nowMs = Date.now();
  const liveSet = new Set((liveList || []).filter((x) => x && x.code).map((x) => String(x.code)));
  const qMap = (typeof V49 !== "undefined" && V49 && V49.liveQt && typeof V49.liveQt === "object") ? V49.liveQt : null;
  if (qMap && _v5838IsDynEventWindow(hms)) {
    const pending = _v5836LoadPending();
    const log = _v5831LoadDynLog();
    const ancMap = (typeof ANCHOR_MAP !== "undefined" && ANCHOR_MAP && typeof ANCHOR_MAP === "object") ? ANCHOR_MAP : {};
    let changed = false;
    let pendChanged = false;
    Object.keys(pending).forEach((code) => {
      if (liveSet.has(code)) return;
      const pend = pending[code];
      if (!pend || pend.date !== ymd) return;
      const qt = qMap[code];
      if (!qt) return;
      const px = Number(qt.price || qt.px || 0);
      if (!(px >= 3.5)) return;
      const prevClose = Number(qt.prevClose || qt.yclose || 0);
      const chg = qt.chg != null ? Number(qt.chg) : (prevClose > 0 ? Number((((px - prevClose) / prevClose) * 100).toFixed(2)) : Number(pend.firstChg || 0));
      if (px > Number(pend.peakPx || 0)) { pend.peakPx = px; pendChanged = true; }
      if (!pend.lowPx || px < Number(pend.lowPx)) { pend.lowPx = px; pendChanged = true; }
      if (chg >= 9.5) return;
      const firstPx = Number(pend.firstPx || px);
      if (px < firstPx * 0.985) return;
      const dtFirst = nowMs - Number(pend.firstEpoch || 0);
      const minPushStep = Math.max(0.03, firstPx * 0.003);
      if (dtFirst < 25000 || (px - firstPx) < minPushStep) return;
      const anc = ancMap[code] || {};
      const res1Px = Number(anc.res1 || 0);
      const ov05 = Number(anc.ov05 ?? pend.ov05 ?? 12);
      const sup08 = Number(anc.sup08 ?? pend.sup08 ?? 15);
      const liveDistRes1 = res1Px > 0 ? Number((((res1Px - px) / px) * 100).toFixed(2)) : 99;
      const wb = (typeof computeOrderBookWallV575 === "function")
        ? computeOrderBookWallV575(qt, Number(qt.amtWan || 0), Number(qt.vr || 1), false)
        : { wallTag: "LIGHT", wallEatSec: null };
      const isInWallZone = res1Px > 0 && liveDistRes1 > -0.8 && liveDistRes1 < 2.0;
      const isPaperWall = isInWallZone && ov05 < 8.0 && sup08 >= 15.0 && wb.wallTag !== "HEAVY" && (wb.wallTag === "LIGHT" || (wb.wallTag === "EAT" && wb.wallEatSec != null && wb.wallEatSec <= 25));
      if (wb.wallTag === "HEAVY" || (isInWallZone && !isPaperWall)) return;
      if (log.some((r) => r.date === ymd && String(r.code) === code)) { delete pending[code]; pendChanged = true; return; }
      const relFromFirst = firstPx > 0 ? Number((((px - firstPx) / firstPx) * 100).toFixed(2)) : 0;
      const vwapEst = Number(qt.vwap || 0);
      const eVwapBias = vwapEst > 0 ? Number((((px / vwapEst) - 1) * 100).toFixed(2)) : 0;
      log.unshift({
        date: ymd,
        firstTime: pend.firstTime,
        lastTime: hmNow,
        code,
        name: String(pend.name || code),
        ind: String(pend.ind || "主板"),
        pool: pend.pool,
        seedTag: String(pend.seedTag || "em"),
        tier: pend.tier || "WATCH",
        score: Number(pend.score || 0),
        firstPx,
        peakPx: Math.max(Number(pend.peakPx || px), px),
        lowPx: Math.min(Number(pend.lowPx || px), px),
        lastPx: px,
        closePx: 0,
        firstChg: Number(pend.firstChg || 0),
        lastChg: chg,
        sup08,
        ov05,
        chipRatio: Number(pend.chipRatio ?? 1.2),
        wallTag: String(wb.wallTag || pend.wallTag || "LIGHT"),
        mainFlowPct: Number(pend.mainFlowPct ?? 0),
        g60: Number(pend.g60 ?? 0),
        events: [
          { seq: 1, hm: pend.firstTime, px: firstPx, chg: Number(pend.firstChg || 0), relPct: 0, kind: "FIRST", lbl: "首捕" },
          { seq: 2, hm: hmNow, px, chg, relPct: relFromFirst, kind: "PUSH", lbl: "📈推升" }
        ],
        confirmedEntry: true,
        entryPx: px,
        entryChg: chg,
        entryVwapBias: eVwapBias,
        maxDrawdownPct: 0,
        entryTime: hmNow,
        entryKind: "PUSH",
        entryPlan: chg <= 4.5 ? "LOW_IGNITE" : (chg > 6.2 ? "OVERHIGH_SKIP" : "WAIT_DIP"),
        sealedDone: false,
        wallPaused: false,
        wallReason: "",
        lastEventEpoch: nowMs,
        lastSeenEpoch: nowMs,
        hits: 2
      });
      delete pending[code];
      changed = true;
      pendChanged = true;
    });
    if (changed) _v5831SaveDynLog(log);
    if (pendChanged) _v5836SavePending(pending);
  }
  // 定时全量现价/收盘/T+1回填（盘中每3分钟一次，或15:01收盘后补齐收盘价）
  const autoInterval = (hmNow >= "15:01" && hmNow <= "15:30") ? 120000 : 180000;
  if ((nowMs - _lastAutoDynPriceSyncMsV5838) >= autoInterval && typeof refreshDynPickLogPricesV5831 === "function") {
    _lastAutoDynPriceSyncMsV5838 = nowMs;
    try { refreshDynPickLogPricesV5831(true); } catch (_) {}
  }
}

function renderStickyDynLogStripV5831(liveList) {
  const { ymd } = _v5831BjParts();
  const liveSet = new Set((liveList || []).filter((x) => x && x.code).map((x) => String(x.code)));
  const todayRows = _v5831LoadDynLog().filter((r) => r.date === ymd && _v5834NormEvents(r).length >= 2);
  const pendCnt = Object.keys(_v5836LoadPending()).length;
  if (!todayRows.length) {
    if (!pendCnt) return "";
    return `<div class="v5831-sticky-strip">
      <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:6px;">
        <span style="font-size:11.6px;font-weight:800;color:var(--txt-2);">🤫 后台静默初捕观察中：<b>${pendCnt}</b> 只（二次实质确认后自动补全 ①→② 正式上墙，彻底降噪）</span>
        <button type="button" class="pill-btn gold-act" onclick="openDynPickLogModalV5831()">📒 历史轨迹 &amp; 因子验真台 ›</button>
      </div>
    </div>`;
  }
  const cards = todayRows.slice(0, 12).map((r) => {
    const inLive = liveSet.has(String(r.code));
    const evs = _v5834NormEvents(r);
    const ret = r.firstPx > 0 ? ((Number(r.lastPx || r.firstPx) - r.firstPx) / r.firstPx) * 100 : 0;
    const peakRet = r.firstPx > 0 ? ((Number(r.peakPx || r.firstPx) - r.firstPx) / r.firstPx) * 100 : 0;
    const rCls = ret >= 0 ? "up" : "dn";
    const statusTxt = r.wallPaused
      ? "🧱遇墙暂停"
      : (r.confirmedEntry
        ? (r.entryKind === "DIP_HOLD" ? "✅回踩入场" : (r.entryKind === "WALL_BREAK" ? "🚀破墙入场" : "✅连推入场"))
        : (inLive ? "🔥在榜" : "📌留痕"));
    const badgeBg = r.wallPaused ? "rgba(245,158,11,0.22)" : (r.confirmedEntry ? "rgba(16,185,129,0.22)" : (inLive ? "rgba(245,158,11,0.20)" : "rgba(148,163,184,0.18)"));
    const badgeClr = r.wallPaused ? "var(--warn)" : (r.confirmedEntry ? "var(--dn)" : (inLive ? "var(--gold)" : "var(--txt-3)"));
    return `<div class="v5831-sticky-card ${inLive || (r.confirmedEntry && !r.wallPaused) ? "live" : ""}" onclick="openStockFromRadarV570('${esc(r.code)}')">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:4px;">
        <b style="color:var(--txt-1);font-size:12px;">${esc(r.name)}</b>
        <span style="font-size:9.6px;font-weight:900;padding:1px 6px;border-radius:99px;background:${badgeBg};color:${badgeClr};">${statusTxt}</span>
      </div>
      <div style="display:flex;flex-wrap:wrap;gap:2px;font-size:9.8px;margin-top:2px;">${_v5834RenderEventChainHtml(r, true)}</div>
      <div style="display:flex;justify-content:space-between;font-size:10.5px;font-weight:800;margin-top:2px;">
        <span>现${Number(r.lastPx).toFixed(2)} · 最高+${peakRet.toFixed(1)}%</span>
        <span class="${rCls}">${ret >= 0 ? "+" : ""}${ret.toFixed(2)}%</span>
      </div>
      <div style="display:flex;justify-content:space-between;align-items:center;margin-top:2px;">
        <span style="font-size:9.6px;color:var(--txt-3);">底垫${Number(r.sup08 || 0).toFixed(0)}% · 命中${evs.length}次</span>
        <button type="button" class="v5827-mini-btn sim-btn" onclick="openPaperTradeModalV5831(event,'${esc(r.code)}','${esc(r.name)}',${Number(r.lastPx || r.firstPx)},'📌动态留痕')">🎮模拟</button>
      </div>
    </div>`;
  }).join("");
  const pendTag = pendCnt > 0 ? ` · 静默初捕观察 ${pendCnt}只` : "";
  return `<div class="v5831-sticky-strip">
    <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:6px;">
      <span style="font-size:12.4px;font-weight:900;color:var(--txt-1);">📌 今日二次确认轨迹 (${todayRows.length}只 · 自动补全①→②${pendTag})</span>
      <button type="button" class="pill-btn gold-act" onclick="openDynPickLogModalV5831()">📒 打开全部轨迹 &amp; 因子验真台 ›</button>
    </div>
    <div class="v5831-sticky-grid">${cards}</div>
  </div>`;
}

function openDynPickLogModalV5831() {
  const m = document.getElementById("dynPickLogModalV5831");
  if (m) m.style.display = "flex";
  renderDynPickLogModalV5831();
}
function closeDynPickLogModalV5831() {
  const m = document.getElementById("dynPickLogModalV5831");
  if (m) m.style.display = "none";
}

function _v5834CalcGroupStat(rows, useEntryPx = false) {
  if (!rows.length) return { n: 0, wr: 0, avg: 0 };
  const rets = rows.map((r) => {
    const base = (useEntryPx && r.entryPx > 0) ? Number(r.entryPx) : Number(r.firstPx || 0);
    return base > 0 ? ((Number(r.lastPx || base) - base) / base) * 100 : 0;
  });
  const win = rets.filter((x) => x > 0).length;
  return {
    n: rows.length,
    wr: (win / rows.length) * 100,
    avg: rets.reduce((a, b) => a + b, 0) / rows.length
  };
}

function renderDynPickLogModalV5831() {
  const statsEl = document.getElementById("dynPickLogStatsV5831");
  const bodyEl = document.getElementById("dynPickLogBodyV5831");
  if (!statsEl || !bodyEl) return;
  const { ymd } = _v5831BjParts();
  const rawLog = _v5831LoadDynLog();
  const legacy1Cnt = rawLog.filter((r) => _v5834NormEvents(r).length < 2).length;
  // V58.36/V58.38 仅展示与统计「已二次转正(>=2次)」的干净票
  const log = rawLog.filter((r) => _v5834NormEvents(r).length >= 2);
  const pendCnt = Object.keys(_v5836LoadPending()).length;
  const todayCnt = log.filter((r) => r.date === ymd).length;
  const allStat = _v5834CalcGroupStat(log, false);
  const entryStat = _v5834CalcGroupStat(log, true);
  const lowRows5837 = log.filter((r) => r.entryPlan === "LOW_IGNITE" || Number(r.entryChg ?? r.firstChg ?? 0) <= 4.5);
  const dipRows5837 = log.filter((r) => r.entryKind === "DIP_HOLD" || r.entryPlan === "DIP_READY");
  const hiRows5837 = log.filter((r) => r.entryPlan === "OVERHIGH_SKIP" || Number(r.entryChg ?? r.firstChg ?? 0) > 6.2);
  const thickRows = log.filter((r) => Number(r.sup08 || 0) >= 25);
  const lightOvRows = log.filter((r) => Number(r.ov05 ?? 99) <= 8);
  const t1Rows5838 = log.filter((r) => Number(r.t1ClosePx || 0) > 0 && Number(r.entryPx || r.firstPx || 0) > 0);
  const t1Rets = t1Rows5838.map((r) => {
    const b = Number(r.entryPx || r.firstPx || 1);
    return ((Number(r.t1ClosePx) - b) / b) * 100;
  });
  const t1Wr = t1Rets.length ? (t1Rets.filter((x) => x > 0).length / t1Rets.length) * 100 : 0;
  const t1Avg = t1Rets.length ? (t1Rets.reduce((a, b) => a + b, 0) / t1Rets.length) : 0;
  const lowStat = _v5834CalcGroupStat(lowRows5837, true);
  const dStat = _v5834CalcGroupStat(dipRows5837, true);
  const hiStat = _v5834CalcGroupStat(hiRows5837, true);
  const tStat = _v5834CalcGroupStat(thickRows, false);
  const lStat = _v5834CalcGroupStat(lightOvRows, false);
  statsEl.innerHTML = `
    <div class="v5831-kpi"><div class="v5831-kpi-k">二次转正捕捉</div><div class="v5831-kpi-v">${log.length} <span style="font-size:11px;color:var(--txt-3);">(今日${todayCnt}${pendCnt ? `·观察${pendCnt}` : ""}${legacy1Cnt ? `·旧1次${legacy1Cnt}` : ""})</span></div></div>
    <div class="v5831-kpi"><div class="v5831-kpi-k">①首捕 / ②入场起算均盈</div><div class="v5831-kpi-v ${entryStat.avg >= 0 ? "up" : "dn"}" style="font-size:13px;">${allStat.avg >= 0 ? "+" : ""}${allStat.avg.toFixed(2)}% / ${entryStat.avg >= 0 ? "+" : ""}${entryStat.avg.toFixed(2)}%</div></div>
    <div class="v5831-kpi"><div class="v5831-kpi-k">📅T+1隔日真实胜率/均盈 (${t1Rows5838.length})</div><div class="v5831-kpi-v ${t1Avg >= 0 ? "up" : "dn"}" style="font-size:13px;">${t1Rows5838.length ? `${t1Wr.toFixed(0)}% · ${t1Avg >= 0 ? "+" : ""}${t1Avg.toFixed(2)}%` : "次日自动回填"}</div></div>
    <div class="v5831-kpi"><div class="v5831-kpi-k">🎯低位≤4.5%(${lowStat.n}) vs 🧲回踩(${dStat.n}) vs ⚠️高位(${hiStat.n})</div><div class="v5831-kpi-v" style="font-size:12.5px;">${lowStat.avg >= 0 ? "+" : ""}${lowStat.avg.toFixed(1)}% / ${dStat.avg >= 0 ? "+" : ""}${dStat.avg.toFixed(1)}% / ${hiStat.avg >= 0 ? "+" : ""}${hiStat.avg.toFixed(1)}%</div></div>
    <div class="v5831-kpi"><div class="v5831-kpi-k">🛡️厚底垫(${tStat.n}) / 🪶轻筹(${lStat.n})</div><div class="v5831-kpi-v" style="font-size:13px;">${tStat.wr.toFixed(0)}% / ${lStat.wr.toFixed(0)}%</div></div>
  `;
  if (!log.length) {
    bodyEl.innerHTML = `<div style="padding:20px;text-align:center;color:var(--txt-3);font-size:12px;">暂无已二次转正的捕捉轨迹${pendCnt ? `（当前后台静默初捕观察中：<b>${pendCnt}</b> 只）` : ""}。<br>V58.38 严格限定盘中交易时段、拒录 &lt;3.5元与已封板票，首次命中静默存档不露面，二次实质确认时自动补齐 <b>①首捕 → ②确认</b> 并自动回填收盘与 T+1 隔日收益！</div>`;
    return;
  }
  bodyEl.innerHTML = log.slice(0, 120).map((r) => {
    const evs = _v5834NormEvents(r);
    const showPx = Number(r.closePx || r.lastPx || r.firstPx || 0);
    const ret = r.firstPx > 0 ? ((showPx - r.firstPx) / r.firstPx) * 100 : 0;
    const peakRet = r.firstPx > 0 ? ((Number(r.peakPx || r.firstPx) - r.firstPx) / r.firstPx) * 100 : 0;
    const confTag = r.sealedDone
      ? `<span style="font-size:9.8px;font-weight:900;padding:1px 6px;border-radius:99px;background:rgba(250,204,21,0.22);color:#fbbf24;">🔒封板成功</span>`
      : (r.wallPaused
        ? `<span style="font-size:9.8px;font-weight:900;padding:1px 6px;border-radius:99px;background:rgba(245,158,11,0.22);color:var(--warn);">🧱遇墙暂停${r.wallReason ? `(${esc(r.wallReason)})` : ""}</span>`
        : `<span style="font-size:9.8px;font-weight:900;padding:1px 6px;border-radius:99px;background:rgba(16,185,129,0.20);color:var(--dn);">${r.entryKind === "DIP_HOLD" ? "✅回踩承接入场" : (r.entryKind === "WALL_BREAK" ? "🚀破墙确认入场" : "✅连推确认入场")}</span>`);
    const baseEntry = Number(r.entryPx || r.firstPx || 0);
    const t1Html = (Number(r.t1ClosePx || 0) > 0 && baseEntry > 0)
      ? (() => {
          const t1c = ((Number(r.t1ClosePx) - baseEntry) / baseEntry) * 100;
          const t1h = Number(r.t1HighPx || 0) > 0 ? ((Number(r.t1HighPx) - baseEntry) / baseEntry) * 100 : t1c;
          return `<span style="font-size:9.8px;font-weight:800;padding:1px 6px;border-radius:99px;background:rgba(56,189,248,0.16);color:${t1c >= 0 ? "var(--up)" : "var(--dn)"};">T+1收${t1c >= 0 ? "+" : ""}${t1c.toFixed(1)}% / 高${t1h >= 0 ? "+" : ""}${t1h.toFixed(1)}%</span>`;
        })()
      : "";
    const seedLbl = r.seedTag === "em_fund" ? "💧资金在价先" : (r.seedTag === "em_vr" ? "📊量比先动" : "⚡急涨榜");
    const extraMeta = ` · 来源 <b>${seedLbl}</b>${r.entryVwapBias != null ? ` · 偏均 <b>${Number(r.entryVwapBias) >= 0 ? "+" : ""}${Number(r.entryVwapBias).toFixed(1)}%</b>` : ""}${r.maxDrawdownPct != null && Number(r.maxDrawdownPct) < 0 ? ` · 最大回撤 <b>${Number(r.maxDrawdownPct).toFixed(1)}%</b>` : ""}`;
    return `<div class="v5831-row" style="flex-direction:column;align-items:stretch;">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;">
        <div>
          <b style="font-size:13px;">${esc(r.name)}</b> <span style="color:var(--txt-3);font-size:10.5px;">${esc(r.code)} · ${esc(r.date)} · ${esc(r.pool)}</span> ${confTag} ${t1Html}
        </div>
        <div style="display:flex;align-items:center;gap:6px;">
          <span style="font-size:11px;">${r.closePx ? "收" : "现"} <b>${showPx.toFixed(2)}</b> (最高+${peakRet.toFixed(1)}%)</span>
          <b class="${ret >= 0 ? "up" : "dn"}" style="font-size:13px;">${ret >= 0 ? "+" : ""}${ret.toFixed(2)}%</b>
          <button type="button" class="v5827-mini-btn sim-btn" onclick="openPaperTradeModalV5831(event,'${esc(r.code)}','${esc(r.name)}',${showPx},'📒捕捉验证')">🎮模拟</button>
          <button type="button" class="v5827-mini-btn" onclick="closeDynPickLogModalV5831();openStockFromRadarV570('${esc(r.code)}')">详情</button>
        </div>
      </div>
      <div style="display:flex;flex-wrap:wrap;align-items:center;gap:4px;font-size:10.4px;margin-top:4px;">
        <span style="color:var(--txt-3);font-weight:800;">轨迹(${evs.length}次)：</span>${_v5834RenderEventChainHtml(r, false)}
      </div>
      <div style="font-size:10px;color:var(--txt-3);margin-top:2px;">
        因子快照：底垫 <b>${Number(r.sup08 || 0).toFixed(0)}%</b> · 上方套牢 <b>${Number(r.ov05 || 0).toFixed(0)}%</b> · 多空比 <b>${Number(r.chipRatio || 0).toFixed(1)}</b> · 资金占比 <b>${Number(r.mainFlowPct || 0).toFixed(1)}%</b> · 盘口 <b>${esc(r.wallTag || "--")}</b>${extraMeta}
      </div>
    </div>`;
  }).join("");
}

async function refreshDynPickLogPricesV5831(silent = false) {
  const log = _v5831LoadDynLog();
  const promoted = log.filter((r) => _v5834NormEvents(r).length >= 2);
  if (!promoted.length) return;
  const { ymd, hms } = _v5831BjParts();
  const hmNow = hms.slice(0, 5);
  const afterClose = hmNow >= "15:00";
  // V58.38 解除80只截断，全量分批拉齐（60只/批）并自动回填今日收盘价 closePx 与昨日票的 T+1 开/高/收盘价！
  const allCodes = [...new Set(promoted.map((r) => String(r.code)).filter(Boolean))];
  if (!silent && typeof showToast === "function") showToast(`🔄 正在全量刷新 ${allCodes.length} 只二次确认票现价与 T+1…`, "info", 2400);
  try {
    for (let i = 0; i < allCodes.length; i += 60) {
      const chunk = allCodes.slice(i, i + 60);
      if (typeof fetchTencentQuotes === "function") {
        try {
          const qtRes = await fetchTencentQuotes(chunk);
          if (qtRes && typeof qtRes === "object") {
            V49.liveQt = V49.liveQt || {};
            Object.keys(qtRes).forEach((k) => {
              if (qtRes[k]) V49.liveQt[k] = Object.assign({}, V49.liveQt[k] || {}, qtRes[k]);
            });
          }
        } catch (_) {}
      } else if (typeof fetchBatchLiveQuotes === "function") {
        try { await fetchBatchLiveQuotes(chunk); } catch (_) {}
      }
    }
    const qMap = (V49.liveQt && typeof V49.liveQt === "object") ? V49.liveQt : {};
    let updated = 0;
    let t1Filled = 0;
    log.forEach((r) => {
      if (_v5834NormEvents(r).length < 2) return;
      const q = qMap[r.code];
      const px = Number((q && (q.price || q.px)) || 0);
      if (!(px > 0)) return;
      if (r.date === ymd) {
        r.lastPx = px;
        if (q.chg != null) r.lastChg = Number(q.chg);
        r.lastTime = afterClose ? "15:00" : hmNow;
        if (afterClose) r.closePx = px;
        if (px > Number(r.peakPx || 0)) r.peakPx = px;
        if (!r.lowPx || px < Number(r.lowPx)) r.lowPx = px;
        const baseE = Number(r.entryPx || r.firstPx || 0);
        if (baseE > 0) {
          const curDd = Number((((px - baseE) / baseE) * 100).toFixed(2));
          if (curDd < Number(r.maxDrawdownPct ?? 0)) r.maxDrawdownPct = curDd;
        }
        updated++;
      } else if (r.date < ymd && (!r.t1Date || r.t1Date === ymd)) {
        // 次日 T+1 自动回填（只回填捕获次日，后续日期不再覆盖）
        r.t1Date = ymd;
        const oPx = Number(q.open || 0);
        const hPx = Number(q.high || 0);
        if (oPx > 0) r.t1OpenPx = oPx;
        if (hPx > 0) r.t1HighPx = Math.max(Number(r.t1HighPx || 0), hPx);
        r.t1ClosePx = px;
        const baseE = Number(r.entryPx || r.firstPx || 0);
        if (baseE > 0) r.t1CloseRetPct = Number((((px - baseE) / baseE) * 100).toFixed(2));
        t1Filled++;
        updated++;
      }
    });
    _v5831SaveDynLog(log);
    renderDynPickLogModalV5831();
    if (!silent && typeof showToast === "function") {
      showToast(`✅ 已全量同步 ${updated} 只捕捉票${t1Filled ? `（含 T+1 回填 ${t1Filled} 只）` : ""}`, "info", 2600);
    }
  } catch (e) {
    if (!silent) renderDynPickLogModalV5831();
  }
}

function exportDynPickLogJsonV5831() {
  // V58.38 默认导出干净的二次转正记录（>=2次命中），杜绝1次闪现残渣污染复盘
  const clean = _v5831LoadDynLog().filter((r) => _v5834NormEvents(r).length >= 2);
  const data = JSON.stringify(clean, null, 2);
  const blob = new Blob([data], { type: "application/json" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `dyn_pick_log_clean_${_v5831BjParts().ymd}.json`;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  if (typeof showToast === "function") showToast(`📤 已导出 ${clean.length} 条干净二次确认记录`, "info", 2400);
}

function pruneLegacySingleHitDynLogV5838() {
  const all = _v5831LoadDynLog();
  const clean = all.filter((r) => _v5834NormEvents(r).length >= 2);
  const removed = all.length - clean.length;
  if (!removed) {
    if (typeof showToast === "function") showToast("✨ 当前记录已全为二次确认干净票，无1次杂音", "info", 2200);
    return;
  }
  if (!confirm(`发现 ${removed} 条旧版仅1次闪现的杂音记录，确认一键清除？（已二次转正的 ${clean.length} 条完全保留）`)) return;
  _v5831SaveDynLog(clean);
  renderDynPickLogModalV5831();
  if (typeof showToast === "function") showToast(`🧹 已清除 ${removed} 条旧版1次杂音，保留 ${clean.length} 条干净记录`, "info", 2600);
}

function clearOldDynPickLogV5831() {
  const { ymd } = _v5831BjParts();
  if (!confirm("只保留今日捕捉记录，清除更早的历史记录？")) return;
  _v5831SaveDynLog(_v5831LoadDynLog().filter((r) => r.date === ymd));
  renderDynPickLogModalV5831();
}

/* --- 独立虚拟模拟交易终端（初始 ¥200,000，与实盘 100% 物理隔离） --- */
function _v5831LoadPaper() {
  const def = { initCash: 200000, cash: 200000, positions: {}, trades: [] };
  try {
    const raw = localStorage.getItem(PAPER_STATE_KEY_V5831);
    if (!raw) return def;
    const obj = JSON.parse(raw);
    if (!obj || typeof obj !== "object") return def;
    return {
      initCash: Number(obj.initCash || 200000),
      cash: Number(obj.cash != null ? obj.cash : 200000),
      positions: obj.positions && typeof obj.positions === "object" ? obj.positions : {},
      trades: Array.isArray(obj.trades) ? obj.trades : []
    };
  } catch (_) { return def; }
}

function _v5831SavePaper(st) {
  try { localStorage.setItem(PAPER_STATE_KEY_V5831, JSON.stringify(st)); } catch (_) {}
}

function openPaperTradeModalV5831(ev, code, name, px, pool) {
  if (ev && ev.stopPropagation) ev.stopPropagation();
  if (code) {
    const q = (V49.liveQt && V49.liveQt[code]) || null;
    const bestPx = Number(px || (q && (q.price || q.px)) || 0);
    _paperPrefillV5831 = {
      code: String(code),
      name: String(name || code),
      px: bestPx > 0 ? bestPx : 10.0,
      pool: String(pool || "手动")
    };
    _paperActiveTabV5831 = "order";
  } else if (!_paperPrefillV5831.code) {
    _paperActiveTabV5831 = "pos";
  }
  const m = document.getElementById("paperTradeModalV5831");
  if (m) m.style.display = "flex";
  renderPaperTradeModalV5831();
}

function closePaperTradeModalV5831() {
  const m = document.getElementById("paperTradeModalV5831");
  if (m) m.style.display = "none";
}

function setPaperTabV5831(tab) {
  _paperActiveTabV5831 = tab;
  renderPaperTradeModalV5831();
}

function setPaperQuickAmtV5831(amt) {
  const pxInp = document.getElementById("ptPxInpV5831");
  const shInp = document.getElementById("ptSharesInpV5831");
  const px = Number(pxInp ? pxInp.value : 0);
  if (px > 0 && shInp) {
    const lots = Math.max(1, Math.floor(amt / (px * 100)));
    shInp.value = lots * 100;
  }
}

function submitPaperOrderV5831(side) {
  const st = _v5831LoadPaper();
  const code = String((document.getElementById("ptCodeInpV5831") || {}).value || "").trim();
  const name = String((document.getElementById("ptNameInpV5831") || {}).value || code).trim();
  const px = Number((document.getElementById("ptPxInpV5831") || {}).value || 0);
  const shares = Math.floor(Number((document.getElementById("ptSharesInpV5831") || {}).value || 0) / 100) * 100;
  const note = String((document.getElementById("ptNoteInpV5831") || {}).value || _paperPrefillV5831.pool || "模拟").trim();
  if (!code || !(px > 0) || !(shares >= 100)) {
    if (typeof showToast === "function") showToast("⚠️ 请填写正确的代码、价格与股数（100股整数倍）", "warn");
    return;
  }
  const { ymd, hms } = _v5831BjParts();
  const amt = px * shares;
  if (side === "BUY") {
    if (amt > st.cash + 0.01) {
      if (typeof showToast === "function") showToast(`⚠️ 模拟可用资金不足（当前 ¥${st.cash.toFixed(0)}）`, "warn");
      return;
    }
    st.cash -= amt;
    const pos = st.positions[code] || { code, name, shares: 0, avgCost: 0, buyDate: ymd, source: note };
    const totalCost = pos.avgCost * pos.shares + amt;
    pos.shares += shares;
    pos.avgCost = totalCost / pos.shares;
    pos.name = name;
    st.positions[code] = pos;
    st.trades.unshift({ ts: `${ymd} ${hms.slice(0, 5)}`, side: "BUY", code, name, px, shares, amt, pnl: 0, pnlPct: 0, note });
    if (typeof showToast === "function") showToast(`✅ 模拟买入 ${name}(${code}) ${shares}股 @ ${px.toFixed(2)}`, "info", 2600);
  } else {
    const pos = st.positions[code];
    if (!pos || pos.shares < shares) {
      if (typeof showToast === "function") showToast("⚠️ 模拟持仓股数不足", "warn");
      return;
    }
    const pnl = (px - pos.avgCost) * shares;
    const pnlPct = pos.avgCost > 0 ? ((px - pos.avgCost) / pos.avgCost) * 100 : 0;
    st.cash += amt;
    pos.shares -= shares;
    if (pos.shares <= 0) delete st.positions[code];
    st.trades.unshift({ ts: `${ymd} ${hms.slice(0, 5)}`, side: "SELL", code, name: pos.name || name, px, shares, amt, pnl, pnlPct, note });
    if (typeof showToast === "function") showToast(`✅ 模拟卖出 ${name} ${shares}股，盈亏 ${pnl >= 0 ? "+" : ""}${pnl.toFixed(0)}元 (${pnlPct >= 0 ? "+" : ""}${pnlPct.toFixed(2)}%)`, "info", 3000);
  }
  _v5831SavePaper(st);
  _paperActiveTabV5831 = "pos";
  renderPaperTradeModalV5831();
}

function quickClosePaperPosV5831(code) {
  const st = _v5831LoadPaper();
  const pos = st.positions[code];
  if (!pos) return;
  const q = (V49.liveQt && V49.liveQt[code]) || null;
  const px = Number((q && (q.price || q.px)) || pos.avgCost || 0);
  const { ymd, hms } = _v5831BjParts();
  const amt = px * pos.shares;
  const pnl = (px - pos.avgCost) * pos.shares;
  const pnlPct = pos.avgCost > 0 ? ((px - pos.avgCost) / pos.avgCost) * 100 : 0;
  st.cash += amt;
  st.trades.unshift({ ts: `${ymd} ${hms.slice(0, 5)}`, side: "SELL", code, name: pos.name, px, shares: pos.shares, amt, pnl, pnlPct, note: "一键平仓" });
  delete st.positions[code];
  _v5831SavePaper(st);
  renderPaperTradeModalV5831();
}

function resetPaperAccountV5831() {
  if (!confirm("确认重置虚拟模拟盘为 ¥200,000（不影响实盘账本）？")) return;
  _v5831SavePaper({ initCash: 200000, cash: 200000, positions: {}, trades: [] });
  renderPaperTradeModalV5831();
}

function exportPaperTradesV5831() {
  const blob = new Blob([JSON.stringify(_v5831LoadPaper(), null, 2)], { type: "application/json" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `paper_trades_${_v5831BjParts().ymd}.json`;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

function renderPaperTradeModalV5831() {
  const tabsEl = document.getElementById("paperTradeTabsV5831");
  const bodyEl = document.getElementById("paperTradeBodyV5831");
  if (!tabsEl || !bodyEl) return;
  const st = _v5831LoadPaper();
  const posList = Object.values(st.positions || {});
  const sells = st.trades.filter((t) => t.side === "SELL");
  let mv = 0;
  posList.forEach((p) => {
    const q = (V49.liveQt && V49.liveQt[p.code]) || null;
    const lp = Number((q && (q.price || q.px)) || p.avgCost || 0);
    mv += lp * p.shares;
  });
  const totalEq = st.cash + mv;
  const totalPnl = totalEq - st.initCash;
  const totalPct = st.initCash > 0 ? (totalPnl / st.initCash) * 100 : 0;
  tabsEl.innerHTML = `
    <button type="button" class="v5831-tab ${_paperActiveTabV5831 === "order" ? "on" : ""}" onclick="setPaperTabV5831('order')">📝 模拟下单</button>
    <button type="button" class="v5831-tab ${_paperActiveTabV5831 === "pos" ? "on" : ""}" onclick="setPaperTabV5831('pos')">💼 模拟持仓 (${posList.length})</button>
    <button type="button" class="v5831-tab ${_paperActiveTabV5831 === "log" ? "on" : ""}" onclick="setPaperTabV5831('log')">📊 流水 &amp; 统计 (${st.trades.length})</button>
  `;
  const summaryHtml = `<div class="v5831-kpi-grid" style="margin-bottom:10px;">
    <div class="v5831-kpi"><div class="v5831-kpi-k">模拟总资产</div><div class="v5831-kpi-v">¥${Math.round(totalEq).toLocaleString()}</div></div>
    <div class="v5831-kpi"><div class="v5831-kpi-k">可用现金</div><div class="v5831-kpi-v">¥${Math.round(st.cash).toLocaleString()}</div></div>
    <div class="v5831-kpi"><div class="v5831-kpi-k">总盈亏</div><div class="v5831-kpi-v ${totalPnl >= 0 ? "up" : "dn"}">${totalPnl >= 0 ? "+" : ""}${Math.round(totalPnl).toLocaleString()} (${totalPct >= 0 ? "+" : ""}${totalPct.toFixed(2)}%)</div></div>
  </div>`;
  if (_paperActiveTabV5831 === "order") {
    const pf = _paperPrefillV5831;
    bodyEl.innerHTML = `${summaryHtml}
      <div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;">
        <label style="font-size:11px;color:var(--txt-2);">股票代码<input id="ptCodeInpV5831" class="f-inp" value="${esc(pf.code)}" placeholder="如 600519"></label>
        <label style="font-size:11px;color:var(--txt-2);">股票简称<input id="ptNameInpV5831" class="f-inp" value="${esc(pf.name)}" placeholder="如 贵州茅台"></label>
        <label style="font-size:11px;color:var(--txt-2);">模拟成交价<input id="ptPxInpV5831" type="number" step="0.01" class="f-inp" value="${pf.px ? Number(pf.px).toFixed(2) : ""}"></label>
        <label style="font-size:11px;color:var(--txt-2);">股数（100整数倍）<input id="ptSharesInpV5831" type="number" step="100" min="100" class="f-inp" value="1000"></label>
      </div>
      <div style="display:flex;gap:5px;flex-wrap:wrap;margin:8px 0;">
        <span style="font-size:11px;color:var(--txt-3);align-self:center;">快捷仓位：</span>
        <button type="button" class="pill-btn" onclick="setPaperQuickAmtV5831(10000)">1万</button>
        <button type="button" class="pill-btn" onclick="setPaperQuickAmtV5831(20000)">2万</button>
        <button type="button" class="pill-btn" onclick="setPaperQuickAmtV5831(50000)">5万</button>
        <button type="button" class="pill-btn" onclick="setPaperQuickAmtV5831(100000)">10万</button>
      </div>
      <label style="display:block;font-size:11px;color:var(--txt-2);margin-bottom:10px;">来源/备注<input id="ptNoteInpV5831" class="f-inp" value="${esc(pf.pool || "")}" placeholder="如：⚡动态雷达 2帧确认"></label>
      <div style="display:flex;gap:8px;">
        <button type="button" class="btn btn-gold" style="flex:1;" onclick="submitPaperOrderV5831('BUY')">📈 模拟买入</button>
        <button type="button" class="btn btn-gray" style="flex:1;" onclick="submitPaperOrderV5831('SELL')">📉 模拟卖出</button>
      </div>`;
  } else if (_paperActiveTabV5831 === "pos") {
    bodyEl.innerHTML = summaryHtml + (posList.length ? posList.map((p) => {
      const q = (V49.liveQt && V49.liveQt[p.code]) || null;
      const lp = Number((q && (q.price || q.px)) || p.avgCost || 0);
      const uPnl = (lp - p.avgCost) * p.shares;
      const uPct = p.avgCost > 0 ? ((lp - p.avgCost) / p.avgCost) * 100 : 0;
      return `<div class="v5831-row">
        <div>
          <b>${esc(p.name)}</b> <span style="font-size:10.5px;color:var(--txt-3);">${esc(p.code)}</span>
          <div style="font-size:10px;color:var(--txt-3);">${p.shares}股 · 成本${p.avgCost.toFixed(2)} · 现价${lp.toFixed(2)} · ${esc(p.source || "")}</div>
        </div>
        <div style="display:flex;align-items:center;gap:6px;">
          <b class="${uPnl >= 0 ? "up" : "dn"}">${uPnl >= 0 ? "+" : ""}${Math.round(uPnl)}元 (${uPct >= 0 ? "+" : ""}${uPct.toFixed(2)}%)</b>
          <button type="button" class="pill-btn" onclick="quickClosePaperPosV5831('${esc(p.code)}')">平仓</button>
        </div>
      </div>`;
    }).join("") : `<div style="padding:18px;text-align:center;color:var(--txt-3);font-size:12px;">当前模拟空仓。在任意股票卡点「🎮模拟」即可一键模拟买入！</div>`);
  } else {
    const winSells = sells.filter((t) => Number(t.pnl || 0) > 0).length;
    const wr = sells.length ? (winSells / sells.length) * 100 : 0;
    bodyEl.innerHTML = `${summaryHtml}
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;margin-bottom:8px;">
        <span style="font-size:11.4px;color:var(--txt-2);">已平仓 <b>${sells.length}</b> 笔 · 胜率 <b>${wr.toFixed(1)}%</b></span>
        <div style="display:flex;gap:5px;">
          <button type="button" class="pill-btn" onclick="exportPaperTradesV5831()">📤导出记录</button>
          <button type="button" class="pill-btn" onclick="resetPaperAccountV5831()">↺重置20万</button>
        </div>
      </div>` + (st.trades.length ? st.trades.slice(0, 80).map((t) => `<div class="v5831-row">
        <div>
          <span style="font-size:10px;font-weight:900;padding:1px 6px;border-radius:99px;background:${t.side === "BUY" ? "rgba(239,68,68,0.18)" : "rgba(16,185,129,0.18)"};color:${t.side === "BUY" ? "var(--up)" : "var(--dn)"};">${t.side === "BUY" ? "买" : "卖"}</span>
          <b>${esc(t.name)}</b> <span style="font-size:10px;color:var(--txt-3);">${esc(t.ts)} · ${esc(t.note || "")}</span>
        </div>
        <div style="font-size:11.2px;">
          ${t.shares}股 @ ${Number(t.px).toFixed(2)}
          ${t.side === "SELL" ? `<b class="${t.pnl >= 0 ? "up" : "dn"}" style="margin-left:6px;">${t.pnl >= 0 ? "+" : ""}${Math.round(t.pnl)}元</b>` : ""}
        </div>
      </div>`).join("") : `<div style="padding:18px;text-align:center;color:var(--txt-3);font-size:12px;">暂无模拟成交流水</div>`);
  }
}

