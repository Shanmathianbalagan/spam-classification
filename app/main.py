from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import func
import time
import os
import asyncio
from typing import Optional, List

try:
    from app.database import engine, Base, get_db
    from app.models import MessageLog
    from app import schemas
    from app.classifier import SpamClassifier
except ImportError:
    try:
        from .database import engine, Base, get_db
        from .models import MessageLog
        from . import schemas
        from .classifier import SpamClassifier
    except ImportError:
        from database import engine, Base, get_db
        from models import MessageLog
        import schemas
        from classifier import SpamClassifier

# Initialize database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="LLM Spam Classification Service",
    description="FastAPI backend for LLM-powered spam detection using GPT-4o Mini",
    version="1.0.0"
)

# Enable CORS (Cross-Origin Resource Sharing)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize global classifier instance
classifier = SpamClassifier()

@app.get("/api/status")
def get_status():
    """
    Get system connectivity status and configuration mode (GPT-4o Mini or Mock fallback).
    """
    return {
        "status": "online",
        "mode": classifier.get_mode_name(),
        "is_mock": classifier.is_mock
    }

@app.post("/api/classify", response_model=schemas.ClassificationResponse)
async def classify_message(
    payload: schemas.ClassificationRequest,
    db: Session = Depends(get_db)
):
    """
    Classify a single message as SPAM or NOT_SPAM and save the output in the database.
    """
    message_text = payload.message.strip()
    if not message_text:
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty or contain only whitespaces."
        )

    start_time = time.perf_counter()
    classification = None
    error_message = None

    try:
        classification = await classifier.classify(message_text)
    except Exception as e:
        error_message = str(e)

    end_time = time.perf_counter()
    latency_ms = int((end_time - start_time) * 1000)

    # Log response to SQLite database
    db_log = MessageLog(
        message_text=message_text,
        classification=classification,
        response_time_ms=latency_ms,
        error_message=error_message
    )
    db.add(db_log)
    db.commit()
    db.refresh(db_log)

    if error_message:
        raise HTTPException(
            status_code=500,
            detail=error_message
        )

    return db_log

@app.post("/api/classify-batch", response_model=schemas.BatchClassificationResponse)
async def classify_messages_batch(
    payload: schemas.BatchClassificationRequest,
    db: Session = Depends(get_db)
):
    """
    Classify a batch of messages in parallel, save results to SQLite database, and return.
    """
    messages = [m.strip() for m in payload.messages if m.strip()]
    if not messages:
        raise HTTPException(
            status_code=400,
            detail="Batch list must contain at least one non-empty message."
        )

    async def process_single(msg: str) -> MessageLog:
        start_time = time.perf_counter()
        classification = None
        error_message = None
        try:
            classification = await classifier.classify(msg)
        except Exception as e:
            error_message = str(e)
        end_time = time.perf_counter()
        latency_ms = int((end_time - start_time) * 1000)

        return MessageLog(
            message_text=msg,
            classification=classification,
            response_time_ms=latency_ms,
            error_message=error_message
        )

    # Run classifications in parallel
    tasks = [process_single(msg) for msg in messages]
    results = await asyncio.gather(*tasks)

    # Save all logs to SQLite database
    db.add_all(results)
    db.commit()
    for res in results:
        db.refresh(res)

    return {"results": results}

@app.get("/api/history", response_model=List[schemas.ClassificationResponse])
def get_classification_history(
    limit: int = Query(50, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    classification: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Retrieve classification history, supporting pagination and status filtering.
    """
    query = db.query(MessageLog)
    if classification:
        class_val = classification.upper()
        if class_val == "ERROR":
            query = query.filter(MessageLog.error_message.isnot(None))
        else:
            query = query.filter(MessageLog.classification == class_val)

    # Return newest entries first
    logs = query.order_by(MessageLog.created_at.desc()).offset(offset).limit(limit).all()
    return logs

@app.get("/api/stats", response_model=schemas.StatsResponse)
def get_classification_stats(db: Session = Depends(get_db)):
    """
    Retrieve aggregate statistics of classified messages.
    """
    total = db.query(MessageLog).count()
    spam = db.query(MessageLog).filter(MessageLog.classification == "SPAM").count()
    not_spam = db.query(MessageLog).filter(MessageLog.classification == "NOT_SPAM").count()
    errors = db.query(MessageLog).filter(MessageLog.error_message.isnot(None)).count()
    
    # Calculate average response time of successful requests
    avg_latency = db.query(func.avg(MessageLog.response_time_ms)).filter(
        MessageLog.response_time_ms.isnot(None),
        MessageLog.error_message.is_(None)
    ).scalar()

    return {
        "total_count": total,
        "spam_count": spam,
        "not_spam_count": not_spam,
        "error_count": errors,
        "avg_response_time_ms": round(float(avg_latency), 2) if avg_latency is not None else 0.0
    }

@app.delete("/api/history")
def clear_classification_history(db: Session = Depends(get_db)):
    """
    Clear all logged records in the database.
    """
    try:
        deleted_count = db.query(MessageLog).delete()
        db.commit()
        return {"status": "success", "message": f"Cleared {deleted_count} log entries."}
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Failed to clear database logs: {str(e)}"
        )

# Serve Frontend static assets
# Ensure static folder works relative to workspace structure
static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "static")
if not os.path.exists(static_dir):
    os.makedirs(static_dir, exist_ok=True)

# Mount files once directory is created/validated
app.mount("/static", StaticFiles(directory=static_dir), name="static")

@app.get("/")
def read_root():
    """
    Serves the static index.html dashboard file.
    """
    html_file = os.path.join(static_dir, "index.html")
    if os.path.exists(html_file):
        return FileResponse(html_file)
    return {"message": "FastAPI running. Frontend assets not built/found."}
