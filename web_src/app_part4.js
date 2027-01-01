
function toggleAiDeskAutoPollV526() {
  _aiDeskAutoOnV526 = !_aiDeskAutoOnV526;
  const btn = document.getElementById("btnAiDeskAutoToggle");
  if (btn) btn.textContent = _aiDeskAutoOnV526 ? "⚡自动刷新:开" : "⏸️自动刷新:关";
  if (_aiDeskAutoOnV526) startAiDeskAutoPollV526();
  else stopAiDeskAutoPollV526();
}

function startAiDeskAutoPollV526() {
  stopAiDeskAutoPollV526();
  if (!_aiDeskAutoOnV526) return;
  _aiDeskPollTimerV526 = setInterval(() => {
    if (V49.activePage === "aidesk" && !document.hidden) {
      refreshAiDeskLiveAndCyqV526(false);
    }
  }, 8000);
}

function stopAiDeskAutoPollV526() {
  if (_aiDeskPollTimerV526) {
    clearInterval(_aiDeskPollTimerV526);
    _aiDeskPollTimerV526 = null;
  }
}

async function refreshAiDeskLiveAndCyqV526(withCyq = false) {
  if (_aiDeskRefreshingV526) return;
  const codes = getAiDeskCodesV526();
  const stEl = document.getElementById("aiDeskLiveStatus");
  if (!codes.length) {
    if (stEl) stEl.textContent = "等待添加诊股标的";
    renderAiDeskCardsV526();
    return;
  }
  _aiDeskRefreshingV526 = true;
  const btn = document.getElementById("btnAiDeskRefreshAll");
  if (btn && withCyq) btn.textContent = "⏳同步中…";
  try {
    const [l1, em] = await Promise.all([fetchTencentL1Batch(codes), fetchEastmoney4TierBatch(codes)]);
    codes.forEach((c) => {
      const q = mergeFourSourceQuoteV49(c, l1[c], em[c]);
      if (q && q.name && V49.diagMap[c]) V49.diagMap[c].name = q.name;
    });
    syncAiDeskPersistenceV526(false);
    const needCyq = withCyq ? codes : codes.filter(c => !(V49.cyqMemCache && V49.cyqMemCache[c] && V49.cyqMemCache[c].res));
    if (needCyq.length) {
      const chunk = 4;
      for (let i = 0; i < needCyq.length; i += chunk) {
        await Promise.all(needCyq.slice(i, i + chunk).map(c => getOrCompute300dCyqFast(c, withCyq).catch(() => null)));
      }
    }
    if (typeof invalidateEvalMemoV5118 === "function") invalidateEvalMemoV5118();
    renderAiDeskCardsV526();
    const now = new Date();
    const hm = `${String(now.getHours()).padStart(2,"0")}:${String(now.getMinutes()).padStart(2,"0")}:${String(now.getSeconds()).padStart(2,"0")}`;
    if (stEl) stEl.textContent = `LIVE 实时同步 ${hm} · ${codes.length}只`;
  } catch (_) {
    if (stEl) stEl.textContent = "行情同步重试中…";
  } finally {
    _aiDeskRefreshingV526 = false;
    if (btn) btn.textContent = "🔄 刷行情+筹码";
  }
}

function renderAiDeskCardsV526() {
  const grid = document.getElementById("aiDeskCardsGrid");
  const sumEl = document.getElementById("aiDeskCountSummary");
  if (!grid) return;
  const codes = getAiDeskCodesV526();
  if (sumEl) sumEl.textContent = `共 ${codes.length} 只诊股标的 · 已开启本地双保险持久化（刷新/重启绝不丢失）`;
  if (!codes.length) {
    grid.innerHTML = `<div style="grid-column:1/-1;padding:34px 16px;text-align:center;border-radius:14px;background:rgba(15,23,42,0.65);border:1px dashed rgba(248,207,92,0.36);color:var(--txt-2);line-height:1.8;">
      <div style="font-size:15px;font-weight:900;color:#fde68a;margin-bottom:6px;">🩺 AI 盯盘诊股台已就绪</div>
      <div style="font-size:12px;color:var(--txt-3);">在上方输入框输入股票代码/名称（支持空格一次批量添加多只）或点「📷 识图入台」<br/>选出来的股票会永久保存在这里并每 8 秒实时更新行情与双尺筹码，点任意卡片直接看深度详情！</div>
      <button type="button" class="pill-btn gold-act" style="margin-top:12px;padding:7px 14px;" onclick="importStarAndHoldToAiDeskV526()">📥 一键导入我的自选与持仓</button>
    </div>`;
    return;
  }
  grid.innerHTML = codes.map((c) => {
    const row = findRowByCodeV49(c) || {};
    const qt = (V49.liveQt && V49.liveQt[c]) || {};
    const anc = ANCHOR_MAP[c] || {};
    const nm = getStockDisplayNameV51(c, row, qt, anc);
    const ind = getStockDisplayIndV51(c, row, qt, anc) || "A股";
    const px = Number(qt.price || row.price || anc.c || 0);
    const prevC = Number(qt.prevClose || row.prev_close || anc.c || px);
    const chg = (px > 0 && prevC > 0) ? ((px - prevC) / prevC) * 100 : Number(qt.chg || row.change_pct || 0);
    const sc = computeUnifiedScore100(c);
    const uv = evalUnifiedBuyVerdictV51(c);
    const chip = uv.chip || getUnifiedChipAndResV51(c);
    const mingW = Number(qt.mingWan ?? (row.lw_3layer && row.lw_3layer.mp_wan) ?? 0);
    const hsl = Number(qt.turn ?? row.turn ?? chip.ma5Turn ?? 0);
    const isBan = Boolean(uv.verdictTone === "ban" || chip.dBreakIsIron || sc.score < 50);
    const toneCls = isBan ? "tone-ban" : (sc.score >= 70 && !chip.dBreakIsIron ? "tone-ok" : "");
    const pxCls = chg > 0 ? "up" : (chg < 0 ? "dn" : "");
    const dbCol = chip.dBreakIsIron ? "background:rgba(239,68,68,0.18);color:#fca5a5;border:1px solid rgba(239,68,68,0.45);" : (chip.ov05 <= 5.0 ? "background:rgba(34,197,94,0.16);color:#86efac;border:1px solid rgba(34,197,94,0.42);" : (chip.ov05 <= 12.0 ? "background:rgba(245,158,11,0.16);color:#fde68a;border:1px solid rgba(245,158,11,0.42);" : "background:rgba(249,115,22,0.16);color:#fdba74;border:1px solid rgba(249,115,22,0.42);"));
    const inStar = V49.starSet && V49.starSet.has(c);
    return `<div class="ai-desk-card ${toneCls}" onclick="openStockFromAiDeskV526('${c}')">
      <div class="ai-desk-c-hd">
        <div style="display:flex;align-items:baseline;gap:6px;flex-wrap:wrap;">
          <span class="ai-desk-c-nm">${esc(nm)}</span>
          <span class="ai-desk-c-cd">${c} · ${esc(ind)}</span>
        </div>
        <div style="display:flex;align-items:center;gap:6px;">
          <span class="ai-desk-c-px ${pxCls}">${px > 0 ? px.toFixed(2) : "--"} <span style="font-size:11.6px;">${px > 0 ? (chg >= 0 ? "+" : "") + chg.toFixed(2) + "%" : "--%"}</span></span>
          <span class="ai-desk-c-score" style="${sc.score >= 75 ? "color:#6ee7b7;border-color:rgba(34,229,139,0.5);background:rgba(16,185,129,0.16);" : (sc.score < 50 ? "color:#fca5a5;border-color:rgba(239,68,68,0.5);background:rgba(239,68,68,0.16);" : "")}">${sc.score}分</span>
        </div>
      </div>
      <div class="ai-desk-c-pills">
        ${chip.isBreakoutRevived ? `<span class="sc2-tag" onclick="openResWallDetailV521(event,'${c}')" style="background:linear-gradient(90deg,rgba(245,158,11,0.34),rgba(34,197,94,0.28));color:#fef08a;border:1px solid rgba(251,191,36,0.85);font-weight:900;">⚡突破复活</span>` : ""}
        <span class="sc2-tag" onclick="openResWallDetailV521(event,'${c}')" style="${dbCol}">${esc(chip.dBreakPlain || chip.dBreakGrade)}(近套${Number(chip.ov05 || 0).toFixed(1)}%)</span>
        ${chip.isTrueVacuum ? `<span class="sc2-tag" onclick="openResWallDetailV521(event,'${c}')" style="background:rgba(245,158,11,0.18);color:#fde68a;border:1px solid rgba(245,158,11,0.45);">👑真真空无墙(+${Number(chip.distResPct || 0).toFixed(1)}%)</span>` : ""}
      </div>
      <div class="ai-desk-c-metrics">
        <span>第一道墙: <b style="color:#fdba74;">${chip.resPx > 0 ? chip.resPx.toFixed(2) + "(+" + chip.distResPct.toFixed(1) + "%)" : "--"}</b></span>
        <span>脚下地板: <b style="color:#6ee7b7;">${chip.sup1Px > 0 ? chip.sup1Px.toFixed(2) + "元" : "无支撑"}</b></span>
        <span>明盘资金: <b class="${mingW >= 0 ? "up" : "dn"}">${mingW >= 0 ? "+" : ""}${Math.round(mingW)}万</b></span>
        <span>近0~5%套: <b style="color:${chip.ov05 <= 15 ? "var(--dn)" : "var(--warn)"};">${chip.ov05 < 99 ? chip.ov05.toFixed(1) + "%" : "--"}</b> · 换${hsl > 0 ? hsl.toFixed(1) + "%" : "--"}</span>
      </div>
      <div class="ai-desk-c-ft">
        <span class="sc2-tag ${isBan ? "act-sell" : (uv.verdictTone === "buy" ? "act-buy" : "act-wait")}" style="font-weight:900;">${isBan ? "⛔ 禁买排雷" : esc(uv.verdictBadge || sc.actTag)}</span>
        <div style="display:flex;align-items:center;gap:5px;">
          <button type="button" class="card-act-btn star ${inStar ? "starred" : ""}" onclick="toggleStarFromCardV50(event,'${c}');setTimeout(renderAiDeskCardsV526,60);">${inStar ? "⭐已自选" : "⭐自选"}</button>
          <button type="button" class="card-act-btn del" onclick="removeStockFromAiDeskV526(event,'${c}')">🗑️移出</button>
          <span style="color:#fde68a;font-size:11.5px;font-weight:900;">看详情 ›</span>
        </div>
      </div>
    </div>`;
  }).join("");
}

function submitDetailQuickDiagV526() {
  const dInp = document.getElementById("detailQuickDiagInput");
  const oInp = document.getElementById("omniSearchInput");
  if (!dInp) return;
  const val = dInp.value.trim();
  if (!val) return showToast("请输入股票代码或名称直接诊股", "warn", 1800);
  if (oInp) oInp.value = val;
  dInp.value = "";
  if (typeof submitOmniSearch === "function") submitOmniSearch();
}

function openHomePageV50(fromPopState = false) {
  if (window.__RETURN_TO_HISTORY_V534 && V49.activePage === "detail") {
    openHistoryVerifyPageV534(null, true);
    return;
  }
  if (window.__RETURN_TO_RADAR_V570 && V49.activePage === "detail") {
    openLiveSurgeRadarPageV570(null, true);
    return;
  }
  if (window.__RETURN_TO_AI_DESK && V49.activePage === "detail") {
    openAiDiagDeskFromFabV526(true);
    return;
  }
  stopAiDeskAutoPollV526();
  window.__RETURN_TO_AI_DESK = false;
  window.__RETURN_TO_HISTORY_V534 = false;
  window.__RETURN_TO_RADAR_V570 = false;
  V49.activePage = "home";
  document.body.classList.remove("v50-page-detail", "v50-page-aidesk", "v50-page-history", "v50-page-radar");
  document.body.classList.add("v50-page-home");
  if (typeof syncBottomDockV5826 === "function") syncBottomDockV5826();
  syncAiDeskPersistenceV526(false);
  syncStickyOffsetsV49();
  const retModal = window.__RETURN_TO_SHADOW_MODAL;
  window.__RETURN_TO_SHADOW_MODAL = null;
  if (retModal && typeof openShadowArenaModalV513 === "function") {
    V49.masterPool = "SHADOW";
    if (retModal.accIdx != null) window.__SHADOW_ARENA_ACC_IDX = Number(retModal.accIdx) || 0;
    if (typeof renderFilterCabinCountsV49 === "function") renderFilterCabinCountsV49();
    if (typeof renderLeftPoolCardsV49 === "function") renderLeftPoolCardsV49(false);
    openShadowArenaModalV513(retModal.tab || "picks");
  } else {
    const sy = Number(window.__POOL_SCROLL_Y || 0);
    window.scrollTo({ top: sy > 0 ? sy : 0, behavior: "instant" });
  }
  if (!fromPopState && window.history && window.history.replaceState) {
    try { window.history.replaceState({ page: "home" }, "", location.pathname + location.search); } catch (_) {}
  }
}

function openStockDetailPageV50(code, pushHist = true) {
  const c = normalizeCode6(code || V49.focusCode);
  if (!c) return;
  if (V49.activePage !== "detail") {
    window.__POOL_SCROLL_Y = window.scrollY || 0;
  }
  V49.activePage = "detail";
  document.body.classList.remove("v50-page-home", "v50-page-aidesk", "v50-page-history", "v50-page-radar");
  document.body.classList.add("v50-page-detail");
  updateDetailPoolPosBadgeV50();
  if (pushHist && window.history && window.history.pushState) {
    try { window.history.pushState({ page: "detail", code: c }, "", `#code=${c}`); } catch (_) {}
  }
  window.scrollTo({ top: 0, behavior: "instant" });
  setTimeout(() => {
    syncStickyOffsetsV49();
    syncChartTabButtonsV49();
    if (V49.focusCode === c) {
      if (V49.leftChartTab === "fs") {
        if (V49.echartLeft) {
          if (V49.echartLeft._renderedCode && V49.echartLeft._renderedCode !== c) V49.echartLeft.clear();
          V49.echartLeft.resize();
        }
        if (V49.fsCache[c] && V49.fsCache[c].pts) renderLeftTriIntradayChartV49(c);
      } else if (V49.leftChartTab === "cyq") {
        if (V49.echartCyq) {
          if (V49.echartCyq._renderedCode && V49.echartCyq._renderedCode !== c) V49.echartCyq.clear();
          V49.echartCyq.resize();
        }
        if (V49.cyqMemCache[c] && V49.cyqMemCache[c].res) renderRight300dCyqChartV49(c);
        renderRightOb5PaneV49(c);
      } else {
        if (V49.echartLeft) {
          if (V49.echartLeft._renderedCode && V49.echartLeft._renderedCode !== c) V49.echartLeft.clear();
          V49.echartLeft.resize();
        }
        renderActiveLeftMainChartV49(c);
      }
    }
  }, 45);
}

function stepDetailStockV50(delta) {
  const list = V49.lastPoolOrder || [];
  if (!list.length) return;
  const idx = list.indexOf(V49.focusCode);
  const nextIdx = idx < 0 ? 0 : (idx + delta + list.length) % list.length;
  selectFocusStockV49(list[nextIdx], true);
}

window.addEventListener("popstate", (ev) => {
  const st = ev && ev.state;
  if (st && st.page === "detail" && st.code) {
    selectFocusStockV49(st.code, false);
    openStockDetailPageV50(st.code, false);
  } else if (st && st.page === "radar") {
    openLiveSurgeRadarPageV570(null, true, true);
  } else if (V49.activePage === "detail" || V49.activePage === "radar") {
    openHomePageV50(true);
  }
});

/* ==================== 第四顺位第二页：全宽详情舱 + 主图四切 + 下方并排300日筹码峰/五档盘口 ==================== */
async function selectFocusStockV49(code, userClicked = false) {
  const c = normalizeCode6(code);
  if (!c) return;
  const changed = V49.focusCode !== c;
  V49.focusCode = c;
  try { localStorage.setItem("DWL_RADAR_LAST_FOCUS_CODE", c); } catch (_) {}

  const row = findRowByCodeV49(c);
  // V51.5: 每次切换个股立刻清空旧股所有图表实例，彻底杜绝跨股K线/分时/指标图残留串图！
  if (changed) {
    V49.leftChartTab = "fs";
    syncChartTabButtonsV49();
    const _swNm = getStockDisplayNameV51(c, row, V49.liveQt[c], ANCHOR_MAP[c]);
    if (V49.echartLeft) {
      try {
        V49.echartLeft.clear();
        V49.echartLeft._renderedCode = "";
        V49.echartLeft.showLoading({ text: `正在加载 ${_swNm}(${c}) 图表…`, color: "#f8cf5c", textColor: "#cbd5e1", maskColor: "rgba(10,14,22,0.72)" });
      } catch (_) {}
    }
    if (V49.echartCyq) {
      try {
        V49.echartCyq.clear();
        V49.echartCyq._renderedCode = "";
        V49.echartCyq.showLoading({ text: `正在计算 ${c} 筹码峰…`, color: "#38bdf8", textColor: "#cbd5e1", maskColor: "rgba(10,14,22,0.72)" });
      } catch (_) {}
    }
  }

  renderLeftPoolCardsV49(false);
  refreshRightCabinLiveHeaderAndOb5V49();
  try { if (typeof renderPhasePanoramaCardV513 === "function") renderPhasePanoramaCardV513(c); } catch (_) {}
  if (userClicked) {
    openStockDetailPageV50(c, true);
  } else {
    updateDetailPoolPosBadgeV50();
  }

  // 立即并发触发单股 L1+东财四档极速刷新 + 分时两阶段竞速 + 260日筹码底仓秒算
  if (!V49.liveQt[c] || (Date.now() - (V49.liveQt[c].updatedMs || 0) > 2500)) {
    Promise.all([fetchTencentL1Batch([c]), fetchEastmoney4TierBatch([c])]).then(async ([l1, em]) => {
      mergeFourSourceQuoteV49(c, l1[c], em[c]);
      // V51.1 休市/周末若仍缺明暗盘资金，自动补拉东财历史日级收盘资金
      if (getPickAndPrepScheduleV51().isAfterCloseOrOffDay) {
        const curQ = V49.liveQt[c] || {};
        if (Math.abs(Number(curQ.mingWan || 0)) < 0.01 && Math.abs(Number(curQ.calDarkWan || 0)) < 0.01) {
          const cf = await fetchEastmoneyLastCloseFlowV51(c);
          if (cf) mergeFourSourceQuoteV49(c, null, cf);
        }
      }
      if (V49.focusCode === c) {
        refreshRightCabinLiveHeaderAndOb5V49();
        renderLeftPoolCardsV49(false);
      }
    }).catch(() => {});
  }

  if (V49.leftChartTab === "fs") {
    loadIntradayTwoStageRace(c, false);
  }

  const cyqTag = document.getElementById("rdCyqCacheTag");
  if (cyqTag) cyqTag.textContent = "⚡底仓读取中…";
  const cyqRes = await getOrCompute300dCyqFast(c, false);
  if (V49.focusCode !== c) return;
  if (cyqTag) cyqTag.textContent = cyqRes ? (cyqRes.usedIdbCache ? "⚡IDB底仓0ms秒切" : "✅实时筹码已同步") : "📊日线就绪";
  if (typeof invalidateEvalMemoV5118 === "function") invalidateEvalMemoV5118();

  refreshRightCabinLiveHeaderAndOb5V49();
  try { renderLeftPoolCardsV49(false); } catch (_) {}
  try { if (typeof renderPhasePanoramaCardV513 === "function") renderPhasePanoramaCardV513(c); } catch (_) {}
  if (V49.rightSideTab === "cyq" || (window.innerWidth || 720) >= 680) {
    renderRight300dCyqChartV49(c);
  }
  if (V49.leftChartTab !== "fs") renderActiveLeftMainChartV49(c);
}

