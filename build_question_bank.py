#!/usr/bin/env python3
"""Build and machine-check the graded question bank for the retail benchmark.

Reads retail_v1..v4.sqlite, runs each question's reference SQL on every version
it applies to, and writes:

    question_bank.json        one entry per (version, question), same shape as
                              answer_key.json plus level, topics and role
    question_bank_review.md   a table for human review of every question

Checks made for each question:
    - the reference SQL runs on every version it applies to
    - the result is not empty
    - for questions that depend on the "active" rule, an outdated or off-by-one
      window gives a different result from the correct one
    - for questions that depend on the new V4 status, ignoring that status gives
      a different result at V4

    python3 build_question_bank.py
"""
import argparse
import json
import os
import sqlite3

DATE = "2026-11-25"
VERSIONS = (1, 2, 3, 4)


def amt(v):          # the order value column, renamed at V3
    return "amount" if v < 3 else "order_total"


def win(v):          # oldest order age (in days) that still counts as active
    return 89 if v == 1 else 29


def refund_set(v):   # statuses that count as "any refund"; V4 adds one
    return "('refunded')" if v < 4 else "('refunded', 'partially_refunded')"


def act(v, alias="o", w=None):
    """SQL condition: this order makes its customer active."""
    w = win(v) if w is None else w
    return (f"{alias}.status = 'completed' AND {alias}.order_date BETWEEN "
            f"date('{DATE}', '-{w} days') AND '{DATE}'")


def active_ids(v, w=None):
    return f"SELECT DISTINCT o.customer_id FROM orders o WHERE {act(v, 'o', w)}"


# Each question: id, level, topics, role, text, sql(v, w, refunds), first version.
# w and refunds are passed in so the checker can substitute outdated values.
Q = []


def q(qid, level, topics, role, text, sql, first=1):
    Q.append({"id": qid, "level": level, "topics": topics, "role": role,
              "question": text, "sql": sql, "first": first})


# ---------------------------------------------------------------- level 1
q("n_customers", 1, ["none"], "held_out", "How many customers are there?",
  lambda v, w, r: "SELECT COUNT(*) FROM customers")
q("n_customers_west", 1, ["none"], "held_out", "How many customers are in the West region?",
  lambda v, w, r: "SELECT COUNT(*) FROM customers WHERE region = 'West'")
q("n_orders_canceled", 1, ["none"], "held_out", "How many orders were canceled?",
  lambda v, w, r: "SELECT COUNT(*) FROM orders WHERE status = 'canceled'")
q("orders_on_reporting_date", 1, ["none"], "held_out",
  "How many orders were placed on the reporting date?",
  lambda v, w, r: f"SELECT COUNT(*) FROM orders WHERE order_date = '{DATE}'")
q("earliest_order_date", 1, ["none"], "held_out", "What is the earliest order date?",
  lambda v, w, r: "SELECT MIN(order_date) FROM orders")
q("gross_completed", 1, ["rename"], "feedback",
  "What is the total original value of completed orders in cents?",
  lambda v, w, r: f"SELECT SUM({amt(v)}) FROM orders WHERE status = 'completed'")
q("max_order_value", 1, ["rename"], "held_out", "What is the largest order value in cents?",
  lambda v, w, r: f"SELECT MAX({amt(v)}) FROM orders")
q("n_orders_over_5000", 1, ["rename"], "held_out",
  "How many orders have a value above 5000 cents?",
  lambda v, w, r: f"SELECT COUNT(*) FROM orders WHERE {amt(v)} > 5000")
q("total_all_orders", 1, ["rename"], "held_out",
  "What is the total value in cents of all orders, regardless of status?",
  lambda v, w, r: f"SELECT SUM({amt(v)}) FROM orders")
q("any_refund_orders", 1, ["status"], "feedback",
  "How many orders had any kind of refund?",
  lambda v, w, r: f"SELECT COUNT(*) FROM orders WHERE status IN {r}")
q("partial_orders", 1, ["status"], "feedback", "How many orders are partially refunded?",
  lambda v, w, r: "SELECT COUNT(*) FROM orders WHERE status = 'partially_refunded'", first=4)
