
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

function _findStockItemAcrossPoolsV58(code6) {
  if (!STATE || !code6) return null;
  const pools = [
    STATE.rows,
    STATE.auction_dual_core && STATE.auction_dual_core.items,
    STATE.kw_resonance_pool,
    STATE.anti_nuke_longleg_pool,
    STATE.xushi_tail_pool,
    STATE.pre_launch_pool,
  ];
  for (const arr of pools) {
    if (!Array.isArray(arr)) continue;
    for (const it of arr) {
      if (it && normalizeCode6(it.code) === code6) return it;
    }
  }
  return null;
}

function buildStockRiskAndThemeBadgesV58(code) {
  const c = normalizeCode6(code);
  const it = _findStockItemAcrossPoolsV58(c) || {};
  const g = (typeof getGeminiIntelForCodeV56 === "function") ? getGeminiIntelForCodeV56(c) : null;
  const pills = [];
  const themes = Array.isArray(it.matched_themes) && it.matched_themes.length
    ? it.matched_themes
    : (g && Array.isArray(g.matched_themes) ? g.matched_themes : []);
  themes.slice(0, 3).forEach(t => {
    const ts = String(t || "").trim();
    if (ts) {
      pills.push(`<span style="padding:1px 6px;border-radius:4px;font-size:9.8px;font-weight:800;background:rgba(56,189,248,0.14);color:#7dd3fc;border:1px solid rgba(56,189,248,0.38);" title="跨行业热点题材">${esc("🔥" + ts)}</span>`);
    }
  });
  const annWarn = String(it.ann_data_warning || (g && g.data_warning) || "").trim();
  if (annWarn === "ANN_BOTH_FAILED") {
    pills.push(`<span style="padding:1px 6px;border-radius:4px;font-size:9.8px;font-weight:800;background:rgba(245,158,11,0.18);color:#fde68a;border:1px solid rgba(245,158,11,0.52);" title="东财与巨潮公告双源异常未核验，请手查公告">⚠️公告未核验</span>`);
  }
  const u30 = String(it.unlock_30d_info || "").trim();
  if (u30) {
    pills.push(`<span style="padding:1px 6px;border-radius:4px;font-size:9.8px;font-weight:800;background:rgba(239,68,68,0.16);color:#fca5a5;border:1px solid rgba(239,68,68,0.50);" title="${esc("未来30日限售解禁：" + u30)}">⚠️30日解禁</span>`);
  }
  const exW = String(it.ex_div_warn || "").trim();
  if (exW) {
    pills.push(`<span style="padding:1px 6px;border-radius:4px;font-size:9.8px;font-weight:800;background:rgba(245,158,11,0.18);color:#fde68a;border:1px solid rgba(245,158,11,0.52);" title="${esc("除权双源对账偏差：" + exW)}">⚠️除权待核</span>`);
  }
  const cbW = String(it.cb_risk_info || "").trim();
  if (cbW) {
    pills.push(`<span style="padding:1px 6px;border-radius:4px;font-size:9.8px;font-weight:800;background:rgba(249,115,22,0.16);color:#fdba74;border:1px solid rgba(249,115,22,0.48);" title="${esc("可转债强赎压制：" + cbW)}">⚠️转债强赎</span>`);
  }
  if (!pills.length) return "";
  return `<div style="display:flex;gap:4px;flex-wrap:wrap;align-items:center;">${pills.join("")}</div>`;
}

function renderDataSourceHealthBarV58() {
  const bar = document.getElementById("v58DataHealthWarnBar");
  const txt = document.getElementById("v58DataHealthWarnTxt");
  if (!bar || !txt) return;
  const h = (STATE && STATE.data_source_health) || null;
  if (!h || typeof h !== "object") {
    bar.style.display = "none";
    return;
  }
  const eb = Array.isArray(h.empty_or_blocked) ? h.empty_or_blocked : [];
  const annFail = Number(h.ann_both_failed || 0);
  const exMis = Number((h.ex_div_reconcile && h.ex_div_reconcile.mismatch_cnt) || h.ex_div_mismatch_cnt || 0);
  if (eb.length === 0 && annFail <= 0 && exMis <= 0) {
    bar.style.display = "none";
    return;
  }
  const segs = [];
  if (eb.length > 0) segs.push(`抓取异常/限流 ${eb.length} 项`);
  if (annFail > 0) segs.push(`公告未核验 ${annFail} 只`);
  if (exMis > 0) segs.push(`除权对账偏差 ${exMis} 只`);
  txt.textContent = "⚠️ 数据源健康提示：" + segs.join(" ｜ ");
  bar.style.display = "flex";
}

function showDataSourceHealthDetailV58() {
  const h = (STATE && STATE.data_source_health) || {};
  const lines = [];
  const eb = Array.isArray(h.empty_or_blocked) ? h.empty_or_blocked : [];
  eb.forEach(x => {
    lines.push(`• 6年库 [${x.module || "未知"}]：${x.note || "EMPTY_OR_BLOCKED"} (${x.primary || ""})`);
  });
  const annFail = Number(h.ann_both_failed || 0);
  if (annFail > 0) {
    lines.push(`• 个股公告双源未核验：${annFail} 只（请手查近期公告，严禁当无雷处理）`);
  }
  const exRec = h.ex_div_reconcile || {};
  const exMis = Number(exRec.mismatch_cnt || h.ex_div_mismatch_cnt || 0);
  if (exMis > 0) {
    const mms = Array.isArray(exRec.mismatches) ? exRec.mismatches.slice(0, 5).map(m => `${m.code}(${m.reason || "偏差"})`).join("、") : "";
    lines.push(`• 除权双源对账偏差：${exMis} 只${mms ? "：" + mms : ""}`);
  }
  const msg = lines.length ? lines.join("\n") : "当前所有数据源健康正常。";
  if (typeof showToast === "function") {
    showToast(msg, 6500);
  } else {
    alert(msg);
  }
}

