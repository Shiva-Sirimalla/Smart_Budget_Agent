import os
import time
from typing import Optional

import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st
from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
APP_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(os.path.dirname(APP_DIR), ".env"))

API_BASE = "http://localhost:8000/api"
REQUEST_TIMEOUT = 30
MAX_RETRIES = 3
CATEGORIES = ["Food", "Transport", "Shopping", "Entertainment", "Bills", "Healthcare", "Education", "Other"]

COLORS = {
    "primary": "#2E86AB",
    "success": "#28A745",
    "warning": "#FFC107",
    "danger": "#DC3545",
}

st.set_page_config(
    page_title="Smart Budget Agent",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    .main-header { font-size: 2.2rem; font-weight: 700; color: #2E86AB; }
    .sub-header { color: #6c757d; margin-bottom: 1.5rem; }
    div[data-testid="stMetric"] {
        background: #f8f9fa; padding: 1rem; border-radius: 8px;
        border-left: 4px solid #2E86AB;
    }
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# API helpers
# ---------------------------------------------------------------------------
def _request(method: str, endpoint: str, **kwargs) -> Optional[requests.Response]:
    url = f"{API_BASE}{endpoint}"
    kwargs.setdefault("timeout", REQUEST_TIMEOUT)
    for attempt in range(MAX_RETRIES):
        try:
            response = requests.request(method, url, **kwargs)
            response.raise_for_status()
            return response
        except requests.exceptions.ConnectionError:
            if attempt < MAX_RETRIES - 1:
                time.sleep(0.8 * (attempt + 1))
                continue
            st.session_state["backend_online"] = False
            return None
        except requests.exceptions.Timeout:
            if attempt < MAX_RETRIES - 1:
                time.sleep(1.0)
                continue
            st.error(f"Request timed out: {endpoint}")
            return None
        except Exception as e:
            st.error(f"API error: {e}")
            return None
    return None


def check_backend() -> bool:
    online = _request("GET", "/health") is not None
    st.session_state["backend_online"] = online
    return online


def api_get(endpoint: str, use_cache: bool = False, cache_key: Optional[str] = None):
    key = cache_key or endpoint
    if use_cache and key in st.session_state.get("api_cache", {}):
        return st.session_state["api_cache"][key]
    response = _request("GET", endpoint)
    if response is None:
        return None
    data = response.json()
    if use_cache:
        st.session_state.setdefault("api_cache", {})[key] = data
    st.session_state["backend_online"] = True
    return data


def api_post(endpoint: str, data: Optional[dict] = None):
    response = _request("POST", endpoint, json=data or {})
    return response.json() if response else None


def api_put(endpoint: str, data: dict):
    response = _request("PUT", endpoint, json=data)
    return response.json() if response else None


def api_delete(endpoint: str):
    response = _request("DELETE", endpoint)
    return response.json() if response else None


def upload_csv_file(file_bytes: bytes, filename: str) -> dict:
    """Upload CSV to backend. Returns parsed JSON or raises with error message."""
    files = {"file": (filename, file_bytes, "application/octet-stream")}
    size_mb = len(file_bytes) / 1024 / 1024
    timeout = max(300, int(len(file_bytes) / 1024 / 15))
    try:
        response = requests.post(
            f"{API_BASE}/transactions/upload",
            files=files,
            timeout=timeout,
        )
    except requests.exceptions.ConnectionError:
        return {"ok": False, "error": "Cannot connect to backend. Start the backend on port 8000."}
    except requests.exceptions.Timeout:
        return {"ok": False, "error": f"Upload timed out ({size_mb:.1f} MB file). Try splitting the CSV."}
    except Exception as e:
        return {"ok": False, "error": str(e)}

    if response.status_code == 200:
        return {"ok": True, **response.json()}

    try:
        detail = response.json().get("detail", response.text)
    except Exception:
        detail = response.text or f"HTTP {response.status_code}"
    return {"ok": False, "error": detail}


def preview_csv_file(file_bytes: bytes, filename: str) -> dict:
    files = {"file": (filename, file_bytes, "application/octet-stream")}
    try:
        response = requests.post(f"{API_BASE}/transactions/preview", files=files, timeout=120)
    except requests.exceptions.ConnectionError:
        return {"ok": False, "error": "Cannot connect to backend on port 8000."}
    except Exception as e:
        return {"ok": False, "error": str(e)}
    if response.status_code == 200:
        return {"ok": True, **response.json()}
    try:
        detail = response.json().get("detail", response.text)
    except Exception:
        detail = response.text
    return {"ok": False, "error": detail}


def render_csv_upload_tab():
    """CSV upload tab using a single form so file + button work together."""
    st.write("Upload a CSV with columns: **date**, **description**, **amount** (or debit/credit)")

    status = st.session_state.pop("csv_status", None)
    if status:
        text, ok = status
        if ok:
            st.success(text)
        else:
            st.error(text)

    preview = st.session_state.pop("csv_preview", None)
    if preview:
        st.info(
            f"Preview: columns = {', '.join(preview.get('columns', []))} | "
            f"valid rows = {preview.get('valid_rows', 0):,}"
        )

    sample = os.path.join(os.path.dirname(APP_DIR), "data", "sample_transactions.csv")
    if os.path.exists(sample):
        c1, c2 = st.columns(2)
        with c1:
            with open(sample, "rb") as f:
                st.download_button("Download Sample CSV", f, file_name="sample_transactions.csv",
                                   key="dl_sample")
        with c2:
            if st.button("Import Sample CSV", key="import_sample"):
                if not check_backend():
                    st.session_state["csv_status"] = ("Backend not running. Run start_app.bat", False)
                else:
                    with open(sample, "rb") as f:
                        result = upload_csv_file(f.read(), "sample_transactions.csv")
                    if result.get("ok"):
                        clear_api_cache()
                        st.session_state["csv_status"] = (result.get("message", "Done!"), True)
                    else:
                        st.session_state["csv_status"] = (result.get("error", "Failed"), False)
                st.rerun()

    st.divider()

    with st.form("csv_upload_form", clear_on_submit=False):
        uploaded = st.file_uploader("Choose your CSV file", type=["csv", "txt"])
        bc1, bc2 = st.columns(2)
        with bc1:
            do_import = st.form_submit_button("Import Transactions", type="primary", use_container_width=True)
        with bc2:
            do_preview = st.form_submit_button("Preview File", use_container_width=True)

    if do_import or do_preview:
        if uploaded is None:
            st.session_state["csv_status"] = ("Please select a CSV file first.", False)
            st.rerun()
        if not check_backend():
            st.session_state["csv_status"] = (
                "Backend not running. Double-click start_app.bat and wait 5 seconds.", False
            )
            st.rerun()

        file_bytes = uploaded.getvalue()
        fname = uploaded.name

        if do_preview:
            result = preview_csv_file(file_bytes, fname)
            if result.get("ok"):
                st.session_state["csv_preview"] = result
            else:
                st.session_state["csv_status"] = (result.get("error", "Preview failed"), False)
            st.rerun()

        if do_import:
            with st.spinner(f"Importing {fname} ({len(file_bytes)/1024/1024:.1f} MB)..."):
                result = upload_csv_file(file_bytes, fname)
            if result.get("ok"):
                clear_api_cache()
                st.session_state["csv_status"] = (result.get("message", "Import complete!"), True)
            else:
                st.session_state["csv_status"] = (result.get("error", "Import failed"), False)
            st.rerun()


def clear_api_cache():
    st.session_state.pop("api_cache", None)


def show_backend_warning():
    st.error(
        "Backend API is not running.\n\n"
        "Open a terminal and run:\n"
        "`cd backend`\n"
        "`..\\venv\\Scripts\\uvicorn main:app --reload --port 8000`",
        icon="⚠️",
    )
    if st.button("Retry Connection", key="retry_backend"):
        clear_api_cache()
        if check_backend():
            st.success("Connected!")
            st.rerun()


# ---------------------------------------------------------------------------
# Chart helpers
# ---------------------------------------------------------------------------
def plotly_chart(fig, key: str):
    fig.update_layout(autosize=True, margin=dict(l=20, r=20, t=50, b=20))
    st.plotly_chart(fig, use_container_width=True, key=key,
                    config={"displayModeBar": False, "responsive": True})


def render_metric_cards(data: dict):
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Income", f"${data['total_income']:,.2f}")
    c2.metric("Total Expenses", f"${data['total_expenses']:,.2f}")
    c3.metric("Remaining Balance", f"${data['remaining_balance']:,.2f}")
    c4.metric("Savings Rate", f"{data['savings_percentage']:.1f}%")


def render_health_score(score: int):
    if score >= 80:
        color, label = COLORS["success"], "Excellent"
    elif score >= 60:
        color, label = COLORS["primary"], "Good"
    elif score >= 40:
        color, label = COLORS["warning"], "Fair"
    else:
        color, label = COLORS["danger"], "Needs Attention"
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=score,
        title={"text": f"Financial Health<br><span style='font-size:0.8em'>{label}</span>"},
        gauge={"axis": {"range": [0, 100]}, "bar": {"color": color},
               "steps": [{"range": [0, 40], "color": "#FFCDD2"},
                         {"range": [40, 60], "color": "#FFF9C4"},
                         {"range": [60, 80], "color": "#C8E6C9"},
                         {"range": [80, 100], "color": "#A5D6A7"}]},
    ))
    fig.update_layout(height=280)
    plotly_chart(fig, key="health_gauge")


def render_pie_chart(category_breakdown: list):
    if not category_breakdown:
        st.info("No expense data yet. Add transactions or upload a CSV.")
        return
    fig = px.pie(values=[c["amount"] for c in category_breakdown],
                 names=[c["category"] for c in category_breakdown],
                 title="Spending by Category", color_discrete_sequence=px.colors.qualitative.Set2)
    fig.update_traces(textposition="inside", textinfo="percent+label")
    fig.update_layout(height=400)
    plotly_chart(fig, key="pie_chart")


def render_bar_chart(monthly_trends: list):
    if not monthly_trends:
        st.info("No monthly trend data yet.")
        return
    fig = px.bar(x=[m["month"] for m in monthly_trends], y=[m["expenses"] for m in monthly_trends],
                 title="Monthly Expenses", labels={"x": "Month", "y": "Expenses ($)"},
                 color_discrete_sequence=[COLORS["primary"]])
    fig.update_layout(height=350)
    plotly_chart(fig, key="bar_chart")


def render_savings_line_chart(data: dict, profile: dict):
    savings = data["remaining_balance"]
    goal = profile.get("savings_goal", 0)
    months = ["Month 1", "Month 2", "Month 3", "Current"]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=months, y=[savings * 0.5, savings * 0.75, savings * 0.9, savings],
                             mode="lines+markers", name="Savings Growth",
                             line=dict(color=COLORS["success"], width=3)))
    if goal > 0:
        fig.add_hline(y=goal, line_dash="dash", line_color=COLORS["warning"],
                      annotation_text=f"Goal: ${goal:,.0f}")
    fig.update_layout(title="Savings Growth Trend", height=350, yaxis_title="Amount ($)")
    plotly_chart(fig, key="savings_line")


