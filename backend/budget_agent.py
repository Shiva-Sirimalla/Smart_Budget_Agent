import json
import os
import re
from datetime import datetime
from typing import Optional

import numpy as np
import pandas as pd
from groq import Groq

from models import CATEGORIES, ExpenseCategory

# Keyword-based auto-categorization for CSV uploads
CATEGORY_KEYWORDS = {
    ExpenseCategory.FOOD.value: [
        "restaurant", "grocery", "food", "cafe", "coffee", "starbucks", "mcdonald",
        "pizza", "uber eats", "doordash", "grubhub", "dining", "supermarket", "walmart grocery",
    ],
    ExpenseCategory.TRANSPORT.value: [
        "uber", "lyft", "gas", "fuel", "parking", "transit", "metro", "bus", "taxi",
        "shell", "chevron", "exxon", "auto", "car wash",
    ],
    ExpenseCategory.SHOPPING.value: [
        "amazon", "target", "walmart", "mall", "clothing", "apparel", "nike", "best buy",
        "ebay", "shop", "store", "retail",
    ],
    ExpenseCategory.ENTERTAINMENT.value: [
        "netflix", "spotify", "hulu", "disney", "movie", "cinema", "game", "steam",
        "concert", "theater", "entertainment", "subscription",
    ],
    ExpenseCategory.BILLS.value: [
        "electric", "water", "internet", "phone", "utility", "rent", "mortgage",
        "insurance", "cable", "at&t", "verizon", "t-mobile", "bill",
    ],
    ExpenseCategory.HEALTHCARE.value: [
        "pharmacy", "doctor", "hospital", "medical", "dental", "health", "cvs", "walgreens",
        "clinic", "prescription",
    ],
    ExpenseCategory.EDUCATION.value: [
        "tuition", "school", "university", "college", "course", "udemy", "coursera",
        "books", "education", "training",
    ],
}


def auto_categorize(description: str) -> str:
    desc_lower = description.lower()
    for category, keywords in CATEGORY_KEYWORDS.items():
        for kw in keywords:
            if kw in desc_lower:
                return category
    return ExpenseCategory.OTHER.value


def vectorized_categorize(texts: pd.Series) -> pd.Series:
    result = pd.Series(ExpenseCategory.OTHER.value, index=texts.index, dtype=object)
    combined = texts.fillna("").astype(str).str.lower()
    for category, keywords in CATEGORY_KEYWORDS.items():
        pattern = "|".join(re.escape(kw) for kw in keywords)
        mask = combined.str.contains(pattern, regex=True, na=False)
        result.loc[mask & (result == ExpenseCategory.OTHER.value)] = category
    return result


def _parse_amount_series(series: pd.Series) -> pd.Series:
    cleaned = series.astype(str).str.replace(r"[$,\s]", "", regex=True)
    return pd.to_numeric(cleaned, errors="coerce").fillna(0).abs()


def transactions_to_dataframe(transactions: list) -> pd.DataFrame:
    if not transactions:
        return pd.DataFrame(columns=["date", "amount", "category", "description", "is_income"])
    rows = []
    for t in transactions:
        rows.append({
            "date": t.date if hasattr(t, "date") else t.get("date"),
            "amount": t.amount if hasattr(t, "amount") else t.get("amount"),
            "category": t.category if hasattr(t, "category") else t.get("category"),
            "description": t.description if hasattr(t, "description") else t.get("description", ""),
            "is_income": bool(t.is_income if hasattr(t, "is_income") else t.get("is_income", False)),
        })
    df = pd.DataFrame(rows)
    df["date"] = pd.to_datetime(df["date"])
    return df