buildGeminiIntelCardStripV56 = function (code, forceHoldMode = false) {
  const c = normalizeCode6(code);
  const h = (V49.holdingsMap && V49.holdingsMap[c] && !V49.holdingsMap[c].sold) ? V49.holdingsMap[c] : null;
  const isHold = Boolean(forceHoldMode || h);
  const g = getGeminiIntelForCodeV56(c);
  const v58RiskThemeHtml = buildStockRiskAndThemeBadgesV58(c);

  if (!g || !g.verdict) {
    if (!isHold) {
      return v58RiskThemeHtml ? `<div onclick="event.stopPropagation()" style="margin-top:5px;">${v58RiskThemeHtml}</div>` : "";
    }
    return `${v58RiskThemeHtml ? `<div onclick="event.stopPropagation()" style="margin-top:5px;">${v58RiskThemeHtml}</div>` : ""}<div onclick="event.stopPropagation()" style="margin-top:6px;padding:7px 9px;border-radius:8px;background:rgba(99,102,241,0.10);border:1px dashed rgba(129,140,248,0.52);font-size:11px;color:#e2e8f0;line-height:1.5;text-align:left;display:flex;align-items:center;justify-content:space-between;gap:6px;flex-wrap:wrap;">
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
    ${v58RiskThemeHtml ? `<div style="margin-bottom:4px;">${v58RiskThemeHtml}</div>` : ""}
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

function getTodayDynHitCountV5839(code) {
  const c = String(code || "");
  if (!c) return 0;
  const { ymd } = _v5831BjParts();
  const rec = _v5831LoadDynLog().find((r) => r.date === ymd && String(r.code) === c);
  if (!rec) return 0;
  return _v5834NormEvents(rec).length;
}

function hasTodayDynConfirmedV5836(code) {
  return getTodayDynHitCountV5839(code) >= 2;
}

// V58.38/V58.39 严格交易日+交易时段门禁：
// ① 周末(六/日)直接锁定禁止写入
// ② 若腾讯实时行情返回的行情日期(_liveMarketTradeDateV5839)不等于今日ymd（元旦/春节/国庆等法定休市日仍停在上个交易日），自动锁死写盘！
// ③ 仅 09:25~11:30 与 13:00~14:57 允许写入新捕捉事件
function _v5838IsDynEventWindow(hmsStr, ymdStr) {
  const bj = _v5831BjParts();
  const ymd = String(ymdStr || bj.ymd || "");
  const hm = String(hmsStr || bj.hms || "").slice(0, 5);
  const inHm = (hm >= "09:25" && hm <= "11:30") || (hm >= "13:00" && hm <= "14:57");
  if (!inHm) return false;
  if (ymd && /^\d{4}-\d{2}-\d{2}$/.test(ymd)) {
    const dt = new Date(`${ymd}T12:00:00+08:00`);
    const dow = dt.getUTCDay();
    if (dow === 0 || dow === 6) return false;
  }
  const liveTd = (typeof V49 !== "undefined" && V49 && V49._liveMarketTradeDateV5839) ? String(V49._liveMarketTradeDateV5839) : "";
  if (liveTd && /^\d{4}-\d{2}-\d{2}$/.test(liveTd) && ymd && liveTd !== ymd) return false;
  return true;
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

// V58.39 为「此刻最精选 Top 3」与异动卡提供当日第几次命中徽章
function getTodayDynHitBadgeHtmlV5839(code, liveIt = null) {
  const c = String(code || "").trim();
  if (!c) return "";
  const { ymd } = _v5831BjParts();
  const rec = _v5831LoadDynLog().find((r) => r.date === ymd && String(r.code) === c);
  if (rec) {
    const evs = _v5834NormEvents(rec);
    const n = Math.max(evs.length, Number(rec.hits || 0), 1);
    const hmRange = evs.length >= 2 ? `·${evs[0].hm}→${evs[evs.length - 1].hm}` : (rec.firstTime ? `·${rec.firstTime}` : "");
    if (n >= 2) {
      return `<span style="padding:1px 6px;border-radius:99px;font-size:10px;font-weight:900;background:rgba(16,185,129,0.24);border:1px solid rgba(52,211,153,0.8);color:#86efac;white-space:nowrap;">🔥第${n}次命中${hmRange}</span>`;
    }
    return `<span style="padding:1px 6px;border-radius:99px;font-size:10px;font-weight:800;background:rgba(56,189,248,0.18);border:1px solid rgba(56,189,248,0.55);color:#7dd3fc;white-space:nowrap;">👀第1次初捕${hmRange}</span>`;
  }
  const pend = (_v5836LoadPending() || {})[c];
  if (pend && pend.date === ymd) {
    return `<span style="padding:1px 6px;border-radius:99px;font-size:10px;font-weight:800;background:rgba(245,158,11,0.20);border:1px solid rgba(251,191,36,0.62);color:#fde68a;white-space:nowrap;">👀第1次初捕·${pend.firstTime || "观察"}</span>`;
  }
  const memCnt = Math.max(1, Number((liveIt && liveIt.radarConfirmCnt) || 1));
  if (memCnt >= 2) {
    return `<span style="padding:1px 6px;border-radius:99px;font-size:10px;font-weight:900;background:rgba(16,185,129,0.24);border:1px solid rgba(52,211,153,0.8);color:#86efac;white-space:nowrap;">🔥第${memCnt}次命中</span>`;
  }
  return `<span style="padding:1px 6px;border-radius:99px;font-size:10px;font-weight:800;background:rgba(148,163,184,0.18);border:1px solid rgba(148,163,184,0.45);color:#cbd5e1;white-space:nowrap;">👀第1次初捕</span>`;
}
window.getTodayDynHitBadgeHtmlV5839 = getTodayDynHitBadgeHtmlV5839;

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
    statusBadge = `<span style="padding:1px 6px;border-radius:99px;font-size:9.8px;font-weight:900;background:rgba(239,68,68,0.18);color:var(--up);border:1px solid rgba(248,113,113,0.5);">🚫空间不足/悬空·勿追</span>`;
  } else if (_ePlan5837 === "BURST_IGNITE") {
    statusBadge = `<span style="padding:1px 6px;border-radius:99px;font-size:9.8px;font-weight:900;background:rgba(249,115,22,0.28);color:#fef08a;border:1px solid rgba(251,146,60,0.85);">🔥爆量建底·可入场!</span>`;
  } else if (_ePlan5837 === "DIP_READY") {
    statusBadge = `<span style="padding:1px 6px;border-radius:99px;font-size:9.8px;font-weight:900;background:rgba(16,185,129,0.28);color:var(--dn);border:1px solid rgba(52,211,153,0.85);">🧲回踩均线·低吸买点!</span>`;
  } else if (_ePlan5837 === "CONT_PUSH") {
    statusBadge = `<span style="padding:1px 6px;border-radius:99px;font-size:9.8px;font-weight:900;background:rgba(16,185,129,0.28);color:var(--dn);border:1px solid rgba(52,211,153,0.9);">🚀高位持续强推·共振可买</span>`;
  } else if (isBrokenNow) {
    statusBadge = `<span style="padding:1px 6px;border-radius:99px;font-size:9.8px;font-weight:900;background:rgba(16,185,129,0.26);color:var(--dn);border:1px solid rgba(52,211,153,0.8);">🚀真破墙·加速确认</span>`;
  } else if (_ePlan5837 === "WAIT_DIP") {
    statusBadge = `<span style="padding:1px 6px;border-radius:99px;font-size:9.8px;font-weight:800;background:rgba(245,158,11,0.18);color:var(--gold);border:1px solid rgba(245,158,11,0.55);">🧲勿追脉冲·等回踩${_dipPx5837 > 0 ? _dipPx5837.toFixed(2) : "均线"}</span>`;
  } else if (hasMissingNow) {
    statusBadge = `<span style="padding:1px 6px;border-radius:99px;font-size:9.8px;font-weight:800;background:rgba(245,158,11,0.16);color:var(--gold);border:1px solid rgba(245,158,11,0.45);">⚠️暂缓入场(见下方验真)</span>`;
  } else if (rec.confirmedEntry) {
    statusBadge = `<span style="padding:1px 6px;border-radius:99px;font-size:9.8px;font-weight:900;background:rgba(16,185,129,0.22);color:var(--dn);border:1px solid rgba(52,211,153,0.55);">${_ePlan5837 === "LOW_IGNITE" ? "🎯起爆脚下·建底仓" : (rec.entryKind === "DIP_HOLD" ? "✅回踩承接·可入场" : (rec.entryKind === "WALL_BREAK" ? "🚀破墙确认·可入场" : (evs.length >= 3 ? `⭐${evs.length}次主升确认` : "✅连推确认·可入场")))}</span>`;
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
  const inEventWin = _v5838IsDynEventWindow(hms, ymd);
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
    const posFund = Boolean(it.radarHasPosFund || it.radarBurstNewPad || Number(it.mainNetWan || 0) > 0);
    // V58.38/V58.39 盘中交易时段与法定节假日写锁：休市/午休/盘后绝不新建或追加事件！
    if (!inEventWin) {
      if (idx >= 0 && afterClose) {
        const liveTd = (typeof V49 !== "undefined" && V49 && V49._liveMarketTradeDateV5839) ? String(V49._liveMarketTradeDateV5839) : "";
        if (!liveTd || liveTd === ymd) {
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
      }
      return;
    }
    // V58.36/V58.39 二阶转正降噪：拒录 <3.5元、已封板、PE深/中亏排雷、公告黑天鹅、非爆量薄底垫
    if (idx === -1) {
      const pend = pending[code];
      const sup08 = Number(it.radarSup08 ?? 12);
      const ov05 = Number(it.radarOv05 ?? 10);
      const chipRatio = Number(it.radarChipRatio ?? (sup08 / Math.max(ov05, 1)));
      const burstPad = Boolean(it.radarBurstNewPad);
      const badFundamental = Boolean(it.radarPeBlocked || it.radarRedSwan);
      if (!pend) {
        if (badFundamental || isSealedNow || px < 3.5 || tier === "FAKE" || it.radarHardReject || it.radarDormant || isWallNow || (sup08 < 10 && !burstPad)) return;
        const pool = burstPad ? "🔥爆量建新底" : (it.radarIsSTier ? "🔥09:25早盘抢板" : (it.radarTrack === "DT_REV" ? "🪝撬板观察" : (chg < 0 ? "🌊水下拉升" : "⚡急涨异动")));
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
          peTtm: it.radarPeTtm ?? null,
          burstNewPad: burstPad,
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
      if (badFundamental || tier === "FAKE" || it.radarFundDiverge || (it.radarThinPad && !burstPad) || it.radarHeavyOv || px < 3.5) {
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
      const fallbackPlan = (burstPad || pend.burstNewPad) ? "BURST_IGNITE" : (chg >= 5.0 ? "CONT_PUSH" : "LOW_IGNITE");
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
        sup08: Number(pend.sup08 ?? sup08 ?? 12),
        ov05: Number(pend.ov05 ?? ov05 ?? 10),
        chipRatio: Number(pend.chipRatio ?? chipRatio ?? 1.2),
        peTtm: (it.radarPeTtm ?? pend.peTtm ?? null),
        burstNewPad: Boolean(burstPad || pend.burstNewPad),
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
        entryPlan: String((it.radarEntryPlan && it.radarEntryPlan !== "WATCH") ? it.radarEntryPlan : fallbackPlan),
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
  if (qMap && _v5838IsDynEventWindow(hms, ymd)) {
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
      if (qt.tradeDate && /^\d{4}-\d{2}-\d{2}$/.test(String(qt.tradeDate)) && String(qt.tradeDate) !== ymd) return;
      if (typeof evalPeRiskV5839 === "function" && evalPeRiskV5839(qt.peTtm ?? pend.peTtm, ymd).blocked) {
        delete pending[code];
        pendChanged = true;
        return;
      }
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
      if (sup08 < 10 && !pend.burstNewPad) return;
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
        peTtm: (qt.peTtm ?? pend.peTtm ?? null),
        burstNewPad: Boolean(pend.burstNewPad),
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
        entryPlan: pend.burstNewPad ? "BURST_IGNITE" : (chg >= 5.0 ? "CONT_PUSH" : "LOW_IGNITE"),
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

function renderStickyDynLogStripV5831(liveList, greenActionList = []) {
  const { ymd } = _v5831BjParts();
  const liveSet = new Set((liveList || []).filter((x) => x && x.code).map((x) => String(x.code)));
  const greenSet = new Set((greenActionList || []).filter((x) => x && x.code).map((x) => String(x.code)));
  const todayRows = _v5831LoadDynLog().filter((r) => r.date === ymd && _v5834NormEvents(r).length >= 2);
  const pendCnt = Object.keys(_v5836LoadPending()).length;
  if (!todayRows.length) {
    return `<div class="v5831-sticky-strip">
      <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:6px;">
        <span style="font-size:11.6px;font-weight:800;color:var(--txt-2);">📌 今日多次确认轨迹：<b>0</b> 只${pendCnt > 0 ? ` · 🤫后台初捕观察 <b>${pendCnt}</b> 只（二次实质确认自动上墙，3次+标星）` : "（交易时段自动追踪 ①首捕→②确认→③主升）"}</span>
        <button type="button" class="pill-btn gold-act" onclick="openDynPickLogModalV5831()">📒 历史轨迹 &amp; 因子验真台 ›</button>
      </div>
    </div>`;
  }
  // V58.39 双层共振排序：🟢同时在绿灯可买区 > ⭐3次+主升未遇墙 > ②次确认未遇墙 > 🧱遇墙暂停
  const sortedRows = [...todayRows].sort((a, b) => {
    const ag = greenSet.has(String(a.code)) && !a.wallPaused ? 0 : 1;
    const bg = greenSet.has(String(b.code)) && !b.wallPaused ? 0 : 1;
    if (ag !== bg) return ag - bg;
    const aw = a.wallPaused ? 1 : 0;
    const bw = b.wallPaused ? 1 : 0;
    if (aw !== bw) return aw - bw;
    const ae = _v5834NormEvents(a).length;
    const be = _v5834NormEvents(b).length;
    if (be !== ae) return be - ae;
    return Number(b.lastEventEpoch || 0) - Number(a.lastEventEpoch || 0);
  });
  const resCnt = sortedRows.filter((r) => greenSet.has(String(r.code)) && !r.wallPaused).length;
  const star3Cnt = sortedRows.filter((r) => _v5834NormEvents(r).length >= 3 && !r.wallPaused).length;
  const cards = sortedRows.slice(0, 16).map((r) => {
    const inLive = liveSet.has(String(r.code));
    const inGreen = greenSet.has(String(r.code)) && !r.wallPaused;
    const evs = _v5834NormEvents(r);
    const isStar3 = evs.length >= 3 && !r.wallPaused;
    const ret = r.firstPx > 0 ? ((Number(r.lastPx || r.firstPx) - r.firstPx) / r.firstPx) * 100 : 0;
    const peakRet = r.firstPx > 0 ? ((Number(r.peakPx || r.firstPx) - r.firstPx) / r.firstPx) * 100 : 0;
    const rCls = ret >= 0 ? "up" : "dn";
    const statusTxt = inGreen
      ? `🟢双层共振·可买`
      : (r.wallPaused
        ? "🧱遇墙暂停"
        : (isStar3
          ? `⭐${evs.length}次主升确认`
          : (r.confirmedEntry
            ? (r.entryKind === "DIP_HOLD" ? "✅回踩入场" : (r.entryKind === "WALL_BREAK" ? "🚀破墙入场" : "✅连推入场"))
            : (inLive ? "🔥在榜" : "📌留痕"))));
    const badgeBg = inGreen ? "rgba(16,185,129,0.32)" : (r.wallPaused ? "rgba(245,158,11,0.22)" : (isStar3 ? "rgba(250,204,21,0.24)" : (r.confirmedEntry ? "rgba(16,185,129,0.22)" : (inLive ? "rgba(245,158,11,0.20)" : "rgba(148,163,184,0.18)"))));
    const badgeClr = inGreen ? "#86efac" : (r.wallPaused ? "var(--warn)" : (isStar3 ? "#fde047" : (r.confirmedEntry ? "var(--dn)" : (inLive ? "var(--gold)" : "var(--txt-3)"))));
    const microTag = (r.peTtm != null && Number(r.peTtm) < -50) ? ` · ⚠️微亏` : "";
    const burstTag = r.burstNewPad ? ` · 🔥爆量建底` : "";
    return `<div class="v5831-sticky-card ${inGreen ? "resonance" : (inLive || (r.confirmedEntry && !r.wallPaused) ? "live" : "")}" onclick="openStockFromRadarV570('${esc(r.code)}')">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:4px;">
        <b style="color:var(--txt-1);font-size:12.6px;">${esc(r.name)}</b>
        <span style="font-size:9.8px;font-weight:900;padding:1.5px 6px;border-radius:99px;background:${badgeBg};color:${badgeClr};white-space:nowrap;">${statusTxt}</span>
      </div>
      <div style="display:flex;flex-wrap:wrap;gap:2.5px;font-size:10px;margin-top:2px;">${_v5834RenderEventChainHtml(r, true)}</div>
      <div style="display:flex;justify-content:space-between;font-size:10.8px;font-weight:800;margin-top:2px;">
        <span>现${Number(r.lastPx).toFixed(2)} · 最高+${peakRet.toFixed(1)}%</span>
        <span class="${rCls}">${ret >= 0 ? "+" : ""}${ret.toFixed(2)}%</span>
      </div>
      <div style="display:flex;justify-content:space-between;align-items:center;margin-top:2px;">
        <span style="font-size:9.8px;color:var(--txt-3);">底垫${Number(r.sup08 || 0).toFixed(0)}% · 确认${evs.length}次${burstTag}${microTag}</span>
        <button type="button" class="v5827-mini-btn sim-btn" onclick="openPaperTradeModalV5831(event,'${esc(r.code)}','${esc(r.name)}',${Number(r.lastPx || r.firstPx)},'📌多次确认')">🎮模拟</button>
      </div>
    </div>`;
  }).join("");
  const resHint = resCnt > 0 ? ` · 🟢双层共振${resCnt}只` : "";
  const starHint = star3Cnt > 0 ? ` · ⭐3次+主升${star3Cnt}只` : "";
  const pendTag = pendCnt > 0 ? ` · 观察${pendCnt}只` : "";
  return `<div class="v5831-sticky-strip">
    <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:6px;">
      <span style="font-size:12.4px;font-weight:900;color:var(--txt-1);">📌 今日多次确认轨迹 (${todayRows.length}只${resHint}${starHint}${pendTag})</span>
      <button type="button" class="pill-btn gold-act" onclick="openDynPickLogModalV5831()">📒 全部轨迹 &amp; 因子验真台 ›</button>
    </div>
    <div class="v5831-sticky-grid">${cards}</div>
  </div>`;
}

let _dynLogPoolFilterV5839 = "ALL";
function setDynLogPoolFilterV5839(poolKey) {
  _dynLogPoolFilterV5839 = String(poolKey || "ALL");
  renderDynPickLogModalV5831();
}

// V58.39 统一全池捕捉台账：任意静态池/蓄势401选出的高亮票均自动写入捕捉记录并享受收盘+T+1自动回填
function recordPoolCaptureBatchV5839(poolName, items, seedTag = "static_pool") {
  if (!poolName || !Array.isArray(items) || !items.length) return 0;
  const { ymd, hms } = _v5831BjParts();
  const hmNow = hms.slice(0, 5);
  const nowMs = Date.now();
  const log = _v5831LoadDynLog();
  let added = 0;
  items.forEach((it) => {
    if (!it || !it.code) return;
    const code = String(it.code).trim();
    const px = Number(it.C ?? it.price ?? it.px ?? it.close ?? 0);
    if (!(px > 0)) return;
    const exists = log.some((r) => r.date === ymd && String(r.code) === code && String(r.pool) === String(poolName));
    if (exists) return;
    const chg = Number(it.chg ?? it.pct ?? 0);
    log.unshift({
      date: ymd,
      firstTime: hmNow,
      lastTime: hmNow,
      code,
      name: String(it.name || code),
      ind: String(it.ind || "主板"),
      pool: String(poolName),
      seedTag: String(seedTag || "static_pool"),
      tier: it.prioTier ? `P${it.prioTier}` : "STATIC",
      score: Number(it.fusedScore ?? it.score ?? 0),
      firstPx: px,
      peakPx: px,
      lowPx: px,
      lastPx: px,
      closePx: hmNow >= "15:00" ? px : 0,
      firstChg: chg,
      lastChg: chg,
      sup08: Number(it.sup08 ?? 0),
      ov05: Number(it.ov05 ?? 0),
      chipRatio: Number(it.chipRatio ?? 1.2),
      wallTag: String(it.wbTag || it.wallTag || "POOL"),
      mainFlowPct: Number(it.mainFlowPct ?? 0),
      g60: Number(it.g60 ?? 0),
      events: [
        { seq: 1, hm: hmNow, px, chg, relPct: 0, kind: "FIRST", lbl: it.prioBadge ? it.prioBadge : "📌入池" },
        { seq: 2, hm: hmNow, px, chg, relPct: 0, kind: "PUSH", lbl: it.sellTarget ? `🎯次日${it.sellTarget}` : "✅入选确认" }
      ],
      confirmedEntry: true,
      entryPx: px,
      entryChg: chg,
      entryVwapBias: 0,
      maxDrawdownPct: 0,
      entryTime: hmNow,
      entryKind: "POOL_PICK",
      entryPlan: chg <= 4.5 ? "LOW_IGNITE" : "WAIT_DIP",
      sealedDone: false,
      wallPaused: false,
      wallReason: "",
      lastEventEpoch: nowMs,
      lastSeenEpoch: nowMs,
      hits: 2
    });
    added++;
  });
  if (added > 0) _v5831SaveDynLog(log);
  return added;
}

let _lastStaticPoolCaptureYmdV5839 = "";
function syncAllStaticPoolsToCaptureLogV5839(force = false) {
  try {
    const { ymd } = _v5831BjParts();
    if (!force && _lastStaticPoolCaptureYmdV5839 === ymd) return;
    if (typeof filterCodesByActiveCabinV49 !== "function") return;
    const poolSpecs = [
      { m: "KW_RESONANCE", s: "NONE", lbl: "🔑关键词共振", map: V49.kwResonanceMap },
      { m: "THREE_LINE", s: "P2_GAP_K3", lbl: "🟢P2跳空双盾", map: null },
      { m: "THREE_LINE", s: "P4_QUAD_K3", lbl: "🌱P3微盘双盾", map: null },
      { m: "AUCTION_DUAL", s: "NONE", lbl: "⚡竞价双核", map: V49.auctionDualMap },
      { m: "ANTI_NUKE_LONGLEG", s: "AN_ANTI_NUKE", lbl: "💥急跌反核", map: V49.antiNukeLongLegMap },
      { m: "ANTI_NUKE_LONGLEG", s: "LL_LONG_LEG", lbl: "🦵低吸大长腿", map: V49.antiNukeLongLegMap },
      { m: "HUNTER", s: "NONE", lbl: "👑严苛追击", map: null }
    ];
    let anyLogged = 0;
    poolSpecs.forEach((sp) => {
      const codes = filterCodesByActiveCabinV49(sp.m, sp.s, "ALL", false) || [];
      const hiItems = [];
      codes.forEach((c) => {
        const rec = sp.map && sp.map[c];
        if (rec && rec.is_gray) return;
        const row = (typeof findRowByCodeV49 === "function") ? findRowByCodeV49(c) : null;
        if (row && row.v525_is_gray && sp.m === "THREE_LINE") return;
        const qt = (V49.liveQt && V49.liveQt[c]) || {};
        const px = Number(qt.price || qt.px || (rec && rec.price) || (row && (row.price || row.close)) || 0);
        if (!(px > 0)) return;
        const anc = (typeof ANCHOR_MAP === "object" && ANCHOR_MAP && ANCHOR_MAP[c]) || {};
        hiItems.push({
          code: c,
          name: String((rec && rec.name) || (row && row.name) || qt.name || c),
          ind: String((rec && rec.ind) || (row && row.ind) || anc.ind || "主板"),
          price: px,
          chg: Number(qt.chg ?? (row && row.chg) ?? 0),
          ov05: Number(anc.ov05 ?? (rec && rec.ov05) ?? 0),
          sup08: Number(anc.sup08 ?? 0),
          score: Number((rec && rec.score) || (row && row.score) || 0)
        });
      });
      if (hiItems.length) anyLogged += recordPoolCaptureBatchV5839(sp.lbl, hiItems, "static_pool");
    });
    if (anyLogged > 0 || (STATE && STATE.trade_date)) _lastStaticPoolCaptureYmdV5839 = ymd;
  } catch (_) {}
}
window.recordPoolCaptureBatchV5839 = recordPoolCaptureBatchV5839;
window.syncAllStaticPoolsToCaptureLogV5839 = syncAllStaticPoolsToCaptureLogV5839;
window.setDynLogPoolFilterV5839 = setDynLogPoolFilterV5839;

function openDynPickLogModalV5831() {
  syncAllStaticPoolsToCaptureLogV5839(true);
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
  // V58.36/V58.39/V58.40 展示已二次及以上确认 + 全池入池确认票，支持按池子一键筛选 + 五维力学分通道统计
  const allCleanLog = rawLog.filter((r) => _v5834NormEvents(r).length >= 2);
  const poolCounts = {};
  allCleanLog.forEach((r) => {
    const pk = String(r.pool || "动态雷达");
    poolCounts[pk] = (poolCounts[pk] || 0) + 1;
  });
  if (_dynLogPoolFilterV5839 !== "ALL" && !poolCounts[_dynLogPoolFilterV5839]) _dynLogPoolFilterV5839 = "ALL";
  const log = _dynLogPoolFilterV5839 === "ALL" ? allCleanLog : allCleanLog.filter((r) => String(r.pool || "动态雷达") === _dynLogPoolFilterV5839);
  const poolFilterBarHtml = `<div style="grid-column:1/-1;display:flex;flex-wrap:wrap;gap:5px;margin-bottom:4px;">
    <button type="button" class="f-pill ${_dynLogPoolFilterV5839 === "ALL" ? "active" : ""}" onclick="setDynLogPoolFilterV5839('ALL')">🌐全部池(${allCleanLog.length})</button>
    ${Object.keys(poolCounts).map((pk) => `<button type="button" class="f-pill ${_dynLogPoolFilterV5839 === pk ? "active" : ""}" onclick="setDynLogPoolFilterV5839('${esc(pk)}')">${esc(pk)}(${poolCounts[pk]})</button>`).join("")}
  </div>`;
  const pendCnt = Object.keys(_v5836LoadPending()).length;
  const todayCnt = log.filter((r) => r.date === ymd).length;
  const allStat = _v5834CalcGroupStat(log, false);
  const entryStat = _v5834CalcGroupStat(log, true);
  const burstRows5839 = log.filter((r) => r.burstNewPad || r.entryPlan === "BURST_IGNITE");
  const lowRows5837 = log.filter((r) => r.entryPlan === "LOW_IGNITE" || (!r.burstNewPad && Number(r.entryChg ?? r.firstChg ?? 0) < 5.0));
  const dipRows5837 = log.filter((r) => r.entryKind === "DIP_HOLD" || r.entryPlan === "DIP_READY");
  const contRows5839 = log.filter((r) => r.entryPlan === "CONT_PUSH" || Number(r.entryChg ?? r.firstChg ?? 0) >= 5.0);
  const star3Rows5839 = log.filter((r) => _v5834NormEvents(r).length >= 3);
  const t1Rows5838 = log.filter((r) => Number(r.t1ClosePx || 0) > 0 && Number(r.entryPx || r.firstPx || 0) > 0);
  const t1Rets = t1Rows5838.map((r) => {
    const b = Number(r.entryPx || r.firstPx || 1);
    return ((Number(r.t1ClosePx) - b) / b) * 100;
  });
  const t1Wr = t1Rets.length ? (t1Rets.filter((x) => x > 0).length / t1Rets.length) * 100 : 0;
  const t1Avg = t1Rets.length ? (t1Rets.reduce((a, b) => a + b, 0) / t1Rets.length) : 0;
  const burstStat = _v5834CalcGroupStat(burstRows5839, true);
  const lowStat = _v5834CalcGroupStat(lowRows5837, true);
  const dStat = _v5834CalcGroupStat(dipRows5837, true);
  const contStat = _v5834CalcGroupStat(contRows5839, true);
  const s3Stat = _v5834CalcGroupStat(star3Rows5839, true);
  statsEl.innerHTML = poolFilterBarHtml + `
    <div class="v5831-kpi"><div class="v5831-kpi-k">多次确认捕捉(${_dynLogPoolFilterV5839 === "ALL" ? "全池≥2次" : esc(_dynLogPoolFilterV5839)})</div><div class="v5831-kpi-v">${log.length} <span style="font-size:11px;color:var(--txt-3);">(今日${todayCnt}${pendCnt ? `·观察${pendCnt}` : ""}${legacy1Cnt ? `·旧1次${legacy1Cnt}` : ""})</span></div></div>
    <div class="v5831-kpi"><div class="v5831-kpi-k">①首捕 / ②入场起算均盈</div><div class="v5831-kpi-v ${entryStat.avg >= 0 ? "up" : "dn"}" style="font-size:13px;">${allStat.avg >= 0 ? "+" : ""}${allStat.avg.toFixed(2)}% / ${entryStat.avg >= 0 ? "+" : ""}${entryStat.avg.toFixed(2)}%</div></div>
    <div class="v5831-kpi"><div class="v5831-kpi-k">📅T+1隔日真实胜率/均盈 (${t1Rows5838.length})</div><div class="v5831-kpi-v ${t1Avg >= 0 ? "up" : "dn"}" style="font-size:13px;">${t1Rows5838.length ? `${t1Wr.toFixed(0)}% · ${t1Avg >= 0 ? "+" : ""}${t1Avg.toFixed(2)}%` : "次日自动回填"}</div></div>
    <div class="v5831-kpi"><div class="v5831-kpi-k">🔥爆量建底(${burstStat.n}) · 🎯低位(${lowStat.n}) · 🧲回踩(${dStat.n}) · 🚀高位持续(${contStat.n})</div><div class="v5831-kpi-v" style="font-size:12px;">${burstStat.avg >= 0 ? "+" : ""}${burstStat.avg.toFixed(1)}% / ${lowStat.avg >= 0 ? "+" : ""}${lowStat.avg.toFixed(1)}% / ${dStat.avg >= 0 ? "+" : ""}${dStat.avg.toFixed(1)}% / ${contStat.avg >= 0 ? "+" : ""}${contStat.avg.toFixed(1)}%</div></div>
    <div class="v5831-kpi"><div class="v5831-kpi-k">⭐3次+主升确认 (${s3Stat.n})</div><div class="v5831-kpi-v ${s3Stat.avg >= 0 ? "up" : "dn"}" style="font-size:13px;">${s3Stat.n ? `${s3Stat.wr.toFixed(0)}% · ${s3Stat.avg >= 0 ? "+" : ""}${s3Stat.avg.toFixed(2)}%` : "待实盘积累"}</div></div>
  `;
  if (!log.length) {
    bodyEl.innerHTML = `<div style="padding:20px;text-align:center;color:var(--txt-3);font-size:12px;">暂无已二次及以上确认的捕捉轨迹${pendCnt ? `（当前后台静默初捕观察中：<b>${pendCnt}</b> 只）` : ""}。<br>V58.40 配备法定节假日/静盘写锁与五维力学独立通道记账（🔥爆量建底 / 🎯低位起爆 / 🧲回踩企稳 / 🚀高位持续推），开盘后自动沉淀真金白银实证数据！</div>`;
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
        : `<span style="font-size:9.8px;font-weight:900;padding:1px 6px;border-radius:99px;background:rgba(16,185,129,0.20);color:var(--dn);">${r.burstNewPad ? "🔥爆量建底入场" : (r.entryKind === "DIP_HOLD" ? "✅回踩承接入场" : (r.entryKind === "WALL_BREAK" ? "🚀破墙确认入场" : (evs.length >= 3 ? `⭐${evs.length}次主升确认` : "✅连推确认入场")))}</span>`);
    const baseEntry = Number(r.entryPx || r.firstPx || 0);
    const t1Html = (Number(r.t1ClosePx || 0) > 0 && baseEntry > 0)
      ? (() => {
          const t1c = ((Number(r.t1ClosePx) - baseEntry) / baseEntry) * 100;
          const t1h = Number(r.t1HighPx || 0) > 0 ? ((Number(r.t1HighPx) - baseEntry) / baseEntry) * 100 : t1c;
          return `<span style="font-size:9.8px;font-weight:800;padding:1px 6px;border-radius:99px;background:rgba(56,189,248,0.16);color:${t1c >= 0 ? "var(--up)" : "var(--dn)"};">T+1收${t1c >= 0 ? "+" : ""}${t1c.toFixed(1)}% / 高${t1h >= 0 ? "+" : ""}${t1h.toFixed(1)}%</span>`;
        })()
      : "";
    const seedLbl = r.seedTag === "xs401_elite" ? "🎯尾盘狙击精品" : (r.seedTag === "xs401_top5" ? "📋尾盘狙击前5" : (r.seedTag === "static_pool" ? "📌静态策略池" : (r.seedTag === "em_fund" ? "💧资金在价先" : (r.seedTag === "em_vr" ? "📊量比先动" : "⚡急涨榜"))));
    const peMeta = r.peTtm != null ? ` · PE <b>${Number(r.peTtm).toFixed(0)}</b>` : "";
    const extraMeta = ` · 来源 <b>${seedLbl}</b>${peMeta}${r.entryVwapBias != null ? ` · 偏均 <b>${Number(r.entryVwapBias) >= 0 ? "+" : ""}${Number(r.entryVwapBias).toFixed(1)}%</b>` : ""}${r.maxDrawdownPct != null && Number(r.maxDrawdownPct) < 0 ? ` · 最大回撤 <b>${Number(r.maxDrawdownPct).toFixed(1)}%</b>` : ""}`;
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


/* ==================== V58.39 📊 蓄势401 实时选股引擎 × 筹码/压力位/吃墙融合打分 × 三图联动工作台 ==================== */
const KEY_XUSHI401_CACHE_V5839 = "DWL_V5839_XUSHI401_RESULTS";
const X401_STATE = {
  items: [],
  scanning: false,
  progDone: 0,
  progTotal: 0,
  progMsg: "",
  sortBy: "FUSION",      // FUSION | XS401 | CHIP | CHG
  filterMode: "ALL",     // ALL | PASS7 | CLEAN_WALL | TOP20
  selectedCode: "",
  leftTab: "kline",      // kline | fs
  lastScanAt: "",
  mainChartInst: null,
  cyqChartInst: null
};

function _x401LoadCacheV5839() {
  if (typeof isXushi401TailWindowOpenV5839 === "function" && !isXushi401TailWindowOpenV5839()) {
    X401_STATE.items = [];
    X401_STATE.lastScanAt = "";
    X401_STATE.selectedCode = "";
    try { localStorage.removeItem(KEY_XUSHI401_CACHE_V5839); } catch (_) {}
    return [];
  }
  if (X401_STATE.items.length) return X401_STATE.items;
  try {
    const raw = JSON.parse(localStorage.getItem(KEY_XUSHI401_CACHE_V5839) || "null");
    if (raw && Array.isArray(raw.items) && raw.items.length) {
      X401_STATE.items = raw.items;
      X401_STATE.lastScanAt = String(raw.scannedAt || "");
      if (!X401_STATE.selectedCode && raw.items[0]) X401_STATE.selectedCode = raw.items[0].code;
    }
  } catch (_) {}
  return X401_STATE.items;
}

function _x401SaveCacheV5839() {
  try {
    const slim = (X401_STATE.items || []).slice(0, 80).map((it) => {
      const cp = Object.assign({}, it);
      delete cp.series;
      return cp;
    });
    localStorage.setItem(KEY_XUSHI401_CACHE_V5839, JSON.stringify({
      scannedAt: X401_STATE.lastScanAt || "",
      items: slim
    }));
  } catch (_) {}
}

function _x401EmaArrV5839(arr, period) {
  const n = arr.length;
  const out = new Array(n).fill(0);
  if (!n) return out;
  const k = 2.0 / (period + 1);
  out[0] = Number(arr[0] || 0);
  for (let i = 1; i < n; i++) {
    const v = Number(arr[i] || 0);
    out[i] = v * k + out[i - 1] * (1.0 - k);
  }
  return out;
}

/**
 * 1:1 精确复刻通达信「蓄势」主/副图/选股公式 + .401 排序值
 * T1 = (EMA(C,5)+EMA(C,8)+EMA(C,13)+EMA(C,21)+EMA(C,34)+EMA(C,55))/6
 * AA = EMA(T1,3), BB = EMA(T1,5), CC = (C-BB)/BB*100
 * T2 = EMA(CC,3), T3 = EMA(T2,3), ZZ = (REF(C,1)-REF(C,2))/REF(C,2)*100
 */
function computeXushi401SeriesV5839(bars) {
  if (!Array.isArray(bars) || bars.length < 60) return null;
  const n = bars.length;
  const dates = new Array(n);
  const O = new Array(n), C = new Array(n), H = new Array(n), L = new Array(n), V = new Array(n), HSL = new Array(n);
  for (let i = 0; i < n; i++) {
    const b = bars[i];
    dates[i] = String(b[0] || "");
    O[i] = Number(b[1] || 0);
    C[i] = Number(b[2] || 0);
    H[i] = Number(b[3] || C[i]);
    L[i] = Number(b[4] || C[i]);
    V[i] = Number(b[5] || 0);
    HSL[i] = Number(b[7] || 0);
  }
  const e5 = _x401EmaArrV5839(C, 5);
  const e8 = _x401EmaArrV5839(C, 8);
  const e13 = _x401EmaArrV5839(C, 13);
  const e21 = _x401EmaArrV5839(C, 21);
  const e34 = _x401EmaArrV5839(C, 34);
  const e55 = _x401EmaArrV5839(C, 55);

  const T1 = new Array(n);
  for (let i = 0; i < n; i++) {
    T1[i] = (e5[i] + e8[i] + e13[i] + e21[i] + e34[i] + e55[i]) / 6.0;
  }
  const AA = _x401EmaArrV5839(T1, 3);
  const BB = _x401EmaArrV5839(T1, 5);
  const CC = new Array(n);
  for (let i = 0; i < n; i++) {
    CC[i] = BB[i] > 0 ? ((C[i] - BB[i]) / BB[i]) * 100.0 : 0;
  }
  const T2 = _x401EmaArrV5839(CC, 3);
  const T3 = _x401EmaArrV5839(T2, 3);

  const i = n - 1;
  const prevC = i >= 1 ? C[i - 1] : C[i];
  const prev2C = i >= 2 ? C[i - 2] : prevC;
  const zz = prev2C > 0 ? ((prevC - prev2C) / prev2C) * 100.0 : 0;
  const pct = prevC > 0 ? ((C[i] - prevC) / prevC) * 100.0 : 0;

  let vSum5 = 0;
  for (let k = Math.max(0, i - 5); k < i; k++) vSum5 += V[k];
  const vMa5 = i > 0 ? (vSum5 / Math.min(5, i)) : V[i];
  const vr5 = vMa5 > 0 ? (V[i] / vMa5) : 1.0;

  let lo60 = Infinity;
  for (let k = Math.max(0, i - 59); k <= i; k++) {
    if (L[k] > 0 && L[k] < lo60) lo60 = L[k];
  }
  const g60 = (lo60 > 0 && isFinite(lo60)) ? ((C[i] - lo60) / lo60) * 100.0 : 0;

  const t1Now = T1[i], aaNow = AA[i], bbNow = BB[i], ccNow = CC[i], t2Now = T2[i], t3Now = T3[i];
  const aaPrev = i >= 1 ? AA[i - 1] : aaNow;
  const bbPrev = i >= 1 ? BB[i - 1] : bbNow;
  const t2Prev = i >= 1 ? T2[i - 1] : t2Now;
  const t3Prev = i >= 1 ? T3[i - 1] : t3Now;

  const amp = Math.max(H[i] - L[i], 1e-6);
  const upperSh = ((H[i] - Math.max(O[i], C[i])) / amp) * 100.0;

  // 7项通达信蓄势核心自检条件
  const c1 = zz < 9.5;
  const c2 = C[i] >= O[i] && C[i] >= prevC;
  const c3 = C[i] > t1Now;
  const c4 = aaNow >= aaPrev && bbNow >= bbPrev;
  const c5 = t2Now >= t3Now && t2Now >= t2Prev;
  const c6 = ccNow >= 0.0 && ccNow <= 8.5;
  const c7 = vr5 >= 0.65 && vr5 <= 3.2 && upperSh <= 42.0;

  const cond7 = [
    { k: "c1", name: "① 昨非涨停", ok: c1, val: `昨${zz >= 0 ? "+" : ""}${zz.toFixed(1)}%`, rule: "ZZ < 9.5%" },
    { k: "c2", name: "② 今日收阳", ok: c2, val: `${pct >= 0 ? "+" : ""}${pct.toFixed(2)}%`, rule: "C≥O 且 C≥昨收" },
    { k: "c3", name: "③ 站稳T1线", ok: c3, val: `${C[i].toFixed(2)}>${t1Now.toFixed(2)}`, rule: "现价 > 6EMA均值" },
    { k: "c4", name: "④ AA/BB上行", ok: c4, val: `AA${aaNow >= aaPrev ? "↗" : "↘"} BB${bbNow >= bbPrev ? "↗" : "↘"}`, rule: "趋势通道拐头向上" },
    { k: "c5", name: "⑤ T2强于T3", ok: c5, val: `${t2Now.toFixed(2)}/${t3Now.toFixed(2)}`, rule: "T2≥T3 且 T2走升" },
    { k: "c6", name: "⑥ CC安全偏离", ok: c6, val: `CC=${ccNow.toFixed(2)}%`, rule: "0% ≤ CC ≤ 8.5%" },
    { k: "c7", name: "⑦ 量价健康", ok: c7, val: `量${vr5.toFixed(2)}x·上影${upperSh.toFixed(0)}%`, rule: "0.65~3.2x · 非避雷针" }
  ];
  const passCnt = cond7.filter((x) => x.ok).length;

  // 通达信 .401 蓄势强度原值
  const chSpread = bbNow > 0 ? ((aaNow - bbNow) / bbNow) * 100.0 : 0;
  const xs401Val = Number((
    ccNow * 1.0 +
    (t2Now - t3Now) * 2.5 +
    (t2Now - t2Prev) * 4.0 +
    chSpread * 3.0 +
    (t2Now > t3Now && t2Prev <= t3Prev ? 2.5 : 0)
  ).toFixed(2));

  // 标注近60日内的历史蓄势共振点索引
  const sigIdxs = [];
  const startSig = Math.max(55, n - 60);
  for (let k = startSig; k < n; k++) {
    const okK = (C[k] > O[k]) && (C[k] > T1[k]) && (AA[k] >= AA[k - 1]) && (T2[k] >= T3[k]) && (T2[k] > T2[k - 1]) && (CC[k] >= 0 && CC[k] <= 7.5);
    const prevOk = (k > 55) && (T2[k - 1] >= T3[k - 1]) && (C[k - 1] > T1[k - 1]);
    if (okK && (!prevOk || k === n - 1)) sigIdxs.push(k);
  }

  return {
    dates, O, C, H, L, V, HSL, T1, AA, BB, CC, T2, T3,
    sigIdxs,
    last: {
      date: dates[i],
      px: C[i],
      prevC,
      pct: Number(pct.toFixed(2)),
      zz: Number(zz.toFixed(2)),
      t1: Number(t1Now.toFixed(2)),
      aa: Number(aaNow.toFixed(2)),
      bb: Number(bbNow.toFixed(2)),
      cc: Number(ccNow.toFixed(2)),
      t2: Number(t2Now.toFixed(2)),
      t3: Number(t3Now.toFixed(2)),
      vr5: Number(vr5.toFixed(2)),
      g60: Number(g60.toFixed(1)),
      upperSh: Number(upperSh.toFixed(1)),
      hsl: Number(HSL[i].toFixed(2)),
      xs401Val,
      passCnt,
      cond7,
      isGoldCross: Boolean(t2Now >= t3Now && t2Prev < t3Prev)
    }
  };
}

/**
 * 蓄势401 × 系统现有筹码分 + 压力位 + 五档吃墙 100分融合评分器
 */
function scoreXushi401FusionV5839(code, xsRes, qt, anc, cyqOpt) {
  const L = xsRes.last;
  const q = qt || (V49.liveQt && V49.liveQt[code]) || {};
  const a = anc || (typeof ANCHOR_MAP !== "undefined" && ANCHOR_MAP[code]) || {};
  const cyq = cyqOpt || (V49.cyqMemCache && V49.cyqMemCache[code] && V49.cyqMemCache[code].res) || null;
  const px = Number(q.price || L.px || a.c || 0);
  const prevC = Number(q.prevClose || L.prevC || px || 0);
  const chg = (px > 0 && prevC > 0) ? Number((((px - prevC) / prevC) * 100).toFixed(2)) : L.pct;

  // 1) 蓄势形态分 (45分)
  let sXushi = Math.round((L.passCnt / 7.0) * 28);
  if (L.t2 >= L.t3 && L.t2 > 0) sXushi += 6;
  if (L.isGoldCross) sXushi += 4;
  if (L.cc >= 0.3 && L.cc <= 4.8) sXushi += 7;
  else if (L.cc > 4.8 && L.cc <= 8.5) sXushi += 3;
  else if (L.cc > 10.0) sXushi -= 6;
  sXushi = Math.max(0, Math.min(45, sXushi));

  // 2) 筹码结构分 (25分 · 复用 CYQ_V2 真源)
  const ov05 = Number((cyq && cyq.ov05Pct != null) ? cyq.ov05Pct : (a.ov05 != null ? a.ov05 : 14));
  const sup08 = Number((cyq && cyq.sup08Pct != null) ? cyq.sup08Pct : (a.sup08 != null ? a.sup08 : 14));
  const scr = Number((cyq && cyq.scr != null) ? cyq.scr : (a.scr != null ? a.scr : 16));
  const dBreak = Number((cyq && cyq.dBreak != null) ? cyq.dBreak : (a.d_brk != null ? a.d_brk : 0.8));
  const chipRatio = Number((sup08 / Math.max(ov05, 1.0)).toFixed(2));
  let sChip = 0;
  if (ov05 <= 5.0) sChip += 11;
  else if (ov05 <= 10.0) sChip += 8;
  else if (ov05 <= 16.0) sChip += 4;
  else if (ov05 >= 22.0) sChip -= 4;
  if (sup08 >= 25.0) sChip += 7;
  else if (sup08 >= 15.0) sChip += 5;
  else if (sup08 >= 10.0) sChip += 2;
  else sChip -= 3;
  if (chipRatio >= 2.2) sChip += 4;
  else if (chipRatio >= 1.2) sChip += 2;
  if (scr > 0 && scr <= 12.5) sChip += 3;
  else if (scr > 0 && scr <= 16.5) sChip += 2;
  sChip = Math.max(0, Math.min(25, sChip));

  // 3) 压力位空间分 (15分)
  const res1Px = Number((cyq && cyq.firstResPx) || a.res1 || a.res || 0);
  const sup1Px = Number((cyq && cyq.sup1Px) || a.sup1 || 0);
  const distRes = (res1Px > 0 && px > 0) ? Number((((res1Px - px) / px) * 100).toFixed(1)) : Number(a.d_res1 ?? 5.5);
  const isVacuum = Boolean(distRes >= 12.0 || Number(a.vac || 0) === 1);
  const isIronWall = Boolean((cyq && cyq.dBreakIsIron) || (ov05 >= 24.0 && distRes < 3.5));
  let sRes = 0;
  if (distRes >= 12.0) sRes = 15;
  else if (distRes >= 7.0) sRes = 12;
  else if (distRes >= 4.0) sRes = 9;
  else if (distRes >= 2.2) sRes = 4;
  else sRes = 0;

  // 4) 五档吃墙 & 实时资金分 (15分)
  const wb = (typeof computeOrderBookWallV575 === "function")
    ? computeOrderBookWallV575(q, q.amtWan, q.vr || L.vr5, chg >= 9.5)
    : { hasBook5: false, wallTag: "", labelPlain: "五档待刷", wallEatSec: null, askBidRatio5: null };
  const outerR = Number(q.outerRatio ?? 52);
  let sWall = 7;
  if (wb.wallTag === "LIGHT") sWall = 11;
  else if (wb.wallTag === "EAT") sWall = 10;
  else if (wb.wallTag === "MID") sWall = 5;
  else if (wb.wallTag === "HEAVY") sWall = 0;
  if (outerR >= 56) sWall += 4;
  else if (outerR >= 51) sWall += 2;
  else if (outerR < 46) sWall -= 3;
  sWall = Math.max(0, Math.min(15, sWall));

  // 低位加分 / 高位与硬墙熔断封顶
  const g60 = Number(a.g60 != null ? a.g60 : L.g60);
  let posAdj = g60 <= 15.0 ? 3 : (g60 >= 45.0 ? -8 : 0);
  let total = Math.max(0, Math.min(99, Math.round(sXushi + sChip + sRes + sWall + posAdj)));
  let vetoTag = "";
  if (isIronWall) {
    total = Math.min(total, 39);
    vetoTag = "🔴贴身巨套墙";
  } else if (wb.wallTag === "HEAVY") {
    total = Math.min(total, 48);
    vetoTag = "🧱五档死墙";
  } else if (distRes > 0 && distRes < 2.2) {
    total = Math.min(total, 52);
    vetoTag = "🧱贴近压力墙";
  }

  return {
    code,
    name: String(q.name || a.name || (typeof getStockDisplayNameV51 === "function" ? getStockDisplayNameV51(code) : code)).trim(),
    ind: String(q.ind || a.ind || (typeof getStockDisplayIndV51 === "function" ? getStockDisplayIndV51(code) : "主板")).trim(),
    px: Number(px.toFixed(2)),
    prevC: Number(prevC.toFixed(2)),
    chg,
    amtWan: Math.round(Number(q.amtWan || a.amt20 || 0)),
    hsl: Number((q.hsl || L.hsl || 0).toFixed(1)),
    outerR: Number(outerR.toFixed(0)),
    xs401Val: L.xs401Val,
    passCnt: L.passCnt,
    cond7: L.cond7,
    t1: L.t1,
    aa: L.aa,
    bb: L.bb,
    cc: L.cc,
    t2: L.t2,
    t3: L.t3,
    vr5: L.vr5,
    g60: Number(g60.toFixed(1)),
    isGoldCross: L.isGoldCross,
    ov05: Number(ov05.toFixed(1)),
    sup08: Number(sup08.toFixed(1)),
    scr: Number(scr.toFixed(1)),
    dBreak: Number(dBreak.toFixed(2)),
    chipRatio,
    res1Px: Number(res1Px.toFixed(2)),
    sup1Px: Number(sup1Px.toFixed(2)),
    distRes: Number(distRes.toFixed(1)),
    isVacuum,
    isIronWall,
    wallTag: wb.wallTag || "",
    wallLabel: wb.labelPlain || "五档待刷",
    wallEatSec: wb.wallEatSec,
    fusionScore: total,
    subScores: { xushi: sXushi, chip: sChip, res: sRes, wall: sWall, posAdj },
    vetoTag,
    series: xsRes
  };
}

/**
 * 收集全市场实时候选种子（东财涨幅/量比/主力资金实时榜 + ANCHOR_MAP 低位轻套高活跃主板 + 现有静态池/自选/持仓）
 */
async function _x401CollectSeedsV5839() {
  const seedSet = new Set();
  const addC = (c, nmOpt) => {
    const c6 = normalizeCode6(c);
    if (!c6) return;
    const b = classifyStockBoardV49(c6, nmOpt || (ANCHOR_MAP[c6] && ANCHOR_MAP[c6].name) || "");
    if (b.isMainboardNonSt) seedSet.add(c6);
  };

  // 1) 现有静态池/尾盘蓄势/自选/持仓优先入列
  Object.keys(V49.xushiTailMap || {}).forEach((c) => addC(c));
  Object.keys(V49.kwResonanceMap || {}).forEach((c) => addC(c));
  Object.keys(V49.auctionDualMap || {}).forEach((c) => addC(c));
  Object.keys(V49.antiNukeLongLegMap || {}).forEach((c) => addC(c));
  ((STATE && STATE.rows) || []).forEach((r) => { if (r && r.code) addC(r.code, r.name); });
  Object.keys(V49.holdingsMap || {}).forEach((c) => { if (V49.holdingsMap[c] && !V49.holdingsMap[c].sold) addC(c); });
  if (V49.starSet) V49.starSet.forEach((c) => addC(c));

  // 2) 实时拉取东财全主板涨幅适中/温和放量/主力资金净流入前排
  if (typeof fetchEastmoneyJsonWithJsonpV51 === "function") {
    const fs = "m:0+t:6,m:0+t:13,m:1+t:2";
    const flds = "f12,f14,f2,f3,f6,f8,f10,f62";
    const ts = Date.now();
    const urls = [
      `https://push2.eastmoney.com/api/qt/clist/get?pn=1&pz=90&po=1&np=1&fltt=2&invt=2&fid=f62&fs=${encodeURIComponent(fs)}&fields=${flds}&_=${ts}`,
      `https://push2.eastmoney.com/api/qt/clist/get?pn=1&pz=90&po=1&np=1&fltt=2&invt=2&fid=f10&fs=${encodeURIComponent(fs)}&fields=${flds}&_=${ts + 1}`,
      `https://push2.eastmoney.com/api/qt/clist/get?pn=1&pz=90&po=1&np=1&fltt=2&invt=2&fid=f3&fs=${encodeURIComponent(fs)}&fields=${flds}&_=${ts + 2}`
    ];
    const rs = await Promise.allSettled(urls.map((u) => fetchEastmoneyJsonWithJsonpV51(u, 2800)));
    rs.forEach((r) => {
      const diff = (r.status === "fulfilled" && r.value && r.value.data && r.value.data.diff) || [];
      const arr = Array.isArray(diff) ? diff : Object.values(diff || {});
      arr.forEach((d) => {
        if (!d) return;
        const chg = Number(d.f3 || 0);
        const amtW = Number(d.f6 || 0) / 10000;
        if (chg >= -1.2 && chg <= 8.8 && amtW >= 3000) addC(d.f12, d.f14);
      });
    });
  }

  // 3) 补齐 ANCHOR_MAP 中低位轻套(g60<35 & ov05<=18)且高流动性(amt20>=6000)的主板股，确保海外/代理环境也能跑出高质量结果
  if (typeof ANCHOR_MAP === "object" && ANCHOR_MAP) {
    const ancCands = Object.keys(ANCHOR_MAP)
      .filter((c) => {
        const a = ANCHOR_MAP[c];
        if (!a || seedSet.has(c)) return false;
        if (!classifyStockBoardV49(c, a.name || "").isMainboardNonSt) return false;
        return Number(a.amt20 || 0) >= 5000 && Number(a.g60 ?? 20) <= 35 && Number(a.ov05 ?? 15) <= 20;
      })
      .sort((a, b) => Number(ANCHOR_MAP[a].ov05 ?? 18) - Number(ANCHOR_MAP[b].ov05 ?? 18) || Number(ANCHOR_MAP[b].amt20 || 0) - Number(ANCHOR_MAP[a].amt20 || 0))
      .slice(0, 80);
    ancCands.forEach((c) => seedSet.add(c));
  }

  return Array.from(seedSet).slice(0, 180);
}

