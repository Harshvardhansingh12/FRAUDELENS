from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field

RiskLevel = Literal["low", "suspicious", "high", "insufficient_evidence"]
ScanType = Literal["text", "email", "url", "job", "screenshot", "payment", "qr"]


class RedFlagItem(BaseModel):
    type: str
    evidence: str
    severity: Literal["low", "medium", "high", "critical"]
    source: str = "rule_engine"
    description: str = ""


class ComponentBreakdown(BaseModel):
    ml_score: Optional[float] = None
    rule_score: Optional[float] = None
    ai_score: Optional[float] = None
    url_score: Optional[float] = None
    effective_weights: Dict[str, float] = Field(default_factory=dict)
    available_components: List[str] = Field(default_factory=list)
    missing_components: List[str] = Field(default_factory=list)
    analysis_coverage: float = 0.0
    classification_reason: str = ""


class ScanOptions(BaseModel):
    save_history: Optional[bool] = None
    use_external_ai: Optional[bool] = None
    language: Optional[Literal["en", "hi", "hinglish"]] = "en"


class TextScanRequest(ScanOptions):
    text: str = Field(..., min_length=5, max_length=10000)


class EmailScanRequest(ScanOptions):
    subject: str = Field(..., min_length=1, max_length=300)
    sender: str = Field(..., min_length=3, max_length=320)
    reply_to: Optional[str] = Field(default=None, max_length=320)
    body: str = Field(..., min_length=5, max_length=15000)
    headers: Optional[str] = Field(default=None, max_length=5000)


class UrlScanRequest(ScanOptions):
    url: str = Field(..., min_length=4, max_length=2048)


class JobScanRequest(ScanOptions):
    title: Optional[str] = Field(default=None, max_length=200)
    company: Optional[str] = Field(default=None, max_length=200)
    salary_offered: Optional[str] = Field(default=None, max_length=150)
    contact_channel: Optional[str] = Field(default=None, max_length=200)
    description: str = Field(..., min_length=10, max_length=15000)


class PaymentScanRequest(ScanOptions):
    message: str = Field(..., min_length=5, max_length=10000)
    upi_id: Optional[str] = Field(default=None, max_length=150)
    amount: Optional[str] = Field(default=None, max_length=60)
    request_type: Optional[Literal["collect_request", "refund", "cashback", "support", "qr_pay", "other"]] = "other"


class ScanResultResponse(BaseModel):
    id: Optional[UUID] = None
    saved: bool = False
    scan_type: ScanType
    sanitized_input: str
    risk_score: int = Field(..., ge=0, le=100)
    risk_level: RiskLevel
    scam_category: str
    ml_prediction: Optional[Dict[str, Any]] = None
    components: ComponentBreakdown
    red_flags: List[RedFlagItem] = Field(default_factory=list)
    highlighted_phrases: List[str] = Field(default_factory=list)
    explanation: str
    recommended_actions: List[str] = Field(default_factory=list)
    available_evidence: List[str] = Field(default_factory=list)
    limitations: List[str] = Field(default_factory=list)
    url_reputation: Optional[Dict[str, Any]] = None
    ocr_metadata: Optional[Dict[str, Any]] = None
    qr_payload: Optional[Dict[str, Any]] = None
    degraded_modes: List[str] = Field(default_factory=list)
    model_version: str = "unavailable"
    created_at: datetime


class ScanListResponse(BaseModel):
    items: List[ScanResultResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class FeedbackCreateRequest(BaseModel):
    reported_label: Literal["confirmed_scam", "false_positive", "false_negative", "uncertain"]
    comments: Optional[str] = Field(default=None, max_length=1000)


class FeedbackResponse(BaseModel):
    id: UUID
    scan_id: UUID
    reported_label: str
    comments: Optional[str] = None
    created_at: datetime