def render_alerts(alerts: list):
    if not alerts:
        st.success("No alerts — your finances look good!")
        return
    for alert in alerts:
        sev = alert.get("severity", "low")
        msg = alert["message"]
        if sev == "high":
            st.error(f"🚨 {msg}")
        elif sev == "medium":
            st.warning(f"⚠️ {msg}")
        else:
            st.info(f"ℹ️ {msg}")


def render_forecast_chart(forecast_data: dict):
    if not forecast_data or not forecast_data.get("forecasts"):
        st.info("Not enough data for forecasting yet.")
        return
    fc = forecast_data["forecasts"]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=[f["month"] for f in fc], y=[f["projected_expenses"] for f in fc],
                         name="Projected Expenses", marker_color=COLORS["danger"]))
    fig.add_trace(go.Bar(x=[f["month"] for f in fc], y=[f["projected_savings"] for f in fc],
                         name="Projected Savings", marker_color=COLORS["success"]))
    fig.update_layout(title="3-Month Budget Forecast", barmode="group", height=400)
    plotly_chart(fig, key="forecast_chart")
    for insight in forecast_data.get("insights", []):
        st.caption(f"💡 {insight}")


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------
def page_dashboard():
    st.markdown('<p class="main-header">📊 Dashboard</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Your financial overview at a glance</p>', unsafe_allow_html=True)
    if not check_backend():
        show_backend_warning()
        return
    with st.spinner("Loading dashboard..."):
        data = api_get("/dashboard", use_cache=True, cache_key="dashboard")
        profile = api_get("/profile", use_cache=True, cache_key="profile")
    if not data:
        show_backend_warning()
        return
    render_metric_cards(data)
    st.divider()
    c1, c2 = st.columns([1, 2])
    with c1:
        render_health_score(data["financial_health_score"])
    with c2:
        render_alerts(data.get("alerts", []))
    st.divider()
    c1, c2 = st.columns(2)
    with c1:
        render_pie_chart(data.get("category_breakdown", []))
    with c2:
        render_bar_chart(data.get("monthly_trends", []))
    if profile:
        render_savings_line_chart(data, profile)


