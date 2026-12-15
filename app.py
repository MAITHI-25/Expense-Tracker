
import time
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from supabase import create_client, ClientOptions
from supabase_auth import SyncMemoryStorage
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

PINK = "#B82967"
DARK_PINK = "#8E1B4D"
BG = "#FFF8FA"
SIDEBAR_BG = "#FDF1F5"
TEXT = "#261820"
MUTED = "#6E5562"
LIGHT_PINK = "#FCE7F0"
BORDER = "#F0CEDD"

CATEGORIES = [
    "Food", "Travel", "Shopping", "Education",
    "Entertainment", "Bills", "Health", "Other"
]

# --------------------------------------------------
# SECURITY LIMITS (keep in sync with security.sql)
# --------------------------------------------------
MAX_AMOUNT = 1_000_000
MAX_BUDGET = 10_000_000
MAX_NAME_LENGTH = 100
MIN_DATE = date(2000, 1, 1)
MAX_UPLOAD_BYTES = 1 * 1024 * 1024
MAX_IMPORT_ROWS = 2000
MAX_LOGIN_ATTEMPTS = 5
LOCKOUT_SECONDS = 60
DUPLICATE_WINDOW_SECONDS = 5

# Rose Atelier transaction table configuration.
EXPENSE_TABLE_COLUMNS = ("name", "amount", "category", "date")
EXPENSE_COLUMN_CONFIG = {
    "name": st.column_config.TextColumn("Expense"),
    "amount": st.column_config.NumberColumn("Amount (₹)", format="₹%.2f"),
    "category": st.column_config.TextColumn("Category"),
    "date": st.column_config.DateColumn("Date", format="YYYY-MM-DD"),
}


# ==================================================
# CUSTOM CSS (ROSE ATELIER + VERIFIED SELECTORS)
# ==================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

@keyframes roseFadeIn {
    from { opacity: 0.94; }
    to { opacity: 1; }
}

@keyframes kpiReveal {
    from {
        opacity: 0.92;
        transform: translateY(5px);
    }
    to {
        opacity: 1;
        transform: translateY(0);
    }
}

@keyframes noticeSlideIn {
    from {
        opacity: 0.9;
        transform: translateY(-4px);
    }
    to {
        opacity: 1;
        transform: translateY(0);
    }
}

@keyframes progressReveal {
    from {
        transform: scaleX(0.94);
    }
    to {
        transform: scaleX(1);
    }
}

@keyframes chartFadeIn {
    from {
        opacity: 0.9;
        transform: translateY(4px);
    }
    to {
        opacity: 1;
        transform: translateY(0);
    }
}

.stApp {
    background-color: #FFF8FA;
    color: #261820;
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
}

.main .block-container,
[data-testid="stMainBlockContainer"] {
    max-width: 1240px;
    padding-top: 2rem;
    padding-bottom: 3rem;
    animation: roseFadeIn 160ms ease-out;
}

[data-testid="stSidebar"] {
    background-color: #FDF1F5;
    border-right: 1px solid #F0CEDD;
}

[data-testid="stSidebar"] [data-testid="stMarkdownContainer"],
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
[data-testid="stSidebar"] label:not(:has(input:checked)) {
    color: #261820;
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
}

[data-testid="stSidebar"] h1 {
    font-family: 'Playfair Display', Georgia, serif !important;
    color: #8E1B4D !important;
    font-weight: 700 !important;
}

h1, h2, h3 {
    font-family: 'Playfair Display', Georgia, serif !important;
    color: #8E1B4D !important;
    font-weight: 700 !important;
    letter-spacing: -0.01em;
}

h4 {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif !important;
    color: #8E1B4D !important;
    font-weight: 700 !important;
}

h1 {
    margin-bottom: 0.25rem;
}

