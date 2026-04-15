# Car Dataset Pipeline Presets

Use these values in the Pipeline page:

## 1) Used Listings
- File: `cars_used_listings.csv`
- `job_type`: `aggregate`
- `group_col`: `brand`
- `value_col`: `price_usd`

Alternative:
- `group_col`: `fuel_type`
- `value_col`: `mileage_km`

## 2) Service Records
- File: `cars_service_records.csv`
- `job_type`: `aggregate`
- `group_col`: `service_type`
- `value_col`: `service_cost_usd`

Alternative:
- `group_col`: `workshop_region`
- `value_col`: `service_cost_usd`

## 3) EV Charging
- File: `cars_ev_charging.csv`
- `job_type`: `aggregate`
- `group_col`: `city`
- `value_col`: `energy_kwh`

Alternative:
- `group_col`: `brand`
- `value_col`: `cost_usd`

## 4) Mixed Price Formats
- File: `cars_mixed_price_formats.csv`
- `job_type`: `aggregate`
- `group_col`: `brand`
- `value_col`: `price`

Alternative:
- `group_col`: `country`
- `value_col`: `price`

## 5) Sales Events (JSON lines)
- File: `cars_sales_events.json`
- `job_type`: `aggregate`
- `group_col`: `dealer_city`
- `value_col`: `sold_price_usd`

Alternative:
- `group_col`: `brand`
- `value_col`: `discount_usd`
