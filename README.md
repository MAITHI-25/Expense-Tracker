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
| **Git & GitHub** | Version control and source