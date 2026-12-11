
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from supabase import create_client
from datetime import date, datetime
from io import BytesIO
import hashlib
import html
import time

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
)
from reportlab.lib.styles import getSampleStyleSheet


# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="Expense Tracker",
    page_icon="💰",
    layout="wide"
)

PINK = "#C21868"
DARK_PINK = "#8F174F"
BG = "#FFF5F8"
TEXT = "#29202A"
LIGHT_PINK = "#FCE4EF"
BORDER = "#E9B4CB"

CATEGORIES = [
    "Food", "Travel", "Shopping", "Education",
    "Entertainment", "Bills", "Health", "Other"
]

# --------------------------------------------------
# SECURITY LIMITS (keep in sync with security.sql)
# --------------------------------------------------
MAX_AMOUNT = 1_000_000          # largest single expense (Rs.)
MAX_BUDGET = 10_000_000         # largest monthly budget (Rs.)
MAX_NAME_LENGTH = 100
MIN_DATE = date(2000, 1, 1)
MAX_UPLOAD_BYTES = 1 * 1024 * 1024   # 1 MB CSV limit
MAX_IMPORT_ROWS = 2000
MAX_LOGIN_ATTEMPTS = 5
LOCKOUT_SECONDS = 60
DUPLICATE_WINDOW_SECONDS = 5


# ==================================================
# CUSTOM CSS
# ==================================================

st.markdown("""
<style>
.stApp {
    background-color: #FFF5F8;
    color: #29202A;
}

.main .block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
}

[data-testid="stSidebar"] {
    background-color: #FFFFFF;
    border-right: 1px solid #E9B4CB;
}

[data-testid="stSidebar"] * {
    color: #29202A !important;
}

h1, h2, h3, h4 {
    color: #8F174F !important;
    font-weight: 750 !important;
}

h1 {
    margin-bottom: 0.3rem;
}

p, label, li, .stMarkdown,
[data-testid="stCaptionContainer"] {
    color: #29202A !important;
}

[data-testid="stMetric"] {
    background: #FFFFFF;
    padding: 20px;
    border-radius: 14px;
    border: 1px solid #E9B4CB;
    box-shadow: 0 2px 8px rgba(143, 23, 79, 0.06);
}

[data-testid="stMetricLabel"] {
    color: #51434C !important;
    font-weight: 650 !important;
}

[data-testid="stMetricValue"] {
    color: #8F174F !important;
    font-weight: 750 !important;
}

[data-testid="stMetricDelta"] {
    color: #29202A !important;
}

/* Buttons */
.stButton > button,
.stDownloadButton > button,
.stFormSubmitButton > button,
button[kind="secondary"],
button[kind="primary"] {
    background-color: #F4B7D0 !important;
    color: #42132B !important;
    border: 1px solid #D77A9F !important;
    border-radius: 10px !important;
    font-weight: 750 !important;
    min-height: 42px;
    padding: 8px 18px !important;
    transition: 0.2s ease;
}

.stButton > button:hover,
.stDownloadButton > button:hover,
.stFormSubmitButton > button:hover,
button[kind="secondary"]:hover,
button[kind="primary"]:hover {
    background-color: #8F174F !important;
    color: #FFFFFF !important;
    border-color: #8F174F !important;
}

.stButton > button *,
.stDownloadButton > button *,
.stFormSubmitButton > button * {
    color: inherit !important;
    font-weight: 750 !important;
}

/* Input fields */
.stTextInput input,
.stNumberInput input,
.stDateInput input,
.stTextArea textarea {
    color: #29202A !important;
    background-color: #FFFFFF !important;
    border: 1px solid #D9A4BC !important;
    border-radius: 8px !important;
}

/* Dropdowns */
[data-baseweb="select"] {
    background-color: #FFFFFF !important;
}

[data-baseweb="select"] * {
    color: #29202A !important;
}

[role="option"] {
    color: #29202A !important;
    background-color: #FFFFFF !important;
}

/* Radio buttons and checkboxes */
[data-testid="stRadio"] label,
[data-testid="stCheckbox"] label {
    color: #29202A !important;
}

/* Sidebar navigation */
[data-testid="stSidebar"] [role="radiogroup"] label {
    background-color: #FFF5F8;
    border-radius: 8px;
    padding: 7px;
    margin-bottom: 4px;
}

/* Data tables */
[data-testid="stDataFrame"] {
    border: 1px solid #E9B4CB;
    border-radius: 10px;
}

/* File uploader */
[data-testid="stFileUploader"] {
    background-color: #FFFFFF;
    border: 1px dashed #D77A9F;
    border-radius: 12px;
    padding: 12px;
}

/* Forms and cards */
[data-testid="stForm"] {
    background-color: #FFFFFF;
    padding: 20px;
    border: 1px solid #E9B4CB;
    border-radius: 12px;
}

/* Containers */
[data-testid="stVerticalBlockBorderWrapper"] {
    border-color: #E9B4CB !important;
    border-radius: 14px !important;
}

/* Tabs */
button[data-baseweb="tab"] {
    color: #8F174F !important;
    font-weight: 700 !important;
}

/* Progress bar */
[data-testid="stProgressBar"] > div > div {
    background-color: #C21868 !important;
}

/* Divider */
hr {
    border-color: #E9B4CB;
}

/* Captions */
.stCaption {
    color: #65515B !important;
}
</style>
""", unsafe_allow_html=True)


