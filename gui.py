
"""Expense Tracker desktop application.
Features: expenses CRUD, search/filter, dashboard charts, budgets, reports, CSV import/export, PDF export, database backup/restore.
"""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
import csv
from datetime import date, datetime
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
# ==================================================
# DATABASE
# ==================================================

DB_PATH = Path(__file__).with_name("expenses.db")

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    amount REAL NOT NULL,
    category TEXT NOT NULL,
    date TEXT
)
""")

columns = [
    row[1] for row in cursor.execute(
        "PRAGMA table_info(expenses)"
    ).fetchall()
]

if "date" not in columns:
    cursor.execute("ALTER TABLE expenses ADD COLUMN date TEXT")

cursor.execute("""
CREATE TABLE IF NOT EXISTS budgets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    month TEXT UNIQUE NOT NULL,
    amount REAL NOT NULL
)
""")

conn.commit()

# ==================================================
# COLOURS
# ==================================================

BG = "#FFF5F8"
WHITE = "#FFFFFF"
PINK = "#D63384"
DARK_PINK = "#A61E5C"
HOVER_PINK = "#E85D9B"
LIGHT_PINK = "#FCE4EC"
TEXT = "#29212A"
MUTED = "#66545F"
BORDER = "#E8A6C3"
GREEN = "#287A52"
RED = "#B83245"

# ==================================================
# MAIN WINDOW
# ==================================================

root = tk.Tk()
root.title("Expense Tracker")
root.geometry("1100x760")
root.minsize(900, 650)
root.configure(bg=BG)

style = ttk.Style()
style.theme_use("clam")

style.configure(
    "Treeview",
    background=WHITE,
    foreground=TEXT,
    fieldbackground=WHITE,
    rowheight=30,
    font=("Arial", 10)
)

style.configure(
    "Treeview.Heading",
    background=LIGHT_PINK,
    foreground=DARK_PINK,
    font=("Arial", 10, "bold")
)

style.map(
    "Treeview",
    background=[("selected", LIGHT_PINK)],
    foreground=[("selected", TEXT)]
)

style.configure(
    "TCombobox",
    fieldbackground=WHITE,
    background=WHITE,
    foreground=TEXT
)

# ==================================================
# GLOBAL VARIABLES
# ==================================================

main_area = None

total_card = None
month_card = None
count_card = None
budget_card = None

chart_canvas = None
category_canvas = None
budget_canvas = None
budget_status = None

recent_table = None
expense_table = None
monthly_table = None
category_table = None

name_entry = None
amount_entry = None
category_var = None
date_entry = None

search_entry = None
filter_category = None
filter_date = None

# ==================================================
# HELPER FUNCTIONS
# ==================================================

def create_button(parent, text, command, color=PINK):

    button = tk.Label(
        parent,
        text=text,
        bg=color,
        fg=WHITE,
        font=("Arial", 10, "bold"),
        padx=15,
        pady=9,
        cursor="hand2"
    )

    button.bind("<Button-1>", lambda event: command())
    button.bind(
        "<Enter>",
        lambda event: button.config(bg=HOVER_PINK)
    )
    button.bind(
        "<Leave>",
        lambda event: button.config(bg=color)
    )

    return button


def create_card(parent, title, value):

    card = tk.Frame(
        parent,
        bg=WHITE,
        highlightbackground=BORDER,
        highlightthickness=1
    )

    card.pack(
        side="left",
        fill="both",
        expand=True,
        padx=6
    )

    tk.Label(
        card,
        text=title,
        bg=WHITE,
        fg=MUTED,
        font=("Arial", 9)
    ).pack(anchor="w", padx=12, pady=(12, 5))

    value_label = tk.Label(
        card,
        text=value,
        bg=WHITE,
        fg=DARK_PINK,
        font=("Arial", 17, "bold")
    )

    value_label.pack(anchor="w", padx=12, pady=(0, 12))

    return value_label


def clear_main():

    for widget in main_area.winfo_children():
        widget.destroy()


def validate_date(value):

    try:
        datetime.strptime(value, "%Y-%m-%d")
        return True
    except ValueError:
        return False


# ==================================================
# BUDGET MANAGEMENT
# ==================================================

def get_monthly_budget():

    current_month = date.today().strftime("%Y-%m")

    cursor.execute(
        "SELECT amount FROM budgets WHERE month = ?",
        (current_month,)
    )

    result = cursor.fetchone()

    return result[0] if result else 0


def save_monthly_budget(amount):

    current_month = date.today().strftime("%Y-%m")

    cursor.execute("""
        INSERT INTO budgets (month, amount)
        VALUES (?, ?)
        ON CONFLICT(month)
        DO UPDATE SET amount = excluded.amount
    """, (current_month, amount))

    conn.commit()


def set_budget():

    window = tk.Toplevel(root)
    window.title("Set Monthly Budget")
    window.geometry("360x240")
    window.configure(bg=BG)
    window.resizable(False, False)

    tk.Label(
        window,
        text="Set Your Monthly Budget",
        bg=BG,
        fg=DARK_PINK,
        font=("Arial", 16, "bold")
    ).pack(pady=20)

    tk.Label(
        window,
        text="Enter your budget amount (₹)",
        bg=BG,
        fg=TEXT
    ).pack()

    entry = tk.Entry(
        window,
        bg=WHITE,
        fg=TEXT,
        insertbackground=TEXT,
        font=("Arial", 12),
        justify="center"
    )

    entry.pack(pady=12, ipadx=25, ipady=7)

    current = get_monthly_budget()

    if current:
        entry.insert(0, str(current))

    def save():

        try:
            amount = float(entry.get())

            if amount <= 0:
                raise ValueError

            save_monthly_budget(amount)
            refresh_dashboard()

            messagebox.showinfo(
                "Success",
                "Monthly budget saved!",
                parent=window
            )

            window.destroy()

        except ValueError:
            messagebox.showerror(
                "Invalid Budget",
                "Enter a valid amount greater than zero.",
                parent=window
            )

    create_button(window, "Save Budget", save).pack(pady=10)


def draw_budget_progress():

    budget_canvas.delete("all")

    budget = get_monthly_budget()
    current_month = date.today().strftime("%Y-%m")

    cursor.execute("""
        SELECT SUM(amount)
        FROM expenses
        WHERE substr(date, 1, 7) = ?
    """, (current_month,))

    spent = cursor.fetchone()[0] or 0

    width = 600
    height = 24

    budget_canvas.config(width=width, height=height)

    budget_canvas.create_rectangle(
        0, 0, width, height,
        fill=LIGHT_PINK,
        outline=""
    )

    if budget <= 0:
        budget_status.config(
            text="Set a monthly budget to track your spending.",
            fg=MUTED
        )
        return

    percentage = spent / budget
    progress_width = min(percentage, 1) * width

    progress_color = PINK

    if percentage >= 1:
        progress_color = RED
    elif percentage >= 0.8:
        progress_color = "#D68A22"

    budget_canvas.create_rectangle(
        0, 0, progress_width, height,
        fill=progress_color,
        outline=""
    )

    remaining = budget - spent

    if remaining > 0:
        budget_status.config(
            text=(
                f"Spent: ₹{spent:,.2f} | "
                f"Remaining: ₹{remaining:,.2f} | "
                f"Budget: ₹{budget:,.2f} "
                f"({percentage * 100:.1f}% used)"
            ),
            fg=GREEN
        )
    else:
        budget_status.config(
            text=(
                f"Budget exceeded by ₹{abs(remaining):,.2f}! "
                f"Spent: ₹{spent:,.2f}"
            ),
            fg=RED
        )


# ==================================================
# DATABASE BACKUP AND RESTORE
# ==================================================

def backup_database():
    """Save a consistent copy of the current SQLite database."""
    file_path = filedialog.asksaveasfilename(
        title="Save Database Backup",
        defaultextension=".db",
        filetypes=[("SQLite Database", "*.db"), ("All Files", "*.*")]
    )

    if not file_path:
        return

    try:
        conn.commit()
        backup_conn = sqlite3.connect(file_path)
        try:
            conn.backup(backup_conn)
        finally:
            backup_conn.close()

        messagebox.showinfo(
            "Backup Successful",
            f"Your data has been backed up successfully:\n{file_path}"
        )
    except (sqlite3.Error, OSError) as error:
        messagebox.showerror(
            "Backup Error",
            f"Could not create the backup:\n{error}"
        )


def restore_database():
    """Restore expenses and budgets from a previously saved backup."""
    file_path = filedialog.askopenfilename(
        title="Choose Database Backup",
        filetypes=[("SQLite Database", "*.db"), ("All Files", "*.*")]
    )

    if not file_path:
        return

    if Path(file_path).resolve() == DB_PATH.resolve():
        messagebox.showerror(
            "Invalid Backup",
            "Choose a backup file, not the database currently being used."
        )
        return

    confirm = messagebox.askyesno(
        "Confirm Restore",
        "Restoring this backup will replace the expenses and budgets currently in the app.\n\n"
        "This cannot be undone unless you have another backup. Continue?"
    )

    if not confirm:
        return

    backup_conn = None
    try:
        backup_conn = sqlite3.connect(
            f"file:{Path(file_path).as_posix()}?mode=ro",
            uri=True
        )
        backup_tables = {
            row[0] for row in backup_conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }

        if "expenses" not in backup_tables or "budgets" not in backup_tables:
            messagebox.showerror(
                "Invalid Backup",
                "This file does not look like an Expense Tracker backup."
            )
            return

        conn.commit()
        backup_conn.backup(conn)
        conn.commit()

        messagebox.showinfo(
            "Restore Successful",
            "Your backup has been restored. Please close and reopen the Expense Tracker "
            "to refresh all dashboard figures and reports."
        )
    except (sqlite3.Error, OSError) as error:
        messagebox.showerror(
            "Restore Error",
            f"Could not restore the backup:\n{error}"
        )
    finally:
        if backup_conn is not None:
            backup_conn.close()


# ==================================================
# SIDEBAR
# ==================================================

def create_sidebar():

    global main_area

    sidebar = tk.Frame(root, bg=DARK_PINK, width=210)
    sidebar.pack(side="left", fill="y")
    sidebar.pack_propagate(False)

    tk.Label(
        sidebar,
        text="Expense\nTracker",
        bg=DARK_PINK,
        fg=WHITE,
        font=("Arial", 22, "bold"),
        justify="left"
    ).pack(anchor="w", padx=25, pady=35)

    menu_items = [
        ("Dashboard", show_dashboard),
        ("Expenses", show_expenses),
        ("Reports", show_reports)
    ]

    for label, command in menu_items:

        item = tk.Label(
            sidebar,
            text="   " + label,
            bg=DARK_PINK,
            fg=WHITE,
            font=("Arial", 12, "bold"),
            anchor="w",
            padx=15,
            pady=15,
            cursor="hand2"
        )

        item.pack(fill="x", padx=10, pady=5)

        item.bind(
            "<Button-1>",
            lambda event, cmd=command: cmd()
        )

        item.bind(
            "<Enter>",
            lambda event, widget=item:
            widget.config(bg=HOVER_PINK)
        )

        item.bind(
            "<Leave>",
            lambda event, widget=item:
            widget.config(bg=DARK_PINK)
        )

    # DATABASE BACKUP AND RESTORE OPTIONS
    tk.Label(
        sidebar,
        text="DATA SAFETY",
        bg=DARK_PINK,
        fg="#F8C7DC",
        font=("Arial", 9, "bold"),
        anchor="w"
    ).pack(fill="x", padx=25, pady=(30, 5))

    create_button(
        sidebar,
        "Backup Data",
        backup_database,
        color=PINK
    ).pack(fill="x", padx=15, pady=5)

    create_button(
        sidebar,
        "Restore Data",
        restore_database,
        color="#7F1748"
    ).pack(fill="x", padx=15, pady=5)

    main_area = tk.Frame(root, bg=BG)
    main_area.pack(side="right", fill="both", expand=True)


# ==================================================
# MONTHLY SPENDING CHART
# ==================================================

def draw_monthly_chart():

    chart_canvas.delete("all")

    cursor.execute("""
        SELECT substr(date, 1, 7), SUM(amount)
        FROM expenses
        WHERE date IS NOT NULL AND date != ''
        GROUP BY substr(date, 1, 7)
        ORDER BY substr(date, 1, 7) DESC
        LIMIT 6
    """)

    rows = cursor.fetchall()
    rows.reverse()

    canvas_width = 650
    canvas_height = 210

    chart_canvas.config(
        width=canvas_width,
        height=canvas_height
    )

    if not rows:
        chart_canvas.create_text(
            canvas_width / 2,
            canvas_height / 2,
            text="No monthly expense data yet",
            fill=MUTED,
            font=("Arial", 12)
        )
        return

    max_amount = max(amount for month, amount in rows)
    max_amount = max(max_amount, 1)

    left = 65
    right = 25
    top = 25
    bottom = 50

    chart_height = canvas_height - top - bottom
    chart_width = canvas_width - left - right

    chart_canvas.create_line(
        left, top,
        left, canvas_height - bottom,
        fill=BORDER,
        width=2
    )

    chart_canvas.create_line(
        left, canvas_height - bottom,
        canvas_width - right, canvas_height - bottom,
        fill=BORDER,
        width=2
    )

    bar_width = min(
        55,
        chart_width / (len(rows) * 2)
    )

    remaining_space = chart_width - len(rows) * bar_width
    gap = remaining_space / (len(rows) + 1)

    for index, (month, amount) in enumerate(rows):

        bar_height = (
            amount / max_amount
        ) * (chart_height - 20)

        x1 = left + gap + index * (bar_width + gap)
        x2 = x1 + bar_width

        y1 = canvas_height - bottom - bar_height
        y2 = canvas_height - bottom

        chart_canvas.create_rectangle(
            x1, y1, x2, y2,
            fill=PINK,
            outline=""
        )

        chart_canvas.create_text(
            (x1 + x2) / 2,
            y1 - 12,
            text=f"₹{amount:,.0f}",
            fill=DARK_PINK,
            font=("Arial", 9, "bold")
        )

        chart_canvas.create_text(
            (x1 + x2) / 2,
            canvas_height - bottom + 18,
            text=month,
            fill=TEXT,
            font=("Arial", 9)
        )


# ==================================================
# CATEGORY SPENDING CHART
# ==================================================

def draw_category_chart():
    category_canvas.delete("all")
    cursor.execute("SELECT category, SUM(amount) FROM expenses GROUP BY category ORDER BY SUM(amount) DESC")
    rows = cursor.fetchall()
    width = 650
    row_height = 28
    height = max(75, len(rows) * row_height + 20)
    category_canvas.config(width=width, height=height, scrollregion=(0, 0, width, height))
    if not rows:
        category_canvas.create_text(width / 2, 35, text="No category data yet", fill=MUTED, font=("Arial", 11))
        return
    max_amount = max(float(row[1] or 0) for row in rows) or 1
    for index, (category, amount) in enumerate(rows):
        y = 14 + index * row_height
        category_canvas.create_text(8, y + 8, text=str(category), anchor="w", fill=TEXT, font=("Arial", 9, "bold"))
        bar_start = 145
        bar_width = 360 * float(amount) / max_amount
        category_canvas.create_rectangle(bar_start, y, bar_start + 360, y + 16, fill=LIGHT_PINK, outline="")
        category_canvas.create_rectangle(bar_start, y, bar_start + bar_width, y + 16, fill=PINK, outline="")
        category_canvas.create_text(520, y + 8, text=f"₹{float(amount):,.2f}", anchor="w", fill=DARK_PINK, font=("Arial", 9, "bold"))


# ==================================================
# DASHBOARD
# ==================================================

def refresh_dashboard():

    cursor.execute("SELECT SUM(amount) FROM expenses")
    total = cursor.fetchone()[0] or 0

    current_month = date.today().strftime("%Y-%m")

    cursor.execute("""
        SELECT SUM(amount)
        FROM expenses
        WHERE substr(date, 1, 7) = ?
    """, (current_month,))

    monthly_total = cursor.fetchone()[0] or 0

    cursor.execute("SELECT COUNT(*) FROM expenses")
    count = cursor.fetchone()[0]

    total_card.config(text=f"₹{total:,.2f}")
    month_card.config(text=f"₹{monthly_total:,.2f}")
    count_card.config(text=str(count))

    budget = get_monthly_budget()
    budget_card.config(text=f"₹{budget:,.2f}")

    for item in recent_table.get_children():
        recent_table.delete(item)

    cursor.execute("""
        SELECT name, amount, category, date
        FROM expenses
        ORDER BY id DESC
        LIMIT 5
    """)

    for row in cursor.fetchall():
        recent_table.insert("", "end", values=row)

    draw_budget_progress()


def show_dashboard():

    global total_card, month_card, count_card, budget_card
    global chart_canvas, category_canvas, budget_canvas, budget_status
    global recent_table

    clear_main()

    tk.Label(
        main_area,
        text="Dashboard",
        bg=BG,
        fg=DARK_PINK,
        font=("Arial", 24, "bold")
    ).pack(anchor="w", padx=25, pady=(15, 10))

    cards_frame = tk.Frame(main_area, bg=BG)
    cards_frame.pack(fill="x", padx=15, pady=8)

    total_card = create_card(
        cards_frame, "Total Spending", "₹0.00"
    )

    month_card = create_card(
        cards_frame, "This Month", "₹0.00"
    )

    count_card = create_card(
        cards_frame, "Total Expenses", "0"
    )

    budget_card = create_card(
        cards_frame, "Monthly Budget", "₹0.00"
    )

    # BUDGET PROGRESS

    budget_frame = tk.Frame(
        main_area,
        bg=WHITE,
        highlightbackground=BORDER,
        highlightthickness=1
    )

    budget_frame.pack(fill="x", padx=25, pady=8)

    budget_heading = tk.Frame(budget_frame, bg=WHITE)
    budget_heading.pack(fill="x", padx=15, pady=8)

    tk.Label(
        budget_heading,
        text="Monthly Budget Progress",
        bg=WHITE,
        fg=DARK_PINK,
        font=("Arial", 13, "bold")
    ).pack(side="left")

    create_button(
        budget_heading,
        "Set Budget",
        set_budget
    ).pack(side="right")

    budget_canvas = tk.Canvas(
        budget_frame,
        width=600,
        height=24,
        bg=WHITE,
        highlightthickness=0
    )

    budget_canvas.pack(padx=15, pady=5)

    budget_status = tk.Label(
        budget_frame,
        text="",
        bg=WHITE,
        fg=MUTED,
        font=("Arial", 9)
    )

    budget_status.pack(anchor="w", padx=15, pady=(5, 10))

    # CHART

    chart_frame = tk.Frame(
        main_area,
        bg=WHITE,
        highlightbackground=BORDER,
        highlightthickness=1
    )

    chart_frame.pack(fill="x", padx=25, pady=8)

    tk.Label(
        chart_frame,
        text="Monthly Spending",
        bg=WHITE,
        fg=DARK_PINK,
        font=("Arial", 14, "bold")
    ).pack(anchor="w", padx=15, pady=(10, 0))

    chart_canvas = tk.Canvas(
        chart_frame,
        width=650,
        height=210,
        bg=WHITE,
        highlightthickness=0
    )

    chart_canvas.pack(padx=10, pady=5)

    category_frame = tk.Frame(main_area, bg=WHITE, highlightbackground=BORDER, highlightthickness=1)
    category_frame.pack(fill="x", padx=25, pady=8)
    tk.Label(category_frame, text="Category-wise Spending", bg=WHITE, fg=DARK_PINK,
             font=("Arial", 14, "bold")).pack(anchor="w", padx=15, pady=(10, 0))
    category_canvas = tk.Canvas(category_frame, width=650, height=100, bg=WHITE, highlightthickness=0)
    category_canvas.pack(padx=10, pady=5)

    # RECENT TRANSACTIONS

    recent_frame = tk.Frame(
        main_area,
        bg=WHITE,
        highlightbackground=BORDER,
        highlightthickness=1
    )

    recent_frame.pack(
        fill="both",
        expand=True,
        padx=25,
        pady=8
    )

    tk.Label(
        recent_frame,
        text="Recent Transactions",
        bg=WHITE,
        fg=DARK_PINK,
        font=("Arial", 13, "bold")
    ).pack(anchor="w", padx=15, pady=8)

    columns = ("Name", "Amount", "Category", "Date")

    recent_table = ttk.Treeview(
        recent_frame,
        columns=columns,
        show="headings",
        height=4
    )

    for column in columns:
        recent_table.heading(column, text=column)
        recent_table.column(column, width=130)

    recent_table.pack(
        fill="both",
        expand=True,
        padx=15,
        pady=8
    )

    refresh_dashboard()
    draw_monthly_chart()
    draw_category_chart()


# ==================================================
# ADD EXPENSE
# ==================================================

def add_expense():

    name = name_entry.get().strip()
    amount_text = amount_entry.get().strip()
    category = category_var.get()
    expense_date = date_entry.get().strip()

    if not name or not amount_text or not category or not expense_date:
        messagebox.showerror(
            "Error",
            "Please fill in all fields."
        )
        return

    try:
        amount = float(amount_text)

        if amount <= 0:
            messagebox.showerror(
                "Invalid Amount",
                "Amount must be greater than zero."
            )
            return

    except ValueError:
        messagebox.showerror(
            "Invalid Amount",
            "Please enter a valid number."
        )
        return

    if not validate_date(expense_date):
        messagebox.showerror(
            "Invalid Date",
            "Enter date in YYYY-MM-DD format."
        )
        return

    cursor.execute("""
        INSERT INTO expenses (name, amount, category, date)
        VALUES (?, ?, ?, ?)
    """, (name, amount, category, expense_date))

    conn.commit()

    messagebox.showinfo(
        "Success",
        "Expense added successfully!"
    )

    name_entry.delete(0, tk.END)
    amount_entry.delete(0, tk.END)
    date_entry.delete(0, tk.END)
    date_entry.insert(0, date.today().isoformat())

    refresh_expenses()


# ==================================================
# SEARCH AND FILTER EXPENSES
# ==================================================

def refresh_expenses():

    for item in expense_table.get_children():
        expense_table.delete(item)

    query = """
        SELECT id, name, amount, category, date
        FROM expenses
        WHERE 1=1
    """

    params = []

    search = search_entry.get().strip()

    if search:
        query += " AND name LIKE ?"
        params.append(f"%{search}%")

    selected_category = filter_category.get()

    if selected_category != "All":
        query += " AND category = ?"
        params.append(selected_category)

    selected_date = filter_date.get().strip()

    if selected_date:

        if not validate_date(selected_date):
            messagebox.showerror(
                "Invalid Date",
                "Filter date must be YYYY-MM-DD."
            )
            return

        query += " AND date = ?"
        params.append(selected_date)

    query += " ORDER BY id DESC"

    cursor.execute(query, params)

    for row in cursor.fetchall():
        expense_table.insert("", "end", values=row)


def reset_filters():

    search_entry.delete(0, tk.END)
    filter_category.set("All")
    filter_date.delete(0, tk.END)

    refresh_expenses()


# ==================================================
# EDIT EXPENSE
# ==================================================

def edit_expense():
    selected = expense_table.selection()
    if not selected:
        messagebox.showwarning("Select Expense", "Please select an expense to edit.")
        return

    values = expense_table.item(selected[0])["values"]
    expense_id, old_name, old_amount, old_category, old_date = values

    window = tk.Toplevel(root)
    window.title("Edit Expense")
    window.geometry("420x360")
    window.configure(bg=BG)
    window.resizable(False, False)
    window.transient(root)
    window.grab_set()

    tk.Label(window, text="Edit Expense", bg=BG, fg=DARK_PINK,
             font=("Arial", 18, "bold")).pack(pady=18)
    form = tk.Frame(window, bg=WHITE, highlightbackground=BORDER, highlightthickness=1)
    form.pack(fill="both", expand=True, padx=20, pady=(0, 18))

    fields = {}
    labels = [("Expense Name", str(old_name)), ("Amount (₹)", str(old_amount)),
              ("Date (YYYY-MM-DD)", str(old_date or ""))]
    for i, (label, value) in enumerate(labels):
        tk.Label(form, text=label, bg=WHITE, fg=TEXT, font=("Arial", 10, "bold")).pack(anchor="w", padx=18, pady=(12, 3))
        entry = tk.Entry(form, bg=WHITE, fg=TEXT, insertbackground=TEXT, font=("Arial", 11), relief="solid", bd=1)
        entry.pack(fill="x", padx=18, ipady=6)
        entry.insert(0, value)
        fields[label] = entry

    tk.Label(form, text="Category", bg=WHITE, fg=TEXT,
             font=("Arial", 10, "bold")).pack(anchor="w", padx=18, pady=(12, 3))
    category = tk.StringVar(value=str(old_category))
    ttk.Combobox(form, textvariable=category,
                 values=["Food", "Travel", "Shopping", "Education", "Entertainment", "Bills", "Health", "Other"],
                 state="readonly").pack(fill="x", padx=18)

    def save_changes():
        name = fields["Expense Name"].get().strip()
        raw_amount = fields["Amount (₹)"].get().strip()
        expense_date = fields["Date (YYYY-MM-DD)"].get().strip()
        try:
            amount = float(raw_amount)
            if not name or amount <= 0 or not category.get() or not validate_date(expense_date):
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid Details", "Enter a name, a positive amount, a category and a valid date (YYYY-MM-DD).", parent=window)
            return
        cursor.execute("UPDATE expenses SET name=?, amount=?, category=?, date=? WHERE id=?",
                       (name, amount, category.get(), expense_date, expense_id))
        conn.commit()
        window.destroy()
        refresh_expenses()
        messagebox.showinfo("Updated", "Expense updated successfully!")

    create_button(form, "Save Changes", save_changes).pack(pady=16)


# ==================================================
# IMPORT EXPENSES FROM CSV
# ==================================================

def import_expenses():
    file_path = filedialog.askopenfilename(title="Import Expenses from CSV",
                                           filetypes=[("CSV Files", "*.csv")])
    if not file_path:
        return

    added = skipped = invalid = 0
    try:
        with open(file_path, "r", newline="", encoding="utf-8-sig") as file:
            reader = csv.DictReader(file)
            if not reader.fieldnames:
                raise ValueError("The CSV file is empty or has no header row.")
            headers = {h.strip().lower(): h for h in reader.fieldnames if h}

            def get_value(row, *names):
                for name in names:
                    actual = headers.get(name.lower())
                    if actual is not None:
                        return (row.get(actual) or "").strip()
                return ""

            required = [
                ("name", "expense name", "description"),
                ("amount",), ("category",), ("date", "expense date")
            ]
            if not all(any(alias in headers for alias in group) for group in required):
                raise ValueError("Required columns: Expense Name, Amount, Category and Date. You can use the CSV exported by this app.")

            for row in reader:
                name = get_value(row, "expense name", "name", "description")
                raw_amount = get_value(row, "amount")
                category = get_value(row, "category")
                expense_date = get_value(row, "date", "expense date")
                try:
                    amount = float(raw_amount)
                    if not name or amount <= 0 or not category or not validate_date(expense_date):
                        raise ValueError
                except (TypeError, ValueError):
                    invalid += 1
                    continue

                cursor.execute("""SELECT 1 FROM expenses
                                  WHERE lower(trim(name))=lower(trim(?))
                                  AND amount=? AND lower(trim(category))=lower(trim(?))
                                  AND date=? LIMIT 1""",
                               (name, amount, category, expense_date))
                if cursor.fetchone():
                    skipped += 1
                    continue
                cursor.execute("INSERT INTO expenses (name, amount, category, date) VALUES (?, ?, ?, ?)",
                               (name, amount, category, expense_date))
                added += 1
        conn.commit()
        refresh_expenses()
        messagebox.showinfo("CSV Import Complete",
                            f"Imported: {added}\nDuplicates skipped: {skipped}\nInvalid rows skipped: {invalid}")
    except (OSError, csv.Error, sqlite3.Error, ValueError) as error:
        conn.rollback()
        messagebox.showerror("Import Error", f"Could not import this CSV file:\n{error}")


# ==================================================
# DELETE EXPENSE
# ==================================================

def delete_expense():

    selected = expense_table.selection()

    if not selected:
        messagebox.showwarning(
            "Select Expense",
            "Please select an expense to delete."
        )
        return

    confirm = messagebox.askyesno(
        "Confirm Delete",
        "Are you sure you want to delete this expense?"
    )

    if not confirm:
        return

    item = expense_table.item(selected[0])
    expense_id = item["values"][0]

    cursor.execute(
        "DELETE FROM expenses WHERE id = ?",
        (expense_id,)
    )

    conn.commit()

    refresh_expenses()

    messagebox.showinfo(
        "Deleted",
        "Expense deleted successfully!"
    )


# ==================================================
# EXPORT EXPENSES TO CSV
# ==================================================

def export_expenses():

    cursor.execute("""
        SELECT id, name, amount, category, date
        FROM expenses
        ORDER BY date DESC, id DESC
    """)

    expenses = cursor.fetchall()

    if not expenses:
        messagebox.showinfo(
            "No Expenses",
            "There are no expenses to export."
        )
        return

    file_path = filedialog.asksaveasfilename(
        defaultextension=".csv",
        filetypes=[("CSV Files", "*.csv")],
        title="Save Expenses"
    )

    if not file_path:
        return

    try:

        with open(
            file_path,
            "w",
            newline="",
            encoding="utf-8-sig"
        ) as file:

            writer = csv.writer(file)

            writer.writerow([
                "ID",
                "Expense Name",
                "Amount",
                "Category",
                "Date"
            ])

            writer.writerows(expenses)

        messagebox.showinfo(
            "Export Successful",
            "Your expenses have been exported successfully!"
        )

    except OSError as error:

        messagebox.showerror(
            "Export Error",
            f"Could not export expenses:\n{error}"
        )


# ==================================================
# PDF HEADER AND FOOTER DESIGN
# ==================================================

def draw_pdf_header_footer(canvas, document):

    canvas.saveState()
    page_width, page_height = A4

    # Pink header strip
    canvas.setFillColor(colors.HexColor("#A61E5C"))
    canvas.rect(0, page_height - 13 * mm, page_width, 13 * mm, fill=1, stroke=0)

    canvas.setFillColor(colors.white)
    canvas.setFont("Helvetica-Bold", 9)
    canvas.drawString(15 * mm, page_height - 8.5 * mm, "EXPENSE TRACKER")

    # Footer line, report label and page number
    canvas.setStrokeColor(colors.HexColor("#E8A6C3"))
    canvas.setLineWidth(0.7)
    canvas.line(15 * mm, 13 * mm, page_width - 15 * mm, 13 * mm)

    canvas.setFillColor(colors.HexColor("#66545F"))
    canvas.setFont("Helvetica", 8)
    canvas.drawString(15 * mm, 8 * mm, "Personal Expense Report")
    canvas.drawRightString( page_width - 15 * mm, 8 * mm, f"Page {document.page}")

    canvas.restoreState()


# ==================================================
# EXPORT EXPENSES TO PDF
# ==================================================

def export_pdf():

    cursor.execute("""
        SELECT id, name, amount, category, date
        FROM expenses
        ORDER BY date DESC, id DESC
    """)

    expenses = cursor.fetchall()

    if not expenses:
        messagebox.showinfo(
            "No Expenses",
            "There are no expenses to export."
        )
        return

    file_path = filedialog.asksaveasfilename(
        defaultextension=".pdf",
        filetypes=[("PDF Files", "*.pdf")],
        title="Save Expense Report"
    )

    if not file_path:
        return

    try:
        styles = getSampleStyleSheet()
        story = []

        document = SimpleDocTemplate(
            file_path,
            pagesize=A4,
            rightMargin=15 * mm,
            leftMargin=15 * mm,
            topMargin=15 * mm,
            bottomMargin=15 * mm
        )

        title_style = styles["Title"]
        title_style.textColor = colors.HexColor("#A61E5C")
        title_style.fontName = "Helvetica-Bold"
        title_style.fontSize = 22
        title_style.leading = 26

        heading_style = styles["Heading2"]
        heading_style.textColor = colors.HexColor("#D63384")
        heading_style.fontName = "Helvetica-Bold"

        story.append(Paragraph(
            "Expense Tracker Report",
            title_style
        ))
        story.append(Spacer(1, 5 * mm))

        story.append(Paragraph(
            f"Generated on: {date.today().strftime('%d-%m-%Y')}",
            styles["Normal"]
        ))
        story.append(Spacer(1, 5 * mm))

        total_amount = sum(float(row[2]) for row in expenses)

        story.append(Paragraph(
            f"Total Spending: Rs. {total_amount:,.2f}",
            styles["Heading2"]
        ))
        story.append(Paragraph(
            f"Number of Expenses: {len(expenses)}",
            styles["Normal"]
        ))
        story.append(Spacer(1, 7 * mm))

        # MONTHLY SUMMARY
        story.append(Paragraph(
            "Monthly Spending Summary",
            styles["Heading2"]
        ))

        cursor.execute("""
            SELECT substr(date, 1, 7), SUM(amount)
            FROM expenses
            WHERE date IS NOT NULL AND date != ''
            GROUP BY substr(date, 1, 7)
            ORDER BY substr(date, 1, 7) DESC
        """)

        monthly_rows = cursor.fetchall()
        monthly_data = [["Month", "Total Spending (Rs.)"]]

        for month, amount in monthly_rows:
            monthly_data.append([str(month), f"{float(amount):,.2f}"])

        monthly_table = Table(
            monthly_data,
            repeatRows=1,
            colWidths=[65 * mm, 65 * mm]
        )
        monthly_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#D63384")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E8A6C3")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1),
             [colors.white, colors.HexColor("#FFF5F8")]),
            ("PADDING", (0, 0), (-1, -1), 6)
        ]))
        story.append(monthly_table)
        story.append(Spacer(1, 7 * mm))

        # CATEGORY SUMMARY
        story.append(Paragraph(
            "Category-wise Spending Summary",
            styles["Heading2"]
        ))

        cursor.execute("""
            SELECT category, SUM(amount)
            FROM expenses
            GROUP BY category
            ORDER BY SUM(amount) DESC
        """)

        category_rows = cursor.fetchall()
        category_data = [["Category", "Total Spending (Rs.)"]]

        for category, amount in category_rows:
            category_data.append([str(category), f"{float(amount):,.2f}"])

        category_table_pdf = Table(
            category_data,
            repeatRows=1,
            colWidths=[65 * mm, 65 * mm]
        )
        category_table_pdf.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#D63384")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E8A6C3")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1),
             [colors.white, colors.HexColor("#FFF5F8")]),
            ("PADDING", (0, 0), (-1, -1), 6)
        ]))
        story.append(category_table_pdf)
        story.append(Spacer(1, 7 * mm))

        # COMPLETE EXPENSE LIST
        story.append(Paragraph(
            "All Expense Transactions",
            styles["Heading2"]
        ))

        expense_data = [[
            "ID", "Expense Name", "Amount (Rs.)", "Category", "Date"
        ]]

        for expense in expenses:
            expense_data.append([
                str(expense[0]),
                Paragraph(str(expense[1]), styles["BodyText"]),
                f"{float(expense[2]):,.2f}",
                str(expense[3]),
                str(expense[4] or "")
            ])

        expense_table_pdf = Table(
            expense_data,
            repeatRows=1,
            colWidths=[12 * mm, 57 * mm, 30 * mm, 38 * mm, 38 * mm]
        )
        expense_table_pdf.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#D63384")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E8A6C3")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1),
             [colors.white, colors.HexColor("#FFF5F8")]),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("PADDING", (0, 0), (-1, -1), 6)
        ]))

        story.append(expense_table_pdf)

        document.build(
            story,
            onFirstPage=draw_pdf_header_footer,
            onLaterPages=draw_pdf_header_footer
        )

        messagebox.showinfo(
            "Export Successful",
            "Your PDF expense report has been created successfully!"
        )

    except Exception as error:
        messagebox.showerror(
            "PDF Export Error",
            f"Could not create the PDF report:\n{error}"
        )


# ==================================================
# EXPENSES PAGE
# ==================================================

def show_expenses():

    global name_entry, amount_entry, category_var, date_entry
    global expense_table, search_entry, filter_category, filter_date

    clear_main()

    tk.Label(
        main_area,
        text="Manage Expenses",
        bg=BG,
        fg=DARK_PINK,
        font=("Arial", 24, "bold")
    ).pack(anchor="w", padx=25, pady=15)

    form_frame = tk.Frame(
        main_area,
        bg=WHITE,
        highlightbackground=BORDER,
        highlightthickness=1
    )

    form_frame.pack(fill="x", padx=25, pady=8)

    tk.Label(
        form_frame,
        text="Add New Expense",
        bg=WHITE,
        fg=DARK_PINK,
        font=("Arial", 14, "bold")
    ).grid(
        row=0,
        column=0,
        columnspan=4,
        sticky="w",
        padx=15,
        pady=10
    )

    labels = [
        "Expense Name",
        "Amount (₹)",
        "Category",
        "Date (YYYY-MM-DD)"
    ]

    for index, label in enumerate(labels):

        tk.Label(
            form_frame,
            text=label,
            bg=WHITE,
            fg=TEXT,
            font=("Arial", 9, "bold")
        ).grid(
            row=1,
            column=index,
            sticky="w",
            padx=8,
            pady=5
        )

    name_entry = tk.Entry(
        form_frame,
        bg=WHITE,
        fg=TEXT,
        insertbackground=TEXT,
        font=("Arial", 10),
        relief="solid",
        bd=1
    )

    name_entry.grid(
        row=2, column=0,
        padx=8, pady=5,
        sticky="ew"
    )

    amount_entry = tk.Entry(
        form_frame,
        bg=WHITE,
        fg=TEXT,
        insertbackground=TEXT,
        font=("Arial", 10),
        relief="solid",
        bd=1
    )

    amount_entry.grid(
        row=2, column=1,
        padx=8, pady=5,
        sticky="ew"
    )

    category_var = tk.StringVar(value="Food")

    category_box = ttk.Combobox(
        form_frame,
        textvariable=category_var,
        values=[
            "Food", "Travel", "Shopping", "Education",
            "Entertainment", "Bills", "Health", "Other"
        ],
        state="readonly"
    )

    category_box.grid(
        row=2, column=2,
        padx=8, pady=5,
        sticky="ew"
    )

    date_entry = tk.Entry(
        form_frame,
        bg=WHITE,
        fg=TEXT,
        insertbackground=TEXT,
        font=("Arial", 10),
        relief="solid",
        bd=1
    )

    date_entry.insert(0, date.today().isoformat())

    date_entry.grid(
        row=2, column=3,
        padx=8, pady=5,
        sticky="ew"
    )

    for column in range(4):
        form_frame.grid_columnconfigure(column, weight=1)

    add_button_frame = tk.Frame(form_frame, bg=WHITE)

    add_button_frame.grid(
        row=3,
        column=0,
        columnspan=4,
        pady=12
    )

    create_button(
        add_button_frame,
        "Add Expense",
        add_expense
    ).pack()

    # FILTERS

    filter_frame = tk.Frame(main_area, bg=BG)
    filter_frame.pack(fill="x", padx=25, pady=10)

    search_entry = tk.Entry(
        filter_frame,
        bg=WHITE,
        fg=TEXT,
        insertbackground=TEXT,
        font=("Arial", 10),
        relief="solid",
        bd=1,
        width=16
    )

    search_entry.pack(side="left", padx=5, ipady=6)

    filter_category = tk.StringVar(value="All")

    category_filter_box = ttk.Combobox(
        filter_frame,
        textvariable=filter_category,
        values=[
            "All", "Food", "Travel", "Shopping", "Education",
            "Entertainment", "Bills", "Health", "Other"
        ],
        state="readonly",
        width=12
    )

    category_filter_box.pack(side="left", padx=5)

    filter_date = tk.Entry(
        filter_frame,
        bg=WHITE,
        fg=TEXT,
        insertbackground=TEXT,
        font=("Arial", 10),
        relief="solid",
        bd=1,
        width=13
    )

    filter_date.pack(side="left", padx=5, ipady=6)

    create_button(
        filter_frame,
        "Search / Filter",
        refresh_expenses
    ).pack(side="left", padx=5)

    create_button(
        filter_frame,
        "Reset",
        reset_filters,
        color=DARK_PINK
    ).pack(side="left", padx=5)

    # EXPENSE TABLE

    table_frame = tk.Frame(main_area, bg=WHITE)

    table_frame.pack(
        fill="both",
        expand=True,
        padx=25,
        pady=8
    )

    columns = ("ID", "Name", "Amount", "Category", "Date")

    expense_table = ttk.Treeview(
        table_frame,
        columns=columns,
        show="headings"
    )

    for column in columns:
        expense_table.heading(column, text=column)
        expense_table.column(column, width=110)

    expense_table.pack(
        fill="both",
        expand=True,
        padx=10,
        pady=10
    )

    buttons_frame = tk.Frame(main_area, bg=BG)
    buttons_frame.pack(pady=8)

    create_button(
        buttons_frame,
        "Edit Selected",
        edit_expense,
        color=HOVER_PINK
    ).pack(side="left", padx=5)

    create_button(
        buttons_frame,
        "Delete Selected",
        delete_expense,
        color=RED
    ).pack(side="left", padx=5)

    create_button(
        buttons_frame,
        "Refresh",
        refresh_expenses
    ).pack(side="left", padx=5)

    create_button(
        buttons_frame,
        "Import CSV",
        import_expenses,
        color="#7F1748"
    ).pack(side="left", padx=5)

    create_button(
        buttons_frame,
        "Export CSV",
        export_expenses,
        color=DARK_PINK
    ).pack(side="left", padx=5)

    create_button(
        buttons_frame,
        "Export PDF",
        export_pdf,
        color=PINK
    ).pack(side="left", padx=5)

    refresh_expenses()


# ==================================================
# REPORTS
# ==================================================

def refresh_reports():

    for item in monthly_table.get_children():
        monthly_table.delete(item)

    for item in category_table.get_children():
        category_table.delete(item)

    cursor.execute("""
        SELECT substr(date, 1, 7), SUM(amount)
        FROM expenses
        WHERE date IS NOT NULL AND date != ''
        GROUP BY substr(date, 1, 7)
        ORDER BY substr(date, 1, 7) DESC
    """)

    for row in cursor.fetchall():

        monthly_table.insert(
            "",
            "end",
            values=(row[0], f"₹{row[1]:,.2f}")
        )

    cursor.execute("""
        SELECT category, SUM(amount)
        FROM expenses
        GROUP BY category
        ORDER BY SUM(amount) DESC
    """)

    for row in cursor.fetchall():

        category_table.insert(
            "",
            "end",
            values=(row[0], f"₹{row[1]:,.2f}")
        )


def show_reports():

    global monthly_table, category_table

    clear_main()

    tk.Label(
        main_area,
        text="Expense Reports",
        bg=BG,
        fg=DARK_PINK,
        font=("Arial", 24, "bold")
    ).pack(anchor="w", padx=25, pady=15)

    monthly_frame = tk.Frame(
        main_area,
        bg=WHITE,
        highlightbackground=BORDER,
        highlightthickness=1
    )

    monthly_frame.pack(
        fill="both",
        expand=True,
        padx=25,
        pady=10
    )

    tk.Label(
        monthly_frame,
        text="Monthly Spending Report",
        bg=WHITE,
        fg=DARK_PINK,
        font=("Arial", 14, "bold")
    ).pack(anchor="w", padx=15, pady=10)

    monthly_table = ttk.Treeview(
        monthly_frame,
        columns=("Month", "Total"),
        show="headings",
        height=6
    )

    monthly_table.heading("Month", text="Month")
    monthly_table.heading("Total", text="Total Spending")

    monthly_table.pack(
        fill="both",
        expand=True,
        padx=15,
        pady=10
    )

    category_frame = tk.Frame(
        main_area,
        bg=WHITE,
        highlightbackground=BORDER,
        highlightthickness=1
    )

    category_frame.pack(
        fill="both",
        expand=True,
        padx=25,
        pady=10
    )

    tk.Label(
        category_frame,
        text="Category-wise Spending Report",
        bg=WHITE,
        fg=DARK_PINK,
        font=("Arial", 14, "bold")
    ).pack(anchor="w", padx=15, pady=10)

    category_table = ttk.Treeview(
        category_frame,
        columns=("Category", "Total"),
        show="headings",
        height=6
    )

    category_table.heading("Category", text="Category")
    category_table.heading("Total", text="Total Spending")

    category_table.pack(
        fill="both",
        expand=True,
        padx=15,
        pady=10
    )

    refresh_reports()


# ==================================================
# START APPLICATION
# ==================================================

def close_application():
    try:
        conn.commit()
        conn.close()
    finally:
        root.destroy()


create_sidebar()
show_dashboard()
root.protocol("WM_DELETE_WINDOW", close_application)
root.mainloop()
