"""
15 Günlük Hareketli Ortalama & Anti-Spam Hafıza Motoru.
Her rota (IST/SAW <-> Destinasyon) için son 15 günün günlük en düşük fiyatlarını saklar.
Yalnızca son 15 günün YENİ EN DÜŞÜK REKORU + ortalamadan belirgin indirim olduğunda alarm üretir.
"""

from __future__ import annotations

import datetime
import json
import os
from typing import Any

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
HISTORY_PATH = os.path.join(DATA_DIR, "price_history.json")
NOTIFIED_PATH = os.path.join(DATA_DIR, "notified_deals.json")

WINDOW_DAYS = 15


def _today_str() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")


def _cutoff_date_str(days: int = WINDOW_DAYS) -> str:
    dt = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=days)
    return dt.strftime("%Y-%m-%d")


class PriceHistoryStore:
    def __init__(
        self,
        history_path: str = HISTORY_PATH,
        notified_path: str = NOTIFIED_PATH,
    ) -> None:
        self.history_path = history_path
        self.notified_path = notified_path
        os.makedirs(os.path.dirname(self.history_path), exist_ok=True)
        self.history: dict[str, dict[str, int]] = self._load_json(self.history_path, {})
        self.notified: dict[str, dict[str, Any]] = self._load_json(self.notified_path, {})
        self._prune_old()

    @staticmethod
    def _load_json(path: str, default: Any) -> Any:
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return default

    def _prune_old(self) -> None:
        cutoff = _cutoff_date_str(WINDOW_DAYS)
        for route_key in list(self.history.keys()):
            day_map = self.history[route_key]
            cleaned = {d: p for d, p in day_map.items() if d >= cutoff}
            if cleaned:
                self.history[route_key] = cleaned
            else:
                self.history.pop(route_key, None)

        # Clean notified entries whose departure date has passed
        today = _today_str()
        for deal_id in list(self.notified.keys()):
            dep = str(self.notified[deal_id].get("depart_date", "9999-99-99"))
            if dep < today:
                self.notified.pop(deal_id, None)

    def save(self) -> None:
        self._prune_old()
        with open(self.history_path, "w", encoding="utf-8") as f:
            json.dump(self.history, f, ensure_ascii=False, indent=2, sort_keys=True)
        with open(self.notified_path, "w", encoding="utf-8") as f:
            json.dump(self.notified, f, ensure_ascii=False, indent=2, sort_keys=True)

    def evaluate_and_record(
        self,
        route_key: str,
        price_try: int,
        cold_start_ceiling: int,
        min_discount_pct: float = 20.0,
    ) -> dict[str, Any]:
        """
        Records today's lowest price for `route_key` and evaluates whether it is
        an URGENT 15-DAY LOWEST DEAL!
        """
        today = _today_str()
        day_map = self.history.setdefault(route_key, {})

        # Compute stats from PRIOR observations (before updating today's entry)
        prior_prices = [int(v) for d, v in day_map.items() if d != today]
        days_observed = len(prior_prices)

        if days_observed >= 3:
            avg_15d = round(sum(prior_prices) / days_observed)
            min_15d = min(prior_prices)
            discount_pct = round((1.0 - (price_try / float(avg_15d))) * 100.0, 1) if avg_15d > 0 else 0.0
            is_new_15d_low = price_try < min_15d
            is_urgent = is_new_15d_low and (discount_pct >= min_discount_pct)
            mode = "15_gun_ortalamasi"
        else:
            # Cold-start (first 3 days while 15-day history is warming up)
            all_ref = prior_prices + [cold_start_ceiling]
            avg_15d = round(sum(all_ref) / len(all_ref))
            min_15d = min(prior_prices) if prior_prices else cold_start_ceiling
            discount_pct = round((1.0 - (price_try / float(cold_start_ceiling))) * 100.0, 1)
            is_new_15d_low = price_try <= min_15d
            is_urgent = price_try <= cold_start_ceiling
            mode = "baslangic_esigi"

        # Update today's best observed price
        prev_today = day_map.get(today)
        if prev_today is None or price_try < int(prev_today):
            day_map[today] = int(price_try)

        return {
            "is_urgent": is_urgent,
            "is_new_15d_low": is_new_15d_low,
            "avg_15d": avg_15d,
            "min_15d": min_15d,
            "discount_pct": discount_pct,
            "days_observed": days_observed,
            "mode": mode,
        }

    def should_notify(self, deal_id: str, price_try: int, depart_date: str) -> bool:
        """Prevents duplicate spam; re-notifies only if price drops >= 5% lower than last alert."""
        prev = self.notified.get(deal_id)
        if not prev:
            return True
        last_price = int(prev.get("price", 0))
        return price_try <= int(last_price * 0.95)

    def mark_notified(self, deal_id: str, price_try: int, depart_date: str) -> None:
        self.notified[deal_id] = {
            "price": int(price_try),
            "depart_date": depart_date,
            "notified_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
