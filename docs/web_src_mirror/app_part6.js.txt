
  const mm = (V49.lastMicroMeta && V49.lastMicroMeta[code]) || {};
  const s15 = Number(mm.slope15 || 0);
  const s5 = Number(mm.slope5 || 0);
  const inc15 = Number(mm.inc15 || 0);
  const slpTag = (inc15 > 20 && s15 >= 0) ? "🟢边际吃货" : ((inc15 < -20 && s15 < 0) ? "🔴边际派发" : "⚪平衡换手");
  setTxt("m4SlopeVal", `${s15 >= 0 ? "+" : ""}${s15.toFixed(2)}% / ${s5 >= 0 ? "+" : ""}${s5.toFixed(2)}%`, `micro4-v ${s15 >= 0 ? "up" : "dn"}`);
  setTxt("m4SlopeSub", `${slpTag} (15m ${inc15 >= 0 ? "+" : ""}${Math.round(inc15)}万)`);

  const asks = (qt.asks && qt.asks.length === 5) ? qt.asks : [];
  const bids = (qt.bids && qt.bids.length === 5) ? qt.bids : [];
  const totB = bids.reduce((s, x) => s + Number(x.vol || 0), 0);
  const totA = asks.reduce((s, x) => s + Number(x.vol || 0), 0);
  const wb = (totB + totA) > 0 ? ((totB - totA) / (totB + totA)) * 100 : 0;
  const outR = Number(qt.outerRatio ?? 50);
  const obTag = (wb >= 15 && outR >= 53) ? "托单抢筹" : ((wb <= -20 && outR < 47) ? "压单派发" : "多空博弈");
  setTxt("m4Ob5Val", `委比 ${wb >= 0 ? "+" : ""}${wb.toFixed(0)}% · 外盘${outR.toFixed(0)}%`, `micro4-v ${outR >= 52 ? "up" : (outR <= 48 ? "dn" : "")}`);
  setTxt("m4Ob5Sub", `买五${totB}手 vs 卖五${totA}手 · ${obTag}`);

  // 持仓 SW3/SW2 + 亏损加深>=0.8% 穿透冷却微信追报 (V49.7 Bug修复①: hold.hold_cost || hold.cost)
  const hold = isHoldingActiveV500(code) ? V49.holdingsMap[code] : null;
  const holdCostPx = hold ? Number(hold.hold_cost || hold.cost || 0) : 0;
  if (hold && px > 0 && holdCostPx > 0 && isTradingActiveSessionV49()) {
    const pnl = ((px - holdCostPx) / holdCostPx) * 100;
    const prevDeep = V49.holdLossPierceMap[code] ?? -1.5;
    if (pnl <= -1.5 && (prevDeep - pnl) >= 0.8) {
      V49.holdLossPierceMap[code] = pnl;
      pushMergedWechatHunterBatchV49([{
        code, name: qt.name || hold.name || code, chg: qt.chg || 0, px,
        patKey: "HOLD_RISK", forcePierce: true, riskLevel: "🚨亏损加深穿透追报",
        note: `在持浮亏加深至 ${pnl.toFixed(2)}%（成本 ${holdCostPx.toFixed(2)}），触发 SW3/SW2 风控穿透提醒！`
      }]);
    }
  }
}

/* 全站图表高清全屏放大镜弹窗（复用真实 ECharts option + dataZoom + 关闭自动 dispose） */
function openChartZoomModalV49(side) {
  const modal = document.getElementById("chartZoomModal");
  const box = document.getElementById("chZoomCanvas");
  const titleEl = document.getElementById("chartZoomTitle");
  if (!modal || !box || typeof echarts === "undefined") return;
  const srcInst = (side === "right")
    ? echarts.getInstanceByDom(document.getElementById("chRightCyq"))
    : echarts.getInstanceByDom(document.getElementById("chLeftMain"));
  if (!srcInst || (srcInst._renderedCode && srcInst._renderedCode !== V49.focusCode)) return showToast("当前股票图表正在刷新，请稍候 1 秒再放大", "warn", 1600);

  const curRow = findRowByCodeV49(V49.focusCode) || {};
  const qt = V49.liveQt[V49.focusCode] || {};
  const stockTitle = `${qt.name || curRow.name || V49.focusCode || ""} (${V49.focusCode || ""})`;
  if (titleEl) {
    titleEl.textContent = side === "right"
      ? `🔍 300日筹码峰高清全屏（含每格距现价%） · ${stockTitle}`
      : `🔍 高清全屏看图（支持缩放/十字光标） · ${stockTitle}`;
  }
  modal.classList.add("show");
  if (V49.zoomChartInst) {
    try { V49.zoomChartInst.dispose(); } catch (_) {}
    V49.zoomChartInst = null;
  }
  setTimeout(() => {
    try {
      const opt = srcInst.getOption();
      const dz = [{ type: "inside", xAxisIndex: side === "right" ? undefined : [0, 1, 2, 3].filter(i => (opt.xAxis || [])[i]) }];
      if (side === "right") {
        dz[0] = { type: "inside", yAxisIndex: [0] };
      } else {
        const axIdxs = [0, 1, 2, 3].filter(i => (opt.xAxis || [])[i]);
        dz[0] = { type: "inside", xAxisIndex: axIdxs };
        dz.push({ type: "slider", xAxisIndex: axIdxs, height: 16, bottom: 4 });
        if (Array.isArray(opt.grid)) {
          const gCnt = opt.grid.length;
          const zoomW = Math.max(320, box.clientWidth || window.innerWidth || 720);
          opt.grid.forEach((g, gi) => {
            g.right = Math.max(Number(g.right || 18), 38);
            if (gCnt === 3) {
              if (gi === 0) { g.top = V49.leftChartTab === "fs" ? 42 : 16; g.height = "40%"; }
              if (gi === 1) { g.top = "52%"; g.height = "14%"; }
              if (gi === 2) { g.top = "70%"; g.height = "16%"; }
            } else if (gCnt === 4) {
              if (gi === 0) { g.top = 12; g.height = "17%"; }
              if (gi === 1) { g.top = "33%"; g.height = "15%"; }
              if (gi === 2) { g.top = "52%"; g.height = "14%"; }
              if (gi === 3) { g.top = "70%"; g.height = "15%"; }
            }
          });
          if (Array.isArray(opt.series)) {
            opt.series.forEach((sr) => {
              if (sr && sr.name === "六灯阵列" && Array.isArray(opt.xAxis) && opt.xAxis[1] && Array.isArray(opt.xAxis[1].data)) {
                const nCols = Math.max(1, opt.xAxis[1].data.length);
                const zTileW = Math.max(4, Math.min(14, Math.floor((zoomW - 95) / nCols) - 1));
                sr.symbolSize = [zTileW, 8];
              }
            });
          }
        }
      }
      opt.dataZoom = dz;
      opt.animation = false;
      V49.zoomChartInst = echarts.init(box);
      V49.zoomChartInst.setOption(opt, true);
      V49.zoomChartInst.resize();
    } catch (_) {
      showToast("放大渲染异常，请重试", "warn", 1800);
    }
  }, 60);
}
function closeChartZoomModalV49() {
  const modal = document.getElementById("chartZoomModal");
  if (modal) modal.classList.remove("show");
  if (V49.zoomChartInst) {
    try { V49.zoomChartInst.dispose(); } catch (_) {}
    V49.zoomChartInst = null;
  }
}

/* V50.3 三联分时形态图层：清爽结构点 + 封板停警 + 各类逃顶红标全天至多1次(且封顶2枚防刷屏) */
function buildV495PatternAndEscapeOverlay(code, pts, prevC, qt, anc, calArr, bookArr, inc15mArr, markPoints) {
  const extraMarkLines = [];
  const markAreas = [];
  const caps = [];
  const slope15Arr = [];
  const n = pts.length;
  const g60 = Number((anc && anc.g60) || 0);
  const ov05 = Number((anc && anc.ov05) ?? 15);
  const ma5 = Number((anc && anc.ma5) || 0);
  const lastPxEnd = n > 0 ? Number(pts[n - 1][1] || (qt && qt.price) || 0) : Number((qt && qt.price) || 0);
  const lastChgEnd = prevC > 0 ? ((lastPxEnd - prevC) / prevC) * 100 : Number((qt && qt.chg) || 0);
  const isLimitUpNow = (lastChgEnd >= 9.4) || Boolean(qt && qt.isLimitUpSealed);
  const lastCool = {};
  let negRiskCount = markPoints.filter(m => m && m.name === "冲高破均").length;
  const canMark = (tag, idx, isOnceRisk = false) => {
    if (isOnceRisk) {
      if (isLimitUpNow || negRiskCount >= 2 || lastCool[tag] !== undefined) return false;
      lastCool[tag] = idx;
      negRiskCount++;
      return true;
    }
    if (lastCool[tag] !== undefined) return false;
    lastCool[tag] = idx;
    return true;
  };
  const pushBadge = (tag, idx, pxVal, isNeg, isTop) => {
    markPoints.push({
      name: tag,
      coord: [idx, pxVal],
      symbol: isNeg ? "triangle" : "pin",
      symbolRotate: isNeg ? 180 : 0,
      symbolSize: isNeg ? 13 : 24,
      itemStyle: { color: isNeg ? "#ef4444" : "#0ea5e9", borderColor: "#ffffff", borderWidth: 1 },
      label: {
        show: true, formatter: tag, position: isTop ? "top" : "bottom", distance: 4,
        align: idx <= 14 ? "left" : (idx >= n - 16 ? "right" : "center"),
        backgroundColor: isNeg ? "#991b1b" : "#0c4a6e", borderColor: isNeg ? "#ff4d5a" : "#38bdf8",
        borderWidth: 1, borderRadius: 4, padding: [2, 5], color: "#fff", fontSize: 9.5, fontWeight: "bold"
      }
    });
  };

  for (let i = 0; i < n; i++) {
    const pNow = Number(pts[i][1] || 0);
    const p15 = Number(pts[Math.max(0, i - 15)][1] || pNow);
    slope15Arr.push(p15 > 0 ? ((pNow - p15) / p15) * 100 : 0);
  }
  const s15Last = slope15Arr.length ? slope15Arr[slope15Arr.length - 1] : 0;
  const s5Last = n >= 6 && pts[n - 6][1] > 0 ? ((pts[n - 1][1] - pts[n - 6][1]) / pts[n - 6][1]) * 100 : 0;
  const inc15Last = inc15mArr.length ? Number(inc15mArr[inc15mArr.length - 1].value || 0) : 0;
  V49.lastMicroMeta[code] = { slope15: s15Last, slope5: s5Last, inc15: inc15Last };

  // 1) 窄箱横盘金虚线框 + 横盘突破
  if (n >= 26) {
    const boxStart = n - 24, boxEnd = n - 2;
    let bHi = -Infinity, bLo = Infinity, aboveVw = 0;
    for (let i = boxStart; i <= boxEnd; i++) {
      const p = Number(pts[i][1] || 0), vw = Number(pts[i][2] || p);
      if (p > bHi) bHi = p;
      if (p > 0 && p < bLo) bLo = p;
      if (p >= vw * 0.998) aboveVw++;
    }
    const amp = bLo > 0 ? ((bHi - bLo) / bLo) * 100 : 99;
    if (amp <= 2.1 && aboveVw / (boxEnd - boxStart + 1) >= 0.78) {
      markAreas.push([{
        name: `${boxEnd - boxStart + 1}m窄箱 振${amp.toFixed(1)}%`,
        xAxis: boxStart, yAxis: bLo,
        itemStyle: { color: "rgba(248,207,92,0.08)", borderColor: "#f8cf5c", borderWidth: 1.2, borderType: "dashed" },
        label: { show: true, position: "top", distance: 3, color: "#f8cf5c", fontSize: 9.5, fontWeight: "bold", backgroundColor: "rgba(15,23,42,0.85)", padding: [1, 4], borderRadius: 3 }
      }, { xAxis: boxEnd, yAxis: bHi }]);
      caps.push({ text: `📦${boxEnd - boxStart + 1}m窄箱 振${amp.toFixed(1)}%`, cls: "pos" });
      if (Number(pts[n - 1][1] || 0) > bHi * 1.001 && canMark("横盘突破", n - 1)) {
        pushBadge("横盘突破", n - 1, Number(pts[n - 1][1]), false, false);
        caps.push({ text: "🚀横盘突破", cls: "pos" });
      }
    }
  }

  // 2) W双底结构（一底 / 二底缩量 / W双底颈线蓝虚线 / W双底吸）
  if (n >= 35) {
    let i1 = 4, l1 = Infinity;
    const midCut = Math.floor(n * 0.55);
    for (let i = 4; i < midCut; i++) {
      const p = Number(pts[i][1] || 0);
      if (p > 0 && p < l1) { l1 = p; i1 = i; }
    }
    let iNeck = i1 + 3, hNeck = -Infinity;
    for (let i = i1 + 2; i < Math.min(n - 6, i1 + 30); i++) {
      const p = Number(pts[i][1] || 0);
      if (p > hNeck) { hNeck = p; iNeck = i; }
    }
    let i2 = iNeck + 2, l2 = Infinity;
    for (let i = iNeck + 2; i < n - 1; i++) {
      const p = Number(pts[i][1] || 0);
      if (p > 0 && p < l2) { l2 = p; i2 = i; }
    }
    const wAmp = l1 > 0 ? ((hNeck - l1) / l1) * 100 : 0;
    const v1 = Number(pts[i1][3] || 0), v2 = Number(pts[i2][3] || 0);
    if (l1 > 0 && l2 >= l1 * 0.992 && l2 <= l1 * 1.012 && wAmp >= 1.1 && i2 > iNeck) {
      if (canMark("一底", i1)) pushBadge("一底", i1, l1, false, false);
      if (canMark("二底缩量", i2)) pushBadge(v2 <= v1 * 1.05 ? "二底缩量" : "W双底吸", i2, l2, false, false);
      extraMarkLines.push({ yAxis: hNeck, lineStyle: { color: "#38bdf8", type: "dashed", width: 1.3 }, label: { formatter: "W双底颈线 " + hNeck.toFixed(2), position: "insideMiddleTop", color: "#38bdf8", fontSize: 9.5, backgroundColor: "rgba(15,23,42,0.85)", padding: [1, 4], borderRadius: 3 } });
      caps.push({ text: `🚜W双底颈线 ${hNeck.toFixed(2)}`, cls: "pos" });
    }
  }

  // 3) 独立猎手精准触发点（回踩5日线 / 炸板反核+3% / 轻套急拉）
  let dayMaxPx = 0, touchedZt = false;
  for (let i = 1; i < n; i++) {
    const px = Number(pts[i][1] || 0);
    const vw = Number(pts[i][2] || px);
    const chg = prevC > 0 ? ((px - prevC) / prevC) * 100 : 0;
    if (px > dayMaxPx) dayMaxPx = px;
    if (prevC > 0 && px >= prevC * 1.094) touchedZt = true;

    if (g60 < 45.0 && ma5 > 0 && Math.abs(px - ma5) / ma5 <= 0.006 && px >= vw * 0.996) {
      let _ma5PrevHi = -Infinity, _ma5PrevLo = Infinity;
      for (let _mk = Math.max(0, i - 15); _mk < i; _mk++) {
        const _mpv = Number(pts[_mk][1] || 0);
        if (_mpv > _ma5PrevHi) _ma5PrevHi = _mpv;
        if (_mpv > 0 && _mpv < _ma5PrevLo) _ma5PrevLo = _mpv;
      }
      if (_ma5PrevHi > ma5 * 1.006 && px >= ma5 * 0.996 && canMark("回踩5日线", i)) {
        pushBadge("回踩5日线", i, px, false, false);
        caps.push({ text: "🥇回踩5日线", cls: "pos" });
      } else if (_ma5PrevLo < ma5 * 0.995 && px >= ma5 * 1.001 && (inc15mArr[i] && inc15mArr[i].value > 0) && canMark("突破5日线", i)) {
        pushBadge("突破5日线", i, px, false, false);
        caps.push({ text: "🚀突破5日线", cls: "pos" });
      }
    }
    if (g60 < 15.0 && ov05 <= 12.0 && chg >= 7.5 && chg <= 8.5 && canMark("轻套急拉", i)) {
      pushBadge("轻套急拉", i, px, false, false);
      caps.push({ text: "⚡独立猎手·轻套急拉", cls: "pos" });
    }

    // 4) 6年盲测S/A级逃顶红标（每类全天至多1次 + 封板零红标误报 + 诱多必须跌破均价线）
    const _negFlowAuc = (calArr[i] < -80 || (inc15mArr[i] && inc15mArr[i].value < -80));
    if (i >= 2 && i <= 8 && prevC > 0 && ((pts[0][1] - prevC) / prevC) * 100 >= 2.5 && px < vw * 0.996 && px < pts[0][1] * 0.988 && _negFlowAuc && canMark("竞价诱多", i, true)) {
      pushBadge("竞价诱多", i, px, true, true);
      caps.push({ text: "🚨竞价诱多(避坑74.5%)", cls: "neg" });
    }
    const _negZha = (px < vw * 0.998 || (inc15mArr[i] && inc15mArr[i].value < -50));
    if (touchedZt && dayMaxPx > 0 && ((dayMaxPx - px) / dayMaxPx) * 100 >= 2.0 && _negZha && canMark("炸板防埋", i, true)) {
      pushBadge("炸板防埋", i, px, true, true);
      caps.push({ text: "🚨炸板防埋(避坑67.2%)", cls: "neg" });
    }
    if (g60 >= 35.0 && px < vw * 0.992 && (inc15mArr[i] && inc15mArr[i].value < -150) && canMark("高位砸盘", i, true)) {
      pushBadge("高位砸盘", i, px, true, true);
      caps.push({ text: "🚨高位砸盘(避坑62.3%)", cls: "neg" });
    }
    const _inc15Here = Number((inc15mArr[i] && inc15mArr[i].value) || 0);
    const bookDiv = (bookArr[i] > 180 && calArr[i] < -120 && px < vw * 0.994);
    const upperRetreat = (dayMaxPx > prevC * 1.045 && ((dayMaxPx - px) / dayMaxPx) * 100 >= 3.0 && px < vw * 0.994 && _inc15Here < -80);
    if ((bookDiv || upperRetreat) && canMark("诱多减半", i, true)) {
      pushBadge("诱多减半", i, px, true, true);
      caps.push({ text: "⚠️冲高破均减半", cls: "neg" });
    }
    // ⑤ 单边阴跌破均流出警报（全程未冲高>=3%，但在均价线水下持续放量流出，解决一路向下没提醒的盲区）
    if (i >= 12 && dayMaxPx < prevC * 1.03 && chg <= -1.8 && px < vw * 0.992 && calArr[i] <= -500 && _inc15Here <= -60 && canMark("阴跌破均", i, true)) {
      pushBadge("阴跌破均", i, px, true, true);
      caps.push({ text: "🚨持续破均流出(禁接刀)", cls: "neg" });
    }
  }
  if (isLimitUpNow && n > 1) {
    let sealIdx = n - 1;
    for (let i = 0; i < n; i++) {
      if (Number(pts[i][1] || 0) >= lastPxEnd * 0.998) { sealIdx = i; break; }
    }
    if (canMark("🚀封板", sealIdx)) {
      pushBadge("🚀封板", sealIdx, lastPxEnd, false, true);
      caps.unshift({ text: "🚀已封涨停锁仓", cls: "pos" });
    }
  }
  // V49.7/V50.0: 在持股命中分时 5 大逃顶红标同步触发微信直推（严禁对已卖出/墓碑股提醒）
  const _holdEsc = isHoldingActiveV500(code) ? V49.holdingsMap[code] : null;
  if (_holdEsc && isTradingActiveSessionV49() && markPoints.length) {
    const _escNames = new Set(["竞价诱多", "炸板防埋", "高位砸盘", "诱多减半", "冲高破均"]);
    const _recentEsc = markPoints.filter(m => _escNames.has(m.name) && (n - m.coord[0]) <= 3);
    if (_recentEsc.length) {
      const _topE = _recentEsc[_recentEsc.length - 1];
      pushMergedWechatHunterBatchV49([{
        code, name: (qt && qt.name) || _holdEsc.name || code, chg: (qt && qt.chg) || 0, px: Number(_topE.coord[1] || (qt && qt.price) || 0),
        patKey: "HOLD_RISK", forcePierce: true, riskLevel: `🚨在持分时逃顶·${_topE.name}`,
        note: `在持股分时触发逃顶红标【${_topE.name}】，请结合五档卖单阶梯果断防守！`
      }]);
    }
  }

  // 更新微观栏下方的形态胶囊
  const capWrap = document.getElementById("stockPatternCapsules");
  if (capWrap && V49.focusCode === code) {
    const uniq = [];
    const seenT = new Set();
    caps.forEach(x => { if (!seenT.has(x.text)) { seenT.add(x.text); uniq.push(x); } });
    const _pxTail = n > 0 ? Number(pts[n - 1][1] || 0) : 0;
    const _vwTail = n > 0 ? Number(pts[n - 1][2] || _pxTail) : 0;
    const _calTail = calArr.length ? Number(calArr[calArr.length - 1] || 0) : 0;
    const _weakFlow = (_pxTail > 0 && _vwTail > 0 && _pxTail < _vwTail * 0.995 && _calTail <= -300);
    capWrap.innerHTML = uniq.length
      ? uniq.slice(0, 5).map(x => `<span class="pat-cap ${x.cls}">${esc(x.text)}</span>`).join("")
      : (_weakFlow ? `<span class="pat-cap neg">⚠️全程水下流出 · 弱势勿接</span>` : `<span class="pat-cap">结构平稳 · 待形态触发</span>`);
  }

  // V49.8: 🔥全天多词共振起爆（09:35~14:45，异类>=2类 + 红蓝双线齐升 + 空间>=3.8%，彻底停止孤立单分时词微信刷屏）
  const _bjNowRes = getBjNow();
  const _inResWin = (_bjNowRes.hm >= "09:35" && _bjNowRes.hm <= "11:30") || (_bjNowRes.hm >= "13:00" && _bjNowRes.hm <= "14:45");
  if (isTradingActiveSessionV49() && _inResWin && markPoints.length) {
    const _calLast = calArr.length ? Number(calArr[calArr.length - 1] || 0) : 0;
    const _bookLast = bookArr.length ? Number(bookArr[bookArr.length - 1] || 0) : 0;
    const _pxLast = Number(pts[n - 1][1] || (qt && qt.price) || 0);
    const _vwLast = Number(pts[n - 1][2] || _pxLast);
    const _chgLast = prevC > 0 ? ((_pxLast - prevC) / prevC) * 100 : Number((qt && qt.chg) || 0);
    const _outerR = Number((qt && qt.outerRatio) || 52);
    const _resPxF = Number((anc && anc.resPx) || 0);
    const _resGapPct = (_resPxF > 0 && _pxLast > 0) ? ((_resPxF - _pxLast) / _pxLast) * 100 : 9.9;
    const _catsHit = {};
    markPoints.forEach((m) => {
      if (["一底", "二底缩量", "W双底吸", "横盘突破"].includes(m.name)) _catsHit["结构"] = m.name;
      if (["回踩5日线", "突破5日线"].includes(m.name)) _catsHit["均线"] = m.name;
      if (["暗吸上车", "轻套急拉"].includes(m.name)) _catsHit["资金"] = m.name;
    });
    if (!_catsHit["结构"] && markAreas.length) _catsHit["结构"] = "窄箱蓄势";
    const _catCnt = Object.keys(_catsHit).length;
    const _passRes4 = (_catCnt >= 2) && (_calLast > 300) && (_bookLast >= 0) && (inc15Last > 0) && (_outerR >= 52)
      && (_pxLast >= _vwLast * 0.999) && (_chgLast >= -1.5 && _chgLast <= 5.0) && (_resGapPct >= 3.8) && (g60 < 45.0);
    if (_passRes4) {
      const _stName = (qt && qt.name) || code;
      const _dedupKey = `${_bjNowRes.ymd}_${code}_MULTI_RES`;
      if (!V49.dipAlertSentSet) V49.dipAlertSentSet = new Set();
      const _todayResCnt = Array.from(V49.dipAlertSentSet).filter(k => k.startsWith(`${_bjNowRes.ymd}_`) && k.endsWith("_MULTI_RES")).length;
      if (!V49.dipAlertSentSet.has(_dedupKey) && _todayResCnt < 3) {
        V49.dipAlertSentSet.add(_dedupKey);
        const _tagsStr = Object.values(_catsHit).join("＋");
        const _crown = _catCnt >= 3 ? "👑强共振" : "🔥多词共振";
        const _noteStr = `${_crown}(${_catCnt}类:${_tagsStr}) ｜ 主动流+${Math.round(_calLast)}万/账面+${Math.round(_bookLast)}万/15m+${Math.round(inc15Last)}万 ｜ 距压+${_resGapPct.toFixed(1)}%`;
        if (typeof recordHunterHitSilentV49 === "function") {
          recordHunterHitSilentV49(code, { name: _stName, price: _pxLast, chg: _chgLast }, (anc && anc.ind) || "", "MULTI_RESONANCE", _noteStr, _bjNowRes.hm);
          if (typeof renderFilterCabinCountsV49 === "function") renderFilterCabinCountsV49();
        }
        pushAlertStreamItemV49({
          code, name: _stName, tag: `${_crown}·${_tagsStr}`, level: "buy",
          text: `${_stName} ${_tagsStr} (${_pxLast.toFixed(2)})`, canAddPool: true
        });
        if (typeof renderAlertRiskCabinV49 === "function") renderAlertRiskCabinV49();
        if (typeof speakBriefV49 === "function") {
          speakBriefV49(`${_stName}触发${_crown}，${_tagsStr}，现价${_pxLast.toFixed(2)}`, `RES_${code}`, 300000);
        }
        pushMergedWechatHunterBatchV49([{
          code, name: _stName, chg: _chgLast, px: _pxLast,
          patKey: "MULTI_RESONANCE", riskLevel: `${_crown}起爆`,
          note: _noteStr
        }]);
      }
    }
  }

  return { extraMarkLines, markAreas, slope15Arr };
}