def calculate_financial_health_score(
    monthly_income: float,
    total_expenses: float,
    savings_goal: float,
    actual_savings: float,
    overspending_count: int,
) -> int:
    score = 100.0

    if monthly_income > 0:
        expense_ratio = total_expenses / monthly_income
        if expense_ratio > 0.9:
            score -= 30
        elif expense_ratio > 0.75:
            score -= 15
        elif expense_ratio > 0.6:
            score -= 5

        savings_rate = actual_savings / monthly_income
        if savings_rate >= 0.2:
            score += 5
        elif savings_rate < 0.05:
            score -= 15

    if savings_goal > 0:
        goal_progress = actual_savings / savings_goal
        if goal_progress >= 1.0:
            score += 10
        elif goal_progress < 0.5:
            score -= 20
        elif goal_progress < 0.75:
            score -= 10

    score -= overspending_count * 8
    return max(0, min(100, int(round(score))))


def analyze_spending(
    transactions: list,
    monthly_income: float,
    savings_goal: float,
    budget_goals: list,
) -> dict:
    df = transactions_to_dataframe(transactions)
    expenses = df[~df["is_income"]] if not df.empty else df
    income_txns = df[df["is_income"]] if not df.empty else df

    total_income = monthly_income + (income_txns["amount"].sum() if not income_txns.empty else 0)
    total_expenses = expenses["amount"].sum() if not expenses.empty else 0
    remaining = total_income - total_expenses
    savings_pct = (remaining / total_income * 100) if total_income > 0 else 0

    category_breakdown = []
    if not expenses.empty:
        cat_sums = expenses.groupby("category")["amount"].sum().reset_index()
        for _, row in cat_sums.iterrows():
            category_breakdown.append({
                "category": row["category"],
                "amount": round(float(row["amount"]), 2),
                "percentage": round(float(row["amount"] / total_expenses * 100), 1) if total_expenses > 0 else 0,
            })

    goal_map = {g.category: g.monthly_limit for g in budget_goals} if budget_goals else {}
    overspending = []
    alerts = []

    for item in category_breakdown:
        cat = item["category"]
        spent = item["amount"]
        limit = goal_map.get(cat)
        if limit and limit > 0 and spent > limit:
            overspend_amt = spent - limit
            overspending.append({
                "category": cat,
                "spent": spent,
                "limit": limit,
                "overspend": round(overspend_amt, 2),
            })
            alerts.append({
                "type": "overspending",
                "severity": "high",
                "message": f"{cat}: spent ${spent:.2f}, over budget by ${overspend_amt:.2f}",
            })

    if savings_goal > 0 and remaining < savings_goal:
        alerts.append({
            "type": "savings_goal",
            "severity": "medium",
            "message": f"Savings goal off track: ${remaining:.2f} saved vs ${savings_goal:.2f} target",
        })

    # Detect unusual expenses (2x category average)
    if not expenses.empty:
        cat_avg = expenses.groupby("category")["amount"].mean()
        for _, row in expenses.iterrows():
            avg = cat_avg.get(row["category"], 0)
            if avg > 0 and row["amount"] > avg * 2.5 and row["amount"] > 50:
                alerts.append({
                    "type": "unusual_expense",
                    "severity": "low",
                    "message": f"Unusual {row['category']} expense: ${row['amount']:.2f} - {row['description']}",
                })

    monthly_trends = []
    if not expenses.empty:
        expenses = expenses.copy()
        expenses["month"] = expenses["date"].dt.to_period("M").astype(str)
        monthly = expenses.groupby("month")["amount"].sum().reset_index()
        for _, row in monthly.iterrows():
            monthly_trends.append({"month": row["month"], "expenses": round(float(row["amount"]), 2)})

    health_score = calculate_financial_health_score(
        total_income, total_expenses, savings_goal, remaining, len(overspending)
    )

    suggested_savings = max(savings_goal, total_income * 0.2) if total_income > 0 else savings_goal

    return {
        "total_income": round(total_income, 2),
        "total_expenses": round(total_expenses, 2),
        "remaining_balance": round(remaining, 2),
        "savings_percentage": round(savings_pct, 1),
        "financial_health_score": health_score,
        "monthly_trends": monthly_trends,
        "category_breakdown": category_breakdown,
        "alerts": alerts[:10],
        "overspending_categories": overspending,
        "suggested_savings_target": round(suggested_savings, 2),
    }


