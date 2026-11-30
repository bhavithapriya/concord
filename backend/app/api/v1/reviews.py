from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, aliased

from app.core.audit import record_audit_event
from app.core.database import get_db
from app.core.security import get_current_active_user, require_roles
from app.models.feedback_record import FeedbackRecord
from app.models.match_result import MatchResult
from app.models.patient_source import PatientSource
from app.models.review_record import ReviewRecord
from app.models.user import User
from app.schemas.review import (
    FeedbackListResponse,
    FeedbackRequest,
    FeedbackResponse,
    PendingReviewQueue,
    ReviewRequest,
    ReviewResponse,
)
from app.services.identity_resolution import apply_reviewed_identity_decision


router = APIRouter(
    prefix="/reviews",
    tags=["Reviews"],
    dependencies=[Depends(require_roles("Administrator", "Clinical Reviewer"))],
)


@router.get("/pending", response_model=PendingReviewQueue)
def get_pending_reviews(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    patient_a = aliased(PatientSource)
    patient_b = aliased(PatientSource)
    completed_review = (
        db.query(ReviewRecord.review_id)
        .filter(
            ReviewRecord.match_result_id == MatchResult.match_result_id,
            ReviewRecord.human_decision.is_not(None),
            ReviewRecord.reviewed_at.is_not(None),
        )
        .exists()
    )

    rows = (
        db.query(
            MatchResult,
            patient_a.concord_patient_id,
            patient_b.concord_patient_id,
        )
        .join(
            patient_a,
            MatchResult.source_a_record_id == patient_a.source_record_id,
        )
        .join(
            patient_b,
            MatchResult.source_b_record_id == patient_b.source_record_id,
        )
        .filter(
            MatchResult.decision == "REVIEW",
            ~completed_review,
        )
        .order_by(MatchResult.created_at.desc(), MatchResult.match_result_id)
        .offset(offset)
        .limit(limit)
        .all()
    )

    return PendingReviewQueue(
        items=[
            {
                "match_result_id": match_result.match_result_id,
                "concord_patient_id_a": concord_patient_id_a,
                "concord_patient_id_b": concord_patient_id_b,
                "ai_decision": match_result.decision,
                "confidence": match_result.confidence,
                "matched_fields": match_result.matched_fields,
                "conflicting_fields": match_result.conflicting_fields,
                "reason": match_result.reason,
                "created_at": match_result.created_at,
            }
            for (
                match_result,
                concord_patient_id_a,
                concord_patient_id_b,
            ) in rows
        ],
        limit=limit,
        offset=offset,
    )


@router.post(
    "/{review_id}/feedback",
    response_model=FeedbackResponse,
    status_code=201,
)
def submit_feedback(
    review_id: UUID,
    request: FeedbackRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    review = (
        db.query(ReviewRecord)
        .filter(ReviewRecord.review_id == review_id)
        .first()
    )
    if review is None:
        raise HTTPException(status_code=404, detail="Review not found")

    feedback = FeedbackRecord(
        review_id=review_id,
        feedback_type=request.feedback_type,
        feedback_text=request.feedback_text,
        created_at=datetime.now(timezone.utc).replace(tzinfo=None),
    )
    db.add(feedback)

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise

    db.refresh(feedback)

    record_audit_event(
        user=current_user.email,
        action="Feedback submitted",
        resource=f"Review {review_id}",
        category="Review decision",
        result="Success",
        details={"feedback_type": request.feedback_type},
    )

    return FeedbackResponse(
        feedback_id=feedback.feedback_id,
        review_id=feedback.review_id,
        feedback_type=feedback.feedback_type,
        feedback_text=feedback.feedback_text,
        created_at=feedback.created_at,
    )


@router.get(
    "/{review_id}/feedback",
    response_model=FeedbackListResponse,
)
def get_review_feedback(
    review_id: UUID,
    db: Session = Depends(get_db),
):
    review = (
        db.query(ReviewRecord)
        .filter(ReviewRecord.review_id == review_id)
        .first()
    )
    if review is None:
        raise HTTPException(status_code=404, detail="Review not found")

    feedback_records = (
        db.query(FeedbackRecord)
        .filter(FeedbackRecord.review_id == review_id)
        .order_by(FeedbackRecord.created_at, FeedbackRecord.feedback_id)
        .all()
    )
    return FeedbackListResponse(
        items=[
            FeedbackResponse(
                feedback_id=feedback.feedback_id,
                review_id=feedback.review_id,
                feedback_type=feedback.feedback_type,
                feedback_text=feedback.feedback_text,
                created_at=feedback.created_at,
            )
            for feedback in feedback_records
        ]
    )


@router.post("/{match_result_id}/decision", response_model=ReviewResponse)
def submit_review(
    match_result_id: UUID,
    request: ReviewRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    if (
        request.match_result_id is not None
        and request.match_result_id != match_result_id
    ):
        raise HTTPException(
            status_code=422,
            detail="Request match_result_id must match the URL",
        )

    # Find the AI match result (serialized with FOR UPDATE where supported)
    query = db.query(MatchResult).filter(MatchResult.match_result_id == match_result_id)
    bind = getattr(db, "bind", None)
    dialect_name = getattr(bind, "name", None) if bind is not None else ""
    if dialect_name in ("postgresql", "postgres"):
        query = query.with_for_update()

    match_result = query.first()

    if not match_result:
        raise HTTPException(
            status_code=404,
            detail="Match result not found",
        )

    review = (
        db.query(ReviewRecord)
        .filter(ReviewRecord.match_result_id == match_result_id)
        .first()
    )
    # Preserve and validate the original AI decision.
    original_ai_decision = (
        review.ai_decision if review is not None else match_result.decision
    )

    if original_ai_decision != "REVIEW":
        raise HTTPException(
            status_code=409,
            detail="Human review is only permitted for AI results originally classified as REVIEW.",
        )

    # A completed human decision cannot be silently changed.
    if (
        review is not None
        and review.human_decision is not None
        and review.human_decision != request.human_decision
    ):
        raise HTTPException(
            status_code=409,
            detail="A completed human review decision cannot be changed through this endpoint.",
        )

    # Idempotent re-submission of the identical completed human decision
    if review is not None and review.human_decision == request.human_decision:
        reviewer_identity = current_user.email
        review.correction = request.correction
        review.reviewer = reviewer_identity
        review.reviewed_at = datetime.now(timezone.utc).replace(tzinfo=None)

        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            raise HTTPException(
                status_code=409,
                detail="Another review submission for this match result has already been processed.",
            )
        except Exception:
            db.rollback()
            raise

        db.refresh(review)

        existing_patient_id = None
        if review.human_decision == "MATCH":
            # Lookup the already unified ConcordPatient ID from the source record if available
            try:
                source_query = db.query(PatientSource)
                if hasattr(source_query, "filter"):
                    source_a = source_query.filter(
                        PatientSource.source_record_id == match_result.source_a_record_id
                    ).first()
                    if source_a:
                        existing_patient_id = getattr(source_a, "concord_patient_id", None)
            except Exception:
                pass

        return ReviewResponse(
            review_id=review.review_id,
            match_result_id=review.match_result_id,
            ai_decision=review.ai_decision,
            human_decision=review.human_decision,
            correction=review.correction,
            final_decision=review.final_decision,
            reviewer=review.reviewer,
            linked_concord_patient_id=existing_patient_id,
            reviewed_at=review.reviewed_at,
        )

    linked_concord_patient_id = None
    if request.human_decision == "MATCH":
        try:
            linked_concord_patient_id = apply_reviewed_identity_decision(
                db,
                match_result.source_a_record_id,
                match_result.source_b_record_id,
                request.human_decision,
            )
        except LookupError as exc:
            db.rollback()
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            db.rollback()
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    if review is None:
        review = ReviewRecord(
            match_result_id=match_result_id,
            ai_decision=match_result.decision,
        )
        db.add(review)

    reviewer_identity = current_user.email

    review.human_decision = request.human_decision
    review.correction = request.correction
    review.final_decision = request.human_decision
    review.reviewer = reviewer_identity
    review.reviewed_at = datetime.now(timezone.utc).replace(tzinfo=None)
    match_result.decision = request.human_decision

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Another review submission for this match result has already been processed.",
        )
    except Exception:
        db.rollback()
        raise

    db.refresh(review)

    record_audit_event(
        user=reviewer_identity,
        action="Review decision submitted",
        resource=f"MatchResult {match_result_id}",
        category="Review decision",
        result="Success",
        details={
            "human_decision": request.human_decision,
            "correction": request.correction or "",
        },
    )

    return ReviewResponse(
        review_id=review.review_id,
        match_result_id=review.match_result_id,
        ai_decision=review.ai_decision,
        human_decision=review.human_decision,
        correction=review.correction,
        final_decision=review.final_decision,
        reviewer=review.reviewer,
        linked_concord_patient_id=linked_concord_patient_id,
        reviewed_at=review.reviewed_at,
    )