def page_transactions():
    st.markdown('<p class="main-header">Transactions</p>', unsafe_allow_html=True)
    backend_ok = check_backend()
    if not backend_ok:
        show_backend_warning()

    tab1, tab2, tab3 = st.tabs(["Add Transaction", "View All", "Upload CSV"])
    with tab1:
        if not backend_ok:
            st.warning("Start the backend to add transactions.")
        with st.form("add_txn"):
            desc = st.text_input("Description")
            amount = st.number_input("Amount ($)", min_value=0.01, value=10.0, step=0.01)
            category = st.selectbox("Category", CATEGORIES)
            is_income = st.checkbox("This is income")
            if st.form_submit_button("Add Transaction", type="primary"):
                if not backend_ok:
                    st.error("Backend not running.")
                else:
                    result = api_post("/transactions", {"description": desc, "amount": amount,
                                                         "category": category, "is_income": is_income})
                    if result:
                        clear_api_cache()
                        st.success(f"Added: {desc} — ${amount:.2f}")
                        st.rerun()
    with tab2:
        if backend_ok:
            total = api_get("/transactions/count")
            txns = api_get("/transactions?limit=100")
            if total and total.get("count", 0) > 100:
                st.caption(f"Showing latest 100 of {total['count']:,} transactions")
        else:
            txns = None
        if txns:
            for t in txns:
                c1, c2, c3 = st.columns([4, 2, 1])
                icon = "💵" if t["is_income"] else "💸"
                with c1:
                    st.write(f"{icon} **{t['description']}** — {t['category']}")
                with c2:
                    color = "green" if t["is_income"] else "red"
                    sign = "+" if t["is_income"] else "-"
                    st.markdown(f"<span style='color:{color}'>{sign}${t['amount']:.2f}</span>",
                                unsafe_allow_html=True)
                with c3:
                    if st.button("🗑️", key=f"del_{t['id']}"):
                        api_delete(f"/transactions/{t['id']}")
                        clear_api_cache()
                        st.rerun()
        else:
            st.info("No transactions yet. Add some or upload a CSV.")
    with tab3:
        render_csv_upload_tab()


