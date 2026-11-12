"""Scenario model: loads scenario.toml, resolves relative dates, derives facts."""
from __future__ import annotations

import tomllib
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any

WORKIQ_ONLY_SECTIONS = frozenset({"workiq"})
SCENARIO_FILE = Path(__file__).with_name("scenario.toml")


@dataclass(frozen=True)
class Order:
    id: str
    customer: str
    value_czk: Decimal
    due_date: date


@dataclass(frozen=True)
class Supplier:
    key: str
    name: str
    role: str
    price_eur: Decimal | None
    otif_percent: int | None
    approved_second_source: bool


@dataclass(frozen=True)
class PurchaseOption:
    units_by_supplier: dict[str, int]
    cost_eur: Decimal
    cfo_limit_czk: Decimal
    threshold_decimals: int

    @property
    def threshold_rate(self) -> Decimal:
        """Kč/€ rate above which the purchase exceeds the CFO limit."""
        exact = self.cfo_limit_czk / self.cost_eur
        return exact.quantize(Decimal(1).scaleb(-self.threshold_decimals), ROUND_HALF_UP)

    def exceeds_cfo_limit(self, rate_czk_per_eur: Decimal) -> bool:
        return self.cost_eur * rate_czk_per_eur > self.cfo_limit_czk


class Scenario:
    def __init__(self, data: dict[str, Any], demo_date: date):
        self.data = data
        self.demo_date = demo_date
        self.orders = [
            Order(
                o["id"],
                o["customer"],
                Decimal(o["value_czk"]),
                demo_date + timedelta(days=o["due_in_days"]),
            )
            for o in data["orders"]
        ]

        self.suppliers = [
            Supplier(
                s["key"],
                s["name"],
                s["role"],
                Decimal(s["price_eur"]) if "price_eur" in s else None,
                s.get("otif_percent"),
                s.get("approved_second_source", False),
            )
            for s in data["suppliers"]
        ]

    def supplier(self, key: str) -> Supplier:
        return next(s for s in self.suppliers if s.key == key)

    @property
    def stock_cover_days(self) -> int:
        p = self.data["product"]
        return p["stock_units"] // p["daily_consumption_units"]

    @property
    def shortage_units(self) -> int:
        p = self.data["product"]
        return max(p["delay_days"] * p["daily_consumption_units"] - p["stock_units"], 0)

    @property
    def penalty_per_day_czk(self) -> Decimal:
        rate = Decimal(self.data["contract"]["penalty_rate_per_day_percent"])
        return self.order(self.data["contract"]["penalty_order"]).value_czk * rate / 100

    @property
    def penalty_cap_czk(self) -> Decimal:
        cap = Decimal(self.data["contract"]["penalty_cap_percent"])
        return self.order(self.data["contract"]["penalty_order"]).value_czk * cap / 100

    def _option(self, section: str, units: dict[str, int]) -> PurchaseOption:
        cost = Decimal(0)
        for key, n in units.items():
            price = self.supplier(key).price_eur
            if price is None:
                raise ValueError(f"supplier {key!r} has no price_eur")
            cost += price * n
        limit = Decimal(self.data["directive"]["cfo_approval_above_czk"])
        return PurchaseOption(units, cost, limit, self.data[section]["threshold_decimals"])

    @property
    def purchase_units(self) -> int:
        return self.data["product"]["purchase_units"]

    @property
    def single_source_option(self) -> PurchaseOption:
        d = self.data["single_source"]
        return self._option("single_source", {d["supplier"]: self.purchase_units})

    @property
    def split_option(self) -> PurchaseOption:
        d = self.data["split"]
        capacity = self.data["workiq"]["tailwind_december_capacity_units"]
        primary = min(capacity, self.purchase_units)
        units = {d["primary"]: primary, d["secondary"]: self.purchase_units - primary}
        return self._option("split", units)

    @property
    def is_working_day(self) -> bool:
        return self.demo_date.weekday() < 5

    @property
    def notice_sent_at(self) -> datetime:
        n = self.data["notice"]
        day = self.demo_date + timedelta(days=n["sent_day_offset"])
        return datetime.combine(day, time.fromisoformat(n["sent_time"]))

    @property
    def notice_deadline(self) -> datetime:
        return self.notice_sent_at + timedelta(hours=self.data["contract"]["notice_hours"])

    @property
    def force_majeure_proof_deadline(self) -> datetime:
        hours = self.data["northwind_contract"]["force_majeure_proof_hours"]
        return self.notice_sent_at + timedelta(hours=hours)

    @property
    def meeting_at(self) -> datetime:
        return datetime.combine(self.demo_date, time.fromisoformat(self.data["meta"]["meeting_time"]))

    @property
    def fabric_data(self) -> dict[str, Any]:
        """Everything that may feed Fabric tables: all sections except Work IQ-only content."""
        return {k: v for k, v in self.data.items() if k not in WORKIQ_ONLY_SECTIONS}

    @property
    def at_risk_orders(self) -> list[Order]:
        return self.orders

    @property
    def at_risk_total_czk(self) -> Decimal:
        return sum((o.value_czk for o in self.at_risk_orders), Decimal(0))

    def order(self, order_id: str) -> Order:
        return next(o for o in self.orders if o.id == order_id)


def load_scenario(demo_date: date | None = None, data: dict[str, Any] | None = None) -> Scenario:
    if data is None:
        with SCENARIO_FILE.open("rb") as f:
            data = tomllib.load(f)
    if demo_date is None:
        demo_date = date.fromisoformat(data["meta"]["default_demo_date"])
    return Scenario(data, demo_date)
