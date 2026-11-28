import os
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse, Response
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
import json
from pydantic import BaseModel

from app.core.database import get_db
from app.core.storage import storage_manager
from app.models.report import Report
from app.models.user import User
from app.api.deps import get_current_user_optional
from app.services.report_service import report_service


class ReportGenerateRequest(BaseModel):
    title: Optional[str] = "Municipal Intelligence Briefing"
    report_type: str = "executive"
    format: Optional[str] = "json"
    zone_id: Optional[int] = None
    date_range: Optional[str] = None
    parameters: Optional[Dict[str, Any]] = None


class ReportResponse(BaseModel):
    id: int
    title: str
    report_type: Optional[str] = None
    format: str
    file_path: Optional[str] = None
    generated_by: Optional[int] = None
    parameters: Optional[str] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("", response_model=List[ReportResponse])
def get_reports(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    report_type: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    query = db.query(Report)
    if report_type and report_type != "all":
        query = query.filter(Report.report_type == report_type.lower())
    return query.order_by(Report.created_at.desc()).offset(skip).limit(limit).all()


@router.post("/generate", response_model=ReportResponse, status_code=status.HTTP_201_CREATED)
def generate_report(
    req: ReportGenerateRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    # Extract parameters if present
    zone_id = req.zone_id
    date_range = req.date_range
    if req.parameters:
        if zone_id is None and "zone_id" in req.parameters:
            try:
                zone_id = int(req.parameters["zone_id"])
            except (ValueError, TypeError):
                pass
        if date_range is None and "date_range" in req.parameters:
            date_range = str(req.parameters["date_range"])

    user_id = current_user.id if current_user else None
    title = req.title or f"{req.report_type.title()} Analytics Briefing"

    rep = report_service.generate_report(
        db=db,
        title=title,
        report_type=req.report_type,
        format_type=req.format or "json",
        zone_id=zone_id,
        date_range=date_range,
        user_id=user_id,
    )
    return rep


@router.get("/{report_id}/download")
def download_report(report_id: int, db: Session = Depends(get_db)):
    """Download generated report file (CSV, JSON, HTML)."""
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    file_path = report.file_path
    if not file_path:
        raise HTTPException(status_code=404, detail="Report file path missing")

    filename = Path(file_path).name
    fmt = (report.format or "json").lower()
    media_types = {
        "csv": "text/csv",
        "json": "application/json",
        "html": "text/html",
        "pdf": "application/pdf",
    }
    media_type = media_types.get(fmt, "application/octet-stream")

    local_path = storage_manager.get_local_path(file_path)
    if local_path and os.path.exists(local_path):
        return FileResponse(
            path=local_path,
            filename=filename,
            media_type=media_type,
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    file_bytes = storage_manager.get_file_bytes(file_path)
    if file_bytes is not None:
        return Response(
            content=file_bytes,
            media_type=media_type,
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    raise HTTPException(status_code=404, detail="Report file not found on disk or storage")
