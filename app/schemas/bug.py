from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from app.models.bug import Severity, Category, ClassificationMethod


class BugReportCreate(BaseModel):
    title: str = Field(..., min_length=5, max_length=300)
    description: str = Field(..., min_length=10)
    steps_to_reproduce: Optional[str] = None
    expected_behavior: Optional[str] = None
    actual_behavior: Optional[str] = None
    tags: list[str] = []


class BugReportUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=5, max_length=300)
    description: Optional[str] = Field(None, min_length=10)
    steps_to_reproduce: Optional[str] = None
    expected_behavior: Optional[str] = None
    actual_behavior: Optional[str] = None
    severity: Optional[Severity] = None
    category: Optional[Category] = None
    is_resolved: Optional[bool] = None
    tags: Optional[list[str]] = None


class ClassificationResult(BaseModel):
    severity: Severity
    category: Category
    method: ClassificationMethod
    confidence: int = Field(..., ge=0, le=100)
    reasoning: str


class BugReportOut(BaseModel):
    id: int
    title: str
    description: str
    steps_to_reproduce: Optional[str]
    expected_behavior: Optional[str]
    actual_behavior: Optional[str]
    severity: Severity
    category: Category
    classification_method: Optional[ClassificationMethod]
    classification_confidence: Optional[int]
    classification_reasoning: Optional[str]
    tags: list[str]
    is_resolved: bool
    reporter_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class BugListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[BugReportOut]


class BatchClassifyRequest(BaseModel):
    bug_ids: list[int] = Field(..., min_length=1, max_length=50)
    use_ai: bool = True


class BatchClassifyResponse(BaseModel):
    processed: int
    failed: int
    results: list[dict]


class StatsSummary(BaseModel):
    total_bugs: int
    resolved: int
    unresolved: int
    by_severity: dict[str, int]
    by_category: dict[str, int]
    by_method: dict[str, int]
    resolution_rate: float
