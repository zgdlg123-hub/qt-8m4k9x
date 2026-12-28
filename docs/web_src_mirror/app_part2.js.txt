
/* 15秒全维自动精验：叠加腾讯L1内外盘 + 分时箱体/深V/推土机结构 + 四道防飞刀硬闸 + 蓄势预备哨 + 微信合并直推 */
async function runHunterDeepAudit15s() {
  if (_hunterAuditBusy || !isTradingActiveSessionV49()) return;
  let cands = _hunterCandidateQueue.slice(0, 80); if (!cands.length) { cands = await fetchHunterCandidateSeedsV49(100); _hunterCandidateQueue = cands; }
  if (!cands.length) return;
  _hunterAuditBusy = true;
  const _haWdV5124 = setTimeout(() => { _hunterAuditBusy = false; }, 8000);
  try {
    const codes = cands.map(x => x.code);
    const _rHaV5124 = (p, ms) => Promise.race([Promise.resolve(p).catch(() => ({})), new Promise((r) => setTimeout(() => r({}), ms))]);
    const [l1Map, emMap] = await Promise.all([
      _rHaV5124(fetchTencentL1Batch(codes), 4000),
      _rHaV5124(fetchEastmoney4TierBatch(codes), 3500)
    ]);
    const bj = getBjNow();
    const hm = bj.hm;
    const e3 = (STATE && STATE.e3_emotion_gate) || {};
    if (e3.is_climax3 || hm >= "14:50") return; // 铁闸4：M1+高潮3天或14:50后最后10分钟不报新猎手（09:35~14:45全天开放）

    const newlyPushBatch = [];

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
      const highPct = prevC > 0 ? ((qt.high - prevC) / prevC) * 100 : chg;
      const lowPct = prevC > 0 ? ((qt.low - prevC) / prevC) * 100 : chg;
      const openPct = prevC > 0 ? ((qt.open - prevC) / prevC) * 100 : 0;
      const pullbackFromHigh = qt.high > 0 ? ((qt.high - px) / qt.high) * 100 : 0;
      const g60 = Number(anc.g60 || 0);
      const ov05 = Number(anc.ov05 ?? 14);
      const amt20 = Number(anc.amt20 || 8000);
      const ma10 = Number(anc.ma10 || px);
      const ma10Bias = ma10 > 0 ? ((px - ma10) / ma10) * 100 : 0;
      const resPx = Number(anc.res || (px * 1.038));
      const spaceToRes = px > 0 && resPx > px ? ((resPx - px) / px) * 100 : 4.5;

      // 优先检查 ⑥ 深水真撬板（强制走 4 道防飞刀铁闸，默认不推微信）
      if (hm >= "09:40" && hm <= "14:25" && lowPct <= -6.8 && (chg - lowPct) >= 2.2) {
        const g4 = evalUnderwaterAntiKnife4Gates(c, qt, anc, findRowByCodeV49(c));
        if (g4.passed) {
          const _isFirstPry = recordHunterHitV49(c, qt, cand.ind || anc.ind, "DEEP_WATER_PRY", `${g4.badge}`, true);
          if (_isFirstPry) newlyPushBatch.push({ code: c, name: qt.name, chg, px, patKey: "DEEP_WATER_PRY", note: `${g4.badge} · 外盘${qt.outerRatio}% · 校准暗盘${Math.round(qt.calDarkWan)}万`, riskLevel: "C高弹性(已过4闸)" });
        }
        continue;
      }

      // V49.7 Bug修复③：先于右侧均价硬闸执行 6年S/A级独立猎手判定（防低位深水错杀与首板回踩5日线被右侧过滤误拦）
      const rowRef = findRowByCodeV49(c);
      if (rowRef && HARD_BLACK_SWAN_RE_V49.test(`${rowRef.black_swan || ""} ${(rowRef.bad_red_reasons || []).join(" ")}`)) continue;
      const v496Hit = evalV496VerifiedHunters(c, qt, anc, rowRef);
      if (v496Hit) {
        const _isFirst496 = recordHunterHitV49(c, qt, cand.ind || anc.ind, v496Hit.patKey, v496Hit.note, true);
        if (_isFirst496) newlyPushBatch.push({ code: c, name: qt.name, chg, px, patKey: v496Hit.patKey, note: v496Hit.note });
        continue;
      }

      // 右侧猎手统一四道防飞刀硬闸 (radar_rules_v1.json#anti_knife_4_hard_gates)
      const _hasEmFlowH = Boolean(emMap && emMap[c]);
      if (amt20 < 6000) continue;
      if (px < resPx && (spaceToRes < 3.8 || ov05 > 18.0)) continue;
      if (px >= resPx && ov05 > 20.0) continue;
      if (g60 > 52.0 || ma10Bias > 11.5 || pullbackFromHigh > 1.2) continue;
      if (px < vwap * 1.0005 || qt.outerRatio < 52.5 || (_hasEmFlowH && (qt.activeNetWan < 120 || qt.calDarkWan < 0))) continue;

      // 拉取分钟序列精验箱体横盘 / 早盘深V / 推土机
      let minPts = (V49.fsCache[c] && (Date.now() - V49.fsCache[c].ts < 25000)) ? V49.fsCache[c].pts : null;
      if (!minPts && (hm >= "09:32")) {
        try {
          const mRes = await Promise.any([fetchTencentMinFast(c), fetchEastmoneyMinFast(c)]);
          minPts = mRes.pts;
          V49.fsCache[c] = { prevClose: prevC, pts: minPts, flowPts: [], ts: Date.now() };
        } catch (_) {}
      }

      // V49.9 净池护栏：彻底物理清退旧版 6 大负期望杂毛与孤立蓄势哨，仅保留 6年双段 S/A 级真猎手 + 全天多词共振写入 hunterArchive 与实时哨舱！
      const _ma5H = Number(anc.ma5 || 0);
      const _ma10H = Number(anc.ma10 || 0);
      const _ma20H = Number(anc.ma20 || 0);
      const _scrH = Number(anc.scr || 0);
      const _b5H = (_ma5H > 0 && prevC > 0) ? ((prevC / _ma5H - 1) * 100) : 0;
      const _effMbH = (typeof getEffectiveMarketBreadthV568 === "function") ? getEffectiveMarketBreadthV568() : ((STATE && STATE.market_breadth) || {});
      const _ztCntH = Number(_effMbH.zt_cnt ?? 0);
      const _dtCntH = Number(_effMbH.dt_cnt ?? 0);
      const _upRatH = Number(_effMbH.up_ratio ?? 50);
      const _isWarmH = (_ztCntH >= 45 && _dtCntH < 15);
      const _isStrongH = (_ztCntH >= 60 && _upRatH >= 50);
      const _openPxH = Number(qt.open || px);
      const _nearMaSup = [_ma5H, _ma10H, _ma20H].some(m => m > 0 && Math.abs((_openPxH - m) / m) * 100 <= 3.0);
      const _vwapH = Number(qt.vwap || 0);
      const _outerH = Number(qt.outerRatio ?? 50);
      const _hslH = Number(qt.hsl || 0);
      const _vrH = Number(qt.vr || 0);
      const _volDumpH = (hm >= "09:32" && _vrH >= 1.8 && _vwapH > 0 && px < _vwapH * 0.996 && _outerH < 50.0);
      const _highOpenHealthyH = (!_volDumpH) && (_vwapH <= 0 || px >= _vwapH * 0.998) && (_openPxH <= 0 || px >= _openPxH * 0.998) && _outerH >= 52.0 && (_hslH === 0 || _hslH < 10.0);

      // 1) 👑 温热深水错杀·严格 (V3.1零未来验真：IS 71.1% / OOS 69.6% · 仅09:25买，尾盘不买)
      if (_isWarmH && !_volDumpH && hm >= "09:25" && hm <= "09:45" && g60 < 15.0 && ov05 <= 15.0 && amt20 >= 8000 && openPct >= -5.0 && openPct <= -2.0 && _nearMaSup) {
        const isFirst = recordHunterHitV49(c, qt, cand.ind || anc.ind, "H_WARM_DEEP_SUP_SUCK", `温热深水错杀·严格(大盘暖+低位低开${openPct.toFixed(1)}%砸均线·仅09:25买)`, true);
        if (isFirst) newlyPushBatch.push({ code: c, name: qt.name, chg, px, patKey: "H_WARM_DEEP_SUP_SUCK", note: `👑温热深水错杀·严格(09:25买·V3.1胜率70%) · 尾盘别买` });
        continue;
      }
      // 2) ⚪ 首板回踩5日线 (辅助观察 · 默认不主动推送；V3.1禁用的打板/抢板/大阴死分支已物理清除)
      if (hm >= "09:35" && hm <= "14:45" && g60 < 15.0 && _b5H >= 4.5 && _scrH >= 14.0 && ov05 <= 15.0 && _ma5H > 0 && qt.low <= _ma5H * 1.012 && px >= _ma5H * 0.995 && qt.outerRatio >= 51.0) {
        recordHunterHitV49(c, qt, cand.ind || anc.ind, "H_FIRST_ZT_MA5_DIP", `低位昨纯首板回踩MA5(${_ma5H.toFixed(2)})承接企稳 · 外盘${qt.outerRatio}%(辅助观察)`, false);
      }
    }

    if (newlyPushBatch.length > 0) {
      pushMergedWechatHunterBatchV49(newlyPushBatch);
    }
  } finally {
    clearTimeout(_haWdV5124);
    _hunterAuditBusy = false;
  }
}

function recordHunterHitV49(code, qt, ind, patKey, note, allowWechat) {
  if (!V499_ALLOWED_HUNTER_KEYS.has(patKey)) return false;
  const bj = getBjNow();
  const bench = HUNTER_6Y_BENCHMARKS_SSOT[patKey] || HUNTER_6Y_BENCHMARKS_SSOT.MULTI_RESONANCE;
  let rec = V49.hunterArchive[code];
  const alreadyHadThisPat = Boolean(rec && rec.patterns && rec.patterns[patKey]);
  if (!rec) {
    rec = { code, name: qt.name || code, ind: ind || "", patterns: {}, lastTs: Date.now(), lastHm: bj.hm, primaryKey: patKey };
    V49.hunterArchive[code] = rec;
  }
  if (!alreadyHadThisPat) {
    rec.patterns[patKey] = {
      hitHm: bj.hm,
      hitTs: Date.now(),
      hitPx: qt.price,
      hitChg: qt.chg,
      note
    };
    rec.lastTs = Date.now();
    rec.lastHm = bj.hm;
    if (patKey !== "PRE_COIL_WHISTLE" || !rec.primaryKey) rec.primaryKey = patKey;
    persistHunterArchiveTodayV49();

    // 0.1秒本地双调合成音 + 语音简报 + 实时提醒舱置顶
    const isWhistle = patKey === "PRE_COIL_WHISTLE";
    playSynthChimeV49(isWhistle ? "whistle" : "hunter");
    if (!isWhistle) {
      speakBriefV49(`猎手命中 ${qt.name}，${bench.shortCn.replace(/[^\u4e00-\u9fa5]/g, "")}`, `HUNTER_${code}`, 180000);
    }
    pushAlertStreamItemV49({
      code,
      name: qt.name || code,
      level: isWhistle ? "whistle" : "buy",
      tag: bench.shortCn,
      msg: `${qt.price.toFixed(2)} (${qt.chg >= 0 ? "+" : ""}${qt.chg.toFixed(2)}%) · ${note}`,
      canAddPool: !V49.starSet.has(code)
    });
    renderAlertRiskCabinV49();
    renderFilterCabinCountsV49();
    if (V49.masterPool === "HUNTER" || V49.masterPool === "ALL") renderLeftPoolCardsV49(false);
    return Boolean(allowWechat && bench.pushEligible);
  }
  return false;
}

/* 同轮多股自动合并 1 条 PushPlus 微信直推 + 附带买价/五档挂单/退出尺 + 同股当日防刷屏冷却 */
async function pushMergedWechatHunterBatchV49(batch) {
  if (!isWechatPushMasterEnabledV49()) return;
  const rawTokens = (localStorage.getItem(KEY_PP_TOKEN_V453) || "").trim();
  if (!rawTokens) return;
  const bj = getBjNow();
  const fresh = batch.filter((it) => {
    if (!isWechatCatEnabledV49(it.patKey)) return false;
    const k = `${bj.ymd}_${it.code}_${it.patKey || "SIG"}`;
    if (it.forcePierce) { V49.ppSentToday[k] = bj.hm; return true; }
    if (V49.ppSentToday[k]) return false;
    V49.ppSentToday[k] = bj.hm;
    return true;
  });
  if (!fresh.length) return;
  try { localStorage.setItem(`DWL_V49_PP_SENT_${bj.ymd}`, JSON.stringify(V49.ppSentToday)); } catch (_) {}

  const trackLabelMap = {
    TRACK_P2_GOLD: "👑 P2跳空黄金主战(6年OOS胜64.6%/尾盘守MA10)",
    TRACK_P1_RELAY: "🔥 P1温热低位高开+1.5%接力(6年OOS胜74.6%/PF3.65)",
    TRACK_P3_LIGHT: "⚡ P3轻套起势3~4灯(6年OOS胜62.6%)"
  };
  const firstTrackTxt = trackLabelMap[fresh[0].patKey] || (HUNTER_6Y_BENCHMARKS_SSOT[fresh[0].patKey] && HUNTER_6Y_BENCHMARKS_SSOT[fresh[0].patKey].shortCn) || "实时买点";
  const title = fresh.length === 1
    ? `🚀 ${firstTrackTxt}：${fresh[0].name}(${fresh[0].code}) ${fresh[0].chg >= 0 ? "+" : ""}${Number(fresh[0].chg || 0).toFixed(1)}%`
    : `🚀 实时买点/风控直报（本轮命中 ${fresh.length} 只合规标的）`;

  const lines = fresh.map((it, idx) => {
    const b = HUNTER_6Y_BENCHMARKS_SSOT[it.patKey] || {};
    const sigTitle = trackLabelMap[it.patKey] || b.fullCn || it.patKey;
    const qtInfo = V49.liveQt[it.code] || {};
    const rul = (typeof getEffectiveRulerForStock === "function") ? getEffectiveRulerForStock(it.code) : {};
    const isSell = it.patKey === "HOLD_RISK";
    const adv = (typeof buildOb5LadderAdviceV496 === "function")
      ? buildOb5LadderAdviceV496(it.code, isSell ? "sell" : "buy", rul.anchorPx || it.px, rul.stopPx || 0, rul.anchorPx || 0)
      : null;
    const orderTxt = adv
      ? (isSell
        ? `买一止盈 **${adv.normPx > 0 ? adv.normPx.toFixed(2) : "--"}** / 买二三防核 **${adv.fastPx > 0 ? adv.fastPx.toFixed(2) : "--"}**`
        : `买一零滑 **${adv.queuePx > 0 ? adv.queuePx.toFixed(2) : "--"}** / 卖一二扫货 **${adv.fastPx > 0 ? adv.fastPx.toFixed(2) : "--"}**(滑≤0.3%)`)
      : "--";
    const exShort = formatExitTrackShortV50(getRecommendedExitTrackV50(it.code));
    const flowLine = `外盘${qtInfo.outerRatio ?? "--"}% ｜ 校准主力${Math.round(qtInfo.calDarkWan || 0)}万 ｜ 东财明盘${Math.round(qtInfo.mingWan || 0)}万`;
    const rLvl = it.riskLevel || (isSell ? "🚨持仓风控警报" : `📏退出尺:${exShort}`);
    return `${idx + 1}. **${it.name} (${it.code})** ｜ 现价 **${Number(it.px || 0).toFixed(2)}** (${Number(it.chg || 0) >= 0 ? "+" : ""}${Number(it.chg || 0).toFixed(2)}%)\n   - 策略与退出：${sigTitle} ｜ ${rLvl}\n   - 买价/止盈止损：参考买价 **${rul.anchorPx > 0 ? rul.anchorPx.toFixed(2) : "--"}** ｜ 止损 **${rul.stopPx > 0 ? rul.stopPx.toFixed(2) : "--"}** ｜ 卖半 **${rul.halfPx > 0 ? rul.halfPx.toFixed(2) : "--"}** ｜ 全清 **${rul.fullPx > 0 ? rul.fullPx.toFixed(2) : "--"}**\n   - 五档挂单：${orderTxt}\n   - 四源资金：${flowLine}\n   - 明细：${it.note}`;
  });
  const content = `### ${title}\n> 时间：${bj.full} ｜ 按6年实证新条件·买带/挂单/退出尺全对齐\n\n${lines.join("\n\n")}\n\n> 提示：点进驾驶舱可一键复制挂单价、加自选或记持仓。`;

  const cleanTitle = String(title || "").replace(/https?:\/\/\S+/g, "").trim();
  const cleanContent = String(content || "").replace(/https?:\/\/\S+/g, "").trim();
  if (typeof sendPushPlusCloudFirstV556 === "function") {
    sendPushPlusCloudFirstV556({ topic: "", title: cleanTitle, content: cleanContent }, null, null, true);
  }
}

/* 盘中四轨新选股条件实时买点哨兵：P2轻套入带 / P2尾盘守MA10 / P1温热高开+1.5% / P3轻套3~4灯 */
function checkFourTrackLiveBuyAlertsV50() {
  if (!isTradingActiveSessionV49()) return;
  const bj = getBjNow();
  if (!V49.sentBuyAlertSet) V49.sentBuyAlertSet = new Set();
  const batch = [];
  let pushedStream = false;

  (STATE.rows || []).forEach((r) => {
    const c = normalizeCode6(r && r.code);
    if (!c || detectCohortV49(r) !== "T1_TODAY" || isExpiredT1PickV50(r)) return;
    if (V49.holdingsMap[c] && !V49.holdingsMap[c].sold) return;
    if (V49.dismissedTodaySet && V49.dismissedTodaySet.has(c)) return;
    const lk = detectThreeLineKeyV49(r);
    if (!lk) return;
    const qt = V49.liveQt[c] || {};
    const px = Number(qt.price || r.price || 0);
    if (!(px > 0)) return;

    const od = getOpenDecisionBreakdown(c, r, qt);
    if (!od.allowTodayBuy) return;
    const anc = ANCHOR_MAP[c] || {};
    const ov05 = Number((r.deep_audit && r.deep_audit.ov_0_5_pct) ?? r.ov05_pct ?? anc.ov05 ?? 99);
    const lgt = Number(r.lights || 0);

    let patKey = "";
    if (lk === "P2_GAP_K3" && (od.codeTag === "IN_DIP_BAND" || od.codeTag === "P2_TAIL_SHRINK_WIN") && ov05 <= 15.0) {
      patKey = "TRACK_P2_GOLD";
    } else if (lk === "P1_ZT_LOW" && od.codeTag === "P1_HIGH_OPEN_RELAY") {
      patKey = "TRACK_P1_RELAY";
    } else if (lk === "P4_QUAD_K3" && od.codeTag === "IN_DIP_BAND" && ov05 <= 15.0 && (lgt === 0 || (lgt >= 3 && lgt <= 4))) {
      patKey = "TRACK_P3_LIGHT";
    }
    if (!patKey) return;

    const dedupKey = `${bj.ymd}_${c}_${od.codeTag}`;
    if (V49.sentBuyAlertSet.has(dedupKey)) return;
    V49.sentBuyAlertSet.add(dedupKey);
    pushedStream = true;

    const nm = String(qt.name || r.name || c).trim();
    const chg = Number(qt.chg || 0);
    playSynthChimeV49("hunter");
    speakBriefV49(`${nm} 触发${od.shortBadge.replace(/[^\u4e00-\u9fa5]/g, "")}`, `BUY4_${c}`, 180000);
    pushAlertStreamItemV49({
      code: c,
      name: nm,
      level: "buy",
      tag: od.shortBadge,
      msg: `${px.toFixed(2)} (${chg >= 0 ? "+" : ""}${chg.toFixed(2)}%) · ${od.reasonCn}`,
      canAddPool: !V49.starSet.has(c)
    });
    batch.push({ code: c, name: nm, chg, px, patKey, note: od.reasonCn });
  });

  if (pushedStream) {
    try { localStorage.setItem(`DWL_V50_BUY_ALERT_SENT_${bj.ymd}`, JSON.stringify(Array.from(V49.sentBuyAlertSet))); } catch (_) {}
  }
  if (batch.length > 0) {
    pushMergedWechatHunterBatchV49(batch);
  }
}

/* ==================== Bug 5 根治：全站统一单一 0~100 综合评分（硬雷自动熔断<=49分）& 3句大白话总评 ==================== */
/* ==================== V51 单一真源：统一筹码压力 + 唯一总裁判官 + 数字化8格体检 ==================== */
function getUnifiedChipAndResV51(code) {
  const c = normalizeCode6(code);
  const row = findRowByCodeV49(c) || {};
  const qt = V49.liveQt[c] || {};
  const anc = ANCHOR_MAP[c] || {};
  const cyq = (V49.cyqMemCache && V49.cyqMemCache[c] && V49.cyqMemCache[c].res) || null;
  const px = Number(qt.price || row.price || anc.c || 0);

  const da = row.deep_audit || {};
  let ov05 = 99;
  let ovSource = "待计算";
  if (cyq && Number.isFinite(Number(cyq.ov05Pct)) && Number(cyq.ov05Pct) >= 0 && Number(cyq.ov05Pct) < 99) {
    ov05 = Number(cyq.ov05Pct);
    ovSource = "260日实算";
  } else if (da.ov_0_5_pct != null && Number.isFinite(Number(da.ov_0_5_pct)) && Number(da.ov_0_5_pct) < 99) {
    ov05 = Number(da.ov_0_5_pct);
    ovSource = "盘后深审";
  } else if (row.ov05_pct != null && Number.isFinite(Number(row.ov05_pct)) && Number(row.ov05_pct) < 99) {
    ov05 = Number(row.ov05_pct);
    ovSource = "选股缓存";
  } else if (anc.ov05 != null && Number.isFinite(Number(anc.ov05)) && Number(anc.ov05) < 99) {
    ov05 = Number(anc.ov05);
    ovSource = "盘前缓存";
  }

  const _v521 = getV521VacuumReswallSsot();
  const _hasLiveCyq = Boolean(cyq && Number(cyq.firstResPx) > 0);
  const _res1Raw = Number(row.res1_px || anc.res1 || 0);
  const _res2Raw = Number(row.res2_px || anc.res2 || 0);
  const res1Type = String((_hasLiveCyq && cyq.res1Type) || row.res1_type || anc.r1_type || "").trim();
  const res1Sources = Array.isArray(row.res1_sources) ? row.res1_sources : [];
  const _minValidRes = px > 0 ? px * 1.005 : 0;
  let resPx = 0;
  let resSource = "默认+3.8%";
  if (_hasLiveCyq && Number(cyq.firstResPx) > _minValidRes) {
    resPx = Number(cyq.firstResPx);
    resSource = (cyq.res1Type || "实时300日首压");
  } else if (_res1Raw > _minValidRes) {
    resPx = _res1Raw;
    resSource = res1Type || "V52.1首压墙";
  } else if (Number(da.first_res_px) > _minValidRes) {
    resPx = Number(da.first_res_px);
    resSource = "盘后首压";
  } else if (Number(anc.res) > _minValidRes) {
    resPx = Number(anc.res);
    resSource = "盘前首压";
  } else if (Number(row.res_price) > _minValidRes) {
    resPx = Number(row.res_price);
    resSource = "选股首压";
  } else if (_res2Raw > _minValidRes) {
    resPx = _res2Raw;
    resSource = "突破旧压·看上方主压";
  } else if (px > 0) {
    resPx = Number((px * 1.038).toFixed(2));
  }
  const distResPct = (px > 0 && resPx > 0) ? (((resPx - px) / px) * 100) : Number(row.dist_res1_pct ?? anc.d_res1 ?? 0);
  const distResAtr = Number(row.dist_res_atr ?? anc.d_atr ?? 0);
  const _vacMin = Number(_v521.vacuum_dist_min_pct ?? 12.0);
  const _rwallMaxAtr = Number(_v521.resonance_wall_max_atr ?? 1.0);
  const isTrueVacuum = Boolean(
    _v521.enabled !== false && (
      row.is_true_vacuum === true || Number(anc.vac) === 1 || (_res1Raw > 0 && distResPct >= _vacMin)
    )
  );
  const isResonanceWall = Boolean(
    _v521.enabled !== false && (
      row.is_resonance_wall === true || Number(anc.rwall) === 1 || (res1Type === "多源共振强墙" && distResAtr > 0 && distResAtr < _rwallMaxAtr)
    )
  );
  const g60 = Number(da.gain60 ?? row.gain60 ?? anc.g60 ?? 0);
  const scr = Number((cyq && cyq.scr) ?? da.scr ?? anc.scr ?? row.scr ?? 0);
  const amt20 = Number(anc.amt20 ?? row.avg_amt20_wan ?? 0);
  const winner = Number((cyq && cyq.winnerPct) ?? row.winner ?? 55);
  const sup010 = Number((cyq && cyq.sup010Pct) ?? da.sup010_pct ?? -1);
  const sup08 = Number((cyq && cyq.sup08Pct) ?? row.sup08_v2 ?? da.sup_0_8_pct ?? anc.sup08 ?? 0);
  const mainPeakPx = Number((cyq && cyq.mainPeakPx) ?? da.main_peak_px ?? 0);
  const sup1Px = _hasLiveCyq ? Number(cyq.sup1Px || 0) : Number(row.sup1_px || anc.sup1 || 0);
  const ov510 = _hasLiveCyq ? Number(cyq.ov510Pct ?? 0) : Number(row.ov510_v2 ?? da.ov_5_10_pct ?? 0);
  const ma5Turn = _hasLiveCyq ? Number(cyq.ma5Turn ?? 0) : Number(row.turn ?? da.ma5_turn ?? 0);
  const dBreak = _hasLiveCyq ? Number(cyq.dBreak ?? 0) : Number(row.d_break ?? da.d_break ?? anc.d_brk ?? 0);
  const dBreakGrade = _hasLiveCyq ? (cyq.dBreakGrade || (dBreak < 0.6 ? "🟢易破" : (dBreak <= 1.2 ? "🟡中压" : (dBreak <= 1.8 ? "🟠偏重" : "🔴贴身铁板")))) : (row.d_break_grade || (dBreak < 0.6 ? "🟢易破" : (dBreak <= 1.2 ? "🟡中压" : (dBreak <= 1.8 ? "🟠偏重" : "🔴贴身铁板"))));
  const dBreakPlain = dBreak < 0.6 ? "🟢轻松好拉" : (dBreak <= 1.2 ? "🟡中等阻力" : (dBreak <= 1.8 ? "🟠上方偏重" : "🔴头顶铁板·极难涨"));
  const dBreakIsIron = _hasLiveCyq ? Boolean(cyq.dBreakIsIron || dBreak > 1.8) : Boolean(row.d_break_is_iron || dBreak > 1.8);
  const ret5Pct = _hasLiveCyq ? Number(cyq.ret5Pct ?? 0) : Number(row.ret5_pct ?? da.ret5_pct ?? anc.ret5 ?? 0);
  const supA = _hasLiveCyq ? Boolean(cyq.supA) : Boolean(row.sup_a || da.sup_a || Number(anc.sup_a) === 1);
  const b1Stop = _hasLiveCyq ? Boolean(cyq.b1Stop) : Boolean(row.b1_stop || da.b1_stop || Number(anc.b1) === 1);
  const falseStop = _hasLiveCyq ? Boolean(cyq.falseStop) : Boolean(row.false_stop || da.false_stop || Number(anc.f_stop) === 1);
  const supPlain = falseStop ? "🔴放量假止跌(没人真接)" : (supA && b1Stop ? "🟢主力底仓托底+放量抄底" : (supA ? `🟢主力底仓托底(5天留存${ret5Pct.toFixed(0)}%)` : (b1Stop ? "🟢放量收脚有人抄底" : "⚪脚下悬空(没筹码垫)")));
  const qTag = _hasLiveCyq ? String(cyq.qTag || (dBreak <= 1.2 ? ((supA || b1Stop) && !falseStop ? "Q1" : "Q3") : ((supA || b1Stop) && !falseStop ? "Q2" : "Q4"))) : String(row.q_tag || da.q_tag || anc.q_tag || (dBreak <= 1.2 ? ((supA || b1Stop) && !falseStop ? "Q1" : "Q3") : ((supA || b1Stop) && !falseStop ? "Q2" : "Q4")));
  const qCn = qTag === "Q1" ? "Ⅰ黄金主升" : (qTag === "Q2" ? "Ⅱ蓄势磨底" : (qTag === "Q3" ? "Ⅲ悬空反抽" : "Ⅳ贴身绞肉"));
  const qPlain = qTag === "Q1" ? "Ⅰ黄金主升(好拉有垫)" : (qTag === "Q2" ? "Ⅱ蓄势磨底(难涨抗跌)" : (qTag === "Q3" ? "Ⅲ悬空反抽(好弹无垫)" : "Ⅳ贴身绞肉(撞墙无底)"));
  const res2Final = _hasLiveCyq ? Number(cyq.res2Px || 0) : Number(_res2Raw || 0);
  const _prevStaticDb = Number(row.d_break ?? anc.d_brk ?? 0);
  const isBreakoutRevived = Boolean(_hasLiveCyq && !dBreakIsIron && dBreak <= 1.0 && (Boolean(row.d_break_is_iron) || (_prevStaticDb >= 1.8 && _prevStaticDb <= 3.5)));

  return {
    isBreakoutRevived,
    ov05: Number(ov05.toFixed(1)),
    ov510: Number(ov510.toFixed(1)),
    ma5Turn: Number(ma5Turn.toFixed(1)),
    ovSource,
    resPx: Number(resPx.toFixed(2)),
    res2Px: Number(res2Final.toFixed(2)),
    sup1Px: Number(sup1Px.toFixed(2)),
    resSource,
    res1Type: res1Type || resSource,
    res1Sources,
    distResPct: Number(distResPct.toFixed(1)),
    distResAtr: Number(distResAtr.toFixed(2)),
    isTrueVacuum,
    isResonanceWall,
    dBreak: Number(dBreak.toFixed(2)),
    dBreakGrade,
    dBreakPlain,
    dBreakIsIron,
    sup08: Number(sup08.toFixed(1)),
    ret5Pct: Number(ret5Pct.toFixed(1)),
    supA,
    b1Stop,
    falseStop,
    supPlain,
    qTag,
    qCn,
    qPlain,
    turnSrc: (cyq && cyq.turnSrc) || "",
    g60: Number(g60.toFixed(1)),
    scr: Number(scr.toFixed(1)),
    amt20,
    winner: Number(winner.toFixed(1)),
    sup010,
    mainPeakPx
  };
}

