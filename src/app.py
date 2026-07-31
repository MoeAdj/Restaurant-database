"""Campus Bites command-line application for the CS4092 final project."""

import os
import sys
import uuid
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path

import mysql.connector
from dotenv import load_dotenv
from mysql.connector import Error


PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

TAX_RATE = Decimal("0.078")
VALID_CATEGORIES = ("APPETIZER", "ENTREE", "SIDE", "DESSERT", "DRINK")
VALID_PAYMENT_METHODS = ("CASH", "CREDIT_CARD", "DEBIT_CARD", "MOBILE")


def get_connection():
    """Create a MySQL connection using values from the local .env file."""
    required_variables = ("DB_HOST", "DB_USER", "DB_PASSWORD", "DB_NAME")
    missing = [name for name in required_variables if not os.getenv(name)]
    if missing:
        raise RuntimeError(
            "Missing database settings: "
            + ", ".join(missing)
            + ". Copy .env.example to .env and enter your MySQL credentials."
        )

    return mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME"),
        # Ordinary reads and single-row staff updates commit immediately.
        # Order placement starts its own explicit multi-step transaction.
        autocommit=True,
    )


def print_heading(title):
    """Print a consistent heading in the terminal."""
    print(f"\n{'=' * 72}")
    print(title)
    print("=" * 72)


def read_positive_integer(prompt):
    """Ask until the user enters a positive whole number."""
    while True:
        try:
            value = int(input(prompt).strip())
            if value > 0:
                return value
        except ValueError:
            pass
        print("Please enter a positive whole number.")


def read_money(prompt):
    """Ask until the user enters a positive monetary amount."""
    while True:
        try:
            value = Decimal(input(prompt).strip()).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
            if value > 0:
                return value
        except InvalidOperation:
            pass
        print("Please enter a positive amount, such as 9.99.")


def view_menu(connection):
    """Display menu items that can currently be ordered."""
    print_heading("Available Menu")
    query = """
        SELECT menu_item_id, item_name, category, price, stock_quantity
        FROM menu_items
        WHERE is_available = TRUE AND stock_quantity > 0
        ORDER BY category, item_name
    """
    cursor = connection.cursor(dictionary=True)
    cursor.execute(query)
    items = cursor.fetchall()
    cursor.close()

    if not items:
        print("No menu items are currently available.")
        return

    print(f"{'ID':<5}{'Item':<25}{'Category':<15}{'Price':>10}{'Stock':>10}")
    print("-" * 65)
    for item in items:
        print(
            f"{item['menu_item_id']:<5}"
            f"{item['item_name']:<25}"
            f"{item['category']:<15}"
            f"${item['price']:>9.2f}"
            f"{item['stock_quantity']:>10}"
        )


def search_menu(connection):
    """Search available menu items by name, description, or category."""
    keyword = input("Enter a menu search term: ").strip()
    if not keyword:
        print("The search term cannot be empty.")
        return

    query = """
        SELECT menu_item_id, item_name, description, category, price
        FROM menu_items
        WHERE is_available = TRUE
          AND (
            item_name LIKE %s
            OR description LIKE %s
            OR category LIKE %s
          )
        ORDER BY item_name
    """
    search_value = f"%{keyword}%"
    cursor = connection.cursor(dictionary=True)
    cursor.execute(query, (search_value, search_value, search_value))
    results = cursor.fetchall()
    cursor.close()

    print_heading(f"Menu Search Results for '{keyword}'")
    if not results:
        print("No matching menu items were found.")
        return

    for item in results:
        print(
            f"{item['menu_item_id']}. {item['item_name']} "
            f"({item['category']}) - ${item['price']:.2f}"
        )
        print(f"   {item['description'] or 'No description'}")


def register_customer(connection):
    """Insert a new customer and display the assigned identifier."""
    print_heading("Register Customer")
    first_name = input("First name: ").strip()
    last_name = input("Last name: ").strip()
    email = input("Email: ").strip().lower()
    phone = input("Phone (optional): ").strip() or None

    if not first_name or not last_name or not email:
        print("First name, last name, and email are required.")
        return

    query = """
        INSERT INTO customers (first_name, last_name, email, phone)
        VALUES (%s, %s, %s, %s)
    """
    cursor = connection.cursor()
    try:
        cursor.execute(query, (first_name, last_name, email, phone))
        connection.commit()
        print(f"Customer registered successfully with ID {cursor.lastrowid}.")
    except Error as error:
        connection.rollback()
        if error.errno == 1062:
            print("A customer with that email address already exists.")
        else:
            print(f"Customer registration failed: {error}")
    finally:
        cursor.close()


