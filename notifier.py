"""
Çok Kanallı Bildirim Gönderici (Zero-Dependency Python Stdlib):
- ntfy.sh Anlık Telefon Bildirimi (NTFY_TOPIC — sıfır kayıt, 10 sn kurulum!)
- Telegram Bot (TELEGRAM_BOT_TOKEN + TELEGRAM_CHAT_ID)
- WhatsApp CallMeBot (WHATSAPP_PHONE + WHATSAPP_APIKEY)
- Gmail / SMTP E-posta (GMAIL_USER + GMAIL_APP_PASSWORD + NOTIFY_EMAIL)
Hangi kanalların anahtarları tanımlıysa hepsi otomatik aktif olur!
"""

from __future__ import annotations

from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import json
import os
import smtplib
from typing import Any
import urllib.parse
import urllib.request


def format_deal_text(deal: dict[str, Any], markdown: bool = False) -> str:
    b = "*" if markdown else ""
    wk = " 📅 HAFTA SONU!" if deal.get("is_weekend") else ""
    kind = "Gidiş-Dönüş"
    stats = deal.get("stats", {})
    avg_15 = stats.get("avg_15d", 0)
    disc = stats.get("discount_pct", 0)
    days_obs = stats.get("days_observed", 0)
    ref_lbl = (
        f"15 günlük ort: {avg_15:,} ₺ → -%{disc:.0f} REKOR!"
        if days_obs >= 3
        else f"Başlangıç fırsatı (referans: {avg_15:,} ₺ → -%{max(0, disc):.0f})"
    ).replace(",", ".")
    price_str = f"{int(deal['price']):,}".replace(",", ".")

    lines = [
        f"🔥 {b}ACİL VİZESİZ FIRSAT!{b}{wk}",
        f"{deal['flag']} {b}{deal['country']} — {deal['city']}{b} ({deal['entry_type']})",
        f"✈️ {deal['origin']} ↔ {deal['destination']} | {kind} ({deal['days']} gün)",
        f"📅 {deal['depart_date']} → {deal['return_date']} | Havayolu: {deal.get('airline', '?')} | Aktarma: {deal.get('transfers', '?')}",
        f"💰 {b}{price_str} ₺{b} ({ref_lbl})",
        f"🔗 {deal['link']}",
    ]
    return "\n".join(lines)


def send_telegram(deals: list[dict[str, Any]]) -> bool:
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        return False

    for deal in deals[:8]:
        text = format_deal_text(deal, markdown=True)
        payload = {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "Markdown",
            "disable_web_page_preview": False,
        }
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            resp.read()
    print(f"[TELEGRAM] {min(len(deals), 8)} acil firsat gonderildi.")
    return True


def send_whatsapp_callmebot(deals: list[dict[str, Any]]) -> bool:
    phone = os.getenv("WHATSAPP_PHONE", "").strip()
    apikey = os.getenv("WHATSAPP_APIKEY", "").strip()
    if not phone or not apikey:
        return False

    # Combine top deals into 1-2 clean messages so CallMeBot rate limit is respected
    chunks = [deals[i : i + 3] for i in range(0, min(len(deals), 6), 3)]
    for chunk in chunks:
        msg = "\n\n━━━━━━━━━━━━━━\n\n".join(format_deal_text(d, markdown=True) for d in chunk)
        params = urllib.parse.urlencode({"phone": phone, "text": msg, "apikey": apikey})
        url = f"https://api.callmebot.com/whatsapp.php?{params}"
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=20) as resp:
            resp.read()
    print(f"[WHATSAPP] {min(len(deals), 6)} acil firsat gonderildi.")
    return True


def send_gmail(deals: list[dict[str, Any]]) -> bool:
    user = os.getenv("GMAIL_USER", "").strip()
    app_pw = os.getenv("GMAIL_APP_PASSWORD", "").strip()
    to_addr = os.getenv("NOTIFY_EMAIL", "").strip() or user
    if not user or not app_pw or not to_addr:
        return False

    top = deals[0]
    top_price = f"{int(top['price']):,}".replace(",", ".")
    subject = f"🔥 ACİL VİZESİZ FIRSAT: {top['flag']} {top['country']} ({top['city']}) {top_price} ₺ ({top['days']} gün)"
    if len(deals) > 1:
        subject += f" +{len(deals)-1} fırsat daha!"

    cards_html = []
    for d in deals[:15]:
        p = f"{int(d['price']):,}".replace(",", ".")
        avg = f"{int(d['stats'].get('avg_15d', 0)):,}".replace(",", ".")
        disc = d["stats"].get("discount_pct", 0)
        wk = '<span style="background:#f59e0b;color:#000;padding:2px 6px;border-radius:4px;font-size:11px;font-weight:bold;">HAFTA SONU</span>' if d.get("is_weekend") else ""
        cards_html.append(
            f"""
            <div style="border:1px solid #e2e8f0;border-radius:10px;padding:14px;margin-bottom:12px;background:#ffffff;">
              <div style="font-size:16px;font-weight:bold;color:#0f172a;">
                {d['flag']} {d['country']} — {d['city']} <span style="font-size:12px;color:#64748b;">({d['entry_type']})</span> {wk}
              </div>
              <div style="margin-top:6px;color:#334155;font-size:14px;">
                ✈️ <b>{d['origin']} ↔ {d['destination']}</b> · {d['days']} gün · 📅 {d['depart_date']} → {d['return_date']} · Havayolu: {d.get('airline','?')} · Aktarma: {d.get('transfers','?')}
              </div>
              <div style="margin-top:8px;font-size:18px;font-weight:bold;color:#dc2626;">
                💰 {p} ₺ <span style="font-size:13px;color:#059669;">(15 günlük ort: {avg} ₺ → -%{disc:.0f})</span>
              </div>
              <div style="margin-top:10px;">
                <a href="{d['link']}" style="background:#2563eb;color:#fff;padding:8px 14px;border-radius:6px;text-decoration:none;font-size:13px;font-weight:bold;">Bileti Gör &amp; Al ↗</a>
              </div>
            </div>
            """
        )

    html_body = f"""
    <html><body style="font-family:Segoe UI,Arial,sans-serif;background:#f8fafc;padding:16px;">
      <h2 style="color:#0f172a;">🔥 2–4 Günlük Vizesiz Acil Uçuş Fırsatları (İstanbul IST/SAW)</h2>
      {"".join(cards_html)}
      <p style="color:#94a3b8;font-size:12px;">7/24 Vizesiz Uçuş Avcısı · Son 15 günün ortalamasının en ucuz biletleri.</p>
    </body></html>
    """
    plain_body = "\n\n---\n\n".join(format_deal_text(d, markdown=False) for d in deals[:15])

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = user
    msg["To"] = to_addr
    msg.attach(MIMEText(plain_body, "plain", "utf-8"))
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=20) as smtp:
        smtp.login(user, app_pw)
        smtp.sendmail(user, [to_addr], msg.as_string())
    print(f"[GMAIL] {to_addr} adresine {len(deals)} acil firsat gonderildi.")
    return True


