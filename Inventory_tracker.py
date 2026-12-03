import csv
import os
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

CSV_FILENAME = "inventory.csv"
REPORT_FILENAME = "inventory_report.txt"
FIELDNAMES = ["code", "name", "price", "stock", "units_sold"]


def format_money(amount: Decimal) -> str:
    return f"${amount.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP):,.2f}"


def parse_positive_money(raw: str) -> Decimal | None:
    cleaned = raw.strip().replace("$", "")
    if not cleaned:
        return None
    try:
        val = Decimal(cleaned)
    except InvalidOperation:
        return None
    if not val.is_finite() or val <= 0:
        return None
    rounded = val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if rounded < Decimal("0.01"):
        return None
    return rounded


def parse_int_value(raw: str, min_val: int) -> int | None:
    cleaned = raw.strip()
    if not cleaned:
        return None
    if cleaned.startswith(("+", "-")):
        body = cleaned[1:]
        if not body.isdigit():
            return None
        num = int(cleaned)
    else:
        if not cleaned.isdigit():
            return None
        num = int(cleaned)
    if num < min_val:
        return None
    return num


def prompt_item_code(existing_items: dict[str, dict], must_exist: bool) -> str | None:
    while True:
        raw = input("Enter item code (letters/digits only, or 'cancel' to abort): ").strip()
        if raw.lower() == "cancel":
            return None
        code = raw.upper()
        if not code or not code.isalnum():
            print("Invalid item code. Use letters and digits only (no spaces or symbols).")
            continue
        if must_exist and code not in existing_items:
            print(f"Item code '{code}' was not found in inventory.")
            continue
        if not must_exist and code in existing_items:
            print(f"Item code '{code}' already exists (case-insensitive match rejected).")
            continue
        return code


def prompt_name() -> str | None:
    while True:
        raw = input("Enter product name (single line, nonblank, or 'cancel'): ")
        if raw.strip().lower() == "cancel":
            return None
        if "\n" in raw or "\r" in raw or not raw.strip():
            print("Invalid name. Enter nonblank single-line text.")
            continue
        return raw.strip()


def prompt_price() -> Decimal | None:
    while True:
        raw = input("Enter unit price (e.g., 4.50, or 'cancel'): ")
        if raw.strip().lower() == "cancel":
            return None
        price = parse_positive_money(raw)
        if price is None:
            print("Invalid price. Enter a positive number of at least $0.01.")
            continue
        return price


def prompt_whole_number(label: str, min_val: int) -> int | None:
    while True:
        raw = input(f"{label} (min {min_val}, or 'cancel'): ")
        if raw.strip().lower() == "cancel":
            return None
        val = parse_int_value(raw, min_val)
        if val is None:
            print(f"Invalid input. Enter a whole number >= {min_val}.")
            continue
        return val