def choose_order_type():
    """Return a valid database order type selected from the terminal."""
    choices = {"1": "PICKUP", "2": "DELIVERY", "3": "DINE_IN"}
    print("1. Pickup")
    print("2. Delivery")
    print("3. Dine in")
    while True:
        selection = input("Select order type: ").strip()
        if selection in choices:
            return choices[selection]
        print("Please select 1, 2, or 3.")


def choose_payment_method():
    """Return a valid payment method selected from the terminal."""
    print("Payment methods:")
    for index, method in enumerate(VALID_PAYMENT_METHODS, start=1):
        print(f"{index}. {method.replace('_', ' ').title()}")

    while True:
        selection = input("Select payment method: ").strip()
        if selection.isdigit() and 1 <= int(selection) <= len(VALID_PAYMENT_METHODS):
            return VALID_PAYMENT_METHODS[int(selection) - 1]
        print(f"Please select a number from 1 to {len(VALID_PAYMENT_METHODS)}.")


def collect_order_items():
    """Collect menu-item identifiers, quantities, and notes from the user."""
    selections = []
    print("\nEnter menu items. Enter 0 when the order is complete.")
    while True:
        raw_item_id = input("Menu item ID (0 to finish): ").strip()
        if raw_item_id == "0":
            break
        if not raw_item_id.isdigit() or int(raw_item_id) <= 0:
            print("Please enter a valid menu item ID.")
            continue

        quantity = read_positive_integer("Quantity: ")
        instructions = input("Special instructions (optional): ").strip() or None
        menu_item_id = int(raw_item_id)
        existing_selection = next(
            (
                item
                for item in selections
                if item["menu_item_id"] == menu_item_id
            ),
            None,
        )
        if existing_selection:
            existing_selection["quantity"] += quantity
            if instructions:
                previous_notes = existing_selection["special_instructions"]
                existing_selection["special_instructions"] = (
                    f"{previous_notes}; {instructions}"
                    if previous_notes
                    else instructions
                )
        else:
            selections.append(
                {
                    "menu_item_id": menu_item_id,
                    "quantity": quantity,
                    "special_instructions": instructions,
                }
            )
    return selections


