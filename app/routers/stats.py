from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.models.bug import BugReport, User, Severity, Category, ClassificationMethod
from app.schemas.bug import StatsSummary
from app.core.security import get_current_user

router = APIRouter(prefix="/stats", tags=["Statistics"])


@router.get("/summary", response_model=StatsSummary)
def get_stats_summary(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """Return aggregated statistics across all bug reports. Endpoint 12/12."""
    total = db.query(BugReport).count()
    resolved = db.query(BugReport).filter(BugReport.is_resolved == True).count()
    unresolved = total - resolved

    def enum_counts(column, enum_cls):
        rows = db.query(column, func.count(column)).group_by(column).all()
        base = {e.value: 0 for e in enum_cls}
        base.update({(v.value if v else "null"): c for v, c in rows})
        return base

    return StatsSummary(
        total_bugs=total,
        resolved=resolved,
        unresolved=unresolved,
        by_severity=enum_counts(BugReport.severity, Severity),
        by_category=enum_counts(BugReport.category, Category),
        by_method=enum_counts(BugReport.classification_method, ClassificationMethod),
        resolution_rate=round(resolved / total * 100, 2) if total else 0.0,
    )
