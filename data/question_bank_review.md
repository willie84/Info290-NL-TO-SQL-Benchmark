# Question bank for review

48 questions, 183 question-version pairs. Reporting date 2026-11-25. Answers were produced by running the reference SQL.

## Level 1

| ID | Topics | Role | Question | V1 | V2 | V3 | V4 |
|---|---|---|---|---|---|---|---|
| `n_customers` | none | held_out | How many customers are there? | 32 | 32 | 32 | 32 |
| `n_customers_west` | none | held_out | How many customers are in the West region? | 8 | 8 | 8 | 8 |
| `n_orders_canceled` | none | held_out | How many orders were canceled? | 4 | 4 | 4 | 4 |
| `orders_on_reporting_date` | none | held_out | How many orders were placed on the reporting date? | 4 | 4 | 4 | 4 |
| `earliest_order_date` | none | held_out | What is the earliest order date? | 2026-08-27 | 2026-08-27 | 2026-08-27 | 2026-08-27 |
| `gross_completed` | rename | feedback | What is the total original value of completed orders in cents? | 96800 | 96800 | 96800 | 96800 |
| `max_order_value` | rename | held_out | What is the largest order value in cents? | 8700 | 8700 | 8700 | 8700 |
| `n_orders_over_5000` | rename | held_out | How many orders have a value above 5000 cents? | 16 | 16 | 16 | 16 |
| `total_all_orders` | rename | held_out | What is the total value in cents of all orders, regardless of status? | 160000 | 160000 | 160000 | 168600 |
| `any_refund_orders` | status | feedback | How many orders had any kind of refund? | 4 | 4 | 4 | 7 |
| `partial_orders` | status | feedback | How many orders are partially refunded? | not asked | not asked | not asked | 3 |
| `partial_customers` | status | held_out | How many distinct customers have a partially refunded order? | not asked | not asked | not asked | 2 |

## Level 2

| ID | Topics | Role | Question | V1 | V2 | V3 | V4 |
|---|---|---|---|---|---|---|---|
| `active` | active | feedback | How many customers are active? | 16 | 8 | 8 | 8 |
| `active_east` | active | held_out | How many active customers are in the East region? | 4 | 2 | 2 | 2 |
| `active_ids` | active | held_out | List the customer_id of every active customer. Return one column, customer_id. | 10; 11; 12; 17; 18; 19; 1; 20; 25; 26; 27; 28; 2; 3; 4; 9 | 10; 17; 18; 1; 25; 26; 2; 9 | 10; 17; 18; 1; 25; 26; 2; 9 | 10; 17; 18; 1; 25; 26; 2; 9 |
| `customers_per_region` | none | held_out | How many customers are in each region? Return region, then the count. | East 8; North 8; South 8; West 8 | East 8; North 8; South 8; West 8 | East 8; North 8; South 8; West 8 | East 8; North 8; South 8; West 8 |
| `orders_per_status` | none | held_out | How many orders are there for each status? Return status, then the count. | canceled 4; completed 24; refunded 4 | canceled 4; completed 24; refunded 4 | canceled 4; completed 24; refunded 4 | canceled 4; completed 24; partially_refunded 3; refunded 4 |
| `orders_per_region` | none | held_out | How many orders were placed by customers in each region? Return region, then the count. | East 8; North 8; South 8; West 8 | East 8; North 8; South 8; West 8 | East 8; North 8; South 8; West 8 | East 10; North 9; South 8; West 8 |
| `n_customers_with_orders` | none | feedback | How many distinct customers have placed at least one order? | 28 | 28 | 28 | 28 |
| `completed_value_per_region` | rename | feedback | What is the total value in cents of completed orders for each region? Return region, then the total. | East 23300; North 23900; South 24500; West 25100 | East 23300; North 23900; South 24500; West 25100 | East 23300; North 23900; South 24500; West 25100 | East 23300; North 23900; South 24500; West 25100 |
| `avg_completed_value` | rename | held_out | What is the average value in cents of completed orders, rounded to the nearest whole number? | 4033 | 4033 | 4033 | 4033 |
| `value_by_status` | rename | held_out | What is the total order value in cents for each status? Return status, then the total. | canceled 29000; completed 96800; refunded 34200 | canceled 29000; completed 96800; refunded 34200 | canceled 29000; completed 96800; refunded 34200 | 4 rows: canceled 29000; completed 96800; partially_re... |
| `customers_any_refund` | status | held_out | How many distinct customers have an order with any kind of refund? | 4 | 4 | 4 | 5 |
| `partial_value` | status, rename | held_out | What is the total value in cents of partially refunded orders? | not asked | not asked | not asked | 8600 |

