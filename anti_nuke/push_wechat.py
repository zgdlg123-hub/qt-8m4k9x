"""
PushPlus 微信 09:26 方案 A（稳健翻倍共振双核）秒报推送模块
核心一眼看懂：
  - 🔥 多票共振日开火 (≥2只)：推黄金1仓 + 黄金2仓（各50%）+ 精确挂买价 & SW3 四线价格
  - ⚪ 孤立日警告 (仅1只)：明确告知「7年实证孤立日胜率48%亏钱，今日不开仓」
  - ⚪ 无达标 (0只) / 🔴 跌停熔断 (≥30只)：安心空仓休息
"""

import json
import os
import time
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_JSON = os.path.join(BASE_DIR, "output", "latest.json")
MOBILE_URL = "https://zgdlg123-hub.github.io/qt-8m4k9x/anti_nuke/"
DW_URL = "https://zgdlg123-hub.github.io/qt-8m4k9x/"
PUSHPLUS_TOPIC = os.environ.get("PUSHPLUS_TOPIC", "001").strip()


def _post_pushplus_with_retry(token: str, title: str, html_body: str, topic: str = "") -> bool:
    ch_lbl = f"001选股群(topic={topic})" if topic else "个人微信(保底)"
    body_obj = {
        "token": token.strip(),
        "title": str(title)[:95],
        "content": html_body,
        "template": "html",
    }
    if topic:
        body_obj["topic"] = str(topic).strip()
    payload = json.dumps(body_obj, ensure_ascii=False).encode("utf-8")
    for att in range(3):
        try:
            req = urllib.request.Request(
                "https://www.pushplus.plus/send",
                data=payload,
                headers={"Content-Type": "application/json; charset=utf-8"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                raw_txt = resp.read().decode("utf-8", errors="ignore")
                try:
                    res = json.loads(raw_txt)
                except Exception:
                    res = {}
                code = res.get("code")
                print(f"[PushPlus][{ch_lbl}] attempt={att+1} code={code} msg={res.get('msg', '')}", flush=True)
                if code == 200:
                    return True
        except Exception as exc:
            print(f"[PushPlus][{ch_lbl}] attempt={att+1} error={exc}", flush=True)
        if att < 2:
            time.sleep(38)
    return False


def send_pushplus(json_path: str = DEFAULT_JSON) -> None:
    token = os.environ.get("PUSHPLUS_TOKEN", "").strip()
    if not token:
        print("[SKIP] 未检测到 PUSHPLUS_TOKEN 环境变量，跳过微信推送。")
        return

    if not os.path.exists(json_path):
        print(f"[SKIP] 未找到选股结果文件: {json_path}")
        return

    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    m = data.get("market", {})
    items = data.get("items", [])
    dt = m.get("date", "")
    tm = m.get("scanned_at", "")
    temp = m.get("temp", 50)
    cb = bool(m.get("circuit_breaker", False))
    res_cnt = int(m.get("resonance_count", len(items)) or 0)
    is_res = bool(m.get("is_resonance_day", res_cnt >= 2))

    if cb:
        title = f"🔴 {dt} 09:25 股灾跌停熔断｜今日空仓不买"
        header = (
            f"<p style='color:#cf1322;font-weight:bold;'>"
            f"⚠️ 全市场跌停 {m.get('limit_down_count',0)} 只（≥30只熔断线），今日强制休战保命！</p>"
        )
    elif res_cnt == 0:
        title = f"⚪ {dt} 09:25 方案A出票 0 只｜安心空仓"
        header = (
            f"<p>时间 {dt} {tm} ｜ 情绪温度 <b>{temp}</b>（涨停 {m.get('limit_up_count',0)} / 跌停 {m.get('limit_down_count',0)}）<br>"
            f"今日无股票同时通过「极品P2跳空双盾 / 极品P3微盘≤25亿双盾」，空仓等待下一次共振日。</p>"
        )
    elif not is_res:
        only = items[0]
        title = f"⚪ {dt} 09:25 孤立日(仅1只 {only['name']})｜铁律不开仓"
        header = (
            f"<p style='color:#8c6d1f;background:#fffbe6;border:1px solid #ffe58f;padding:8px;border-radius:6px;'>"
            f"<b>⚠️ 孤立日陷阱警报（仅 1 只达标 &lt; 2只共振线）</b><br>"
            f"7年 489 万根 K 线实证：孤立日胜率仅 48% 且为负收益，今日严禁开仓，仅作复盘观察！</p>"
        )
    else:
        top1 = items[0]
        top2 = items[1] if len(items) > 1 else None
        pair_txt = f"{top1['name']} + {top2['name']}" if top2 else top1["name"]
        title = f"🔥 {dt} 09:25 共振日开火({res_cnt}只)｜黄金仓 {pair_txt}"
        header = (
            f"<p style='color:#135200;background:#f6ffed;border:1px solid #b7eb8f;padding:8px;border-radius:6px;'>"
            f"<b>🔥 多票共振日触发（今日共 {res_cnt} 只达标 ≥ 2只）！</b><br>"
            f"7年实证：共振日胜率 <b>69%~74% / PF 3.0~4.1</b> · 2槽制各50%锁定前2名，买入后立刻挂好 SW3 条件单！<br>"
            f"时间 {dt} {tm} ｜ 涨停 {m.get('limit_up_count',0)} / 跌停 {m.get('limit_down_count',0)}</p>"
        )

    cards = []
    for idx, it in enumerate(items[:4], 1):
        adv = it.get("advice", {})
        hits_str = " / ".join(it.get("hits", []))
        bg = "#fffbe6" if idx == 1 and is_res else ("#fff1f0" if idx == 2 and is_res else "#fafafa")
        border = "#f5b942" if idx == 1 and is_res else ("#ffa39e" if idx == 2 and is_res else "#ddd")
        cards.append(
            f"<div style='border:1px solid {border};border-radius:8px;padding:10px;margin:8px 0;background:{bg};'>"
            f"<div><b>#{idx} [{adv.get('priority_label','观察')}] {it['name']} ({it['code']})</b> · 掐尖分 <b>{it['score']}</b></div>"
            f"<div style='font-size:12px;color:#333;margin-top:3px;'>引擎：<b>{hits_str}</b> ｜ 市值 {it.get('fmv_yi',0):.0f}亿 ｜ ov05={it.get('ov05',0):.1f}%</div>"
            f"<div style='margin-top:5px;color:#cf1322;'><b>挂买价：¥{adv.get('limit_price', it.get('open',0)):.2f}</b>（今开 {it['gap_pct']:+.2f}%）｜ "
            f"放弃线 &lt;¥{adv.get('abandon_price',0):.2f}</div>"
            f"<div style='font-size:12px;color:#1d39c4;margin-top:4px;'>"
            f"📌 <b>SW3条件单</b>：+4%卖半 <b>¥{adv.get('sw3_half_price',0):.2f}</b>(余半保本 ¥{adv.get('sw3_be_price',0):.2f}) ｜ "
            f"+7%全清 <b>¥{adv.get('sw3_full_price',0):.2f}</b> ｜ -6.5%核损 ¥{adv.get('sw3_nuke_price',0):.2f}"
            f"</div>"
            f"<div style='font-size:11px;color:#666;margin-top:4px;'>"
            f"09:25盘口：委比 {it['weibi']:+.1f}%（{it.get('temperament','-')}）｜ 承接 {it.get('chengjie',0):.2f}% ｜ "
            f"双盾：60日{it.get('g60',0):+.0f}% / 5日{it.get('g5',0):+.0f}% / 偏MA20 {it.get('bias20',0):+.0f}%"
            f"</div></div>"
        )

    footer = (
        f"<p style='margin-top:12px;'>"
        f"📱 <a href='{MOBILE_URL}'>打开三星 Fold 8 Ultra 方案A双屏作战台（含 K 线 + SW3 模拟盘）</a><br>"
        f"🔬 <a href='{DW_URL}'>打开 qt-8m4k9x V55.6 超级驾驶舱</a>"
        f"</p>"
    )
    html_body = header + "".join(cards) + footer

    tokens = [t.strip() for t in token.replace(";", ",").split(",") if t.strip()]
    for tok in tokens:
        if PUSHPLUS_TOPIC:
            ok_grp = _post_pushplus_with_retry(tok, title, html_body, topic=PUSHPLUS_TOPIC)
            time.sleep(1.2)
            ok_per = _post_pushplus_with_retry(tok, title, html_body, topic="")
            print(
                f"[PushPlus][双通道回执] 群组(topic={PUSHPLUS_TOPIC})={'✅成功' if ok_grp else '❌失败'} | "
                f"个人微信={'✅成功' if ok_per else '❌失败'}",
                flush=True,
            )
        else:
            _post_pushplus_with_retry(tok, title, html_body, topic="")


if __name__ == "__main__":
    import sys
    path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_JSON
    send_pushplus(path)
