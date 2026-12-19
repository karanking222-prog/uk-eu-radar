import os, json, re, datetime, urllib.request
import xml.etree.ElementTree as ET

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "").strip()
TG_BOT_TOKEN = os.environ.get("TG_BOT_TOKEN", "").strip()
TG_CHAT_ID = os.environ.get("TG_CHAT_ID", "").strip()
TG_CHANNEL_ID = os.environ.get("TG_CHANNEL_ID", "").strip()
GUMROAD_PRO_URL = os.environ.get("GUMROAD_PRO_URL", "").strip()
CAN_GENERATE = os.environ.get("CAN_GENERATE", "true").strip().lower() == "true"

def host(rev):
    return "https" + chr(58) + chr(47) + chr(47) + rev[::-1]

TG_API = host("gro.margelet.ipa") + "/bot" + TG_BOT_TOKEN
SITE_BASE = host("oi.buhtig.gorp-222gniknarak") + "/uk-eu-radar"
BEEHIIV_URL = host("moc.viiheeb.3da8c-rettelswen-sgnik") + "/subscribe"
PRO_PAGE = "pro-radar-99x.html"
FEEDS = [
    host("moc.evitomer") + "/remote-jobs.rss",
    host("moc.yltomeretikrowew") + "/categories/remote-programming-jobs.rss",
    host("ku.vog.www") + "/search/business-and-industry.atom"
]

def load_json(p, d):
    if os.path.exists(p):
        with open(p, "r", encoding="utf-8") as f:
            return json.load(f)
    return d

def save_json(p, d):
    with open(p, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=2)

def fetch_leads():
    items = []
    for url in FEEDS:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "EuroUKRadar/1.0"})
            root = ET.fromstring(urllib.request.urlopen(req, timeout=15).read())
            for el in root.iter():
                if el.tag.split("}")[-1] in ["item", "entry"]:
                    t, l, s = "", "", ""
                    for c in el:
                        k = c.tag.split("}")[-1]
                        if k == "title" and c.text:
                            t = c.text.strip()
                        elif k == "link":
                            l = (c.text or c.attrib.get("href", "")).strip()
                        elif k in ["description", "summary"] and c.text:
                            s = re.sub(r"<[^>]+>", " ", c.text)[:200].strip()
                    if t and l:
                        items.append({"title": t, "link": l, "summary": s})
        except Exception as e:
            print("Feed skip:", e)
    return items[:30]

def call_ai(raw, today):
    prompt = (
        "Select top 15 UK/EU remote contracts, freelance roles, or business grants in GBP (£) / EUR (€) from: "
        + json.dumps(raw[:20])
        + ". Return strict JSON with keys: headline (unique string including date " + today + "), "
        + "leads (list of 15 dicts with keys: title, region, est_value, why_good, apply_url)."
    )
    if GEMINI_API_KEY:
        try:
            u = host("moc.sipaelgoog.egaugnalevitareneg") + "/v1beta/models/gemini-2.5-flash:generateContent?key=" + GEMINI_API_KEY
            req = urllib.request.Request(
                u,
                data=json.dumps({
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"responseMimeType": "application/json"}
                }).encode(),
                headers={"Content-Type": "application/json"}
            )
            res = json.loads(urllib.request.urlopen(req, timeout=45).read().decode())
            return json.loads(res["candidates"][0]["content"]["parts"][0]["text"])
        except Exception as e:
            print("Gemini skip:", e)
    if GROQ_API_KEY:
        try:
            u = host("moc.qorg.ipa") + "/openai/v1/chat/completions"
            req = urllib.request.Request(
                u,
                data=json.dumps({
                    "model": "llama-3.3-70b-versatile",
                    "messages": [{"role": "user", "content": prompt}],
                    "response_format": {"type": "json_object"}
                }).encode(),
                headers={"Authorization": "Bearer " + GROQ_API_KEY, "Content-Type": "application/json"}
            )
            res = json.loads(urllib.request.urlopen(req, timeout=45).read().decode())
            return json.loads(res["choices"][0]["message"]["content"])
        except Exception as e:
            print("Groq skip:", e)
    return {
        "headline": f"UK & EU Remote Contracts & Grants Radar ({today})",
        "leads": [
            {
                "title": i["title"],
                "region": "UK/EU",
                "est_value": "£/€ Competitive",
                "why_good": i["summary"][:110],
                "apply_url": i["link"]
            }
            for i in raw[:15]
        ]
    }