def place_order(connection):
    """Create an order, its line items, payment, and inventory updates atomically."""
    print_heading("Place an Order")
    customer_id = read_positive_integer("Customer ID: ")
    order_type = choose_order_type()
    delivery_address = None
    if order_type == "DELIVERY":
        delivery_address = input("Delivery address: ").strip()
        if not delivery_address:
            print("A delivery address is required.")
            return

    view_menu(connection)
    selections = collect_order_items()
    if not selections:
        print("The order was cancelled because no items were selected.")
        return

    payment_method = choose_payment_method()
    cursor = connection.cursor(dictionary=True)

    try:
        connection.start_transaction()

        cursor.execute(
            "SELECT customer_id FROM customers WHERE customer_id = %s",
            (customer_id,),
        )
        if cursor.fetchone() is None:
            raise ValueError(f"Customer ID {customer_id} does not exist.")

        validated_items = []
        subtotal = Decimal("0.00")

        for selection in selections:
            cursor.execute(
                """
                SELECT menu_item_id, item_name, price, is_available, stock_quantity
                FROM menu_items
                WHERE menu_item_id = %s
                FOR UPDATE
                """,
                (selection["menu_item_id"],),
            )
            menu_item = cursor.fetchone()

            if menu_item is None:
                raise ValueError(
                    f"Menu item ID {selection['menu_item_id']} does not exist."
                )
            if not menu_item["is_available"]:
                raise ValueError(f"{menu_item['item_name']} is not available.")
            if selection["quantity"] > menu_item["stock_quantity"]:
                raise ValueError(
                    f"Only {menu_item['stock_quantity']} units of "
                    f"{menu_item['item_name']} are in stock."
                )

            line_total = menu_item["price"] * selection["quantity"]
            subtotal += line_total
            validated_items.append({**selection, **menu_item})

        subtotal = subtotal.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        tax_amount = (subtotal * TAX_RATE).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        total_amount = subtotal + tax_amount

        cursor.execute(
            """
            INSERT INTO customer_orders (
              customer_id, order_status, order_type, delivery_address,
              subtotal, tax_amount, total_amount
            )
            VALUES (%s, 'CONFIRMED', %s, %s, %s, %s, %s)
            """,
            (
                customer_id,
                order_type,
                delivery_address,
                subtotal,
                tax_amount,
                total_amount,
            ),
        )
        order_id = cursor.lastrowid

        for item in validated_items:
            cursor.execute(
                """
                INSERT INTO order_items (
                  order_id, menu_item_id, quantity, unit_price,
                  special_instructions
                )
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    order_id,
                    item["menu_item_id"],
                    item["quantity"],
                    item["price"],
                    item["special_instructions"],
                ),
            )
            cursor.execute(
                """
                UPDATE menu_items
                SET stock_quantity = stock_quantity - %s
                WHERE menu_item_id = %s
                """,
                (item["quantity"], item["menu_item_id"]),
            )

        transaction_reference = (
            f"CLI-{datetime.now():%Y%m%d%H%M%S}-{uuid.uuid4().hex[:8].upper()}"
        )
        cursor.execute(
            """
            INSERT INTO payments (
              order_id, amount, payment_method, payment_status,
              paid_at, transaction_reference
            )
            VALUES (%s, %s, %s, 'PAID', CURRENT_TIMESTAMP, %s)
            """,
            (order_id, total_amount, payment_method, transaction_reference),
        )

        connection.commit()
        print("\nOrder placed successfully.")
        print(f"Order ID: {order_id}")
        print(f"Subtotal: ${subtotal:.2f}")
        print(f"Tax:      ${tax_amount:.2f}")
        print(f"Total:    ${total_amount:.2f}")
        print(f"Payment reference: {transaction_reference}")

    except (Error, ValueError) as error:
        connection.rollback()
        print(f"Order was not created: {error}")
    finally:
        cursor.close()


def view_customer_orders(connection):
    """Display order history for one customer."""
    customer_id = read_positive_integer("Customer ID: ")
    query = """
        SELECT
          co.order_id,
          co.ordered_at,
          co.order_status,
          co.order_type,
          co.total_amount,
          COALESCE(p.payment_status, 'NO PAYMENT') AS payment_status
        FROM customer_orders AS co
        LEFT JOIN payments AS p ON p.order_id = co.order_id
        WHERE co.customer_id = %s
        ORDER BY co.ordered_at DESC
    """
    cursor = connection.cursor(dictionary=True)
    cursor.execute(query, (customer_id,))
    orders = cursor.fetchall()
    cursor.close()

    print_heading(f"Order History for Customer {customer_id}")
    if not orders:
        print("No orders were found for that customer.")
        return

    for order in orders:
        print(
            f"Order {order['order_id']} | {order['ordered_at']} | "
            f"{order['order_type']} | {order['order_status']} | "
            f"${order['total_amount']:.2f} | {order['payment_status']}"
        )


def add_menu_item(connection):
    """Allow a staff user to add a new menu item."""
    print_heading("Add Menu Item")
    item_name = input("Item name: ").strip()
    description = input("Description: ").strip() or None
    print(f"Categories: {', '.join(VALID_CATEGORIES)}")
    category = input("Category: ").strip().upper()
    price = read_money("Price: $")
    stock_quantity = read_positive_integer("Starting stock quantity: ")

    if not item_name:
        print("The item name is required.")
        return
    if category not in VALID_CATEGORIES:
        print("The category is not valid.")
        return

    query = """
        INSERT INTO menu_items (
          item_name, description, category, price, is_available, stock_quantity
        )
        VALUES (%s, %s, %s, %s, TRUE, %s)
    """
    cursor = connection.cursor()
    try:
        cursor.execute(
            query, (item_name, description, category, price, stock_quantity)
        )
        connection.commit()
        print(f"Menu item added successfully with ID {cursor.lastrowid}.")
    except Error as error:
        connection.rollback()
        print(f"Menu item was not added: {error}")
    finally:
        cursor.close()


def update_menu_availability(connection):
    """Change whether a menu item can currently be ordered."""
    menu_item_id = read_positive_integer("Menu item ID: ")
    answer = input("Make this item available? (y/n): ").strip().lower()
    if answer not in ("y", "n"):
        print("Please enter y or n.")
        return

    cursor = connection.cursor()
    cursor.execute(
        """
        UPDATE menu_items
        SET is_available = %s
        WHERE menu_item_id = %s
        """,
        (answer == "y", menu_item_id),
    )
    connection.commit()
    if cursor.rowcount:
        print("Menu availability updated successfully.")
    else:
        print("No menu item was found with that ID.")
    cursor.close()


def view_daily_sales(connection):
    """Display paid, completed-order totals for a selected date."""
    sales_date = input("Sales date (YYYY-MM-DD): ").strip()
    try:
        datetime.strptime(sales_date, "%Y-%m-%d")
    except ValueError:
        print("Please enter the date in YYYY-MM-DD format.")
        return

    query = """
        SELECT
          COUNT(DISTINCT co.order_id) AS completed_orders,
          COALESCE(SUM(co.subtotal), 0) AS subtotal_sales,
          COALESCE(SUM(co.tax_amount), 0) AS tax_collected,
          COALESCE(SUM(co.total_amount), 0) AS total_revenue
        FROM customer_orders AS co
        JOIN payments AS p ON p.order_id = co.order_id
        WHERE DATE(co.ordered_at) = %s
          AND co.order_status = 'COMPLETED'
          AND p.payment_status = 'PAID'
    """
    cursor = connection.cursor(dictionary=True)
    cursor.execute(query, (sales_date,))
    summary = cursor.fetchone()
    cursor.close()

    print_heading(f"Completed Sales for {sales_date}")
    print(f"Completed orders: {summary['completed_orders']}")
    print(f"Subtotal sales:  ${summary['subtotal_sales']:.2f}")
    print(f"Tax collected:   ${summary['tax_collected']:.2f}")
    print(f"Total revenue:   ${summary['total_revenue']:.2f}")


def view_order_details(connection):
    """Display one order and every line item using a multi-table query."""
    order_id = read_positive_integer("Order ID: ")
    order_query = """
        SELECT
          co.order_id,
          CONCAT(c.first_name, ' ', c.last_name) AS customer_name,
          co.ordered_at,
          co.order_status,
          co.order_type,
          co.delivery_address,
          co.subtotal,
          co.tax_amount,
          co.total_amount,
          p.payment_method,
          p.payment_status
        FROM customer_orders AS co
        JOIN customers AS c ON c.customer_id = co.customer_id
        LEFT JOIN payments AS p ON p.order_id = co.order_id
        WHERE co.order_id = %s
    """
    item_query = """
        SELECT
          mi.item_name,
          oi.quantity,
          oi.unit_price,
          oi.quantity * oi.unit_price AS line_total,
          oi.special_instructions
        FROM order_items AS oi
        JOIN menu_items AS mi ON mi.menu_item_id = oi.menu_item_id
        WHERE oi.order_id = %s
        ORDER BY oi.order_item_id
    """
    cursor = connection.cursor(dictionary=True)
    cursor.execute(order_query, (order_id,))
    order = cursor.fetchone()
    if order is None:
        cursor.close()
        print("No order was found with that ID.")
        return

    cursor.execute(item_query, (order_id,))
    items = cursor.fetchall()
    cursor.close()

    print_heading(f"Order {order_id}")
    print(f"Customer: {order['customer_name']}")
    print(f"Date: {order['ordered_at']}")
    print(f"Type: {order['order_type']} | Status: {order['order_status']}")
    if order["delivery_address"]:
        print(f"Delivery address: {order['delivery_address']}")
    print("\nItems:")
    for item in items:
        note = f" - {item['special_instructions']}" if item["special_instructions"] else ""
        print(
            f"  {item['quantity']} x {item['item_name']} "
            f"@ ${item['unit_price']:.2f} = ${item['line_total']:.2f}{note}"
        )
    print(f"\nSubtotal: ${order['subtotal']:.2f}")
    print(f"Tax:      ${order['tax_amount']:.2f}")
    print(f"Total:    ${order['total_amount']:.2f}")
    print(
        f"Payment:  {order['payment_method'] or 'N/A'} / "
        f"{order['payment_status'] or 'NO PAYMENT'}"
    )


def print_main_menu():
    """Display all available CLI actions."""
    print_heading("Campus Bites Restaurant Ordering Database")
    print("1. View available menu")
    print("2. Search menu items")
    print("3. Register customer")
    print("4. Place order")
    print("5. View customer order history")
    print("6. Add menu item")
    print("7. Change menu-item availability")
    print("8. View daily sales summary")
    print("9. View full order details")
    print("0. Exit")


def main():
    """Connect to MySQL and run the application's menu loop."""
    try:
        connection = get_connection()
    except (Error, RuntimeError) as error:
        print(f"Unable to connect to MySQL: {error}")
        sys.exit(1)

    actions = {
        "1": view_menu,
        "2": search_menu,
        "3": register_customer,
        "4": place_order,
        "5": view_customer_orders,
        "6": add_menu_item,
        "7": update_menu_availability,
        "8": view_daily_sales,
        "9": view_order_details,
    }

    try:
        while True:
            print_main_menu()
            selection = input("Select an option: ").strip()
            if selection == "0":
                print("Goodbye.")
                break

            action = actions.get(selection)
            if action is None:
                print("Please select a valid menu option.")
            else:
                try:
                    action(connection)
                except Error as error:
                    connection.rollback()
                    print(f"Database operation failed: {error}")
                input("\nPress Enter to return to the main menu...")
    except KeyboardInterrupt:
        print("\nProgram stopped.")
    finally:
        if connection.is_connected():
            connection.close()


if __name__ == "__main__":
    main()