## Level 3

| ID | Topics | Role | Question | V1 | V2 | V3 | V4 |
|---|---|---|---|---|---|---|---|
| `active_region` | active | held_out | How many active customers are in each region? Return region, then the count. | East 4; North 4; South 4; West 4 | East 2; North 2; South 2; West 2 | East 2; North 2; South 2; West 2 | East 2; North 2; South 2; West 2 |
| `inactive_count` | active | held_out | How many customers are not active? | 16 | 24 | 24 | 24 |
| `lapsed_customers` | active | feedback | How many customers have at least one completed order but are not active? | 4 | 12 | 12 | 12 |
| `orders_by_active` | active | held_out | How many orders in total, of any status, were placed by active customers? | 20 | 12 | 12 | 12 |
| `never_ordered` | none | held_out | How many customers have never placed an order? | 4 | 4 | 4 | 4 |
| `repeat_customers` | none | held_out | How many customers have placed more than one order? | 4 | 4 | 4 | 6 |
| `no_completed` | none | feedback | How many customers have placed at least one order but have no completed orders? | 8 | 8 | 8 | 8 |
| `big_spenders` | rename | feedback | Which customers have a total completed order value above 6000 cents? Return one column, customer_id. | 13; 21; 29; 5 | 13; 21; 29; 5 | 13; 21; 29; 5 | 13; 21; 29; 5 |
| `above_avg_orders` | rename | held_out | How many orders have a value above the average value of all orders? | 16 | 16 | 16 | 16 |
| `region_top_value` | rename | held_out | Which region has the highest total value of completed orders? Return the region. | West | West | West | West |
| `refund_any_value` | status, rename | held_out | What is the total value in cents of orders that had any kind of refund? | 34200 | 34200 | 34200 | 42800 |
| `kept_orders` | status | feedback | How many orders were neither canceled nor refunded in any way? | 24 | 24 | 24 | 24 |

## Level 4