if (!V49.lastGearPrices) V49.lastGearPrices = { buy: 0, sell: 0, buyQueue: 0, sellNorm: 0 };
function updateOrderGearHintBarV49(code, px, qt) {
  const c = normalizeCode6(code);
  const row = findRowByCodeV49(c) || {};
  const lineKey = detectThreeLineKeyV49(row);
  const hRec = V49.hunterArchive && V49.hunterArchive[c];
  const rul = (typeof getEffectiveRulerForStock === "function") ? getEffectiveRulerForStock(c) : {};
  const od = (!rul.isHolding && lineKey) ? getOpenDecisionBreakdown(c, row, qt) : null;
  const buyAdv = buildOb5LadderAdviceV496(c, "buy", rul.anchorPx, rul.stopPx, rul.anchorPx);
  const sellAdv = buildOb5LadderAdviceV496(c, "sell", rul.stopPx, rul.stopPx, rul.fullPx);
  V49.lastGearPrices = { buy: buyAdv.fastPx, sell: sellAdv.fastPx, buyQueue: buyAdv.queuePx, sellNorm: sellAdv.normPx };
  const bEl = document.getElementById("gearBuyChip");
  const sEl = document.getElementById("gearSellChip");
  const _hardBanSet = new Set([
    "HIGH_POS_P1_BAN", "P3_OVERHEAT_LIGHTS_BAN", "HEAVY_TRAP_DEMOTE",
    "LIMIT_UP_SEALED", "RED_OPEN_ABANDON", "RED_OPEN_JUMP_BAN",
    "VOL_BREAK_VWAP_LOCK", "CLOCK_LOCKED"
  ]);
  const _uvGear = (!rul.isHolding && typeof evalUnifiedBuyVerdictV51 === "function") ? evalUnifiedBuyVerdictV51(c) : null;
  const _gearIronOrBan = Boolean(!rul.isHolding && _uvGear && (_uvGear.verdictTone === "ban" || (_uvGear.chip && (_uvGear.chip.dBreakIsIron || _uvGear.chip.falseStop))));
  if (bEl) {
    if (_gearIronOrBan) {
      V49.lastGearPrices.buy = 0;
      const _banWhy = (_uvGear.failReasons && _uvGear.failReasons.length)
        ? _uvGear.failReasons.slice(0, 2).map(x => x.label).join(" + ")
        : ((_uvGear.chip && _uvGear.chip.dBreakIsIron) ? `头顶套牢铁板(需${_uvGear.chip.dBreak.toFixed(1)}天换手)` : "命中风控排雷");
      bEl.innerHTML = `<span>⛔ 当前命中禁买排雷（${esc(_banWhy)}），已屏蔽买入挂单，请管住手！</span>`;
      bEl.style.color = "#fca5a5";
    } else if (!rul.isHolding && od && od.codeTag === "LOCKED_T0_TOMORROW") {
      V49.lastGearPrices.buy = Number(rul.anchorPx || 0);
      bEl.innerHTML = `<span>🔒 今日禁买！明早 09:25 核验买带（${esc(rul.anchorSub || "--")}）后再挂限价单（点复制参考买价 ${rul.anchorPx > 0 ? rul.anchorPx.toFixed(2) : "--"}）</span>`;
      bEl.style.color = "#93c5fd";
    } else if (!rul.isHolding && od && _hardBanSet.has(od.codeTag)) {
      V49.lastGearPrices.buy = 0;
      bEl.innerHTML = `<span>🚫 当前不符合买点（禁止挂买单）· ${esc(od.shortBadge)}</span>`;
      bEl.style.color = "#fca5a5";
    } else if (!rul.isHolding && od && od.codeTag === "P1_STRONG_HIGH_OPEN_WAIT" && od.confirmPx > 0) {
      V49.lastGearPrices.buy = Number(od.confirmPx);
      bEl.innerHTML = `<span>⚡ 勿挂普通限价单！设条件单触及确认价 <b>${od.confirmPx.toFixed(2)}</b>(+1.5%)且未破0%时，委托卖一/二(滑≤0.3%)</span>`;
      bEl.style.color = "#fde68a";
    } else if (!rul.isHolding && od && (od.codeTag === "WAIT_DIP" || od.codeTag === "DEEP_BREAK_WAIT")) {
      const prePx = Number(rul.anchorPx || buyAdv.queuePx || 0);
      V49.lastGearPrices.buy = prePx;
      bEl.innerHTML = `<span>⏳ 暂未进带 · 可按 ${esc(rul.anchorSub || "--")} 预挂带内限价单 <b>${prePx > 0 ? prePx.toFixed(2) : "--"}</b>（现买一 ${buyAdv.queuePx > 0 ? buyAdv.queuePx.toFixed(2) : "--"}）</span>`;
      bEl.style.color = "#fcd34d";
    } else {
      const qStr = buyAdv.queuePx > 0 ? `买一排队 ${buyAdv.queuePx.toFixed(2)}(零滑)` : "买一 --";
      const fStr = buyAdv.fastPx > 0 ? `卖一/二极速扫货 ${buyAdv.fastPx.toFixed(2)}(挂${buyAdv.ask12Vol}手·滑≤0.3%)` : "卖一/二 --";
      const warnHtml = buyAdv.antiMisWarn ? `<br/><span style="color:#fbbf24;font-weight:800;">${esc(buyAdv.antiMisMsg)}</span>` : "";
      bEl.innerHTML = `<span>🟢${esc(qStr)} ｜ ${esc(fStr)}</span>${warnHtml}`;
      bEl.style.color = "";
    }
  }
  if (sEl) {
    const nStr = sellAdv.normPx > 0 ? `买一止盈 ${sellAdv.normPx.toFixed(2)}` : "买一 --";
    const fStr = sellAdv.fastPx > 0 ? `买二/三防核秒出 ${sellAdv.fastPx.toFixed(2)}(买1~3厚${sellAdv.bid123Vol}手)` : "买二/三 --";
    sEl.textContent = `🔴${nStr} ｜ ${fStr}`;
  }
}

/* ==================== V49.6 实战功能大打包核心引擎（昨日回顾 / 备选转强 / 7x24电报排雷 / 五档防误成交 / 6年S-A猎手+龙虎榜） ==================== */
const V496_STOCK_HARD_NEG_RE = /立案|调查|退市|风险警示|\*ST|财务造假|实控人被留置|清仓减持|大额减持|业绩暴雷|巨亏|预亏|涉嫌违法违规|被证监会|停产|违约/;
const V496_IND_HARD_NEG_RE = /集采大幅降价|出口管制|加征关税|全面整顿|监管叫停|限产停工|反倾销裁定|行业严监管|暂停审批/;
const V496_POS_CATALYST_RE = /业绩预增|净利润同比增长|大额回购|回购股份|增持计划|中标|重大合同|政策利好|产品涨价|提价|获批上市|订单饱满|景气度回升|扭亏为盈/;

function isLwStandbyPoolRowV497(code, row) {
  const c = normalizeCode6(code);
  if (isHoldingActiveV500(c)) return false;
  if (row && detectThreeLineKeyV49(row)) return false;
  if (row && ((row.sys1_card && row.sys1_card.status === "LW_STANDBY") || row.standby_kind === "LW_STANDBY")) return true;
  const pl = (STATE && Array.isArray(STATE.standby_pool_all)) ? STATE.standby_pool_all : [];
  return pl.some(x => normalizeCode6(x && x.code) === c && x.kind === "LW_STANDBY");
}

function isPreLaunchWatchOnlyV497(code, row) {
  const c = normalizeCode6(code);
  if (isLwStandbyPoolRowV497(c, row)) return false;
  if (row && (row.pre_launch_watch && row.pre_launch_watch.eligible)) return true;
  const pl = (STATE && Array.isArray(STATE.pre_launch_pool)) ? STATE.pre_launch_pool : ((STATE && Array.isArray(STATE.standby_pool_all)) ? STATE.standby_pool_all.filter(x => x && x.kind !== "LW_STANDBY") : []);
  return pl.some(x => normalizeCode6(x && x.code) === c);
}

function isStandbyOrPreLaunchRowV496(code, row) {
  return isLwStandbyPoolRowV497(code, row) || isPreLaunchWatchOnlyV497(code, row);
}

function getStandbyInfoV496(code) {
  const c = normalizeCode6(code);
  const row = findRowByCodeV49(c);
  const isLw = isLwStandbyPoolRowV497(c, row);
  const isPre = isPreLaunchWatchOnlyV497(c, row);
  if (!isLw && !isPre) return null;
  const pl = (STATE && Array.isArray(STATE.standby_pool_all)) ? STATE.standby_pool_all : ((STATE && Array.isArray(STATE.pre_launch_pool)) ? STATE.pre_launch_pool : []);
  const hit = pl.find(x => normalizeCode6(x && x.code) === c);
  const summary = (hit && hit.summary_cn) || (row && row.standby_summary_cn) || (row && row.pre_launch_watch && row.pre_launch_watch.summary_cn) || "";
  const kind = isLw ? "LW_STANDBY" : "PRE_LAUNCH";
  const qt = V49.liveQt[c] || {};
  // 仅 LW_STANDBY 形态达标资金备选允许点亮「🔥备选转强点火」，严禁对 pre_launch_pool 点火
  const ignited = Boolean(isLw && qt.price > 0 && qt.vwap > 0 && qt.price >= qt.vwap * 1.001 && Number(qt.calDarkWan || 0) > 0 && Number(qt.outerRatio || 50) >= 52.0);
  if (ignited && !V49.standbyIgnitedSet.has(c)) {
    V49.standbyIgnitedSet.add(c);
    pushAlertStreamItemV49({
      code: c, name: (qt.name || (row && row.name) || c), level: "buy",
      tag: "🔥资金备选转强点火", msg: `放量站稳均价线+四源暗盘翻红(+${Math.round(qt.calDarkWan)}万) · ${summary.slice(0, 22)}`, canAddPool: true
    });
    if (typeof renderAlertRiskCabinV49 === "function") renderAlertRiskCabinV49();
  }
  return { kind, summary, ignited, isPreOnly: isPre };
}

function getNewsAndLhbBadgesV496(code) {
  const c = normalizeCode6(code);
  const row = findRowByCodeV49(c) || {};
  const risk = V49.liveNewsRiskMap[c] || row.news_risk || null;
  const cat = V49.liveNewsCatMap[c] || row.news_catalyst || null;
  const lhb = row.lhb_mine || (STATE && STATE.lhb_mines_map && STATE.lhb_mines_map[c]) || null;
  return { risk, cat, lhb };
}

function buildV496CardExtraStripHtml(code, suppressAlphaHype = false) {
  const c = normalizeCode6(code);
  const tags = [];
  const { risk, cat, lhb } = getNewsAndLhbBadgesV496(c);
  if (risk && risk.hit) tags.push(`<span class="sc2-tag wrap-tag" style="background:rgba(239,68,68,.22);color:#fca5a5;border:1px solid rgba(239,68,68,.45);" title="${esc(risk.title || "")}">${esc(risk.badge || "🚨新闻利空")}</span>`);
  if (lhb && lhb.hit) tags.push(`<span class="sc2-tag wrap-tag" style="background:rgba(245,158,11,.20);color:#fcd34d;border:1px solid rgba(245,158,11,.45);">${esc(lhb.badge || "⚠️龙虎榜净卖排雷")}</span>`);
  if (cat && cat.hit) tags.push(`<span class="sc2-tag wrap-tag" style="background:rgba(234,179,8,.18);color:#fde047;border:1px solid rgba(234,179,8,.42);" title="${esc(cat.title || "")}">${esc(cat.badge || "🔥利好催化")}</span>`);

  // 拆池显示：正式三线与6年猎手不再混显预启动旧标；仅纯粹资金备选/预热标显示
  const rowC = findRowByCodeV49(c);
  const hRecC = V49.hunterArchive && V49.hunterArchive[c];
  const isFormalPick = Boolean((rowC && detectThreeLineKeyV49(rowC)) || hRecC);
  const sb = isFormalPick ? null : getStandbyInfoV496(c);
  if (sb && (V49.subCond === "LW_STANDBY_ONLY" || V49.subCond === "PRE_LAUNCH_ONLY" || V49.subCond === "PRE_LAUNCH_STANDBY" || sb.ignited || sb.isPreOnly)) {
    if (sb.isPreOnly) {
      tags.push(`<span class="sc2-tag wrap-tag" style="background:rgba(239,68,68,.24);color:#fca5a5;border:1px solid rgba(239,68,68,.55);font-weight:800;">🔴纯预热观察(不主攻)</span>`);
    } else if (sb.ignited) {
      tags.push(`<span class="sc2-tag wrap-tag" style="background:rgba(16,185,129,.22);color:#6ee7b7;border:1px solid rgba(16,185,129,.5);">🔥资金备选转强点火</span>`);
    }
    if (sb.summary) {
      tags.push(`<span class="sc2-tag wrap-tag" style="background:rgba(59,130,246,.15);color:#93c5fd;">🔭${esc(sb.summary.slice(0, 32))}</span>`);
    }
  }
  // 独立猎手卡片直接展示推荐退出尺（FAST_T1 / SW2 / SW3）
  if (hRecC && hRecC.primaryKey && HUNTER_6Y_BENCHMARKS_SSOT[hRecC.primaryKey] && HUNTER_6Y_BENCHMARKS_SSOT[hRecC.primaryKey].exitShort) {
    const hb = HUNTER_6Y_BENCHMARKS_SSOT[hRecC.primaryKey];
    tags.push(`<span class="sc2-tag wrap-tag" style="background:rgba(245,158,11,.18);color:#fde047;border:1px solid rgba(245,158,11,.42);" title="${esc(hb.exitCn || "")}">📏退出尺:${esc(hb.exitShort)}</span>`);
  }

  // 昨日回顾专属指标：昨选来源 / 昨基准价 / 今09:25开盘% / 现价涨跌% / 是否入带
  if (V49.masterPool === "YEST_3LINE" || V49.masterPool === "YEST_HUNTER" || V49.masterPool === "YEST_ALL") {
    const y3 = (V49.yesterday3LineSnap || []).find(x => normalizeCode6(x && x.code) === c);
    const yh = (V49.yesterdayHunterArchive || {})[c];
    const row = findRowByCodeV49(c) || {};
    const qt = V49.liveQt[c] || {};
    const srcParts = [];
    if (y3) srcParts.push(`三线:${y3.source_cn || "3线"}`);
    if (yh) srcParts.push(`猎手:${(HUNTER_6Y_BENCHMARKS_SSOT[yh.primaryKey] && HUNTER_6Y_BENCHMARKS_SSOT[yh.primaryKey].shortCn) || yh.primaryKey || "猎手"}`);
    const refPx = Number((y3 && y3.ref_price) || (yh && yh.patterns && yh.patterns[yh.primaryKey] && yh.patterns[yh.primaryKey].hitPx) || row.prev_close || qt.prevClose || 0);
    const prevC = Number(qt.prevClose || row.prev_close || refPx || 0);
    const opPct = (prevC > 0 && qt.open > 0) ? ((qt.open - prevC) / prevC * 100) : (row.day_open_pct != null ? Number(row.day_open_pct) : null);
    const od = (typeof getOpenDecisionBreakdown === "function") ? getOpenDecisionBreakdown(c, row, qt) : null;
    const bandSt = od ? (od.allowTodayBuy ? "✅已入带" : (opPct != null && opPct > 0.5 ? "🚫高开弃" : "⚪观察")) : "⚪复盘";
    tags.push(`<span class="sc2-tag" style="background:rgba(168,85,247,.16);color:#d8b4fe;">📅${esc(srcParts.join("+") || "昨选")} · 昨基${refPx > 0 ? refPx.toFixed(2) : "--"} · 开${opPct != null ? (opPct >= 0 ? "+" : "") + opPct.toFixed(1) + "%" : "--"} · ${bandSt}</span>`);
  }

  // V51.4 可点击买点加分标签 + 10大红牌风险标签（点击直达评价说明书）
  const ev514 = (typeof getStockEvalTagsV514 === "function") ? getStockEvalTagsV514(c, rowC, V49.liveQt && V49.liveQt[c]) : null;
  if (ev514) {
    const dict = window.TAG_EXPLAIN_DICT_V514 || {};
    if (!suppressAlphaHype) {
      (ev514.alphaTags || []).forEach((ak) => {
        if (ak === "ABOVE_CHAMP" || ak === "ABOVE_ALLROUND" || ak === "UNDER_CHAMP" || ak === "UNDER_RUNNER") return;
        const m = dict[ak];
        if (!m) return;
        tags.push(`<span class="sc2-tag wrap-tag" onclick="event.stopPropagation();openTagExplainModalV514('${ak}','${c}')" style="cursor:pointer;background:rgba(34,197,94,.16);color:#86efac;border:1px solid rgba(34,197,94,.42);" title="点击查看6年实证说明">${esc(m.label)} ⓘ</span>`);
      });
    }
    (ev514.riskTags || []).slice(0, 4).forEach((rk) => {
      const m = dict[rk];
      if (!m) return;
      const isHard = (rk === "CASHOUT" || rk === "TRAP" || rk === "FROG" || rk === "FLAT_DEADZONE");
      const bg = isHard ? "rgba(239,68,68,.22);color:#fca5a5;border:1px solid rgba(239,68,68,.55)" : "rgba(249,115,22,.20);color:#fdba74;border:1px solid rgba(249,115,22,.48)";
      tags.push(`<span class="sc2-tag wrap-tag" onclick="event.stopPropagation();openTagExplainModalV514('${rk}','${c}')" style="cursor:pointer;background:${bg};font-weight:700;" title="点击查看风险预警说明">${esc(m.label)} ⓘ</span>`);
    });
  }

  return tags.length ? `<div class="sc2-r2" style="margin-top:3px;flex-wrap:wrap;gap:3px;justify-content:center;">${tags.join("")}</div>` : "";
}

/* ==================== V51.4 全能评价词典 + 标签点击联动说明 + 过期票自动清屏 ==================== */
window.TAG_EXPLAIN_DICT_V514 = {
  D_BREAK_IRON: {
    label: "🔴头顶套牢铁板(极难涨)", short: "头顶铁板", kind: "risk",
    oneLine: "头顶0~10%套牢盘太厚且近5天换手太低，按目前成交速度需要超过1.8天换手才能啃穿，一拉就容易被解套盘砸下来",
    stats: "系统全轨硬拦截：自动沉底进排雷区、禁发👑皇冠、同步屏蔽顶部买入挂单建议。",
    action: "头顶套牢未消化前坚决管住手不买，等放量突破第一道压力墙且换手放大后再看。"
  },
  SUP_A_LOCK: {
    label: "🛡️主力底仓托底", short: "底仓托底", kind: "alpha",
    oneLine: "脚下-8%~0%区域有扎实底仓垫着，且低位主力筹码峰近5天留存率≥70%（说明主力锁仓没跑）",
    stats: "同梯队优先置顶并加分；如果同时上方好拉，归入最舒服的「Ⅰ黄金主升(好拉有垫)」格局。",
    action: "回踩脚下支撑地板缩量企稳时胜率更高；如果持仓期间5天留存掉到55%以下，要警惕主力派发。"
  },
  B1_STOP_FEET: {
    label: "🦶放量收脚有人抄底", short: "放量抄底", kind: "alpha",
    oneLine: "下跌时放出1.2倍以上成交量并拉出长下影线或收在均价线上方，说明真有大资金在低位接盘",
    stats: "水下低吸体系必备保命条件：浅水低开金矿与水下暗吸必须同时满足才放行。",
    action: "有真实承接托底，大幅降低水下抄底接飞刀的风险。"
  },
  FALSE_STOP_TRAP: {
    label: "🔴放量假止跌(没人真接)", short: "放量假止跌", kind: "risk",
    oneLine: "虽然放了1.5倍以上大成交量，但收盘压在当天最低点附近且在均价线下方，说明是放量砸盘出货而非真止跌",
    stats: "直接判定下方无承接，触发排雷扣分并屏蔽买入挂单。",
    action: "坚决不抄底，防止次日继续低开杀跌。"
  },
  ABOVE_CHAMP: {
    label: "🔥水上冠军", short: "水上冠军", kind: "alpha",
    oneLine: "量多头 + KDJ买入 + CCI买入，配次日09:25高开 +1.5%~+5.5%",
    stats: "6年199万笔全谱系实测：熊市IS 41.3%/PF 1.15 ｜ 近3年OOS 338笔 胜率67.2%/PF 3.24/均盈+3.72%（涨停率17.8%） ｜ 近3月Q4 94笔 胜率84.0%/均盈+5.05%。",
    action: "必须等次日 09:25 集合竞价开在 +1.5%~+5.5% 且无卖一二巨墙再买；推荐 +10% 搏板卖法（ATR自适应止损-5%~-8.5%，尾盘破ATR收砍，涨停顺延）。"
  },
  ABOVE_ALLROUND: {
    label: "🔥水上全能", short: "水上全能", kind: "alpha",
    oneLine: "量多头 + 前日收阳≥3% + KDJ买入，配次日09:25高开 +1.5%~+5.5%",
    stats: "近3年OOS 607笔：SW3卖半胜率70.7%/PF 2.35/均盈+2.13%（Q4 81.6%/+3.35%）；T+1快刀胜率61.4%/PF 2.08/+1.60%，全卖法通吃最稳健。",
    action: "次日 09:25 开在 +1.5%~+5.5% 限价买；按 V55.6 纪律执行（+4.0%卖半抬+0.3%保本、余半留半不封顶回撤4.5%移动止盈、ATR止损）。"
  },
  UNDER_CHAMP: {
    label: "🌊水下冠军/稳健", short: "水下冠军", kind: "alpha",
    oneLine: "SAR买入(当日) + BIAS买入(3D)，配次日09:25深水低开 -7.0%~-3.0%",
    stats: "近3年OOS 836笔：搏+10% 胜率54.4%/PF 1.69/+1.71%（Q4 75.9%/+3.92%）；SW3卖半胜率59.7%/PF 1.44/+0.88%（Q4 72.7%/+2.27%）。",
    action: "严禁平开买！必须等次日 09:25 深水低开 -7.0%~-3.0% 错杀时低吸，配五档委比不压巨墙。"
  },
  UNDER_RUNNER: {
    label: "🌊水下亚军", short: "水下亚军", kind: "alpha",
    oneLine: "BIAS买入(3D) + MACD买入(当日)，配次日09:25深水低开 -7.0%~-3.0%",
    stats: "近3年OOS 526笔：+10% 胜率53.0%/PF 1.67/均盈+1.80%；近3月Q4 184笔 胜率71.2%/均盈+3.41%。",
    action: "次日 09:25 深水低开 -7.0%~-3.0% 承接吸筹，推荐 +10% 搏反包弹性。"
  },
  BURST: {
    label: "💥双击起爆", short: "双击起爆", kind: "alpha",
    oneLine: "低位g60≤20% + BIAS买入 + 量多头，影子288组实盘模拟冠军主仓",
    stats: "影子实盘模拟唯一保留主仓，全段净值领跑，与主战三线共振时确定性进一步放大。",
    action: "次日 09:25 开在 [-0.5%, +5.0%] 观察承接，严格执行 ATR自适应止损(-5%~-8.5%) 与避雷红牌即刻离场。"
  },
  SAR_BUY: {
    label: "🟢SAR水下神针", short: "SAR水下神针", kind: "alpha",
    oneLine: "47项影子指标中唯一拿到「高确定性加分」的水下单因子",
    stats: "水下OOS 17,575笔实测：单因子即把胜率拉高 +4.7%、均盈拉高 +0.43%，熊牛与Q4三段全正。",
    action: "若该票次日深水低开，SAR翻多是极强企稳信号；叠加 BIAS买入(3D) 即升级为水下冠军。"
  },
  BIAS_3D: {
    label: "🟢BIAS超跌底座", short: "BIAS超跌底座", kind: "alpha",
    oneLine: "近3日触发乖离超跌买点，水下全部冠军/亚军组合的底层底座",
    stats: "水下OOS 96,152笔胜率稳定提升 +2.9%，Q4 胜率 +2.9%，低吸安全垫充足。",
    action: "适合配合 SAR买入 或 MACD买入 在次日深水错杀带低吸。"
  },
  LOW_EPS: {
    label: "🟢低阻力轻装", short: "低阻力", kind: "alpha",
    oneLine: "上方套牢筹码阻力 ε≤1.0，抛压极轻、拉升顺畅",
    stats: "水下OOS 94,925笔胜率提升 +4.3%，近3月Q4 胜率大幅提升 +6.3%。",
    action: "筹码结构干净，竞价进带后拉升阻力小，优先于高阻力标的。"
  },
  RESONANCE: {
    label: "🤝三线×影子共振", short: "三线影子共振", kind: "alpha",
    oneLine: "同时命中主战V51.2三线选股 + 影子盈利核心信号（双核/双击/SAR）",
    stats: "主战基本面/结构与影子量价多因子双重验证，大幅降低假突破概率。",
    action: "最高优先级重点盯盘，次日 09:25 只要开盘进带且五档扎实，优先分配3仓席位。"
  },
  CASHOUT: {
    label: "🔴高位兑现", short: "高位兑现", kind: "risk",
    oneLine: "20日大涨≥20% + 高换手≥2x + MACD/KDJ/RSI卖灯，主力派发第一杀手",
    stats: "水下OOS 8,146笔胜率暴跌 -6.0%、均盈暴跌 -1.50%；5日下跌概率高达 67.9%。",
    action: "一票红牌禁买！未买绝不抄底接飞刀；若已持仓触发，优先逢高兑现防大幅回撤。"
  },
  TRAP: {
    label: "🔴诱多陷阱", short: "诱多陷阱", kind: "risk",
    oneLine: "大涨/涨停叠加高阻力ε≥1.5且承接虚弱，水上下通杀的核按钮雷区",
    stats: "水下均盈暴跌 -0.94%，水上均盈暴跌 -0.55%；5日下跌概率高达 70.6%。",
    action: "绝对禁买红牌！无论次日高开还是低开都严禁接盘，持仓触发即刻拉响逃命警报。"
  },
  FROG: {
    label: "🔴温水煮蛙", short: "温水煮蛙", kind: "risk",
    oneLine: "横盘资金净流出(Ep3<0) + 量空头/多卖灯 + 跌破MA5，持续阴跌耗资金",
    stats: "水下OOS 21,822笔胜率 -2.6%、均盈 -0.15%，IS/OOS/Q4全周期拖后腿。",
    action: "坚决回避不买，别把宝贵的3仓席位耗在阴跌无主力的票上。"
  },
  EXPMA_UNDER_TRAP: {
    label: "🟠EXPMA水下假买", short: "EXPMA水下假买", kind: "risk",
    oneLine: "最坑人的“反直觉假买点”：水上弹性+1.25%，但在水下反而是大坑",
    stats: "水下OOS 5,881笔胜率反跌 -2.3%、均盈 -0.42%，Q4 胜率 -2.1%。",
    action: "若该票次日低开在水下，严禁看 EXPMA 金叉去抄底；仅在水上强势带才可参考。"
  },
  BOLL_ABOVE_TRAP: {
    label: "🟠BOLL水上假买", short: "BOLL水上假买", kind: "risk",
    oneLine: "布林下轨买点只偏水下反抽，次日高开水上反而极易冲高回落",
    stats: "水上高开带均盈拖累 -0.42%，近3月Q4水下也掉胜率 -6.0%。",
    action: "水上高开时自动降级，不作为高开接力依据。"
  },
  RSI_SELL_3D: {
    label: "🟠RSI卖点预警", short: "RSI卖点", kind: "risk",
    oneLine: "近3日触发RSI超买回落卖灯，水下低吸承接力显著变差",
    stats: "水下OOS 47,126笔均盈拖累 -0.35%，近3月Q4胜率暴跌 -4.5%。",
    action: "水下低开时一票过滤禁买，防止二次补跌。"
  },
  KDJ_SELL_3D: {
    label: "🟠KDJ卖点预警", short: "KDJ卖点", kind: "risk",
    oneLine: "近3日触发KDJ高位死叉卖灯，水上高开极易兑现砸盘",
    stats: "水上高开带均盈暴跌 -0.41%，Q4 胜率 -2.9%。",
    action: "水上高开严禁追高接力，宁可错过不做接盘侠。"
  },
  CCI_SELL_3D: {
    label: "🟠CCI卖点预警", short: "CCI卖点", kind: "risk",
    oneLine: "近3日触发CCI高位下穿+100卖灯，动量衰减预警",
    stats: "水上高开带均盈拖累 -0.36%，Q4 胜率 -2.8%。",
    action: "水上高开自动过滤，等待筹码充分换手后再看。"
  },
  HIGH_G60: {
    label: "🟠高位g60>40%", short: "60日高位", kind: "risk",
    oneLine: "60日累计涨幅已超40%，获利盘丰厚，水上接力盈亏比大幅恶化",
    stats: "水上高开带均盈暴跌 -0.63%，熊市与震荡市回撤极大。",
    action: "严控追高！除非极强主线龙头且轻仓快进快出，否则一律降级观望。"
  },
  HIGH_EPS: {
    label: "🟠高阻力压盘", short: "高阻力", kind: "risk",
    oneLine: "上方套牢盘阻力 ε≥1.5，拉升易遇解套盘砸盘",
    stats: "水下OOS 161,980笔胜率 -2.4%（Q4 -4.4%），水上均盈同步拖累 -0.13%。",
    action: "盘中冲高遇阻极易回落，不追高、优先换低阻力标的。"
  },
  FLAT_DEADZONE: {
    label: "⛔平开死区", short: "平开死区", kind: "risk",
    oneLine: "09:25 开盘落在 [-1%, +1%) 死水区，既无主力抢筹也无错杀弹性",
    stats: "6年全谱系实测：平开带裸扫胜率仅 35%~38%，IS/OOS/Q4全周期全卖法皆负（均亏 -0.5%~-1.4%）。",
    action: "直接放弃不买！宁可空仓管住手，也不碰平开死水票。"
  },
  TAIL_TRAP: {
    label: "⚠️尾盘抢筹预警", short: "尾盘抢筹", kind: "risk",
    oneLine: "14:45 尾盘盲目抢先手近期被量化次日早盘收割",
    stats: "第6轮189.5万笔实测：29组历史双正尾盘组合在近3月Q4 0组盈利（胜率跌至10%~28%，均亏-2.5%~-5.4%）。",
    action: "耐心多忍一晚，等次日 09:25 集合竞价确认进带再买（Q4胜率 71%~84%）。"
  }
};

