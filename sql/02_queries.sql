-- =============================================================================
-- CS4092 Final Project - Demonstration Queries
-- Includes six queries; Queries 2-6 use multiple tables.
-- =============================================================================

USE campus_bites_db;

-- Query 1: Display the available menu from lowest to highest price.
SELECT
  menu_item_id,
  item_name,
  category,
  price,
  stock_quantity
FROM menu_items
WHERE is_available = TRUE
ORDER BY price, item_name;

-- Query 2: Show customers and products purchased when the product costs
-- more than $8.00. This joins four tables.
SELECT
  CONCAT(c.first_name, ' ', c.last_name) AS customer_name,
  co.order_id,
  DATE(co.ordered_at) AS order_date,
  mi.item_name,
  oi.quantity,
  oi.unit_price,
  oi.quantity * oi.unit_price AS line_total
FROM customers AS c
JOIN customer_orders AS co
  ON co.customer_id = c.customer_id
JOIN order_items AS oi
  ON oi.order_id = co.order_id
JOIN menu_items AS mi
  ON mi.menu_item_id = oi.menu_item_id
WHERE oi.unit_price > 8.00
ORDER BY co.ordered_at, customer_name;

-- Query 3: Summarize each order with customer name and item count.
SELECT
  co.order_id,
  CONCAT(c.first_name, ' ', c.last_name) AS customer_name,
  co.order_status,
  co.order_type,
  SUM(oi.quantity) AS total_items,
  co.total_amount
FROM customer_orders AS co
JOIN customers AS c
  ON c.customer_id = co.customer_id
JOIN order_items AS oi
  ON oi.order_id = co.order_id
GROUP BY
  co.order_id,
  c.first_name,
  c.last_name,
  co.order_status,
  co.order_type,
  co.total_amount
ORDER BY co.order_id;

-- Query 4: Report completed-order sales by day.
SELECT
  DATE(co.ordered_at) AS sales_date,
  COUNT(DISTINCT co.order_id) AS completed_orders,
  SUM(co.subtotal) AS subtotal_sales,
  SUM(co.tax_amount) AS tax_collected,
  SUM(co.total_amount) AS total_revenue
FROM customer_orders AS co
JOIN payments AS p
  ON p.order_id = co.order_id
WHERE co.order_status = 'COMPLETED'
  AND p.payment_status = 'PAID'
GROUP BY DATE(co.ordered_at)
ORDER BY sales_date;

-- Query 5: Find the highest-selling menu items by quantity.
SELECT
  mi.item_name,
  mi.category,
  SUM(oi.quantity) AS units_sold,
  SUM(oi.quantity * oi.unit_price) AS item_revenue
FROM menu_items AS mi
JOIN order_items AS oi
  ON oi.menu_item_id = mi.menu_item_id
JOIN customer_orders AS co
  ON co.order_id = oi.order_id
WHERE co.order_status <> 'CANCELLED'
GROUP BY mi.menu_item_id, mi.item_name, mi.category
ORDER BY units_sold DESC, item_revenue DESC, mi.item_name;

-- Query 6: Display customer order history with payment status.
SELECT
  c.customer_id,
  CONCAT(c.first_name, ' ', c.last_name) AS customer_name,
  co.order_id,
  co.ordered_at,
  co.order_status,
  co.total_amount,
  p.payment_method,
  p.payment_status
FROM customers AS c
JOIN customer_orders AS co
  ON co.customer_id = c.customer_id
LEFT JOIN payments AS p
  ON p.order_id = co.order_id
ORDER BY c.customer_id, co.ordered_at DESC;