def forecast_budget(transactions: list, months_ahead: int = 3) -> dict:
    df = transactions_to_dataframe(transactions)
    expenses = df[~df["is_income"]] if not df.empty else df

    forecasts = []
    insights = []

    if expenses.empty or len(expenses) < 2:
        for i in range(1, months_ahead + 1):
            forecasts.append({
                "month": f"Month +{i}",
                "projected_expenses": 0,
                "projected_savings": 0,
            })
        insights.append("Not enough transaction history for accurate forecasting.")
        return {"forecasts": forecasts, "insights": insights}

    expenses = expenses.copy()
    expenses["month"] = expenses["date"].dt.to_period("M")
    monthly_totals = expenses.groupby("month")["amount"].sum()

    if len(monthly_totals) >= 2:
        amounts = monthly_totals.values
        avg = np.mean(amounts)
        trend = (amounts[-1] - amounts[0]) / len(amounts) if len(amounts) > 1 else 0

        for i in range(1, months_ahead + 1):
            projected = max(0, avg + trend * i)
            forecasts.append({
                "month": f"Month +{i}",
                "projected_expenses": round(float(projected), 2),
                "projected_savings": round(float(max(0, avg * 0.2)), 2),
            })

        if trend > 0:
            insights.append(f"Spending is trending upward by ~${abs(trend):.2f}/month.")
        elif trend < 0:
            insights.append(f"Spending is trending downward by ~${abs(trend):.2f}/month.")
        else:
            insights.append("Spending has been relatively stable.")

        top_cat = expenses.groupby("category")["amount"].sum().idxmax()
        insights.append(f"Highest spending category: {top_cat}.")
    else:
        avg = monthly_totals.mean()
        for i in range(1, months_ahead + 1):
            forecasts.append({
                "month": f"Month +{i}",
                "projected_expenses": round(float(avg), 2),
                "projected_savings": round(float(avg * 0.15), 2),
            })
        insights.append("Limited data — forecast based on current month average.")

    return {"forecasts": forecasts, "insights": insights}


def inspect_csv(content: str) -> dict:
    """Return column info and row estimate without full import."""
    from io import StringIO

    buf = StringIO(content)
    try:
        df = pd.read_csv(buf, nrows=5, on_bad_lines="skip")
    except Exception:
        buf.seek(0)
        df = pd.read_csv(buf, nrows=5, on_bad_lines="skip", sep="\t")
    cols = [str(c).strip() for c in df.columns.tolist()]
    return {"columns": cols, "preview_rows": len(df)}