/**
 * 一键实时选股（按钮触发）：腾讯五档初筛 -> 8路并发280日K线 -> 通达信蓄势+筹码/压力位/吃墙融合评分 -> 实时出榜
 */
async function runXushi401RealtimeScanV5839() {
  if (X401_STATE.scanning) return;
  X401_STATE.scanning = true;
  X401_STATE.progDone = 0;
  X401_STATE.progTotal = 100;
  X401_STATE.progMsg = "正在抓取全主板实时资金/量比种子与腾讯五档盘口…";
  _x401RerenderIfActiveV5839();

  try {
    const rawSeeds = await _x401CollectSeedsV5839();
    if (!rawSeeds.length) {
      if (typeof showToast === "function") showToast("⚠️ 未拉取到主板候选股，请稍后重试", "warn", 2400);
      return;
    }

    // 1) 批量腾讯 L1 五档盘口精验
    const l1Map = (typeof fetchTencentL1Batch === "function") ? await fetchTencentL1Batch(rawSeeds) : {};
    Object.keys(l1Map || {}).forEach((c) => {
      if (l1Map[c]) mergeFourSourceQuoteV49(c, l1Map[c], null);
    });

    // 初筛过滤：主板非ST、非停牌、现价>=3元、今日涨幅在 -1.5%~+8.8%（不过度透支）、成交额>=2500万
    const liveCands = rawSeeds.filter((c) => {
      const q = (V49.liveQt && V49.liveQt[c]) || l1Map[c] || {};
      const a = ANCHOR_MAP[c] || {};
      const nm = String(q.name || a.name || "");
      if (!classifyStockBoardV49(c, nm).isMainboardNonSt) return false;
      const px = Number(q.price || a.c || 0);
      if (!(px >= 3.0)) return false;
      if (q.isSuspended) return false;
      const chg = Number(q.chg ?? 0);
      if (chg < -1.5 || chg > 9.3) return false;
      const amtW = Number(q.amtWan || a.amt20 || 0);
      if (amtW > 0 && amtW < 2500) return false;
      return true;
    });

    // 优先测涨幅>0、贴套轻、成交活跃的前 88 只（约 5~7 秒完成全量日K+蓄势计算）
    liveCands.sort((c1, c2) => {
      const q1 = (V49.liveQt && V49.liveQt[c1]) || {}, q2 = (V49.liveQt && V49.liveQt[c2]) || {};
      const a1 = ANCHOR_MAP[c1] || {}, a2 = ANCHOR_MAP[c2] || {};
      const s1 = (Number(q1.chg || 0) > 0 && Number(q1.chg || 0) <= 6.5 ? 20 : 0) - Number(a1.ov05 ?? 14) * 0.5 + Math.min(15, Number(q1.amtWan || a1.amt20 || 0) / 5000);
      const s2 = (Number(q2.chg || 0) > 0 && Number(q2.chg || 0) <= 6.5 ? 20 : 0) - Number(a2.ov05 ?? 14) * 0.5 + Math.min(15, Number(q2.amtWan || a2.amt20 || 0) / 5000);
      return s2 - s1;
    });
    const scanList = liveCands.slice(0, 88);
    X401_STATE.progTotal = scanList.length;
    X401_STATE.progDone = 0;
    X401_STATE.progMsg = `已初筛 ${scanList.length} 只活跃主板股，并发计算通达信蓄势 + CYQ_V2 筹码/吃墙…`;
    _x401RerenderIfActiveV5839();

    const results = [];
    const CONC = 8;
    for (let i = 0; i < scanList.length; i += CONC) {
      const batch = scanList.slice(i, i + CONC);
      await Promise.all(batch.map(async (code) => {
        try {
          const bars = await fetchDailyKline280dV49(code, false);
          if (!bars || bars.length < 60) return;
          const workBars = _x401MergeLiveBarV5839(code, bars);
          const xsRes = computeXushi401SeriesV5839(workBars);
          if (!xsRes) return;
          // 至少满足 4 项蓄势条件且现价在合理区间才入榜，保证榜单高纯度
          if (xsRes.last.passCnt >= 4) {
            const scored = scoreXushi401FusionV5839(code, xsRes, V49.liveQt[code], ANCHOR_MAP[code], null);
            results.push(scored);
          }
        } catch (_) {}
      }));
      X401_STATE.progDone = Math.min(scanList.length, i + batch.length);
      X401_STATE.progMsg = `实时计算中 ${X401_STATE.progDone}/${scanList.length} 只（已命中蓄势 ${results.length} 只）…`;
      _x401UpdateProgDomV5839();
    }

    results.sort((a, b) => (b.fusionScore - a.fusionScore) || (b.passCnt - a.passCnt) || (b.xs401Val - a.xs401Val));
    X401_STATE.items = results;
    X401_STATE.lastScanAt = getBjNow().full;
    if (results.length && (!X401_STATE.selectedCode || !results.some((x) => x.code === X401_STATE.selectedCode))) {
      X401_STATE.selectedCode = results[0].code;
    }
    _x401SaveCacheV5839();
    if (typeof renderFilterCabinCountsV49 === "function") renderFilterCabinCountsV49();
    if (typeof showToast === "function") {
      const p7 = results.filter((x) => x.passCnt === 7 && !x.isIronWall && x.wallTag !== "HEAVY").length;
      showToast(`✅ 蓄势401实时选股完成：扫${scanList.length}只，入榜${results.length}只（7项全过且无墙 ${p7} 只）`, "ok", 3400);
    }
  } finally {
    X401_STATE.scanning = false;
    X401_STATE.progMsg = "";
    _x401RerenderIfActiveV5839();
    if (X401_STATE.selectedCode) selectXushi401StockV5839(X401_STATE.selectedCode, true);
  }
}