# ==================================================
# CUSTOM NOTICES
# ==================================================

def pink_notice(message):
    message = html.escape(str(message))
    st.markdown(
        f"""
        <div style="
            background-color: #C21868;
            padding: 14px 18px;
            border-radius: 10px;
            margin: 10px 0;
            color: #FFFFFF !important;
            font-weight: 650;
        ">
            <span style="color: #FFFFFF !important;">
                {message}
            </span>
        </div>
        """,
        unsafe_allow_html=True
    )


def green_notice(message):
    message = html.escape(str(message))
    st.markdown(
        f"""
        <div style="
            background-color: #218838;
            padding: 14px 18px;
            border-radius: 10px;
            margin: 10px 0;
            color: #FFFFFF !important;
            font-weight: 650;
        ">
            <span style="color: #FFFFFF !important;">
                {message}
            </span>
        </div>
        """,
        unsafe_allow_html=True
    )


# ==================================================
# SESSION STATE
# ==================================================

if "user" not in st.session_state:
    st.session_state.user = None

if "failed_logins" not in st.session_state:
    st.session_state.failed_logins = 0
    st.session_state.lockout_until = 0.0


# ==================================================
# SUPABASE CONNECTION
# ==================================================

# IMPORTANT: one client per browser session.
# A client cached with @st.cache_resource is shared by EVERY visitor,
# so one person's login token would be used for everyone's queries.
# SUPABASE_KEY must be the anon / publishable key, never service_role.

def get_connection():
    if "supabase_client" not in st.session_state:
        st.session_state.supabase_client = create_client(
            st.secrets["SUPABASE_URL"],
            st.secrets["SUPABASE_KEY"]
        )
    return st.session_state.supabase_client


try:
    supabase = get_connection()
except Exception:
    st.error("The app could not connect to the database. Please try again later.")
    st.stop()


# ==================================================
# VALIDATION HELPERS
# ==================================================

def clean_text(value, max_length=MAX_NAME_LENGTH):
    """Strip whitespace and control characters, enforce length."""
    text = "".join(ch for ch in str(value) if ch.isprintable()).strip()
    if not text:
        raise ValueError("Name cannot be empty.")
    if len(text) > max_length:
        raise ValueError(f"Name must be {max_length} characters or fewer.")
    return text


def validate_expense(name, amount, category, expense_date):
    """Server-side check of every expense before it reaches the database."""
    name = clean_text(name)

    try:
        amount = round(float(amount), 2)
    except (TypeError, ValueError):
        raise ValueError("Amount must be a number.")
    if not (0 < amount <= MAX_AMOUNT):
        raise ValueError(f"Amount must be between Rs. 0.01 and Rs. {MAX_AMOUNT:,}.")

    if category not in CATEGORIES:
        raise ValueError("Invalid category.")

    if isinstance(expense_date, datetime):
        expense_date = expense_date.date()
    if not isinstance(expense_date, date):
        raise ValueError("Invalid date.")
    if expense_date < MIN_DATE or expense_date > date.today():
        raise ValueError("Date must be between 2000 and today.")

    return name, amount, category, expense_date


def is_duplicate_submission(*values):
    """Block the same submission being sent twice within a few seconds."""
    signature = hashlib.sha256(repr(values).encode()).hexdigest()
    last = st.session_state.get("last_submission")
    now = time.time()
    if last and last[0] == signature and now - last[1] < DUPLICATE_WINDOW_SECONDS:
        return True
    st.session_state.last_submission = (signature, now)
    return False


def csv_safe(value):
    """Stop spreadsheet formula injection (=, +, -, @ at the start of a cell)."""
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