def page_budget():
    st.markdown('<p class="main-header">🎯 Budget Goals</p>', unsafe_allow_html=True)
    if not check_backend():
        show_backend_warning()
        return
    with st.spinner("Loading profile..."):
        profile = api_get("/profile", use_cache=True, cache_key="profile")
    if profile:
        with st.form("profile_form"):
            st.subheader("Income & Savings")
            name = st.text_input("Name", value=profile.get("name", "User"))
            income = st.number_input("Monthly Income ($)", min_value=0.0, value=float(profile.get("monthly_income", 0)))
            savings_goal = st.number_input("Savings Goal ($)", min_value=0.0, value=float(profile.get("savings_goal", 0)))
            if st.form_submit_button("Save Profile", type="primary"):
                api_put("/profile", {"name": name, "monthly_income": income, "savings_goal": savings_goal})
                clear_api_cache()
                st.success("Profile updated!")
                st.rerun()
    st.divider()
    st.subheader("Category Budget Limits")
    with st.form("budget_form"):
        category = st.selectbox("Category", CATEGORIES)
        limit = st.number_input("Monthly Limit ($)", min_value=0.0, value=200.0)
        if st.form_submit_button("Set Budget Limit"):
            api_post("/budget-goals", {"category": category, "monthly_limit": limit})
            clear_api_cache()
            st.success(f"Budget set for {category}: ${limit:.2f}/month")
            st.rerun()
    goals = api_get("/budget-goals")
    if goals:
        st.subheader("Current Budget Limits")
        for g in goals:
            st.write(f"**{g['category']}**: ${g['monthly_limit']:,.2f}/month")


