import csv
import io
import json
import math
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile, status
from fastapi.responses import StreamingResponse
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_db
from app.models import Feedback, Scan, User
from app.schemas.auth import MessageResponse
from app.schemas.scan import (
    EmailScanRequest,
    FeedbackCreateRequest,
    FeedbackResponse,
    JobScanRequest,
    PaymentScanRequest,
    RedFlagItem,
    ScanListResponse,
    ScanResultResponse,
    TextScanRequest,
    UrlScanRequest,
)
from app.security.auth import get_current_user
from app.security.rate_limit import limit_requests
from app.services.ocr_service import run_ocr_extraction
from app.services.qr_service import decode_qr_image
from app.services.report_service import generate_scan_pdf
from app.services.rule_engine import analyze_email_rules, analyze_text_rules, analyze_upi_uri
from app.services.scan_service import execute_analysis_pipeline, scan_model_to_response
from app.utils.sanitizer import sanitize_preview, sanitize_url_for_storage

router = APIRouter(tags=["Scanning & History"])


@router.post(
    "/scan/text",
    response_model=ScanResultResponse,
    dependencies=[Depends(limit_requests(max_requests=40, window_seconds=60))],
)
async def scan_text(
    payload: TextScanRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ScanResultResponse:
    return await execute_analysis_pipeline(
        db=db,
        user=current_user,
        scan_type="text",
        raw_text=payload.text,
        sanitized_display_input=sanitize_preview(payload.text),
        save_history_override=payload.save_history,
        use_external_ai_override=payload.use_external_ai,
        language_override=payload.language,
    )


@router.post(
    "/scan/email",
    response_model=ScanResultResponse,
    dependencies=[Depends(limit_requests(max_requests=40, window_seconds=60))],
)
async def scan_email(
    payload: EmailScanRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ScanResultResponse:
    rule_res = analyze_email_rules(
        subject=payload.subject,
        sender=payload.sender,
        body=payload.body,
        reply_to=payload.reply_to,
        headers=payload.headers,
    )
    combined = f"Subject: {payload.subject}\nFrom: {payload.sender}\n{payload.body}"
    return await execute_analysis_pipeline(
        db=db,
        user=current_user,
        scan_type="email",
        raw_text=combined,
        sanitized_display_input=sanitize_preview(combined),
        rule_result_override=rule_res,
        save_history_override=payload.save_history,
        use_external_ai_override=payload.use_external_ai,
        language_override=payload.language,
    )


@router.post(
    "/scan/url",
    response_model=ScanResultResponse,
    dependencies=[Depends(limit_requests(max_requests=40, window_seconds=60))],
)
async def scan_url(
    payload: UrlScanRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ScanResultResponse:
    sanitized_url = sanitize_url_for_storage(payload.url)
    return await execute_analysis_pipeline(
        db=db,
        user=current_user,
        scan_type="url",
        raw_text=f"Analyze URL: {payload.url}",
        sanitized_display_input=sanitized_url,
        primary_url=payload.url,
        save_history_override=payload.save_history,
        use_external_ai_override=payload.use_external_ai,
        language_override=payload.language,
    )


@router.post(
    "/scan/job",
    response_model=ScanResultResponse,
    dependencies=[Depends(limit_requests(max_requests=40, window_seconds=60))],
)
async def scan_job(
    payload: JobScanRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ScanResultResponse:
    parts = [
        f"Job Title: {payload.title}" if payload.title else "",
        f"Company: {payload.company}" if payload.company else "",
        f"Salary: {payload.salary_offered}" if payload.salary_offered else "",
        f"Contact: {payload.contact_channel}" if payload.contact_channel else "",
        payload.description,
    ]
    combined = "\n".join(p for p in parts if p)
    rule_res = analyze_text_rules(combined, scan_type="job")
    extra_recs = [
        "Verify job openings on the company's official careers page rather than WhatsApp or Telegram messages.",
        "Never pay registration, laptop deposit, or training fees to secure an interview or offer.",
    ]
    return await execute_analysis_pipeline(
        db=db,
        user=current_user,
        scan_type="job",
        raw_text=combined,
        sanitized_display_input=sanitize_preview(combined),
        rule_result_override=rule_res,
        extra_recommendations=extra_recs,
        save_history_override=payload.save_history,
        use_external_ai_override=payload.use_external_ai,
        language_override=payload.language,
    )


@router.post(
    "/scan/payment",
    response_model=ScanResultResponse,
    dependencies=[Depends(limit_requests(max_requests=40, window_seconds=60))],
)
async def scan_payment(
    payload: PaymentScanRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ScanResultResponse:
    parts = [
        f"Payment Type: {payload.request_type}" if payload.request_type else "",
        f"UPI ID: {payload.upi_id}" if payload.upi_id else "",
        f"Amount: {payload.amount}" if payload.amount else "",
        payload.message,
    ]
    combined = "\n".join(p for p in parts if p)
    rule_res = analyze_text_rules(combined, scan_type="payment")
    extra_recs = [
        "You NEVER need to enter a UPI PIN or approve a collect request merely to receive money.",
        "Never share OTPs, UPI PINs, or CVV numbers with anyone claiming to be customer support.",
    ]
    extra_limits = []
    if payload.upi_id:
        extra_limits.append("UPI ID ownership is not verified against an authorized banking directory.")
    return await execute_analysis_pipeline(
        db=db,
        user=current_user,
        scan_type="payment",
        raw_text=combined,
        sanitized_display_input=sanitize_preview(combined),
        rule_result_override=rule_res,
        extra_recommendations=extra_recs,
        extra_limitations=extra_limits,
        save_history_override=payload.save_history,
        use_external_ai_override=payload.use_external_ai,
        language_override=payload.language,
    )


@router.post(
    "/scan/screenshot",
    response_model=ScanResultResponse,
    dependencies=[Depends(limit_requests(max_requests=20, window_seconds=60))],
)
async def scan_screenshot(
    file: Optional[UploadFile] = File(default=None),
    edited_text: Optional[str] = Form(default=None),
    save_history: Optional[bool] = Form(default=None),
    use_external_ai: Optional[bool] = Form(default=None),
    language: Optional[str] = Form(default="en"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ScanResultResponse:
    settings = get_settings()
    ocr_meta = None
    text_to_analyze = (edited_text or "").strip()

    if file is not None:
        raw_bytes = await file.read()
        try:
            ocr_meta = await run_ocr_extraction(raw_bytes, max_bytes=settings.max_upload_bytes)
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
        except RuntimeError as exc:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))
        finally:
            await file.close()
            del raw_bytes

        if not text_to_analyze:
            text_to_analyze = (ocr_meta.get("extracted_text") or "").strip()
    elif not text_to_analyze:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Upload a screenshot image or provide OCR text.")

    sufficient = len(text_to_analyze) >= 5
    extra_limits = ["Screenshot binary was processed in memory and not retained."]
    if ocr_meta and ocr_meta.get("warnings"):
        extra_limits.extend(ocr_meta["warnings"])

    return await execute_analysis_pipeline(
        db=db,
        user=current_user,
        scan_type="screenshot",
        raw_text=text_to_analyze,
        sanitized_display_input=sanitize_preview(text_to_analyze) if text_to_analyze else "[No readable OCR text extracted]",
        ocr_metadata=ocr_meta,
        extra_limitations=extra_limits,
        save_history_override=save_history,
        use_external_ai_override=use_external_ai,
        language_override=language,
        sufficient_input=sufficient,
    )


@router.post(
    "/scan/qr",
    response_model=ScanResultResponse,
    dependencies=[Depends(limit_requests(max_requests=20, window_seconds=60))],
)
async def scan_qr(
    file: UploadFile = File(...),
    save_history: Optional[bool] = Form(default=None),
    use_external_ai: Optional[bool] = Form(default=None),
    language: Optional[str] = Form(default="en"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ScanResultResponse:
    settings = get_settings()
    raw_bytes = await file.read()
    try:
        qr_info = await decode_qr_image(raw_bytes, max_bytes=settings.max_upload_bytes)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    finally:
        await file.close()
        del raw_bytes

    if not qr_info.get("decoded"):
        return await execute_analysis_pipeline(
            db=db,
            user=current_user,
            scan_type="qr",
            raw_text="",
            sanitized_display_input="[No QR code detected in uploaded image]",
            qr_payload=qr_info,
            extra_limitations=["No QR code could be decoded from the image. Uploaded image was discarded."],
            save_history_override=save_history,
            use_external_ai_override=use_external_ai,
            language_override=language,
            sufficient_input=False,
        )

    primary = qr_info["primary_payload"]
    payload_type = qr_info["payload_type"]
    extra_flags: list[RedFlagItem] = []
    extra_limits: list[str] = ["QR code image was discarded immediately; links and payments were NOT auto-executed."]
    extra_recs: list[str] = ["Inspect the decoded QR payload carefully before opening it in a browser or payment app."]
    primary_url = primary if payload_type == "url" else None
    rule_result = None

    if payload_type == "upi_payment_uri":
        upi_res = analyze_upi_uri(primary)
        rule_result = analyze_text_rules(primary, scan_type="qr")
        rule_result.score = max(rule_result.score, upi_res["score"])
        qr_info["upi_details"] = upi_res
        extra_flags.extend(upi_res["red_flags"])
        extra_limits.extend(upi_res["limitations"])
        extra_recs.append("Scanning a UPI QR code and entering your PIN always SENDS money; it never receives money.")

    return await execute_analysis_pipeline(
        db=db,
        user=current_user,
        scan_type="qr",
        raw_text=primary,
        rule_result_override=rule_result,
        sanitized_display_input=sanitize_url_for_storage(primary) if payload_type == "url" else sanitize_preview(primary),
        primary_url=primary_url,
        qr_payload=qr_info,
        extra_red_flags=extra_flags,
        extra_limitations=extra_limits,
        extra_recommendations=extra_recs,
        save_history_override=save_history,
        use_external_ai_override=use_external_ai,
        language_override=language,
        sufficient_input=True,
    )


@router.get("/scans", response_model=ScanListResponse)
async def list_scans(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    search: Optional[str] = Query(default=None, max_length=120),
    category: Optional[str] = Query(default=None, max_length=64),
    risk_level: Optional[str] = Query(default=None, max_length=32),
    date_from: Optional[datetime] = Query(default=None),
    date_to: Optional[datetime] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ScanListResponse:
    filters = [Scan.user_id == current_user.id]
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        filters.append(Scan.sanitized_input.ilike(pattern) | Scan.explanation.ilike(pattern))
    if category:
        filters.append(Scan.scam_category == category)
    if risk_level:
        filters.append(Scan.risk_level == risk_level)
    if date_from:
        filters.append(Scan.created_at >= date_from)
    if date_to:
        filters.append(Scan.created_at <= date_to)

    total_q = await db.execute(select(func.count(Scan.id)).where(*filters))
    total = int(total_q.scalar() or 0)
    total_pages = max(1, math.ceil(total / page_size))

    rows_q = await db.execute(
        select(Scan)
        .where(*filters)
        .order_by(Scan.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    rows = rows_q.scalars().all()
    return ScanListResponse(
        items=[scan_model_to_response(r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/scans/export")
async def export_scans(
    format: str = Query(default="json", pattern="^(json|csv)$"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    rows_q = await db.execute(
        select(Scan).where(Scan.user_id == current_user.id).order_by(Scan.created_at.desc()).limit(1000)
    )
    rows = rows_q.scalars().all()
    if format == "csv":
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["id", "created_at", "scan_type", "risk_score", "risk_level", "scam_category", "sanitized_input"])
        for r in rows:
            writer.writerow([
                str(r.id),
                r.created_at.isoformat(),
                r.scan_type,
                r.risk_score,
                r.risk_level,
                r.scam_category,
                r.sanitized_input,
            ])
        return Response(
            content=buf.getvalue(),
            media_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="fraudlens-scan-history.csv"'},
        )
    payload = [scan_model_to_response(r).model_dump(mode="json") for r in rows]
    return Response(
        content=json.dumps(payload, indent=2),
        media_type="application/json",
        headers={"Content-Disposition": 'attachment; filename="fraudlens-scan-history.json"'},
    )


@router.get("/scans/{scan_id}", response_model=ScanResultResponse)
async def get_scan_detail(
    scan_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ScanResultResponse:
    row_q = await db.execute(select(Scan).where(Scan.id == scan_id, Scan.user_id == current_user.id))
    scan = row_q.scalar_one_or_none()
    if not scan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scan not found.")
    return scan_model_to_response(scan)


@router.delete("/scans/{scan_id}", response_model=MessageResponse)
async def delete_scan(
    scan_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    row_q = await db.execute(select(Scan).where(Scan.id == scan_id, Scan.user_id == current_user.id))
    scan = row_q.scalar_one_or_none()
    if not scan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scan not found.")
    await db.delete(scan)
    await db.commit()
    return MessageResponse(message="Scan deleted.")


@router.delete("/scans", response_model=MessageResponse)
async def clear_scans(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    await db.execute(delete(Scan).where(Scan.user_id == current_user.id))
    await db.commit()
    return MessageResponse(message="All saved scans cleared.")


@router.get("/scans/{scan_id}/report")
async def download_scan_report(
    scan_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    row_q = await db.execute(select(Scan).where(Scan.id == scan_id, Scan.user_id == current_user.id))
    scan = row_q.scalar_one_or_none()
    if not scan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scan not found.")
    scan_dto = scan_model_to_response(scan)
    pdf_bytes = await generate_scan_pdf(scan_dto)
    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="fraudlens-report-{scan.id}.pdf"'},
    )


@router.post("/scans/{scan_id}/feedback", response_model=FeedbackResponse, status_code=status.HTTP_201_CREATED)
async def submit_feedback(
    scan_id: UUID,
    payload: FeedbackCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> FeedbackResponse:
    row_q = await db.execute(select(Scan).where(Scan.id == scan_id, Scan.user_id == current_user.id))
    scan = row_q.scalar_one_or_none()
    if not scan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scan not found.")

    fb = Feedback(
        user_id=current_user.id,
        scan_id=scan.id,
        reported_label=payload.reported_label,
        comments=payload.comments.strip() if payload.comments else None,
        created_at=datetime.now(timezone.utc),
    )
    db.add(fb)
    await db.commit()
    await db.refresh(fb)
    return FeedbackResponse(
        id=fb.id,
        scan_id=fb.scan_id,
        reported_label=fb.reported_label,
        comments=fb.comments,
        created_at=fb.created_at,
    )