def parse_csv_transactions(csv_content: str) -> list[dict]:
    from io import StringIO

    buf = StringIO(csv_content)
    df = None
    for kwargs in (
        {"on_bad_lines": "skip"},
        {"on_bad_lines": "skip", "sep": "\t"},
        {"on_bad_lines": "skip", "sep": ";"},
        {"on_bad_lines": "skip", "sep": None, "engine": "python"},
    ):
        try:
            buf.seek(0)
            df = pd.read_csv(buf, **kwargs)
            if df is not None and not df.empty and len(df.columns) > 1:
                break
        except Exception:
            continue

    if df is None or df.empty:
        raise ValueError("CSV file is empty or could not be parsed. Save as comma-separated .csv")

    df.columns = [str(c).strip().lower().replace("_", " ") for c in df.columns]

    def find_col(exact: tuple[str, ...], keywords: tuple[str, ...]) -> str | None:
        for c in df.columns:
            if c in exact:
                return c
        for c in df.columns:
            if any(kw in c for kw in keywords):
                return c
        return None

    date_col = find_col(
        ("date", "transaction date", "txn date", "posting date", "trans date", "time"),
        ("date", "time", "posted"),
    )
    amount_col = find_col(
        ("amount", "value", "debit", "expense", "amt", "cost", "price", "withdrawal", "spending"),
        ("amount", "amt", "value", "debit", "expense", "withdrawal", "spending", "cost"),
    )
    credit_col = find_col(("credit", "deposit", "income"), ("credit", "deposit", "income"))
    desc_col = find_col(
        ("description", "desc", "memo", "narration", "details", "merchant", "payee", "name", "note"),
        ("description", "desc", "memo", "merchant", "payee", "narration", "detail", "name", "note"),
    )
    category_col = find_col(("category", "type", "class"), ("category", "type"))

    if not amount_col and not (credit_col or find_col(("debit",), ("debit",))):
        raise ValueError(
            f"Could not find an amount column. Found columns: {', '.join(df.columns)}. "
            "Expected something like: date, description, amount (or debit/credit)."
        )

    debit_col = amount_col if amount_col and "debit" in amount_col else find_col(("debit",), ("debit",))

    amounts = pd.Series(0.0, index=df.index)
    is_income = pd.Series(False, index=df.index)

    if debit_col:
        debit_vals = _parse_amount_series(df[debit_col])
        amounts = amounts.where(debit_vals <= 0, debit_vals)

    if credit_col:
        credit_vals = _parse_amount_series(df[credit_col])
        credit_mask = (amounts == 0) & (credit_vals > 0)
        amounts = amounts.where(~credit_mask, credit_vals)
        is_income = is_income | credit_mask

    if amount_col:
        amt_vals = _parse_amount_series(df[amount_col])
        amt_mask = amounts == 0
        amounts = amounts.where(~amt_mask, amt_vals)

    valid = amounts > 0
    if not valid.any():
        raise ValueError(
            f"No valid transactions found. Check that amount values are numeric. "
            f"Columns detected: {', '.join(df.columns)}"
        )

    df = df.loc[valid]
    amounts = amounts.loc[valid].round(2)
    is_income = is_income.loc[valid]

    if desc_col:
        descriptions = df[desc_col].fillna("Imported transaction").astype(str).str.strip().str[:255]
    else:
        descriptions = pd.Series("Imported transaction", index=df.index)

    if category_col:
        cat_vals = df[category_col].fillna("").astype(str).str.strip()
        categories = vectorized_categorize(descriptions + " " + cat_vals)
        known = cat_vals.isin(CATEGORIES)
        categories = categories.where(~known, cat_vals)
    else:
        categories = vectorized_categorize(descriptions)

    if date_col:
        raw_dates = df[date_col]
        if date_col == "time":
            numeric = pd.to_numeric(raw_dates, errors="coerce")
            unix_mask = numeric > 1e9
            dates = pd.to_datetime(raw_dates, errors="coerce")
            if unix_mask.any():
                dates.loc[unix_mask] = pd.to_datetime(numeric[unix_mask], unit="s", errors="coerce")
        else:
            dates = pd.to_datetime(raw_dates, errors="coerce")
        dates = dates.fillna(pd.Timestamp.utcnow())
    else:
        dates = pd.Series(pd.Timestamp.utcnow(), index=df.index)

    records = pd.DataFrame({
        "description": descriptions.values,
        "amount": amounts.values,
        "category": categories.values,
        "is_income": is_income.values,
        "date": [d.to_pydatetime() if hasattr(d, "to_pydatetime") else d for d in dates],
    })
    return records.to_dict("records")