function calcDarkAlphaScoreV518(code, row, qt, di, px, vwap, chg, hsl, ov05, distRes, g60, selfScore) {
  const clamp = (x, lo, hi) => Math.max(lo, Math.min(hi, x));
  const fMv = Math.max(0, Number(di && di.mv_absorb_pct != null ? di.mv_absorb_pct : 0));
  const fAmt = Math.max(0, Number(di && di.inflow_ratio_pct != null ? di.inflow_ratio_pct : 0));
  // 1) 规模不变资金吸筹真实度 (30分)：指数饱和 1 - exp(-x/τ)，大小盘对称且反映边际递减
  const sFlowMv = 18.0 * (1.0 - Math.exp(-fMv / 0.30));
  const sFlowAmt = 12.0 * (1.0 - Math.exp(-fAmt / 12.0));
  const sFlow = sFlowMv + sFlowAmt;
  // 实时明盘反水连续罚分（防止静态明暗双正但盘中已翻绿出货；修复真源字段 qt.mingWan / qt.mainNetWan）
  const liveMingRaw = (qt && qt.mingWan != null) ? qt.mingWan : ((qt && qt.mainNetWan != null) ? qt.mainNetWan : (di && di.ming_wan != null ? di.ming_wan : 0));
  const liveMing = Number(liveMingRaw || 0);
  const pMing = liveMing < 0 ? Math.min(10.0, 4.0 + Math.abs(liveMing) / 500.0) : 0.0;
  // 2) 筹码阻力与盈亏比 (25分)
  const sChipOv = 10.0 * clamp((35.0 - Number(ov05 || 20)) / 25.0, 0, 1);
  const sChipHead = 10.0 * clamp(Number(distRes || 0) / 5.0, 0, 1);
  const sChipPos = 5.0 * clamp((35.0 - Number(g60 || 20)) / 30.0, 0, 1);
  const sChip = sChipOv + sChipHead + sChipPos;
  // 3) 基础安全与统一评价底座 (20分)
  const safeBase = Number(di && di.safety_score != null ? di.safety_score : 75);
  const sSafe = 10.0 * clamp((safeBase - 50.0) / 50.0, 0, 1) + 10.0 * clamp((Number(selfScore || 50) - 20.0) / 70.0, 0, 1);
  // 4) 分时承接与换手效率 (10分)：VWAP承接 + [2.0%, 6.5%]黄金换手平台
  let sVwap = 2.5;
  if (px > 0 && vwap > 0) {
    const r = px / vwap;
    sVwap = r >= 0.998 ? 5.0 : (r <= 0.985 ? 0.0 : 5.0 * ((r - 0.985) / 0.013));
  }
  const h = Number(hsl || 0);
  let sHsl = 2.5;
  if (h > 0 && h < 2.0) sHsl = 5.0 * (h / 2.0);
  else if (h >= 2.0 && h <= 6.5) sHsl = 5.0;
  else if (h > 6.5) sHsl = 5.0 * Math.max(0, 1.0 - (h - 6.5) / 5.5);
  const sMicro = sVwap + sHsl;
  // 5) 6年样本外实证因子净效用 (基线10分，上限15分，预警按真实OOS delta重扣)
  let evDelta = 0;
  let riskCnt = 0;
  try {
    const ev = (typeof getStockEvalTagsV514 === "function") ? getStockEvalTagsV514(code, row, qt) : null;
    if (ev) {
      evDelta = Number(ev.delta || 0);
      riskCnt = Array.isArray(ev.riskTags) ? ev.riskTags.length : 0;
    }
  } catch (e) {}
  const sFac = clamp(10.0 + evDelta * 0.9, -22.0, 15.0);
  // 6) 深水急跌飞刀惩罚 (chg < -5%)
  const cPct = Number(chg || 0);
  const pDrop = cPct < -5.0 ? Math.min(10.0, 4.0 + Math.abs(cPct + 5.0) * 1.5) : 0.0;
  const _ucDa = (typeof getUnifiedChipAndResV51 === "function") ? getUnifiedChipAndResV51(code) : null;
  const _v526Bonus = _ucDa ? ((_ucDa.qTag === "Q1" ? 5.0 : 0.0) + (_ucDa.supA ? 3.0 : 0.0) + (_ucDa.b1Stop ? 3.0 : 0.0)) : 0.0;
  const _v526Pen = _ucDa ? ((_ucDa.dBreakIsIron ? 18.0 : 0.0) + (_ucDa.falseStop ? 15.0 : 0.0)) : 0.0;
  const pen = pMing + pDrop + _v526Pen;
  const total = Math.round(clamp(sFlow + sChip + sSafe + sMicro + sFac + _v526Bonus - pen, 0, 99.9) * 10) / 10;
  return {
    total,
    sFlow: Math.round(sFlow * 10) / 10,
    sChip: Math.round(sChip * 10) / 10,
    sSafe: Math.round(sSafe * 10) / 10,
    sMicro: Math.round(sMicro * 10) / 10,
    sFac: Math.round(sFac * 10) / 10,
    pen: Math.round(pen * 10) / 10,
    liveMingNeg: liveMing < 0,
    riskCnt
  };
}

/* ==================== V51.11 水下暗吸严苛提纯门禁 + 次日09:25/10:30观察统计池 ==================== */
const KEY_DARK_OBS_LEDGER_V5111 = "DWL_V5111_DARK_OBS_LEDGER";

function isDarkInflowQualifiedStrictV5111(code) {
  try {
    const c = normalizeCode6(code);
    const di = (V49.darkInflowMap && V49.darkInflowMap[c]) || null;
    if (!di) return { ok: false, reason: "不在暗吸池" };
    const row = findRowByCodeV49(c) || {};
    const qt = (V49.liveQt && V49.liveQt[c]) || {};
    const px = Number(qt.price || di.price || row.price || 0) || 0;
    const vwap = Number(qt.vwap || row.live_vwap || px) || px;
    const chg = Number(qt.chg != null ? qt.chg : (di.pct != null ? di.pct : 0)) || 0;
    const hsl = Number(qt.hsl != null ? qt.hsl : (di.hsl != null ? di.hsl : 0)) || 0;
    const _uc = (typeof getUnifiedChipAndResV51 === "function") ? getUnifiedChipAndResV51(c) : { ov05: 20, distResPct: 3.8, g60: Number(di.gain60 || 0) || 0 };
    const _sc = (typeof computeUnifiedScore100 === "function") ? computeUnifiedScore100(c) : { score: 60 };
    const da = calcDarkAlphaScoreV518(c, row, qt, di, px, vwap, chg, hsl, _uc.ov05, _uc.distResPct, _uc.g60 || di.gain60 || 0, _sc.score);

    // 1) 零红/橙卖点预警与高压压盘标签（温水煮蛙 / KDJ卖点 / CCI卖点 / 高阻力压盘 / 诱多 / 兑现等全踢）
    const ev = (typeof getStockEvalTagsV514 === "function") ? getStockEvalTagsV514(c, row, qt) : null;
    if (ev && Array.isArray(ev.riskTags) && ev.riskTags.length > 0) {
      return { ok: false, reason: `存在风险预警(${ev.riskTags.length}项)`, da };
    }
    // 1b) V52.6 水下暗吸硬闸：禁贴身铁板(Db>1.8) + 禁放量假止跌 + 需放量收脚止跌 B1
    if (_uc && _uc.dBreakIsIron) {
      return { ok: false, reason: `🔴贴身铁板(Db=${Number(_uc.dBreak || 0).toFixed(2)}>1.8)`, da };
    }
    if (_uc && _uc.falseStop) {
      return { ok: false, reason: "🔴放量假止跌排雷", da };
    }
    if (di && di.b1_stop === false) {
      return { ok: false, reason: "未触发B1放量收脚止跌", da };
    }
    // 2) 零新闻黑天鹅 / 零龙虎榜净卖雷
    if (typeof getNewsAndLhbBadgesV496 === "function") {
      const nl = getNewsAndLhbBadgesV496(c);
      if ((nl && nl.risk && nl.risk.hit) || (nl && nl.lhb && nl.lhb.hit)) {
        return { ok: false, reason: "命中新闻/龙虎榜排雷", da };
      }
    }
    // 3) 统一总裁判官不得为禁止买，且不得处于破均线观望状态
    if (typeof evalUnifiedBuyVerdictV51 === "function") {
      const uv = evalUnifiedBuyVerdictV51(c);
      if (uv && uv.verdictTone === "ban") {
        return { ok: false, reason: "命中禁买硬雷", da };
      }
      if (uv && (uv.qualTier === 0 || String(uv.verdictBadge || "").includes("破均线"))) {
        return { ok: false, reason: "分时破均线走弱", da };
      }
    }
    // 4) 四源真资金硬门禁（按 tier_key 分治：A类 UNDERWATER 要求 -7~-3% 且明暗双正；B类 FLAT_RED 放行 +2~+5% 且明盘<=0、暗盘>0）
    const _liveMingV5117 = Number(qt.mingWan != null ? qt.mingWan : (qt.mainNetWan != null ? qt.mainNetWan : (di.ming_wan || 0))) || 0;
    const _liveDarkV5117 = Number(qt.calDarkWan != null ? qt.calDarkWan : (di.an_wan || 0)) || 0;
    const _liveOuterV5117 = Number(qt.outerRatio != null ? qt.outerRatio : (di.outer_ratio != null ? di.outer_ratio : 50)) || 0;
    const _isFlatRedB = String(di.tier_key || "").toUpperCase() === "FLAT_RED";
    if (_liveDarkV5117 <= 0) return { ok: false, reason: `四源校准暗盘为负(${Math.round(_liveDarkV5117)}万)`, da };
    if (_isFlatRedB) {
      if (_liveMingV5117 > 0) return { ok: false, reason: "B类明洗暗吸需明盘<=0", da };
    } else {
      if (da.liveMingNeg || _liveMingV5117 <= 0) return { ok: false, reason: "A类深水明暗双正：实时明盘已翻绿反水", da };
      if (_liveOuterV5117 < 48.0) return { ok: false, reason: `外盘主动买偏弱(${_liveOuterV5117.toFixed(0)}%)`, da };
    }
    // 5) 形态与压力位门禁：套牢盘≤25% + 距首压≥1.5% + A/B类各自涨幅带
    const _ov05Num = Number(_uc.ov05) || 0;
    const _distResNum = Number(_uc.distResPct) || 0;
    if (_ov05Num > 25.0 && _ov05Num < 99) return { ok: false, reason: `套牢盘偏重(${_ov05Num}%)`, da };
    if (_distResNum > 0 && _distResNum < 1.5) return { ok: false, reason: `距首压空间过窄(+${_distResNum.toFixed(1)}%)`, da };
    if (_isFlatRedB) {
      if (chg < 2.0 || chg > 5.05) return { ok: false, reason: `B类涨幅越界(${chg.toFixed(2)}%·需+2~+5%)`, da };
    } else {
      if (chg < -7.05 || chg > -2.95) return { ok: false, reason: `A类涨幅越界(${chg.toFixed(2)}%·需-7~-3%)`, da };
    }
    // 6) 双60分硬底线：综合评分 >= 60 且 暗吸优选分 >= 60（杜绝“上面52分下面68分”的割裂）
    const _scNum = Number(_sc.score || 0) || 0;
    const _daTotal = Number(da && da.total) || 0;
    if (_scNum < 60.0) return { ok: false, reason: `综合评分不足60(${_scNum.toFixed(0)})`, da };
    if (_daTotal < 60.0) return { ok: false, reason: `优选分不足60(${_daTotal.toFixed(1)})`, da };

    return { ok: true, reason: "全项达标", da };
  } catch (e) {
    return { ok: false, reason: "校验异常跳过", da: { total: 0 } };
  }
}

function getDarkObsLedgerV5111() {
  try {
    const arr = JSON.parse(localStorage.getItem(KEY_DARK_OBS_LEDGER_V5111) || "[]");
    return Array.isArray(arr) ? arr : [];
  } catch (_) {
    return [];
  }
}

function saveDarkObsLedgerV5111(arr) {
  try {
    const trimmed = (Array.isArray(arr) ? arr : []).slice(0, 240);
    localStorage.setItem(KEY_DARK_OBS_LEDGER_V5111, JSON.stringify(trimmed));
  } catch (_) {}
}

function snapshotCurrentDarkToObsV5111(isManual = false) {
  syncSafePoolsFromStateV515();
  const qualCodes = filterCodesByActiveCabinV49("DARK_INFLOW", "NONE", "ALL");
  if (!qualCodes.length) {
    if (isManual) showToast("当前没有通过零预警≥60分门槛的暗吸股可收入观察池", "warn", 2400);
    return 0;
  }
  const sch = getPickAndPrepScheduleV51();
  const sigDate = sch.pickYmd;
  const tgtDate = getNextTradingDayV51(sigDate);
  const ledger = getDarkObsLedgerV5111();
  const mapKey = new Map();
  ledger.forEach((it) => { if (it && it.id) mapKey.set(it.id, it); });

  let added = 0;
  qualCodes.forEach((c) => {
    const di = V49.darkInflowMap[c];
    if (!di) return;
    const qt = (V49.liveQt && V49.liveQt[c]) || {};
    const chk = isDarkInflowQualifiedStrictV5111(c);
    const refPx = Number(qt.price || di.price || 0);
    if (!(refPx > 0)) return;
    const id = `${sigDate}_${c}`;
    const prev = mapKey.get(id);
    if (prev) {
      // 当日未过验收日，允许刷新收盘基准价与优选分
      if (!prev.locked_1030) {
        prev.ref_px = Number(refPx.toFixed(2));
        prev.alpha_score = chk.da ? chk.da.total : (prev.alpha_score || 60);
        prev.mv_absorb_pct = di.mv_absorb_pct ?? prev.mv_absorb_pct;
        prev.inflow_ratio_pct = di.inflow_ratio_pct ?? prev.inflow_ratio_pct;
      }
    } else {
      mapKey.set(id, {
        id,
        code: c,
        name: String(qt.name || di.name || c).trim(),
        signal_date: sigDate,
        target_date: tgtDate,
        ref_px: Number(refPx.toFixed(2)),
        tier_label: di.tier_label || "💎水下暗吸",
        alpha_score: chk.da ? chk.da.total : 60,
        mv_absorb_pct: di.mv_absorb_pct ?? null,
        inflow_ratio_pct: di.inflow_ratio_pct ?? null,
        open_px: null,
        open_pct: null,
        px_1030: null,
        pct_1030: null,
        max_px_1030: null,
        max_pct_1030: null,
        locked_open: false,
        locked_1030: false,
        updated_at: getBjNow().full
      });
      added++;
    }
  });

  const nextArr = Array.from(mapKey.values()).sort((a, b) => {
    if (b.signal_date !== a.signal_date) return b.signal_date.localeCompare(a.signal_date);
    return Number(b.alpha_score || 0) - Number(a.alpha_score || 0);
  });
  saveDarkObsLedgerV5111(nextArr);
  if (isManual) {
    showToast(`📥 已同步当前 ${qualCodes.length} 只合格暗吸股到次日观察池（新增 ${added} 只，验收日 ${tgtDate}）`, "info", 2800);
    renderDarkObsModalV5111();
  }
  return added;
}

async function refreshDarkObsStatsV5111(isManual = false) {
  const ledger = getDarkObsLedgerV5111();
  const bj = getBjNow();
  const dueItems = ledger.filter((it) => it && it.target_date && it.target_date <= bj.ymd && !it.locked_1030);
  if (!dueItems.length) {
    renderDarkObsModalV5111();
    if (isManual) showToast("当前暂无待验收的次日记录（新入池标的将在下个交易日 09:25 与 10:30 自动统计）", "info", 2600);
    return;
  }
  if (isManual) showToast(`🔄 正在拉取 ${dueItems.length} 只观察池标的次日 09:25 竞价与 10:30 走势…`, "info", 2200);

  const todayCodes = Array.from(new Set(dueItems.filter((it) => it.target_date === bj.ymd).map((it) => it.code)));
  let l1Today = {};
  if (todayCodes.length && bj.hm >= "09:25" && typeof fetchTencentL1Batch === "function") {
    try { l1Today = await fetchTencentL1Batch(todayCodes); } catch (_) { l1Today = {}; }
  }

  for (const it of dueItems) {
    const refPx = Number(it.ref_px || 0);
    if (!(refPx > 0)) continue;

    if (it.target_date === bj.ymd) {
      // 验收日就是今天：实时读取 09:25 竞价开盘 + 腾讯1分钟分时精确读取 10:30 价格与 09:30~10:30 最高冲高
      const q = l1Today[it.code] || (V49.liveQt && V49.liveQt[it.code]) || {};
      const op = Number(q.open || 0);
      if (bj.hm >= "09:25" && op > 0) {
        it.open_px = Number(op.toFixed(2));
        it.open_pct = Number((((op - refPx) / refPx) * 100).toFixed(2));
        it.locked_open = true;
      }
      if (bj.hm >= "09:30" && typeof fetchTencentMinFast === "function") {
        try {
          const mRes = await fetchTencentMinFast(it.code);
          const pts = (mRes && Array.isArray(mRes.pts)) ? mRes.pts : [];
          const sub = pts.filter((p) => p && p[0] >= "09:30" && p[0] <= "10:30" && Number(p[1]) > 0);
          if (sub.length > 0) {
            if (!it.locked_open && Number(sub[0][1]) > 0) {
              const op0 = Number(sub[0][1]);
              it.open_px = Number(op0.toFixed(2));
              it.open_pct = Number((((op0 - refPx) / refPx) * 100).toFixed(2));
              it.locked_open = true;
            }
            const lastPt = sub[sub.length - 1];
            const px1030 = Number(lastPt[1]);
            const maxPx = Math.max(...sub.map((p) => Number(p[1])));
            it.px_1030 = Number(px1030.toFixed(2));
            it.pct_1030 = Number((((px1030 - refPx) / refPx) * 100).toFixed(2));
            it.max_px_1030 = Number(maxPx.toFixed(2));
            it.max_pct_1030 = Number((((maxPx - refPx) / refPx) * 100).toFixed(2));
            if (bj.hm >= "10:31" || lastPt[0] >= "10:30") it.locked_1030 = true;
          }
        } catch (_) {}
      }
      it.updated_at = bj.full;
    } else if (it.target_date < bj.ymd) {
      // 跨过验收日但当时没打开网页：用东财日K补齐验收日开盘价（09:25竞价）与当日最高/收盘参考
      try {
        const b = classifyStockBoardV49(it.code);
        const url = `https://push2his.eastmoney.com/api/qt/stock/kline/get?secid=${b.secid}&fields1=f1,f2,f3&fields2=f51,f52,f53,f54,f55&klt=101&fqt=1&lmt=10`;
        const js = await fetchEastmoneyJsonWithJsonpV51(url, 3200);
        const kl = (js && js.data && Array.isArray(js.data.klines)) ? js.data.klines : [];
        const hitRow = kl.find((line) => String(line).startsWith(it.target_date + ","));
        if (hitRow) {
          const sp = hitRow.split(",");
          const op = Number(sp[1] || 0), cl = Number(sp[2] || 0), hi = Number(sp[3] || 0);
          if (op > 0) {
            it.open_px = Number(op.toFixed(2));
            it.open_pct = Number((((op - refPx) / refPx) * 100).toFixed(2));
            it.locked_open = true;
          }
          if (cl > 0 && it.px_1030 == null) {
            it.px_1030 = Number(cl.toFixed(2));
            it.pct_1030 = Number((((cl - refPx) / refPx) * 100).toFixed(2));
            it.fallback_close = true;
          }
          if (hi > 0 && it.max_px_1030 == null) {
            it.max_px_1030 = Number(hi.toFixed(2));
            it.max_pct_1030 = Number((((hi - refPx) / refPx) * 100).toFixed(2));
          }
          it.locked_1030 = true;
          it.updated_at = bj.full;
        }
      } catch (_) {}
    }
  }

  saveDarkObsLedgerV5111(ledger);
  renderDarkObsModalV5111();
  if (isManual) showToast("✅ 观察池 09:25 竞价与 10:30 统计已更新", "info", 2200);
}