def page_ai_advisor():
    st.markdown('<p class="main-header">🤖 AI Budget Advisor</p>', unsafe_allow_html=True)
    if not check_backend():
        show_backend_warning()
        return
    if st.button("Run AI Analysis", type="primary"):
        with st.spinner("Analyzing your finances..."):
            analysis = api_get("/analysis")
        if analysis:
            st.subheader(f"Health Score: {analysis['health_score']}/100")
            st.write(analysis.get("summary", ""))
            st.subheader("Recommendations")
            for i, rec in enumerate(analysis.get("recommendations", []), 1):
                st.write(f"{i}. {rec}")
            if analysis.get("overspending"):
                st.subheader("Overspending Categories")
                for o in analysis["overspending"]:
                    st.warning(f"**{o['category']}**: ${o['spent']:.2f} spent (limit: ${o['limit']:.2f})")
            st.info(f"Suggested monthly savings target: **${analysis.get('savings_target', 0):,.2f}**")
    st.divider()
    st.subheader("3-Month Forecast")
    with st.spinner("Loading forecast..."):
        forecast = api_get("/forecast")
    if forecast:
        render_forecast_chart(forecast)


def page_chat():
    st.markdown('<p class="main-header">💬 AI Chat Assistant</p>', unsafe_allow_html=True)
    st.markdown("Ask me anything about your finances!")
    if not check_backend():
        show_backend_warning()
        return
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
    suggestions = ["How can I save more money?", "Where am I overspending?",
                   "Create a budget plan for next month.", "Suggest ways to reach my savings goal."]
    cols = st.columns(2)
    for i, s in enumerate(suggestions):
        with cols[i % 2]:
            if st.button(s, key=f"suggest_{i}"):
                st.session_state.pending_message = s
    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])
    prompt = st.chat_input("Ask about your finances...")
    if not prompt and "pending_message" in st.session_state:
        prompt = st.session_state.pop("pending_message")
    if prompt:
        st.session_state.chat_history.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.write(prompt)
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                response = api_post("/chat", {"message": prompt})
            if response:
                st.write(response["reply"])
                st.session_state.chat_history.append({"role": "assistant", "content": response["reply"]})


def page_reports():
    st.markdown('<p class="main-header">📄 Reports</p>', unsafe_allow_html=True)
    if not check_backend():
        show_backend_warning()
        return
    if st.button("Generate Monthly Report", type="primary"):
        report = api_get("/report/monthly")
        if report:
            st.subheader(f"Report — {report['period']}")
            s = report["summary"]
            c1, c2, c3 = st.columns(3)
            c1.metric("Income", f"${s['total_income']:,.2f}")
            c2.metric("Expenses", f"${s['total_expenses']:,.2f}")
            c3.metric("Health Score", f"{s['financial_health_score']}/100")
            if report.get("ai_summary"):
                st.write(report["ai_summary"])
            st.subheader("AI Recommendations")
            for rec in report.get("ai_recommendations", []):
                st.write(f"• {rec}")
            if report.get("top_expenses"):
                st.subheader("Top Expenses")
                for exp in report["top_expenses"]:
                    st.write(f"- {exp.get('description', 'N/A')}: ${exp.get('amount', 0):.2f}")
    st.divider()
    st.subheader("Download PDF Report")
    try:
        r = requests.get(f"{API_BASE}/report/pdf", timeout=30)
        if r.status_code == 200:
            st.download_button("📥 Download PDF Report", data=r.content,
                               file_name="budget_report.pdf", mime="application/pdf")
        else:
            st.warning("Could not generate PDF. Ensure the backend is running.")
    except Exception:
        st.warning("Backend not available for PDF generation.")


# ---------------------------------------------------------------------------
# Sidebar & routing
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("## 💰 Smart Budget Agent")
    st.caption("AI Personal Finance Assistant")
    st.divider()
    page = st.radio("Navigate",
                    ["Dashboard", "Transactions", "Budget Goals", "AI Advisor", "Chat Assistant", "Reports"],
                    label_visibility="collapsed")
    st.divider()
    if st.button("Refresh Data", key="refresh_data"):
        clear_api_cache()
        st.rerun()
    health = st.session_state.get("api_cache", {}).get("dashboard")
    if health is None and st.session_state.get("backend_online", True):
        health = api_get("/dashboard", use_cache=True, cache_key="dashboard")
    if health:
        st.metric("Health Score", f"{health.get('financial_health_score', 0)}/100")
    elif not st.session_state.get("backend_online", True):
        st.caption("⚠️ Backend offline")
    st.caption("Powered by Groq + Llama")

pages = {
    "Dashboard": page_dashboard,
    "Transactions": page_transactions,
    "Budget Goals": page_budget,
    "AI Advisor": page_ai_advisor,
    "Chat Assistant": page_chat,
    "Reports": page_reports,
}
pages[page]()