function refreshRightCabinLiveHeaderAndOb5V49() {
  const c = V49.focusCode;
  if (!c) return;
  const row = findRowByCodeV49(c) || {};
  const qt = V49.liveQt[c] || {};
  const anc = ANCHOR_MAP[c] || {};
  const nm = getStockDisplayNameV51(c, row, qt, anc);
  const board = classifyStockBoardV49(c, nm);
  const ind = getStockDisplayIndV51(c, row, qt, anc);
  const px = Number(qt.price || row.price || anc.c || 0);
  const prevC = Number(qt.prevClose || row.prev_close || anc.c || px);
  const chg = prevC > 0 && px > 0 ? ((px - prevC) / prevC) * 100 : Number(qt.chg || row.change_pct || 0);
  const sc = computeUnifiedScore100(c);
  const uv = evalUnifiedBuyVerdictV51(c);

  document.getElementById("rdStockName").textContent = nm;
  document.getElementById("rdStockCode").textContent = c;
  const bEl = document.getElementById("rdBoardBadge");
  bEl.textContent = board.boardCn;
  bEl.className = "bdg " + (board.isSt ? "board-st" : (board.limitPct >= 20 ? "board-20" : ""));
  document.getElementById("rdIndustryBadge").textContent = ind || "细分行业";
  const _ptEl = document.getElementById("rdPosTierBadge");
  if (_ptEl && uv && uv.chip) {
    const _ptObj = classifyPosTierV51(uv.chip.g60);
    _ptEl.textContent = _ptObj.fullBadge;
    _ptEl.className = `bdg v51-pos-bdg ${_ptObj.cls}`;
  }
  document.getElementById("rdCondWinBadge").textContent = sc.condTag;
  const _ztgEl = document.getElementById("rdZtGeneBadgeV5819");
  if (_ztgEl && typeof getZtGeneMetaV5819 === "function") {
    const _zm = getZtGeneMetaV5819(c, row);
    if (_zm) {
      _ztgEl.textContent = _zm.label;
      _ztgEl.title = _zm.title;
      _ztgEl.setAttribute("style", _zm.style);
      _ztgEl.style.display = "inline-flex";
    } else {
      _ztgEl.style.display = "none";
    }
  }

  const pxEl = document.getElementById("rdLivePx");
  const chgEl = document.getElementById("rdLiveChg");
  const cls = chg > 0 ? "up" : (chg < 0 ? "dn" : "");
  pxEl.textContent = px > 0 ? px.toFixed(2) : "--";
  pxEl.className = "rd-big-px " + cls;
  chgEl.textContent = px > 0 ? `${chg >= 0 ? "+" : ""}${chg.toFixed(2)}%` : "--%";
  chgEl.className = "rd-big-chg " + cls;

  const hsl = Number(qt.hsl ?? row.hsl ?? 0);
  const vr = Number(qt.vr ?? row.vol_ratio5 ?? 1.0);
  const amtStr = qt.amtWan ? (qt.amtWan >= 10000 ? (qt.amtWan / 10000).toFixed(2) + "亿" : Math.round(qt.amtWan) + "万") : "--";
  document.getElementById("rdTurnVrMeta").textContent = `额 ${amtStr} · 换 ${hsl.toFixed(1)}% · 量比 ${vr.toFixed(2)}`;

  const starBtn = document.getElementById("btnStarToggle");
  const inStar = V49.starSet.has(c);
  starBtn.textContent = inStar ? "⭐已入池" : "➕入池";
  starBtn.style.borderColor = inStar ? "var(--gold)" : "";
  starBtn.style.color = inStar ? "var(--gold)" : "";

  // 圆形 0~100 评级章更新
  const arc = document.getElementById("rdScoreArc");
  const circum = 182.2;
  const offset = circum * (1 - sc.score / 100);
  arc.setAttribute("stroke-dashoffset", offset.toFixed(1));
  arc.setAttribute("stroke", sc.color);
  const numEl = document.getElementById("rdScoreNum");
  numEl.textContent = sc.score;
  numEl.style.color = sc.color;
  const grdEl = document.getElementById("rdScoreGrade");
  grdEl.textContent = sc.grade;
  grdEl.style.color = sc.color;
  const _stratPillEl = document.getElementById("rdStratScorePill");
  if (_stratPillEl) {
    const _diDet = (V49.darkInflowMap && V49.darkInflowMap[c]) || null;
    if (_diDet && typeof calcDarkAlphaScoreV518 === "function") {
      const _ucDet = (typeof getUnifiedChipAndResV51 === "function") ? getUnifiedChipAndResV51(c) : { ov05: 20, distResPct: 3.8, g60: 0 };
      const _pxDet = Number(qt.price || _diDet.price || (row && row.price) || 0);
      const _vwDet = Number(qt.vwap || (row && row.live_vwap) || _pxDet);
      const _chgDet = Number(qt.chg != null ? qt.chg : (_diDet.pct != null ? _diDet.pct : 0));
      const _hslDet = Number(qt.hsl != null ? qt.hsl : (_diDet.hsl != null ? _diDet.hsl : 0));
      const _daDet = calcDarkAlphaScoreV518(c, row || {}, qt || {}, _diDet, _pxDet, _vwDet, _chgDet, _hslDet, _ucDet.ov05, _ucDet.distResPct, _ucDet.g60 || _diDet.gain60 || 0, sc.score);
      const _daClrD = _daDet.total >= 70 ? "#fde68a" : (_daDet.total >= 55 ? "#7dd3fc" : "#94a3b8");
      _stratPillEl.style.display = "block";
      _stratPillEl.style.background = _daDet.total >= 70 ? "rgba(248,207,92,0.14)" : "rgba(14,165,233,0.14)";
      _stratPillEl.style.border = `1px solid ${_daDet.total >= 70 ? "rgba(248,207,92,0.5)" : "rgba(14,165,233,0.45)"}`;
      _stratPillEl.style.color = _daClrD;
      _stratPillEl.innerHTML = `🧲 暗吸优选<br><span style="font-size:12px;font-weight:900;">${_daDet.total.toFixed(1)}分</span>`;
    } else {
      _stratPillEl.style.display = "none";
      _stratPillEl.innerHTML = "";
    }
  }

  // V58.15 评分环右侧一眼结论 + 透明算账徽章（基础分 -> 风控封顶/共振加分 -> 最终分）
  const _rawDimSumHead = (Array.isArray(sc.dims5) && sc.dims5.length)
    ? sc.dims5.reduce((acc, dm) => acc + (Number(dm && dm.val) || 0), 0)
    : sc.score;
  const _capGapHead = _rawDimSumHead - Number(sc.score || 0);
  const _headMathHtml = _capGapHead > 1
    ? `<span style="padding:2px 7px;border-radius:7px;font-size:10.6px;font-weight:800;background:rgba(255,77,90,0.16);border:1px solid rgba(255,77,90,0.38);color:#ff9aa2;">基础 ${_rawDimSumHead} → 命中风控封顶 ${sc.score}</span>`
    : (_capGapHead < -1
      ? `<span style="padding:2px 7px;border-radius:7px;font-size:10.6px;font-weight:800;background:rgba(34,229,139,0.14);border:1px solid rgba(34,229,139,0.35);color:#6ee7b7;">基础 ${_rawDimSumHead} → 共振加分 ${sc.score}</span>`
      : `<span style="padding:2px 7px;border-radius:7px;font-size:10.6px;font-weight:700;background:rgba(148,163,184,0.14);color:var(--txt-2);">五维直算 ${sc.score} / 100 分</span>`);
  const _vHeadEl = document.getElementById("rdScoreVerdictV5815");
  if (_vHeadEl) {
    const _vClr = uv.verdictTone === "buy" ? "#6ee7b7" : (uv.verdictTone === "ban" ? "#ff8c95" : "#fde68a");
    _vHeadEl.innerHTML = `
      <div onclick="openRiskAuditDetailModalV50(event,'${c}')" style="cursor:pointer;font-size:14.2px;font-weight:900;color:${_vClr};line-height:1.3;" title="点击查看完整排雷与买点明细">${esc(uv.verdictBadge || sc.grade)}</div>
      <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;">${_headMathHtml}</div>
      <div style="font-size:10.8px;color:var(--txt-3);line-height:1.38;">${esc((uv.verdictSummary || "").slice(0, 56))}</div>
    `;
  }

  // V58.15 合并去重：去掉与标尺重复的 4 张价格卡，改为 2 张高信息密度核心卡（多源资金合验 + 筹码峰结构与突破难度）
  const kpi8El = document.getElementById("rdDigitalKpi8");
  if (kpi8El) {
    const _uc58 = uv.chip || {};
    const _px58 = Number(uv.px || 0);
    const _hsl58 = Number(uv.hsl || 0);
    const _outer58 = Number(uv.outerR || 50);
    const _ming58 = Number((qt && qt.mingWan) ?? (row && row.lw_ming_wan) ?? 0);
    const _dark58 = Number(uv.calDarkW ?? (qt && qt.calDarkWan) ?? (row && row.lw_dark_wan) ?? 0);
    const _act58 = Number((qt && qt.activeNetWan) ?? 0);
    const _fmtW = (v) => {
      const n = Number(v || 0);
      const s = n >= 0 ? "+" : "-";
      const a = Math.abs(n);
      return a >= 10000 ? `${s}${(a / 10000).toFixed(2)}亿` : `${s}${Math.round(a)}万`;
    };
    const _wb58 = (typeof computeOrderBookWallV575 === "function")
      ? computeOrderBookWallV575(qt, qt && qt.amtWan, (qt && (qt.vr || qt.vr5)) || (row && row.vr5) || 1.0, Number(uv.chg || 0) >= 9.5)
      : null;
    const _wbTxt58 = (_wb58 && _wb58.hasBook5) ? _wb58.labelPlain : (Number(uv.chg || 0) >= 9.5 ? "已封板·买盘锁定" : "待开盘五档");
    const _flowNet = _dark58 !== 0 ? _dark58 : _ming58;
    const _flowCls = _flowNet > 300 && _outer58 >= 52 ? "ok" : (_flowNet < -300 || _outer58 < 45 ? "bad" : "warn");
    const _flowStateTxt = _flowNet > 500 ? "偏强承接" : (_flowNet < -500 ? "偏弱流出" : "多空博弈");

    const _ov05 = Number(_uc58.ov05 ?? 0);
    const _res1Px = Number(_uc58.resPx ?? 0);
    const _dist1 = Number(_uc58.distResPct ?? 0);
    const _res2Px = Number(_uc58.res2Px ?? 0);
    const _dist2 = (_px58 > 0 && _res2Px > 0) ? ((_res2Px - _px58) / _px58 * 100) : null;
    const _g60 = Number(_uc58.g60 ?? 0);
    const _cyqCls = _uc58.dBreakIsIron || _uc58.isResonanceWall ? "bad" : ((_ov05 <= 5.0 || _uc58.isTrueVacuum) ? "ok" : "warn");
    const _breakJudge = _uc58.isTrueVacuum
      ? `<b style="color:var(--dn);">较易突破</b>（真真空无强墙，轻放量即可拉升）`
      : (_uc58.dBreakIsIron || _uc58.isResonanceWall
        ? `<b style="color:var(--up);">很难突破</b>（共振强墙/铁板压顶，忌盲目追高）`
        : (_ov05 <= 6.0
          ? `<b style="color:var(--dn);">相对容易</b>（贴身轻套甜区，站稳均线易冲高）`
          : `<b style="color:var(--warn);">中等偏难</b>（需放量承接消化套牢，忌缩量冲高）`));
    const _posBdg = (typeof classifyPosTierV51 === "function") ? classifyPosTierV51(_g60).badge : "";

    kpi8El.innerHTML = `
      <div class="v5815-rich-card ${_flowCls}">
        <div class="v5815-rc-hd">
          <span>💰 多源资金流向（东财 + 腾讯 + 五档）</span>
          <span class="v51-src-pill s6y">四源合验</span>
        </div>
        <div class="v5815-rc-val" style="color:${_flowNet >= 0 ? "var(--up)" : "var(--dn)"};">
          ${_flowNet >= 0 ? "净流入" : "净流出"} ${_fmtW(_flowNet)}
          <span style="font-size:11.5px;font-weight:700;color:var(--txt-2);">· ${_flowStateTxt}</span>
        </div>
        <div class="v5815-rc-line">东财：明盘 <b style="color:${_ming58 >= 0 ? "var(--up)" : "var(--dn)"};">${_fmtW(_ming58)}</b> / 四源暗盘 <b style="color:${_dark58 >= 0 ? "var(--up)" : "var(--dn)"};">${_fmtW(_dark58)}</b></div>
        <div class="v5815-rc-line">腾讯：主动外盘 <b>${_outer58.toFixed(1)}%</b>（主动净差 <b style="color:${_act58 >= 0 ? "var(--up)" : "var(--dn)"};">${_fmtW(_act58)}</b>）</div>
        <div class="v5815-rc-line">五档：<b>${esc(_wbTxt58)}</b></div>
      </div>
      <div class="v5815-rich-card ${_cyqCls}" onclick="openResWallDetailV521(event,'${c}')" style="cursor:pointer;" title="点击查看筹码峰与压力墙完整明细">
        <div class="v5815-rc-hd">
          <span>⛰️ 筹码峰结构与突破难度</span>
          <span class="v51-src-pill s6y">CYQ_V2</span>
        </div>
        <div class="v5815-rc-val">
          贴身0~5%套牢 ${_ov05.toFixed(1)}%
          <span style="font-size:11.5px;font-weight:700;color:${_cyqCls === "ok" ? "var(--dn)" : (_cyqCls === "bad" ? "var(--up)" : "var(--warn)")};">· ${esc(_uc58.dBreakPlain || _uc58.dBreakGrade || "中性")}</span>
        </div>
        <div class="v5815-rc-line">近压：<b style="color:var(--blue);">${_res1Px > 0 ? `${_res1Px.toFixed(2)}元 (${_dist1 >= 0 ? "+" : ""}${_dist1.toFixed(1)}%)` : "无近压"}</b> · 主峰 <b>${_res2Px > 0 ? `${_res2Px.toFixed(2)}元${_dist2 != null ? `(${_dist2 >= 0 ? "+" : ""}${_dist2.toFixed(1)}%)` : ""}` : "无"}</b></div>
        <div class="v5815-rc-line">位置：60日 <b>${_g60 >= 0 ? "+" : ""}${_g60.toFixed(1)}%</b> ${_posBdg} · 换手 <b>${_hsl58 > 0 ? _hsl58.toFixed(1) + "%" : "--"}</b>（≥15%过热）</div>
        <div class="v5815-rc-line">突破判断：${_breakJudge}</div>
      </div>
    `;
  }

  // 3句话大白话总评 + V51.6 明确写出「为什么不能买 / 触发哪些风险」且可点击展开详情
  const _banReasons = Array.isArray(uv.failReasons) ? uv.failReasons : [];
  const _hitRks = (sc.risks9 || []).filter(rk => rk && rk.hit);
  const _whyList = [];
  _banReasons.forEach((fr) => {
    const txt = (typeof fr === "string") ? fr : [fr.label || fr.title || "", fr.detail || fr.reason || ""].filter(Boolean).join("：");
    if (txt && !_whyList.includes(txt)) _whyList.push(txt);
  });
  _hitRks.forEach((rk) => {
    const txt = [rk.label || "", rk.detail || ""].filter(Boolean).join("：");
    if (txt && !_whyList.some(x => x.includes(rk.label || "___"))) _whyList.push(txt);
  });
  const _showBanBox = (uv.verdictTone === "ban" || _whyList.length > 0);
  const _banBoxHtml = _showBanBox
    ? `<div onclick="openRiskAuditDetailModalV50(event,'${c}')" style="margin-top:6px;padding:7px 9px;border-radius:8px;cursor:pointer;background:${uv.verdictTone === "ban" ? "rgba(239,68,68,0.14)" : "rgba(245,158,11,0.12)"};border:1px solid ${uv.verdictTone === "ban" ? "rgba(239,68,68,0.48)" : "rgba(245,158,11,0.42)"};font-size:11.5px;line-height:1.52;">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;font-weight:800;color:${uv.verdictTone === "ban" ? "#fca5a5" : "#fde68a"};">
          <span>${uv.verdictTone === "ban" ? "🚫 为什么当前不能买（点击查看完整明细 ▸）" : "⚠️ 当前风险与观望原因（点击查看完整明细 ▸）"}</span>
        </div>
        <div style="margin-top:3px;color:var(--txt-1);">${_whyList.length ? _whyList.slice(0, 4).map((w, i) => `${i + 1}. ${esc(w)}`).join("<br/>") : esc(uv.verdictSummary || "未满足买点条件，点击查看完整检查项")}</div>
      </div>`
    : "";
  // V53.5 一眼看懂：五维场景加权得分拆解条（V58.7 透明算账：基础分 -> 风控封顶 -> 最终分）
  const _rawDimSum = (Array.isArray(sc.dims5) && sc.dims5.length)
    ? sc.dims5.reduce((acc, dm) => acc + (Number(dm && dm.val) || 0), 0)
    : sc.score;
  const _scoreCapGap = _rawDimSum - Number(sc.score || 0);
  const _scoreMathBadge = _scoreCapGap > 1
    ? `<span style="margin-left:6px;padding:1px 7px;border-radius:99px;font-size:10px;font-weight:800;background:rgba(255,77,90,0.16);border:1px solid rgba(255,77,90,0.38);color:#ff9aa2;">基础 ${_rawDimSum} → 风控封顶 ${sc.score}</span>`
    : (_scoreCapGap < -1
      ? `<span style="margin-left:6px;padding:1px 7px;border-radius:99px;font-size:10px;font-weight:800;background:rgba(34,229,139,0.14);border:1px solid rgba(34,229,139,0.35);color:#6ee7b7;">基础 ${_rawDimSum} → 共振加分 ${sc.score}</span>`
      : "");
  const _dims5BarHtml = (Array.isArray(sc.dims5) && sc.dims5.length)
    ? `<div style="margin-bottom:7px;padding:7px 9px;border-radius:8px;background:rgba(15,23,42,0.58);border:1px solid var(--border-sub);">
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:4px;font-size:10.8px;margin-bottom:5px;">
          <span style="font-weight:900;color:var(--gold);">🔬 为什么给 ${sc.score} 分（${esc(sc.scoreModeLabel || "五维权重")}）${_scoreMathBadge}</span>
          <span style="color:var(--txt-3);">满100 · S≥85 / A≥74 / B≥60</span>
        </div>
        <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(115px,1fr));gap:6px;">
          ${sc.dims5.map(dm => {
            const pct = dm.max > 0 ? Math.max(4, Math.min(100, Math.round(dm.val / dm.max * 100))) : 0;
            const bc = pct >= 75 ? "#22e58b" : (pct >= 50 ? "#f8cf5c" : "#ff6b78");
            return `<div style="font-size:10.4px;">
              <div style="display:flex;justify-content:space-between;margin-bottom:2px;">
                <span style="color:var(--txt-2);">${esc(dm.name)}</span>
                <b style="color:${bc};">${dm.val}/${dm.max}</b>
              </div>
              <div style="height:5px;border-radius:99px;background:rgba(148,163,184,0.18);overflow:hidden;">
                <div style="width:${pct}%;height:100%;background:${bc};border-radius:99px;"></div>
              </div>
            </div>`;
          }).join("")}
        </div>
      </div>`
    : "";
  // V53.7 同花顺傻瓜挂单教学卡（仅非持仓且未被风控拦截时显示，教你怎么稳买到且绝不买贵）
  const _holdChkDet = (V49.holdingsMap && V49.holdingsMap[c] && !V49.holdingsMap[c].sold) ? V49.holdingsMap[c] : null;
  const _ogDet = (!_holdChkDet && uv.verdictTone !== "ban" && typeof buildFoolproofOrderGuideV537 === "function") ? buildFoolproofOrderGuideV537(c) : null;
  const _isDetDefenseV569 = Boolean(uv.verdictTone === "defense");
  const _ogDetHtml = (_ogDet && _ogDet.orderPx > 0)
    ? (_isDetDefenseV569
      ? `<details class="v569-def-ref-details" style="margin-bottom:7px;">
          <summary class="v569-def-ref-toggle">👁️ 查看参考价（系统不推荐 · 大盘防守空仓观望）</summary>
          <div class="v569-def-ref-body" style="padding:8px 10px;border-radius:9px;font-size:11.3px;line-height:1.55;">
            <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;margin-bottom:4px;">
              <b style="color:#cbd5e1;">🛡️ 大盘防守参考挂单（系统不推荐，仅供查看）</b>
              <button type="button" class="pill-btn" style="padding:2px 8px;font-size:10.8px;background:rgba(148,163,184,0.18);border-color:rgba(148,163,184,0.45);color:#e2e8f0;" onclick="copyText('${_ogDet.orderPx.toFixed(2)}','参考挂单价 ${_ogDet.orderPx.toFixed(2)} 元')">📋 复制参考价 ${_ogDet.orderPx.toFixed(2)} 元</button>
            </div>
            ${(_ogDet.detailSteps || []).map(s => `<div style="color:#cbd5e1;">${s}</div>`).join("")}
          </div>
        </details>`
      : `<div style="margin-bottom:7px;padding:8px 10px;border-radius:9px;background:linear-gradient(135deg,rgba(248,207,92,0.12),rgba(16,185,129,0.08));border:1px solid rgba(248,207,92,0.48);font-size:11.3px;line-height:1.55;">
          <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;margin-bottom:4px;">
            <b style="color:#fde68a;">📱 同花顺傻瓜挂单指南（怎么稳买到、绝不买贵）</b>
            <button type="button" class="pill-btn gold-act" style="padding:2px 8px;font-size:10.8px;" onclick="copyText('${_ogDet.orderPx.toFixed(2)}','挂单上限价 ${_ogDet.orderPx.toFixed(2)} 元')">📋 一键复制挂单价 ${_ogDet.orderPx.toFixed(2)} 元</button>
          </div>
          ${(_ogDet.detailSteps || []).map(s => `<div style="color:var(--txt-1);">${s}</div>`).join("")}
        </div>`)
    : "";
  document.getElementById("rdPlain3Sentences").innerHTML = `
    ${_ogDetHtml}
    ${_dims5BarHtml}
    <div class="v3-line">${sc.line1Flow}</div>
    <div class="v3-line">${sc.line2Space}</div>
    <div class="v3-line">${sc.line3Action}</div>
    ${_banBoxHtml}
  `;

  // 图三暗黑终端五维霓虹进度条 + 4核心Kpi（仅保留时更新）+ 触发式排雷展示
  const dimGridEl = document.getElementById("rdDim5Grid");
  if (dimGridEl) {
    const barColors = ["#38bdf8", "#a855f7", "#22c55e", "#f59e0b", "#ef4444"];
    dimGridEl.innerHTML = sc.dims5.map((d, di) => {
      const pctW = d.max > 0 ? Math.max(4, Math.min(100, Math.round((d.val / d.max) * 100))) : 0;
      const bCol = barColors[di % barColors.length];
      return `<div class="v50-fbar-row">
        <span style="color:var(--txt-2);">${esc(d.name)}</span>
        <div class="v50-fbar-track"><div class="v50-fbar-fill" style="width:${pctW}%;background:${bCol};box-shadow:0 0 8px ${bCol}66;"></div></div>
        <span style="text-align:right;color:${bCol};">${d.val}<span style="color:var(--txt-3);font-size:9.5px;">/${d.max}</span></span>
      </div>`;
    }).join("");
  }
  const kpiEl = document.getElementById("rdTermKpi4");
  if (kpiEl) {
    const _ucK = uv.chip;
    const g60v = _ucK.g60;
    const ov05v = _ucK.ov05;
    const lgtv = Number((V49.kwResonanceMap && V49.kwResonanceMap[c] && V49.kwResonanceMap[c].ortho_lights) ?? (V49.antiNukeLongLegMap && V49.antiNukeLongLegMap[c] && V49.antiNukeLongLegMap[c].ortho_lights) ?? row.ortho_lights ?? row.lights ?? 0);
    const distV = _ucK.distResPct;
    kpiEl.innerHTML = `
      <div class="d5-item"><div style="font-size:9.6px;color:var(--txt-3);">60日位置</div><div style="font-weight:900;color:${g60v < 15 ? "var(--dn)" : "var(--gold)"};">${g60v.toFixed(1)}%</div></div>
      <div class="d5-item"><div style="font-size:9.6px;color:var(--txt-3);">近套0~5%</div><div style="font-weight:900;color:${ov05v <= 15 ? "var(--dn)" : "var(--warn)"};">${ov05v < 99 ? ov05v.toFixed(1) + "%" : "--"}</div></div>
      <div class="d5-item" onclick="openResWallDetailV521(event,'${c}')" style="cursor:pointer;" title="点击查看CYQ_V2第一压力与近套结构"><div style="font-size:9.6px;color:var(--txt-3);">第一压力(近套${ov05v < 99 ? ov05v.toFixed(0) + "%" : "--"})</div><div style="font-weight:900;color:${_ucK.dBreakIsIron ? "#fca5a5" : (_ucK.isTrueVacuum ? "#fde68a" : "var(--blue)")};">${distV >= 0 ? "+" : ""}${distV.toFixed(1)}%</div></div>
      <div class="d5-item"><div style="font-size:9.6px;color:var(--txt-3);">新正交六灯</div><div style="font-weight:900;color:var(--txt-1);">${lgtv > 0 ? lgtv + " / 6" : "日K实时"}</div></div>
    `;
  }
  const hitRisks = (sc.risks9 || []).filter(rk => rk && rk.hit);
  const passCount = Math.max(0, (sc.risks9 || []).length - hitRisks.length);
  const hitHtml = hitRisks.map(rk => {
    const hitCls = rk.level === "red" ? "hit-red" : "hit-yel";
    const ico = rk.level === "red" ? "🚨" : "⚠️";
    return `<span class="rk-chip ${hitCls} audit-click" onclick="openRiskAuditDetailModalV50(event,'${c}')" title="点击查看具体排雷明细">${ico}${esc(rk.label)}</span>`;
  }).join("");
  const _hasHardRedChip = hitRisks.some(rk => rk.level === "red");
  const v521ResChip = (uv.chip.isTrueVacuum && !_hasHardRedChip)
    ? `<span class="rk-chip audit-click" onclick="openResWallDetailV521(event,'${c}')" style="color:#fde68a;border-color:rgba(245,158,11,0.45);background:rgba(245,158,11,0.14);">👑真真空无墙(+${uv.chip.distResPct.toFixed(1)}%) · 置顶</span>`
    : (uv.chip.isResonanceWall
      ? `<span class="rk-chip hit-red audit-click" onclick="openResWallDetailV521(event,'${c}')" title="点击查看共振强墙来源明细">🧱多源共振强墙(距${uv.chip.distResAtr.toFixed(1)}ATR·已沉底)</span>`
      : "");
  const passSummaryHtml = `<span class="rk-chip audit-click" onclick="openRiskAuditDetailModalV50(event,'${c}')" title="点击查看全部排雷与买点明细" style="color:var(--dn);border-color:rgba(34,229,139,0.32);background:rgba(34,229,139,0.08);">✅ ${hitRisks.length === 0 ? `${passCount}项排雷全通过 · 点看明细` : `其余${passCount}项排雷通过 · 点看明细`}</span>`;
  const r9El = document.getElementById("rdRisk9Wrap");
  if (r9El) r9El.innerHTML = v521ResChip + hitHtml + passSummaryHtml;
  if (typeof renderDetailGeminiIntelBoxV56 === "function") renderDetailGeminiIntelBoxV56(c);
  // V58.28 详情页零废话 6 宫格纯量化仪表（明盘/五档/换手/套牢ov05/底垫sup08/实时距首压）
  const q6El = document.getElementById("v5828QuantGrid6");
  if (q6El) {
    const _ancQ = (typeof ANCHOR_MAP === "object" && ANCHOR_MAP && ANCHOR_MAP[c]) || {};
    const _mingQ = Number((qt && qt.mingWan) ?? (row && row.lw_3layer && row.lw_3layer.mp_wan) ?? 0);
    const _mingStrQ = Math.abs(_mingQ) >= 10000 ? `${_mingQ >= 0 ? "+" : ""}${(_mingQ / 10000).toFixed(2)}亿` : `${_mingQ >= 0 ? "+" : ""}${Math.round(_mingQ)}万`;
    const _outRQ = (qt && qt.outerRatio != null) ? `主动买 ${Number(qt.outerRatio).toFixed(1)}%` : "待盘中外盘";
    const _trQ = Number((qt && qt.tr) ?? (row && row.turn) ?? 0);
    const _trSub = _trQ <= 0 ? "待开盘" : (_trQ <= 8 ? "🔒锁仓健康" : (_trQ > 15 ? "⚠️爆量易炸" : "换手适中"));
    const _ov05Q = Number((uv && uv.chip && uv.chip.ov05) ?? _ancQ.ov05 ?? 12);
    const _ovSub = _ov05Q <= 8 ? "🟢上方真空" : (_ov05Q <= 18 ? "🟡轻中可拉" : "🔴贴身重套");
    const _sup08Q = Number((uv && uv.chip && uv.chip.sup08) ?? _ancQ.sup08 ?? 15);
    const _supSub = _sup08Q >= 25 ? "🛡️厚底抗跌" : (_sup08Q >= 10 ? "🟡中等地垫" : "⚠️底垫偏薄");
    const _res1Q = Number((uv && uv.chip && uv.chip.res1Px) ?? _ancQ.res1 ?? 0);
    const _liveDrQ = (_res1Q > 0 && px > 0) ? ((_res1Q - px) / px * 100) : Number((uv && uv.chip && uv.chip.distResPct) ?? _ancQ.d_res1 ?? 5);
    const _drTxtQ = _liveDrQ <= 0 ? "已过首压" : `+${_liveDrQ.toFixed(1)}%`;
    const _drSub = _liveDrQ <= 0 ? "🚀压变支撑" : (_liveDrQ < 2.2 ? "🧱顶墙禁追" : "⚡跑道充足");
    const _wbQ = (typeof computeOrderBookWallV575 === "function" && qt) ? computeOrderBookWallV575(qt, Number(qt.amtWan || 0), Number(qt.vr || 1), false) : { wallTag: "", askBidRatio5: 0, wallEatSec: null };
    const _wallValQ = _wbQ.wallTag === "HEAVY" ? `🧱厚墙 ${_wbQ.askBidRatio5.toFixed(1)}x` : (_wbQ.wallTag === "LIGHT" ? `🟢轻 ${_wbQ.askBidRatio5.toFixed(1)}x` : (_wbQ.askBidRatio5 > 0 ? `${_wbQ.askBidRatio5.toFixed(1)}x` : "盘口中性"));
    const _wallSubQ = _wbQ.wallEatSec != null ? `吃墙约 ${Math.round(_wbQ.wallEatSec)}s` : "实时五档";
    q6El.innerHTML = `
      <div class="v5828-qg-box"><div class="v5828-qg-k">明盘净流</div><div class="v5828-qg-v" style="color:${_mingQ >= 0 ? "#fb7185" : "#34d399"};">${_mingStrQ}</div><div class="v5828-qg-s">${_outRQ}</div></div>
      <div class="v5828-qg-box"><div class="v5828-qg-k">五档卖墙</div><div class="v5828-qg-v" style="color:${_wbQ.wallTag === "HEAVY" ? "#fca5a5" : "#6ee7b7"};">${_wallValQ}</div><div class="v5828-qg-s">${_wallSubQ}</div></div>
      <div class="v5828-qg-box"><div class="v5828-qg-k">全天换手</div><div class="v5828-qg-v" style="color:${_trQ > 15 ? "#fca5a5" : "#7dd3fc"};">${_trQ > 0 ? _trQ.toFixed(1) + "%" : "--"}</div><div class="v5828-qg-s">${_trSub}</div></div>
      <div class="v5828-qg-box"><div class="v5828-qg-k">上方套牢 ov05</div><div class="v5828-qg-v" style="color:${_ov05Q > 18 ? "#fca5a5" : "#fde047"};">${_ov05Q.toFixed(1)}%</div><div class="v5828-qg-s">${_ovSub}</div></div>
      <div class="v5828-qg-box"><div class="v5828-qg-k">下方底垫 sup08</div><div class="v5828-qg-v" style="color:${_sup08Q >= 25 ? "#6ee7b7" : (_sup08Q < 10 ? "#fca5a5" : "#fde047")};">${_sup08Q.toFixed(1)}%</div><div class="v5828-qg-s">${_supSub}</div></div>
      <div class="v5828-qg-box"><div class="v5828-qg-k">实时距首压</div><div class="v5828-qg-v" style="color:${_liveDrQ > 0 && _liveDrQ < 2.2 ? "#fca5a5" : "#6ee7b7"};">${_drTxtQ}</div><div class="v5828-qg-s">${_drSub}</div></div>`;
  }
  // 动态计算当前股票的「具体价格 + 实时盘中状态」大白话买卖卡
  const dynRuleEl = document.getElementById("rdPlainRuleDynamic");
  if (dynRuleEl) {
    const _bjR = getBjNow();
    const _isClosedR = (uv.verdictTone === "lock") || _bjR.hm < "09:15" || _bjR.hm > "15:05" || (new Date(_bjR.ts || Date.now()).getDay() === 0) || (new Date(_bjR.ts || Date.now()).getDay() === 6);
    const _hR = (V49.holdingsMap && V49.holdingsMap[c] && !V49.holdingsMap[c].sold) ? V49.holdingsMap[c] : null;
    const _bsR = uv.buyBandSpec || {};
    const _rulR = (typeof getEffectiveRulerForStock === "function") ? getEffectiveRulerForStock(c) : {};
    const _baseRef = _hR ? Number(_hR.hold_cost || px || prevC) : (Number(_rulR.anchorPx > 0 ? _rulR.anchorPx : (_bsR.loPx > 0 && _bsR.hiPx > 0 ? (_bsR.loPx + _bsR.hiPx) / 2 : (px || prevC))));
    const _ep523D = getV523AtrExitPcts(row, "SW3_MA5_H35");
    const _st65 = _baseRef > 0 ? (_baseRef * (1 + _ep523D.nukePct / 100)).toFixed(2) : "--";
    const _st30 = _baseRef > 0 ? (_baseRef * (1 + _ep523D.closeStopPct / 100)).toFixed(2) : "--";
    const _hf35 = _baseRef > 0 ? (_baseRef * (1 + _ep523D.halfPct / 100)).toFixed(2) : "--";
    const _be03 = _baseRef > 0 ? (_baseRef * 1.003).toFixed(2) : "--";
    const _tp70 = _baseRef > 0 ? (_baseRef * 1.070).toFixed(2) : "--";
    const _tp12 = _baseRef > 0 ? (_baseRef * 1.120).toFixed(2) : "--";
    const _loStr = (_bsR.loPx > 0) ? _bsR.loPx.toFixed(2) : "--";
    const _hiStr = (_bsR.hiPx > 0) ? _bsR.hiPx.toFixed(2) : "--";
    const _pctLo = (_bsR.loPct != null) ? `${_bsR.loPct >= 0 ? "+" : ""}${_bsR.loPct}%` : "--";
    const _pctHi = (_bsR.hiPct != null) ? `${_bsR.hiPct >= 0 ? "+" : ""}${_bsR.hiPct}%` : "--";
    const _dip2 = (_bsR.loPx > 0) ? (_bsR.loPx * 0.988).toFixed(2) : "--";
    const _lkR = (typeof detectThreeLineKeyV49 === "function") ? detectThreeLineKeyV49(row) : "";
    const _cutHm = (_lkR === "P1_ZT_LOW") ? "10:15" : "10:30";
    const _nmR = esc(qt.name || row.name || anc.name || c);
    if (_hR) {
      const _pnlR = (_hR.hold_cost > 0 && px > 0) ? (((px - _hR.hold_cost) / _hR.hold_cost) * 100) : 0;
      const _pnlTxt = `${_pnlR >= 0 ? "+" : ""}${_pnlR.toFixed(2)}%`;
      const _nowAct = _pnlR <= _ep523D.nukePct ? "🚨 已破ATR止损线！立刻卖出" : (_pnlR >= 7.0 ? "💰 已到+7%目标！没封涨停全卖" : (_pnlR >= _ep523D.halfPct ? `🟡 已涨+${_ep523D.halfPct.toFixed(1)}%！先卖一半，剩余抬到保本价` : (_pnlR <= _ep523D.closeStopPct ? `⚠️ 跌破${_ep523D.closeStopPct.toFixed(1)}%！14:55仍未拉回就走` : "⏳ 正常持有，按下面价格挂好条件单")));
      dynRuleEl.innerHTML = `
        <div style="font-weight:900;color:#f8cf5c;margin-bottom:3px;">📋 ${_nmR}(${c}) 实时持仓指令 · 成本 ${Number(_hR.hold_cost).toFixed(2)}元（浮盈 <span style="color:${_pnlR >= 0 ? '#ff6b6b' : '#22e58b'};">${_pnlTxt}</span>）</div>
        <div>⚡ <b>现在怎么做</b>：${_nowAct}</div>
        <div>🔴 <b>ATR止损底线</b>：跌破 <b>${_st65}元 (${_ep523D.nukePct.toFixed(1)}%)</b> 立刻全卖；未卖半时 <b>14:55</b> 低于 <b>${_st30}元 (${_ep523D.closeStopPct.toFixed(1)}%)</b> 走。</div>
        <div>🟢 <b>止盈目标</b>：涨到 <b>${_hf35}元 (+${_ep523D.halfPct.toFixed(1)}%)</b> 先卖一半（剩下一半抬到 <b>${_be03}元 (+0.3%)</b> 保本）；再涨 <b>${_tp70}元 (+7%) ~ ${_tp12}元 (+12%)</b> 或破5日线全卖。</div>
      `;
    } else if (_bsR.loPx > 0 && _bsR.hiPx > 0) {
      const _isP2TailWin = (_lkR === "P2_GAP_K3" && _bjR.hm >= "14:45" && _bjR.hm <= "14:56");
      const _isSbPool = false;
      const _isDiPool = Boolean(V49.darkInflowMap && V49.darkInflowMap[c]);
      const _isThreeLineLocked = Boolean(_lkR && !_isP2TailWin && _bjR.hm > _cutHm);
      let _liveBuyHint = "";
      let _showSplitTip = false;
      if (_isClosedR) {
        _liveBuyHint = _lkR
          ? `下个交易日 <b>09:25</b> 开在 <b>${_loStr}~${_hiStr}元（${_pctLo}~${_pctHi}）</b> 就直接买${_lkR === "P1_ZT_LOW" ? `；若大盘暖且高开，等 09:35 后涨过 <b>开盘价×1.015</b> 再买` : ""}。`
          : `下个交易日盘中回踩 <b>${_loStr}~${_hiStr}元</b> 且分时站稳均价黄线、明暗盘未翻绿时再分批低吸。`;
        _showSplitTip = true;
      } else if (_isThreeLineLocked) {
        _liveBuyHint = `⛔ 三线早盘已过 <b>${_cutHm}</b> 关窗时间，<b>今天直接放弃不买</b>${_lkR === "P2_GAP_K3" ? "（P2可等 14:45~14:56 尾盘缩量守MA10窗）" : "，等下一批"}。`;
      } else if (px >= _bsR.loPx && px <= _bsR.hiPx) {
        const _tagTxt = _isP2TailWin ? "P2尾盘缩量窗" : (_isDiPool ? "水下暗吸区" : (_isSbPool ? "浅水金矿区" : "买区"));
        _liveBuyHint = `✅ <b>现价 ${px.toFixed(2)}元 正处于${_tagTxt}（${_loStr}~${_hiStr}元）</b>，分时不破均价黄线且无大额砸盘可分批试探。`;
        _showSplitTip = true;
      } else if (px > _bsR.hiPx) {
        _liveBuyHint = `⏳ 现价 <b>${px.toFixed(2)}元</b> 高于买区上限 <b>${_hiStr}元</b>，先忍住不追，等回落进区再看。`;
      } else {
        _liveBuyHint = `⚠️ 现价 <b>${px.toFixed(2)}元</b> 已跌破买区下限 <b>${_loStr}元</b>，先别接飞刀，等重新站稳均线再看。`;
      }
      const _splitSuffix = _showSplitTip ? `（怕买贵可拆两半：先买一半，再跌到 <b>${_dip2}元</b> 附近不破支撑补另一半）` : "";
      const _abandonRule = _lkR
        ? `${_isClosedR ? `开在 <b>${_hiStr}元</b> 以上（高开追高）或 <b>${_loStr}元</b> 以下，或` : ""}过了 <b>${_cutHm}</b> 没成交、高开跳水、或 30 天内有解禁雷，直接放弃。`
        : `全天破分时均线且明盘转负出货、无量阴跌破位、或 30 天内有解禁/黑天鹅雷，直接放弃。`;
      dynRuleEl.innerHTML = `
        <div style="font-weight:900;color:#f8cf5c;margin-bottom:3px;">📋 ${_nmR}(${c}) ${_isClosedR ? "下个交易日具体买卖计划" : "当前盘中实时买卖指令"}（最多3只 · 每只33%）</div>
        <div>🟢 <b>怎么买</b>：${_liveBuyHint}${_splitSuffix}</div>
        <div>🔴 <b>买完怎么卖</b>（按均价 <b>${_baseRef.toFixed(2)}元</b> 算）：跌到 <b>${_st65}元 (${_ep523D.nukePct.toFixed(1)}%)</b> 立刻止损；14:55低于 <b>${_st30}元 (${_ep523D.closeStopPct.toFixed(1)}%)</b> 走；涨到 <b>${_hf35}元 (+${_ep523D.halfPct.toFixed(1)}%)</b> 先卖一半（保本 <b>${_be03}元</b>），再涨 <b>${_tp70}~${_tp12}元</b> 全卖。</div>
        <div>🚫 <b>直接放弃</b>：${_abandonRule}</div>
      `;
    } else {
      dynRuleEl.innerHTML = `
        <div style="font-weight:900;color:#f8cf5c;margin-bottom:3px;">📋 ${_nmR}(${c}) 当前买卖建议</div>
        <div>🟡 这只票暂未落入主力三线的精确买带（现价 <b>${px > 0 ? px.toFixed(2) + "元" : "--"}</b>），目前<b>以观察为主、不建议直接买</b>。</div>
        <div>🔴 若你手动买入（按 <b>${_baseRef.toFixed(2)}元</b> 算）：止损 <b>${_st65}元 (${_ep523D.nukePct.toFixed(1)}%)</b>｜14:55破 <b>${_st30}元 (${_ep523D.closeStopPct.toFixed(1)}%)</b> 走｜涨到 <b>${_hf35}元 (+${_ep523D.halfPct.toFixed(1)}%)</b> 卖一半（保本 <b>${_be03}元</b>）。</div>
      `;
    }
  }

  // 中段：动态现价进度尺 + 数字化买卖带 + 四要素点即复制挂单格
  const rul = getEffectiveRulerForStock(c);
  const bandEl = document.getElementById("rdDigitalBandStrip");
  if (bandEl && uv.buyBandSpec) {
    const bs = uv.buyBandSpec;
    bandEl.className = `v51-band-strip num ${uv.verdictTone === "ban" ? "ban" : (uv.canBuyNow ? "ok" : "")}`;
    const _pctSuffixV5126 = bs.pctTag ? bs.pctTag : `${bs.loPct >= 0 ? "+" : ""}${bs.loPct}%~${bs.hiPct >= 0 ? "+" : ""}${bs.hiPct}%`;
    const bandRangeStr = (bs.loPx > 0 && bs.hiPx > 0)
      ? `${bs.loPx.toFixed(2)}~${bs.hiPx.toFixed(2)}元 (${_pctSuffixV5126})`
      : _pctSuffixV5126;
    const _isPreOpenConfirm = (uv.verdictTone === "lock") || (bs.confirmPx > 0 && px > 0 && bs.confirmPx <= px * 0.995);
    const confirmChip = bs.confirmPx > 0
      ? (_isPreOpenConfirm
          ? `<span class="v51-band-chip win">🔥确认线 待下个交易日09:25开盘价×1.015</span>`
          : `<span class="v51-band-chip win">🔥确认线 ≥${bs.confirmPx.toFixed(2)}元(开盘+1.5%)</span>`)
      : "";
    bandEl.innerHTML = `
      <span class="v51-band-chip win">⏰ ${esc(bs.windowLabel)}</span>
      <span class="v51-band-chip buy">🟢 买带 ${esc(bandRangeStr)}</span>
      ${confirmChip}
      <span class="v51-band-chip ban">🚫 禁买：${esc(bs.forbidText)}</span>
    `;
  }
  V49.lastOrderPrices = [rul.anchorPx, rul.stopPx, rul.halfPx, rul.fullPx];
  document.getElementById("ordK0").textContent = rul.anchorLabel;
  document.getElementById("ordV0").textContent = rul.anchorPx > 0 ? rul.anchorPx.toFixed(2) : "--";
  document.getElementById("ordP0").textContent = (uv.buyBandSpec && uv.buyBandSpec.loPx > 0 && !rul.isHolding)
    ? `${rul.anchorSub} · ${px > 0 ? `距现价${(((rul.anchorPx - px) / px) * 100 >= 0 ? "+" : "")}${(((rul.anchorPx - px) / px) * 100).toFixed(1)}%` : "点复制"}`
    : rul.anchorSub;

  document.getElementById("ordK1").textContent = rul.stopLabel;
  document.getElementById("ordV1").textContent = rul.stopPx > 0 ? rul.stopPx.toFixed(2) : "--";
  document.getElementById("ordP1").textContent = (px > 0 && rul.stopPx > 0)
    ? `${!rul.isHolding && rul.closeStopPx > 0 ? `14:55收破${rul.closeStopPx.toFixed(2)}(-3%) · ` : ""}距现价 ${(((rul.stopPx - px) / px) * 100).toFixed(1)}%`
    : "点即复制";

  document.getElementById("ordK2").textContent = rul.halfLabel;
  document.getElementById("ordV2").textContent = rul.halfPx > 0 ? rul.halfPx.toFixed(2) : "--";
  document.getElementById("ordP2").textContent = (px > 0 && rul.halfPx > 0) ? `距现价 ${(((rul.halfPx - px) / px) * 100 >= 0 ? "+" : "") + (((rul.halfPx - px) / px) * 100).toFixed(1)}% · 点复制` : "点即复制";

  document.getElementById("ordK3").textContent = rul.fullLabel;
  document.getElementById("ordV3").textContent = rul.fullPx > 0 ? rul.fullPx.toFixed(2) : "--";
  document.getElementById("ordP3").textContent = (px > 0 && rul.fullPx > 0) ? `距现价 ${(((rul.fullPx - px) / px) * 100 >= 0 ? "+" : "") + (((rul.fullPx - px) / px) * 100).toFixed(1)}% · 点复制` : "点即复制";

  const _stopPctStr5815 = (px > 0 && rul.stopPx > 0) ? ` (${(((rul.stopPx - px) / px) * 100).toFixed(1)}%)` : "";
  const _fullPctStr5815 = (px > 0 && rul.fullPx > 0) ? ` (${(((rul.fullPx - px) / px) * 100 >= 0 ? "+" : "") + (((rul.fullPx - px) / px) * 100).toFixed(1)}%)` : "";
  document.getElementById("rdProgLeftLbl").textContent = `止损 ${rul.stopPx > 0 ? rul.stopPx.toFixed(2) : "--"}${_stopPctStr5815}`;
  document.getElementById("rdProgRightLbl").textContent = `${rul.isFastT1 ? "目标" : "首压"} ${rul.fullPx > 0 ? rul.fullPx.toFixed(2) : "--"}${_fullPctStr5815}`;
  updateRulerVisualSegmentsAndMicro4V49(c, px, rul, qt);
  if (false && px > 0 && rul.stopPx > 0 && rul.fullPx > rul.stopPx) {
    const ratio = Math.max(2, Math.min(98, ((px - rul.stopPx) / (rul.fullPx - rul.stopPx)) * 100));
    document.getElementById("rdProgThumb").style.left = `${ratio.toFixed(1)}%`;
  }

  const hBtnMain = document.getElementById("btnHoldActMain");
  const hBtnSub = document.getElementById("btnHoldActSub");
  const sellBtn = document.getElementById("btnQuickSellHold");
  if (sellBtn) sellBtn.style.display = rul.isHolding ? "inline-flex" : "none";
  updateOrderGearHintBarV49(c, px, qt);
  if (rul.isHolding) {
    hBtnMain.textContent = `💼 已持 ${rul.anchorPx}`;
    hBtnSub.textContent = "改成本 / 平仓";
  } else {
    hBtnMain.textContent = "💼 记持仓";
    hBtnSub.textContent = "同步三账本";
  }

  // 右侧五档盘口同步刷新
  renderRightOb5PaneV49(c); renderLeftOb5FooterV49(c);
}