function _x401MergeLiveBarV5839(code, bars) {
  const work = bars.slice();
  const q = V49.liveQt && V49.liveQt[code];
  if (q && q.price > 0 && q.tradeDate && work.length) {
    const last = work[work.length - 1];
    const fbHsl = Number(q.hsl || last[7] || 1.0);
    if (String(last[0]) === q.tradeDate) {
      work[work.length - 1] = [
        q.tradeDate,
        q.open || last[1],
        q.price,
        Math.max(q.high || q.price, last[3]),
        Math.min(q.low || q.price, last[4] > 0 ? last[4] : q.price),
        q.volHands || last[5],
        (q.amtWan || 0) * 10000 || last[6],
        fbHsl
      ];
    } else if (q.tradeDate > String(last[0])) {
      work.push([q.tradeDate, q.open || q.price, q.price, q.high || q.price, q.low || q.price, q.volHands || 0, (q.amtWan || 0) * 10000, fbHsl]);
    }
  }
  return work;
}

async function addSingleStockToXushi401V5839() {
  const inp = document.getElementById("x401SingleCodeInp");
  const raw = String((inp && inp.value) || "").trim();
  const c = normalizeCode6(raw);
  if (!c) {
    if (typeof showToast === "function") showToast("⚠️ 请输入 6 位股票代码（如 600519）", "warn", 2000);
    return;
  }
  if (typeof showToast === "function") showToast(`🔍 正在实时体检 ${c} 蓄势401 + 筹码 + 吃墙…`, "info", 2000);
  try {
    const [l1, bars, cyq] = await Promise.all([
      typeof fetchTencentL1Batch === "function" ? fetchTencentL1Batch([c]) : Promise.resolve({}),
      fetchDailyKline280dV49(c, false),
      typeof getOrCompute300dCyqFast === "function" ? getOrCompute300dCyqFast(c, false).catch(() => null) : Promise.resolve(null)
    ]);
    if (l1 && l1[c]) mergeFourSourceQuoteV49(c, l1[c], null);
    if (!bars || bars.length < 60) {
      if (typeof showToast === "function") showToast("⚠️ 该股日K不足60日，无法计算蓄势指标", "warn", 2200);
      return;
    }
    const xsRes = computeXushi401SeriesV5839(_x401MergeLiveBarV5839(c, bars));
    if (!xsRes) return;
    const item = scoreXushi401FusionV5839(c, xsRes, V49.liveQt[c], ANCHOR_MAP[c], cyq);
    _x401LoadCacheV5839();
    const idx = X401_STATE.items.findIndex((x) => x.code === c);
    if (idx >= 0) X401_STATE.items[idx] = item;
    else X401_STATE.items.unshift(item);
    X401_STATE.selectedCode = c;
    if (inp) inp.value = "";
    _x401SaveCacheV5839();
    _x401RerenderIfActiveV5839();
    selectXushi401StockV5839(c, true);
  } catch (e) {
    if (typeof showToast === "function") showToast("⚠️ 单股体检失败：" + String(e && e.message || e), "warn", 2400);
  }
}