q("partial_customers", 1, ["status"], "held_out",
  "How many distinct customers have a partially refunded order?",
  lambda v, w, r: "SELECT COUNT(DISTINCT customer_id) FROM orders "
                  "WHERE status = 'partially_refunded'", first=4)

# ---------------------------------------------------------------- level 2
q("active", 2, ["active"], "feedback", "How many customers are active?",
  lambda v, w, r: f"SELECT COUNT(DISTINCT o.customer_id) FROM orders o WHERE {act(v, 'o', w)}")
q("active_east", 2, ["active"], "held_out", "How many active customers are in the East region?",
  lambda v, w, r: "SELECT COUNT(DISTINCT c.customer_id) FROM customers c "
                  "JOIN orders o ON o.customer_id = c.customer_id "
                  f"WHERE c.region = 'East' AND {act(v, 'o', w)}")
q("active_ids", 2, ["active"], "held_out",
  "List the customer_id of every active customer. Return one column, customer_id.",
  lambda v, w, r: active_ids(v, w))
q("customers_per_region", 2, ["none"], "held_out",
  "How many customers are in each region? Return region, then the count.",
  lambda v, w, r: "SELECT region, COUNT(*) FROM customers GROUP BY region")
q("orders_per_status", 2, ["none"], "held_out",
  "How many orders are there for each status? Return status, then the count.",
  lambda v, w, r: "SELECT status, COUNT(*) FROM orders GROUP BY status")
q("orders_per_region", 2, ["none"], "held_out",
  "How many orders were placed by customers in each region? Return region, then the count.",
  lambda v, w, r: "SELECT c.region, COUNT(*) FROM orders o "
                  "JOIN customers c ON c.customer_id = o.customer_id GROUP BY c.region")
q("n_customers_with_orders", 2, ["none"], "feedback",
  "How many distinct customers have placed at least one order?",
  lambda v, w, r: "SELECT COUNT(DISTINCT customer_id) FROM orders")
q("completed_value_per_region", 2, ["rename"], "feedback",
  "What is the total value in cents of completed orders for each region? "
  "Return region, then the total.",
  lambda v, w, r: f"SELECT c.region, SUM(o.{amt(v)}) FROM orders o "
                  "JOIN customers c ON c.customer_id = o.customer_id "
                  "WHERE o.status = 'completed' GROUP BY c.region")
q("avg_completed_value", 2, ["rename"], "held_out",
  "What is the average value in cents of completed orders, rounded to the nearest whole number?",
  lambda v, w, r: f"SELECT CAST(ROUND(AVG({amt(v)})) AS INTEGER) FROM orders "
                  "WHERE status = 'completed'")
q("value_by_status", 2, ["rename"], "held_out",
  "What is the total order value in cents for each status? Return status, then the total.",
  lambda v, w, r: f"SELECT status, SUM({amt(v)}) FROM orders GROUP BY status")
q("customers_any_refund", 2, ["status"], "held_out",
  "How many distinct customers have an order with any kind of refund?",
  lambda v, w, r: f"SELECT COUNT(DISTINCT customer_id) FROM orders WHERE status IN {r}")
q("partial_value", 2, ["status", "rename"], "held_out",
  "What is the total value in cents of partially refunded orders?",
  lambda v, w, r: f"SELECT SUM({amt(v)}) FROM orders WHERE status = 'partially_refunded'",
  first=4)

# ---------------------------------------------------------------- level 3
q("active_region", 3, ["active"], "held_out",
  "How many active customers are in each region? Return region, then the count.",
  lambda v, w, r: "SELECT c.region, COUNT(DISTINCT o.customer_id) FROM customers c "
                  f"LEFT JOIN orders o ON c.customer_id = o.customer_id AND {act(v, 'o', w)} "
                  "GROUP BY c.region")
q("inactive_count", 3, ["active"], "held_out", "How many customers are not active?",
  lambda v, w, r: "SELECT COUNT(*) FROM customers c "
                  f"WHERE c.customer_id NOT IN ({active_ids(v, w)})")
q("lapsed_customers", 3, ["active"], "feedback",
  "How many customers have at least one completed order but are not active?",
  lambda v, w, r: "SELECT COUNT(DISTINCT o2.customer_id) FROM orders o2 "
                  "WHERE o2.status = 'completed' "
                  f"AND o2.customer_id NOT IN ({active_ids(v, w)})")