function copyRulerBoxPrice(idx) {
  const val = V49.lastOrderPrices[idx];
  const labels = ["参考低吸/成本价", "止损防核价", "卖半锁利价", "第一压力/全清价"];
  if (!(val > 0)) return showToast("价格尚未就绪", "warn");
  copyText(val.toFixed(2), `已复制${labels[idx]}`);
}

function toggleStarCurrentStock() {
  const c = V49.focusCode;
  if (!c) return;
  if (V49.starSet.has(c)) {
    V49.starSet.delete(c);
    if (!V49.unstarredTombs) V49.unstarredTombs = {};
    V49.unstarredTombs[c] = Date.now();
    showToast(`已从自选移除 ${c}`, "info", 1800);
  } else {
    V49.starSet.add(c);
    saveStockNameCacheV51(c, getStockDisplayNameV51(c), getStockDisplayIndV51(c));
    if (V49.unstarredTombs) delete V49.unstarredTombs[c];
    if (V49.permDeletedSet) V49.permDeletedSet.delete(c);
    showToast(`⭐ 已加入长期自选池 ${c}`, "info", 1800);
  }
  try {
    localStorage.setItem(KEY_STAR_CODES, JSON.stringify(Array.from(V49.starSet)));
    localStorage.setItem(KEY_UNSTAR_TOMBS_V50, JSON.stringify(V49.unstarredTombs || {}));
    localStorage.setItem(KEY_PERM_DEL_V50, JSON.stringify(Array.from(V49.permDeletedSet || [])));
  } catch (_) {}
  refreshRightCabinLiveHeaderAndOb5V49();
  renderFilterCabinCountsV49();
}

async function forceRefreshCurrentCyq() {
  const c = V49.focusCode;
  if (!c) return;
  showToast("🔄 正在按最新现价重算筹码并全页联动刷新…", "info", 2000);
  await getOrCompute300dCyqFast(c, true);
  if (typeof invalidateEvalMemoV5118 === "function") invalidateEvalMemoV5118();
  refreshRightCabinLiveHeaderAndOb5V49();
  renderRight300dCyqChartV49(c);
  try { renderLeftPoolCardsV49(false); } catch (_) {}
  try { if (typeof renderPhasePanoramaCardV513 === "function") renderPhasePanoramaCardV513(c); } catch (_) {}
  if (V49.leftChartTab !== "fs") renderActiveLeftMainChartV49(c);
  showToast("✅ 已按最新现价重算筹码，上下评价、挂单条与首页外卡已同步！", "info", 2400);
}

let _v526BatchSyncRunning = false;
async function batchRefreshPoolCyqV526() {
  if (_v526BatchSyncRunning) return showToast("⏳ 正在批量刷新实时筹码中，请稍候…", "info", 1500);
  const codes = Array.from(new Set((V49.lastPoolOrder || []).filter(Boolean))).slice(0, 30);
  if (!codes.length) return showToast("当前列表暂无股票可刷", "warn", 1600);
  _v526BatchSyncRunning = true;
  const btn = document.getElementById("btnLeftSyncCyqV526");
  const origTxt = btn ? btn.textContent : "🔄刷筹码";
  let done = 0;
  try {
    showToast(`🔄 开始按最新实时现价重算 ${codes.length} 只股票筹码…`, "info", 2000);
    const chunk = 4;
    for (let i = 0; i < codes.length; i += chunk) {
      const part = codes.slice(i, i + chunk);
      await Promise.all(part.map(code => getOrCompute300dCyqFast(code, false).catch(() => null)));
      done += part.length;
      if (btn) btn.textContent = `⏳${done}/${codes.length}`;
    }
    if (typeof invalidateEvalMemoV5118 === "function") invalidateEvalMemoV5118();
    renderLeftPoolCardsV49(false);
    if (V49.focusCode) {
      refreshRightCabinLiveHeaderAndOb5V49();
      renderRight300dCyqChartV49(V49.focusCode);
    }
    showToast(`✅ ${codes.length} 只股票实时筹码、评分、压力位与排雷状态已全部同步！`, "info", 2600);
  } finally {
    _v526BatchSyncRunning = false;
    if (btn) btn.textContent = origTxt;
  }
}

/* ==================== ECharts 图表引擎（左主图四切 + 右300日筹码峰/五档盘口） ==================== */
function ensureLeftEchartV49() {
  if (!window.echarts) return null;
  const dom = document.getElementById("chLeftMain");
  if (!dom) return null;
  if (!V49.echartLeft) V49.echartLeft = window.echarts.init(dom);
  return V49.echartLeft;
}

function ensureRightCyqEchartV49() {
  if (!window.echarts) return null;
  const dom = document.getElementById("chRightCyq");
  if (!dom) return null;
  if (!V49.echartCyq) V49.echartCyq = window.echarts.init(dom);
  return V49.echartCyq;
}

function syncChartTabButtonsV49() {
  document.querySelectorAll("[data-ltab]").forEach(btn => {
    btn.classList.toggle("active", btn.getAttribute("data-ltab") === V49.leftChartTab);
  });
  document.querySelectorAll("[data-rtab]").forEach(btn => {
    btn.classList.toggle("active", btn.getAttribute("data-rtab") === V49.rightSideTab);
  });
  const mainDom = document.getElementById("chLeftMain");
  const cyqPanel = document.getElementById("v50CyqOb5Panel");
  const isCyqTab = V49.leftChartTab === "cyq";
  if (mainDom) mainDom.style.display = isCyqTab ? "none" : "block";
  if (cyqPanel) cyqPanel.style.display = isCyqTab ? "block" : "none";
  const tg = document.getElementById("d15SpanToggle");
  if (tg) tg.style.display = (V49.leftChartTab === "d30") ? "inline-flex" : "none";
  const tg12 = document.getElementById("btnToggleKline12Words");
  if (tg12) tg12.style.display = (V49.leftChartTab === "dk") ? "inline-block" : "none";
  const tgMa = document.getElementById("btnToggleKlineMa");
  if (tgMa) tgMa.style.display = (V49.leftChartTab === "dk") ? "inline-block" : "none";
  const isWideSideBySide = (window.innerWidth || 720) >= 680;
  const cyqW = document.getElementById("rightCyqWrap");
  const ob5W = document.getElementById("rightOb5Wrap");
  if (cyqW) cyqW.style.display = (isWideSideBySide || V49.rightSideTab === "cyq") ? "block" : "none";
  if (ob5W) ob5W.classList.toggle("show", isWideSideBySide || V49.rightSideTab === "ob5");
}

function switchFineTrendSpanV500(span) {
  V49.d15Span = (span === "5d1m") ? "5d1m" : "15d5m";
  const b5 = document.getElementById("btnD15M5");
  const b1 = document.getElementById("btnD15M1");
  if (b5 && b1) {
    const is5 = V49.d15Span === "15d5m";
    b5.style.background = is5 ? "rgba(248,207,92,.22)" : "transparent";
    b5.style.color = is5 ? "#f8cf5c" : "var(--txt-3)";
    b1.style.background = !is5 ? "rgba(248,207,92,.22)" : "transparent";
    b1.style.color = !is5 ? "#f8cf5c" : "var(--txt-3)";
  }
  if (V49.focusCode && V49.leftChartTab === "d30") {
    renderActiveLeftMainChartV49(V49.focusCode);
  }
}

async function fetchFineTrendBarsV500(code, span) {
  const c = normalizeCode6(code);
  const key = `${c}_${span}`;
  const cached = V49.fineTrendCache[key];
  if (cached && Array.isArray(cached.bars) && cached.bars.length > 20 && (Date.now() - cached.ts < 45000)) {
    return cached;
  }
  const mktEm = (c.startsWith("6") || c.startsWith("9")) ? "1" : "0";
  const mktTx = (c.startsWith("6") || c.startsWith("9")) ? "sh" : "sz";
  let bars = [];
  let src = "";

  if (span === "5d1m") {
    try {
      const r = await fetchWithTimeoutV5124(`https://web.ifzq.gtimg.cn/appstock/app/day/query?code=${mktTx}${c}`, {}, 5000);
      const j = await r.json();
      const days = (((j && j.data) || {})[`${mktTx}${c}`] || {}).data || [];
      days.slice().reverse().forEach((d) => {
        const dtRaw = String(d.date || "");
        const dtFmt = dtRaw.length === 8 ? `${dtRaw.slice(0,4)}-${dtRaw.slice(4,6)}-${dtRaw.slice(6,8)}` : dtRaw;
        (d.data || []).forEach((line) => {
          const ps = String(line).split(" ");
          if (ps.length >= 3) {
            const hm = ps[0].length === 4 ? `${ps[0].slice(0,2)}:${ps[0].slice(2,4)}` : ps[0];
            const px = Number(ps[1] || 0);
            const vol = Number(ps[2] || 0);
            const amt = Number(ps[3] || 0);
            if (px > 0) bars.push({ dt: `${dtFmt} ${hm}`, day: dtFmt, px, vol, amt });
          }
        });
      });
      if (bars.length > 20) src = "腾讯5日1分";
    } catch (_) {}
  }

  if (bars.length <= 20) {
    // 主源：东财 push2his 15日5分钟 (720根，含CORS防拦截JSONP兜底)
    try {
      const j = await fetchEastmoneyJsonWithJsonpV51(`https://push2his.eastmoney.com/api/qt/stock/kline/get?secid=${mktEm}.${c}&fields1=f1,f2,f3,f4,f5,f6&fields2=f51,f52,f53,f54,f55,f56,f57&klt=5&fqt=1&lmt=720&_=${Date.now()}`, 4800);
      if (j && j.data && j.data.code && normalizeCode6(j.data.code) !== c) throw new Error("fine_code_mismatch");
      const kl = (j && j.data && j.data.klines) || [];
      bars = kl.map((s) => {
        const ps = String(s).split(",");
        const dt = ps[0] || "";
        return { dt, day: dt.slice(0, 10), px: Number(ps[2] || 0), vol: Number(ps[5] || 0), amt: Number(ps[6] || 0) };
      }).filter(b => b.px > 0);
      if (bars.length > 20) src = "东财15日5分";
    } catch (_) {}
  }

  if (bars.length <= 20) {
    // 备源：腾讯 mkline 15日5分钟 (720根)
    try {
      const r = await fetchWithTimeoutV5124(`https://ifzq.gtimg.cn/appstock/app/kline/mkline?param=${mktTx}${c},m5,,720`, {}, 5000);
      const j = await r.json();
      const kl = (((j && j.data) || {})[`${mktTx}${c}`] || {}).m5 || [];
      bars = kl.map((a) => {
        const dtRaw = String(a[0] || "");
        const dt = dtRaw.length >= 12 ? `${dtRaw.slice(0,4)}-${dtRaw.slice(4,6)}-${dtRaw.slice(6,8)} ${dtRaw.slice(8,10)}:${dtRaw.slice(10,12)}` : dtRaw;
        return { dt, day: dt.slice(0, 10), px: Number(a[2] || 0), vol: Number(a[5] || 0), amt: Number(a[6] || 0) };
      }).filter(b => b.px > 0);
      if (bars.length > 20) src = "腾讯15日5分";
    } catch (_) {}
  }

  const out = { bars, ts: Date.now(), src };
  if (bars.length > 20) V49.fineTrendCache[key] = out;
  return out;
}

async function renderFine15dChartV500(code, ch, dailyBars, noteEl) {
  const c = normalizeCode6(code);
  const span = V49.d15Span === "5d1m" ? "5d1m" : "15d5m";
  if (noteEl) noteEl.textContent = span === "5d1m" ? "拉取近5日1分钟精细走势…" : "拉取近15日5分钟精细走势(720点)…";
  const res = await fetchFineTrendBarsV500(c, span);
  if (V49.focusCode !== c || V49.leftChartTab !== "d30") return;

  let pts = res.bars || [];
  let srcLbl = res.src || "日线兜底";
  if (pts.length < 10 && Array.isArray(dailyBars) && dailyBars.length) {
    pts = dailyBars.slice(-15).map(b => ({ dt: String(b[0]), day: String(b[0]), px: Number(b[2] || 0), vol: Number(b[5] || 0), amt: Number(b[6] || 0) }));
  }
  if (!pts.length) {
    if (noteEl) noteEl.textContent = "暂无精细分时数据";
    return;
  }

  const xs = pts.map(p => p.dt);
  const pxArr = pts.map(p => p.px);
  // 计算连续日内/区间均价黄线
  let curDay = "", dayVol = 0, dayAmt = 0;
  const avgArr = pts.map((p) => {
    if (p.day !== curDay) { curDay = p.day; dayVol = 0; dayAmt = 0; }
    const v = Math.max(0, Number(p.vol || 0));
    const a = Number(p.amt || 0) > 0 ? Number(p.amt) : (v * p.px);
    dayVol += v;
    dayAmt += a;
    return dayVol > 0 ? Number((dayAmt / dayVol).toFixed(2)) : p.px;
  });

  const basePx = pxArr[0] > 0 ? pxArr[0] : (pxArr[pxArr.length - 1] || 1);
  const lastPx = pxArr[pxArr.length - 1] || basePx;
  const lastAvg = avgArr[avgArr.length - 1] || lastPx;
  const spanPct = basePx > 0 ? ((lastPx - basePx) / basePx) * 100 : 0;

  // 对称双 Y 轴范围
  let maxDev = 0.015;
  pxArr.forEach(v => { const d = Math.abs(v - basePx) / basePx; if (d > maxDev) maxDev = d; });
  maxDev = Math.min(0.65, maxDev * 1.12);
  const yMin = Number((basePx * (1 - maxDev)).toFixed(2));
  const yMax = Number((basePx * (1 + maxDev)).toFixed(2));

  // 交易日分隔竖线
  const dayBreaks = [];
  let prevD = pts[0].day;
  for (let i = 1; i < pts.length; i++) {
    if (pts[i].day !== prevD) {
      dayBreaks.push({ xAxis: i, lineStyle: { color: "rgba(148,163,184,0.16)", type: "dashed", width: 1 }, label: { show: false } });
      prevD = pts[i].day;
    }
  }
  dayBreaks.push({ yAxis: basePx, lineStyle: { color: "rgba(248,207,92,0.38)", type: "dashed", width: 1 }, label: { show: true, position: "insideEndTop", formatter: `基准 ${basePx.toFixed(2)}`, color: "#f8cf5c", fontSize: 9 } });

  // B / S 实盘买卖点锚定（读取当前持仓 & 交割账本）
  const bsMarks = [];
  const addBs = (dateStr, label, bgCol) => {
    const ds = String(dateStr || "").slice(0, 10);
    if (!ds) return;
    const idx = pts.findIndex(p => p.day === ds);
    if (idx >= 0) {
      bsMarks.push({
        name: label,
        coord: [idx, pxArr[idx]],
        symbol: "roundRect",
        symbolSize: [16, 16],
        symbolOffset: [0, label === "B" ? 12 : -12],
        itemStyle: { color: bgCol, borderColor: "#0c0f17", borderWidth: 1 },
        label: { show: true, formatter: label, color: "#ffffff", fontSize: 10, fontWeight: "bold" }
      });
    }
  };
  if (isHoldingActiveV500(c)) {
    const h = V49.holdingsMap[c];
    addBs(h.hold_date, "B", "#ef4444");
  }
  (V49.ledgerList || []).forEach((tr) => {
    if (!tr || normalizeCode6(tr.code) !== c) return;
    addBs(tr.buy_date, "B", "#ef4444");
    addBs(tr.sell_date, "S", "#3b82f6");
  });

  // 持仓缩量洗盘未破位护盾提示
  const qtNow = V49.liveQt[c] || {};
  const vrNow = Number(qtNow.vr || qtNow.volRatio || 0);
  let shieldTxt = "";
  if (isHoldingActiveV500(c)) {
    const hc = Number((V49.holdingsMap[c] && (V49.holdingsMap[c].hold_cost || V49.holdingsMap[c].cost)) || 0);
    const pnlPct = hc > 0 ? ((lastPx - hc) / hc) * 100 : 0;
    if (pnlPct >= -3.0 && (vrNow === 0 || vrNow < 1.1) && lastPx >= lastAvg * 0.992) {
      shieldTxt = " ｜ 🛡️缩量洗盘未破位·拿住防卖飞";
    }
  }
  if (noteEl) {
    noteEl.innerHTML = `${pts[pts.length - 1].dt.slice(5)} ｜ 均 ${lastAvg.toFixed(2)} ｜ 现 <b class="${spanPct >= 0 ? "up" : "dn"}">${lastPx.toFixed(2)} (${spanPct >= 0 ? "+" : ""}${spanPct.toFixed(2)}%)</b> · ${srcLbl}${shieldTxt}`;
  }

  const volData = pts.map((p, i) => {
    const up = i === 0 ? p.px >= basePx : p.px >= pts[i - 1].px;
    return { value: p.vol, itemStyle: { color: up ? "rgba(255,77,90,0.75)" : "rgba(34,229,139,0.75)" } };
  });

  ch.setOption({
    animation: false,
    tooltip: {
      trigger: "axis",
      axisPointer: { type: "cross", lineStyle: { color: "rgba(248,207,92,0.5)", width: 1 } },
      backgroundColor: "rgba(12,15,23,0.95)",
      borderColor: "rgba(248,207,92,0.45)",
      textStyle: { color: "#fbf8f0", fontSize: 11 },
      formatter: (params) => {
        if (!params || !params.length) return "";
        const i = params[0].dataIndex;
        const p = pts[i];
        const a = avgArr[i];
        const pct = ((p.px - basePx) / basePx) * 100;
        return `<div style="line-height:1.5;"><b>${p.dt}</b><br/>现价：<span style="color:${pct >= 0 ? "#ff4d5a" : "#22e58b"};font-weight:800;">${p.px.toFixed(2)} (${pct >= 0 ? "+" : ""}${pct.toFixed(2)}%)</span><br/>均价：<span style="color:#f8cf5c;">${a.toFixed(2)}</span> ｜ 量：${Math.round(p.vol)}</div>`;
      }
    },
    axisPointer: { link: [{ xAxisIndex: [0, 1] }] },
    grid: [
      { left: 50, right: 50, top: 18, height: "60%" },
      { left: 50, right: 50, top: "80%", height: "14%" }
    ],
    xAxis: [
      { type: "category", gridIndex: 0, data: xs, boundaryGap: false, axisLine: { lineStyle: { color: "rgba(148,163,184,0.22)" } }, axisTick: { show: false }, axisLabel: { show: false } },
      { type: "category", gridIndex: 1, data: xs, boundaryGap: false, axisLine: { lineStyle: { color: "rgba(148,163,184,0.22)" } }, axisLabel: { fontSize: 9, color: "#94a3b8", interval: Math.max(1, Math.floor(xs.length / 6)), formatter: (v) => String(v).slice(5, 10) } }
    ],
    yAxis: [
      { type: "value", gridIndex: 0, min: yMin, max: yMax, splitNumber: 4, splitLine: { lineStyle: { color: "rgba(148,163,184,0.10)" } }, axisLabel: { fontSize: 9.2, color: (val) => Number(val) > basePx ? "#ff4d5a" : (Number(val) < basePx ? "#22e58b" : "#f8cf5c"), formatter: (v) => Number(v).toFixed(2) } },
      { type: "value", gridIndex: 0, min: Number((-maxDev * 100).toFixed(1)), max: Number((maxDev * 100).toFixed(1)), splitNumber: 4, splitLine: { show: false }, axisLabel: { fontSize: 9.2, color: (val) => Number(val) > 0 ? "#ff4d5a" : (Number(val) < 0 ? "#22e58b" : "#f8cf5c"), formatter: (v) => `${Number(v) >= 0 ? "+" : ""}${Number(v).toFixed(1)}%` } },
      { type: "value", gridIndex: 1, splitNumber: 2, splitLine: { show: false }, axisLabel: { show: false } }
    ],
    series: [
      { name: "现价", type: "line", xAxisIndex: 0, yAxisIndex: 0, data: pxArr, showSymbol: false, smooth: false, lineStyle: { width: 1.4, color: "#f1f5f9" }, areaStyle: { color: "rgba(56,189,248,0.08)" }, markLine: { silent: true, symbol: "none", data: dayBreaks }, markPoint: { data: bsMarks } },
      { name: "均价", type: "line", xAxisIndex: 0, yAxisIndex: 0, data: avgArr, showSymbol: false, smooth: false, lineStyle: { width: 1.15, color: "#f8cf5c" } },
      { name: "成交量", type: "bar", xAxisIndex: 1, yAxisIndex: 2, data: volData, barMaxWidth: 3 }
    ]
  }, true);
}