function setXushi401SortV5839(mode) {
  X401_STATE.sortBy = mode || "FUSION";
  _x401RerenderIfActiveV5839();
}

function setXushi401FilterV5839(mode) {
  X401_STATE.filterMode = mode || "ALL";
  _x401RerenderIfActiveV5839();
}

function switchXushi401LeftTabV5839(tab) {
  X401_STATE.leftTab = tab === "fs" ? "fs" : "kline";
  document.querySelectorAll(".x401-ltab").forEach((b) => {
    b.classList.toggle("on", b.getAttribute("data-ltab") === X401_STATE.leftTab);
  });
  if (X401_STATE.selectedCode) renderXushi401ChartsV5839(X401_STATE.selectedCode);
}

function _x401UpdateProgDomV5839() {
  const txt = document.getElementById("x401ProgTxt");
  const fill = document.getElementById("x401ProgFill");
  if (txt) txt.textContent = X401_STATE.progMsg || "";
  if (fill) {
    const pct = X401_STATE.progTotal > 0 ? Math.min(100, Math.round((X401_STATE.progDone / X401_STATE.progTotal) * 100)) : 0;
    fill.style.width = pct + "%";
  }
}

function _x401RerenderIfActiveV5839() {
  if (V49.masterPool === "XUSHI_401") {
    const listEl = document.getElementById("leftPoolList");
    const titleEl = document.getElementById("leftPoolTitle");
    if (listEl) renderXushi401WorkbenchV5839(listEl, titleEl);
  }
}

