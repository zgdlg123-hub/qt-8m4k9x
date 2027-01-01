/* ==================== V58.39 📊 蓄势401 · 100%复刻通达信公式 × 筹码/压力/墙融合 × 三图联动工作台 ==================== */
(function initXushi401ModuleV5839() {
  const LS_XS401_CACHE_KEY = "DWL_V5839_XUSHI401_CACHE_V4";
  const ELITE_MAX_CNT = 5;
  const RAW_TOP_CNT = 5;
  const XS401 = {
    base: null,
    baseLoading: false,
    scanning: false,
    items: [],
    primeItems: [],
    nearItems: [],
    viewMode: "PRIME", // PRIME=尾盘可买精选(P1→P4) | RAW=原版蓄势全量
    sortMode: "PRIO",  // PRIO=优先级P1→P4 | FUSED=融合分 | RAW13=蓄势13
    hideBlocked: true,
    showNear: false,
    modeLabel: "未扫描",
    scanTime: "",
    scannedCnt: 0,
    focusCode: "",
    charts: { dk: null, fs: null, cyq: null },
    chartLoading: false,
  };
  window.__XS401_V5839 = XS401;

  function _esc(s) {
    if (typeof esc === "function") return esc(s);
    return String(s == null ? "" : s).replace(/[&<>"']/g, (m) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
    }[m]));
  }

  function _bjYmd() {
    try {
      if (typeof getBjNow === "function") return String(getBjNow().ymd || "").slice(0, 10);
    } catch (_) {}
    return new Date(Date.now() + 8 * 3600 * 1000).toISOString().slice(0, 10);
  }

  function _bjHms() {
    try {
      if (typeof getBjNow === "function") return String(getBjNow().hms || "");
    } catch (_) {}
    return new Date(Date.now() + 8 * 3600 * 1000).toISOString().slice(11, 19);
  }

  function isXushi401TailWindowOpenV5839() {
    try {
      const bj = (typeof getBjNow === "function") ? getBjNow() : null;
      const sch = (typeof getPickAndPrepScheduleV51 === "function") ? getPickAndPrepScheduleV51(bj || undefined) : null;
      if (sch && !sch.isTodayTrade) return false;
      const d = new Date(Date.now() + 8 * 3600 * 1000);
      if (!sch) {
        const dow = d.getUTCDay();
        if (dow === 0 || dow === 6) return false;
      }
      const mins = bj ? Number(bj.minutesOfDay || 0) : (d.getUTCHours() * 60 + d.getUTCMinutes());
      return mins >= 870 && mins < 900; // 方案A: 仅交易日 14:30~15:00 尾盘窗口展示
    } catch (_) {
      return false;
    }
  }

  function _clearCacheAndState() {
    XS401.items = [];
    XS401.primeItems = [];
    XS401.nearItems = [];
    XS401.modeLabel = "非尾盘时段";
    XS401.scanTime = "";
    XS401.scannedCnt = 0;
    XS401.focusCode = "";
    try { localStorage.removeItem(LS_XS401_CACHE_KEY); } catch (_) {}
  }

  function _ensureStyles() {
    if (document.getElementById("xs401StyleV5839")) return;
    const st = document.createElement("style");
    st.id = "xs401StyleV5839";
    st.textContent = `
      .xs401-wrap{grid-column:1/-1;display:flex;flex-direction:column;gap:10px;width:100%;max-width:100%;box-sizing:border-box;}
      .xs401-hero{padding:11px 12px;border-radius:12px;background:linear-gradient(135deg,rgba(245,158,11,0.13),rgba(16,185,129,0.08));border:1px solid rgba(245,158,11,0.48);display:flex;flex-direction:column;gap:8px;}
      .xs401-hero-top{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;}
      .xs401-title{font-size:14px;font-weight:900;color:var(--gold);display:flex;align-items:center;gap:6px;flex-wrap:wrap;}
      .xs401-sub{font-size:11px;color:var(--txt-2);line-height:1.5;}
      .xs401-bar{display:flex;align-items:center;gap:6px;flex-wrap:wrap;}
      .xs401-btn-run{padding:6px 13px;border-radius:9px;border:1px solid rgba(250,204,21,0.85);background:var(--gold-grad);color:var(--gold-on);font-weight:900;font-size:12px;cursor:pointer;box-shadow:0 3px 10px rgba(245,158,11,0.28);}
      .xs401-btn-run:disabled{opacity:0.65;cursor:wait;}
      .xs401-seg{display:inline-flex;background:var(--inset);border:1px solid var(--border);border-radius:8px;padding:2px;gap:2px;}
      .xs401-seg button{border:none;background:transparent;color:var(--txt-2);font-size:11px;font-weight:800;padding:3px 8px;border-radius:6px;cursor:pointer;}
      .xs401-seg button.on{background:rgba(245,158,11,0.24);color:var(--gold);}
      .xs401-tri-stage{padding:10px;border-radius:12px;background:var(--card);border:1px solid var(--border-hi);display:flex;flex-direction:column;gap:8px;width:100%;max-width:100%;box-sizing:border-box;}
      .xs401-tri-hd{display:flex;align-items:center;justify-content:space-between;gap:6px;flex-wrap:wrap;border-bottom:1px solid var(--border-sub);padding-bottom:6px;}
      .xs401-tri-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;width:100%;}
      @media (max-width:960px){.xs401-tri-grid{grid-template-columns:1fr;}}
      .xs401-ch-box{background:var(--inset);border:1px solid var(--border-sub);border-radius:10px;padding:6px;display:flex;flex-direction:column;gap:4px;min-width:0;}
      .xs401-ch-ttl{font-size:11px;font-weight:900;color:var(--txt-1);display:flex;justify-content:space-between;align-items:center;gap:4px;}
      .xs401-ch-dom{width:100%;height:240px;}
      .xs401-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(305px,1fr));gap:9px;width:100%;}
      @media (max-width:440px){.xs401-grid{grid-template-columns:1fr;}}
      .xs401-card{background:var(--card);border:1px solid var(--border);border-radius:11px;padding:9px 10px;display:flex;flex-direction:column;gap:6px;cursor:pointer;transition:border-color .15s,transform .12s;min-width:0;box-sizing:border-box;}
      .xs401-card:hover{border-color:var(--border-hi);}
      .xs401-card.sel{border-color:var(--gold);box-shadow:0 0 0 1px rgba(250,204,21,0.45);}
      .xs401-card.blocked{opacity:0.64;border-style:dashed;}
      .xs401-c-top{display:flex;align-items:center;justify-content:space-between;gap:6px;}
      .xs401-c-nm{font-size:13.5px;font-weight:900;color:var(--txt-1);}
      .xs401-c-cd{font-size:10.5px;color:var(--txt-3);margin-left:4px;}
      .xs401-c-badges{display:flex;flex-wrap:wrap;gap:4px;}
      .xs401-pill{display:inline-flex;align-items:center;padding:1px 6px;border-radius:99px;font-size:10.2px;font-weight:800;border:1px solid var(--border-sub);background:var(--inset);color:var(--txt-2);white-space:nowrap;}
      .xs401-pill.good{background:rgba(16,185,129,0.16);border-color:rgba(52,211,153,0.52);color:#6ee7b7;}
      .xs401-pill.gold{background:rgba(245,158,11,0.18);border-color:rgba(250,204,21,0.58);color:#fde68a;}
      .xs401-pill.warn{background:rgba(249,115,22,0.18);border-color:rgba(251,146,60,0.55);color:#fdba74;}
      .xs401-pill.bad{background:rgba(239,68,68,0.18);border-color:rgba(248,113,113,0.58);color:#fca5a5;}
      .xs401-pill.blue{background:rgba(56,189,248,0.15);border-color:rgba(56,189,248,0.48);color:#7dd3fc;}
      .xs401-score-row{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:4px;background:var(--inset);border-radius:8px;padding:5px 6px;font-size:10.2px;text-align:center;}
      .xs401-score-row b{display:block;font-size:11.6px;color:var(--txt-1);}
      .xs401-acts{display:flex;flex-wrap:wrap;gap:4px;align-items:center;padding-top:3px;border-top:1px dashed var(--border-sub);}
      .xs401-sec-hd{font-size:12px;font-weight:900;color:var(--txt-1);display:flex;align-items:center;justify-content:space-between;gap:6px;flex-wrap:wrap;padding:4px 2px;}
    `;
    document.head.appendChild(st);
  }

  function _restoreCache() {
    if (!isXushi401TailWindowOpenV5839()) {
      _clearCacheAndState();
      return;
    }
    try {
      const raw = JSON.parse(localStorage.getItem(LS_XS401_CACHE_KEY) || "null");
      if (raw && raw.ymd === _bjYmd() && Array.isArray(raw.items)) {
        XS401.items = raw.items;
        XS401.primeItems = Array.isArray(raw.primeItems) ? raw.primeItems : raw.items.filter((x) => x && x.prioTier > 0);
        XS401.nearItems = Array.isArray(raw.nearItems) ? raw.nearItems : [];
        XS401.modeLabel = String(raw.modeLabel || "本地缓存");
        XS401.scanTime = String(raw.scanTime || "");
        XS401.scannedCnt = Number(raw.scannedCnt || 0);
      } else {
        _clearCacheAndState();
      }
    } catch (_) {}
  }

  function _saveCache() {
    try {
      localStorage.setItem(LS_XS401_CACHE_KEY, JSON.stringify({
        ymd: _bjYmd(),
        modeLabel: XS401.modeLabel,
        scanTime: XS401.scanTime,
        scannedCnt: XS401.scannedCnt,
        items: XS401.items.slice(0, 80),
        primeItems: XS401.primeItems.slice(0, 40),
        nearItems: XS401.nearItems.slice(0, 30)
      }));
    } catch (_) {}
  }

  async function loadXushi401BaseV5839(force = false) {
    if (XS401.base && !force) return XS401.base;
    XS401.baseLoading = true;
    try {
      const resp = await fetch(`./xushi_401_base.json?_=${Date.now()}`, { cache: "no-store" });
      if (resp && resp.ok) {
        const j = await resp.json();
        if (j && Array.isArray(j.seeds)) {
          XS401.base = j;
          return j;
        }
      }
    } catch (_) {}
    finally {
      XS401.baseLoading = false;
    }
    return XS401.base;
  }

  function _evalOneXushi401(seed, st, qt) {
    if (!st || !(st.pc > 0)) return null;
    const c = seed.c;
    const nm = String((qt && qt.name) || seed.n || c).trim();
    if (/ST|\*ST|^S|退/i.test(nm)) return null;
    const O = Number((qt && qt.open) || (seed.d0 && seed.d0[0]) || 0);
    const H = Number((qt && qt.high) || (seed.d0 && seed.d0[1]) || 0);
    const L = Number((qt && qt.low) || (seed.d0 && seed.d0[2]) || 0);
    const C = Number((qt && (qt.price || qt.px)) || (seed.d0 && seed.d0[3]) || 0);
    if (!(O > 0 && H > 0 && L > 0 && C > 0)) return null;

    // 除权自适应校正
    const qtPc = Number((qt && qt.prevClose) || st.pc || 0);
    const adj = (qtPc > 0 && Math.abs(qtPc - st.pc) / st.pc > 0.015) ? (qtPc / st.pc) : 1.0;
    const pc = st.pc * adj;
    const m20p = st.m20p * adj;
    const s19 = st.s19 * adj;
    const l9 = st.l9 * adj;
    const h19 = st.h19 * adj;
    const e5p = st.e5 * adj;
    const e10p = st.e10 * adj;
    const e30p = st.e30 * adj;
    const e112p = st.e112 * adj;

    // 100% 精确复刻通达信蓄势401公式 (蓄势1 ~ 蓄势18 + 蓄势13)
    const xs1 = Boolean(st.x1 === 1);
    const ma20 = (s19 + C) / 20.0;
    const xs2 = ma20 > m20p;
    const bodyRatio = Math.max(C, O) / Math.max(Math.min(C, O), 0.0001);
    const xs3 = Boolean(st.x3p === 1) && bodyRatio < 1.036;
    const ratioC = C / pc;
    const xs4 = ratioC > 0.99 && ratioC < 1.035;
    const xs5 = Boolean(st.x5p === 1) && C > ma20;
    const llv10 = Math.min(l9, L);
    const xs6 = L <= llv10 * 1.05;
    const hhv20 = Math.max(h19, H);
    const xs7 = H >= hhv20 * 0.95;
    const upSh = (H - Math.max(C, O)) / C;
    const dnSh = (Math.min(C, O) - L) / C;
    const xs8 = upSh < 0.025;
    const xs9 = dnSh < 0.025;
    const xs12 = (C - pc) / pc * 100.0;
    const e5 = (2 / 6) * C + (4 / 6) * e5p;
    const e10 = (2 / 11) * C + (9 / 11) * e10p;
    const e30 = (2 / 31) * C + (29 / 31) * e30p;
    const e112 = (2 / 113) * C + (111 / 113) * e112p;
    const r5_30 = e5 / Math.max(e30, 1e-6);
    const r10_112 = e10 / Math.max(e112, 1e-6);
    const xs14 = r5_30 < 1.05;
    const xs15 = e10 > e112;
    const xs16 = C < 50.0;
    const xs17 = ratioC > 0.985;
    const xs18 = r10_112 < 1.15;

    const failed = [];
    if (!xs1) failed.push("20日振幅≥25%");
    if (!xs2) failed.push("MA20走平/向下");
    if (!xs3) failed.push(`今日实体${((bodyRatio - 1) * 100).toFixed(1)}%≥3.6%`);
    if (!xs4) failed.push(`涨幅${xs12.toFixed(1)}%越(-1%~+3.5%)`);
    if (!xs5) failed.push("破20日线");
    if (!xs6) failed.push("离10日低>5%");
    if (!xs7) failed.push("离20日高>5%");
    if (!xs8) failed.push(`上影${(upSh * 100).toFixed(1)}%≥2.5%`);
    if (!xs9) failed.push(`下影${(dnSh * 100).toFixed(1)}%≥2.5%`);
    if (!xs14) failed.push(`E5/E30=${r5_30.toFixed(3)}≥1.05`);
    if (!xs15) failed.push("E10≤E112");
    if (!xs16) failed.push("股价≥50");
    if (!xs17) failed.push("跌幅≤-1.5%");
    if (!xs18) failed.push(`E10/E112=${r10_112.toFixed(3)}≥1.15`);

    const hit = failed.length === 0;
    const isNear = !hit && failed.length === 1 && xs1 && xs5 && xs15 && xs16 && xs18;

    const xs13Raw = (r10_112 - 1.0) * 1000.0;
    const xs13 = hit ? Number(xs13Raw.toFixed(2)) : 0;

    // 融合筹码 / 压力位 / 实时五档压单墙打分 (0~100分)
    // 优先采用底座真实 CYQ_V2 压力距离(seed.rl===1)，杜绝 ANCHOR_MAP 合成 +15.0% 假真空把蓝筹误判成 P1
    const anc = (typeof ANCHOR_MAP === "object" && ANCHOR_MAP && ANCHOR_MAP[c]) ? ANCHOR_MAP[c] : {};
    const useRealSeed = Number(seed.rl || 0) === 1;
    const ov05 = Number(useRealSeed ? (seed.ov ?? anc.ov05 ?? 12.0) : (anc.ov05 ?? seed.ov ?? 12.0));
    const sup08 = Number(anc.sup08 ?? seed.sp ?? 15.0);
    const dBrk = Number(anc.d_brk ?? 1.2);
    const res1 = Number(anc.res1 || anc.res || 0);
    const res2 = Number(anc.res2 || 0);
    const sup1 = Number(anc.sup1 || 0);
    const isVac = Number(anc.vac || 0) === 1;
    const isRwall = Number(anc.rwall || 0) === 1;
    const g60 = Number(useRealSeed ? (seed.g60 ?? anc.g60 ?? 15.0) : (anc.g60 ?? seed.g60 ?? 15.0));
    const mv = Number(anc.mv || seed.mv || 0);
    const ancLiveDist = (res1 > 0 && C > 0) ? Number((((res1 - C) / C) * 100).toFixed(2)) : Number(anc.d_res1 ?? 8.0);
    const liveDistRes1 = useRealSeed && seed.dr != null ? Number(seed.dr) : ancLiveDist;
    const isIronChip = Boolean(ov05 >= 24.0 && liveDistRes1 < 3.5);

    const amtWan = Number((qt && qt.amtWan) || 0);
    const turn = Number((qt && (qt.turn ?? qt.hsl)) || 0);
    let vr = Number((qt && qt.vr) || 0);
    if (!(vr > 0) && qt && qt.volHands > 0 && seed.v5 > 0) {
      vr = Number((qt.volHands / seed.v5).toFixed(2));
    }
    if (!(vr > 0)) vr = 1.0;
    const wb = (typeof computeOrderBookWallV575 === "function" && qt)
      ? computeOrderBookWallV575(qt, amtWan, vr, xs12 >= 9.5)
      : { hasBook5: false, wallTag: "", labelPlain: "盘后/待五档", askBidRatio5: 1.0 };
    const isHeavyWall = wb.wallTag === "HEAVY";
    const isNearWall = res1 > 0 && liveDistRes1 > -0.5 && liveDistRes1 < 2.5;

    // ① 蓄势13底座 (40分)
    const scXs13 = Math.round(Math.max(15, Math.min(40, 16 + (Math.max(0, xs13Raw) / 150.0) * 24)));
    // ② 筹码结构 (25分：轻套15 + 厚底垫10)
    const scOv = ov05 <= 5 ? 15 : (ov05 <= 10 ? 12 : (ov05 <= 15 ? 8 : (ov05 <= 22 ? 4 : 0)));
    const scSup = sup08 >= 25 ? 10 : (sup08 >= 15 ? 7 : (sup08 >= 8 ? 4 : 1));
    const scChip = scOv + scSup;
    // ③ 上方压力空间 (20分)
    let scSpace = (isVac || liveDistRes1 >= 12) ? 20 : (liveDistRes1 >= 6 ? 15 : (liveDistRes1 >= 4 ? 10 : (liveDistRes1 >= 2.5 ? 5 : 1)));
    if (isRwall) scSpace = Math.max(0, scSpace - 8);
    // ④ 五档墙与盘口 (15分)
    const scWall = wb.wallTag === "LIGHT" ? 15 : (wb.wallTag === "EAT" ? 13 : (wb.wallTag === "MID" ? 8 : (wb.wallTag === "HEAVY" ? 0 : 10)));

    let fusedScore = scXs13 + scChip + scSpace + scWall;
    if (isIronChip) fusedScore = Math.min(fusedScore, 45);
    if (isHeavyWall) fusedScore = Math.max(20, fusedScore - 15);
    if (isNearWall && ov05 > 10) fusedScore = Math.max(25, fusedScore - 10);
    fusedScore = Math.max(10, Math.min(99, Math.round(fusedScore)));

    const blocked = Boolean(isIronChip || isHeavyWall || (isNearWall && ov05 > 12));

    // V58.39 实证精品必买 4 档（仅高亮且排除五档死卖墙，P1 买红优选 / P2-P4 买绿低吸）
    const mainNetPct = Number((qt && (qt.mainNetPct ?? qt.main_net_pct)) ?? (anc && anc.main_net_pct) ?? 0);
    const strongBuy = Boolean(mainNetPct >= 5.0 || wb.wallTag === "EAT");
    let prioTier = 0;
    let prioBadge = "";
    let sellTarget = "+1.5%";
    if (!blocked) {
      if (xs1 && xs15 && xs18 && liveDistRes1 >= 10.0 && ov05 <= 8.0 && mv >= 100.0 && xs12 > 0.0) {
        prioTier = 1;
        prioBadge = "🥇P1 真空大中盘(买红)";
        sellTarget = "+1.5%";
      } else if (xs2 && xs5 && xs12 >= -2.0 && xs12 < 0.0 && liveDistRes1 >= 6.0 && strongBuy) {
        prioTier = 2;
        prioBadge = "🥈P2 趋势微跌+吃货(买绿)";
        sellTarget = "+1.5%";
      } else if (xs3 && xs12 >= -2.0 && xs12 < 0.0 && ov05 <= 5.0 && vr >= 1.5) {
        prioTier = 3;
        prioBadge = "🥉P3 小实体放量洗盘(买绿)";
        sellTarget = "+1.5%";
      } else if (hit && fusedScore >= 70 && xs12 > -1.0 && xs12 < 0.0 && (C < 20.0 || ov05 <= 10.0)) {
        prioTier = 4;
        prioBadge = "4️⃣P4 蓄势高分微跌(买绿)";
        sellTarget = "+1.0%";
      }
    }

    if (prioTier === 0 && !hit && !isNear) return null;

    let verdict = "🟢 蓄势达标·筹码洁净可盯";
    let verdictCls = "good";
    if (prioTier === 1) { verdict = `🥇 P1 真空大中盘(+${liveDistRes1.toFixed(1)}% · ${mv.toFixed(0)}亿) · 尾盘买→次日挂${sellTarget}`; verdictCls = "gold"; }
    else if (prioTier === 2) { verdict = `🥈 P2 趋势微跌吃货(距压+${liveDistRes1.toFixed(1)}%) · 尾盘买→次日挂${sellTarget}`; verdictCls = "gold"; }
    else if (prioTier === 3) { verdict = `🥉 P3 小实体放量洗盘(近套${ov05.toFixed(1)}% · 量比${vr.toFixed(1)}) · 次日挂${sellTarget}`; verdictCls = "good"; }
    else if (prioTier === 4) { verdict = `4️⃣ P4 蓄势高分微跌(${fusedScore}分) · 尾盘买→次日挂${sellTarget}`; verdictCls = "good"; }
    else if (isIronChip) { verdict = `🔴 贴身巨套墙(ov05=${ov05.toFixed(0)}%)·禁追`; verdictCls = "bad"; }
    else if (isHeavyWall) { verdict = `🧱 五档死卖墙(${wb.labelPlain})·先避让`; verdictCls = "bad"; }
    else if (isNearWall && ov05 > 10) { verdict = `🧱 贴近压力墙(+${liveDistRes1.toFixed(1)}%)·等放量过压`; verdictCls = "warn"; }
    else if (isVac || liveDistRes1 >= 10) { verdict = `👑 蓄势+真空无墙(+${liveDistRes1.toFixed(1)}%)·头号优选`; verdictCls = "gold"; }
    else if (ov05 <= 6 && sup08 >= 18) { verdict = "🔥 轻套厚底蓄势·随时点火"; verdictCls = "good"; }

    return {
      code: c, name: nm, ind: String(anc.ind || seed.i || "主板"), mv,
      hit, isNear, failed, prioTier, prioBadge, sellTarget, vr: Number(vr.toFixed(2)),
      O, H, L, C, pc, chg: Number(xs12.toFixed(2)),
      ma20: Number(ma20.toFixed(2)), e10: Number(e10.toFixed(2)), e112: Number(e112.toFixed(2)),
      xs13, xs13Raw: Number(xs13Raw.toFixed(2)),
      fusedScore, scXs13, scChip, scSpace, scWall,
      ov05: Number(ov05.toFixed(1)), sup08: Number(sup08.toFixed(1)), dBrk: Number(dBrk.toFixed(2)),
      res1: Number(res1.toFixed(2)), res2: Number(res2.toFixed(2)), sup1: Number(sup1.toFixed(2)),
      liveDistRes1, isVac, isRwall, isIronChip, isHeavyWall, isNearWall, blocked,
      g60: Number(g60.toFixed(1)), turn: Number(turn.toFixed(1)), amtWan: Math.round(amtWan),
      wbLabel: wb.labelPlain || "盘口均衡", wbTag: wb.wallTag || "",
      verdict, verdictCls
    };
  }

  async function runXushi401LiveScreenV5839(force = true) {
    if (XS401.scanning) return;
    XS401.scanning = true;
    renderXushi401WorkspaceV5839();
    try {
      const base = await loadXushi401BaseV5839(force);
      if (!base || !Array.isArray(base.seeds) || !base.seeds.length) {
        XS401.modeLabel = "等待云端生成 xushi_401_base.json（约1~2分钟后自动就绪）";
        if (typeof showToast === "function") showToast("⏳ 蓄势401底座正在云端首次生成，请 1~2 分钟后点「⚡一键实时选股」", "warn", 3800);
        return;
      }
      const seeds = base.seeds;
      const codes = seeds.map((s) => s.c);
      const qtAll = {};
      if (typeof fetchTencentL1Batch === "function") {
        const chunks = [];
        for (let i = 0; i < codes.length; i += 60) chunks.push(codes.slice(i, i + 60));
        for (let i = 0; i < chunks.length; i += 3) {
          const grp = chunks.slice(i, i + 3);
          const resArr = await Promise.all(grp.map((ch) => Promise.race([
            fetchTencentL1Batch(ch).catch(() => ({})),
            new Promise((r) => setTimeout(() => r({}), 3800))
          ])));
          resArr.forEach((m) => {
            if (m && typeof m === "object") {
              Object.keys(m).forEach((k) => { qtAll[k] = m[k]; });
            }
          });
        }
      }
      // 判定行情日期 vs 底座日期：若新交易日则用 nx 递推，若同日盘后/休市则用 pv 精准验证
      let sampleQtDate = "";
      for (const k of Object.keys(qtAll)) {
        const td = String((qtAll[k] && qtAll[k].tradeDate) || "").slice(0, 10);
        if (/^\d{4}-\d{2}-\d{2}$/.test(td)) { sampleQtDate = td; break; }
      }
      const baseTd = String(base.trade_date || "").slice(0, 10);
      const isNewDayLive = Boolean(sampleQtDate && baseTd && sampleQtDate > baseTd);
      XS401.modeLabel = isNewDayLive
        ? `🟢 盘中实时递推 (${baseTd} → ${sampleQtDate})`
        : `🌙 收盘定格对齐 (${sampleQtDate || baseTd})`;

      const hits = [];
      const primes = [];
      const nears = [];
      seeds.forEach((sd) => {
        const qt = qtAll[sd.c] || null;
        if (qt && typeof V49 === "object" && V49.liveQt) {
          V49.liveQt[sd.c] = Object.assign({}, V49.liveQt[sd.c] || {}, qt);
        }
        const st = isNewDayLive ? sd.nx : (sd.pv || sd.nx);
        const r = _evalOneXushi401(sd, st, qt);
        if (!r) return;
        if (r.prioTier > 0) primes.push(r);
        if (r.hit) hits.push(r);
        else if (r.isNear) nears.push(r);
      });

      // 严格截断：精选必买最多 3 只（按 P1→P4 优中选优），原版只取高亮蓄势13分前 5 名
      const eliteTop = _getSortedItems(primes).slice(0, ELITE_MAX_CNT);
      const rawTop5 = hits.filter((x) => !x.blocked).sort((a, b) => (b.xs13Raw - a.xs13Raw) || (b.fusedScore - a.fusedScore)).slice(0, RAW_TOP_CNT);
      XS401.primeItems = eliteTop;
      XS401.items = rawTop5;
      XS401.nearItems = [];
      XS401.scannedCnt = seeds.length;
      XS401.scanTime = _bjHms();
      _saveCache();
      // 自动同步写入全池捕捉记录台账（精选 + 原版Top5 分别建档，次日自动回填 T+1 真实收益）
      if (typeof recordPoolCaptureBatchV5839 === "function") {
        if (eliteTop.length) recordPoolCaptureBatchV5839("🎯尾盘狙击·精品", eliteTop, "xs401_elite");
        if (rawTop5.length) recordPoolCaptureBatchV5839("📋尾盘狙击·原版Top5", rawTop5, "xs401_top5");
      }
      if (typeof renderFilterCabinCountsV49 === "function") renderFilterCabinCountsV49();
      if (typeof showToast === "function") {
        showToast(`✅ 尾盘狙击扫描完成：精品必买 ${eliteTop.length} 只（限Top${ELITE_MAX_CNT}）｜原版前5：${rawTop5.length} 只（已入捕捉台账）`, "ok", 3200);
      }
      const firstList = eliteTop.length ? eliteTop : rawTop5;
      if (firstList.length > 0 && !XS401.focusCode) {
        XS401.focusCode = firstList[0].code;
        setTimeout(() => openXushi401TriChartsV5839(XS401.focusCode, true), 120);
      }
    } finally {
      XS401.scanning = false;
      renderXushi401WorkspaceV5839();
    }
  }

  function _getSortedItems(arr) {
    const list = (arr || []).slice();
    if (XS401.sortMode === "RAW13") {
      list.sort((a, b) => (b.xs13Raw - a.xs13Raw) || (b.fusedScore - a.fusedScore));
    } else if (XS401.sortMode === "FUSED") {
      list.sort((a, b) => {
        if (a.blocked !== b.blocked) return a.blocked ? 1 : -1;
        if (b.fusedScore !== a.fusedScore) return b.fusedScore - a.fusedScore;
        return b.liveDistRes1 - a.liveDistRes1;
      });
    } else {
      // 默认 PRIO：严格按 P1 → P2 → P3 → P4 优先级，同档按 距压空间大 → 近套低 → 融合分高
      list.sort((a, b) => {
        const pa = a.prioTier > 0 ? a.prioTier : 99;
        const pb = b.prioTier > 0 ? b.prioTier : 99;
        if (pa !== pb) return pa - pb;
        if (a.blocked !== b.blocked) return a.blocked ? 1 : -1;
        if (Math.abs(b.liveDistRes1 - a.liveDistRes1) > 0.3) return b.liveDistRes1 - a.liveDistRes1;
        if (Math.abs(a.ov05 - b.ov05) > 0.5) return a.ov05 - b.ov05;
        return b.fusedScore - a.fusedScore;
      });
    }
    return list;
  }

  function getXushi401HitCountV5839() {
    if (!isXushi401TailWindowOpenV5839()) {
      _clearCacheAndState();
      return 0;
    }
    if (!XS401.primeItems.length && !XS401.items.length && !XS401.scanTime) _restoreCache();
    return XS401.scanTime ? XS401.primeItems.length : 0;
  }

  function setXushi401SortV5839(mode) {
    XS401.sortMode = (mode === "RAW13" || mode === "FUSED") ? mode : "PRIO";
    renderXushi401WorkspaceV5839();
  }

  function setXushi401ViewModeV5839(mode) {
    XS401.viewMode = mode === "RAW" ? "RAW" : "PRIME";
    renderXushi401WorkspaceV5839();
  }

  function toggleXushi401HideBlockedV5839() {
    XS401.hideBlocked = !XS401.hideBlocked;
    renderXushi401WorkspaceV5839();
  }

  function _disposeTriCharts() {
    ["dk", "fs", "cyq"].forEach((k) => {
      if (XS401.charts[k]) {
        try { XS401.charts[k].dispose(); } catch (_) {}
        XS401.charts[k] = null;
      }
    });
  }

  function closeXushi401TriChartsV5839() {
    _disposeTriCharts();
    XS401.focusCode = "";
    renderXushi401WorkspaceV5839();
  }

  async function _fetchKlineFallbackTencent(code) {
    const sym = (code.startsWith("6") ? "sh" : "sz") + code;
    try {
      const u = `https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param=${sym},day,,,160,qfq`;
      const r = await fetch(u, { cache: "no-store" });
      if (!r.ok) return [];
      const j = await r.json();
      const node = j && j.data && j.data[sym];
      const arr = (node && (node.qfqday || node.day)) || [];
      return arr.map((x) => ({
        date: String(x[0] || ""),
        open: Number(x[1] || 0),
        close: Number(x[2] || 0),
        high: Number(x[3] || 0),
        low: Number(x[4] || 0),
        vol: Number(x[5] || 0),
      })).filter((x) => x.close > 0);
    } catch (_) { return []; }
  }

  function _normBars(rawBars) {
    if (!Array.isArray(rawBars)) return [];
    return rawBars.map((b) => {
      if (Array.isArray(b)) {
        // fetchDailyKline280dV49 返回格式为 [date, open, close, high, low, volHands, amt, turn]
        const o = Number(b[1] || 0), c = Number(b[2] || 0), a3 = Number(b[3] || 0), a4 = Number(b[4] || 0);
        const hi = Math.max(a3, a4, o, c);
        const lo = Math.min(a3 > 0 ? a3 : 1e9, a4 > 0 ? a4 : 1e9, o > 0 ? o : 1e9, c > 0 ? c : 1e9);
        return { date: String(b[0] || ""), open: o, close: c, high: hi, low: lo < 1e8 ? lo : Math.min(o, c), vol: Number(b[5] || 0) };
      }
      return {
        date: String(b.date || b.d || ""),
        open: Number(b.open ?? b.o ?? 0),
        close: Number(b.close ?? b.c ?? 0),
        high: Number(b.high ?? b.h ?? 0),
        low: Number(b.low ?? b.l ?? 0),
        vol: Number(b.vol ?? b.v ?? 0),
      };
    }).filter((x) => x.close > 0 && x.high > 0);
  }

  function _calcEmaArr(vals, span) {
    if (!vals.length) return [];
    const a = 2 / (span + 1);
    const out = [vals[0]];
    for (let i = 1; i < vals.length; i++) out.push(a * vals[i] + (1 - a) * out[i - 1]);
    return out;
  }

  function _calcMaArr(vals, n) {
    return vals.map((_, i) => {
      if (i + 1 < n) return null;
      let s = 0;
      for (let k = i - n + 1; k <= i; k++) s += vals[k];
      return Number((s / n).toFixed(2));
    });
  }

  function _buildSimpleCyqFromBars(bars, curPx) {
    if (!bars.length) return { bins: [], prices: [], winPct: 0 };
    const sub = bars.slice(-180);
    let lo = Infinity, hi = -Infinity;
    sub.forEach((b) => { if (b.low < lo) lo = b.low; if (b.high > hi) hi = b.high; });
    if (!(hi > lo)) return { bins: [], prices: [], winPct: 0 };
    const N = 64;
    const step = (hi - lo) / (N - 1);
    const bins = new Array(N).fill(0);
    const prices = Array.from({ length: N }, (_, i) => Number((lo + i * step).toFixed(2)));
    sub.forEach((b, idx) => {
      const decay = Math.pow(0.975, sub.length - 1 - idx);
      const w = Math.max(1, b.vol || 1) * decay;
      const mid = (b.open + b.close + b.high + b.low) / 4;
      const iLo = Math.max(0, Math.floor((b.low - lo) / step));
      const iHi = Math.min(N - 1, Math.ceil((b.high - lo) / step));
      let sumW = 0;
      const tmp = [];
      for (let j = iLo; j <= iHi; j++) {
        const p = prices[j];
        const d = Math.max(0.15, 1 - Math.abs(p - mid) / Math.max(b.high - b.low, step));
        tmp.push([j, d]);
        sumW += d;
      }
      tmp.forEach(([j, d]) => { bins[j] += w * (d / Math.max(sumW, 1e-6)); });
    });
    const tot = bins.reduce((a, b) => a + b, 0) || 1;
    let win = 0;
    const pctBins = bins.map((v, i) => {
      const p = (v / tot) * 100;
      if (prices[i] <= curPx) win += p;
      return Number(p.toFixed(2));
    });
    return { bins: pctBins, prices, winPct: Number(win.toFixed(1)) };
  }

  async function openXushi401TriChartsV5839(code, silentScroll = false) {
    const c = String(code || "").trim();
    if (!c) return;
    XS401.focusCode = c;
    XS401.chartLoading = true;
    renderXushi401WorkspaceV5839();
    if (!silentScroll) {
      const stg = document.getElementById("xs401TriChartStage");
      if (stg && stg.scrollIntoView) stg.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }
    try {
      const item = XS401.primeItems.find((x) => x.code === c) || XS401.items.find((x) => x.code === c) || XS401.nearItems.find((x) => x.code === c) || { code: c, name: c, C: 0, pc: 0, res1: 0, sup1: 0 };
      const [rawBars, minPack] = await Promise.all([
        (typeof fetchDailyKline280dV49 === "function" ? fetchDailyKline280dV49(c, false).catch(() => null) : Promise.resolve(null)),
        (typeof fetchTencentMinFast === "function" ? fetchTencentMinFast(c).catch(() => null) : Promise.resolve(null))
      ]);
      let bars = _normBars(rawBars);
      if (bars.length < 30) bars = await _fetchKlineFallbackTencent(c);
      XS401.chartLoading = false;
      renderXushi401WorkspaceV5839();
      if (typeof echarts === "undefined") return;
      _disposeTriCharts();
      const isDark = !["apple_ios", "capybara_lulu", "smartisan_os"].includes(document.documentElement.getAttribute("data-theme") || "");
      const axClr = isDark ? "#94a3b8" : "#475569";
      const splitClr = isDark ? "rgba(148,163,184,0.12)" : "rgba(100,116,139,0.14)";
      const upClr = "#ff4d5a", dnClr = "#10b981";

      // 1) 日K图 (含 MA20 + EMA10/EMA112 + 第一压力墙 res1 + 支撑 sup1)
      const dkDom = document.getElementById("xs401ChartDk");
      if (dkDom && bars.length) {
        const closesAll = bars.map((b) => b.close);
        const ma20All = _calcMaArr(closesAll, 20);
        const e10All = _calcEmaArr(closesAll, 10).map((v) => Number(v.toFixed(2)));
        const e112All = _calcEmaArr(closesAll, 112).map((v) => Number(v.toFixed(2)));
        const showN = Math.min(60, bars.length);
        const sl = bars.length - showN;
        const sub = bars.slice(sl);
        const dates = sub.map((b) => b.date.slice(5));
        const ohlc = sub.map((b) => [b.open, b.close, b.low, b.high]);
        const vols = sub.map((b) => ({ value: b.vol, itemStyle: { color: b.close >= b.open ? "rgba(255,77,90,0.68)" : "rgba(16,185,129,0.68)" } }));
        const markLines = [];
        if (item.res1 > 0) markLines.push({ yAxis: item.res1, name: "首压", lineStyle: { color: "#f97316", type: "dashed", width: 1.5 }, label: { formatter: `首压 ${item.res1}`, color: "#fdba74", fontSize: 10 } });
        if (item.sup1 > 0) markLines.push({ yAxis: item.sup1, name: "支撑", lineStyle: { color: "#10b981", type: "dashed", width: 1.2 }, label: { formatter: `底撑 ${item.sup1}`, color: "#6ee7b7", fontSize: 10 } });
        const chDk = echarts.init(dkDom);
        XS401.charts.dk = chDk;
        chDk.setOption({
          animation: false,
          tooltip: { trigger: "axis", axisPointer: { type: "cross" }, textStyle: { fontSize: 11 } },
          grid: [{ left: 42, right: 12, top: 18, height: "56%" }, { left: 42, right: 12, top: "78%", height: "16%" }],
          xAxis: [
            { type: "category", data: dates, axisLine: { lineStyle: { color: splitClr } }, axisLabel: { color: axClr, fontSize: 9 } },
            { type: "category", gridIndex: 1, data: dates, axisLabel: { show: false }, axisLine: { lineStyle: { color: splitClr } } }
          ],
          yAxis: [
            { scale: true, splitLine: { lineStyle: { color: splitClr } }, axisLabel: { color: axClr, fontSize: 9 } },
            { gridIndex: 1, splitNumber: 2, splitLine: { show: false }, axisLabel: { show: false } }
          ],
          series: [
            { name: "日K", type: "candlestick", data: ohlc, itemStyle: { color: upClr, color0: dnClr, borderColor: upClr, borderColor0: dnClr }, markLine: markLines.length ? { symbol: "none", silent: true, data: markLines } : undefined },
            { name: "MA20", type: "line", data: ma20All.slice(sl), showSymbol: false, lineStyle: { width: 1.3, color: "#fbbf24" } },
            { name: "EMA10", type: "line", data: e10All.slice(sl), showSymbol: false, lineStyle: { width: 1.2, color: "#38bdf8" } },
            { name: "EMA112", type: "line", data: e112All.slice(sl), showSymbol: false, lineStyle: { width: 1.2, color: "#c084fc" } },
            { name: "成交量", type: "bar", xAxisIndex: 1, yAxisIndex: 1, data: vols }
          ]
        });
      } else if (dkDom) {
        dkDom.innerHTML = `<div style="height:100%;display:flex;align-items:center;justify-content:center;font-size:11px;color:var(--txt-3);">暂未拉到日K数据，请点右上「进完整详情舱」查看</div>`;
      }

      // 2) 分时图（兼容 fetchTencentMinFast 数组格式 [hm, px, vwap, dVol, dAmtWan] 与对象格式）
      const fsDom = document.getElementById("xs401ChartFs");
      const pts = (minPack && Array.isArray(minPack.pts)) ? minPack.pts : [];
      if (fsDom && pts.length) {
        const firstP = Array.isArray(pts[0]) ? Number(pts[0][1] || 0) : Number(pts[0].p ?? pts[0].px ?? 0);
        const prevC = Number(minPack.prevClose || item.pc || firstP || 0);
        const tLabels = pts.map((x) => Array.isArray(x) ? String(x[0] || "") : String(x.t || x.hm || ""));
        const pVals = pts.map((x) => Array.isArray(x) ? Number(x[1] || 0) : Number(x.p ?? x.px ?? x.price ?? 0));
        const avgVals = pts.map((x, idx) => Array.isArray(x) ? Number(x[2] || pVals[idx] || 0) : Number(x.avg ?? x.vwap ?? pVals[idx] ?? 0));
        const vVals = pts.map((x, idx) => ({
          value: Array.isArray(x) ? Number(x[3] || 0) : Number(x.v ?? x.vol ?? 0),
          itemStyle: { color: (idx === 0 || pVals[idx] >= pVals[idx - 1]) ? "rgba(255,77,90,0.65)" : "rgba(16,185,129,0.65)" }
        }));
        const chFs = echarts.init(fsDom);
        XS401.charts.fs = chFs;
        chFs.setOption({
          animation: false,
          tooltip: { trigger: "axis", textStyle: { fontSize: 11 } },
          grid: [{ left: 44, right: 12, top: 18, height: "56%" }, { left: 44, right: 12, top: "78%", height: "16%" }],
          xAxis: [
            { type: "category", data: tLabels, axisLabel: { color: axClr, fontSize: 9, interval: Math.max(1, Math.floor(tLabels.length / 4)) }, axisLine: { lineStyle: { color: splitClr } } },
            { type: "category", gridIndex: 1, data: tLabels, axisLabel: { show: false }, axisLine: { lineStyle: { color: splitClr } } }
          ],
          yAxis: [
            { scale: true, splitLine: { lineStyle: { color: splitClr } }, axisLabel: { color: axClr, fontSize: 9 } },
            { gridIndex: 1, splitNumber: 2, splitLine: { show: false }, axisLabel: { show: false } }
          ],
          series: [
            { name: "分时价", type: "line", data: pVals, showSymbol: false, lineStyle: { width: 1.6, color: "#38bdf8" }, areaStyle: { color: "rgba(56,189,248,0.12)" }, markLine: prevC > 0 ? { symbol: "none", silent: true, data: [{ yAxis: prevC, lineStyle: { color: "#94a3b8", type: "dashed" }, label: { formatter: `昨收 ${prevC.toFixed(2)}`, fontSize: 9, color: axClr } }] } : undefined },
            { name: "均价线", type: "line", data: avgVals, showSymbol: false, lineStyle: { width: 1.3, color: "#fbbf24" } },
            { name: "分时量", type: "bar", xAxisIndex: 1, yAxisIndex: 1, data: vVals }
          ]
        });
      } else if (fsDom) {
        fsDom.innerHTML = `<div style="height:100%;display:flex;align-items:center;justify-content:center;font-size:11px;color:var(--txt-3);">当前暂未拉到分时数据（点右上「进完整详情舱」可切换）</div>`;
      }

      // 3) 300日筹码峰图
      const cyqDom = document.getElementById("xs401ChartCyq");
      if (cyqDom && bars.length) {
        const curPx = Number(item.C || bars[bars.length - 1].close || 0);
        const cyq = _buildSimpleCyqFromBars(bars, curPx);
        if (cyq.prices.length) {
          const barData = cyq.bins.map((v, i) => ({
            value: v,
            itemStyle: { color: cyq.prices[i] <= curPx ? "rgba(255,77,90,0.80)" : "rgba(56,189,248,0.72)" }
          }));
          let curIdx = 0, bestD = 1e9;
          cyq.prices.forEach((p, i) => { const d = Math.abs(p - curPx); if (d < bestD) { bestD = d; curIdx = i; } });
          const ml = [{ yAxis: curIdx, lineStyle: { color: "#fbbf24", width: 1.6 }, label: { formatter: `现 ${curPx.toFixed(2)}`, color: "#fde68a", fontSize: 10 } }];
          if (item.res1 > 0) {
            let rIdx = 0, bd2 = 1e9;
            cyq.prices.forEach((p, i) => { const d = Math.abs(p - item.res1); if (d < bd2) { bd2 = d; rIdx = i; } });
            ml.push({ yAxis: rIdx, lineStyle: { color: "#f97316", type: "dashed", width: 1.4 }, label: { formatter: `压 ${item.res1}`, color: "#fdba74", fontSize: 10 } });
          }
          const chCyq = echarts.init(cyqDom);
          XS401.charts.cyq = chCyq;
          chCyq.setOption({
            animation: false,
            tooltip: { trigger: "axis", axisPointer: { type: "shadow" }, formatter: (ps) => ps && ps[0] ? `价位 ${cyq.prices[ps[0].dataIndex]} 元<br/>筹码占比 ${ps[0].value}%` : "" },
            grid: { left: 46, right: 14, top: 14, bottom: 18 },
            xAxis: { type: "value", splitLine: { lineStyle: { color: splitClr } }, axisLabel: { color: axClr, fontSize: 9, formatter: "{value}%" } },
            yAxis: { type: "category", data: cyq.prices.map((p) => p.toFixed(2)), axisLabel: { color: axClr, fontSize: 9, interval: 7 }, axisLine: { lineStyle: { color: splitClr } } },
            series: [{ name: "筹码分布", type: "bar", barWidth: "86%", data: barData, markLine: { symbol: "none", silent: true, data: ml } }]
          });
        }
      } else if (cyqDom) {
        cyqDom.innerHTML = `<div style="height:100%;display:flex;align-items:center;justify-content:center;font-size:11px;color:var(--txt-3);">暂未拉到筹码峰数据</div>`;
      }
      requestAnimationFrame(() => {
        ["dk", "fs", "cyq"].forEach((k) => { if (XS401.charts[k]) { try { XS401.charts[k].resize(); } catch (_) {} } });
      });
    } catch (_) {
      XS401.chartLoading = false;
    }
  }

  function _renderTriStageHtml() {
    if (!XS401.focusCode) return "";
    const it = XS401.primeItems.find((x) => x.code === XS401.focusCode) || XS401.items.find((x) => x.code === XS401.focusCode) || XS401.nearItems.find((x) => x.code === XS401.focusCode);
    if (!it) return "";
    const chgCls = it.chg >= 0 ? "up" : "dn";
    return `<div class="xs401-tri-stage" id="xs401TriChartStage">
      <div class="xs401-tri-hd">
        <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;">
          <span style="font-size:14px;font-weight:900;color:var(--txt-1);">${_esc(it.name)}</span>
          <span style="font-size:11px;color:var(--txt-3);">${it.code} · ${_esc(it.ind)}</span>
          <b class="${chgCls}" style="font-size:13px;">${it.C.toFixed(2)} (${it.chg >= 0 ? "+" : ""}${it.chg.toFixed(2)}%)</b>
          <span class="xs401-pill gold">融合 ${it.fusedScore}分</span>
          <span class="xs401-pill blue">蓄势13: ${it.xs13Raw.toFixed(1)}</span>
          <span class="xs401-pill ${it.verdictCls}">${_esc(it.verdict)}</span>
        </div>
        <div style="display:flex;align-items:center;gap:5px;flex-wrap:wrap;">
          <button type="button" class="pill-btn" onclick="openBrokerAppWithCodeV50(event,'${it.code}','ths')" style="color:#fda4af;border-color:rgba(244,63,94,0.45);">📈同花顺</button>
          <button type="button" class="pill-btn" onclick="openBrokerAppWithCodeV50(event,'${it.code}','tdx')" style="color:#86efac;border-color:rgba(34,197,94,0.45);">💹通达信</button>
          <button type="button" class="pill-btn" onclick="pinCodeToOpenFundMonitorV586(event,'${it.code}','🎯尾盘狙击')" style="color:#7dd3fc;border-color:rgba(56,189,248,0.5);">➕盯资金</button>
          <button type="button" class="pill-btn gold-act" onclick="selectFocusStockV49('${it.code}',true)">进完整详情舱 ›</button>
          <button type="button" class="pill-btn" onclick="closeXushi401TriChartsV5839()">✕收起三图</button>
        </div>
      </div>
      <div class="xs401-tri-grid">
        <div class="xs401-ch-box">
          <div class="xs401-ch-ttl"><span>🕯️ 前复权日K（黄MA20 · 青EMA10 · 紫EMA112）</span><span style="font-size:10px;color:var(--txt-3);">压${it.res1 || "--"} / 撑${it.sup1 || "--"}</span></div>
          <div id="xs401ChartDk" class="xs401-ch-dom">${XS401.chartLoading ? "⏳加载日K中…" : ""}</div>
        </div>
        <div class="xs401-ch-box">
          <div class="xs401-ch-ttl"><span>⚡ 实时分时（蓝现价 · 黄均价VWAP）</span><span style="font-size:10px;color:var(--txt-3);">${_esc(it.wbLabel)}</span></div>
          <div id="xs401ChartFs" class="xs401-ch-dom">${XS401.chartLoading ? "⏳加载分时中…" : ""}</div>
        </div>
        <div class="xs401-ch-box">
          <div class="xs401-ch-ttl"><span>📊 筹码峰分布（红获利 · 蓝套牢）</span><span style="font-size:10px;color:var(--txt-3);">近套${it.ov05}% · 底垫${it.sup08}% · Db${it.dBrk}天</span></div>
          <div id="xs401ChartCyq" class="xs401-ch-dom">${XS401.chartLoading ? "⏳计算筹码中…" : ""}</div>
        </div>
      </div>
    </div>`;
  }

  function _renderCardHtml(it, idx) {
    const chgCls = it.chg >= 0 ? "up" : "dn";
    const selCls = XS401.focusCode === it.code ? "sel" : "";
    const blkCls = it.blocked ? "blocked" : "";
    const inStar = Boolean(typeof V49 === "object" && V49.starSet && V49.starSet.has(it.code));
    const rk = String(idx + 1).padStart(2, "0");
    const missHtml = it.prioTier > 0
      ? `<span class="xs401-pill gold">${_esc(it.prioBadge)} · 次日挂${_esc(it.sellTarget)}</span>`
      : (it.isNear && it.failed.length
          ? `<span class="xs401-pill warn">差1项: ${_esc(it.failed[0])}</span>`
          : `<span class="xs401-pill good">✅ 18条全过</span>`);
    return `<div class="xs401-card ${selCls} ${blkCls}" onclick="openXushi401TriChartsV5839('${it.code}')">
      <div class="xs401-c-top">
        <div style="min-width:0;display:flex;align-items:baseline;flex-wrap:wrap;">
          <span style="font-size:11px;font-weight:900;color:var(--gold);margin-right:5px;">#${rk}</span>
          <span class="xs401-c-nm">${_esc(it.name)}</span>
          <span class="xs401-c-cd">${it.code} · ${_esc(it.ind.slice(0, 5))}</span>
        </div>
        <div style="display:flex;align-items:center;gap:6px;white-space:nowrap;">
          <span style="font-size:12.5px;font-weight:900;color:var(--txt-1);">${it.C.toFixed(2)}</span>
          <span class="${chgCls}" style="font-size:12.5px;font-weight:900;">${it.chg >= 0 ? "+" : ""}${it.chg.toFixed(2)}%</span>
        </div>
      </div>
      <div class="xs401-c-badges">
        ${missHtml}
        <span class="xs401-pill gold">🏆融合 ${it.fusedScore}分</span>
        <span class="xs401-pill blue">📐蓄势13: ${it.xs13Raw.toFixed(1)}</span>
        <span class="xs401-pill ${it.ov05 <= 8 ? "good" : (it.ov05 >= 20 ? "bad" : "")}">近套${it.ov05}%</span>
        <span class="xs401-pill ${it.sup08 >= 20 ? "good" : ""}">底垫${it.sup08}%</span>
        <span class="xs401-pill ${it.liveDistRes1 >= 10 ? "gold" : (it.liveDistRes1 < 3 ? "bad" : "blue")}">距压${it.liveDistRes1 >= 0 ? "+" : ""}${it.liveDistRes1.toFixed(1)}%</span>
        <span class="xs401-pill ${it.wbTag === "HEAVY" ? "bad" : (it.wbTag === "LIGHT" || it.wbTag === "EAT" ? "good" : "")}">${_esc(it.wbLabel)}</span>
      </div>
      <div class="xs401-score-row">
        <div>蓄势13<b>${it.scXs13}/40</b></div>
        <div>筹码<b>${it.scChip}/25</b></div>
        <div>压力空间<b>${it.scSpace}/20</b></div>
        <div>五档墙<b>${it.scWall}/15</b></div>
      </div>
      <div style="font-size:10.8px;font-weight:800;padding:4px 7px;border-radius:7px;background:var(--inset);color:${it.verdictCls === "bad" ? "#fca5a5" : (it.verdictCls === "gold" ? "#fde68a" : (it.verdictCls === "warn" ? "#fdba74" : "#6ee7b7"))};">
        ${_esc(it.verdict)} · 首压 ${it.res1 > 0 ? it.res1.toFixed(2) : "--"} / 底撑 ${it.sup1 > 0 ? it.sup1.toFixed(2) : "--"} / 市值${it.mv ? it.mv.toFixed(0) + "亿" : "--"}
      </div>
      <div class="xs401-acts" onclick="event.stopPropagation()">
        <button type="button" class="pill-btn gold-act" onclick="openXushi401TriChartsV5839('${it.code}')">📈三图精看</button>
        <button type="button" class="pill-btn" onclick="openBrokerAppWithCodeV50(event,'${it.code}','ths')" style="color:#fda4af;border-color:rgba(244,63,94,0.45);">同花顺</button>
        <button type="button" class="pill-btn" onclick="openBrokerAppWithCodeV50(event,'${it.code}','tdx')" style="color:#86efac;border-color:rgba(34,197,94,0.45);">通达信</button>
        <button type="button" class="pill-btn" onclick="openPaperTradeModalV5831(event,'${it.code}','${_esc(it.name)}',${it.C},'🎯尾盘狙击')" style="color:#fde68a;">🎮模拟</button>
        <button type="button" class="pill-btn" onclick="pinCodeToOpenFundMonitorV586(event,'${it.code}','🎯尾盘狙击')" style="color:#7dd3fc;">➕盯资金</button>
        <button type="button" class="pill-btn" onclick="toggleStarFromCardV50(event,'${it.code}')">${inStar ? "⭐已选" : "⭐自选"}</button>
        <span onclick="selectFocusStockV49('${it.code}',true)" style="margin-left:auto;font-size:10.5px;color:var(--txt-3);font-weight:800;cursor:pointer;">详情 ›</span>
      </div>
    </div>`;
  }

  function renderXushi401SubBarV5839() {
    return `<span class="sub-lbl" style="color:#fde68a;font-weight:900;">[🎯 尾盘黄金狙击 · P1买红真空大中盘 → P2~P4买绿低吸 · 次日高抛精选 + 三图同框]</span>
      <button type="button" class="pill-btn gold-act" onclick="runXushi401LiveScreenV5839(true)" style="margin-left:auto;">${XS401.scanning ? "⏳实时扫描中…" : "⚡ 一键尾盘狙击"}</button>`;
  }

  function renderXushi401WorkspaceV5839() {
    _ensureStyles();
    const listEl = document.getElementById("leftPoolList");
    const titleEl = document.getElementById("leftPoolTitle");
    if (!listEl) return;
    if (!isXushi401TailWindowOpenV5839()) {
      _clearCacheAndState();
      if (titleEl) titleEl.textContent = "🎯 尾盘黄金狙击（非尾盘时段已休眠）";
      listEl.innerHTML = `<div style="grid-column:1/-1;padding:24px 12px;text-align:center;border-radius:11px;background:var(--inset);border:1px dashed var(--border);color:var(--txt-2);font-size:12px;line-height:1.75;">🕒 尾盘选股仅在交易日 <b>14:30～15:00</b> 开放展示，当前已过尾盘窗口或为非交易日，已自动清空过期尾盘缓存。</div>`;
      return;
    }
    if (!XS401.items.length && !XS401.scanTime) _restoreCache();
    const sortedPrimes = _getSortedItems(XS401.primeItems).slice(0, ELITE_MAX_CNT);
    const rawTop5 = (XS401.items || []).filter((x) => !x.blocked).sort((a, b) => (b.xs13Raw - a.xs13Raw) || (b.fusedScore - a.fusedScore)).slice(0, RAW_TOP_CNT);
    const shownList = XS401.viewMode === "RAW" ? rawTop5 : sortedPrimes;
    if (titleEl) titleEl.textContent = `🎯 尾盘黄金狙击 (${sortedPrimes.length}只必买 / 原版Top${rawTop5.length})`;

    const statusTxt = XS401.scanTime
      ? `${XS401.modeLabel} · 已扫 ${XS401.scannedCnt} 种子 · ${XS401.scanTime} · 精品必买 ${sortedPrimes.length}/${ELITE_MAX_CNT} 只（已自动入捕捉台账）`
      : "点击右侧「⚡一键尾盘狙击」，每日严选最多 5 只精品必买（P1买红真空大中盘 → P2~P4买绿低吸）+ 原版蓄势分Top5";

    const secTitle = XS401.viewMode === "RAW"
      ? `📋 原版形态 · 蓄势分前 5 名（高亮精选 · ${shownList.length}只）`
      : `🎯 尾盘精品必买（最多${ELITE_MAX_CNT}只 · P1买红 / P2~P4买绿 · 自动踢灰卡死墙 · ${shownList.length}只）`;

    const hitsHtml = shownList.length
      ? `<div class="xs401-sec-hd"><span>${secTitle}</span><span style="font-size:10.5px;color:var(--txt-3);">点击任意卡片展开三图 · 已自动记入「📒捕捉记录」</span></div>
         <div class="xs401-grid">${shownList.map((it, i) => _renderCardHtml(it, i)).join("")}</div>`
      : `<div style="padding:24px 12px;text-align:center;border-radius:11px;background:var(--inset);border:1px dashed var(--border);color:var(--txt-2);font-size:12px;line-height:1.75;">
          ${XS401.scanning ? "⏳ 正在并发拉取全主板尾盘狙击种子实时盘口与五档卖墙…" : (XS401.scanTime ? "当前时刻暂无满足严苛精品条件的标的（宁缺毋滥，不买杂毛；可切换「原版Top5」查看前5）" : "尚未运行今日实时扫描，点击上方「⚡ 一键尾盘狙击」即可秒出结果")}
        </div>`;

    listEl.innerHTML = `<div class="xs401-wrap num">
      <div class="xs401-hero">
        <div class="xs401-hero-top">
          <div class="xs401-title">🎯 尾盘黄金狙击 · 次日高抛精品</div>
          <div class="xs401-bar">
            <button type="button" class="xs401-btn-run" ${XS401.scanning ? "disabled" : ""} onclick="runXushi401LiveScreenV5839(true)">${XS401.scanning ? "⏳ 正在实时扫描…" : "⚡ 一键尾盘狙击"}</button>
            <div class="xs401-seg">
              <button type="button" class="${XS401.viewMode === "PRIME" ? "on" : ""}" onclick="setXushi401ViewModeV5839('PRIME')">🎯精品必买(${sortedPrimes.length})</button>
              <button type="button" class="${XS401.viewMode === "RAW" ? "on" : ""}" onclick="setXushi401ViewModeV5839('RAW')">📋原版Top5(${rawTop5.length})</button>
            </div>
            <button type="button" class="pill-btn" onclick="openDynPickLogModalV5831()" style="border-color:rgba(248,207,92,0.62);color:#fde68a;">📒 捕捉记录</button>
          </div>
        </div>
        <div class="xs401-sub">${_esc(statusTxt)}<br/>买红/买绿纪律：<b>🥇P1真空大中盘</b>(买红+真实距压≥10%+近套≤8%+市值≥100亿) → <b>🥈P2趋势微跌吃货</b>(买绿+MA20向上+距压≥6%+吃货) → <b>🥉P3小实体放量洗盘</b>(买绿+近套≤5%+量比≥1.5) → <b>4️⃣P4高分微跌</b>(买绿+≥70分)。</div>
      </div>
      ${_renderTriStageHtml()}
      ${hitsHtml}
    </div>`;

    if (!XS401.scanTime && !XS401.scanning) {
      setTimeout(() => {
        if (typeof V49 === "object" && V49.masterPool === "XUSHI_401" && !XS401.scanTime && !XS401.scanning) {
          runXushi401LiveScreenV5839(false);
        }
      }, 180);
    }
  }

  window.loadXushi401BaseV5839 = loadXushi401BaseV5839;
  window.runXushi401LiveScreenV5839 = runXushi401LiveScreenV5839;
  window.isXushi401TailWindowOpenV5839 = isXushi401TailWindowOpenV5839;
  window.getXushi401HitCountV5839 = getXushi401HitCountV5839;
  window.setXushi401SortV5839 = setXushi401SortV5839;
  window.setXushi401ViewModeV5839 = setXushi401ViewModeV5839;
  window.toggleXushi401HideBlockedV5839 = toggleXushi401HideBlockedV5839;
  window.openXushi401TriChartsV5839 = openXushi401TriChartsV5839;
  window.closeXushi401TriChartsV5839 = closeXushi401TriChartsV5839;
  window.renderXushi401SubBarV5839 = renderXushi401SubBarV5839;
  window.renderXushi401WorkspaceV5839 = renderXushi401WorkspaceV5839;
})();