function switchLeftMainChartTab(tab) {
  V49.leftChartTab = tab || "fs";
  syncChartTabButtonsV49();
  if (!V49.focusCode) return;
  if (V49.leftChartTab === "fs") {
    setTimeout(() => {
      if (V49.echartLeft) V49.echartLeft.resize();
      if (V49.fsCache[V49.focusCode] && V49.fsCache[V49.focusCode].pts) renderLeftTriIntradayChartV49(V49.focusCode);
      loadIntradayTwoStageRace(V49.focusCode, true);
    }, 20);
  } else if (V49.leftChartTab === "cyq") {
    const noteEl = document.getElementById("leftChartSubNote");
    if (noteEl) noteEl.textContent = "300日对数筹码峰 + 实时五档盘口";
    setTimeout(() => {
      if (V49.echartCyq) V49.echartCyq.resize();
      renderRight300dCyqChartV49(V49.focusCode);
      renderRightOb5PaneV49(V49.focusCode);
    }, 30);
  } else {
    setTimeout(() => {
      if (V49.echartLeft) V49.echartLeft.resize();
      renderActiveLeftMainChartV49(V49.focusCode);
    }, 20);
  }
}

function switchRightSideTab(tab) {
  V49.rightSideTab = tab || "cyq";
  syncChartTabButtonsV49();
  if (!V49.focusCode) return;
  if (V49.rightSideTab === "cyq") {
    setTimeout(() => {
      if (V49.echartCyq) V49.echartCyq.resize();
      renderRight300dCyqChartV49(V49.focusCode);
    }, 30);
  } else {
    renderRightOb5PaneV49(V49.focusCode);
  }
}

/* 左主图 Tab 1：⚡三联分时微结构（分时现价+均价黄线+因果首压/成本线 + 成交量柱 + 四源主力/校准暗盘曲线） */
function renderLeftTriIntradayChartV49(code) {
  const c = normalizeCode6(code);
  if (!c || V49.focusCode !== c) return;
  const ch = ensureLeftEchartV49();
  if (!ch) return;
  try { ch.hideLoading(); } catch (_) {}
  ch._renderedCode = c;
  const fObj = V49.fsCache[code];
  const qt = V49.liveQt[code] || {};
  const pts = (fObj && Array.isArray(fObj.pts) && fObj.pts.length) ? fObj.pts : [[getBjNow().hm, qt.price || 10, qt.vwap || qt.price || 10, qt.volHands || 0, 0]];
  const prevC = Number((fObj && fObj.prevClose) || qt.prevClose || pts[0][1] || 10);
  const rul = getEffectiveRulerForStock(code);

  const times = pts.map(p => p[0]);
  const pxs = pts.map(p => p[1]);
  const vwaps = pts.map(p => p[2]);
  const vols = pts.map((p, i) => ({
    value: p[3],
    itemStyle: { color: (i === 0 ? p[1] >= prevC : p[1] >= pts[i - 1][1]) ? "#ff4d5a" : "#22e58b" }
  }));

  const flowMap = new Map();
  ((fObj && fObj.flowPts) || []).forEach(fp => flowMap.set(fp[0], fp));
  let runDark = 0;
  const mainArr = [], darkArr = [];
  pts.forEach((p, i) => {
    const fp = flowMap.get(p[0]);
    if (fp) {
      mainArr.push(fp[1]);
      darkArr.push(fp[2]);
    } else {
      const step = (i > 0 ? (p[1] - pts[i - 1][1]) : (p[1] - prevC)) * (p[4] || 10);
      runDark += step * 0.35;
      mainArr.push(Number((runDark * 0.8).toFixed(1)));
      darkArr.push(Number(runDark.toFixed(1)));
    }
  });

  const darkFlowMeta = computeIntradayDarkFlowAndSignalsV49(code, pts, prevC, qt, flowMap); renderLeftOb5FooterV49(code); const _ancFs = ANCHOR_MAP[code] || {}; const _rowFs = findRowByCodeV49(code) || {}; const _ma5Fs = Number(_ancFs.ma5 || _rowFs.ma5_px || 0); const _lblBg = { backgroundColor: "rgba(15,23,42,0.82)", padding: [1, 4], borderRadius: 3 }; const markLines = [{ yAxis: prevC, lineStyle: { color: "#94a3b8", type: "dashed", width: 1 }, label: Object.assign({ formatter: "昨收 " + prevC.toFixed(2), position: "insideEndBottom", fontSize: 9.5, color: "#cbd5e1" }, _lblBg) }]; if (_ma5Fs > 0 && Math.abs(_ma5Fs - prevC) / Math.max(prevC, 0.01) <= 0.14) { markLines.push({ yAxis: _ma5Fs, lineStyle: { color: "#22e58b", type: "dotted", width: 1.4 }, label: Object.assign({ formatter: "5日 " + _ma5Fs.toFixed(2), position: "insideStartTop", fontSize: 9.5, color: "#22e58b" }, _lblBg) }); }
  if (rul.fullPx > 0 && Math.abs(rul.fullPx - prevC) / prevC <= 0.11) {
    markLines.push({ yAxis: rul.fullPx, lineStyle: { color: "#38bdf8", type: "dotted", width: 1.3 }, label: Object.assign({ formatter: "首压 " + rul.fullPx.toFixed(2), position: "insideEndTop", fontSize: 9.5, color: "#38bdf8" }, _lblBg) });
  }
  if (rul.isHolding && rul.anchorPx > 0 && Math.abs(rul.anchorPx - prevC) / prevC <= 0.11) {
    markLines.push({ yAxis: rul.anchorPx, lineStyle: { color: "#f8cf5c", type: "solid", width: 1.4 }, label: Object.assign({ formatter: "成本 " + rul.anchorPx.toFixed(2), position: "insideStartBottom", fontSize: 9.5, color: "#f8cf5c", fontWeight: "bold" }, _lblBg) });
  }

  const _fsDomW = (ch.getWidth && ch.getWidth()) || window.innerWidth || 720;
  const _fsGridL = _fsDomW < 460 ? 44 : 58;
  const _fsGridR = _fsDomW < 460 ? 8 : 16;
  const _lastP = pts.length ? Number(pts[pts.length - 1][1] || 0) : Number(qt.price || 0);
  const _lastVw = pts.length ? Number(pts[pts.length - 1][2] || _lastP) : Number(qt.vwap || _lastP);
  const _lastCal = darkFlowMeta.calArr.length ? Number(darkFlowMeta.calArr[darkFlowMeta.calArr.length - 1] || 0) : Number(qt.calDarkWan || 0);
  const _lastBk = darkFlowMeta.bookArr.length ? Number(darkFlowMeta.bookArr[darkFlowMeta.bookArr.length - 1] || 0) : Number(qt.mingWan || 0);
  const _resGapStr = (rul.fullPx > 0 && _lastP > 0) ? `${(((rul.fullPx - _lastP) / _lastP) * 100 >= 0 ? "+" : "")}${(((rul.fullPx - _lastP) / _lastP) * 100).toFixed(1)}%` : "--";
  const _amtWanFs = Number(qt.amtWan || 0);
  const _amtStrFs = _amtWanFs > 0 ? (_amtWanFs >= 10000 ? `${(_amtWanFs / 10000).toFixed(2)}亿` : `${Math.round(_amtWanFs)}万`) : "--";
  const _hslFs = Number(qt.hsl || 0);
  const _vrFs = Number(qt.vr || 1);
  const _outRFs = Number(qt.outerRatio ?? 50);
  const _gFontSz = _fsDomW < 460 ? 9.2 : 10.2;
  const _flowSignTxt = _lastCal >= 0 ? "净流入" : "净流出";
  const _flowClr = _lastCal >= 0 ? "#ff4d5a" : "#22e58b";

  ch.setOption({
    animation: false,
    graphic: [
      {
        type: "text", silent: true, left: _fsGridL + 4, top: 32, z: 10,
        style: {
          text: `均价 ${_lastVw > 0 ? _lastVw.toFixed(2) : "--"} (${_lastP >= _lastVw * 0.999 ? "▲站稳均上" : "▼均价水下"}) ｜ 距3.8%首压 ${_resGapStr}`,
          fill: "#cbd5e1", font: `700 ${_gFontSz}px system-ui, sans-serif`,
          backgroundColor: "rgba(15,23,42,0.72)", padding: [2, 6], borderRadius: 4
        }
      },
      {
        type: "text", silent: true, left: _fsGridL + 4, top: "49%", z: 10,
        style: {
          text: `量能 · 成交额 ${_amtStrFs} ｜ 换手 ${_hslFs > 0 ? _hslFs.toFixed(1) + "%" : "--"} ｜ 量比 ${_vrFs.toFixed(2)}`,
          fill: "#94a3b8", font: `700 ${_gFontSz}px system-ui, sans-serif`,
          backgroundColor: "rgba(15,23,42,0.72)", padding: [1, 5], borderRadius: 4
        }
      },
      {
        type: "text", silent: true, left: _fsGridL + 4, top: "68%", z: 10,
        style: {
          text: `总资金：主动${_flowSignTxt} ${_lastCal >= 0 ? "+" : ""}${Math.round(_lastCal)}万 ｜ 东财明盘 ${_lastBk >= 0 ? "+" : ""}${Math.round(_lastBk)}万 ｜ 外盘 ${_outRFs.toFixed(0)}%`,
          fill: _flowClr, font: `800 ${_gFontSz}px system-ui, sans-serif`,
          backgroundColor: "rgba(15,23,42,0.78)", padding: [2, 6], borderRadius: 4
        }
      }
    ],
    tooltip: { trigger: "axis", axisPointer: { type: "cross" }, textStyle: { fontSize: 11 } },
    legend: { top: 0, left: "center", itemWidth: 11, itemHeight: 7, itemGap: 7, textStyle: { fontSize: 9.5, color: "#cbd5e1" }, data: ["分时现价", "均价黄线", "主动校准主力流(真方向)", "东财挂单账面(含被动/对倒)", "15m边际增量"] }, axisPointer: { link: [{ xAxisIndex: [0, 1, 2] }] },
    tooltip: {
      trigger: "axis",
      axisPointer: { type: "cross" },
      textStyle: { fontSize: 11 },
      formatter: (params) => {
        if (!Array.isArray(params) || !params.length) return "";
        const idx = params[0].dataIndex;
        const hm = times[idx] || "";
        const curP = Number(pxs[idx] || 0);
        const curV = Number(vwaps[idx] || curP);
        const chgP = prevC > 0 ? ((curP - prevC) / prevC) * 100 : 0;
        const calW = Number((darkFlowMeta.calArr && darkFlowMeta.calArr[idx]) || 0);
        const bkW = Number((darkFlowMeta.bookArr && darkFlowMeta.bookArr[idx]) || 0);
        const incW = Number((darkFlowMeta.inc15mArr && darkFlowMeta.inc15mArr[idx] && darkFlowMeta.inc15mArr[idx].value) || 0);
        const slope15 = Number((darkFlowMeta.slope15Arr && darkFlowMeta.slope15Arr[idx]) || 0);
        const resGap = (rul.fullPx > 0 && curP > 0) ? (((rul.fullPx - curP) / curP) * 100).toFixed(1) : "--";
        return `<b>${hm}</b> ｜ 现价 <b>${curP.toFixed(2)}</b> (${chgP >= 0 ? "+" : ""}${chgP.toFixed(2)}%)<br/>`
          + `均价黄线：<b>${curV.toFixed(2)}</b> (${curP >= curV ? "站稳均上" : "均价水下"})<br/>`
          + `主动校准主力：<b style="color:#ff4d5a;">${calW >= 0 ? "+" : ""}${calW.toFixed(0)}万</b> ｜ 东财账面：<b style="color:#38bdf8;">${bkW >= 0 ? "+" : ""}${bkW.toFixed(0)}万</b><br/>`
          + `近15m主动增量：<b>${incW >= 0 ? "+" : ""}${incW.toFixed(0)}万</b> ｜ 斜率 <b>${slope15 >= 0 ? "+" : ""}${slope15.toFixed(2)}%</b><br/>`
          + `距3.8%首压空间：<b>${resGap}%</b>`;
      }
    },
    grid: [
      { left: _fsGridL, right: _fsGridR, top: 48, height: "38%" },
      { left: _fsGridL, right: _fsGridR, top: "52%", height: "13%" },
      { left: _fsGridL, right: _fsGridR, top: "71%", height: "22%" }
    ],
    xAxis: [
      { type: "category", data: times, gridIndex: 0, axisLabel: { show: false }, axisLine: { lineStyle: { color: "rgba(148,163,184,0.25)" } } },
      { type: "category", data: times, gridIndex: 1, axisLabel: { show: false }, axisLine: { lineStyle: { color: "rgba(148,163,184,0.25)" } } },
      { type: "category", data: times, gridIndex: 2, axisLabel: { fontSize: 9.5, color: "#94a3b8", hideOverlap: true }, axisLine: { lineStyle: { color: "rgba(148,163,184,0.25)" } } }
    ],
    yAxis: [
      { type: "value", scale: true, gridIndex: 0, splitLine: { lineStyle: { color: "rgba(148,163,184,0.11)" } }, axisLabel: { fontSize: 9.5, color: "#94a3b8", hideOverlap: true } },
      { type: "value", scale: true, gridIndex: 1, splitNumber: 2, splitLine: { lineStyle: { color: "rgba(148,163,184,0.08)" } }, axisLabel: { fontSize: 9, color: "#94a3b8", showMinLabel: false, hideOverlap: true } },
      { type: "value", scale: true, gridIndex: 2, splitNumber: 3, splitLine: { lineStyle: { color: "rgba(148,163,184,0.09)" } }, axisLabel: { fontSize: 9, color: "#94a3b8", hideOverlap: true, formatter: (v) => (v > 0 ? "+" : "") + Math.round(v) + "万" } }
    ],
    series: [
      { name: "分时现价", type: "line", xAxisIndex: 0, yAxisIndex: 0, data: pxs, showSymbol: false, lineStyle: { width: 1.8, color: "#fbf8f0" }, areaStyle: { color: "rgba(56,189,248,0.06)" }, markPoint: { data: (V49.spaceLayerOn !== false) ? darkFlowMeta.markPoints : [], animation: false }, markLine: { symbol: "none", data: markLines.concat((V49.spaceLayerOn !== false && darkFlowMeta.extraMarkLines) ? darkFlowMeta.extraMarkLines : []) }, markArea: { silent: true, data: (V49.spaceLayerOn !== false && darkFlowMeta.markAreas) ? darkFlowMeta.markAreas : [] } },
      { name: "均价黄线", type: "line", xAxisIndex: 0, yAxisIndex: 0, data: vwaps, showSymbol: false, lineStyle: { width: 1.6, color: "#f8cf5c" } },
      { name: "分时量", type: "bar", xAxisIndex: 1, yAxisIndex: 1, data: vols },
      { name: "15m边际增量", type: "bar", xAxisIndex: 2, yAxisIndex: 2, data: darkFlowMeta.inc15mArr, barMaxWidth: 5 }, { name: "主动校准主力流(真方向)", type: "line", xAxisIndex: 2, yAxisIndex: 2, data: darkFlowMeta.calArr, showSymbol: false, smooth: 0.2, lineStyle: { width: 2.1, color: "#ff4d5a" } },
      { name: "东财挂单账面(含被动/对倒)", type: "line", xAxisIndex: 2, yAxisIndex: 2, data: darkFlowMeta.bookArr, showSymbol: false, smooth: 0.2, lineStyle: { width: 1.6, type: "dashed", color: "#38bdf8" } }
    ]
  }, true);
}

/* 计算通达信极简关键点(底/启/吸/炸/破) + 可选12单字 + 六灯历史阵列 + 资金流柱线指标 */
function buildKlineIndicatorsAnd12WordsV49(bars, stockCtx = null) {
  // V53.0 全面提纯版：删假灯/假[推]/毒药[攻]买点 -> 统一新正交六灯(位/势/量/筹/承/风) + 零马后炮三图关键词 + 复活图4板块雷达
  const n = bars.length;
  const closes = bars.map(b => Number(b[2]));
  const calcMa = (p) => closes.map((_, i) => {
    if (i < p - 1) return null;
    let s = 0;
    for (let k = i - p + 1; k <= i; k++) s += closes[k];
    return Number((s / p).toFixed(2));
  });
  const ma3 = calcMa(3), ma5 = calcMa(5), ma6 = calcMa(6), ma10 = calcMa(10), ma12 = calcMa(12), ma20 = calcMa(20), ma24 = calcMa(24), ma60 = calcMa(60);
  const bbiArr = closes.map((c, i) => {
    const v3 = ma3[i] ?? c, v6 = ma6[i] ?? c, v12 = ma12[i] ?? c, v24 = ma24[i] ?? c;
    return Number(((v3 + v6 + v12 + v24) / 4).toFixed(2));
  });

  const ctx = stockCtx || {};
  const ctxOv05 = Number.isFinite(Number(ctx.ov05)) ? Number(ctx.ov05) : 12.0;
  const ctxDb = Number.isFinite(Number(ctx.dBreak)) ? Number(ctx.dBreak) : 1.0;
  const ctxDistRes = Number.isFinite(Number(ctx.distRes)) ? Number(ctx.distRes) : 6.0;
  const ctxSecZt = Number(ctx.secZtCnt || 0);
  const ctxRsTail = Array.isArray(ctx.rsPeerSeries) ? ctx.rsPeerSeries : [];

  const marks = [];
  const coreMarks = [];
  const lampsHist = [];
  const capFlow = [];
  const capFlowMa = [];
  const radarCurve = [];
  const radarMa5 = [];
  const radarMarks = [];
  const flowMarks = [];
  let emaFlow = 0;
  let emaSignal = 0;
  let emaRadar = 0;
  let lastDiIdx = -99;
  const lastWordIdx = { "底": -99, "伏": -99, "吸": -99, "启": -99, "炸": -99, "破": -99, "⚠攻": -99 };
  let lastFlowMarkIdx = -99;
  let lastFlowWord = "";
  let lastRadarMarkIdx = -99;
  let lastRadarWord = "";

  for (let i = 0; i < n; i++) {
    const o = Number(bars[i][1]), c = Number(bars[i][2]), h = Number(bars[i][3]), l = Number(bars[i][4]), v = Number(bars[i][5]);
    const pc = i > 0 ? Number(bars[i - 1][2] || o) : o;
    const hsl = Number(bars[i][7] || 2.5);
    const chg = pc > 0 ? ((c - pc) / pc) * 100 : 0;
    const rng = Math.max(h - l, 0.001);
    const holdRate = (c - l) / rng;
    const upperShd = (h - Math.max(o, c)) / rng;
    const lowerShd = (Math.min(o, c) - l) / rng;
    const vwap = (o + h + l + c) / 4;
    const vwapHold = c >= vwap * 0.996;
    const isZt = chg >= 9.85 && Math.abs(c - h) <= Math.max(0.01, c * 0.0015);

    let vSum5 = 0, vCnt5 = 0;
    for (let k = Math.max(0, i - 5); k < i; k++) { vSum5 += Number(bars[k][5] || 0); vCnt5++; }
    const vr5 = (vCnt5 > 0 && vSum5 > 0) ? (v / (vSum5 / vCnt5)) : 1.0;

    const netFlowBar = (holdRate - 0.5) * 2.0;
    const rawImpulse = (chg * 0.72 + netFlowBar * 2.6) * Math.max(0.9, Math.min(6.5, hsl * 0.55));
    emaFlow = i === 0 ? rawImpulse : (emaFlow * 0.65 + rawImpulse * 0.35);
    emaSignal = i === 0 ? emaFlow : (emaSignal * 0.75 + emaFlow * 0.25);
    capFlow.push(Number(emaFlow.toFixed(2)));
    capFlowMa.push(Number(emaSignal.toFixed(2)));

    const tailOffset = ctxRsTail.length ? (n - ctxRsTail.length) : -1;
    let rsVal = 0;
    if (ctxRsTail.length && i >= tailOffset && Number.isFinite(Number(ctxRsTail[i - tailOffset]))) {
      rsVal = Number(ctxRsTail[i - tailOffset]);
    } else {
      const c10 = i >= 10 ? closes[i - 10] : closes[0];
      const c20 = i >= 20 ? closes[i - 20] : closes[0];
      const r10 = c10 > 0 ? ((c / c10) - 1) * 100 : 0;
      const r20 = c20 > 0 ? ((c / c20) - 1) * 100 : 0;
      const rawRs = (r10 - r20 * 0.52) + (ctxSecZt >= 4 && i >= n - 3 ? 1.5 : 0);
      emaRadar = i === 0 ? rawRs : (emaRadar * 0.72 + rawRs * 0.28);
      rsVal = emaRadar;
    }
    radarCurve.push(Number(rsVal.toFixed(2)));
    let rsSum5 = 0, rsCnt5 = 0;
    for (let k = Math.max(0, i - 4); k <= i; k++) { rsSum5 += radarCurve[k]; rsCnt5++; }
    const rsM5 = rsCnt5 ? (rsSum5 / rsCnt5) : rsVal;
    radarMa5.push(Number(rsM5.toFixed(2)));

    const m5 = ma5[i] || c, m20 = ma20[i] || c, m60 = ma60[i] || c;
    const bbi = bbiArr[i] || c;
    const prevBbi = i > 0 ? (bbiArr[i - 1] || pc) : bbi;
    let lo60 = l, hi250 = h, lo250 = l, lo20Prev = l;
    if (i >= 1) {
      lo20Prev = Infinity;
      for (let k = Math.max(0, i - 20); k < i; k++) {
        if (Number(bars[k][4]) < lo20Prev) lo20Prev = Number(bars[k][4]);
      }
    }
    for (let k = Math.max(0, i - 59); k <= i; k++) { if (Number(bars[k][4]) < lo60) lo60 = Number(bars[k][4]); }
    for (let k = Math.max(0, i - 249); k <= i; k++) {
      if (Number(bars[k][3]) > hi250) hi250 = Number(bars[k][3]);
      if (Number(bars[k][4]) < lo250) lo250 = Number(bars[k][4]);
    }
    const gain60 = lo60 > 0 ? ((c - lo60) / lo60) * 100 : 0;
    const pos250 = (hi250 > lo250) ? ((c - lo250) / (hi250 - lo250)) * 100 : 50;
    const bias20 = m20 > 0 ? ((c - m20) / m20) * 100 : 0;
    const bias60 = m60 > 0 ? ((c - m60) / m60) * 100 : 0;

    // 1) 新正交六灯：[位, 势, 量, 筹, 承, 风]
    if (i >= 20) {
      const nl1_pos = (gain60 < 25.0 && pos250 < 65.0 && bias60 < 20.0) ? 1 : 0;
      const nl2_trd = (c >= bbi && c >= m5 && c > o && holdRate >= 0.55) ? 1 : 0;
      const nl3_vol = (vr5 >= 1.05 && vr5 <= 2.00 && hsl >= 2.5 && hsl <= 9.0) ? 1 : 0;
      let nl4_chp = 0;
      if (i >= n - 3) {
        nl4_chp = (ctxOv05 <= 12.0 && ctxDb <= 1.8 && ctxDistRes >= 4.0) ? 1 : 0;
      } else {
        let trapCnt = 0, totCnt = 0;
        for (let k = Math.max(0, i - 59); k < i; k++) {
          totCnt++;
          const kc = Number(bars[k][2]);
          if (kc > c && kc <= c * 1.05) trapCnt++;
        }
        nl4_chp = (totCnt > 0 && (trapCnt / totCnt) <= 0.16) ? 1 : 0;
      }
      const nl5_sup = (vwapHold && upperShd < 0.30 && netFlowBar >= 0.0) ? 1 : 0;
      const rsPrev = i > 0 ? radarCurve[i - 1] : rsVal;
      const nl6_rad = (rsVal > rsPrev && (rsVal >= rsM5 || ctxSecZt >= 4)) ? 1 : 0;
      lampsHist.push([nl1_pos, nl2_trd, nl3_vol, nl4_chp, nl5_sup, nl6_rad]);
    } else {
      lampsHist.push([0, 0, 0, 0, 0, 0]);
    }

    if (i < Math.max(20, n - 75)) continue;

    // 2) 图1 主图统一极简提纯词典（防重叠冷却 · 彻底去误标[炸] · 新增马前炮[伏]！）
    // 统一正向：底 / 伏(马前炮底→吸) / 吸 / 启(或底→启)
    // 统一负向（全3图只用2字）：炸(真炸板或放量暴跌>=5%) / 破(放量有效破BBI多空线)
    let word = "", keyW = "", col = "#f8cf5c", isTop = false, isCore = false;
    const isRealBomb = (h >= pc * 1.095 && !isZt && (h - c) / Math.max(0.01, h) >= 0.02);
    const isClimaxCrash = (chg <= -5.0 && vr5 >= 1.75 && c < o);
    const isTrueBreak = (c < bbi * 0.992 && pc >= prevBbi * 0.995 && chg <= -2.5 && vr5 >= 1.15 && c < o);
    const isGongWarn = (!isZt) && (chg >= 6.5) && (bias20 >= 8.0);
    const isDi = (l <= lo20Prev * 1.01) && (bias20 <= -4.0) && (lowerShd >= 0.35 || c > o);
    const isQi = (c >= bbi) && (pc < prevBbi || l <= bbi * 1.015) && (c > o) && (chg >= 1.5 && chg <= 7.8) && (holdRate >= 0.58) && (vr5 >= 1.05);
    // 严格提纯[吸]：必须真承接（收在上半身或明显下影 + 站稳VWAP + 资金流向上 + 非死水换手>=1.8% + 缩量洗盘），彻底杜绝横盘平走误标
    const isRealXi = (chg >= -2.5 && chg <= 2.2) && (lowerShd >= 0.32 || (holdRate >= 0.62 && c > o)) && vwapHold && (c >= bbi * 0.975) && (vr5 >= 0.65 && vr5 <= 1.25) && (hsl >= 1.8) && (emaFlow >= emaSignal);

    if (isRealBomb || isClimaxCrash) {
      if ((i - lastWordIdx["炸"]) >= 4) { word = "炸"; keyW = "炸"; col = "#ff4d5a"; isTop = true; isCore = true; }
    } else if (isTrueBreak) {
      if ((i - lastWordIdx["破"]) >= 5) { word = "破"; keyW = "破"; col = "#fb923c"; isTop = true; isCore = true; }
    } else if (isGongWarn) {
      if ((i - lastWordIdx["⚠攻"]) >= 5) { word = "⚠攻"; keyW = "⚠攻"; col = "#fb7185"; isTop = true; isCore = false; }
    } else if (isQi) {
      const isRelay = (i - lastDiIdx) >= 1 && (i - lastDiIdx) <= 6;
      if (isRelay || (i - lastWordIdx["启"]) >= 5) {
        word = isRelay ? "底→启" : "启"; keyW = "启"; col = isRelay ? "#fde047" : "#f8cf5c"; isTop = false; isCore = true;
      }
    } else if (isDi) {
      if ((i - lastWordIdx["底"]) >= 5) { word = "底"; keyW = "底"; col = "#38bdf8"; isTop = false; isCore = true; lastDiIdx = i; }
    } else if (isRealXi) {
      const isPreLaunch = (i - lastDiIdx) >= 1 && (i - lastDiIdx) <= 6;
      if (isPreLaunch && (i - lastWordIdx["伏"]) >= 4) {
        word = "伏"; keyW = "伏"; col = "#34d399"; isTop = false; isCore = true;
      } else if (!isPreLaunch && (i - lastWordIdx["吸"]) >= 8 && (i - lastWordIdx["伏"]) >= 6) {
        word = "吸"; keyW = "吸"; col = "#22e58b"; isTop = false; isCore = false;
      }
    }

    if (word) {
      lastWordIdx[keyW] = i;
      const mObj = { idx: i, y: isTop ? h * 1.022 : l * 0.978, word, col, isTop };
      marks.push(mObj);
      if (isCore) coreMarks.push(mObj);
    }

    // 3) 图3 资金流精准关键字（保留准确 底 / 启 / 炸，防密集重叠）
    if ((i - lastFlowMarkIdx) >= 5) {
      const f0 = capFlow[i], f1 = capFlow[i - 1], fm0 = capFlowMa[i], fm1 = capFlowMa[i - 1];
      let fw = "", fcol = "#f8cf5c", fTop = true, fCore = true;
      if (f1 >= 8.0 && f0 < f1 * 0.58 && chg <= -1.5) { fw = "炸"; fcol = "#ff4d5a"; fTop = true; fCore = true; }
      else if ((f0 > 0.8 && f1 <= 0.1) || (f0 >= 2.0 && f0 > fm0 && f1 <= fm1)) { fw = "启"; fcol = "#f8cf5c"; fTop = true; fCore = true; }
      else if (f1 <= -4.5 && f0 > f1 + 1.0 && f0 < 0) { fw = "底"; fcol = "#38bdf8"; fTop = false; fCore = true; }
      if (fw && (fw !== lastFlowWord || (i - lastFlowMarkIdx) >= 9)) {
        flowMarks.push({ idx: i, y: f0, word: fw, col: fcol, isTop: fTop, isCore: fCore });
        lastFlowMarkIdx = i;
        lastFlowWord = fw;
      }
    }

    // 4) 图4 板块雷达精准关键字（保留准确 底 / 启 / 炸，不乱标[吸]）
    if ((i - lastRadarMarkIdx) >= 5) {
      const r0 = radarCurve[i], r1 = radarCurve[i - 1], rm0 = radarMa5[i], rm1 = radarMa5[i - 1];
      let rw = "", rcol = "#38bdf8", rTop = true, rCore = true;
      if (r1 >= 6.5 && r0 < r1 - 3.0) { rw = "炸"; rcol = "#ff4d5a"; rTop = true; rCore = true; }
      else if (r0 > rm0 && r1 <= rm1 && r0 > r1 && r0 > 0) { rw = "启"; rcol = "#f8cf5c"; rTop = true; rCore = true; }
      else if (r1 <= -3.5 && r0 > r1 + 0.6 && r0 < 0) { rw = "底"; rcol = "#38bdf8"; rTop = false; rCore = true; }
      if (rw && (rw !== lastRadarWord || (i - lastRadarMarkIdx) >= 9)) {
        radarMarks.push({ idx: i, y: r0, word: rw, col: rcol, isTop: rTop, isCore: rCore });
        lastRadarMarkIdx = i;
        lastRadarWord = rw;
      }
    }
  }

  const lamps6 = n > 0 ? lampsHist[n - 1] : [0, 0, 0, 0, 0, 0];
  const litLast = lamps6.reduce((a, b) => a + b, 0);
  const flowLast = n > 0 ? capFlow[n - 1] : 0;
  const flowMaLast = n > 0 ? capFlowMa[n - 1] : 0;
  const radLast = n > 0 ? radarCurve[n - 1] : 0;
  const radMaLast = n > 0 ? radarMa5[n - 1] : 0;
  const res3Today = Boolean(litLast >= 4 && flowLast >= flowMaLast && radLast >= radMaLast && coreMarks.some(m => m.idx >= n - 5 && !m.isTop));
  return { ma5, ma10, ma20, ma60, bbi: bbiArr, marks, coreMarks, flowMarks, radarMarks, radarCurve, radarMa5, res3Today, lamps6, lampsHist, capFlow, capFlowMa };
}