def decode_csv_bytes(raw: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "latin-1", "cp1252"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise ValueError("Could not decode CSV file. Try saving it as UTF-8.")


def _get_groq_client() -> Optional[Groq]:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return None
    return Groq(api_key=api_key)


def _build_financial_context(analysis: dict, user_name: str) -> str:
    return json.dumps({
        "user": user_name,
        "total_income": analysis["total_income"],
        "total_expenses": analysis["total_expenses"],
        "remaining_balance": analysis["remaining_balance"],
        "savings_percentage": analysis["savings_percentage"],
        "health_score": analysis["financial_health_score"],
        "category_breakdown": analysis["category_breakdown"],
        "overspending": analysis["overspending_categories"],
        "alerts": analysis["alerts"],
        "suggested_savings_target": analysis.get("suggested_savings_target", 0),
    }, indent=2)


def generate_ai_recommendations(analysis: dict, user_name: str = "User") -> dict:
    context = _build_financial_context(analysis, user_name)
    health_score = analysis["financial_health_score"]

    client = _get_groq_client()
    if client:
        try:
            model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a personal finance advisor. Analyze the user's financial data "
                            "and provide 4-6 actionable recommendations. Be specific with dollar amounts. "
                            "Format as a JSON object with keys: summary (string), recommendations (list of strings)."
                        ),
                    },
                    {"role": "user", "content": f"Financial data:\n{context}"},
                ],
                temperature=0.4,
                max_tokens=800,
            )
            text = response.choices[0].message.content
            match = re.search(r"\{.*\}", text, re.DOTALL)
            if match:
                parsed = json.loads(match.group())
                return {
                    "health_score": health_score,
                    "recommendations": parsed.get("recommendations", []),
                    "overspending": analysis["overspending_categories"],
                    "savings_target": analysis.get("suggested_savings_target", 0),
                    "summary": parsed.get("summary", ""),
                }
        except Exception:
            pass

    # Rule-based fallback when Groq is unavailable
    recs = []
    if analysis["savings_percentage"] < 20:
        recs.append(f"Try to save at least 20% of income (${analysis['total_income'] * 0.2:.2f}/month).")
    for item in analysis["overspending_categories"]:
        recs.append(f"Reduce {item['category']} spending by ${item['overspend']:.2f} to stay within budget.")
    if not analysis["overspending_categories"]:
        recs.append("Your category spending is within budget limits. Keep it up!")
    if analysis["remaining_balance"] < 0:
        recs.append("You're spending more than you earn. Review non-essential expenses immediately.")
    recs.append(f"Set a monthly savings target of ${analysis.get('suggested_savings_target', 0):.2f}.")

    return {
        "health_score": health_score,
        "recommendations": recs,
        "overspending": analysis["overspending_categories"],
        "savings_target": analysis.get("suggested_savings_target", 0),
        "summary": f"Financial health score: {health_score}/100. Review the recommendations below.",
    }


def chat_with_advisor(message: str, analysis: dict, user_name: str = "User") -> str:
    context = _build_financial_context(analysis, user_name)
    client = _get_groq_client()

    if client:
        try:
            model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a friendly personal finance AI assistant. Answer based on the "
                            "user's actual financial data. Be concise, practical, and encouraging. "
                            "Use specific numbers from their data."
                        ),
                    },
                    {"role": "user", "content": f"My financial data:\n{context}\n\nQuestion: {message}"},
                ],
                temperature=0.5,
                max_tokens=600,
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"AI service error: {e}. Here's a basic tip: review your top spending categories and set limits."

    return _rule_based_chat(message, analysis)


