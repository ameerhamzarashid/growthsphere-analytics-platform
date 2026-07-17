# Stage 2 — Synthetic Business Data Generator

## Objective

Stage 2 creates a deterministic, relational and reproducible synthetic dataset for the GrowthSphere platform.

The output represents a fictional omnichannel organisation operating across digital, physical, subscription, loyalty and customer-support channels.

## Generated tables

1. `customers`
2. `products`
3. `campaigns`
4. `orders`
5. `order_items`
6. `payments`
7. `returns`
8. `website_sessions`
9. `digital_events`
10. `subscriptions`
11. `support_cases`
12. `loyalty_activities`

## Business patterns

The generator includes:

- Distinct customer value segments
- Different purchasing activity levels
- Channel preferences
- Product categories and margins
- Seasonal November and December purchasing
- Campaign attribution and discounting
- Multi-item orders
- Shipping and tax calculations
- Category-sensitive returns
- Payment and refund reconciliation
- Digital conversion funnels
- Guest and identified website sessions
- Subscription status changes
- Support priorities and resolution outcomes
- Loyalty earning, redemption and expiry activity

## Reproducibility

The generation configuration supplies a fixed random seed.

Faker and NumPy use separate seeded generator instances. Running the generator with the same configuration produces identical business tables.

## Output layout

```text
data/synthetic/
├── .gitkeep
├── csv/
├── parquet/
└── metadata/
    ├── manifest.json
    └── quality_report.json