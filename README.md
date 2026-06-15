# Smart Budget Agent – AI Personal Finance Assistant

An AI-powered personal finance application that helps users track expenses, analyze spending habits, and receive personalized budget recommendations.

## Features

- **Expense Tracking** — Log income and expenses across 8 categories (Food, Transport, Shopping, Entertainment, Bills, Healthcare, Education, Other)
- **Interactive Dashboard** — Total income, expenses, balance, savings rate, and financial health score (0–100)
- **AI Budget Advisor** — Groq LLM-powered spending analysis, overspending detection, and savings targets
- **Smart Alerts** — Budget overruns, savings goal warnings, unusual expense detection
- **Data Visualization** — Pie chart (categories), bar chart (monthly expenses), line chart (savings growth)
- **AI Chat Assistant** — Ask natural-language questions about your finances
- **CSV Import** — Upload bank statements with automatic expense categorization
- **Reports** — Monthly financial reports with PDF download
- **Forecasting** — 3-month budget projections

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python, FastAPI, SQLite |
| Frontend | Streamlit, Plotly |
| AI | Groq API + Llama 3.3 |
| Data | Pandas, NumPy |
| Reports | ReportLab (PDF) |

## Project Structure

```
smart-budget-agent/
├── backend/
│   ├── main.py           # FastAPI routes
│   ├── budget_agent.py   # AI logic, analysis, forecasting
│   ├── database.py       # SQLite CRUD operations
│   ├── models.py         # ORM & Pydantic schemas
│   └── requirements.txt
├── frontend/
│   └── app.py            # Streamlit app (all-in-one)
├── data/
│   ├── sample_transactions.csv
│   └── budget_agent.db   # (created on first run)
├── reports/              # Generated PDF reports
├── screenshots/          # UI screenshots
├── docs/                 # App guide & documentation
├── .env.example
├── requirements.txt
└── README.md
```

## Quick Start

### 1. Clone and install dependencies

```bash
cd Smart_Budget_Agent
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate

pip install -r requirements.txt
```

### 2. Configure environment

```bash
copy .env.example .env   # Windows
# cp .env.example .env   # macOS/Linux
```

Edit `.env` and add your [Groq API key](https://console.groq.com/):

```
GROQ_API_KEY=gsk_your_key_here
```

> The app works without a Groq key using rule-based fallbacks, but AI chat and recommendations are best with the API configured.

### 3. Start the app (easiest)

**Windows:** double-click `start_app.bat` or run:

```bash
start_app.bat
```

This starts the backend (port 8000) and Streamlit UI (port 8501) in separate windows.

### 4. Start manually (optional)

**Backend:**

```bash
cd backend
uvicorn main:app --reload --port 8000
```

API docs: http://localhost:8000/docs

**Frontend (new terminal):**

```bash
cd frontend
streamlit run app.py
```

Dashboard: http://localhost:8501

## UI Screenshots & App Guide

See **[docs/APP_GUIDE.md](docs/APP_GUIDE.md)** for a full walkthrough with screenshots of every page, architecture diagram, and how each feature works.

Screenshots live in `screenshots/` (dashboard, transactions, upload CSV, budget goals, AI advisor, chat, reports).

To regenerate: `python scripts/capture_screenshots.py` (app must be running).

## Usage Guide

1. **Set up profile** — Go to *Budget Goals* and enter your monthly income and savings target.
2. **Add transactions** — Manually add expenses or upload `data/sample_transactions.csv` from the *Transactions* page.
3. **Set category limits** — Define monthly spending limits per category in *Budget Goals*.
4. **View dashboard** — See metrics, charts, alerts, and your financial health score.
5. **Run AI analysis** — Visit *AI Advisor* for personalized recommendations and 3-month forecasts.
6. **Chat** — Ask questions like *"Where am I overspending?"* in the *Chat Assistant*.
7. **Download report** — Generate and download a PDF monthly report from *Reports*.

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/profile` | Get user profile |
| POST | `/api/profile` | Create/update profile |
| GET | `/api/transactions` | List transactions |
| POST | `/api/transactions` | Add transaction |
| POST | `/api/transactions/upload` | Upload CSV |
| GET | `/api/dashboard` | Dashboard summary |
| GET | `/api/analysis` | AI spending analysis |
| GET | `/api/forecast` | 3-month forecast |
| POST | `/api/chat` | AI chat assistant |
| GET | `/api/report/pdf` | Download PDF report |

## CSV Upload Format

Your CSV should include these columns (names are flexible):

```csv
date,description,amount
2025-01-05,Starbucks Coffee,5.50
2025-01-07,Walmart Grocery,87.32
```

Categories are assigned automatically based on description keywords.

## Resume Description

> Developed an AI-powered Smart Budget Agent using FastAPI, Streamlit, Groq LLM, and SQLite. Implemented expense tracking, spending analysis, AI financial recommendations, forecasting, PDF reporting, and interactive dashboards to help users manage personal finances efficiently.

## License

MIT