function _x401GetSortedFilteredV5839() {
  const raw = _x401LoadCacheV5839().slice();
  let arr = raw;
  if (X401_STATE.filterMode === "PASS7") {
    arr = arr.filter((x) => x.passCnt >= 7);
  } else if (X401_STATE.filterMode === "CLEAN_WALL") {
    arr = arr.filter((x) => !x.isIronWall && x.wallTag !== "HEAVY" && Number(x.ov05 ?? 99) <= 12.0 && Number(x.distRes ?? 0) >= 3.5);
  }
  if (X401_STATE.sortBy === "XS401") {
    arr.sort((a, b) => (b.xs401Val - a.xs401Val) || (b.passCnt - a.passCnt));
  } else if (X401_STATE.sortBy === "CHIP") {
    arr.sort((a, b) => (Number(a.ov05 ?? 99) - Number(b.ov05 ?? 99)) || (Number(b.distRes ?? 0) - Number(a.distRes ?? 0)));
  } else if (X401_STATE.sortBy === "CHG") {
    arr.sort((a, b) => (b.chg - a.chg) || (b.fusionScore - a.fusionScore));
  } else {
    arr.sort((a, b) => (b.fusionScore - a.fusionScore) || (b.passCnt - a.passCnt) || (b.xs401Val - a.xs401Val));
  }
  if (X401_STATE.filterMode === "TOP20") arr = arr.slice(0, 20);
  return arr;
}

function renderXushi401WorkbenchV5839(listEl, titleEl) {
  const items = _x401GetSortedFilteredV5839();
  const totalRaw = _x401LoadCacheV5839().length;
  const pass7Cnt = _x401LoadCacheV5839().filter((x) => x.passCnt === 7).length;
  const cleanCnt = _x401LoadCacheV5839().filter((x) => !x.isIronWall && x.wallTag !== "HEAVY" && Number(x.ov05 ?? 99) <= 12 && Number(x.distRes ?? 0) >= 3.5).length;

  if (titleEl) {
    titleEl.textContent = `📊 蓄势401 融合终端 (展示 ${items.length} / 总 ${totalRaw} 只)`;
  }

  if (items.length && (!X401_STATE.selectedCode || !items.some((x) => x.code === X401_STATE.selectedCode))) {
    X401_STATE.selectedCode = items[0].code;
  }
  const selItem = items.find((x) => x.code === X401_STATE.selectedCode) || items[0] || null;

  const progHtml = X401_STATE.scanning ? `
    <div style="display:flex;flex-direction:column;gap:4px;">
      <div id="x401ProgTxt" style="font-size:11px;font-weight:800;color:var(--gold);">${esc(X401_STATE.progMsg || "正在实时扫描…")}</div>
      <div class="x401-prog-bar"><div id="x401ProgFill" class="x401-prog-fill" style="width:${X401_STATE.progTotal > 0 ? Math.round((X401_STATE.progDone / X401_STATE.progTotal) * 100) : 10}%;"></div></div>
    </div>` : "";

  const rowsHtml = items.length ? items.map((it, idx) => {
    const isSel = selItem && it.code === selItem.code;
    const rkCls = idx === 0 ? "top1" : (idx === 1 ? "top2" : (idx === 2 ? "top3" : ""));
    const scCls = it.fusionScore >= 75 ? "hi" : (it.fusionScore >= 55 ? "mid" : "lo");
    const chgCls = it.chg > 0 ? "up" : (it.chg < 0 ? "dn" : "");
    const ovClr = it.isIronWall ? "color:#f87171;font-weight:900;" : (it.ov05 <= 5 ? "color:#34d399;font-weight:800;" : (it.ov05 <= 12 ? "color:#fbbf24;font-weight:800;" : "color:#fb923c;"));
    const wallClr = it.wallTag === "HEAVY" ? "color:#f87171;font-weight:900;" : (it.wallTag === "LIGHT" || it.wallTag === "EAT" ? "color:#34d399;font-weight:800;" : "color:var(--txt-2);");
    return `<tr class="${isSel ? "active" : ""} ${it.isIronWall || it.wallTag === "HEAVY" ? "iron-ban" : ""}" onclick="selectXushi401StockV5839('${esc(it.code)}', false)">
      <td><span class="x401-rk ${rkCls}">${idx + 1}</span></td>
      <td>
        <div style="font-weight:900;color:var(--txt-1);">${esc(it.name)} ${it.isGoldCross ? '<span style="font-size:9.5px;color:#fbbf24;">★金叉</span>' : ""}</div>
        <div style="font-size:10px;color:var(--txt-3);">${esc(it.code)} · ${esc(String(it.ind || "主板").slice(0, 6))}</div>
      </td>
      <td>
        <div style="font-weight:900;">${it.px.toFixed(2)}</div>
        <div class="${chgCls}" style="font-size:10.5px;font-weight:800;">${it.chg >= 0 ? "+" : ""}${it.chg.toFixed(2)}%</div>
      </td>
      <td>
        <span class="x401-score-pill ${scCls}">${it.fusionScore}分</span>
        ${it.vetoTag ? `<div style="font-size:9.5px;color:#f87171;font-weight:800;margin-top:2px;">${esc(it.vetoTag)}</div>` : ""}
      </td>
      <td>
        <div style="font-weight:900;color:var(--gold);">${it.xs401Val >= 0 ? "+" : ""}${it.xs401Val.toFixed(2)}</div>
        <div style="font-size:10px;color:var(--txt-3);">CC ${it.cc.toFixed(1)}% · ${it.passCnt}/7</div>
      </td>
      <td>
        <div style="${ovClr}">套${it.ov05.toFixed(1)}% / 垫${it.sup08.toFixed(0)}%</div>
        <div style="font-size:10px;color:var(--txt-3);">SCR ${it.scr.toFixed(1)} · 60日${it.g60 >= 0 ? "+" : ""}${it.g60.toFixed(0)}%</div>
      </td>
      <td>
        <div style="font-weight:800;color:${it.isVacuum ? "#34d399" : (it.distRes < 3 ? "#f87171" : "var(--blue)")};">${it.isVacuum ? "👑真空" : "距压"}+${it.distRes.toFixed(1)}%</div>
        <div style="font-size:10px;color:var(--txt-3);">压${it.res1Px > 0 ? it.res1Px.toFixed(2) : "--"} / 撑${it.sup1Px > 0 ? it.sup1Px.toFixed(2) : "--"}</div>
      </td>
      <td>
        <div style="${wallClr}">${esc(it.wallLabel)}</div>
        <div style="font-size:10px;color:var(--txt-3);">外盘${it.outerR}% · 换${it.hsl}%</div>
      </td>
      <td onclick="event.stopPropagation()">
        <div style="display:flex;gap:4px;">
          <button type="button" class="v5827-mini-btn" onclick="openBrokerAppWithCodeV50(event,'${esc(it.code)}','ths')" style="color:#fda4af;">同花顺</button>
          <button type="button" class="v5827-mini-btn" onclick="selectFocusStockV49('${esc(it.code)}',true)" style="color:var(--gold);">详情</button>
        </div>
      </td>
    </tr>`;
  }).join("") : `<tr><td colspan="9" style="padding:26px;text-align:center;color:var(--txt-3);white-space:normal;">
    暂无蓄势401实时选股结果。点击上方 <b style="color:var(--gold);">「⚡ 一键实时选股」</b> 按钮，5~8 秒即可实时扫描全主板并按【蓄势形态 + 筹码分 + 压力位 + 五档吃墙】综合排序出榜！
  </td></tr>`;

  const stageHtml = selItem ? _x401BuildStageHtmlV5839(selItem) : "";

  listEl.innerHTML = `
    <div class="x401-wrap num">
      <div class="x401-hero">
        <div class="x401-hero-top">
          <div class="x401-title">
            <span>📊 蓄势401 实时选股终端</span>
            <span style="font-size:10.5px;font-weight:800;padding:2px 8px;border-radius:999px;background:rgba(16,185,129,0.16);color:#6ee7b7;border:1px solid rgba(52,211,153,0.45);">通达信1:1蓄势 × CYQ筹码 × 压力位 × 五档吃墙</span>
            ${X401_STATE.lastScanAt ? `<span style="font-size:10.4px;color:var(--txt-3);">最近扫描：${esc(X401_STATE.lastScanAt)}</span>` : ""}
          </div>
          <div class="x401-add-row">
            <input type="text" id="x401SingleCodeInp" class="x401-add-inp" placeholder="输入6位代码单股测蓄势…" onkeydown="if(event.key==='Enter'){event.preventDefault();addSingleStockToXushi401V5839();}">
            <button type="button" class="pill-btn" onclick="addSingleStockToXushi401V5839()">🔍 测单股</button>
            <button type="button" class="x401-scan-btn" id="btnX401RealtimeScan" ${X401_STATE.scanning ? "disabled" : ""} onclick="runXushi401RealtimeScanV5839()">
              ${X401_STATE.scanning ? "⏳ 实时扫描中…" : "⚡ 一键实时选股"}
            </button>
          </div>
        </div>
        <div class="x401-ctrl-bar">
          <div class="x401-seg-grp">
            <span style="font-size:10.6px;color:var(--txt-3);font-weight:800;">筛选：</span>
            <button type="button" class="x401-pill ${X401_STATE.filterMode === "ALL" ? "on" : ""}" onclick="setXushi401FilterV5839('ALL')">全部(${totalRaw})</button>
            <button type="button" class="x401-pill ${X401_STATE.filterMode === "PASS7" ? "on" : ""}" onclick="setXushi401FilterV5839('PASS7')">✅7项全过(${pass7Cnt})</button>
            <button type="button" class="x401-pill ${X401_STATE.filterMode === "CLEAN_WALL" ? "on" : ""}" onclick="setXushi401FilterV5839('CLEAN_WALL')">👑轻套无墙(${cleanCnt})</button>
            <button type="button" class="x401-pill ${X401_STATE.filterMode === "TOP20" ? "on" : ""}" onclick="setXushi401FilterV5839('TOP20')">前20强</button>
          </div>
          <div class="x401-seg-grp">
            <span style="font-size:10.6px;color:var(--txt-3);font-weight:800;">排序：</span>
            <button type="button" class="x401-pill ${X401_STATE.sortBy === "FUSION" ? "on" : ""}" onclick="setXushi401SortV5839('FUSION')">🏆融合总分</button>
            <button type="button" class="x401-pill ${X401_STATE.sortBy === "XS401" ? "on" : ""}" onclick="setXushi401SortV5839('XS401')">📊.401原值</button>
            <button type="button" class="x401-pill ${X401_STATE.sortBy === "CHIP" ? "on" : ""}" onclick="setXushi401SortV5839('CHIP')">🪶轻套真空</button>
            <button type="button" class="x401-pill ${X401_STATE.sortBy === "CHG" ? "on" : ""}" onclick="setXushi401SortV5839('CHG')">📈今日涨幅</button>
          </div>
        </div>
        ${progHtml}
      </div>

      <div class="x401-tbl-wrap">
        <table class="x401-tbl">
          <thead>
            <tr>
              <th>#</th>
              <th>标的 / 行业</th>
              <th>现价 / 涨幅</th>
              <th>融合总分</th>
              <th>.401蓄势值</th>
              <th>筹码结构</th>
              <th>压力位 / 空间</th>
              <th>五档吃墙</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>${rowsHtml}</tbody>
        </table>
      </div>

      <div id="x401StageContainer">${stageHtml}</div>
    </div>
  `;

  if (selItem) {
    setTimeout(() => renderXushi401ChartsV5839(selItem.code), 30);
  }
}

