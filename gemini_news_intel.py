#!/usr/bin/env python3
"""
V56.3 Gemini 实时个股新闻公告排雷 × 时效净噪 × 15:20大白话复盘 × 持仓异动解因引擎 (gemini_news_intel.py)
- 纯 Python 标准库实现（零额外 pip 依赖，watch_dashboard / auction_brief / daily_review / hold_monitor 均可直调）
- 第一层（严苛时效净噪）：
  1) 东财官方公告：常规公告只看近 10 天；唯有持续性硬雷（净资产为负/退市/ST/立案/留置/重整/并购定增终止/大额减持/解禁/预亏）允许回溯 90 天，彻底清零已回复完结的陈旧问询函；
  2) 东财个股新闻：短线龙虎榜/异动/炸板/资金流类旧闻硬卡 <= 5 天，普通新闻 <= 14 天，持续性硬雷新闻 <= 45 天，彻底消灭 23~45 天前旧龙虎榜噪音；
  3) 三源 7x24 快讯（财联社 + 东财 + 新浪财经）+ 当日 docs/data.json 最新 lhb_mines_map 龙虎榜净卖真源 + 当日主线涨停梯队；
- 第二层（零 429 高速推理）：
  - 默认直走免费层高额度、严格 JSON Schema 极速模式（gemini-helium -> gemini-3.5-flash-lite -> gemini-3.1-flash-lite），避免免费 API 开 google_search 必撞 HTTP 429 拖慢速度；若后续升级付费 API，配环境变量 GEMINI_ENABLE_SEARCH=1 即可秒开联网；
- 第三层（全天候 AI 赋能）：
  - generate_daily_ai_evening_brief(): 15:20 盘后 300 字大白话总复盘 + 明日核心盯盘剧本；
  - explain_holding_move_fast(): 盘中持仓急跌/破均/逃顶告警时 8 秒极速给出「突发利空 vs 情绪假摔」一句话解因。
- 铁律：绝不擅自删除任何高胜率量化选股池标的；仅输出 4 档分级研判（🔴硬黑天鹅 / 🟡警惕偏空 / ⚪无重大消息 / 🔥硬催化）。
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

INTEL_VERSION = "V56.9"
INTEL_CACHE_PATH = Path("docs/gemini_news_intel.json")
_CNINFO_ORGID_CACHE: dict[str, str] = {}
_CNINFO_ORGID_LOCK = threading.Lock()
_HOT_THEMES_CACHE: dict[str, Any] = {"ts": 0.0, "themes": [], "source": ""}
_HOT_THEMES_LOCK = threading.Lock()
DEFAULT_MODELS = ("gemini-helium", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-4-hydrogen")
SEARCH_MODELS = ("gemini-helium", "gemini-3.5-flash-lite")
INTERACTIONS_ENDPOINTS = (
    "https://generativelanguage.googleapis.com/v1/interactions",
    "https://generativelanguage.googleapis.com/v1beta/interactions",
)

# 仅持续生效的重大基本面/股权硬风险允许回溯 90 天（剔除已办结的旧问询函回复、旧日常担保）
PERSISTENT_RISK_ANN_RE = re.compile(
    r"净资产为负|退市|风险警示|立案|调查|实施ST|\*ST|减持计划|拟减持|限售股上市流通|解禁|大额亏损|预亏|首亏|处罚|留置|重整|破产|终止上市|增发终止|终止.*发行|终止.*收购|终止.*重组|商誉减值|财务造假"
)
MAJOR_RISK_ANN_RE = re.compile(
    r"净资产为负|退市|风险提示|立案|调查|ST|\*ST|减持|解禁|亏损|预亏|问询|监管|处罚|违规|质押|冻结|留置|重整|破产|仲裁|诉讼|商誉减值|终止上市|终止.*发行|终止.*收购"
)
STALE_TACTICAL_NEWS_RE = re.compile(
    r"龙虎榜|异动|炸板|涨停|跌停|换手率|资金流出|资金流入|大宗交易|营业部|午后|尾盘|直线拉升|闪崩"
)
ANSWERED_INQUIRY_RE = re.compile(r"问询函.*回复|回复.*问询函|关注函.*回复")
NEGATION_GUARD_RE = re.compile(
    r"不存在|未涉及|不构成|终止减持|取消减持|未收到|辟谣|澄清.*不实|不实传闻|提前终止减持|完成减持|撤销.*风险警示"
)
HARD_SWAN_RE = re.compile(
    r"立案调查|涉嫌违法违规|退市风险警示|终止上市|净资产为负|实控人.*留置|董事长.*留置|破产重整|财务造假|业绩.*大额亏损|预亏"
)
CAUTION_RE = re.compile(
    r"减持计划|拟减持|限售股上市流通|股票交易异常波动|严重异常波动|监管工作函|关注函|问询函|业绩预减|商誉减值|澄清公告|终止.*发行|终止.*收购"
)
CATALYST_RE = re.compile(
    r"业绩预增|扭亏为盈|重大合同|中标|回购股份|增持计划|战略合作|获得.*订单|涨价|资产注入|并购重组|拟收购|获批|定点通知|重磅政策|补贴|超预期|突破"
)
SECTOR_CATALYST_TELE_RE = re.compile(
    r"利好|政策|补贴|规划|突破|涨价|缺货|订单|景气|获批|大会|发布|央行|发改委|工信部|国务院|重磅|大涨|超预期|催化|降准|降息|万亿|爆发|提价|紧缺|立案|暴雷|停产|关税|制裁|管制"
)


def bj_now() -> datetime:
    return datetime.now(timezone.utc) + timedelta(hours=8)


def _norm_code(code: Any) -> str:
    s = re.sub(r"\D", "", str(code or ""))
    return s[-6:] if len(s) >= 6 else s.zfill(6) if s else ""


def _parse_age_days(date_str: str, today_date=None) -> int:
    s = str(date_str or "").strip()[:10]
    if len(s) < 10:
        return 999
    ref = today_date or bj_now().date()
    try:
        return max(0, (ref - datetime.strptime(s, "%Y-%m-%d").date()).days)
    except Exception:
        return 999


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


def _filter_announcement_fresh(title: str, age_days: int) -> bool:
    """V58.27 公告48小时严格时效门禁：常规<=2天，警示/催化<=5天，仅持续性重大硬雷(ST/立案/退市/重整)<=60天"""
    if not title:
        return False
    if ANSWERED_INQUIRY_RE.search(title):
        return age_days <= 3
    if age_days <= 2:
        return True
    if age_days <= 5 and (CAUTION_RE.search(title) or CATALYST_RE.search(title)):
        return True
    if age_days <= 60 and PERSISTENT_RISK_ANN_RE.search(title) and not NEGATION_GUARD_RE.search(title):
        return True
    return False


def _filter_news_fresh(title: str, age_days: int) -> bool:
    """V58.27 个股新闻48小时严格时效门禁：普通与短线异动<=2天，仅持续性重大硬雷<=14天，彻底杜绝拿几天前旧闻充当当日消息"""
    if not title:
        return False
    if STALE_TACTICAL_NEWS_RE.search(title):
        return age_days <= 2
    if age_days <= 2:
        return True
    if age_days <= 14 and PERSISTENT_RISK_ANN_RE.search(title) and not NEGATION_GUARD_RE.search(title):
        return True
    return False


def _http_post_form_json(
    url: str,
    form_data: dict[str, str],
    headers: dict[str, str] | None = None,
    timeout: float = 5.0,
) -> Any:
    encoded = urllib.parse.urlencode(form_data).encode("utf-8")
    hdrs = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0.0.0 Safari/537.36",
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        "X-Requested-With": "XMLHttpRequest",
    }
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=encoded, headers=hdrs, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", errors="replace").strip()
    return json.loads(raw)


def _fetch_cninfo_org_id(code: str) -> str:
    """V56.9: 查询巨潮资讯官方 orgId（带线程安全内存缓存，纯标准库）"""
    c = _norm_code(code)
    if not c:
        return ""
    with _CNINFO_ORGID_LOCK:
        cached = _CNINFO_ORGID_CACHE.get(c)
        if cached:
            return cached
    try:
        arr = _http_post_form_json(
            "https://www.cninfo.com.cn/new/information/topSearch/query",
            {"keyWord": c, "maxNum": "10"},
            headers={"Referer": "https://www.cninfo.com.cn/new/index"},
            timeout=3.5,
        )
        if isinstance(arr, list):
            org_id = ""
            for it in arr:
                if not isinstance(it, dict):
                    continue
                if str(it.get("code") or "").strip() == c and it.get("orgId"):
                    org_id = str(it["orgId"]).strip()
                    break
            if not org_id:
                for it in arr:
                    if isinstance(it, dict) and it.get("orgId"):
                        org_id = str(it["orgId"]).strip()
                        break
            if org_id:
                with _CNINFO_ORGID_LOCK:
                    _CNINFO_ORGID_CACHE[c] = org_id
                return org_id
    except Exception:
        pass
    return ""


def _parse_cninfo_ts_date(raw_ts: Any) -> str:
    if raw_ts is None:
        return ""
    try:
        if isinstance(raw_ts, (int, float)):
            sec = float(raw_ts) / 1000.0 if float(raw_ts) > 1e11 else float(raw_ts)
            dt = datetime.fromtimestamp(sec, tz=timezone(timedelta(hours=8)))
            return dt.strftime("%Y-%m-%d")
        s = str(raw_ts).strip()
        if s.isdigit():
            val = float(s)
            sec = val / 1000.0 if val > 1e11 else val
            dt = datetime.fromtimestamp(sec, tz=timezone(timedelta(hours=8)))
            return dt.strftime("%Y-%m-%d")
        return s[:10]
    except Exception:
        return ""


def fetch_cninfo_announcements(code: str, max_items: int = 8) -> tuple[list[dict[str, str]], bool]:
    """V56.9: 巨潮资讯（交易所法定披露平台）官方个股公告直连通道，返回 (公告列表, 接口是否成功)"""
    c = _norm_code(code)
    if not c:
        return [], False
    org_id = _fetch_cninfo_org_id(c)
    if not org_id:
        return [], False
    now_dt = bj_now().date()
    start_s = (now_dt - timedelta(days=90)).strftime("%Y-%m-%d")
    end_s = now_dt.strftime("%Y-%m-%d")
    is_sh = c.startswith(("6", "9"))
    form = {
        "stock": f"{c},{org_id}",
        "tabName": "fulltext",
        "pageSize": "20",
        "pageNum": "1",
        "column": "sse" if is_sh else "szse",
        "category": "",
        "plate": "sh" if is_sh else "sz",
        "seDate": f"{start_s}~{end_s}",
        "searchkey": "",
        "secid": "",
        "sortName": "",
        "sortType": "",
        "isHLtitle": "false",
    }
    out: list[dict[str, str]] = []
    try:
        data = _http_post_form_json(
            "https://www.cninfo.com.cn/new/hisAnnouncement/query",
            form,
            headers={"Referer": "https://www.cninfo.com.cn/new/disclosure/stock"},
            timeout=5.0,
        )
        if not isinstance(data, dict) or ("announcements" not in data):
            return [], False
        arr = data.get("announcements") or []
        for it in arr:
            if not isinstance(it, dict):
                continue
            dt_s = _parse_cninfo_ts_date(it.get("announcementTime"))
            title = re.sub(r"<[^>]+>", "", str(it.get("announcementTitle") or "")).strip()
            if not title:
                continue
            age_days = _parse_age_days(dt_s, now_dt)
            if not _filter_announcement_fresh(title, age_days):
                continue
            out.append({
                "date": dt_s,
                "title": title[:90],
                "category": "巨潮官方",
                "age_days": str(age_days),
                "src": "cninfo",
            })
            if len(out) >= max_items:
                break
        return out, True
    except Exception:
        return [], False


def _fetch_em_stock_announcements(code: str, max_items: int = 8) -> tuple[list[dict[str, str]], bool]:
    """拉取东财个股最新公告（V56.3 时效净噪 + 近21天高危/催化公告前2篇正文摘要），返回 (公告列表, 接口是否成功)"""
    c = _norm_code(code)
    if not c:
        return [], False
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
        if not isinstance(data, dict) or not isinstance(data.get("data"), dict):
            return [], False
        arr = (data.get("data") or {}).get("list") or []
        for it in arr:
            dt_s = str(it.get("notice_date") or "")[:10]
            title = str(it.get("title") or "").strip()
            if not title:
                continue
            age_days = _parse_age_days(dt_s, now_dt)
            if not _filter_announcement_fresh(title, age_days):
                continue
            is_major_risk = bool(MAJOR_RISK_ANN_RE.search(title))
            is_cat = bool(CATALYST_RE.search(title))
            cols = it.get("columns") or []
            col_name = str(cols[0].get("column_name") or "") if cols and isinstance(cols[0], dict) else ""
            rec: dict[str, str] = {
                "date": dt_s,
                "title": title[:90],
                "category": col_name[:24],
                "age_days": str(age_days),
                "src": "eastmoney",
            }
            art_code = str(it.get("art_code") or "").strip()
            if art_code and excerpt_cnt < 2 and age_days <= 21 and (is_major_risk or is_cat):
                excerpt = fetch_announcement_excerpt(art_code, max_chars=380)
                if excerpt:
                    rec["excerpt"] = excerpt
                    excerpt_cnt += 1
            out.append(rec)
            if len(out) >= max_items:
                break
        return out, True
    except Exception:
        return [], False


def fetch_stock_announcements(
    code: str,
    max_items: int = 8,
    status_out: dict[str, Any] | None = None,
) -> list[dict[str, str]]:
    """V56.9 双源个股公告拉取：东财(含正文摘要) + 巨潮资讯(交易所法定原件) 交叉合并去重，并回传接口健康状态"""
    em_list, em_ok = _fetch_em_stock_announcements(code, max_items=max_items)
    cn_list, cn_ok = fetch_cninfo_announcements(code, max_items=max_items)

    merged: list[dict[str, str]] = []
    seen_fp: set[str] = set()
    for rec in em_list + cn_list:
        dt_k = str(rec.get("date") or "")[:10]
        t_norm = re.sub(r"[\s:：,，。！？【】\[\]()（）《》]+", "", str(rec.get("title") or ""))
        fp = f"{dt_k}:{t_norm[-24:]}" if len(t_norm) > 24 else f"{dt_k}:{t_norm}"
        if not t_norm or fp in seen_fp:
            continue
        seen_fp.add(fp)
        merged.append(rec)

    merged.sort(key=lambda x: str(x.get("date") or ""), reverse=True)
    merged = merged[:max_items]
    if isinstance(status_out, dict):
        if em_ok and cn_ok:
            st_str = "dual_ok"
        elif cn_ok:
            st_str = "cninfo_fallback"
        elif em_ok:
            st_str = "em_only"
        else:
            st_str = "failed"
        status_out.update({
            "ann_status": st_str,
            "em_ann_ok": bool(em_ok),
            "cninfo_ann_ok": bool(cn_ok),
            "em_ann_cnt": len(em_list),
            "cninfo_ann_cnt": len(cn_list),
            "merged_ann_cnt": len(merged),
        })
    return merged


def fetch_stock_news(
    code: str,
    name: str = "",
    max_items: int = 5,
    status_out: dict[str, Any] | None = None,
) -> list[dict[str, str]]:
    """拉取东财个股最新新闻资讯（V56.9 强匹配 + 严苛时效过滤 + 接口状态追踪）"""
    c = _norm_code(code)
    if not c:
        if isinstance(status_out, dict):
            status_out["news_ok"] = False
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
                    "pageSize": 15,
                    "preTag": "",
                    "postTag": "",
                }
            },
        },
        ensure_ascii=False,
    )
    url = "https://search-api-web.eastmoney.com/search/jsonp?cb=&param=" + urllib.parse.quote(param)
    out: list[dict[str, str]] = []
    now_dt = bj_now().date()
    try:
        data = _http_get_json(
            url,
            headers={"User-Agent": "Mozilla/5.0", "Referer": "https://so.eastmoney.com/"},
            timeout=5.0,
        )
        if isinstance(status_out, dict):
            status_out["news_ok"] = isinstance(data, dict) and ("result" in data)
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
            age_days = _parse_age_days(dt_s, now_dt)
            if not _filter_news_fresh(title, age_days):
                continue
            out.append({"date": dt_s, "title": title[:86], "media": media[:18], "age_days": str(age_days)})
            if len(out) >= max_items:
                break
    except Exception:
        pass
    return out


def fetch_market_telegraphs(max_items: int = 80) -> list[dict[str, str]]:
    """V56.3: 三源实时快讯抓取（财联社 7x24 + 东财 7x24 + 新浪财经 7x24），纯免费零依赖"""
    items: list[dict[str, str]] = []
    seen_fp: set[str] = set()

    def _push(src: str, title: str, text: str, dt_s: str = ""):
        fp = re.sub(r"[\s【】\[\]（）()，。！？：:,.!?]+", "", title or text)[:22]
        if not fp or fp in seen_fp:
            return
        seen_fp.add(fp)
        items.append({"src": src, "date": dt_s[:16], "title": title[:72], "text": text[:260]})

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
                _push("财联社", title or body[:42], txt)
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
                _push("东财7x24", title or body[:42], txt, str(x.get("showTime") or ""))
    except Exception:
        pass
    try:
        d3 = _http_get_json(
            "https://zhibo.sina.com.cn/api/zhibo/feed?page=1&page_size=30&zhibo_id=152&tag_id=0&dire=f&dpc=1",
            headers={"User-Agent": "Mozilla/5.0", "Referer": "https://finance.sina.com.cn/"},
            timeout=4.0,
        )
        flist = ((((d3 or {}).get("result") or {}).get("data") or {}).get("feed") or {}).get("list") or []
        for x in flist:
            txt = re.sub(r"<[^>]+>", "", str(x.get("rich_text") or "")).strip()
            if not txt:
                continue
            m_t = re.match(r"^【([^】]{2,50})】", txt)
            title = m_t.group(1) if m_t else txt[:42]
            _push("新浪7x24", title, txt, str(x.get("create_time") or ""))
    except Exception:
        pass
    return items[:max_items]


def fetch_hot_theme_attribution(max_themes: int = 8, cache_ttl_sec: int = 300) -> tuple[list[dict[str, Any]], str]:
    """V56.9: 轻量化拉取跨行业热点题材/概念归因（主源开盘啦5b板块异动，备源东财概念板块前排；仅作展示与Gemini研判参考，绝不改量化硬闸）"""
    now_ts = time.time()
    with _HOT_THEMES_LOCK:
        if _HOT_THEMES_CACHE.get("themes") and (now_ts - float(_HOT_THEMES_CACHE.get("ts") or 0.0)) < cache_ttl_sec:
            return list(_HOT_THEMES_CACHE["themes"])[:max_themes], str(_HOT_THEMES_CACHE.get("source") or "")

    themes: list[dict[str, Any]] = []
    source_used = "unavailable"

    try:
        kpl = _http_get_json(
            "https://apphq.longhuvip.com/w1/api/index.php?a=RealRankingInfo&apiv=w31&c=ZhiShuRanking&Order=1&PhoneOSNew=1&Type=1&ZSType=7&st=15",
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=3.5,
        )
        raw_list = (kpl or {}).get("list") if isinstance(kpl, dict) else None
        if isinstance(raw_list, list) and raw_list:
            for row in raw_list:
                if isinstance(row, list) and len(row) >= 4:
                    t_name = str(row[1] or "").strip()
                    if not t_name or any(k in t_name for k in ("ST", "昨日", "连板", "北交所")):
                        continue
                    try:
                        t_str = round(float(row[2]), 1)
                    except Exception:
                        t_str = 0.0
                    try:
                        t_pct = round(float(row[3]), 2)
                    except Exception:
                        t_pct = 0.0
                    themes.append({"theme": t_name[:20], "pct": t_pct, "strength": t_str, "src": "开盘啦"})
                elif isinstance(row, dict):
                    t_name = str(row.get("Name") or row.get("name") or "").strip()
                    if not t_name:
                        continue
                    themes.append({
                        "theme": t_name[:20],
                        "pct": float(row.get("Rate") or row.get("pct") or 0.0),
                        "strength": float(row.get("QD") or 0.0),
                        "src": "开盘啦",
                    })
                if len(themes) >= max_themes:
                    break
            if themes:
                source_used = "kaipanla_5b"
    except Exception:
        pass

    if not themes:
        try:
            em_c = _http_get_json(
                "https://push2.eastmoney.com/api/qt/clist/get"
                "?pn=1&pz=20&po=1&np=1&fltt=2&invt=2&fid=f3&fs=m:90+t:3+f:!50&fields=f12,f14,f3,f104,f105,f128",
                headers={"User-Agent": "Mozilla/5.0", "Referer": "https://quote.eastmoney.com/"},
                timeout=3.5,
            )
            diff = ((em_c or {}).get("data") or {}).get("diff") or []
            for d in diff:
                if not isinstance(d, dict):
                    continue
                t_name = str(d.get("f14") or "").strip()
                if not t_name or any(k in t_name for k in ("昨日", "连板", "首板", "触板", "ST", "百元", "次新")):
                    continue
                try:
                    t_pct = round(float(d.get("f3") or 0.0), 2)
                except Exception:
                    t_pct = 0.0
                leader = str(d.get("f128") or "").strip()
                themes.append({
                    "theme": t_name[:20],
                    "pct": t_pct,
                    "leader": leader[:12],
                    "src": "东财概念",
                })
                if len(themes) >= max_themes:
                    break
            if themes:
                source_used = "eastmoney_concept"
        except Exception:
            pass

    if themes:
        with _HOT_THEMES_LOCK:
            _HOT_THEMES_CACHE["ts"] = now_ts
            _HOT_THEMES_CACHE["themes"] = list(themes)
            _HOT_THEMES_CACHE["source"] = source_used
    return themes[:max_themes], source_used


def extract_market_theme_context(state_obj: dict[str, Any] | None = None) -> dict[str, Any]:
    """从 state_obj 或 docs/data.json 提取当日大盘广度、主线涨停梯队与最新龙虎榜净卖排雷真源"""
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
    lhb_raw = src.get("lhb_mines_map") if isinstance(src.get("lhb_mines_map"), dict) else {}
    lhb_mines_map: dict[str, dict[str, Any]] = {}
    for lc, lv in lhb_raw.items():
        c6 = _norm_code(lc)
        if c6 and isinstance(lv, dict):
            lhb_mines_map[c6] = lv

    hot_themes, hot_themes_src = fetch_hot_theme_attribution(max_themes=8)
    return {
        "trade_date": str(src.get("trade_date") or "")[:10],
        "up_ratio": mb.get("up_ratio", e3.get("up_ratio")),
        "zt_cnt": mb.get("zt_cnt", e3.get("zt_cnt")),
        "dt_cnt": mb.get("dt_cnt", e3.get("dt_cnt")),
        "e3_regime": str(e3.get("regime") or ""),
        "hot_sectors": hot_sectors,
        "hot_themes": hot_themes,
        "hot_themes_source": hot_themes_src,
        "sector_zt_map": sec_zt_map,
        "lhb_mines_map": lhb_mines_map,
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


def _collect_local_risk_facts(
    code: str,
    stock: dict[str, Any] | None = None,
    lhb_mines_map: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """交叉读取当日新鲜龙虎榜(data.json lhb_mines_map) / 解禁 / 可转债风险事实"""
    facts: dict[str, Any] = {}
    if isinstance(stock, dict):
        for k in ("lhb_mine", "lhb_net_sell", "lhb_tag", "unlock_30d", "unlock_days", "unlock_ratio", "cb_risk", "cb_flag", "has_cb", "track_key"):
            v = stock.get(k)
            if v not in (None, "", False, 0, 0.0):
                facts[k] = v
    c = _norm_code(code)
    if not c:
        return facts
    if isinstance(lhb_mines_map, dict) and c in lhb_mines_map:
        lv = lhb_mines_map[c]
        if isinstance(lv, dict):
            facts["latest_lhb_mine"] = str(lv.get("badge") or f"龙虎榜净卖({lv.get('net_wan', 0)}万)")
            facts["latest_lhb_date"] = str(lv.get("date") or "")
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
    lhb_mines_map: dict[str, dict[str, Any]] | None = None,
    hot_themes: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """为单只股票聚合双源官方公告(东财+巨潮) + 净噪新鲜个股新闻 + 三源电报 + 热点题材归因 + 接口健康态"""
    code = _norm_code(stock.get("code"))
    name = str(stock.get("name") or code).strip()
    ind = str(stock.get("ind") or stock.get("real_industry") or stock.get("hy_name") or "").strip()
    ann_st: dict[str, Any] = {}
    news_st: dict[str, Any] = {}
    anns = fetch_stock_announcements(code, max_items=8, status_out=ann_st)
    news = fetch_stock_news(code, name, max_items=5, status_out=news_st)

    nm_clean = name.replace("*", "").replace("ST", "").strip()
    if nm_clean == code:
        nm_clean = ""
    ind_clean = re.sub(r"\(.*?\)|（.*?）|行业|Ⅱ|Ⅰ|概念", "", ind).strip()
    tele_hits: list[dict[str, str]] = []
    sector_tele_hits: list[dict[str, str]] = []
    for it in telegraphs:
        txt = it.get("text") or ""
        if (code and code in txt) or (len(nm_clean) >= 2 and nm_clean in txt):
            if len(tele_hits) < 4:
                tele_hits.append({"src": it.get("src", "电报"), "date": it.get("date", ""), "title": it.get("title", "")[:72]})
        elif len(ind_clean) >= 2 and (ind_clean in txt) and SECTOR_CATALYST_TELE_RE.search(txt):
            if len(sector_tele_hits) < 3:
                sector_tele_hits.append({"src": it.get("src", "行业电报"), "date": it.get("date", ""), "title": it.get("title", "")[:72]})
        if len(tele_hits) >= 4 and len(sector_tele_hits) >= 3:
            break

    risk_facts = _collect_local_risk_facts(code, stock, lhb_mines_map=lhb_mines_map)
    sec_zt_cnt = stock.get("sector_zt_cnt")
    if sec_zt_cnt is None and sec_zt_map:
        sec_zt_cnt = _lookup_sector_zt_cnt(ind, sec_zt_map)

    return {
        "code": code,
        "name": name,
        "ind": ind,
        "sector_zt_cnt": int(sec_zt_cnt or 0),
        "pools": stock.get("pools") or [],
        "is_holding": bool(stock.get("is_holding", False) or ("实盘持仓" in (stock.get("pools") or []))),
        "hold_cost": float(stock.get("hold_cost") or 0),
        "hold_date": str(stock.get("hold_date") or ""),
        "track_key": str(stock.get("track_key") or ""),
        "price": stock.get("price", 0),
        "buy_band": stock.get("buy_band", ""),
        "d_break": stock.get("d_break", 0),
        "is_gray": bool(stock.get("is_gray", False)),
        "gray_reason": str(stock.get("gray_reason") or ""),
        "risk_facts": risk_facts,
        "announcements": anns,
        "news": news,
        "telegraphs": tele_hits,
        "sector_telegraphs": sector_tele_hits,
        "matched_themes": [
            str(ht.get("theme") or "")
            for ht in (hot_themes or [])
            if isinstance(ht, dict) and str(ht.get("theme") or "").strip() and (
                (len(ind_clean) >= 2 and (ind_clean in str(ht.get("theme") or "") or str(ht.get("theme") or "") in ind_clean))
                or (len(nm_clean) >= 2 and str(ht.get("leader") or "") == nm_clean)
                or any(str(ht.get("theme") or "") in (x.get("title") or "") for x in (tele_hits + news))
            )
        ][:3],
        "data_health": {
            "ann_status": str(ann_st.get("ann_status") or "failed"),
            "em_ann_ok": bool(ann_st.get("em_ann_ok", False)),
            "cninfo_ann_ok": bool(ann_st.get("cninfo_ann_ok", False)),
            "news_ok": bool(news_st.get("news_ok", False)),
            "telegraph_cnt": len(telegraphs),
        },
    }


def _needs_live_search(bundle: dict[str, Any]) -> bool:
    """分级联网路由（仅当环境变量 GEMINI_ENABLE_SEARCH=1 开启时生效）"""
    pools = [str(p) for p in (bundle.get("pools") or [])]
    if any(k in p for p in pools for k in ("持仓", "T1", "T2", "主战", "首选", "主力")):
        return True
    if not bool(bundle.get("is_gray", False)):
        return True
    anns = bundle.get("announcements") or []
    news = bundle.get("news") or []
    if not anns and not news:
        return True
    return False


def rule_fallback_verdict(bundle: dict[str, Any]) -> dict[str, Any]:
    """无 API Key 或接口异常时的本地语义兜底研判（含否定词豁免与最新龙虎榜事实）"""
    code = bundle["code"]
    anns = bundle.get("announcements") or []
    news = bundle.get("news") or []
    teles = bundle.get("telegraphs") or []
    rf = bundle.get("risk_facts") or {}
    risks: list[str] = []
    catalysts: list[str] = []
    verdict = "NEUTRAL"

    if rf.get("latest_lhb_mine"):
        verdict = "YELLOW_CAUTION"
        risks.append(f"{rf.get('latest_lhb_date', '近日')} {rf['latest_lhb_mine']}")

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
        summary = f"已核查近端{cnt_a}条公告/{cnt_n}条新鲜资讯，未见实质硬黑天鹅"
        hint = "纯技术/筹码博弈，严格按 V56.3 量化买带与防守规则执行"

    szt = int(bundle.get("sector_zt_cnt") or 0)
    theme_core = "真主线" if szt >= 4 else ("分支" if (szt >= 2 or catalysts) else "杂毛")
    catalyst_stage = "新催化" if verdict == "GOLD_CATALYST" else ("见光死预警" if any("异常波动" in r for r in risks) else "无")

    sec_teles = bundle.get("sector_telegraphs") or []
    wk_cat = sec_teles[0].get("title", "")[:56] if sec_teles else (catalysts[0][:56] if catalysts else "无")
    if verdict == "RED_BLACK_SWAN":
        h_adv = "持仓遇硬雷优先趁反抽离场避险，严禁补仓扛单"
    elif verdict == "YELLOW_CAUTION":
        h_adv = "持仓提高警惕，不涨破压力逢高先减半，破均价线/止损果断走"
    elif verdict == "GOLD_CATALYST" or sec_teles:
        h_adv = "有消息催化加持，持仓按+4%卖半抬+0.3%保本，余半不封顶格局"
    else:
        h_adv = "消息面平稳无硬雷，持仓严格按V55.6止损/卖半/5日线纪律执行"
    _dh_fb = bundle.get("data_health") or {}
    if _dh_fb.get("ann_status") == "failed" and verdict == "NEUTRAL":
        badge = "⚠️公告源异常待核"
        summary = "东财与巨潮公告双源均抓空/异常，未能完成公告排雷，请人工核查"
        hint = "公告接口异常未能自动排雷，开仓前务必手动确认最新公告"
    return {
        "code": code,
        "name": bundle.get("name", code),
        "verdict": verdict,
        "badge": badge,
        "theme_core": theme_core,
        "catalyst_stage": "周末/突发催化" if (sec_teles and catalyst_stage == "无") else catalyst_stage,
        "summary": summary[:64],
        "risks": risks[:2],
        "catalysts": (catalysts + [f"行业快讯: {x.get('title', '')[:42]}" for x in sec_teles[:1]])[:2],
        "weekend_or_sector_catalyst": wk_cat,
        "action_hint": hint,
        "hold_advice": h_adv,
        "is_holding": bool(bundle.get("is_holding", False)),
        "announcements": [{k: v for k, v in a.items() if k != "excerpt"} for a in anns[:5]],
        "news": news[:4],
        "matched_themes": list(bundle.get("matched_themes") or [])[:3],
        "data_health": dict(bundle.get("data_health") or {}),
        "data_warning": "ANN_BOTH_FAILED" if (bundle.get("data_health") or {}).get("ann_status") == "failed" else "",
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
    """稳健提取模型返回的 JSON 对象"""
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
    use_search: bool = False,
    market_context: dict[str, Any] | None = None,
) -> tuple[dict[str, dict[str, Any]], str, bool, str]:
    """通过 Gemini Interactions REST API 批量研判一组个股（内置 429/503 退避重试，默认零429高速模式）"""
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
                        "badge": {"type": "string", "description": "4~10字极简中文标签，带emoji，如🔴净资产为负雷/🟡定增终止警惕/⚪近期无硬雷/🔥业绩大单催化"},
                        "theme_core": {"type": "string", "enum": ["真主线", "分支", "杂毛"], "description": "题材核心度定位"},
                        "catalyst_stage": {"type": "string", "enum": ["周末/突发催化", "新催化", "持续发酵", "见光死预警", "无"], "description": "催化阶段判断"},
                        "summary": {"type": "string", "description": "一句话大白话研判(20~60字)，点明核心消息催化或利空风险、比例金额及日期"},
                        "risks": {"type": "array", "items": {"type": "string"}, "description": "最多2条具体风险点(含日期与关键比例/金额)，无则空数组"},
                        "catalysts": {"type": "array", "items": {"type": "string"}, "description": "最多2条具体利好/周末政策/行业或个股催化(含日期)，无则空数组"},
                        "weekend_or_sector_catalyst": {"type": "string", "description": "近72小时/周末或盘中所属行业/题材/个股最值得关注的消息催化(≤48字)，无则填无"},
                        "action_hint": {"type": "string", "description": "选股买入/观望视角的一句话超短线操作建议(≤34字)"},
                        "hold_advice": {"type": "string", "description": "持仓视角的一句话具体建议(≤38字，结合催化与V55.6+4%卖半抬保本/余半不封顶/防雷离场纪律)"},
                    },
                    "required": ["code", "verdict", "badge", "theme_core", "catalyst_stage", "summary", "risks", "catalysts", "weekend_or_sector_catalyst", "action_hint", "hold_advice"],
                },
            }
        },
        "required": ["items"],
    }

    system_inst = (
        "你是资深A股主板超短线风控官与资讯排雷专家，服务于一套6年实证量化选股系统。\n"
        "你的唯一职责是：结合【当日全市场主线涨停梯队 + 时效净噪后的个股公告(含高危正文excerpt) + 近5~14天新鲜新闻 + 当日龙虎榜净卖事实】对每只票做出精准、克制、不误杀、不拿旧闻瞎凑数的 4 档研判：\n"
        "1. RED_BLACK_SWAN（🔴硬黑天鹅）：实锤立案调查、退市/*ST风险、净资产为负风险提示(临近年报)、实控人留置、大额亏损暴雷、大股东清仓/大额减持窗口(≥2%)、财务造假。\n"
        "2. YELLOW_CAUTION（🟡警惕偏空）：近10天内股票交易异常波动/严重异动监管、并购/定增终止、近5天龙虎榜大幅净卖(latest_lhb_mine)、小额减持、解禁临近、未完结问询函。超过14天的已回复旧问询或旧龙虎榜不得作为警报依据！\n"
        "3. NEUTRAL（⚪无重大消息）：常规股东会/日常关联交易/无近端实质利好利空，或‘不存在立案/终止减持/完成减持’等否定式利空（严禁把否定句误判为黑天鹅！）。\n"
        "4. GOLD_CATALYST（🔥硬催化/防漏大肉）：仅在近14天内有明确业绩预增/扭亏/核心大单/回购增持/重磅政策直接点名时才可给 GOLD_CATALYST；若标的 track_key 为 DW_BOTH（分歧双响）或无近端实质利好仅靠行业泛涨停，禁止打 GOLD_CATALYST！\n"
        "5. 消息催化与持仓专属建议：请认真结合个股公告、新闻、个股电报(telegraphs)以及所属行业最新快讯(sector_telegraphs，含周末政策/涨价/重磅会议)，写清 weekend_or_sector_catalyst 与 catalysts；"
        "对每只股票都要给出接地气的 action_hint（买前建议）和 hold_advice（持仓建议）。当 is_holding=true 时，summary 与 hold_advice 必须站在已持仓者角度给出「拿住格局/冲高+4%卖半/盯5日线/趁反抽避险」的实用建议！\n"
        "6. 跨行业热点题材归因：判断 theme_core（真主线/分支/杂毛）时，请同时参考 market_context.hot_sectors（行业涨停梯队）与 market_context.hot_themes（当日跨行业热门概念题材）以及个股 matched_themes，避免将跨行业真题材核心误判为杂毛。\n"
        "7. 数据源异常防误判铁律：若某只股票 data_health.ann_status == 'failed'（东财与巨潮双源均异常），严禁断言「无重大雷」，必须在 summary 中明确注明「公告双源异常未核验，请人工复查」。\n"
        "严格纪律：绝不编造未查证的消息；优先引用公告正文excerpt中的真实比例/金额与具体日期；只用大白话中文；按输入股票逐只输出完整 JSON。"
    )

    compact_stocks = []
    for b in bundles:
        item_c: dict[str, Any] = {
            "code": b["code"],
            "name": b["name"],
            "industry": b["ind"],
            "sector_zt_cnt": int(b.get("sector_zt_cnt") or 0),
            "pools": b["pools"],
            "is_holding": bool(b.get("is_holding", False)),
            "hold_cost": b.get("hold_cost", 0),
            "hold_date": b.get("hold_date", ""),
            "track_key": b.get("track_key", ""),
            "price": b["price"],
            "buy_band": b["buy_band"],
            "announcements": b["announcements"][:6],
            "news": b["news"][:4],
            "telegraphs": b["telegraphs"][:3],
            "sector_telegraphs": (b.get("sector_telegraphs") or [])[:3],
            "matched_themes": (b.get("matched_themes") or [])[:3],
            "data_health": b.get("data_health") or {},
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
            "hot_themes": (market_context.get("hot_themes") or [])[:8],
        }

    payload_input = {
        "market_context": mkt_brief,
        "stocks": compact_stocks,
    }
    user_prompt = (
        f"当前北京时间：{today_str}。\n"
        "请结合当日大盘主线梯队(market_context)与每只股票的最新公告(含高危正文excerpt)/新鲜新闻/三源电报/当日龙虎榜事实，逐只做实时排雷与硬催化研判。\n"
        '仅输出合法 JSON 对象：{"items":[{"code":"6位代码","verdict":"RED_BLACK_SWAN|YELLOW_CAUTION|NEUTRAL|GOLD_CATALYST","badge":"带emoji短标签","theme_core":"真主线|分支|杂毛","catalyst_stage":"新催化|见光死预警|无","summary":"20-56字研判","risks":[],"catalysts":[],"action_hint":"≤28字建议"}]}。\n'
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
                with urllib.request.urlopen(req, timeout=35) as resp:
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
                    reason = "; ".join(degrade_reasons) if (use_search and not grounded and degrade_reasons) else ""
                    return out_map, model_name, grounded, reason
                break
            except urllib.error.HTTPError as he:
                err_body = ""
                try:
                    err_body = he.read().decode("utf-8", errors="replace")[:180]
                except Exception:
                    pass
                r_msg = f"HTTP_{he.code}:{model_name}(search={with_search}):{err_body[:80]}"
                print(f"[gemini_intel][warn] {r_msg} (try={retry_idx + 1}/2)", flush=True)
                if he.code in (401, 403):
                    degrade_reasons.append(r_msg)
                    auth_failed = True
                    break
                if he.code in (429, 503) and retry_idx == 0 and not with_search:
                    time.sleep(2.0)
                    continue
                degrade_reasons.append(r_msg)
                break
            except Exception as exc:
                r_msg = f"{type(exc).__name__}:{model_name}(search={with_search}):{str(exc)[:80]}"
                print(f"[gemini_intel][warn] {r_msg} (try={retry_idx + 1}/2)", flush=True)
                if retry_idx == 0:
                    time.sleep(1.2)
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
    ttl_minutes: int = 60,
    use_search: bool | None = None,
    market_context: dict[str, Any] | None = None,
) -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    """
    核心入口：为一组去重后的备战/持仓股票生成时效净噪公告+三源电报+最新龙虎榜 + Gemini 研判结果，并更新 docs/gemini_news_intel.json
    """
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if use_search is None:
        use_search = os.environ.get("GEMINI_ENABLE_SEARCH", "").strip().lower() in ("1", "true", "yes")
    cache = load_intel_cache()
    cached_items: dict[str, dict[str, Any]] = cache.get("items") or {}
    mkt_ctx = market_context if isinstance(market_context, dict) and market_context else extract_market_theme_context(None)
    sec_zt_map = mkt_ctx.get("sector_zt_map") if isinstance(mkt_ctx.get("sector_zt_map"), dict) else {}
    lhb_mines_map = mkt_ctx.get("lhb_mines_map") if isinstance(mkt_ctx.get("lhb_mines_map"), dict) else {}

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
        telegraphs = fetch_market_telegraphs(max_items=80)
        bundles: list[dict[str, Any]] = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=min(8, max(1, len(need_codes)))) as ex:
            hot_themes_ctx = mkt_ctx.get("hot_themes") if isinstance(mkt_ctx.get("hot_themes"), list) else []
            futs = {
                ex.submit(fetch_stock_news_bundle, dedup[c], telegraphs, sec_zt_map, lhb_mines_map, hot_themes_ctx): c
                for c in need_codes
            }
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
                            "track_key": "",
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
                    time.sleep(1.0)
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
                if cs not in ("周末/突发催化", "新催化", "持续发酵", "见光死预警", "无"):
                    cs = "无"
                m_c, gr_c = code_meta.get(c, (model_used or DEFAULT_MODELS[0], False))
                clean_anns = [{k: v for k, v in a.items() if k != "excerpt"} for a in (b.get("announcements") or [])[:5]]
                wk_cat = str(g.get("weekend_or_sector_catalyst") or "").strip()[:60]
                h_adv = str(g.get("hold_advice") or g.get("action_hint") or "").strip()[:56]
                rec = {
                    "code": c,
                    "name": b.get("name", c),
                    "verdict": str(g.get("verdict")),
                    "badge": str(g.get("badge") or "⚪AI已体检")[:18],
                    "theme_core": tc,
                    "catalyst_stage": cs,
                    "summary": str(g.get("summary") or "")[:84],
                    "risks": [str(x)[:68] for x in (g.get("risks") or [])[:2]],
                    "catalysts": [str(x)[:68] for x in (g.get("catalysts") or [])[:2]],
                    "weekend_or_sector_catalyst": wk_cat or "无",
                    "action_hint": str(g.get("action_hint") or "")[:50],
                    "hold_advice": h_adv,
                    "is_holding": bool(b.get("is_holding", False)),
                    "announcements": clean_anns,
                    "news": (b.get("news") or [])[:4],
                    "sector_telegraphs": (b.get("sector_telegraphs") or [])[:3],
                    "matched_themes": list(b.get("matched_themes") or [])[:3],
                    "data_health": dict(b.get("data_health") or {}),
                    "data_warning": "ANN_BOTH_FAILED" if (b.get("data_health") or {}).get("ann_status") == "failed" else "",
                    "source_mode": "gemini_api",
                    "search_grounded": bool(gr_c),
                    "model": m_c,
                    "analyzed_at": now_str,
                }
                if rec.get("data_warning") == "ANN_BOTH_FAILED" and rec.get("verdict") == "NEUTRAL":
                    rec["badge"] = "⚠️公告源异常待核"
                    if "未核验" not in rec.get("summary", "") and "异常" not in rec.get("summary", ""):
                        rec["summary"] = ("公告双源异常未核验：" + rec.get("summary", ""))[:84]
            else:
                rec = rule_fallback_verdict(b)
            result_map[c] = rec
            cached_items[c] = rec

        # 仅保留当前活跃标的（force全扫时彻底清理已退出选股池的历史过期票，杜绝僵尸缓存堆积）
        active_code_set = set(result_map.keys())
        if force and active_code_set:
            cached_items = {k: v for k, v in cached_items.items() if k in active_code_set}
        else:
            _fresh_cut = now_dt - datetime.timedelta(hours=36)
            pruned_items = {}
            for k, v in cached_items.items():
                if k in active_code_set:
                    pruned_items[k] = v
                elif isinstance(v, dict):
                    _ts_v = _parse_ts(str(v.get("analyzed_at") or ""))
                    if _ts_v and _ts_v >= _fresh_cut:
                        pruned_items[k] = v
            cached_items = pruned_items
        cache["active_codes"] = sorted(active_code_set)

        grounded_cnt = sum(1 for v in result_map.values() if isinstance(v, dict) and v.get("search_grounded"))
        cache["version"] = INTEL_VERSION
        cache["updated_at"] = now_str
        cache["model"] = model_used or "local_rule"
        cache["mode"] = "gemini_api" if gemini_out else "rule_fallback"
        cache["search_grounded"] = bool(search_grounded_any or grounded_cnt > 0)
        cache["search_grounded_cnt"] = grounded_cnt
        cache["degrade_reason"] = " | ".join(dict.fromkeys(degrade_reasons_all))[:260]
        _dh_list = [b.get("data_health") or {} for b in ordered_bundles]
        cache["source_health"] = {
            "ann_dual_ok": sum(1 for x in _dh_list if x.get("ann_status") == "dual_ok"),
            "ann_cninfo_fallback": sum(1 for x in _dh_list if x.get("ann_status") == "cninfo_fallback"),
            "ann_em_only": sum(1 for x in _dh_list if x.get("ann_status") == "em_only"),
            "ann_both_failed": sum(1 for x in _dh_list if x.get("ann_status") == "failed"),
            "news_ok": sum(1 for x in _dh_list if x.get("news_ok")),
            "telegraph_cnt": len(telegraphs),
            "hot_themes_source": str(mkt_ctx.get("hot_themes_source") or "unavailable"),
            "hot_themes_cnt": len(mkt_ctx.get("hot_themes") or []),
        }
        cache["market_context"] = {
            "trade_date": mkt_ctx.get("trade_date", ""),
            "up_ratio": mkt_ctx.get("up_ratio"),
            "zt_cnt": mkt_ctx.get("zt_cnt"),
            "dt_cnt": mkt_ctx.get("dt_cnt"),
            "hot_sectors": (mkt_ctx.get("hot_sectors") or [])[:6],
            "hot_themes": (mkt_ctx.get("hot_themes") or [])[:6],
            "hot_themes_source": str(mkt_ctx.get("hot_themes_source") or "unavailable"),
        }
        cache["items"] = cached_items
        save_intel_cache(cache)
        print(
            f"🤖 [{INTEL_VERSION} Gemini资讯排雷] 完成 {len(ordered_bundles)} 只"
            f"（Gemini命中 {len(gemini_out)} 只 · 模型={cache['model']} · 降级={cache['degrade_reason'] or '无'} · 耗时 {time.time() - t0:.1f}s）",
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
        "source_health": cache.get("source_health") or {},
        "has_api_key": bool(api_key),
    }
    return result_map, meta


def generate_daily_ai_evening_brief(
    state_obj: dict[str, Any] | None,
    review_summary: dict[str, Any] | None = None,
    intel_map: dict[str, dict[str, Any]] | None = None,
    holdings_obj: dict[str, Any] | None = None,
    timeout_sec: float = 18.0,
) -> dict[str, Any]:
    """
    V56.3: 15:20 盘后 300 字大白话总复盘 + 明日核心盯盘剧本
    把当日大盘情绪、主线梯队、在持股与明日备战池浓缩成老手口吻的极简晚报，超时/无 Key 秒退本地摘要。
    """
    mkt = extract_market_theme_context(state_obj)
    imap = intel_map if isinstance(intel_map, dict) else ((state_obj or {}).get("gemini_intel_map") or {})
    rsum = review_summary if isinstance(review_summary, dict) else {}
    h_map = holdings_obj if isinstance(holdings_obj, dict) else {}

    reds = [v for v in imap.values() if isinstance(v, dict) and v.get("verdict") == "RED_BLACK_SWAN"]
    golds = [v for v in imap.values() if isinstance(v, dict) and v.get("verdict") == "GOLD_CATALYST"]
    yels = [v for v in imap.values() if isinstance(v, dict) and v.get("verdict") == "YELLOW_CAUTION"]

    active_holds = [
        {"code": _norm_code(v.get("code") or k), "name": str(v.get("name") or k), "cost": v.get("hold_cost")}
        for k, v in h_map.items()
        if isinstance(v, dict) and not v.get("sold") and float(v.get("hold_cost") or 0) > 0
    ]

    hot_str = "、".join(f"{x['industry']}({x['zt_cnt']}板)" for x in (mkt.get("hot_sectors") or [])[:4]) or "暂无集中主线"
    up_r = mkt.get("up_ratio")
    dt_c = mkt.get("dt_cnt")
    zt_c = mkt.get("zt_cnt")
    fb_text = (
        f"今日市场广度 {up_r if up_r is not None else '--'}%（涨停 {zt_c or 0} / 跌停 {dt_c or 0}），主线集中在【{hot_str}】。"
        + (f"明日备战池检出硬雷 {len(reds)} 只（{'、'.join(x.get('name', x['code']) for x in reds[:3])}），切忌碰雷；" if reds else "明日备战池暂未检出硬黑天鹅；")
        + (f"硬催化关注 {'、'.join(x.get('name', x['code']) for x in golds[:3])}。" if golds else "明日按 09:25 竞价红盘率与委比承接决定是否开火，无共振管住手。")
    )
    fb_res = {
        "brief_text": fb_text,
        "tomorrow_mantra": "盯09:25红盘率与Db≤0.6轻筹前排，硬雷坚决不碰",
        "source": "local_fallback",
        "model": "local_rule",
    }

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return fb_res

    compact_pool = []
    for c, v in list(imap.items())[:14]:
        if not isinstance(v, dict):
            continue
        compact_pool.append({
            "code": c,
            "name": v.get("name", c),
            "verdict": v.get("verdict"),
            "badge": v.get("badge"),
            "theme_core": v.get("theme_core"),
            "summary": v.get("summary"),
        })

    schema = {
        "type": "object",
        "properties": {
            "brief_text": {"type": "string", "description": "180~280字大白话盘后总复盘，分3句话讲清：①今日大盘情绪与赚钱主线；②实盘持仓与明日池排雷/催化重点；③明日09:25开盘具体应对策略"},
            "tomorrow_mantra": {"type": "string", "description": "明日09:25一句话核心盯盘口令(≤28字)"},
        },
        "required": ["brief_text", "tomorrow_mantra"],
    }
    sys_inst = (
        "你是A股超短线交易老手，正在给战友写15:20盘后微信晚报。\n"
        "严禁官话套话、严禁编造数据、必须紧扣输入的大盘涨跌家数/涨停梯队/复盘统计/持仓和AI排雷明细。\n"
        "用接地气的大白话写出180~280字总结，帮战友20秒看懂今天怎么回事、明天09:25盯什么、躲什么。"
    )
    prompt = json.dumps(
        {
            "trade_date": mkt.get("trade_date", bj_now().strftime("%Y-%m-%d")),
            "market": {
                "up_ratio": up_r,
                "zt_cnt": zt_c,
                "dt_cnt": dt_c,
                "regime": mkt.get("e3_regime", ""),
                "hot_sectors": (mkt.get("hot_sectors") or [])[:6],
                "hot_themes": (mkt.get("hot_themes") or [])[:6],
            },
            "today_review": {
                "tracked": rsum.get("total_tracked", 0),
                "hits": rsum.get("hit_count", 0),
                "win_rate": rsum.get("win_rate_pct", 0),
                "avg_pnl": rsum.get("avg_pnl_pct", 0),
            },
            "holdings": active_holds[:5],
            "tomorrow_pool_intel": compact_pool,
        },
        ensure_ascii=False,
    )

    for m_name in ("gemini-3.5-flash-lite", "gemini-helium"):
        body = {
            "model": m_name,
            "system_instruction": sys_inst,
            "input": f"请根据以下今日盘后真源数据生成晚报 JSON：\n{prompt}",
            "store": False,
            "generation_config": {"thinking_level": "minimal"},
            "response_format": {"type": "text", "mime_type": "application/json", "schema": schema},
        }
        req = urllib.request.Request(
            INTERACTIONS_ENDPOINTS[0],
            data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
            headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
                resp_obj = json.loads(resp.read().decode("utf-8", errors="replace"))
            raw_txt, _ = _extract_interaction_text(resp_obj)
            parsed = _extract_json_object(raw_txt)
            if isinstance(parsed, dict) and str(parsed.get("brief_text") or "").strip():
                return {
                    "brief_text": str(parsed["brief_text"]).strip()[:340],
                    "tomorrow_mantra": str(parsed.get("tomorrow_mantra") or fb_res["tomorrow_mantra"]).strip()[:42],
                    "source": "gemini_api",
                    "model": m_name,
                }
        except Exception as exc:
            print(f"[gemini_intel][warn] 15:20 AI晚报生成异常({m_name}): {str(exc)[:70]}", flush=True)
    return fb_res


def explain_holding_move_fast(
    code: str,
    name: str,
    ind: str,
    pnl_pct: float,
    chg_pct: float,
    trigger_headline: str,
    raw_news: list[dict[str, Any]] | None = None,
    timeout_sec: float = 8.0,
) -> str:
    """
    V56.3: 盘中持仓触发风险/急跌告警时的 8 秒极速 AI 解因（判断突发个股利空 vs 情绪假摔）
    """
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    c = _norm_code(code)
    if not api_key or not c:
        return ""
    nm = str(name or c).strip()
    nm_clean = nm.replace("*", "").replace("ST", "").strip()
    rel_tele = []
    for it in (raw_news or []):
        txt = f"{it.get('title', '')} {it.get('text', '')}"
        if (c in txt) or (len(nm_clean) >= 2 and nm_clean in txt) or (len(str(ind or "")) >= 2 and str(ind) in txt):
            rel_tele.append(str(it.get("title") or txt)[:72])
            if len(rel_tele) >= 4:
                break
    anns = fetch_stock_announcements(c, max_items=3)
    schema = {
        "type": "object",
        "properties": {
            "cause_type": {"type": "string", "enum": ["个股突发利空", "板块情绪带崩", "技术洗盘波动", "无明显消息"]},
            "one_line": {"type": "string", "description": "一句话大白话解因+应对提醒(≤42字)"},
        },
        "required": ["cause_type", "one_line"],
    }
    prompt = json.dumps(
        {
            "stock": f"{nm}({c})",
            "industry": ind,
            "chg_pct": round(float(chg_pct or 0.0), 2),
            "hold_pnl_pct": round(float(pnl_pct or 0.0), 2),
            "trigger": str(trigger_headline or "")[:60],
            "recent_announcements": [{k: v for k, v in a.items() if k != "excerpt"} for a in anns],
            "intraday_telegraphs": rel_tele,
        },
        ensure_ascii=False,
    )
    body = {
        "model": "gemini-3.5-flash-lite",
        "system_instruction": "你是A股盘中持仓风控助手。基于给定公告与盘中电报，用一句话区分是【个股突发利空】还是【板块情绪带崩/无明显消息】，绝不编造消息，只输出JSON。",
        "input": f"请极速解因持仓异动：\n{prompt}",
        "store": False,
        "generation_config": {"thinking_level": "minimal"},
        "response_format": {"type": "text", "mime_type": "application/json", "schema": schema},
    }
    req = urllib.request.Request(
        INTERACTIONS_ENDPOINTS[0],
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            resp_obj = json.loads(resp.read().decode("utf-8", errors="replace"))
        raw_txt, _ = _extract_interaction_text(resp_obj)
        parsed = _extract_json_object(raw_txt)
        if isinstance(parsed, dict) and parsed.get("one_line"):
            return f"[{parsed.get('cause_type', 'AI解因')}] {str(parsed['one_line']).strip()[:48]}"
    except Exception:
        pass
    return ""


def _lookup_anchor_meta(code: str, anchor_cache: dict[str, Any]) -> tuple[str, str, float]:
    arr = anchor_cache.get(code)
    if isinstance(arr, list) and len(arr) >= 10:
        return code, str(arr[9] or "").strip(), float(arr[0] or 0.0)
    return code, "", 0.0


def collect_active_stocks_from_state(state_obj: dict[str, Any], holdings_path: str = "holdings.json") -> list[dict[str, Any]]:
    """从 state_obj 全部 9 大池、实盘持仓及环境变量 GEMINI_EXTRA_CODES 提取待体检股票列表（持仓最高优先，上限 32 只）"""
    stocks: list[dict[str, Any]] = []
    anchor_map: dict[str, Any] = {}
    try:
        ap = Path("docs/daily_anchor_lite.json")
        if ap.exists():
            ao = json.loads(ap.read_text(encoding="utf-8"))
            if isinstance(ao, dict) and isinstance(ao.get("map"), dict):
                anchor_map = ao["map"]
    except Exception:
        anchor_map = {}

    def _add(it: dict[str, Any], pool_cn: str, is_hold: bool = False):
        c = _norm_code(it.get("code"))
        if not c:
            return
        _, anc_ind, anc_px = _lookup_anchor_meta(c, anchor_map)
        ind_v = str(it.get("ind") or it.get("real_industry") or it.get("hy_name") or anc_ind or "")
        stocks.append(
            {
                "code": c,
                "name": str(it.get("name") or c),
                "ind": ind_v,
                "sector_zt_cnt": it.get("sector_zt_cnt"),
                "pools": [pool_cn],
                "is_holding": bool(is_hold or it.get("is_holding") or (pool_cn == "实盘持仓")),
                "hold_cost": float(it.get("hold_cost") or 0),
                "hold_date": str(it.get("hold_date") or ""),
                "track_key": str(it.get("track_key") or ""),
                "price": it.get("price") or it.get("prev_close") or anc_px or 0,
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
                        _add(h, "实盘持仓", is_hold=True)
            elif isinstance(hd, dict):
                for k, h in hd.items():
                    if isinstance(h, dict) and not h.get("sold"):
                        h2 = dict(h, code=h.get("code") or k)
                        _add(h2, "实盘持仓", is_hold=True)
    except Exception:
        pass

    extra_raw = os.environ.get("GEMINI_EXTRA_CODES", "").strip()
    if extra_raw:
        for tok in re.split(r"[,;\s]+", extra_raw):
            c6 = _norm_code(tok)
            if c6:
                _add({"code": c6, "name": c6}, "实盘持仓", is_hold=True)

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
    for it in state_obj.get("xushi_tail_pool") or []:
        if isinstance(it, dict):
            _add(it, "14:50尾盘蓄势")
    for it in ((state_obj.get("auction_dual_core") or {}).get("items")) or []:
        if isinstance(it, dict):
            _add(it, "竞价双核")

    merged: dict[str, dict[str, Any]] = {}
    for s in stocks:
        c = s["code"]
        if c not in merged:
            if len(merged) >= 32:
                continue
            merged[c] = s
        else:
            merged[c]["pools"] = list(dict.fromkeys(merged[c]["pools"] + s["pools"]))
            if s.get("is_holding"):
                merged[c]["is_holding"] = True
            if (not merged[c].get("name") or merged[c].get("name") == c) and s.get("name") and s.get("name") != c:
                merged[c]["name"] = s["name"]
            if not merged[c].get("ind") and s.get("ind"):
                merged[c]["ind"] = s["ind"]
            if not merged[c].get("track_key") and s.get("track_key"):
                merged[c]["track_key"] = s["track_key"]
            if merged[c].get("is_gray") and not s.get("is_gray"):
                merged[c]["is_gray"] = False
    return list(merged.values())


def enrich_state_with_gemini_intel(state_obj: dict[str, Any], force: bool = False, ttl_minutes: int = 60) -> dict[str, Any]:
    """将 Gemini 实时新闻公告排雷结果挂接到 state_obj 的所有池子和顶层字段"""
    if not isinstance(state_obj, dict):
        return state_obj
    try:
        stocks = collect_active_stocks_from_state(state_obj)
        mkt_ctx = extract_market_theme_context(state_obj)
        intel_map, meta = analyze_stocks_intel(stocks, force=force, ttl_minutes=ttl_minutes, market_context=mkt_ctx)
        state_obj["gemini_intel_map"] = intel_map
        state_obj["gemini_intel_meta"] = meta

        for list_key in ("rows", "kw_resonance_pool", "anti_nuke_longleg_pool", "xushi_tail_pool"):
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
    warn_neuts = [x for x in neuts if x.get("data_warning") == "ANN_BOTH_FAILED"]
    clean_neuts = [x for x in neuts if x.get("data_warning") != "ANN_BOTH_FAILED"]
    if warn_neuts:
        wn_str = "、".join(f"{x.get('name', x['code'])}({x['code']})" for x in warn_neuts[:8])
        lines.append(f"- **⚠️ 公告双源异常未核验（{len(warn_neuts)}只·请手动复查公告）**：{wn_str}")
    neuts = clean_neuts
    if neuts:
        clean_str = "、".join(f"{x.get('name', x['code'])}({x['code']})" for x in neuts[:10])
        lines.append(f"- **⚪ 体检无明显硬雷（{len(neuts)}只）**：{clean_str}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="V56.3 Gemini 实时个股新闻公告排雷与大白话复盘引擎")
    parser.add_argument("--force", action="store_true", help="强制忽略缓存重新调用 Gemini 分析")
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