# ==================================================
# AUTHENTICATION
# ==================================================

def login_screen():

    st.title("💰 Expense Tracker")
    st.write("Manage your money. Understand your spending.")

    login_tab, signup_tab = st.tabs(["Login", "Create Account"])

    with login_tab:

        st.subheader("Welcome Back")

        email = st.text_input("Email Address", key="login_email")
        password = st.text_input(
            "Password",
            type="password",
            key="login_password"
        )

        if st.button("Login", use_container_width=True):

            wait = st.session_state.lockout_until - time.time()

            if wait > 0:
                st.error(f"Too many failed attempts. Try again in {int(wait) + 1} seconds.")

            elif not email or not password:
                st.warning("Enter your email and password.")

            else:
                try:
                    response = supabase.auth.sign_in_with_password({
                        "email": email.strip(),
                        "password": password
                    })

                    st.session_state.user = response.user
                    st.session_state.failed_logins = 0
                    st.success("Login successful!")
                    st.rerun()

                except Exception:
                    st.session_state.failed_logins += 1
                    if st.session_state.failed_logins >= MAX_LOGIN_ATTEMPTS:
                        st.session_state.lockout_until = time.time() + LOCKOUT_SECONDS
                        st.session_state.failed_logins = 0
                    # Same message for every failure, so attackers can't
                    # tell whether an email address has an account.
                    st.error("Login failed. Check your email and password.")

    with signup_tab:

        st.subheader("Create Your Account")

        new_email = st.text_input("Email", key="signup_email")
        new_password = st.text_input(
            "Create Password",
            type="password",
            key="signup_password"
        )
        confirm_password = st.text_input(
            "Confirm Password",
            type="password",
            key="confirm_password"
        )

        if st.button("Create Account", use_container_width=True):

            if not new_email or not new_password:
                st.warning("Please fill in all fields.")

            elif new_password != confirm_password:
                st.error("Passwords do not match.")

            elif len(new_password) < 8:
                st.error("Password must contain at least 8 characters.")

            else:
                try:
                    response = supabase.auth.sign_up({
                        "email": new_email,
                        "password": new_password
                    })

                    if response.session:
                        st.session_state.user = response.user
                        st.success("Account created!")
                        st.rerun()

                    else:
                        st.success(
                            "Account created! If email confirmation is "
                            "enabled, check your inbox and then log in."
                        )

                except Exception:
                    st.error(
                        "Could not create account. Use a valid email and a "
                        "stronger password, or log in if you already have one."
                    )


if st.session_state.user is None:
    login_screen()
    st.stop()


user_id = st.session_state.user.id


# ==================================================
# DATABASE FUNCTIONS
# ==================================================

def get_expenses():

    response = (
        supabase.table("expenses")
        .select("*")
        .eq("user_id", user_id)
        .order("date", desc=True)
        .execute()
    )

    df = pd.DataFrame(response.data)

    if df.empty:
        return pd.DataFrame(
            columns=["id", "name", "amount", "category", "date"]
        )

    df["amount"] = pd.to_numeric(df["amount"])
    df["date"] = pd.to_datetime(df["date"]).dt.date

    return df


def get_budgets():

    response = (
        supabase.table("budgets")
        .select("*")
        .eq("user_id", user_id)
        .execute()
    )

    return pd.DataFrame(response.data)


# user_id comes from the logged-in Supabase session on the server,
# never from anything the browser sends. Row Level Security in the
# database (security.sql) enforces the same rule a second time.

def expense_row(name, amount, category, expense_date):
    name, amount, category, expense_date = validate_expense(
        name, amount, category, expense_date
    )
    return {
        "user_id": user_id,
        "name": name,
        "amount": amount,
        "category": category,
        "date": expense_date.isoformat()
    }


def add_expense(name, amount, category, expense_date):

    supabase.table("expenses").insert(
        expense_row(name, amount, category, expense_date)
    ).execute()


def add_expenses_bulk(rows):

    if rows:
        supabase.table("expenses").insert(rows).execute()


def delete_expense(expense_id):

    response = supabase.table("expenses").delete().eq(
        "id", expense_id
    ).eq(
        "user_id", user_id
    ).execute()

    if not response.data:
        raise ValueError("Expense not found.")


def update_expense(expense_id, name, amount, category, expense_date):

    row = expense_row(name, amount, category, expense_date)
    row.pop("user_id")  # owner can never be changed

    response = supabase.table("expenses").update(row).eq(
        "id", expense_id
    ).eq(
        "user_id", user_id
    ).execute()

    if not response.data:
        raise ValueError("Expense not found.")


