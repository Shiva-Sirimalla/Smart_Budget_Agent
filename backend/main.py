import asyncio
import os
import sys
from datetime import datetime
from typing import Optional

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

sys.path.insert(0, os.path.dirname(__file__))
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env"))

from budget_agent import (
    analyze_spending,
    chat_with_advisor,
    decode_csv_bytes,
    forecast_budget,
    generate_ai_recommendations,
    generate_monthly_report,
    generate_pdf_report,
    inspect_csv,
    parse_csv_transactions,
)
from database import (
    bulk_create_transactions,
    create_transaction,
    delete_transaction,
    get_budget_goals,
    get_db,
    get_or_create_user,
    get_recommendation_history,
    get_transactions,
    count_transactions,
    init_db,
    save_recommendation,
    set_budget_goal,
    update_user_profile,
)
from models import (
    AIAnalysisResponse,
    BudgetGoalCreate,
    BudgetGoalResponse,
    ChatRequest,
    ChatResponse,
    DashboardSummary,
    ForecastResponse,
    TransactionCreate,
    TransactionResponse,
    UserProfileCreate,
    UserProfileResponse,
    UserProfileUpdate,
)

app = FastAPI(
    title="Smart Budget Agent API",
    description="AI-powered personal finance assistant",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DEFAULT_USER_ID = 1


@app.on_event("startup")
def startup():
    init_db()


def _get_analysis(db: Session, user_id: int = DEFAULT_USER_ID) -> dict:
    user = get_or_create_user(db, user_id)
    transactions = get_transactions(db, user_id)
    goals = get_budget_goals(db, user_id)
    return analyze_spending(transactions, user.monthly_income, user.savings_goal, goals)


# --- User Profile ---


@app.get("/api/profile", response_model=UserProfileResponse)
def get_profile(db: Session = Depends(get_db), user_id: int = DEFAULT_USER_ID):
    return get_or_create_user(db, user_id)


@app.post("/api/profile", response_model=UserProfileResponse)
def create_profile(data: UserProfileCreate, db: Session = Depends(get_db)):
    return update_user_profile(
        db, DEFAULT_USER_ID,
        name=data.name,
        monthly_income=data.monthly_income,
        savings_goal=data.savings_goal,
    )


@app.put("/api/profile", response_model=UserProfileResponse)
def update_profile(data: UserProfileUpdate, db: Session = Depends(get_db), user_id: int = DEFAULT_USER_ID):
    return update_user_profile(
        db, user_id,
        name=data.name,
        monthly_income=data.monthly_income,
        savings_goal=data.savings_goal,
    )


# --- Transactions ---


@app.get("/api/transactions", response_model=list[TransactionResponse])
def list_transactions(
    db: Session = Depends(get_db),
    user_id: int = DEFAULT_USER_ID,
    limit: int = 100,
):
    txns = get_transactions(db, user_id, limit)
    return [
        TransactionResponse(
            id=t.id, user_id=t.user_id, description=t.description,
            amount=t.amount, category=t.category,
            is_income=bool(t.is_income), date=t.date,
        )
        for t in txns
    ]


@app.get("/api/transactions/count")
def transaction_count(db: Session = Depends(get_db), user_id: int = DEFAULT_USER_ID):
    return {"count": count_transactions(db, user_id)}


@app.post("/api/transactions", response_model=TransactionResponse)
def add_transaction(
    data: TransactionCreate,
    db: Session = Depends(get_db),
    user_id: int = DEFAULT_USER_ID,
):
    txn = create_transaction(db, user_id, data.model_dump())
    return TransactionResponse(
        id=txn.id, user_id=txn.user_id, description=txn.description,
        amount=txn.amount, category=txn.category,
        is_income=bool(txn.is_income), date=txn.date,
    )


@app.delete("/api/transactions/{txn_id}")
def remove_transaction(txn_id: int, db: Session = Depends(get_db), user_id: int = DEFAULT_USER_ID):
    if not delete_transaction(db, txn_id, user_id):
        raise HTTPException(status_code=404, detail="Transaction not found")
    return {"message": "Deleted"}


@app.post("/api/transactions/preview")
async def preview_csv(file: UploadFile = File(...)):
    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    try:
        content = decode_csv_bytes(raw)
        info = await asyncio.to_thread(inspect_csv, content)
        transactions = await asyncio.to_thread(parse_csv_transactions, content)
        info["valid_rows"] = len(transactions)
        info["sample"] = transactions[:3]
        return info
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/transactions/upload")
async def upload_csv(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user_id: int = DEFAULT_USER_ID,
):
    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    try:
        content = decode_csv_bytes(raw)
        transactions = await asyncio.to_thread(parse_csv_transactions, content)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    try:
        count = bulk_create_transactions(db, user_id, transactions)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error while saving: {e}")
    return {"imported": count, "message": f"Successfully imported {count:,} transactions"}


# --- Budget Goals ---


@app.get("/api/budget-goals", response_model=list[BudgetGoalResponse])
def list_budget_goals(db: Session = Depends(get_db), user_id: int = DEFAULT_USER_ID):
    return get_budget_goals(db, user_id)


@app.post("/api/budget-goals", response_model=BudgetGoalResponse)
def create_budget_goal(
    data: BudgetGoalCreate,
    db: Session = Depends(get_db),
    user_id: int = DEFAULT_USER_ID,
):
    return set_budget_goal(db, user_id, data.category, data.monthly_limit)


# --- Dashboard & Analysis ---


@app.get("/api/dashboard", response_model=DashboardSummary)
def get_dashboard(db: Session = Depends(get_db), user_id: int = DEFAULT_USER_ID):
    return _get_analysis(db, user_id)


@app.get("/api/analysis", response_model=AIAnalysisResponse)
def get_ai_analysis(db: Session = Depends(get_db), user_id: int = DEFAULT_USER_ID):
    user = get_or_create_user(db, user_id)
    analysis = _get_analysis(db, user_id)
    result = generate_ai_recommendations(analysis, user.name)
    save_recommendation(
        db, user_id,
        content=result["summary"],
        recommendation_type="analysis",
        health_score=result["health_score"],
    )
    return result


@app.get("/api/forecast", response_model=ForecastResponse)
def get_forecast(db: Session = Depends(get_db), user_id: int = DEFAULT_USER_ID):
    transactions = get_transactions(db, user_id)
    return forecast_budget(transactions)


@app.get("/api/alerts")
def get_alerts(db: Session = Depends(get_db), user_id: int = DEFAULT_USER_ID):
    analysis = _get_analysis(db, user_id)
    return {"alerts": analysis["alerts"]}


# --- AI Chat ---


@app.post("/api/chat", response_model=ChatResponse)
def chat(data: ChatRequest, db: Session = Depends(get_db), user_id: int = DEFAULT_USER_ID):
    user = get_or_create_user(db, user_id)
    analysis = _get_analysis(db, user_id)
    reply = chat_with_advisor(data.message, analysis, user.name)
    save_recommendation(db, user_id, content=reply, recommendation_type="chat")
    return ChatResponse(reply=reply, health_score=analysis["financial_health_score"])


@app.get("/api/recommendations/history")
def recommendation_history(db: Session = Depends(get_db), user_id: int = DEFAULT_USER_ID):
    recs = get_recommendation_history(db, user_id)
    return [
        {
            "id": r.id,
            "type": r.recommendation_type,
            "content": r.content,
            "health_score": r.health_score,
            "created_at": r.created_at.isoformat(),
        }
        for r in recs
    ]


# --- Reports ---


@app.get("/api/report/monthly")
def monthly_report(db: Session = Depends(get_db), user_id: int = DEFAULT_USER_ID):
    user = get_or_create_user(db, user_id)
    transactions = get_transactions(db, user_id)
    analysis = _get_analysis(db, user_id)
    return generate_monthly_report(analysis, user.name, transactions)


@app.get("/api/report/pdf")
def download_pdf_report(db: Session = Depends(get_db), user_id: int = DEFAULT_USER_ID):
    user = get_or_create_user(db, user_id)
    transactions = get_transactions(db, user_id)
    analysis = _get_analysis(db, user_id)
    report = generate_monthly_report(analysis, user.name, transactions)

    reports_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "reports")
    filename = f"report_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.pdf"
    filepath = os.path.join(reports_dir, filename)
    generate_pdf_report(report, filepath)

    return FileResponse(filepath, media_type="application/pdf", filename=filename)


@app.get("/api/health")
def health_check():
    return {"status": "healthy", "service": "Smart Budget Agent API"}