[data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li {
    color: #261820;
}

[data-testid="stCaptionContainer"],
[data-testid="stCaptionContainer"] p,
.stCaption {
    color: #6E5562 !important;
}

/* KPI Cards — subtle entrance only, no hover lifting */
[data-testid="stMetric"] {
    background: #FFFFFF;
    padding: 20px 22px;
    border-radius: 16px;
    border: 1px solid #F0CEDD;
    border-top: 3px solid #E4B6C9;
    box-shadow: 0 4px 16px rgba(142, 27, 77, 0.05);
    animation: kpiReveal 220ms cubic-bezier(0.22, 1, 0.36, 1) both;
}

[data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-of-type(1) [data-testid="stMetric"] {
    animation-delay: 0ms;
}

[data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-of-type(2) [data-testid="stMetric"] {
    animation-delay: 40ms;
}

[data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-of-type(3) [data-testid="stMetric"] {
    animation-delay: 80ms;
}

[data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-of-type(4) [data-testid="stMetric"] {
    animation-delay: 120ms;
}

[data-testid="stMetricLabel"] {
    color: #6E5562 !important;
    font-weight: 600 !important;
    font-size: 0.88rem !important;
}

[data-testid="stMetricValue"] {
    color: #8E1B4D !important;
    font-weight: 700 !important;
    font-variant-numeric: tabular-nums;
}

[data-testid="stMetricDelta"] {
    color: #261820 !important;
}

/* Buttons — subtle hover and press feedback */
.stButton > button,
.stFormSubmitButton > button,
button[kind="primary"] {
    background-color: #B82967 !important;
    color: #FFFFFF !important;
    border: 1px solid #B82967 !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    min-height: 44px;
    padding: 8px 18px !important;
    transition: background-color 160ms ease, border-color 160ms ease, box-shadow 160ms ease, transform 120ms ease;
}

.stDownloadButton > button,
button[kind="secondary"],
[data-testid="stSidebar"] .stButton > button {
    background-color: #FFFFFF !important;
    color: #8E1B4D !important;
    border: 1px solid #E4B6C9 !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    min-height: 44px;
    padding: 8px 18px !important;
    transition: background-color 160ms ease, border-color 160ms ease, color 160ms ease, box-shadow 160ms ease, transform 120ms ease;
}

.stFormSubmitButton > button {
    background-color: #B82967 !important;
    color: #FFFFFF !important;
    border: 1px solid #B82967 !important;
}

/* Destructive Delete button — distinct from Save Changes */
.st-key-delete_expense_btn .stFormSubmitButton > button,
.st-key-delete_expense_btn button {
    background-color: #FDF0F3 !important;
    color: #B42348 !important;
    border: 1px solid #E9A8B8 !important;
}

@media (hover: hover) {
    .stButton > button:hover,
    .stFormSubmitButton > button:hover,
    button[kind="primary"]:hover {
        background-color: #8E1B4D !important;
        color: #FFFFFF !important;
        border-color: #8E1B4D !important;
        box-shadow: 0 4px 12px rgba(142, 27, 77, 0.18);
        transform: translateY(-1px);
    }

    .stDownloadButton > button:hover,
    button[kind="secondary"]:hover,
    [data-testid="stSidebar"] .stButton > button:hover {
        background-color: #FCE7F0 !important;
        color: #8E1B4D !important;
        border-color: #B82967 !important;
        box-shadow: 0 3px 10px rgba(184, 41, 103, 0.10);
        transform: translateY(-1px);
    }

    .stFormSubmitButton > button:hover {
        background-color: #8E1B4D !important;
        color: #FFFFFF !important;
        border-color: #8E1B4D !important;
    }

    .st-key-delete_expense_btn .stFormSubmitButton > button:hover,
    .st-key-delete_expense_btn button:hover {
        background-color: #B42348 !important;
        color: #FFFFFF !important;
        border-color: #B42348 !important;
        box-shadow: 0 4px 12px rgba(180, 35, 72, 0.20);
        transform: translateY(-1px);
    }
}

.stButton > button:active,
.stDownloadButton > button:active,
.stFormSubmitButton > button:active,
button[kind="secondary"]:active,
button[kind="primary"]:active {
    transform: translateY(0) scale(0.985) !important;
    transition-duration: 80ms;
}

.stButton > button:focus-visible,
.stDownloadButton > button:focus-visible,
.stFormSubmitButton > button:focus-visible {
    outline: 2px solid #B82967 !important;
    outline-offset: 2px;
}

.stButton > button *,
.stDownloadButton > button *,
.stFormSubmitButton > button * {
    color: inherit !important;
    font-weight: 600 !important;
}

/* Input fields & focus rings (Forced-Colors safe) */
.stTextInput input,
.stNumberInput input,
.stDateInput input,
.stTextArea textarea {
    color: #261820 !important;
    background-color: #FFFFFF !important;
    border: 1px solid #E8C5D4 !important;
    border-radius: 9px !important;
    transition: border-color 160ms ease, box-shadow 160ms ease;
}

.stTextInput input:focus,
.stNumberInput input:focus,
.stDateInput input:focus,
.stTextArea textarea:focus {
    border-color: #B82967 !important;
    box-shadow: 0 0 0 3px rgba(184, 41, 103, 0.14) !important;
    outline: 2px solid transparent !important;
}

/* Dropdowns */
[data-baseweb="select"] > div {
    background-color: #FFFFFF !important;
    border-color: #E8C5D4 !important;
    border-radius: 9px !important;
    transition: border-color 160ms ease, box-shadow 160ms ease;
}

[data-baseweb="select"] > div:focus-within {
    border-color: #B82967 !important;
    box-shadow: 0 0 0 3px rgba(184, 41, 103, 0.14) !important;
}

[data-baseweb="select"] * {
    color: #261820 !important;
}

[role="option"] {
    color: #261820 !important;
    background-color: #FFFFFF !important;
}

/* Radio buttons and checkboxes */
[data-testid="stRadio"] label,
[data-testid="stCheckbox"] label {
    color: #261820 !important;
}

/* Sidebar navigation — accessible hidden radio circle + smooth active transition */
[data-testid="stSidebar"] [role="radiogroup"] label {
    position: relative;
    background-color: transparent;
    border: 1px solid transparent;
    border-left: 3px solid transparent;
    border-radius: 10px;
    padding: 9px 12px;
    margin-bottom: 4px;
    cursor: pointer;
    transition: background-color 180ms cubic-bezier(0.22, 1, 0.36, 1),
                border-color 180ms cubic-bezier(0.22, 1, 0.36, 1),
                box-shadow 180ms cubic-bezier(0.22, 1, 0.36, 1),
                color 180ms ease;
}

[data-testid="stSidebar"] [role="radiogroup"] label > div:first-child {
    position: absolute;
    width: 1px;
    height: 1px;
    opacity: 0;
    overflow: hidden;
    margin: 0;
}

[data-testid="stSidebar"] [role="radiogroup"] label:hover {
    background-color: rgba(255, 255, 255, 0.72);
    border-color: #F0CEDD;
}

[data-testid="stSidebar"] [role="radiogroup"] label:focus-within {
    outline: 2px solid #B82967;
    outline-offset: 1px;
}

[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
    background-color: #FFFFFF !important;
    border-color: #F0CEDD !important;
    border-left: 3px solid #B82967 !important;
    box-shadow: 0 2px 8px rgba(142, 27, 77, 0.06);
    font-weight: 600 !important;
}

[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) * {
    color: #8E1B4D !important;
}

/* Data tables */
[data-testid="stDataFrame"] {
    border: 1px solid #F0CEDD;
    border-radius: 14px;
    background-color: #FFFFFF;
    font-variant-numeric: tabular-nums;
    overflow: hidden;
}

/* File uploader */
[data-testid="stFileUploader"] {
    background-color: #FFFFFF;
    border: 1px dashed #E4B6C9;
    border-radius: 14px;
    padding: 14px;
    transition: border-color 160ms ease;
}

[data-testid="stFileUploader"]:focus-within {
    border-color: #B82967;
}

/* Forms and Rose Atelier cards (verified st-key-rose_card* selector) */
[data-testid="stForm"],
[class*="st-key-rose_card"] {
    background-color: #FFFFFF !important;
    border: 1px solid #F0CEDD !important;
    border-radius: 16px !important;
    box-shadow: 0 4px 16px rgba(142, 27, 77, 0.04) !important;
}

[data-testid="stForm"] {
    padding: 22px !important;
}

/* Charts — subtle fade-in only, no hover movement */
[data-testid="stImage"],
[data-testid="stImageContainer"] {
    animation: chartFadeIn 240ms ease-out both;
}

/* Tabs */
button[data-baseweb="tab"] {
    color: #6E5562 !important;
    font-weight: 600 !important;
    transition: color 180ms ease, background-color 180ms ease;
}

button[data-baseweb="tab"][aria-selected="true"] {
    color: #8E1B4D !important;
    font-weight: 700 !important;
}

/* Progress bar — smooth progress transition */
[data-testid="stProgressBar"] > div {
    background-color: #FCE7F0 !important;
    border-radius: 999px !important;
    height: 10px !important;
    overflow: hidden;
}

[data-testid="stProgressBar"] > div > div {
    background-color: #B82967 !important;
    border-radius: 999px !important;
    transform-origin: left center;
    animation: progressReveal 420ms cubic-bezier(0.22, 1, 0.36, 1) both;
    transition: width 420ms cubic-bezier(0.22, 1, 0.36, 1), background-color 250ms ease;
}

/* Alerts & notices — gentle validation/status feedback */
[data-testid="stAlert"],
[data-testid="stAlertContainer"],
.rose-notice {
    border-radius: 12px !important;
    animation: noticeSlideIn 180ms ease-out both;
}

/* Loading & rerun states */
[data-stale="true"] {
    transition: opacity 150ms ease;
}

[data-testid="stSpinner"] > div {
    color: #8E1B4D !important;
}

/* Divider */
hr {
    border-color: #F0CEDD;
}

/* Tablet breakpoint: wrap 4-column KPI rows cleanly into 2x2 */
@media (min-width: 769px) and (max-width: 1080px) {
    [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(4)) {
        flex-wrap: wrap !important;
        gap: 0.75rem !important;
    }

    [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(4)) > [data-testid="stColumn"] {
        flex: 1 1 calc(50% - 0.75rem) !important;
        min-width: calc(50% - 0.75rem) !important;
    }
}

/* Mobile behaviour */
@media (max-width: 768px) {
    .main .block-container,
    [data-testid="stMainBlockContainer"] {
        padding-top: 1.25rem;
        padding-left: 1rem;
        padding-right: 1rem;
    }

    [data-testid="stMetric"] {
        padding: 16px;
    }

    .stTextInput input,
    .stNumberInput input,
    .stDateInput input,
    .stTextArea textarea {
        font-size: 16px !important;
    }
}

/* Accessibility: respect reduced motion preference */
@media (prefers-reduced-motion: reduce) {
    *,
    *::before,
    *::after {
        animation: none !important;
        transition-duration: 0.01ms !important;
        scroll-behavior: auto !important;
    }

    .stButton > button:hover,
    .stDownloadButton > button:hover,
    .stFormSubmitButton > button:hover,
    .st-key-delete_expense_btn button:hover,
    .stButton > button:active,
    .stDownloadButton > button:active,
    .stFormSubmitButton > button:active,
    .st-key-delete_expense_btn button:active {
        transform: none !important;
    }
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
        <div class="rose-notice" role="status" style="
            background-color: #FCE7F0;
            border: 1px solid #E8B4CB;
            border-left: 4px solid #B82967;
            padding: 14px 18px;
            border-radius: 12px;
            margin: 10px 0;
            color: #8E1B4D !important;
            font-weight: 600;
        ">
            <span style="color: #8E1B4D !important;">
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
        <div class="rose-notice" role="status" style="
            background-color: #EAF7F0;
            border: 1px solid #B6E2CA;
            border-left: 4px solid #1E7A50;
            padding: 14px 18px;
            border-radius: 12px;
            margin: 10px 0;
            color: #165B3B !important;
            font-weight: 600;
        ">
            <span style="color: #165B3B !important;">
                {message}
            </span>
        </div>
        """,
        unsafe_allow_html=True
    )


def rose_warning_notice(message):
    st.markdown(
        f"""
        <div class="rose-notice" role="alert" style="
            background-color: #FDF0F3;
            border: 1px solid #F2B8C6;
            border-left: 4px solid #B42348;
            padding: 14px 18px;
            border-radius: 12px;
            margin: 10px 0;
            color: #8C1B38 !important;
            font-weight: 600;
        ">
            <span style="color: #8C1B38 !important;">
                {message}
            </span>
        </div>
        """,
        unsafe_allow_html=True
    )


def style_rose_chart(fig, ax, ylabel, xlabel=None, title=None):
    """Apply consistent Rose Atelier styling to Matplotlib charts."""
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#F0CEDD")
    ax.spines["bottom"].set_color("#F0CEDD")
    ax.yaxis.grid(True, linestyle="--", alpha=0.7, color="#F3DCE6")
    ax.set_axisbelow(True)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda val, _: f"₹{val:,.0f}"))
    ax.tick_params(colors="#6E5562", labelsize=9)
    ax.set_ylabel(ylabel, color="#261820", fontsize=10, labelpad=8)
    if xlabel:
        ax.set_xlabel(xlabel, color="#261820", fontsize=10, labelpad=8)
    if title:
        ax.set_title(
            title,
            color="#8E1B4D",
            fontsize=11,
            fontweight="bold",
            pad=10
        )
    plt.xticks(rotation=30, ha="right")
    plt.tight_layout()


# ==================================================
# SESSION STATE & PER-SESSION SUPABASE CLIENT
# ==================================================

def init_auth_state():
    defaults = {
        "user": None,
        "access_token": None,
        "refresh_token": None,
        "expires_at": None,
        "supabase_client": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def store_auth_session(user, session):
    st.session_state.user = user
    if session is not None:
        st.session_state.access_token = session.access_token
        st.session_state.refresh_token = session.refresh_token
        st.session_state.expires_at = session.expires_at
    else:
        st.session_state.access_token = None
        st.session_state.refresh_token = None
        st.session_state.expires_at = None


def clear_auth_state():
    st.session_state.user = None
    st.session_state.access_token = None
    st.session_state.refresh_token = None
    st.session_state.expires_at = None
    st.session_state.supabase_client = None

if "failed_logins" not in st.session_state:
    st.session_state.failed_logins = 0
    st.session_state.lockout_until = 0.0


def get_supabase_client():
    client = st.session_state.get("supabase_client")
    if client is None:
        options = ClientOptions(
            storage=SyncMemoryStorage(),
            auto_refresh_token=False,
            persist_session=True,
        )
        client = create_client(
            st.secrets["SUPABASE_URL"],
            st.secrets["SUPABASE_KEY"],
            options=options,
        )
        st.session_state.supabase_client = client
    return client

# Supabase clients are created per Streamlit browser session; do not cache globally.

def ensure_authenticated_session():
    if (
        st.session_state.user is None
        or not st.session_state.access_token
        or not st.session_state.refresh_token
    ):
        return False

    client = get_supabase_client()
    try:
        session = client.auth.get_session()
        if session is None:
            auth_response = client.auth.set_session(
                st.session_state.access_token,
                st.session_state.refresh_token,
            )
            session = auth_response.session if auth_response else None
            if session is None:
                clear_auth_state()
                return False
            store_auth_session(
                auth_response.user or st.session_state.user,
                session,
            )
            return True

        if (
            st.session_state.expires_at is not None
            and time.time() >= st.session_state.expires_at - 60
        ):
            auth_response = client.auth.refresh_session(
                session.refresh_token or st.session_state.refresh_token
            )
            refreshed_session = (
                auth_response.session if auth_response else None
            )
            if refreshed_session is None:
                clear_auth_state()
                return False
            store_auth_session(
                auth_response.user or st.session_state.user,
                refreshed_session,
            )
            return True

        if session.access_token != st.session_state.access_token:
            store_auth_session(
                session.user or st.session_state.user,
                session,
            )
        return True
    except Exception:
        clear_auth_state()
        return False


init_auth_state()

try:
    get_supabase_client()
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

    _, auth_col, _ = st.columns([1, 1.5, 1])
    with auth_col:
        st.title("💗 Expense Tracker")
        st.caption("Manage your money. Understand your spending.")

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
                    st.error(
                        f"Too many failed attempts. Try again in {int(wait) + 1} seconds."
                    )
                elif not email or not password:
                    st.warning("Enter your email and password.")
                else:
                    try:
                        client = get_supabase_client()
                        response = client.auth.sign_in_with_password({
                            "email": email.strip(),
                            "password": password
                        })
                        if response.user and response.session:
                            store_auth_session(response.user, response.session)
                            st.session_state.failed_logins = 0
                            st.session_state.lockout_until = 0.0
                            st.success("Login successful!")
                            st.rerun()
                        else:
                            clear_auth_state()
                            st.error("Login failed. Check your email and password.")
                    except Exception:
                        st.session_state.failed_logins += 1
                        if st.session_state.failed_logins >= MAX_LOGIN_ATTEMPTS:
                            st.session_state.lockout_until = time.time() + LOCKOUT_SECONDS
                            st.session_state.failed_logins = 0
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
                        client = get_supabase_client()
                        response = client.auth.sign_up({
                            "email": new_email,
                            "password": new_password
                        })

                        if response.session and response.user:
                            store_auth_session(response.user, response.session)
                            st.success("Account created!")
                            st.rerun()

                        else:
                            clear_auth_state()
                            st.success(
                                "Account created! If email confirmation is "
                                "enabled, check your inbox and then log in."
                            )

                    except Exception:
                        st.error(
                            "Could not create account. Use a valid email and a "
                            "stronger password, or log in if you already have one."
                        )


had_session = st.session_state.user is not None
if not ensure_authenticated_session():
    if had_session:
        st.warning("Your session has expired. Please log in again.")
    login_screen()
    st.stop()


user_id = st.session_state.user.id


# ==================================================
# DATABASE FUNCTIONS
# ==================================================

def get_expenses():

    client = get_supabase_client()
    response = (
        client.table("expenses")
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

    client = get_supabase_client()
    response = (
        client.table("budgets")
        .select("*")
        .eq("user_id", user_id)
        .execute()
    )

    return pd.DataFrame(response.data)


# user_id comes from the logged-in Supabase session on the server.
# Row Level Security in Supabase enforces the same ownership rule.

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
    client = get_supabase_client()
    client.table("expenses").insert(
        expense_row(name, amount, category, expense_date)
    ).execute()


def add_expenses_bulk(rows):
    if rows:
        client = get_supabase_client()
        client.table("expenses").insert(rows).execute()


def delete_expense(expense_id):
    client = get_supabase_client()
    response = (
        client.table("expenses")
        .delete()
        .eq("id", expense_id)
        .eq("user_id", user_id)
        .execute()
    )
    if not response.data:
        raise ValueError("Expense not found.")


def update_expense(expense_id, name, amount, category, expense_date):
    row = expense_row(name, amount, category, expense_date)
    row.pop("user_id")
    client = get_supabase_client()
    response = (
        client.table("expenses")
        .update(row)
        .eq("id", expense_id)
        .eq("user_id", user_id)
        .execute()
    )
    if not response.data:
        raise ValueError("Expense not found.")


def save_budget(month, amount):
    datetime.strptime(month, "%Y-%m")
    amount = round(float(amount), 2)
    if not (0 < amount <= MAX_BUDGET):
        raise ValueError(
            f"Budget must be between Rs. 0.01 and Rs. {MAX_BUDGET:,}."
        )
    client = get_supabase_client()
    client.table("budgets").upsert({
        "user_id": user_id,
        "month": month,
        "amount": amount
    }, on_conflict="user_id,month").execute()


# ==================================================
# SIDEBAR
# ==================================================

st.sidebar.title("💗 Expense Tracker")
st.sidebar.caption("Personal finance workspace")

page = st.sidebar.radio(
    "Navigation",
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
        get_supabase_client().auth.sign_out()
    except Exception:
        pass
    finally:
        clear_auth_state()
        st.rerun()


# ==================================================
# LOAD DATABASE DATA
# ==================================================

try:
    with st.spinner("Loading your financial overview..."):
        expenses = get_expenses()
        budgets = get_budgets()

except Exception:
    st.error("Could not load your records. Try logging out and back in.")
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

    st.title("Dashboard")
    st.caption(f"Your spending at a glance · {today.strftime('%B %Y')}")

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

    with st.container(border=True, key="rose_card_budget_progress"):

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
                rose_warning_notice("Your monthly budget has been exceeded.")
            else:
                green_notice("You are within your monthly budget.")

        else:
            pink_notice("Set a monthly budget in the Budgets section.")

    left, right = st.columns(2)

    with left:

        with st.container(border=True, key="rose_card_monthly_chart"):

            st.subheader("Monthly Spending")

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
                    color="#B82967",
                    width=0.58
                )

                style_rose_chart(
                    fig,
                    ax,
                    ylabel="Amount (₹)",
                    title="Last 6 Months"
                )

                st.pyplot(fig)
                plt.close(fig)

            else:
                pink_notice("Add expenses to see your monthly chart.")

    with right:

        with st.container(border=True, key="rose_card_category_chart"):

            st.subheader("Category Spending")

            if not expenses.empty:

                category_chart = (
                    expenses.groupby("category")["amount"]
                    .sum()
                    .sort_values(ascending=False)
                )

                bar_colors = [
                    "#B82967" if idx == 0 else "#D86A98"
                    for idx in range(len(category_chart))
                ]

                fig, ax = plt.subplots(figsize=(7, 4))

                category_chart.plot(
                    kind="bar",
                    ax=ax,
                    color=bar_colors,
                    width=0.58
                )

                style_rose_chart(
                    fig,
                    ax,
                    ylabel="Amount (₹)"
                )

                st.pyplot(fig)
                plt.close(fig)

            else:
                pink_notice("No category data available.")

    with st.container(border=True, key="rose_card_recent_tx"):

        st.subheader("Recent Transactions")

        if not expenses.empty:
            st.dataframe(
                expenses.head(5),
                use_container_width=True,
                hide_index=True,
                column_order=EXPENSE_TABLE_COLUMNS,
                column_config=EXPENSE_COLUMN_CONFIG
            )
        else:
            pink_notice("No expenses added yet.")


# ==================================================
# ADD EXPENSE
# ==================================================

elif page == "Add Expense":

    st.title("Add Expense")
    st.caption("Record a new transaction.")

    with st.container(border=True, key="rose_card_add_expense"):
        with st.form("add_expense_form", clear_on_submit=True):
            col_name, col_amount = st.columns(2)
            with col_name:
                name = st.text_input(
                    "Expense Name",
                    max_chars=MAX_NAME_LENGTH
                )
            with col_amount:
                amount = st.number_input(
                    "Amount (₹)",
                    min_value=0.01,
                    max_value=float(MAX_AMOUNT),
                    step=1.0
                )

            col_cat, col_date = st.columns(2)
            with col_cat:
                category = st.selectbox("Category", CATEGORIES)
            with col_date:
                expense_date = st.date_input(
                    "Date",
                    value=today,
                    min_value=MIN_DATE,
                    max_value=today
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
                    st.warning(
                        "That expense was just added. Ignored the duplicate."
                    )
                else:
                    try:
                        add_expense(
                            name.strip(), amount, category, expense_date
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
# MANAGE EXPENSES
# ==================================================

elif page == "Manage Expenses":

    st.title("Manage Expenses")
    st.caption("Search, filter, review, edit and delete your transactions.")

    if expenses.empty:

        pink_notice("No expenses to manage yet. Add your first expense.")

    else:

        with st.container(border=True, key="rose_card_find_tx"):

            st.subheader("Find Transactions")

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
                hide_index=True,
                column_order=EXPENSE_TABLE_COLUMNS,
                column_config=EXPENSE_COLUMN_CONFIG
            )

        else:
            st.info("No transactions match your filters.")

        st.subheader("Edit or Delete an Expense")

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

            with st.form("edit_expense_form"):
                st.caption("Update the selected transaction below.")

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
                    value=selected["date"],
                    min_value=MIN_DATE,
                    max_value=today
                )

                action_col1, action_col2 = st.columns(2)
                with action_col1:
                    update_button = st.form_submit_button(
                        "Save Changes",
                        use_container_width=True
                    )
                with action_col2:
                    delete_button = st.form_submit_button(
                        "🗑️ Delete Expense",
                        key="delete_expense_btn",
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
# BUDGETS
# ==================================================

elif page == "Budgets":

    st.title("Monthly Budgets")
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

    budget_col, summary_col = st.columns([1, 1.35])

    with budget_col:

        with st.form("budget_form"):

            st.subheader("Set Your Budget")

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

    with summary_col:

        with st.container(border=True, key="rose_card_budget_summary"):

            st.subheader(f"Budget Summary — {budget_month}")

            b1, b2, b3 = st.columns(3)

            b1.metric("Budget", f"₹{existing_budget:,.2f}")
            b2.metric("Spent", f"₹{spent:,.2f}")
            b3.metric("Remaining", f"₹{max(existing_budget - spent, 0):,.2f}")

            if existing_budget > 0:

                st.progress(min(spent / existing_budget, 1.0))

                if spent > existing_budget:
                    rose_warning_notice("Budget exceeded.")
                else:
                    green_notice("You are within your budget.")

            else:
                st.info("Save a budget to track your progress.")


# ==================================================
# REPORTS
# ==================================================

elif page == "Reports":

    st.title("Expense Reports")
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

                with st.container(border=True, key="rose_card_report_monthly_chart"):

                    st.subheader("Monthly Spending Chart")

                    chart_data = summary.sort_values("Month")

                    fig, ax = plt.subplots(figsize=(7, 4))

                    ax.bar(
                        chart_data["Month"],
                        chart_data["Total Spending (₹)"],
                        color="#B82967",
                        width=0.58
                    )

                    style_rose_chart(
                        fig,
                        ax,
                        ylabel="Amount (₹)"
                    )

                    st.pyplot(fig)
                    plt.close(fig)

            with right:

                with st.container(border=True, key="rose_card_report_monthly_table"):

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

            st.subheader("Category Spending Summary")

            top_category = summary.iloc[0]["Category"]
            top_amount = float(summary.iloc[0]["Total Spending (₹)"])

            highlight1, highlight2 = st.columns(2)

            highlight1.metric("Highest Spending Category", top_category)
            highlight2.metric("Amount Spent", f"₹{top_amount:,.2f}")

            left, right = st.columns([1.3, 1])

            with left:

                with st.container(border=True, key="rose_card_report_cat_chart"):

                    st.subheader("Category Spending Chart")

                    cat_colors = [
                        "#B82967" if idx == 0 else "#D86A98"
                        for idx in range(len(summary))
                    ]

                    fig, ax = plt.subplots(figsize=(7, 4))

                    ax.bar(
                        summary["Category"],
                        summary["Total Spending (₹)"],
                        color=cat_colors,
                        width=0.58
                    )

                    style_rose_chart(
                        fig,
                        ax,
                        ylabel="Amount (₹)"
                    )

                    st.pyplot(fig)
                    plt.close(fig)

            with right:

                with st.container(border=True, key="rose_card_report_cat_table"):

                    st.subheader("Category Details")

                    st.dataframe(
                        summary,
                        use_container_width=True,
                        hide_index=True
                    )

        with st.container(border=True, key="rose_card_report_all_records"):

            st.subheader("All Expense Records")

            st.dataframe(
                expenses,
                use_container_width=True,
                hide_index=True,
                column_order=EXPENSE_TABLE_COLUMNS,
                column_config=EXPENSE_COLUMN_CONFIG
            )


# ==================================================
# IMPORT / EXPORT
# ==================================================

elif page == "Import / Export":

    st.title("Import & Export")
    st.caption("Download your records or import expenses from a CSV file.")

    with st.container(border=True, key="rose_card_export_csv"):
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

    with st.container(border=True, key="rose_card_import_csv"):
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
                    import_df.columns = [
                        str(column).strip().lower()
                        for column in import_df.columns
                    ]
                    required_columns = ["name", "amount", "category", "date"]

                    if not all(column in import_df.columns for column in required_columns):
                        st.error(
                            "CSV must contain: name, amount, category, date."
                        )
                    elif len(import_df) > MAX_IMPORT_ROWS:
                        st.error(
                            f"CSV can have at most {MAX_IMPORT_ROWS:,} rows."
                        )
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
                                        row["date"], errors="raise"
                                    ).date()
                                    rows.append(expense_row(
                                        row["name"],
                                        row["amount"],
                                        str(row["category"]).strip(),
                                        expense_date
                                    ))
                                except (ValueError, TypeError, OverflowError):
                                    skipped += 1

                            try:
                                if rows:
                                    add_expenses_bulk(rows)
                                st.session_state.last_import_hash = file_hash
                                st.success(
                                    f"Imported {len(rows)} expenses. "
                                    f"Skipped {skipped} invalid rows."
                                )
                                st.rerun()
                            except Exception:
                                st.error(
                                    "Import failed. Please try again."
                                )
                except Exception:
                    st.error(
                        "Could not read the CSV file. Check that it is a valid CSV."
                    )

    with st.container(border=True, key="rose_card_export_pdf"):
        st.subheader("Download PDF Report")

        if st.button("Generate PDF Report"):
            try:
                with st.spinner("Generating PDF report..."):
                    buffer = BytesIO()
                    document = SimpleDocTemplate(buffer, pagesize=A4)
                    styles = getSampleStyleSheet()
                    elements = [
                        Paragraph("Expense Tracker Report", styles["Title"]),
                        Spacer(1, 16)
                    ]

                    total = (
                        float(expenses["amount"].sum())
                        if not expenses.empty else 0
                    )
                    elements.append(Paragraph(
                        f"Generated: {datetime.now().strftime('%d-%m-%Y')}",
                        styles["Normal"]
                    ))
                    elements.append(Paragraph(
                        f"Total Spending: Rs. {total:,.2f}",
                        styles["Normal"]
                    ))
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
                    table.setStyle(TableStyle([
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(PINK)),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
                         [colors.white, colors.HexColor("#FFF8FA")]),
                        ("GRID", (0, 0), (-1, -1), 0.5,
                         colors.HexColor("#F0CEDD")),
                        ("PADDING", (0, 0), (-1, -1), 7),
                        ("VALIGN", (0, 0), (-1, -1), "MIDDLE")
                    ]))
                    elements.append(table)
                    document.build(elements)

                st.download_button(
                    "⬇️ Download PDF",
                    data=buffer.getvalue(),
                    file_name="expense_report.pdf",
                    mime="application/pdf",
                    use_container_width=True
                )
            except Exception:
                st.error("PDF generation failed. Please try again.")