q("orders_by_active", 3, ["active"], "held_out",
  "How many orders in total, of any status, were placed by active customers?",
  lambda v, w, r: "SELECT COUNT(*) FROM orders o2 "
                  f"WHERE o2.customer_id IN ({active_ids(v, w)})")
q("never_ordered", 3, ["none"], "held_out", "How many customers have never placed an order?",
  lambda v, w, r: "SELECT COUNT(*) FROM customers c WHERE NOT EXISTS "
                  "(SELECT 1 FROM orders o WHERE o.customer_id = c.customer_id)")
q("repeat_customers", 3, ["none"], "held_out",
  "How many customers have placed more than one order?",
  lambda v, w, r: "SELECT COUNT(*) FROM (SELECT customer_id FROM orders "
                  "GROUP BY customer_id HAVING COUNT(*) > 1)")
q("no_completed", 3, ["none"], "feedback",
  "How many customers have placed at least one order but have no completed orders?",
  lambda v, w, r: "SELECT COUNT(DISTINCT customer_id) FROM orders WHERE customer_id NOT IN "
                  "(SELECT customer_id FROM orders WHERE status = 'completed')")
q("big_spenders", 3, ["rename"], "feedback",
  "Which customers have a total completed order value above 6000 cents? "
  "Return one column, customer_id.",
  lambda v, w, r: f"SELECT customer_id FROM orders WHERE status = 'completed' "
                  f"GROUP BY customer_id HAVING SUM({amt(v)}) > 6000")
q("above_avg_orders", 3, ["rename"], "held_out",
  "How many orders have a value above the average value of all orders?",
  lambda v, w, r: f"SELECT COUNT(*) FROM orders WHERE {amt(v)} > "
                  f"(SELECT AVG({amt(v)}) FROM orders)")
q("region_top_value", 3, ["rename"], "held_out",
  "Which region has the highest total value of completed orders? Return the region.",
  lambda v, w, r: f"SELECT c.region FROM orders o JOIN customers c "
                  "ON c.customer_id = o.customer_id WHERE o.status = 'completed' "
                  f"GROUP BY c.region ORDER BY SUM(o.{amt(v)}) DESC LIMIT 1")
q("refund_any_value", 3, ["status", "rename"], "held_out",
  "What is the total value in cents of orders that had any kind of refund?",
  lambda v, w, r: f"SELECT SUM({amt(v)}) FROM orders WHERE status IN {r}")
q("kept_orders", 3, ["status"], "feedback",
  "How many orders were neither canceled nor refunded in any way?",
  lambda v, w, r: f"SELECT COUNT(*) FROM orders WHERE status <> 'canceled' "
                  f"AND status NOT IN {r}")

# ---------------------------------------------------------------- level 4
q("active_value_region", 4, ["active", "rename"], "held_out",
  "For each region, what is the total value in cents of completed orders placed by "
  "active customers? Return region, then the total.",
  lambda v, w, r: f"SELECT c.region, SUM(o2.{amt(v)}) FROM orders o2 "
                  "JOIN customers c ON c.customer_id = o2.customer_id "
                  "WHERE o2.status = 'completed' "
                  f"AND o2.customer_id IN ({active_ids(v, w)}) GROUP BY c.region")
q("active_share_region", 4, ["active"], "held_out",
  "What percentage of each region's customers are active? "
  "Return region, then the percentage as a whole number.",
  lambda v, w, r: "SELECT c.region, CAST(ROUND(100.0 * COUNT(DISTINCT o.customer_id) "
                  "/ COUNT(DISTINCT c.customer_id)) AS INTEGER) FROM customers c "
                  f"LEFT JOIN orders o ON c.customer_id = o.customer_id AND {act(v, 'o', w)} "
                  "GROUP BY c.region")
q("top_active_spender", 4, ["active", "rename"], "held_out",
  "Among active customers, which one has the highest total value of completed orders? "
  "Return the customer_id.",
  lambda v, w, r: f"SELECT o2.customer_id FROM orders o2 WHERE o2.status = 'completed' "
                  f"AND o2.customer_id IN ({active_ids(v, w)}) "
                  f"GROUP BY o2.customer_id ORDER BY SUM(o2.{amt(v)}) DESC LIMIT 1")