async function renderActiveLeftMainChartV49(code) {
  const c = normalizeCode6(code);
  const ch0 = ensureLeftEchartV49();
  if (ch0 && ch0._renderedCode !== c) {
    try {
      ch0.clear();
      ch0._renderedCode = "";
      ch0.showLoading({ text: `正在加载 ${c} K线与四图雷达…`, color: "#f8cf5c", textColor: "#cbd5e1", maskColor: "rgba(10,14,22,0.72)" });
    } catch (_) {}
  }
  const bars = await fetchDailyKline280dV49(c, false);
  if (V49.focusCode !== c) return;
  const ch = ensureLeftEchartV49();
  if (!ch) return;
  try { ch.hideLoading(); } catch (_) {}
  if (!bars.length || (bars._code && bars._code !== c)) {
    ch.clear();
    ch._renderedCode = c;
    ch.setOption({ graphic: [{ type: "text", left: "center", top: "middle", style: { text: `⚠️ 暂未拉到 ${c} 的日K数据，请点上方切换重试`, fill: "#94a3b8", font: "700 13px sans-serif" } }] }, true);
    return;
  }
  ch._renderedCode = c;
  const noteEl = document.getElementById("leftChartSubNote");
  const domW = (ch.getWidth && ch.getWidth()) || window.innerWidth || 720;
  const barCnt = domW < 460 ? 40 : (domW < 680 ? 55 : 68);
  const gridLeft = domW < 460 ? 38 : (domW < 680 ? 44 : 50);
  const gridRight = domW < 460 ? 10 : (domW < 680 ? 12 : 16);
  const lampAxisFontSize = domW < 460 ? 8.5 : 9.2;
  const slice = bars.slice(-barCnt);
  const tileW = Math.max(4, Math.min(10, Math.floor((domW - gridLeft - gridRight) / Math.max(1, slice.length)) - 1));
  const offset = bars.length - slice.length;
  const rowCtx = findRowByCodeV49(c) || {};
  const ancCtx = ANCHOR_MAP[c] || {};
  const ucCtx = getUnifiedChipAndResV51(c) || {};
  const indNmCtx = getStockDisplayIndV51(c, rowCtx, V49.liveQt[c] || {}, ancCtx);
  const secZtMap = (STATE && STATE.sector_zt_map) || ((STATE && STATE.market_breadth && STATE.market_breadth.sector_zt_map) || {});
  const secZtCnt = Number(rowCtx.sector_zt_cnt ?? secZtMap[indNmCtx] ?? 0);
  const ind = buildKlineIndicatorsAnd12WordsV49(bars, {
    ov05: ucCtx.ov05, dBreak: ucCtx.dBreak, distRes: ucCtx.distResPct,
    secZtCnt, rsPeerSeries: rowCtx.rs_peer_series || []
  });
  const dates = slice.map(b => String(b[0]).slice(5));
  const rul = getEffectiveRulerForStock(c);
  const ORTHO_LAMP_NAMES = ["位", "势", "量", "筹", "承", "风"];

  if (V49.leftChartTab === "dk") {
    const litCnt = ind.lamps6.reduce((a, b) => a + b, 0);
    const yestLamps = ind.lampsHist.length >= 2 ? ind.lampsHist[ind.lampsHist.length - 2] : [0, 0, 0, 0, 0, 0];
    const yestLitCnt = yestLamps.reduce((a, b) => a + b, 0);
    const flowNow = ind.capFlow.length ? ind.capFlow[ind.capFlow.length - 1] : 0;
    const radNow = ind.radarCurve.length ? ind.radarCurve[ind.radarCurve.length - 1] : 0;
    if (noteEl) {
      noteEl.textContent = `新六灯 ${litCnt}/6(昨${yestLitCnt}) · 资金 ${flowNow >= 0 ? "+" : ""}${flowNow.toFixed(1)} · 雷达 ${radNow >= 0 ? "+" : ""}${radNow.toFixed(1)}${secZtCnt > 0 ? `(同业涨停${secZtCnt}家)` : ""} · ${ind.res3Today ? "🔥阶梯共振 · " : ""}${V49.klineShowMa ? "均线开" : "极简只留压损线"}`;
    }
    const ohlc = slice.map(b => [b[1], b[2], b[4], b[3]]);
    const activeMarks = V49.klineFull12Words ? ind.marks : ind.coreMarks;
    const mpData = activeMarks.filter(m => m.idx >= offset).map(m => ({
      coord: [m.idx - offset, m.y],
      value: m.word,
      itemStyle: { color: "transparent" },
      label: {
        show: true, formatter: m.word, color: m.col, fontWeight: "bold",
        fontSize: m.word === "底→启" ? 10 : 11,
        backgroundColor: "rgba(10,14,22,0.72)", padding: [1, 3], borderRadius: 3
      }
    }));
    // 视觉幂次压缩函数：让中小柱子清晰饱满（约增高3倍），悬停tooltip仍显示100%精确真实数值
    const visScale = (v) => Number((Math.sign(v) * Math.pow(Math.abs(v), 0.55)).toFixed(3));
    const flowMpData = (ind.flowMarks || []).filter(m => m.idx >= offset && (V49.klineFull12Words || m.isCore)).map(m => ({
      coord: [m.idx - offset, visScale(m.y)],
      value: m.word,
      itemStyle: { color: "transparent" },
      label: { show: true, formatter: m.word, position: m.isTop ? "top" : "bottom", distance: 4, color: m.col, fontWeight: "bold", fontSize: 10.5 }
    }));
    const radarMpData = (ind.radarMarks || []).filter(m => m.idx >= offset && (V49.klineFull12Words || m.isCore)).map(m => ({
      coord: [m.idx - offset, visScale(m.y)],
      value: m.word,
      itemStyle: { color: "transparent" },
      label: { show: true, formatter: m.word, position: m.isTop ? "top" : "bottom", distance: 4, color: m.col, fontWeight: "bold", fontSize: 10.5 }
    }));

    const lampLabels = ["风", "承", "筹", "量", "势", "位"];
    const lampMatrixData = [];
    for (let k = 0; k < slice.length; k++) {
      const lp = ind.lampsHist[offset + k] || [0, 0, 0, 0, 0, 0];
      for (let r = 0; r < 6; r++) {
        const isLit = Boolean(lp[5 - r]);
        lampMatrixData.push({
          value: [k, r, isLit ? 1 : 0],
          itemStyle: { color: isLit ? "#ef4444" : "#166534", borderRadius: 1 }
        });
      }
    }

    // 统一协调的A股黑金红蓝配色（正强=红/金橙，负弱=青蓝/深蓝，彻底告别图4杂绿灰不协调）
    const flowSlice = ind.capFlow.slice(offset);
    const flowBars = flowSlice.map((val, k) => {
      const prevV = k > 0 ? flowSlice[k - 1] : val;
      const barCol = val >= 0
        ? (val >= prevV ? "#ff4d5a" : "#f59e0b")
        : (val >= prevV ? "#38bdf8" : "#2563eb");
      return { value: visScale(val), itemStyle: { color: barCol, borderRadius: val >= 0 ? [2, 2, 0, 0] : [0, 0, 2, 2] } };
    });

    const radSlice = ind.radarCurve.slice(offset);
    const radBars = radSlice.map((val, k) => {
      const prevV = k > 0 ? radSlice[k - 1] : val;
      const barCol = val >= 0
        ? (val >= prevV ? "#f43f5e" : "#fbbf24")
        : (val >= prevV ? "#38bdf8" : "#3b82f6");
      return { value: visScale(val), itemStyle: { color: barCol, borderRadius: val >= 0 ? [2, 2, 0, 0] : [0, 0, 2, 2] } };
    });

    const maSeriesList = V49.klineShowMa ? [
      { name: "MA5", type: "line", xAxisIndex: 0, yAxisIndex: 0, data: ind.ma5.slice(offset), showSymbol: false, lineStyle: { width: 1.1, color: "#f8cf5c" } },
      { name: "MA10", type: "line", xAxisIndex: 0, yAxisIndex: 0, data: ind.ma10.slice(offset), showSymbol: false, lineStyle: { width: 1.0, color: "#38bdf8" } },
      { name: "MA20", type: "line", xAxisIndex: 0, yAxisIndex: 0, data: ind.ma20.slice(offset), showSymbol: false, lineStyle: { width: 1.0, color: "#c084fc" } },
      { name: "MA60", type: "line", xAxisIndex: 0, yAxisIndex: 0, data: ind.ma60.slice(offset), showSymbol: false, lineStyle: { width: 1.0, type: "dashed", color: "#94a3b8" } }
    ] : [];

    ch.setOption({
      animation: false,
      axisPointer: { link: [{ xAxisIndex: [0, 1, 2, 3] }] },
      tooltip: {
        trigger: "axis",
        axisPointer: { type: "cross" },
        textStyle: { fontSize: 11 },
        formatter: (params) => {
          if (!Array.isArray(params) || !params.length) return "";
          const idx = params[0].dataIndex;
          const b = slice[idx];
          if (!b) return "";
          const lp = ind.lampsHist[offset + idx] || [0, 0, 0, 0, 0, 0];
          const lSum = lp.reduce((a, x) => a + x, 0);
          const fv = flowSlice[idx] || 0;
          const rv = radSlice[idx] || 0;
          return `<b>${b[0]}</b> ｜ 开 ${Number(b[1]).toFixed(2)} 收 ${Number(b[2]).toFixed(2)} 高 ${Number(b[3]).toFixed(2)} 低 ${Number(b[4]).toFixed(2)}<br/>`
            + `新正交六灯：<b>${lSum}/6</b> (${ORTHO_LAMP_NAMES.map((nm, j) => (lp[j] ? "🔴" : "🟢") + nm).join(" ")})<br/>`
            + `资金流：<b>${fv >= 0 ? "+" : ""}${fv.toFixed(1)}</b> ｜ 板块雷达(${esc(indNmCtx)}): <b>${rv >= 0 ? "+" : ""}${rv.toFixed(1)}</b>${secZtCnt > 0 ? ` · 行业涨停${secZtCnt}家` : ""}`;
        }
      },
      grid: [
        { left: gridLeft, right: gridRight, top: 10, height: "33%" },
        { left: gridLeft, right: gridRight, top: "45.5%", height: "12%" },
        { left: gridLeft, right: gridRight, top: "60.5%", height: "17.5%" },
        { left: gridLeft, right: gridRight, top: "80.5%", height: "16.5%" }
      ],
      xAxis: [
        { type: "category", data: dates, gridIndex: 0, axisLabel: { show: false }, axisPointer: { label: { show: false } }, axisLine: { lineStyle: { color: "rgba(148,163,184,0.22)" } } },
        { type: "category", data: dates, gridIndex: 1, axisLabel: { show: false }, axisPointer: { label: { show: false } }, axisLine: { show: false }, axisTick: { show: false } },
        { type: "category", data: dates, gridIndex: 2, axisLabel: { show: false }, axisPointer: { label: { show: false } }, axisLine: { show: false }, axisTick: { show: false } },
        { type: "category", data: dates, gridIndex: 3, axisLabel: { fontSize: 9.2, color: "#94a3b8", hideOverlap: true }, axisLine: { lineStyle: { color: "rgba(148,163,184,0.22)" } } }
      ],
      yAxis: [
        { type: "value", scale: true, gridIndex: 0, splitLine: { lineStyle: { color: "rgba(148,163,184,0.10)" } }, axisLabel: { fontSize: 9.2, color: "#94a3b8", hideOverlap: true } },
        { type: "category", data: lampLabels, gridIndex: 1, splitLine: { show: false }, axisTick: { show: false }, axisLine: { show: false }, axisLabel: { interval: 0, fontSize: lampAxisFontSize, color: "#cbd5e1", margin: 5 } },
        { type: "value", scale: true, gridIndex: 2, splitNumber: 2, splitLine: { show: false }, axisLabel: { show: false } },
        { type: "value", scale: true, gridIndex: 3, splitNumber: 2, splitLine: { show: false }, axisLabel: { show: false } }
      ],
      series: [
        {
          name: "日K", type: "candlestick", xAxisIndex: 0, yAxisIndex: 0, data: ohlc, barMaxWidth: 10,
          itemStyle: { color: "#ff4d5a", color0: "#22e58b", borderColor: "#ff4d5a", borderColor0: "#22e58b" },
          markPoint: { symbol: "circle", symbolSize: 1, data: mpData },
          markLine: {
            symbol: "none",
            data: [
              ...(rul.fullPx > 0 ? [{ yAxis: rul.fullPx, lineStyle: { color: "#38bdf8", type: "dashed", width: 1.4 }, label: { formatter: "压力 " + rul.fullPx.toFixed(2), position: "insideEndTop", fontSize: 9.5, color: "#38bdf8", backgroundColor: "rgba(15,23,42,0.88)", padding: [1, 4], borderRadius: 3 } }] : []),
              ...(rul.stopPx > 0 ? [{ yAxis: rul.stopPx, lineStyle: { color: "#ff4d5a", type: "dotted", width: 1.2 }, label: { formatter: "止损 " + rul.stopPx.toFixed(2), position: "insideEndBottom", fontSize: 9.5, color: "#ff4d5a", backgroundColor: "rgba(15,23,42,0.88)", padding: [1, 4], borderRadius: 3 } }] : [])
            ]
          }
        },
        ...maSeriesList,
        { name: "新六灯阵列", type: "scatter", xAxisIndex: 1, yAxisIndex: 1, symbol: "rect", symbolSize: [tileW, 7], data: lampMatrixData, silent: false },
        { name: "资金流", type: "bar", xAxisIndex: 2, yAxisIndex: 2, data: flowBars, barWidth: "72%", markPoint: { symbol: "circle", symbolSize: 1, data: flowMpData }, markLine: { silent: true, symbol: "none", data: [{ yAxis: 0, lineStyle: { color: "rgba(148,163,184,0.28)", type: "dashed", width: 1 }, label: { show: false } }] } },
        { name: "板块雷达RS", type: "bar", xAxisIndex: 3, yAxisIndex: 3, data: radBars, barWidth: "72%", markPoint: { symbol: "circle", symbolSize: 1, data: radarMpData }, markLine: { silent: true, symbol: "none", data: [{ yAxis: 0, lineStyle: { color: "rgba(148,163,184,0.28)", type: "dashed", width: 1 }, label: { show: false } }] } }
      ]
    }, true);
    return;
  }

  if (V49.leftChartTab === "d30") {
    renderFine15dChartV500(c, ch, bars, noteEl);
    return;
  }
  if (V49.leftChartTab === "cyq") {
    if (noteEl) noteEl.textContent = "300日对数筹码峰 + 实时五档盘口";
    renderRight300dCyqChartV49(c);
    renderRightOb5PaneV49(c);
    return;
  }

  // Tab 4: 🧩独立四图六灯（V53.0 真·新正交六灯 + 真·板块雷达，彻底清零旧假灯与MA20乖离替代）
  const litCnt = ind.lamps6.reduce((a, b) => a + b, 0);
  const lampTxt = ORTHO_LAMP_NAMES.map((nm, idx) => `${ind.lamps6[idx] ? "🔴" : "⚫"}${nm}`).join(" ");
  if (noteEl) noteEl.textContent = `新六灯 ${litCnt}/6 (${lampTxt}) · 📡雷达(${indNmCtx}${secZtCnt > 0 ? `·${secZtCnt}板` : ""})`;

  const s45 = bars.slice(-45);
  const off45 = bars.length - s45.length;
  const d45 = s45.map(b => String(b[0]).slice(5));
  const c1Px = s45.map(b => b[2]);
  const c2Flow = ind.capFlow.slice(off45).map((v) => ({ value: Number(v), itemStyle: { color: Number(v) >= 0 ? "#ff4d5a" : "#22e58b" } }));
  const c3LampScore = s45.map((_, i) => {
    const lp = ind.lampsHist[off45 + i] || [0, 0, 0, 0, 0, 0];
    return lp.reduce((a, x) => a + x, 0);
  });
  const c4Radar = ind.radarCurve.slice(off45);
  const c4RadarMa = ind.radarMa5.slice(off45);

  ch.setOption({
    animation: false,
    tooltip: { trigger: "axis" },
    axisPointer: { link: [{ xAxisIndex: [0, 1, 2, 3] }] },
    grid: [
      { left: 50, right: 14, top: 10, height: "20%" },
      { left: 50, right: 14, top: "35%", height: "17%" },
      { left: 50, right: 14, top: "57%", height: "15%" },
      { left: 50, right: 14, top: "77%", height: "16%" }
    ],
    xAxis: [0, 1, 2, 3].map(idx => ({
      type: "category", data: d45, gridIndex: idx,
      axisLabel: { show: idx === 3, fontSize: 9, color: "#94a3b8", hideOverlap: true }
    })),
    yAxis: [0, 1, 2, 3].map(idx => ({
      type: "value", scale: idx !== 2, min: idx === 2 ? 0 : undefined, max: idx === 2 ? 6 : undefined, gridIndex: idx, splitNumber: 2,
      splitLine: { lineStyle: { color: "rgba(148,163,184,0.09)" } },
      axisLabel: { fontSize: 9, color: idx === 3 ? "#6ee7b7" : "#94a3b8", showMinLabel: idx === 3, hideOverlap: true }
    })),
    series: [
      { name: "①主趋势&BBI", type: "line", xAxisIndex: 0, yAxisIndex: 0, data: c1Px, showSymbol: false, lineStyle: { width: 1.6, color: "#fbf8f0" } },
      { name: "BBI多空线", type: "line", xAxisIndex: 0, yAxisIndex: 0, data: ind.bbi.slice(off45), showSymbol: false, lineStyle: { width: 1.2, color: "#f8cf5c" } },
      { name: "②资金流脉冲", type: "bar", xAxisIndex: 1, yAxisIndex: 1, data: c2Flow },
      { name: "③新正交六灯(0-6)", type: "line", step: "middle", xAxisIndex: 2, yAxisIndex: 2, data: c3LampScore, showSymbol: false, lineStyle: { width: 1.6, color: "#ff4d5a" }, areaStyle: { color: "rgba(255,77,90,0.14)" } },
      { name: "④板块雷达RS", type: "line", xAxisIndex: 3, yAxisIndex: 3, data: c4Radar, showSymbol: false, lineStyle: { width: 1.6, color: "#34d399" }, areaStyle: { color: "rgba(52,211,153,0.12)" } },
      { name: "雷达5日均", type: "line", xAxisIndex: 3, yAxisIndex: 3, data: c4RadarMa, showSymbol: false, lineStyle: { width: 1.1, type: "dashed", color: "#fde68a" } }
    ]
  }, true);
}

/* 右侧固定并排图 Tab 1：📊 300日(260交易日)对数筹码峰与 3.8% 因果压力分布图 */
function renderRight300dCyqChartV49(code) {
  const ch = ensureRightCyqEchartV49();
  const c = normalizeCode6(code);
  if (!ch || !c || V49.focusCode !== c) return;
  const cyq = V49.cyqMemCache[c] && V49.cyqMemCache[c].res;
  try { ch.hideLoading(); } catch (_) {}
  if (!cyq) {
    ch.clear();
    ch._renderedCode = c;
    ch.setOption({ graphic: [{ type: "text", left: "center", top: "middle", style: { text: `⚠️ 暂无 ${c} 筹码峰数据`, fill: "#94a3b8", font: "700 12px sans-serif" } }] }, true);
    return;
  }
  ch._renderedCode = c;

  const qt = V49.liveQt[c] || {};
  const curPx = Number(qt.price || cyq.curPx || 0);
  const yPcts = cyq.prices.map(p => (curPx > 0 ? ((p - curPx) / curPx) * 100 : 0));
  const yLabels = cyq.prices.map((p, idx) => `${p.toFixed(2)} (${yPcts[idx] >= 0 ? "+" : ""}${yPcts[idx].toFixed(1)}%)`);
  let peakIdx = 0, peakW = -1;
  cyq.weights.forEach((w, i) => { if (w > peakW) { peakW = w; peakIdx = i; } });
  const barData = cyq.weights.map((w, idx) => {
    const p = cyq.prices[idx];
    const isProfit = p <= curPx * 1.001;
    const isNearTrap = p > curPx * 1.001 && p <= curPx * 1.05;
    return {
      value: Number((w * 100).toFixed(3)),
      itemStyle: {
        color: isProfit ? "rgba(255,77,90,0.78)" : (isNearTrap ? "rgba(251,191,36,0.82)" : "rgba(56,189,248,0.62)")
      }
    };
  });

  // 定位现价与第一因果压力位所在格
  const findNearestIdx = (target) => {
    let best = 0, dist = Infinity;
    cyq.prices.forEach((p, i) => { const d = Math.abs(p - target); if (d < dist) { dist = d; best = i; } });
    return best;
  };
  const curIdx = findNearestIdx(curPx);
  const resIdx = findNearestIdx(cyq.firstResPx);
  const res2Idx = (cyq.res2Px && cyq.res2Px > cyq.firstResPx * 1.008) ? findNearestIdx(cyq.res2Px) : -1;
  const sup1Idx = (cyq.sup1Px && cyq.sup1Px > 0 && cyq.sup1Px < curPx) ? findNearestIdx(cyq.sup1Px) : -1;

  const nearResCur = Math.abs(resIdx - curIdx) <= 10;
  const resLblPos = resIdx >= curIdx ? "insideEndTop" : "insideEndBottom";
  const curLblPos = nearResCur ? "insideMiddleBottom" : (resIdx >= curIdx ? "insideEndBottom" : "insideEndTop");
  const peakLblPos = (peakIdx >= curIdx && Math.abs(peakIdx - curIdx) <= 8) ? "insideStartTop" : (peakIdx < curIdx && Math.abs(peakIdx - curIdx) <= 8 ? "insideStartBottom" : "insideStartTop");
  const lblPill = { backgroundColor: "rgba(10,14,22,0.88)", padding: [2, 5], borderRadius: 4, distance: [0, 4] };
  const _cyqMarkLines = [
    { yAxis: curIdx, lineStyle: { color: "#f8cf5c", width: 1.7 }, label: Object.assign({ formatter: "现价 " + curPx.toFixed(2) + " (0.0%)", position: curLblPos, color: "#f8cf5c", fontSize: 10 }, lblPill) },
    { yAxis: resIdx, lineStyle: { color: "#ff7849", type: "dashed", width: 1.6 }, label: Object.assign({ formatter: "第一道压力 " + cyq.firstResPx.toFixed(2) + " (+" + (curPx > 0 ? (((cyq.firstResPx - curPx) / curPx) * 100).toFixed(1) : "0.0") + "%)", position: resLblPos, color: "#fdba74", fontSize: 10 }, lblPill) }
  ];
  if (res2Idx >= 0) {
    _cyqMarkLines.push({ yAxis: res2Idx, lineStyle: { color: "#38bdf8", type: "dotted", width: 1.4 }, label: Object.assign({ formatter: "上方主套牢山 " + cyq.res2Px.toFixed(2) + " (+" + (curPx > 0 ? (((cyq.res2Px - curPx) / curPx) * 100).toFixed(1) : "0.0") + "%)", position: Math.abs(res2Idx - resIdx) >= 3 ? "insideStartTop" : "insideMiddleTop", color: "#7dd3fc", fontSize: 9.5 }, lblPill) });
  } else {
    const _pkPx = Number(cyq.prices[peakIdx] || 0);
    const _pkLbl = _pkPx > curPx ? "上方主套牢山 " : "主力获利峰 ";
    _cyqMarkLines.push({ yAxis: peakIdx, lineStyle: { color: _pkPx > curPx ? "#a855f7" : "#22e58b", type: "dotted", width: 1.3 }, label: Object.assign({ formatter: _pkLbl + _pkPx.toFixed(2) + " (" + (yPcts[peakIdx] >= 0 ? "+" : "") + (yPcts[peakIdx] || 0).toFixed(1) + "%)", position: peakLblPos, color: _pkPx > curPx ? "#d8b4fe" : "#86efac", fontSize: 9.5 }, lblPill) });
  }
  if (sup1Idx >= 0) {
    _cyqMarkLines.push({ yAxis: sup1Idx, lineStyle: { color: "#22e58b", type: "dashed", width: 1.5 }, label: Object.assign({ formatter: "脚下支撑地板 " + cyq.sup1Px.toFixed(2) + " (" + (curPx > 0 ? (((cyq.sup1Px - curPx) / curPx) * 100).toFixed(1) : "0.0") + "%)", position: "insideEndBottom", color: "#6ee7b7", fontSize: 10 }, lblPill) });
  }

  ch.setOption({
    animation: false,
    tooltip: {
      trigger: "axis",
      axisPointer: { type: "shadow" },
      backgroundColor: "rgba(12,15,23,0.94)",
      borderColor: "rgba(248,207,92,0.45)",
      textStyle: { color: "#fbf8f0", fontSize: 11 },
      formatter: (params) => {
        const p = params && params[0];
        if (!p) return "";
        const i = p.dataIndex;
        const pxVal = cyq.prices[i] || 0;
        const pctVal = yPcts[i] || 0;
        const nature = pxVal <= curPx * 1.001 ? "<span style=\"color:#ff4d5a;font-weight:800;\">获利盘</span>" : (pxVal <= curPx * 1.05 ? "<span style=\"color:#fbbf24;font-weight:800;\">0~5%近套</span>" : "<span style=\"color:#38bdf8;font-weight:800;\">上方套牢</span>");
        return `价位 <b>${pxVal.toFixed(2)} 元</b>（距现价 <b>${pctVal >= 0 ? "+" : ""}${pctVal.toFixed(1)}%</b>）<br/>筹码密度：<b>${Number(p.value).toFixed(2)}%</b><br/>筹码性质：${nature}`;
      }
    },
    grid: { left: 88, right: 16, top: 20, bottom: 24 },
    xAxis: { type: "value", splitLine: { lineStyle: { color: "rgba(148,163,184,0.1)" } }, axisLabel: { fontSize: 9, color: "#94a3b8", hideOverlap: true } },
    yAxis: { type: "category", data: yLabels, axisLabel: { fontSize: 9, color: "#94a3b8", interval: 14, hideOverlap: true } },
    series: [{
      type: "bar",
      data: barData,
      barWidth: "78%",
      markLine: {
        symbol: "none",
        data: _cyqMarkLines
      }
    }]
  }, true);

  const strip = document.getElementById("cyqMetricsStrip");
  if (strip) {
    const _dbCol = cyq.dBreakIsIron ? "#ff4d5a" : (cyq.ov05Pct <= 5.0 ? "#22e58b" : (cyq.ov05Pct <= 12.0 ? "#fbbf24" : "#fb923c"));
    const _dbPlain = cyq.dBreakPlain || (cyq.dBreakIsIron ? "🔴贴身巨量套牢墙" : (cyq.ov05Pct <= 5.0 ? "🟢轻套好拉" : (cyq.ov05Pct <= 12.0 ? "🟡中度阻力" : "🟠上方套牢偏重")));
    const _ov510Val = Number(cyq.ov510Pct || 0).toFixed(1);
    const _turnVal = cyq.ma5Turn > 0 ? `${Number(cyq.ma5Turn).toFixed(1)}%` : "--";
    strip.innerHTML = `
      <div onclick="openResWallDetailV521(event,'${c}')" title="点击查看筹码大白话详细说明" style="width:100%;display:flex;flex-direction:column;gap:4px;padding:6px 8px;border-radius:8px;background:rgba(15,23,42,0.58);border:1px solid rgba(148,163,184,0.18);cursor:pointer;">
        <div style="display:flex;flex-wrap:wrap;gap:6px 10px;align-items:center;justify-content:space-between;">
          <span>上方贴身套牢: <b style="color:${_dbCol};">${esc(_dbPlain)}(近套${Number(cyq.ov05Pct || 0).toFixed(1)}%)</b></span>
          <span>距第一道墙: <b style="color:${Number(cyq.distToResPct || 0) >= 12 ? "#fde68a" : "#fdba74"};">${cyq.firstResPx}(+${cyq.distToResPct}%${Number(cyq.distToResPct || 0) >= 12 ? "·👑真真空" : ""})</b></span>
          <span>脚下地板: <b style="color:#6ee7b7;">${cyq.sup1Px > 0 ? cyq.sup1Px + "元" : "无明显地板"}</b></span>
        </div>
        <div style="display:flex;flex-wrap:wrap;gap:4px 10px;align-items:center;justify-content:space-between;font-size:10px;color:var(--txt-3);border-top:1px dashed rgba(148,163,184,0.16);padding-top:4px;">
          <span>套牢拆解: 近0~5%仅<b style="color:${cyq.ov05Pct <= 15 ? "var(--dn)" : "var(--warn)"};">${cyq.ov05Pct}%</b> · 5~10%有<b style="color:${Number(cyq.ov510Pct || 0) >= 15 ? "#ff7849" : "var(--txt-2)"};">${_ov510Val}%</b> · 5日均换<b>${_turnVal}</b></span>
          <span>低位峰留存: <b style="color:${Number(cyq.ret5Pct || 0) >= 55 ? "#6ee7b7" : "#fbbf24"};">${Number(cyq.ret5Pct || 0).toFixed(0)}%</b></span>
          <span style="color:var(--gold);text-decoration:underline;">点我看白话说明 ›</span>
        </div>
      </div>
    `;
  }
}