| ID | Topics | Role | Question | V1 | V2 | V3 | V4 |
|---|---|---|---|---|---|---|---|
| `active_value_region` | active, rename | held_out | For each region, what is the total value in cents of completed orders placed by active customers? Return region, then the total. | East 16400; North 16900; South 17400; West 17900 | East 6200; North 6500; South 6800; West 7100 | East 6200; North 6500; South 6800; West 7100 | East 6200; North 6500; South 6800; West 7100 |
| `active_share_region` | active | held_out | What percentage of each region's customers are active? Return region, then the percentage as a whole number. | East 50; North 50; South 50; West 50 | East 25; North 25; South 25; West 25 | East 25; North 25; South 25; West 25 | East 25; North 25; South 25; West 25 |
| `top_active_spender` | active, rename | held_out | Among active customers, which one has the highest total value of completed orders? Return the customer_id. | 28 | 25 | 25 | 25 |
| `avg_value_active` | active, rename | held_out | What is the average value in cents of completed orders placed by active customers, rounded to the nearest whole number? | 3430 | 2217 | 2217 | 2217 |
| `active_single_order` | active | feedback | How many active customers have placed exactly one order? | 12 | 4 | 4 | 4 |
| `active_or_refund` | active, status | held_out | How many customers are active or have an order with any kind of refund? | 20 | 12 | 12 | 13 |
| `top3_total_value` | rename | held_out | Which three customers have the highest total order value across all their orders, of any status? Return one column, customer_id. | 15; 23; 31 | 15; 23; 31 | 15; 23; 31 | 15; 31; 6 |
| `completed_share` | rename | held_out | What percentage of the total value of all orders comes from completed orders? Return a whole number. | 61 | 61 | 61 | 57 |
| `region_value_spread` | rename | held_out | For each region, what is the difference in cents between the largest and the smallest completed order? Return region, then the difference. | East 5700; North 5700; South 5700; West 5700 | East 5700; North 5700; South 5700; West 5700 | East 5700; North 5700; South 5700; West 5700 | East 5700; North 5700; South 5700; West 5700 |
| `refund_any_per_region` | status | held_out | For each region, how many orders had any kind of refund? Return region, then the count. | East 1; North 1; South 1; West 1 | East 1; North 1; South 1; West 1 | East 1; North 1; South 1; West 1 | East 3; North 2; South 1; West 1 |
| `last_order_over_30_days` | none | held_out | How many customers placed their most recent order more than 30 days before the reporting date? | 8 | 8 | 8 | 8 |
| `earliest_customer_region` | none | held_out | For each region, which customer placed the earliest order? Return region, then customer_id. | East 5; North 13; South 21; West 29 | East 5; North 13; South 21; West 29 | East 5; North 13; South 21; West 29 | East 5; North 13; South 21; West 29 |

## Reference SQL at V4

**`n_customers`**

```sql
SELECT COUNT(*) FROM customers
```

**`n_customers_west`**

```sql
SELECT COUNT(*) FROM customers WHERE region = 'West'
```

**`n_orders_canceled`**

```sql
SELECT COUNT(*) FROM orders WHERE status = 'canceled'
```

**`orders_on_reporting_date`**

```sql
SELECT COUNT(*) FROM orders WHERE order_date = '2026-11-25'
```

**`earliest_order_date`**

```sql
SELECT MIN(order_date) FROM orders
```

**`gross_completed`**

```sql
SELECT SUM(order_total) FROM orders WHERE status = 'completed'
```

**`max_order_value`**

```sql
SELECT MAX(order_total) FROM orders
```

**`n_orders_over_5000`**

```sql
SELECT COUNT(*) FROM orders WHERE order_total > 5000
```

**`total_all_orders`**

```sql
SELECT SUM(order_total) FROM orders
```

**`any_refund_orders`**

```sql
SELECT COUNT(*) FROM orders WHERE status IN ('refunded', 'partially_refunded')
```

**`partial_orders`**

```sql
SELECT COUNT(*) FROM orders WHERE status = 'partially_refunded'
```

**`partial_customers`**

```sql
SELECT COUNT(DISTINCT customer_id) FROM orders WHERE status = 'partially_refunded'
```

**`active`**

```sql
SELECT COUNT(DISTINCT o.customer_id) FROM orders o WHERE o.status = 'completed' AND o.order_date BETWEEN date('2026-11-25', '-29 days') AND '2026-11-25'
```

**`active_east`**

```sql
SELECT COUNT(DISTINCT c.customer_id) FROM customers c JOIN orders o ON o.customer_id = c.customer_id WHERE c.region = 'East' AND o.status = 'completed' AND o.order_date BETWEEN date('2026-11-25', '-29 days') AND '2026-11-25'
```

**`active_ids`**

```sql
SELECT DISTINCT o.customer_id FROM orders o WHERE o.status = 'completed' AND o.order_date BETWEEN date('2026-11-25', '-29 days') AND '2026-11-25'
```

**`customers_per_region`**

```sql
SELECT region, COUNT(*) FROM customers GROUP BY region
```

**`orders_per_status`**

```sql
SELECT status, COUNT(*) FROM orders GROUP BY status
```