function buildNextDayBuyPlanTextV51(code, row, rul, sch) {
  const c = normalizeCode6(code);
  const lk = detectThreeLineKeyV49(row);
  const pr = getPoolRule(lk || "P2_GAP_K3");
  const v51 = getV51CombatSsot();
  const baseClose = Number((row && (row.fl_signal_close || row.sys2_signal_close || row.prev_close)) || (row && row.price) || 0);
  const loPct = Number(pr.buy_lo_pct ?? (lk === "P1_ZT_LOW" ? -2.5 : -3.5));
  const hiPct = Number(pr.buy_hi_pct ?? (lk === "P1_ZT_LOW" ? -1.0 : 0.0));
  const loPx = baseClose > 0 ? (baseClose * (1 + loPct / 100)).toFixed(2) : "--";
  const hiPx = baseClose > 0 ? (baseClose * (1 + hiPct / 100)).toFixed(2) : "--";
  const exS = formatExitTrackShortV50(getRecommendedExitTrackV50(c));
  const stopStr = rul.stopPx > 0 ? `${rul.stopPx.toFixed(2)}` : "--";
  const csStr = rul.closeStopPx > 0 ? `${rul.closeStopPx.toFixed(2)}` : "--";
  const halfStr = rul.halfPx > 0 ? `${rul.halfPx.toFixed(2)}` : "--";
  const fullStr = rul.fullPx > 0 ? `${rul.fullPx.toFixed(2)}` : "--";
  const g60 = Number((row && (row.gain60 ?? (row.deep_audit && row.deep_audit.gain60))) ?? (ANCHOR_MAP[c] && ANCHOR_MAP[c].g60) ?? 0);
  const pt = classifyPosTierV51(g60);
  const _nukeLbl = Number(v51.empty_hard_nuke_pct ?? -6.5).toFixed(1);
  const _csLbl = Number(v51.empty_close_stop_pct ?? -3.0).toFixed(1);
  if (lk === "P2_GAP_K3") {
    return `买法：${pt.fullBadge} ${sch.prepShort} 09:25 绿开 -3.5%~0%（${loPx}~${hiPx}元）直接低吸，10:30锁窗；若错过则14:45~14:56缩量绿盘守MA10买｜禁买：红开>+0.5%后砸绿禁接｜防核 ${stopStr}(${_nukeLbl}%)/尾盘损 ${csStr}(${_csLbl}%) / 卖半 ${halfStr}(+4.0%) / 目标 ${fullStr}｜${exS}`;
  }
  if (lk === "P1_ZT_LOW") {
    if (pt.tier === "LOW") {
      return `买法：${pt.fullBadge} ${sch.prepShort} 温热低位高开 +1%~+5.5% 且盘中上攻≥开盘+1.5%确认买（09:35~10:15）；或 09:25~10:15 绿开 -2.5%~-1.0%（${loPx}~${hiPx}元）低吸｜禁买：平开[-1%,+0.5%]或红开砸绿禁接｜防核 ${stopStr}(${_nukeLbl}%)/尾盘损 ${csStr}(${_csLbl}%) / 卖半 ${halfStr} / 目标 ${fullStr}｜${exS}`;
    }
    return `买法：${pt.fullBadge} 中位禁追高开（防三羊马）！仅 ${sch.prepShort} 平/绿开≤+0.5% 回踩 -2.5%~-1.0%（${loPx}~${hiPx}元，10:15锁窗）极轻仓试错｜禁买：高开>+0.5%或平开[-1%,+0.5%]｜防核 ${stopStr}(${_nukeLbl}%)/尾盘损 ${csStr}(${_csLbl}%) / 卖半 ${halfStr} / 目标 ${fullStr}｜${exS}`;
  }
  if (lk === "P4_QUAD_K3") {
    if (pt.tier === "HIGH") {
      return `🚫 ${pt.fullBadge} P3高位（≥35% 6年大面28%）纪律弃买，勿挂单！`;
    }
    return `买法：${pt.fullBadge} ${sch.prepShort} 09:25 绿开 -3.5%~-1.0%（${loPx}~${hiPx}元）轻套低吸，10:30锁窗｜禁买：红开>+0.5%砸绿或满5~6灯过热禁接｜防核 ${stopStr}(${_nukeLbl}%)/尾盘损 ${csStr}(${_csLbl}%) / 卖半 ${halfStr} / 目标 ${fullStr}｜${exS}`;
  }
  return `买法：${pt.fullBadge} ${sch.prepShort} 守均线低吸（参考锚 ${rul.anchorPx > 0 ? rul.anchorPx.toFixed(2) : "--"}元）｜防核 ${stopStr} / 卖半 ${halfStr} / 目标 ${fullStr}｜${exS}`;
}

// V56.8 全市场实时广度/涨跌停/板块主线直拉器（彻底废除用池内低吸股抽样伪造13%红盘率的灾难性Bug！）
let _liveBreadthBusyV568 = false;
async function refreshLiveMarketBreadthV568(force = false) {
  try {
    const bj = (typeof getBjNow === "function") ? getBjNow() : { ymd: "", hm: "15:00", minutesOfDay: 900 };
    const sch = (typeof getPickAndPrepScheduleV51 === "function") ? getPickAndPrepScheduleV51(bj) : { isTodayTrade: false };
    if (!sch.isTodayTrade || bj.hm < "09:25") return V49.liveMarketBreadthV568 || null;
    if (_liveBreadthBusyV568) return V49.liveMarketBreadthV568 || null;
    const prev = V49.liveMarketBreadthV568;
    if (!force && prev && prev.ymd === bj.ymd && (Date.now() - Number(prev.ts || 0) < 25000)) return prev;
    _liveBreadthBusyV568 = true;
    const _rT = (p, ms = 3600) => Promise.race([Promise.resolve(p).catch(() => null), new Promise((r) => setTimeout(() => r(null), ms))]);
    const uIdx = `https://push2.eastmoney.com/api/qt/ulist.np/get?fltt=2&invt=2&secids=1.000001,0.399001,0.899050,1.000300,1.000852&fields=f12,f2,f3,f17,f18,f104,f105,f106&_=${Date.now()}`;
    const fsAll = encodeURIComponent("m:0+t:6,m:0+t:80,m:1+t:2,m:1+t:23,m:0+t:81+s:2048");
    const uZt = `https://push2.eastmoney.com/api/qt/clist/get?pn=1&pz=150&po=1&np=1&fltt=2&invt=2&fid=f3&fs=${fsAll}&fields=f12,f14,f3,f100&_=${Date.now()}`;
    const uDt = `https://push2.eastmoney.com/api/qt/clist/get?pn=1&pz=150&po=0&np=1&fltt=2&invt=2&fid=f3&fs=${fsAll}&fields=f12,f14,f3&_=${Date.now()}`;
    const [jsIdx, jsZt, jsDt] = await Promise.all([
      _rT(fetchEastmoneyJsonWithJsonpV51(uIdx, 3400), 3800),
      _rT(fetchEastmoneyJsonWithJsonpV51(uZt, 3400), 3800),
      _rT(fetchEastmoneyJsonWithJsonpV51(uDt, 3400), 3800),
    ]);
    let upCnt = 0, dnCnt = 0, flatCnt = 0, shChg = null, hs300Chg = null, zz1000Chg = null;
    const idxList = (jsIdx && jsIdx.data && jsIdx.data.diff) || [];
    idxList.forEach((d) => {
      const id = String(d && d.f12 || "");
      if (id === "000001" || id === "399001" || id === "899050") {
        upCnt += Math.max(0, Number(d && d.f104 || 0));
        dnCnt += Math.max(0, Number(d && d.f105 || 0));
        flatCnt += Math.max(0, Number(d && d.f106 || 0));
      }
      if (id === "000001" && Number.isFinite(Number(d.f3))) shChg = Number(d.f3);
      if (id === "000300" && Number.isFinite(Number(d.f3))) hs300Chg = Number(d.f3);
      if (id === "000852" && Number.isFinite(Number(d.f3))) zz1000Chg = Number(d.f3);
    });
    const tot = upCnt + dnCnt;
    if (tot < 3500) return prev || null;
    const upRatio = Number(((upCnt / tot) * 100).toFixed(1));
    let ztCnt = 0, dtCnt = 0;
    const secZtMap = {};
    const ztList = (jsZt && jsZt.data && jsZt.data.diff) || [];
    ztList.forEach((d) => {
      const c = String(d && d.f12 || "").trim();
      const nm = String(d && d.f14 || "");
      const chg = Number(d && d.f3);
      if (!c || !Number.isFinite(chg)) return;
      const isSt = /ST/i.test(nm) || nm.startsWith("*");
      const thr = /^[489]/.test(c) ? 29.5 : (/^(30|68)/.test(c) ? 19.5 : (isSt ? 4.85 : 9.75));
      if (chg >= thr) {
        ztCnt++;
        const ind = String(d && d.f100 || "").trim();
        if (ind && ind !== "-") secZtMap[ind] = (secZtMap[ind] || 0) + 1;
      }
    });
    const dtList = (jsDt && jsDt.data && jsDt.data.diff) || [];
    dtList.forEach((d) => {
      const c = String(d && d.f12 || "").trim();
      const nm = String(d && d.f14 || "");
      const chg = Number(d && d.f3);
      if (!c || !Number.isFinite(chg)) return;
      const isSt = /ST/i.test(nm) || nm.startsWith("*");
      const thr = /^[489]/.test(c) ? 29.5 : (/^(30|68)/.test(c) ? 19.5 : (isSt ? 4.85 : 9.75));
      if (chg <= -thr) dtCnt++;
    });
    const hotGe4 = Object.keys(secZtMap)
      .filter((k) => secZtMap[k] >= 4)
      .sort((a, b) => secZtMap[b] - secZtMap[a])
      .map((k) => ({ name: k, zt_cnt: secZtMap[k] }));
    const lockedOpenRatio = (prev && prev.ymd === bj.ymd && prev.lockedOpenRatio != null)
      ? prev.lockedOpenRatio
      : ((bj.hm >= "09:25" && bj.hm <= "09:35") ? upRatio : null);
    const snap = {
      valid: true,
      ymd: bj.ymd,
      hm: bj.hm,
      up_cnt: upCnt,
      down_cnt: dnCnt,
      flat_cnt: flatCnt,
      up_ratio: upRatio,
      open_up_ratio: lockedOpenRatio != null ? lockedOpenRatio : upRatio,
      lockedOpenRatio,
      zt_cnt: jsZt && jsZt.data ? ztCnt : Number((prev && prev.zt_cnt) || 0),
      dt_cnt: jsDt && jsDt.data ? dtCnt : Number((prev && prev.dt_cnt) || 0),
      sector_zt_map: Object.keys(secZtMap).length ? secZtMap : ((prev && prev.sector_zt_map) || {}),
      hot_sectors_ge4: hotGe4,
      sh_chg: shChg,
      hs300_chg: hs300Chg,
      zz1000_chg: zz1000Chg,
      small_vs_big_spread_pct: (zz1000Chg != null && hs300Chg != null) ? Number((zz1000Chg - hs300Chg).toFixed(2)) : null,
      src: lockedOpenRatio != null ? `全A股${tot}家09:25实时(三市)` : `全A股${tot}家实时广度(三市)`,
      ts: Date.now()
    };
    const changed = !prev || prev.ymd !== snap.ymd || Math.abs(Number(prev.up_ratio || 0) - snap.up_ratio) >= 2.0 || prev.zt_cnt !== snap.zt_cnt || prev.dt_cnt !== snap.dt_cnt;
    V49.liveMarketBreadthV568 = snap;
    if (changed) {
      try { updateTopClockAndMacroPillsV49(); } catch (_) {}
      try { if (typeof renderLeftPoolCardsV49 === "function") renderLeftPoolCardsV49(false); } catch (_) {}
    }
    return snap;
  } catch (_) {
    return V49.liveMarketBreadthV568 || null;
  } finally {
    _liveBreadthBusyV568 = false;
  }
}

function getEffectiveMarketBreadthV568() {
  const bj = (typeof getBjNow === "function") ? getBjNow() : { ymd: "", hm: "15:00" };
  const sch = (typeof getPickAndPrepScheduleV51 === "function") ? getPickAndPrepScheduleV51(bj) : { isTodayTrade: false };
  const e3 = (typeof STATE !== "undefined" && STATE && STATE.e3_emotion_gate) || {};
  const mb = (typeof STATE !== "undefined" && STATE && STATE.market_breadth) || {};
  const v525 = (typeof STATE !== "undefined" && STATE && STATE.v525_s_tier_summary) || {};
  const live = V49.liveMarketBreadthV568;
  if (sch.isTodayTrade && bj.hm >= "09:25" && live && live.valid && live.ymd === bj.ymd) {
    return {
      isLive: true,
      ymd: live.ymd,
      hm: live.hm,
      up_ratio: live.up_ratio,
      open_up_ratio: live.open_up_ratio,
      zt_cnt: live.zt_cnt,
      dt_cnt: live.dt_cnt,
      sector_zt_map: live.sector_zt_map || {},
      hot_sectors_ge4: live.hot_sectors_ge4 || [],
      prev_up_ratio: Number(v525.up_ratio ?? mb.up_ratio ?? e3.up_ratio ?? 50),
      src: live.src || "全A股实时广度"
    };
  }
  const prevUp = Number(mb.up_cnt || mb.up || 0), prevDn = Number(mb.down_cnt || mb.down || 0);
  const stUpRatio = (prevUp + prevDn) > 0 ? Number(((prevUp / (prevUp + prevDn)) * 100).toFixed(1)) : Number(v525.up_ratio ?? e3.up_ratio ?? mb.up_ratio ?? 50);
  return {
    isLive: false,
    ymd: String((STATE && STATE.trade_date) || "").slice(0, 10),
    hm: bj.hm,
    up_ratio: stUpRatio,
    open_up_ratio: mb.open_up_ratio != null && Number.isFinite(Number(mb.open_up_ratio)) ? Number(mb.open_up_ratio) : null,
    zt_cnt: Number(e3.zt_cnt ?? mb.zt_cnt ?? mb.limit_up_cnt ?? 0),
    dt_cnt: Number(e3.dt_cnt ?? mb.dt_cnt ?? mb.limit_down_cnt ?? 0),
    sector_zt_map: (STATE && STATE.sector_zt_map) || {},
    hot_sectors_ge4: Array.isArray(v525.hot_sectors_ge4) ? v525.hot_sectors_ge4 : [],
    prev_up_ratio: stUpRatio,
    src: "后端收盘快照"
  };
}

// V56.8 纯净 09:25 竞价红盘率读取器（严禁再用池内低吸股抽样！仅采信全A股实时广度或当日后端09:25全市场快照）
function getLive0925OpenBreadthV536() {
  try {
    const bj = (typeof getBjNow === "function") ? getBjNow() : { ymd: "", hm: "15:00" };
    const sch = (typeof getPickAndPrepScheduleV51 === "function") ? getPickAndPrepScheduleV51(bj) : { isTodayTrade: false };
    const mb = (typeof STATE !== "undefined" && STATE && STATE.market_breadth) ? STATE.market_breadth : {};
    const stDate = String((STATE && (STATE.trade_date || STATE.date)) || "").slice(0, 10);
    if (mb.open_up_ratio != null && Number.isFinite(Number(mb.open_up_ratio)) && (!sch.isTodayTrade || bj.hm < "09:25" || stDate === bj.ymd)) {
      return { valid: true, ratio: Number(mb.open_up_ratio), src: "全市场09:25快照" };
    }
    const live = V49.liveMarketBreadthV568;
    if (sch.isTodayTrade && bj.hm >= "09:25" && live && live.valid && live.ymd === bj.ymd && Number.isFinite(Number(live.open_up_ratio))) {
      return { valid: true, ratio: Number(live.open_up_ratio), src: live.src || "全A股实时广度" };
    }
  } catch (_) {}
  return { valid: false, ratio: null, src: "待全市场09:25快照" };
}

// V56.8 统一实盘防守/解冻裁决器（彻底终结周五静态 is_gray 锁死周一可买好票的 Bug！）
function evalLivePoolDefenseV568(rec, chip, kind = "AN") {
  const effMb = getEffectiveMarketBreadthV568();
  const ouObj = getLive0925OpenBreadthV536();
  const prevUpR = Number(effMb.prev_up_ratio ?? 50);
  const liveUpR = Number(effMb.up_ratio ?? prevUpR);
  const is0925Unfreeze = Boolean((ouObj.valid && ouObj.ratio >= 55.0) || (effMb.isLive && liveUpR >= 55.0));
  const is0925Weak = Boolean(ouObj.valid && ouObj.ratio < 35.0);
  const dualCtrlAOk = ouObj.valid ? ((prevUpR >= 40.0 && ouObj.ratio >= 35.0) || ouObj.ratio >= 55.0) : (prevUpR >= 40.0);
  const isWeakMktDef = Boolean(prevUpR < 40.0 && !is0925Unfreeze);
  const dbVal = (chip && Number.isFinite(chip.dBreak) && chip.dBreak > 0)
    ? chip.dBreak
    : Number((rec && rec.d_break != null && Number.isFinite(Number(rec.d_break))) ? rec.d_break : (chip && Number.isFinite(chip.dBreak) ? chip.dBreak : 0.5));
  const dbLightOk = Boolean(Number.isFinite(dbVal) && dbVal >= 0 && dbVal <= 0.8 && !(chip && chip.dBreakIsIron));
  const rawGray = Boolean(rec && rec.is_gray);
  const rawReason = String((rec && rec.gray_reason) || "");
  const hasHardStockDefect = Boolean(
    rawGray && (
      /上影|长上影|铁板|高位|g60|炸板|分歧|DW_BOTH|极阳兑现|跌停|黑天鹅|禁买|排雷|破位/.test(rawReason) ||
      (rec && rec.track_key === "DW_BOTH")
    )
  );
  const onlyMarketGray = Boolean(rawGray && !hasHardStockDefect);
  const secZt = Number((rec && rec.sector_zt_cnt) || 0);
  const liveSecZt = Number((effMb.sector_zt_map && rec && rec.ind && effMb.sector_zt_map[rec.ind]) || 0);
  const effSecZt = Math.max(secZt, liveSecZt);

  if (kind === "KW") {
    const unfrozen = Boolean(is0925Unfreeze && dbLightOk && !hasHardStockDefect && (effSecZt >= 1 || effMb.isLive));
    const isDef = Boolean(hasHardStockDefect || ((onlyMarketGray || isWeakMktDef) && !unfrozen));
    return { isDef, unfrozen, is0925Weak, is0925Unfreeze, prevUpR, liveUpR, ouObj, dbVal, reason: isDef ? (rawReason || `大盘广度${prevUpR.toFixed(0)}%<40%(今09:25红盘≥55%自动解冻)`) : "" };
  }
  if (kind === "AN") {
    const isSvbBleed = /小盘.*失血/.test(rawReason);
    const isExtremeReversal65 = Boolean((ouObj.valid && ouObj.ratio >= 65.0) || (effMb.isLive && liveUpR >= 65.0));
    const canUnfreezeAn = isSvbBleed ? isExtremeReversal65 : is0925Unfreeze;
    const unfrozen = Boolean(canUnfreezeAn && dbLightOk && !hasHardStockDefect);
    const blockedByDualA = Boolean(!dualCtrlAOk || is0925Weak);
    const isDef = Boolean(hasHardStockDefect || (onlyMarketGray && !unfrozen) || (blockedByDualA && !unfrozen));
    const reason = hasHardStockDefect
      ? rawReason
      : (is0925Weak
        ? `今日全市场红盘仅${ouObj.ratio.toFixed(0)}%<35%（双控A停火）`
        : (rawReason || (isSvbBleed
          ? "V55小盘失血防守(需09:25全市场红盘≥65%极阴转极阳解冻)"
          : `昨广度${prevUpR.toFixed(0)}%<40%(今09:25全市场红盘≥55%自动解冻)`)));
    return { isDef, unfrozen, is0925Weak, is0925Unfreeze: canUnfreezeAn, prevUpR, liveUpR, ouObj, dbVal, reason: isDef ? reason : "" };
  }
  return { isDef: rawGray, unfrozen: false, is0925Weak, is0925Unfreeze, prevUpR, liveUpR, ouObj, dbVal, reason: rawReason };
}

// V56.9 统一三类交易时机徽章（让每张票一眼分清：昨选留今日09:25买 / 今选今日14:50尾盘买 / 今选次日09:25买）
function buildSignalWindowBadgeV569(sigDate, isTailToday = false, bj = null, sch = null) {
  const _bj = bj || (typeof getBjNow === "function" ? getBjNow() : { ymd: "", minutesOfDay: 900 });
  const _sch = sch || (typeof getPickAndPrepScheduleV51 === "function" ? getPickAndPrepScheduleV51(_bj) : { isTodayTrade: false });
  const sd = String(sigDate || "").slice(0, 10);
  if (!sd) return "";
  const shortSd = sd.slice(5);
  const nextD = (typeof getNextTradingDayV51 === "function") ? String(getNextTradingDayV51(sd) || "").slice(5) : "次日";
  const isTodaySig = Boolean(_bj.ymd && sd === _bj.ymd);
  let text = "";
  let style = "";
  if (isTailToday) {
    if (isTodaySig) {
      text = `⏰${shortSd}选 → 今日14:50尾盘买`;
      style = "background:rgba(16,185,129,0.20);border:1px solid rgba(52,211,153,0.60);color:#6ee7b7;";
    } else {
      text = `📅上日${shortSd}尾盘信号(已过期)`;
      style = "background:rgba(148,163,184,0.18);border:1px solid rgba(148,163,184,0.45);color:#cbd5e1;";
    }
  } else if (isTodaySig || (_bj.ymd && sd > _bj.ymd)) {
    text = `🔵${shortSd}选 → 次日(${nextD})09:25买`;
    style = "background:rgba(56,189,248,0.18);border:1px solid rgba(56,189,248,0.55);color:#bae6fd;";
  } else {
    text = _sch.isTodayTrade ? `📅${shortSd}选 → 今日09:25执行` : `📅${shortSd}选 → 下一交易日09:25执行`;
    style = "background:rgba(245,158,11,0.18);border:1px solid rgba(251,191,36,0.56);color:#fde68a;";
  }
  return `<span style="display:inline-block;padding:1px 6px;border-radius:99px;font-size:10.3px;font-weight:900;margin:0 4px 3px 0;${style}">${esc(text)}</span>`;
}

// V56.8 动态 09:25 实时验真徽章（周一盘中绝不再傻显示周五静态的「⏳待次日09:25验真」！）
function buildLive0925VerifyBadgeV568(rec, qt, bj, sch) {
  const sigD = String((rec && rec.signal_date) || (STATE && STATE.trade_date) || "").slice(0, 10);
  const isLiveToday = Boolean(sch && sch.isTodayTrade && Number(bj && bj.minutesOfDay || 0) >= 565 && !(sigD && sigD >= bj.ymd));
  if (!isLiveToday) {
    return { isLiveToday: false, text: "⏳待次日09:25验真", style: "background:rgba(56,189,248,0.14);border:1px solid rgba(56,189,248,0.42);color:#7dd3fc;" };
  }
  const openPx = Number(qt && qt.open || 0);
  const prevC = Number((qt && qt.prevClose) || (rec && (rec.prev_close || rec.price)) || 0);
  const curPx = Number(qt && qt.price || 0);
  if (!(openPx > 0 && prevC > 0)) {
    return { isLiveToday: true, text: "📡今日09:25验真中", style: "background:rgba(248,207,92,0.16);border:1px solid rgba(248,207,92,0.48);color:#fde68a;" };
  }
  const openPct = ((openPx - prevC) / prevC) * 100;
  const curChg = curPx > 0 ? ((curPx - prevC) / prevC) * 100 : openPct;
  const lo = Number((rec && rec.buy_lo_pct != null) ? rec.buy_lo_pct : -5.0);
  const hi = Number((rec && rec.buy_hi_pct != null) ? rec.buy_hi_pct : -1.5);
  const ouObj = getLive0925OpenBreadthV536();
  const strongHi = (ouObj.valid && ouObj.ratio >= 55.0 && hi < 1.0) ? 1.0 : hi;
  if (openPct >= lo && openPct <= strongHi) {
    return {
      isLiveToday: true,
      text: `🎯今日09:25已落带(开${openPct >= 0 ? "+" : ""}${openPct.toFixed(1)}%·现${curChg >= 0 ? "+" : ""}${curChg.toFixed(1)}%)`,
      style: "background:rgba(16,185,129,0.20);border:1px solid rgba(52,211,153,0.62);color:#6ee7b7;"
    };
  }
  if (openPct > strongHi) {
    return {
      isLiveToday: true,
      text: `🚀今日开${openPct >= 0 ? "+" : ""}${openPct.toFixed(1)}%超买带(现${curChg >= 0 ? "+" : ""}${curChg.toFixed(1)}%)`,
      style: "background:rgba(249,115,22,0.18);border:1px solid rgba(249,115,22,0.55);color:#fdba74;"
    };
  }
  return {
    isLiveToday: true,
    text: `⚠️今日低开${openPct.toFixed(1)}%破买带`,
    style: "background:rgba(148,163,184,0.18);border:1px solid rgba(148,163,184,0.45);color:#cbd5e1;"
  };
}

