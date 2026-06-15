"""Capture Streamlit UI screenshots with real demo data (no blank pages)."""
import os
import sqlite3
import time

import requests
from playwright.sync_api import sync_playwright

BASE = "http://localhost:8501"
API = "http://localhost:8000/api"
ROOT = os.path.dirname(os.path.dirname(__file__))
OUT = os.path.join(ROOT, "screenshots")
DB_PATH = os.path.join(ROOT, "data", "budget_agent.db")
SAMPLE_CSV = os.path.join(ROOT, "data", "basic_transactions.csv")

PAGES = [
    ("Dashboard", None),
    ("Transactions", "Add Transaction"),
    ("Transactions", "Upload CSV"),
    ("Budget Goals", None),
    ("AI Advisor", None),
    ("Chat Assistant", None),
    ("Reports", None),
]


def reset_database():
    """Clear transaction data for clean demo screenshots."""
    if not os.path.exists(DB_PATH):
        return
    try:
        conn = sqlite3.connect(DB_PATH, timeout=10)
        conn.execute("DELETE FROM transactions")
        conn.execute("DELETE FROM ai_recommendations")
        conn.execute("DELETE FROM budget_goals")
        conn.commit()
        conn.close()
        print("Cleared transactions and budgets.")
    except Exception as e:
        print(f"Clear warning: {e}")


def seed_demo_data():
    """Seed profile, budgets, and sample transactions."""
    requests.post(f"{API}/profile", json={
        "name": "Alex Johnson",
        "monthly_income": 5000,
        "savings_goal": 1000,
    }, timeout=15)

    budgets = [
        ("Food", 350), ("Transport", 200), ("Shopping", 250),
        ("Entertainment", 150), ("Bills", 1200), ("Healthcare", 200),
        ("Education", 100), ("Other", 100),
    ]
    for cat, limit in budgets:
        requests.post(f"{API}/budget-goals", json={"category": cat, "monthly_limit": limit}, timeout=10)

    if os.path.exists(SAMPLE_CSV):
        with open(SAMPLE_CSV, "rb") as f:
            r = requests.post(
                f"{API}/transactions/upload",
                files={"file": ("basic_transactions.csv", f.read(), "application/octet-stream")},
                timeout=60,
            )
            print("Transactions:", r.json())

    d = requests.get(f"{API}/dashboard", timeout=30).json()
    print(f"Dashboard: income=${d['total_income']}, expenses=${d['total_expenses']}, score={d['financial_health_score']}")


def wait_for_text_gone(page, text, timeout=45):
    for _ in range(timeout):
        if text not in page.content():
            return True
        time.sleep(1)
    return False


def wait_for_text(page, text, timeout=45):
    for _ in range(timeout):
        if text in page.content():
            return True
        time.sleep(1)
    return False


def wait_for_dashboard(page, timeout=45):
    """Wait until metric cards show dollar amounts."""
    for _ in range(timeout):
        content = page.content()
        if "Total Income" in content and "$" in content and "Financial Health" in content:
            if "Loading dashboard" not in content:
                return True
        time.sleep(1)
    return False


def click_button(page, name, timeout=10000):
    page.get_by_role("button", name=name).click(timeout=timeout)


def capture():
    os.makedirs(OUT, exist_ok=True)

    # Health check
    try:
        requests.get(f"{API}/health", timeout=5).raise_for_status()
    except Exception:
        print("ERROR: Backend not running on port 8000. Start it first.")
        return

    reset_database()
    # Re-init DB via first API call
    requests.get(f"{API}/health", timeout=10)
    seed_demo_data()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 950})
        page.goto(BASE, wait_until="domcontentloaded", timeout=60000)
        time.sleep(4)

        # Dashboard
        page.locator("label:has-text('Dashboard')").first.click(timeout=10000)
        wait_for_dashboard(page)
        time.sleep(4)
        page.screenshot(path=os.path.join(OUT, "dashboard.png"), full_page=True)
        print("Saved: dashboard.png")

        # Transactions - View All
        page.locator("label:has-text('Transactions')").first.click(timeout=10000)
        time.sleep(2)
        page.get_by_role("tab", name="View All").click(timeout=5000)
        time.sleep(3)
        page.screenshot(path=os.path.join(OUT, "transactions.png"), full_page=True)
        print("Saved: transactions.png")

        # Transactions - Upload CSV
        page.get_by_role("tab", name="Upload CSV").click(timeout=5000)
        time.sleep(2)
        page.screenshot(path=os.path.join(OUT, "transactions_upload.png"), full_page=True)
        print("Saved: transactions_upload.png")

        # Budget Goals
        page.locator("label:has-text('Budget Goals')").first.click(timeout=10000)
        time.sleep(4)
        page.screenshot(path=os.path.join(OUT, "budget_goals.png"), full_page=True)
        print("Saved: budget_goals.png")

        # AI Advisor — run analysis and wait for forecast chart
        page.locator("label:has-text('AI Advisor')").first.click(timeout=10000)
        time.sleep(2)
        click_button(page, "Run AI Analysis")
        wait_for_text(page, "Recommendations", timeout=60)
        wait_for_text_gone(page, "Loading forecast...", timeout=30)
        time.sleep(3)
        page.screenshot(path=os.path.join(OUT, "ai_advisor.png"), full_page=True)
        print("Saved: ai_advisor.png")

        # Chat Assistant — click suggestion and wait for AI reply
        page.locator("label:has-text('Chat Assistant')").first.click(timeout=10000)
        time.sleep(2)
        click_button(page, "Where am I overspending?")
        wait_for_text(page, "You're overspending", timeout=60)
        time.sleep(2)
        page.screenshot(path=os.path.join(OUT, "chat_assistant.png"), full_page=True)
        print("Saved: chat_assistant.png")

        # Reports — generate report and wait for metrics
        page.locator("label:has-text('Reports')").first.click(timeout=10000)
        time.sleep(2)
        click_button(page, "Generate Monthly Report")
        wait_for_text(page, "Report —", timeout=60)
        time.sleep(2)
        page.screenshot(path=os.path.join(OUT, "reports.png"), full_page=True)
        print("Saved: reports.png")

        browser.close()
    print(f"\nAll screenshots saved to: {OUT}")


if __name__ == "__main__":
    capture()