def _rule_based_chat(message: str, analysis: dict) -> str:
    msg = message.lower()
    if "save" in msg or "saving" in msg:
        return (
            f"You're currently saving {analysis['savings_percentage']:.1f}% of your income "
            f"(${analysis['remaining_balance']:.2f}/month). "
            f"Aim for ${analysis.get('suggested_savings_target', 0):.2f}/month. "
            "Cut discretionary spending in your top categories first."
        )
    if "overspend" in msg or "where" in msg:
        if analysis["overspending_categories"]:
            cats = ", ".join(f"{o['category']} (${o['overspend']:.2f} over)" for o in analysis["overspending_categories"])
            return f"You're overspending in: {cats}. Focus on reducing these categories first."
        top = max(analysis["category_breakdown"], key=lambda x: x["amount"]) if analysis["category_breakdown"] else None
        if top:
            return f"No budget overruns detected. Your highest spending is {top['category']} at ${top['amount']:.2f}."
        return "No spending data available yet. Add some transactions to get personalized advice."
    if "budget plan" in msg or "next month" in msg:
        return (
            f"For next month: income ${analysis['total_income']:.2f}, "
            f"target expenses below ${analysis['total_income'] - analysis.get('suggested_savings_target', 0):.2f}, "
            f"and save ${analysis.get('suggested_savings_target', 0):.2f}."
        )
    if "savings goal" in msg or "goal" in msg:
        return (
            f"Current savings: ${analysis['remaining_balance']:.2f}. "
            f"Suggested target: ${analysis.get('suggested_savings_target', 0):.2f}/month. "
            f"Health score: {analysis['financial_health_score']}/100."
        )
    return (
        f"Your financial health score is {analysis['financial_health_score']}/100. "
        f"Income: ${analysis['total_income']:.2f}, Expenses: ${analysis['total_expenses']:.2f}, "
        f"Balance: ${analysis['remaining_balance']:.2f}. Ask me about saving, overspending, or budget planning!"
    )


def generate_monthly_report(analysis: dict, user_name: str, transactions: list) -> dict:
    df = transactions_to_dataframe(transactions)
    expenses = df[~df["is_income"]] if not df.empty else df

    report = {
        "generated_at": datetime.utcnow().isoformat(),
        "user": user_name,
        "period": datetime.utcnow().strftime("%B %Y"),
        "summary": analysis,
        "top_expenses": [],
        "transaction_count": len(expenses),
    }

    if not expenses.empty:
        top = expenses.nlargest(5, "amount")[["description", "amount", "category", "date"]]
        report["top_expenses"] = top.to_dict(orient="records")

    ai = generate_ai_recommendations(analysis, user_name)
    report["ai_recommendations"] = ai["recommendations"]
    report["ai_summary"] = ai["summary"]

    return report


def generate_pdf_report(report: dict, output_path: str) -> str:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import inch
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    doc = SimpleDocTemplate(output_path, pagesize=letter)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("Title", parent=styles["Heading1"], fontSize=18, spaceAfter=12)
    elements = []

    elements.append(Paragraph("Smart Budget Agent - Monthly Financial Report", title_style))
    elements.append(Paragraph(f"User: {report['user']} | Period: {report['period']}", styles["Normal"]))
    elements.append(Spacer(1, 0.3 * inch))

    s = report["summary"]
    summary_data = [
        ["Metric", "Value"],
        ["Total Income", f"${s['total_income']:,.2f}"],
        ["Total Expenses", f"${s['total_expenses']:,.2f}"],
        ["Remaining Balance", f"${s['remaining_balance']:,.2f}"],
        ["Savings %", f"{s['savings_percentage']:.1f}%"],
        ["Health Score", f"{s['financial_health_score']}/100"],
    ]
    t = Table(summary_data, colWidths=[3 * inch, 2.5 * inch])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2E86AB")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F0F4F8")]),
    ]))
    elements.append(t)
    elements.append(Spacer(1, 0.3 * inch))

    if s.get("category_breakdown"):
        elements.append(Paragraph("Spending by Category", styles["Heading2"]))
        cat_data = [["Category", "Amount", "%"]]
        for c in s["category_breakdown"]:
            cat_data.append([c["category"], f"${c['amount']:,.2f}", f"{c['percentage']:.1f}%"])
        ct = Table(cat_data, colWidths=[2 * inch, 2 * inch, 1.5 * inch])
        ct.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2E86AB")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        elements.append(ct)
        elements.append(Spacer(1, 0.3 * inch))

    elements.append(Paragraph("AI Recommendations", styles["Heading2"]))
    for rec in report.get("ai_recommendations", []):
        elements.append(Paragraph(f"• {rec}", styles["Normal"]))
        elements.append(Spacer(1, 0.1 * inch))

    doc.build(elements)
    return output_path