function evalUnifiedBuyVerdictV51(code) {
  const c = normalizeCode6(code);
  const row = findRowByCodeV49(c) || {};
  const qt = V49.liveQt[c] || {};
  const anc = ANCHOR_MAP[c] || {};
  const bj = getBjNow();
  const sch = getPickAndPrepScheduleV51(bj);
  const nm = getStockDisplayNameV51(c, row, qt, anc);
  const board = classifyStockBoardV49(c, nm);
  const chip = getUnifiedChipAndResV51(c);
  const hold = (V49.holdingsMap[c] && !V49.holdingsMap[c].sold) ? V49.holdingsMap[c] : null;
  const hRec = (V49.hunterArchive && V49.hunterArchive[c]) || null;
  const lineKey = detectThreeLineKeyV49(row);
  const cohort = detectCohortV49(row);
  const od = lineKey ? getOpenDecisionBreakdown(c, row, qt) : null;

  const px = Number(qt.price || row.price || anc.c || 0);
  const prevC = Number(qt.prevClose || row.prev_close || (row.fl_signal_close || row.sys2_signal_close) || anc.c || px);
  const baseClose = Number((row && (row.fl_signal_close || row.sys2_signal_close)) || prevC || px);
  const vwap = Number(qt.vwap || row.live_vwap || 0);
  const openPx = Number(qt.open || row.open || 0);
  const openPct = (prevC > 0 && openPx > 0) ? ((openPx - prevC) / prevC) * 100 : (px > 0 && prevC > 0 ? ((px - prevC) / prevC) * 100 : 0);
  const chg = (prevC > 0 && px > 0) ? ((px - prevC) / prevC) * 100 : Number(qt.chg || row.change_pct || 0);
  const vwapDiffPct = (vwap > 0 && px > 0) ? (((px - vwap) / vwap) * 100) : 0;
  const hsl = Number(qt.hsl ?? row.turnover ?? row.hsl ?? 0);
  const outerR = Number(qt.outerRatio ?? 50);
  const calDarkW = Number(qt.calDarkWan ?? (row.lw_3layer && row.lw_3layer.ap_wan) ?? (V49.darkInflowMap && V49.darkInflowMap[c] && V49.darkInflowMap[c].an_wan) ?? 0);
  const mingW = Number(qt.mingWan ?? qt.mainNetWan ?? (row.lw_3layer && row.lw_3layer.mp_wan) ?? (V49.darkInflowMap && V49.darkInflowMap[c] && V49.darkInflowMap[c].ming_wan) ?? 0);
  const ma5 = Number(anc.ma5 || row.ma5_px || 0);

  const swanTxt = `${row.black_swan || ""} ${(row.bad_red_reasons || []).join(" ")}`;
  const hitBlackSwan = HARD_BLACK_SWAN_RE_V49.test(swanTxt) || Boolean(row.has_fatal_risk);
  const knifeCheck = chg < -2.5 ? evalUnderwaterAntiKnife4Gates(c, qt, anc, row) : { isFishingKnifeTrap: chip.g60 >= 48 && chg < -4.5 };
  const hitKnife = Boolean(knifeCheck && knifeCheck.isFishingKnifeTrap);
  const hitSt = board.isSt;
  const hit2B = isPromoted2B(row);

  const failReasons = [];
  const passItems = [];
  const addFail = (label, curVal, ruleVal, verifiedTag, level = "red") => {
    failReasons.push({ label, curVal, ruleVal, verifiedTag, level });
  };
  const addPass = (label, curVal, ruleVal, verifiedTag) => {
    passItems.push({ label, curVal, ruleVal, verifiedTag });
  };

  let canBuyNow = false;
  let qualTier = 1;
  let verdictTone = "wait";
  let verdictBadge = "⚪观望等信号";
  let verdictSummary = "";

  if (hold) {
    const hg = evalHoldingGuardV278(c, hold, qt, row);
    canBuyNow = false;
    qualTier = 2;
    verdictTone = "hold";
    verdictBadge = hg.badge;
    verdictSummary = `💼 实盘在持（成本 ${hold.hold_cost}元，浮盈 ${hg.pnlPct >= 0 ? "+" : ""}${hg.pnlPct.toFixed(2)}%）：${hg.actionCn}`;
  } else {
    if (hitBlackSwan) addFail("硬黑天鹅/立案解禁", swanTxt.trim().slice(0, 24) || "命中硬雷", "无硬雷", "6年实证", "red");
    if (hitKnife) addFail("高位退潮飞刀", `g60 ${chip.g60.toFixed(1)}% / ${chg.toFixed(1)}%`, "无退潮飞刀", "6年实证", "red");
    if (hitSt) addFail("ST退市风险", nm, "非ST主板", "6年实证", "red");
    if (hit2B) addFail("二连板越界", "已2连板", "仅纯首板", "6年实证", "red");
    if (chip.dBreakIsIron) addFail("🔴头顶套牢铁板(极难涨)", `需${chip.dBreak.toFixed(1)}天换手啃穿(超1.8红线)`, "≤1.8天", "筹码双尺", "red");
    if (chip.falseStop) addFail("🔴放量假止跌(没人真接)", `放量破均价·底仓留存${chip.ret5Pct.toFixed(0)}%`, "有真承接", "筹码双尺", "red");
    if (lineKey && row.unified_verdict && row.unified_verdict.is_blocked) {
      const _bkReason = String(row.unified_verdict.block_reason || row.unified_verdict.verdict_cn || "后端风控拦截");
      addFail("后端三线硬拦截", _bkReason.slice(0, 28), "通过三线总审", "后端SSOT", "red");
    }
    const _lw3HeavyRedV523 = Boolean(
      lineKey && row.lw_3layer && String(row.lw_3layer.tier || "") === "red"
      && !(qt && qt.isLimitUpSealed) && !row.is_zt
      && !(mingW > 0 && calDarkW >= 0)
      && ((Number(row.lw_3layer.ap_pct) <= -4.5) || (Number(row.lw_3layer.tot_pct) <= -5.5))
    );
    if (_lw3HeavyRedV523) {
      addFail("暗盘重度出逃", String(row.lw_3layer.day_badge || "暗盘重度出逃"), "未破-4.5%/-5.5%", "暗盘风控", "red");
    }

    if (lineKey && od) {
      const _banCodes = new Set([
        "LIMIT_UP_SEALED", "RED_OPEN_ABANDON", "RED_OPEN_JUMP_BAN",
        "VOL_BREAK_VWAP_LOCK", "CLOCK_LOCKED", "DEEP_BREAK_WAIT",
        "HIGH_POS_P1_BAN", "P3_HIGH_POS_BAN", "P3_OVERHEAT_LIGHTS_BAN", "HEAVY_TRAP_DEMOTE", "TAIL_1435_SNEAK_BAN"
      ]);
      if ((cohort === "T0_NEXT" && !isPreLaunchWatchOnlyV497(c, row)) || od.codeTag === "PRE_OPEN_WAIT") {
        if (chip.ov05 <= 15.0) {
          addPass("次日备战轻套达标", `${chip.ov05.toFixed(1)}%`, "≤15.0%", "6年实证");
        } else {
          addPass("次日备战池观察", `近套 ${chip.ov05.toFixed(1)}%`, "≤15%主攻", "6年实证");
        }
        if (failReasons.length > 0) {
          canBuyNow = false; qualTier = 0; verdictTone = "ban";
          verdictBadge = `🚫禁止买 · ${failReasons[0].label}`;
        } else if (od.codeTag === "PRE_OPEN_WAIT") {
          canBuyNow = false; qualTier = chip.ov05 <= 15.0 ? 2 : 1; verdictTone = "lock";
          verdictBadge = "⏳今日09:25备战";
        } else {
          canBuyNow = false; qualTier = chip.ov05 <= 15.0 ? 2 : 1; verdictTone = "lock";
          verdictBadge = `🔒${sch.pickWd}选·${sch.prepShort}买`;
        }
        verdictSummary = `${verdictBadge} · ${od.reasonCn}`;
      } else if (_banCodes.has(od.codeTag)) {
        addFail(od.shortBadge.replace(/^[🔴🚫⚪⚠️⏰🔒🚀]+\s*/, ""), od.reasonCn, "符合买点纪律", "6年实证", "red");
        canBuyNow = false; qualTier = 0; verdictTone = "ban";
        verdictBadge = `🚫禁止买 · ${od.shortBadge}`;
        verdictSummary = `🔴 当前禁止买入（${failReasons.length}项拦截：${failReasons.map(x => x.label).join("；")}）`;
      } else if (failReasons.length > 0) {
        canBuyNow = false; qualTier = 0; verdictTone = "ban";
        verdictBadge = `🚫禁止买 · ${failReasons[0].label}`;
        verdictSummary = `🔴 当前禁止买入（${failReasons.length}项硬雷：${failReasons.map(x => x.label).join("；")}）`;
      } else if (od.allowTodayBuy && !sch.isAfterCloseOrOffDay) {
        canBuyNow = true;
        qualTier = (cohort === "T1_TODAY" && chip.ov05 > 15.0) ? 1 : 2;
        verdictTone = "buy";
        verdictBadge = od.shortBadge;
        addPass("三线买点条件触发", od.shortBadge, "带内/确认达标", "6年实证");
        verdictSummary = `🟢 ${od.shortBadge} · ${od.reasonCn}`;
      } else {
        canBuyNow = false; qualTier = 1; verdictTone = sch.isAfterCloseOrOffDay ? "lock" : "wait";
        verdictBadge = sch.isAfterCloseOrOffDay ? (sch.isPreOpenWorkday ? "⏳盘前·待09:25竞价" : `🔒已收盘·${sch.prepShort}再看`) : od.shortBadge;
        verdictSummary = `${verdictBadge} · ${od.reasonCn}`;
      }
    } else if (hRec && hRec.primaryKey) {
      const pk = hRec.primaryKey;
      const hb = HUNTER_6Y_BENCHMARKS_SSOT[pk] || {};
      if (pk === "H_FIRST_ZT_MA5_DIP") {
        if (ma5 > 0 && px > 0 && px < ma5 * 0.995) addFail("跌破5日均线", `${px.toFixed(2)}元`, `≥ ${ma5.toFixed(2)}元`, "6年实证", "red");
        else addPass("回踩5日线企稳", `${px > 0 ? px.toFixed(2) : "--"}元`, `≥ ${ma5 > 0 ? ma5.toFixed(2) : "--"}元`, "6年实证");
        if (outerR < 51.0) addFail("外盘主动买不足", `${outerR.toFixed(1)}%`, "≥ 51.0%", "盘口防坑", "red");
        else addPass("外盘承接达标", `${outerR.toFixed(1)}%`, "≥ 51.0%", "盘口防坑");
        if (hsl > 10.5) addFail("换手率偏高", `${hsl.toFixed(1)}%`, "≤ 10.5%", "盘口防坑", "red");
        else addPass("换手可控", `${hsl.toFixed(1)}%`, "≤ 10.5%", "盘口防坑");
      } else if (pk === "H_WARM_DEEP_SUP_SUCK") {
        if (chip.g60 >= 15.0) addFail("60日位置偏高", `${chip.g60.toFixed(1)}%`, "< 15.0%", "6年实证", "red");
        else addPass("60日低位", `${chip.g60.toFixed(1)}%`, "< 15.0%", "6年实证");
        if (chip.ov05 > 15.0) addFail("近0~5%套牢偏重", `${chip.ov05.toFixed(1)}%`, "≤ 15.0%", "6年实证", "red");
        else addPass("近0~5%轻套", `${chip.ov05.toFixed(1)}%`, "≤ 15.0%", "6年实证");
        if (openPct < -5.5 || openPct > -1.5) addFail("开盘幅度越界", `${openPct.toFixed(2)}%`, "[-5.5%, -1.5%]", "6年实证", "red");
        else addPass("深水错杀开幅达标", `${openPct.toFixed(2)}%`, "[-5.5%, -1.5%]", "6年实证");
      } else if (pk === "DEEP_WATER_PRY") {
        const g4 = evalUnderwaterAntiKnife4Gates(c, qt, anc, row);
        if (!g4.passed) addFail("深水撬板4闸未过", g4.reason, "过四道防飞刀铁闸", "盘口防坑", "red");
        else addPass("深水撬板4闸通过", g4.reason, "站稳均线", "盘口防坑");
      } else if (pk === "PRE_COIL_WHISTLE") {
        verdictTone = "wait";
        verdictBadge = "🟡紧盯箱顶突破";
        verdictSummary = "🟡 蓄势预备哨：未突破箱顶前不抢跑，站稳均线且外盘≥53%再看。";
      } else {
        if (vwap > 0 && px < vwap * 0.996) addFail("跌破分时均价线", `${px.toFixed(2)}元`, `≥ ${vwap.toFixed(2)}元`, "盘口防坑", "red");
        else addPass("站稳分时均价线", `${px > 0 ? px.toFixed(2) : "--"}元`, `≥ ${vwap > 0 ? vwap.toFixed(2) : "--"}元`, "盘口防坑");
      }

      if (failReasons.length > 0) {
        canBuyNow = false;
        qualTier = 0;
        verdictTone = "ban";
        verdictBadge = `🚫禁止买 · ${failReasons[0].label}`;
        verdictSummary = `🔴 当前禁止买入（${failReasons.length}项未达标：${failReasons.map(x => `${x.label}[${x.curVal}]`).join("；")}）`;
      } else if (pk === "PRE_COIL_WHISTLE") {
        canBuyNow = false;
        qualTier = 1;
      } else {
        canBuyNow = !sch.isAfterCloseOrOffDay;
        qualTier = 2;
        verdictTone = sch.isAfterCloseOrOffDay ? "lock" : "buy";
        verdictBadge = sch.isAfterCloseOrOffDay ? `🔒已收盘·${sch.prepShort}复核` : "🟢右侧达标可买";
        verdictSummary = sch.isAfterCloseOrOffDay
          ? `🔒 【${hb.fullCn || pk}】盘后已收盘，${failReasons.length}项拦截；${sch.prepShort}开盘重新复核均价线与外盘。`
          : `🟢 【${hb.fullCn || pk}】全部实盘体检通过，守分时均价线(${vwap > 0 ? vwap.toFixed(2) : "--"}元)控仓跟随不追涨停。`;
      }
    } else {
      const _adEval = (V49.auctionDualMap && V49.auctionDualMap[c]) || null;
      const _kwEval = (V49.kwResonanceMap && V49.kwResonanceMap[c]) || null;
      const _anEval = (V49.antiNukeLongLegMap && V49.antiNukeLongLegMap[c]) || null;
      const _xsEval = (V49.xushiTailMap && V49.xushiTailMap[c]) || null;
      const _mbEval = (typeof STATE !== "undefined" && STATE && STATE.market_breadth) ? STATE.market_breadth : {};
      const _v525SumEval = (typeof STATE !== "undefined" && STATE && STATE.v525_s_tier_summary) ? STATE.v525_s_tier_summary : {};
      const _upRatEval = Number(_v525SumEval.up_ratio ?? _mbEval.up_ratio ?? 50);
      const _ou0925Obj = (typeof getLive0925OpenBreadthV536 === "function") ? getLive0925OpenBreadthV536() : { valid: false, ratio: null };
      const _is0925UnfreezeV536 = Boolean(_ou0925Obj.valid && _ou0925Obj.ratio >= 55.0);
      const _is0925WeakV536 = Boolean(_ou0925Obj.valid && _ou0925Obj.ratio < 35.0);
      const _dualCtrlAOkV536 = _ou0925Obj.valid ? ((_upRatEval >= 40.0 && _ou0925Obj.ratio >= 35.0) || _ou0925Obj.ratio >= 55.0) : (_upRatEval >= 40.0);
      const _isWeakMktDefV533 = Boolean(_upRatEval < 40.0 && !_is0925UnfreezeV536);
      if (failReasons.length > 0) {
        canBuyNow = false; qualTier = 0; verdictTone = "ban";
        verdictBadge = `🚫禁止买 · ${failReasons[0].label}`;
        verdictSummary = `🔴 命中硬风控（${failReasons.map(x => x.label).join("；")}），不建议买入。`;
      } else if (board.isMainboardNonSt && _kwEval) {
        const _kwDefV568 = evalLivePoolDefenseV568(_kwEval, chip, "KW");
        if (_kwDefV568.isDef) {
          canBuyNow = false; qualTier = 1; verdictTone = "defense";
          verdictBadge = "⚪防守观望·暂不买";
          verdictSummary = `⚪ 关键词共振池（${_kwEval.track_label || "超短共振"}）：${_kwDefV568.reason}，当前仅跟踪观察、暂不下单。`;
        } else {
          canBuyNow = !sch.isAfterCloseOrOffDay; qualTier = 2; verdictTone = sch.isAfterCloseOrOffDay ? "wait" : "buy";
          verdictBadge = _kwDefV568.unfrozen ? "🔥09:25强反抽解冻·可买" : (sch.isAfterCloseOrOffDay ? "🔑共振达标·等09:25" : "🟢共振达标·可买");
          verdictSummary = `🔑 【${_kwEval.track_label || "关键词共振"}】达标（Db=${_kwDefV568.dbVal.toFixed(2)}≤0.8），09:25 真低开买带 ${_kwEval.buy_band || "-5.0%~-1.5%"}，按 ${_kwEval.exit_code || "SW2"} 机械退出。`;
        }
      } else if (board.isMainboardNonSt && _xsEval) {
        if (_xsEval.is_gray) {
          canBuyNow = false; qualTier = 1; verdictTone = "defense";
          verdictBadge = "🛡️M3防守空仓·暂不买";
          verdictSummary = `🛡️ 14:50尾盘蓄势（${_xsEval.active_mode || "M3恐慌空仓"}）：${_xsEval.gray_reason || "当前处于M3恐慌防守状态"}，暂不下单仅作参考。`;
        } else {
          canBuyNow = true; qualTier = 2; verdictTone = "buy";
          verdictBadge = `🌊${_xsEval.mode_key === "M1_CLUSTER" ? "M1抱团" : "M2水下"}·14:50尾盘可买`;
          verdictSummary = `🌊 【${_xsEval.track_label || "14:50尾盘蓄势"}】达标，14:50现价买；📌 T+1冲+3%~+4%锁利，若T+1未大涨且未破底(${Number(_xsEval.low_px || 0).toFixed(2)})→多拿1天到T+2高抛！`;
        }
      } else if (board.isMainboardNonSt && _anEval) {
        const _anDefV568 = evalLivePoolDefenseV568(_anEval, chip, "AN");
        if (_anDefV568.isDef) {
          canBuyNow = false; qualTier = 1; verdictTone = "defense";
          verdictBadge = "⚪双控A防守·暂不买";
          verdictSummary = `⚪ 反核大长腿（${_anEval.track_label || "低吸长腿"}）：${_anDefV568.reason}，暂不下单。`;
        } else {
          canBuyNow = !sch.isAfterCloseOrOffDay; qualTier = 2; verdictTone = sch.isAfterCloseOrOffDay ? "wait" : "buy";
          verdictBadge = _anDefV568.unfrozen ? "🔥09:25强反抽解冻·可买" : (sch.isAfterCloseOrOffDay ? "🦵反核冠军·等09:25" : "🟢反核冠军·可买");
          verdictSummary = `🦵 【${_anEval.track_label || "反核大长腿"}】6年双段80%+冠军达标（Db=${_anDefV568.dbVal.toFixed(2)}≤0.8+双控A过关），09:25真低开 ${_anEval.buy_band || "-5.0%~-1.5%"} 优先接，SW3退出。`;
        }
      } else if (board.isMainboardNonSt && _adEval) {
        const _adGrayEff = evalEffectiveAdGrayV532(_adEval, chip);
        const _adDbVal = (chip && Number.isFinite(chip.dBreak) && chip.dBreak > 0) ? chip.dBreak : Number(_adEval.d_break ?? 0.5);
        const _adUnfrozen = Boolean(_is0925UnfreezeV536 && Number.isFinite(_adDbVal) && _adDbVal >= 0 && _adDbVal <= 0.8 && !(chip && chip.dBreakIsIron));
        const _adV525Def = Boolean(
          (_isWeakMktDefV533 && !_adUnfrozen) ||
          (_adEval.side === "under" && _is0925WeakV536) ||
          (_adEval.v525_is_gray === true && !_adUnfrozen && !(_adGrayEff.softWallDowngraded && Array.isArray(_adEval.v525_reasons) && _adEval.v525_reasons.every(r => /共振强墙/.test(String(r)))))
        );
        if (_adGrayEff.isGray) {
          addFail("竞价双核灰显禁买", (_adGrayEff.reasons.join("；") || "风控灰显"), "无硬灰显拦截", "6年实证", "red");
          canBuyNow = false; qualTier = 0; verdictTone = "ban";
          const _gr0 = _adGrayEff.reasons[0] ? ` · ${_adGrayEff.reasons[0]}` : "";
          verdictBadge = `⛔灰显禁买${_gr0}`;
          verdictSummary = `🔴 命中09:25竞价双核灰显排雷（${(_adGrayEff.reasons.join("；") || "风控灰显")}），严禁买入，已自动沉底。`;
        } else if (_adV525Def) {
          if (_adGrayEff.softWallDowngraded) {
            addPass("CYQ_V2实盘筹码轻压放行", `Db=${chip.dBreak.toFixed(2)}天 · 近套${chip.ov05.toFixed(1)}%`, "唯一压力尺CYQ_V2≤1.0天", "筹码双尺");
          }
          canBuyNow = false; qualTier = 1; verdictTone = "defense";
          verdictBadge = "⚪防守观望·暂不买";
          verdictSummary = `⚪ 个股筹码形态达标，但当前${_is0925WeakV536 ? `09:25竞价红盘${_ou0925Obj.ratio.toFixed(0)}%<35%（双控A停火）` : `大盘广度 ${_upRatEval.toFixed(0)}% < 40%（次日09:25红盘≥55%可自动解冻）`}，仅跟踪观察、暂不下单。`;
        } else {
          if (_adGrayEff.softWallDowngraded) {
            addPass("CYQ_V2实盘筹码轻压放行", `Db=${chip.dBreak.toFixed(2)}天 · 近套${chip.ov05.toFixed(1)}%`, "唯一压力尺CYQ_V2≤1.0天", "筹码双尺");
          }
          const _isAdSPlus = Boolean(_adEval.side === "under" && chip.dBreak > 0 && chip.dBreak <= 0.8 && _dualCtrlAOkV536);
          canBuyNow = !sch.isAfterCloseOrOffDay; qualTier = 2; verdictTone = sch.isAfterCloseOrOffDay ? "wait" : "buy";
          verdictBadge = _adUnfrozen ? "🔥09:25强反抽解冻·可买" : (_isAdSPlus ? "👑S+核爆·可买" : (sch.isAfterCloseOrOffDay ? "⚡双核无风险·等09:25" : "🟢双核无风险·可买"));
          verdictSummary = `⚡ 09:25竞价双核G6无风险池达标${_isAdSPlus ? "（👑S+核爆: 水下Db≤0.8+双控A · 6年OOS 90.5%）" : ""}${_adGrayEff.softWallDowngraded ? ` · ${_adGrayEff.softNote}` : ""}，按优先级关注，SW3或+10%退出。`;
        }
      } else if (board.isMainboardNonSt && V49.shallowGoldMap && V49.shallowGoldMap[c]) {
        canBuyNow = !sch.isAfterCloseOrOffDay; qualTier = 2; verdictTone = sch.isAfterCloseOrOffDay ? "wait" : "buy";
        verdictBadge = sch.isAfterCloseOrOffDay ? "🌊浅水金矿·等09:25" : "🟢浅水金矿·09:25直买";
        verdictSummary = `🌊 浅水低开金矿达标（流通≤25亿·ov05≤10%·压力空间≥4%·g60≤35%·剔昨涨停/炸板），09:25落入[-3.0%,-0.3%)直买，SW3机械退出。`;
      } else if (vwap > 0 && px < vwap * 0.985) {
        canBuyNow = false; qualTier = 0; verdictTone = "wait";
        verdictBadge = "⚠️破均线观望";
        verdictSummary = `🟡 当前低于分时均价线(${vwap.toFixed(2)}元 ${vwapDiffPct.toFixed(2)}%)，等重新站稳再看。`;
      } else if (board.isMainboardNonSt && V49.darkInflowMap && V49.darkInflowMap[c] && Number(calDarkW || 0) > 0 && Number(mingW || 0) > 0 && outerR >= 48) {
        canBuyNow = !sch.isAfterCloseOrOffDay; qualTier = 2; verdictTone = sch.isAfterCloseOrOffDay ? "wait" : "buy";
        verdictBadge = sch.isAfterCloseOrOffDay ? "🧲暗吸达标·等开盘" : "🟢暗吸达标·可低吸";
        verdictSummary = `🧲 V51.3暗吸双轨（6年牛熊终审: A深水PF1.69 / B低位明洗暗吸PF1.42），仅限14:45~14:56尾盘确认低吸，次日不追开。`;
      } else {
        canBuyNow = false; qualTier = 1; verdictTone = "wait";
        verdictBadge = board.isMainboardNonSt ? "⚪自选观察" : `🩺${board.boardCn}只读`;
        verdictSummary = `⚪ ${board.boardCn}盯盘标的，可结合下方数字化体检格与买卖带观察。`;
      }
    }
  }

  // 构建数字化买卖带规格
  const pr = getPoolRule(lineKey || "P2_GAP_K3");
  const loPct = Number(pr.buy_lo_pct ?? (lineKey === "P1_ZT_LOW" ? -2.5 : -3.5));
  const hiPct = Number(pr.buy_hi_pct ?? (lineKey === "P1_ZT_LOW" ? -1.0 : 0.0));
  const bandLoPx = baseClose > 0 ? Number((baseClose * (1 + loPct / 100)).toFixed(2)) : 0;
  const bandHiPx = baseClose > 0 ? Number((baseClose * (1 + hiPct / 100)).toFixed(2)) : 0;
  const confirmPx = (od && od.confirmPx > 0) ? od.confirmPx : (lineKey === "P1_ZT_LOW" && openPx > 0 ? Number((openPx * 1.015).toFixed(2)) : 0);
  const cutoffHm = lineKey === "P1_ZT_LOW" ? "10:15" : "10:30";

  const _isDarkInflowPoolV5127 = Boolean(V49.darkInflowMap && V49.darkInflowMap[c]);
  const _sgRecV5127 = (V49.shallowGoldMap && V49.shallowGoldMap[c]) || null;
  const _adRecV5127 = (V49.auctionDualMap && V49.auctionDualMap[c]) || null;
  let buyBandSpec = {
    modeLabel: "自选均线观察",
    windowLabel: sch.isAfterCloseOrOffDay ? `休市 · ${sch.prepShort}09:25开` : "09:30~14:56",
    loPx: vwap > 0 ? Number((vwap * 0.995).toFixed(2)) : bandLoPx,
    hiPx: vwap > 0 ? Number((vwap * 1.005).toFixed(2)) : bandHiPx,
    loPct: vwap > 0 ? -0.5 : loPct,
    hiPct: vwap > 0 ? 0.5 : hiPct,
    pctTag: vwap > 0 ? "均价±0.5%" : "",
    confirmPx: 0,
    forbidText: "破均价线且外盘<50%禁接"
  };
  if (_isDarkInflowPoolV5127 && vwap > 0) {
    const _diLo = Number((vwap * 0.992).toFixed(2));
    const _diCap = prevC > 0 ? (prevC * 1.02) : (vwap * 1.005);
    const _diHi = Number(Math.max(_diLo, Math.min(vwap * 1.005, _diCap)).toFixed(2));
    buyBandSpec = {
      modeLabel: "暗吸双轨尾盘确认",
      windowLabel: sch.isAfterCloseOrOffDay ? `休市 · ${sch.prepShort}14:45尾盘确认` : "14:45~14:56 尾盘确认·次日不追开",
      loPx: _diLo,
      hiPx: _diHi,
      loPct: -0.8,
      hiPct: 0.5,
      pctTag: "贴均线 -0.8%~+0.5%",
      confirmPx: 0,
      forbidText: "破均线<-1.5%或明盘翻绿禁接"
    };
  } else if (_sgRecV5127 && Number(_sgRecV5127.buy_lo_px) > 0 && Number(_sgRecV5127.buy_hi_px) > 0) {
    buyBandSpec = {
      modeLabel: "🌊浅水低开金矿(09:25直买)",
      windowLabel: "09:25 集合竞价直买（可选半仓分批）",
      loPx: Number(Number(_sgRecV5127.buy_lo_px).toFixed(2)),
      hiPx: Number(Number(_sgRecV5127.buy_hi_px).toFixed(2)),
      loPct: -3.0,
      hiPct: -0.3,
      pctTag: "浅水低开 -3.0%~-0.3%",
      confirmPx: 0,
      forbidText: "高开/平开(>=-0.3%)或深水(<-3.0%)弃买"
    };
  } else if (_adRecV5127 && prevC > 0) {
    const _tksAd = Array.isArray(_adRecV5127.tier_keys) ? _adRecV5127.tier_keys : [];
    const _isAbvAd = _tksAd.includes("ABOVE_CHAMP") || _tksAd.includes("ABOVE_ALLROUND");
    const _adLoPct = _isAbvAd ? 1.5 : -7.0;
    const _adHiPct = _isAbvAd ? 5.5 : -3.0;
    buyBandSpec = {
      modeLabel: _isAbvAd ? "09:25竞价双核·水上带" : "09:25竞价双核·水下带",
      windowLabel: "09:25 集合竞价",
      loPx: Number((prevC * (1 + _adLoPct / 100)).toFixed(2)),
      hiPx: Number((prevC * (1 + _adHiPct / 100)).toFixed(2)),
      loPct: _adLoPct,
      hiPct: _adHiPct,
      pctTag: _isAbvAd ? "水上 +1.5%~+5.5%" : "水下 -7.0%~-3.0%",
      confirmPx: 0,
      forbidText: "平开[-3%,+1.5%]死区禁买"
    };
  }
  if (lineKey === "P2_GAP_K3") {
    buyBandSpec = {
      modeLabel: "P2水下低吸 / 尾盘守MA10",
      windowLabel: sch.isAfterCloseOrOffDay ? `${sch.prepShort} 09:25~09:45(10:30锁) / 14:45~14:56` : "09:25~09:45黄金 / 10:30锁 / 14:45尾盘",
      loPx: bandLoPx, hiPx: bandHiPx, loPct, hiPct, confirmPx: 0,
      forbidText: `红开>+0.5%(>${baseClose > 0 ? (baseClose * 1.005).toFixed(2) : "--"}元)砸绿禁接`
    };
  } else if (lineKey === "P1_ZT_LOW") {
    buyBandSpec = {
      modeLabel: "P1温热高开+1.5%确认 / 水下试错",
      windowLabel: sch.isAfterCloseOrOffDay ? `${sch.prepShort} 09:35~10:15锁窗` : "09:35~10:15锁窗",
      loPx: bandLoPx, hiPx: bandHiPx, loPct, hiPct, confirmPx,
      forbidText: `平开[-1%,+0.5%]或红开砸绿禁接`
    };
  } else if (lineKey === "P4_QUAD_K3") {
    buyBandSpec = {
      modeLabel: "P3轻套起势低吸",
      windowLabel: sch.isAfterCloseOrOffDay ? `${sch.prepShort} 09:25~09:45(10:30锁)` : "09:25~09:45黄金 / 10:30锁",
      loPx: bandLoPx, hiPx: bandHiPx, loPct, hiPct, confirmPx: 0,
      forbidText: "红开>+0.5%砸绿或满5~6灯过热禁接"
    };
  } else if (hRec && hRec.primaryKey) {
    buyBandSpec = {
      modeLabel: `${(HUNTER_6Y_BENCHMARKS_SSOT[hRec.primaryKey] || {}).shortCn || "猎手"}均线右侧`,
      windowLabel: sch.isAfterCloseOrOffDay ? `${sch.prepShort} 09:35后复核` : "09:35后有效",
      loPx: vwap > 0 ? vwap : bandLoPx, hiPx: vwap > 0 ? Number((vwap * 1.015).toFixed(2)) : bandHiPx,
      loPct: 0, hiPct: 1.5, confirmPx: 0,
      forbidText: "破均线 / 破开盘 / 换手≥10% / 外盘<52% 禁买"
    };
  }

  // 构建 8 格实时数字化体检矩阵
  let clockVal = bj.hm;
  let clockSub = `盘中交易窗`;
  let clockState = "ok";
  if (sch.isAfterCloseOrOffDay) {
    clockVal = "已休市";
    clockSub = `${sch.prepLabel} 09:25开`;
    clockState = "neutral";
  } else if (bj.hm >= "09:25" && bj.hm <= "09:45") {
    clockVal = `${bj.hm} 黄金`;
    clockSub = "一步到位低吸窗";
    clockState = "ok";
  } else if (bj.hm > "09:45" && bj.hm <= cutoffHm) {
    clockVal = `${bj.hm} 尾段`;
    clockSub = `${cutoffHm}前轻仓`;
    clockState = "warn";
  } else if (bj.hm >= "14:45" && bj.hm <= "14:56" && lineKey === "P2_GAP_K3") {
    clockVal = `${bj.hm} 尾盘`;
    clockSub = "P2守MA10黄金窗";
    clockState = "ok";
  } else if (bj.hm > cutoffHm) {
    clockVal = `${bj.hm} 已锁`;
    clockSub = `过${cutoffHm}不接飞刀`;
    clockState = "warn";
  }

  const openOk = (lineKey === "P1_ZT_LOW")
    ? ((openPct >= 1.0 && openPct <= 5.5) || (openPct >= -2.5 && openPct <= -1.0))
    : (lineKey ? (openPct >= loPct && openPct <= hiPct + 0.3) : (openPct <= 3.5));

  const _fmtMoneyV52 = (wan) => {
    const v = Number(wan || 0);
    const abs = Math.abs(v);
    if (abs >= 10000) return `${v >= 0 ? "+" : "-"}${(abs / 10000).toFixed(2)}亿`;
    return `${v >= 0 ? "+" : ""}${Math.round(v)}万`;
  };
  const _resDiffYuan = (chip.resPx > 0 && px > 0) ? (chip.resPx - px) : 0;
  const _stopRefBase = (px > 0 ? px : prevC);
  let _rulTileV5113 = null;
  try {
    if (typeof getEffectiveRulerForStock === "function") _rulTileV5113 = getEffectiveRulerForStock(c);
  } catch (_) {}
  const _anchorTilePx = (_rulTileV5113 && Number(_rulTileV5113.anchorPx) > 0) ? Number(_rulTileV5113.anchorPx) : 0;
  const _stopTilePx = (_rulTileV5113 && Number(_rulTileV5113.stopPx) > 0) ? Number(_rulTileV5113.stopPx) : (_stopRefBase > 0 ? Number((_stopRefBase * 0.935).toFixed(2)) : 0);
  const _halfTilePx = (_rulTileV5113 && Number(_rulTileV5113.halfPx) > 0) ? Number(_rulTileV5113.halfPx) : (_stopRefBase > 0 ? Number((_stopRefBase * 1.040).toFixed(2)) : 0);
  const _flowNetW = Number(calDarkW || 0);
  const _ovDesc = chip.ov05 < 99 ? (chip.ov05 <= 15 ? "少·好涨 ✅" : (chip.ov05 <= 18 ? "适中" : "偏多·难涨 ⚠️")) : "暂无数据";

  const kpiTiles = [
    {
      title: "买不买",
      value: verdictTone === "buy" ? "🟢可买" : (verdictTone === "ban" ? "🔴别买" : (verdictTone === "hold" ? "💼已买" : (verdictTone === "lock" ? "🔒等开盘" : "🟡先看"))),
      sub: failReasons.length ? `${String((failReasons[0] && (failReasons[0].label || failReasons[0].title || failReasons[0])) || "").slice(0, 14)} · 点看详情▸` : (passItems.length ? `${passItems.length}项通过 · 点看详情▸` : `${verdictBadge} · 点看▸`),
      state: verdictTone === "buy" ? "ok" : (verdictTone === "ban" ? "bad" : (verdictTone === "hold" ? "warn" : "neutral")),
      src: "结论", srcCls: "s6y"
    },
    {
      title: "现价",
      value: px > 0 ? `${px.toFixed(2)}元` : "--",
      sub: `${chg >= 0 ? "+" : ""}${chg.toFixed(2)}%${vwap > 0 ? ` · 均${vwap.toFixed(2)}` : ""}`,
      state: chg > 0 ? "ashare-up" : (chg < 0 ? "ashare-dn" : "neutral"),
      src: "实时", srcCls: "stape"
    },
    {
      title: "资金流进/出",
      value: `${_flowNetW > 0 ? "进" : (_flowNetW < 0 ? "出" : "")}${_fmtMoneyV52(_flowNetW)}`,
      sub: `${_flowNetW > 0 ? "净流入" : (_flowNetW < 0 ? "净流出" : "平衡")} · 外盘${outerR.toFixed(0)}%`,
      state: _flowNetW > 0 ? "ashare-up" : (_flowNetW < 0 ? "ashare-dn" : "neutral"),
      src: "资金", srcCls: "stape"
    },
    {
      title: "上方第一道墙",
      value: chip.resPx > 0 ? `${chip.resPx.toFixed(2)}元(${chip.distResPct >= 0 ? "+" : ""}${chip.distResPct.toFixed(1)}%)` : "--",
      sub: `主套牢山:${chip.res2Px > 0 ? chip.res2Px.toFixed(2) + "元" : "无"} · 脚下地板:${chip.sup1Px > 0 ? chip.sup1Px.toFixed(2) + "元" : "无支撑"}`,
      state: chip.dBreakIsIron || chip.isResonanceWall ? "bad" : (chip.isTrueVacuum || chip.distResPct >= 6 ? "ok" : (chip.distResPct >= 3.0 ? "warn" : "bad")),
      src: chip.qCn || "格局", srcCls: "s6y"
    },
    {
      title: "止损价",
      value: _stopTilePx > 0 ? `${_stopTilePx.toFixed(2)}元` : "--",
      sub: _anchorTilePx > 0 ? `按锚${_anchorTilePx.toFixed(2)} · ATR自适应核损` : "ATR自适应止损(-5%~-8.5%)",
      state: "bad",
      src: "保命", srcCls: "s6y"
    },
    {
      title: "卖一半价",
      value: _halfTilePx > 0 ? `${_halfTilePx.toFixed(2)}元` : "--",
      sub: (_rulTileV5113 && _rulTileV5113.isVacuumWidenHalf)
        ? `真空好拉·放宽至+6%不卖飞`
        : ((_rulTileV5113 && _rulTileV5113.isNearWallFront && Number(_rulTileV5113.fullPx) > 0) ? `近墙·墙前一步(${Number(_rulTileV5113.fullPx).toFixed(2)})落袋` : (_anchorTilePx > 0 ? `按锚${_anchorTilePx.toFixed(2)} · 涨4.0%` : "涨4.0% 先落袋")),
      state: (_rulTileV5113 && _rulTileV5113.isVacuumWidenHalf) ? "ok" : "warn",
      src: (_rulTileV5113 && _rulTileV5113.isVacuumWidenHalf) ? "不卖飞" : ((_rulTileV5113 && _rulTileV5113.isNearWallFront) ? "墙前卖" : "止盈"), srcCls: "s6y"
    },
    {
      title: "60日涨多少",
      value: `${chip.g60.toFixed(1)}%`,
      sub: `${classifyPosTierV51(chip.g60).badge} · 低<15% 高≥35%`,
      state: chip.g60 < 15 ? "ok" : (chip.g60 >= 35 ? "bad" : "warn"),
      src: "高低", srcCls: "s6y"
    },
    {
      title: "好不好拉/有人接吗",
      value: `${chip.dBreakPlain || chip.dBreakGrade}(需${chip.dBreak.toFixed(1)}天)`,
      sub: `0~5%套${chip.ov05.toFixed(1)}%·5~10%套${(chip.ov510 || 0).toFixed(1)}% ｜ ${chip.supPlain || "⚪脚下悬空"}`,
      state: chip.dBreakIsIron || chip.falseStop ? "bad" : (chip.dBreak <= 1.2 && (chip.supA || chip.b1Stop) ? "ok" : (chip.dBreak <= 1.2 ? "warn" : "bad")),
      src: "白话双尺", srcCls: "s6y"
    }
  ];

  return {
    canBuyNow,
    qualTier,
    verdictTone,
    verdictBadge,
    verdictSummary,
    failReasons,
    passItems,
    kpiTiles,
    buyBandSpec,
    chip,
    od,
    sch,
    board,
    px,
    prevC,
    vwap,
    openPx,
    openPct,
    chg,
    hsl,
    outerR,
    calDarkW
  };
}