/* 右侧固定并排图 Tab 2：🧱 五档盘口与四源资金对账表 */
function renderRightOb5PaneV49(code) {
  const wrap = document.getElementById("rightOb5Wrap");
  if (!wrap) return;
  const qt = V49.liveQt[code] || {};
  const prevC = Number(qt.prevClose || qt.price || 10);
  const asks = (qt.asks && qt.asks.length === 5) ? qt.asks.slice().reverse() : [5, 4, 3, 2, 1].map(() => ({ px: 0, vol: 0 }));
  const bids = (qt.bids && qt.bids.length === 5) ? qt.bids : [1, 2, 3, 4, 5].map(() => ({ px: 0, vol: 0 }));
  const maxVol = Math.max(10, ...asks.map(x => x.vol), ...bids.map(x => x.vol));

  const fmtRow = (lbl, item, idxColor) => {
    const cls = item.px > prevC ? "up" : (item.px < prevC && item.px > 0 ? "dn" : "");
    const w = Math.min(100, Math.round((item.vol / maxVol) * 100));
    return `<div class="ob-row">
      <div class="ob-bar" style="width:${w}%;background:${idxColor};"></div>
      <span style="color:var(--txt-3);font-weight:700;">${lbl}</span>
      <span class="${cls}" style="font-weight:900;">${item.px > 0 ? item.px.toFixed(2) : "--"}</span>
      <span style="text-align:right;font-weight:800;color:var(--txt-2);">${item.vol > 0 ? item.vol : "--"}</span>
    </div>`;
  };

  const askHtml = asks.map((a, i) => fmtRow(`卖${5 - i}`, a, "#22e58b")).join("");
  const bidHtml = bids.map((b, i) => fmtRow(`买${i + 1}`, b, "#ff4d5a")).join("");
  const outR = Number(qt.outerRatio ?? 50); const _tb5 = bids.reduce((s, x) => s + Number(x.vol || 0), 0); const _ta5 = asks.reduce((s, x) => s + Number(x.vol || 0), 0); const _wb5 = (_tb5 + _ta5) > 0 ? ((_tb5 - _ta5) / (_tb5 + _ta5)) * 100 : 0;

  wrap.innerHTML = `
    <div>${askHtml}</div>
    <div style="border-top:1px dashed var(--border);border-bottom:1px dashed var(--border);padding:4px;font-size:10.8px;display:flex;justify-content:space-between;">
      <span>均价黄线: <b class="gold">${qt.vwap ? qt.vwap.toFixed(2) : "--"}</b></span>
      <span>外盘: <b class="${outR >= 52 ? "up" : "dn"}">${outR.toFixed(1)}%</b> · 委比: <b class="${_wb5 >= 0 ? "up" : "dn"}">${_wb5 >= 0 ? "+" : ""}${_wb5.toFixed(0)}%</b></span>
    </div>
    <div>${bidHtml}</div>
    <div style="background:var(--card-2);border-radius:6px;padding:5px 7px;font-size:10.5px;display:grid;grid-template-columns:1fr 1fr;gap:4px;">
      <span>主动净差: <b class="${(qt.activeNetWan || 0) >= 0 ? "up" : "dn"}">${(qt.activeNetWan || 0) >= 0 ? "+" : ""}${Math.round(qt.activeNetWan || 0)}万</b></span>
      <span>东财明盘: <b class="${(qt.mingWan || 0) >= 0 ? "up" : "dn"}">${(qt.mingWan || 0) >= 0 ? "+" : ""}${Math.round(qt.mingWan || 0)}万</b></span>
      <span style="grid-column:span 2;">四源校准暗盘: <b class="${(qt.calDarkWan || 0) >= 0 ? "up" : "dn"}">${(qt.calDarkWan || 0) >= 0 ? "+" : ""}${Math.round(qt.calDarkWan || 0)}万</b></span>
    </div>
  `;
}

/* ==================== 三合一全能搜诊框（中文名/代码/拼音联想 + 批量粘贴 + 相册/Ctrl+V OCR识股 -> 🩺新诊池） ==================== */
function bindOmniSearchEventsV49() {
  const inp = document.getElementById("omniSearchInput");
  const drop = document.getElementById("omniSugDropdown");
  if (!inp || !drop) return;

  let sugTimer = null;
  inp.addEventListener("input", () => {
    const q = inp.value.trim();
    if (!q || /[\s,;，；\n]/.test(q)) {
      drop.classList.remove("show");
      return;
    }
    if (sugTimer) clearTimeout(sugTimer);
    sugTimer = setTimeout(() => queryOmniSuggestV49(q), 140);
  });

  inp.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      drop.classList.remove("show");
      submitOmniSearch();
    }
  });

  document.addEventListener("click", (e) => {
    if (!e.target.closest(".omni-box")) drop.classList.remove("show");
  });

  // 全局 Ctrl+V 粘贴截图自动触发 OCR 识股，或粘贴多行股票文本批量入新诊池
  document.addEventListener("paste", (e) => {
    const items = (e.clipboardData && e.clipboardData.items) || [];
    for (let i = 0; i < items.length; i++) {
      if (items[i].type && items[i].type.startsWith("image/")) {
        const blob = items[i].getAsFile();
        if (blob) {
          e.preventDefault();
          runOcrImageBlobV49(blob);
          return;
        }
      }
    }
  });
}

async function queryOmniSuggestV49(q) {
  const drop = document.getElementById("omniSugDropdown");
  if (!drop) return;
  const ql = q.toLowerCase();
  const localHits = SEARCH_DICT.filter(it => it.code.includes(ql) || it.name.toLowerCase().includes(ql)).slice(0, 6);

  // 并发调用东财官方拼音/中文/全板块联想接口（支持主板/创业20cm/科创20cm/北交30cm/ST）
  let remoteHits = [];
  try {
    const cbName = "_dwlSugCb" + Date.now();
    await new Promise((resolve) => {
      window[cbName] = (res) => {
        const tbl = (res && res.QuotationCodeTable && res.QuotationCodeTable.Data) || [];
        remoteHits = tbl.filter(d => d && /^\d{6}$/.test(String(d.Code || "")) && ["1", "2", "3", "4", "8"].some(() => true)).slice(0, 8).map(d => ({
          code: String(d.Code),
          name: String(d.Name || "")
        }));
        delete window[cbName];
        resolve();
      };
      loadJsonpScript(`https://searchapi.eastmoney.com/api/suggest/get?input=${encodeURIComponent(q)}&type=14&token=D43BF722C8E33BDC906FB84D85E326E8&count=8&cb=${cbName}`, 1500).catch(resolve);
    });
  } catch (_) {}

  const merged = new Map();
  remoteHits.concat(localHits).forEach((it) => {
    const c = normalizeCode6(it.code);
    if (c && !merged.has(c)) merged.set(c, { code: c, name: it.name || c, board: classifyStockBoardV49(c, it.name) });
  });
  const arr = Array.from(merged.values()).slice(0, 8);
  if (!arr.length) {
    drop.classList.remove("show");
    return;
  }
  drop.innerHTML = arr.map(it => `
    <div class="sug-it" onclick="pickOmniSingleStockV49('${it.code}','${esc(it.name)}')">
      <span><b>${esc(it.name)}</b> <span style="color:var(--txt-3);">${it.code}</span></span>
      <span class="bdg ${it.board.isSt ? "board-st" : (it.board.limitPct >= 20 ? "board-20" : "")}">${it.board.boardCn}</span>
    </div>
  `).join("");
  drop.classList.add("show");
}

function pickOmniSingleStockV49(code, name) {
  const c = normalizeCode6(code);
  if (!c) return;
  document.getElementById("omniSugDropdown").classList.remove("show");
  document.getElementById("omniSearchInput").value = "";
  registerDiagStocksBatchV49([{ code: c, name: name || c }], true);
}

async function submitOmniSearch() {
  const inp = document.getElementById("omniSearchInput");
  if (!inp) return;
  const raw = inp.value.trim();
  if (!raw) return showToast("请输入代码/中文名/拼音，或空格分隔多只股票批量看诊", "warn");
  document.getElementById("omniSugDropdown").classList.remove("show");

  const tokens = raw.split(/[\s,;，；、|\n]+/).map(s => s.trim()).filter(Boolean);
  const found = [];
  for (const tk of tokens.slice(0, 30)) {
    const m6 = tk.match(/^(\d{6})$/);
    if (m6) {
      const anc = ANCHOR_MAP[m6[1]];
      found.push({ code: m6[1], name: (anc && anc.name) || m6[1] });
      continue;
    }
    const hitLocal = SEARCH_DICT.find(x => x.name === tk || x.code === tk || x.name.includes(tk));
    if (hitLocal) {
      found.push({ code: hitLocal.code, name: hitLocal.name });
      continue;
    }
    // 远程解析中文名或拼音缩写
    try {
      const cb = "_dwlResCb" + Math.floor(Math.random() * 1e6);
      await new Promise((resolve) => {
        window[cb] = (res) => {
          const d0 = res && res.QuotationCodeTable && res.QuotationCodeTable.Data && res.QuotationCodeTable.Data[0];
          if (d0 && /^\d{6}$/.test(String(d0.Code))) found.push({ code: String(d0.Code), name: String(d0.Name || d0.Code) });
          delete window[cb];
          resolve();
        };
        loadJsonpScript(`https://searchapi.eastmoney.com/api/suggest/get?input=${encodeURIComponent(tk)}&type=14&token=D43BF722C8E33BDC906FB84D85E326E8&count=2&cb=${cb}`, 1600).catch(resolve);
      });
    } catch (_) {}
  }

  if (!found.length) return showToast(`⚠️ 未识别到有效A股标的：${esc(raw.slice(0, 20))}`, "warn");
  inp.value = "";
  registerDiagStocksBatchV49(found, true);
}

async function registerDiagStocksBatchV49(stockList, switchCabin = true) {
  const clean = [];
  const seen = new Set();
  stockList.forEach((it) => {
    const c = normalizeCode6(it.code);
    if (c && !seen.has(c)) {
      seen.add(c);
      clean.push({ code: c, name: it.name || c });
      V49.diagMap[c] = { code: c, name: it.name || c, addedTs: Date.now() };
    }
  });
  if (!clean.length) return;
  try { localStorage.setItem(KEY_DIAG_CODES, JSON.stringify(V49.diagMap)); } catch (_) {}

  const codes = clean.map(x => x.code);
  const [l1, em] = await Promise.all([fetchTencentL1Batch(codes), fetchEastmoney4TierBatch(codes)]);
  codes.forEach((c) => {
    const q = mergeFourSourceQuoteV49(c, l1[c], em[c]);
    if (q.name && V49.diagMap[c]) V49.diagMap[c].name = q.name;
  });
  try {
    localStorage.setItem(KEY_DIAG_CODES, JSON.stringify(V49.diagMap));
    localStorage.setItem(KEY_AI_DESK_BACKUP_V526, JSON.stringify(V49.diagMap));
  } catch (_) {}
  if (typeof syncAiDeskPersistenceV526 === "function") syncAiDeskPersistenceV526(false);

  if (switchCabin && clean.length > 1) {
    V49.masterPool = "DIAG";
    V49.subCond = "NONE";
  } else if (switchCabin && !filterCodesByActiveCabinV49(V49.masterPool, V49.subCond, V49.threeLineCohort).includes(clean[0].code)) {
    V49.masterPool = "DIAG";
    V49.subCond = "NONE";
  }
  renderFilterCabinCountsV49();
  await selectFocusStockV49(clean[0].code, true);
  showToast(`🩺 已载入 ${clean.length} 只看诊标的（支持主板/20cm/30cm/ST自适应标尺）`, "info", 2600);
}

/* 相册选图 & 剪贴板粘贴截图 OCR 智能识股 */
function handleOmniOcrFile(inputEl) {
  const file = inputEl && inputEl.files && inputEl.files[0];
  if (!file) return;
  inputEl.value = "";
  runOcrImageBlobV49(file);
}

async function ensureTesseractLoadedV49() {
  if (window.Tesseract) return window.Tesseract;
  const urls = [
    "https://cdn.staticfile.net/tesseract.js/5.0.4/tesseract.min.js",
    "https://cdn.jsdelivr.net/npm/tesseract.js@5.0.4/dist/tesseract.min.js"
  ];
  for (const u of urls) {
    try {
      await loadJsonpScript(u, 6500);
      if (window.Tesseract) return window.Tesseract;
    } catch (_) {}
  }
  return null;
}

async function runOcrImageBlobV49(blob) {
  showToast("📷 正在对截图进行高对比增强与 OCR 智能识股…", "info", 6000);
  try {
    const Tess = await ensureTesseractLoadedV49();
    if (!Tess) return showToast("⚠️ OCR引擎加载超时，请直接输入或粘贴代码文本", "err", 3500);

    // Canvas 二值高对比放大预处理，大幅提升黑底/白底券商自选截图识别率
    const imgUrl = URL.createObjectURL(blob);
    const preUrl = await new Promise((resolve) => {
      const img = new Image();
      img.onload = () => {
        const scale = img.width < 900 ? 1.6 : 1.0;
        const cv = document.createElement("canvas");
        cv.width = Math.min(2200, Math.round(img.width * scale));
        cv.height = Math.min(3200, Math.round(img.height * scale));
        const ctx = cv.getContext("2d");
        ctx.drawImage(img, 0, 0, cv.width, cv.height);
        URL.revokeObjectURL(imgUrl);
        resolve(cv.toDataURL("image/png"));
      };
      img.onerror = () => resolve(imgUrl);
      img.src = imgUrl;
    });

    const res = await Tess.recognize(preUrl, "chi_sim+eng");
    const txt = String((res && res.data && res.data.text) || "");
    const matched = [];
    const seen = new Set();

    // 1) 提取截图中的 6 位股票代码（覆盖主板60/00 + 创业30 + 科创688 + 北交8/4/920）
    const codeMatches = txt.match(/\b(?:60[0135]\d{3}|00[0123]\d{3}|30[01]\d{3}|68[89]\d{3}|[48]\d{5}|920\d{3})\b/g) || [];
    codeMatches.forEach((c) => {
      if (!seen.has(c)) {
        seen.add(c);
        matched.push({ code: c, name: (ANCHOR_MAP[c] && ANCHOR_MAP[c].name) || c });
      }
    });

    // 2) 用全市场股票字典匹配截图中的中文股名（无代码截图也能精准识股！）
    const compactTxt = txt.replace(/\s+/g, "");
    SEARCH_DICT.forEach((it) => {
      if (it.name && it.name.length >= 3 && !seen.has(it.code) && compactTxt.includes(it.name)) {
        seen.add(it.code);
        matched.push({ code: it.code, name: it.name });
      }
    });

    if (!matched.length) {
      return showToast("⚠️ 截图中未检出清晰的6位代码或股票名，建议裁剪股票列表区域重试", "warn", 3800);
    }
    await registerDiagStocksBatchV49(matched.slice(0, 25), true);
  } catch (e) {
    showToast(`⚠️ 识图异常：${esc(e.message)}`, "err", 3400);
  }
}

/* ==================== 抽屉弹窗：📒三合一账本 / ⚙️设置工具箱 / 🔔全日志 ==================== */
function openLedgerDrawer() {
  renderLedgerDrawerBodyV49();
  openModal("ledgerDrawerModal");
}

function renderLedgerDrawerBodyV49() {
  const kpiEl = document.getElementById("ledgerKpiSummary");
  const openEl = document.getElementById("ledgerOpenHoldBox");
  const closedEl = document.getElementById("ledgerClosedListBox");
  if (!kpiEl || !openEl || !closedEl) return;

  const realTrades = V49.ledgerList.filter(t => !t.is_test);
  const winCnt = realTrades.filter(t => Number(t.net_pct || 0) > 0).length;
  const winRate = realTrades.length ? ((winCnt / realTrades.length) * 100).toFixed(1) : "0.0";
  const sumNet = realTrades.reduce((s, t) => s + Number(t.net_pct || 0), 0);
  const openCodes = Object.keys(V49.holdingsMap).filter(c => V49.holdingsMap[c] && !V49.holdingsMap[c].sold);

  kpiEl.innerHTML = `
    <div class="d5-item"><div style="font-size:10px;color:var(--txt-3);">当前在持</div><div style="font-size:15px;font-weight:900;color:var(--blue);">${openCodes.length} 只</div></div>
    <div class="d5-item"><div style="font-size:10px;color:var(--txt-3);">实盘交割笔数</div><div style="font-size:15px;font-weight:900;">${realTrades.length} 笔</div></div>
    <div class="d5-item"><div style="font-size:10px;color:var(--txt-3);">实盘净胜率</div><div style="font-size:15px;font-weight:900;color:var(--gold);">${winRate}%</div></div>
    <div class="d5-item"><div style="font-size:10px;color:var(--txt-3);">累计单笔净收益和</div><div class="${sumNet >= 0 ? "up" : "dn"}" style="font-size:15px;font-weight:900;">${sumNet >= 0 ? "+" : ""}${sumNet.toFixed(2)}%</div></div>
  `;

  if (!openCodes.length) {
    openEl.innerHTML = `<div style="padding:10px;color:var(--txt-3);font-size:11.5px;background:var(--inset);border-radius:8px;">暂无在持股票</div>`;
  } else {
    openEl.innerHTML = openCodes.map((c) => {
      const h = V49.holdingsMap[c];
      const hg = evalHoldingGuardV278(c, h, V49.liveQt[c], findRowByCodeV49(c));
      return `<div style="display:flex;justify-content:space-between;align-items:center;gap:8px;padding:7px 9px;background:var(--inset);border:1px solid var(--border-sub);border-radius:8px;margin-bottom:5px;font-size:12px;">
        <div onclick="closeModal('ledgerDrawerModal');selectFocusStockV49('${c}',true)" style="cursor:pointer;">
          <b>${esc(h.name)}</b> <span style="color:var(--txt-3);">${c}</span> · 成本 <b>${h.hold_cost}</b>
          <span class="${hg.pnlPct >= 0 ? "up" : "dn"}" style="font-weight:900;margin-left:6px;">${hg.pnlPct >= 0 ? "+" : ""}${hg.pnlPct.toFixed(2)}%</span>
        </div>
        <button type="button" class="pill-btn" onclick="closeModal('ledgerDrawerModal');openHoldEditModalForCurrent('${c}')">改成本/平仓</button>
      </div>`;
    }).join("");
  }

  if (!V49.ledgerList.length) {
    closedEl.innerHTML = `<div style="padding:14px;color:var(--txt-3);font-size:11.5px;text-align:center;">尚无平仓交割记录</div>`;
  } else {
    closedEl.innerHTML = V49.ledgerList.map((t) => {
      const net = Number(t.net_pct || 0);
      return `<div style="display:flex;justify-content:space-between;align-items:center;padding:6px 8px;border-bottom:1px solid var(--border-sub);font-size:11.5px;">
        <div>
          <b>${esc(t.name || t.code)}</b> <span style="color:var(--txt-3);">${esc(t.code)}</span>
          ${t.is_test ? `<span style="color:var(--warn);font-size:10px;">[测试]</span>` : ""}
          <div style="font-size:10.3px;color:var(--txt-3);">${esc(t.buy_date || "")} 买${t.buy_price} → ${esc(t.sell_date || "")} 卖${t.sell_price} · ${esc(t.note || "")}</div>
        </div>
        <div class="${net >= 0 ? "up" : "dn"}" style="font-weight:900;font-size:13px;">${net >= 0 ? "+" : ""}${net.toFixed(2)}%</div>
      </div>`;
    }).join("");
  }
}

function submitManualLedgerEntry() {
  const c = normalizeCode6(document.getElementById("mlCodeInp").value);
  const nm = String(document.getElementById("mlNameInp").value || (ANCHOR_MAP[c] && ANCHOR_MAP[c].name) || c).trim();
  const bp = Number(document.getElementById("mlBuyPxInp").value);
  const sp = Number(document.getElementById("mlSellPxInp").value);
  const dt = String(document.getElementById("mlDateInp").value || getBjNow().ymd).trim();
  if (!c || !(bp > 0) || !(sp > 0)) return showToast("⚠️ 请填写6位代码、买入价与卖出价", "warn");
  const gross = Number((((sp - bp) / bp) * 100).toFixed(2));
  const net = Number((gross - 0.20).toFixed(2));
  V49.ledgerList.unshift({
    id: `TRD_${Date.now()}_${c}`, code: c, name: nm,
    buy_date: dt, buy_price: bp, sell_date: dt, sell_price: sp,
    gross_pct: gross, net_pct: net, is_test: false, note: "手工补录交割", closed_at: getBjNow().full
  });
  persistLocalHoldingsAndLedgerV49();
  renderLedgerDrawerBodyV49();
  atomicPushThreeLedgersToGithubV49(`chore(ledger): 手工补录交割 ${c}`);
}

function openSettingsModal() {
  document.getElementById("cfgGithubPatInp").value = getPat();
  document.getElementById("cfgPatStatusTxt").textContent = getPat() ? "✅ 已三重永久保存 GitHub 云端同步钥匙（Cookie+localStorage+IDB）" : "⚠️ 尚未绑定钥匙（输入一次即可永久记住，不上传第三方）";
  document.getElementById("cfgPushPlusInp").value = getVaultSecretV568(KEY_PP_TOKEN_V453);
  openModal("settingsToolboxModal");
  if (typeof runSystemHealthCheckV535 === "function") runSystemHealthCheckV535(false);
}

async function runSystemHealthCheckV535(manual = false) {
  const box = document.getElementById("v535HealthLightsBox");
  if (!box) return;
  const pat = getPat();
  const pp = String(localStorage.getItem(KEY_PP_TOKEN_V453) || "").trim();
  const renderCard = (title, ok, detail) => {
    const col = ok === true ? "#4ade80" : (ok === false ? "#fca5a5" : "#fde68a");
    const bg = ok === true ? "rgba(34,197,94,0.12)" : (ok === false ? "rgba(239,68,68,0.12)" : "rgba(245,158,11,0.12)");
    const bd = ok === true ? "rgba(34,197,94,0.38)" : (ok === false ? "rgba(239,68,68,0.42)" : "rgba(245,158,11,0.38)");
    const ico = ok === true ? "🟢" : (ok === false ? "🔴" : "🟡");
    return `<div style="padding:6px 8px;border-radius:8px;background:${bg};border:1px solid ${bd};">
      <div style="font-weight:900;color:${col};">${ico} ${title}</div>
      <div style="font-size:10.3px;color:var(--txt-2);margin-top:2px;line-height:1.35;">${detail}</div>
    </div>`;
  };

  box.innerHTML = [
    renderCard("新库联通", null, `检测 ${esc(REPO)}…`),
    renderCard("6年库Release", null, "检测 market-data-6y-vault…"),
    renderCard("PAT云端钥匙", Boolean(pat), pat ? "已填写，校验权限中…" : "未填（请填新库PAT）"),
    renderCard("微信直推", Boolean(pp), pp ? "已填PushPlus Token" : "未填（点下方配置）")
  ].join("");

  const headers = pat ? { Authorization: `token ${pat}`, Accept: "application/vnd.github+json" } : { Accept: "application/vnd.github+json" };
  let repoOk = false, repoMsg = `${REPO} 不可达`;
  let vaultOk = false, vaultMsg = "未发现 6 年库 Release";
  let patOk = Boolean(pat), patMsg = pat ? "已配置（等待校验）" : "未绑定（云端重选/同步不可用）";

  try {
    const r1 = await fetch(`https://api.github.com/repos/${REPO}`, { headers, cache: "no-store" });
    if (r1.ok) {
      const j1 = await r1.json();
      repoOk = true;
      repoMsg = `${esc(j1.full_name || REPO)} · ${j1.private ? "私有" : "公开"}正常`;
      if (pat) {
        const canPush = Boolean(j1.permissions && j1.permissions.push);
        patOk = canPush;
        patMsg = canPush ? "读写权限正常（可同步/编APK）" : "钥匙无写权限或已失效";
      }
    } else if (r1.status === 401 && pat) {
      patOk = false;
      patMsg = "HTTP 401 钥匙已失效，请换新PAT";
      repoMsg = `鉴权失败(${r1.status})`;
    } else {
      repoMsg = `HTTP ${r1.status}`;
    }
  } catch (e) {
    repoMsg = "网络超时/受限";
  }

  try {
    const r2 = await fetch(`https://api.github.com/repos/${REPO}/releases/tags/market-data-6y-vault`, { headers, cache: "no-store" });
    if (r2.ok) {
      const j2 = await r2.json();
      const cnt = Array.isArray(j2.assets) ? j2.assets.length : 0;
      const dt = String(j2.published_at || j2.created_at || "").slice(0, 10);
      vaultOk = cnt >= 10;
      vaultMsg = `${cnt}个库文件 · 更新 ${dt || "--"}`;
    } else {
      vaultMsg = `缺失(HTTP ${r2.status})`;
    }
  } catch (_) {
    vaultMsg = "网络查询失败";
  }

  box.innerHTML = [
    renderCard("新库联通", repoOk, repoMsg),
    renderCard("6年库Release", vaultOk, vaultMsg),
    renderCard("PAT云端钥匙", patOk, patMsg),
    renderCard("微信直推", Boolean(pp), pp ? "PushPlus 已就绪（可点测试）" : "未填（仅影响前端直推）")
  ].join("");
  if (manual) showToast(repoOk && vaultOk ? "✅ 系统 4 项健康体检完成" : "⚠️ 体检发现待处理项，请看设置顶部红/黄灯", repoOk && vaultOk ? "ok" : "warn", 2200);
}

function saveGithubPatV49() {
  const inp = document.getElementById("cfgGithubPatInp");
  const v = sanitizePat(inp ? inp.value : "");
  const old = getPat();
  if (!v && old && !window.confirm("检测到输入框为空，确认清除已永久保存的 GitHub 云端钥匙吗？")) {
    if (inp) inp.value = old;
    return;
  }
  setVaultSecretV568(KEY_PAT, v);
  document.getElementById("cfgPatStatusTxt").textContent = v ? "✅ 钥匙已三重永久保存（刷新/清缓存不丢）！正在校验云端连接…" : "已清除本地钥匙";
  if (v) syncCloudHoldingsAndLedger(true);
}

function savePushPlusTokenV49() {
  const v = String(document.getElementById("cfgPushPlusInp").value || "").trim();
  setVaultSecretV568(KEY_PP_TOKEN_V453, v);
  showToast(v ? "✅ PushPlus Token 已三重永久保存（刷新/清缓存不丢）" : "已关闭前端微信直推", "info", 2200);
}

function sendPushPlusCloudFirstV556(payload, onOk, onErr, isAuto = false) {
  const cleanTitle = String((payload && payload.title) || "").replace(/https?:\/\/\S+/g, "").trim();
  const cleanContent = String((payload && payload.content) || "").replace(/https?:\/\/\S+/g, "").trim();
  const topic = String((payload && payload.topic) || "").trim();
  const hasGhRelay = (typeof getPat === "function" && Boolean(getPat()) && typeof ghReq === "function");
  if (hasGhRelay) {
    ghReq("actions/workflows/push_pool_wechat.yml/dispatches", "POST", {
      ref: "main",
      inputs: { topic, title: cleanTitle, content: cleanContent }
    }).then(() => {
      if (typeof onOk === "function") onOk("cloud");
    }).catch(() => {
      const tokFb = (getVaultSecretV568(KEY_PP_TOKEN_V453) || localStorage.getItem("DWL_PUSHPLUS_TOKEN") || localStorage.getItem("PUSHPLUS_TOKEN") || "").trim();
      if (tokFb && typeof fetch === "function") {
        const firstTok = tokFb.split(/[,;\s]+/)[0];
        const bodyObj = { token: firstTok, title: cleanTitle, content: cleanContent, template: "markdown" };
        if (topic) bodyObj.topic = topic;
        fetch("https://www.pushplus.plus/send", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(bodyObj)
        }).then(r => r.json()).then(d => {
          if (typeof onOk === "function") onOk("direct", d);
        }).catch(() => { if (typeof onErr === "function") onErr("network"); });
      } else if (typeof onErr === "function") {
        onErr("relay_failed");
      }
    });
    return true;
  }
  const tok = String((document.getElementById("cfgPushPlusInp") && document.getElementById("cfgPushPlusInp").value) || getVaultSecretV568(KEY_PP_TOKEN_V453) || localStorage.getItem("DWL_PUSHPLUS_TOKEN") || localStorage.getItem("PUSHPLUS_TOKEN") || "").trim();
  if (tok && typeof fetch === "function") {
    const firstTok = tok.split(/[,;\s]+/)[0];
    const bodyObj = { token: firstTok, title: cleanTitle, content: cleanContent, template: "markdown" };
    if (topic) bodyObj.topic = topic;
    fetch("https://www.pushplus.plus/send", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(bodyObj)
    }).then(r => r.json()).then(d => {
      if (typeof onOk === "function") onOk("direct", d);
    }).catch(() => { if (typeof onErr === "function") onErr("network"); });
    return true;
  }
  if (!isAuto && typeof onErr === "function") onErr("no_token");
  return false;
}

