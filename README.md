# Campus Bites Restaurant Ordering Database

## CS4092 Database Design and Development - Summer 2026

This individual final project demonstrates the complete development lifecycle
for a relational restaurant-ordering database. The system uses MySQL for data
storage and a Python command-line program for application-level interaction.

## Project Features

- Six normalized relations: `customers`, `staff`, `menu_items`,
  `customer_orders`, `order_items`, and `payments`
- Primary keys, foreign keys, uniqueness constraints, and validation checks
- Sample data for customers, staff, menu items, orders, order lines, and payments
- Six demonstration queries, including several multi-table queries
- Python CLI for menu browsing, customer registration, order placement,
  order history, staff menu management, and sales reporting
- Transaction-based order placement with inventory validation

## Repository Structure

```text
restaurant-ordering-database/
|-- README.md
|-- requirements.txt
|-- .env.example
|-- sql/
|   |-- 01_schema_and_data.sql
|   `-- 02_queries.sql
|-- src/
|   `-- app.py
|-- docs/
|   |-- Requirements_Document.pdf
|   |-- ER_Diagram.pdf
|   |-- Relational_Schema.pdf


## Setup

### 1. Install MySQL and Python

Use MySQL 8.0 or later and Python 3.10 or later.

### 2. Create and populate the database

From the repository root, run:

```bash
mysql -u root -p < sql/01_schema_and_data.sql
```

### 3. Configure the Python application

Create a `.env` file from `.env.example` and enter your MySQL credentials:

```bash
cp .env.example .env
```

### 4. Install the Python packages

```bash
python3 -m pip install -r requirements.txt
```

### 5. Run the CLI

```bash
python3 src/app.py
```

### 6. Run the demonstration SQL queries

```bash
mysql -u root -p < sql/02_queries.sql
```

## CLI Options

1. View the available menu
2. Search menu items
3. Register a customer
4. Place an order
5. View a customer's order history
6. Add a menu item
7. Change menu-item availability
8. View the daily sales summary
9. View full order details
0. Exit

## Design Notes

`order_items` resolves the many-to-many relationship between orders and menu
items. The `unit_price` column stores the price at the time of purchase so
historical totals remain accurate if a menu price later changes. The
application places an order inside one database transaction and locks selected
menu rows while verifying inventory.