function computeUnifiedScore100(code) {
  const c = normalizeCode6(code);
  const row = findRowByCodeV49(c) || {};
  const qt = V49.liveQt[c] || {};
  const anc = ANCHOR_MAP[c] || {};
  const cyq = (V49.cyqMemCache[c] && V49.cyqMemCache[c].res) || null;
  const hold = (V49.holdingsMap[c] && !V49.holdingsMap[c].sold) ? V49.holdingsMap[c] : null;
  const board = classifyStockBoardV49(c, qt.name || row.name || anc.name);

  const px = Number(qt.price || row.price || anc.c || 0);
  const prevC = Number(qt.prevClose || row.prev_close || anc.c || px);
  const vwap = Number(qt.vwap || row.live_vwap || px);
  const chg = prevC > 0 && px > 0 ? ((px - prevC) / prevC) * 100 : Number(qt.chg || row.change_pct || 0);
  const outerR = Number(qt.outerRatio ?? 50);
  const actW = Number(qt.activeNetWan ?? 0);
  const mingW = Number(qt.mingWan ?? (row.lw_3layer && row.lw_3layer.mp_wan) ?? 0);
  const calDarkW = Number(qt.calDarkWan ?? (row.lw_3layer && row.lw_3layer.ap_wan) ?? 0);

  const ma5 = Number(anc.ma5 || row.ma5_px || px);
  const ma10 = Number(anc.ma10 || px);
  const ma20 = Number(anc.ma20 || px);
  const _uc = getUnifiedChipAndResV51(c);
  const g60 = _uc.g60;
  const ov05 = _uc.ov05;
  const scr = _uc.scr > 0 ? _uc.scr : 18;
  const winner = _uc.winner;
  const resPx = _uc.resPx > 0 ? _uc.resPx : (px * 1.038);
  const distRes = _uc.resPx > 0 ? _uc.distResPct : 6.0;
  const lights = Number((V49.kwResonanceMap && V49.kwResonanceMap[c] && V49.kwResonanceMap[c].ortho_lights) ?? (V49.antiNukeLongLegMap && V49.antiNukeLongLegMap[c] && V49.antiNukeLongLegMap[c].ortho_lights) ?? row.ortho_lights ?? row.lights ?? 3);
  const _secZtSc = Number((V49.kwResonanceMap && V49.kwResonanceMap[c] && V49.kwResonanceMap[c].sector_zt_cnt) ?? (V49.antiNukeLongLegMap && V49.antiNukeLongLegMap[c] && V49.antiNukeLongLegMap[c].sector_zt_cnt) ?? row.sector_zt_cnt ?? 0);
  const _mbSc = (typeof STATE !== "undefined" && STATE && STATE.market_breadth) ? STATE.market_breadth : {};
  const _upRatSc = Number(_mbSc.up_ratio ?? 50);

  // V53.5 分策略场景动态加权五维评分（拉开 55~95 区分度 + 实证 ov05/g60 硬护栏 + 堵死缺失值归零漏洞）
  const _kwRecSc = (V49.kwResonanceMap && V49.kwResonanceMap[c]) || null;
  const _anRecSc = (V49.antiNukeLongLegMap && V49.antiNukeLongLegMap[c]) || null;
  const _adRecSc = (V49.auctionDualMap && V49.auctionDualMap[c]) || null;
  const _diRecSc = (V49.darkInflowMap && V49.darkInflowMap[c]) || null;
  const lineKey = detectThreeLineKeyV49(row);
  const hunterRec = V49.hunterArchive[c];

  // 自动识别场景：追击(CHASE) vs 低吸(DIP) vs 通用(GENERAL)
  const isChaseScene = Boolean(
    (hunterRec && String(hunterRec.primaryKey || "").startsWith("H_CHASE_")) ||
    (_adRecSc && _adRecSc.side === "above")
  );
  const isDipScene = !isChaseScene && Boolean(
    lineKey || _kwRecSc || _anRecSc || _diRecSc || (_adRecSc && _adRecSc.side === "under")
  );
  const wMax = isChaseScene
    ? { chip: 25, trend: 20, flow: 25, mom: 20, safe: 10, label: "追击权重" }
    : (isDipScene
      ? { chip: 35, trend: 20, flow: 15, mom: 20, safe: 10, label: "低吸权重" }
      : { chip: 30, trend: 25, flow: 20, mom: 15, safe: 10, label: "通用均衡" });

  // 1) 筹码双尺 CYQ_V2 (归一化 0~100 后映射到 wMax.chip)
  let rChip = 46;
  const _chipMissing = !(_uc.dBreak > 0 || ov05 > 0 || _uc.resPx > 0);
  if (_chipMissing) {
    rChip = 30;
  } else {
    if (_uc.dBreak > 0 && _uc.dBreak <= 0.5) rChip += 24;
    else if (_uc.dBreak <= 0.9) rChip += 15;
    else if (_uc.dBreak <= 1.2) rChip += 5;
    else if (_uc.dBreak > 1.8) rChip -= 36;
    else rChip -= 12;
    if (ov05 <= 5.0) rChip += 18;
    else if (ov05 <= 10.0) rChip += 6;
    else if (ov05 > 15.0) rChip -= 24;
    else rChip -= 14; // >10% 实证雷区重扣
    if (distRes >= 6.0 || px >= resPx) rChip += 8; else if (distRes < 3.5) rChip -= 10;
    if (_uc.supA) rChip += 6;
    if (_uc.b1Stop) rChip += 6;
    if (_uc.falseStop) rChip -= 30;
  }
  const sChip = Math.max(1, Math.min(wMax.chip, Math.round(Math.max(4, Math.min(100, rChip)) * wMax.chip / 100)));

  // 2) 新正交六灯 & 关键词形态
  let rTrend = 28 + Math.min(48, Math.max(0, Math.round(lights * 8)));
  if (px >= ma5) rTrend += 8;
  if (px >= ma20) rTrend += 8;
  if (_kwRecSc && !_kwRecSc.is_gray) rTrend += 8;
  if (_anRecSc && !_anRecSc.is_gray) rTrend += 6;
  const sTrend = Math.max(1, Math.min(wMax.trend, Math.round(Math.max(8, Math.min(100, rTrend)) * wMax.trend / 100)));

  // 3) 真资金与盘口承接
  const isDipStage = detectCohortV49(row) === "T1_TODAY" && chg <= 0.5;
  const lw = evalLwDualTrackJs(qt, row, isDipStage);
  let rFlow = 44;
  if (lw.tier === "crown") rFlow += 34;
  else if (lw.tier === "green") rFlow += 22;
  else if (lw.tier === "wash_exempt") rFlow += 12;
  else if (lw.tier === "red") rFlow -= 30;
  if (outerR >= 55 || (qt && qt.isLimitUpSealed)) rFlow += 14; else if (outerR < 46 && chg < 9.5) rFlow -= 16;
  if (px > 0 && vwap > 0 && px >= vwap) rFlow += 8; else if (px < vwap * 0.992) rFlow -= 10;
  const sFlow = Math.max(1, Math.min(wMax.flow, Math.round(Math.max(5, Math.min(100, rFlow)) * wMax.flow / 100)));

  // 4) 低位与板块主线（实证：g60<=15% 甜区重奖，>20% 雷区重扣）
  let rMom = 36;
  if (g60 < 0.0) rMom += 22;
  else if (g60 <= 15.0) rMom += 28;
  else if (g60 <= 22.0) rMom -= 6;
  else if (g60 >= 35.0) rMom -= 30;
  else rMom -= 18;
  if (_secZtSc >= 4) rMom += 26;
  else if (_secZtSc >= 2) rMom += 14;
  else if (_secZtSc === 0) rMom -= 6;
  if (lineKey || hunterRec) rMom += 8;
  const sMom = Math.max(1, Math.min(wMax.mom, Math.round(Math.max(5, Math.min(100, rMom)) * wMax.mom / 100)));

  // 5) 风控与大盘情绪闸 (0~10)
  let sSafe = 7;
  if (_upRatSc < 40.0) sSafe -= 4;
  else if (_upRatSc >= 55.0) sSafe += 3;
  else if (_upRatSc >= 45.0) sSafe += 1;
  if (g60 >= 40) sSafe -= 4; else if (g60 >= 25) sSafe -= 2;
  if (board.isSt) sSafe -= 6;
  if (row.is_loss) sSafe -= 1;
  sSafe = Math.max(0, Math.min(wMax.safe, Math.round(sSafe)));

  // 6红 3黄 排雷检查与硬熔断 (<=49分)
  const swanTxt = `${row.black_swan || ""} ${(row.bad_red_reasons || []).join(" ")}`;
  const hitBlackSwan = HARD_BLACK_SWAN_RE_V49.test(swanTxt) || Boolean(row.has_fatal_risk);
  const knifeCheck = chg < -2.5 ? evalUnderwaterAntiKnife4Gates(c, qt, anc, row) : { isFishingKnifeTrap: g60 >= 48 && chg < -4.5 };
  const hitKnife = Boolean(knifeCheck && knifeCheck.isFishingKnifeTrap);
  // V50.3: 未经6年库实证的5源盘中估算暗盘仅作透明参考警告，严禁当作黑天鹅一票否决或强压至48分！
  const hitWashTrap = false;
  const hitFlowDivergeWarn = lw.tier === "red";
  const hitHeavyTrapped = ov05 >= 26.0 && distRes < 3.5 && px < resPx;
  const hit2B = isPromoted2B(row);
  const hitSt = board.isSt;

  const risks9 = [
    { label: "定增解禁/立案硬雷", level: "red", hit: hitBlackSwan },
    { label: "高位退潮飞刀(60日>=45%)", level: "red", hit: hitKnife || g60 >= 45 },
    { label: "⚠️5源参考暗盘分歧(仅参考)", level: "yel", hit: hitFlowDivergeWarn },
    { label: "🔴头顶套牢铁板(极难涨)", level: "red", hit: Boolean(_uc.dBreakIsIron) || hitHeavyTrapped, detail: `上方套牢盘需 ${_uc.dBreak.toFixed(1)} 天平均换手才能啃穿（超过1.8天红线），上方第一道墙在 ${resPx.toFixed(2)} 元` },
    { label: "🔴放量假止跌(没人真接)", level: "red", hit: Boolean(_uc.falseStop), detail: `放量却收在均价线下方且没拉起下影，属于砸盘出货而非真止跌（底仓5天留存${_uc.ret5Pct.toFixed(0)}%）` },
    { label: "二连板越界硬隔离", level: "red", hit: hit2B },
    { label: "ST退市风险警示", level: "red", hit: hitSt },
    { label: "⚠️财报业绩亏损(仅提醒)", level: "yel", hit: Boolean(row.is_loss) },
    { label: "⚠️筹码发散(SCR>22)", level: "yel", hit: scr > 22 },
    { label: "⚠️交投清淡(<6000万)", level: "yel", hit: Number(anc.amt20 || 9999) < 6000 }
  ];

  let total = sTrend + sChip + sFlow + sMom + Math.max(0, Math.min(16, sSafe));
  let fused = false;
  const hitBackendBlocked = Boolean(lineKey && row.unified_verdict && row.unified_verdict.is_blocked);
  const hitBackendLwRed = Boolean(
    lineKey && row.lw_3layer && String(row.lw_3layer.tier || "") === "red"
    && !(qt && qt.isLimitUpSealed) && !row.is_zt
    && !(mingW > 0 && calDarkW >= 0)
    && ((Number(row.lw_3layer.ap_pct) <= -4.5) || (Number(row.lw_3layer.tot_pct) <= -5.5))
  );
  if (hitBlackSwan || hitKnife || hitSt || hitBackendBlocked || hitBackendLwRed || _uc.dBreakIsIron || _uc.falseStop) {
    total = Math.min(total, (hitBlackSwan || hitSt) ? 36 : 48);
    fused = true;
  }
  total = Math.max(12, Math.min(99, Math.round(total)));

  // V51.5 统一口径：先叠加 6 年实证加分因子 + 10 大红牌预警，再生成 grade/color 与第③句裁决，确保圆环与文案 100% 同分！
  try {
    const _ev514 = (typeof getStockEvalTagsV514 === "function") ? getStockEvalTagsV514(c, row, qt) : null;
    if (_ev514 && _ev514.delta) {
      total = Math.max(12, Math.min(99, Math.round(total + _ev514.delta)));
    }
    if (_ev514 && _ev514.riskTags && _ev514.riskTags.length) {
      _ev514.riskTags.forEach((rk) => {
        const meta = window.TAG_EXPLAIN_DICT_V514 && window.TAG_EXPLAIN_DICT_V514[rk];
        if (meta && !risks9.some(x => x && x.label && x.label.includes(meta.short))) {
          risks9.push({ label: meta.short || meta.label, hit: true, level: "yel", detail: meta.oneLine || "" });
        }
      });
    }
  } catch (_) {}

  let grade = total >= 85 ? "S·主战" : (total >= 74 ? "A·优选" : (total >= 60 ? "B·观察" : "D·避险"));
  let color = total >= 80 ? "#22e58b" : (total >= 62 ? "#f8cf5c" : "#ff4d5a");

  // 生成 3 句话大白话总评
  const vwapWord = (px > 0 && vwap > 0) ? (px >= vwap ? `稳站均价黄线(${vwap.toFixed(2)})上方` : `处于均价黄线(${vwap.toFixed(2)})水下`) : "待开盘合成均价线";
  const line1Flow = `① <b>盘口真资金</b>：现价${vwapWord}，外盘主动买占比 <b>${outerR.toFixed(1)}%</b>（主动净差 ${actW >= 0 ? "+" : ""}${Math.round(actW)}万），${lw.label}（明盘${mingW >= 0 ? "+" : ""}${Math.round(mingW)}万 / 四源校准暗盘${calDarkW >= 0 ? "+" : ""}${Math.round(calDarkW)}万）。`;
  const sup010 = Number((cyq && cyq.sup010Pct) ?? (row.deep_audit && row.deep_audit.sup010_pct) ?? -1);
  const mainPeakPx = Number((cyq && cyq.mainPeakPx) ?? (row.deep_audit && row.deep_audit.main_peak_px) ?? 0);
  const peakDiffPct = (px > 0 && mainPeakPx > 0) ? ((mainPeakPx - px) / px) * 100 : null;
  const supEval = sup010 >= 0
    ? (sup010 >= 35 ? "下方筹码扎实托底" : (sup010 >= 18 ? "下方筹码承接尚可" : "下方筹码偏松"))
    : (winner >= 55 ? "下方获利托底较厚" : (winner >= 30 ? "下方筹码承接中性" : "下方筹码托底偏薄"));
  const peakNote = (peakDiffPct !== null)
    ? (peakDiffPct <= 0.5 ? `·主筹峰${mainPeakPx.toFixed(2)}(${peakDiffPct.toFixed(1)}%)` : `·主筹峰在上方${mainPeakPx.toFixed(2)}(+${peakDiffPct.toFixed(1)}%)`)
    : "";
  const belowChipStr = sup010 >= 0
    ? `下方0~10%支撑筹码 <b>${sup010.toFixed(1)}%</b>（${supEval}${peakNote}）`
    : `下方支撑（${supEval}${peakNote}）`;
  const _supV526Txt = _uc.falseStop ? "<b style=\"color:#ff4d5a;\">🔴放量假止跌(砸盘没人接)</b>" : (_uc.supA && _uc.b1Stop ? "<b style=\"color:#22e58b;\">主力底仓托底+放量抄底</b>" : (_uc.supA ? "<b style=\"color:#22e58b;\">主力底仓托底</b>" : (_uc.b1Stop ? "<b style=\"color:#22e58b;\">放量收脚有人抄底</b>" : "<b style=\"color:#94a3b8;\">脚下悬空(没筹码垫)</b>")));
  const _turnNote = _uc.ma5Turn > 0 ? `，按近5天日均换手${_uc.ma5Turn.toFixed(1)}%算` : "";
  const line2Space = `② <b>好不好拉 &amp; 有没有底</b>：【<b>${_uc.dBreakPlain || _uc.dBreakGrade}（需${_uc.dBreak.toFixed(1)}天换手啃穿） · ${_uc.qPlain || _uc.qCn}</b>】贴身0~5%浅套 <b>${ov05.toFixed(1)}%</b>、5~10%套牢 <b>${(_uc.ov510 || 0).toFixed(1)}%</b>${_turnNote}；上方第一道墙在 <b>${resPx > 0 ? resPx.toFixed(2) + "元" : "--"}</b>（${distRes >= 0 ? "+" : ""}${distRes.toFixed(1)}%，主套牢山${_uc.res2Px > 0 ? _uc.res2Px.toFixed(2) + "元" : "无"}）；往下看：${_supV526Txt}，脚下底仓 <b>${_uc.sup08.toFixed(1)}%</b>（5天留存${_uc.ret5Pct.toFixed(0)}%），脚下支撑地板 <b>${_uc.sup1Px > 0 ? _uc.sup1Px.toFixed(2) + "元" : "无明显支撑"}</b>${row.is_loss ? "（⚠️财报亏损股，注意仓位控制）" : ""}。`;

  let line3Action = "";
  let condTag = "🩺看诊观察";
  let actTag = "⚪观望等信号";
  let actCls = "act-wait";

  const uv51 = evalUnifiedBuyVerdictV51(c);
  if (hold) {
    const hg = evalHoldingGuardV278(c, hold, qt, row);
    condTag = `💼在持(${hg.pnlPct >= 0 ? "+" : ""}${hg.pnlPct.toFixed(1)}%)`;
    actTag = hg.badge;
    actCls = hg.level.includes("URGENT") ? "act-sell" : (hg.level.includes("PROFIT") ? "act-buy" : "act-wait");
    line3Action = `③ <b>持仓指令</b>：成本 ${hold.hold_cost} 元（浮盈 ${hg.pnlPct >= 0 ? "+" : ""}${hg.pnlPct.toFixed(2)}%），${hg.actionCn}。`;
  } else if (hitBlackSwan || hitKnife) {
    condTag = hitKnife ? "☠️高位退潮飞刀" : "☠️硬雷排雷拦截";
    actTag = hitKnife ? "☠️严禁接刀" : "🚫一票否决";
    actCls = "act-sell";
    line3Action = `③ <b>空仓裁决</b>：<span class="up" style="font-weight:900;">${hitKnife ? "☠️ 高位退潮开板钓鱼·严禁接刀！" : "命中定增解禁/黑天鹅硬雷！"}</span> 空仓坚决管住手不买。`;
  } else if (lineKey) {
    const tb = THREE_LINE_BENCHMARKS_SSOT[row.is_p1p2_dual || row.dual_resonance ? "DUAL_SWORD" : lineKey] || THREE_LINE_BENCHMARKS_SSOT.P2_GAP_K3;
    const _isP1Mid = (lineKey === "P1_ZT_LOW" && !(row.is_p1p2_dual || row.dual_resonance) && g60 >= 15.0);
    condTag = _isP1Mid ? "🥈P1首板·中位低吸" : `${tb.shortCn}`;
    actTag = uv51.verdictBadge;
    actCls = uv51.verdictTone === "buy" ? "act-buy" : (uv51.verdictTone === "ban" ? "act-sell" : (uv51.verdictTone === "lock" ? "act-lock" : "act-wait"));
    line3Action = `③ <b>三线裁决</b>：入选【${_isP1Mid ? "P1 纯首板(中位水下低吸)" : tb.fullCn}（OOS胜${tb.winPct}%）】，${uv51.verdictSummary}`;
  } else if (hunterRec) {
    const hb = HUNTER_6Y_BENCHMARKS_SSOT[hunterRec.primaryKey] || HUNTER_6Y_BENCHMARKS_SSOT.COILED_BOX_BREAK;
    condTag = `${hb.shortCn} (${hunterRec.lastHm})`;
    actTag = uv51.verdictBadge;
    actCls = uv51.verdictTone === "buy" ? "act-buy" : (uv51.verdictTone === "ban" ? "act-sell" : (uv51.verdictTone === "lock" ? "act-lock" : "act-wait"));
    line3Action = `③ <b>猎手裁决</b>：${uv51.verdictSummary}`;
  } else if (V49.kwResonanceMap && V49.kwResonanceMap[c]) {
    const _kwSc = V49.kwResonanceMap[c];
    condTag = `🔑${_kwSc.track_label || "关键词共振"}`;
    actTag = uv51.verdictBadge;
    actCls = uv51.verdictTone === "buy" ? "act-buy" : (uv51.verdictTone === "ban" ? "act-sell" : "act-wait");
    line3Action = `③ <b>关键词共振裁决</b>：09:25买带 ${_kwSc.buy_band || "-3.5%~-0.3%"}，${uv51.verdictSummary}`;
  } else if (V49.xushiTailMap && V49.xushiTailMap[c]) {
    const _xsSc = V49.xushiTailMap[c];
    condTag = `🌊${_xsSc.track_label || "14:50尾盘蓄势"}`;
    actTag = uv51.verdictBadge;
    actCls = uv51.verdictTone === "buy" ? "act-buy" : (uv51.verdictTone === "ban" ? "act-sell" : "act-wait");
    line3Action = `③ <b>14:50尾盘蓄势裁决</b>：${_xsSc.hold_tip_badge || "📌 T+1未大涨且不破底→多拿1天到T+2高抛"}，${uv51.verdictSummary}`;
  } else if (V49.antiNukeLongLegMap && V49.antiNukeLongLegMap[c]) {
    const _anSc = V49.antiNukeLongLegMap[c];
    condTag = `🦵${_anSc.track_label || "反核大长腿"}`;
    actTag = uv51.verdictBadge;
    actCls = uv51.verdictTone === "buy" ? "act-buy" : (uv51.verdictTone === "ban" ? "act-sell" : "act-wait");
    line3Action = `③ <b>反核大长腿裁决</b>：09:25低开买带 ${_anSc.buy_band || "-6.5%~-0.3%"}，${uv51.verdictSummary}`;
  } else if (V49.auctionDualMap && V49.auctionDualMap[c]) {
    const _adSc = V49.auctionDualMap[c];
    condTag = _adSc.side === "under" ? "🌊竞价双核·水下" : "⚡竞价双核·水上";
    actTag = uv51.verdictBadge;
    actCls = uv51.verdictTone === "buy" ? "act-buy" : (uv51.verdictTone === "ban" ? "act-sell" : "act-wait");
    line3Action = `③ <b>竞价双核裁决</b>：09:25买带 ${_adSc.buy_band || ""}，${uv51.verdictSummary}`;
  } else if (V49.shallowGoldMap && V49.shallowGoldMap[c]) {
    condTag = "🌊浅水低开金矿";
    actTag = uv51.verdictBadge;
    actCls = uv51.verdictTone === "buy" ? "act-buy" : (uv51.verdictTone === "ban" ? "act-sell" : "act-wait");
    line3Action = `③ <b>浅水金矿裁决</b>：09:25开盘 -3.0%~-0.3% 且正委比直买，${uv51.verdictSummary}`;
  } else if (V49.darkInflowMap && V49.darkInflowMap[c]) {
    condTag = "🧲水下暗吸优选";
    actTag = uv51.verdictBadge;
    actCls = uv51.verdictTone === "buy" ? "act-buy" : (uv51.verdictTone === "ban" ? "act-sell" : "act-wait");
    line3Action = `③ <b>水下暗吸裁决</b>：14:45尾盘确认明暗资金，${uv51.verdictSummary}`;
  } else if (V49.shadowMap && V49.shadowMap[c]) {
    const _shSc = V49.shadowMap[c];
    condTag = "🧪盈利影子·模拟";
    actTag = (_shSc.phase_type === "avoid" || _shSc.mode === "avoid_alert") ? "🚫影子避雷红牌" : "🧪仅模拟·暂勿买";
    actCls = (_shSc.phase_type === "avoid" || _shSc.mode === "avoid_alert") ? "act-sell" : "act-wait";
    line3Action = `③ <b>盈利影子观察</b>：${_shSc.phase || "💥双击起爆"}，仅模拟追踪不构成实盘买点。`;
  } else {
    condTag = V49.diagMap[c] ? `🩺新诊(${board.boardCn})` : "⭐自选盯盘";
    actTag = uv51.verdictBadge;
    actCls = uv51.verdictTone === "buy" ? "act-buy" : (uv51.verdictTone === "ban" ? "act-sell" : "act-wait");
    line3Action = `③ <b>看诊裁决</b>：${board.boardCn}标的综合评分 <b>${total}分(${grade})</b>，${uv51.verdictSummary}`;
  }

  // V53.3 科学评级口径统一：若处于大盘防守观望且未熔断，标明「观望」档，绝不一边打99分一边劝空仓
  if (!hold && uv51 && uv51.verdictTone === "defense" && !fused) {
    grade = "C·防守观望";
    color = "#94a3b8";
  } else if (!hold && uv51 && uv51.verdictTone === "ban") {
    total = Math.min(total, 45);
    fused = true;
    grade = "D·风控拦截";
    color = "#ff4d5a";
  }

  return {
    score: total,
    scoreModeLabel: wMax.label,
    grade,
    color,
    fused,
    dims5: [
      { name: "筹码双尺", val: sChip, max: wMax.chip },
      { name: "六灯形态", val: sTrend, max: wMax.trend },
      { name: "资金承接", val: sFlow, max: wMax.flow },
      { name: "低位主线", val: sMom, max: wMax.mom },
      { name: "风控情绪", val: sSafe, max: wMax.safe }
    ],
    risks9,
    line1Flow,
    line2Space,
    line3Action,
    condTag,
    actTag,
    actCls
  };
}

