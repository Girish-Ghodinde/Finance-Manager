#!/usr/bin/env python3
"""
Finance Manager - a simple console app to track and manage monthly expenses.

Features:
  - Add / delete expenses (date, amount, category, note)
  - View expenses for any month
  - Monthly summary with category totals and budget warnings
  - Data saved locally in expenses.json (safe against corruption)

Uses only the Python standard library. Python 3.8+.
"""

import json
import shutil
from datetime import date, datetime
from pathlib import Path

DATA_FILE = Path(__file__).with_name("expenses.json")
CATEGORIES = ["Food", "Rent", "Travel", "Bills", "Shopping", "Other"]


# ---------------------------------------------------------------- storage
def empty_data():
    return {"budget": 0.0, "expenses": [], "next_id": 1}


def load_data():
    """Load data; if the file is missing or corrupted, fall back safely."""
    if not DATA_FILE.exists():
        return empty_data()
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data.get("expenses"), list):
            raise ValueError("bad structure")
        data.setdefault("budget", 0.0)
        data.setdefault("next_id", max((e["id"] for e in data["expenses"]), default=0) + 1)
        return data
    except (json.JSONDecodeError, ValueError, KeyError, TypeError, OSError):
        backup = DATA_FILE.with_suffix(".json.bak")
        try:
            shutil.copy(DATA_FILE, backup)
            print(f"\n! Data file was unreadable. Backup saved as {backup.name}. Starting fresh.")
        except OSError:
            print("\n! Data file was unreadable. Starting fresh.")
        return empty_data()


def save_data(data):
    """Write to a temp file first, then replace, so a crash can't corrupt data."""
    tmp = DATA_FILE.with_suffix(".json.tmp")
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        tmp.replace(DATA_FILE)
    except OSError as err:
        print(f"! Could not save data: {err}")


# ------------------------------------------------------------ input helpers
def ask_amount(prompt, allow_zero=False):
    while True:
        raw = input(prompt).strip().replace(",", "")
        try:
            value = float(raw)
            if value < 0 or (value == 0 and not allow_zero):
                raise ValueError
            return round(value, 2)
        except ValueError:
            print("  Please enter a valid positive number (e.g. 250.50).")


def ask_date(prompt):
    while True:
        raw = input(prompt).strip()
        if raw == "":
            return date.today().isoformat()
        try:
            return datetime.strptime(raw, "%Y-%m-%d").date().isoformat()
        except ValueError:
            print("  Use the format YYYY-MM-DD (or press Enter for today).")


def ask_month(prompt):
    while True:
        raw = input(prompt).strip()
        if raw == "":
            return date.today().strftime("%Y-%m")
        try:
            return datetime.strptime(raw, "%Y-%m").strftime("%Y-%m")
        except ValueError:
            print("  Use the format YYYY-MM (or press Enter for this month).")


def ask_category():
    print("  Categories:")
    for i, name in enumerate(CATEGORIES, 1):
        print(f"    {i}. {name}")
    while True:
        raw = input("  Choose category number: ").strip()
        if raw.isdigit() and 1 <= int(raw) <= len(CATEGORIES):
            return CATEGORIES[int(raw) - 1]
        print("  Please pick a number from the list.")


def money(x):
    return f"{x:,.2f}"


# ---------------------------------------------------------------- actions
def add_expense(data):
    print("\n--- Add expense ---")
    amount = ask_amount("  Amount: ")
    category = ask_category()
    when = ask_date("  Date (YYYY-MM-DD, Enter = today): ")
    note = input("  Note (optional): ").strip()
    data["expenses"].append(
        {"id": data["next_id"], "date": when, "amount": amount,
         "category": category, "note": note}
    )
    data["next_id"] += 1
    save_data(data)
    print(f"  Added {money(amount)} to {category}.")
    check_budget(data, when[:7])


def month_expenses(data, month):
    items = [e for e in data["expenses"] if e["date"].startswith(month)]
    return sorted(items, key=lambda e: (e["date"], e["id"]))


