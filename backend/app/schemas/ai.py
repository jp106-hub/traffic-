from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


class AIMessageSchema(BaseModel):
    id: int
    role: str
    content: str
    metadata_json: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class AIConversationSchema(BaseModel):
    id: int
    user_id: int
    title: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    message_count: Optional[int] = 0

    model_config = {"from_attributes": True}


class AIConversationCreate(BaseModel):
    title: Optional[str] = Field("Municipal Intelligence Inquiry", max_length=200)


class AIChatRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=2000)
    conversation_id: Optional[int] = None
    zone_filter: Optional[int] = None


class AIChatResponse(BaseModel):
    conversation_id: int
    user_message_id: int
    assistant_message_id: int
    reply: str
    query_intent: str
    data_sources_used: List[str]
    structured_data: Optional[Dict[str, Any]] = None
    suggested_actions: List[str]
    suggested_followups: List[str]
    provider: str = "local_analytics"
    model: Optional[str] = None
    ai_status: str = "fallback"
    warning: Optional[str] = None
    data_mode: str = "simulated"


class AIStatusResponse(BaseModel):
    configured: bool
    sdk_installed: bool
    provider: str
    model: str
    status: str
    message: str
    rate_limit_per_minute: int


class AIAnalyzeRequest(BaseModel):
    analysis_type: str = Field(
        "daily_summary",
        description="One of: daily_summary, traffic_explanation, environmental_risk, emergency_prioritization, zone_comparison, nl_report",
    )
    zone_id: Optional[int] = None
    compare_zone_id: Optional[int] = None
    custom_instructions: Optional[str] = Field(None, max_length=1000)


class AIAnalyzeResponse(BaseModel):
    analysis_type: str
    title: str
    content: str
    provider: str
    model: Optional[str] = None
    ai_status: str
    warning: Optional[str] = None
    data_sources_used: List[str]
    data_mode: str
    generated_at: datetime


class CityInsight(BaseModel):
    id: str
    type: str  # traffic, environment, energy, water, emergency
    severity: str  # info, warning, critical
    title: str
    summary: str
    zone_id: Optional[int] = None
    zone_name: Optional[str] = None
    metric_value: Optional[str] = None
    recommendation: str
    timestamp: datetime
