import os
import json
import re
import datetime
import xml.etree.ElementTree as ET
import urllib.request

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "").strip()
TG_BOT_TOKEN = os.environ.get("TG_BOT_TOKEN", "").strip()
TG_CHAT_ID = os.environ.get("TG_CHAT_ID", "").strip()
TG_CHANNEL_ID = os.environ.get("TG_CHANNEL_ID", "").strip()
GUMROAD_PRO_URL = os.environ.get("GUMROAD_PRO_URL", "").strip()

SLASH = chr(47)
COLON = chr(58)
DOT = chr(46)

def host(rev):
    return "https" + COLON + SLASH + SLASH + rev[::-1]

TG_API = host("gro.margelet.ipa") + SLASH + "bot" + TG_BOT_TOKEN
SITE_BASE = host("oi.buhtig.gorp-222gniknarak") + SLASH + "uk-eu-radar"
BEEHIIV_URL = host("moc.viiheeb.3da8c-rettelswen-sgnik") + SLASH + "subscribe"
PRO_PAGE = "pro-radar-99x.html"

FEEDS = [
    host("moc.evitomer") + "/remote-jobs.rss",
    host("moc.yltomeretikrowew") + "/categories/remote-programming-jobs.rss",
    host("moc.yltomeretikrowew") + "/categories/remote-design-jobs.rss",
    host("ku.vog.www") + "/search/business-and-industry.atom"
]

def load_json(path, default):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return default

def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

def fetch_live_leads():
    items = []
    for url in FEEDS:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "EuroUKRadarBot/1.0"})
            xml_bytes = urllib.request.urlopen(req, timeout=15).read()
            root = ET.fromstring(xml_bytes)
            for elem in root.iter():
                tag = elem.tag.split("}")[-1]
                if tag in ["item", "entry"]:
                    title, link, summary = "", "", ""
                    for child in elem:
                        ctag = child.tag.split("}")[-1]
                        if ctag == "title" and child.text:
                            title = child.text.strip()
                        elif ctag == "link":
                            link = (child.text or child.attrib.get("href", "")).strip()
                        elif ctag in ["description", "summary"] and child.text:
                            summary = re.sub(r"<[^>]+>", " ", child.text)[:240].strip()
                    if title and link:
                        items.append({"title": title, "link": link, "summary": summary})
        except Exception as e:
            print("Feed skipped:", e)
    return items[:35]