function renderDarkObsModalV5111() {
  const sumEl = document.getElementById("darkObsSummaryBarV5111");
  const metaEl = document.getElementById("darkObsMetaBarV5111");
  const bodyEl = document.getElementById("darkObsTableBodyV5111");
  if (!sumEl || !bodyEl) return;
  const ledger = getDarkObsLedgerV5111();

  const openDone = ledger.filter((x) => x.open_pct !== null && x.open_pct !== undefined);
  const openWin = openDone.filter((x) => Number(x.open_pct) > 0);
  const openAvg = openDone.length ? (openDone.reduce((s, x) => s + Number(x.open_pct), 0) / openDone.length) : null;

  const t1030Done = ledger.filter((x) => x.pct_1030 !== null && x.pct_1030 !== undefined);
  const t1030Win = t1030Done.filter((x) => Number(x.pct_1030) > 0);
  const t1030Avg = t1030Done.length ? (t1030Done.reduce((s, x) => s + Number(x.pct_1030), 0) / t1030Done.length) : null;

  const maxDone = ledger.filter((x) => x.max_pct_1030 !== null && x.max_pct_1030 !== undefined);
  const maxAvg = maxDone.length ? (maxDone.reduce((s, x) => s + Number(x.max_pct_1030), 0) / maxDone.length) : null;

  const fmtPct = (v) => v === null || v === undefined ? "--" : `<span style="color:${v > 0 ? '#ff6b6b' : (v < 0 ? '#22e58b' : 'var(--txt-2)')};font-weight:800;">${v > 0 ? "+" : ""}${Number(v).toFixed(2)}%</span>`;

  sumEl.innerHTML = `
    <div style="padding:8px 10px;border-radius:8px;background:var(--inset);border:1px solid var(--border);">
      <div style="font-size:10.5px;color:var(--txt-3);">累计入池追踪</div>
      <div style="font-size:17px;font-weight:900;color:var(--gold);margin-top:2px;">${ledger.length} <span style="font-size:11px;font-weight:600;color:var(--txt-3);">只</span></div>
    </div>
    <div style="padding:8px 10px;border-radius:8px;background:var(--inset);border:1px solid var(--border);">
      <div style="font-size:10.5px;color:var(--txt-3);">09:25 集合竞价红盘率</div>
      <div style="font-size:15px;font-weight:900;color:var(--txt-1);margin-top:2px;">${openDone.length ? `${Math.round(openWin.length / openDone.length * 100)}% (${openWin.length}/${openDone.length})` : "待次日"}</div>
      <div style="font-size:10.5px;color:var(--txt-3);">均涨 ${fmtPct(openAvg)}</div>
    </div>
    <div style="padding:8px 10px;border-radius:8px;background:var(--inset);border:1px solid var(--border);">
      <div style="font-size:10.5px;color:var(--txt-3);">早盘 10:30 上涨胜率</div>
      <div style="font-size:15px;font-weight:900;color:var(--txt-1);margin-top:2px;">${t1030Done.length ? `${Math.round(t1030Win.length / t1030Done.length * 100)}% (${t1030Win.length}/${t1030Done.length})` : "待次日"}</div>
      <div style="font-size:10.5px;color:var(--txt-3);">均涨 ${fmtPct(t1030Avg)}</div>
    </div>
    <div style="padding:8px 10px;border-radius:8px;background:var(--inset);border:1px solid var(--border);">
      <div style="font-size:10.5px;color:var(--txt-3);">09:30~10:30 最高冲高</div>
      <div style="font-size:15px;font-weight:900;color:var(--txt-1);margin-top:2px;">${fmtPct(maxAvg)}</div>
      <div style="font-size:10.5px;color:var(--txt-3);">样本 ${maxDone.length} 只</div>
    </div>
  `;

  if (metaEl) {
    metaEl.innerHTML = `规则：每次水下暗吸筛出 <b>零卖点预警 + 优选分≥60</b> 的合格股后自动记入本观察池；次日 <b>09:25</b> 统计集合竞价涨跌，<b>10:30</b> 锁定早盘收口与盘中最高冲高（数据持久化在本机浏览器）。`;
  }

  if (!ledger.length) {
    bodyEl.innerHTML = `<div style="padding:28px;text-align:center;color:var(--txt-3);">暂无观察记录。点击上方「📥 收入当前合格股」或在暗吸池点击「📡 直扫水下暗吸」后将自动记入。</div>`;
    return;
  }

  const rowsHtml = ledger.map((it) => {
    const stTag = it.locked_1030
      ? (it.fallback_close ? `<span style="color:#fcd34d;">✅已验(日K补)</span>` : `<span style="color:#4ade80;">✅10:30已锁</span>`)
      : (it.locked_open ? `<span style="color:#7dd3fc;">⏳待10:30</span>` : `<span style="color:var(--txt-3);">🕒待${esc((it.target_date || "").slice(5))}验收</span>`);
    return `<tr style="border-bottom:1px solid rgba(255,255,255,0.06);">
      <td style="padding:6px 5px;white-space:nowrap;">${esc((it.signal_date || "").slice(5))}→${esc((it.target_date || "").slice(5))}</td>
      <td style="padding:6px 5px;white-space:nowrap;"><a href="javascript:void(0)" onclick="closeModal('darkObsModalV5111');openStockDetailPageV50('${esc(it.code)}')" style="color:#7dd3fc;font-weight:800;text-decoration:none;">${esc(it.name)}</a> <span style="color:var(--txt-3);font-size:10px;">${esc(it.code)}</span></td>
      <td style="padding:6px 5px;text-align:right;">${Number(it.ref_px || 0).toFixed(2)}</td>
      <td style="padding:6px 5px;text-align:right;color:var(--gold);font-weight:800;">${Number(it.alpha_score || 0).toFixed(1)}</td>
      <td style="padding:6px 5px;text-align:right;white-space:nowrap;">${it.open_px != null ? `${Number(it.open_px).toFixed(2)} (${fmtPct(it.open_pct)})` : "--"}</td>
      <td style="padding:6px 5px;text-align:right;white-space:nowrap;">${it.px_1030 != null ? `${Number(it.px_1030).toFixed(2)} (${fmtPct(it.pct_1030)})` : "--"}</td>
      <td style="padding:6px 5px;text-align:right;white-space:nowrap;">${it.max_pct_1030 != null ? fmtPct(it.max_pct_1030) : "--"}</td>
      <td style="padding:6px 5px;text-align:center;white-space:nowrap;">${stTag}</td>
    </tr>`;
  }).join("");

  bodyEl.innerHTML = `<table class="num" style="width:100%;border-collapse:collapse;font-size:11.2px;">
    <thead>
      <tr style="border-bottom:1px solid var(--border);color:var(--txt-3);text-align:right;">
        <th style="padding:6px 5px;text-align:left;">选股→验收</th>
        <th style="padding:6px 5px;text-align:left;">股票</th>
        <th style="padding:6px 5px;">入池价</th>
        <th style="padding:6px 5px;">优选分</th>
        <th style="padding:6px 5px;">09:25竞价</th>
        <th style="padding:6px 5px;">10:30走势</th>
        <th style="padding:6px 5px;">10:30前最高</th>
        <th style="padding:6px 5px;text-align:center;">状态</th>
      </tr>
    </thead>
    <tbody>${rowsHtml}</tbody>
  </table>`;
}

function openDarkObsModalV5111() {
  snapshotCurrentDarkToObsV5111(false);
  renderDarkObsModalV5111();
  openModal("darkObsModalV5111");
  refreshDarkObsStatsV5111(false);
}

function clearDarkObsLedgerV5111() {
  if (!window.confirm("确认清空水下暗吸次日观察统计池的全部历史记录吗？")) return;
  saveDarkObsLedgerV5111([]);
  renderDarkObsModalV5111();
  renderFilterCabinCountsV49();
  showToast("🗑️ 已清空暗吸观察统计池", "info", 1800);
}

function getStockEvalTagsV514(code, row, qt) {
  const c = normalizeCode6(code);
  const st = window.__SHADOW_ARENA_CACHE;
  const pano = (st && st.phase_panorama && st.phase_panorama[c]) || null;
  const adRec = (V49.auctionDualMap && V49.auctionDualMap[c]) || null;
  const alphaSet = new Set();
  const riskSet = new Set();
  let delta = 0;

  if (pano) {
    (pano.alpha_tags || []).forEach(k => alphaSet.add(k));
    (pano.risk_tags || []).forEach(k => riskSet.add(k));
    if (typeof pano.eval_delta === "number") delta = pano.eval_delta;
    else {
      if (pano.phase_id === "burst") { alphaSet.add("BURST"); delta += 8; }
      if (pano.phase_id === "cashout") { riskSet.add("CASHOUT"); delta -= 18; }
      if (pano.phase_id === "trap") { riskSet.add("TRAP"); delta -= 16; }
      if (pano.phase_id === "frog") { riskSet.add("FROG"); delta -= 10; }
      if (Number(pano.g60) > 40) { riskSet.add("HIGH_G60"); delta -= 8; }
      if (Number(pano.eps_i) >= 1.5) { riskSet.add("HIGH_EPS"); delta -= 5; }
      if (Number(pano.eps_i) > 0 && Number(pano.eps_i) <= 1.0) { alphaSet.add("LOW_EPS"); delta += 4; }
    }
  }
  const _liveCyqEval = (V49 && V49.cyqMemCache && V49.cyqMemCache[c] && V49.cyqMemCache[c].res) || null;
  if (_liveCyqEval && Number.isFinite(Number(_liveCyqEval.dBreak))) {
    const _dbLive = Number(_liveCyqEval.dBreak);
    if (_dbLive <= 1.2) {
      if (riskSet.has("HIGH_EPS")) { riskSet.delete("HIGH_EPS"); delta += 5; }
      if (_dbLive < 0.6 && !alphaSet.has("LOW_EPS")) { alphaSet.add("LOW_EPS"); delta += 4; }
    } else if (_dbLive > 1.8) {
      if (alphaSet.has("LOW_EPS")) { alphaSet.delete("LOW_EPS"); delta -= 4; }
      if (!riskSet.has("HIGH_EPS")) { riskSet.add("HIGH_EPS"); delta -= 5; }
    }
  }
  if (adRec && Array.isArray(adRec.tier_keys)) {
    adRec.tier_keys.forEach(k => alphaSet.add(k));
    if (delta === 0) delta += 12;
  }
  const isMainLine = !!(row && (row.line_key || row.mode || row.pool_tag) && detectCohortV49(row));
  const hasShadowWin = alphaSet.has("ABOVE_CHAMP") || alphaSet.has("ABOVE_ALLROUND") || alphaSet.has("UNDER_CHAMP") || alphaSet.has("UNDER_RUNNER") || alphaSet.has("BURST") || alphaSet.has("SAR_BUY");
  if (isMainLine && hasShadowWin) {
    alphaSet.add("RESONANCE");
    delta += 6;
  }
  const q = qt || (V49.liveQt && V49.liveQt[c]) || {};
  const _bjEval = (typeof getBjNow === "function") ? getBjNow() : { ymd: "", minutesOfDay: 0 };
  const _schEval = (typeof getPickAndPrepScheduleV51 === "function") ? getPickAndPrepScheduleV51(_bjEval) : { isTodayTrade: false };
  const _adSigDateEval = String((adRec && adRec.signal_date) || (STATE && STATE.auction_dual_core && STATE.auction_dual_core.signal_date) || (st && st.auction_dual_core && st.auction_dual_core.signal_date) || "").slice(0, 10);
  const _isLiveTradeEval = Boolean(_schEval.isTodayTrade && Number(_bjEval.minutesOfDay || 0) >= 565 && Number(_bjEval.minutesOfDay || 0) < 900);
  const _isNextPrepEval = Boolean((_adSigDateEval && _bjEval.ymd && _adSigDateEval >= _bjEval.ymd) || (isMainLine && detectCohortV49(row) === "T0_NEXT"));
  const pc = Number(q.prevClose || (row && row.prev_close) || (adRec && adRec.prev_close) || 0);
  const op = Number(q.open || 0);
  if (_isLiveTradeEval && !_isNextPrepEval && pc > 0 && op > 0) {
    const opPct = (op - pc) / pc * 100;
    if (opPct > -1.0 && opPct < 1.0 && (adRec || isMainLine)) {
      riskSet.add("FLAT_DEADZONE");
    }
  }
  return {
    alphaTags: Array.from(alphaSet),
    riskTags: Array.from(riskSet),
    delta: Math.max(-28, Math.min(20, delta)),
    pano
  };
}

function openTagExplainModalV514(tagKey, code) {
  const dict = window.TAG_EXPLAIN_DICT_V514 || {};
  const meta = dict[tagKey];
  const c = normalizeCode6(code || (V49 && V49.focusCode) || "");
  const row = c ? (findRowByCodeV49(c) || {}) : {};
  const qt = (c && V49.liveQt && V49.liveQt[c]) || {};
  const nm = (qt.name || row.name || (V49.auctionDualMap && V49.auctionDualMap[c] && V49.auctionDualMap[c].name) || c || "");
  const ev = c ? getStockEvalTagsV514(c, row, qt) : { alphaTags: [], riskTags: [], delta: 0 };
  const sc = c ? computeUnifiedScore100(c) : null;

  const ttlEl = document.getElementById("tagExplainTitleV514");
  const bodyEl = document.getElementById("tagExplainBodyV514");
  if (!bodyEl) return;
  if (ttlEl) ttlEl.textContent = meta ? `${meta.label} · 指标评价与 6 年实证说明` : "🏷️ 指标评价与 6 年实证说明";

  const isRisk = meta && meta.kind === "risk";
  const heroBg = isRisk ? "rgba(239,68,68,.12);border:1px solid rgba(239,68,68,.42)" : "rgba(34,197,94,.10);border:1px solid rgba(34,197,94,.38)";
  const heroCol = isRisk ? "#fca5a5" : "#86efac";

  const mainCard = meta ? `
    <div style="padding:11px 13px;border-radius:10px;background:${heroBg};margin-bottom:10px;">
      <div style="font-size:14px;font-weight:900;color:${heroCol};margin-bottom:5px;">${esc(meta.label)}（${isRisk ? "⚠️ 风险预警红牌" : "✅ 6年正期望加分"}）</div>
      <div style="margin-bottom:5px;"><b>白话含义：</b>${esc(meta.oneLine)}</div>
      <div style="margin-bottom:5px;"><b>6年199万笔实证：</b><span style="color:#fde68a;">${esc(meta.stats)}</span></div>
      <div><b>实战操作指令：</b><span style="color:#fff;font-weight:700;">${esc(meta.action)}</span></div>
    </div>` : "";

  const allPills = [
    ...(ev.alphaTags || []).map(k => ({ k, kind: "alpha" })),
    ...(ev.riskTags || []).map(k => ({ k, kind: "risk" }))
  ].map(({ k, kind }) => {
    const m = dict[k];
    if (!m) return "";
    const active = k === tagKey;
    const sty = kind === "risk"
      ? `background:rgba(239,68,68,${active ? ".32" : ".14"});color:#fca5a5;border:1px solid rgba(239,68,68,${active ? ".9" : ".4"});`
      : `background:rgba(34,197,94,${active ? ".28" : ".12"});color:#86efac;border:1px solid rgba(34,197,94,${active ? ".9" : ".38"});`;
    return `<button type="button" onclick="openTagExplainModalV514('${k}','${c}')" style="cursor:pointer;padding:3px 9px;border-radius:999px;font-size:11.5px;font-weight:700;${sty}">${esc(m.label)}</button>`;
  }).join(" ");

  const stockSummary = c ? `
    <div style="padding:10px 12px;border-radius:10px;background:rgba(15,23,42,.65);border:1px solid var(--border-sub);">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;margin-bottom:6px;">
        <b>📋 当前标的体检：${esc(nm)} (${esc(c)})</b>
        ${sc ? `<span style="font-weight:900;color:${sc.color};">综合评价 ${sc.score}分 (${sc.grade}级) ｜ 因子净影响 ${ev.delta >= 0 ? "+" : ""}${ev.delta}分</span>` : ""}
      </div>
      <div style="font-size:11.5px;color:var(--txt-3);margin-bottom:6px;">点击下方任意标签可切换查看对应说明：</div>
      <div style="display:flex;flex-wrap:wrap;gap:6px;">${allPills || '<span style="color:var(--txt-3);">该票暂无额外影子/红牌标签</span>'}</div>
    </div>` : "";

  bodyEl.innerHTML = mainCard + stockSummary;
  openModal("tagExplainModalV514");
}

function toggleShowExpiredPicksV5112() {
  V49.showExpiredPicksV514 = !V49.showExpiredPicksV514;
  renderFilterCabinCountsV49();
  renderLeftPoolCardsV49(true);
  showToast(V49.showExpiredPicksV514 ? "👁️ 已展开已过期/上一批次标的" : "🙈 已恢复自动隐藏过期标的", "info", 2000);
}

function filterExpiredPicksV514(codes, masterKey) {
  if (!Array.isArray(codes) || !codes.length) return { codes: [], hiddenCnt: 0 };
  if (V49.showExpiredPicksV514 || masterKey === "HOLD" || masterKey === "STAR" || masterKey === "DIAG") {
    return { codes, hiddenCnt: 0 };
  }
  const sch = getPickAndPrepScheduleV51();
  const bj = getBjNow();
  const mins = Number(bj.minutesOfDay || 0);
  const isTradeDay = !!sch.isTodayTrade;
  const adSigDate = (window.__SHADOW_ARENA_CACHE && window.__SHADOW_ARENA_CACHE.auction_dual_core && window.__SHADOW_ARENA_CACHE.auction_dual_core.signal_date) || "";
  const isAdForToday = Boolean(adSigDate && adSigDate < bj.ymd);
  const kept = [];
  let hiddenCnt = 0;

  for (const c of codes) {
    if (V49.holdingsMap && V49.holdingsMap[c] && !V49.holdingsMap[c].sold) {
      kept.push(c);
      continue;
    }
    const row = findRowByCodeV49(c);
    const cohort = row ? detectCohortV49(row) : "";
    const adRec = (V49.auctionDualMap && V49.auctionDualMap[c]) || null;

    if (cohort === "T1_TODAY" && (!sch.isTodayTrade || mins >= 900)) {
      hiddenCnt++;
      continue;
    }
    if (masterKey === "AUCTION_DUAL" && adRec && isAdForToday && isTradeDay) {
      if (mins >= 900) {
        hiddenCnt++;
        continue;
      }
      if (mins > 585) {
        const qt = (V49.liveQt && V49.liveQt[c]) || {};
        const pc = Number(qt.prevClose || adRec.prev_close || 0);
        const op = Number(qt.open || qt.price || 0);
        const opPct = (pc > 0 && op > 0) ? ((op - pc) / pc * 100) : null;
        const tks = Array.isArray(adRec.tier_keys) ? adRec.tier_keys : [];
        const inAbv = (tks.includes("ABOVE_CHAMP") || tks.includes("ABOVE_ALLROUND")) && opPct != null && opPct >= 1.5 && opPct <= 5.5;
        const inUnd = (tks.includes("UNDER_CHAMP") || tks.includes("UNDER_RUNNER")) && opPct != null && opPct >= -7.0 && opPct <= -3.0;
        if (!(inAbv || inUnd)) {
          hiddenCnt++;
          continue;
        }
      }
    }
    kept.push(c);
  }
  return { codes: kept, hiddenCnt };
}

/* 五档阶梯挂单建议 + 防误成交护栏引擎 (V49.6) */
function buildOb5LadderAdviceV496(code, side, targetPx, bandLo, bandHi) {
  const c = normalizeCode6(code);
  const qt = V49.liveQt[c] || {};
  const px = Number(qt.price || 0);
  const bids = Array.isArray(qt.bids) ? qt.bids : [];
  const asks = Array.isArray(qt.asks) ? qt.asks : [];
  const b1 = bids[0] || { px: 0, vol: 0 }, b2 = bids[1] || { px: 0, vol: 0 }, b3 = bids[2] || { px: 0, vol: 0 };
  const a1 = asks[0] || { px: 0, vol: 0 }, a2 = asks[1] || { px: 0, vol: 0 };
  const ask12Vol = Math.round(Number(a1.vol || 0) + Number(a2.vol || 0));
  const bid123Vol = Math.round(Number(b1.vol || 0) + Number(b2.vol || 0) + Number(b3.vol || 0));

  if (side === "sell") {
    const normPx = b1.px > 0 ? b1.px : px;
    const fastPx = b3.px > 0 ? b3.px : (b2.px > 0 ? b2.px : (px > 0 ? Number((px * 0.995).toFixed(2)) : 0));
    return {
      side: "sell",
      normPx,
      fastPx,
      bid123Vol,
      summary: `买一止盈 ${normPx > 0 ? normPx.toFixed(2) : "--"} ｜ 买二/三防核秒出 ${fastPx > 0 ? fastPx.toFixed(2) : "--"}(买1~3厚${bid123Vol}手)`
    };
  }
  const queuePx = b1.px > 0 ? b1.px : px;
  const maxSlipPx = (a1.px > 0) ? Number((a1.px * 1.003).toFixed(2)) : (px > 0 ? Number((px * 1.003).toFixed(2)) : 0);
  const rawFast = (a2.px > 0 && a2.px <= maxSlipPx) ? a2.px : (a1.px > 0 ? a1.px : maxSlipPx);
  const antiMisWarn = Boolean(targetPx > 0 && a1.px > 0 && targetPx > a1.px + 0.001);
  return {
    side: "buy",
    bandTxt: (bandLo > 0 && bandHi > 0) ? `${bandLo.toFixed(2)}~${bandHi.toFixed(2)}` : "--",
    queuePx,
    fastPx: rawFast,
    ask12Vol,
    antiMisWarn,
    antiMisMsg: antiMisWarn ? "⚠️高于现价勿挂普通限价单，请用条件单或等触价" : ""
  };
}

function buildSentinelOb5MiniHtmlV496(it) {
  const c = normalizeCode6(it && it.code);
  if (!c) return "";
  const isSell = (it.level === "urgent") || /卖|砍|破|逃|止盈|防核/.test(`${it.tag || ""}${it.msg || ""}`);
  const rul = (typeof getEffectiveRulerForStock === "function") ? getEffectiveRulerForStock(c) : {};
  const adv = buildOb5LadderAdviceV496(c, isSell ? "sell" : "buy", isSell ? rul.stopPx : rul.anchorPx, rul.stopPx, rul.anchorPx);
  if (isSell) {
    return `<div style="font-size:10.6px;color:var(--txt-2);display:flex;flex-wrap:wrap;gap:5px;align-items:center;" onclick="event.stopPropagation()">` +
      `<button type="button" class="mini-add-btn" onclick="copyText('${adv.normPx > 0 ? adv.normPx.toFixed(2) : ""}','已复制买一止盈价')">🔴买一止盈 ${adv.normPx > 0 ? adv.normPx.toFixed(2) : "--"}</button>` +
      `<button type="button" class="mini-add-btn" onclick="copyText('${adv.fastPx > 0 ? adv.fastPx.toFixed(2) : ""}','已复制买二/买三防核秒出价')">⚡买二/三防核 ${adv.fastPx > 0 ? adv.fastPx.toFixed(2) : "--"}(买1~3:${adv.bid123Vol}手)</button>` +
      `</div>`;
  }
  return `<div style="font-size:10.6px;color:var(--txt-2);display:flex;flex-wrap:wrap;gap:5px;align-items:center;" onclick="event.stopPropagation()">` +
    `<button type="button" class="mini-add-btn" onclick="copyText('${adv.queuePx > 0 ? adv.queuePx.toFixed(2) : ""}','已复制买一零滑排队价')">🟢买一零滑 ${adv.queuePx > 0 ? adv.queuePx.toFixed(2) : "--"}</button>` +
    `<button type="button" class="mini-add-btn" onclick="copyText('${adv.fastPx > 0 ? adv.fastPx.toFixed(2) : ""}','已复制卖一/二极速成交价')">⚡卖一/二极速 ${adv.fastPx > 0 ? adv.fastPx.toFixed(2) : "--"}(挂${adv.ask12Vol}手·滑<=0.3%)</button>` +
    (adv.antiMisWarn ? `<span style="color:#fbbf24;font-weight:800;">${adv.antiMisMsg}</span>` : "") +
    `</div>`;
}

/* 前端 60s 静默轮询财联社/东财7x24电报 + 在持股触发立即穿透冷却推送语音&微信急警 */
async function pollRealtimeNewsV496() {
  if (document.visibilityState === "hidden" || V49.allRefreshing || V49.darkScanning || V49.hunterScanning) return;
  try {
    const url = `https://np-listapi.eastmoney.com/comm/web/getNewsByColumns?client=web&biz=web_news_col&column=350&order=1&needInteractData=0&page_index=1&page_size=40&_=${Date.now()}`;
    const ctrl = new AbortController();
    const tid = setTimeout(() => ctrl.abort(), 3000);
    const resp = await fetch(url, { signal: ctrl.signal, cache: "no-store" });
    clearTimeout(tid);
    const js = await resp.json();
    const list = (js && js.data && js.data.list) || [];
    V49.liveNewsItems = list.map(x => ({
      src: "东财7x24",
      title: String(x.title || x.summary || "").trim().slice(0, 56),
      text: `${x.title || ""} ${x.summary || ""}`.slice(0, 320)
    }));
    const codes = getUnifiedUniverseCodesV49();
    codes.forEach((c) => {
      const row = findRowByCodeV49(c) || {};
      const qt = V49.liveQt[c] || {};
      const nm = String(qt.name || row.name || "").replace(/\*/g, "").replace(/ST/g, "").trim();
      const ind = String(qt.ind || row.real_industry || row.hy_name || "").replace(/\(.*?\)|（.*?）/g, "").trim();
      for (let i = 0; i < V49.liveNewsItems.length; i++) {
        const it = V49.liveNewsItems[i];
        const hitS = (c && it.text.includes(c)) || (nm.length >= 2 && it.text.includes(nm));
        const hitI = (ind.length >= 2 && it.text.includes(ind));
        if (!hitS && !hitI) continue;
        if (hitS && V496_STOCK_HARD_NEG_RE.test(it.text)) {
          const prevHit = V49.liveNewsRiskMap[c];
          V49.liveNewsRiskMap[c] = { hit: true, level: "STOCK_BLACK_SWAN", badge: "🚨个股黑天鹅", title: it.title };
          if (!prevHit && V49.holdingsMap[c] && !V49.holdingsMap[c].sold) {
            pushAlertStreamItemV49({ code: c, name: nm || c, level: "urgent", tag: "🚨持仓个股黑天鹅", msg: it.title, canAddPool: false });
            if (typeof speakBriefV49 === "function") speakBriefV49(`紧急风控，在持股${nm || c}触发个股黑天鹅`, `NEWS_SWAN_${c}`, 5000);
            if (typeof pushMergedWechatHunterBatchV49 === "function") {
              pushMergedWechatHunterBatchV49([{ code: c, name: nm || c, chg: qt.chg || 0, px: qt.price || 0, patKey: "HOLD_RISK", forcePierce: true, riskLevel: "🚨持仓个股黑天鹅", note: it.title }]);
            }
          }
          break;
        }
        if (hitI && V496_IND_HARD_NEG_RE.test(it.text)) {
          const prevHit = V49.liveNewsRiskMap[c];
          V49.liveNewsRiskMap[c] = { hit: true, level: "IND_NEG", badge: `🚨行业利空(${ind})`, title: it.title };
          if (!prevHit && V49.holdingsMap[c] && !V49.holdingsMap[c].sold) {
            pushAlertStreamItemV49({ code: c, name: nm || c, level: "urgent", tag: "🚨持仓行业利空", msg: it.title, canAddPool: false });
            if (typeof speakBriefV49 === "function") speakBriefV49(`行业利空预警，在持股${nm || c}所属${ind}触发重磅利空`, `NEWS_IND_${c}`, 5000);
            if (typeof pushMergedWechatHunterBatchV49 === "function") {
              pushMergedWechatHunterBatchV49([{ code: c, name: nm || c, chg: qt.chg || 0, px: qt.price || 0, patKey: "HOLD_RISK", forcePierce: true, riskLevel: `🚨持仓行业利空(${ind})`, note: it.title }]);
            }
          }
          break;
        }
        if (!V49.liveNewsCatMap[c] && V496_POS_CATALYST_RE.test(it.text)) {
          V49.liveNewsCatMap[c] = { hit: true, badge: "🔥利好催化", title: it.title };
        }
      }
    });
    if (typeof renderLeftPoolCardsV49 === "function") renderLeftPoolCardsV49(false);
  } catch (_) {}
}