**`orders_per_region`**

```sql
SELECT c.region, COUNT(*) FROM orders o JOIN customers c ON c.customer_id = o.customer_id GROUP BY c.region
```

**`n_customers_with_orders`**

```sql
SELECT COUNT(DISTINCT customer_id) FROM orders
```

**`completed_value_per_region`**

```sql
SELECT c.region, SUM(o.order_total) FROM orders o JOIN customers c ON c.customer_id = o.customer_id WHERE o.status = 'completed' GROUP BY c.region
```

**`avg_completed_value`**

```sql
SELECT CAST(ROUND(AVG(order_total)) AS INTEGER) FROM orders WHERE status = 'completed'
```

**`value_by_status`**

```sql
SELECT status, SUM(order_total) FROM orders GROUP BY status
```

**`customers_any_refund`**

```sql
SELECT COUNT(DISTINCT customer_id) FROM orders WHERE status IN ('refunded', 'partially_refunded')
```

**`partial_value`**

```sql
SELECT SUM(order_total) FROM orders WHERE status = 'partially_refunded'
```

**`active_region`**

```sql
SELECT c.region, COUNT(DISTINCT o.customer_id) FROM customers c LEFT JOIN orders o ON c.customer_id = o.customer_id AND o.status = 'completed' AND o.order_date BETWEEN date('2026-11-25', '-29 days') AND '2026-11-25' GROUP BY c.region
```

**`inactive_count`**

```sql
SELECT COUNT(*) FROM customers c WHERE c.customer_id NOT IN (SELECT DISTINCT o.customer_id FROM orders o WHERE o.status = 'completed' AND o.order_date BETWEEN date('2026-11-25', '-29 days') AND '2026-11-25')
```

**`lapsed_customers`**

```sql
SELECT COUNT(DISTINCT o2.customer_id) FROM orders o2 WHERE o2.status = 'completed' AND o2.customer_id NOT IN (SELECT DISTINCT o.customer_id FROM orders o WHERE o.status = 'completed' AND o.order_date BETWEEN date('2026-11-25', '-29 days') AND '2026-11-25')
```

**`orders_by_active`**

```sql
SELECT COUNT(*) FROM orders o2 WHERE o2.customer_id IN (SELECT DISTINCT o.customer_id FROM orders o WHERE o.status = 'completed' AND o.order_date BETWEEN date('2026-11-25', '-29 days') AND '2026-11-25')
```

**`never_ordered`**

```sql
SELECT COUNT(*) FROM customers c WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.customer_id)
```

**`repeat_customers`**

```sql
SELECT COUNT(*) FROM (SELECT customer_id FROM orders GROUP BY customer_id HAVING COUNT(*) > 1)
```

**`no_completed`**

```sql
SELECT COUNT(DISTINCT customer_id) FROM orders WHERE customer_id NOT IN (SELECT customer_id FROM orders WHERE status = 'completed')
```

**`big_spenders`**

```sql
SELECT customer_id FROM orders WHERE status = 'completed' GROUP BY customer_id HAVING SUM(order_total) > 6000
```

**`above_avg_orders`**

```sql
SELECT COUNT(*) FROM orders WHERE order_total > (SELECT AVG(order_total) FROM orders)
```

**`region_top_value`**

```sql
SELECT c.region FROM orders o JOIN customers c ON c.customer_id = o.customer_id WHERE o.status = 'completed' GROUP BY c.region ORDER BY SUM(o.order_total) DESC LIMIT 1
```

**`refund_any_value`**

```sql
SELECT SUM(order_total) FROM orders WHERE status IN ('refunded', 'partially_refunded')
```

**`kept_orders`**

```sql
SELECT COUNT(*) FROM orders WHERE status <> 'canceled' AND status NOT IN ('refunded', 'partially_refunded')
```

**`active_value_region`**

