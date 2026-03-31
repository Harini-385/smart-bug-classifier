from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.bug import BugReport, User, Severity, Category, UserRole
from app.schemas.bug import BugReportCreate, BugReportUpdate, BugReportOut, BugListResponse
from app.core.security import get_current_user, require_admin, require_admin_or_developer

router = APIRouter(prefix="/bugs", tags=["Bug Reports"])


@router.get("/", response_model=BugListResponse)
def list_bugs(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    severity: Optional[Severity] = None,
    category: Optional[Category] = None,
    is_resolved: Optional[bool] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """List bug reports with filtering and pagination. Endpoint 5/12."""
    query = db.query(BugReport)

    if severity:
        query = query.filter(BugReport.severity == severity)
    if category:
        query = query.filter(BugReport.category == category)
    if is_resolved is not None:
        query = query.filter(BugReport.is_resolved == is_resolved)
    if search:
        term = f"%{search}%"
        query = query.filter(
            BugReport.title.ilike(term) | BugReport.description.ilike(term)
        )

    total = query.count()
    items = query.offset((page - 1) * page_size).limit(page_size).all()

    return BugListResponse(total=total, page=page, page_size=page_size, items=items)


@router.post("/", response_model=BugReportOut, status_code=status.HTTP_201_CREATED)
def create_bug(
    payload: BugReportCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_or_developer),
):
    """Create a new bug report. Endpoint 6/12."""
    bug = BugReport(
        **payload.model_dump(),
        reporter_id=current_user.id,
    )
    db.add(bug)
    db.commit()
    db.refresh(bug)
    return bug


@router.get("/{bug_id}", response_model=BugReportOut)
def get_bug(
    bug_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """Get a single bug report by ID. Endpoint 7/12."""
    bug = db.query(BugReport).filter(BugReport.id == bug_id).first()
    if not bug:
        raise HTTPException(status_code=404, detail=f"Bug #{bug_id} not found")
    return bug


@router.patch("/{bug_id}", response_model=BugReportOut)
def update_bug(
    bug_id: int,
    payload: BugReportUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update a bug report. Admins can edit any; developers only their own. Endpoint 8/12."""
    bug = db.query(BugReport).filter(BugReport.id == bug_id).first()
    if not bug:
        raise HTTPException(status_code=404, detail=f"Bug #{bug_id} not found")

    # Developers can only edit their own bugs
    if current_user.role == UserRole.DEVELOPER and bug.reporter_id != current_user.id:
        raise HTTPException(status_code=403, detail="You can only edit your own bug reports")

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(bug, field, value)

    db.commit()
    db.refresh(bug)
    return bug


@router.delete("/{bug_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_bug(
    bug_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Delete a bug report. Admin only. Endpoint 9/12."""
    bug = db.query(BugReport).filter(BugReport.id == bug_id).first()
    if not bug:
        raise HTTPException(status_code=404, detail=f"Bug #{bug_id} not found")
    db.delete(bug)
    db.commit()
