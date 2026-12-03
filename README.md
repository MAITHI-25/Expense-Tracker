# 💰 Expense Tracker — Personal Finance Management App

A web-based expense tracking application built with Python and Streamlit to help users manage daily expenses, monitor monthly budgets, and understand their spending habits through interactive reports and visualizations.

🌐 **Live Demo:** [Open Expense Tracker](https://expense-tracker-iidkhcz7xwgzdqh7s8tm92.streamlit.app/)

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

## 📸 Screenshots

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

Use your own Supabase project credentials. Never commit this file to GitHub.

### 5. Run the application

```bash
python3 -m streamlit run app.py
```

The application will open in your browser.

## 🔐 Security

- Supabase credentials are stored separately from the source code.
- The secrets configuration file is excluded through `.gitignore`.
- User data is managed through Supabase.

## 🌱 Future Improvements

- Enhanced spending analytics.
- Recurring expense tracking.
- More detailed financial summaries.
- Improved mobile responsiveness.

## 👩‍💻 Author

**Maithili Dawoor**

Computer Science Engineering Student | AI & ML

GitHub: [@MAITHI-25](https://github.com/MAITHI-25)

---

⭐ If you find this project interesting, feel free to explore the repository and try the live application!