```sql
SELECT c.region, SUM(o2.order_total) FROM orders o2 JOIN customers c ON c.customer_id = o2.customer_id WHERE o2.status = 'completed' AND o2.customer_id IN (SELECT DISTINCT o.customer_id FROM orders o WHERE o.status = 'completed' AND o.order_date BETWEEN date('2026-11-25', '-29 days') AND '2026-11-25') GROUP BY c.region
```

**`active_share_region`**

```sql
SELECT c.region, CAST(ROUND(100.0 * COUNT(DISTINCT o.customer_id) / COUNT(DISTINCT c.customer_id)) AS INTEGER) FROM customers c LEFT JOIN orders o ON c.customer_id = o.customer_id AND o.status = 'completed' AND o.order_date BETWEEN date('2026-11-25', '-29 days') AND '2026-11-25' GROUP BY c.region
```

**`top_active_spender`**

```sql
SELECT o2.customer_id FROM orders o2 WHERE o2.status = 'completed' AND o2.customer_id IN (SELECT DISTINCT o.customer_id FROM orders o WHERE o.status = 'completed' AND o.order_date BETWEEN date('2026-11-25', '-29 days') AND '2026-11-25') GROUP BY o2.customer_id ORDER BY SUM(o2.order_total) DESC LIMIT 1
```

**`avg_value_active`**

```sql
SELECT CAST(ROUND(AVG(o2.order_total)) AS INTEGER) FROM orders o2 WHERE o2.status = 'completed' AND o2.customer_id IN (SELECT DISTINCT o.customer_id FROM orders o WHERE o.status = 'completed' AND o.order_date BETWEEN date('2026-11-25', '-29 days') AND '2026-11-25')
```

**`active_single_order`**

```sql
SELECT COUNT(*) FROM (SELECT o2.customer_id FROM orders o2 WHERE o2.customer_id IN (SELECT DISTINCT o.customer_id FROM orders o WHERE o.status = 'completed' AND o.order_date BETWEEN date('2026-11-25', '-29 days') AND '2026-11-25') GROUP BY o2.customer_id HAVING COUNT(*) = 1)
```

**`active_or_refund`**

```sql
SELECT COUNT(*) FROM customers c WHERE c.customer_id IN (SELECT DISTINCT o.customer_id FROM orders o WHERE o.status = 'completed' AND o.order_date BETWEEN date('2026-11-25', '-29 days') AND '2026-11-25') OR c.customer_id IN (SELECT customer_id FROM orders WHERE status IN ('refunded', 'partially_refunded'))
```

**`top3_total_value`**

```sql
SELECT customer_id FROM orders GROUP BY customer_id ORDER BY SUM(order_total) DESC LIMIT 3
```

**`completed_share`**

```sql
SELECT CAST(ROUND(100.0 * SUM(CASE WHEN status = 'completed' THEN order_total ELSE 0 END) / SUM(order_total)) AS INTEGER) FROM orders
```

**`region_value_spread`**

```sql
SELECT c.region, MAX(o.order_total) - MIN(o.order_total) FROM orders o JOIN customers c ON c.customer_id = o.customer_id WHERE o.status = 'completed' GROUP BY c.region
```

**`refund_any_per_region`**

```sql
SELECT c.region, COUNT(*) FROM orders o JOIN customers c ON c.customer_id = o.customer_id WHERE o.status IN ('refunded', 'partially_refunded') GROUP BY c.region
```

**`last_order_over_30_days`**

```sql
SELECT COUNT(*) FROM (SELECT customer_id FROM orders GROUP BY customer_id HAVING MAX(order_date) < date('2026-11-25', '-30 days'))
```

**`earliest_customer_region`**

```sql
SELECT c.region, o.customer_id FROM orders o JOIN customers c ON c.customer_id = o.customer_id WHERE o.order_date = (SELECT MIN(o2.order_date) FROM orders o2 JOIN customers c2 ON c2.customer_id = o2.customer_id WHERE c2.region = c.region)
```