/* 独立猎手 V49.6 6年双段S/A级配方实时判定（供15s精验与手动回溯统一调用） */
function evalV496VerifiedHunters(c, qt, anc, rowRef, _passRightFlowGate = true) {
  const { risk, lhb } = getNewsAndLhbBadgesV496(c);
  if ((risk && risk.hit) || (lhb && lhb.hit)) return null; // 新闻硬利空与龙虎榜净卖排雷拦截自动买点
  const g60 = Number(anc.g60 || 0);
  const ov05 = Number(anc.ov05 ?? 18);
  const scr = Number(anc.scr || 0);
  const amt20 = Number(anc.amt20 || 0);
  const ma5 = Number(anc.ma5 || 0);
  const ma10 = Number(anc.ma10 || 0);
  const ma20 = Number(anc.ma20 || 0);
  const prevC = Number(qt.prevClose || anc.c || 0);
  const openPx = Number(qt.open || 0);
  const openPct = (prevC > 0 && openPx > 0) ? ((openPx - prevC) / prevC * 100) : 0;
  const px = Number(qt.price || 0);
  const chg = prevC > 0 ? ((px - prevC) / prevC * 100) : 0;
  const vwap = Number(qt.vwap || px);
  const hsl = Number(qt.hsl || 0);
  if (!(prevC > 0) || !(px > 0) || g60 >= 15.0 || amt20 < 6000) return null; // 物理剔除中位放量阳强势与高位连板急拉扫板
  const b5 = ma5 > 0 ? ((prevC / ma5 - 1) * 100) : 0;
  const effMb = (typeof getEffectiveMarketBreadthV568 === "function") ? getEffectiveMarketBreadthV568() : ((STATE && STATE.market_breadth) || {});
  const prevZt = Number(effMb.zt_cnt ?? 0);
  const prevDt = Number(effMb.dt_cnt ?? 0);
  const upRatio = Number(effMb.up_ratio ?? 0);
  const isWarmMkt = (prevZt >= 45) && (prevDt < 15);
  const isStrongMkt = (prevZt >= 60) && (upRatio >= 50.0);

  const _hmD = getBjNow().hm;
  const _inMorningFreezeD = (_hmD >= "09:25" && _hmD < "09:35");
  const _outerD = Number((qt && qt.outerRatio) ?? 50);
  const _vrD = Number((qt && (qt.vr || qt.volRatio)) || 0);
  const _volDumpD = (_vrD >= 1.8 && vwap > 0 && px < vwap * 0.996 && _outerD < 50.0);
  const _highOpenHealthyD = (!_inMorningFreezeD) && (!_volDumpD) && (vwap <= 0 || px >= vwap * 0.998) && (openPx <= 0 || px >= openPx * 0.998) && _outerD >= 52.0 && (hsl === 0 || hsl < 10.0);

  // ⓪ 温热/强市·低位深水错杀支撑直吸 (👑V49.7新S级 · SW3 · 冰点自动关闸)
  const nearMaSup = [ma5, ma10, ma20].some(m => m > 0 && openPx > 0 && Math.abs((openPx - m) / m) * 100 <= 3.0);
  if (isWarmMkt && !_volDumpD && openPct >= -5.0 && openPct <= -2.0 && ov05 <= 15.0 && amt20 >= 8000 && nearMaSup) {
    return { patKey: "H_WARM_DEEP_SUP_SUCK", note: `V49.7新S级温热深水错杀(开${openPct.toFixed(1)}%砸均线支撑·近套${ov05.toFixed(0)}%) · 退出SW3` };
  }

  // V53.8/V56.8 6年双段实证(426万行·扣1.2%滑点摩擦)严苛盘中起爆追击3冠：实盘动态读取全A股实时广度与板块涨停梯队
  const _ucChase = (typeof getUnifiedChipAndResV51 === "function") ? getUnifiedChipAndResV51(c) : null;
  const _dbChase = (_ucChase && Number.isFinite(_ucChase.dBreak)) ? Number(_ucChase.dBreak) : 0.5;
  const _distResChase = _ucChase ? Number(_ucChase.distResPct || 0) : 0;
  const _pbFromHi = (qt && qt.high > 0 && px > 0) ? ((qt.high - px) / qt.high * 100) : 9.9;
  const _calDarkC = Number((qt && qt.calDarkWan) || 0);
  const _mingC = Number((qt && qt.mingWan) ?? (qt && qt.mainNetWan) ?? 0);
  const _secZtMapC = effMb.sector_zt_map || (STATE && STATE.sector_zt_map) || {};
  const _indNameC = String((qt && qt.ind) || anc.ind || (rowRef && rowRef.real_industry) || "").trim();
  const _secZtC = Number(_secZtMapC[_indNameC] || (rowRef && rowRef.sector_zt_cnt) || 0);
  const _ou0925C = (typeof getLive0925OpenBreadthV536 === "function") ? getLive0925OpenBreadthV536() : { valid: false, ratio: null };
  const _open0925OkC = (!_ou0925C.valid) || (_ou0925C.ratio >= 35.0);
  const _chaseBaseOk = Boolean(
    !_inMorningFreezeD &&
    upRatio >= 50.0 && prevDt < 15 &&
    _open0925OkC && _secZtC >= 1 &&
    g60 < 15.0 && ov05 <= 10.0 && Number.isFinite(_dbChase) && _dbChase >= 0 && _dbChase <= 1.0 && _distResChase >= 5.0 &&
    openPct >= 0.0 && openPct <= 2.5 &&
    chg >= 2.5 && chg <= 5.0 &&
    vwap > 0 && px >= vwap * 1.001 &&
    _pbFromHi <= 0.8 &&
    _outerD >= 55.0 &&
    _mingC >= 0 && _calDarkC >= 0 &&
    (hsl === 0 || hsl <= 12.0)
  );
  if (_chaseBaseOk) {
    // ① 👑 低位首板·轻筹接力（6年71笔 · OOS胜85.0%/PF5.99 · 大面4.2% · SW2）
    if (b5 >= 4.5 && chg >= 3.5) {
      return { patKey: "H_CHASE_1B_LIGHT", note: `6年实证OOS胜85.0%·低位首板轻筹接力(+${chg.toFixed(1)}%·Db=${_dbChase.toFixed(2)}天·近套${ov05.toFixed(1)}%·外盘${_outerD.toFixed(0)}%) · SW2退出` };
    }
    // ② 🔥 昨跌今起·轻筹反包（6年252笔 · OOS胜81.9%/PF8.51 · 大面4.0% · SW2）
    if (b5 <= -1.0 && chg >= 3.0) {
      return { patKey: "H_CHASE_DIP_REBOUND", note: `6年实证OOS胜81.9%·昨跌轻筹反包(+${chg.toFixed(1)}%·Db=${_dbChase.toFixed(2)}天·近套${ov05.toFixed(1)}%·外盘${_outerD.toFixed(0)}%) · SW2退出` };
    }
    // ③ ⚡ 低位轻筹主线起爆（6年485笔 · OOS胜80.0%/PF6.56 · 大面2.9% · SW2）
    if (_secZtC >= 3) {
      return { patKey: "H_CHASE_MAINLINE_LIGHT", note: `6年实证OOS胜80.0%·轻筹主线起爆(+${chg.toFixed(1)}%·Db=${_dbChase.toFixed(2)}天·行业${_secZtC}板·外盘${_outerD.toFixed(0)}%) · SW2退出` };
    }
  }

  // ④ 首板回踩5日线 (辅助观察 · 默认不推微信)
  if (b5 >= 4.5 && scr >= 14.0 && ov05 <= 15.0 && (hsl === 0 || (hsl >= 2.0 && hsl <= 10.5)) && ma5 > 0 && qt.low <= ma5 * 1.012 && px >= ma5 * 0.995 && Number(qt.outerRatio || 50) >= 51.0) {
    return { patKey: "H_FIRST_ZT_MA5_DIP", note: `A级首板回踩MA5(${ma5.toFixed(2)})承接 · SCR${scr.toFixed(0)} · 退出SW3` };
  }
  return null;
}

setInterval(pollRealtimeNewsV496, 60000);
setTimeout(pollRealtimeNewsV496, 2200);

function copyOrderGearPriceV49(side) {
  const val = side === "buy" ? V49.lastGearPrices.buy : V49.lastGearPrices.sell;
  if (!(val > 0)) return showToast("盘口档位价尚未就绪", "warn");
  copyText(val.toFixed(2), side === "buy" ? "已复制急买扫货档位价（价格优先按卖一实价成交）" : "已复制急卖逃顶档位价（价格优先按买一最高价成交）");
}
function openHoldSellQuickV49() {
  openHoldEditModalForCurrent();
  setTimeout(() => {
    const inp = document.getElementById("holdSellPxInp");
    if (inp) { inp.focus(); inp.select(); }
  }, 80);
}

setTimeout(syncWechatTopBtnStateV49, 120);
function pushStockPoolToTopic001V49(isAuto = false) {
  if (isAuto && (!isWechatPushMasterEnabledV49() || !isWechatCatEnabledV49("NEXT_DAY_T0_POOL"))) return;
  const topic = "001";
  const bj = getBjNow();
  const sch = getPickAndPrepScheduleV51(bj);
  const minsNow = Number(bj.minutesOfDay || 0);
  const isTailWindow = Boolean(sch.isTodayTrade && minsNow >= 885 && minsNow <= 896);
  const tierCtx = { bj, sch, isTailWindow, todayYmd: bj.ymd };

  if (typeof syncSafePoolsFromStateV515 === "function") syncSafePoolsFromStateV515();
  const rawCodes = (typeof filterCodesByActiveCabinV49 === "function")
    ? filterCodesByActiveCabinV49("ALL", "NONE", "ALL", false)
    : [];
  const codes = Array.from(new Set(rawCodes.map(normalizeCode6).filter(Boolean)));

  const buildPoolTagsV556 = (c, row, adRec, kwRec, anRec, sgRec, diRec, hRec, lineKey, xsRec) => {
    const tags = [];
    if (lineKey === "P1_ZT_LOW") tags.push("P1首板");
    else if (lineKey === "P2_GAP_K3") tags.push("P2跳空");
    else if (lineKey === "P4_QUAD_K3") tags.push("P3微盘");
    if (kwRec) tags.push("关键词共振");
    if (anRec) {
      const tk = String(anRec.track_key || "");
      const tl = String(anRec.track_label || "");
      const hasLL = tk === "LL_LONG_LEG" || tk === "DW_BOTH" || (Array.isArray(anRec.tracks) && anRec.tracks.includes("LL_LONG_LEG")) || tl.includes("大长腿");
      const hasAN = tk === "AN_ANTI_NUKE" || (Array.isArray(anRec.tracks) && anRec.tracks.includes("AN_ANTI_NUKE")) || tl.includes("急跌反核");
      if (hasAN) tags.push("急跌反核");
      if (hasLL) tags.push("低吸大长腿");
      if (!hasAN && !hasLL) tags.push("反核低吸");
    }
    if (xsRec) tags.push("14:50尾盘蓄势");
    if (adRec) tags.push("竞价双核");
    if (diRec) tags.push("水下暗吸");
    if (sgRec) tags.push("浅水金矿");
    if (hRec) tags.push("严苛追击");
    return tags.length ? Array.from(new Set(tags)).join("/") : "选股池";
  };

  const items = codes.map((c) => {
    const row = findRowByCodeV49(c) || {};
    const qt = V49.liveQt[c] || {};
    const anc = ANCHOR_MAP[c] || {};
    const h = (V49.holdingsMap[c] && !V49.holdingsMap[c].sold) ? V49.holdingsMap[c] : null;
    const hRec = (V49.hunterArchive && V49.hunterArchive[c]) || null;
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
    const chg = prevC > 0 && px > 0 ? ((px - prevC) / prevC) * 100 : Number(qt.chg || row.change_pct || (anRec && anRec.pct) || (adRec && adRec.pct) || 0);
    const lineKey = detectThreeLineKeyV49(row);
    const _uc = getUnifiedChipAndResV51(c);
    const uv = evalUnifiedBuyVerdictV51(c);
    const hsl = Number(qt.hsl ?? row.turnover ?? row.hsl ?? 0);
    const cohort = detectCohortV49(row);
    const lineRank = lineKey === "P2_GAP_K3" ? 3 : (lineKey === "P4_QUAD_K3" ? 2 : (lineKey === "P1_ZT_LOW" ? 1 : 0));
    const od = (!h && lineKey) ? getOpenDecisionBreakdown(c, row, qt) : null;
    const _da = diRec ? calcDarkAlphaScoreV518(c, row, qt, diRec, px, vwap, chg, hsl, _uc.ov05, _uc.distResPct, _uc.g60, sc.score) : null;
    const it = {
      code: c,
      name: getStockDisplayNameV51(c, row, qt, anc),
      ind: String(getStockDisplayIndV51(c, row, qt, anc) || "").replace(/（精准）|\(精准\)/g, "").trim(),
      row, qt, holdObj: h, hRec, adRec, kwRec, anRec, xsRec, sgRec, diRec, od, lineKey,
      px, prevC, chg, g60: _uc.g60,
      isHold: Boolean(h),
      cohort,
      trigTs: (hRec && hRec.lastTs) || 0,
      flowW: Number(qt.calDarkWan ?? (row.lw_3layer && row.lw_3layer.ap_wan) ?? 0),
      lineRank,
      hunterGradeRank: getHunterGradeRankV52(hRec),
      ov05: _uc.ov05,
      distRes: _uc.distResPct,
      resPx: _uc.resPx,
      res2Px: _uc.res2Px,
      distResAtr: _uc.distResAtr,
      res1Type: _uc.res1Type,
      isTrueVacuum: _uc.isTrueVacuum,
      isResonanceWall: _uc.isResonanceWall,
      dBreak: _uc.dBreak, dBreakGrade: _uc.dBreakGrade, dBreakIsIron: _uc.dBreakIsIron,
      sup1Px: _uc.sup1Px, supA: _uc.supA, b1Stop: _uc.b1Stop, falseStop: _uc.falseStop, qTag: _uc.qTag, qCn: _uc.qCn,
      effScoreV521: sc.score,
      isLightTrap: _uc.ov05 <= 15.0,
      darkAlpha: _da,
      darkAlphaScore: _da ? _da.total : -1,
      qualTier: uv.qualTier,
      hsl,
      uv,
      sc,
      poolTag: buildPoolTagsV556(c, row, adRec, kwRec, anRec, sgRec, diRec, hRec, lineKey, xsRec)
    };
    it.tierInfo = (typeof classifyUnifiedTierV52 === "function")
      ? classifyUnifiedTierV52(it, tierCtx)
      : { tier: 6, prioBucket: uv.canBuyNow ? 0 : 2, badge: uv.canBuyNow ? "🟢可买" : "⚪防守观望" };
    return it;
  });

  if (typeof comparePoolItemsV52 === "function") {
    items.sort((a, b) => comparePoolItemsV52(a, b, "ALL", "SMART"));
  }

  const buyableLines = [];
  const watchLines = [];
  const defenseLines = [];
  const holdLines = [];

  items.forEach((it) => {
    const c = it.code;
    const indStr = (it.ind && it.ind !== "A股" && it.ind !== "未知" && it.ind !== "待识别") ? it.ind : "";
    const chgStr = Number.isFinite(it.chg) ? `${it.chg >= 0 ? "+" : ""}${it.chg.toFixed(2)}%` : "";
    const metaBrief = [indStr, it.px > 0 ? `${it.px.toFixed(2)}元` : "", chgStr].filter(Boolean).join(" ");
    const pb = it.tierInfo ? it.tierInfo.prioBucket : 2;
    const rawBadge = String((it.tierInfo && it.tierInfo.badge) || "").replace(/\s+/g, " ").trim();

    if (it.isHold) {
      const hg = evalHoldingGuardV278(c, it.holdObj, it.qt, it.row);
      holdLines.push(`- **${it.name}(${c})** ｜ 成本 ${it.holdObj.hold_cost} ｜ 浮盈 ${hg.pnlPct >= 0 ? "+" : ""}${hg.pnlPct.toFixed(2)}% ｜ ${hg.badge}`);
      return;
    }

    if (pb === 0) {
      const rul = getEffectiveRulerForStock(c);
      const pxPlan = (rul && rul.stopPx) ? `止损 ${rul.stopPx} / 卖半 ${rul.halfPx || "--"}` : "按盘中纪律执行";
      buyableLines.push(`- **${it.name}(${c})** [${it.poolTag}] ｜ ${metaBrief} ｜ ${rawBadge || "可买"} · ${pxPlan}`);
    } else if (pb === 1) {
      watchLines.push(`- **${it.name}(${c})** [${it.poolTag}] ｜ ${metaBrief} ｜ ${rawBadge || "备选观察"}（等回踩/信号确认）`);
    } else {
      const isBlocked = rawBadge.includes("排雷") || rawBadge.includes("禁买") || rawBadge.includes("不买");
      const statusTag = isBlocked ? "⛔排雷不买" : "⚪防守观望";
      const briefReason = isBlocked ? "触发风控拦截，暂不买入" : "弱市防守观望，暂不买入";
      defenseLines.push(`- **${it.name}(${c})** [${it.poolTag} · ${statusTag}] ｜ ${metaBrief} ｜ ${briefReason}`);
    }
  });

  const totalCnt = buyableLines.length + watchLines.length + defenseLines.length;
  const phaseTagV5116 = sch.isPreOpenWorkday ? `盘前昨收(${sch.pickYmd.slice(5)})` : (sch.isAfterCloseOrOffDay ? `${sch.pickLabel}收盘` : `盘中实时 ${bj.hm}`);
  let titleStr = "";
  const sections = [];

  if (buyableLines.length === 0 && watchLines.length === 0 && defenseLines.length > 0) {
    titleStr = `🛡️ ${phaseTagV5116}选股战报(群${topic})：防守日建议空仓（全池${defenseLines.length}只均观望）`;
    sections.push(`### ${titleStr}`);
    sections.push(`> 生成时间：${bj.full} ｜ 口径：${phaseTagV5116}`);
    sections.push(`\n> ⚠️ **今日属于防守日，选股池 ${defenseLines.length} 只标的均处于防守观望或风控拦截区，建议空仓休息、管住手不买！**`);
    sections.push(`\n#### 🛡️ 今日选出名单 · 仅复盘观察不买入 (${defenseLines.length}只)`);
    sections.push(defenseLines.join("\n"));
  } else if (buyableLines.length === 0) {
    titleStr = `🟡 ${phaseTagV5116}选股战报(群${topic})：偏防守建议谨慎（观察${watchLines.length} / 防守${defenseLines.length}）`;
    sections.push(`### ${titleStr}`);
    sections.push(`> 生成时间：${bj.full} ｜ 口径：${phaseTagV5116}`);
    sections.push(`\n> ⚠️ **当前暂无直接可买主攻标的，整体偏防守，建议空仓等待或仅小仓观察。**`);
    if (watchLines.length) {
      sections.push(`\n#### ⭐ 备选观察 (${watchLines.length}只)`);
      sections.push(watchLines.join("\n"));
    }
    if (defenseLines.length) {
      sections.push(`\n#### 🛡️ 防守观望 / 排雷不买 (${defenseLines.length}只)`);
      sections.push(defenseLines.join("\n"));
    }
  } else {
    titleStr = `🟢 ${phaseTagV5116}选股战报(群${topic})：可买${buyableLines.length}只（观察${watchLines.length} / 防守${defenseLines.length}）`;
    sections.push(`### ${titleStr}`);
    sections.push(`> 生成时间：${bj.full} ｜ 口径：${phaseTagV5116}`);
    sections.push(`\n#### 🟢 优先可买主攻 (${buyableLines.length}只)`);
    sections.push(buyableLines.join("\n"));
    if (watchLines.length) {
      sections.push(`\n#### ⭐ 备选观察 (${watchLines.length}只)`);
      sections.push(watchLines.join("\n"));
    }
    if (defenseLines.length) {
      sections.push(`\n#### 🛡️ 防守观望 / 排雷不买 (${defenseLines.length}只)`);
      sections.push(defenseLines.join("\n"));
    }
  }

  if (holdLines.length) {
    sections.push(`\n#### 💼 实盘在持监控 (${holdLines.length}只)`);
    sections.push(holdLines.join("\n"));
  }

  const mdContent = sections.join("\n").replace(/https?:\/\/\S+/g, "");
  if (isAuto && totalCnt === 0 && holdLines.length === 0) return;
  const payload = {
    topic,
    channel: "pushplus_group",
    source: "stock_picker_topbar",
    title: titleStr,
    content: mdContent
  };
  try { localStorage.setItem("DWL_STOCK_PUSH_TOPIC_001_LAST", JSON.stringify({ ts: Date.now(), payload })); } catch (_) {}

  // 优先走 GitHub 云端安全中转推送（彻底隐藏本机IP与归属地）
  const hasGhRelay = (typeof getPat === "function" && Boolean(getPat()) && typeof ghReq === "function");
  if (hasGhRelay) {
    ghReq("actions/workflows/push_pool_wechat.yml/dispatches", "POST", {
      ref: "main",
      inputs: { topic, title: payload.title, content: mdContent }
    }).then(() => {
      if (!isAuto && typeof showToast === "function") showToast(`☁️ 已通过云端安全代发至群组 ${topic}(${totalCnt}只，不暴露本机归属地)，约10秒送达`, "success", 3600);
    }).catch(() => {
      const tokFb = (localStorage.getItem(KEY_PP_TOKEN_V453) || localStorage.getItem("DWL_PUSHPLUS_TOKEN") || localStorage.getItem("PUSHPLUS_TOKEN") || "").trim();
      if (tokFb && typeof fetch === "function") {
        const firstTok = tokFb.split(/[,;\s]+/)[0];
        fetch("https://www.pushplus.plus/send", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ token: firstTok, topic, title: payload.title, content: mdContent, template: "markdown" })
        }).then(r => r.json()).then(d => {
          if (!isAuto && typeof showToast === "function") showToast(d && d.code === 200 ? `✅ 已推送至群组 ${topic}(${totalCnt}只)` : `PushPlus返回:${(d && d.msg) || "失败"}`, d && d.code === 200 ? "success" : "warn", 3200);
        }).catch(() => {});
      } else if (!isAuto && typeof showToast === "function") {
        showToast("⚠️ 云端中转触发失败，请检查 GitHub 钥匙权限", "warn", 3200);
      }
    });
    return;
  }

  const tok = (localStorage.getItem(KEY_PP_TOKEN_V453) || localStorage.getItem("DWL_PUSHPLUS_TOKEN") || localStorage.getItem("PUSHPLUS_TOKEN") || "").trim();
  if (tok && typeof fetch === "function") {
    const firstTok = tok.split(/[,;\s]+/)[0];
    fetch("https://www.pushplus.plus/send", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token: firstTok, topic, title: payload.title, content: mdContent, template: "markdown" })
    }).then(r => r.json()).then(d => {
      if (!isAuto && typeof showToast === "function") showToast(d && d.code === 200 ? `✅ 已推送至群组 ${topic}(${totalCnt}只)` : `PushPlus返回:${(d && d.msg) || "失败"}`, d && d.code === 200 ? "success" : "warn", 3200);
    }).catch(() => {});
  } else {
    if (isAuto) return;
    if (typeof openWechatPushQuickModalV49 === "function") {
      try { openWechatPushQuickModalV49(payload); } catch (_) { openWechatPushQuickModalV49(); }
    }
    if (typeof showToast === "function") showToast("⚠️ 请先绑定 GitHub 钥匙（云端安全发，不露归属地）或填写 PushPlus Token", "warn", 3200);
    return;
  }
  if (!isAuto && typeof showToast === "function") showToast(`📤 已发送群组 ${topic} 战报(${totalCnt}只)`, "info", 2600);
}
function maybeAutoPushNextDayPoolV50() {
  if (!isWechatPushMasterEnabledV49() || !isWechatCatEnabledV49("NEXT_DAY_T0_POOL")) return;
  const bj = getBjNow();
  if (!isCnTradingDayV51(bj.ymd)) return;
  if (bj.hm < "15:10" || bj.hm > "21:30") return;
  const sch = getPickAndPrepScheduleV51(bj);
  const key = `DWL_V50_T0_AUTOPUSH_${sch.pickYmd}`;
  try {
    if (localStorage.getItem(key) === "1") return;
  } catch (_) {}
  const rows = (window.STATE && Array.isArray(window.STATE.rows)) ? window.STATE.rows : [];
  const hasT0 = rows.some(r => r && r.code && detectCohortV49(r) === "T0_NEXT");
  if (!hasT0) return;
  try { localStorage.setItem(key, "1"); } catch (_) {}
  pushStockPoolToTopic001V49(true);
}
setTimeout(handleIncomingViewRouteV49, 80);

/* ==================== V56.0 Gemini 实时公告新闻排雷 × 硬催化 × 一键问 Gemini 引擎 ==================== */
const GEMINI_LOCAL_KEY_LS_V56 = "dwl_v56_local_gemini_api_key";

function getGeminiIntelForCodeV56(code) {
  const c = normalizeCode6(code);
  if (!c) return null;
  if (V49.geminiIntelMap && V49.geminiIntelMap[c]) return V49.geminiIntelMap[c];
  if (STATE && STATE.gemini_intel_map && STATE.gemini_intel_map[c]) return STATE.gemini_intel_map[c];
  const r = findRowByCodeV49(c);
  if (r && r.gemini_intel) return r.gemini_intel;
  if (V49.antiNukeLongLegMap && V49.antiNukeLongLegMap[c] && V49.antiNukeLongLegMap[c].gemini_intel) return V49.antiNukeLongLegMap[c].gemini_intel;
  if (V49.auctionDualMap && V49.auctionDualMap[c] && V49.auctionDualMap[c].gemini_intel) return V49.auctionDualMap[c].gemini_intel;
  if (V49.kwResonanceMap && V49.kwResonanceMap[c] && V49.kwResonanceMap[c].gemini_intel) return V49.kwResonanceMap[c].gemini_intel;
  if (V49.xushiTailMap && V49.xushiTailMap[c] && V49.xushiTailMap[c].gemini_intel) return V49.xushiTailMap[c].gemini_intel;
  return null;
}