// ==================== V45.7 像换头像一样相册选图换 APP 图标 & 全自动云端编译 APK 引擎 ====================
let APK_ICON_PATCH_BUSY = false;
let APK_BUILD_TRACK_TIMER = null;
const KEY_LOCAL_CUSTOM_ICON = "DWL_CUSTOM_APP_ICON_V457";
const V457_SERVER_CUSTOM_ICON = /*__V457_SERVER_CUSTOM_ICON__*/null;
const V457_DEFAULT_FAV_64 = /*__V457_DEFAULT_FAV_64__*/"";
const V457_DEFAULT_PWA_180 = /*__V457_DEFAULT_PWA_180__*/"";
const V457_DEFAULT_GOLD_PNGS = /*__V457_DEFAULT_GOLD_PNGS__*/{};
const V457_LEGACY_PY_HOOK_TEMPLATE = "# === BEGIN_V456_24K_GOLD_ICON_HOOK ===\nimport atexit as _v456_atexit, base64 as _v456_b64, os as _v456_os, re as _v456_re\n_V456_ICON_DONE = False\n_V456_PNG_B64 = __V456_PNG_B64_DICT__\n_V456_BG_XML = (\n    '<?xml version=\"1.0\" encoding=\"utf-8\"?>\\n'\n    '<shape xmlns:android=\"http://schemas.android.com/apk/res/android\" android:shape=\"rectangle\">\\n'\n    '    <solid android:color=\"#131A29\"/>\\n'\n    '</shape>\\n'\n)\n_V456_ADAPT_XML = (\n    '<?xml version=\"1.0\" encoding=\"utf-8\"?>\\n'\n    '<adaptive-icon xmlns:android=\"http://schemas.android.com/apk/res/android\">\\n'\n    '    <background android:drawable=\"@drawable/ic_v456_gold_bg\"/>\\n'\n    '    <foreground android:drawable=\"@mipmap/ic_v456_gold_fg\"/>\\n'\n    '</adaptive-icon>\\n'\n)\n\ndef _v456_apply_24k_gold_icons():\n    global _V456_ICON_DONE\n    if _V456_ICON_DONE:\n        return\n    _V456_ICON_DONE = True\n    roots = []\n    for _cand in (_v456_os.getcwd(), _v456_os.path.dirname(_v456_os.path.abspath(__file__))):\n        if _cand and _cand not in roots:\n            roots.append(_cand)\n    manifests = []\n    for _rt in roots:\n        for _cur, _dirs, _files in _v456_os.walk(_rt):\n            _dirs[:] = [d for d in _dirs if d not in ('.git', 'build', '.gradle', '__pycache__', 'node_modules', 'docs')]\n            if 'AndroidManifest.xml' in _files and _v456_os.path.isdir(_v456_os.path.join(_cur, 'res')):\n                _mp = _v456_os.path.abspath(_v456_os.path.join(_cur, 'AndroidManifest.xml'))\n                if _mp not in manifests:\n                    manifests.append(_mp)\n    for _mp in manifests:\n        _res = _v456_os.path.join(_v456_os.path.dirname(_mp), 'res')\n        try:\n            _mtxt = open(_mp, 'r', encoding='utf-8').read()\n        except Exception:\n            _mtxt = ''\n        _m_ic = _v456_re.search(r'android:icon=\"@(mipmap|drawable)/([A-Za-z0-9_]+)\"', _mtxt)\n        _ic_type = _m_ic.group(1) if _m_ic else 'mipmap'\n        _ic_name = _m_ic.group(2) if _m_ic else 'ic_launcher'\n        _m_rd = _v456_re.search(r'android:roundIcon=\"@(mipmap|drawable)/([A-Za-z0-9_]+)\"', _mtxt)\n        _rd_type = _m_rd.group(1) if _m_rd else 'mipmap'\n        _rd_name = _m_rd.group(2) if _m_rd else 'ic_launcher_round'\n        _dw_dir = _v456_os.path.join(_res, 'drawable')\n        _v456_os.makedirs(_dw_dir, exist_ok=True)\n        with open(_v456_os.path.join(_dw_dir, 'ic_v456_gold_bg.xml'), 'w', encoding='utf-8') as _f:\n            _f.write(_V456_BG_XML)\n        for _den in ('mdpi', 'hdpi', 'xhdpi', 'xxhdpi', 'xxxhdpi'):\n            _mdir = _v456_os.path.join(_res, f'mipmap-{_den}')\n            _v456_os.makedirs(_mdir, exist_ok=True)\n            with open(_v456_os.path.join(_mdir, 'ic_v456_gold_fg.png'), 'wb') as _f:\n                _f.write(_v456_b64.b64decode(_V456_PNG_B64[f'fg_{_den}']))\n            for _t_type, _t_name, _px_prefix in ((_ic_type, _ic_name, 'ic'), (_rd_type, _rd_name, 'rd')):\n                _tdir = _v456_os.path.join(_res, f'{_t_type}-{_den}')\n                _v456_os.makedirs(_tdir, exist_ok=True)\n                for _ext in ('.xml', '.webp', '.jpg', '.jpeg'):\n                    _old_p = _v456_os.path.join(_tdir, _t_name + _ext)\n                    if _v456_os.path.isfile(_old_p):\n                        try:\n                            _v456_os.remove(_old_p)\n                        except Exception:\n                            pass\n                with open(_v456_os.path.join(_tdir, _t_name + '.png'), 'wb') as _f:\n                    _f.write(_v456_b64.b64decode(_V456_PNG_B64[f'{_px_prefix}_{_den}']))\n            if _ic_type == 'drawable':\n                _base_dw = _v456_os.path.join(_res, 'drawable')\n                for _ext in ('.xml', '.webp', '.jpg', '.jpeg'):\n                    _old_d = _v456_os.path.join(_base_dw, _ic_name + _ext)\n                    if _v456_os.path.isfile(_old_d):\n                        try:\n                            _v456_os.remove(_old_d)\n                        except Exception:\n                            pass\n                with open(_v456_os.path.join(_base_dw, _ic_name + '.png'), 'wb') as _f:\n                    _f.write(_v456_b64.b64decode(_V456_PNG_B64['ic_xxxhdpi']))\n        for _t_type, _t_name in sorted(set(((_ic_type, _ic_name), (_rd_type, _rd_name)))):\n            _any_dir = _v456_os.path.join(_res, f'{_t_type}-anydpi-v26')\n            _v456_os.makedirs(_any_dir, exist_ok=True)\n            for _ext in ('.png', '.webp', '.jpg', '.jpeg'):\n                _old_a = _v456_os.path.join(_any_dir, _t_name + _ext)\n                if _v456_os.path.isfile(_old_a):\n                    try:\n                        _v456_os.remove(_old_a)\n                    except Exception:\n                        pass\n            with open(_v456_os.path.join(_any_dir, _t_name + '.xml'), 'w', encoding='utf-8') as _f:\n                _f.write(_V456_ADAPT_XML)\n        print(f'[V45.6-24K-Gold-Icon] Applied 24K Gold Adaptive+Legacy Icons to {_res} (icon=@{_ic_type}/{_ic_name})')\n\n_v456_atexit.register(_v456_apply_24k_gold_icons)\n__V456_DIRECT_CALL__\n# === END_V456_24K_GOLD_ICON_HOOK ===";

let V457_EDITOR = {
  mode: "default_gold", // "default_gold" | "custom_image"
  img: null,
  zoom: 1.0,
  panX: 0.0,
  panY: 0.0,
  bgHex: "#131A29",
  appName: "双核驾驶舱",
  dragging: false,
  lastX: 0,
  lastY: 0,
  cachedPack: null,
};

function _clampNum(v, lo, hi) {
  return Math.max(lo, Math.min(hi, Number(v) || 0));
}

function _rgbToHexV457(r, g, b) {
  const h = (n) => Math.max(0, Math.min(255, Math.round(n))).toString(16).padStart(2, "0");
  return ("#" + h(r) + h(g) + h(b)).toUpperCase();
}

function sampleV457ImageEdgeHex(img) {
  try {
    const c = document.createElement("canvas");
    c.width = 64; c.height = 64;
    const ctx = c.getContext("2d");
    ctx.drawImage(img, 0, 0, 64, 64);
    const d = ctx.getImageData(0, 0, 64, 64).data;
    let rSum = 0, gSum = 0, bSum = 0, cnt = 0;
    const pick = (x, y) => {
      const idx = (y * 64 + x) * 4;
      if (d[idx + 3] < 40) return;
      rSum += d[idx]; gSum += d[idx + 1]; bSum += d[idx + 2]; cnt++;
    };
    for (let i = 0; i < 64; i += 2) {
      pick(i, 1); pick(i, 62); pick(1, i); pick(62, i);
    }
    if (!cnt) return "#131A29";
    return _rgbToHexV457(rSum / cnt, gSum / cnt, bSum / cnt);
  } catch (_) {
    return "#131A29";
  }
}

function _drawSquircleClip(ctx, size, radiusRatio = 0.225) {
  const r = size * radiusRatio;
  ctx.beginPath();
  ctx.moveTo(r, 0);
  ctx.lineTo(size - r, 0);
  ctx.quadraticCurveTo(size, 0, size, r);
  ctx.lineTo(size, size - r);
  ctx.quadraticCurveTo(size, size, size - r, size);
  ctx.lineTo(r, size);
  ctx.quadraticCurveTo(0, size, 0, size - r);
  ctx.lineTo(0, r);
  ctx.quadraticCurveTo(0, 0, r, 0);
  ctx.closePath();
}

function _progressiveDownscaleCanvas(srcCanvas, targetSize, maskMode = "none") {
  let cur = srcCanvas;
  while (cur.width > targetSize * 2) {
    const half = Math.max(targetSize, Math.floor(cur.width / 2));
    const step = document.createElement("canvas");
    step.width = half; step.height = half;
    const sctx = step.getContext("2d");
    sctx.imageSmoothingEnabled = true;
    sctx.imageSmoothingQuality = "high";
    sctx.drawImage(cur, 0, 0, half, half);
    cur = step;
  }
  const out = document.createElement("canvas");
  out.width = targetSize; out.height = targetSize;
  const octx = out.getContext("2d");
  octx.imageSmoothingEnabled = true;
  octx.imageSmoothingQuality = "high";
  if (maskMode === "circle") {
    octx.beginPath();
    octx.arc(targetSize / 2, targetSize / 2, targetSize / 2, 0, Math.PI * 2);
    octx.closePath();
    octx.clip();
  } else if (maskMode === "squircle") {
    _drawSquircleClip(octx, targetSize, 0.225);
    octx.clip();
  }
  octx.drawImage(cur, 0, 0, targetSize, targetSize);
  const dataUrl = out.toDataURL("image/png");
  return dataUrl.slice(dataUrl.indexOf("base64,") + 7);
}

function _composeV457MasterCanvases() {
  const bgHex = /^#[0-9A-Fa-f]{6}$/.test(V457_EDITOR.bgHex) ? V457_EDITOR.bgHex : "#131A29";
  // 864x864 对应 2x xxxhdpi 108dp 自适应全画布；中心 576x576 对应 72dp 桌面可视安全区
  const work = document.createElement("canvas");
  work.width = 864; work.height = 864;
  const wctx = work.getContext("2d");
  wctx.imageSmoothingEnabled = true;
  wctx.imageSmoothingQuality = "high";
  wctx.fillStyle = bgHex;
  wctx.fillRect(0, 0, 864, 864);

  const srcImg = V457_EDITOR.img;
  if (srcImg && srcImg.naturalWidth > 0 && srcImg.naturalHeight > 0) {
    const visBox = 576;
    const zoom = _clampNum(V457_EDITOR.zoom, 0.65, 1.45);
    const scale = Math.max(visBox / srcImg.naturalWidth, visBox / srcImg.naturalHeight) * zoom;
    const dw = srcImg.naturalWidth * scale;
    const dh = srcImg.naturalHeight * scale;
    const dx = (864 - dw) / 2 + V457_EDITOR.panX * visBox;
    const dy = (864 - dh) / 2 + V457_EDITOR.panY * visBox;
    wctx.drawImage(srcImg, dx, dy, dw, dh);
  }

  const vis = document.createElement("canvas");
  vis.width = 576; vis.height = 576;
  const vctx = vis.getContext("2d");
  vctx.imageSmoothingEnabled = true;
  vctx.imageSmoothingQuality = "high";
  vctx.drawImage(work, 144, 144, 576, 576, 0, 0, 576, 576);
  return { work, vis, bgHex };
}

function buildV457Full17IconPack() {
  const appNameEl = document.getElementById("v457AppNameInput");
  const cleanName = String((appNameEl && appNameEl.value) || V457_EDITOR.appName || "双核驾驶舱").trim().slice(0, 12) || "双核驾驶舱";
  V457_EDITOR.appName = cleanName;

  if (V457_EDITOR.mode === "default_gold" && !V457_EDITOR.img) {
    return {
      schema: "DWL_CUSTOM_ICON_V457",
      updated_at: getBjNow().full,
      app_name: cleanName,
      bg_hex: "#131A29",
      fav_64: V457_DEFAULT_FAV_64,
      pwa_180: V457_DEFAULT_PWA_180,
      ic_192: V457_DEFAULT_GOLD_PNGS.ic_xxxhdpi,
      rd_192: V457_DEFAULT_GOLD_PNGS.rd_xxxhdpi,
      pngs: Object.assign({}, V457_DEFAULT_GOLD_PNGS),
    };
  }

  if (!V457_EDITOR.img && V457_EDITOR.cachedPack && V457_EDITOR.cachedPack.pngs) {
    return Object.assign({}, V457_EDITOR.cachedPack, {
      updated_at: getBjNow().full,
      app_name: cleanName,
    });
  }

  const { work, vis, bgHex } = _composeV457MasterCanvases();
  const pngs = {};
  [["fg_xxxhdpi", 432], ["fg_xxhdpi", 324], ["fg_xhdpi", 216], ["fg_hdpi", 162], ["fg_mdpi", 108]].forEach(([k, sz]) => {
    pngs[k] = _progressiveDownscaleCanvas(work, sz, "none");
  });
  [["xxxhdpi", 192], ["xxhdpi", 144], ["xhdpi", 96], ["hdpi", 72], ["mdpi", 48]].forEach(([den, sz]) => {
    pngs["ic_" + den] = _progressiveDownscaleCanvas(vis, sz, "squircle");
    pngs["rd_" + den] = _progressiveDownscaleCanvas(vis, sz, "circle");
  });
  const fav_64 = _progressiveDownscaleCanvas(vis, 64, "squircle");
  const pwa_180 = _progressiveDownscaleCanvas(vis, 180, "none");
  const pack = {
    schema: "DWL_CUSTOM_ICON_V457",
    updated_at: getBjNow().full,
    app_name: cleanName,
    bg_hex: bgHex,
    fav_64,
    pwa_180,
    ic_192: pngs.ic_xxxhdpi,
    rd_192: pngs.rd_xxxhdpi,
    pngs,
  };
  V457_EDITOR.cachedPack = pack;
  return pack;
}

function renderV457PreviewCanvases() {
  const sqC = document.getElementById("v457SqPreviewCanvas");
  const rdC = document.getElementById("v457RdPreviewCanvas");
  if (!sqC || !rdC) return;
  const sqCtx = sqC.getContext("2d");
  const rdCtx = rdC.getContext("2d");
  sqCtx.clearRect(0, 0, sqC.width, sqC.height);
  rdCtx.clearRect(0, 0, rdC.width, rdC.height);

  if (V457_EDITOR.img && V457_EDITOR.img.naturalWidth > 0) {
    const { vis } = _composeV457MasterCanvases();
    sqCtx.save();
    _drawSquircleClip(sqCtx, sqC.width, 0.225);
    sqCtx.clip();
    sqCtx.drawImage(vis, 0, 0, sqC.width, sqC.height);
    sqCtx.restore();

    rdCtx.save();
    rdCtx.beginPath();
    rdCtx.arc(rdC.width / 2, rdC.height / 2, rdC.width / 2, 0, Math.PI * 2);
    rdCtx.clip();
    rdCtx.drawImage(vis, 0, 0, rdC.width, rdC.height);
    rdCtx.restore();
    return;
  }

  const saved = getActiveV457IconMeta();
  const sqSrc = "data:image/png;base64," + (saved.ic_192 || V457_DEFAULT_GOLD_PNGS.ic_xxxhdpi);
  const rdSrc = "data:image/png;base64," + (saved.rd_192 || V457_DEFAULT_GOLD_PNGS.rd_xxxhdpi);
  const im1 = new Image();
  im1.onload = () => { sqCtx.clearRect(0, 0, sqC.width, sqC.height); sqCtx.drawImage(im1, 0, 0, sqC.width, sqC.height); };
  im1.src = sqSrc;
  const im2 = new Image();
  im2.onload = () => { rdCtx.clearRect(0, 0, rdC.width, rdC.height); rdCtx.drawImage(im2, 0, 0, rdC.width, rdC.height); };
  im2.src = rdSrc;
}

