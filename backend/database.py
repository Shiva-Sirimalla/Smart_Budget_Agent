import os
import time
from datetime import datetime
from typing import Optional

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from models import (
    AIRecommendationORM,
    Base,
    BudgetGoalORM,
    TransactionORM,
    UserProfileORM,
)

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "budget_agent.db")
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

engine = create_engine(f"sqlite:///{DB_PATH}", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db():
    Base.metadata.create_all(bind=engine)
    with engine.connect() as conn:
        conn.execute(text("PRAGMA journal_mode=WAL"))
        conn.execute(text("PRAGMA synchronous=NORMAL"))
        conn.commit()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# --- User Profile CRUD ---


def get_or_create_user(db: Session, user_id: int = 1) -> UserProfileORM:
    user = db.query(UserProfileORM).filter(UserProfileORM.id == user_id).first()
    if not user:
        user = UserProfileORM(id=user_id, name="User", monthly_income=0, savings_goal=0)
        db.add(user)
        db.commit()
        db.refresh(user)
    return user


def update_user_profile(db: Session, user_id: int, **kwargs) -> UserProfileORM:
    user = get_or_create_user(db, user_id)
    for key, value in kwargs.items():
        if value is not None and hasattr(user, key):
            setattr(user, key, value)
    user.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(user)
    return user


# --- Transaction CRUD ---


def create_transaction(db: Session, user_id: int, data: dict) -> TransactionORM:
    txn = TransactionORM(
        user_id=user_id,
        description=data.get("description", ""),
        amount=data["amount"],
        category=data.get("category", "Other"),
        is_income=1 if data.get("is_income") else 0,
        date=data.get("date") or datetime.utcnow(),
    )
    db.add(txn)
    db.commit()
    db.refresh(txn)
    return txn


def get_transactions(db: Session, user_id: int, limit: Optional[int] = None) -> list[TransactionORM]:
    q = db.query(TransactionORM).filter(TransactionORM.user_id == user_id).order_by(
        TransactionORM.date.desc()
    )
    if limit:
        q = q.limit(limit)
    return q.all()


def count_transactions(db: Session, user_id: int) -> int:
    return db.query(TransactionORM).filter(TransactionORM.user_id == user_id).count()


def delete_transaction(db: Session, txn_id: int, user_id: int) -> bool:
    txn = (
        db.query(TransactionORM)
        .filter(TransactionORM.id == txn_id, TransactionORM.user_id == user_id)
        .first()
    )
    if txn:
        db.delete(txn)
        db.commit()
        return True
    return False


def bulk_create_transactions(db: Session, user_id: int, transactions: list[dict]) -> int:
    if not transactions:
        return 0

    chunk_size = 5000
    now = datetime.utcnow()

    def _build_mappings(rows: list[dict]) -> list[dict]:
        out = []
        for data in rows:
            date_val = data.get("date") or now
            if hasattr(date_val, "to_pydatetime"):
                date_val = date_val.to_pydatetime()
            out.append({
                "user_id": user_id,
                "description": str(data.get("description", ""))[:255],
                "amount": float(data["amount"]),
                "category": data.get("category", "Other"),
                "is_income": 1 if data.get("is_income") else 0,
                "date": date_val,
            })
        return out

    for attempt in range(3):
        try:
            total = 0
            for i in range(0, len(transactions), chunk_size):
                chunk = transactions[i : i + chunk_size]
                db.bulk_insert_mappings(TransactionORM, _build_mappings(chunk))
                total += len(chunk)
            db.commit()
            return total
        except Exception as e:
            db.rollback()
            if "locked" in str(e).lower() and attempt < 2:
                time.sleep(0.5 * (attempt + 1))
                continue
            raise


# --- Budget Goals CRUD ---


def set_budget_goal(db: Session, user_id: int, category: str, monthly_limit: float) -> BudgetGoalORM:
    goal = (
        db.query(BudgetGoalORM)
        .filter(BudgetGoalORM.user_id == user_id, BudgetGoalORM.category == category)
        .first()
    )
    if goal:
        goal.monthly_limit = monthly_limit
    else:
        goal = BudgetGoalORM(user_id=user_id, category=category, monthly_limit=monthly_limit)
        db.add(goal)
    db.commit()
    db.refresh(goal)
    return goal


def get_budget_goals(db: Session, user_id: int) -> list[BudgetGoalORM]:
    return db.query(BudgetGoalORM).filter(BudgetGoalORM.user_id == user_id).all()


# --- AI Recommendations CRUD ---


def save_recommendation(
    db: Session,
    user_id: int,
    content: str,
    recommendation_type: str = "general",
    health_score: int = 0,
) -> AIRecommendationORM:
    rec = AIRecommendationORM(
        user_id=user_id,
        content=content,
        recommendation_type=recommendation_type,
        health_score=health_score,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


def get_recommendation_history(db: Session, user_id: int, limit: int = 10) -> list[AIRecommendationORM]:
    return (
        db.query(AIRecommendationORM)
        .filter(AIRecommendationORM.user_id == user_id)
        .order_by(AIRecommendationORM.created_at.desc())
        .limit(limit)
        .all()
    )