async function loadGeminiNewsIntelJsonV56(force = false) {
  try {
    V49.geminiIntelMap = V49.geminiIntelMap || {};
    if (STATE && STATE.gemini_intel_map && typeof STATE.gemini_intel_map === "object") {
      Object.assign(V49.geminiIntelMap, STATE.gemini_intel_map);
    }
    const resp = await fetchWithTimeoutV5124(`./gemini_news_intel.json?_=${Date.now()}`, { cache: "no-store" }, 4500);
    if (resp && resp.ok) {
      const data = await resp.json();
      if (data && data.items && typeof data.items === "object") {
        Object.assign(V49.geminiIntelMap, data.items);
        V49.geminiIntelMeta = { updated_at: data.updated_at || "", model: data.model || "", mode: data.mode || "", search_grounded: Boolean(data.search_grounded) };
        if (STATE) STATE.gemini_intel_map = Object.assign({}, STATE.gemini_intel_map || {}, data.items);
      }
    }
    if (typeof renderLeftPoolCardsV49 === "function") renderLeftPoolCardsV49(false);
    if (V49.focusCode && typeof renderDetailGeminiIntelBoxV56 === "function") renderDetailGeminiIntelBoxV56(V49.focusCode);
  } catch (_) {}
}

function buildGeminiIntelCardStripV56(code) {
  const g = getGeminiIntelForCodeV56(code);
  if (!g || !g.verdict) return "";
  const v = String(g.verdict);
  let bg = "rgba(148,163,184,0.08)", bd = "rgba(148,163,184,0.32)", tc = "#cbd5e1";
  if (v === "RED_BLACK_SWAN") {
    bg = "rgba(239,68,68,0.16)"; bd = "rgba(239,68,68,0.62)"; tc = "#fca5a5";
  } else if (v === "YELLOW_CAUTION") {
    bg = "rgba(245,158,11,0.14)"; bd = "rgba(245,158,11,0.52)"; tc = "#fde68a";
  } else if (v === "GOLD_CATALYST") {
    bg = "rgba(16,185,129,0.15)"; bd = "rgba(52,211,153,0.58)"; tc = "#6ee7b7";
  } else {
    bg = "rgba(99,102,241,0.10)"; bd = "rgba(99,102,241,0.34)"; tc = "#c7d2fe";
  }
  const srcTag = g.source_mode === "gemini_api"
    ? `🤖 Gemini${g.search_grounded ? "·联网" : ""}`
    : "🤖 公告排雷";
  const ts = g.analyzed_at ? ` · ${String(g.analyzed_at).slice(5, 16)}` : "";
  const hintLine = (v !== "NEUTRAL" && g.action_hint) ? `<div style="margin-top:2px;font-size:10.4px;color:var(--txt-3);">👉 ${esc(g.action_hint)}</div>` : "";
  return `<div style="margin-top:6px;padding:6px 8px;border-radius:7px;background:${bg};border:1px solid ${bd};font-size:11px;color:var(--txt-2);line-height:1.48;text-align:left;">
    <div style="display:flex;align-items:center;justify-content:space-between;gap:6px;flex-wrap:wrap;">
      <b style="color:${tc};">${esc(g.badge || "🤖AI资讯体检")}</b>
      <span style="font-size:10px;color:var(--txt-3);">${srcTag}${esc(ts)}</span>
    </div>
    ${(g.theme_core || (g.catalyst_stage && g.catalyst_stage !== "无")) ? `<div style="margin-top:2px;display:flex;gap:4px;flex-wrap:wrap;">${g.theme_core ? `<span style="padding:0 5px;border-radius:4px;font-size:9.8px;font-weight:800;background:rgba(248,207,92,0.14);color:#fde68a;border:1px solid rgba(248,207,92,0.38);">${esc(g.theme_core)}</span>` : ""}${(g.catalyst_stage && g.catalyst_stage !== "无") ? `<span style="padding:0 5px;border-radius:4px;font-size:9.8px;font-weight:800;background:${g.catalyst_stage === "见光死预警" ? "rgba(239,68,68,0.16);color:#fca5a5;border:1px solid rgba(239,68,68,0.45)" : "rgba(16,185,129,0.16);color:#6ee7b7;border:1px solid rgba(16,185,129,0.45)"};">${esc(g.catalyst_stage)}</span>` : ""}</div>` : ""}
    <div style="margin-top:2px;">${esc(g.summary || "")}</div>
    ${hintLine}
  </div>`;
}

function renderDetailGeminiIntelBoxV56(code) {
  const box = document.getElementById("rdGeminiIntelBoxV56");
  if (!box) return;
  const c = normalizeCode6(code);
  const g = getGeminiIntelForCodeV56(c);
  const hasLocalKey = Boolean((() => { try { return localStorage.getItem(GEMINI_LOCAL_KEY_LS_V56); } catch (_) { return ""; } })());
  if (!g) {
    box.innerHTML = `<div style="padding:9px 11px;border-radius:10px;background:rgba(99,102,241,0.08);border:1px solid rgba(99,102,241,0.34);font-size:11.4px;color:#cbd5e1;display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;">
      <span>🤖 <b>Gemini 实时公告新闻排雷</b>：该股暂未纳入今日云端批次缓存</span>
      <span style="display:flex;gap:5px;flex-wrap:wrap;">
        <button type="button" class="pill-btn" style="border-color:rgba(99,102,241,0.6);color:#c7d2fe;" onclick="copyStockForGeminiV56(event,'${c}')">📋 复制问手机Gemini</button>
        <button type="button" class="pill-btn gold-act" onclick="liveRescanStockWithGeminiV56('${c}')">${hasLocalKey ? "⚡ 现场调Gemini分析" : "🔄 同步云端AI结果"}</button>
      </span>
    </div>`;
    return;
  }
  const v = String(g.verdict || "NEUTRAL");
  let bg = "rgba(99,102,241,0.10)", bd = "rgba(99,102,241,0.40)", tc = "#c7d2fe";
  if (v === "RED_BLACK_SWAN") { bg = "rgba(239,68,68,0.16)"; bd = "rgba(239,68,68,0.65)"; tc = "#fca5a5"; }
  else if (v === "YELLOW_CAUTION") { bg = "rgba(245,158,11,0.14)"; bd = "rgba(245,158,11,0.52)"; tc = "#fde68a"; }
  else if (v === "GOLD_CATALYST") { bg = "rgba(16,185,129,0.15)"; bd = "rgba(52,211,153,0.58)"; tc = "#6ee7b7"; }
  const risksHtml = (Array.isArray(g.risks) && g.risks.length)
    ? `<div style="margin-top:4px;color:#fca5a5;">⚠️ <b>风险核查</b>：${g.risks.map(x => esc(x)).join(" ｜ ")}</div>` : "";
  const catsHtml = (Array.isArray(g.catalysts) && g.catalysts.length)
    ? `<div style="margin-top:4px;color:#6ee7b7;">🔥 <b>利好催化</b>：${g.catalysts.map(x => esc(x)).join(" ｜ ")}</div>` : "";
  const anns = Array.isArray(g.announcements) ? g.announcements.slice(0, 4) : [];
  const news = Array.isArray(g.news) ? g.news.slice(0, 3) : [];
  const rawDetailsHtml = (anns.length || news.length)
    ? `<details style="margin-top:6px;font-size:10.8px;color:var(--txt-3);">
        <summary style="cursor:pointer;color:var(--txt-2);font-weight:700;">📄 展开原文依据（近期公告 ${anns.length} 条 · 个股新闻 ${news.length} 条 ▾）</summary>
        <div style="margin-top:4px;padding-left:6px;border-left:2px solid rgba(148,163,184,0.28);line-height:1.58;">
          ${anns.map(a => `<div>[公告 ${esc(a.date || "")}] ${esc(a.title || "")}</div>`).join("")}
          ${news.map(n => `<div>[资讯 ${esc(String(n.date || "").slice(5, 16))}] ${esc(n.title || "")}${n.media ? ` (${esc(n.media)})` : ""}</div>`).join("")}
        </div>
      </details>` : "";
  box.innerHTML = `<div style="padding:10px 12px;border-radius:10px;background:${bg};border:1px solid ${bd};font-size:11.6px;line-height:1.62;color:#e2e8f0;">
    <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;margin-bottom:4px;">
      <span style="font-weight:900;color:${tc};">🤖 Gemini 实时公告新闻研判 · ${esc(g.badge || "")}</span>
      <span style="font-size:10.4px;color:var(--txt-3);">${esc(g.model || "Gemini")}${g.search_grounded ? " · 已联网" : ""} · ${esc(g.analyzed_at || "")}</span>
    </div>
    <div><b>结论</b>：${esc(g.summary || "")}</div>
    ${risksHtml}
    ${catsHtml}
    ${g.action_hint ? `<div style="margin-top:3px;color:#fde68a;">👉 <b>实战提示</b>：${esc(g.action_hint)}</div>` : ""}
    ${rawDetailsHtml}
    <div style="margin-top:7px;display:flex;gap:6px;flex-wrap:wrap;">
      <button type="button" class="pill-btn" style="border-color:rgba(99,102,241,0.62);color:#c7d2fe;background:rgba(99,102,241,0.16);" onclick="copyStockForGeminiV56(event,'${c}')">📋 复制喂给手机Gemini深析</button>
      <button type="button" class="pill-btn gold-act" onclick="liveRescanStockWithGeminiV56('${c}')">${hasLocalKey ? "⚡ 现场直连Gemini重扫" : "🔄 同步最新AI研判"}</button>
    </div>
  </div>`;
}

function buildGeminiPromptForStockV56(code) {
  const c = normalizeCode6(code);
  const row = findRowByCodeV49(c) || {};
  const qt = (V49.liveQt && V49.liveQt[c]) || {};
  const an = (V49.antiNukeLongLegMap && V49.antiNukeLongLegMap[c]) || null;
  const ad = (V49.auctionDualMap && V49.auctionDualMap[c]) || null;
  const kw = (V49.kwResonanceMap && V49.kwResonanceMap[c]) || null;
  const xs = (V49.xushiTailMap && V49.xushiTailMap[c]) || null;
  const g = getGeminiIntelForCodeV56(c);
  const nm = qt.name || row.name || (an && an.name) || (ad && ad.name) || (kw && kw.name) || (xs && xs.name) || c;
  const ind = row.real_industry || row.hy_name || (an && an.ind) || (ad && ad.ind) || (kw && kw.ind) || (xs && xs.ind) || "A股";
  const px = Number(qt.price || row.price || (an && an.price) || (ad && ad.price) || (kw && kw.price) || (xs && xs.price) || 0);
  const pools = [];
  if (kw) pools.push(`关键词共振(买带${kw.buy_band || "-5%~-1.5%"})`);
  if (an) pools.push(`${an.track_key === "LL_LONG_LEG" || an.track_key === "DW_BOTH" ? "低吸大长腿" : "急跌反核"}(买带${an.buy_band || ""})`);
  if (xs) pools.push(`14:50尾盘蓄势(${xs.track_label || "3模式"} · 📌T+1未大涨不破底拿至T+2)`);
  if (ad) pools.push(`竞价双核(买带${ad.buy_band || ""})`);
  if (row.four_lines && Array.isArray(row.four_lines.hits) && row.four_lines.hits.length) pools.push(row.four_lines.hits.join("/"));
  const dbVal = Number((an && an.d_break) ?? (ad && ad.d_break) ?? (kw && kw.d_break) ?? row.d_break ?? 0);
  const annsTxt = (g && Array.isArray(g.announcements) && g.announcements.length)
    ? g.announcements.slice(0, 4).map(a => `${a.date} ${a.title}`).join("；")
    : "暂未抓到近端公告，请联网帮我查最新公告";
  return [
    `请帮我联网深度核查 A 股【${nm} (${c}) · ${ind}】的最新公告、突发新闻、板块主线和潜在黑天鹅：`,
    `- 所属策略池：${pools.join(" + ") || "个股诊股"} ｜ 最新价：${px > 0 ? px.toFixed(2) : "--"}元 ｜ 筹码Db：${dbVal > 0 ? dbVal.toFixed(2) + "天" : "--"}`,
    `- 系统已抓取的近端公告：${annsTxt}`,
    g ? `- 系统当前AI初评：${g.badge}（${g.summary}）` : "",
    `请用大白话分 3 点回答：① 有没有真黑天鹅（退市/净资产为负/立案/大额减持/业绩暴雷，注意区分澄清公告）？② 有没有真催化/主线大肉逻辑？③ 结合我们 V56.3 规则，明日 09:25 竞价最该盯什么？`
  ].filter(Boolean).join("\n");
}

function _copyPromptCleanV56(txt, label) {
  const s = String(txt || "");
  if (!s) return;
  const okMsg = `✅ 已复制【${label}】，直接切到手机 Gemini 粘贴发送即可`;
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(s).then(() => showToast(okMsg, "ok", 2800)).catch(() => copyText(s, label));
  } else {
    copyText(s, label);
  }
}

function copyStockForGeminiV56(ev, code) {
  if (ev && ev.stopPropagation) ev.stopPropagation();
  const txt = buildGeminiPromptForStockV56(code);
  _copyPromptCleanV56(txt, `${code} 深度分析提示词`);
}

function copyAllPoolForGeminiV56() {
  const codes = filterCodesByActiveCabinV49(V49.masterPool, V49.subCond, V49.threeLineCohort);
  if (!codes.length) {
    showToast("当前池为空，暂无可复制的股票", "warn", 2000);
    return;
  }
  const lines = [
    `请帮我联网批量核查以下 ${Math.min(codes.length, 15)} 只 A 股备战标的的【近7天官方公告 + 昨夜今晨突发新闻 + 黑天鹅排雷 + 硬催化排序】（按《选股器_AI同步手册（最新）》纪律，不乱删高胜率量化票，只做避雷与大肉催化分级）：`,
    ""
  ];
  codes.slice(0, 15).forEach((c, i) => {
    const g = getGeminiIntelForCodeV56(c);
    const nm = getStockDisplayNameV51(c);
    const ind = getStockDisplayIndV51(c);
    const gStr = g ? ` ｜ 系统初评:${g.badge}(${g.summary})` : "";
    lines.push(`${i + 1}. ${nm}(${c} · ${ind})${gStr}`);
  });
  lines.push("", "请按【🔴坚决避开的硬雷 / 🔥最有硬催化的前3只 / 🟡需结合09:25承接观察 / ⚪无重大消息】四档极简输出。");
  _copyPromptCleanV56(lines.join("\n"), `当前池 ${Math.min(codes.length, 15)} 只股票批量排雷提示词`);
}

function saveLocalGeminiKeyV56() {
  const inp = document.getElementById("cfgGeminiKeyInpV56");
  const k = String((inp && inp.value) || "").trim();
  if (!k) { showToast("请输入 Gemini API Key", "warn", 2000); return; }
  setVaultSecretV568(GEMINI_LOCAL_KEY_LS_V56, k);
  if (inp) inp.value = "";
  const st = document.getElementById("cfgGeminiKeyStatV56");
  if (st) st.innerHTML = `<span style="color:#6ee7b7;">✅ 已在本机三重永久保存（Cookie+localStorage+IDB，不上传云端），详情页已解锁「⚡现场直连Gemini重扫」。</span>`;
  showToast("✅ 本机 Gemini API Key 已三重永久保存", "ok", 2200);
}

function clearLocalGeminiKeyV56() {
  setVaultSecretV568(GEMINI_LOCAL_KEY_LS_V56, "");
  const st = document.getElementById("cfgGeminiKeyStatV56");
  if (st) st.textContent = "已清空本机保存的 Gemini API Key（不影响云端 GitHub 定时自动分析）。";
  showToast("已清空本机 Gemini Key", "info", 1800);
}

async function liveRescanStockWithGeminiV56(code) {
  const c = normalizeCode6(code);
  let localKey = getVaultSecretV568(GEMINI_LOCAL_KEY_LS_V56);
  if (!localKey) {
    await loadGeminiNewsIntelJsonV56(true);
    showToast("🔄 已拉取云端最新 Gemini 研判（如需手机端单股现场直连，可在 ⚙️设置 中选填本机 Key）", "info", 3200);
    return;
  }
  const box = document.getElementById("rdGeminiIntelBoxV56");
  if (box) box.innerHTML = `<div style="padding:10px;border-radius:10px;background:rgba(99,102,241,0.12);border:1px solid rgba(99,102,241,0.45);font-size:11.6px;color:#c7d2fe;">⏳ 正在直连 Gemini 联网检索【${esc(getStockDisplayNameV51(c))}(${c})】最新公告与突发新闻…</div>`;
  try {
    const nm = getStockDisplayNameV51(c);
    const ind = getStockDisplayIndV51(c);
    const schema = {
      type: "object",
      properties: {
        verdict: { type: "string", enum: ["RED_BLACK_SWAN", "YELLOW_CAUTION", "NEUTRAL", "GOLD_CATALYST"] }, theme_core: { type: "string", enum: ["真主线", "分支", "杂毛"] }, catalyst_stage: { type: "string", enum: ["新催化", "见光死预警", "无"] },
        badge: { type: "string" },
        summary: { type: "string" },
        risks: { type: "array", items: { type: "string" } },
        catalysts: { type: "array", items: { type: "string" } },
        action_hint: { type: "string" }
      },
      required: ["verdict", "badge", "theme_core", "catalyst_stage", "summary", "risks", "catalysts", "action_hint"]
    };
    const oldG = getGeminiIntelForCodeV56(c) || {};
    const annsSeed = (oldG && Array.isArray(oldG.announcements)) ? oldG.announcements.slice(0, 5) : [];
    const newsSeed = (oldG && Array.isArray(oldG.news)) ? oldG.news.slice(0, 4) : [];
    const attempts = [
      { model: "gemini-helium", tools: [{ type: "google_search" }] }, { model: "gemini-3.5-flash-lite", tools: [{ type: "google_search" }] },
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
        system_instruction: "你是A股主板超短线风控排雷官。结合当日主线梯队、给定公告与最新信息核查减持/解禁/立案/净资产为负/业绩预亏/异动及硬催化，严格区分否定澄清与真雷，绝不编造，大白话中文仅输出合法JSON。",
        input: (() => { const sm = (STATE && (STATE.sector_zt_map || (STATE.market_breadth && STATE.market_breadth.sector_zt_map))) || {}; const hs = Object.entries(sm).map(([k, v]) => [k, Number(v || 0)]).filter(([, v]) => v > 0).sort((a, b) => b[1] - a[1]).slice(0, 6).map(([k, v]) => `${k}(${v}板)`); const sz = Number(sm[ind] || 0); return `当前时间：${getBjNow().ymd} ${getBjNow().hm}。当日涨停主线=${hs.join("、") || "常规"}；本股行业=${ind}(同业涨停${sz}家)。请研判 A股 ${nm}(${c})：公告=${JSON.stringify(annsSeed)} 新闻=${JSON.stringify(newsSeed)}。仅输出JSON对象：{"verdict":"RED_BLACK_SWAN|YELLOW_CAUTION|NEUTRAL|GOLD_CATALYST","badge":"带emoji短标签","theme_core":"真主线|分支|杂毛","catalyst_stage":"新催化|见光死预警|无","summary":"20-56字研判","risks":[],"catalysts":[],"action_hint":"≤28字建议"}。`; })(),
        ...(att.tools ? { tools: att.tools } : { response_format: { type: "text", mime_type: "application/json", schema } })
      };
      // V56.1: google_search 与 response_format.schema 已互斥分离，防止 Interactions API 400 冲突
      const resp = await fetch("https://generativelanguage.googleapis.com/v1/interactions", {
        method: "POST",
        headers: { "Content-Type": "application/json", "x-goog-api-key": localKey },
        body: JSON.stringify(payload)
      });
      if (resp.ok) {
        j = await resp.json();
        usedModel = att.model;
        usedSearch = Boolean(att.tools);
        break;
      }
      lastStatus = resp.status;
      if (resp.status === 401 || resp.status === 403) break; if (resp.status === 429 || resp.status === 503) { await new Promise((r) => setTimeout(r, 1500)); const resp2 = await fetch("https://generativelanguage.googleapis.com/v1/interactions", { method: "POST", headers: { "Content-Type": "application/json", "x-goog-api-key": localKey }, body: JSON.stringify(payload) }); if (resp2.ok) { j = await resp2.json(); usedModel = att.model; break; } lastStatus = resp2.status; if (resp2.status === 401 || resp2.status === 403) break; }
    }
    if (!j) throw new Error(`HTTP ${lastStatus || 500}`);
    let txt = "";
    for (const st of (j.steps || [])) {
      if (st && st.type === "model_output") {
        for (const p of (st.content || [])) { if (p && p.type === "text" && p.text) txt += p.text; }
      }
    }
    usedSearch = Boolean(j.grounding_metadata || (j.steps || []).some((st) => st && (st.type === "google_search_call" || st.type === "google_search_result" || st.grounding_metadata || (st.type === "model_output" && (st.content || []).some((p) => p && (p.annotations || p.url_citation)))))); if (!txt && j.output_text) txt = String(j.output_text); const cleanedTxt = String(txt || "").replace(/^```(?:json)?\s*|\s*```$/g, "").trim(); let parsed = null; try { parsed = JSON.parse(cleanedTxt); } catch (_) { const jm = cleanedTxt.match(/\{[\s\S]*\}/); if (jm) parsed = JSON.parse(jm[0]); } if (!parsed || typeof parsed !== "object") throw new Error("返回JSON格式无效");
    const merged = Object.assign({}, oldG, parsed, {
      code: c, name: nm, source_mode: "gemini_api", search_grounded: usedSearch,
      model: usedModel, analyzed_at: `${getBjNow().ymd} ${getBjNow().hm}`
    });
    V49.geminiIntelMap = V49.geminiIntelMap || {};
    V49.geminiIntelMap[c] = merged;
    renderDetailGeminiIntelBoxV56(c);
    if (typeof renderLeftPoolCardsV49 === "function") renderLeftPoolCardsV49(false);
    showToast(`✅ 【${nm}】Gemini 现场联网排雷完成：${merged.badge}`, "ok", 2800);
  } catch (e) {
    renderDetailGeminiIntelBoxV56(c);
    showToast(`⚠️ 现场直连失败(${esc(e.message)})，可点「复制问手机Gemini」`, "err", 3200);
  }
}


/* ==================== V56.4 持仓全入口录入（任意代码/名称+现价+买入日期）与一键删除/平仓闭环 ==================== */
async function resolveStockInputForHoldV564(rawText) {
  const raw = String(rawText || "").trim();
  if (!raw) return null;
  const m6 = raw.match(/(\d{6})/);
  if (m6) {
    const c = m6[1];
    const qt = V49.liveQt[c] || {};
    const row = findRowByCodeV49(c) || {};
    const anc = ANCHOR_MAP[c] || {};
    return { code: c, name: getStockDisplayNameV51(c, row, qt, anc) };
  }
  const hitLocal = (typeof SEARCH_DICT !== "undefined" && Array.isArray(SEARCH_DICT))
    ? SEARCH_DICT.find(x => x && (x.name === raw || x.code === raw || (x.name && x.name.includes(raw))))
    : null;
  if (hitLocal && hitLocal.code) {
    return { code: normalizeCode6(hitLocal.code), name: hitLocal.name || hitLocal.code };
  }
  try {
    const cb = "_dwlHoldSugCb" + Math.floor(Math.random() * 1e6);
    const remoteHit = await new Promise((resolve) => {
      window[cb] = (res) => {
        const arr = (res && res.QuotationCodeTable && res.QuotationCodeTable.Data) || [];
        const hit = arr.find(x => x && /^\d{6}$/.test(String(x.Code || "")));
        delete window[cb];
        resolve(hit ? { code: String(hit.Code), name: String(hit.Name || hit.Code) } : null);
      };
      loadJsonpScript(`https://searchapi.eastmoney.com/api/suggest/get?input=${encodeURIComponent(raw)}&type=14&token=D43BF722C8E33BDC906FB84D85E326E8&count=5&cb=${cb}`, 1800).catch(() => resolve(null));
    });
    if (remoteHit && remoteHit.code) return remoteHit;
  } catch (_) {}
  return null;
}

function _syncHoldModalExistUiV564(c, hasHold) {
  const delBtn = document.getElementById("btnHoldDeleteMistake");
  const closeHdr = document.getElementById("holdCloseSectionHdr");
  if (delBtn) delBtn.style.display = hasHold ? "inline-flex" : "none";
  if (closeHdr && closeHdr.parentElement) closeHdr.parentElement.style.display = hasHold ? "block" : "none";
}

function openAddHoldingModalV564(ev) {
  if (ev && typeof ev.stopPropagation === "function") ev.stopPropagation();
  const bj = getBjNow();
  V49._holdModalCode = "";
  const titleEl = document.getElementById("holdModalTitle");
  if (titleEl) titleEl.textContent = "➕ 新增实盘持仓（输入任意股票代码或名称）";
  const stkInp = document.getElementById("holdStockInput");
  if (stkInp) { stkInp.value = ""; stkInp.readOnly = false; }
  const hintEl = document.getElementById("holdStockResolvedHint");
  if (hintEl) {
    hintEl.style.color = "var(--txt-3)";
    hintEl.textContent = "输入 6 位代码或股票名称后点「🔍查现价」自动填入名称与现价，也可直接填成本保存";
  }
  const costInp = document.getElementById("holdCostInp");
  if (costInp) costInp.value = "";
  const dtInp = document.getElementById("holdDateInp");
  if (dtInp) dtInp.value = bj.ymd;
  const trSel = document.getElementById("holdExitTrackSel");
  if (trSel) trSel.value = "SW3_MA5_H35";
  const hfInp = document.getElementById("holdHalfPxInp");
  if (hfInp) hfInp.value = "";
  const pkInp = document.getElementById("holdPeakPxInp");
  if (pkInp) pkInp.value = "";
  const tsChk = document.getElementById("holdIsTestChk");
  if (tsChk) tsChk.checked = false;
  const spInp = document.getElementById("holdSellPxInp");
  if (spInp) spInp.value = "";
  const snInp = document.getElementById("holdSellNoteInp");
  if (snInp) snInp.value = "";
  _syncHoldModalExistUiV564("", false);
  openModal("holdEditModal");
  setTimeout(() => { if (stkInp) stkInp.focus(); }, 60);
}