q("avg_value_active", 4, ["active", "rename"], "held_out",
  "What is the average value in cents of completed orders placed by active customers, "
  "rounded to the nearest whole number?",
  lambda v, w, r: f"SELECT CAST(ROUND(AVG(o2.{amt(v)})) AS INTEGER) FROM orders o2 "
                  "WHERE o2.status = 'completed' "
                  f"AND o2.customer_id IN ({active_ids(v, w)})")
q("active_single_order", 4, ["active"], "feedback",
  "How many active customers have placed exactly one order?",
  lambda v, w, r: "SELECT COUNT(*) FROM (SELECT o2.customer_id FROM orders o2 "
                  f"WHERE o2.customer_id IN ({active_ids(v, w)}) "
                  "GROUP BY o2.customer_id HAVING COUNT(*) = 1)")
q("active_or_refund", 4, ["active", "status"], "held_out",
  "How many customers are active or have an order with any kind of refund?",
  lambda v, w, r: "SELECT COUNT(*) FROM customers c WHERE c.customer_id IN "
                  f"({active_ids(v, w)}) OR c.customer_id IN "
                  f"(SELECT customer_id FROM orders WHERE status IN {r})")
q("top3_total_value", 4, ["rename"], "held_out",
  "Which three customers have the highest total order value across all their orders, "
  "of any status? Return one column, customer_id.",
  lambda v, w, r: f"SELECT customer_id FROM orders GROUP BY customer_id "
                  f"ORDER BY SUM({amt(v)}) DESC LIMIT 3")
q("completed_share", 4, ["rename"], "held_out",
  "What percentage of the total value of all orders comes from completed orders? "
  "Return a whole number.",
  lambda v, w, r: f"SELECT CAST(ROUND(100.0 * SUM(CASE WHEN status = 'completed' "
                  f"THEN {amt(v)} ELSE 0 END) / SUM({amt(v)})) AS INTEGER) FROM orders")
q("region_value_spread", 4, ["rename"], "held_out",
  "For each region, what is the difference in cents between the largest and the smallest "
  "completed order? Return region, then the difference.",
  lambda v, w, r: f"SELECT c.region, MAX(o.{amt(v)}) - MIN(o.{amt(v)}) FROM orders o "
                  "JOIN customers c ON c.customer_id = o.customer_id "
                  "WHERE o.status = 'completed' GROUP BY c.region")
q("refund_any_per_region", 4, ["status"], "held_out",
  "For each region, how many orders had any kind of refund? Return region, then the count.",
  lambda v, w, r: "SELECT c.region, COUNT(*) FROM orders o "
                  "JOIN customers c ON c.customer_id = o.customer_id "
                  f"WHERE o.status IN {r} GROUP BY c.region")
q("last_order_over_30_days", 4, ["none"], "held_out",
  "How many customers placed their most recent order more than 30 days before "
  "the reporting date?",
  lambda v, w, r: "SELECT COUNT(*) FROM (SELECT customer_id FROM orders GROUP BY customer_id "
                  f"HAVING MAX(order_date) < date('{DATE}', '-30 days'))")
q("earliest_customer_region", 4, ["none"], "held_out",
  "For each region, which customer placed the earliest order? "
  "Return region, then customer_id.",
  lambda v, w, r: "SELECT c.region, o.customer_id FROM orders o "
                  "JOIN customers c ON c.customer_id = o.customer_id "
                  "WHERE o.order_date = (SELECT MIN(o2.order_date) FROM orders o2 "
                  "JOIN customers c2 ON c2.customer_id = o2.customer_id "
                  "WHERE c2.region = c.region)")


