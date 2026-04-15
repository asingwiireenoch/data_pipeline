#!/usr/bin/env python3
"""Generate varied car-related datasets for pipeline testing."""
from __future__ import annotations

import csv
import json
import random
from pathlib import Path


def _write_csv(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")


def generate(output_dir: Path) -> list[Path]:
    random.seed(42)
    brands = ["Toyota", "Honda", "Ford", "BMW", "Hyundai", "Kia", "Nissan", "Tesla"]
    fuels = ["Petrol", "Diesel", "Hybrid", "EV"]
    transmissions = ["Manual", "Automatic"]

    files: list[Path] = []

    # 1) Used car listings (clean numeric columns)
    used_rows = []
    for i in range(1, 501):
        brand = random.choice(brands)
        used_rows.append(
            {
                "car_id": f"UC{i:04d}",
                "brand": brand,
                "model": f"{brand[:2].upper()}-{random.randint(1, 9)}",
                "year": random.randint(2012, 2025),
                "fuel_type": random.choice(fuels),
                "transmission": random.choice(transmissions),
                "mileage_km": random.randint(3000, 210000),
                "price_usd": random.randint(4500, 65000),
            }
        )
    p1 = output_dir / "cars_used_listings.csv"
    _write_csv(
        p1,
        used_rows,
        ["car_id", "brand", "model", "year", "fuel_type", "transmission", "mileage_km", "price_usd"],
    )
    files.append(p1)

    # 2) Service history (good for count-heavy aggregations)
    service_rows = []
    for i in range(1, 1201):
        service_rows.append(
            {
                "service_id": f"SVC{i:05d}",
                "brand": random.choice(brands),
                "service_type": random.choice(["Oil Change", "Brake Pads", "Battery", "Tyres", "Engine Check"]),
                "workshop_region": random.choice(["North", "South", "East", "West"]),
                "service_cost_usd": random.randint(35, 2200),
                "vehicle_age_years": random.randint(0, 15),
            }
        )
    p2 = output_dir / "cars_service_records.csv"
    _write_csv(
        p2,
        service_rows,
        ["service_id", "brand", "service_type", "workshop_region", "service_cost_usd", "vehicle_age_years"],
    )
    files.append(p2)

    # 3) EV charging sessions
    ev_rows = []
    for i in range(1, 801):
        ev_rows.append(
            {
                "session_id": f"EV{i:05d}",
                "brand": random.choice(["Tesla", "Hyundai", "Kia", "Nissan", "BMW"]),
                "city": random.choice(["Austin", "Dallas", "Seattle", "Boston", "Denver", "Phoenix"]),
                "charger_type": random.choice(["AC", "DC Fast"]),
                "energy_kwh": round(random.uniform(8.0, 88.0), 2),
                "cost_usd": round(random.uniform(2.5, 45.0), 2),
            }
        )
    p3 = output_dir / "cars_ev_charging.csv"
    _write_csv(
        p3,
        ev_rows,
        ["session_id", "brand", "city", "charger_type", "energy_kwh", "cost_usd"],
    )
    files.append(p3)

    # 4) Prices with currency symbols/commas to test robust numeric parsing
    mixed_rows = []
    for i in range(1, 401):
        price = random.randint(6000, 92000)
        mixed_rows.append(
            {
                "listing_id": f"MX{i:04d}",
                "brand": random.choice(brands),
                "country": random.choice(["US", "UK", "EU"]),
                "price": f"${price:,}" if random.random() < 0.7 else f"{price:,} USD",
                "odometer": f"{random.randint(2000, 250000):,} km",
            }
        )
    p4 = output_dir / "cars_mixed_price_formats.csv"
    _write_csv(p4, mixed_rows, ["listing_id", "brand", "country", "price", "odometer"])
    files.append(p4)

    # 5) JSON lines variant
    p5 = output_dir / "cars_sales_events.json"
    _write_jsonl(
        p5,
        [
            {
                "event_id": f"E{i:05d}",
                "brand": random.choice(brands),
                "dealer_city": random.choice(["NYC", "LA", "Chicago", "Miami", "Houston"]),
                "sold_price_usd": random.randint(7000, 78000),
                "discount_usd": random.randint(0, 5500),
            }
            for i in range(1, 701)
        ],
    )
    files.append(p5)

    return files


if __name__ == "__main__":
    target = Path(".dist/car-datasets")
    out = generate(target)
    print(f"Generated {len(out)} car datasets in {target.resolve()}")
    for f in out:
        print(f"- {f}")