async function lookupHoldModalStockV564() {
  const stkInp = document.getElementById("holdStockInput");
  const hintEl = document.getElementById("holdStockResolvedHint");
  const raw = stkInp ? stkInp.value.trim() : "";
  if (!raw) return showToast("⚠️ 请输入 6 位股票代码或名称", "warn", 1800);
  if (hintEl) { hintEl.style.color = "var(--gold)"; hintEl.textContent = "⏳ 正在识别股票并拉取最新实时行情…"; }
  const hit = await resolveStockInputForHoldV564(raw);
  if (!hit || !hit.code) {
    if (hintEl) { hintEl.style.color = "#fca5a5"; hintEl.textContent = `⚠️ 未识别到「${raw}」，请检查 6 位代码或中文名称`; }
    return showToast(`⚠️ 未识别到股票：${esc(raw)}`, "warn", 2200);
  }
  const c = hit.code;
  V49._holdModalCode = c;
  let nm = hit.name || c;
  let curPx = Number((V49.liveQt[c] && V49.liveQt[c].price) || (ANCHOR_MAP[c] && ANCHOR_MAP[c].c) || 0);
  try {
    const l1 = await fetchTencentL1Batch([c]);
    if (l1 && l1[c]) {
      mergeFourSourceQuoteV49(c, l1[c], null);
      if (l1[c].name) nm = l1[c].name;
      if (l1[c].price > 0) curPx = Number(l1[c].price);
    }
  } catch (_) {}
  const existH = (V49.holdingsMap[c] && !V49.holdingsMap[c].sold) ? V49.holdingsMap[c] : null;
  if (stkInp) stkInp.value = `${nm} (${c})`;
  const titleEl = document.getElementById("holdModalTitle");
  if (titleEl) titleEl.textContent = existH ? `💼 ${nm} (${c}) · 改成本 / 删除 / 平仓` : `➕ 记持仓 · ${nm} (${c})`;
  const costInp = document.getElementById("holdCostInp");
  if (costInp) {
    if (existH) costInp.value = existH.hold_cost;
    else if (!costInp.value && curPx > 0) costInp.value = curPx.toFixed(2);
  }
  const dtInp = document.getElementById("holdDateInp");
  if (dtInp && existH && existH.hold_date) dtInp.value = String(existH.hold_date).slice(0, 10);
  const pkInp = document.getElementById("holdPeakPxInp");
  if (pkInp) pkInp.value = existH ? (existH.hold_peak || curPx || "") : (curPx > 0 ? curPx.toFixed(2) : "");
  const spInp = document.getElementById("holdSellPxInp");
  if (spInp && curPx > 0) spInp.value = curPx.toFixed(2);
  _syncHoldModalExistUiV564(c, Boolean(existH));
  if (hintEl) {
    hintEl.style.color = "#6ee7b7";
    hintEl.textContent = `✅ 已定位：${nm} (${c}) ｜ 最新现价 ${curPx > 0 ? curPx.toFixed(2) + "元" : "--"}${existH ? " ｜ 当前已在持仓中，可改成本、平仓或删除" : " ｜ 请核对买入成本价后点击下方保存"}`;
  }
  if (costInp) { costInp.focus(); costInp.select(); }
}

function openHoldSellQuickForCodeV564(ev, code) {
  if (ev && typeof ev.stopPropagation === "function") ev.stopPropagation();
  openHoldEditModalForCurrent(code);
  setTimeout(() => {
    const inp = document.getElementById("holdSellPxInp");
    if (inp) { inp.focus(); inp.select(); }
  }, 80);
}

function deleteHoldingDirectlyV564(ev, optCode, fromLedger = false) {
  if (ev && typeof ev.stopPropagation === "function") ev.stopPropagation();
  const c = normalizeCode6(optCode || V49._holdModalCode || V49.focusCode);
  const h = c && V49.holdingsMap[c];
  if (!c || !h || h.sold) {
    closeModal("holdEditModal");
    return showToast("该股当前不在实盘持仓中", "warn", 1800);
  }
  const nm = h.name || getStockDisplayNameV51(c);
  if (!window.confirm(`确认删除持仓【${nm} (${c})，成本 ${h.hold_cost} 元】吗？\n（直接删除不计入交割胜率；如需记入交割账本请点「平仓」）`)) {
    return;
  }
  const bj = getBjNow();
  V49.soldTombs[c] = Date.now();
  delete V49.holdingsMap[c];
  const row = findRowByCodeV49(c);
  if (row) { row.hold_cost = null; }
  if (V49.focusCode === c && V49.masterPool === "HOLD") V49.focusCode = "";
  if (typeof _holdAlertMemo === "object" && _holdAlertMemo) delete _holdAlertMemo[c];
  if (V49.holdLossPierceMap) delete V49.holdLossPierceMap[c];
  if (Array.isArray(V49.alertStream)) {
    V49.alertStream = V49.alertStream.filter(it => !(it && normalizeCode6(it.code) === c && (it.level === "urgent" || String(it.tag || "").includes("持仓") || String(it.tag || "").includes("止损") || String(it.tag || "").includes("卖") || String(it.tag || "").includes("逃顶"))));
    try { localStorage.setItem(`DWL_V49_ALERT_STREAM_${bj.ymd}`, JSON.stringify(V49.alertStream)); } catch (_) {}
  }
  persistLocalHoldingsAndLedgerV49();
  closeModal("holdEditModal");
  renderAllV49();
  if (fromLedger && typeof renderLedgerDrawerBodyV49 === "function") renderLedgerDrawerBodyV49();
  const _hasPatClr = Boolean(getPat() && REPO && REPO.indexOf("/") !== -1);
  showToast(`🗑️ 已删除持仓 ${esc(nm)}(${c})${_hasPatClr ? "，已同步云端" : "（本机已移除；设置绑定钥匙可同步云端）"}`, "info", 3000);
  if (_hasPatClr) atomicPushThreeLedgersToGithubV49(`chore(hold): 删除持仓 ${c}`);
}

openHoldEditModalForCurrent = function (optCode) {
  const c = normalizeCode6(optCode || V49.focusCode);
  if (!c) return openAddHoldingModalV564();
  V49.focusCode = c;
  V49._holdModalCode = c;
  const qt = V49.liveQt[c] || {};
  const row = findRowByCodeV49(c) || {};
  const anc = ANCHOR_MAP[c] || {};
  const nm = getStockDisplayNameV51(c, row, qt, anc);
  const h = (V49.holdingsMap[c] && !V49.holdingsMap[c].sold) ? V49.holdingsMap[c] : null;
  const curPx = Number(qt.price || row.price || anc.c || 0);
  const bj = getBjNow();

  document.getElementById("holdModalTitle").textContent = h ? `💼 ${nm} (${c}) · 改成本 / 删除 / 平仓` : `💼 ${nm} (${c}) · 记持仓`;
  const stkInp = document.getElementById("holdStockInput");
  if (stkInp) { stkInp.value = `${nm} (${c})`; stkInp.readOnly = false; }
  const hintEl = document.getElementById("holdStockResolvedHint");
  if (hintEl) {
    hintEl.style.color = h ? "#fde68a" : "#6ee7b7";
    hintEl.textContent = h
      ? `📌 当前在持：成本 ${h.hold_cost} 元 · 现价 ${curPx > 0 ? curPx.toFixed(2) + "元" : "--"} · 可改成本、直接点「🗑️删除持仓」或下方「✅确认平仓」`
      : `✅ 已选中 ${nm} (${c}) · 现价 ${curPx > 0 ? curPx.toFixed(2) + "元" : "--"} · 填入买入成本价后点保存即可记入持仓`;
  }
  document.getElementById("holdCostInp").value = h ? h.hold_cost : (curPx > 0 ? curPx.toFixed(2) : "");
  const dtInp = document.getElementById("holdDateInp");
  if (dtInp) dtInp.value = (h && h.hold_date) ? String(h.hold_date).slice(0, 10) : bj.ymd;
  document.getElementById("holdExitTrackSel").value = (h && h.exit_track) || getRecommendedExitTrackV50(c);
  document.getElementById("holdHalfPxInp").value = (h && h.hold_half_sell_px) ? h.hold_half_sell_px : "";
  document.getElementById("holdPeakPxInp").value = (h && h.hold_peak) ? h.hold_peak : (curPx > 0 ? curPx.toFixed(2) : "");
  document.getElementById("holdIsTestChk").checked = Boolean(h && h.is_test);
  document.getElementById("holdSellPxInp").value = curPx > 0 ? curPx.toFixed(2) : "";
  document.getElementById("holdSellNoteInp").value = "";
  _syncHoldModalExistUiV564(c, Boolean(h));
  openModal("holdEditModal");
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

  if (!V49.liveQt[c] || !V49.liveQt[c].price) {
    try {
      const l1 = await fetchTencentL1Batch([c]);
      if (l1 && l1[c]) mergeFourSourceQuoteV49(c, l1[c], null);
    } catch (_) {}
  }
  const qt = V49.liveQt[c] || {};
  const row = findRowByCodeV49(c) || {};
  const anc = ANCHOR_MAP[c] || {};
  const bj = getBjNow();
  const halfPx = Number(document.getElementById("holdHalfPxInp").value || 0);
  const peakPx = Number(document.getElementById("holdPeakPxInp").value || qt.price || cost);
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
  const hasPat = Boolean(getPat() && REPO && REPO.indexOf("/") !== -1);
  showToast(`✅ 已记录持仓 ${esc(finalName)}(${c}) · 成本 ${cost.toFixed(2)} 元${hasPat ? "（正在同步云端…）" : "（已存本机；设置绑定钥匙可云端守护）"}`, "info", 3200);
  if (hasPat) atomicPushThreeLedgersToGithubV49(`chore(hold): 记持仓/改成本 ${c} @ ${cost}`);
};

confirmClosePositionUnifiedV49 = function () {
  const c = normalizeCode6(V49._holdModalCode || V49.focusCode);
  const h = V49.holdingsMap[c];
  if (!c || !h || h.sold) return showToast("⚠️ 当前标的未在持仓中", "warn");
  const sellPx = Number(document.getElementById("holdSellPxInp").value);
  if (!(sellPx > 0)) return showToast("⚠️ 请输入有效的平仓卖出成交价", "warn");
  const note = String(document.getElementById("holdSellNoteInp").value || "实盘纪律平仓").trim();
  const bj = getBjNow();
  const gross = Number((((sellPx - h.hold_cost) / h.hold_cost) * 100).toFixed(2));
  const net = Number((gross - 0.20).toFixed(2));

  V49.ledgerList.unshift({
    id: `TRD_${Date.now()}_${c}`,
    code: c,
    name: h.name || c,
    buy_date: h.hold_date || bj.ymd,
    buy_price: h.hold_cost,
    sell_date: bj.ymd,
    sell_price: Number(sellPx.toFixed(3)),
    gross_pct: gross,
    net_pct: net,
    is_test: Boolean(h.is_test),
    note,
    closed_at: bj.full
  });
  V49.soldTombs[c] = Date.now();
  V49.holdingsMap[c] = Object.assign({}, h, { sold: true, updated_at: bj.full });
  const row = findRowByCodeV49(c);
  if (row) { row.hold_cost = null; }
  if (V49.focusCode === c && V49.masterPool === "HOLD") V49.focusCode = "";
  if (typeof _holdAlertMemo === "object" && _holdAlertMemo) delete _holdAlertMemo[c];
  if (V49.holdLossPierceMap) delete V49.holdLossPierceMap[c];
  if (Array.isArray(V49.alertStream)) {
    V49.alertStream = V49.alertStream.filter(it => !(it && normalizeCode6(it.code) === c && (it.level === "urgent" || String(it.tag || "").includes("持仓") || String(it.tag || "").includes("止损") || String(it.tag || "").includes("卖") || String(it.tag || "").includes("逃顶"))));
    try { localStorage.setItem(`DWL_V49_ALERT_STREAM_${bj.ymd}`, JSON.stringify(V49.alertStream)); } catch (_) {}
  }

  persistLocalHoldingsAndLedgerV49();
  closeModal("holdEditModal");
  renderAllV49();
  const _hasPatClose = Boolean(getPat() && REPO && REPO.indexOf("/") !== -1);
  showToast(`✅ 已平仓结算 ${esc(h.name)}(${c})：净收益 <b>${net >= 0 ? "+" : ""}${net.toFixed(2)}%</b>${_hasPatClose ? "（已自动同步云端停报）" : "（已静默网页提醒；绑定钥匙可同步停报云端微信）"}`, "info", 4200);
  if (_hasPatClose) atomicPushThreeLedgersToGithubV49(`chore(close): 平仓交割 ${c} 净${net >= 0 ? "+" : ""}${net}%`);
};

clearMistakeHoldingV49 = function () {
  deleteHoldingDirectlyV564(null, V49._holdModalCode || V49.focusCode, false);
};

const _origDeleteStockFromCardV50_V564 = deleteStockFromCardV50;
deleteStockFromCardV50 = function (ev, code) {
  const c = normalizeCode6(code);
  const h = (c && V49.holdingsMap[c] && !V49.holdingsMap[c].sold) ? V49.holdingsMap[c] : null;
  if (h) return deleteHoldingDirectlyV564(ev, c, false);
  return _origDeleteStockFromCardV50_V564(ev, code);
};


/* ==================== V56.5 实盘作战账本重构（0ms瞬时记持仓 × 自动同步14笔历史交割 × 盯盘生死线卡 × AI盘后剧本） ==================== */
const KEY_LEDGER_DEL_TOMBS_V565 = "DWL_V565_LEDGER_DEL_TOMBS";
V49.ledgerClosedFilter = "ALL";
V49.ledgerDelTombs = (() => {
  try { return JSON.parse(localStorage.getItem(KEY_LEDGER_DEL_TOMBS_V565) || "{}") || {}; } catch (_) { return {}; }
})();

function _saveLedgerDelTombsV565() {
  try { localStorage.setItem(KEY_LEDGER_DEL_TOMBS_V565, JSON.stringify(V49.ledgerDelTombs || {})); } catch (_) {}
}

function _calcHoldDaysV565(buyDateStr, todayYmd) {
  const bd = String(buyDateStr || "").slice(0, 10);
  const td = String(todayYmd || getBjNow().ymd).slice(0, 10);
  if (!/^\d{4}-\d{2}-\d{2}$/.test(bd) || !/^\d{4}-\d{2}-\d{2}$/.test(td)) return 0;
  if (bd >= td) return 0;
  let cnt = 0;
  const cur = new Date(`${bd}T00:00:00Z`);
  const end = new Date(`${td}T00:00:00Z`);
  while (cur < end && cnt < 60) {
    cur.setUTCDate(cur.getUTCDate() + 1);
    const wd = cur.getUTCDay();
    if (wd !== 0 && wd !== 6) cnt++;
  }
  return cnt;
}

async function hydrateForwardLedgerPublicV565(force = false) {
  try {
    if (!V49.forwardPayloadCache || force) {
      const r = await fetchWithTimeoutV5124(`./forward_payload.json?_=${Date.now()}`, { cache: "no-store" }, 5000);
      if (r && r.ok) V49.forwardPayloadCache = await r.json();
    }
    const fp = V49.forwardPayloadCache;
    if (!fp || typeof fp !== "object") return 0;
    const remoteTrades = Array.isArray(fp.trade_ledger)
      ? fp.trade_ledger
      : ((fp.journal && Array.isArray(fp.journal.records))
        ? fp.journal.records.filter(x => x && x.status === "CLOSED")
        : []);
    let added = 0;
    const existIds = new Set((V49.ledgerList || []).map(x => String((x && x.id) || "")));
    const existSig = new Set((V49.ledgerList || []).map(x => `${normalizeCode6(x && x.code)}|${x && x.buy_date}|${x && x.sell_date}|${Number((x && x.sell_price) || 0).toFixed(2)}`));
    remoteTrades.forEach((rt) => {
      if (!rt) return;
      const c = normalizeCode6(rt.code);
      if (!c) return;
      const rid = String(rt.id || `TRD_CLOUD_${rt.buy_date || ""}_${c}`);
      if (V49.ledgerDelTombs && V49.ledgerDelTombs[rid]) return;
      const sig = `${c}|${rt.buy_date || ""}|${rt.sell_date || ""}|${Number(rt.sell_price || 0).toFixed(2)}`;
      if (existIds.has(rid) || existSig.has(sig)) return;
      existIds.add(rid);
      existSig.add(sig);
      const bp = Number(rt.buy_price || 0);
      const sp = Number(rt.sell_price || 0);
      const gross = rt.gross_pct != null ? Number(rt.gross_pct) : (bp > 0 && sp > 0 ? Number((((sp - bp) / bp) * 100).toFixed(2)) : 0);
      const net = rt.net_pct != null ? Number(rt.net_pct) : Number((gross - 0.20).toFixed(2));
      V49.ledgerList.push({
        id: rid,
        code: c,
        name: String(rt.name || getStockDisplayNameV51(c) || c).trim(),
        buy_date: String(rt.buy_date || ""),
        buy_price: bp,
        sell_date: String(rt.sell_date || ""),
        sell_price: sp,
        shares: Number(rt.shares || 0) || 0,
        gross_pct: gross,
        net_pct: net,
        is_test: Boolean(rt.is_test),
        note: String(rt.note || "实盘交割"),
        closed_at: String(rt.closed_at || rt.updated_at || "")
      });
      added++;
    });
    if (added > 0) {
      V49.ledgerList.sort((a, b) => String(b.sell_date || b.closed_at || "").localeCompare(String(a.sell_date || a.closed_at || "")));
      persistLocalHoldingsAndLedgerV49();
    }
    return added;
  } catch (_) {
    return 0;
  }
}

const _origSyncCloudLedgerV565 = (typeof syncCloudHoldingsAndLedger === "function") ? syncCloudHoldingsAndLedger : null;
syncCloudHoldingsAndLedger = async function (showTip = true) {
  const addedPub = await hydrateForwardLedgerPublicV565(true);
  const openCodes = Object.keys(V49.holdingsMap || {}).filter(c => V49.holdingsMap[c] && !V49.holdingsMap[c].sold);
  if (openCodes.length && typeof fetchTencentL1Batch === "function") {
    try {
      const l1 = await fetchTencentL1Batch(openCodes);
      openCodes.forEach((c) => { if (l1 && l1[c]) mergeFourSourceQuoteV49(c, l1[c], null); });
    } catch (_) {}
  }
  if (getPat() && REPO && REPO.indexOf("/") !== -1 && _origSyncCloudLedgerV565) {
    await _origSyncCloudLedgerV565(showTip);
  } else if (showTip) {
    showToast(`🔄 已同步云端公开交割(${addedPub > 0 ? `补入${addedPub}笔` : `共${(V49.ledgerList || []).length}笔`})并刷新行情（绑GitHub钥匙可跨设备同步持仓）`, "info", 3200);
  }
  renderAllV49();
  if (V49.ledgerTab === "journal") renderLedgerDrawerBodyV49();
  else if (V49.ledgerTab === "closed") renderClosedLedgerTabV565();
  else if (V49.ledgerTab === "brief") renderAiBriefTomorrowTabV565();
};

function markHoldingHalfSoldQuickV565(ev, code) {
  if (ev && typeof ev.stopPropagation === "function") ev.stopPropagation();
  const c = normalizeCode6(code);
  const h = c && V49.holdingsMap[c];
  if (!c || !h || h.sold) return showToast("该股当前不在实盘持仓中", "warn", 1800);
  const qt = V49.liveQt[c] || {};
  const row = findRowByCodeV49(c) || {};
  const curPx = Number(qt.price || row.price || (h.hold_cost * 1.04));
  const raw = window.prompt(`确认标记【${h.name || c}】已卖出一半并把余半止损抬至 +0.3% 保本(${(Number(h.hold_cost) * 1.003).toFixed(2)}元)？\n请输入卖半成交价：`, curPx > 0 ? curPx.toFixed(2) : "");
  if (raw === null) return;
  const px = Number(raw);
  if (!(px > 0)) return showToast("⚠️ 卖半价必须大于 0", "warn", 1800);
  h.hold_half_sell_px = Number(px.toFixed(3));
  h.hold_peak = Math.max(Number(h.hold_peak || 0), px, Number(h.hold_cost || 0));
  h.updated_at = getBjNow().full;
  persistLocalHoldingsAndLedgerV49();
  renderAllV49();
  renderLedgerDrawerBodyV49();
  const hasPat = Boolean(getPat() && REPO && REPO.indexOf("/") !== -1);
  showToast(`✅ 【${esc(h.name || c)}】已标记卖半 @ ${px.toFixed(2)}，余半自动抬至 +0.3% 保本线！`, "ok", 3000);
  if (hasPat) atomicPushThreeLedgersToGithubV49(`chore(hold): 标记已卖半 ${c} @ ${px.toFixed(2)}`);
}

function exportHoldingsBackupV565() {
  const openH = {};
  Object.keys(V49.holdingsMap || {}).forEach((k) => {
    const h = V49.holdingsMap[k];
    if (h && !h.sold && Number(h.hold_cost) > 0) openH[k] = h;
  });
  const snap = {
    schema: "DWL_LEDGER_BACKUP_V565",
    exported_at: getBjNow().full,
    holdings: openH,
    trade_ledger: V49.ledgerList || []
  };
  const jsonStr = JSON.stringify(snap, null, 2);
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(jsonStr)
      .then(() => showToast(`✅ 已复制持仓(${Object.keys(openH).length}只)与交割(${snap.trade_ledger.length}笔)备份到剪贴板`, "ok", 3000))
      .catch(() => copyText(jsonStr, "持仓与账本JSON备份"));
  } else {
    copyText(jsonStr, "持仓与账本JSON备份");
  }
}

function importHoldingsBackupV565() {
  const raw = window.prompt("请粘贴之前导出的持仓与账本备份 JSON（会自动合并，不丢原数据）：", "");
  if (!raw || !raw.trim()) return;
  try {
    const obj = JSON.parse(raw.trim());
    let hCnt = 0, lCnt = 0;
    const hSrc = obj.holdings && typeof obj.holdings === "object" ? obj.holdings : {};
    Object.keys(hSrc).forEach((k) => {
      const c = normalizeCode6(k);
      const it = hSrc[k];
      if (!c || !it || !(Number(it.hold_cost) > 0) || it.sold) return;
      delete V49.soldTombs[c];
      V49.holdingsMap[c] = Object.assign({}, it, { code: c, sold: false });
      hCnt++;
    });
    const lSrc = Array.isArray(obj.trade_ledger) ? obj.trade_ledger : [];
    const existIds = new Set((V49.ledgerList || []).map(x => String((x && x.id) || "")));
    lSrc.forEach((tr) => {
      if (!tr || !tr.code) return;
      const id = String(tr.id || `TRD_IMP_${Date.now()}_${tr.code}`);
      if (existIds.has(id)) return;
      existIds.add(id);
      V49.ledgerList.push(Object.assign({}, tr, { id, code: normalizeCode6(tr.code) }));
      lCnt++;
    });
    V49.ledgerList.sort((a, b) => String(b.sell_date || b.closed_at || "").localeCompare(String(a.sell_date || a.closed_at || "")));
    persistLocalHoldingsAndLedgerV49();
    renderAllV49();
    renderLedgerDrawerBodyV49();
    renderClosedLedgerTabV565();
    showToast(`✅ 恢复成功：导入持仓 ${hCnt} 只 + 交割 ${lCnt} 笔`, "ok", 3200);
    if (getPat() && REPO && REPO.indexOf("/") !== -1) atomicPushThreeLedgersToGithubV49(`chore(backup): 导入恢复持仓${hCnt}只与交割${lCnt}笔`);
  } catch (e) {
    showToast(`❌ 备份格式解析失败：${esc(e.message)}`, "err", 3000);
  }
}

function copyLedgerForGeminiReviewV565() {
  const openCodes = Object.keys(V49.holdingsMap || {}).filter(c => V49.holdingsMap[c] && !V49.holdingsMap[c].sold);
  const realTrades = (V49.ledgerList || []).filter(t => !t.is_test);
  const wins = realTrades.filter(t => Number(t.net_pct || 0) > 0);
  const losses = realTrades.filter(t => Number(t.net_pct || 0) <= 0);
  const wr = realTrades.length ? ((wins.length / realTrades.length) * 100).toFixed(1) : "0.0";
  const avgWin = wins.length ? (wins.reduce((s, t) => s + Number(t.net_pct || 0), 0) / wins.length).toFixed(2) : "0.00";
  const avgLoss = losses.length ? (losses.reduce((s, t) => s + Number(t.net_pct || 0), 0) / losses.length).toFixed(2) : "0.00";
  const sumNet = realTrades.reduce((s, t) => s + Number(t.net_pct || 0), 0).toFixed(2);
  const lines = [
    "请帮我做一次 A 股短线实盘交割体检与改进建议（基于我的真实在持与历史交割账本）：",
    `- 实盘统计：有效 ${realTrades.length} 笔 ｜ 胜率 ${wr}% (${wins.length}胜/${losses.length}负) ｜ 均赚 +${avgWin}% vs 均亏 ${avgLoss}% ｜ 累计净收益 ${Number(sumNet) >= 0 ? "+" : ""}${sumNet}%`,
    ""
  ];
  if (openCodes.length) {
    lines.push(`【当前在持 (${openCodes.length}只)】`);
    openCodes.forEach((c) => {
      const h = V49.holdingsMap[c];
      const hg = evalHoldingGuardV278(c, h, V49.liveQt[c], findRowByCodeV49(c)) || { pnlPct: 0, badge: "" };
      lines.push(`- ${h.name || c}(${c})：买日 ${h.hold_date || "--"} · 成本 ${h.hold_cost} · 当前浮盈 ${hg.pnlPct >= 0 ? "+" : ""}${hg.pnlPct.toFixed(2)}% · ${hg.badge}`);
    });
    lines.push("");
  }
  lines.push(`【最近实盘交割明细 (近${Math.min(20, realTrades.length)}笔)】`);
  realTrades.slice(0, 20).forEach((t, i) => {
    const net = Number(t.net_pct || 0);
    lines.push(`${i + 1}. ${t.name || t.code}(${t.code}) | ${t.buy_date || ""} 买${t.buy_price} -> ${t.sell_date || ""} 卖${t.sell_price} | 净${net >= 0 ? "+" : ""}${net.toFixed(2)}% | ${t.note || ""}`);
  });
  lines.push("", "请直接指出：① 我目前最大的亏钱/少赚痛点是什么（是止损不果断、卖飞，还是逆势出手）？② 结合 V55.6 留半不封顶纪律，下一阶段最该死守的 2 条实盘铁律？");
  if (typeof _copyPromptCleanV56 === "function") {
    _copyPromptCleanV56(lines.join("\n"), `实盘账本(${realTrades.length}笔)AI体检提示词`);
  } else {
    copyText(lines.join("\n"), "实盘账本AI体检提示词");
  }
}

