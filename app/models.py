import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime

try:
    from app.database import Base
except ImportError:
    try:
        from .database import Base
    except ImportError:
        from database import Base

class MessageLog(Base):
    __tablename__ = "message_logs"

    id = Column(Integer, primary_key=True, index=True)
    message_text = Column(Text, nullable=False)
    classification = Column(String(50), nullable=True)  # "SPAM", "NOT_SPAM" or null on error
    response_time_ms = Column(Integer, nullable=True)     # execution latency in ms
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))
    error_message = Column(Text, nullable=True)          # details if classification failed
