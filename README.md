<div align="center">

# 💰 Expense Tracker

**A secure, cloud-backed personal finance app for tracking expenses, managing budgets and understanding spending habits.**

[![Live Demo](https://img.shields.io/badge/Live%20Demo-Open%20App-7A5AB5?style=for-the-badge&logo=streamlit&logoColor=white)](https://expense-tracker-iidkhcz7xwgzdqh7s8tm92.streamlit.app/)

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)
![Supabase](https://img.shields.io/badge/Supabase-3ECF8E?style=flat-square&logo=supabase&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-150458?style=flat-square&logo=pandas&logoColor=white)

</div>

---

## 📖 Overview

Expense Tracker is a web application built with **Python** and **Streamlit** that helps users log daily expenses, set monthly budgets and explore their spending through interactive charts and reports. It has a soft lilac interface with a landing page, and user accounts and data are stored in **Supabase**, with security enforced at the database level using Row Level Security.

> **Note on the live demo:** the app is hosted on Streamlit Community Cloud's free tier. A scheduled GitHub Actions workflow ([`keep_alive.yml`](.github/workflows/keep_alive.yml)) keeps it awake, so it should load right away. If you ever see a sleep screen, click **"Yes, get this app back up!"** and wait about 30 seconds.

## 📑 Table of Contents

- [Features](#-features)
- [Screenshots](#-screenshots)
- [Tech Stack](#%EF%B8%8F-tech-stack)
- [Project Structure](#-project-structure)
- [Getting Started](#-getting-started)
- [Security](#-security)
- [Deployment](#%EF%B8%8F-deployment)
- [Roadmap](#%EF%B8%8F-roadmap)
- [Author](#-author)

## ✨ Features

| | Feature | Description |
|---|---|---|
| 🌸 | **Lilac Interface** | Landing page with a lilac meadow header, feature cards and a matching colour theme |
| 🔐 | **User Authentication** | Sign up and log in securely using Supabase Auth |
| 🧾 | **Expense Management** | Add, view, edit and delete expense records |
| 📊 | **Dashboard** | Visual overview of spending at a glance |
| 🔎 | **Search & Filter** | Find expenses using relevant filters |
| 🎯 | **Budget Management** | Set and monitor monthly spending budgets |
| 📈 | **Data Visualization** | Monthly and category-wise spending charts |
| 📝 | **Expense Reports** | Reports that reveal spending patterns |
| 📥 | **CSV Import / Export** | Bring in existing data or take it out |
| 📄 | **PDF Export** | Downloadable expense reports |
| ☁️ | **Cloud Database** | Expense and budget data stored in Supabase |

## 📸 Screenshots

<table>
  <tr>
    <td align="center"><b>Landing & Login</b><br><img src="screenshots/login.png" alt="Landing page and login" width="100%"></td>
    <td align="center"><b>Dashboard</b><br><img src="screenshots/dashboard.png" alt="Dashboard" width="100%"></td>
  </tr>
  <tr>
    <td align="center"><b>Expense Management</b><br><img src="screenshots/expenses.png" alt="Expense Management" width="100%"></td>
    <td align="center"><b>Budget Management</b><br><img src="screenshots/budgets.png" alt="Budget Management" width="100%"></td>
  </tr>
  <tr>
    <td align="center" colspan="2"><b>Reports & Analytics</b><br><img src="screenshots/reports.png" alt="Reports and Analytics" width="60%"></td>
  </tr>
</table>

## 🛠️ Tech Stack

| Technology | Purpose |
|---|---|
| **Python** | Application logic |
| **Streamlit** | Web application interface |
| **Supabase** | Authentication and cloud database |
| **Pandas** | Data processing |
| **Matplotlib** | Data visualization |
| **ReportLab** | PDF report generation |
| **Git & GitHub** | Version control and source code management |
| **GitHub Actions** | Scheduled keep-alive workflow |
| **Streamlit Community Cloud** | Application deployment |

## 📂 Project Structure

```text
Expense-Tracker/
├── app.py               # Main Streamlit app: login, dashboard, expenses, budgets, reports
├── landing.py           # Lilac landing section shown above the login form
├── requirements.txt     # Python dependencies
├── security.sql         # Supabase Row Level Security and data rules
├── screenshots/         # Images used in this README
├── .streamlit/
│   └── config.toml      # Theme colours and server settings
└── .github/
    └── workflows/
        └── keep_alive.yml   # Keeps the free-tier app awake
```

## 🚀 Getting Started

### Prerequisites

- Python 3
- A free [Supabase](https://supabase.com) project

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

> ⚠️ Use your own Supabase project credentials. Never commit this file to GitHub, and never use the `service_role` key here.

### 5. Set up database security

In your Supabase project, open the **SQL Editor**, paste the contents of [`security.sql`](security.sql), and click **Run**. This turns on Row Level Security and adds the database rules described in the [Security](#-security) section below.

### 6. Run the application

```bash
python3 -m streamlit run app.py
```

The application will open in your browser.

## 🔐 Security

Security is designed in layers, so a mistake in one layer is caught by the next.

### Database (Supabase)

- **Row Level Security** on the `expenses` and `budgets` tables: every query is checked against the logged-in user, so users can only read, add, edit or delete their own records.
- The owner of each row comes from the login token on the server, never from anything the browser sends, and a row can never be reassigned to another user.
- Logged-out visitors have no access to either table, and expense IDs and owners cannot be changed.
- Database constraints reject invalid data even if it bypasses the app: amounts must be positive and within limits, names 1–100 characters, categories from a fixed list, and valid dates and months.

### Login and sessions

- Authentication through Supabase Auth.
- Each browser session gets its own database client, so one user's login can never be shared with another visitor.
- Repeated failed logins trigger a temporary lockout, on top of Supabase's own rate limits.
- Login errors don't reveal whether an email address has an account.
- Logging out clears the entire session.

### Credentials

- Supabase credentials live in Streamlit Secrets and `.streamlit/secrets.toml`, which is excluded by `.gitignore`.
- The app uses only the public anon key, never the `service_role` key.

### Input and files

- Every expense and budget is validated on the server before it reaches the database.
- CSV imports are limited in size and row count, validated row by row and inserted in one batch; invalid rows are skipped and reported.
- CSV exports are protected against spreadsheet formula injection.
- Duplicate submissions and repeated imports of the same file are blocked.
- Error messages shown to users never expose internal details.

### Maintenance

- Dependabot checks for dependency updates every week.

## ☁️ Deployment

The app is deployed on **Streamlit Community Cloud** and redeploys automatically whenever changes are pushed to the `main` branch.

To prevent the free-tier app from going to sleep, a GitHub Actions workflow runs every 8 hours, commits a small heartbeat file and triggers activity on the repository. The workflow lives at [`.github/workflows/keep_alive.yml`](.github/workflows/keep_alive.yml) and can also be started manually from the **Actions** tab.

## 🗺️ Roadmap

- [x] Lilac landing page and interface
- [ ] Enhanced spending analytics
- [ ] Recurring expense tracking
- [ ] More detailed financial summaries
- [ ] Improved mobile responsiveness
- [ ] Two-factor authentication (MFA)

## 👩‍💻 Author

**Maithili Dawoor**
Computer Science Engineering Student | AI & ML

[![GitHub](https://img.shields.io/badge/GitHub-MAITHI--25-181717?style=flat-square&logo=github&logoColor=white)](https://github.com/MAITHI-25)

---

<div align="center">

⭐ If you find this project interesting, feel free to star the repository and try the live app!

</div>