function setLedgerClosedFilterV565(flt) {
  V49.ledgerClosedFilter = flt || "ALL";
  renderClosedLedgerTabV565();
}

openLedgerDrawer = async function (defaultTab) {
  const mapOld = { settlement: "closed", watch5d: "brief" };
  const target = mapOld[defaultTab] || defaultTab;
  if (target && ["journal", "closed", "brief"].includes(target)) {
    V49.ledgerTab = target;
  } else if (!["journal", "closed", "brief"].includes(V49.ledgerTab)) {
    V49.ledgerTab = "journal";
  }
  openModal("ledgerDrawerModal");
  await switchLedgerTabV49(V49.ledgerTab);
  const added = await hydrateForwardLedgerPublicV565(false);
  const openCodes = Object.keys(V49.holdingsMap || {}).filter(c => V49.holdingsMap[c] && !V49.holdingsMap[c].sold);
  if (openCodes.length && typeof fetchTencentL1Batch === "function") {
    try {
      const l1 = await fetchTencentL1Batch(openCodes);
      openCodes.forEach((c) => { if (l1 && l1[c]) mergeFourSourceQuoteV49(c, l1[c], null); });
    } catch (_) {}
  }
  if (added > 0 || openCodes.length > 0) {
    if (V49.ledgerTab === "journal") renderLedgerDrawerBodyV49();
    else if (V49.ledgerTab === "closed") renderClosedLedgerTabV565();
  }
};

switchLedgerTabV49 = async function (tab) {
  const mapOld = { settlement: "closed", watch5d: "brief" };
  const t = mapOld[tab] || tab;
  V49.ledgerTab = ["journal", "closed", "brief"].includes(t) ? t : "journal";
  document.querySelectorAll("#ledgerDrawerModal [data-ldgtab]").forEach((b) => {
    b.classList.toggle("active", b.getAttribute("data-ldgtab") === V49.ledgerTab);
  });
  const p1 = document.getElementById("ldgPaneJournal");
  const p2 = document.getElementById("ldgPaneSettlement");
  const p3 = document.getElementById("ldgPaneWatch5d");
  if (p1) p1.style.display = V49.ledgerTab === "journal" ? "block" : "none";
  if (p2) p2.style.display = V49.ledgerTab === "closed" ? "block" : "none";
  if (p3) p3.style.display = V49.ledgerTab === "brief" ? "block" : "none";

  if (V49.ledgerTab === "journal") {
    renderLedgerDrawerBodyV49();
  } else if (V49.ledgerTab === "closed") {
    await hydrateForwardLedgerPublicV565(false);
    renderClosedLedgerTabV565();
  } else if (V49.ledgerTab === "brief") {
    await renderAiBriefTomorrowTabV565();
  }
};

renderLedgerDrawerBodyV49 = function () {
  const syncBar = document.getElementById("ledgerSyncStatusBarV565");
  const kpiEl = document.getElementById("ledgerKpiSummary");
  const openEl = document.getElementById("ledgerOpenHoldBox");
  const miniClosedEl = document.getElementById("ledgerRecentClosedMiniV565");
  if (!kpiEl || !openEl) return;

  const hasPat = Boolean(getPat() && REPO && REPO.indexOf("/") !== -1);
  if (syncBar) {
    syncBar.innerHTML = `
      <span style="color:${hasPat ? "#6ee7b7" : "#fde68a"};font-weight:800;">
        ${hasPat ? "☁️ 云端三账本自动双向同步中（换设备不丢）" : "📱 当前仅存本机浏览器（未绑GitHub钥匙 · 换浏览器看不到）"}
      </span>
      <span style="display:flex;gap:5px;flex-wrap:wrap;align-items:center;">
        ${!hasPat ? `<button type="button" class="pill-btn gold-act" onclick="closeModal('ledgerDrawerModal');openSettingsModal()">🔑绑云端钥匙</button>` : ""}
        <button type="button" class="pill-btn" onclick="exportHoldingsBackupV565()" title="一键复制持仓+交割备份">📤备份</button>
        <button type="button" class="pill-btn" onclick="importHoldingsBackupV565()" title="粘贴备份JSON一键恢复">📥恢复</button>
      </span>
    `;
  }

  const realTrades = (V49.ledgerList || []).filter(t => !t.is_test);
  const testCnt = (V49.ledgerList || []).length - realTrades.length;
  const winList = realTrades.filter(t => Number(t.net_pct || 0) > 0);
  const lossList = realTrades.filter(t => Number(t.net_pct || 0) <= 0);
  const winRate = realTrades.length ? ((winList.length / realTrades.length) * 100).toFixed(1) : "0.0";
  const sumNet = realTrades.reduce((s, t) => s + Number(t.net_pct || 0), 0);
  const avgWin = winList.length ? (winList.reduce((s, t) => s + Number(t.net_pct || 0), 0) / winList.length) : 0;
  const avgLoss = lossList.length ? Math.abs(lossList.reduce((s, t) => s + Number(t.net_pct || 0), 0) / lossList.length) : 0;
  const plrStr = (avgWin > 0 && avgLoss > 0) ? (avgWin / avgLoss).toFixed(2) : "--";

  const bj = getBjNow();
  const openCodes = Object.keys(V49.holdingsMap || {}).filter(c => V49.holdingsMap[c] && !V49.holdingsMap[c].sold);

  let openPnlSum = 0, openMoneyPnl = 0, hasAnyShares = false;
  const openDetails = openCodes.map((c) => {
    const h = V49.holdingsMap[c];
    const qt = V49.liveQt[c] || {};
    const row = findRowByCodeV49(c) || {};
    const hg = evalHoldingGuardV278(c, h, qt, row) || { pnlPct: 0, badge: "🛡️持仓跟踪", actionCn: "", stopPx: 0, halfPx: 0, fullPx: 0, level: "HOLD_SAFE" };
    const px = Number(qt.price || row.price || h.hold_cost || 0);
    const cost = Number(h.hold_cost || 0);
    const shares = Number(h.shares || 0);
    const mPnl = (shares > 0 && px > 0 && cost > 0) ? (px - cost) * shares : null;
    if (mPnl !== null) { hasAnyShares = true; openMoneyPnl += mPnl; }
    openPnlSum += Number(hg.pnlPct || 0);
    return { c, h, qt, row, hg, px, cost, shares, mPnl };
  });
  const avgOpenPnl = openCodes.length ? (openPnlSum / openCodes.length) : 0;

  kpiEl.innerHTML = `
    <div class="d5-item">
      <div style="font-size:10px;color:var(--txt-3);">当前在持 / 上限</div>
      <div style="font-size:15px;font-weight:900;color:${openCodes.length > 3 ? "#fca5a5" : "var(--blue)"};">${openCodes.length} / 3 只</div>
    </div>
    <div class="d5-item">
      <div style="font-size:10px;color:var(--txt-3);">在持实时浮盈</div>
      <div class="${avgOpenPnl >= 0 ? "up" : "dn"}" style="font-size:14px;font-weight:900;">${openCodes.length ? `${avgOpenPnl >= 0 ? "+" : ""}${avgOpenPnl.toFixed(2)}%` : "空仓"}${hasAnyShares ? `<div style="font-size:10px;">${openMoneyPnl >= 0 ? "+" : ""}¥${Math.round(openMoneyPnl)}</div>` : ""}</div>
    </div>
    <div class="d5-item" onclick="switchLedgerTabV49('closed')" style="cursor:pointer;" title="点击查看全部交割复盘">
      <div style="font-size:10px;color:var(--txt-3);">实盘胜率 (${realTrades.length}笔${testCnt > 0 ? `/剔${testCnt}测` : ""})</div>
      <div style="font-size:15px;font-weight:900;color:var(--gold);">${winRate}%</div>
    </div>
    <div class="d5-item" onclick="switchLedgerTabV49('closed')" style="cursor:pointer;" title="点击查看全部交割复盘">
      <div style="font-size:10px;color:var(--txt-3);">累计净收益 / 盈亏比</div>
      <div class="${sumNet >= 0 ? "up" : "dn"}" style="font-size:13.5px;font-weight:900;">${sumNet >= 0 ? "+" : ""}${sumNet.toFixed(1)}% <span style="font-size:10.5px;color:var(--txt-3);">(${plrStr})</span></div>
    </div>
  `;

  if (!openDetails.length) {
    openEl.innerHTML = `
      <div style="padding:16px 12px;color:var(--txt-2);font-size:12px;background:var(--inset);border:1px dashed rgba(248,207,92,0.38);border-radius:10px;text-align:center;line-height:1.7;">
        <div style="font-weight:900;color:var(--gold);margin-bottom:4px;">当前空仓待机（未录入在持股票）</div>
        <div style="font-size:11px;color:var(--txt-3);margin-bottom:9px;">买入任意 A 股后立刻录入，系统自动算出 V55.6 止损/卖半/保本/移动止盈价位，并叠加 Gemini 公告黑天鹅盯盘守护。</div>
        <button type="button" class="btn btn-gold" onclick="closeModal('ledgerDrawerModal');openAddHoldingModalV564(event)">➕ 立即录入一笔持仓</button>
      </div>
    `;
  } else {
    openEl.innerHTML = openDetails.map(({ c, h, qt, row, hg, px, cost, shares, mPnl }) => {
      const daysHeld = _calcHoldDaysV565(h.hold_date, bj.ymd);
      const isT0 = Boolean(h.hold_date && h.hold_date === bj.ymd);
      const halfDone = Number(h.hold_half_sell_px || 0) > 0;
      const peakPx = Math.max(Number(h.hold_peak || 0), px, cost);
      const trailPx = peakPx > 0 ? Number((peakPx * 0.955).toFixed(2)) : 0;
      const gIntel = (typeof getGeminiIntelForCodeV56 === "function") ? getGeminiIntelForCodeV56(c) : null;
      const gBadgeHtml = gIntel
        ? `<span style="font-size:10.4px;padding:1.5px 6px;border-radius:5px;font-weight:800;${gIntel.verdict === "RED_BLACK_SWAN" ? "background:rgba(239,68,68,0.22);color:#fca5a5;border:1px solid rgba(239,68,68,0.55);" : (gIntel.verdict === "YELLOW_CAUTION" ? "background:rgba(245,158,11,0.18);color:#fde68a;border:1px solid rgba(245,158,11,0.45);" : "background:rgba(99,102,241,0.15);color:#c7d2fe;border:1px solid rgba(99,102,241,0.38);")}">${esc(gIntel.badge || "🤖AI体检")}</span>`
        : "";
      const isUrg = hg.level === "URGENT_SELL" || hg.level === "WARN_FLOW";
      const bdCol = isUrg ? "rgba(255,77,90,0.62)" : (halfDone ? "rgba(34,229,139,0.45)" : "rgba(248,207,92,0.34)");
      return `
      <div style="padding:10px 11px;background:var(--inset);border:1px solid ${bdCol};border-radius:10px;margin-bottom:8px;display:flex;flex-direction:column;gap:7px;">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap;">
          <div onclick="closeModal('ledgerDrawerModal');selectFocusStockV49('${c}',true)" style="cursor:pointer;display:flex;align-items:center;gap:6px;flex-wrap:wrap;">
            <b style="font-size:14.5px;color:var(--txt-1);">${esc(h.name || getStockDisplayNameV51(c))}</b>
            <span style="font-size:11px;color:var(--txt-3);">${c}</span>
            <span class="pill-btn" style="padding:1px 6px;font-size:10px;${isT0 ? "border-color:rgba(56,189,248,0.5);color:#7dd3fc;" : ""}">${isT0 ? "🔒T+0今日锁仓" : `已持${daysHeld}天(${String(h.hold_date || "").slice(5)})`}</span>
            ${shares > 0 ? `<span style="font-size:10.5px;color:var(--txt-3);">${shares}股</span>` : ""}
            ${h.is_test ? `<span style="font-size:10px;color:var(--warn);font-weight:900;">[🧪测试]</span>` : ""}
            ${gBadgeHtml}
          </div>
          <div style="text-align:right;">
            <span style="font-size:13px;color:var(--txt-2);margin-right:6px;">现价 <b>${px > 0 ? px.toFixed(2) : "--"}</b> <span style="font-size:10.5px;color:var(--txt-3);">(本${cost.toFixed(2)})</span></span>
            <span class="${hg.pnlPct >= 0 ? "up" : "dn"}" style="font-size:15px;font-weight:900;">${hg.pnlPct >= 0 ? "+" : ""}${hg.pnlPct.toFixed(2)}%</span>
            ${mPnl !== null ? `<span class="${mPnl >= 0 ? "up" : "dn"}" style="font-size:11.5px;font-weight:800;margin-left:4px;">(${mPnl >= 0 ? "+" : ""}¥${Math.round(mPnl)})</span>` : ""}
          </div>
        </div>

        <div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:5px;font-size:10.8px;">
          <div onclick="copyText('${hg.stopPx > 0 ? hg.stopPx.toFixed(2) : ""}','${halfDone ? "+0.3%保本线" : "止损底线"}')" style="cursor:pointer;padding:5px 7px;border-radius:7px;background:rgba(239,68,68,0.10);border:1px solid rgba(239,68,68,0.34);text-align:center;">
            <div style="color:var(--txt-3);font-size:9.8px;">${halfDone ? "🛡️+0.3%保本线" : "🔴盘中核损线"}</div>
            <div style="font-weight:900;color:#fca5a5;font-size:12.5px;">${hg.stopPx > 0 ? hg.stopPx.toFixed(2) : "--"}</div>
          </div>
          <div onclick="copyText('${hg.halfPx > 0 ? hg.halfPx.toFixed(2) : ""}','+4.0%卖半价')" style="cursor:pointer;padding:5px 7px;border-radius:7px;background:${halfDone ? "rgba(34,229,139,0.12)" : "rgba(248,207,92,0.11)"};border:1px solid ${halfDone ? "rgba(34,229,139,0.42)" : "rgba(248,207,92,0.40)"};text-align:center;">
            <div style="color:var(--txt-3);font-size:9.8px;">${halfDone ? "✅已卖半锁利" : "🟡+4%卖半价"}</div>
            <div style="font-weight:900;color:${halfDone ? "#6ee7b7" : "#fde68a"};font-size:12.5px;">${halfDone ? Number(h.hold_half_sell_px).toFixed(2) : (hg.halfPx > 0 ? hg.halfPx.toFixed(2) : "--")}</div>
          </div>
          <div onclick="copyText('${trailPx > 0 ? trailPx.toFixed(2) : ""}','余半移动止盈参考价')" style="cursor:pointer;padding:5px 7px;border-radius:7px;background:rgba(56,189,248,0.10);border:1px solid rgba(56,189,248,0.36);text-align:center;">
            <div style="color:var(--txt-3);font-size:9.8px;">🔵不封顶回撤线</div>
            <div style="font-weight:900;color:#7dd3fc;font-size:12.5px;">${trailPx > 0 ? trailPx.toFixed(2) : "--"}</div>
          </div>
        </div>

        <div style="font-size:11px;line-height:1.45;padding:5px 8px;border-radius:7px;background:rgba(15,23,42,0.62);color:var(--txt-2);">
          <b style="color:${isUrg ? "#fca5a5" : "var(--gold)"};">${esc(hg.badge)}</b> · ${esc(hg.actionCn || "按 V55.6 留半不封顶纪律执行")}
        </div>

        <div style="display:flex;gap:5px;flex-wrap:wrap;justify-content:flex-end;">
          <button type="button" class="pill-btn" onclick="closeModal('ledgerDrawerModal');selectFocusStockV49('${c}',true)">📈看K线</button>
          ${!halfDone ? `<button type="button" class="pill-btn" style="border-color:rgba(34,229,139,0.5);color:#6ee7b7;" onclick="markHoldingHalfSoldQuickV565(event,'${c}')">✅标已卖半</button>` : ""}
          <button type="button" class="pill-btn gold-act" onclick="closeModal('ledgerDrawerModal');openHoldEditModalForCurrent('${c}')">✏️改成本</button>
          <button type="button" class="pill-btn" style="border-color:rgba(248,207,92,0.6);color:#fde68a;background:rgba(248,207,92,0.14);" onclick="closeModal('ledgerDrawerModal');openHoldSellQuickForCodeV564(event,'${c}')">💰平仓</button>
          <button type="button" class="pill-btn" style="border-color:rgba(239,68,68,0.5);color:#fca5a5;" onclick="deleteHoldingDirectlyV564(event,'${c}',true)">🗑️删除</button>
        </div>
      </div>`;
    }).join("");
  }

  if (miniClosedEl) {
    const rec3 = (V49.ledgerList || []).slice(0, 3);
    miniClosedEl.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;margin-bottom:5px;">
        <span style="font-size:11.6px;font-weight:900;color:var(--gold);">📜 最近实盘交割速览（共 ${(V49.ledgerList || []).length} 笔）</span>
        <button type="button" class="pill-btn gold-act" onclick="switchLedgerTabV49('closed')">查看全部 & 盈亏复盘 ›</button>
      </div>
      ${rec3.length ? rec3.map((t) => {
        const net = Number(t.net_pct || 0);
        return `<div onclick="switchLedgerTabV49('closed')" style="cursor:pointer;display:flex;justify-content:space-between;align-items:center;padding:5px 8px;background:var(--inset);border:1px solid var(--border-sub);border-radius:7px;margin-bottom:4px;font-size:11.2px;">
          <span><b>${esc(t.name || t.code)}</b> <span style="color:var(--txt-3);">${esc(t.code)} · ${esc(String(t.sell_date || "").slice(5))} · ${esc(String(t.note || "").slice(0, 14))}</span></span>
          <b class="${net >= 0 ? "up" : "dn"}">${net >= 0 ? "+" : ""}${net.toFixed(2)}%</b>
        </div>`;
      }).join("") : `<div style="padding:8px;font-size:11px;color:var(--txt-3);background:var(--inset);border-radius:7px;text-align:center;">暂无平仓交割记录（点右上「🔄同步云端」可拉取历史记录）</div>`}
    `;
  }
};

function renderClosedLedgerTabV565() {
  const box = document.getElementById("settlementBodyBox");
  if (!box) return;
  const all = V49.ledgerList || [];
  const real = all.filter(t => !t.is_test);
  const wins = real.filter(t => Number(t.net_pct || 0) > 0);
  const losses = real.filter(t => Number(t.net_pct || 0) <= 0);
  const wr = real.length ? ((wins.length / real.length) * 100).toFixed(1) : "0.0";
  const sumNet = real.reduce((s, t) => s + Number(t.net_pct || 0), 0);
  const avgWin = wins.length ? (wins.reduce((s, t) => s + Number(t.net_pct || 0), 0) / wins.length) : 0;
  const avgLoss = losses.length ? (losses.reduce((s, t) => s + Number(t.net_pct || 0), 0) / losses.length) : 0;
  const maxWin = real.length ? Math.max(...real.map(t => Number(t.net_pct || 0))) : 0;
  const maxLoss = real.length ? Math.min(...real.map(t => Number(t.net_pct || 0))) : 0;
  const plr = (avgWin > 0 && avgLoss < 0) ? (avgWin / Math.abs(avgLoss)).toFixed(2) : "--";

  const flt = V49.ledgerClosedFilter || "ALL";
  const shown = all.filter((t) => {
    if (flt === "WIN") return !t.is_test && Number(t.net_pct || 0) > 0;
    if (flt === "LOSS") return !t.is_test && Number(t.net_pct || 0) <= 0;
    if (flt === "TEST") return Boolean(t.is_test);
    return true;
  });

  const pills = [
    { k: "ALL", lbl: `全部(${all.length})` },
    { k: "WIN", lbl: `🥩吃肉(${wins.length})` },
    { k: "LOSS", lbl: `🍜吃面(${losses.length})` },
    { k: "TEST", lbl: `🧪测试(${all.length - real.length})` }
  ].map(p => `<button type="button" class="pill-btn ${flt === p.k ? "gold-act" : ""}" onclick="setLedgerClosedFilterV565('${p.k}')">${p.lbl}</button>`).join("");

  const listHtml = shown.length ? shown.map((t, idx) => {
    const id = String(t.id || idx);
    const net = Number(t.net_pct || 0);
    const isEd = V49.editingLedgerId === id;
    const holdD = _calcHoldDaysV565(t.buy_date, t.sell_date);
    const editBox = isEd ? `
      <div style="margin-top:7px;padding:8px;background:var(--card-2);border:1px solid var(--border);border-radius:8px;">
        <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(95px,1fr));gap:6px;margin-bottom:6px;">
          <div><div style="font-size:10px;color:var(--txt-3);">买入价</div><input type="number" step="0.001" id="edLdgBp" class="f-inp num" value="${Number(t.buy_price || 0)}"></div>
          <div><div style="font-size:10px;color:var(--txt-3);">卖出价</div><input type="number" step="0.001" id="edLdgSp" class="f-inp num" value="${Number(t.sell_price || 0)}"></div>
          <div><div style="font-size:10px;color:var(--txt-3);">买入日</div><input type="text" id="edLdgBd" class="f-inp num" value="${esc(t.buy_date || "")}"></div>
          <div><div style="font-size:10px;color:var(--txt-3);">卖出日</div><input type="text" id="edLdgSd" class="f-inp num" value="${esc(t.sell_date || "")}"></div>
        </div>
        <input type="text" id="edLdgNt" class="f-inp" value="${esc(t.note || "")}" placeholder="交割复盘备注" style="margin-bottom:6px;">
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;">
          <label style="display:inline-flex;align-items:center;gap:5px;font-size:11px;color:var(--warn);font-weight:800;cursor:pointer;">
            <input type="checkbox" id="edLdgTest" ${t.is_test ? "checked" : ""}> 🧪 测试单(不计胜率)
          </label>
          <div style="display:flex;gap:5px;">
            <button type="button" class="pill-btn" onclick="toggleEditLedgerItemV49('')">取消</button>
            <button type="button" class="pill-btn gold-act" onclick="saveEditedLedgerItemV49('${esc(id)}')">💾 保存重算</button>
          </div>
        </div>
      </div>` : "";

    return `<div style="padding:8px 9px;background:var(--inset);border:1px solid ${net > 0 ? "rgba(255,77,90,0.28)" : "rgba(34,229,139,0.24)"};border-radius:8px;font-size:11.5px;">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
        <div onclick="closeModal('ledgerDrawerModal');selectFocusStockV49('${esc(t.code)}',true)" style="cursor:pointer;">
          <b style="font-size:13px;">${esc(t.name || t.code)}</b> <span style="color:var(--txt-3);">${esc(t.code)}</span>
          ${holdD > 0 ? `<span style="font-size:10px;color:var(--txt-3);margin-left:4px;">持${holdD}天</span>` : ""}
          ${t.is_test ? `<span style="color:var(--warn);font-size:10px;font-weight:900;">[🧪测试]</span>` : ""}
          <div style="font-size:10.5px;color:var(--txt-3);margin-top:2px;">${esc(t.buy_date || "")} 买${t.buy_price} → ${esc(t.sell_date || "")} 卖${t.sell_price} · ${esc(t.note || "")}</div>
        </div>
        <div style="display:flex;align-items:center;gap:6px;">
          <span class="${net >= 0 ? "up" : "dn"}" style="font-weight:900;font-size:14px;">${net >= 0 ? "+" : ""}${net.toFixed(2)}%</span>
          <button type="button" class="pill-btn" onclick="toggleEditLedgerItemV49('${esc(id)}')">✏️改</button>
          <button type="button" class="pill-btn" style="color:#fca5a5;" onclick="deleteSingleLedgerItemV49('${esc(id)}')" title="删除该记录">🗑️</button>
        </div>
      </div>
      ${editBox}
    </div>`;
  }).join("") : `<div style="padding:20px;text-align:center;color:var(--txt-3);font-size:11.5px;">当前筛选条件下无交割记录</div>`;

  box.innerHTML = `
    <div style="padding:9px 10px;border-radius:9px;background:rgba(15,23,42,0.72);border:1px solid var(--border);font-size:11.2px;line-height:1.6;">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;margin-bottom:5px;">
        <b style="color:var(--gold);">🩺 个人实盘交易体检（扣0.20%费用）</b>
        <button type="button" class="pill-btn" style="border-color:rgba(99,102,241,0.6);color:#c7d2fe;background:rgba(99,102,241,0.16);" onclick="copyLedgerForGeminiReviewV565()">🤖 复制喂Gemini体检</button>
      </div>
      <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:6px;">
        <div class="d5-item"><div style="font-size:9.8px;color:var(--txt-3);">实盘胜率 / 累计</div><div style="font-weight:900;color:var(--gold);">${wr}% ｜ <span class="${sumNet >= 0 ? "up" : "dn"}">${sumNet >= 0 ? "+" : ""}${sumNet.toFixed(1)}%</span></div></div>
        <div class="d5-item"><div style="font-size:9.8px;color:var(--txt-3);">均赚 vs 均亏 (盈亏比)</div><div style="font-weight:900;"><span class="up">+${avgWin.toFixed(2)}%</span> / <span class="dn">${avgLoss.toFixed(2)}%</span> (${plr})</div></div>
        <div class="d5-item"><div style="font-size:9.8px;color:var(--txt-3);">最大单笔赚 / 亏</div><div style="font-weight:900;"><span class="up">+${maxWin.toFixed(2)}%</span> / <span class="dn">${maxLoss.toFixed(2)}%</span></div></div>
      </div>
    </div>
