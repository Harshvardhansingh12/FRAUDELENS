from typing import List
from pydantic import BaseModel

from app.schemas.scan import ScanResultResponse


class DashboardStatsResponse(BaseModel):
    total_scans: int
    high_risk_scans: int
    suspicious_scans: int
    low_risk_scans: int
    insufficient_evidence_scans: int
    recent_scans: List[ScanResultResponse]
    save_scan_history_enabled: bool


class TrendPoint(BaseModel):
    date: str
    total: int
    high_risk: int
    suspicious: int
    low_risk: int


class CategoryPoint(BaseModel):
    category: str
    count: int


class DashboardTrendsResponse(BaseModel):
    trends: List[TrendPoint]


class DashboardCategoriesResponse(BaseModel):
    categories: List[CategoryPoint]
