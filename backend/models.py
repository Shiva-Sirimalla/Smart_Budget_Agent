from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field
from sqlalchemy import (
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class ExpenseCategory(str, Enum):
    FOOD = "Food"
    TRANSPORT = "Transport"
    SHOPPING = "Shopping"
    ENTERTAINMENT = "Entertainment"
    BILLS = "Bills"
    HEALTHCARE = "Healthcare"
    EDUCATION = "Education"
    OTHER = "Other"


CATEGORIES = [c.value for c in ExpenseCategory]


# --- SQLAlchemy ORM Models ---


class UserProfileORM(Base):
    __tablename__ = "user_profiles"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), default="User")
    monthly_income = Column(Float, default=0.0)
    savings_goal = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    transactions = relationship("TransactionORM", back_populates="user", cascade="all, delete-orphan")
    budget_goals = relationship("BudgetGoalORM", back_populates="user", cascade="all, delete-orphan")
    recommendations = relationship(
        "AIRecommendationORM", back_populates="user", cascade="all, delete-orphan"
    )


class TransactionORM(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("user_profiles.id"), nullable=False)
    date = Column(DateTime, default=datetime.utcnow)
    description = Column(String(255), default="")
    amount = Column(Float, nullable=False)
    category = Column(String(50), default=ExpenseCategory.OTHER.value)
    is_income = Column(Integer, default=0)  # 0=expense, 1=income
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("UserProfileORM", back_populates="transactions")


class BudgetGoalORM(Base):
    __tablename__ = "budget_goals"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("user_profiles.id"), nullable=False)
    category = Column(String(50), nullable=False)
    monthly_limit = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("UserProfileORM", back_populates="budget_goals")


class AIRecommendationORM(Base):
    __tablename__ = "ai_recommendations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("user_profiles.id"), nullable=False)
    recommendation_type = Column(String(50), default="general")
    content = Column(Text, nullable=False)
    health_score = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("UserProfileORM", back_populates="recommendations")


# --- Pydantic Schemas ---


class UserProfileCreate(BaseModel):
    name: str = "User"
    monthly_income: float = Field(ge=0)
    savings_goal: float = Field(ge=0)


class UserProfileUpdate(BaseModel):
    name: Optional[str] = None
    monthly_income: Optional[float] = Field(None, ge=0)
    savings_goal: Optional[float] = Field(None, ge=0)


class UserProfileResponse(BaseModel):
    id: int
    name: str
    monthly_income: float
    savings_goal: float
    created_at: datetime

    class Config:
        from_attributes = True


class TransactionCreate(BaseModel):
    description: str = ""
    amount: float = Field(gt=0)
    category: str = ExpenseCategory.OTHER.value
    is_income: bool = False
    date: Optional[datetime] = None


class TransactionResponse(BaseModel):
    id: int
    user_id: int
    description: str
    amount: float
    category: str
    is_income: bool
    date: datetime

    class Config:
        from_attributes = True


class BudgetGoalCreate(BaseModel):
    category: str
    monthly_limit: float = Field(ge=0)


class BudgetGoalResponse(BaseModel):
    id: int
    category: str
    monthly_limit: float

    class Config:
        from_attributes = True


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    reply: str
    health_score: Optional[int] = None


class DashboardSummary(BaseModel):
    total_income: float
    total_expenses: float
    remaining_balance: float
    savings_percentage: float
    financial_health_score: int
    monthly_trends: list[dict]
    category_breakdown: list[dict]
    alerts: list[dict]
    overspending_categories: list[dict]


class ForecastResponse(BaseModel):
    forecasts: list[dict]
    insights: list[str]


class AIAnalysisResponse(BaseModel):
    health_score: int
    recommendations: list[str]
    overspending: list[dict]
    savings_target: float
    summary: str