def save_budget(month, amount):

    datetime.strptime(month, "%Y-%m")  # raises if malformed

    amount = round(float(amount), 2)
    if not (0 < amount <= MAX_BUDGET):
        raise ValueError(f"Budget must be between Rs. 0.01 and Rs. {MAX_BUDGET:,}.")

    supabase.table("budgets").upsert({
        "user_id": user_id,
        "month": month,
        "amount": amount
    }, on_conflict="user_id,month").execute()


# ==================================================
# SIDEBAR
# ==================================================

st.sidebar.title("💗 Expense Tracker")
st.sidebar.caption("YOUR PERSONAL FINANCE SPACE")

page = st.sidebar.radio(
    "NAVIGATION",
    [
        "Dashboard",
        "Add Expense",
        "Manage Expenses",
        "Budgets",
        "Reports",
        "Import / Export"
    ]
)

st.sidebar.divider()

st.sidebar.caption(f"Logged in as {st.session_state.user.email}")

if st.sidebar.button("Logout", use_container_width=True):

    try:
        supabase.auth.sign_out()
    except Exception:
        pass
    finally:
        # Wipe the whole session, including the Supabase client and token.
        for state_key in list(st.session_state.keys()):
            del st.session_state[state_key]
        st.rerun()


# ==================================================
# LOAD DATABASE DATA
# ==================================================

try:
    expenses = get_expenses()
    budgets = get_budgets()

except Exception:
    st.error("Could not load your records. Try logging out and back in.")
    st.stop()
    st.stop()


today = date.today()
current_month = today.strftime("%Y-%m")

if expenses.empty:
    month_expenses = expenses.copy()
else:
    month_expenses = expenses[
        pd.to_datetime(expenses["date"]).dt.strftime("%Y-%m")
        == current_month
    ]


# ==================================================
# DASHBOARD
# ==================================================

if page == "Dashboard":

    st.title("💗 Dashboard")
    st.caption("Your spending at a glance.")

    total = float(expenses["amount"].sum()) if not expenses.empty else 0
    monthly_total = (
        float(month_expenses["amount"].sum())
        if not month_expenses.empty else 0
    )

    count = len(expenses)
    current_budget = 0

    if not budgets.empty:
        matching = budgets[budgets["month"] == current_month]
        if not matching.empty:
            current_budget = float(matching.iloc[0]["amount"])

    st.subheader("Financial Overview")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total Spending", f"₹{total:,.2f}")
    c2.metric("This Month", f"₹{monthly_total:,.2f}")
    c3.metric("Transactions", count)
    c4.metric("Monthly Budget", f"₹{current_budget:,.2f}")

    st.divider()

    st.subheader("Monthly Budget Progress")

    if current_budget > 0:

        progress = min(monthly_total / current_budget, 1.0)

        st.progress(progress)

        p1, p2 = st.columns(2)

        p1.metric("Amount Spent", f"₹{monthly_total:,.2f}")
        p2.metric(
            "Remaining",
            f"₹{max(current_budget - monthly_total, 0):,.2f}"
        )

        if monthly_total > current_budget:
            st.warning("Your monthly budget has been exceeded.")
        else:
            green_notice("You are within your monthly budget.")

    else:
        pink_notice("Set a monthly budget in the Budgets section.")

    st.divider()

    left, right = st.columns(2)

    with left:

        with st.container(border=True):

            st.subheader("📊 Monthly Spending")

            if not expenses.empty:

                chart_data = expenses.copy()

                chart_data["month"] = pd.to_datetime(
                    chart_data["date"]
                ).dt.to_period("M").astype(str)

                monthly_chart = (
                    chart_data.groupby("month")["amount"]
                    .sum()
                    .tail(6)
                )

                fig, ax = plt.subplots(figsize=(7, 4))

                monthly_chart.plot(
                    kind="bar",
                    ax=ax,
                    color="#C21868"
                )

                ax.set_ylabel("Amount (₹)")
                ax.set_xlabel("Month")
                ax.set_title("Last 6 Months")
                ax.set_facecolor("#FFF5F8")
                fig.patch.set_facecolor("#FFF5F8")

                plt.xticks(rotation=35)
                plt.tight_layout()

                st.pyplot(fig)
                plt.close(fig)

            else:
                pink_notice("Add expenses to see your monthly chart.")

    with right:

        with st.container(border=True):

            st.subheader("🛍️ Category Spending")

            if not expenses.empty:

                category_chart = (
                    expenses.groupby("category")["amount"]
                    .sum()
                    .sort_values(ascending=False)
                )

                fig, ax = plt.subplots(figsize=(7, 4))

                category_chart.plot(
                    kind="bar",
                    ax=ax,
                    color="#E89AB9"
                )

                ax.set_ylabel("Amount (₹)")
                ax.set_title("Spending by Category")
                ax.set_facecolor("#FFF5F8")
                fig.patch.set_facecolor("#FFF5F8")

                plt.xticks(rotation=35)
                plt.tight_layout()

                st.pyplot(fig)
                plt.close(fig)

            else:
                pink_notice("No category data available.")

    st.divider()

    st.subheader("🧾 Recent Transactions")

    if not expenses.empty:
        st.dataframe(
            expenses.head(5),
            use_container_width=True,
            hide_index=True
        )
    else:
        pink_notice("No expenses added yet.")


