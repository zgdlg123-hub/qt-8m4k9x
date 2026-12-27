#!/usr/bin/env python3
"""
V56.0 Gemini 实时个股新闻公告排雷 × 硬催化智析引擎 (gemini_news_intel.py)
- 纯 Python 标准库实现（零额外 pip 依赖，watch_dashboard / auction_brief / daily_review 均可直调）
- 第一层：并发抓取每只备战股/持仓股的【东财官方公告(近21天+近120天重大风险公告) + 东财个股新闻 + 财联社/东财7x24电报】
- 第二层：调用 Gemini Interactions API（gemini-helium / gemini-4-hydrogen + Google Search 联网搜索 + 严格 JSON 输出）
  进行语义级研判，精准区分「假利空/辟谣澄清」与「真黑天鹅」，并挖掘「硬催化/防漏大肉」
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
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

INTEL_CACHE_PATH = Path("docs/gemini_news_intel.json")
DEFAULT_MODELS = ("gemini-helium", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-4-hydrogen")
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


def fetch_stock_announcements(code: str, max_items: int = 8) -> list[dict[str, str]]:
    """拉取东财个股最新公告（保留近21天全部公告 + 近120天内重大风险提示公告）"""
    c = _norm_code(code)
    if not c:
        return []
    url = (
        "https://np-anotice-stock.eastmoney.com/api/security/ann"
        f"?sr=-1&page_size=12&page_index=1&ann_type=A&client_source=web&stock_list={c}&f_node=0&s_node=0"
    )
    out: list[dict[str, str]] = []
    now_dt = bj_now().date()
    try:
        data = _http_get_json(url, headers={"User-Agent": "Mozilla/5.0", "Referer": "https://data.eastmoney.com/"}, timeout=5.0)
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
            if age_days <= 21 or (age_days <= 120 and is_major_risk):
                cols = it.get("columns") or []
                col_name = str(cols[0].get("column_name") or "") if cols and isinstance(cols[0], dict) else ""
                out.append({
                    "date": dt_s,
                    "title": title[:90],
                    "category": col_name[:24],
                    "age_days": str(age_days),
                })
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
        data = _http_get_json(url, headers={"User-Agent": "Mozilla/5.0", "Referer": "https://so.eastmoney.com/"}, timeout=5.0)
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
    # 可选读取 docs/lhb_mines_latest.json 或 data/risk_facts.json（若存在）
    for fp in (Path("docs/risk_facts.json"), Path("docs/lhb_mines_latest.json")):
        if fp.exists():
            try:
                obj = json.loads(fp.read_text(encoding="utf-8"))
                hit = (obj.get(c) if isinstance(obj, dict) else None)
                if isinstance(hit, dict):
                    for k, v in hit.items():
                        if v not in (None, "", False) and k not in facts:
                            facts[k] = v
                elif hit:
                    facts[fp.stem] = str(hit)[:48]
            except Exception:
                pass
    return facts


def fetch_stock_news_bundle(stock: dict[str, Any], telegraphs: list[dict[str, str]]) -> dict[str, Any]:
    """为单只股票聚合近端官方公告 + 个股新闻 + 强匹配电报 + 龙虎榜/解禁/可转债风险事实"""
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

    return {
        "code": code,
        "name": name,
        "ind": ind,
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
        hint = "纯技术/筹码博弈，严格按 V56.0 量化买带与防守规则执行"

    theme_core = "分支" if catalysts else "杂毛"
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
        "announcements": anns[:5],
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
    # 兼容部分返回字段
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


def _call_gemini_batch(bundles: list[dict[str, Any]], api_key: str, use_search: bool = True) -> tuple[dict[str, dict[str, Any]], str, bool, str]:
    """通过 Gemini Interactions REST API 批量研判一组个股（返回 map, model, search_grounded, degrade_reason）"""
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
                        "summary": {"type": "string", "description": "一句话大白话研判(20~48字)，点明核心利好或利空及日期"},
                        "risks": {"type": "array", "items": {"type": "string"}, "description": "最多2条具体风险点(含日期)，无则空数组"},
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
        "你的唯一职责是：结合我给你的个股最新公告/新闻/龙虎榜/解禁/可转债风险事实 + 必要时调用 Google Search 联网核查昨夜今晨突发消息，"
        "对每只票做出精准、克制、不瞎夸大、不乱误杀的 4 档研判：\n"
        "1. RED_BLACK_SWAN（🔴硬黑天鹅）：实锤立案调查、退市/*ST风险、净资产为负风险提示(临近年报)、实控人留置、大额亏损暴雷、大股东清仓/大额减持窗口、财务造假。\n"
        "2. YELLOW_CAUTION（🟡警惕偏空）：股票交易异常波动/严重异动监管、小额减持、问询函、解禁临近、龙虎榜大幅净卖、澄清“尚未形成收入”、短期利空兑现。\n"
        "3. NEUTRAL（⚪无重大消息）：常规股东会/日常关联交易/无实质利好利空，或“不存在立案/终止减持”等否定式利空（严禁把否定句误判为黑天鹅！）。\n"
        "4. GOLD_CATALYST（🔥硬催化/防漏大肉）：业绩超预期预增/扭亏、签署核心大单、行业实质涨价/强政策主线核心龙头、大股东增持/回购。\n"
        "同时给出精简字段 theme_core（真主线/分支/杂毛）与 catalyst_stage（新催化/见光死预警/无）。\n"
        "严格纪律：绝不编造未查证的消息；只用大白话中文；按输入股票逐只输出完整 JSON（{\"items\": [...]}）。"
    )

    compact_stocks = []
    for b in bundles:
        item_c: dict[str, Any] = {
            "code": b["code"],
            "name": b["name"],
            "industry": b["ind"],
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

    user_prompt = (
        f"当前北京时间：{today_str}。\n"
        "请对以下 A 股主板备选/持仓股票逐只做实时新闻公告排雷与硬催化研判（如需核查近 48 小时突发公告/重磅新闻请联网检索）。\n"
        "仅输出合法 JSON 对象，格式：{\"items\":[{\"code\":\"6位代码\",\"verdict\":\"RED_BLACK_SWAN|YELLOW_CAUTION|NEUTRAL|GOLD_CATALYST\",\"badge\":\"带emoji短标签\",\"theme_core\":\"真主线|分支|杂毛\",\"catalyst_stage\":\"新催化|见光死预警|无\",\"summary\":\"20-48字研判\",\"risks\":[],\"catalysts\":[],\"action_hint\":\"≤28字建议\"}]}。\n"
        + json.dumps(compact_stocks, ensure_ascii=False)
    )

    degrade_reasons: list[str] = []
    attempts: list[tuple[str, str, bool, str]] = []
    if use_search:
        # 修复：启用 google_search 时不混用严格 JSON schema，避免 Interactions API 静默降级/拒收
        attempts.append((INTERACTIONS_ENDPOINTS[0], DEFAULT_MODELS[0], True, "minimal"))
    for m in DEFAULT_MODELS:
        attempts.append((INTERACTIONS_ENDPOINTS[0], m, False, "minimal"))

    for endpoint, model_name, with_search, think_lv in attempts:
        body: dict[str, Any] = {
            "model": model_name,
            "system_instruction": system_inst,
            "input": user_prompt,
            "store": False,
            "generation_config": {"thinking_level": think_lv},
        }
        if with_search:
            body["tools"] = [{"type": "google_search"}]
        else:
            body["response_format"] = {
                "type": "text",
                "mime_type": "application/json",
                "schema": schema,
            }

        req = urllib.request.Request(
            endpoint,
            data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": api_key,
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=35) as resp:
                resp_obj = json.loads(resp.read().decode("utf-8", errors="replace"))
            raw_txt, grounded = _extract_interaction_text(resp_obj)
            if not raw_txt:
                degrade_reasons.append(f"empty_text:{model_name}(search={with_search})")
                continue
            parsed = _extract_json_object(raw_txt)
            items = parsed.get("items") if isinstance(parsed, dict) else None
            if not isinstance(items, list) or not items:
                degrade_reasons.append(f"invalid_json:{model_name}(search={with_search})")
                continue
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
        except urllib.error.HTTPError as he:
            err_body = ""
            try:
                err_body = he.read().decode("utf-8", errors="replace")[:200]
            except Exception:
                pass
            r_msg = f"HTTP_{he.code}:{model_name}(search={with_search}):{err_body[:100]}"
            degrade_reasons.append(r_msg)
            print(f"[gemini_intel][warn] {r_msg}", flush=True)
            if he.code in (401, 403):
                break
        except Exception as exc:
            r_msg = f"{type(exc).__name__}:{model_name}(search={with_search}):{str(exc)[:100]}"
            degrade_reasons.append(r_msg)
            print(f"[gemini_intel][warn] {r_msg}", flush=True)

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
    return {"updated_at": "", "model": "", "mode": "init", "items": {}}


def save_intel_cache(cache_obj: dict[str, Any]) -> None:
    try:
        INTEL_CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        INTEL_CACHE_PATH.write_text(json.dumps(cache_obj, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception as exc:
        print(f"[gemini_intel][warn] 保存缓存失败: {exc}", flush=True)


def _is_fresh(item: dict[str, Any], ttl_minutes: int) -> bool:
    if not isinstance(item, dict) or not item.get("analyzed_at"):
        return False
    # 若之前只是 rule_fallback，且现在配了 API key，则不复用旧 fallback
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
) -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    """
    核心入口：为一组去重后的备战/持仓股票生成实时公告新闻 + Gemini 研判结果，并更新 docs/gemini_news_intel.json
    """
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    cache = load_intel_cache()
    cached_items: dict[str, dict[str, Any]] = cache.get("items") or {}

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
            "version": "V56.0",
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
            futs = {ex.submit(fetch_stock_news_bundle, dedup[c], telegraphs): c for c in need_codes}
            for fut in concurrent.futures.as_completed(futs):
                try:
                    bundles.append(fut.result())
                except Exception:
                    c = futs[fut]
                    bundles.append({"code": c, "name": dedup[c].get("name", c), "ind": "", "pools": [], "price": 0, "buy_band": "", "announcements": [], "news": [], "telegraphs": [], "risk_facts": {}})

        # 保持顺序稳定
        b_map = {b["code"]: b for b in bundles}
        ordered_bundles = [b_map[c] for c in need_codes if c in b_map]

        gemini_out: dict[str, dict[str, Any]] = {}
        if api_key and ordered_bundles:
            # 单批最多16只串行发送，11只仅耗1次API调用，彻底避免免费层并发RPM限流
            batch_size = 16
            chunks = [ordered_bundles[i : i + batch_size] for i in range(0, len(ordered_bundles), batch_size)]
            for ch in chunks:
                try:
                    part_map, m_name, grounded, d_reason = _call_gemini_batch(ch, api_key, use_search)
                    gemini_out.update(part_map)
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
                    "announcements": (b.get("announcements") or [])[:5],
                    "news": (b.get("news") or [])[:4],
                    "source_mode": "gemini_api",
                    "search_grounded": search_grounded_any,
                    "model": model_used or DEFAULT_MODELS[0],
                    "analyzed_at": now_str,
                }
            else:
                rec = rule_fallback_verdict(b)
            result_map[c] = rec
            cached_items[c] = rec

        # 仅保留最近 120 只缓存防止文件膨胀
        if len(cached_items) > 120:
            sorted_keys = sorted(cached_items.keys(), key=lambda k: str((cached_items.get(k) or {}).get("analyzed_at") or ""), reverse=True)
            cached_items = {k: cached_items[k] for k in sorted_keys[:120]}

        cache["updated_at"] = now_str
        cache["model"] = model_used or "local_rule"
        cache["mode"] = "gemini_api" if gemini_out else "rule_fallback"
        cache["search_grounded"] = search_grounded_any
        cache["degrade_reason"] = " | ".join(dict.fromkeys(degrade_reasons_all))[:260]
        cache["items"] = cached_items
        save_intel_cache(cache)
        print(
            f"🤖 [V56.0 Gemini资讯排雷] 完成 {len(ordered_bundles)} 只（Gemini命中 {len(gemini_out)} 只 · 模型={cache['model']} · 联网={search_grounded_any} · 降级原因={cache['degrade_reason'] or '无'} · 耗时 {time.time() - t0:.1f}s）",
            flush=True,
        )

    red_cnt = sum(1 for v in result_map.values() if v.get("verdict") == "RED_BLACK_SWAN")
    yel_cnt = sum(1 for v in result_map.values() if v.get("verdict") == "YELLOW_CAUTION")
    gld_cnt = sum(1 for v in result_map.values() if v.get("verdict") == "GOLD_CATALYST")
    meta = {
        "version": "V56.0",
        "updated_at": cache.get("updated_at") or bj_now().strftime("%Y-%m-%d %H:%M"),
        "count": len(result_map),
        "red_cnt": red_cnt,
        "yellow_cnt": yel_cnt,
        "gold_cnt": gld_cnt,
        "model": model_used or cache.get("model") or "local_rule",
        "search_grounded": bool(cache.get("search_grounded", False)),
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
        stocks.append({
            "code": c,
            "name": str(it.get("name") or c),
            "ind": str(it.get("ind") or it.get("real_industry") or it.get("hy_name") or ""),
            "pools": [pool_cn],
            "price": it.get("price") or it.get("prev_close") or 0,
            "buy_band": str(it.get("buy_band") or ""),
            "d_break": it.get("d_break") or 0,
            "is_gray": bool(it.get("is_gray", False)),
            "gray_reason": str(it.get("gray_reason") or ""),
        })

    # 1. 持仓优先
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

    # 2. 全部主力池 + 观察池
    for r in (state_obj.get("rows") or []):
        if isinstance(r, dict):
            _add(r, "P2/P3三线")
    for it in (state_obj.get("kw_resonance_pool") or []):
        if isinstance(it, dict):
            _add(it, "关键词共振")
    for it in (state_obj.get("anti_nuke_longleg_pool") or []):
        if isinstance(it, dict):
            lbl = "低吸大长腿" if it.get("track_key") in ("LL_LONG_LEG", "DW_BOTH") else "急跌反核"
            _add(it, lbl)
    for it in (((state_obj.get("auction_dual_core") or {}).get("items")) or []):
        if isinstance(it, dict):
            _add(it, "竞价双核")
    for it in (state_obj.get("dark_inflow_pool") or [])[:6]:
        if isinstance(it, dict):
            _add(it, "水下暗吸")
    for it in (state_obj.get("shallow_gold_pool") or [])[:6]:
        if isinstance(it, dict):
            _add(it, "浅水低开金矿")

    # 保持顺序去重并限制上限 24 只，保障秒级完成
    merged: dict[str, dict[str, Any]] = {}
    for s in stocks:
        c = s["code"]
        if c not in merged:
            if len(merged) >= 24:
                continue
            merged[c] = s
        else:
            merged[c]["pools"] = list(dict.fromkeys(merged[c]["pools"] + s["pools"]))
    return list(merged.values())


def enrich_state_with_gemini_intel(state_obj: dict[str, Any], force: bool = False, ttl_minutes: int = 180) -> dict[str, Any]:
    """将 Gemini 实时新闻公告排雷结果挂接到 state_obj 的所有池子和顶层字段"""
    if not isinstance(state_obj, dict):
        return state_obj
    try:
        stocks = collect_active_stocks_from_state(state_obj)
        intel_map, meta = analyze_stocks_intel(stocks, force=force, ttl_minutes=ttl_minutes)
        state_obj["gemini_intel_map"] = intel_map
        state_obj["gemini_intel_meta"] = meta

        # 同步挂接到每个池子的单条记录上（绝不删票，仅透出）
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

    model_tag = str(items[0].get("model") or "Gemini")
    lines = [
        f"### 🤖 Gemini 实时公告新闻排雷与催化（{len(items)}只 · 🔴雷{len(reds)} / 🟡警{len(yels)} / 🔥催化{len(golds)} / ⚪无雷{len(neuts)} · `{model_tag}`）"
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
    parser = argparse.ArgumentParser(description="V56.0 Gemini 实时个股新闻公告排雷引擎")
    parser.add_argument("--force", action="store_true", help="强制忽略缓存重新调用 Gemini 联网分析")
    parser.add_argument("--codes", default="", help="可选：逗号分隔的6位股票代码（默认读取 docs/data.json 全池）")
    parser.add_argument("--write-data", action="store_true", help="将结果回写至 docs/data.json")
    args = parser.parse_args()

    data_path = Path("docs/data.json")
    if args.codes.strip():
        stocks = [{"code": _norm_code(c), "name": _norm_code(c), "ind": "", "pools": ["手动指定"]} for c in args.codes.split(",") if _norm_code(c)]
        imap, meta = analyze_stocks_intel(stocks, force=args.force)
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