def view_expenses(data):
    print("\n--- View expenses ---")
    month = ask_month("  Month (YYYY-MM, Enter = this month): ")
    items = month_expenses(data, month)
    if not items:
        print(f"  No expenses recorded for {month}.")
        return
    print(f"\n  {'ID':<4} {'Date':<11} {'Category':<9} {'Amount':>11}  Note")
    print("  " + "-" * 56)
    for e in items:
        print(f"  {e['id']:<4} {e['date']:<11} {e['category']:<9} {money(e['amount']):>11}  {e['note']}")


def monthly_summary(data):
    print("\n--- Monthly summary ---")
    month = ask_month("  Month (YYYY-MM, Enter = this month): ")
    items = month_expenses(data, month)
    total = sum(e["amount"] for e in items)
    print(f"\n  Summary for {month}")
    print("  " + "=" * 36)
    if not items:
        print("  No expenses recorded.")
        return
    by_cat = {}
    for e in items:
        by_cat[e["category"]] = by_cat.get(e["category"], 0) + e["amount"]
    for cat, amt in sorted(by_cat.items(), key=lambda kv: -kv[1]):
        pct = amt / total * 100
        print(f"  {cat:<10} {money(amt):>12}   {pct:5.1f}%")
    print("  " + "-" * 36)
    print(f"  {'TOTAL':<10} {money(total):>12}")
    print(f"  Transactions: {len(items)}")
    budget = data["budget"]
    if budget > 0:
        left = budget - total
        print(f"\n  Budget:    {money(budget)}")
        if left >= 0:
            print(f"  Remaining: {money(left)} ({left / budget * 100:.0f}% left)")
        else:
            print(f"  OVER BUDGET by {money(-left)}")
    else:
        print("\n  (No monthly budget set. Use option 4 to set one.)")


def check_budget(data, month):
    budget = data["budget"]
    if budget <= 0:
        return
    total = sum(e["amount"] for e in month_expenses(data, month))
    if total > budget:
        print(f"  !! Over budget for {month}: spent {money(total)} of {money(budget)}.")
    elif total >= 0.8 * budget:
        print(f"  ! Warning: you've used {total / budget * 100:.0f}% of your {month} budget.")


def set_budget(data):
    print("\n--- Set monthly budget ---")
    print(f"  Current budget: {money(data['budget'])}")
    data["budget"] = ask_amount("  New monthly budget (0 to turn off): ", allow_zero=True)
    save_data(data)
    print("  Budget saved.")


def delete_expense(data):
    print("\n--- Delete expense ---")
    raw = input("  Enter the expense ID to delete (see option 2): ").strip()
    if not raw.isdigit():
        print("  That is not a valid ID.")
        return
    target = int(raw)
    for e in data["expenses"]:
        if e["id"] == target:
            confirm = input(f"  Delete {money(e['amount'])} ({e['category']}, {e['date']})? (y/n): ").lower()
            if confirm == "y":
                data["expenses"].remove(e)
                save_data(data)
                print("  Deleted.")
            else:
                print("  Cancelled.")
            return
    print("  No expense found with that ID.")


# ------------------------------------------------------------------- main
def main():
    data = load_data()
    actions = {
        "1": add_expense,
        "2": view_expenses,
        "3": monthly_summary,
        "4": set_budget,
        "5": delete_expense,
    }
    while True:
        print("\n=== Finance Manager ===")
        print("1. Add expense")
        print("2. View expenses")
        print("3. Monthly summary")
        print("4. Set monthly budget")
        print("5. Delete an expense")
        print("6. Exit")
        try:
            choice = input("Choose an option: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break
        if choice == "6":
            print("Goodbye!")
            break
        action = actions.get(choice)
        if action:
            try:
                action(data)
            except (EOFError, KeyboardInterrupt):
                print("\n  Cancelled.")
        else:
            print("  Please choose a number from 1 to 6.")


if __name__ == "__main__":
    main()