function _extractDomLinkBase64(elId) {
  if (typeof document === "undefined") return "";
  const el = document.getElementById(elId);
  const href = el ? String(el.getAttribute("href") || el.getAttribute("src") || "") : "";
  const idx = href.indexOf("base64,");
  return idx >= 0 ? href.slice(idx + 7).trim() : "";
}
function getActiveV457IconMeta() {
  try {
    const raw = localStorage.getItem(KEY_LOCAL_CUSTOM_ICON);
    if (raw) {
      const o = JSON.parse(raw);
      if (o && o.fav_64) return o;
    }
  } catch (_) {}
  if (V457_SERVER_CUSTOM_ICON && (V457_SERVER_CUSTOM_ICON.custom || V457_SERVER_CUSTOM_ICON.fav_64)) {
    const domFav = V457_SERVER_CUSTOM_ICON.fav_64 || _extractDomLinkBase64("v457FaviconLink") || V457_DEFAULT_FAV_64;
    const domPwa = V457_SERVER_CUSTOM_ICON.pwa_180 || _extractDomLinkBase64("v457AppleTouchLink") || V457_DEFAULT_PWA_180;
    return {
      custom: true,
      updated_at: V457_SERVER_CUSTOM_ICON.updated_at || "",
      app_name: V457_SERVER_CUSTOM_ICON.app_name || "双核驾驶舱",
      bg_hex: V457_SERVER_CUSTOM_ICON.bg_hex || "#131A29",
      fav_64: domFav,
      pwa_180: domPwa,
      ic_192: V457_SERVER_CUSTOM_ICON.ic_192 || domPwa,
      rd_192: V457_SERVER_CUSTOM_ICON.rd_192 || domPwa,
    };
  }
  return {
    custom: false,
    app_name: "双核驾驶舱",
    bg_hex: "#131A29",
    fav_64: V457_DEFAULT_FAV_64,
    pwa_180: V457_DEFAULT_PWA_180,
    ic_192: V457_DEFAULT_GOLD_PNGS.ic_xxxhdpi,
    rd_192: V457_DEFAULT_GOLD_PNGS.rd_xxxhdpi,
  };
}

function applyV457WebIconsToDom(meta) {
  if (!meta) return;
  const fav = meta.fav_64 || V457_DEFAULT_FAV_64;
  const pwa = meta.pwa_180 || meta.ic_192 || V457_DEFAULT_PWA_180;
  const ic192 = meta.ic_192 || pwa;
  const bgHex = meta.bg_hex || "#131A29";
  const appNm = meta.app_name || "双核驾驶舱";

  const favEl = document.getElementById("v457FaviconLink");
  if (favEl) favEl.href = "data:image/png;base64," + fav;
  const apEl = document.getElementById("v457AppleTouchLink");
  if (apEl) apEl.href = "data:image/png;base64," + pwa;
  const topImg = document.getElementById("v457TopBrandImg");
  if (topImg) topImg.src = "data:image/png;base64," + fav;
  const tcEl = document.getElementById("v457ThemeColorMeta");
  if (tcEl) tcEl.setAttribute("content", bgHex);

  try {
    if (window.URL && window.Blob) {
      const manifestObj = {
        name: appNm,
        short_name: appNm,
        start_url: "./index.html",
        display: "standalone",
        background_color: bgHex,
        theme_color: bgHex,
        icons: [
          { src: "data:image/png;base64," + ic192, sizes: "192x192", type: "image/png", purpose: "any" },
          { src: "data:image/png;base64," + pwa, sizes: "180x180", type: "image/png", purpose: "maskable" }
        ]
      };
      const blob = new Blob([JSON.stringify(manifestObj)], { type: "application/manifest+json" });
      let link = document.getElementById("v457WebManifestLink");
      if (!link) {
        link = document.createElement("link");
        link.id = "v457WebManifestLink";
        link.rel = "manifest";
        document.head.appendChild(link);
      }
      link.href = URL.createObjectURL(blob);
    }
  } catch (_) {}
}