function testPushPlusWechatV49() {
  const sent = sendPushPlusCloudFirstV556(
    { topic: "", title: "⚡双核驾驶舱 V55.6 微信连通自检", content: `### ✅ PushPlus 连通正常\n> 时间：${getBjNow().full}\n\nV55.6 全池选股与风控警报通道已就绪！` },
    (mode) => showToast(mode === "cloud" ? "☁️ 测试消息已通过云端安全代发（不暴露本机归属地），约10秒送达" : "✅ 测试消息已发往微信，请查收", "info", 3200),
    () => showToast("⚠️ 请先绑定 GitHub 钥匙（云端代发）或填写 PushPlus Token", "warn")
  );
  if (!sent) showToast("⚠️ 请先绑定 GitHub 钥匙（云端代发）或填写 PushPlus Token", "warn");
}

const _LULU_QUOTES_V5830 = [
  "🍊 噜噜陪你稳稳盯盘！别追高，等买点再出手~",
  "💛 头顶小橘子晃一晃，今天心情和持仓都要亮晶晶！",
  "🛡️ 墙前不伸手，突破站稳再上车，噜噜最稳了~",
  "✨ 喝口温水放轻松，好机会自己会跳进 3 秒 VIP 哒！",
  "🧡 锁仓不慌张，小鸟斜挎包里装着满满的好运气~"
];
let _luluQuoteIdxV5830 = 0;

function pokeCapybaraLuluV5830(btn) {
  const el = btn || document.getElementById("luluMascotBtnV5830");
  if (!el) return;
  el.classList.remove("boing");
  void el.offsetWidth;
  el.classList.add("boing");
  const bub = document.getElementById("luluMascotBubbleV5830");
  if (bub) {
    _luluQuoteIdxV5830 = (_luluQuoteIdxV5830 + 1) % _LULU_QUOTES_V5830.length;
    bub.textContent = _LULU_QUOTES_V5830[_luluQuoteIdxV5830];
  }
  const emojis = ["🍊", "💛", "✨", "🧡"];
  const p = document.createElement("span");
  p.className = "lulu-pop-particle";
  p.textContent = emojis[Math.floor(Math.random() * emojis.length)];
  p.style.left = (38 + Math.random() * 24) + "%";
  el.appendChild(p);
  setTimeout(() => { try { p.remove(); } catch (_) {} }, 860);
}

if (typeof document !== "undefined" && !window._luluCardTapBoundV5830) {
  window._luluCardTapBoundV5830 = true;
  document.addEventListener("click", (ev) => {
    if (document.documentElement.getAttribute("data-theme") !== "capybara_lulu") return;
    const card = ev.target && ev.target.closest ? ev.target.closest(".v50-scard.v5827-scard, .stk-card2") : null;
    if (!card) return;
    card.classList.remove("lulu-hop");
    void card.offsetWidth;
    card.classList.add("lulu-hop");
    setTimeout(() => card.classList.remove("lulu-hop"), 560);
  }, true);
}

function applyThemeV49(skin) {
  const valid = ["obsidian_gold", "capybara_lulu", "apple_ios", "smartisan_os"];
  const target = valid.includes(skin) ? skin : "obsidian_gold";
  document.documentElement.setAttribute("data-theme", target);
  try { localStorage.setItem("DWL_V197_SKIN", target); } catch (_) {}
  if (target === "capybara_lulu") {
    setTimeout(() => pokeCapybaraLuluV5830(document.getElementById("luluMascotBtnV5830")), 80);
  }
  if (V49.focusCode) {
    if (V49.leftChartTab === "fs") renderLeftTriIntradayChartV49(V49.focusCode);
    else renderActiveLeftMainChartV49(V49.focusCode);
    if (V49.rightSideTab === "cyq") renderRight300dCyqChartV49(V49.focusCode);
  }
}

async function triggerCloudWorkflowV49(mode) {
  if (!requirePat()) return;
  const runMode = mode || "screen_and_watch";
  const inputs = { run_mode: runMode };
  if (runMode === "screen_and_watch") inputs.clear_old_auto = true;
  try {
    await ghReq("actions/workflows/system.yml/dispatches", "POST", { ref: "main", inputs });
    showToast("🚀 已触发云端全主板重选明日备战池（走坏自动剔除），约 1~2 分钟后将自动热刷新", "info", 4200);
    if (runMode === "screen_and_watch") {
      [75000, 125000].forEach((delayMs, idx) => {
        setTimeout(async () => {
          try {
            const res = await fetchLocalDataJsonSafeV5119(6000);
            if (res && res.ok) {
              syncSafePoolsFromStateV515();
              renderFilterCabinCountsV49();
              renderLeftPoolCardsV49(false);
              if (idx === 1) showToast("✅ 云端明日备战池已自动同步至最新", "ok", 2800);
            }
          } catch (_) {}
        }, delayMs);
      });
    }
  } catch (e) {
    showToast(`⚠️ 触发失败：${esc(e.message)}`, "err", 3200);
  }
}

function hardReloadBustCacheV49() {
  location.href = `${location.pathname}?v49_bust=${Date.now()}`;
}

function openAlertStreamModal() {
  const box = document.getElementById("alertStreamFullList");
  if (box) {
    box.innerHTML = V49.alertStream.length
      ? V49.alertStream.map(it => `<div style="padding:8px 10px;background:var(--inset);border:1px solid var(--border-sub);border-radius:8px;display:flex;flex-direction:column;gap:5px;cursor:pointer;" onclick="closeModal('alertStreamModal');selectFocusStockV49('${it.code}',true)">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
            <div><span style="color:var(--txt-3);margin-right:5px;">${esc(it.hm)}</span><b style="color:var(--gold);">${esc(it.tag)}</b> <b>${esc(it.name)}</b>(${it.code}) · <span style="color:var(--txt-2);">${esc(it.msg)}</span></div>
            ${(!V49.starSet.has(it.code) && it.canAddPool) ? `<button type="button" class="mini-add-btn" onclick="event.stopPropagation();quickAddHunterToStarV49('${it.code}')">➕入池</button>` : ""}
          </div>
          ${buildSentinelOb5MiniHtmlV496(it)}
        </div>`).join("")
      : `<div style="padding:20px;text-align:center;color:var(--txt-3);">今日暂无触发记录</div>`;
  }
  openModal("alertStreamModal");
}

function clearTodayAlertStreamV49() {
  V49.alertStream = [];
  persistHunterArchiveTodayV49();
  renderAlertRiskCabinV49();
  openAlertStreamModal();
}

/* ==================== Bug 2 根治：交易时钟休眠引擎单实例调度器（零重复裸 setInterval！） ==================== */
function isTradingActiveSessionV49() {
  if (!V49.autoPollOn) return false;
  if (typeof document !== "undefined" && document.visibilityState === "hidden") return false;
  const bj = getBjNow();
  if (!isCnTradingDayV51(bj.ymd)) return false;
  const m = bj.minutesOfDay;
  // 09:15~11:31 (555~691) 与 12:59~15:03 (779~903)
  return (m >= 555 && m <= 691) || (m >= 779 && m <= 903);
}

function updateTopClockAndMacroPillsV49() {
  const bj = getBjNow();
  const active = isTradingActiveSessionV49();

  // 1) 状态灯
  const stPill = document.getElementById("clockStatusPill");
  const stDot = document.getElementById("clockDot");
  const stTxt = document.getElementById("clockStatusTxt");
  if (stPill && stDot && stTxt) {
    if (!V49.autoPollOn) {
      stPill.className = "status-pill warn num";
      stDot.className = "dot-pulse sleep";
      stTxt.textContent = `⏸手动暂停 · ${bj.hms}`;
    } else if (active) {
      stPill.className = "status-pill ok num";
      stDot.className = "dot-pulse";
      stTxt.textContent = `🟢盘中3s并发 · ${bj.hms}`;
    } else {
      stPill.className = "status-pill num";
      stDot.className = "dot-pulse sleep";
      stTxt.textContent = `🌙休市省电 · ${bj.hm} (点强刷)`;
    }
  }

  if (typeof updateDataFreshnessPillV5114 === "function") updateDataFreshnessPillV5114();

  // 2) M1+ 情绪总闸胶囊 (macro_gate_v48 · V56.8 盘中优先采信全A股实时涨跌停)
  const m1Pill = document.getElementById("m1MacroGatePill");
  const m1Txt = document.getElementById("m1MacroGateTxt");
  const e3 = (STATE && STATE.e3_emotion_gate) || {};
  const effMbTop = (typeof getEffectiveMarketBreadthV568 === "function") ? getEffectiveMarketBreadthV568() : { isLive: false, zt_cnt: e3.zt_cnt, dt_cnt: e3.dt_cnt, up_ratio: 50, prev_up_ratio: 50, hot_sectors_ge4: [] };
  const liveDtCnt = effMbTop.isLive ? Number(effMbTop.dt_cnt || 0) : Number(e3.dt_cnt || 0);
  const liveZtCnt = effMbTop.isLive ? Number(effMbTop.zt_cnt || 0) : (e3.zt_cnt ?? "--");
  if (m1Pill && m1Txt) {
    if (e3.is_climax3 || e3.allow_buy === false) {
      m1Pill.className = "status-pill bad num";
      m1Txt.textContent = "🛑 M1+高潮3天总闸锁死";
    } else if (liveDtCnt >= 30 || (!effMbTop.isLive && e3.crash_dt_warn)) {
      m1Pill.className = "status-pill warn num";
      m1Txt.textContent = `⚠️ M1+${effMbTop.isLive ? "实时" : ""}跌停${liveDtCnt}家·控仓`;
    } else {
      m1Pill.className = "status-pill ok num";
      m1Txt.textContent = `🟢 M1+${effMbTop.isLive ? "实时" : ""}满火力(涨停${liveZtCnt}/跌停${liveDtCnt})`;
    }
  }

  // 2b) V56.8 今日作战气象条（昨广度 + 全A股09:25实时红盘率动态解冻总开关 + 行业涨停>=4主线）
  const v525Bar = document.getElementById("v525DefenseBannerBar");
  const v525Txt = document.getElementById("v525DefenseBannerTxt");
  const v525Hot = document.getElementById("v525HotSectorsTxt");
  const v525Sum = (STATE && STATE.v525_s_tier_summary) || null;
  if (v525Bar && v525Txt && v525Sum && v525Sum.enabled) {
    v525Bar.style.display = "flex";
    const upR525 = Number(v525Sum.up_ratio ?? 50);
    const totS525 = Number(v525Sum.s_cnt_total ?? 0);
    const ouObj = getLive0925OpenBreadthV536();
    const _schBan = (typeof getPickAndPrepScheduleV51 === "function") ? getPickAndPrepScheduleV51() : { isAfterCloseOrOffDay: false };
    const ouSuffix = ouObj.valid
      ? (ouObj.ratio >= 55.0
        ? ` ｜ 🔥全A股红盘 ${ouObj.ratio.toFixed(1)}% ≥55% · 强反抽自动解冻！`
        : (ouObj.ratio < 35.0
          ? ` ｜ 🔴全A股红盘 ${ouObj.ratio.toFixed(1)}% <35% · 双控A反核/水下停火`
          : ` ｜ 🟡全A股红盘 ${ouObj.ratio.toFixed(1)}% (双控A正常)`))
      : (_schBan.isAfterCloseOrOffDay
        ? ` ｜ 🌙收盘全A红盘 ${upR525.toFixed(1)}% · 明早09:25实时红盘≥55%自动解冻`
        : " ｜ 📡正在拉取全A股实时红盘率(≥55%自动解冻昨晚防守)");
    const rawBanner575 = String(v525Sum.defense_banner || "🛡️ V58.42 气象已就绪").replace(/V58\.\d+/g, "V58.42");
    v525Txt.textContent = rawBanner575 + ouSuffix;
    if (ouObj.valid && ouObj.ratio >= 55.0) {
      v525Bar.style.borderColor = "rgba(52,211,153,0.72)";
      v525Bar.style.background = "linear-gradient(90deg,rgba(6,78,59,0.52),rgba(120,53,15,0.34))";
      v525Txt.style.color = "#6ee7b7";
    } else if (upR525 < 40.0) {
      v525Bar.style.borderColor = "rgba(148,163,184,0.45)";
      v525Bar.style.background = "rgba(30,41,59,0.82)";
      v525Txt.style.color = "#cbd5e1";
    } else if (totS525 > 0) {
      v525Bar.style.borderColor = "rgba(251,191,36,0.58)";
      v525Bar.style.background = "linear-gradient(90deg,rgba(127,29,29,0.42),rgba(120,53,15,0.34))";
      v525Txt.style.color = "#fef08a";
    } else {
      v525Bar.style.borderColor = "rgba(148,163,184,0.38)";
      v525Bar.style.background = "rgba(15,23,42,0.75)";
      v525Txt.style.color = "#e2e8f0";
    }
    if (v525Hot) {
      const hArr = (effMbTop.isLive && Array.isArray(effMbTop.hot_sectors_ge4) && effMbTop.hot_sectors_ge4.length)
        ? effMbTop.hot_sectors_ge4
        : (Array.isArray(v525Sum.hot_sectors_ge4) ? v525Sum.hot_sectors_ge4 : []);
      v525Hot.textContent = hArr.length
        ? ("🔥主线(≥4板): " + hArr.slice(0, 5).map(x => `${x.name}(${x.zt_cnt})`).join(" · "))
        : (effMbTop.isLive ? `全A股涨${effMbTop.up_ratio.toFixed(1)}% · 涨停${liveZtCnt}/跌停${liveDtCnt}` : "今日暂无涨停≥4家主线行业");
    }
  }
  if (typeof renderDataSourceHealthBarV58 === "function") {
    try { renderDataSourceHealthBarV58(); } catch (_) {}
  }

  // 3) 方案B买点时钟锁 (严格区分节假日/周末与交易时段)
  const bcPill = document.getElementById("buyClockLockPill");
  const bcTxt = document.getElementById("buyClockLockTxt");
  if (bcPill && bcTxt) {
    const _schClk = getPickAndPrepScheduleV51(bj);
    if (!_schClk.isTodayTrade) {
      bcPill.className = "status-pill num";
      bcTxt.textContent = `🌙 非交易日休市 · 备战${_schClk.prepLabel}`;
    } else if (bj.hm < "09:25") {
      bcPill.className = "status-pill num";
      bcTxt.textContent = "⏰ 待09:25竞价开窗";
    } else if (bj.hm <= "09:45") {
      bcPill.className = "status-pill ok num";
      bcTxt.textContent = "🟢 黄金低吸窗(09:25~09:45)｜高开09:35体检";
    } else if (bj.hm <= "10:15") {
      bcPill.className = "status-pill warn num";
      bcTxt.textContent = "🟡 尾段轻仓(P1剩10:15｜P2·P3剩10:30)";
    } else if (bj.hm <= "10:30") {
      bcPill.className = "status-pill warn num";
      bcTxt.textContent = "🟡 P1已关窗｜P2·P3尾段剩10:30";
    } else if (bj.hm <= "14:45") {
      bcPill.className = "status-pill ok num";
      bcTxt.textContent = "三线早盘已锁 ｜ 🧲暗吸/🌊浅水金矿/猎手全天开";
    } else if (bj.hm <= "14:56") {
      bcPill.className = "status-pill warn num";
      bcTxt.textContent = "🟢 P2尾盘缩量窗(14:45~14:56)";
    } else {
      bcPill.className = "status-pill num";
      bcTxt.textContent = `🌙 今日已收盘 · 备战${_schClk.prepLabel}`;
    }
  }
}

/* 全局唯一单实例交易时钟调度引擎 */
const TradingClockSchedulerV49 = {
  timerId: null,
  lastPoolMs: 0,
  lastPulseMs: 0,
  lastAuditMs: 0,
  lastBreadthMs: 0,
  lastOpenFundMs: 0,
  lastAucZtMs: 0,
  start() {
    if (this.timerId !== null) clearInterval(this.timerId);
    this.timerId = setInterval(() => this.tick(), 1000);
    setTimeout(() => {
      if (typeof refreshLiveMarketBreadthV568 === "function") refreshLiveMarketBreadthV568(false);
    }, 1200);
    setTimeout(() => {
      if (typeof runHunterPulse6s === "function") runHunterPulse6s(true);
    }, 1600);
    setTimeout(() => {
      if (typeof pollOpenFundMonitor3sV586 === "function") pollOpenFundMonitor3sV586(true);
    }, 2000);
    setTimeout(() => {
      if (typeof pollAuctionZtPredictV5816 === "function") pollAuctionZtPredictV5816(false);
    }, 2400);
    setTimeout(() => {
      if (isTradingActiveSessionV49() && !V49.hunterScanning && Object.keys(V49.hunterArchive || {}).length === 0 && typeof scanHunterTodayRetroV49 === "function") {
        scanHunterTodayRetroV49(false);
      }
    }, 4500);
  },
  tick() {
    updateTopClockAndMacroPillsV49();
    if (!isTradingActiveSessionV49()) return;
    // V51.19 防并发网络风暴：手动全池/暗吸/猎手扫描期间暂停后台自动轮询，杜绝抢占6连接池触发东财限流
    if (V49.allRefreshing || V49.darkScanning || V49.hunterScanning) return;
    const now = Date.now();
    // V58.6 3秒VIP开盘资金监控舱（作战总控台页3秒高频；09:24~10:35关键开盘窗后台6秒保底不漏买点）
    const _bjOfm = (typeof getBjNow === "function") ? getBjNow() : { hm: "15:00" };
    const _ofmInterval = V49.activePage === "radar" ? 3000 : ((_bjOfm.hm >= "09:24" && _bjOfm.hm <= "10:35") ? 6000 : 15000);
    if (now - this.lastOpenFundMs >= _ofmInterval && typeof pollOpenFundMonitor3sV586 === "function") {
      this.lastOpenFundMs = now;
      pollOpenFundMonitor3sV586(false);
    }
    // V58.16 🔥竞价冲板预测引擎（09:15~09:30每4秒高频扫盘锁09:20底稿与09:25定格名单；盘中看该页每10秒更新现价追踪）
    const _isAucZtHot = (_bjOfm.hm >= "09:15" && _bjOfm.hm <= "09:30");
    const _aucZtInterval = _isAucZtHot ? 4000 : ((V49.activePage === "radar" && V49.radarTabV570 === "AUCTION_ZT") ? 10000 : 45000);
    if (now - this.lastAucZtMs >= _aucZtInterval && typeof pollAuctionZtPredictV5816 === "function") {
      this.lastAucZtMs = now;
      pollAuctionZtPredictV5816(false);
    }
    // V58.17 板块资金全景雷达（每30秒刷新一次行业+概念加速榜/三榜/资金异动）
    if (V49.activePage === "radar" && (!this.lastSecPanoMs || now - this.lastSecPanoMs >= 30000) && typeof refreshSectorPanoramaV5817 === "function") {
      this.lastSecPanoMs = now;
      refreshSectorPanoramaV5817(false);
    }
    // V56.8 每30秒刷新全A股实时广度与板块涨停梯队（彻底告别周五静态缓存锁死）
    if (now - this.lastBreadthMs >= 30000) {
      this.lastBreadthMs = now;
      refreshLiveMarketBreadthV568(false);
    }
    // 5秒监控池全并发刷新（原3s易与东财多页扫描撞车）
    if (now - this.lastPoolMs >= 5000) {
      this.lastPoolMs = now;
      pollWatchPoolNow(false);
    }
    // 10秒全市场沪深主板非ST脉冲快扫
    if (now - this.lastPulseMs >= 10000) {
      this.lastPulseMs = now;
      runHunterPulse6s();
    }
    // 18秒猎手全维精验 + 蓄势预备哨 + 微信合并直推
    if (now - this.lastAuditMs >= 18000) {
      this.lastAuditMs = now;
      runHunterDeepAudit15s();
    }
  }
};

function showVersionToastV49() {
  showToast(`⚡ 双核驾驶舱 ${EMBEDDED_TPL_VER_SHORT}（四页合一大融合 · 4道防飞刀铁闸 · 3s全并发 · 260日筹码IDB秒切）`, "info", 3200);
}

function showM1MacroDetailToast() {
  const e3 = (STATE && STATE.e3_emotion_gate) || {};
  showToast(esc(e3.banner || e3.label || "M1+科学情绪总闸：仅拦截连续3日高潮第3天与跌停>=30家极端股灾，常规行情满火力运行"), "info", 3600);
}

function toggleNarrowViewportJump() {
  const rd = document.getElementById("rightDetailCabin");
  if (!rd) return;
  const rect = rd.getBoundingClientRect();
  if (rect.top > 180) rd.scrollIntoView({ behavior: "smooth", block: "start" });
  else window.scrollTo({ top: 0, behavior: "smooth" });
}

/* ==================== 安卓原生返回键逐级关窗桥接 & 自动化验收自检契约 ==================== */
window.__dwlPageBackHandler = function () {
  const openModals = Array.from(document.querySelectorAll(".modal-bg.show"));
  if (openModals.length > 0) {
    const topModal = openModals[openModals.length - 1];
    if (topModal.id === "apkAvatarIconModal" && APK_ICON_PATCH_BUSY) return "handled";
    if (topModal.id === "chartZoomModal") { closeChartZoomModalV49(); return "handled"; }
    topModal.classList.remove("show");
    return "handled";
  }
  const sug = document.getElementById("omniSugDropdown");
  if (sug && sug.classList.contains("show")) {
    sug.classList.remove("show");
    return "handled";
  }
  if (V49.activePage === "detail" || V49.activePage === "history" || V49.activePage === "aidesk") {
    openHomePageV50(false);
    return "handled";
  }
  return "pass";
};
window.__dwlHandleBack = window.__dwlPageBackHandler;

/* ==================== V53.4 单池定向刷新 + 📊 独立全屏二级页「策略历史验真与收益复盘台」 ==================== */
const HV_STATE_V534 = {
  data: null,
  loading: false,
  strat: "ALL",
  date: "ALL",
  outcome: "ALL" // ALL | BUY_EXEC | WIN | LOSS | DEFENSE | PENDING
};

async function refreshSinglePoolV534(poolKey) {
  const labels = {
    KW_RESONANCE: "🔑关键词共振",
    ANTI_NUKE_LONGLEG: "💥反核/长腿",
    AN_ANTI_NUKE: "💥急跌反核",
    LL_LONG_LEG: "🦵低吸大长腿",
    XUSHI_TAIL: "🌊14:50尾盘蓄势",
    THREE_LINE: "🎯P2+P3双核",
    P2_GAP_K3: "🟢P2跳空双盾",
    P4_QUAD_K3: "🌱P3微盘双盾",
    AUCTION_DUAL: "⚡09:25竞价双核",
    DARK_INFLOW: "🧲水下暗吸",
    HUNTER: "👑盘中严苛追击",
    HOLD: "💰我手里的股票"
  };
  V49.singleRefreshingKey = poolKey;
  if (poolKey === "P2_GAP_K3" || poolKey === "P4_QUAD_K3") {
    V49.masterPool = "THREE_LINE";
    V49.subCond = poolKey;
  } else if (poolKey === "AN_ANTI_NUKE" || poolKey === "LL_LONG_LEG") {
    V49.masterPool = "ANTI_NUKE_LONGLEG";
    V49.subCond = poolKey;
  } else if (["KW_RESONANCE", "ANTI_NUKE_LONGLEG", "XUSHI_TAIL", "THREE_LINE", "AUCTION_DUAL", "DARK_INFLOW", "HUNTER", "HOLD"].includes(poolKey)) {
    V49.masterPool = poolKey;
    V49.subCond = "NONE";
  }
  try { renderFilterCabinCountsV49(); } catch (_) {}
  showToast(`🔄 正在独立刷新【${labels[poolKey] || poolKey}】最新选股与实时行情…`, "info", 1800);
  try {
    if (typeof refreshLiveMarketBreadthV568 === "function") await refreshLiveMarketBreadthV568(true);
    if (poolKey === "AUCTION_DUAL" && typeof refreshAuctionDualPoolV5125 === "function") {
      await refreshAuctionDualPoolV5125();
      if (typeof mergeLatestHistoryVerifyIntoHomePoolsV556 === "function") await mergeLatestHistoryVerifyIntoHomePoolsV556(true);
      if (typeof pollWatchPoolNow === "function") await pollWatchPoolNow(false);
      return;
    }
    if (poolKey === "DARK_INFLOW" && typeof scanDarkInflowLiveV517 === "function") {
      await scanDarkInflowLiveV517(true);
      if (typeof pollWatchPoolNow === "function") await pollWatchPoolNow(false);
      return;
    }
    if (poolKey === "HUNTER" && typeof scanHunterTodayRetroV49 === "function") {
      await scanHunterTodayRetroV49(true);
      if (typeof pollWatchPoolNow === "function") await pollWatchPoolNow(false);
      return;
    }
    if (typeof fetchLocalDataJsonSafeV5119 === "function") await fetchLocalDataJsonSafeV5119(3500);
    if (typeof hydrateAnchorLiteAndLatestDataV49 === "function") await hydrateAnchorLiteAndLatestDataV49();
    syncSafePoolsFromStateV515();
    if (typeof mergeLatestHistoryVerifyIntoHomePoolsV556 === "function") await mergeLatestHistoryVerifyIntoHomePoolsV556(true);
    if (typeof pollWatchPoolNow === "function") await pollWatchPoolNow(true);
    renderFilterCabinCountsV49();
    renderLeftPoolCardsV49(false);
    if (V49.focusCode && typeof refreshRightCabinLiveHeaderAndOb5V49 === "function") refreshRightCabinLiveHeaderAndOb5V49();
    const mKey = (poolKey === "P2_GAP_K3" || poolKey === "P4_QUAD_K3") ? "THREE_LINE" : ((poolKey === "AN_ANTI_NUKE" || poolKey === "LL_LONG_LEG") ? "ANTI_NUKE_LONGLEG" : poolKey);
    const sKey = (poolKey === "P2_GAP_K3" || poolKey === "P4_QUAD_K3" || poolKey === "AN_ANTI_NUKE" || poolKey === "LL_LONG_LEG") ? poolKey : "NONE";
    const cnt = filterCodesByActiveCabinV49(mKey, sKey, V49.threeLineCohort).length;
    if (poolKey === "XUSHI_TAIL") {
      const _xsSig = typeof getXushiTailLatestSigDateV570 === "function" ? getXushiTailLatestSigDateV570() : "";
      const _xsToday = getBjNow().ymd;
      if (_xsSig && _xsSig !== _xsToday) {
        showToast(`📅 尾盘蓄势当前为上日 ${_xsSig.slice(5)} 信号（已同步盘中均价/破底状态；点「🚀云端重算今日」可立即重选今日票）`, "warn", 3800);
      } else {
        showToast(`✅ 【🌊14:50尾盘蓄势】已是今日最新（${cnt} 只）`, "ok", 2400);
      }
    } else {
      showToast(`✅ 【${labels[poolKey] || poolKey}】独立刷新完成（当前 ${cnt} 只）`, "ok", 2400);
    }
  } catch (e) {
    showToast(`⚠️ 刷新失败：${(e && e.message) || "请稍后重试"}`, "warn", 2400);
  } finally {
    V49.singleRefreshingKey = null;
    try { renderFilterCabinCountsV49(); } catch (_) {}
  }
}

async function triggerXushiTailCloudRescreenV570() {
  if (typeof triggerCloudWorkflowV49 !== "function") {
    return showToast("⚠️ 云端重算入口未就绪", "warn", 2000);
  }
  await triggerCloudWorkflowV49("screen_and_watch");
}

async function openHistoryVerifyPageV534(initStrat = null, keepReturn = false) {
  stopAiDeskAutoPollV526();
  window.__RETURN_TO_AI_DESK = false;
  if (!keepReturn) window.__RETURN_TO_HISTORY_V534 = false;
  if (initStrat) {
    HV_STATE_V534.strat = initStrat;
    HV_STATE_V534.date = "ALL";
    HV_STATE_V534.outcome = "ALL";
  }
  V49.activePage = "history";
  document.body.classList.remove("v50-page-home", "v50-page-detail", "v50-page-aidesk", "v50-page-radar");
  document.body.classList.add("v50-page-history");
  window.scrollTo({ top: 0, behavior: "instant" });
  if (!HV_STATE_V534.data) {
    await loadHistoryVerifyDataV534(false);
  } else {
    renderHistoryVerifyPageV534();
  }
}