function _x401BuildStageHtmlV5839(it) {
  const chgCls = it.chg > 0 ? "up" : (it.chg < 0 ? "dn" : "");
  const scCls = it.fusionScore >= 75 ? "hi" : (it.fusionScore >= 55 ? "mid" : "lo");
  const s = it.subScores || { xushi: 0, chip: 0, res: 0, wall: 0, posAdj: 0 };
  const c7Html = (it.cond7 || []).map((c) => `
    <div class="x401-c7-item ${c.ok ? "ok" : "bad"}">
      <div style="display:flex;justify-content:space-between;font-weight:900;color:${c.ok ? "#34d399" : "#f87171"};">
        <span>${c.ok ? "✅" : "❌"} ${esc(c.name)}</span>
      </div>
      <div style="font-weight:800;color:var(--txt-1);">${esc(c.val)}</div>
      <div style="font-size:9.6px;color:var(--txt-3);">${esc(c.rule)}</div>
    </div>
  `).join("");

  return `
    <div class="x401-stage">
      <div class="x401-stage-hd">
        <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
          <b style="font-size:16px;color:var(--txt-1);">${esc(it.name)}</b>
          <span style="font-size:12px;color:var(--txt-3);">${esc(it.code)} · ${esc(it.ind)}</span>
          <span class="${chgCls}" style="font-size:15px;font-weight:900;">${it.px.toFixed(2)} (${it.chg >= 0 ? "+" : ""}${it.chg.toFixed(2)}%)</span>
          <span class="x401-score-pill ${scCls}">融合 ${it.fusionScore}分</span>
          <span style="font-size:11px;font-weight:900;color:var(--gold);">.401=${it.xs401Val >= 0 ? "+" : ""}${it.xs401Val.toFixed(2)} (${it.passCnt}/7项)</span>
          ${it.vetoTag ? `<span style="font-size:10.5px;font-weight:900;padding:1px 7px;border-radius:99px;background:rgba(239,68,68,0.2);color:#fca5a5;">${esc(it.vetoTag)}</span>` : ""}
        </div>
        <div style="display:flex;gap:5px;flex-wrap:wrap;">
          <button type="button" class="pill-btn gold-act" onclick="selectFocusStockV49('${esc(it.code)}',true)">📈 进完整详情</button>
          <button type="button" class="pill-btn" onclick="openPaperTradeModalV5831(event,'${esc(it.code)}','${esc(it.name)}',${it.px},'📊蓄势401')">🎮 模拟</button>
          <button type="button" class="pill-btn" onclick="openBrokerAppWithCodeV50(event,'${esc(it.code)}','ths')" style="color:#fda4af;">📈 同花顺</button>
          <button type="button" class="pill-btn" onclick="openBrokerAppWithCodeV50(event,'${esc(it.code)}','tdx')" style="color:#7dd3fc;">💹 通达信</button>
        </div>
      </div>

      <div class="x401-fusion-strip">
        <div class="x401-f-box">
          <div style="color:var(--txt-3);">① 蓄势形态 (${s.xushi}/45)</div>
          <div style="font-weight:900;color:var(--gold);margin-top:2px;">T1=${it.t1} · CC=${it.cc}%</div>
          <div style="font-size:9.8px;color:var(--txt-3);">T2=${it.t2} / T3=${it.t3}</div>
        </div>
        <div class="x401-f-box">
          <div style="color:var(--txt-3);">② 筹码结构 (${s.chip}/25)</div>
          <div style="font-weight:900;color:${it.ov05 <= 8 ? "#34d399" : "#fbbf24"};margin-top:2px;">近套${it.ov05}% · 底垫${it.sup08}%</div>
          <div style="font-size:9.8px;color:var(--txt-3);">多空比${it.chipRatio} · SCR ${it.scr} · Db ${it.dBreak}天</div>
        </div>
        <div class="x401-f-box">
          <div style="color:var(--txt-3);">③ 压力位空间 (${s.res}/15)</div>
          <div style="font-weight:900;color:${it.isVacuum ? "#34d399" : "var(--blue)"};margin-top:2px;">${it.isVacuum ? "👑真真空" : "距首压"} +${it.distRes}%</div>
          <div style="font-size:9.8px;color:var(--txt-3);">首压 ${it.res1Px > 0 ? it.res1Px.toFixed(2) : "--"} · 地板 ${it.sup1Px > 0 ? it.sup1Px.toFixed(2) : "--"}</div>
        </div>
        <div class="x401-f-box">
          <div style="color:var(--txt-3);">④ 五档吃墙 (${s.wall}/15)</div>
          <div style="font-weight:900;color:${it.wallTag === "HEAVY" ? "#f87171" : "#34d399"};margin-top:2px;">${esc(it.wallLabel)}</div>
          <div style="font-size:9.8px;color:var(--txt-3);">外盘${it.outerR}% · 60日${it.g60 >= 0 ? "+" : ""}${it.g60}%</div>
        </div>
      </div>

      <div class="x401-charts-grid">
        <div class="x401-chart-box">
          <div style="display:flex;align-items:center;justify-content:space-between;gap:6px;flex-wrap:wrap;">
            <div style="display:flex;gap:5px;">
              <button type="button" class="x401-pill x401-ltab ${X401_STATE.leftTab === "kline" ? "on" : ""}" data-ltab="kline" onclick="switchXushi401LeftTabV5839('kline')">🕯️ 蓄势日K主副图</button>
              <button type="button" class="x401-pill x401-ltab ${X401_STATE.leftTab === "fs" ? "on" : ""}" data-ltab="fs" onclick="switchXushi401LeftTabV5839('fs')">⚡ 实时分时图</button>
            </div>
            <span id="x401LeftChartNote" style="font-size:10px;color:var(--txt-3);">主图T1/AA/BB通道 + 副图T2/T3动量联动</span>
          </div>
          <div id="x401MainChartDom" class="x401-echart-main"></div>
        </div>
        <div class="x401-chart-box">
          <div style="display:flex;align-items:center;justify-content:space-between;gap:6px;">
            <span style="font-size:11.5px;font-weight:900;color:var(--gold);">📊 300日筹码峰分布 (CYQ_V2)</span>
            <span id="x401CyqNote" style="font-size:10px;color:var(--txt-3);">实时对数筹码</span>
          </div>
          <div id="x401CyqChartDom" class="x401-echart-cyq"></div>
          <div id="x401CyqFooter" style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:4px;font-size:10.2px;color:var(--txt-2);font-weight:800;">
            <span>获利盘: --%</span><span>近套: ${it.ov05}%</span><span>底垫: ${it.sup08}%</span><span>首压: ${it.res1Px > 0 ? it.res1Px.toFixed(2) : "--"}</span>
          </div>
        </div>
      </div>

      <div>
        <div style="font-size:11.2px;font-weight:900;color:var(--txt-2);margin-bottom:5px;">📋 通达信「蓄势」7 项选股条件实时自检（当前通过 ${it.passCnt} / 7 项）</div>
        <div class="x401-cond7-grid">${c7Html}</div>
      </div>
    </div>
  `;
}

async function selectXushi401StockV5839(code, forceRefreshCyq = false) {
  const c = normalizeCode6(code);
  if (!c) return;
  X401_STATE.selectedCode = c;
  // 高亮行
  document.querySelectorAll(".x401-tbl tbody tr").forEach((tr) => {
    const oc = tr.getAttribute("onclick") || "";
    tr.classList.toggle("active", oc.includes(`'${c}'`));
  });
  const stageEl = document.getElementById("x401StageContainer");
  let it = X401_STATE.items.find((x) => x.code === c);
  if (it && stageEl) {
    stageEl.innerHTML = _x401BuildStageHtmlV5839(it);
  }
  // 异步精算300日筹码峰并刷新筹码精准分
  try {
    if (typeof getOrCompute300dCyqFast === "function") {
      const cyq = await getOrCompute300dCyqFast(c, forceRefreshCyq);
      if (cyq && it && it.series) {
        const updated = scoreXushi401FusionV5839(c, it.series, V49.liveQt[c], ANCHOR_MAP[c], cyq);
        const idx = X401_STATE.items.findIndex((x) => x.code === c);
        if (idx >= 0) X401_STATE.items[idx] = updated;
        it = updated;
        if (X401_STATE.selectedCode === c && stageEl) {
          stageEl.innerHTML = _x401BuildStageHtmlV5839(it);
        }
      }
    }
  } catch (_) {}
  if (X401_STATE.selectedCode === c) {
    renderXushi401ChartsV5839(c);
  }
}

async function renderXushi401ChartsV5839(code) {
  if (typeof echarts === "undefined") return;
  const c = normalizeCode6(code);
  const mainDom = document.getElementById("x401MainChartDom");
  const cyqDom = document.getElementById("x401CyqChartDom");
  if (!mainDom || !cyqDom) return;

  const it = X401_STATE.items.find((x) => x.code === c);
  const cs = getComputedStyle(document.documentElement);
  const axisClr = (cs.getPropertyValue("--chart-axis") || "#94a3b8").trim();
  const splitClr = (cs.getPropertyValue("--chart-split") || "rgba(148,163,184,0.12)").trim();

  // 1) 渲染左侧：蓄势日K主副图 或 实时分时图
  if (X401_STATE.leftTab === "fs") {
    await _x401RenderFsChartV5839(c, mainDom, it, axisClr, splitClr);
  } else {
    let series = it && it.series;
    if (!series) {
      const bars = await fetchDailyKline280dV49(c, false);
      if (bars && bars.length >= 60) {
        series = computeXushi401SeriesV5839(_x401MergeLiveBarV5839(c, bars));
        if (it) it.series = series;
      }
    }
    if (series) _x401RenderKlineSubChartV5839(c, mainDom, it, series, axisClr, splitClr);
  }

  // 2) 渲染右侧：300日筹码峰分布
  _x401RenderCyqChartV5839(c, cyqDom, it, axisClr, splitClr);
}

