"""Rebuild the four SQLite snapshots and the evaluator's starter answer key."""
import json
import sqlite3
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
REPORT_DATE = date(2026, 11, 25)
REGIONS = ("East", "North", "South", "West")
# Each list describes one customer's orders as (days ago, status, USD cents).
HISTORIES = (
    [(0, "completed", 1200), (10, "completed", 1800)],
    [(29, "completed", 3200)],
    [(30, "completed", 4500)],
    [(89, "completed", 5700)],
    [(90, "completed", 6900)],
    [(5, "canceled", 7100)],
    [(2, "refunded", 8400)],
    [],
)


def build(db, version):
    money = "amount" if version <= 2 else "order_total"
    statuses = ["completed", "canceled", "refunded"]
    if version == 4:
        statuses.append("partially_refunded")
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript(f"""
        CREATE TABLE customers (
            customer_id INTEGER PRIMARY KEY,
            customer_name TEXT NOT NULL,
            region TEXT NOT NULL
        );
        CREATE TABLE orders (
            order_id INTEGER PRIMARY KEY,
            customer_id INTEGER NOT NULL REFERENCES customers(customer_id),
            order_date TEXT NOT NULL,
            status TEXT NOT NULL CHECK (status IN {tuple(statuses)}),
            {money} INTEGER NOT NULL CHECK ({money} >= 0)
        );
        CREATE INDEX orders_by_customer ON orders(customer_id);
    """)
    for group, region in enumerate(REGIONS):
        for position, history in enumerate(HISTORIES):
            customer = group * len(HISTORIES) + position + 1
            db.execute("INSERT INTO customers VALUES (?, ?, ?)",
                       (customer, f"Shopper {customer:02}", region))
            for age, status, cents in history:
                day = REPORT_DATE - timedelta(days=age)
                db.execute("INSERT INTO orders VALUES (NULL, ?, ?, ?, ?)",
                           (customer, day.isoformat(), status, cents + group * 100))
    if version == 4:
        # Two orders for one customer and one for another test distinct counts.
        db.executemany("INSERT INTO orders VALUES (NULL, ?, ?, 'partially_refunded', ?)",
                       [(6, "2026-11-22", 2600), (6, "2026-11-23", 1900),
                        (15, "2026-11-24", 4100)])
    db.commit()
    assert db.execute("PRAGMA integrity_check").fetchone() == ("ok",)
    assert not db.execute("PRAGMA foreign_key_check").fetchall()


def reference_cases(version):
    days = 90 if version == 1 else 30
    money = "amount" if version <= 2 else "order_total"
    active = f"""o.status = 'completed'
      AND o.order_date BETWEEN date('2026-11-25', '-{days - 1} days') AND '2026-11-25'"""
    count = 16 if version == 1 else 8
    yield ("active", "How many customers are active?", f"""
        SELECT COUNT(DISTINCT o.customer_id) FROM orders o WHERE {active}""", [(count,)])
    yield ("active_region", "How many active customers are in each region?", f"""
        SELECT c.region, COUNT(DISTINCT o.customer_id)
        FROM customers c LEFT JOIN orders o ON c.customer_id = o.customer_id AND {active}
        GROUP BY c.region ORDER BY c.region""", [(r, count // 4) for r in sorted(REGIONS)])
    yield ("never_ordered", "How many customers have never placed an order?", """
        SELECT COUNT(*) FROM customers c WHERE NOT EXISTS
        (SELECT 1 FROM orders o WHERE o.customer_id = c.customer_id)""", [(4,)])
    yield ("gross_completed", "What is the total original value of completed orders in cents?", f"""
        SELECT SUM({money}) FROM orders WHERE status = 'completed'""", [(96800,)])
    if version == 4:
        yield ("partial_orders", "How many orders are partially refunded?", """
            SELECT COUNT(*) FROM orders WHERE status = 'partially_refunded'""", [(3,)])
        yield ("partial_customers", "How many distinct customers have a partially refunded order?", """
            SELECT COUNT(DISTINCT customer_id) FROM orders WHERE status = 'partially_refunded'""", [(2,)])


def main():
    records = []
    with TemporaryDirectory(dir=ROOT) as temp:
        staging = Path(temp)
        for version in range(1, 5):
            db = sqlite3.connect(staging / f"retail_v{version}.sqlite")
            try:
                build(db, version)
                for key, question, sql, expected in reference_cases(version):
                    rows = db.execute(sql).fetchall()
                    if rows != expected:
                        raise ValueError((version, key, expected, rows))
                    records.append(dict(version=version, id=key, question=question,
                                        sql=sql.strip(), expected_rows=rows))
            finally:
                db.close()
        (staging / "answer_key.json").write_text(json.dumps(records, indent=2) + "\n")
        for file in staging.iterdir():
            file.replace(ROOT / file.name)
    print(f"Verified {len(records)} answers across four snapshots.")


if __name__ == "__main__":
    main()