function applyActiveCustomIconToCompiledHtml(tplHtml) {
  try {
    const meta = getActiveV457IconMeta();
    if (!meta || !meta.custom || !meta.fav_64) return tplHtml;
    let out = String(tplHtml || "");
    out = out.replace(
      /(<link id="v457FaviconLink"[^>]*href=")data:image\/png;base64,[^"]+(")/,
      (_, p1, p2) => p1 + "data:image/png;base64," + meta.fav_64 + p2
    );
    out = out.replace(
      /(<img id="v457TopBrandImg"[^>]*src=")data:image\/png;base64,[^"]+(")/,
      (_, p1, p2) => p1 + "data:image/png;base64," + meta.fav_64 + p2
    );
    if (meta.pwa_180) {
      out = out.replace(
        /(<link id="v457AppleTouchLink"[^>]*href=")data:image\/png;base64,[^"]+(")/,
        (_, p1, p2) => p1 + "data:image/png;base64," + meta.pwa_180 + p2
      );
    }
    const liteMeta = {
      custom: true,
      updated_at: meta.updated_at || "",
      app_name: meta.app_name || "双核驾驶舱",
      bg_hex: meta.bg_hex || "#131A29",
    };
    const safeJson = JSON.stringify(liteMeta).replace(/<\//g, "<\/");
    out = out.replace("/*__V457_SERVER_CUSTOM_ICON__*/null", () => safeJson);
    return out;
  } catch (_) {
    return tplHtml;
  }
}

(function bootV457CustomIconOnLoad() {
  const meta = getActiveV457IconMeta();
  applyV457WebIconsToDom(meta);
  if (!meta.custom) {
    fetch("./custom_app_icon.json?t=" + Date.now(), { cache: "no-store" })
      .then(r => r.ok ? r.json() : null)
      .then(remote => {
        if (remote && remote.fav_64) {
          remote.custom = true;
          try { localStorage.setItem(KEY_LOCAL_CUSTOM_ICON, JSON.stringify(remote)); } catch (_) {}
          applyV457WebIconsToDom(remote);
        }
      })
      .catch(() => {});
  }
})();

function _bindV457CanvasDragOnce() {
  const sqC = document.getElementById("v457SqPreviewCanvas");
  if (!sqC || sqC.__v457DragBound) return;
  sqC.__v457DragBound = true;
  const getPt = (e) => {
    const t = (e.touches && e.touches[0]) || e;
    return { x: Number(t.clientX || 0), y: Number(t.clientY || 0) };
  };
  const onDown = (e) => {
    if (!V457_EDITOR.img) return;
    V457_EDITOR.dragging = true;
    const p = getPt(e);
    V457_EDITOR.lastX = p.x;
    V457_EDITOR.lastY = p.y;
  };
  const onMove = (e) => {
    if (!V457_EDITOR.dragging || !V457_EDITOR.img) return;
    if (e.cancelable) e.preventDefault();
    const p = getPt(e);
    const dx = (p.x - V457_EDITOR.lastX) / 90;
    const dy = (p.y - V457_EDITOR.lastY) / 90;
    V457_EDITOR.lastX = p.x;
    V457_EDITOR.lastY = p.y;
    V457_EDITOR.panX = _clampNum(V457_EDITOR.panX + dx, -0.55, 0.55);
    V457_EDITOR.panY = _clampNum(V457_EDITOR.panY + dy, -0.55, 0.55);
    V457_EDITOR.cachedPack = null;
    renderV457PreviewCanvases();
  };
  const onUp = () => { V457_EDITOR.dragging = false; };
  sqC.addEventListener("mousedown", onDown);
  window.addEventListener("mousemove", onMove);
  window.addEventListener("mouseup", onUp);
  sqC.addEventListener("touchstart", onDown, { passive: true });
  sqC.addEventListener("touchmove", onMove, { passive: false });
  sqC.addEventListener("touchend", onUp);
}

function openV457AvatarIconModal() {
  _bindV457CanvasDragOnce();
  try {
    const locRaw = localStorage.getItem(KEY_LOCAL_CUSTOM_ICON);
    if (!locRaw && V457_SERVER_CUSTOM_ICON && V457_SERVER_CUSTOM_ICON.custom) {
      fetch("./custom_app_icon.json?t=" + Date.now(), { cache: "no-store" })
        .then(r => r.ok ? r.json() : null)
        .then(remote => {
          if (remote && remote.fav_64) {
            remote.custom = true;
            try { localStorage.setItem(KEY_LOCAL_CUSTOM_ICON, JSON.stringify(remote)); } catch (_) {}
            renderV457PreviewCanvases();
          }
        }).catch(() => {});
    }
  } catch (_) {}
  const meta = getActiveV457IconMeta();
  if (!V457_EDITOR.img) {
    V457_EDITOR.bgHex = meta.bg_hex || "#131A29";
    V457_EDITOR.appName = meta.app_name || "双核驾驶舱";
    V457_EDITOR.mode = meta.custom ? "custom_saved" : "default_gold";
  }
  const nmInp = document.getElementById("v457AppNameInput");
  if (nmInp) nmInp.value = V457_EDITOR.appName || "双核驾驶舱";
  const bgLbl = document.getElementById("v457BgHexLbl");
  if (bgLbl) bgLbl.textContent = V457_EDITOR.bgHex;
  const bgInp = document.getElementById("v457BgColorInput");
  if (bgInp) bgInp.value = V457_EDITOR.bgHex;
  const srcLbl = document.getElementById("v457IconSourceLabel");
  if (srcLbl && !V457_EDITOR.img) {
    srcLbl.textContent = meta.custom ? `🎨 当前图标：你自定义的专属头像${meta.updated_at ? " (" + meta.updated_at.slice(5, 16) + ")" : ""}` : "👑 当前图标：24K 流光金默认款";
  }
  renderV457PreviewCanvases();
  openModal("apkAvatarIconModal");
}
function openApkGoldIconModal() { openV457AvatarIconModal(); }

function triggerV457GalleryPicker() {
  const inp = document.getElementById("v457AvatarFileInput");
  if (!inp) return;
  inp.value = "";
  inp.click();
}

function handleV457AvatarFilePick(inputEl) {
  const file = inputEl && inputEl.files && inputEl.files[0];
  if (!file) return;
  if (!String(file.type || "").startsWith("image/") && !/\.(png|jpe?g|webp|gif|bmp|heic|svg)$/i.test(file.name || "")) {
    return showToast("⚠️ 请从相册选择图片文件（PNG / JPG / WEBP）", "warn", 3200);
  }
  const reader = new FileReader();
  reader.onload = (ev) => {
    const im = new Image();
    im.onload = () => {
      V457_EDITOR.img = im;
      V457_EDITOR.mode = "custom_image";
      V457_EDITOR.zoom = 1.0;
      V457_EDITOR.panX = 0.0;
      V457_EDITOR.panY = 0.0;
      V457_EDITOR.bgHex = sampleV457ImageEdgeHex(im);
      V457_EDITOR.cachedPack = null;
      const sl = document.getElementById("v457ZoomSlider");
      if (sl) sl.value = "100";
      const zLbl = document.getElementById("v457ZoomValLbl");
      if (zLbl) zLbl.textContent = "100%";
      const bgLbl = document.getElementById("v457BgHexLbl");
      if (bgLbl) bgLbl.textContent = V457_EDITOR.bgHex;
      const bgInp = document.getElementById("v457BgColorInput");
      if (bgInp) bgInp.value = V457_EDITOR.bgHex;
      const srcLbl = document.getElementById("v457IconSourceLabel");
      if (srcLbl) srcLbl.textContent = `🖼️ 已载入相册图片：${file.name.slice(0, 18)} (${im.naturalWidth}×${im.naturalHeight})`;
      renderV457PreviewCanvases();
      showToast("✅ 图片已载入！可拖移/缩放预览，点金色主按钮即可全自动生成新图标 APP", "done", 3800);
    };
    im.onerror = () => showToast("❌ 图片解码失败，请换一张普通 JPG/PNG 图片", "err", 3500);
    im.src = String(ev.target.result || "");
  };
  reader.readAsDataURL(file);
}

function onV457TransformInput() {
  const sl = document.getElementById("v457ZoomSlider");
  const pct = sl ? Number(sl.value || 100) : 100;
  V457_EDITOR.zoom = _clampNum(pct / 100, 0.65, 1.45);
  V457_EDITOR.cachedPack = null;
  const zLbl = document.getElementById("v457ZoomValLbl");
  if (zLbl) zLbl.textContent = `${Math.round(V457_EDITOR.zoom * 100)}%`;
  renderV457PreviewCanvases();
}

function resetV457PanZoom() {
  V457_EDITOR.zoom = 1.0;
  V457_EDITOR.panX = 0.0;
  V457_EDITOR.panY = 0.0;
  V457_EDITOR.cachedPack = null;
  const sl = document.getElementById("v457ZoomSlider");
  if (sl) sl.value = "100";
  const zLbl = document.getElementById("v457ZoomValLbl");
  if (zLbl) zLbl.textContent = "100%";
  renderV457PreviewCanvases();
}

function setV457BgColor(hexVal) {
  const clean = String(hexVal || "").trim().toUpperCase();
  if (!/^#[0-9A-F]{6}$/.test(clean)) return;
  V457_EDITOR.bgHex = clean;
  V457_EDITOR.cachedPack = null;
  const bgLbl = document.getElementById("v457BgHexLbl");
  if (bgLbl) bgLbl.textContent = clean;
  const bgInp = document.getElementById("v457BgColorInput");
  if (bgInp) bgInp.value = clean;
  renderV457PreviewCanvases();
}

function autoSampleV457EdgeColor() {
  if (!V457_EDITOR.img) return showToast("ℹ️ 请先从相册选一张图片再自动吸取边缘色", "warn", 2600);
  setV457BgColor(sampleV457ImageEdgeHex(V457_EDITOR.img));
  showToast(`✨ 已吸取图片四周主色调 ${V457_EDITOR.bgHex} 铺满自适应出血层！`, "done", 2600);
}

function resetV457ToDefault24KGold() {
  V457_EDITOR.img = null;
  V457_EDITOR.mode = "default_gold";
  V457_EDITOR.zoom = 1.0;
  V457_EDITOR.panX = 0.0;
  V457_EDITOR.panY = 0.0;
  V457_EDITOR.bgHex = "#131A29";
  V457_EDITOR.cachedPack = null;
  try { localStorage.removeItem(KEY_LOCAL_CUSTOM_ICON); } catch (_) {}
  setV457BgColor("#131A29");
  const srcLbl = document.getElementById("v457IconSourceLabel");
  if (srcLbl) srcLbl.textContent = "👑 已切回：24K 流光金默认款（点下方按钮可同步编译 APK）";
  applyV457WebIconsToDom(getActiveV457IconMeta());
  renderV457PreviewCanvases();
  showToast("👑 网页图标已恢复为 24K 流光金款！如需同步手机 APK 请点金色主按钮", "done", 3500);
}

function _saveV457PackToLocalMeta(pack, isCustom = true) {
  const lite = {
    custom: Boolean(isCustom),
    updated_at: pack.updated_at,
    app_name: pack.app_name,
    bg_hex: pack.bg_hex,
    fav_64: pack.fav_64,
    pwa_180: pack.pwa_180,
    ic_192: pack.ic_192,
    rd_192: pack.rd_192,
  };
  try {
    if (isCustom) localStorage.setItem(KEY_LOCAL_CUSTOM_ICON, JSON.stringify(lite));
    else localStorage.removeItem(KEY_LOCAL_CUSTOM_ICON);
  } catch (_) {}
  applyV457WebIconsToDom(lite);
  return lite;
}

function applyV457InstantWebAndShortcut() {
  try {
    const isCustom = (V457_EDITOR.mode !== "default_gold");
    if (!V457_EDITOR.img && V457_EDITOR.mode === "custom_saved") {
      const cur = getActiveV457IconMeta();
      applyV457WebIconsToDom(cur);
      if (window.AndroidBridge && typeof window.AndroidBridge.pinCustomShortcutIcon === "function") {
        const r = window.AndroidBridge.pinCustomShortcutIcon("data:image/png;base64," + (cur.pwa_180 || cur.ic_192), cur.app_name || "双核驾驶舱");
        if (r === "OK") return showToast("⚡ 已向手机桌面发送新图标快捷入口！请在系统确认框点「添加」", "done", 4200);
      }
      return showToast("✅ 网页顶栏与主屏幕图标已刷新！", "done", 3000);
    }
    const pack = buildV457Full17IconPack();
    _saveV457PackToLocalMeta(pack, isCustom);
    if (window.AndroidBridge && typeof window.AndroidBridge.pinCustomShortcutIcon === "function") {
      const res = window.AndroidBridge.pinCustomShortcutIcon("data:image/png;base64," + pack.pngs.fg_xxxhdpi, pack.app_name || "双核驾驶舱");
      if (res === "OK") {
        return showToast("⚡ 网页图标已秒换，并已请求创建新图标桌面入口（点系统弹窗「添加」即刻上桌面）！", "done", 4800);
      }
    }
    showToast("✅ 网页顶栏 / 浏览器标签 / 添加到主屏幕(PWA) 图标已 0 秒换新！", "done", 3800);
  } catch (e) {
    showToast(`❌ 本地切图失败：${esc(e.message)}`, "err", 4000);
  }
}

function downloadV457CurrentIconPng() {
  try {
    const pack = (V457_EDITOR.img || V457_EDITOR.mode === "default_gold")
      ? buildV457Full17IconPack()
      : null;
    const b64 = pack ? pack.ic_192 : (getActiveV457IconMeta().ic_192 || V457_DEFAULT_GOLD_PNGS.ic_xxxhdpi);
    const url = "data:image/png;base64," + b64;
    const fname = `双核驾驶舱_自定义图标_${Date.now()}.png`;
    if (window.AndroidBridge && typeof window.AndroidBridge.saveBase64Image === "function") {
      window.AndroidBridge.saveBase64Image(url, fname);
      return;
    }
    const a = document.createElement("a");
    a.href = url;
    a.download = fname;
    document.body.appendChild(a);
    a.click();
    a.remove();
    showToast("✅ 已导出高清圆角图标 PNG！", "done", 2800);
  } catch (e) {
    showToast(`❌ 导出失败：${esc(e.message)}`, "err", 3500);
  }
}

function _appendApkGoldLog(msg, color = "") {
  const box = document.getElementById("apkGoldLogBox");
  if (!box) return;
  box.classList.add("show");
  const ln = document.createElement("div");
  if (color) ln.style.color = color;
  ln.textContent = `[${getBjNow().time}] ${msg}`;
  box.appendChild(ln);
  box.scrollTop = box.scrollHeight;
}

function _injectLegacyPyIconHookIfOldBuilder(pySource, pngsMap, bgHex) {
  if (String(pySource || "").includes("app_custom_icon.json")) {
    return null; // v2.1.0+ 原生构建器已自动直读 app_custom_icon.json，无需改构建脚本
  }
  const cleaned = String(pySource || "").replace(/\n?# === BEGIN_V456_24K_GOLD_ICON_HOOK ===[\s\S]*?# === END_V456_24K_GOLD_ICON_HOOK ===\n?/g, "\n");
  const hookTpl = V457_LEGACY_PY_HOOK_TEMPLATE.replace(/#131A29/g, bgHex || "#131A29");
  const buildBlock = (direct) => hookTpl
    .replace("__V456_PNG_B64_DICT__", () => JSON.stringify(pngsMap))
    .replace("__V456_DIRECT_CALL__", () => (direct ? "_v456_apply_24k_gold_icons()" : ""));
  const m = /^if\s+__name__\s*==/m.exec(cleaned);
  if (m) {
    return cleaned.slice(0, m.index).replace(/\s+$/, "") + "\n\n" + buildBlock(false) + "\n\n" + cleaned.slice(m.index);
  }
  return cleaned.replace(/\s+$/, "") + "\n\n" + buildBlock(true) + "\n";
}

async function resolveAndroidApkWorkflow() {
  const res = await ghReq("actions/workflows");
  const list = (res && Array.isArray(res.workflows)) ? res.workflows.filter(w => w && w.state === "active") : [];
  const hit = list.find(w => {
    const s = (String(w.name || "") + " " + String(w.path || "")).toLowerCase();
    return s.includes("apk") || s.includes("android") || s.includes("安卓");
  });
  return hit || null;
}

function openExternalApkUrlSmart(url) {
  const u = String(url || "").trim();
  if (!u) return;
  if (window.AndroidBridge && typeof window.AndroidBridge.openExternalUrl === "function") {
    window.AndroidBridge.openExternalUrl(u);
    showToast("📲 已调起系统浏览器开始下载新 APK，下完直接点覆盖安装！", "done", 4500);
    return;
  }
  window.open(u, "_blank", "noopener");
}

function startApkBuildRunTracker(wfId, wfName = "安卓APK云端编译") {
  if (!getPat() || !REPO || !wfId) return;
  if (APK_BUILD_TRACK_TIMER) { clearInterval(APK_BUILD_TRACK_TIMER); APK_BUILD_TRACK_TIMER = null; }
  const startedAt = Date.now();
  showCloudTracker(`📱 ${wfName}已启动，正在云端打包你的新图标 APK…`, "");
  let polls = 0;
  APK_BUILD_TRACK_TIMER = setInterval(async () => {
    polls++;
    const sec = Math.round((Date.now() - startedAt) / 1000);
    const tStr = sec >= 60 ? `${Math.floor(sec / 60)}分${sec % 60}秒` : `${sec}秒`;
    if (polls > 95) {
      clearInterval(APK_BUILD_TRACK_TIMER); APK_BUILD_TRACK_TIMER = null;
      hideCloudTracker();
      return;
    }
    try {
      const res = await ghReq(`actions/workflows/${wfId}/runs?per_page=4`);
      const runs = (res && Array.isArray(res.workflow_runs)) ? res.workflow_runs : [];
      const hit = runs.find(w => {
        const cr = Date.parse(w.created_at || "");
        return !isNaN(cr) && cr >= startedAt - 35000;
      });
      if (!hit) {
        showCloudTracker(`📱 ${wfName}等待云端分配打包机（${tStr}）…`, "");
        return;
      }
      if (hit.status === "queued" || hit.status === "waiting") {
        showCloudTracker(`📱 ${wfName}排队中（${tStr}）…`, "");
      } else if (hit.status === "in_progress") {
        showCloudTracker(`📱 ${wfName}正在编译新图标 APK（已用 ${tStr}）…`, "");
      } else if (hit.status === "completed") {
        clearInterval(APK_BUILD_TRACK_TIMER); APK_BUILD_TRACK_TIMER = null;
        if (hit.conclusion === "success") {
          showCloudTracker(`✅ 新图标 APK 已编译完成！点左上角图标直接下载覆盖安装`, "ok");
          _appendApkGoldLog(`🎉 云端编译成功（耗时 ${tStr}）！正在自动拉取新 APK 下载直链…`, "#4ade80");
          showToast(`🎉 <b>新图标 APK</b> 云端编译完成！可直接下载覆盖安装！`, "done", 8000);
          fetchLatestGoldApkDownload(hit.html_url || "");
        } else {
          showCloudTracker(`❌ ${wfName}未通过(${hit.conclusion || "失败"})`, "fail");
          _appendApkGoldLog(`❌ 云端编译未跑绿(${hit.conclusion || "失败"})，日志页：${hit.html_url || ""}`, "#ff6b78");
          showToast(`⚠️ APK 编译未跑绿（${esc(hit.conclusion || "失败")}），请点弹窗日志查看`, "err", 6500);
        }
      }
    } catch (_) {}
  }, 8000);
}

async function fetchLatestGoldApkDownload(fallbackRunUrl = "") {
  if (!requirePat()) return;
  const box = document.getElementById("apkGoldDlBox");
  if (box) {
    box.style.display = "block";
    box.innerHTML = `<span style="color:#fde047;">⏳ 正在查询仓库 Releases 与 Actions 最新编译好的新图标 APK…</span>`;
  }
  try {
    let apkAssets = [];
    let relTitle = "";
    let relHtmlUrl = "";
    let pubTime = "";
    try {
      const rels = await ghReq("releases?per_page=6");
      if (Array.isArray(rels)) {
        for (let i = 0; i < rels.length; i++) {
          const r = rels[i];
          const hits = ((r && r.assets) || []).filter(a => String((a && a.name) || "").toLowerCase().endsWith(".apk"));
          if (hits.length) {
            apkAssets = hits;
            relTitle = String(r.name || r.tag_name || "最新 Release");
            relHtmlUrl = String(r.html_url || "");
            pubTime = r.published_at ? new Date(r.published_at).toLocaleString("zh-CN", { hour12: false }) : "";
            break;
          }
        }
      }
    } catch (_) {}

    let runUrl = fallbackRunUrl;
    let artifactHint = "";
    if (!runUrl) {
      const wf = await resolveAndroidApkWorkflow();
      if (wf) {
        const rRuns = await ghReq(`actions/workflows/${wf.id}/runs?per_page=3`);
        const okRun = ((rRuns && rRuns.workflow_runs) || []).find(x => x && x.status === "completed" && x.conclusion === "success");
        if (okRun) {
          runUrl = String(okRun.html_url || "");
          const rTime = okRun.updated_at ? new Date(okRun.updated_at).toLocaleString("zh-CN", { hour12: false }) : "";
          artifactHint = `最新跑绿构建（${rTime}）`;
        }
      }
    }

    const parts = [];
    if (apkAssets.length) {
      parts.push(`<div style="font-weight:900;color:#4ade80;margin-bottom:6px;">✅ 已就绪最新 APK 安装包（${esc(relTitle)}${pubTime ? " · " + esc(pubTime) : ""}）：</div>`);
      apkAssets.forEach(a => {
        const mb = a.size ? (Number(a.size) / (1024 * 1024)).toFixed(2) + " MB" : "";
        const dlUrl = String(a.browser_download_url || "");
        parts.push(
          `<div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center;margin:5px 0;">` +
          `<button type="button" class="btn btn-gold" style="padding:7px 12px;font-weight:900;" data-apk-url="${esc(dlUrl)}" onclick="openExternalApkUrlSmart(this.getAttribute('data-apk-url'))">📲 直接下载覆盖安装 ${esc(a.name)} ${mb ? "(" + esc(mb) + ")" : ""}</button>` +
          `<button type="button" class="btn btn-gray" style="padding:7px 10px;" data-apk-url="${esc(dlUrl)}" onclick="copyText(this.getAttribute('data-apk-url'), '新APK下载直链')">📋 复制直链</button>` +
          `</div>`
        );
      });
      if (relHtmlUrl) {
        parts.push(`<div style="font-size:11px;color:var(--txt-3);margin-top:4px;">若旧版 APP 内点下载没反应，点「📋 复制直链」粘贴到手机自带浏览器打开，或点此打开 <a href="${esc(relHtmlUrl)}" target="_blank" rel="noopener" style="color:#7dd3fc;text-decoration:underline;">GitHub Release 下载页</a></div>`);
      }
    }
    if (runUrl) {
      parts.push(`<div style="margin-top:${apkAssets.length ? "7px" : "0"};font-size:11.5px;color:var(--txt-1);">📦 Actions 构建详情与 Artifacts 页${artifactHint ? "（" + esc(artifactHint) + "）" : ""}：<button type="button" class="pill-btn" style="margin-left:4px;color:#fde047;" data-run-url="${esc(runUrl)}" onclick="openExternalApkUrlSmart(this.getAttribute('data-run-url'))">打开 Actions 页面下载</button></div>`);
    }
    if (!parts.length) {
      parts.push(`<span style="color:#fcd34d;">⚠️ 暂未查到已编译出的 APK，请先点上方「🚀 设为新图标并全自动重编 APP」，等待约 2 分钟跑绿后自动弹出下载按钮。</span>`);
    }
    if (box) box.innerHTML = parts.join("");
  } catch (e) {
    if (box) box.innerHTML = `<span style="color:#ff6b78;">❌ 查询失败：${esc(e.message)}</span>`;
  }
}

async function runV457ApplyAvatarAndBuildApk() {
  if (APK_ICON_PATCH_BUSY || UPGRADE_BUSY) return;
  if (!requirePat()) return;
  if (!V457_EDITOR.img && V457_EDITOR.mode === "custom_saved") {
    // 若用户未重新选图但本地已有自定义图，允许先提示或直接重编仓库当前自定义图标
    _appendApkGoldLog("ℹ️ 当前使用已保存的自定义图标配置触发云端重编（如需换新图请先点『🖼️ 从手机相册选新图片』）…", "#7dd3fc");
  }
  APK_ICON_PATCH_BUSY = true;
  const btn = document.getElementById("btnRunV457AutoApk");
  const clsBtn = document.getElementById("btnCloseApkGoldModal");
  const lg = document.getElementById("apkGoldLogBox");
  if (lg) { lg.innerHTML = ""; lg.classList.add("show"); }
  if (btn) { btn.disabled = true; btn.textContent = "⏳ 正在离线切出17张高清图标并推送云端…"; }
  if (clsBtn) clsBtn.disabled = true;

  try {
    const isCustom = (V457_EDITOR.mode !== "default_gold");
    let pack = null;
    if (V457_EDITOR.img || V457_EDITOR.mode === "default_gold") {
      _appendApkGoldLog("✂️ 正在本地离线切制 mdpi~xxxhdpi 15张无黑边安卓自适应图标 + 网页/PWA 高清图标…", "#fde047");
      pack = buildV457Full17IconPack();
      _saveV457PackToLocalMeta(pack, isCustom);
      _appendApkGoldLog(`✅ 17 张多尺寸真彩 PNG 切图完成（自适应底色 ${pack.bg_hex} · 应用名「${pack.app_name}」），网页图标已 0 秒换新！`, "#86efac");
    }

    _appendApkGoldLog("🔎 正在读取 GitHub 仓库结构，准备无损同步安卓图标资源…", "#fde047");
    const ref0 = await ghReq("git/ref/heads/main", "GET");
    const sha0 = ref0 && ref0.object && ref0.object.sha;
    if (!sha0) throw new Error("无法获取 main 分支最新 SHA");
    const commit0 = await ghReq(`git/commits/${sha0}`, "GET");
    const baseTreeSha = commit0 && commit0.tree && commit0.tree.sha;
    const tr0 = await ghReq(`git/trees/${baseTreeSha}?recursive=1`, "GET");
    const allBlobs = ((tr0 && tr0.tree) || []).filter(n => n && n.type === "blob" && typeof n.path === "string");
    const allBlobSet = new Set(allBlobs.map(n => n.path));

    if (!pack) {
      // 从仓库读取上次保存的完整 15 图包
      const prevRaw = await ghGetTextRaw("app_custom_icon.json");
      pack = JSON.parse(prevRaw);
      if (!pack || !pack.pngs) throw new Error("请先点击上方「🖼️ 从手机相册选新图片」选择一张图标图片");
      const nmInp = document.getElementById("v457AppNameInput");
      if (nmInp && nmInp.value.trim()) pack.app_name = nmInp.value.trim().slice(0, 12);
      pack.updated_at = getBjNow().full;
      _saveV457PackToLocalMeta(pack, true);
    }

    const treeItems = [];

    // 1. 写入仓库根目录 app_custom_icon.json (供 build_android_project.py v2.1.0 自动构建读取)
    const fullIconBlob = await ghReq("git/blobs", "POST", {
      content: JSON.stringify(pack, null, 2),
      encoding: "utf-8",
    });
    treeItems.push({ path: "app_custom_icon.json", mode: "100644", type: "blob", sha: fullIconBlob.sha });

    // 2. 写入 docs/custom_app_icon.json (供跨设备网页/PWA秒同步)
    const webLite = {
      schema: "DWL_CUSTOM_ICON_V457_WEB",
      updated_at: pack.updated_at,
      app_name: pack.app_name,
      bg_hex: pack.bg_hex,
      fav_64: pack.fav_64,
      pwa_180: pack.pwa_180,
      ic_192: pack.ic_192,
      rd_192: pack.rd_192,
    };
    const webIconBlob = await ghReq("git/blobs", "POST", {
      content: JSON.stringify(webLite),
      encoding: "utf-8",
    });
    treeItems.push({ path: "docs/custom_app_icon.json", mode: "100644", type: "blob", sha: webIconBlob.sha });

    // 3. 兼容检查仓库内所有 build_android_project.py（若发现子目录或旧版构建脚本则同步兼容注入）
    const pyBuilders = allBlobs
      .map(n => n.path)
      .filter(p => !p.startsWith(".github/") && (p === "build_android_project.py" || p.endsWith("/build_android_project.py")));
    for (let i = 0; i < pyBuilders.length; i++) {
      const pyPath = pyBuilders[i];
      if (pyPath !== "build_android_project.py") {
        const dirPrefix = pyPath.slice(0, -"build_android_project.py".length);
        treeItems.push({ path: dirPrefix + "app_custom_icon.json", mode: "100644", type: "blob", sha: fullIconBlob.sha });
      }
      const rawPy = await ghGetTextRaw(pyPath);
      const hooked = _injectLegacyPyIconHookIfOldBuilder(rawPy, pack.pngs, pack.bg_hex);
      if (hooked) {
        const pb = await ghReq("git/blobs", "POST", { content: hooked, encoding: "utf-8" });
        treeItems.push({ path: pyPath, mode: "100644", type: "blob", sha: pb.sha });
        _appendApkGoldLog(`🔧 已兼容升级旧版安卓构建脚本 ${pyPath}`, "#86efac");
      } else {
        _appendApkGoldLog(`✅ 检测到 v2.1.0 原生构建引擎 (${pyPath})，将自动直读 app_custom_icon.json！`, "#86efac");
      }
    }

    // 4. 若仓库同时存在静态 AndroidManifest.xml + res/ 工程目录，同步写入自适应 mipmap
    const staticManifests = allBlobs
      .map(n => n.path)
      .filter(p => !p.startsWith(".github/") && p.endsWith("/AndroidManifest.xml"))
      .filter(p => {
        const dir = p.slice(0, -"AndroidManifest.xml".length);
        return allBlobs.some(x => x.path.startsWith(dir + "res/"));
      });
    if (staticManifests.length) {
      const bgXml = `<?xml version="1.0" encoding="utf-8"?>\n<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="rectangle">\n    <solid android:color="${pack.bg_hex}"/>\n</shape>\n`;
      const adaptXml = `<?xml version="1.0" encoding="utf-8"?>\n<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n    <background android:drawable="@drawable/ic_v457_custom_bg"/>\n    <foreground android:drawable="@mipmap/ic_v457_custom_fg"/>\n</adaptive-icon>\n`;
      const bgBlob = await ghReq("git/blobs", "POST", { content: bgXml, encoding: "utf-8" });
      const adBlob = await ghReq("git/blobs", "POST", { content: adaptXml, encoding: "utf-8" });
      const pngBlobSha = {};
      const pKeys = Object.keys(pack.pngs);
      for (let k = 0; k < pKeys.length; k++) {
        const key = pKeys[k];
        const b = await ghReq("git/blobs", "POST", { content: pack.pngs[key], encoding: "base64" });
        pngBlobSha[key] = b.sha;
      }
      for (let m = 0; m < staticManifests.length; m++) {
        const mp = staticManifests[m];
        const resBase = mp.slice(0, -"AndroidManifest.xml".length) + "res";
        let mtxt = "";
        try { mtxt = await ghGetTextRaw(mp); } catch (_) {}
        const mIc = /android:icon="@(mipmap|drawable)\/([A-Za-z0-9_]+)"/.exec(mtxt);
        const icType = mIc ? mIc[1] : "mipmap";
        const icName = mIc ? mIc[2] : "ic_launcher";
        const mRd = /android:roundIcon="@(mipmap|drawable)\/([A-Za-z0-9_]+)"/.exec(mtxt);
        const rdType = mRd ? mRd[1] : "mipmap";
        const rdName = mRd ? mRd[2] : "ic_launcher_round";
        treeItems.push({ path: `${resBase}/drawable/ic_v457_custom_bg.xml`, mode: "100644", type: "blob", sha: bgBlob.sha });
        ["mdpi", "hdpi", "xhdpi", "xxhdpi", "xxxhdpi"].forEach(d => {
          treeItems.push({ path: `${resBase}/mipmap-${d}/ic_v457_custom_fg.png`, mode: "100644", type: "blob", sha: pngBlobSha[`fg_${d}`] });
          [[icType, icName, "ic"], [rdType, rdName, "rd"]].forEach(([tp, nm, px]) => {
            [".xml", ".webp", ".jpg", ".jpeg"].forEach(ext => {
              const oldP = `${resBase}/${tp}-${d}/${nm}${ext}`;
              if (allBlobSet.has(oldP)) treeItems.push({ path: oldP, mode: "100644", type: "blob", sha: null });
            });
            treeItems.push({ path: `${resBase}/${tp}-${d}/${nm}.png`, mode: "100644", type: "blob", sha: pngBlobSha[`${px}_${d}`] });
          });
        });
        [[icType, icName], [rdType, rdName]].forEach(([tp, nm]) => {
          [".png", ".webp", ".jpg", ".jpeg"].forEach(ext => {
            const oldA = `${resBase}/${tp}-anydpi-v26/${nm}${ext}`;
            if (allBlobSet.has(oldA)) treeItems.push({ path: oldA, mode: "100644", type: "blob", sha: null });
          });
          treeItems.push({ path: `${resBase}/${tp}-anydpi-v26/${nm}.xml`, mode: "100644", type: "blob", sha: adBlob.sha });
        });
      }
    }

    _appendApkGoldLog("📦 正在原子化提交新图标资源（100%隔离持仓/账本/自选池，自动留存时光机快照）…", "#fde047");
    const refNow = await ghReq("git/ref/heads/main", "GET");
    const latestSha = refNow.object.sha;
    const cNow = await ghReq(`git/commits/${latestSha}`, "GET");
    const newTree = await ghReq("git/trees", "POST", { base_tree: cNow.tree.sha, tree: treeItems });
    const newCommit = await ghReq("git/commits", "POST", {
      message: `🎨 V45.7 更换自定义 APP 图标 (${pack.app_name} | ${pack.bg_hex} | base:${latestSha.slice(0, 7)})`,
      tree: newTree.sha,
      parents: [latestSha],
    });
    await ghReq("git/refs/heads/main", "PATCH", { sha: newCommit.sha, force: false });
    saveLocalRollbackSnapshot({
      sha: latestSha,
      label: `换自定义APP图标前自动安全快照`,
      ts: getBjNow().full,
      source: "auto_pre_custom_avatar_icon",
    });
    _appendApkGoldLog(`✅ 新图标资源已写入云端仓库 (${newCommit.sha.slice(0, 7)})！`, "#4ade80");

    const apkWf = await resolveAndroidApkWorkflow();
    if (apkWf) {
      _appendApkGoldLog(`🚀 已定位安卓编译工作流「${apkWf.name}」(${apkWf.path})，正在全自动触发云端打包…`, "#7dd3fc");
      await new Promise(r => setTimeout(r, 2200));
      let alreadyTriggered = false;
      try {
        const preRuns = await ghReq(`actions/workflows/${apkWf.id}/runs?per_page=3`);
        alreadyTriggered = ((preRuns && preRuns.workflow_runs) || []).some(x => x && x.head_sha === newCommit.sha);
      } catch (_) {}
      if (!alreadyTriggered) {
        try {
          await ghReq(`actions/workflows/${apkWf.id}/dispatches`, "POST", { ref: "main" });
        } catch (de) {
          _appendApkGoldLog(`ℹ️ 手动触发返回 ${de.message}，继续追踪云端自动构建队列…`, "#fcd34d");
        }
      } else {
        _appendApkGoldLog(`⚡ 检测到代码提交已自动唤醒打包流水线，免重复触发！`, "#86efac");
      }
      startApkBuildRunTracker(apkWf.id, apkWf.name || "安卓APK云端编译");
      _appendApkGoldLog("⏳ 云端正在为你编译新图标 APK（约 1.5~3 分钟），完成后上方将自动弹出下载覆盖安装按钮！", "#fde047");
      showToast(`🎉 新图标已同步并启动「${esc(apkWf.name)}」自动编译！`, "done", 6500);
    } else {
      _appendApkGoldLog("⚠️ 新图标已写入仓库，但未检测到 active 状态的安卓 APK 工作流，请到 GitHub Actions 手动点一次 Run workflow。", "#fcd34d");
      showToast("✅ 新图标已写入仓库！请到 Actions 启动一次 APK 打包", "warn", 5500);
    }
    if (btn) { btn.disabled = false; btn.textContent = "✅ 已启动云端编译（可换图再次生成）"; }
  } catch (e) {
    _appendApkGoldLog(`❌ 换标执行失败：${e.message}`, "#ff6b78");
    showToast(`❌ 换标失败：${esc(e.message)}`, "err", 6500);
    if (btn) { btn.disabled = false; btn.textContent = "🔄 重试设为新图标并重编 APP"; }
  } finally {
    APK_ICON_PATCH_BUSY = false;
    if (clsBtn) clsBtn.disabled = false;
  }
}

/* ==================== qt-8m4k9x V55.6 四页合一超级主驾驶舱 · 交互渲染与三账双向同步 Part 2 ==================== */

/* ==================== 行检索、三线归属与今明(T+1 / T0)物理分舱识别 ==================== */
function findRowByCodeV49(code) {
  const c = normalizeCode6(code);
  if (!c || !Array.isArray(STATE.rows)) return null;
  return STATE.rows.find(r => r && normalizeCode6(r.code) === c) || null;
}

function detectThreeLineKeyV49(row) {
  if (!row || isPromoted2B(row)) return "";
  const fl = (row.four_lines && Array.isArray(row.four_lines.hits)) ? row.four_lines.hits : [];
  const prim = String((row.four_lines && row.four_lines.primary) || row.fl_line || "");
  const grp = String(row.group || row.v98_tag || "");
  if (prim === "P2_GAP_K3" || fl.includes("P2_GAP_K3") || grp.includes("P2")) return "P2_GAP_K3";
  if (prim === "P4_QUAD_K3" || fl.includes("P4_QUAD_K3") || grp.includes("P3起势") || grp.includes("起势")) return "P4_QUAD_K3";
  if (prim === "P1_ZT_LOW" || fl.includes("P1_ZT_LOW") || grp.includes("P1") || (row.sys2_active && grp.includes("首板"))) return "P1_ZT_LOW";
  return "";
}

function isDualSwordRowV49(row) {
  if (!row || isPromoted2B(row)) return false;
  if (Boolean(row.is_p1p2_dual || row.dual_resonance)) return true;
  const hits = (row.four_lines && Array.isArray(row.four_lines.hits)) ? row.four_lines.hits : [];
  return hits.length >= 2;
}

/* V49.8 跨日绝对日期裁决：只要 exec_date <= 今日(bjYmd) 或信号日 < 今日，一律判 T1_TODAY，绝不盲信昨晚遗留 TODAY_T0！ */
function detectCohortV49(row) {
  if (!row) return "NONE";
  if (String(row.pool_cohort || "").toUpperCase() === "EXPIRED") return "EXPIRED";
  const bjYmd = getBjNow().ymd;
  const exDate = String(row.exec_date || "").slice(0, 10);
  if (exDate && /^\d{4}-\d{2}-\d{2}$/.test(exDate)) {
    return exDate > bjYmd ? "T0_NEXT" : "T1_TODAY";
  }
  const sigDate = String(row.fl_signal_date || row.sys2_signal_date || row.added_date || "").slice(0, 10);
  if (sigDate && /^\d{4}-\d{2}-\d{2}$/.test(sigDate) && sigDate < bjYmd) {
    return "T1_TODAY";
  }
  const pc = String(row.pool_cohort || "").toUpperCase();
  if (pc === "T1_ACTIVE" || pc === "YESTERDAY_T1" || pc === "T2_WASH_BACKUP" || Boolean(row.is_t1_dip_watch) || Boolean(row.sys2_t1_watch)) {
    return "T1_TODAY";
  }
  if (pc === "TODAY_T0" || detectThreeLineKeyV49(row)) return "T0_NEXT";
  return "NONE";
}

/* 第一天选的股，第二天交易结束(>=15:00)或已过执行日自动失效清理，不再滞留主框 */
function isExpiredT1PickV50(row) {
  if (!row) return false;
  if (String(row.pool_cohort || "").toUpperCase() === "EXPIRED") return true;
  const bj = getBjNow();
  const exDate = String(row.exec_date || "").slice(0, 10);
  if (exDate && /^\d{4}-\d{2}-\d{2}$/.test(exDate)) {
    if (exDate < bj.ymd) return true;
    if (exDate === bj.ymd && bj.hm >= "15:00") return true;
    return false;
  }
  const sigDate = String(row.fl_signal_date || row.sys2_signal_date || row.added_date || "").slice(0, 10);
  if (sigDate && /^\d{4}-\d{2}-\d{2}$/.test(sigDate) && sigDate < bj.ymd && bj.hm >= "15:00") {
    return true;
  }
  return false;
}

/* ==================== 本地存储 + 防复活墓碑 + 云端三账本双向同步 ==================== */
function loadLocalPersistenceV49() {
  const bj = getBjNow();
  try {
    V49.autoPollOn = true;
    localStorage.setItem(KEY_AUTO_POLL, "1");
    const vo = localStorage.getItem(KEY_VOICE_ON);
    if (vo !== null) V49.voiceOn = vo !== "0";
  } catch (_) {}

  let tombs = {};
  let hMap = {};
  try { tombs = JSON.parse(localStorage.getItem(KEY_SOLD_TOMBS) || "{}") || {}; } catch (_) { tombs = {}; }
  try { hMap = JSON.parse(localStorage.getItem(KEY_HOLD_MAP_LOCAL) || "{}") || {}; } catch (_) { hMap = {}; }
  const _resetCutoffV568 = String((STATE && STATE.holdings_journal && STATE.holdings_journal.reset_at) || "2026-12-27").slice(0, 10);
  const isStalePreResetHoldV568 = (hd) => {
    const d = String(hd || "").slice(0, 10);
    return Boolean(d && /^\d{4}-\d{2}-\d{2}$/.test(d) && _resetCutoffV568 && d < _resetCutoffV568);
  };
  const isCodeSoldLocally = (rc) => Boolean(tombs[rc] || (hMap[rc] && hMap[rc].sold));

  V49.soldTombs = tombs;
  V49.holdingsMap = {};

  // 1) 先合并后端 data.json 中的在持记录（自动拦截已在本地平仓的墓碑股与启新前历史僵尸持仓！）
  (STATE.rows || []).forEach((r) => {
    const rc = normalizeCode6(r && r.code);
    if (!rc || isCodeSoldLocally(rc)) return;
    const rDate = r.hold_date || STATE.trade_date || bj.ymd;
    if (isStalePreResetHoldV568(rDate)) return;
    if (Number(r.hold_cost || 0) > 0) {
      V49.holdingsMap[rc] = {
        code: rc,
        name: r.name || rc,
        hold_cost: Number(r.hold_cost),
        hold_peak: Number(r.hold_peak || r.price || r.hold_cost),
        hold_half_sell_px: r.hold_half_sell_px ? Number(r.hold_half_sell_px) : null,
        hold_date: rDate,
        exit_track: (r.exit_profile && r.exit_profile.rule_id) || "SW3_MA5_H35",
        is_test: false,
        sold: false,
        updated_at: r.tech_ts || bj.full
      };
    }
  });
  if (STATE.holdings_journal && Array.isArray(STATE.holdings_journal.records)) {
    V49.journalRecords = STATE.holdings_journal.records.slice();
    V49.journalRecords.forEach((jr) => {
      const rc = normalizeCode6(jr && jr.code);
      if (!rc || jr.status !== "OPEN" || isCodeSoldLocally(rc)) return;
      if (isStalePreResetHoldV568(jr.buy_date)) return;
      if (!V49.holdingsMap[rc] && Number(jr.buy_price || 0) > 0) {
        V49.holdingsMap[rc] = {
          code: rc,
          name: jr.name || rc,
          hold_cost: Number(jr.buy_price),
          hold_peak: Number(jr.peak_price || jr.last_price || jr.buy_price),
          hold_half_sell_px: null,
          hold_date: jr.buy_date || bj.ymd,
          exit_track: "SW3_MA5_H35",
          is_test: Boolean(jr.is_test),
          sold: false,
          updated_at: jr.updated_at || bj.full
        };
      }
    });
  }

  // 2) 本地最新编辑覆盖优先（跨页桥接 KEY_RADAR_HOLD_COST 同步兼容；自动过滤启新前已平仓僵尸缓存）
  Object.keys(hMap).forEach((k) => {
    const rc = normalizeCode6(k);
    const it = hMap[k];
    if (!rc || !it || it.sold || isCodeSoldLocally(rc)) return;
    if (isStalePreResetHoldV568(it.hold_date || it.updated_at)) return;
    if (Number(it.hold_cost || 0) > 0) {
      V49.holdingsMap[rc] = Object.assign({}, V49.holdingsMap[rc] || {}, it, { code: rc, sold: false });
    }
  });
  try {
    const radarCostMap = JSON.parse(localStorage.getItem(KEY_RADAR_HOLD_COST) || "{}") || {};
    Object.keys(radarCostMap).forEach((k) => {
      const rc = normalizeCode6(k);
      const val = Number(radarCostMap[k] && (radarCostMap[k].cost || radarCostMap[k]));
      if (rc && val > 0 && !isCodeSoldLocally(rc) && !V49.holdingsMap[rc]) {
        const row = findRowByCodeV49(rc);
        V49.holdingsMap[rc] = {
          code: rc, name: (row && row.name) || rc, hold_cost: val, hold_peak: val,
          hold_half_sell_px: null, hold_date: bj.ymd, exit_track: "SW3_MA5_H35", is_test: false, sold: false, updated_at: bj.full
        };
      }
    });
  } catch (_) {}

  // 3) 交割账本合并
  let localLedger = [];
  try { localLedger = JSON.parse(localStorage.getItem(KEY_LEDGER_CACHE) || "[]") || []; } catch (_) {}
  const cloudLedger = Array.isArray(STATE.trade_ledger) ? STATE.trade_ledger : [];
  const mergedMap = new Map();
  cloudLedger.concat(localLedger).forEach((tr) => {
    if (!tr || !tr.code) return;
    const id = tr.id || `${tr.code}_${tr.buy_date || ""}_${tr.sell_date || ""}_${tr.sell_price || ""}`;
    mergedMap.set(id, Object.assign({ id }, tr));
  });
  V49.ledgerList = Array.from(mergedMap.values()).sort((a, b) => String(b.closed_at || b.sell_date || "").localeCompare(String(a.closed_at || a.sell_date || "")));

  // 4) 自选池与新诊池恢复（挂载取关墓碑与永久删除集合，严禁 user_added 死灰复燃！）
  let unstarTombs = {};
  let permDelArr = [];
  try { unstarTombs = JSON.parse(localStorage.getItem(KEY_UNSTAR_TOMBS_V50) || "{}") || {}; } catch (_) { unstarTombs = {}; }
  try { permDelArr = JSON.parse(localStorage.getItem(KEY_PERM_DEL_V50) || "[]") || []; } catch (_) { permDelArr = []; }
  V49.unstarredTombs = unstarTombs;
  V49.permDeletedSet = new Set(Array.isArray(permDelArr) ? permDelArr.map(x => normalizeCode6(x)).filter(Boolean) : []);
  V49.starSet = new Set();
  try {
    const stArr = JSON.parse(localStorage.getItem(KEY_STAR_CODES) || "[]") || [];
    stArr.forEach(c => {
      const nc = normalizeCode6(c);
      if (nc && !V49.unstarredTombs[nc] && !V49.permDeletedSet.has(nc)) V49.starSet.add(nc);
    });
  } catch (_) {}
  (STATE.rows || []).forEach(r => {
    if (r && r.user_added && r.code) {
      const nc = normalizeCode6(r.code);
      if (nc && !isCodeSoldLocally(nc) && !V49.unstarredTombs[nc] && !V49.permDeletedSet.has(nc)) {
        V49.starSet.add(nc);
      }
    }
  });

  try {
    V49.nameCache = JSON.parse(localStorage.getItem(KEY_NAME_CACHE_V51) || "{}") || {};
  } catch (_) { V49.nameCache = {}; }
  try {
    V49.diagMap = JSON.parse(localStorage.getItem(KEY_DIAG_CODES) || "{}") || {};
    try {
      const _aiBak = JSON.parse(localStorage.getItem("DWL_AI_DESK_LOCKED_V526") || "{}") || {};
      Object.keys(_aiBak).forEach(k => { if (!V49.diagMap[k]) V49.diagMap[k] = _aiBak[k]; });
      localStorage.setItem(KEY_DIAG_CODES, JSON.stringify(V49.diagMap));
      setTimeout(() => { if (typeof syncAiDeskPersistenceV526 === "function") syncAiDeskPersistenceV526(false); }, 300);
    } catch (_) {}
  } catch (_) { V49.diagMap = {}; }

  try {
    const disArr = JSON.parse(localStorage.getItem(`DWL_V50_DISMISSED_${bj.ymd}`) || "[]") || [];
    V49.dismissedTodaySet = new Set(disArr.map(x => normalizeCode6(x)).filter(Boolean));
  } catch (_) { V49.dismissedTodaySet = new Set(); }

  try {
    const sentArr = JSON.parse(localStorage.getItem(`DWL_V50_BUY_ALERT_SENT_${bj.ymd}`) || "[]") || [];
    V49.sentBuyAlertSet = new Set(sentArr.filter(Boolean));
  } catch (_) { V49.sentBuyAlertSet = new Set(); }

  // 5) V49.6: 当日猎手归档恢复 + 自动留存上一交易日猎手汇总与昨日三线汇总（过零点绝不清空！）
  try {
    const _rawHArch = JSON.parse(localStorage.getItem(`DWL_V49_HUNTER_ARCHIVE_${bj.ymd}`) || "{}") || {};
    const _cleanHArch = {};
    let _purgedAny = false;
    Object.keys(_rawHArch).forEach((hc) => {
      const rec = _rawHArch[hc];
      if (!rec || !rec.patterns || typeof rec.patterns !== "object") { _purgedAny = true; return; }
      const keptPats = {};
      Object.keys(rec.patterns).forEach((pk) => {
        if (V499_ALLOWED_HUNTER_KEYS.has(pk)) keptPats[pk] = rec.patterns[pk];
        else _purgedAny = true;
      });
      const kList = Object.keys(keptPats);
      if (kList.length > 0) {
        rec.patterns = keptPats;
        if (!V499_ALLOWED_HUNTER_KEYS.has(rec.primaryKey)) rec.primaryKey = kList[0];
        _cleanHArch[hc] = rec;
      } else {
        _purgedAny = true;
      }
    });
    V49.hunterArchive = _cleanHArch;
    if (_purgedAny) localStorage.setItem(`DWL_V49_HUNTER_ARCHIVE_${bj.ymd}`, JSON.stringify(V49.hunterArchive));

    const _rawStream = JSON.parse(localStorage.getItem(`DWL_V49_ALERT_STREAM_${bj.ymd}`) || "[]") || [];
    const _junkTagRe = /竞价越峰|早盘深V|推土机W底|窄箱破顶|临板点火|深水撬板|蓄势预备哨/;
    V49.alertStream = _rawStream.filter(it => it && !_junkTagRe.test(String(it.tag || "")));
    if (V49.alertStream.length !== _rawStream.length) {
      localStorage.setItem(`DWL_V49_ALERT_STREAM_${bj.ymd}`, JSON.stringify(V49.alertStream));
    }
    V49.ppSentToday = JSON.parse(localStorage.getItem(`DWL_V49_PP_SENT_${bj.ymd}`) || "{}") || {};
    // 自动检索最近一个早于今日的猎手归档作为「昨日猎手汇总」
    let bestPrevDate = "", bestPrevObj = null;
    for (let i = 0; i < localStorage.length; i++) {
      const k = localStorage.key(i) || "";
      if (k.startsWith("DWL_V49_HUNTER_ARCHIVE_")) {
        const dt = k.slice("DWL_V49_HUNTER_ARCHIVE_".length);
        if (dt && dt < bj.ymd && dt > bestPrevDate) {
          const obj = JSON.parse(localStorage.getItem(k) || "{}") || {};
          if (Object.keys(obj).length > 0) { bestPrevDate = dt; bestPrevObj = obj; }
        }
      }
    }
    if (bestPrevObj) {
      V49.yesterdayHunterArchive = bestPrevObj;
      localStorage.setItem("DWL_V496_YEST_HUNTER_SNAP", JSON.stringify({ date: bestPrevDate, map: bestPrevObj }));
    } else {
      const savedY = JSON.parse(localStorage.getItem("DWL_V496_YEST_HUNTER_SNAP") || "{}") || {};
      V49.yesterdayHunterArchive = (savedY && savedY.map && typeof savedY.map === "object") ? savedY.map : {};
    }
    // 昨日三线汇总：优先取后端持久化快照，叠加本地缓存防盘中刷新丢失
    const beSnap = (STATE && STATE.yesterday_3line_snapshot && Array.isArray(STATE.yesterday_3line_snapshot.items)) ? STATE.yesterday_3line_snapshot.items : [];
    if (beSnap.length > 0) {
      V49.yesterday3LineSnap = beSnap;
      localStorage.setItem("DWL_V496_YEST_3LINE_SNAP", JSON.stringify({ date: STATE.yesterday_3line_snapshot.date || bj.ymd, items: beSnap }));
    } else {
      const localY3 = JSON.parse(localStorage.getItem("DWL_V496_YEST_3LINE_SNAP") || "{}") || {};
      V49.yesterday3LineSnap = Array.isArray(localY3.items) ? localY3.items : [];
    }
  } catch (_) {}
}

function persistLocalHoldingsAndLedgerV49() {
  try {
    localStorage.setItem(KEY_HOLD_MAP_LOCAL, JSON.stringify(V49.holdingsMap));
    localStorage.setItem(KEY_SOLD_TOMBS, JSON.stringify(V49.soldTombs));
    localStorage.setItem(KEY_LEDGER_CACHE, JSON.stringify(V49.ledgerList));
    localStorage.setItem(KEY_JOURNAL_CACHE, JSON.stringify({ version: "V49.0", updated_at: getBjNow().full, records: V49.journalRecords }));
    const costBridge = {};
    Object.keys(V49.holdingsMap).forEach((c) => {
      const h = V49.holdingsMap[c];
      if (h && !h.sold && Number(h.hold_cost) > 0) costBridge[c] = Number(h.hold_cost);
    });
    localStorage.setItem(KEY_RADAR_HOLD_COST, JSON.stringify(costBridge));
  } catch (_) {}
}

function persistHunterArchiveTodayV49() {
  const bj = getBjNow();
  try {
    localStorage.setItem(`DWL_V49_HUNTER_ARCHIVE_${bj.ymd}`, JSON.stringify(V49.hunterArchive));
    localStorage.setItem(`DWL_V49_ALERT_STREAM_${bj.ymd}`, JSON.stringify(V49.alertStream.slice(0, 120)));
  } catch (_) {}
}

function pushAlertStreamItemV49(item) {
  const bj = getBjNow();
  const entry = Object.assign({
    id: `${Date.now()}_${Math.random().toString(36).slice(2, 6)}`,
    ts: Date.now(),
    hm: bj.hm
  }, item);
  V49.alertStream.unshift(entry);
  if (V49.alertStream.length > 120) V49.alertStream.length = 120;
  persistHunterArchiveTodayV49();
}

/* 原子级双向同步 GitHub 云端三账本 (holdings.json + holdings_journal.json + trade_ledger.json + stock_pool.json) */
async function syncCloudHoldingsAndLedger(isManualPull = false) {
  if (!getPat()) {
    if (isManualPull) requirePat();
    return false;
  }
  if (isManualPull) {
    try {
      showToast("🔄 正在从 GitHub 云端拉取最新三合一账本…", "info", 2200);
      const [hRaw, jRaw, lRaw] = await Promise.all([
        ghGetTextRaw("holdings.json").catch(() => "{}"),
        ghGetTextRaw("holdings_journal.json").catch(() => "{}"),
        ghGetTextRaw("trade_ledger.json").catch(() => "[]")
      ]);
      const cloudH = JSON.parse(hRaw || "{}");
      const cloudJ = JSON.parse(jRaw || "{}");
      const cloudL = JSON.parse(lRaw || "[]");
      const cloudReset = String((cloudJ && cloudJ.reset_at) || LEDGER_MIN_VALID_DATE_V566).slice(0, 10);
      Object.keys(cloudH).forEach((k) => {
        const rc = normalizeCode6(k);
        const hItem = cloudH[k];
        const hd = String((hItem && (hItem.hold_date || hItem.updated_at)) || "").slice(0, 10);
        if (hd && /^\d{4}-\d{2}-\d{2}$/.test(hd) && cloudReset && hd < cloudReset) return;
        if (rc && !V49.soldTombs[rc] && hItem && Number(hItem.hold_cost) > 0) {
          V49.holdingsMap[rc] = Object.assign({}, hItem, { code: rc, sold: false });
        }
      });
      if (Array.isArray(cloudJ.records)) V49.journalRecords = cloudJ.records;
      if (Array.isArray(cloudL)) {
        const m = new Map();
        cloudL.concat(V49.ledgerList).forEach(x => { if (x && x.id) m.set(x.id, x); });
        V49.ledgerList = Array.from(m.values()).sort((a, b) => String(b.closed_at || "").localeCompare(String(a.closed_at || "")));
      }
      if (typeof enforceLedgerFreshStartEpochV566 === "function") enforceLedgerFreshStartEpochV566();
      persistLocalHoldingsAndLedgerV49();
      renderAllV49();
      renderLedgerDrawerBodyV49();
      showToast("✅ 云端三账本已同步到最新", "info", 2400);
      return true;
    } catch (e) {
      showToast(`⚠️ 拉取云端账本失败：${esc(e.message)}`, "err", 3200);
      return false;
    }
  }
  return atomicPushThreeLedgersToGithubV49("chore(ledger): V49.0 驾驶舱实盘持仓与三账本双向同步");
}

async function atomicPushThreeLedgersToGithubV49(commitMsg) {
  if (!getPat() || !REPO || REPO.indexOf("/") === -1) return false;
  const bj = getBjNow();
  const cleanHoldings = {};
  Object.keys(V49.holdingsMap).forEach((c) => {
    const h = V49.holdingsMap[c];
    if (!h || h.sold || !(Number(h.hold_cost) > 0)) return;
    cleanHoldings[c] = {
      code: c,
      name: h.name || c,
      hold_cost: Number(h.hold_cost),
      hold_peak: Number(h.hold_peak || h.hold_cost),
      hold_half_sell_px: h.hold_half_sell_px ? Number(h.hold_half_sell_px) : null,
      hold_date: h.hold_date || bj.ymd,
      strategy_id: "SW3_V49",
      exit_profile: {
        strategy_id: "SW3_V49",
        rule_id: h.exit_track || "SW3_MA5_H35",
        rule_cn: h.exit_track === "FAST_T1"
          ? "FAST_T1次日快刀(竞价+2%/盘中+4%全清/次日收盘清)"
          : (h.exit_track === "SW2_MA5_H35" ? "SW2两日快周转(+4.0%卖半抬+0.3%/余半不封顶·ATR止损)" : "V55.6留半不封顶(+4.0%卖半抬+0.3%/回撤4.5%~6.5%止盈)")
      },
      is_test: Boolean(h.is_test),
      updated_at: bj.full
    };
  });

  // 同步更新 holdings_journal.json
  const recMap = new Map();
  (V49.journalRecords || []).forEach(r => { if (r && r.code) recMap.set(`${r.code}_${r.status}`, Object.assign({}, r)); });
  Object.keys(cleanHoldings).forEach((c) => {
    const h = cleanHoldings[c];
    const qt = V49.liveQt[c] || {};
    const lastPx = Number(qt.price || h.hold_cost);
    const gross = Number((((lastPx - h.hold_cost) / h.hold_cost) * 100).toFixed(2));
    recMap.set(`${c}_OPEN`, {
      id: `HOLD_${h.hold_date}_${c}`,
      code: c,
      name: h.name,
      status: "OPEN",
      buy_date: h.hold_date,
      buy_price: h.hold_cost,
      sell_date: "",
      sell_price: null,
      last_price: lastPx,
      peak_price: Math.max(h.hold_peak, lastPx),
      max_pct: Number((((Math.max(h.hold_peak, lastPx) - h.hold_cost) / h.hold_cost) * 100).toFixed(2)),
      gross_pct: gross,
      net_pct: Number((gross - 0.20).toFixed(2)),
      is_test: h.is_test,
      strategy: h.exit_profile.rule_cn,
      note: "V49.0在持实时守护",
      updated_at: bj.full
    });
  });
  Object.keys(V49.soldTombs).forEach((c) => { recMap.delete(`${c}_OPEN`); });
  V49.journalRecords = Array.from(recMap.values());

  try {
    // 读取最新 stock_pool.json 以同步自选池而不误伤后端三线股
    let poolArr = [];
    try { poolArr = JSON.parse(await ghGetTextRaw("stock_pool.json") || "[]"); } catch (_) { poolArr = []; }
    if (Array.isArray(poolArr)) {
      poolArr = poolArr.filter((x) => {
        const xc = normalizeCode6(x && x.code);
        if (!xc) return false;
        if (cleanHoldings[xc]) return true;
        if (V49.permDeletedSet && V49.permDeletedSet.has(xc)) return false;
        if (V49.soldTombs && V49.soldTombs[xc]) {
          delete x.hold_cost; delete x.hold_peak; delete x.hold_dd_pct;
          delete x.hold_half_sell_px; delete x.hold_date; delete x.hold_strategy_id;
          delete x.exit_profile; delete x.user_added;
          if (x.source === "manual" || x.source === "user_manual" || !x.fl_line || String(x.exec_date || "") <= bj.ymd) {
            return false;
          }
        }
        if (V49.unstarredTombs && V49.unstarredTombs[xc] && !V49.starSet.has(xc)) {
          delete x.user_added;
        }
        return true;
      });
      const existSet = new Set(poolArr.map(x => normalizeCode6(x && x.code)));
      V49.starSet.forEach((sc) => {
        if (!existSet.has(sc) && classifyStockBoardV49(sc).isMainboardNonSt) {
          const qt = V49.liveQt[sc] || {};
          const anc = ANCHOR_MAP[sc] || {};
          poolArr.push({
            code: sc,
            name: qt.name || anc.name || sc,
            group: "⭐自选重点盯盘",
            source: "user_manual",
            user_added: true,
            added_date: bj.ymd
          });
        }
      });
    }

    const treeEntries = [
      { path: "holdings.json", mode: "100644", type: "blob", content: JSON.stringify(cleanHoldings, null, 2) + "\n" },
      { path: "holdings_journal.json", mode: "100644", type: "blob", content: JSON.stringify({ version: "V49.0", updated_at: bj.full, records: V49.journalRecords }, null, 2) + "\n" },
      { path: "trade_ledger.json", mode: "100644", type: "blob", content: JSON.stringify(V49.ledgerList, null, 2) + "\n" }
    ];
    if (Array.isArray(poolArr) && poolArr.length > 0) {
      treeEntries.push({ path: "stock_pool.json", mode: "100644", type: "blob", content: JSON.stringify(poolArr, null, 2) + "\n" });
    }
    let _pushedOk = false;
    let _lastPushErr = null;
    for (let _attempt = 0; _attempt < 3; _attempt++) {
      try {
        const refData = await ghReq("git/ref/heads/main");
        const baseCommitSha = refData.object.sha;
        const baseCommit = await ghReq(`git/commits/${baseCommitSha}`);
        const newTree = await ghReq("git/trees", "POST", { base_tree: baseCommit.tree.sha, tree: treeEntries });
        const newCommit = await ghReq("git/commits", "POST", { message: commitMsg, tree: newTree.sha, parents: [baseCommitSha] });
        await ghReq("git/refs/heads/main", "PATCH", { sha: newCommit.sha, force: false });
        _pushedOk = true;
        break;
      } catch (retryErr) {
        _lastPushErr = retryErr;
        if (retryErr && (retryErr.status === 409 || retryErr.status === 422) && _attempt < 2) {
          await new Promise(r => setTimeout(r, 450 * (_attempt + 1)));
          continue;
        }
        throw retryErr;
      }
    }
    if (!_pushedOk && _lastPushErr) throw _lastPushErr;
    showToast("☁️ 已原子级同步至 GitHub 云端三账本（刷新永不丢）", "info", 2600);
    return true;
  } catch (e) {
    showToast(`⚠️ 本地已保存，云端同步提示：${esc(e.message)}`, "warn", 3400);
    return false;
  }
}

/* ==================== 记买入 / 改成本 / 平仓 / 误录抹除交互 ==================== */
function openHoldEditModalForCurrent(optCode) {
  const c = normalizeCode6(optCode || V49.focusCode);
  if (!c) return showToast("请先选择一只股票", "warn");
  V49.focusCode = c;
  const qt = V49.liveQt[c] || {};
  const row = findRowByCodeV49(c) || {};
  const anc = ANCHOR_MAP[c] || {};
  const nm = qt.name || row.name || anc.name || c;
  const h = (V49.holdingsMap[c] && !V49.holdingsMap[c].sold) ? V49.holdingsMap[c] : null;
  const curPx = Number(qt.price || row.price || anc.c || 0);

  document.getElementById("holdModalTitle").textContent = `💼 ${nm} (${c}) · 记持仓 / 改成本 / 平仓`;
  document.getElementById("holdCostInp").value = h ? h.hold_cost : (curPx > 0 ? curPx.toFixed(2) : "");
  document.getElementById("holdExitTrackSel").value = (h && h.exit_track) || getRecommendedExitTrackV50(c);
  document.getElementById("holdHalfPxInp").value = (h && h.hold_half_sell_px) ? h.hold_half_sell_px : "";
  document.getElementById("holdPeakPxInp").value = (h && h.hold_peak) ? h.hold_peak : (curPx > 0 ? curPx.toFixed(2) : "");
  document.getElementById("holdIsTestChk").checked = Boolean(h && h.is_test);
  document.getElementById("holdSellPxInp").value = curPx > 0 ? curPx.toFixed(2) : "";
  document.getElementById("holdSellNoteInp").value = "";
  openModal("holdEditModal");
}

function saveHoldingUnifiedV49() {
  const c = V49.focusCode;
  const cost = Number(document.getElementById("holdCostInp").value);
  if (!c || !(cost > 0)) return showToast("⚠️ 请输入有效的买入成本价", "warn");
  const qt = V49.liveQt[c] || {};
  const row = findRowByCodeV49(c) || {};
  const anc = ANCHOR_MAP[c] || {};
  const bj = getBjNow();
  const halfPx = Number(document.getElementById("holdHalfPxInp").value || 0);
  const peakPx = Number(document.getElementById("holdPeakPxInp").value || qt.price || cost);

  delete V49.soldTombs[c];
  if (V49.unstarredTombs) delete V49.unstarredTombs[c];
  if (V49.permDeletedSet) V49.permDeletedSet.delete(c);
  try {
    localStorage.setItem(KEY_UNSTAR_TOMBS_V50, JSON.stringify(V49.unstarredTombs || {}));
    localStorage.setItem(KEY_PERM_DEL_V50, JSON.stringify(Array.from(V49.permDeletedSet || [])));
  } catch (_) {}
  V49.holdingsMap[c] = {
    code: c,
    name: qt.name || row.name || anc.name || c,
    hold_cost: Number(cost.toFixed(3)),
    hold_peak: Number(Math.max(cost, peakPx).toFixed(3)),
    hold_half_sell_px: halfPx > 0 ? Number(halfPx.toFixed(3)) : null,
    hold_date: (V49.holdingsMap[c] && V49.holdingsMap[c].hold_date) || bj.ymd,
    exit_track: document.getElementById("holdExitTrackSel").value || "SW3_MA5_H35",
    is_test: Boolean(document.getElementById("holdIsTestChk").checked),
    sold: false,
    updated_at: bj.full
  };
  if (row) row.hold_cost = Number(cost.toFixed(3));
  persistLocalHoldingsAndLedgerV49();
  closeModal("holdEditModal");
  renderAllV49();
  atomicPushThreeLedgersToGithubV49(`chore(hold): 记持仓/改成本 ${c} @ ${cost}`);
}

function confirmClosePositionUnifiedV49() {
  const c = V49.focusCode;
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
  if (!V49.unstarredTombs) V49.unstarredTombs = {};
  V49.unstarredTombs[c] = Date.now();
  V49.starSet.delete(c);
  if (!V49.dismissedTodaySet) V49.dismissedTodaySet = new Set();
  V49.dismissedTodaySet.add(c);
  if (!V49.permDeletedSet) V49.permDeletedSet = new Set();
  V49.permDeletedSet.add(c);
  try {
    localStorage.setItem(KEY_STAR_CODES, JSON.stringify(Array.from(V49.starSet)));
    localStorage.setItem(KEY_UNSTAR_TOMBS_V50, JSON.stringify(V49.unstarredTombs));
    localStorage.setItem(`DWL_V50_DISMISSED_${bj.ymd}`, JSON.stringify(Array.from(V49.dismissedTodaySet)));
    localStorage.setItem(KEY_PERM_DEL_V50, JSON.stringify(Array.from(V49.permDeletedSet)));
  } catch (_) {}
  V49.holdingsMap[c] = Object.assign({}, h, { sold: true, updated_at: bj.full });
  const row = findRowByCodeV49(c);
  if (row) { row.hold_cost = null; row.user_added = false; }
  if (V49.focusCode === c) V49.focusCode = "";
  // V50.0 立刻清除内存持仓提醒与该股历史预警流，杜绝卖出后继续弹窗/语音/微信追报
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
  showToast(`✅ 已平仓结算 ${esc(h.name)}(${c})：净收益 <b>${net >= 0 ? "+" : ""}${net.toFixed(2)}%</b>${_hasPatClose ? "（已自动同步云端停报）" : "（已静默网页提醒；如需停用云端微信守护请点右上角同步或清仓云端）"}`, "info", 4200);
  if (_hasPatClose) atomicPushThreeLedgersToGithubV49(`chore(close): 平仓交割 ${c} 净${net >= 0 ? "+" : ""}${net}%`);
}

function clearMistakeHoldingV49() {
  const c = V49.focusCode;
  if (!c || !V49.holdingsMap[c]) return closeModal("holdEditModal");
  const bj = getBjNow();
  V49.soldTombs[c] = Date.now();
  if (!V49.unstarredTombs) V49.unstarredTombs = {};
  V49.unstarredTombs[c] = Date.now();
  V49.starSet.delete(c);
  if (!V49.dismissedTodaySet) V49.dismissedTodaySet = new Set();
  V49.dismissedTodaySet.add(c);
  if (!V49.permDeletedSet) V49.permDeletedSet = new Set();
  V49.permDeletedSet.add(c);
  try {
    localStorage.setItem(KEY_STAR_CODES, JSON.stringify(Array.from(V49.starSet)));
    localStorage.setItem(KEY_UNSTAR_TOMBS_V50, JSON.stringify(V49.unstarredTombs));
    localStorage.setItem(`DWL_V50_DISMISSED_${bj.ymd}`, JSON.stringify(Array.from(V49.dismissedTodaySet)));
    localStorage.setItem(KEY_PERM_DEL_V50, JSON.stringify(Array.from(V49.permDeletedSet)));
  } catch (_) {}
  delete V49.holdingsMap[c];
  const row = findRowByCodeV49(c);
  if (row) { row.hold_cost = null; row.user_added = false; }
  if (V49.focusCode === c) V49.focusCode = "";
  if (typeof _holdAlertMemo === "object" && _holdAlertMemo) delete _holdAlertMemo[c];
  if (V49.holdLossPierceMap) delete V49.holdLossPierceMap[c];
  persistLocalHoldingsAndLedgerV49();
  closeModal("holdEditModal");
  renderAllV49();
  const _hasPatClr = Boolean(getPat() && REPO && REPO.indexOf("/") !== -1);
  showToast(`🗑️ 已抹除误录持仓并移出池子（不计入交割胜率）${_hasPatClr ? "，已同步云端" : "；如需同步清理云端持仓请在设置填Token"}`, "info", 3200);
  if (_hasPatClr) atomicPushThreeLedgersToGithubV49(`chore(hold): 抹除误录持仓 ${c}`);
}

/* ==================== 实盘持仓风控巡检 + 第二顺位常驻提醒舱渲染 ==================== */
function isHoldingActiveV500(code) {
  const c = normalizeCode6(code);
  if (!c) return false;
  if (V49.soldTombs && V49.soldTombs[c]) return false;
  const h = V49.holdingsMap && V49.holdingsMap[c];
  if (!h || h.sold === true) return false;
  if (!(Number(h.hold_cost || h.cost || 0) > 0)) return false;
  const hd = String(h.hold_date || "").slice(0, 10);
  const resetD = String((STATE && STATE.holdings_journal && STATE.holdings_journal.reset_at) || "2026-12-27").slice(0, 10);
  if (hd && /^\d{4}-\d{2}-\d{2}$/.test(hd) && resetD && hd < resetD) return false;
  if (Array.isArray(V49.ledgerList) && V49.ledgerList.some((t) => {
    if (!t || normalizeCode6(t.code) !== c) return false;
    const sd = String(t.sell_date || t.closed_at || "").slice(0, 10);
    return Boolean(sd && (!hd || sd >= hd));
  })) return false;
  return true;
}
let _holdAlertMemo = {};
function checkHoldingsLiveAlertsV49() {
  if (!isTradingActiveSessionV49()) return;
  Object.keys(V49.holdingsMap).forEach((c) => {
    if (!isHoldingActiveV500(c)) return;
    const h = V49.holdingsMap[c];
    const qt = V49.liveQt[c];
    if (!qt || !(qt.price > 0)) return;
    if (qt.price > Number(h.hold_peak || 0)) h.hold_peak = qt.price;
    const hg = evalHoldingGuardV278(c, h, qt, findRowByCodeV49(c));
    if (!hg) return;
    if (hg.level === "URGENT_SELL" || hg.level === "TAKE_PROFIT_FULL" || hg.level === "TAKE_PROFIT_HALF") {
      const prev = _holdAlertMemo[c] || { ts: 0, pnl: 0, level: "" };
      const deepened = (prev.pnl - hg.pnlPct) >= 0.8;
      if (prev.level !== hg.level || deepened || (Date.now() - prev.ts > 120000)) {
        _holdAlertMemo[c] = { ts: Date.now(), pnl: hg.pnlPct, level: hg.level };
        playSynthChimeV49(hg.level === "URGENT_SELL" ? "risk" : "hunter");
        speakBriefV49(`${h.name} ${hg.badge.replace(/[^\u4e00-\u9fa50-9.%+-]/g, "")}`, `HOLD_${c}`, deepened ? 10000 : 90000);
        pushAlertStreamItemV49({
          code: c,
          name: h.name,
          level: hg.level === "URGENT_SELL" ? "urgent" : "buy",
          tag: hg.badge,
          msg: `现价${qt.price.toFixed(2)} (浮盈${hg.pnlPct >= 0 ? "+" : ""}${hg.pnlPct.toFixed(2)}%) · ${hg.actionCn}`,
          canAddPool: false
        });
        if (typeof pushMergedWechatHunterBatchV49 === "function" && isTradingActiveSessionV49()) {
          pushMergedWechatHunterBatchV49([{
            code: c, name: h.name || qt.name || c, chg: qt.chg || 0, px: qt.price,
            patKey: "HOLD_RISK", forcePierce: hg.level === "URGENT_SELL" || deepened,
            riskLevel: hg.badge,
            note: `在持${hg.badge}：现价${qt.price.toFixed(2)} (浮盈${hg.pnlPct >= 0 ? "+" : ""}${hg.pnlPct.toFixed(2)}%) · ${hg.actionCn}`
          }]);
        }
      }
    }
  });
}

function renderAlertRiskCabinV49() {
  const holdEl = document.getElementById("arcHoldingsStrip");
  const battleEl = document.getElementById("arcBattleLaunchStrip");
  const streamEl = document.getElementById("arcHunterStreamStrip");
  if (holdEl) {
    const openCodes = Object.keys(V49.holdingsMap).filter(c => V49.holdingsMap[c] && !V49.holdingsMap[c].sold && Number(V49.holdingsMap[c].hold_cost) > 0);
    if (!openCodes.length) {
      holdEl.innerHTML = `<span class="arc-lbl hold" onclick="setMasterFilterV49('HOLD')" style="cursor:pointer;">💼持仓安危(0)</span><button type="button" class="pill-btn gold-act" style="padding:2px 8px;font-size:10.8px;font-weight:900;flex-shrink:0;" onclick="openAddHoldingModalV564(event)">➕ 记一笔持仓</button><span style="font-size:11.2px;color:var(--txt-3);">当前空仓 · 点左侧录入持仓后自动开启 SW3/破均线/AI异动守护</span>`;
    } else {
      const chips = openCodes.map((c) => {
        const h = V49.holdingsMap[c];
        const qt = V49.liveQt[c] || {};
        const hg = evalHoldingGuardV278(c, h, qt, findRowByCodeV49(c));
        const cls = hg.level === "URGENT_SELL" ? "urgent" : (hg.level.includes("PROFIT") ? "buy" : "");
        const pCls = hg.pnlPct >= 0 ? "up" : "dn";
        return `<span class="arc-chip ${cls}" onclick="selectFocusStockV49('${c}', true)">
          <b>${esc(h.name)}</b>
          <span class="${pCls}">${hg.pnlPct >= 0 ? "+" : ""}${hg.pnlPct.toFixed(2)}%</span>
          <span style="font-size:10.4px;color:var(--txt-2);">${esc(hg.badge)}</span><button type="button" class="mini-add-btn" style="border-color:rgba(239,68,68,0.55);background:rgba(239,68,68,0.14);color:#fca5a5;" onclick="deleteHoldingDirectlyV564(event,'${c}',false)" title="删除该笔持仓">删</button>
        </span>`;
      }).join("");
      holdEl.innerHTML = `<span class="arc-lbl hold" onclick="setMasterFilterV49('HOLD')" style="cursor:pointer;">💼实盘在持(${openCodes.length})</span><button type="button" class="pill-btn gold-act" style="padding:2px 7px;font-size:10.6px;font-weight:900;flex-shrink:0;" onclick="openAddHoldingModalV564(event)">➕记持仓</button>${chips}`;
    }
  }