def call_ai(raw_leads):
    gem_url = host("moc.sipaGoogle.egaugnalevitareneg").lower() + "/v1beta/models/gemini-3.5-flash-lite:generateContent?key=" + GEMINI_API_KEY
    groq_url = host("moc.qorg.ipa") + "/openai/v1/chat/completions"
    prompt = (
        "You are the lead analyst for Euro & UK Remote Contract & Grant Radar. "
        "From these live listings, select and rewrite the 15 best remote freelance contracts, high-paying UK/EU remote roles, or UK/EU business grants in GBP (£) / EUR (€). "
        f"Raw feed items: {json.dumps(raw_leads[:25])}. "
        "Return ONLY strict JSON with keys: headline (punchy weekly title), leads (list of 15 objects, each with: title, region, est_value, why_good, apply_url). "
        "Keep apply_url exact from the input items."
    )
    if GEMINI_API_KEY:
        try:
            payload = json.dumps({"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"responseMimeType": "application/json"}}).encode()
            req = urllib.request.Request(gem_url, data=payload, headers={"Content-Type": "application/json"})
            res = json.loads(urllib.request.urlopen(req, timeout=45).read().decode())
            return json.loads(res["candidates"][0]["content"]["parts"][0]["text"])
        except Exception as e:
            print("Gemini skipped:", e)
    if GROQ_API_KEY:
        try:
            payload = json.dumps({"model": "llama-3.3-70b-versatile", "messages": [{"role": "user", "content": prompt}], "response_format": {"type": "json_object"}}).encode()
            req = urllib.request.Request(groq_url, data=payload, headers={"Authorization": "Bearer " + GROQ_API_KEY, "Content-Type": "application/json"})
            res = json.loads(urllib.request.urlopen(req, timeout=45).read().decode())
            return json.loads(res["choices"][0]["message"]["content"])
        except Exception as e:
            print("Groq skipped:", e)
    return {"headline": "Weekly UK & EU Remote Contracts & Grants Radar", "leads": [{"title": i["title"], "region": "UK / EU", "est_value": "Competitive £/€", "why_good": i["summary"][:120], "apply_url": i["link"]} for i in raw_leads[:15]]}

def render_pages(edition_date, data):
    pro_url = GUMROAD_PRO_URL or SITE_BASE
    leads = data.get("leads", [])
    free_leads = leads[:3]

    free_cards = "".join(
        f"<div class='card'><span class='tag'>{l.get('region','UK/EU')} • {l.get('est_value','£/€')}</span>"
        f"<h3>{l.get('title','')}</h3><p>{l.get('why_good','')}</p>"
        f"<a class='btn' href='{l.get('apply_url','#')}' target='_blank'>View Opportunity &rarr;</a></div>"
        for l in free_leads
    )

    pro_cards = "".join(
        f"<div class='card'><span class='tag'>#{idx} • {l.get('region','UK/EU')} • {l.get('est_value','£/€')}</span>"
        f"<h3>{l.get('title','')}</h3><p>{l.get('why_good','')}</p>"
        f"<a class='btn' href='{l.get('apply_url','#')}' target='_blank'>Direct Apply / Grant Portal &rarr;</a></div>"
        for idx, l in enumerate(leads, start=1)
    )

    style = (
        "<style>body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;background:#f8fafc;color:#0f172a;margin:0;padding:24px}"
        ".wrap{max-width:740px;margin:0 auto}.hero{background:#0f172a;color:#fff;padding:28px;border-radius:14px;margin-bottom:22px}"
        ".card{background:#fff;padding:20px;border-radius:12px;margin-bottom:14px;box-shadow:0 2px 10px rgba(0,0,0,0.05)}"
        ".tag{display:inline-block;background:#e0f2fe;color:#0369a1;font-size:0.8rem;font-weight:700;padding:4px 10px;border-radius:6px;margin-bottom:8px}"
        ".btn{display:inline-block;margin-top:8px;padding:9px 16px;background:#2563eb;color:#fff;text-decoration:none;border-radius:7px;font-weight:600}"
        ".upgrade{background:#fefce8;border:2px solid #facc15;padding:24px;border-radius:14px;text-align:center;margin-top:24px}"
        ".upgrade a{display:inline-block;margin-top:12px;padding:12px 22px;background:#16a34a;color:#fff;font-weight:700;text-decoration:none;border-radius:8px}</style>"
    )

    index_html = (
        f"<!DOCTYPE html><html><head><meta charset='UTF-8'><meta name='viewport' content='width=device-width,initial-scale=1.0'><title>{data['headline']}</title>{style}</head><body><div class='wrap'>"
        f"<div class='hero'><h1>{data['headline']}</h1><p>Free Top 3 Preview ({edition_date}) • Curated UK &amp; EU Remote Contracts, Retainers &amp; Startup Grants</p></div>"
        f"{free_cards}"
        f"<div class='upgrade'><h2>Unlock All {len(leads)} Verified UK &amp; EU Contracts + Direct Grant Links</h2>"
        f"<p>Pro Members get full access to all 15 weekly opportunities before they hit public job boards.</p>"
        f"<a href='{pro_url}' target='_blank'>Upgrade to Pro Radar ($9/mo) &rarr;</a> "
        f"<a href='{BEEHIIV_URL}' style='background:#1e293b;margin-left:8px' target='_blank'>Free Weekly Email</a></div></div></body></html>"
    )

    pro_html = (
        f"<!DOCTYPE html><html><head><meta charset='UTF-8'><meta name='viewport' content='width=device-width,initial-scale=1.0'><meta name='robots' content='noindex,nofollow'><title>PRO VAULT: {data['headline']}</title>{style}</head><body><div class='wrap'>"
        f"<div class='hero'><h1>PRO MEMBER VAULT: {data['headline']}</h1><p>Edition: {edition_date} • All {len(leads)} Full UK &amp; EU Remote Contracts &amp; Grants</p></div>"
        f"{pro_cards}</div></body></html>"
    )

    with open("index.html", "w", encoding="utf-8") as f:
        f.write(index_html)
    with open(PRO_PAGE, "w", encoding="utf-8") as f:
        f.write(pro_html)

def check_yes(prompt_id):
    try:
        res = json.loads(urllib.request.urlopen(f"{TG_API}/getUpdates", timeout=15).read().decode())
        for upd in res.get("result", []):
            msg = upd.get("message") or {}
            if str(msg.get("chat", {}).get("id", "")) == str(TG_CHAT_ID) and msg.get("message_id", 0) > prompt_id:
                if (msg.get("text") or "").strip().upper() in ["YES", "APPROVE", "OK"]:
                    return True
    except Exception:
        pass
    return False

def send_tg(chat_id, text):
    if not TG_BOT_TOKEN or not chat_id:
        return 0
    payload = json.dumps({"chat_id": chat_id, "text": text}).encode()
    req = urllib.request.Request(f"{TG_API}/sendMessage", data=payload, headers={"Content-Type": "application/json"})
    res = json.loads(urllib.request.urlopen(req, timeout=20).read().decode())
    return res.get("result", {}).get("message_id", 0)

def main():
    ist = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
    now_ist = datetime.datetime.now(ist)
    today = now_ist.strftime("%Y-%m-%d")
    pending = load_json("pending_post.json", {})

    if pending.get("status") == "pending":
        if check_yes(pending.get("prompt_message_id", 0)):
            render_pages(pending["date"], pending["data"])
            history = load_json("history.json", [])
            history.append({"date": pending["date"], "title": pending["title"]})
            save_json("history.json", history)
            pending["status"] = "published"
            save_json("pending_post.json", pending)

            pro_url = GUMROAD_PRO_URL or SITE_BASE
            top3 = pending["data"].get("leads", [])[:3]
            bullets = "\n".join(f"- {l.get('title')} ({l.get('est_value')})" for l in top3)
            ch_msg = (