# ==================================================
# ADD EXPENSE
# ==================================================

elif page == "Add Expense":

    st.title("➕ Add New Expense")
    st.caption("Record a new transaction.")

    with st.container(border=True):

        with st.form("add_expense_form", clear_on_submit=True):

            name = st.text_input("Expense Name", max_chars=MAX_NAME_LENGTH)

            amount = st.number_input(
                "Amount (₹)",
                min_value=0.01,
                max_value=float(MAX_AMOUNT),
                step=1.0
            )

            category = st.selectbox("Category", CATEGORIES)
            expense_date = st.date_input(
                "Date", value=today, min_value=MIN_DATE, max_value=today
            )

            submitted = st.form_submit_button(
                "Add Expense",
                use_container_width=True
            )

            if submitted:

                if not name.strip():
                    st.error("Enter an expense name.")

                elif is_duplicate_submission(
                    "add", name.strip(), amount, category, expense_date
                ):
                    st.warning("That expense was just added. Ignored the duplicate.")

                else:
                    try:
                        add_expense(
                            name,
                            amount,
                            category,
                            expense_date
                        )

                        st.success("Expense added successfully!")
                        st.rerun()

                    except ValueError as e:
                        st.error(str(e))
                    except Exception:
                        st.error("Could not add expense. Please try again.")


# ==================================================
# MANAGE EXPENSES
# ==================================================

