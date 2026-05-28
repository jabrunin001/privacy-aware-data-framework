"""Synthetic e-commerce data with deliberately scattered PII.

Run:
    python -m src.generator.ecom_data
"""
import os
from pathlib import Path
import duckdb
import pandas as pd
from faker import Faker

PRODUCTS = ["streaming_basic", "streaming_premium", "merch_tee", "merch_hoodie"]

SAMPLE_TICKET_BODIES = [
    "Please update my email to {email}; my account is under name {name}.",
    "I'm calling from {phone} about my recent charge.",
    "Refund to {email} -- I never received the merch_tee.",
    "Cancel my subscription; reachable at {phone} or {email}.",
    "My address {address} is wrong; please correct it.",
]


def generate(n_customers: int = 500, n_orders: int = 1500, n_tickets: int = 200, seed: int = 42) -> dict[str, pd.DataFrame]:
    fake = Faker()
    fake.seed_instance(seed)
    import random
    random.seed(seed)

    customers = pd.DataFrame([{
        "customer_id": f"c_{i:05d}",
        "email": fake.email(),
        "phone": fake.phone_number(),
        "full_name": fake.name(),
        "address": fake.address().replace("\n", ", "),
        "country": fake.country_code(),
        "dob": fake.date_of_birth(minimum_age=18, maximum_age=80).isoformat(),
        "signup_date": fake.date_between(start_date="-3y").isoformat(),
    } for i in range(n_customers)])

    orders = pd.DataFrame([{
        "order_id": f"o_{i:06d}",
        "customer_id": (cust := customers.sample(1).iloc[0])["customer_id"],
        "email": cust["email"],    # PII duplicated by design
        "product": random.choice(PRODUCTS),
        "amount": round(random.uniform(5, 200), 2),
        "ts": fake.date_time_this_year().isoformat(),
    } for i in range(n_orders)])

    tickets = []
    for i in range(n_tickets):
        cust = customers.sample(1).iloc[0]
        body_template = random.choice(SAMPLE_TICKET_BODIES)
        body = body_template.format(
            email=cust["email"],
            phone=cust["phone"],
            name=cust["full_name"],
            address=cust["address"],
        )
        tickets.append({
            "ticket_id": f"t_{i:05d}",
            "customer_id": cust["customer_id"],
            "body": body,
            "ts": fake.date_time_this_year().isoformat(),
        })

    return {
        "customers": customers,
        "orders": orders,
        "support_tickets": pd.DataFrame(tickets),
    }


def write_to_duckdb(out: dict[str, pd.DataFrame], db_path: str) -> None:
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    con = duckdb.connect(db_path)
    con.execute("CREATE SCHEMA IF NOT EXISTS raw")
    for name, df in out.items():
        con.register(f"{name}_df", df)
        con.execute(f"CREATE OR REPLACE TABLE raw.{name} AS SELECT * FROM {name}_df")
        con.unregister(f"{name}_df")
    con.close()


if __name__ == "__main__":
    base_dir = Path(__file__).resolve().parents[2]
    db_path = str(base_dir / "data" / "duckdb" / "warehouse.duckdb")
    data = generate()
    write_to_duckdb(data, db_path)
    for name, df in data.items():
        print(f"raw.{name}: {len(df):,} rows")