function _x401RenderKlineSubChartV5839(code, dom, it, sr, axisClr, splitClr) {
  const showN = Math.min(75, sr.dates.length);
  const st = sr.dates.length - showN;
  const dates = sr.dates.slice(st).map((d) => String(d).slice(5));
  const kData = [];
  const t1Data = [], aaData = [], bbData = [], t2Data = [], t3Data = [], barData = [];
  const markPts = [];
  const sigSet = new Set(sr.sigIdxs || []);

  for (let i = st; i < sr.dates.length; i++) {
    const idx = i - st;
    kData.push([sr.O[i], sr.C[i], sr.L[i], sr.H[i]]);
    t1Data.push(Number(sr.T1[i].toFixed(2)));
    aaData.push(Number(sr.AA[i].toFixed(2)));
    bbData.push(Number(sr.BB[i].toFixed(2)));
    t2Data.push(Number(sr.T2[i].toFixed(2)));
    t3Data.push(Number(sr.T3[i].toFixed(2)));
    const diff = Number((sr.T2[i] - sr.T3[i]).toFixed(2));
    barData.push({ value: diff, itemStyle: { color: diff >= 0 ? "rgba(255,92,108,0.78)" : "rgba(45,212,191,0.72)" } });
    if (sigSet.has(i)) {
      markPts.push({
        name: "蓄势",
        coord: [idx, sr.L[i]],
        value: "蓄",
        symbol: "triangle",
        symbolSize: 10,
        symbolOffset: [0, 8],
        itemStyle: { color: "#fbbf24" },
        label: { show: true, position: "bottom", color: "#fbbf24", fontSize: 9.5, fontWeight: "bold", formatter: "蓄" }
      });
    }
  }

  const markLines = [];
  if (it && it.res1Px > 0) {
    markLines.push({ yAxis: it.res1Px, lineStyle: { color: "#ff5c6c", type: "dashed", width: 1.3 }, label: { formatter: `首压 ${it.res1Px.toFixed(2)}`, color: "#fca5a5", fontSize: 9.5, position: "insideEndTop" } });
  }
  if (it && it.sup1Px > 0) {
    markLines.push({ yAxis: it.sup1Px, lineStyle: { color: "#2dd4bf", type: "dashed", width: 1.2 }, label: { formatter: `地板 ${it.sup1Px.toFixed(2)}`, color: "#6ee7b7", fontSize: 9.5, position: "insideEndBottom" } });
  }

  if (X401_STATE.mainChartInst && X401_STATE.mainChartInst.getDom() !== dom) {
    try { X401_STATE.mainChartInst.dispose(); } catch (_) {}
    X401_STATE.mainChartInst = null;
  }
  if (!X401_STATE.mainChartInst) X401_STATE.mainChartInst = echarts.init(dom);

  const noteEl = document.getElementById("x401LeftChartNote");
  if (noteEl) noteEl.textContent = `近${showN}日蓄势主图(T1黄/AA蓝/BB白) + 副图(T2红/T3黄/动量柱)`;

  X401_STATE.mainChartInst.setOption({
    animation: false,
    tooltip: { trigger: "axis", axisPointer: { type: "cross" }, backgroundColor: "rgba(10,15,26,0.94)", borderColor: "#fbbf24", textStyle: { color: "#f8fafc", fontSize: 11 } },
    axisPointer: { link: [{ xAxisIndex: "all" }] },
    legend: { top: 0, textStyle: { color: axisClr, fontSize: 10 }, itemWidth: 12, itemHeight: 6, data: ["日K", "T1生命线", "AA通道", "BB通道", "T2强弱", "T3均线"] },
    grid: [
      { left: 46, right: 14, top: 26, height: "54%" },
      { left: 46, right: 14, top: "68%", height: "24%" }
    ],
    xAxis: [
      { type: "category", data: dates, boundaryGap: true, axisLine: { lineStyle: { color: splitClr } }, axisLabel: { show: false } },
      { type: "category", gridIndex: 1, data: dates, boundaryGap: true, axisLine: { lineStyle: { color: splitClr } }, axisLabel: { color: axisClr, fontSize: 9.5 } }
    ],
    yAxis: [
      { scale: true, splitLine: { lineStyle: { color: splitClr } }, axisLabel: { color: axisClr, fontSize: 9.5 } },
      { gridIndex: 1, scale: true, splitNumber: 3, splitLine: { lineStyle: { color: splitClr } }, axisLabel: { color: axisClr, fontSize: 9.5 } }
    ],
    dataZoom: [{ type: "inside", xAxisIndex: [0, 1], start: 20, end: 100 }],
    series: [
      {
        name: "日K", type: "candlestick", data: kData,
        itemStyle: { color: "#ff5c6c", color0: "#2dd4bf", borderColor: "#ff5c6c", borderColor0: "#2dd4bf" },
        markPoint: { data: markPts },
        markLine: { silent: true, symbol: "none", data: markLines }
      },
      { name: "T1生命线", type: "line", data: t1Data, smooth: true, showSymbol: false, lineStyle: { color: "#fbbf24", width: 2 } },
      { name: "AA通道", type: "line", data: aaData, smooth: true, showSymbol: false, lineStyle: { color: "#38bdf8", width: 1.3 } },
      { name: "BB通道", type: "line", data: bbData, smooth: true, showSymbol: false, lineStyle: { color: "#e2e8f0", width: 1.1, type: "dashed" } },
      { name: "动量柱", type: "bar", xAxisIndex: 1, yAxisIndex: 1, data: barData, barMaxWidth: 6 },
      { name: "T2强弱", type: "line", xAxisIndex: 1, yAxisIndex: 1, data: t2Data, smooth: true, showSymbol: false, lineStyle: { color: "#ff5c6c", width: 1.8 } },
      { name: "T3均线", type: "line", xAxisIndex: 1, yAxisIndex: 1, data: t3Data, smooth: true, showSymbol: false, lineStyle: { color: "#fbbf24", width: 1.4 } }
    ]
  }, true);
}

async function _x401RenderFsChartV5839(code, dom, it, axisClr, splitClr) {
  const noteEl = document.getElementById("x401LeftChartNote");
  if (noteEl) noteEl.textContent = "⏳ 正在拉取实时分时走势…";
  let fs = V49.fsCache && V49.fsCache[code];
  if (!fs || !Array.isArray(fs.pts) || !fs.pts.length || (Date.now() - (fs.ts || 0) > 25000)) {
    try {
      const fastRes = await Promise.any([fetchTencentMinFast(code), fetchEastmoneyMinFast(code)]);
      fs = { prevClose: fastRes.prevClose, pts: fastRes.pts, ts: Date.now(), src: fastRes.src };
      V49.fsCache[code] = fs;
    } catch (_) {}
  }
  const pts = (fs && Array.isArray(fs.pts)) ? fs.pts : [];
  const prevC = Number((fs && fs.prevClose) || (it && it.prevC) || (it && it.px) || 0);
  if (noteEl) noteEl.textContent = pts.length ? `⚡ ${fs.src || "实时分时"} (${pts.length}分钟 · 白现价 / 黄均价)` : "暂无分时数据";

  const hms = pts.map((p) => p[0]);
  const pxs = pts.map((p) => Number(p[1] || 0));
  const vws = pts.map((p) => Number(p[2] || 0));
  const vols = pts.map((p, idx) => {
    const up = idx === 0 ? (pxs[0] >= prevC) : (pxs[idx] >= pxs[idx - 1]);
    return { value: Number(p[3] || 0), itemStyle: { color: up ? "rgba(255,92,108,0.75)" : "rgba(45,212,191,0.72)" } };
  });

  let maxDev = 0.015;
  pxs.forEach((p) => { if (prevC > 0 && p > 0) maxDev = Math.max(maxDev, Math.abs(p - prevC) / prevC); });
  const yMin = prevC > 0 ? Number((prevC * (1 - maxDev * 1.12)).toFixed(2)) : undefined;
  const yMax = prevC > 0 ? Number((prevC * (1 + maxDev * 1.12)).toFixed(2)) : undefined;

  if (X401_STATE.mainChartInst && X401_STATE.mainChartInst.getDom() !== dom) {
    try { X401_STATE.mainChartInst.dispose(); } catch (_) {}
    X401_STATE.mainChartInst = null;
  }
  if (!X401_STATE.mainChartInst) X401_STATE.mainChartInst = echarts.init(dom);

  X401_STATE.mainChartInst.setOption({
    animation: false,
    tooltip: { trigger: "axis", axisPointer: { type: "cross" }, backgroundColor: "rgba(10,15,26,0.94)", borderColor: "#38bdf8", textStyle: { color: "#f8fafc", fontSize: 11 } },
    axisPointer: { link: [{ xAxisIndex: "all" }] },
    grid: [
      { left: 48, right: 48, top: 18, height: "58%" },
      { left: 48, right: 48, top: "70%", height: "22%" }
    ],
    xAxis: [
      { type: "category", data: hms, boundaryGap: false, axisLine: { lineStyle: { color: splitClr } }, axisLabel: { show: false } },
      { type: "category", gridIndex: 1, data: hms, boundaryGap: false, axisLine: { lineStyle: { color: splitClr } }, axisLabel: { color: axisClr, fontSize: 9.5 } }
    ],
    yAxis: [
      { min: yMin, max: yMax, splitLine: { lineStyle: { color: splitClr } }, axisLabel: { color: axisClr, fontSize: 9.5, formatter: (v) => Number(v).toFixed(2) } },
      { gridIndex: 1, splitNumber: 2, splitLine: { show: false }, axisLabel: { show: false } }
    ],
    series: [
      {
        name: "分时现价", type: "line", data: pxs, showSymbol: false,
        lineStyle: { color: "#f8fafc", width: 1.8 },
        areaStyle: { color: "rgba(56,189,248,0.10)" },
        markLine: prevC > 0 ? { silent: true, symbol: "none", data: [{ yAxis: prevC, lineStyle: { color: "#94a3b8", type: "dashed", width: 1 }, label: { formatter: `昨收 ${prevC.toFixed(2)}`, color: "#94a3b8", fontSize: 9.5 } }] } : undefined
      },
      { name: "分时均价", type: "line", data: vws, showSymbol: false, lineStyle: { color: "#fbbf24", width: 1.5 } },
      { name: "成交量", type: "bar", xAxisIndex: 1, yAxisIndex: 1, data: vols }
    ]
  }, true);
}

async function _x401RenderCyqChartV5839(code, dom, it, axisClr, splitClr) {
  let cyq = V49.cyqMemCache && V49.cyqMemCache[code] && V49.cyqMemCache[code].res;
  if (!cyq && typeof getOrCompute300dCyqFast === "function") {
    try { cyq = await getOrCompute300dCyqFast(code, false); } catch (_) {}
  }
  const noteEl = document.getElementById("x401CyqNote");
  const footEl = document.getElementById("x401CyqFooter");
  if (!cyq || !Array.isArray(cyq.prices) || !Array.isArray(cyq.weights)) {
    if (noteEl) noteEl.textContent = "筹码计算中…";
    return;
  }
  const curPx = Number((it && it.px) || cyq.curPx || 0);
  if (noteEl) noteEl.textContent = `${cyq.turnSrc || "CYQ_V2"} · 均成本 ${cyq.mainPeakPx}`;
  if (footEl) {
    footEl.innerHTML = `<span>获利盘: <b class="${cyq.winnerPct >= 50 ? "up" : "dn"}">${cyq.winnerPct}%</b></span><span>近套0~5%: <b>${cyq.ov05Pct}%</b></span><span>底垫: <b>${cyq.sup08Pct}%</b></span><span>首压: <b>${cyq.firstResPx}</b></span>`;
  }

  // 压缩120档到40档柱条展示更清晰美观
  const step = Math.max(1, Math.floor(cyq.prices.length / 40));
  const yLabels = [];
  const barVals = [];
  let curIdx = 0, minDiff = Infinity;
  for (let j = 0; j < cyq.prices.length; j += step) {
    let wSum = 0, pSum = 0, cnt = 0;
    for (let k = j; k < Math.min(cyq.prices.length, j + step); k++) {
      wSum += Number(cyq.weights[k] || 0);
      pSum += Number(cyq.prices[k] || 0);
      cnt++;
    }
    const pAvg = cnt > 0 ? pSum / cnt : 0;
    const rel = curPx > 0 ? ((pAvg - curPx) / curPx) * 100 : 0;
    if (Math.abs(pAvg - curPx) < minDiff) { minDiff = Math.abs(pAvg - curPx); curIdx = yLabels.length; }
    yLabels.push(pAvg.toFixed(2));
    barVals.push({
      value: Number((wSum * 100).toFixed(2)),
      itemStyle: { color: pAvg <= curPx * 1.001 ? "rgba(255,92,108,0.82)" : (rel <= 5.0 ? "rgba(251,191,36,0.88)" : "rgba(56,189,248,0.75)") }
    });
  }

  if (X401_STATE.cyqChartInst && X401_STATE.cyqChartInst.getDom() !== dom) {
    try { X401_STATE.cyqChartInst.dispose(); } catch (_) {}
    X401_STATE.cyqChartInst = null;
  }
  if (!X401_STATE.cyqChartInst) X401_STATE.cyqChartInst = echarts.init(dom);

  X401_STATE.cyqChartInst.setOption({
    animation: false,
    tooltip: { trigger: "axis", axisPointer: { type: "shadow" }, formatter: (ps) => {
      const p0 = ps && ps[0];
      if (!p0) return "";
      const pNum = Number(p0.name || 0);
      const diff = curPx > 0 ? ((pNum - curPx) / curPx) * 100 : 0;
      return `价格 ${p0.name} (${diff >= 0 ? "+" : ""}${diff.toFixed(1)}%)<br/>筹码占比：<b>${p0.value}%</b>`;
    }},
    grid: { left: 46, right: 12, top: 10, bottom: 20 },
    xAxis: { type: "value", splitLine: { lineStyle: { color: splitClr } }, axisLabel: { color: axisClr, fontSize: 9, formatter: "{value}%" } },
    yAxis: { type: "category", data: yLabels, axisLine: { lineStyle: { color: splitClr } }, axisLabel: { color: axisClr, fontSize: 9 } },
    series: [{
      name: "筹码分布",
      type: "bar",
      data: barVals,
      barWidth: "72%",
      markLine: {
        silent: true,
        symbol: "none",
        data: [{ yAxis: curIdx, lineStyle: { color: "#fbbf24", width: 1.6 }, label: { formatter: `现价 ${curPx.toFixed(2)}`, color: "#fbbf24", fontSize: 9.5, position: "insideEndTop" } }]
      }
    }]
  }, true);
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