elif page == "Manage Expenses":

    st.title("🧾 Manage Expenses")
    st.caption("Search, filter, review, edit and delete your transactions.")

    if expenses.empty:

        pink_notice("No expenses to manage yet. Add your first expense.")

    else:

        with st.container(border=True):

            st.subheader("🔎 Find Transactions")

            filter_col1, filter_col2 = st.columns(2)

            with filter_col1:
                search = st.text_input(
                    "Search by expense name",
                    placeholder="Type an expense name..."
                )

            with filter_col2:
                selected_categories = st.multiselect(
                    "Filter by category",
                    CATEGORIES,
                    placeholder="Choose categories"
                )

            date_col1, date_col2 = st.columns(2)

            with date_col1:
                start_date = st.date_input(
                    "From Date",
                    value=min(expenses["date"])
                )

            with date_col2:
                end_date = st.date_input(
                    "To Date",
                    value=max(expenses["date"])
                )

        filtered = expenses.copy()

        if search:
            filtered = filtered[
                filtered["name"].str.contains(
                    search,
                    case=False,
                    na=False,
                    regex=False
                )
            ]

        if selected_categories:
            filtered = filtered[
                filtered["category"].isin(selected_categories)
            ]

        if start_date <= end_date:
            filtered = filtered[
                (filtered["date"] >= start_date)
                & (filtered["date"] <= end_date)
            ]
        else:
            st.warning("Start date cannot be after end date.")
            filtered = filtered.iloc[0:0]

        st.subheader("Transaction Results")

        result_col1, result_col2 = st.columns(2)

        result_col1.metric("Matching Transactions", len(filtered))
        result_col2.metric(
            "Filtered Total",
            f"₹{filtered['amount'].sum():,.2f}"
        )

        if not filtered.empty:

            st.dataframe(
                filtered,
                use_container_width=True,
                hide_index=True
            )

        else:
            st.info("No transactions match your filters.")

        st.divider()

        st.subheader("✏️ Edit or Delete an Expense")

        if not filtered.empty:

            choices = {
                f"{row['name']} | ₹{row['amount']:.2f} | "
                f"{row['date']} | ID {row['id']}": row
                for _, row in filtered.iterrows()
            }

            selected_label = st.selectbox(
                "Select a transaction",
                list(choices.keys())
            )

            selected = choices[selected_label]

            with st.container(border=True):

                st.caption("Update the selected transaction below.")

                with st.form("edit_expense_form"):

                    edit_name = st.text_input(
                        "Expense Name",
                        value=str(selected["name"])[:MAX_NAME_LENGTH],
                        max_chars=MAX_NAME_LENGTH
                    )

                    edit_amount = st.number_input(
                        "Amount (₹)",
                        min_value=0.01,
                        max_value=float(MAX_AMOUNT),
                        value=min(float(selected["amount"]), float(MAX_AMOUNT)),
                        step=1.0
                    )

                    current_category = str(selected["category"])

                    category_index = (
                        CATEGORIES.index(current_category)
                        if current_category in CATEGORIES else 0
                    )

                    edit_category = st.selectbox(
                        "Category",
                        CATEGORIES,
                        index=category_index
                    )

                    edit_date = st.date_input(
                        "Expense Date",
                        value=selected["date"]
                    )

                    action_col1, action_col2 = st.columns(2)

                    with action_col1:
                        update_button = st.form_submit_button(
                            "💾 Save Changes",
                            use_container_width=True
                        )

                    with action_col2:
                        delete_button = st.form_submit_button(
                            "🗑️ Delete Expense",
                            use_container_width=True
                        )

                    if update_button:

                        if not edit_name.strip():
                            st.error("Expense name cannot be empty.")

                        else:
                            try:
                                update_expense(
                                    selected["id"],
                                    edit_name.strip(),
                                    edit_amount,
                                    edit_category,
                                    edit_date
                                )

                                st.success("Expense updated successfully!")
                                st.rerun()

                            except ValueError as e:
                                st.error(str(e))
                            except Exception:
                                st.error("Update failed. Please try again.")

                    if delete_button:

                        try:
                            delete_expense(selected["id"])
                            st.success("Expense deleted successfully!")
                            st.rerun()

                        except ValueError as e:
                            st.error(str(e))
                        except Exception:
                            st.error("Delete failed. Please try again.")


# ==================================================
# BUDGETS
# ==================================================

elif page == "Budgets":

    st.title("💰 Monthly Budgets")
    st.caption("Plan your spending and track your monthly limits.")

    budget_month = st.date_input(
        "Choose a month",
        value=today.replace(day=1)
    ).strftime("%Y-%m")

    existing_budget = 0

    if not budgets.empty:
        match = budgets[budgets["month"] == budget_month]

        if not match.empty:
            existing_budget = float(match.iloc[0]["amount"])

    with st.container(border=True):

        st.subheader("Set Your Budget")

        with st.form("budget_form"):

            budget_amount = st.number_input(
                "Monthly Budget (₹)",
                min_value=0.01,
                max_value=float(MAX_BUDGET),
                value=min(max(existing_budget, 1.0), float(MAX_BUDGET)),
                step=100.0
            )

            save_button = st.form_submit_button(
                "Save Budget",
                use_container_width=True
            )

            if save_button:

                try:
                    save_budget(budget_month, budget_amount)
                    st.success("Budget saved successfully!")
                    st.rerun()

                except ValueError as e:
                    st.error(str(e))
                except Exception:
                    st.error("Could not save budget. Please try again.")

    selected_month_expenses = expenses.copy()

    if not expenses.empty:
        selected_month_expenses = expenses[
            pd.to_datetime(expenses["date"]).dt.strftime("%Y-%m")
            == budget_month
        ]

    spent = (
        float(selected_month_expenses["amount"].sum())
        if not selected_month_expenses.empty else 0
    )

    st.divider()
    st.subheader(f"Budget Summary — {budget_month}")

    b1, b2, b3 = st.columns(3)

    b1.metric("Budget", f"₹{existing_budget:,.2f}")
    b2.metric("Spent", f"₹{spent:,.2f}")
    b3.metric("Remaining", f"₹{max(existing_budget - spent, 0):,.2f}")

    if existing_budget > 0:

        st.progress(min(spent / existing_budget, 1.0))

        if spent > existing_budget:
            st.warning("Budget exceeded.")
        else:
            green_notice("You are within your budget.")

    else:
        st.info("Save a budget to track your progress.")


# ==================================================
# REPORTS
# ==================================================