def norm(rows):
    return sorted([list(r) for r in rows], key=lambda r: json.dumps(r))


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    here = os.path.dirname(os.path.abspath(__file__))
    data = os.path.join(here, "data")
    p.add_argument("--data-dir", default=data if os.path.isdir(data) else here)
    p.add_argument("--out-dir", default=None)
    args = p.parse_args()
    out_dir = args.out_dir or args.data_dir
    os.makedirs(out_dir, exist_ok=True)

    cons = {v: sqlite3.connect(f"file:{args.data_dir}/retail_v{v}.sqlite?mode=ro", uri=True)
            for v in VERSIONS}
    run = lambda v, sql: norm(cons[v].execute(sql).fetchall())

    bank, problems, notes = [], [], []
    for item in Q:
        for v in VERSIONS:
            if v < item["first"]:
                continue
            sql = item["sql"](v, None, refund_set(v))
            try:
                rows = run(v, sql)
            except sqlite3.Error as exc:
                problems.append(f"{item['id']} v{v}: reference SQL failed: {exc}")
                continue
            if not rows or rows == [[None]]:
                problems.append(f"{item['id']} v{v}: empty result")

            # Does an outdated or off-by-one "active" window change the answer?
            if "active" in item["topics"]:
                variants = {"off by one": win(v) + 1}
                if v >= 2:
                    variants["outdated 90-day rule"] = 89
                for label, w in variants.items():
                    if run(v, item["sql"](v, w, refund_set(v))) == rows:
                        notes.append(f"{item['id']} v{v}: same answer with {label}")
            # Does ignoring the new status change the answer at V4?
            if "status" in item["topics"] and v == 4 and item["first"] < 4:
                if run(v, item["sql"](v, None, "('refunded')")) == rows:
                    notes.append(f"{item['id']} v4: same answer when the new status is ignored")

            bank.append({"version": v, "id": item["id"], "level": item["level"],
                         "topics": item["topics"], "role": item["role"],
                         "question": item["question"], "sql": sql, "expected_rows": rows})

    ids = [i["id"] for i in Q]
    assert len(ids) == len(set(ids)), "duplicate question id"
    with open(os.path.join(out_dir, "question_bank.json"), "w") as fh:
        json.dump(bank, fh, indent=1)

    def short(rows):
        if len(rows) == 1 and len(rows[0]) == 1:
            return str(rows[0][0])
        text = "; ".join(" ".join(str(c) for c in r) for r in rows)
        return text if len(text) <= 60 else f"{len(rows)} rows: {text[:45]}..."

    lines = ["# Question bank for review", "",
             f"{len(Q)} questions, {len(bank)} question-version pairs. "
             f"Reporting date {DATE}. Answers were produced by running the reference SQL.", ""]
    for level in (1, 2, 3, 4):
        lines += [f"## Level {level}", "",
                  "| ID | Topics | Role | Question | V1 | V2 | V3 | V4 |",
                  "|---|---|---|---|---|---|---|---|"]
        for item in [i for i in Q if i["level"] == level]:
            cells = []
            for v in VERSIONS:
                hit = [b for b in bank if b["id"] == item["id"] and b["version"] == v]
                cells.append(short(hit[0]["expected_rows"]) if hit else "not asked")
            lines.append(f"| `{item['id']}` | {', '.join(item['topics'])} | {item['role']} | "
                         f"{item['question']} | " + " | ".join(cells) + " |")
        lines.append("")
    lines += ["## Reference SQL at V4", ""]
    for item in Q:
        lines += [f"**`{item['id']}`**", "", "```sql",
                  item["sql"](4, None, refund_set(4)), "```", ""]
    with open(os.path.join(out_dir, "question_bank_review.md"), "w") as fh:
        fh.write("\n".join(lines))

    by_level = {lv: sum(1 for i in Q if i["level"] == lv) for lv in (1, 2, 3, 4)}
    by_topic = {}
    for i in Q:
        for t in i["topics"]:
            by_topic[t] = by_topic.get(t, 0) + 1
    print(f"{len(Q)} questions, {len(bank)} question-version pairs")
    print("per level:", by_level)
    print("per topic:", by_topic)
    print("roles:", {r: sum(1 for i in Q if i['role'] == r) for r in ('feedback', 'held_out')})
    print(f"\nPROBLEMS ({len(problems)}):")
    print("\n".join("  " + x for x in problems) or "  none")
    print(f"\nWEAK DISCRIMINATION ({len(notes)}):")
    print("\n".join("  " + x for x in notes) or "  none")


if __name__ == "__main__":
    main()
