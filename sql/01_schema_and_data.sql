-- =============================================================================
-- CS4092 Final Project - Campus Bites Restaurant Ordering Database
-- MySQL 8.0+
-- Creates six normalized relations and inserts demonstration data.
-- =============================================================================

CREATE DATABASE IF NOT EXISTS campus_bites_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_0900_ai_ci;

USE campus_bites_db;

SET FOREIGN_KEY_CHECKS = 0;
DROP TABLE IF EXISTS payments;
DROP TABLE IF EXISTS order_items;
DROP TABLE IF EXISTS customer_orders;
DROP TABLE IF EXISTS menu_items;
DROP TABLE IF EXISTS staff;
DROP TABLE IF EXISTS customers;
SET FOREIGN_KEY_CHECKS = 1;

CREATE TABLE customers (
  customer_id INT UNSIGNED AUTO_INCREMENT,
  first_name VARCHAR(50) NOT NULL,
  last_name VARCHAR(50) NOT NULL,
  email VARCHAR(120) NOT NULL,
  phone VARCHAR(25),
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT pk_customers PRIMARY KEY (customer_id),
  CONSTRAINT uq_customers_email UNIQUE (email)
) ENGINE = InnoDB;

CREATE TABLE staff (
  staff_id INT UNSIGNED AUTO_INCREMENT,
  first_name VARCHAR(50) NOT NULL,
  last_name VARCHAR(50) NOT NULL,
  email VARCHAR(120) NOT NULL,
  role ENUM('MANAGER', 'CASHIER', 'KITCHEN') NOT NULL,
  hire_date DATE NOT NULL,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  CONSTRAINT pk_staff PRIMARY KEY (staff_id),
  CONSTRAINT uq_staff_email UNIQUE (email)
) ENGINE = InnoDB;

CREATE TABLE menu_items (
  menu_item_id INT UNSIGNED AUTO_INCREMENT,
  item_name VARCHAR(100) NOT NULL,
  description VARCHAR(255),
  category ENUM('APPETIZER', 'ENTREE', 'SIDE', 'DESSERT', 'DRINK') NOT NULL,
  price DECIMAL(8, 2) NOT NULL,
  is_available BOOLEAN NOT NULL DEFAULT TRUE,
  stock_quantity INT UNSIGNED NOT NULL DEFAULT 0,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT pk_menu_items PRIMARY KEY (menu_item_id),
  CONSTRAINT uq_menu_items_name UNIQUE (item_name),
  CONSTRAINT chk_menu_items_price CHECK (price > 0)
) ENGINE = InnoDB;

CREATE TABLE customer_orders (
  order_id INT UNSIGNED AUTO_INCREMENT,
  customer_id INT UNSIGNED NOT NULL,
  processed_by INT UNSIGNED,
  order_status ENUM(
    'PENDING', 'CONFIRMED', 'PREPARING', 'READY', 'COMPLETED', 'CANCELLED'
  ) NOT NULL DEFAULT 'PENDING',
  order_type ENUM('PICKUP', 'DELIVERY', 'DINE_IN') NOT NULL,
  delivery_address VARCHAR(255),
  ordered_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  subtotal DECIMAL(10, 2) NOT NULL,
  tax_amount DECIMAL(10, 2) NOT NULL,
  total_amount DECIMAL(10, 2) NOT NULL,
  CONSTRAINT pk_customer_orders PRIMARY KEY (order_id),
  CONSTRAINT fk_orders_customer FOREIGN KEY (customer_id)
    REFERENCES customers (customer_id)
    ON UPDATE CASCADE
    ON DELETE RESTRICT,
  CONSTRAINT fk_orders_staff FOREIGN KEY (processed_by)
    REFERENCES staff (staff_id)
    ON UPDATE CASCADE
    ON DELETE SET NULL,
  CONSTRAINT chk_orders_amounts CHECK (
    subtotal >= 0 AND tax_amount >= 0 AND total_amount = subtotal + tax_amount
  ),
  CONSTRAINT chk_delivery_address CHECK (
    order_type <> 'DELIVERY' OR delivery_address IS NOT NULL
  ),
  INDEX idx_orders_customer (customer_id),
  INDEX idx_orders_date (ordered_at)
) ENGINE = InnoDB;

CREATE TABLE order_items (
  order_item_id INT UNSIGNED AUTO_INCREMENT,
  order_id INT UNSIGNED NOT NULL,
  menu_item_id INT UNSIGNED NOT NULL,
  quantity SMALLINT UNSIGNED NOT NULL,
  unit_price DECIMAL(8, 2) NOT NULL,
  special_instructions VARCHAR(255),
  CONSTRAINT pk_order_items PRIMARY KEY (order_item_id),
  CONSTRAINT fk_order_items_order FOREIGN KEY (order_id)
    REFERENCES customer_orders (order_id)
    ON UPDATE CASCADE
    ON DELETE CASCADE,
  CONSTRAINT fk_order_items_menu_item FOREIGN KEY (menu_item_id)
    REFERENCES menu_items (menu_item_id)
    ON UPDATE CASCADE
    ON DELETE RESTRICT,
  CONSTRAINT chk_order_items_quantity CHECK (quantity > 0),
  CONSTRAINT chk_order_items_price CHECK (unit_price > 0),
  INDEX idx_order_items_order (order_id),
  INDEX idx_order_items_menu_item (menu_item_id)
) ENGINE = InnoDB;

