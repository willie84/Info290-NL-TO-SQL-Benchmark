# INFO 290 · Retail text-to-SQL database

Open any retail_vN.sqlite file as a SQLite database in DBeaver or a SQLite client. Each snapshot is ready to query. Try this query in V4:

    SELECT status, COUNT(*) AS orders
    FROM orders
    GROUP BY status
    ORDER BY status;

## Data and definitions

All customers and transactions are synthetic. The reporting date for every question is 2026-11-25. Each of the four regions has eight customers with deliberately chosen order histories, including customers with no orders, repeat buyers, canceled and fully refunded orders, and purchases on either side of the activity cutoffs. This small fixture makes results easy to audit.

The customers table contains one row per shopper. The orders table contains one row per order, linked by customer_id. Monetary values are original order amounts in USD cents, including for refunded orders. Refund amounts are not recorded. Dates are ISO calendar dates.

| Version | Change | Business definition |
| --- | --- | --- |
| V1 | Initial schema with orders.amount | A customer is active if they have at least one completed order in the last 90 calendar days, including the reporting date. |
| V2 | Business rule update only. Rows and columns match V1. | The window becomes 30 calendar days including the reporting date. |
| V3 | Rename orders.amount to orders.order_total. Values and units stay the same. | The V2 activity rule continues. |
| V4 | Add partially_refunded as an allowed order status and insert three orders with that status. | Only completed orders qualify for activity. Partially refunded orders are excluded. |

Use the rule text above as version-specific feedback. Keep future rules and answer_key.json outside the agent's input. Pass the fixed reporting date with every question. A window of 30 calendar days includes orders aged 0 through 29 days.

## Evaluation

answer_key.json contains versioned questions, reference SQL, and verified result rows. The active and active_region questions test the V2 definition change. Reserve active_region for evaluation after feedback. The gross_completed question tests the V3 rename, never_ordered is a retention check, and the two partial-refund questions first apply in V4. Treat these as starter cases when expanding the benchmark.

Run python3 build.py to regenerate the four snapshots and answer key in this folder. Only Python's standard library is required. The builder checks database integrity, foreign keys, and eighteen expected results before replacing the generated files.
