"""Deterministic synthetic data generator for GrowthSphere."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import numpy as np
import pandas as pd
from faker import Faker

from growthsphere.data_generation.config import DataGenerationConfig

TableBundle = dict[str, pd.DataFrame]


class SyntheticDataGenerator:
    """Generate a relational synthetic dataset for an omnichannel business."""

    REGIONS = [
        "North East",
        "North West",
        "Yorkshire and the Humber",
        "East Midlands",
        "West Midlands",
        "East of England",
        "London",
        "South East",
        "South West",
        "Scotland",
        "Wales",
        "Northern Ireland",
    ]

    CUSTOMER_SEGMENTS = ["budget", "mainstream", "premium", "business"]
    CUSTOMER_SEGMENT_PROBABILITIES = [0.30, 0.45, 0.18, 0.07]
    CHANNELS = ["web", "mobile_app", "store", "call_centre"]

    PRODUCT_CATALOGUE: dict[str, dict[str, Any]] = {
        "Electronics": {
            "subcategories": ["Audio", "Computing", "Smart Home", "Accessories"],
            "price_range": (18.0, 950.0),
            "margin_range": (0.15, 0.34),
            "return_probability": 0.11,
        },
        "Home": {
            "subcategories": ["Kitchen", "Furniture", "Bedding", "Home Office"],
            "price_range": (8.0, 620.0),
            "margin_range": (0.22, 0.48),
            "return_probability": 0.07,
        },
        "Fashion": {
            "subcategories": ["Menswear", "Womenswear", "Footwear", "Accessories"],
            "price_range": (9.0, 280.0),
            "margin_range": (0.35, 0.62),
            "return_probability": 0.19,
        },
        "Beauty": {
            "subcategories": ["Skincare", "Haircare", "Fragrance", "Wellness"],
            "price_range": (5.0, 190.0),
            "margin_range": (0.38, 0.68),
            "return_probability": 0.05,
        },
        "Sports": {
            "subcategories": ["Fitness", "Outdoor", "Team Sports", "Nutrition"],
            "price_range": (7.0, 480.0),
            "margin_range": (0.25, 0.52),
            "return_probability": 0.09,
        },
        "Services": {
            "subcategories": ["Installation", "Protection", "Consultation", "Training"],
            "price_range": (15.0, 350.0),
            "margin_range": (0.42, 0.78),
            "return_probability": 0.01,
        },
    }

    BRANDS = [
        "Aster",
        "Beacon",
        "Cedar",
        "Everwell",
        "Horizon",
        "Northstar",
        "Orbit",
        "Summit",
        "Verve",
        "Willow",
    ]

    def __init__(self, config: DataGenerationConfig) -> None:
        """Initialise independent seeded random generators."""

        self.config = config
        self.rng = np.random.default_rng(config.seed)
        self.fake = Faker(config.locale)
        self.fake.seed_instance(config.seed)
        self.start = pd.Timestamp(config.start_date)
        self.end = pd.Timestamp(config.end_date)

    def generate_all(self) -> TableBundle:
        """Generate every Stage 2 dataset in dependency order."""

        customers = self.generate_customers()
        products = self.generate_products()
        campaigns = self.generate_campaigns()
        orders, order_items = self.generate_orders(customers, products, campaigns)
        returns, orders = self.generate_returns(orders, order_items, products)
        payments = self.generate_payments(orders)
        website_sessions = self.generate_website_sessions(customers, orders)
        digital_events = self.generate_digital_events(website_sessions, products)
        subscriptions = self.generate_subscriptions(customers)
        support_cases = self.generate_support_cases(customers, orders)
        loyalty_activities = self.generate_loyalty_activities(customers, orders)

        return {
            "customers": customers,
            "products": products,
            "campaigns": campaigns,
            "orders": orders,
            "order_items": order_items,
            "payments": payments,
            "returns": returns,
            "website_sessions": website_sessions,
            "digital_events": digital_events,
            "subscriptions": subscriptions,
            "support_cases": support_cases,
            "loyalty_activities": loyalty_activities,
        }

    def _random_timestamp(
        self,
        earliest: pd.Timestamp | None = None,
        latest: pd.Timestamp | None = None,
    ) -> pd.Timestamp:
        """Return a seeded timestamp within the requested date window."""

        lower = max(earliest or self.start, self.start)
        upper = min(latest or self.end, self.end)
        if upper <= lower:
            return lower
        seconds = int((upper - lower).total_seconds())
        return lower + pd.Timedelta(seconds=int(self.rng.integers(0, seconds + 1)))

    def _choice(self, values: Sequence[Any], probabilities: Sequence[float] | None = None) -> Any:
        """Return one seeded choice from a sequence."""

        return self.rng.choice(values, p=probabilities).item()

    def generate_customers(self) -> pd.DataFrame:
        """Generate fictional customer profiles with behavioural attributes."""

        count = self.config.counts.customers
        records: list[dict[str, Any]] = []

        segment_income_bands = {
            "budget": ["under_25k", "25k_40k"],
            "mainstream": ["25k_40k", "40k_60k", "60k_90k"],
            "premium": ["60k_90k", "90k_130k", "over_130k"],
            "business": ["40k_60k", "60k_90k", "90k_130k", "over_130k"],
        }
        segment_activity = {
            "budget": (0.75, 0.35),
            "mainstream": (1.00, 0.38),
            "premium": (1.45, 0.42),
            "business": (1.25, 0.45),
        }
        segment_channels = {
            "budget": [0.40, 0.22, 0.32, 0.06],
            "mainstream": [0.42, 0.34, 0.19, 0.05],
            "premium": [0.36, 0.42, 0.15, 0.07],
            "business": [0.44, 0.18, 0.10, 0.28],
        }

        for index in range(1, count + 1):
            customer_id = f"CUS{index:07d}"
            segment = str(
                self._choice(
                    self.CUSTOMER_SEGMENTS,
                    self.CUSTOMER_SEGMENT_PROBABILITIES,
                )
            )
            signup_date = self._random_timestamp().normalize()
            age = int(np.clip(self.rng.normal(41, 14), 18, 78))
            date_of_birth = (
                signup_date
                - pd.DateOffset(years=age)
                - pd.Timedelta(days=int(self.rng.integers(0, 365)))
            )
            activity_mean, activity_sigma = segment_activity[segment]
            activity_score = float(
                np.clip(self.rng.lognormal(activity_mean, activity_sigma), 0.2, 18.0)
            )
            churn_tendency = float(
                np.clip(
                    self.rng.beta(2.2 if segment == "premium" else 2.8, 5.5),
                    0.02,
                    0.95,
                )
            )
            loyalty_probability = {
                "budget": 0.35,
                "mainstream": 0.52,
                "premium": 0.72,
                "business": 0.48,
            }[segment]

            records.append(
                {
                    "customer_id": customer_id,
                    "first_name": self.fake.first_name(),
                    "last_name": self.fake.last_name(),
                    "email": f"{customer_id.lower()}@example.com",
                    "phone": self.fake.phone_number(),
                    "date_of_birth": date_of_birth.normalize(),
                    "signup_date": signup_date,
                    "region": self._choice(self.REGIONS),
                    "postcode": self.fake.postcode(),
                    "country_code": self.config.country_code,
                    "customer_segment": segment,
                    "income_band": self._choice(segment_income_bands[segment]),
                    "preferred_channel": self._choice(
                        self.CHANNELS,
                        segment_channels[segment],
                    ),
                    "marketing_opt_in": bool(self.rng.random() < 0.71),
                    "loyalty_member": bool(self.rng.random() < loyalty_probability),
                    "activity_score": round(activity_score, 4),
                    "churn_tendency": round(churn_tendency, 4),
                }
            )

        return pd.DataFrame.from_records(records).sort_values("customer_id").reset_index(drop=True)

    def generate_products(self) -> pd.DataFrame:
        """Generate a varied catalogue of products and services."""

        count = self.config.counts.products
        categories = list(self.PRODUCT_CATALOGUE)
        category_probabilities = [0.22, 0.19, 0.20, 0.13, 0.16, 0.10]
        product_adjectives = [
            "Essential",
            "Advanced",
            "Classic",
            "Compact",
            "Premium",
            "Everyday",
            "Professional",
            "Eco",
            "Smart",
            "Signature",
        ]
        records: list[dict[str, Any]] = []

        for index in range(1, count + 1):
            product_id = f"PRD{index:06d}"
            category = str(self._choice(categories, category_probabilities))
            profile = self.PRODUCT_CATALOGUE[category]
            subcategory = str(self._choice(profile["subcategories"]))
            low_price, high_price = profile["price_range"]
            price = float(np.exp(self.rng.uniform(np.log(low_price), np.log(high_price))))
            low_margin, high_margin = profile["margin_range"]
            margin_rate = float(self.rng.uniform(low_margin, high_margin))
            list_price = round(price, 2)
            cost_price = round(list_price * (1.0 - margin_rate), 2)
            launch_date = self._random_timestamp().normalize()

            records.append(
                {
                    "product_id": product_id,
                    "sku": f"GS-{category[:3].upper()}-{index:06d}",
                    "product_name": (
                        f"{self._choice(product_adjectives)} {subcategory} {index:03d}"
                    ),
                    "category": category,
                    "subcategory": subcategory,
                    "brand": self._choice(self.BRANDS),
                    "list_price": list_price,
                    "cost_price": cost_price,
                    "currency": self.config.currency,
                    "return_probability": profile["return_probability"],
                    "launch_date": launch_date,
                    "is_active": bool(self.rng.random() > 0.05),
                }
            )

        return pd.DataFrame.from_records(records).sort_values("product_id").reset_index(drop=True)

    def generate_campaigns(self) -> pd.DataFrame:
        """Generate marketing campaigns across channels and objectives."""

        count = self.config.counts.campaigns
        channels = ["email", "paid_search", "social", "affiliate", "display", "sms"]
        objectives = [
            "acquisition",
            "retention",
            "cross_sell",
            "reactivation",
            "awareness",
        ]
        records: list[dict[str, Any]] = []

        for index in range(1, count + 1):
            campaign_id = f"CAM{index:05d}"
            start_date = self._random_timestamp(latest=self.end - pd.Timedelta(days=14)).normalize()
            duration_days = int(self.rng.integers(7, 75))
            end_date = min(start_date + pd.Timedelta(days=duration_days), self.end)
            channel = str(self._choice(channels))
            objective = str(self._choice(objectives))
            target_segment = str(self._choice([*self.CUSTOMER_SEGMENTS, "all"]))
            budget = round(float(self.rng.uniform(2_500, 90_000)), 2)
            spend_rate = float(self.rng.uniform(0.65, 1.05))
            actual_spend = round(min(budget * spend_rate, budget * 1.08), 2)
            discount_rate = round(
                float(self._choice([0.0, 0.05, 0.10, 0.15, 0.20], [0.25, 0.25, 0.25, 0.18, 0.07])),
                2,
            )

            records.append(
                {
                    "campaign_id": campaign_id,
                    "campaign_name": f"{objective.replace('_', ' ').title()} {index:02d}",
                    "channel": channel,
                    "objective": objective,
                    "target_segment": target_segment,
                    "start_date": start_date,
                    "end_date": end_date,
                    "budget": budget,
                    "actual_spend": actual_spend,
                    "discount_rate": discount_rate,
                    "currency": self.config.currency,
                    "status": "completed" if end_date < self.end else "active",
                }
            )

        return pd.DataFrame.from_records(records).sort_values("campaign_id").reset_index(drop=True)

    def generate_orders(
        self,
        customers: pd.DataFrame,
        products: pd.DataFrame,
        campaigns: pd.DataFrame,
    ) -> tuple[pd.DataFrame, pd.DataFrame]:
        """Generate orders and their reconciled line items."""

        order_count = self.config.counts.orders
        customer_weights = customers["activity_score"].to_numpy(dtype=float)
        customer_weights = customer_weights / customer_weights.sum()
        product_weights = np.where(products["is_active"], 1.0, 0.08).astype(float)
        product_weights = product_weights / product_weights.sum()

        order_records: list[dict[str, Any]] = []
        item_records: list[dict[str, Any]] = []
        item_index = 1

        for order_number in range(1, order_count + 1):
            customer_position = int(self.rng.choice(len(customers), p=customer_weights))
            customer = customers.iloc[customer_position]
            signup_date = pd.Timestamp(customer["signup_date"])
            span_days = max(int((self.end - signup_date).days), 1)
            progress = float(self.rng.beta(1.65, 1.15))
            order_date = signup_date + pd.Timedelta(days=int(progress * span_days))
            order_date = min(order_date, self.end)

            if self.rng.random() < 0.18:
                seasonal_year = int(self.rng.integers(order_date.year, self.end.year + 1))
                seasonal_month = int(self._choice([11, 12], [0.42, 0.58]))
                seasonal_day = int(self.rng.integers(1, 29))
                seasonal_date = pd.Timestamp(
                    year=seasonal_year,
                    month=seasonal_month,
                    day=seasonal_day,
                )
                if signup_date <= seasonal_date <= self.end:
                    order_date = seasonal_date

            preferred_channel = str(customer["preferred_channel"])
            if self.rng.random() < 0.70:
                channel = preferred_channel
            else:
                channel = str(self._choice(self.CHANNELS))

            eligible_campaigns = campaigns.loc[
                (campaigns["start_date"] <= order_date)
                & (campaigns["end_date"] >= order_date)
                & (
                    (campaigns["target_segment"] == customer["customer_segment"])
                    | (campaigns["target_segment"] == "all")
                )
            ]
            campaign_id: str | None = None
            campaign_discount = 0.0
            if not eligible_campaigns.empty and self.rng.random() < 0.34:
                campaign = eligible_campaigns.iloc[
                    int(self.rng.integers(0, len(eligible_campaigns)))
                ]
                campaign_id = str(campaign["campaign_id"])
                campaign_discount = float(campaign["discount_rate"])

            if order_date >= self.end - pd.Timedelta(days=10):
                status = str(
                    self._choice(["completed", "pending", "cancelled"], [0.78, 0.17, 0.05])
                )
            else:
                status = str(self._choice(["completed", "cancelled"], [0.95, 0.05]))

            order_id = f"ORD{order_number:08d}"
            item_count = int(np.clip(1 + self.rng.poisson(1.25), 1, 6))
            selected_positions = self.rng.choice(
                len(products),
                size=item_count,
                replace=False,
                p=product_weights,
            )

            item_subtotal = 0.0
            for product_position in selected_positions:
                product = products.iloc[int(product_position)]
                quantity = int(self._choice([1, 2, 3], [0.76, 0.19, 0.05]))
                price_variation = float(self.rng.uniform(0.96, 1.04))
                unit_price = round(float(product["list_price"]) * price_variation, 2)
                promotional_discount = float(self._choice([0.0, 0.05, 0.10], [0.75, 0.17, 0.08]))
                gross_line_amount = round(unit_price * quantity, 2)
                line_discount_amount = round(
                    gross_line_amount * promotional_discount,
                    2,
                )
                line_total = round(gross_line_amount - line_discount_amount, 2)
                item_subtotal += line_total

                item_records.append(
                    {
                        "order_item_id": f"ITM{item_index:09d}",
                        "order_id": order_id,
                        "product_id": product["product_id"],
                        "quantity": quantity,
                        "unit_price": unit_price,
                        "gross_line_amount": gross_line_amount,
                        "line_discount_amount": line_discount_amount,
                        "line_total": line_total,
                        "currency": self.config.currency,
                    }
                )
                item_index += 1

            subtotal = round(item_subtotal, 2)
            discount_amount = round(subtotal * campaign_discount, 2)
            taxable_amount = max(subtotal - discount_amount, 0.0)
            tax_amount = round(taxable_amount * 0.20, 2)
            shipping_amount = 0.0
            if channel in {"web", "mobile_app"} and taxable_amount < 60.0:
                shipping_amount = 4.99
            if channel in {"store", "call_centre"}:
                shipping_amount = 0.0
            order_total = round(
                subtotal - discount_amount + shipping_amount + tax_amount,
                2,
            )

            order_records.append(
                {
                    "order_id": order_id,
                    "customer_id": customer["customer_id"],
                    "campaign_id": campaign_id,
                    "order_timestamp": order_date
                    + pd.Timedelta(
                        hours=int(self.rng.integers(8, 22)),
                        minutes=int(self.rng.integers(0, 60)),
                    ),
                    "channel": channel,
                    "order_status": status,
                    "subtotal": subtotal,
                    "discount_amount": discount_amount,
                    "shipping_amount": shipping_amount,
                    "tax_amount": tax_amount,
                    "order_total": order_total,
                    "returned_amount": 0.0,
                    "net_revenue": order_total if status == "completed" else 0.0,
                    "currency": self.config.currency,
                }
            )

        orders = pd.DataFrame.from_records(order_records)
        order_items = pd.DataFrame.from_records(item_records)
        return orders, order_items

    def generate_payments(self, orders: pd.DataFrame) -> pd.DataFrame:
        """Generate one payment record for every order."""

        methods = [
            "card",
            "digital_wallet",
            "bank_transfer",
            "buy_now_pay_later",
            "gift_card",
        ]
        records: list[dict[str, Any]] = []

        for position, (_, order) in enumerate(orders.iterrows(), start=1):
            status = str(order["order_status"])
            refund_amount = float(order["returned_amount"])
            if status == "cancelled":
                payment_status = "voided"
                amount = 0.0
                refund_amount = 0.0
            elif status == "pending":
                payment_status = "authorised"
                amount = float(order["order_total"])
                refund_amount = 0.0
            else:
                amount = float(order["order_total"])
                if refund_amount >= amount - 0.01 and refund_amount > 0:
                    payment_status = "refunded"
                elif refund_amount > 0:
                    payment_status = "partially_refunded"
                else:
                    payment_status = "captured"

            records.append(
                {
                    "payment_id": f"PAY{position:08d}",
                    "order_id": order["order_id"],
                    "payment_timestamp": pd.Timestamp(order["order_timestamp"])
                    + pd.Timedelta(minutes=int(self.rng.integers(1, 12))),
                    "payment_method": self._choice(methods, [0.49, 0.24, 0.09, 0.12, 0.06]),
                    "payment_status": payment_status,
                    "payment_amount": round(amount, 2),
                    "refund_amount": round(refund_amount, 2),
                    "currency": self.config.currency,
                    "transaction_reference": f"TXN-{self.config.seed}-{position:010d}",
                }
            )

        return pd.DataFrame.from_records(records)

    def generate_returns(
        self,
        orders: pd.DataFrame,
        order_items: pd.DataFrame,
        products: pd.DataFrame,
    ) -> tuple[pd.DataFrame, pd.DataFrame]:
        """Generate category-sensitive returns and update net revenue."""

        completed_orders = orders.loc[
            orders["order_status"] == "completed",
            [
                "order_id",
                "customer_id",
                "order_timestamp",
            ],
        ]
        eligible_items = order_items.merge(completed_orders, on="order_id", how="inner").merge(
            products[["product_id", "return_probability"]],
            on="product_id",
            how="left",
        )
        records: list[dict[str, Any]] = []

        for _, item in eligible_items.iterrows():
            order_timestamp = pd.Timestamp(item["order_timestamp"])
            if order_timestamp > self.end - pd.Timedelta(days=5):
                continue
            return_probability = float(item["return_probability"])
            if self.rng.random() >= return_probability:
                continue

            return_quantity = int(self.rng.integers(1, int(item["quantity"]) + 1))
            unit_net = float(item["line_total"]) / int(item["quantity"])
            return_amount = round(unit_net * return_quantity, 2)
            return_timestamp = min(
                order_timestamp
                + pd.Timedelta(days=int(self.rng.integers(3, 31)))
                + pd.Timedelta(hours=int(self.rng.integers(8, 20))),
                self.end + pd.Timedelta(hours=23),
            )
            return_status = str(
                self._choice(
                    ["refunded", "received", "approved", "denied"],
                    [0.74, 0.12, 0.09, 0.05],
                )
            )
            refunded_amount = return_amount if return_status == "refunded" else 0.0

            records.append(
                {
                    "return_id": f"RET{len(records) + 1:08d}",
                    "order_id": item["order_id"],
                    "order_item_id": item["order_item_id"],
                    "customer_id": item["customer_id"],
                    "return_timestamp": return_timestamp,
                    "return_quantity": return_quantity,
                    "return_reason": self._choice(
                        [
                            "changed_mind",
                            "wrong_size_or_fit",
                            "damaged",
                            "not_as_described",
                            "late_delivery",
                            "duplicate_purchase",
                        ],
                        [0.28, 0.22, 0.16, 0.15, 0.10, 0.09],
                    ),
                    "return_status": return_status,
                    "return_amount": return_amount,
                    "refunded_amount": refunded_amount,
                    "currency": self.config.currency,
                }
            )

        returns = pd.DataFrame.from_records(records)
        if returns.empty:
            returns = pd.DataFrame(
                columns=[
                    "return_id",
                    "order_id",
                    "order_item_id",
                    "customer_id",
                    "return_timestamp",
                    "return_quantity",
                    "return_reason",
                    "return_status",
                    "return_amount",
                    "refunded_amount",
                    "currency",
                ]
            )

        refund_totals = (
            returns.groupby("order_id", as_index=False)["refunded_amount"].sum()
            if not returns.empty
            else pd.DataFrame(columns=["order_id", "refunded_amount"])
        )
        updated_orders = orders.drop(columns=["returned_amount", "net_revenue"]).merge(
            refund_totals,
            on="order_id",
            how="left",
        )
        updated_orders["returned_amount"] = updated_orders["refunded_amount"].fillna(0.0).round(2)
        updated_orders = updated_orders.drop(columns=["refunded_amount"])
        updated_orders["net_revenue"] = np.where(
            updated_orders["order_status"] == "completed",
            (updated_orders["order_total"] - updated_orders["returned_amount"]).clip(lower=0.0),
            0.0,
        ).round(2)

        return returns, updated_orders

    def generate_website_sessions(
        self,
        customers: pd.DataFrame,
        orders: pd.DataFrame,
    ) -> pd.DataFrame:
        """Generate identifiable and guest digital sessions with conversions."""

        session_count = self.config.counts.website_sessions
        digital_orders = orders.loc[
            (orders["channel"].isin(["web", "mobile_app"]))
            & (orders["order_status"] == "completed")
        ].copy()
        converted_count = min(len(digital_orders), int(session_count * 0.24))
        converted_orders = (
            digital_orders.sample(
                n=converted_count,
                random_state=self.config.seed,
            )
            if converted_count
            else digital_orders.head(0)
        )
        customer_lookup = customers.set_index("customer_id")
        records: list[dict[str, Any]] = []

        for _, order in converted_orders.iterrows():
            customer = customer_lookup.loc[order["customer_id"]]
            order_timestamp = pd.Timestamp(order["order_timestamp"])
            session_start = order_timestamp - pd.Timedelta(minutes=int(self.rng.integers(4, 95)))
            session_end = order_timestamp + pd.Timedelta(minutes=int(self.rng.integers(1, 8)))
            device_type = (
                "mobile"
                if order["channel"] == "mobile_app"
                else str(self._choice(["desktop", "mobile", "tablet"], [0.63, 0.31, 0.06]))
            )
            records.append(
                {
                    "session_id": f"SES{len(records) + 1:09d}",
                    "customer_id": order["customer_id"],
                    "order_id": order["order_id"],
                    "session_start": session_start,
                    "session_end": session_end,
                    "device_type": device_type,
                    "traffic_source": self._choice(
                        [
                            "organic_search",
                            "direct",
                            "email",
                            "paid_search",
                            "social",
                            "affiliate",
                        ],
                        [0.27, 0.25, 0.13, 0.16, 0.13, 0.06],
                    ),
                    "region": customer["region"],
                    "converted": True,
                }
            )

        remaining_count = session_count - len(records)
        customer_weights = customers["activity_score"].to_numpy(dtype=float)
        customer_weights = customer_weights / customer_weights.sum()

        for _ in range(remaining_count):
            is_guest = self.rng.random() < 0.17
            if is_guest:
                customer_id = None
                region = self._choice(self.REGIONS)
                earliest = self.start
            else:
                position = int(self.rng.choice(len(customers), p=customer_weights))
                customer = customers.iloc[position]
                customer_id = customer["customer_id"]
                region = customer["region"]
                earliest = pd.Timestamp(customer["signup_date"])

            session_start = self._random_timestamp(earliest=earliest)
            session_minutes = int(np.clip(self.rng.gamma(2.2, 7.0), 1, 120))
            records.append(
                {
                    "session_id": f"SES{len(records) + 1:09d}",
                    "customer_id": customer_id,
                    "order_id": None,
                    "session_start": session_start,
                    "session_end": min(
                        session_start + pd.Timedelta(minutes=session_minutes),
                        self.end + pd.Timedelta(hours=23, minutes=59),
                    ),
                    "device_type": self._choice(
                        ["desktop", "mobile", "tablet"],
                        [0.43, 0.51, 0.06],
                    ),
                    "traffic_source": self._choice(
                        [
                            "organic_search",
                            "direct",
                            "email",
                            "paid_search",
                            "social",
                            "affiliate",
                        ],
                        [0.30, 0.24, 0.10, 0.17, 0.14, 0.05],
                    ),
                    "region": region,
                    "converted": False,
                }
            )

        return pd.DataFrame.from_records(records).sort_values("session_id").reset_index(drop=True)

    def generate_digital_events(
        self,
        sessions: pd.DataFrame,
        products: pd.DataFrame,
    ) -> pd.DataFrame:
        """Generate an ordered funnel of digital events for each session."""

        active_products = products.loc[products["is_active"], "product_id"].tolist()
        records: list[dict[str, Any]] = []

        for _, session in sessions.iterrows():
            session_id = str(session["session_id"])
            start = pd.Timestamp(session["session_start"])
            converted = bool(session["converted"])
            event_types = ["session_start", "page_view"]

            if converted:
                event_types.extend(["product_view", "add_to_cart", "begin_checkout", "purchase"])
            else:
                if self.rng.random() < 0.76:
                    event_types.append("product_view")
                if "product_view" in event_types and self.rng.random() < 0.34:
                    event_types.append("add_to_cart")
                if "add_to_cart" in event_types and self.rng.random() < 0.41:
                    event_types.append("begin_checkout")

            featured_product = str(self._choice(active_products))
            for offset, event_type in enumerate(event_types):
                product_id: str | None = None
                if event_type in {
                    "product_view",
                    "add_to_cart",
                    "begin_checkout",
                    "purchase",
                }:
                    product_id = featured_product
                event_timestamp = start + pd.Timedelta(
                    minutes=offset * int(self.rng.integers(1, 5)),
                    seconds=int(self.rng.integers(0, 60)),
                )
                records.append(
                    {
                        "event_id": f"EVT{len(records) + 1:010d}",
                        "session_id": session_id,
                        "event_timestamp": event_timestamp,
                        "event_type": event_type,
                        "product_id": product_id,
                        "page_name": self._event_page_name(event_type),
                    }
                )

        return pd.DataFrame.from_records(records)

    @staticmethod
    def _event_page_name(event_type: str) -> str:
        """Map an event type to a readable application page."""

        page_mapping = {
            "session_start": "landing",
            "page_view": "home",
            "product_view": "product_detail",
            "add_to_cart": "basket",
            "begin_checkout": "checkout",
            "purchase": "confirmation",
        }
        return page_mapping[event_type]

    def generate_subscriptions(self, customers: pd.DataFrame) -> pd.DataFrame:
        """Generate optional service subscriptions for a customer subset."""

        requested_count = min(self.config.counts.subscriptions, len(customers))
        if requested_count == 0:
            return pd.DataFrame(
                columns=[
                    "subscription_id",
                    "customer_id",
                    "plan_name",
                    "start_date",
                    "end_date",
                    "subscription_status",
                    "monthly_fee",
                    "billing_cycle",
                    "currency",
                ]
            )

        activity_weights = customers["activity_score"].to_numpy(dtype=float)
        activity_weights = activity_weights / activity_weights.sum()

        selected_positions = self.rng.choice(
            len(customers),
            size=requested_count,
            replace=False,
            p=activity_weights,
        )

        selected = customers.iloc[selected_positions].reset_index(drop=True)
        records: list[dict[str, Any]] = []
        plan_fees = {"basic": 9.99, "plus": 19.99, "premium": 34.99, "business": 59.99}

        for index, (_, customer) in enumerate(selected.iterrows(), start=1):
            start_date = self._random_timestamp(
                earliest=pd.Timestamp(customer["signup_date"])
            ).normalize()
            status = str(self._choice(["active", "cancelled", "paused"], [0.68, 0.25, 0.07]))
            end_date: pd.Timestamp | None = None
            if status == "cancelled":
                proposed_end = start_date + pd.Timedelta(days=int(self.rng.integers(30, 520)))
                end_date = min(proposed_end, self.end)
                if end_date >= self.end:
                    status = "active"
                    end_date = None
            plan = str(
                self._choice(
                    list(plan_fees),
                    [0.38, 0.34, 0.21, 0.07],
                )
            )

            records.append(
                {
                    "subscription_id": f"SUB{index:07d}",
                    "customer_id": customer["customer_id"],
                    "plan_name": plan,
                    "start_date": start_date,
                    "end_date": end_date,
                    "subscription_status": status,
                    "monthly_fee": plan_fees[plan],
                    "billing_cycle": "monthly",
                    "currency": self.config.currency,
                }
            )

        return pd.DataFrame.from_records(records)

    def generate_support_cases(
        self,
        customers: pd.DataFrame,
        orders: pd.DataFrame,
    ) -> pd.DataFrame:
        """Generate customer-support interactions with service outcomes."""

        count = self.config.counts.support_cases
        if count == 0:
            return pd.DataFrame(
                columns=[
                    "case_id",
                    "customer_id",
                    "order_id",
                    "opened_timestamp",
                    "closed_timestamp",
                    "contact_channel",
                    "issue_type",
                    "priority",
                    "case_status",
                    "resolution_hours",
                    "satisfaction_score",
                ]
            )

        orders_by_customer = {
            customer_id: frame.sort_values("order_timestamp")
            for customer_id, frame in orders.groupby("customer_id")
        }
        customer_weights = customers["activity_score"].to_numpy(dtype=float)
        customer_weights = customer_weights / customer_weights.sum()
        records: list[dict[str, Any]] = []

        for index in range(1, count + 1):
            customer_position = int(self.rng.choice(len(customers), p=customer_weights))
            customer = customers.iloc[customer_position]
            customer_id = str(customer["customer_id"])
            customer_orders = orders_by_customer.get(customer_id)
            linked_order: pd.Series[Any] | None = None
            if (
                customer_orders is not None
                and not customer_orders.empty
                and self.rng.random() < 0.72
            ):
                linked_order = customer_orders.iloc[int(self.rng.integers(0, len(customer_orders)))]

            if linked_order is not None:
                order_id: str | None = str(linked_order["order_id"])
                earliest = pd.Timestamp(linked_order["order_timestamp"])
                issue_type = str(
                    self._choice(
                        [
                            "delivery",
                            "return",
                            "payment",
                            "product",
                            "account",
                            "subscription",
                        ],
                        [0.29, 0.22, 0.13, 0.18, 0.10, 0.08],
                    )
                )
            else:
                order_id = None
                earliest = pd.Timestamp(customer["signup_date"])
                issue_type = str(
                    self._choice(
                        ["account", "subscription", "general_enquiry"],
                        [0.42, 0.24, 0.34],
                    )
                )

            opened = self._random_timestamp(earliest=earliest)
            priority = str(
                self._choice(["low", "medium", "high", "urgent"], [0.30, 0.49, 0.17, 0.04])
            )
            resolution_scale = {
                "low": 16.0,
                "medium": 10.0,
                "high": 5.0,
                "urgent": 2.0,
            }[priority]
            resolution_hours = float(np.clip(self.rng.gamma(2.0, resolution_scale), 0.25, 240.0))
            closed = min(
                opened + pd.Timedelta(hours=resolution_hours),
                self.end + pd.Timedelta(days=3),
            )
            status = "resolved" if closed <= self.end else "open"
            satisfaction: int | None = None
            if status == "resolved":
                satisfaction = int(
                    np.clip(
                        round(5.4 - np.log1p(resolution_hours) + self.rng.normal(0, 0.8)),
                        1,
                        5,
                    )
                )

            records.append(
                {
                    "case_id": f"CAS{index:08d}",
                    "customer_id": customer_id,
                    "order_id": order_id,
                    "opened_timestamp": opened,
                    "closed_timestamp": closed if status == "resolved" else None,
                    "contact_channel": self._choice(
                        ["email", "phone", "chat", "social"], [0.30, 0.27, 0.38, 0.05]
                    ),
                    "issue_type": issue_type,
                    "priority": priority,
                    "case_status": status,
                    "resolution_hours": round(resolution_hours, 2)
                    if status == "resolved"
                    else None,
                    "satisfaction_score": satisfaction,
                }
            )

        return pd.DataFrame.from_records(records)

    def generate_loyalty_activities(
        self,
        customers: pd.DataFrame,
        orders: pd.DataFrame,
    ) -> pd.DataFrame:
        """Generate points activity for loyalty members."""

        count = self.config.counts.loyalty_activities
        loyalty_customers = customers.loc[customers["loyalty_member"]].copy()
        if count == 0 or loyalty_customers.empty:
            return pd.DataFrame(
                columns=[
                    "loyalty_activity_id",
                    "customer_id",
                    "order_id",
                    "activity_timestamp",
                    "activity_type",
                    "points_change",
                    "points_value",
                    "currency",
                ]
            )

        orders_by_customer = {
            customer_id: frame.sort_values("order_timestamp")
            for customer_id, frame in orders.groupby("customer_id")
        }
        loyalty_weights = loyalty_customers["activity_score"].to_numpy(dtype=float)
        loyalty_weights = loyalty_weights / loyalty_weights.sum()
        records: list[dict[str, Any]] = []

        for index in range(1, count + 1):
            customer_position = int(self.rng.choice(len(loyalty_customers), p=loyalty_weights))
            customer = loyalty_customers.iloc[customer_position]
            customer_id = str(customer["customer_id"])
            customer_orders = orders_by_customer.get(customer_id)
            order_id: str | None = None

            if (
                customer_orders is not None
                and not customer_orders.empty
                and self.rng.random() < 0.70
            ):
                order = customer_orders.iloc[int(self.rng.integers(0, len(customer_orders)))]
                order_id = str(order["order_id"])
                activity_timestamp = pd.Timestamp(order["order_timestamp"])
                activity_type = "earned"
                points_change = max(int(round(float(order["order_total"]))), 1)
            else:
                activity_timestamp = self._random_timestamp(
                    earliest=pd.Timestamp(customer["signup_date"])
                )
                activity_type = str(
                    self._choice(["bonus", "redeemed", "expired"], [0.42, 0.43, 0.15])
                )
                if activity_type == "bonus":
                    points_change = int(self.rng.integers(50, 501))
                elif activity_type == "redeemed":
                    points_change = -int(self.rng.integers(100, 1_001))
                else:
                    points_change = -int(self.rng.integers(25, 351))

            records.append(
                {
                    "loyalty_activity_id": f"LOY{index:09d}",
                    "customer_id": customer_id,
                    "order_id": order_id,
                    "activity_timestamp": activity_timestamp,
                    "activity_type": activity_type,
                    "points_change": points_change,
                    "points_value": round(points_change * 0.01, 2),
                    "currency": self.config.currency,
                }
            )

        return pd.DataFrame.from_records(records)
