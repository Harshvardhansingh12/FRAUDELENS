from collections import defaultdict
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Scan, User
from app.schemas.dashboard import (
    CategoryPoint,
    DashboardCategoriesResponse,
    DashboardStatsResponse,
    DashboardTrendsResponse,
    TrendPoint,
)
from app.security.auth import get_current_user
from app.services.scan_service import scan_model_to_response

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/stats", response_model=DashboardStatsResponse)
async def get_dashboard_stats(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DashboardStatsResponse:
    counts_q = await db.execute(
        select(Scan.risk_level, func.count(Scan.id))
        .where(Scan.user_id == current_user.id)
        .group_by(Scan.risk_level)
    )
    counts = {level: int(cnt) for level, cnt in counts_q.all()}
    total = sum(counts.values())

    recent_q = await db.execute(
        select(Scan)
        .where(Scan.user_id == current_user.id)
        .order_by(Scan.created_at.desc())
        .limit(5)
    )
    recent_scans = [scan_model_to_response(s) for s in recent_q.scalars().all()]

    return DashboardStatsResponse(
        total_scans=total,
        high_risk_scans=counts.get("high", 0),
        suspicious_scans=counts.get("suspicious", 0),
        low_risk_scans=counts.get("low", 0),
        insufficient_evidence_scans=counts.get("insufficient_evidence", 0),
        recent_scans=recent_scans,
        save_scan_history_enabled=bool(current_user.preferences and current_user.preferences.save_scan_history),
    )


@router.get("/trends", response_model=DashboardTrendsResponse)
async def get_dashboard_trends(
    days: int = Query(default=14, ge=1, le=90),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DashboardTrendsResponse:
    since = datetime.now(timezone.utc) - timedelta(days=days)
    rows_q = await db.execute(
        select(Scan.created_at, Scan.risk_level)
        .where(Scan.user_id == current_user.id, Scan.created_at >= since)
        .order_by(Scan.created_at.asc())
    )
    buckets = defaultdict(lambda: {"total": 0, "high_risk": 0, "suspicious": 0, "low_risk": 0})
    for created_at, level in rows_q.all():
        day_str = created_at.strftime("%Y-%m-%d")
        buckets[day_str]["total"] += 1
        if level == "high":
            buckets[day_str]["high_risk"] += 1
        elif level == "suspicious":
            buckets[day_str]["suspicious"] += 1
        elif level == "low":
            buckets[day_str]["low_risk"] += 1

    trends = [
        TrendPoint(date=d, **vals)
        for d, vals in sorted(buckets.items(), key=lambda kv: kv[0])
    ]
    return DashboardTrendsResponse(trends=trends)


@router.get("/categories", response_model=DashboardCategoriesResponse)
async def get_dashboard_categories(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DashboardCategoriesResponse:
    rows_q = await db.execute(
        select(Scan.scam_category, func.count(Scan.id))
        .where(Scan.user_id == current_user.id)
        .group_by(Scan.scam_category)
        .order_by(func.count(Scan.id).desc())
    )
    categories = [CategoryPoint(category=cat, count=int(cnt)) for cat, cnt in rows_q.all()]
    return DashboardCategoriesResponse(categories=categories)