elif page == "Reports":

    st.title("📊 Expense Reports")
    st.caption("Understand your spending patterns with clear summaries.")

    if expenses.empty:

        pink_notice("Add expenses to generate your reports.")

    else:

        total_spending = float(expenses["amount"].sum())
        transaction_count = len(expenses)
        average_spending = total_spending / transaction_count

        metric1, metric2, metric3 = st.columns(3)

        metric1.metric("Total Spending", f"₹{total_spending:,.2f}")
        metric2.metric("Transactions", transaction_count)
        metric3.metric("Average Expense", f"₹{average_spending:,.2f}")

        st.divider()

        st.subheader("Choose Your Report")

        report_type = st.radio(
            "Report Type",
            ["Monthly Report", "Category Report"],
            horizontal=True
        )

        if report_type == "Monthly Report":

            report_data = expenses.copy()

            report_data["month"] = pd.to_datetime(
                report_data["date"]
            ).dt.to_period("M").astype(str)

            summary = (
                report_data.groupby("month")["amount"]
                .sum()
                .reset_index()
                .sort_values("month", ascending=False)
            )

            summary.columns = ["Month", "Total Spending (₹)"]

            st.divider()
            st.subheader("Monthly Spending Summary")

            latest_month = summary.iloc[0]["Month"]
            latest_amount = float(
                summary.iloc[0]["Total Spending (₹)"]
            )

            highlight1, highlight2 = st.columns(2)

            highlight1.metric("Latest Recorded Month", latest_month)
            highlight2.metric("Spending in That Month", f"₹{latest_amount:,.2f}")

            left, right = st.columns([1.3, 1])

            with left:

                with st.container(border=True):

                    st.subheader("Monthly Spending Chart")

                    chart_data = summary.sort_values("Month")

                    fig, ax = plt.subplots(figsize=(7, 4))

                    ax.bar(
                        chart_data["Month"],
                        chart_data["Total Spending (₹)"],
                        color="#C21868"
                    )

                    ax.set_ylabel("Amount (₹)")
                    ax.set_xlabel("Month")
                    ax.set_facecolor("#FFF5F8")
                    fig.patch.set_facecolor("#FFF5F8")

                    plt.xticks(rotation=35)
                    plt.tight_layout()

                    st.pyplot(fig)
                    plt.close(fig)

            with right:

                with st.container(border=True):

                    st.subheader("Monthly Details")

                    st.dataframe(
                        summary,
                        use_container_width=True,
                        hide_index=True
                    )

        else:

            summary = (
                expenses.groupby("category")["amount"]
                .sum()
                .reset_index()
                .sort_values("amount", ascending=False)
            )

            summary.columns = ["Category", "Total Spending (₹)"]

            st.divider()
            st.subheader("Category Spending Summary")

            top_category = summary.iloc[0]["Category"]
            top_amount = float(summary.iloc[0]["Total Spending (₹)"])

            highlight1, highlight2 = st.columns(2)

            highlight1.metric("Highest Spending Category", top_category)
            highlight2.metric("Amount Spent", f"₹{top_amount:,.2f}")

            left, right = st.columns([1.3, 1])

            with left:

                with st.container(border=True):

                    st.subheader("Category Spending Chart")

                    fig, ax = plt.subplots(figsize=(7, 4))

                    ax.bar(
                        summary["Category"],
                        summary["Total Spending (₹)"],
                        color="#E89AB9"
                    )

                    ax.set_ylabel("Amount (₹)")
                    ax.set_facecolor("#FFF5F8")
                    fig.patch.set_facecolor("#FFF5F8")

                    plt.xticks(rotation=35)
                    plt.tight_layout()

                    st.pyplot(fig)
                    plt.close(fig)

            with right:

                with st.container(border=True):

                    st.subheader("Category Details")

                    st.dataframe(
                        summary,
                        use_container_width=True,
                        hide_index=True
                    )

        st.divider()

        st.subheader("All Expense Records")

        st.dataframe(
            expenses,
            use_container_width=True,
            hide_index=True
        )


# ==================================================
# IMPORT / EXPORT
# ==================================================

