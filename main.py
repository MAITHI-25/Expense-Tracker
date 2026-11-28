
import sqlite3
from datetime import date

# Connect to database
conn = sqlite3.connect("expenses.db")
cursor = conn.cursor()

# Create expenses table
cursor.execute("""
CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    amount REAL NOT NULL,
    category TEXT NOT NULL
)
""")

# Add date column if missing
cursor.execute("PRAGMA table_info(expenses)")
columns = [column[1] for column in cursor.fetchall()]

if "date" not in columns:
    cursor.execute(
        "ALTER TABLE expenses ADD COLUMN date TEXT NOT NULL DEFAULT ''"
    )
    cursor.execute(
        "UPDATE expenses SET date = ? WHERE date = ''",
        (date.today().isoformat(),)
    )

conn.commit()


# Add expense
def add_expense():

    name = input("Enter expense name: ").strip()

    if not name:
        print("Expense name cannot be empty!")
        return

    try:
        amount = float(input("Enter amount: "))

        if amount <= 0:
            print("Amount must be greater than zero!")
            return

    except ValueError:
        print("Enter a valid amount!")
        return

    category = input("Enter category: ").strip()

    if not category:
        print("Category cannot be empty!")
        return

    expense_date = date.today().isoformat()

    cursor.execute("""
        INSERT INTO expenses (name, amount, category, date)
        VALUES (?, ?, ?, ?)
    """, (name, amount, category, expense_date))

    conn.commit()
    print("Expense added successfully!")


# View expenses
def view_expenses():

    cursor.execute("SELECT * FROM expenses")
    records = cursor.fetchall()

    print("\n========== YOUR EXPENSES ==========")

    if not records:
        print("No expenses found.")
        return

    for expense in records:
        print("\nID:", expense[0])
        print("Name:", expense[1])
        print("Amount: Rs.", expense[2])
        print("Category:", expense[3])
        print("Date:", expense[4])


# Calculate total spending
def total_spending():

    cursor.execute("SELECT SUM(amount) FROM expenses")
    total = cursor.fetchone()[0]

    print("\nTotal Spending: Rs.", total or 0)


# Delete expense
def delete_expense():

    view_expenses()

    try:
        expense_id = int(input("\nEnter expense ID to delete: "))

    except ValueError:
        print("Enter a valid ID!")
        return

    cursor.execute(
        "DELETE FROM expenses WHERE id = ?",
        (expense_id,)
    )

    conn.commit()

    if cursor.rowcount > 0:
        print("Expense deleted successfully!")
    else:
        print("Expense ID not found!")


# Monthly expense report
def monthly_report():

    current_month = date.today().strftime("%Y-%m")

    cursor.execute("""
        SELECT SUM(amount)
        FROM expenses
        WHERE substr(date, 1, 7) = ?
    """, (current_month,))

    monthly_total = cursor.fetchone()[0]

    print("\n========== MONTHLY REPORT ==========")
    print("Month:", current_month)
    print("Total spending: Rs.", monthly_total or 0)

    print("\nMONTH-WISE SPENDING")

    cursor.execute("""
        SELECT substr(date, 1, 7), SUM(amount)
        FROM expenses
        GROUP BY substr(date, 1, 7)
        ORDER BY substr(date, 1, 7)
    """)

    records = cursor.fetchall()

    if not records:
        print("No records available.")
    else:
        for month, amount in records:
            print(month, ": Rs.", amount)


# Category-wise report
def category_report():

    print("\n========== CATEGORY REPORT ==========")

    cursor.execute("""
        SELECT category, SUM(amount)
        FROM expenses
        GROUP BY category
        ORDER BY SUM(amount) DESC
    """)

    records = cursor.fetchall()

    if not records:
        print("No expenses found.")
        return

    for category, amount in records:
        print(category, ": Rs.", amount)


# Main menu
while True:

    print("\n===================================")
    print("          EXPENSE TRACKER")
    print("===================================")

    print("1. Add Expense")
    print("2. View Expenses")
    print("3. View Total Spending")
    print("4. Delete Expense")
    print("5. Monthly Expense Report")
    print("6. Category-wise Spending")
    print("7. Exit")

    print("===================================")

    choice = input("Enter your choice: ")

    if choice == "1":
        add_expense()

    elif choice == "2":
        view_expenses()

    elif choice == "3":
        total_spending()

    elif choice == "4":
        delete_expense()

    elif choice == "5":
        monthly_report()

    elif choice == "6":
        category_report()

    elif choice == "7":
        print("Thank you for using Expense Tracker!")
        conn.close()
        break

    else:
        print("Invalid choice! Try again.")
