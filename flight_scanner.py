"""
7/24 Vizesiz Uçuş Avcısı — Ana Tarama Motoru (İstanbul IST + SAW, 2-3-4 Günlük Gidiş-Dönüş).
- Travelpayouts / Aviasales Data API v3 kullanır (ücretsiz token, CAPTCHA'sız, doğrudan TRY).
- Hem doğrudan 2-4 günlük gidiş-dönüş biletleri, hem de gidiş + 2-4 gün sonraki dönüş tek yön kombinasyonlarını tarar.
- Son 15 günün ortalamasının en ucuz yeni rekorunu yakaladığında Telegram / WhatsApp / Gmail bildirimi gönderir.

Kullanım:
  python flight_scanner.py            # Gerçek tarama (TRAVELPAYOUTS_TOKEN gerekir)
  python flight_scanner.py --demo     # Token olmadan sahte veriyle tam uçtan uca test
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import sys
import time
from typing import Any
import urllib.parse
import urllib.request

from notifier import format_deal_text, notify_all, send_ntfy_daily_summary, send_ntfy_health_alert
from price_history import PriceHistoryStore
from visa_free_destinations import (
    MAX_TRIP_DAYS,
    MIN_TRIP_DAYS,
    ORIGINS,
    REGION_COLD_START_CEILING,
    VISA_FREE_AIRPORTS,
)

API_V3_URL = "https://api.travelpayouts.com/aviasales/v3/prices_for_dates"
API_V1_CHEAP_URL = "https://api.travelpayouts.com/v1/prices/cheap"
MIN_DISCOUNT_PCT = float((os.getenv("MIN_DISCOUNT_PCT") or "20").strip())

AIRLINE_NAMES: dict[str, str] = {
    "TK": "THY",
    "PC": "Pegasus",
    "VF": "AJet",
    "XQ": "SunExpress",
    "W6": "Wizz Air",
    "W4": "Wizz Air",
    "JU": "Air Serbia",
    "J2": "AZAL",
    "QR": "Qatar Airways",
    "EK": "Emirates",
    "EY": "Etihad",
    "FZ": "Flydubai",
    "G9": "Air Arabia",
    "RJ": "Royal Jordanian",
    "AT": "Royal Air Maroc",
    "TU": "Tunisair",
    "MS": "EgyptAir",
    "KC": "Air Astana",
    "HY": "Uzbekistan Airways",
    "KE": "Korean Air",
    "OZ": "Asiana",
    "SQ": "Singapore Airlines",
    "MH": "Malaysia Airlines",
    "TG": "Thai Airways",
    "RO": "TAROM",
    "A9": "Georgian Airways",
    "B2": "Belavia",
    "WY": "Oman Air",
    "GF": "Gulf Air",
    "KU": "Kuwait Airways",
    "XY": "flynas",
    "F3": "flyadeal",
}


def _airline_label(code: str) -> str:
    c = str(code or "?").upper().strip()
    return AIRLINE_NAMES.get(c, c)


def _parse_date(iso_str: str) -> datetime.date | None:
    if not iso_str:
        return None
    try:
        return datetime.date.fromisoformat(iso_str[:10])
    except ValueError:
        return None


def _is_weekend_trip(dep: datetime.date, ret: datetime.date) -> bool:
    """True if trip overlaps Saturday or Sunday (great for 2-4 day getaways!)."""
    cur = dep
    while cur <= ret:
        if cur.weekday() in (5, 6):  # Saturday=5, Sunday=6
            return True
        cur += datetime.timedelta(days=1)
    return False


def _build_booking_link(raw_link: str, origin: str, dest: str, dep: str, ret: str) -> str:
    if raw_link and raw_link.startswith("/"):
        return f"https://www.aviasales.com{raw_link}"
    if raw_link and raw_link.startswith("http"):
        return raw_link
    # Direct Google Flights search link (always works cleanly in Turkish & TRY!)
    return (
        f"https://www.google.com/travel/flights?hl=tr&curr=TRY&q="
        f"Flights%20from%20{origin}%20to%20{dest}%20on%20{dep}%20through%20{ret}"
    )


def fetch_travelpayouts(params: dict[str, Any], token: str, retries: int = 3) -> list[dict[str, Any]]:
    q = dict(params)
    q["token"] = token
    q["currency"] = "try"
    url = f"{API_V3_URL}?{urllib.parse.urlencode(q)}"
    last_err: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(
                url,
                headers={
                    "User-Agent": "VizesizUcusAvcisi/1.0",
                    "Accept": "application/json",
                    "X-Access-Token": token,
                },
            )
            with urllib.request.urlopen(req, timeout=25) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            if not body.get("success"):
                raise RuntimeError(f"Travelpayouts API hatasi: {body}")
            return body.get("data") or []
        except Exception as e:
            last_err = e
            if attempt < retries:
                time.sleep(3 * attempt)
    raise RuntimeError(f"Travelpayouts API {retries} denemede basarisiz: {last_err}")


def fetch_v1_cheap_all(origin: str, token: str) -> dict[str, dict[str, Any]]:
    """Fetches cheapest round-trip tickets from `origin` to EVERY destination city worldwide in 1 call!"""
    q = {"origin": origin, "destination": "-", "currency": "try", "token": token}
    url = f"{API_V1_CHEAP_URL}?{urllib.parse.urlencode(q)}"
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "VizesizUcusAvcisi/1.0",
            "Accept": "application/json",
            "X-Access-Token": token,
        },
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    if not body.get("success"):
        return {}
    return body.get("data") or {}


def scan_real_flights(token: str) -> list[dict[str, Any]]:
    """
    Fetches ONLY genuine 2..4 day ROUND-TRIP tickets (one_way=false) across ALL 89 visa-free destinations
    from IST & SAW:
      1) v3 Direct Round-Trips (unique=true AND unique=false)
      2) v1/prices/cheap worldwide round-trip map
      3) Priority 24 visa-free hubs deep round-trip check from both IST & SAW
    """
    candidates: list[dict[str, Any]] = []

    def _add_rt_row(origin: str, dest: str, row: dict[str, Any]) -> None:
        dest = str(dest).upper()
        if dest not in VISA_FREE_AIRPORTS:
            return
        dep_d = _parse_date(str(row.get("departure_at", "")))
        ret_d = _parse_date(str(row.get("return_at", "")))
        if not dep_d or not ret_d:
            return
        days = (ret_d - dep_d).days
        if not (MIN_TRIP_DAYS <= days <= MAX_TRIP_DAYS):
            return
        price = int(row.get("price", 0) or 0)
        if price <= 0:
            return
        country, city, flag, entry_type, region = VISA_FREE_AIRPORTS[dest]
        candidates.append(
            {
                "origin": origin,
                "destination": dest,
                "country": country,
                "city": city,
                "flag": flag,
                "entry_type": entry_type,
                "region": region,
                "deal_type": "round_trip",
                "depart_date": dep_d.isoformat(),
                "return_date": ret_d.isoformat(),
                "days": days,
                "is_weekend": _is_weekend_trip(dep_d, ret_d),
                "price": price,
                "airline": _airline_label(str(row.get("airline", "?"))),
                "transfers": int(row.get("transfers", 0) or 0),
                "link": _build_booking_link(
                    str(row.get("link", "")), origin, dest, dep_d.isoformat(), ret_d.isoformat()
                ),
            }
        )

    for origin in ORIGINS:
        # 1a) Direct Round-Trips (unique=true & false)
        for uniq in ("true", "false"):
            try:
                rt_rows = fetch_travelpayouts(
                    {"origin": origin, "one_way": "false", "sorting": "price", "limit": 1000, "unique": uniq},
                    token,
                )
                for row in rt_rows:
                    _add_rt_row(origin, str(row.get("destination", "")), row)
            except Exception as e:
                print(f"[UYARI] v3 RT ({origin}, unique={uniq}) hatasi: {e}")

        # 1b) v1/prices/cheap worldwide round-trip city map
        try:
            v1_map = fetch_v1_cheap_all(origin, token)
            for dest_code, variants in v1_map.items():
                if not isinstance(variants, dict):
                    continue
                for tr_key, row in variants.items():
                    if isinstance(row, dict):
                        row_copy = dict(row)
                        if "transfers" not in row_copy and str(tr_key).isdigit():
                            row_copy["transfers"] = int(tr_key)
                        _add_rt_row(origin, dest_code, row_copy)
        except Exception as e:
            print(f"[UYARI] v1 cheap ({origin}) hatasi: {e}")

    # 2) Priority visa-free hubs deep round-trip check (IST + SAW)
    priority_hubs = [
        "BEG", "SJJ", "TGD", "TIV", "TIA", "SKP", "PRN", "TBS", "BUS", "GYD", "ECN",
        "AMM", "DOH", "SSH", "CAI", "CMN", "RAK", "ALA", "TAS", "NRT", "ICN", "BKK", "DPS", "SIN",
    ]
    for origin in ORIGINS:
        for dest in priority_hubs:
            try:
                rows = fetch_travelpayouts(
                    {"origin": origin, "destination": dest, "one_way": "false", "sorting": "price", "limit": 30},
                    token,
                    retries=2,
                )
                for row in rows:
                    _add_rt_row(origin, dest, row)
            except Exception:
                pass

    return candidates


def build_demo_candidates() -> list[dict[str, Any]]:
    """Sample realistic 2-4 day flights for dry-run verification without an API token."""
    return [
        {
            "origin": "SAW",
            "destination": "BEG",
            "country": "Sırbistan",
            "city": "Belgrad",
            "flag": "🇷🇸",
            "entry_type": "Kimlikle",
            "region": "yakin",
            "deal_type": "one_way_combo",
            "depart_date": "2027-02-12",
            "return_date": "2027-02-15",
            "days": 3,
            "is_weekend": True,
            "price": 2150,
            "airline": "PC",
            "transfers": 0,
            "link": _build_booking_link("", "SAW", "BEG", "2027-02-12", "2027-02-15"),
        },
        {
            "origin": "IST",
            "destination": "TBS",
            "country": "Gürcistan",
            "city": "Tiflis",
            "flag": "🇬🇪",
            "entry_type": "Kimlikle",
            "region": "yakin",
            "deal_type": "round_trip",
            "depart_date": "2027-02-19",
            "return_date": "2027-02-21",
            "days": 2,
            "is_weekend": True,
            "price": 2490,
            "airline": "TK",
            "transfers": 0,
            "link": _build_booking_link("", "IST", "TBS", "2027-02-19", "2027-02-21"),
        },
        {
            "origin": "IST",
            "destination": "NRT",
            "country": "Japonya",
            "city": "Tokyo (Narita)",
            "flag": "🇯🇵",
            "entry_type": "Vizesiz",
            "region": "uzak",
            "deal_type": "round_trip",
            "depart_date": "2027-03-04",
            "return_date": "2027-03-08",
            "days": 4,
            "is_weekend": True,
            "price": 15400,
            "airline": "TK",
            "transfers": 1,
            "link": _build_booking_link("", "IST", "NRT", "2027-03-04", "2027-03-08"),
        },
    ]


def select_best_per_destination(candidates: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Keeps the single cheapest 2-4 day itinerary per destination airport."""
    best: dict[str, dict[str, Any]] = {}
    for c in candidates:
        dest = c["destination"]
        if dest not in best or c["price"] < best[dest]["price"]:
            best[dest] = c
    return sorted(best.values(), key=lambda x: x["price"])


