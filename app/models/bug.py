from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import (
    Column, String, Integer, Text, DateTime, Enum,
    ForeignKey, Boolean, JSON
)
from sqlalchemy.orm import relationship

from app.database import Base


class UserRole(str, PyEnum):
    ADMIN = "admin"
    DEVELOPER = "developer"
    VIEWER = "viewer"


class Severity(str, PyEnum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    UNCLASSIFIED = "unclassified"


class Category(str, PyEnum):
    UI = "ui"
    BACKEND = "backend"
    PERFORMANCE = "performance"
    SECURITY = "security"
    DATA = "data"
    NETWORK = "network"
    OTHER = "other"
    UNCLASSIFIED = "unclassified"


class ClassificationMethod(str, PyEnum):
    RULE_BASED = "rule_based"
    AI = "ai"
    MANUAL = "manual"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    username = Column(String(100), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    role = Column(Enum(UserRole), default=UserRole.DEVELOPER, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    bug_reports = relationship("BugReport", back_populates="reporter")


class BugReport(Base):
    __tablename__ = "bug_reports"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(300), nullable=False)
    description = Column(Text, nullable=False)
    steps_to_reproduce = Column(Text, nullable=True)
    expected_behavior = Column(Text, nullable=True)
    actual_behavior = Column(Text, nullable=True)

    severity = Column(Enum(Severity), default=Severity.UNCLASSIFIED, nullable=False)
    category = Column(Enum(Category), default=Category.UNCLASSIFIED, nullable=False)
    classification_method = Column(Enum(ClassificationMethod), nullable=True)
    classification_confidence = Column(Integer, nullable=True)  # 0–100
    classification_reasoning = Column(Text, nullable=True)
    tags = Column(JSON, default=list)

    is_resolved = Column(Boolean, default=False)
    reporter_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    reporter = relationship("User", back_populates="bug_reports")
