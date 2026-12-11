# 💰 Expense Tracker — Personal Finance Management App

A web-based expense tracking application built with Python and Streamlit to help users manage daily expenses, monitor monthly budgets, and understand their spending habits through interactive reports and visualizations.

🌐 **Live Demo:** [Open Expense Tracker](https://expense-tracker-iidkhcz7xwgzdqh7s8tm92.streamlit.app/)

> The app is hosted on Streamlit's free tier and sleeps when it hasn't been used for a while. If you see a sleep screen, click **"Yes, get this app back up!"** and wait about 30 seconds.

📂 **GitHub Repository:** [Expense Tracker](https://github.com/MAITHI-25/Expense-Tracker)

---

## ✨ Features

- **User Authentication:** Sign up and log in securely using Supabase.
- **Expense Management:** Add, view, edit, and delete expense records.
- **Dashboard:** Get an overview of spending through visual summaries.
- **Search & Filter:** Find expenses using relevant filters.
- **Budget Management:** Set and monitor monthly spending budgets.
- **Data Visualization:** Explore monthly and category-wise spending charts.
- **Expense Reports:** Generate reports to understand spending patterns.
- **CSV Support:** Import and export expense data.
- **PDF Export:** Generate downloadable expense reports.
- **Cloud Database:** Store user expense and budget data using Supabase.

## 🛠️ Tech Stack

| Technology | Purpose |
|---|---|
| Python | Application logic |
| Streamlit | Web application interface |
| Supabase | Authentication and cloud database |
| Pandas | Data processing |
| Matplotlib | Data visualization |
| ReportLab | PDF report generation |
| Git & GitHub | Version control and source code management |
| Streamlit Community Cloud | Application deployment |

## 📸 Application Screenshots

### Dashboard
![Dashboard](screenshots/dashboard.png)

### Expense Management
![Expense Management](screenshots/expenses.png)

### Budget Management
![Budget Management](screenshots/budgets.png)

### Reports & Analytics
![Reports](screenshots/reports.png)

## 🚀 Run Locally

### 1. Clone the repository

```bash
git clone https://github.com/MAITHI-25/Expense-Tracker.git
cd Expense-Tracker
```

### 2. Create a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Supabase credentials

Create a file named `.streamlit/secrets.toml` and add:

```toml
SUPABASE_URL = "your-supabase-project-url"
SUPABASE_KEY = "your-supabase-publishable-or-anon-key"
```

Use your own Supabase project credentials. Never commit this file to GitHub, and never use the `service_role` key here.

### 5. Set up database security

In your Supabase project, open the **SQL Editor**, paste the contents of [`security.sql`](security.sql), and click **Run**. This turns on Row Level Security and adds the database rules described in the Security section below.

### 6. Run the application

```bash
python3 -m streamlit run app.py
```

The application will open in your browser.

## 🔐 Security

Security was designed in layers, so a mistake in one layer is caught by the next.

**Database (Supabase)**
- **Row Level Security** on the `expenses` and `budgets` tables: every query is checked against the logged-in user, so users can only read, add, edit or delete their own records.
- The owner of each row comes from the login token on the server, never from anything the browser sends, and a row can never be reassigned to another user.
- Logged-out visitors have no access to either table, and expense IDs and owners cannot be changed.
- Database constraints reject invalid data even if it bypasses the app: amounts must be positive and within limits, names 1–100 characters, categories from a fixed list, and valid dates and months.

**Login and sessions**
- Authentication through Supabase Auth.
- Each browser session gets its own database client, so one user's login can never be shared with another visitor.
- Repeated failed logins trigger a temporary lockout, on top of Supabase's own rate limits.
- Login errors don't reveal whether an email address has an account.
- Logging out clears the entire session.

**Credentials**
- Supabase credentials live in Streamlit Secrets and `.streamlit/secrets.toml`, which is excluded by `.gitignore`.
- The app uses only the public anon key, never the `service_role` key.

**Input and files**
- Every expense and budget is validated on the server before it reaches the database.
- CSV imports are limited in size and row count, validated row by row, and inserted in one batch; invalid rows are skipped and reported.
- CSV exports are protected against spreadsheet formula injection.
- Duplicate submissions and repeated imports of the same file are blocked.
- Error messages shown to users never expose internal details.

**Maintenance**
- Dependabot checks for dependency updates every week.

## 🌱 Future Improvements

- Enhanced spending analytics.
- Recurring expense tracking.
- More detailed financial summaries.
- Improved mobile responsiveness.
- Two-factor authentication (MFA).

## 👩‍💻 Author

**Maithili Dawoor**

Computer Science Engineering Student | AI & ML

GitHub: [@MAITHI-25](https://github.com/MAITHI-25)

---

⭐ If you find this project interesting, feel free to explore the repository and try the live application!