def load_inventory(filename: str = CSV_FILENAME) -> dict[str, dict]:
    items: dict[str, dict] = {}
    if not os.path.exists(filename):
        return items

    with open(filename, mode="r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if not row or not row.get("code"):
                continue
            code = row["code"].strip().upper()
            name = (row.get("name") or "").strip()
            if not code or not code.isalnum() or not name:
                continue
            price = parse_positive_money(row.get("price", ""))
            stock = parse_int_value(row.get("stock", ""), 0)
            units_sold = parse_int_value(row.get("units_sold", ""), 0)
            if price is None or stock is None or units_sold is None:
                continue
            items[code] = {
                "code": code,
                "name": name,
                "price": price,
                "stock": stock,
                "units_sold": units_sold,
            }
    return items


def save_inventory(items: dict[str, dict], filename: str = CSV_FILENAME) -> None:
    with open(filename, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        for item in items.values():
            writer.writerow(
                {
                    "code": item["code"],
                    "name": item["name"],
                    "price": f"{item['price'].quantize(Decimal('0.01'), rounding=ROUND_HALF_UP):.2f}",
                    "stock": item["stock"],
                    "units_sold": item["units_sold"],
                }
            )
    print(f"Saved {len(items)} product(s) to '{filename}'.")


def add_product(items: dict[str, dict]) -> None:
    print("\n--- Add Product ---")
    code = prompt_item_code(items, must_exist=False)
    if code is None:
        print("Action cancelled. No changes made.")
        return

    name = prompt_name()
    if name is None:
        print("Action cancelled. No changes made.")
        return

    price = prompt_price()
    if price is None:
        print("Action cancelled. No changes made.")
        return

    stock = prompt_whole_number("Enter starting stock quantity", 0)
    if stock is None:
        print("Action cancelled. No changes made.")
        return

    items[code] = {
        "code": code,
        "name": name,
        "price": price,
        "stock": stock,
        "units_sold": 0,
    }
    print(f"Added product {code} - {name} (Price: {format_money(price)}, Stock: {stock}, Sold: 0).")


def receive_stock(items: dict[str, dict]) -> None:
    print("\n--- Receive Stock ---")
    if not items:
        print("Inventory is empty. Add a product first.")
        return

    code = prompt_item_code(items, must_exist=True)
    if code is None:
        print("Action cancelled. No changes made.")
        return

    qty = prompt_whole_number("Enter shipment quantity to add", 1)
    if qty is None:
        print("Action cancelled. No changes made.")
        return

    items[code]["stock"] += qty
    print(f"Received +{qty} units for {code}. New stock: {items[code]['stock']}.")


def record_sale(items: dict[str, dict]) -> None:
    print("\n--- Record Sale ---")
    if not items:
        print("Inventory is empty. Add a product first.")
        return

    code = prompt_item_code(items, must_exist=True)
    if code is None:
        print("Action cancelled. No changes made.")
        return

    while True:
        qty = prompt_whole_number("Enter quantity sold", 1)
        if qty is None:
            print("Sale cancelled. No changes made.")
            return
        if qty > items[code]["stock"]:
            print(
                f"Insufficient stock for {code}. Available: {items[code]['stock']}, requested: {qty}. "
                "Sale rejected—try a smaller quantity or type 'cancel'."
            )
            continue

        items[code]["stock"] -= qty
        items[code]["units_sold"] += qty
        sale_total = items[code]["price"] * Decimal(qty)
        print(
            f"Recorded sale of {qty} x {code} ({items[code]['name']}) for {format_money(sale_total)}. "
            f"Remaining stock: {items[code]['stock']}."
        )
        return


def compute_summary(items: dict[str, dict]) -> tuple[int, int, Decimal]:
    num_products = len(items)
    total_units_in_stock = sum(item["stock"] for item in items.values())
    total_sales_revenue = sum(
        (item["price"] * Decimal(item["units_sold"]) for item in items.values()),
        Decimal("0.00"),
    )
    return num_products, total_units_in_stock, total_sales_revenue


def show_inventory_and_summary(items: dict[str, dict]) -> None:
    print("\n--- Inventory & Summary ---")
    if not items:
        print("No products in inventory yet.")
    else:
        header = f"{'Code':<10} {'Name':<28} {'Price':>10} {'Stock':>7} {'Sold':>7} {'Status':<12}"
        print(header)
        print("-" * len(header))
        for item in items.values():
            status = "LOW STOCK" if item["stock"] <= 5 else "OK"
            display_name = item["name"] if len(item["name"]) <= 28 else item["name"][:25] + "..."
            print(
                f"{item['code']:<10} {display_name:<28} {format_money(item['price']):>10} "
                f"{item['stock']:>7} {item['units_sold']:>7} {status:<12}"
            )

    num_products, total_stock, total_revenue = compute_summary(items)
    print("-" * 76)
    print(f"Total Products:       {num_products}")
    print(f"Total Units in Stock: {total_stock}")
    print(f"Total Sales Revenue:  {format_money(total_revenue)}")


def export_text_report(items: dict[str, dict], filename: str = REPORT_FILENAME) -> None:
    num_products, total_stock, total_revenue = compute_summary(items)
    lines = [
        "CAMPUS STORE INVENTORY REPORT",
        "=" * 76,
        f"{'Code':<10} {'Name':<28} {'Price':>10} {'Stock':>7} {'Sold':>7} {'Status':<12}",
        "-" * 76,
    ]
    if not items:
        lines.append("No products in inventory.")
    else:
        for item in items.values():
            status = "LOW STOCK" if item["stock"] <= 5 else "OK"
            display_name = item["name"] if len(item["name"]) <= 28 else item["name"][:25] + "..."
            lines.append(
                f"{item['code']:<10} {display_name:<28} {format_money(item['price']):>10} "
                f"{item['stock']:>7} {item['units_sold']:>7} {status:<12}"
            )
    lines.extend(
        [
            "-" * 76,
            f"Total Products:       {num_products}",
            f"Total Units in Stock: {total_stock}",
            f"Total Sales Revenue:  {format_money(total_revenue)}",
        ]
    )
    with open(filename, mode="w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Exported formatted report to '{filename}'.")


def print_menu() -> None:
    print("\n=== Campus Store Inventory Menu ===")
    print("1. Add product")
    print("2. Receive stock")
    print("3. Record sale")
    print("4. Show inventory and summary")
    print("5. Save data")
    print("6. Save and quit")
    print("7. Export TXT report (Extra Credit)")


def main() -> None:
    items = load_inventory(CSV_FILENAME)
    while True:
        print_menu()
        choice = input("Choose an option (1-7): ").strip()
        if choice == "1":
            add_product(items)
        elif choice == "2":
            receive_stock(items)
        elif choice == "3":
            record_sale(items)
        elif choice == "4":
            show_inventory_and_summary(items)
        elif choice == "5":
            save_inventory(items, CSV_FILENAME)
        elif choice == "6":
            save_inventory(items, CSV_FILENAME)
            print("Goodbye!")
            break
        elif choice == "7":
            export_text_report(items, REPORT_FILENAME)
        else:
            print(
                f"Unknown menu choice '{choice}'. Please enter a number from 1 to 7 "
                "(1: Add product, 2: Receive stock, 3: Record sale, 4: Show inventory/summary, "
                "5: Save data, 6: Save and quit, 7: Export TXT report)."
            )


if __name__ == "__main__":
    main()