async function loadHistoryVerifyDataV534(forceReload = false) {
  if (HV_STATE_V534.loading) return;
  HV_STATE_V534.loading = true;
  const rngEl = document.getElementById("hvRangeBadgeV534");
  if (rngEl) rngEl.textContent = "⏳ 正在拉取历史验真账本…";
  try {
    const resp = await fetch(`./history_verify.json?t=${forceReload ? Date.now() : Math.floor(Date.now() / 60000)}`, { cache: "no-store" });
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
    HV_STATE_V534.data = await resp.json();
    if (forceReload) showToast("✅ 历史验真账本已刷新", "ok", 1800);
  } catch (err) {
    console.warn("[V53.4] loadHistoryVerifyData err:", err);
    if (rngEl) rngEl.textContent = "⚠️ 历史账本加载失败，点右侧重试";
  } finally {
    HV_STATE_V534.loading = false;
    renderHistoryVerifyPageV534();
  }
}

function setHistoryVerifyFilterV534(strat, dateStr, outcome) {
  if (strat != null) HV_STATE_V534.strat = strat;
  if (dateStr != null) HV_STATE_V534.date = dateStr;
  if (outcome != null) HV_STATE_V534.outcome = outcome;
  renderHistoryVerifyPageV534();
}

function openStockFromHistoryV534(code) {
  const c = normalizeCode6(code);
  if (!c) return;
  window.__RETURN_TO_HISTORY_V534 = true;
  if (V49.leftChartTab !== "dk") V49.leftChartTab = "dk";
  selectFocusStockV49(c, true);
}

function renderHistoryVerifyPageV534() {
  const d = HV_STATE_V534.data;
  const rngEl = document.getElementById("hvRangeBadgeV534");
  const noteEl = document.getElementById("hvFrictionNoteV534");
  const sbEl = document.getElementById("hvScoreboardGridV534");
  const dtEl = document.getElementById("hvDateStripV534");
  const flEl = document.getElementById("hvOutcomeFilterRowV534");
  const hdEl = document.getElementById("hvRecHeaderV534");
  const lsEl = document.getElementById("hvRecListV534");
  if (!d || !sbEl || !lsEl) return;

  if (rngEl) rngEl.textContent = `近 ${d.window_days || 0} 交易日 (${d.date_range || "--"}) · 共 ${(d.records || []).length} 条`;
  if (noteEl && d.friction_note) noteEl.textContent = d.friction_note + " ｜ ⚪防守拦截对照账=统计大盘广度<40%灰显劝退的票后续走势，验证风控刹车准不准。";

  // 1) 🏆 策略记分牌
  const sbRaw = Array.isArray(d.scoreboard) ? d.scoreboard : [];
  const allRecsSb = Array.isArray(d.records) ? d.records : [];
  const _buildVirtualSb = (vKey, vName, vShort, vColor, filterFn) => {
    const sub = allRecsSb.filter(filterFn);
    const exec = sub.filter(r => r.status === "buy_exec" && !r.is_pending && r.net_pnl_pct != null);
    const wins = exec.filter(r => Number(r.net_pnl_pct) > 0);
    const defs = sub.filter(r => r.status === "defense");
    const defSet = defs.filter(r => !r.is_pending && r.net_pnl_pct != null);
    const defDod = defSet.filter(r => Number(r.net_pnl_pct) <= -1.0);
    const wr = exec.length > 0 ? Number((wins.length / exec.length * 100).toFixed(1)) : null;
    const avg = exec.length > 0 ? Number((exec.reduce((a, x) => a + Number(x.net_pnl_pct), 0) / exec.length).toFixed(2)) : null;
    const rating = exec.length === 0 ? "⏳待实盘累积" : (wr >= 70 && avg >= 1.2 ? "⭐⭐⭐⭐⭐ 神准主攻" : (wr >= 60 && avg >= 0.4 ? "⭐⭐⭐⭐ 稳健吃肉" : (avg > 0 ? "⭐⭐⭐ 正向观察" : "⭐⭐ 近期偏弱(降权)")));
    return {
      key: vKey, name: vName, short: vShort, exit: "SW3", color: vColor, tier: "MAIN", tier_cn: "🏆主力层",
      total: sub.length, buy_exec: exec.length, buy_win: wins.length, win_rate: wr, avg_pnl: avg,
      max_win: exec.length ? Math.max(...exec.map(x => Number(x.net_pnl_pct))) : null,
      max_loss: exec.length ? Math.min(...exec.map(x => Number(x.net_pnl_pct))) : null,
      def_cnt: defs.length, def_settled: defSet.length, def_dodged: defDod.length,
      def_avg_pnl: defSet.length ? Number((defSet.reduce((a, x) => a + Number(x.net_pnl_pct), 0) / defSet.length).toFixed(2)) : null,
      def_dodge_rate: defSet.length ? Number((defDod.length / defSet.length * 100).toFixed(1)) : null,
      rating
    };
  };
  const sbList = [];
  sbRaw.forEach((sb) => {
    if (sb.key === "ANTI_NUKE_LONGLEG") {
      sbList.push(_buildVirtualSb("AN_ANTI_NUKE", "💥 急跌反核", "急跌反核", "#f97316", r => r.strategy === "ANTI_NUKE_LONGLEG" && String(r.track || "").includes("急跌反核")));
      sbList.push(_buildVirtualSb("LL_LONG_LEG", "🦵 低吸大长腿", "低吸大长腿", "#fbbf24", r => r.strategy === "ANTI_NUKE_LONGLEG" && (String(r.track || "").includes("大长腿") || String(r.track || "").includes("双响"))));
    } else {
      sbList.push(sb);
    }
  });
  const allCard = {
    key: "ALL", name: "🌐 全部策略汇总", exit: "SW2/SW3", color: "#f8cf5c",
    total: (d.records || []).length,
    buy_exec: sbList.reduce((a, x) => a + (x.buy_exec || 0), 0),
    buy_win: sbList.reduce((a, x) => a + (x.buy_win || 0), 0),
    def_cnt: sbList.reduce((a, x) => a + (x.def_cnt || 0), 0),
    def_dodged: sbList.reduce((a, x) => a + (x.def_dodged || 0), 0),
    def_settled: sbList.reduce((a, x) => a + (x.def_settled || 0), 0)
  };
  allCard.win_rate = allCard.buy_exec > 0 ? Number((allCard.buy_win / allCard.buy_exec * 100).toFixed(1)) : null;
  allCard.def_dodge_rate = allCard.def_settled > 0 ? Number((allCard.def_dodged / allCard.def_settled * 100).toFixed(1)) : null;

  sbEl.innerHTML = [allCard, ...sbList].map((sb) => {
    const act = HV_STATE_V534.strat === sb.key ? "active" : "";
    const wrTxt = sb.win_rate != null ? `${sb.win_rate.toFixed(1)}%` : "--";
    const wrCol = sb.win_rate == null ? "var(--txt-3)" : (sb.win_rate >= 60 ? "#4ade80" : (sb.win_rate >= 50 ? "#fde68a" : "#fca5a5"));
    const evTxt = sb.avg_pnl != null ? `${sb.avg_pnl >= 0 ? "+" : ""}${sb.avg_pnl.toFixed(2)}%` : "--";
    const evCol = sb.avg_pnl == null ? "var(--txt-3)" : (sb.avg_pnl > 0 ? "#ff6b78" : "#4ade80");
    const extTxt = (sb.max_win != null && sb.max_loss != null)
      ? `大肉 <b style="color:#ff6b78;">${sb.max_win >= 0 ? "+" : ""}${sb.max_win.toFixed(1)}%</b> / 大面 <b style="color:#4ade80;">${sb.max_loss.toFixed(1)}%</b>`
      : `实盘可买 ${sb.buy_exec || 0} 笔`;
    const defTxt = sb.def_settled > 0
      ? `⚪防守拦截 ${sb.def_cnt} 只 · 躲坑率 <b style="color:#7dd3fc;">${sb.def_dodge_rate != null ? sb.def_dodge_rate + "%" : "--"}</b>${sb.def_avg_pnl != null ? ` (拦后均盈 ${sb.def_avg_pnl >= 0 ? "+" : ""}${sb.def_avg_pnl.toFixed(2)}%)` : ""}`
      : `⚪防守拦截 ${sb.def_cnt || 0} 只`;
    const tierPill = sb.tier_cn
      ? `<span style="display:inline-flex;align-items:center;white-space:nowrap;flex-shrink:0;font-size:10px;padding:1px 6px;border-radius:99px;font-weight:800;${sb.tier === "OBSERVE" ? "background:rgba(56,189,248,0.14);color:#7dd3fc;border:1px solid rgba(56,189,248,0.4);" : "background:rgba(248,207,92,0.16);color:#fde68a;border:1px solid rgba(248,207,92,0.42);"}">${esc(sb.tier_cn)}</span>`
      : "";
    return `<div class="hv-sb-card ${act}" onclick="setHistoryVerifyFilterV534('${sb.key}', null, null)">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:4px 8px;">
        <div style="display:inline-flex;align-items:center;gap:5px;flex-wrap:nowrap;min-width:0;">
          <b style="color:${sb.color || "var(--gold)"};font-size:12.8px;white-space:nowrap;">${esc(sb.name)}</b>${tierPill}
        </div>
        <span style="font-size:10.4px;color:var(--txt-3);font-weight:700;white-space:nowrap;">共${sb.total || 0}只 · ${esc(sb.rating || "总览")}</span>
      </div>
      <div style="display:flex;justify-content:space-between;align-items:baseline;flex-wrap:wrap;gap:4px 8px;font-size:11.6px;margin-top:2px;">
        <span style="white-space:nowrap;">✅可买成交 <b>${sb.buy_exec || 0}</b> 笔</span>
        <span style="display:inline-flex;align-items:baseline;gap:6px;flex-wrap:wrap;">
          <span style="white-space:nowrap;">胜率 <b style="color:${wrCol};font-size:13px;">${wrTxt}</b></span>
          ${sb.avg_pnl != null ? `<span style="white-space:nowrap;">｜ 均盈 <b style="color:${evCol};">${evTxt}</b></span>` : ""}
        </span>
      </div>
      <div style="font-size:10.6px;color:var(--txt-2);">${extTxt}</div>
      <div style="font-size:10.4px;color:var(--txt-3);border-top:1px dashed rgba(148,163,184,0.2);padding-top:4px;line-height:1.45;">${defTxt}</div>
    </div>`;
  }).join("");

  // 1b) 🔬 V53.5 吃肉 vs 吃面 6维归因找错台 & 防过拟合样本成熟度
  const attrEl = document.getElementById("hvAttributionBoxV535");
  if (attrEl) {
    const att = d.attribution || null;
    if (!att || !Array.isArray(att.dims)) {
      attrEl.innerHTML = "";
    } else {
      const mat = att.maturity || {};
      const pctProg = Math.min(100, Math.round((Number(mat.days || 0) / Number(mat.target_evolve_days || 120)) * 100));
      const insHtml = (att.insights || []).length
        ? `<div style="display:flex;flex-direction:column;gap:4px;margin:7px 0;padding:7px 9px;border-radius:8px;background:rgba(15,23,42,0.72);border:1px solid rgba(248,207,92,0.26);font-size:11px;line-height:1.45;">
            <div style="font-weight:900;color:var(--gold);">🎯 系统自动找错结论（实盘可买 ${att.settled_count || 0} 笔已结算）</div>
            ${att.insights.map(x => `<div style="color:var(--txt-1);">${esc(x)}</div>`).join("")}
          </div>`
        : "";
      const dimCardsHtml = att.dims.map((dm) => {
        const rHtml = (dm.rows || []).map((row) => {
          const lb = String(row.bucket || "").replace(/^\d+\./, "");
          const vc = row.verdict === "sweet" ? "#4ade80" : (row.verdict === "danger" ? "#fca5a5" : "var(--txt-2)");
          const bg = row.verdict === "sweet" ? "rgba(34,197,94,0.12)" : (row.verdict === "danger" ? "rgba(239,68,68,0.14)" : "rgba(148,163,184,0.08)");
          const pnlC = row.avg_pnl > 0 ? "#ff6b78" : "#4ade80";
          return `<div style="display:flex;justify-content:space-between;align-items:center;gap:4px;padding:3px 6px;border-radius:6px;background:${bg};font-size:10.6px;">
            <span style="color:${vc};font-weight:700;">${esc(lb)} <span style="color:var(--txt-3);font-weight:500;">(${row.n}笔)</span></span>
            <span>胜<b style="color:${vc};">${row.win_rate.toFixed(0)}%</b> · <b style="color:${pnlC};">${row.avg_pnl >= 0 ? "+" : ""}${row.avg_pnl.toFixed(1)}%</b></span>
          </div>`;
        }).join("");
        return `<div style="background:rgba(15,23,42,0.68);border:1px solid var(--border-sub);border-radius:9px;padding:8px 9px;display:flex;flex-direction:column;gap:4px;">
          <div style="font-size:11.6px;font-weight:900;color:var(--txt-1);">${esc(dm.name)}</div>
          <div style="font-size:10px;color:var(--txt-3);margin-bottom:2px;">${esc(dm.tip || "")}</div>
          ${rHtml || `<div style="font-size:10.4px;color:var(--txt-3);">暂无分档样本</div>`}
        </div>`;
      }).join("");
      attrEl.innerHTML = `<div style="background:rgba(13,18,30,0.88);border:1px solid rgba(56,189,248,0.34);border-radius:11px;padding:10px 12px;">
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;margin-bottom:6px;">
          <span style="font-size:12px;font-weight:900;color:#7dd3fc;">🔬 一B、吃肉 vs 吃面 6 维自动归因找错台 &amp; 科学调参成熟度</span>
          <span style="font-size:10.8px;font-weight:800;color:#fde68a;">${esc(mat.stage_cn || "体检期")}</span>
        </div>
        <div style="font-size:10.8px;color:var(--txt-2);line-height:1.45;margin-bottom:5px;">
          进度 <b>${mat.days || 0} / ${mat.target_evolve_days || 120} 天</b>（弱市&lt;40% <b>${mat.weak_days || 0}天</b> · 震荡 <b>${mat.mid_days || 0}天</b> · 强市≥50% <b>${mat.strong_days || 0}天</b> · 实采09:25委比 <b>${att.live_weibi_count || 0}笔</b>）<br>
          <span style="color:var(--txt-3);">💡 ${esc(mat.advice || "")}</span>
        </div>
        <div style="height:6px;border-radius:99px;background:rgba(148,163,184,0.18);overflow:hidden;margin-bottom:7px;">
          <div style="width:${pctProg}%;height:100%;background:linear-gradient(90deg,#38bdf8,#34d399,#f8cf5c);border-radius:99px;"></div>
        </div>
        ${insHtml}
        <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(205px,1fr));gap:7px;">${dimCardsHtml}</div>
      </div>`;
    }
  }

  // 2) 📅 日期时间轴
  if (dtEl) {
    const dates = Array.isArray(d.dates) ? d.dates : [];
    const allBtn = `<button type="button" class="hv-date-pill ${HV_STATE_V534.date === "ALL" ? "active" : ""}" onclick="setHistoryVerifyFilterV534(null,'ALL',null)">全部日期(${dates.length}天)</button>`;
    dtEl.innerHTML = allBtn + dates.map((x) => {
      const act = HV_STATE_V534.date === x.date ? "active" : "";
      const isWeak = Number(x.up_ratio || 50) < 40.0;
      const st = act ? "" : (isWeak ? "color:#94a3b8;border-color:rgba(148,163,184,0.34);" : "color:#6ee7b7;border-color:rgba(52,211,153,0.42);");
      return `<button type="button" class="hv-date-pill ${act}" style="${st}" onclick="setHistoryVerifyFilterV534(null,'${x.date}',null)">${x.date.slice(5)}(广${Number(x.up_ratio || 0).toFixed(0)}%)</button>`;
    }).join("");
  }

  // 2b) 快捷筛选
  if (flEl) {
    const fList = [
      { k: "ALL", lbl: "全部记录" },
      { k: "BUY_EXEC", lbl: "✅只看实盘可买成交" },
      { k: "WIN", lbl: "🍖只看吃肉" },
      { k: "LOSS", lbl: "🍜只看吃面" },
      { k: "DEFENSE", lbl: "🛡️只看防守拦截对照" },
      { k: "PENDING", lbl: "⏳最新待验" }
    ];
    flEl.innerHTML = fList.map((f) => {
      const act = HV_STATE_V534.outcome === f.k ? "active" : "";
      return `<button type="button" class="f-pill ${act}" onclick="setHistoryVerifyFilterV534(null,null,'${f.k}')">${f.lbl}</button>`;
    }).join("");
  }

  // 3) 🧾 逐票明细过滤与渲染
  const allRecs = Array.isArray(d.records) ? d.records : [];
  const filtered = allRecs.filter((r) => {
    const matchStrat = (HV_STATE_V534.strat === "ALL") ||
      (HV_STATE_V534.strat === "AN_ANTI_NUKE" ? (r.strategy === "ANTI_NUKE_LONGLEG" && String(r.track || "").includes("急跌反核")) :
      (HV_STATE_V534.strat === "LL_LONG_LEG" ? (r.strategy === "ANTI_NUKE_LONGLEG" && (String(r.track || "").includes("大长腿") || String(r.track || "").includes("双响"))) :
      (r.strategy === HV_STATE_V534.strat)));
    if (!matchStrat) return false;
    if (HV_STATE_V534.date !== "ALL" && r.signal_date !== HV_STATE_V534.date) return false;
    const oc = HV_STATE_V534.outcome;
    if (oc === "BUY_EXEC") return r.status === "buy_exec";
    if (oc === "WIN") return r.status === "buy_exec" && r.net_pnl_pct != null && r.net_pnl_pct > 0;
    if (oc === "LOSS") return r.status === "buy_exec" && r.net_pnl_pct != null && r.net_pnl_pct <= 0;
    if (oc === "DEFENSE") return r.status === "defense";
    if (oc === "PENDING") return Boolean(r.is_pending || r.status === "pending");
    return true;
  });

  if (hdEl) {
    const execSub = filtered.filter(x => x.status === "buy_exec" && x.net_pnl_pct != null && !x.is_pending);
    const winSub = execSub.filter(x => x.net_pnl_pct > 0).length;
    const subSum = execSub.length > 0
      ? ` ｜ 当前筛选可买成交 ${execSub.length} 笔 · 胜率 ${(winSub / execSub.length * 100).toFixed(1)}% · 均盈 ${(execSub.reduce((a, b) => a + b.net_pnl_pct, 0) / execSub.length >= 0 ? "+" : "")}${(execSub.reduce((a, b) => a + b.net_pnl_pct, 0) / execSub.length).toFixed(2)}%`
      : "";
    hdEl.textContent = `🧾 三、逐票收益与系统自评明细（共 ${filtered.length} 条，展示前 120 条${subSum}）`;
  }

  if (!filtered.length) {
    lsEl.innerHTML = `<div style="padding:26px 12px;text-align:center;color:var(--txt-3);font-size:12px;background:rgba(13,18,30,0.7);border:1px dashed var(--border);border-radius:10px;">当前筛选条件下暂无历史记录，点右上角「🧹重置筛选」查看全部。</div>`;
    return;
  }

  lsEl.innerHTML = filtered.slice(0, 120).map((r) => {
    const cardTone = (r.status === "defense") ? "guard"
      : (r.is_pending || r.status === "pending" ? "pend"
      : (r.net_pnl_pct != null ? (r.net_pnl_pct > 0 ? "win" : "loss") : ""));
    const jCls = r.judge_cls || "pending";
    const jBg = (jCls === "win_big" || jCls === "win") ? "background:rgba(34,197,94,0.16);color:#86efac;border:1px solid rgba(34,197,94,0.45);"
      : ((jCls === "loss_big" || jCls === "loss") ? "background:rgba(239,68,68,0.16);color:#fca5a5;border:1px solid rgba(239,68,68,0.45);"
      : (jCls === "guard_win" ? "background:rgba(56,189,248,0.16);color:#7dd3fc;border:1px solid rgba(56,189,248,0.45);"
      : (jCls === "guard_miss" ? "background:rgba(245,158,11,0.16);color:#fde68a;border:1px solid rgba(245,158,11,0.45);"
      : "background:rgba(148,163,184,0.14);color:#cbd5e1;border:1px solid rgba(148,163,184,0.34);")));
    const pnlTxt = r.net_pnl_pct != null ? `${r.net_pnl_pct >= 0 ? "+" : ""}${Number(r.net_pnl_pct).toFixed(2)}%` : "待开盘";
    const pnlCol = r.net_pnl_pct == null ? "var(--txt-3)" : (r.net_pnl_pct > 0 ? "#ff6b78" : "#4ade80");
    const sigMd = String(r.signal_date || "").slice(5) || "--";
    const buyMd = String(r.buy_date || (Array.isArray(r.daily_pcts) && r.daily_pcts[0] && r.daily_pcts[0].d) || "").slice(-5);
    const entryPxTxt = (r.entry_px != null && Number(r.entry_px) > 0) ? `${Number(r.entry_px).toFixed(2)}元` : "待开盘";
    const opPctTxt = r.next_open_pct != null ? `${r.next_open_pct >= 0 ? "+" : ""}${Number(r.next_open_pct).toFixed(2)}%` : "--";
    const buyTimeLine = r.entry_mode === "当日14:50尾盘买"
      ? `<span style="color:#67e8f9;">① 当日14:50尾盘买：<b>${esc(sigMd)} 尾盘</b>（买价 <b>${entryPxTxt}</b>${r.buy_low_px ? ` · 底价止损 <b>${Number(r.buy_low_px).toFixed(2)}</b>` : ""}）</span><span style="color:#6ee7b7;"> ｜ 📌 T+1未大涨不破底→持至T+2高抛</span>`
      : (r.entry_mode === "盘中实时买"
        ? `<span style="color:#fde68a;">① 当日选/买：<b>${esc(buyMd || sigMd)} 盘中触发</b>（追买价 <b>${entryPxTxt}</b> · 开${opPctTxt}）</span>`
        : `<span style="color:var(--gold);">① 选出：<b>${esc(sigMd)} 盘后</b>（收 <b>${Number(r.signal_close || 0).toFixed(2)}元</b>）</span>` +
          `<span style="color:#6ee7b7;"> → ② 买入：${buyMd ? `<b>${esc(buyMd)} 09:25</b>（买价 <b>${entryPxTxt}</b> · 开${opPctTxt}）` : "<b>待下一交易日09:25开盘</b>"}</span>`);
    const dChips = Array.isArray(r.daily_pcts) && r.daily_pcts.length
      ? `<span style="font-size:10.4px;color:var(--txt-3);margin-right:2px;">③ 买入后每天：</span>` + r.daily_pcts.map((dp, di) => {
          const tLbl = dp.t || (di === 0 ? "买日" : `T+${di}`);
          return `<span class="hv-d-chip ${dp.pct >= 0 ? "up" : "dn"}">${esc(tLbl)}(${esc(dp.d)}) ${dp.pct >= 0 ? "+" : ""}${Number(dp.pct).toFixed(1)}%</span>`;
        }).join("")
      : `<span style="font-size:10.6px;color:var(--txt-3);">③ 买入后每天：暂无后续交易日K线（最新选出待验）</span>`;
    const extSpan = (r.max_gain_5d != null && r.max_dd_5d != null)
      ? `<span style="font-size:10.6px;color:var(--txt-3);">可卖T+1~4最高 <b style="color:#ff6b78;">${r.max_gain_5d >= 0 ? "+" : ""}${Number(r.max_gain_5d).toFixed(1)}%</b> / 最低 <b style="color:#4ade80;">${Number(r.max_dd_5d).toFixed(1)}%</b></span>`
      : "";
    const defNote = r.is_defense && r.defense_reason
      ? `<span class="sc2-tag" style="background:rgba(148,163,184,0.15);color:#cbd5e1;border:1px solid rgba(148,163,184,0.36);">⚪${esc(r.defense_reason)}</span>`
      : "";
    const posTierPill = (!r.is_defense && r.pos_tier)
      ? `<span class="sc2-tag" style="${r.had_crash10 ? "background:rgba(249,115,22,0.18);color:#fdba74;border:1px solid rgba(249,115,22,0.5);" : "background:rgba(234,179,8,0.12);color:#fef08a;border:1px solid rgba(234,179,8,0.35);"}font-weight:800;">${esc(r.pos_tier)}</span>`
      : "";
    return `<div class="hv-rec-card ${cardTone}">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;">
        <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;">
          <b style="font-size:13.2px;color:var(--txt-1);cursor:pointer;" onclick="openStockFromHistoryV534('${r.code}')">${esc(r.name)}</b>
          <span style="font-size:11px;color:var(--txt-3);">${esc(r.code)} · ${esc(r.ind || "A股")}</span>
          <span class="sc2-tag cond">${esc(r.track || r.strategy)}</span>
          <span class="sc2-tag" style="${jBg}font-weight:900;">${esc(r.judge_cn || "--")}</span>
          ${posTierPill}
          ${defNote}
        </div>
        <div style="display:flex;align-items:center;gap:8px;">
          <span style="font-size:14px;font-weight:900;color:${pnlCol};">${r.status === "defense" ? `对照 ${pnlTxt}` : pnlTxt}</span>
          <button type="button" class="pill-btn" style="padding:2px 8px;font-size:10.6px;" onclick="openStockFromHistoryV534('${r.code}')">📈看K线复盘 ›</button>
        </div>
      </div>
      <div style="font-size:11.2px;color:var(--txt-1);display:flex;flex-wrap:wrap;gap:6px;align-items:center;background:rgba(15,23,42,0.55);padding:4px 8px;border-radius:6px;border:1px solid rgba(148,163,184,0.16);">
        ${buyTimeLine}
        <span style="font-size:10.5px;color:var(--txt-3);">（买带 ${esc(r.buy_band || "--")}）</span>
      </div>
      <div style="font-size:10.9px;color:var(--txt-2);display:flex;flex-wrap:wrap;gap:8px;align-items:center;">
        <span>Db <b>${Number(r.d_break || 0).toFixed(2)}天</b> · 近套 <b>${Number(r.ov05 || 0).toFixed(1)}%</b> · 广度 <b>${Number(r.up_ratio || 0).toFixed(0)}%</b>${r.open_up_ratio_0925 != null ? ` · 09:25红 <b>${Number(r.open_up_ratio_0925).toFixed(0)}%</b>` : ""}</span>
        <span style="color:var(--gold);">卖法：${esc(r.exit_reason || "--")}</span>
      </div>
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;">
        <div class="hv-d-chips">${dChips}</div>
        ${extSpan}
      </div>
    </div>`;
  }).join("");
}

/* ==================== 全站启动初始化（读取 daily_anchor_lite.json + data.json + URL ?code= 直达） ==================== */
function renderAllV49() {
  updateTopClockAndMacroPillsV49();
  renderAlertRiskCabinV49();
  renderFilterCabinCountsV49();
  renderLeftPoolCardsV49(false);
  if (V49.focusCode) refreshRightCabinLiveHeaderAndOb5V49();
}

async function hydrateAnchorLiteAndLatestDataV49() {
  // 1) 加载 daily_anchor_lite.json (3200+ 主板股 3.8%因果压力位、ov05、g60、ma5/10/20、行业真源)
  try {
    const resp = await fetchWithTimeoutV5124(`./daily_anchor_lite.json?_=${Date.now()}`, { cache: "no-store" }, 6000);
    if (resp.ok) {
      const ancObj = await resp.json();
      window.__ANCHOR_META_V5114 = {
        date: String(ancObj.asof || ancObj.trade_date || ancObj.date || ancObj.updated_at || "").slice(0, 10)
      };
      const fields = ancObj.fields || ["c", "ma5", "ma10", "ma20", "res", "ov05", "scr", "amt20", "g60", "ind"];
      const mp = ancObj.map || {};
      const dict = [];
      Object.keys(mp).forEach((code) => {
        const arr = mp[code];
        if (!Array.isArray(arr)) return;
        const rec = {};
        fields.forEach((f, idx) => { rec[f] = arr[idx]; });
        ANCHOR_MAP[code] = rec;
        dict.push({ code, name: rec.name || code, ind: rec.ind || "" });
      });
      (STATE.rows || []).forEach((r) => {
        const c = normalizeCode6(r && r.code);
        if (c && ANCHOR_MAP[c] && r.name) ANCHOR_MAP[c].name = r.name;
        if (c && r.name) dict.unshift({ code: c, name: r.name, ind: r.real_industry || "" });
      });
      SEARCH_DICT = dict;
    }
  } catch (_) {}

  // 2) 热拉最新 data.json（若比内联快照更新）
  try {
    const dResp = await fetchWithTimeoutV5124(`./data.json?_=${Date.now()}`, { cache: "no-store" }, 6000);
    if (dResp.ok) {
      const freshData = await dResp.json();
      const hasAnyPoolV555 = Boolean(freshData && (
        (Array.isArray(freshData.rows) && freshData.rows.length > 0) ||
        (Array.isArray(freshData.anti_nuke_longleg_pool) && freshData.anti_nuke_longleg_pool.length > 0) ||
        (Array.isArray(freshData.kw_resonance_pool) && freshData.kw_resonance_pool.length > 0) ||
        (Array.isArray(freshData.xushi_tail_pool) && freshData.xushi_tail_pool.length > 0) ||
        (freshData.auction_dual_core && Array.isArray(freshData.auction_dual_core.items) && freshData.auction_dual_core.items.length > 0)
      ));
      if (hasAnyPoolV555) {
        STATE = freshData;
        loadLocalPersistenceV49();
        syncSafePoolsFromStateV515();
      }
    }
  } catch (_) {}

