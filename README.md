# 💰 Smart Budget Agent

**An AI-powered personal finance assistant that tracks spending, forecasts budgets, and delivers actionable financial advice.**

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109%2B-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.30%2B-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

[Live Demo](#-screenshots) · [Quick Start](#-quick-start) · [API Docs](http://localhost:8000/docs) · [Full App Guide](docs/APP_GUIDE.md)

---

## ✨ Why Smart Budget Agent?

Managing money shouldn't mean wrestling with spreadsheets. **Smart Budget Agent** combines a clean dashboard, intelligent CSV import, and Groq-powered AI to give you a complete picture of your finances — income, expenses, savings goals, overspending alerts, and personalized recommendations — all in one place.

| What you get | How it helps |
|---|---|
| **Financial Health Score (0–100)** | One number that reflects income ratio, savings rate, and budget compliance |
| **Smart Alerts** | Flags overspending, unusual expenses, and savings goal gaps |
| **AI Advisor & Chat** | Ask *"Where am I overspending?"* and get context-aware answers |
| **CSV Bank Import** | Upload statements; columns and categories are detected automatically |
| **3-Month Forecast** | Project future spending from your transaction history |
| **PDF Reports** | Generate and download a professional monthly summary |

---

## 📸 Screenshots

### Dashboard — metrics, alerts & charts

![Dashboard](screenshots/dashboard.png)

### Transactions — view, add & import

![Transactions](screenshots/transactions.png)

![Upload CSV](screenshots/transactions_upload.png)

### AI Advisor — analysis & forecast

![AI Advisor](screenshots/ai_advisor.png)

### Chat Assistant — natural language Q&A

![Chat Assistant](screenshots/chat_assistant.png)

### Reports — monthly summary & PDF

![Reports](screenshots/reports.png)

> 📖 See [docs/APP_GUIDE.md](docs/APP_GUIDE.md) for a full page-by-page walkthrough.

---

## 🏗️ Architecture

```mermaid
flowchart LR
    User[👤 User] --> UI[Streamlit Frontend<br/>:8501]
    UI --> API[FastAPI Backend<br/>:8000]
    API --> DB[(SQLite)]
    API --> AI[Groq LLM<br/>Llama 3.3]
    API --> Pandas[Pandas / NumPy]
    Pandas --> Charts[Plotly Charts]
    API --> PDF[ReportLab PDF]
```

**Data flow:** Streamlit calls the REST API → FastAPI processes requests → SQLite stores data → Pandas analyzes patterns → Groq (or rule-based fallback) generates advice → Plotly renders charts in the browser.

---

## 🛠️ Tech Stack

| Layer | Technologies |
|-------|-------------|
| **Backend** | Python · FastAPI · SQLAlchemy · SQLite |
| **Frontend** | Streamlit · Plotly |
| **AI** | Groq API · Llama 3.3 70B |
| **Data** | Pandas · NumPy |
| **Reports** | ReportLab |
| **Automation** | Playwright (screenshot capture) |

---

## 📁 Project Structure

```
Smart_Budget_Agent/
├── backend/
│   ├── main.py              # FastAPI routes & middleware
│   ├── budget_agent.py      # AI logic, CSV parsing, forecasting, PDF
│   ├── database.py          # SQLite CRUD & bulk inserts
│   └── models.py            # ORM models & Pydantic schemas
├── frontend/
│   ├── app.py               # Streamlit UI (all pages)
│   └── .streamlit/config.toml
├── data/
│   ├── sample_transactions.csv
│   ├── basic_transactions.csv
│   ├── sample_bank_statement.csv
│   └── sample_debit_credit.csv
├── screenshots/             # UI screenshots for docs
├── scripts/
│   └── capture_screenshots.py
├── docs/
│   └── APP_GUIDE.md
├── reports/                 # Generated PDFs (gitignored)
├── start_app.bat            # One-click Windows launcher
├── requirements.txt
├── requirements-dev.txt
├── .env.example
└── README.md
```

---

## 🚀 Quick Start

### Prerequisites

- **Python 3.10+**
- **pip** and **venv**
- *(Optional)* [Groq API key](https://console.groq.com/) for enhanced AI responses

### 1. Clone the repository

```bash
git clone https://github.com/Shiva-Sirimalla/Smart_Budget_Agent.git
cd Smart_Budget_Agent
```

### 2. Create a virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment

```bash
# Windows
copy .env.example .env

# macOS / Linux
cp .env.example .env
```

Edit `.env`:

```env
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama-3.3-70b-versatile
API_BASE_URL=http://localhost:8000
```

> **Note:** The app runs without a Groq key using built-in rule-based fallbacks. AI chat and recommendations work best with the API configured.

### 5. Run the app

**Windows (recommended):**

```bash
start_app.bat
```

**Manual start (two terminals):**

```bash
# Terminal 1 — Backend
cd backend
uvicorn main:app --reload --port 8000

# Terminal 2 — Frontend
cd frontend
streamlit run app.py
```

| Service | URL |
|---------|-----|
| **Dashboard** | http://localhost:8501 |
| **API** | http://localhost:8000 |
| **Swagger Docs** | http://localhost:8000/docs |

---

## 📋 Usage Guide

1. **Set your profile** — Open **Budget Goals** → enter name, monthly income, and savings target.
2. **Import data** — Go to **Transactions → Upload CSV** and import `data/sample_transactions.csv`, or click **Import Sample CSV**.
3. **Set budget limits** — Define per-category monthly caps in **Budget Goals**.
4. **Review dashboard** — Check income, expenses, health score, charts, and alerts.
5. **Run AI analysis** — Visit **AI Advisor** → click **Run AI Analysis** for recommendations and a 3-month forecast.
6. **Ask questions** — Use **Chat Assistant** for natural-language queries like *"How can I save more?"*
7. **Download report** — Go to **Reports** → **Generate Monthly Report** → download the PDF.

---

## 📤 CSV Import

The parser auto-detects flexible column names and supports multiple bank formats.

**Standard format:**

```csv
date,description,amount
2025-01-05,Starbucks Coffee,5.50
2025-01-07,Walmart Grocery,87.32
```

**Also supported:**

- Separate `debit` / `credit` columns
- Headers like `merchant`, `transaction_date`, `value`
- Multiple encodings (UTF-8, Latin-1)
- Sample files in `data/` for testing

Categories are assigned automatically from description keywords (e.g. *Starbucks* → Food, *Uber* → Transport).

---

## 🔌 API Reference

Base URL: `http://localhost:8000/api`

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Health check |
| `GET` | `/profile` | Get user profile |
| `POST` | `/profile` | Create profile |
| `PUT` | `/profile` | Update profile |
| `GET` | `/transactions` | List transactions (`?limit=100`) |
| `GET` | `/transactions/count` | Total transaction count |
| `POST` | `/transactions` | Add a transaction |
| `DELETE` | `/transactions/{id}` | Delete a transaction |
| `POST` | `/transactions/preview` | Preview CSV before import |
| `POST` | `/transactions/upload` | Import CSV file |
| `GET` | `/budget-goals` | List category budgets |
| `POST` | `/budget-goals` | Set category budget limit |
| `GET` | `/dashboard` | Dashboard summary & metrics |
| `GET` | `/analysis` | AI spending analysis |
| `GET` | `/forecast` | 3-month budget forecast |
| `GET` | `/alerts` | Active financial alerts |
| `POST` | `/chat` | AI chat (`{"message": "..."}`) |
| `GET` | `/recommendations/history` | Past AI recommendations |
| `GET` | `/report/monthly` | Monthly report JSON |
| `GET` | `/report/pdf` | Download PDF report |

Interactive docs: **http://localhost:8000/docs**

---

## 🧪 Development

**Install dev dependencies (screenshot tooling):**

```bash
pip install -r requirements-dev.txt
playwright install chromium
```

**Regenerate UI screenshots** *(backend + Streamlit must be running):*

```bash
python scripts/capture_screenshots.py
```

---

## ❓ Troubleshooting

| Issue | Solution |
|-------|----------|
| Blank Streamlit pages | Ensure the backend is running on port 8000 before opening the UI |
| CSV upload fails | Check columns include date + amount (or debit/credit). Try `data/sample_transactions.csv` |
| Port already in use | Run `start_app.bat` (kills old processes) or stop services on 8000/8501 |
| Slow with many transactions | API defaults to `limit=100`; use pagination or filters |
| AI responses are generic | Add your `GROQ_API_KEY` to `.env` and restart the backend |

---

## 👤 Author

**Shiva Sirimalla**

- GitHub: [@Shiva-Sirimalla](https://github.com/Shiva-Sirimalla)
- Repository: [Smart_Budget_Agent](https://github.com/Shiva-Sirimalla/Smart_Budget_Agent)

**Project highlight:**

> Developed an AI-powered Smart Budget Agent using FastAPI, Streamlit, Groq LLM, and SQLite — featuring expense tracking, spending analysis, AI recommendations, 3-month forecasting, PDF reporting, and interactive dashboards.

---

## 📄 License

This project is licensed under the **MIT License** — see [LICENSE](LICENSE) for details.

---

<p align="center">
  <sub>Built with FastAPI · Streamlit · Groq · SQLite</sub>
</p>