_TR_ASCII_MAP = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")


def _to_header_safe(text: str) -> str:
    return text.translate(_TR_ASCII_MAP).encode("ascii", "ignore").decode("ascii")


def send_ntfy(deals: list[dict[str, Any]]) -> bool:
    topic = os.getenv("NTFY_TOPIC", "").strip().strip("/")
    if not topic:
        return False

    url = f"https://ntfy.sh/{urllib.parse.quote(topic)}"
    for deal in deals[:8]:
        price_str = f"{int(deal['price']):,}".replace(",", ".")
        wk = " [HAFTA SONU]" if deal.get("is_weekend") else ""
        title = f"ACIL FIRSAT: {deal['country']} ({deal['city']}) {price_str} TL ({deal['days']}g){wk}"
        body = format_deal_text(deal, markdown=False)
        req = urllib.request.Request(
            url,
            data=body.encode("utf-8"),
            headers={
                "Title": _to_header_safe(title) or "ACIL UCUS FIRSATI!",
                "Priority": "high",
                "Tags": "airplane,fire",
                "Click": deal["link"],
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            resp.read()
    print(f"[NTFY] {min(len(deals), 8)} acil firsat telefona gonderildi.")
    return True


def send_ntfy_daily_summary(top_deals: list[dict[str, Any]], total_cities: int, slot_label: str) -> bool:
    """Sends a clean Top-5 cheapest visa-free 2-4 day flight digest so the user knows the bot is alive 7/24!"""
    topic = os.getenv("NTFY_TOPIC", "").strip().strip("/")
    if not topic or not top_deals:
        return False

    lines = [f"📊 {slot_label} — En Ucuz 5 Vizesiz 2-4 Günlük Bilet ({total_cities} şehir tarandı):\n"]
    for idx, d in enumerate(top_deals[:5], start=1):
        p = f"{int(d['price']):,}".replace(",", ".")
        wk = " 📅" if d.get("is_weekend") else ""
        lines.append(
            f"{idx}. {d['flag']} {d['country']} ({d['city']}): {p} ₺ · {d['days']}g ({d['depart_date'][5:]}→{d['return_date'][5:]}) [{d.get('airline','?')}]{wk}"
        )
    lines.append("\n🔥 Yeni 15 günlük dip rekor düşerse anında ACİL alarm gelecektir.")
    body = "\n".join(lines)
    title = _to_header_safe(f"Vizesiz Ucus Ozeti ({slot_label}) - En Ucuz 5 Sehir")
    url = f"https://ntfy.sh/{urllib.parse.quote(topic)}"
    req = urllib.request.Request(
        url,
        data=body.encode("utf-8"),
        headers={
            "Title": title,
            "Priority": "default",
            "Tags": "airplane,bar_chart",
            "Click": top_deals[0]["link"],
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        resp.read()
    print(f"[NTFY] Gunluk ozet ({slot_label}) telefona gonderildi.")
    return True


def send_ntfy_health_alert(error_msg: str) -> bool:
    """Watchdog self-monitoring alert: notifies the phone immediately if the scanner fails or stalls."""
    topic = os.getenv("NTFY_TOPIC", "").strip().strip("/")
    if not topic:
        return False
    url = f"https://ntfy.sh/{urllib.parse.quote(topic)}"
    req = urllib.request.Request(
        url,
        data=f"⚠️ 7/24 Vizesiz Uçuş Avcısı kendini kontrol etti ve sorun tespit etti:\n\n{error_msg}".encode("utf-8"),
        headers={
            "Title": "UYARI: Vizesiz Ucus Avcisi Saglik Kontrolu",
            "Priority": "high",
            "Tags": "warning,rotating_light",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        resp.read()
    print("[NTFY] Watchdog saglik uyarisi telefona gonderildi.")
    return True


def notify_all(deals: list[dict[str, Any]]) -> list[str]:
    if not deals:
        return []
    sent_channels: list[str] = []
    for name, fn in [
        ("ntfy", send_ntfy),
        ("telegram", send_telegram),
        ("whatsapp", send_whatsapp_callmebot),
        ("gmail", send_gmail),
    ]:
        try:
            if fn(deals):
                sent_channels.append(name)
        except Exception as e:
            print(f"[{name.upper()} HATA] {e}")
    return sent_channels
