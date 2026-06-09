from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

class ClassificationRequest(BaseModel):
    message: str = Field(..., min_length=1, description="Message to classify")

class ClassificationResponse(BaseModel):
    id: int
    message_text: str
    classification: Optional[str] = None
    response_time_ms: Optional[int] = None
    created_at: datetime
    error_message: Optional[str] = None

    class Config:
        from_attributes = True

class BatchClassificationRequest(BaseModel):
    messages: List[str] = Field(..., min_length=1, description="List of messages to classify")

class BatchClassificationResponse(BaseModel):
    results: List[ClassificationResponse]

class StatsResponse(BaseModel):
    total_count: int
    spam_count: int
    not_spam_count: int
    error_count: int
    avg_response_time_ms: float
