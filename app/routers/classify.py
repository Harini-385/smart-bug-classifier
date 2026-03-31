from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.bug import BugReport, User, ClassificationMethod
from app.schemas.bug import BugReportOut, BatchClassifyRequest, BatchClassifyResponse
from app.services.classifier import classify_rule_based, classify_with_ai
from app.core.security import get_current_user, require_admin_or_developer

router = APIRouter(prefix="/classify", tags=["Classification"])


@router.post("/bugs/{bug_id}", response_model=BugReportOut)
def classify_bug(
    bug_id: int,
    use_ai: bool = Query(True, description="Use OpenAI; falls back to rule-based"),
    db: Session = Depends(get_db),
    _: User = Depends(require_admin_or_developer),
):
    """Classify a single bug report by ID. Endpoint 10/12."""
    bug = db.query(BugReport).filter(BugReport.id == bug_id).first()
    if not bug:
        raise HTTPException(status_code=404, detail=f"Bug #{bug_id} not found")

    if use_ai:
        result = classify_with_ai(
            bug.title,
            bug.description,
            bug.steps_to_reproduce,
            bug.expected_behavior,
            bug.actual_behavior,
        )
    else:
        result = classify_rule_based(bug.title, bug.description)

    bug.severity = result.severity
    bug.category = result.category
    bug.classification_method = result.method
    bug.classification_confidence = result.confidence
    bug.classification_reasoning = result.reasoning
    db.commit()
    db.refresh(bug)
    return bug


@router.post("/bugs/batch", response_model=BatchClassifyResponse)
def classify_bugs_batch(
    payload: BatchClassifyRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin_or_developer),
):
    """Classify multiple bug reports in one request (max 50). Endpoint 11/12."""
    processed, failed, results = 0, 0, []

    for bug_id in payload.bug_ids:
        bug = db.query(BugReport).filter(BugReport.id == bug_id).first()
        if not bug:
            failed += 1
            results.append({"bug_id": bug_id, "status": "not_found"})
            continue

        try:
            if payload.use_ai:
                result = classify_with_ai(
                    bug.title, bug.description,
                    bug.steps_to_reproduce, bug.expected_behavior, bug.actual_behavior,
                )
            else:
                result = classify_rule_based(bug.title, bug.description)

            bug.severity = result.severity
            bug.category = result.category
            bug.classification_method = result.method
            bug.classification_confidence = result.confidence
            bug.classification_reasoning = result.reasoning
            processed += 1
            results.append({
                "bug_id": bug_id,
                "status": "ok",
                "severity": result.severity.value,
                "category": result.category.value,
                "confidence": result.confidence,
            })
        except Exception as exc:
            failed += 1
            results.append({"bug_id": bug_id, "status": "error", "detail": str(exc)})

    db.commit()
    return BatchClassifyResponse(processed=processed, failed=failed, results=results)