def run_scan(demo: bool = False) -> list[dict[str, Any]]:
    token = os.getenv("TRAVELPAYOUTS_TOKEN", "").strip()
    if demo:
        print("[DEMO] Sahte ucus verileriyle 2-4 gunluk tarama testi calisiyor...")
        candidates = build_demo_candidates()
        best_by_dest = select_best_per_destination(candidates)
    else:
        if not token:
            print(
                "HATA: TRAVELPAYOUTS_TOKEN tanimli degil! "
                "GitHub Secrets icine ucretsiz Travelpayouts API tokeninizi ekleyin "
                "(ya da test icin --demo ile calistirin).",
                file=sys.stderr,
            )
            sys.exit(1)
        # Self-healing scan with automatic full retry if API returns suspiciously few cities (<5)
        candidates = scan_real_flights(token)
        best_by_dest = select_best_per_destination(candidates)
        if len(best_by_dest) < 5:
            print("[WATCHDOG] Cok az sehir dondu (<5), 15 sn bekleyip otomatik yeniden taranacak...")
            time.sleep(15)
            candidates = scan_real_flights(token)
            best_by_dest = select_best_per_destination(candidates)
            if len(best_by_dest) < 5:
                send_ntfy_health_alert(
                    f"Tarama 2 denemede de yetersiz veri dondurdu ({len(best_by_dest)} sehir). "
                    "Travelpayouts API gecici olarak yavas olabilir veya token kontrol edilmeli."
                )
    print(f"[TARAMA] Toplam {len(candidates)} adet 2-4 gunluk vizesiz ucus bulundu ({len(best_by_dest)} farkli sehir).")

    store = PriceHistoryStore()
    urgent_deals: list[dict[str, Any]] = []

    for deal in best_by_dest:
        route_key = f"IST_SAW->{deal['destination']}"
        ceiling = REGION_COLD_START_CEILING.get(deal["region"], 8500)
        stats = store.evaluate_and_record(
            route_key=route_key,
            price_try=deal["price"],
            cold_start_ceiling=ceiling,
            min_discount_pct=MIN_DISCOUNT_PCT,
        )
        deal["stats"] = stats

        if stats["is_urgent"]:
            deal_id = f"{deal['destination']}_{deal['depart_date']}_{deal['return_date']}"
            if store.should_notify(deal_id, deal["price"], deal["depart_date"]):
                urgent_deals.append(deal)
                if not demo:
                    store.mark_notified(deal_id, deal["price"], deal["depart_date"])

    # Sort urgent deals by highest discount percentage first!
    urgent_deals.sort(key=lambda d: d["stats"].get("discount_pct", 0), reverse=True)

    if not demo:
        store.save()

    if urgent_deals:
        print(f"\n🔥 {len(urgent_deals)} ADET ACIL FIRSAT YAKALANDI:\n")
        for d in urgent_deals[:10]:
            print(format_deal_text(d, markdown=False))
            print("-" * 50)
        if not demo:
            channels = notify_all(urgent_deals)
            if not channels:
                print("[UYARI] Hicbir bildirim kanali tanimli degil (Telegram/WhatsApp/Gmail secret ekleyin).")
    else:
        print("[SONUC] Bu taramada yeni 15 gunluk rekor firsat cikmadi. Fiyat hafizasi guncellendi.")

    # Daily Top-5 Digest (Morning 09:00-12:59 TR & Evening 19:00-22:59 TR) so user always sees the bot is alive!
    if not demo and best_by_dest:
        tr_now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=3)))
        slot_key = ""
        slot_label = ""
        if 9 <= tr_now.hour <= 12:
            slot_key = f"{tr_now.strftime('%Y-%m-%d')}_AM"
            slot_label = "Sabah Özeti"
        elif 19 <= tr_now.hour <= 22:
            slot_key = f"{tr_now.strftime('%Y-%m-%d')}_PM"
            slot_label = "Akşam Özeti"
        if slot_key:
            meta = store.notified.get("_daily_summary") or {}
            if meta.get("last_slot") != slot_key:
                try:
                    if send_ntfy_daily_summary(best_by_dest, len(best_by_dest), slot_label):
                        store.notified["_daily_summary"] = {
                            "last_slot": slot_key,
                            "depart_date": "9999-12-31",
                        }
                        store.save()
                except Exception as e:
                    print(f"[OZET HATA] {e}")

    return urgent_deals


def main() -> None:
    parser = argparse.ArgumentParser(description="7/24 Vizesiz 2-4 Gunluk Ucus Avcisi")
    parser.add_argument("--demo", action="store_true", help="API anahtarsiz demo test calistir")
    args = parser.parse_args()
    run_scan(demo=args.demo)


if __name__ == "__main__":
    main()