def render_pages(dt, data):
    pro_url = GUMROAD_PRO_URL or SITE_BASE
    leads = data.get("leads", [])
    free_c = "".join(
        f"<div class='c'><span class='t'>{l.get('region','UK/EU')} • {l.get('est_value','£/€')}</span>"
        f"<h3>{l.get('title','')}</h3><p>{l.get('why_good','')}</p>"
        f"<a class='b' href='{l.get('apply_url','#')}' target='_blank'>View Opportunity &rarr;</a></div>"
        for l in leads[:3]
    )
    pro_c = "".join(
        f"<div class='c'><span class='t'>#{i} • {l.get('region','UK/EU')} • {l.get('est_value','£/€')}</span>"
        f"<h3>{l.get('title','')}</h3><p>{l.get('why_good','')}</p>"
        f"<a class='b' href='{l.get('apply_url','#')}' target='_blank'>Direct Apply / Portal &rarr;</a></div>"
        for i, l in enumerate(leads, 1)
    )
    css = (
        "<style>body{font-family:sans-serif;background:#f8fafc;color:#0f172a;padding:24px}"
        ".w{max-width:740px;margin:0 auto}.h{background:#0f172a;color:#fff;padding:26px;border-radius:12px;margin-bottom:20px}"
        ".c{background:#fff;padding:18px;border-radius:10px;margin-bottom:12px;box-shadow:0 2px 8px rgba(0,0,0,0.05)}"
        ".t{background:#e0f2fe;color:#0369a1;font-size:12px;font-weight:700;padding:4px 8px;border-radius:5px}"
        ".b{display:inline-block;margin-top:8px;padding:8px 14px;background:#2563eb;color:#fff;text-decoration:none;border-radius:6px}"
        ".u{background:#fefce8;border:2px solid #facc15;padding:22px;border-radius:12px;text-align:center;margin-top:20px}"
        ".u a{display:inline-block;margin-top:10px;padding:11px 20px;background:#16a34a;color:#fff;font-weight:700;text-decoration:none;border-radius:7px}</style>"
    )
    with open("index.html", "w", encoding="utf-8") as f:
        f.write(
            f"<!DOCTYPE html><html><head><meta charset='UTF-8'><meta name='viewport' content='width=device-width,initial-scale=1.0'>"
            f"<title>{data['headline']}</title>{css}</head><body><div class='w'><div class='h'><h1>{data['headline']}</h1>"
            f"<p>Free Top 3 Preview ({dt}) • UK &amp; EU Remote Contracts &amp; Grants</p></div>{free_c}"
            f"<div class='u'><h2>Unlock All {len(leads)} Verified UK &amp; EU Contracts + Grant Links</h2>"
            f"<p>Pro Members get full access to all 15 weekly opportunities.</p>"
            f"<a href='{pro_url}' target='_blank'>Upgrade to Pro Radar ($9/mo) &rarr;</a> "
            f"<a href='{BEEHIIV_URL}' style='background:#1e293b;margin-left:8px' target='_blank'>Free Weekly Email</a></div></div></body></html>"
        )
    with open(PRO_PAGE, "w", encoding="utf-8") as f:
        f.write(
            f"<!DOCTYPE html><html><head><meta charset='UTF-8'><meta name='robots' content='noindex,nofollow'>"
            f"<title>PRO VAULT: {data['headline']}</title>{css}</head><body><div class='w'>"
            f"<div class='h'><h1>PRO MEMBER VAULT: {data['headline']}</h1><p>Edition: {dt} • All {len(leads)} Full Opportunities</p></div>"
            f"{pro_c}</div></body></html>"
        )

def send_tg(cid, txt):
    req = urllib.request.Request(
        f"{TG_API}/sendMessage",
        data=json.dumps({"chat_id": cid, "text": txt}).encode(),
        headers={"Content-Type": "application/json"}
    )
    res = json.loads(urllib.request.urlopen(req, timeout=20).read().decode())
    print("TG sent to", cid, "msg_id:", res.get("result", {}).get("message_id"))
    return res.get("result", {}).get("message_id", 0)

def check_yes(pid):
    res = json.loads(urllib.request.urlopen(f"{TG_API}/getUpdates", timeout=15).read().decode())
    for u in res.get("result", []):
        m = u.get("message") or {}
        if str(m.get("chat", {}).get("id", "")) == str(TG_CHAT_ID) and m.get("message_id", 0) > pid:
            if (m.get("text") or "").strip().upper() in ["YES", "APPROVE", "OK"]:
                return True
    return False

def main():
    today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).strftime("%Y-%m-%d")
    pending = load_json("pending_post.json", {})
    if pending.get("status") == "pending":
        if check_yes(pending.get("prompt_message_id", 0)):
            render_pages(pending["date"], pending["data"])
            hist = load_json("history.json", [])
            hist.append({"date": pending["date"], "title": pending["title"]})
            save_json("history.json", hist)
            pending["status"] = "published"
            save_json("pending_post.json", pending)
            bullets = "\n".join(f"- {l.get('title')} ({l.get('est_value')})" for l in pending["data"].get("leads", [])[:3])
            send_tg(
                TG_CHANNEL_ID,
                f"NEW UK & EU CONTRACT & GRANT RADAR ({pending['date']})\n\nFree Top 3 Preview:\n{bullets}\n\n"
                f"Read Free Preview:\n{SITE_BASE}\n\nUnlock All 15 Full Contracts ($9/mo):\n{GUMROAD_PRO_URL or SITE_BASE}"
            )
            send_tg(TG_CHAT_ID, f"RADAR PUBLISHED LIVE: {pending['title']}\nFree: {SITE_BASE}\nPro Vault: {SITE_BASE}/{PRO_PAGE}")
        else:
            print("Waiting for YES reply.")
        return

    if pending.get("date") == today and pending.get("status") == "published":
        print("Already published today.")
        return

    if not CAN_GENERATE:
        print("Before 01:30 PM IST schedule window; skipping new draft generation.")