CREATE TABLE payments (
  payment_id INT UNSIGNED AUTO_INCREMENT,
  order_id INT UNSIGNED NOT NULL,
  amount DECIMAL(10, 2) NOT NULL,
  payment_method ENUM('CASH', 'CREDIT_CARD', 'DEBIT_CARD', 'MOBILE') NOT NULL,
  payment_status ENUM('PENDING', 'PAID', 'FAILED', 'REFUNDED') NOT NULL,
  paid_at TIMESTAMP NULL,
  transaction_reference VARCHAR(60),
  CONSTRAINT pk_payments PRIMARY KEY (payment_id),
  CONSTRAINT uq_payments_order UNIQUE (order_id),
  CONSTRAINT uq_payments_reference UNIQUE (transaction_reference),
  CONSTRAINT fk_payments_order FOREIGN KEY (order_id)
    REFERENCES customer_orders (order_id)
    ON UPDATE CASCADE
    ON DELETE CASCADE,
  CONSTRAINT chk_payments_amount CHECK (amount >= 0)
) ENGINE = InnoDB;

INSERT INTO customers (first_name, last_name, email, phone) VALUES
  ('Amina', 'Bennani', 'amina.bennani@example.com', '513-555-0101'),
  ('Daniel', 'Reed', 'daniel.reed@example.com', '513-555-0102'),
  ('Sofia', 'Martinez', 'sofia.martinez@example.com', '513-555-0103'),
  ('Noah', 'Williams', 'noah.williams@example.com', '513-555-0104');

INSERT INTO staff (first_name, last_name, email, role, hire_date, is_active) VALUES
  ('Maya', 'Patel', 'maya.patel@campusbites.example', 'MANAGER', '2024-08-15', TRUE),
  ('Ethan', 'Brooks', 'ethan.brooks@campusbites.example', 'CASHIER', '2025-01-10', TRUE),
  ('Layla', 'Hassan', 'layla.hassan@campusbites.example', 'KITCHEN', '2025-05-20', TRUE);

INSERT INTO menu_items (
  item_name, description, category, price, is_available, stock_quantity
) VALUES
  ('Classic Burger', 'Beef patty, lettuce, tomato, onion, and house sauce', 'ENTREE', 9.99, TRUE, 50),
  ('Chicken Sandwich', 'Grilled chicken, pickles, lettuce, and garlic sauce', 'ENTREE', 8.49, TRUE, 40),
  ('Veggie Wrap', 'Roasted vegetables, hummus, and mixed greens', 'ENTREE', 7.99, TRUE, 30),
  ('French Fries', 'Crispy seasoned fries', 'SIDE', 3.49, TRUE, 100),
  ('Onion Rings', 'Beer-battered onion rings', 'SIDE', 4.29, TRUE, 60),
  ('Chocolate Shake', 'Chocolate ice cream blended with milk', 'DRINK', 4.99, TRUE, 25),
  ('Soft Drink', 'Choice of fountain beverage', 'DRINK', 2.49, TRUE, 100),
  ('Cheesecake', 'New York-style cheesecake slice', 'DESSERT', 5.99, TRUE, 20);

INSERT INTO customer_orders (
  customer_id, processed_by, order_status, order_type, delivery_address,
  ordered_at, subtotal, tax_amount, total_amount
) VALUES
  (1, 2, 'COMPLETED', 'PICKUP', NULL, '2026-07-25 12:15:00', 15.97, 1.25, 17.22),
  (2, 2, 'COMPLETED', 'DELIVERY', '245 University Ave, Cincinnati, OH',
   '2026-07-25 18:40:00', 21.27, 1.66, 22.93),
  (1, 1, 'READY', 'PICKUP', NULL, '2026-07-26 13:05:00', 12.98, 1.01, 13.99),
  (3, 3, 'PREPARING', 'DINE_IN', NULL, '2026-07-26 19:20:00', 31.94, 2.49, 34.43),
  (4, 2, 'PENDING', 'DELIVERY', '88 Clifton Way, Cincinnati, OH',
   '2026-07-27 17:30:00', 21.96, 1.71, 23.67);

INSERT INTO order_items (
  order_id, menu_item_id, quantity, unit_price, special_instructions
) VALUES
  (1, 1, 1, 9.99, 'No onions'),
  (1, 4, 1, 3.49, NULL),
  (1, 7, 1, 2.49, NULL),
  (2, 2, 2, 8.49, 'Sauce on the side'),
  (2, 5, 1, 4.29, NULL),
  (3, 3, 1, 7.99, NULL),
  (3, 6, 1, 4.99, NULL),
  (4, 1, 2, 9.99, NULL),
  (4, 4, 2, 3.49, NULL),
  (4, 7, 2, 2.49, NULL),
  (5, 8, 2, 5.99, NULL),
  (5, 6, 2, 4.99, NULL);

INSERT INTO payments (
  order_id, amount, payment_method, payment_status, paid_at, transaction_reference
) VALUES
  (1, 17.22, 'CREDIT_CARD', 'PAID', '2026-07-25 12:16:00', 'CB-20260725-0001'),
  (2, 22.93, 'DEBIT_CARD', 'PAID', '2026-07-25 18:41:00', 'CB-20260725-0002'),
  (3, 13.99, 'MOBILE', 'PAID', '2026-07-26 13:06:00', 'CB-20260726-0003'),
  (4, 34.43, 'CASH', 'PENDING', NULL, 'CB-20260726-0004'),
  (5, 23.67, 'CREDIT_CARD', 'PENDING', NULL, 'CB-20260727-0005');

-- Confirm that all six tables were created and populated.
SELECT 'customers' AS table_name, COUNT(*) AS row_count FROM customers
UNION ALL
SELECT 'staff', COUNT(*) FROM staff
UNION ALL
SELECT 'menu_items', COUNT(*) FROM menu_items
UNION ALL
SELECT 'customer_orders', COUNT(*) FROM customer_orders
UNION ALL
SELECT 'order_items', COUNT(*) FROM order_items
UNION ALL
SELECT 'payments', COUNT(*) FROM payments;