elif page == "Import / Export":

    st.title("📁 Import & Export")
    st.caption("Download your records or import expenses from a CSV file.")

    st.subheader("Export Expenses")

    export_df = expenses.drop(columns=["user_id"], errors="ignore").copy()
    for column in export_df.columns:
        if export_df[column].dtype == object:
            export_df[column] = export_df[column].map(csv_safe)

    csv_data = export_df.to_csv(index=False).encode("utf-8")

    st.download_button(
        "⬇️ Download CSV",
        data=csv_data,
        file_name="expenses.csv",
        mime="text/csv",
        use_container_width=True
    )

    st.divider()

    st.subheader("Import Expenses")

    uploaded_file = st.file_uploader(
        "Upload a CSV file",
        type=["csv"]
    )

    if uploaded_file is not None:

        file_bytes = uploaded_file.getvalue()
        file_hash = hashlib.sha256(file_bytes).hexdigest()

        if len(file_bytes) > MAX_UPLOAD_BYTES:
            st.error("File is too large. The limit is 1 MB.")

        else:
            try:

                import_df = pd.read_csv(
                    BytesIO(file_bytes),
                    dtype=str,
                    keep_default_na=False,
                    nrows=MAX_IMPORT_ROWS + 1
                )
                import_df.columns = [str(c).strip().lower() for c in import_df.columns]

                required_columns = ["name", "amount", "category", "date"]

                if not all(col in import_df.columns for col in required_columns):

                    st.error(
                        "CSV must contain: name, amount, category, date."
                    )

                elif len(import_df) > MAX_IMPORT_ROWS:

                    st.error(f"CSV can have at most {MAX_IMPORT_ROWS:,} rows.")

                elif st.session_state.get("last_import_hash") == file_hash:

                    st.info("This file has already been imported.")

                else:

                    st.write("Preview of your file:")

                    st.dataframe(
                        import_df[required_columns].head(),
                        use_container_width=True,
                        hide_index=True
                    )

                    if st.button("Import Expenses"):

                        rows = []
                        skipped = 0

                        for _, row in import_df.iterrows():

                            try:
                                expense_date = pd.to_datetime(
                                    row["date"],
                                    errors="raise"
                                ).date()

                                rows.append(expense_row(
                                    row["name"],
                                    row["amount"],
                                    str(row["category"]).strip(),
                                    expense_date
                                ))

                            except Exception:
                                skipped += 1

                        try:
                            add_expenses_bulk(rows)
                            st.session_state.last_import_hash = file_hash
                            st.success(
                                f"Imported {len(rows)} expenses. "
                                f"Skipped {skipped} invalid rows."
                            )
                            st.rerun()

                        except Exception:
                            st.error("Import failed. No expenses were added.")

            except Exception:
                st.error("Could not read the CSV file. Check that it is a valid CSV.")

    st.divider()

    st.subheader("Download PDF Report")

    if st.button("Generate PDF Report"):

        try:

            buffer = BytesIO()

            document = SimpleDocTemplate(
                buffer,
                pagesize=A4
            )

            styles = getSampleStyleSheet()
            elements = []

            elements.append(
                Paragraph(
                    "Expense Tracker Report",
                    styles["Title"]
                )
            )

            elements.append(Spacer(1, 16))

            total = (
                float(expenses["amount"].sum())
                if not expenses.empty else 0
            )

            elements.append(
                Paragraph(
                    f"Generated: {datetime.now().strftime('%d-%m-%Y')}",
                    styles["Normal"]
                )
            )

            elements.append(
                Paragraph(
                    f"Total Spending: Rs. {total:,.2f}",
                    styles["Normal"]
                )
            )

            elements.append(Spacer(1, 20))

            data = [["Name", "Amount", "Category", "Date"]]

            for _, row in expenses.iterrows():

                data.append([
                    str(row["name"]),
                    f"Rs. {float(row['amount']):,.2f}",
                    str(row["category"]),
                    str(row["date"])
                ])

            table = Table(data, repeatRows=1)

            table.setStyle(
                TableStyle([
                    (
                        "BACKGROUND",
                        (0, 0),
                        (-1, 0),
                        colors.HexColor(PINK)
                    ),
                    (
                        "TEXTCOLOR",
                        (0, 0),
                        (-1, 0),
                        colors.white
                    ),
                    (
                        "GRID",
                        (0, 0),
                        (-1, -1),
                        0.5,
                        colors.grey
                    ),
                    (
                        "PADDING",
                        (0, 0),
                        (-1, -1),
                        7
                    ),
                    (
                        "VALIGN",
                        (0, 0),
                        (-1, -1),
                        "MIDDLE"
                    )
                ])
            )

            elements.append(table)
            document.build(elements)

            st.download_button(
                "⬇️ Download PDF",
                data=buffer.getvalue(),
                file_name="expense_report.pdf",
                mime="application/pdf",
                use_container_width=True
            )

        except Exception as e:
            st.error("PDF generation failed. Please try again.")
