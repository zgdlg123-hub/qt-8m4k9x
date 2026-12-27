#!/usr/bin/env python3
"""
V56.1 Gemini 实时个股新闻公告排雷 × 硬催化智析引擎 (gemini_news_intel.py)
- 纯 Python 标准库实现（零额外 pip 依赖，watch_dashboard / auction_brief / daily_review 均可直调）
- 第一层：并发抓取每只备战股/持仓股的【东财官方公告(近21天+近120天重大风险公告) + 近30天高危/催化公告正文摘要 + 东财个股新闻 + 财联社/东财7x24电报 + 当日大盘/主线涨停梯队】
- 第二层：分级联网调用 Gemini Interactions API（高优持仓/主攻/高危/盲区股优先走 Google Search 联网且不混用 JSON schema，常规股走无 Search + 严格 JSON schema，内置 429/503 退避重试与多模型降级）
- 铁律：绝不擅自删除任何高胜率量化选股池标的；仅输出 4 档分级研判（🔴硬黑天鹅 / 🟡警惕偏空 / ⚪无重大消息 / 🔥硬催化）
  挂牌展示于网页卡片、详情页与微信战报，辅助避雷且不漏大肉。
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

INTEL_VERSION = "V56.1"
INTEL_CACHE_PATH = Path("docs/gemini_news_intel.json")
DEFAULT_MODELS = ("gemini-helium", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-4-hydrogen")
SEARCH_MODELS = ("gemini-helium", "gemini-3.5-flash-lite")
INTERACTIONS_ENDPOINTS = (
    "https://generativelanguage.googleapis.com/v1/interactions",
    "https://generativelanguage.googleapis.com/v1beta/interactions",
)

MAJOR_RISK_ANN_RE = re.compile(
    r"净资产为负|退市|风险提示|立案|调查|ST|\*ST|减持|解禁|亏损|预亏|问询|监管|处罚|违规|质押|冻结|留置|重整|破产|仲裁|诉讼|商誉减值|终止上市"
)
NEGATION_GUARD_RE = re.compile(
    r"不存在|未涉及|不构成|终止减持|取消减持|未收到|辟谣|澄清.*不实|不实传闻|提前终止减持|完成减持|撤销.*风险警示"
)
HARD_SWAN_RE = re.compile(
    r"立案调查|涉嫌违法违规|退市风险警示|终止上市|净资产为负|实控人.*留置|董事长.*留置|破产重整|财务造假|业绩.*大额亏损|预亏"
)
CAUTION_RE = re.compile(
    r"减持计划|拟减持|限售股上市流通|股票交易异常波动|严重异常波动|监管工作函|关注函|问询函|业绩预减|商誉减值|澄清公告"
)
CATALYST_RE = re.compile(
    r"业绩预增|扭亏为盈|重大合同|中标|回购股份|增持计划|战略合作|获得.*订单|涨价|资产注入|并购重组|拟收购|获批|定点通知"
)


def bj_now() -> datetime:
    return datetime.now(timezone.utc) + timedelta(hours=8)


def _norm_code(code: Any) -> str:
    s = re.sub(r"\D", "", str(code or ""))
    return s[-6:] if len(s) >= 6 else s.zfill(6) if s else ""


def _http_get_json(url: str, headers: dict[str, str] | None = None, timeout: float = 5.0) -> Any:
    req = urllib.request.Request(url, headers=headers or {"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", errors="replace").strip()
        if raw.startswith("(") and raw.endswith(")"):
            raw = raw[1:-1]
        return json.loads(raw)


def fetch_announcement_excerpt(art_code: str, max_chars: int = 380) -> str:
    """拉取单篇东财高危/核心公告正文摘要（清洗HTML与空白，提取关键数字段落，超时静默降级）"""
    ac = str(art_code or "").strip()
    if not ac:
        return ""
    url = (
        "https://np-cnotice-stock.eastmoney.com/api/content/ann"
        f"?art_code={urllib.parse.quote(ac)}&client_source=web&page_index=1"
    )
    try:
        data = _http_get_json(
            url,
            headers={"User-Agent": "Mozilla/5.0", "Referer": "https://data.eastmoney.com/"},
            timeout=3.0,
        )
        body = str(((data or {}).get("data") or {}).get("notice_content") or "")
        if not body:
            return ""
        txt = re.sub(r"<[^>]+>", " ", body)
        txt = re.sub(r"&nbsp;|\u3000|\s+", " ", txt).strip()
        return txt[:max_chars]
    except Exception:
        return ""


def fetch_stock_announcements(code: str, max_items: int = 8) -> list[dict[str, str]]:
    """拉取东财个股最新公告（近21天全部 + 近120天重大风险 + 近30天高危/催化公告前2篇正文摘要）"""
    c = _norm_code(code)
    if not c:
        return []
    url = (
        "https://np-anotice-stock.eastmoney.com/api/security/ann"
        f"?sr=-1&page_size=12&page_index=1&ann_type=A&client_source=web&stock_list={c}&f_node=0&s_node=0"
    )
    out: list[dict[str, str]] = []
    now_dt = bj_now().date()
    excerpt_cnt = 0
    try:
        data = _http_get_json(
            url,
            headers={"User-Agent": "Mozilla/5.0", "Referer": "https://data.eastmoney.com/"},
            timeout=5.0,
        )
        arr = ((data or {}).get("data") or {}).get("list") or []
        for it in arr:
            dt_s = str(it.get("notice_date") or "")[:10]
            title = str(it.get("title") or "").strip()
            if not title:
                continue
            age_days = 999
            try:
                age_days = (now_dt - datetime.strptime(dt_s, "%Y-%m-%d").date()).days
            except Exception:
                pass
            is_major_risk = bool(MAJOR_RISK_ANN_RE.search(title))
            is_cat = bool(CATALYST_RE.search(title))
            if age_days <= 21 or (age_days <= 120 and is_major_risk):
                cols = it.get("columns") or []
                col_name = str(cols[0].get("column_name") or "") if cols and isinstance(cols[0], dict) else ""
                rec: dict[str, str] = {
                    "date": dt_s,
                    "title": title[:90],
                    "category": col_name[:24],
                    "age_days": str(age_days),
                }
                art_code = str(it.get("art_code") or "").strip()
                if art_code and excerpt_cnt < 2 and age_days <= 30 and (is_major_risk or is_cat):
                    excerpt = fetch_announcement_excerpt(art_code, max_chars=380)
                    if excerpt:
                        rec["excerpt"] = excerpt
                        excerpt_cnt += 1
                out.append(rec)
            if len(out) >= max_items:
                break
    except Exception:
        pass
    return out


def fetch_stock_news(code: str, name: str = "", max_items: int = 5) -> list[dict[str, str]]:
    """拉取东财个股最新新闻资讯（按股票简称或6位代码强匹配过滤，剔除无关新股/宏观噪音）"""
    c = _norm_code(code)
    if not c:
        return []
    nm_clean = str(name or "").replace("*", "").replace("ST", "").strip()
    if nm_clean == c:
        nm_clean = ""
    param = json.dumps(
        {
            "uid": "",
            "keyword": c,
            "type": ["cmsArticleWebOld"],
            "client": "web",
            "clientType": "web",
            "clientVersion": "curr",
            "param": {
                "cmsArticleWebOld": {
                    "searchScope": "default",
                    "sort": "time",
                    "pageIndex": 1,
                    "pageSize": 12,
                    "preTag": "",
                    "postTag": "",
                }
            },
        },
        ensure_ascii=False,
    )
    url = "https://search-api-web.eastmoney.com/search/jsonp?cb=&param=" + urllib.parse.quote(param)
    out: list[dict[str, str]] = []
    try:
        data = _http_get_json(
            url,
            headers={"User-Agent": "Mozilla/5.0", "Referer": "https://so.eastmoney.com/"},
            timeout=5.0,
        )
        arr = ((data or {}).get("result") or {}).get("cmsArticleWebOld") or []
        for it in arr:
            dt_s = str(it.get("date") or "")[:16]
            title = re.sub(r"<[^>]+>", "", str(it.get("title") or "")).strip()
            media = str(it.get("mediaName") or "").strip()
            if not title:
                continue
            hit_code = c in title
            hit_name = len(nm_clean) >= 2 and nm_clean in title
            if not (hit_code or hit_name):
                continue
            out.append({"date": dt_s, "title": title[:86], "media": media[:18]})
            if len(out) >= max_items:
                break
    except Exception:
        pass
    return out


def fetch_market_telegraphs(max_items: int = 60) -> list[dict[str, str]]:
    """抓取财联社 + 东财 7x24 最新电报"""
    items: list[dict[str, str]] = []
    try:
        d1 = _http_get_json(
            "https://www.cls.cn/nodeapi/updateTelegraphList?app=CailianpressWeb&os=web&rn=35",
            headers={"User-Agent": "Mozilla/5.0", "Referer": "https://www.cls.cn/"},
            timeout=4.0,
        )
        for x in (((d1 or {}).get("data") or {}).get("roll_data")) or []:
            title = str(x.get("title") or "").strip()
            body = str(x.get("content") or x.get("brief") or "").strip()
            txt = (title + " " + body).strip()
            if txt:
                items.append({"src": "财联社", "title": (title or body[:42])[:72], "text": txt[:260]})
    except Exception:
        pass
    try:
        d2 = _http_get_json(
            "https://np-listapi.eastmoney.com/comm/web/getNewsByColumns"
            "?client=web&biz=web_news_col&column=350&order=1&needInteractData=0&page_index=1&page_size=35",
            headers={"User-Agent": "Mozilla/5.0", "Referer": "https://kuaixun.eastmoney.com/"},
            timeout=4.0,
        )
        for x in (((d2 or {}).get("data") or {}).get("list")) or []:
            title = str(x.get("title") or "").strip()
            body = str(x.get("summary") or "").strip()
            txt = (title + " " + body).strip()
            if txt:
                items.append({"src": "东财7x24", "title": (title or body[:42])[:72], "text": txt[:260]})
    except Exception:
        pass
    return items[:max_items]


def extract_market_theme_context(state_obj: dict[str, Any] | None = None) -> dict[str, Any]:
    """从 state_obj 或 docs/data.json 提取当日大盘广度与主线涨停梯队，供 Gemini 精准定标真主线/分支/杂毛"""
    src = state_obj if isinstance(state_obj, dict) else None
    if src is None:
        dp = Path("docs/data.json")
        if dp.exists():
            try:
                raw = json.loads(dp.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    src = raw
            except Exception:
                src = None
    if not isinstance(src, dict):
        return {}

    mb = src.get("market_breadth") if isinstance(src.get("market_breadth"), dict) else {}
    e3 = src.get("e3_emotion_gate") if isinstance(src.get("e3_emotion_gate"), dict) else {}
    v525 = src.get("v525_s_tier_summary") if isinstance(src.get("v525_s_tier_summary"), dict) else {}

    sec_zt_raw = src.get("sector_zt_map") if isinstance(src.get("sector_zt_map"), dict) else {}
    if not sec_zt_raw and isinstance(mb.get("sector_zt_map"), dict):
        sec_zt_raw = mb.get("sector_zt_map") or {}
    sec_zt_map: dict[str, int] = {}
    for k, v in sec_zt_raw.items():
        ks = str(k or "").strip()
        if not ks:
            continue
        try:
            iv = int(v)
        except Exception:
            continue
        if iv > 0:
            sec_zt_map[ks] = iv

    if not sec_zt_map and isinstance(v525.get("hot_sectors_ge4"), list):
        for hs in v525.get("hot_sectors_ge4") or []:
            if isinstance(hs, dict) and hs.get("name"):
                try:
                    sec_zt_map[str(hs["name"]).strip()] = int(hs.get("zt_cnt") or 0)
                except Exception:
                    pass

    hot_sectors = [
        {"industry": k, "zt_cnt": v}
        for k, v in sorted(sec_zt_map.items(), key=lambda x: (-x[1], x[0]))[:8]
    ]
    return {
        "trade_date": str(src.get("trade_date") or "")[:10],
        "up_ratio": mb.get("up_ratio", e3.get("up_ratio")),
        "zt_cnt": mb.get("zt_cnt", e3.get("zt_cnt")),
        "dt_cnt": mb.get("dt_cnt", e3.get("dt_cnt")),
        "e3_regime": str(e3.get("regime") or ""),
        "hot_sectors": hot_sectors,
        "sector_zt_map": sec_zt_map,
    }


def _lookup_sector_zt_cnt(ind: str, sec_zt_map: dict[str, int]) -> int:
    s = str(ind or "").strip()
    if not s or not sec_zt_map:
        return 0
    if s in sec_zt_map:
        return int(sec_zt_map[s])
    for k, v in sec_zt_map.items():
        if k and (k in s or s in k):
            return int(v)
    return 0


def _collect_local_risk_facts(code: str, stock: dict[str, Any] | None = None) -> dict[str, Any]:
    """交叉读取龙虎榜/解禁/可转债风险事实（优先取 stock 透出字段 + 可选本地缓存，缺失不报错）"""
    facts: dict[str, Any] = {}
    if isinstance(stock, dict):
        for k in ("lhb_mine", "lhb_net_sell", "lhb_tag", "unlock_30d", "unlock_days", "unlock_ratio", "cb_risk", "cb_flag", "has_cb"):
            v = stock.get(k)
            if v not in (None, "", False, 0, 0.0):
                facts[k] = v
    c = _norm_code(code)
    if not c:
        return facts
    for fp in (Path("docs/risk_facts.json"), Path("docs/lhb_mines_latest.json")):
        if fp.exists():
            try:
                obj = json.loads(fp.read_text(encoding="utf-8"))
                hit = obj.get(c) if isinstance(obj, dict) else None
                if isinstance(hit, dict):
                    for k, v in hit.items():
                        if v not in (None, "", False) and k not in facts:
                            facts[k] = v
                elif hit:
                    facts[fp.stem] = str(hit)[:48]
            except Exception:
                pass
    return facts


def fetch_stock_news_bundle(
    stock: dict[str, Any],
    telegraphs: list[dict[str, str]],
    sec_zt_map: dict[str, int] | None = None,
) -> dict[str, Any]:
    """为单只股票聚合近端官方公告(含高危正文摘要) + 个股新闻 + 强匹配电报 + 风险事实 + 板块涨停数"""
    code = _norm_code(stock.get("code"))
    name = str(stock.get("name") or code).strip()
    ind = str(stock.get("ind") or stock.get("real_industry") or stock.get("hy_name") or "").strip()
    anns = fetch_stock_announcements(code, max_items=8)
    news = fetch_stock_news(code, name, max_items=5)

    nm_clean = name.replace("*", "").replace("ST", "").strip()
    if nm_clean == code:
        nm_clean = ""
    tele_hits: list[dict[str, str]] = []
    for it in telegraphs:
        txt = it.get("text") or ""
        if (code and code in txt) or (len(nm_clean) >= 2 and nm_clean in txt):
            tele_hits.append({"src": it.get("src", "电报"), "title": it.get("title", "")[:72]})
            if len(tele_hits) >= 4:
                break

    risk_facts = _collect_local_risk_facts(code, stock)
    sec_zt_cnt = stock.get("sector_zt_cnt")
    if sec_zt_cnt is None and sec_zt_map:
        sec_zt_cnt = _lookup_sector_zt_cnt(ind, sec_zt_map)

    return {
        "code": code,
        "name": name,
        "ind": ind,
        "sector_zt_cnt": int(sec_zt_cnt or 0),
        "pools": stock.get("pools") or [],
        "price": stock.get("price", 0),
        "buy_band": stock.get("buy_band", ""),
        "d_break": stock.get("d_break", 0),
        "is_gray": bool(stock.get("is_gray", False)),
        "gray_reason": str(stock.get("gray_reason") or ""),
        "risk_facts": risk_facts,
        "announcements": anns,
        "news": news,
        "telegraphs": tele_hits,
    }


def _needs_live_search(bundle: dict[str, Any]) -> bool:
    """分级联网路由：持仓股 / 非灰显主攻股 / 命中高危或催化线索 / 无公告信息盲区股优先走 Google Search"""
    pools = [str(p) for p in (bundle.get("pools") or [])]
    if any(k in p for p in pools for k in ("持仓", "T1", "T2", "主战", "首选", "主力")):
        return True
    if not bool(bundle.get("is_gray", False)):
        return True
    anns = bundle.get("announcements") or []
    news = bundle.get("news") or []
    if not anns and not news:
        return True
    for a in anns[:5]:
        title = str(a.get("title") or "")
        try:
            age = int(a.get("age_days") or 99)
        except Exception:
            age = 99
        if age <= 14 and (MAJOR_RISK_ANN_RE.search(title) or CAUTION_RE.search(title) or CATALYST_RE.search(title)):
            return True
    if bundle.get("risk_facts"):
        return True
    return False


def rule_fallback_verdict(bundle: dict[str, Any]) -> dict[str, Any]:
    """无 API Key 或接口异常时的本地语义兜底研判（含否定词豁免）"""
    code = bundle["code"]
    anns = bundle.get("announcements") or []
    news = bundle.get("news") or []
    teles = bundle.get("telegraphs") or []
    risks: list[str] = []
    catalysts: list[str] = []
    verdict = "NEUTRAL"

    for a in anns:
        t = a.get("title") or ""
        dt = a.get("date") or ""
        if NEGATION_GUARD_RE.search(t):
            continue
        if HARD_SWAN_RE.search(t):
            verdict = "RED_BLACK_SWAN"
            risks.insert(0, f"{dt} {t[:34]}")
        elif CAUTION_RE.search(t):
            if verdict != "RED_BLACK_SWAN":
                verdict = "YELLOW_CAUTION"
            risks.append(f"{dt} {t[:34]}")
        elif CATALYST_RE.search(t):
            catalysts.append(f"{dt} {t[:34]}")

    for n in news[:3]:
        t = n.get("title") or ""
        dt = (n.get("date") or "")[:10]
        if NEGATION_GUARD_RE.search(t):
            continue
        if HARD_SWAN_RE.search(t) and verdict != "RED_BLACK_SWAN":
            verdict = "RED_BLACK_SWAN"
            risks.append(f"{dt} {t[:32]}")
        elif CATALYST_RE.search(t):
            catalysts.append(f"{dt} {t[:32]}")

    if verdict == "NEUTRAL" and catalysts:
        verdict = "GOLD_CATALYST"

    if verdict == "RED_BLACK_SWAN":
        badge = "🔴公告硬雷警惕"
        summary = f"近端公告命中高危项：{risks[0][:36]}" if risks else "触发硬黑天鹅风控项，建议严控风险"
        hint = "硬雷建议放弃开仓；如已持仓，优先反抽离场避险"
    elif verdict == "YELLOW_CAUTION":
        badge = "🟡异动/事件警惕"
        summary = f"需留意：{risks[0][:38]}" if risks else "存在短期扰动公告，结合竞价承接再定"
        hint = "不删票；09:25 需强势入带且无核按钮才考虑轻仓"
    elif verdict == "GOLD_CATALYST":
        badge = "🔥资讯催化参考"
        summary = f"利好线索：{catalysts[0][:38]}"
        hint = "按量化买带正常执行，卖半后余半可多拿格局"
    else:
        badge = "⚪近期无重大雷"
        cnt_a = len(anns)
        cnt_n = len(news) + len(teles)
        summary = f"已核查近端{cnt_a}条公告/{cnt_n}条资讯，未见实质硬黑天鹅"
        hint = "纯技术/筹码博弈，严格按 V56.1 量化买带与防守规则执行"

    szt = int(bundle.get("sector_zt_cnt") or 0)
    theme_core = "真主线" if szt >= 4 else ("分支" if (szt >= 2 or catalysts) else "杂毛")
    catalyst_stage = "新催化" if verdict == "GOLD_CATALYST" else ("见光死预警" if any("异常波动" in r for r in risks) else "无")

    return {
        "code": code,
        "name": bundle.get("name", code),
        "verdict": verdict,
        "badge": badge,
        "theme_core": theme_core,
        "catalyst_stage": catalyst_stage,
        "summary": summary[:64],
        "risks": risks[:2],
        "catalysts": catalysts[:2],
        "action_hint": hint,
        "announcements": [{k: v for k, v in a.items() if k != "excerpt"} for a in anns[:5]],
        "news": news[:4],
        "source_mode": "rule_fallback",
        "search_grounded": False,
        "model": "local_rule",
        "analyzed_at": bj_now().strftime("%Y-%m-%d %H:%M"),
    }


def _extract_interaction_text(resp_obj: dict[str, Any]) -> tuple[str, bool]:
    """从 Gemini Interactions API REST 响应提取最终文本以及是否真实触发了 Google Search"""
    steps = resp_obj.get("steps") or []
    grounded = bool(resp_obj.get("grounding_metadata"))
    texts: list[str] = []
    for st in steps:
        if not isinstance(st, dict):
            continue
        st_type = str(st.get("type") or "")
        if st_type in ("google_search_call", "google_search_result") or st.get("grounding_metadata"):
            grounded = True
        if st_type == "model_output":
            for part in (st.get("content") or []):
                if isinstance(part, dict):
                    if part.get("annotations") or part.get("url_citation"):
                        grounded = True
                    if part.get("type") == "text" and part.get("text"):
                        texts.append(str(part["text"]))
    if not texts and resp_obj.get("output_text"):
        texts.append(str(resp_obj["output_text"]))
    return "\n".join(texts).strip(), grounded


def _extract_json_object(raw_txt: str) -> dict[str, Any] | None:
    """稳健提取模型返回的 JSON 对象（兼容 markdown 代码块或 search 模式下的附加文字）"""
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", (raw_txt or "").strip(), flags=re.S)
    try:
        obj = json.loads(cleaned)
        if isinstance(obj, dict):
            return obj
    except Exception:
        pass
    m = re.search(r"\{[\s\S]*\}", cleaned)
    if m:
        try:
            obj = json.loads(m.group(0))
            if isinstance(obj, dict):
                return obj
        except Exception:
            pass
    return None


def _call_gemini_batch(
    bundles: list[dict[str, Any]],
    api_key: str,
    use_search: bool = True,
    market_context: dict[str, Any] | None = None,
) -> tuple[dict[str, dict[str, Any]], str, bool, str]:
    """通过 Gemini Interactions REST API 批量研判一组个股（内置 429/503 退避重试 + 联网/无网分离，返回 map, model, search_grounded, degrade_reason）"""
    if not bundles or not api_key:
        return {}, "", False, "no_api_key" if not api_key else "empty_bundles"

    today_str = bj_now().strftime("%Y-%m-%d %H:%M CST")
    schema = {
        "type": "object",
        "properties": {
            "items": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "code": {"type": "string", "description": "6位A股代码"},
                        "verdict": {
                            "type": "string",
                            "enum": ["RED_BLACK_SWAN", "YELLOW_CAUTION", "NEUTRAL", "GOLD_CATALYST"],
                        },
                        "badge": {"type": "string", "description": "4~10字极简中文标签，带emoji，如🔴净资产为负雷/🟡异动减持警惕/⚪近期无硬雷/🔥业绩大单催化"},
                        "theme_core": {"type": "string", "enum": ["真主线", "分支", "杂毛"], "description": "题材核心度定位"},
                        "catalyst_stage": {"type": "string", "enum": ["新催化", "见光死预警", "无"], "description": "催化阶段判断"},
                        "summary": {"type": "string", "description": "一句话大白话研判(20~56字)，点明核心利好或利空、比例金额及日期"},
                        "risks": {"type": "array", "items": {"type": "string"}, "description": "最多2条具体风险点(含日期与关键比例/金额)，无则空数组"},
                        "catalysts": {"type": "array", "items": {"type": "string"}, "description": "最多2条具体利好/主线催化(含日期)，无则空数组"},
                        "action_hint": {"type": "string", "description": "结合A股超短线纪律的一句话建议(≤28字)"},
                    },
                    "required": ["code", "verdict", "badge", "theme_core", "catalyst_stage", "summary", "risks", "catalysts", "action_hint"],
                },
            }
        },
        "required": ["items"],
    }

    system_inst = (
        "你是资深A股主板超短线风控官与资讯排雷专家，服务于一套6年实证量化选股系统。\n"
        "你的唯一职责是：结合我给你的【当日全市场主线涨停梯队 + 个股公告(含高危公告正文摘要excerpt) + 个股新闻 + 龙虎榜/解禁/可转债风险事实】"
        "以及必要时调用 Google Search 联网核查昨夜今晨突发消息，对每只票做出精准、克制、不瞎夸大、不乱误杀的 4 档研判：\n"
        "1. RED_BLACK_SWAN（🔴硬黑天鹅）：实锤立案调查、退市/*ST风险、净资产为负风险提示(临近年报)、实控人留置、大额亏损暴雷、大股东清仓/大额减持窗口(如≥2%)、财务造假。\n"
        "2. YELLOW_CAUTION（🟡警惕偏空）：股票交易异常波动/严重异动监管、小额减持(<1%)、问询函、解禁临近、龙虎榜大幅净卖、澄清‘尚未形成收入’、短期利空兑现。\n"
        "3. NEUTRAL（⚪无重大消息）：常规股东会/日常关联交易/无实质利好利空，或‘不存在立案/终止减持/完成减持’等否定式利空（严禁把否定句误判为黑天鹅！）。\n"
        "4. GOLD_CATALYST（🔥硬催化/防漏大肉）：业绩超预期预增/扭亏、签署核心大单(请结合excerpt核对金额)、所属行业为当日涨停≥4家主线核心龙头、大股东增持/回购。\n"
        "同时参考当日主线梯队(hot_sectors)与本股 sector_zt_cnt 精准定位 theme_core（真主线/分支/杂毛）与 catalyst_stage（新催化/见光死预警/无）。\n"
        '严格纪律：绝不编造未查证的消息；优先引用公告正文excerpt中的真实比例/金额；只用大白话中文；按输入股票逐只输出完整 JSON（{"items": [...]}）。'
    )

    compact_stocks = []
    for b in bundles:
        item_c: dict[str, Any] = {
            "code": b["code"],
            "name": b["name"],
            "industry": b["ind"],
            "sector_zt_cnt": int(b.get("sector_zt_cnt") or 0),
            "pools": b["pools"],
            "price": b["price"],
            "buy_band": b["buy_band"],
            "announcements": b["announcements"][:6],
            "news": b["news"][:4],
            "telegraphs": b["telegraphs"][:3],
        }
        if b.get("risk_facts"):
            item_c["risk_facts"] = b["risk_facts"]
        compact_stocks.append(item_c)

    mkt_brief = {}
    if isinstance(market_context, dict) and market_context:
        mkt_brief = {
            "trade_date": market_context.get("trade_date", ""),
            "up_ratio": market_context.get("up_ratio"),
            "zt_cnt": market_context.get("zt_cnt"),
            "dt_cnt": market_context.get("dt_cnt"),
            "e3_regime": market_context.get("e3_regime", ""),
            "hot_sectors": (market_context.get("hot_sectors") or [])[:8],
        }

    payload_input = {
        "market_context": mkt_brief,
        "stocks": compact_stocks,
    }
    user_prompt = (
        f"当前北京时间：{today_str}。\n"
        "请结合当日大盘主线梯队(market_context)与每只股票的最新公告(含高危正文excerpt)/新闻/电报，逐只做实时排雷与硬催化研判"
        + (
            "（如需核查近48小时突发公告/重磅新闻请调用 Google Search 联网检索）。\n"
            if use_search
            else "（请直接基于以下全量公告摘要与主线梯队做精准语义研判）。\n"
        )
        + '仅输出合法 JSON 对象，格式：{"items":[{"code":"6位代码","verdict":"RED_BLACK_SWAN|YELLOW_CAUTION|NEUTRAL|GOLD_CATALYST","badge":"带emoji短标签","theme_core":"真主线|分支|杂毛","catalyst_stage":"新催化|见光死预警|无","summary":"20-56字研判","risks":[],"catalysts":[],"action_hint":"≤28字建议"}]}。\n'
        + json.dumps(payload_input, ensure_ascii=False)
    )

    degrade_reasons: list[str] = []
    attempts: list[tuple[str, str, bool, str]] = []
    if use_search:
        for sm in SEARCH_MODELS:
            attempts.append((INTERACTIONS_ENDPOINTS[0], sm, True, "minimal"))
    for m in DEFAULT_MODELS:
        attempts.append((INTERACTIONS_ENDPOINTS[0], m, False, "minimal"))

    auth_failed = False
    for endpoint, model_name, with_search, think_lv in attempts:
        if auth_failed:
            break
        body: dict[str, Any] = {
            "model": model_name,
            "system_instruction": system_inst,
            "input": user_prompt,
            "store": False,
            "generation_config": {"thinking_level": think_lv},
        }
        if with_search:
            # 铁律：启用 google_search 时严禁混用 response_format.schema，防止 Interactions API 冲突拒收
            body["tools"] = [{"type": "google_search"}]
        else:
            body["response_format"] = {
                "type": "text",
                "mime_type": "application/json",
                "schema": schema,
            }

        encoded_body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        for retry_idx in range(2):
            req = urllib.request.Request(
                endpoint,
                data=encoded_body,
                headers={
                    "Content-Type": "application/json",
                    "x-goog-api-key": api_key,
                },
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=38) as resp:
                    resp_obj = json.loads(resp.read().decode("utf-8", errors="replace"))
                raw_txt, grounded = _extract_interaction_text(resp_obj)
                if not raw_txt:
                    degrade_reasons.append(f"empty_text:{model_name}(search={with_search})")
                    break
                parsed = _extract_json_object(raw_txt)
                items = parsed.get("items") if isinstance(parsed, dict) else None
                if not isinstance(items, list) or not items:
                    degrade_reasons.append(f"invalid_json:{model_name}(search={with_search})")
                    break
                out_map: dict[str, dict[str, Any]] = {}
                for it in items:
                    if not isinstance(it, dict):
                        continue
                    c = _norm_code(it.get("code"))
                    if c:
                        out_map[c] = it
                if out_map:
                    reason = ""
                    if use_search and not grounded:
                        reason = "; ".join(degrade_reasons) if degrade_reasons else f"search_not_invoked:{model_name}"
                    return out_map, model_name, grounded, reason
                break
            except urllib.error.HTTPError as he:
                err_body = ""
                try:
                    err_body = he.read().decode("utf-8", errors="replace")[:200]
                except Exception:
                    pass
                r_msg = f"HTTP_{he.code}:{model_name}(search={with_search}):{err_body[:90]}"
                print(f"[gemini_intel][warn] {r_msg} (try={retry_idx + 1}/2)", flush=True)
                if he.code in (401, 403):
                    degrade_reasons.append(r_msg)
                    auth_failed = True
                    break
                if he.code in (429, 503) and retry_idx == 0:
                    ra = he.headers.get("Retry-After") if he.headers else None
                    wait_s = 2.5
                    if ra:
                        try:
                            wait_s = min(6.0, max(1.5, float(ra)))
                        except Exception:
                            wait_s = 2.5
                    time.sleep(wait_s)
                    continue
                degrade_reasons.append(r_msg)
                break
            except Exception as exc:
                r_msg = f"{type(exc).__name__}:{model_name}(search={with_search}):{str(exc)[:90]}"
                print(f"[gemini_intel][warn] {r_msg} (try={retry_idx + 1}/2)", flush=True)
                if retry_idx == 0:
                    time.sleep(1.5)
                    continue
                degrade_reasons.append(r_msg)
                break

    final_reason = "; ".join(degrade_reasons) if degrade_reasons else "unknown_fallback"
    print(f"[gemini_intel] 批次研判回退本地规则: {final_reason}", flush=True)
    return {}, "", False, final_reason


def load_intel_cache() -> dict[str, Any]:
    if INTEL_CACHE_PATH.exists():
        try:
            d = json.loads(INTEL_CACHE_PATH.read_text(encoding="utf-8"))
            if isinstance(d, dict) and isinstance(d.get("items"), dict):
                return d
        except Exception:
            pass
    return {"version": INTEL_VERSION, "updated_at": "", "model": "", "mode": "init", "items": {}}


def save_intel_cache(cache_obj: dict[str, Any]) -> None:
    try:
        INTEL_CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        INTEL_CACHE_PATH.write_text(json.dumps(cache_obj, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception as exc:
        print(f"[gemini_intel][warn] 保存缓存失败: {exc}", flush=True)


def _is_fresh(item: dict[str, Any], ttl_minutes: int) -> bool:
    if not isinstance(item, dict) or not item.get("analyzed_at"):
        return False
    if item.get("source_mode") != "gemini_api" and os.environ.get("GEMINI_API_KEY", "").strip():
        return False
    try:
        ts = datetime.strptime(str(item["analyzed_at"])[:16], "%Y-%m-%d %H:%M").replace(tzinfo=timezone(timedelta(hours=8)))
        return (bj_now() - ts).total_seconds() < ttl_minutes * 60
    except Exception:
        return False


def analyze_stocks_intel(
    stocks: list[dict[str, Any]],
    force: bool = False,
    ttl_minutes: int = 180,
    use_search: bool = True,
    market_context: dict[str, Any] | None = None,
) -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    """
    核心入口：为一组去重后的备战/持仓股票生成实时公告(含高危正文摘要)+主线上下文 + Gemini 研判结果，并更新 docs/gemini_news_intel.json
    """
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    cache = load_intel_cache()
    cached_items: dict[str, dict[str, Any]] = cache.get("items") or {}
    mkt_ctx = market_context if isinstance(market_context, dict) and market_context else extract_market_theme_context(None)
    sec_zt_map = mkt_ctx.get("sector_zt_map") if isinstance(mkt_ctx.get("sector_zt_map"), dict) else {}

    dedup: dict[str, dict[str, Any]] = {}
    for s in stocks:
        c = _norm_code(s.get("code"))
        if not c:
            continue
        if c not in dedup:
            dedup[c] = dict(s, code=c, pools=list(dict.fromkeys(s.get("pools") or [])))
        else:
            merged_pools = list(dict.fromkeys((dedup[c].get("pools") or []) + (s.get("pools") or [])))
            dedup[c]["pools"] = merged_pools

    target_codes = list(dedup.keys())
    if not target_codes:
        meta = {
            "version": INTEL_VERSION,
            "updated_at": bj_now().strftime("%Y-%m-%d %H:%M"),
            "count": 0,
            "red_cnt": 0,
            "yellow_cnt": 0,
            "gold_cnt": 0,
            "model": cache.get("model") or "",
            "has_api_key": bool(api_key),
        }
        return {}, meta

    result_map: dict[str, dict[str, Any]] = {}
    need_codes: list[str] = []
    for c in target_codes:
        if (not force) and _is_fresh(cached_items.get(c) or {}, ttl_minutes=ttl_minutes):
            result_map[c] = cached_items[c]
        else:
            need_codes.append(c)

    model_used = str(cache.get("model") or "")
    search_grounded_any = False
    degrade_reasons_all: list[str] = []

    if need_codes:
        t0 = time.time()
        telegraphs = fetch_market_telegraphs(max_items=60)
        bundles: list[dict[str, Any]] = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=min(8, max(1, len(need_codes)))) as ex:
            futs = {ex.submit(fetch_stock_news_bundle, dedup[c], telegraphs, sec_zt_map): c for c in need_codes}
            for fut in concurrent.futures.as_completed(futs):
                try:
                    bundles.append(fut.result())
                except Exception:
                    c = futs[fut]
                    bundles.append(
                        {
                            "code": c,
                            "name": dedup[c].get("name", c),
                            "ind": "",
                            "sector_zt_cnt": 0,
                            "pools": [],
                            "price": 0,
                            "buy_band": "",
                            "is_gray": False,
                            "gray_reason": "",
                            "announcements": [],
                            "news": [],
                            "telegraphs": [],
                            "risk_facts": {},
                        }
                    )

        b_map = {b["code"]: b for b in bundles}
        ordered_bundles = [b_map[c] for c in need_codes if c in b_map]

        # 分级联网分流：高优持仓/主攻/高危/盲区股最多前12只走 Google Search（每批6只），其余走无Search高速Schema批
        gemini_out: dict[str, dict[str, Any]] = {}
        code_meta: dict[str, tuple[str, bool]] = {}
        if api_key and ordered_bundles:
            if use_search:
                search_bundles: list[dict[str, Any]] = []
                plain_bundles: list[dict[str, Any]] = []
                for b in ordered_bundles:
                    if _needs_live_search(b) and len(search_bundles) < 12:
                        search_bundles.append(b)
                    else:
                        plain_bundles.append(b)
            else:
                search_bundles = []
                plain_bundles = list(ordered_bundles)

            call_plan: list[tuple[list[dict[str, Any]], bool]] = []
            for i in range(0, len(search_bundles), 6):
                call_plan.append((search_bundles[i : i + 6], True))
            for i in range(0, len(plain_bundles), 14):
                call_plan.append((plain_bundles[i : i + 14], False))

            for idx_call, (ch, want_search) in enumerate(call_plan):
                if idx_call > 0:
                    time.sleep(1.2)
                try:
                    part_map, m_name, grounded, d_reason = _call_gemini_batch(ch, api_key, want_search, market_context=mkt_ctx)
                    for k_c, v_c in part_map.items():
                        gemini_out[k_c] = v_c
                        code_meta[k_c] = (m_name or DEFAULT_MODELS[0], bool(grounded))
                    if m_name:
                        model_used = m_name
                    if grounded:
                        search_grounded_any = True
                    if d_reason:
                        degrade_reasons_all.append(d_reason)
                except Exception as exc:
                    degrade_reasons_all.append(f"batch_exc:{type(exc).__name__}:{str(exc)[:80]}")
                    print(f"[gemini_intel][warn] 批次研判异常: {exc}", flush=True)
        elif not api_key:
            degrade_reasons_all.append("missing_gemini_api_key")

        now_str = bj_now().strftime("%Y-%m-%d %H:%M")
        for b in ordered_bundles:
            c = b["code"]
            g = gemini_out.get(c)
            if isinstance(g, dict) and g.get("verdict") in ("RED_BLACK_SWAN", "YELLOW_CAUTION", "NEUTRAL", "GOLD_CATALYST"):
                tc = str(g.get("theme_core") or "分支")
                if tc not in ("真主线", "分支", "杂毛"):
                    tc = "分支"
                cs = str(g.get("catalyst_stage") or "无")
                if cs not in ("新催化", "见光死预警", "无"):
                    cs = "无"
                m_c, gr_c = code_meta.get(c, (model_used or DEFAULT_MODELS[0], False))
                clean_anns = [{k: v for k, v in a.items() if k != "excerpt"} for a in (b.get("announcements") or [])[:5]]
                rec = {
                    "code": c,
                    "name": b.get("name", c),
                    "verdict": str(g.get("verdict")),
                    "badge": str(g.get("badge") or "⚪AI已体检")[:18],
                    "theme_core": tc,
                    "catalyst_stage": cs,
                    "summary": str(g.get("summary") or "")[:72],
                    "risks": [str(x)[:64] for x in (g.get("risks") or [])[:2]],
                    "catalysts": [str(x)[:64] for x in (g.get("catalysts") or [])[:2]],
                    "action_hint": str(g.get("action_hint") or "")[:44],
                    "announcements": clean_anns,
                    "news": (b.get("news") or [])[:4],
                    "source_mode": "gemini_api",
                    "search_grounded": bool(gr_c),
                    "model": m_c,
                    "analyzed_at": now_str,
                }
            else:
                rec = rule_fallback_verdict(b)
            result_map[c] = rec
            cached_items[c] = rec

        if len(cached_items) > 120:
            sorted_keys = sorted(cached_items.keys(), key=lambda k: str((cached_items.get(k) or {}).get("analyzed_at") or ""), reverse=True)
            cached_items = {k: cached_items[k] for k in sorted_keys[:120]}

        grounded_cnt = sum(1 for v in result_map.values() if isinstance(v, dict) and v.get("search_grounded"))
        cache["version"] = INTEL_VERSION
        cache["updated_at"] = now_str
        cache["model"] = model_used or "local_rule"
        cache["mode"] = "gemini_api" if gemini_out else "rule_fallback"
        cache["search_grounded"] = bool(search_grounded_any or grounded_cnt > 0)
        cache["search_grounded_cnt"] = grounded_cnt
        cache["degrade_reason"] = " | ".join(dict.fromkeys(degrade_reasons_all))[:260]
        cache["market_context"] = {
            "trade_date": mkt_ctx.get("trade_date", ""),
            "up_ratio": mkt_ctx.get("up_ratio"),
            "zt_cnt": mkt_ctx.get("zt_cnt"),
            "dt_cnt": mkt_ctx.get("dt_cnt"),
            "hot_sectors": (mkt_ctx.get("hot_sectors") or [])[:6],
        }
        cache["items"] = cached_items
        save_intel_cache(cache)
        print(
            f"🤖 [{INTEL_VERSION} Gemini资讯排雷] 完成 {len(ordered_bundles)} 只"
            f"（Gemini命中 {len(gemini_out)} 只 · 模型={cache['model']} · 联网={grounded_cnt}/{len(ordered_bundles)}"
            f" · 降级原因={cache['degrade_reason'] or '无'} · 耗时 {time.time() - t0:.1f}s）",
            flush=True,
        )

    red_cnt = sum(1 for v in result_map.values() if v.get("verdict") == "RED_BLACK_SWAN")
    yel_cnt = sum(1 for v in result_map.values() if v.get("verdict") == "YELLOW_CAUTION")
    gld_cnt = sum(1 for v in result_map.values() if v.get("verdict") == "GOLD_CATALYST")
    grounded_cnt_res = sum(1 for v in result_map.values() if isinstance(v, dict) and v.get("search_grounded"))
    meta = {
        "version": INTEL_VERSION,
        "updated_at": cache.get("updated_at") or bj_now().strftime("%Y-%m-%d %H:%M"),
        "count": len(result_map),
        "red_cnt": red_cnt,
        "yellow_cnt": yel_cnt,
        "gold_cnt": gld_cnt,
        "model": model_used or cache.get("model") or "local_rule",
        "search_grounded": bool(grounded_cnt_res > 0 or cache.get("search_grounded", False)),
        "search_grounded_cnt": grounded_cnt_res,
        "degrade_reason": str(cache.get("degrade_reason") or ""),
        "has_api_key": bool(api_key),
    }
    return result_map, meta


def collect_active_stocks_from_state(state_obj: dict[str, Any], holdings_path: str = "holdings.json") -> list[dict[str, Any]]:
    """从 state_obj 全部 9 大池与实盘持仓提取待体检股票列表（去重，上限 24 只）"""
    stocks: list[dict[str, Any]] = []

    def _add(it: dict[str, Any], pool_cn: str):
        c = _norm_code(it.get("code"))
        if not c:
            return
        stocks.append(
            {
                "code": c,
                "name": str(it.get("name") or c),
                "ind": str(it.get("ind") or it.get("real_industry") or it.get("hy_name") or ""),
                "sector_zt_cnt": it.get("sector_zt_cnt"),
                "pools": [pool_cn],
                "price": it.get("price") or it.get("prev_close") or 0,
                "buy_band": str(it.get("buy_band") or ""),
                "d_break": it.get("d_break") or 0,
                "is_gray": bool(it.get("is_gray", False)),
                "gray_reason": str(it.get("gray_reason") or ""),
            }
        )

    try:
        hp = Path(holdings_path)
        if hp.exists():
            hd = json.loads(hp.read_text(encoding="utf-8"))
            if isinstance(hd, list):
                for h in hd:
                    if isinstance(h, dict) and not h.get("sold"):
                        _add(h, "实盘持仓")
            elif isinstance(hd, dict):
                for k, h in hd.items():
                    if isinstance(h, dict) and not h.get("sold"):
                        h2 = dict(h, code=h.get("code") or k)
                        _add(h2, "实盘持仓")
    except Exception:
        pass

    for r in state_obj.get("rows") or []:
        if isinstance(r, dict):
            _add(r, "P2/P3三线")
    for it in state_obj.get("kw_resonance_pool") or []:
        if isinstance(it, dict):
            _add(it, "关键词共振")
    for it in state_obj.get("anti_nuke_longleg_pool") or []:
        if isinstance(it, dict):
            lbl = "低吸大长腿" if it.get("track_key") in ("LL_LONG_LEG", "DW_BOTH") else "急跌反核"
            _add(it, lbl)
    for it in ((state_obj.get("auction_dual_core") or {}).get("items")) or []:
        if isinstance(it, dict):
            _add(it, "竞价双核")
    for it in (state_obj.get("dark_inflow_pool") or [])[:6]:
        if isinstance(it, dict):
            _add(it, "水下暗吸")
    for it in (state_obj.get("shallow_gold_pool") or [])[:6]:
        if isinstance(it, dict):
            _add(it, "浅水低开金矿")

    merged: dict[str, dict[str, Any]] = {}
    for s in stocks:
        c = s["code"]
        if c not in merged:
            if len(merged) >= 24:
                continue
            merged[c] = s
        else:
            merged[c]["pools"] = list(dict.fromkeys(merged[c]["pools"] + s["pools"]))
            if not merged[c].get("ind") and s.get("ind"):
                merged[c]["ind"] = s["ind"]
            if merged[c].get("is_gray") and not s.get("is_gray"):
                merged[c]["is_gray"] = False
    return list(merged.values())


def enrich_state_with_gemini_intel(state_obj: dict[str, Any], force: bool = False, ttl_minutes: int = 180) -> dict[str, Any]:
    """将 Gemini 实时新闻公告排雷结果挂接到 state_obj 的所有池子和顶层字段"""
    if not isinstance(state_obj, dict):
        return state_obj
    try:
        stocks = collect_active_stocks_from_state(state_obj)
        mkt_ctx = extract_market_theme_context(state_obj)
        intel_map, meta = analyze_stocks_intel(stocks, force=force, ttl_minutes=ttl_minutes, market_context=mkt_ctx)
        state_obj["gemini_intel_map"] = intel_map
        state_obj["gemini_intel_meta"] = meta

        for list_key in ("rows", "kw_resonance_pool", "anti_nuke_longleg_pool", "dark_inflow_pool", "shallow_gold_pool"):
            arr = state_obj.get(list_key)
            if isinstance(arr, list):
                for it in arr:
                    if isinstance(it, dict):
                        c = _norm_code(it.get("code"))
                        if c in intel_map:
                            it["gemini_intel"] = intel_map[c]
        ad = state_obj.get("auction_dual_core")
        if isinstance(ad, dict) and isinstance(ad.get("items"), list):
            for it in ad["items"]:
                if isinstance(it, dict):
                    c = _norm_code(it.get("code"))
                    if c in intel_map:
                        it["gemini_intel"] = intel_map[c]
    except Exception as exc:
        print(f"[gemini_intel][warn] enrich_state 跳过: {exc}", flush=True)
    return state_obj


def format_gemini_intel_wechat_md(intel_map: dict[str, dict[str, Any]], codes: list[str] | None = None, max_lines: int = 12) -> str:
    """生成精简高可读的微信战报 Gemini 排雷/催化段落"""
    if not isinstance(intel_map, dict) or not intel_map:
        return ""
    keys = [_norm_code(c) for c in codes] if codes else list(intel_map.keys())
    items = [intel_map[c] for c in dict.fromkeys(keys) if c in intel_map]
    if not items:
        return ""
    order = {"RED_BLACK_SWAN": 0, "GOLD_CATALYST": 1, "YELLOW_CAUTION": 2, "NEUTRAL": 3}
    items.sort(key=lambda x: order.get(str(x.get("verdict")), 9))

    reds = [x for x in items if x.get("verdict") == "RED_BLACK_SWAN"]
    golds = [x for x in items if x.get("verdict") == "GOLD_CATALYST"]
    yels = [x for x in items if x.get("verdict") == "YELLOW_CAUTION"]
    neuts = [x for x in items if x.get("verdict") == "NEUTRAL"]
    grounded_n = sum(1 for x in items if x.get("search_grounded"))

    model_tag = str(items[0].get("model") or "Gemini")
    net_tag = f"·联网{grounded_n}只" if grounded_n > 0 else ""
    lines = [
        f"### 🤖 Gemini 实时公告新闻排雷与催化（{len(items)}只 · 🔴雷{len(reds)} / 🟡警{len(yels)} / 🔥催化{len(golds)} / ⚪无雷{len(neuts)} · `{model_tag}{net_tag}`）"
    ]
    shown = 0
    for it in reds + golds + yels:
        if shown >= max_lines:
            break
        tc = str(it.get("theme_core") or "").strip()
        cs = str(it.get("catalyst_stage") or "").strip()
        meta_tags = "·".join([x for x in (tc, cs if cs and cs != "无" else "") if x])
        tag_str = f"[{meta_tags}] " if meta_tags else ""
        lines.append(
            f"- **{it.get('name', it['code'])}(`{it['code']}`)** {it.get('badge', '')} {tag_str}：{it.get('summary', '')}（👉 {it.get('action_hint', '')}）"
        )
        shown += 1
    if neuts:
        clean_str = "、".join(f"{x.get('name', x['code'])}({x['code']})" for x in neuts[:10])
        lines.append(f"- **⚪ 体检无明显硬雷（{len(neuts)}只）**：{clean_str}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="V56.1 Gemini 实时个股新闻公告排雷引擎")
    parser.add_argument("--force", action="store_true", help="强制忽略缓存重新调用 Gemini 联网分析")
    parser.add_argument("--codes", default="", help="可选：逗号分隔的6位股票代码（默认读取 docs/data.json 全池）")
    parser.add_argument("--write-data", action="store_true", help="将结果回写至 docs/data.json")
    args = parser.parse_args()

    data_path = Path("docs/data.json")
    if args.codes.strip():
        stocks = [{"code": _norm_code(c), "name": _norm_code(c), "ind": "", "pools": ["手动指定"]} for c in args.codes.split(",") if _norm_code(c)]
        mkt_ctx = extract_market_theme_context(None)
        imap, meta = analyze_stocks_intel(stocks, force=args.force, market_context=mkt_ctx)
        print(json.dumps({"meta": meta, "items": imap}, ensure_ascii=False, indent=2))
        return 0

    if not data_path.exists():
        print("[gemini_intel] 找不到 docs/data.json", flush=True)
        return 1

    state_obj = json.loads(data_path.read_text(encoding="utf-8"))
    enrich_state_with_gemini_intel(state_obj, force=args.force)
    if args.write_data:
        data_path.write_text(json.dumps(state_obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(f"✅ 已将 Gemini 资讯排雷写回 {data_path}", flush=True)
    md = format_gemini_intel_wechat_md(state_obj.get("gemini_intel_map") or {})
    if md:
        print("\n" + md, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
