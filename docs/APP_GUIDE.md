# Smart Budget Agent — App Guide & UI Walkthrough

AI-powered personal finance assistant built with **FastAPI**, **Streamlit**, **Groq LLM**, and **SQLite**.

---

## How the App Works

```mermaid
flowchart LR
    User[User] --> UI[Streamlit Frontend]
    UI --> API[FastAPI Backend]
    API --> DB[(SQLite Database)]
    API --> AI[Groq LLM / Llama 3.3]
    API --> Pandas[Pandas Analysis]
    Pandas --> Charts[Plotly Charts]
    API --> PDF[PDF Reports]
```

1. **You interact** with the Streamlit dashboard in your browser.
2. **Streamlit calls** the FastAPI backend (`localhost:8000`) for all data.
3. **The backend** stores transactions, budgets, and AI history in SQLite.
4. **Pandas/NumPy** analyze spending patterns, detect overspending, and forecast budgets.
5. **Groq AI** (or rule-based fallback) generates personalized advice and chat responses.
6. **Plotly** renders interactive charts; **ReportLab** generates downloadable PDF reports.

---

## App Specialties

| Specialty | What It Does |
|-----------|--------------|
| **Financial Health Score** | 0–100 score based on income/expense ratio, savings rate, budget compliance |
| **Smart Alerts** | Warns on overspending, off-track savings goals, unusual expenses |
| **Auto CSV Import** | Upload bank statements; auto-detects columns and categorizes expenses |
| **AI Budget Advisor** | Groq-powered analysis with actionable recommendations |
| **AI Chat** | Ask natural questions like *"Where am I overspending?"* |
| **3-Month Forecast** | Projects future spending trends from your history |
| **PDF Reports** | One-click monthly financial report download |
| **8 Expense Categories** | Food, Transport, Shopping, Entertainment, Bills, Healthcare, Education, Other |

---

## UI Screenshots

### 1. Dashboard — Financial Overview

![Dashboard](../screenshots/dashboard.png)

**What you see:**
- **Total Income, Expenses, Remaining Balance, Savings Rate** — key metrics at a glance
- **Financial Health Score** — gauge chart (0–100) with color-coded status
- **Smart Alerts** — overspending warnings, savings goal alerts, unusual expenses
- **Pie Chart** — spending breakdown by category
- **Bar Chart** — monthly expense trends
- **Line Chart** — savings growth over time

**How it works:** The backend aggregates all transactions, compares them against your income and budget limits, and calculates your health score using income ratio, savings rate, and overspending penalties.

---

### 2. Transactions — Add, View & Upload

![Transactions](../screenshots/transactions.png)

**Upload CSV tab:**

![Upload CSV](../screenshots/transactions_upload.png)

**What you see:**
- **Add Transaction** — manually log income or expenses
- **View All** — list of all transactions with delete option
- **Upload CSV** — import bank statements (supports many column formats)

**How it works:** CSV upload uses keyword matching to auto-detect columns (`amount`, `debit`, `merchant`, etc.) and auto-categorizes expenses (e.g., "Starbucks" → Food, "Uber" → Transport).

---

### 3. Budget Goals — Income & Category Limits

![Budget Goals](../screenshots/budget_goals.png)

**What you see:**
- Set **monthly income** and **savings goal**
- Define **per-category spending limits** (Food, Transport, etc.)

**How it works:** When expenses exceed a category limit, the dashboard triggers overspending alerts and lowers your health score. The AI advisor uses these limits in its recommendations.

---

### 4. AI Advisor — Analysis & Forecasting

![AI Advisor](../screenshots/ai_advisor.png)

**What you see:**
- **Run AI Analysis** — personalized recommendations from Groq LLM
- **Overspending categories** — which budgets you're exceeding
- **Suggested savings target** — recommended monthly savings amount
- **3-Month Forecast** — projected expenses and savings chart

**How it works:** Your financial data is sent to Groq's Llama model with a structured prompt. If no API key is set, rule-based fallback advice is used instead.

---

### 5. Chat Assistant — Ask Anything

![Chat Assistant](../screenshots/chat_assistant.png)

**What you see:**
- Quick suggestion buttons for common questions
- Chat interface for free-form financial questions

**Example questions:**
- *"How can I save more money?"*
- *"Where am I overspending?"*
- *"Create a budget plan for next month."*
- *"Suggest ways to reach my savings goal."*

**How it works:** Each message includes your live financial context (income, expenses, categories, alerts) so the AI gives personalized answers.

---

### 6. Reports — Monthly Summary & PDF

![Reports](../screenshots/reports.png)

**What you see:**
- **Generate Monthly Report** — income, expenses, health score, top expenses, AI recommendations
- **Download PDF Report** — professional PDF for sharing or records

**How it works:** ReportLab builds a formatted PDF with summary tables, category breakdown, and AI recommendations.

---

## Data Flow Example

```
User uploads data.csv
    → FastAPI parses & categorizes rows
    → SQLite stores transactions
    → Pandas analyzes spending by category/month
    → Dashboard shows charts + health score
    → User asks "Where am I overspending?"
    → Groq AI responds with category-specific advice
```

---

## Tech Stack Summary

| Component | Technology |
|-----------|------------|
| Frontend | Streamlit + Plotly |
| Backend API | FastAPI + Uvicorn |
| Database | SQLite |
| AI | Groq API (Llama 3.3) |
| Data Analysis | Pandas, NumPy |
| PDF Reports | ReportLab |

---

## Quick Start

```powershell
# Terminal 1 — Backend
cd backend
..\venv\Scripts\uvicorn main:app --reload --port 8000

# Terminal 2 — Frontend
cd frontend
..\venv\Scripts\streamlit run app.py
```

Open **http://localhost:8501** in your browser.

---

## Portfolio Description

> Developed an AI-powered Smart Budget Agent using FastAPI, Streamlit, Groq LLM, and SQLite. Implemented expense tracking, spending analysis, AI financial recommendations, forecasting, PDF reporting, and interactive dashboards to help users manage personal finances efficiently.
