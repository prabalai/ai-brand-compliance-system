"""
FastAPI REST API for the AI Brand Compliance System.

This module provides HTTP endpoints for triggering video compliance audits.
The API is documented interactively at /docs when running the server.

Usage:
    uv run uvicorn backend.src.api.server:app --reload --port 8000
"""

import uuid
import logging
from typing import List

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from backend.src.api.telemetry import setup_telemetry
from backend.src.graph.workflow import app as workflow

# Initialize telemetry (Azure Monitor integration)
setup_telemetry()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI application
app = FastAPI(
    title="AI Brand Compliance System",
    description="Automated video compliance auditing using AI and RAG",
    version="1.0.0",
)


# =============================================================================
# Request/Response Models
# =============================================================================


class AuditRequest(BaseModel):
    """Request body for video audit endpoint."""
    video_url: str = Field(..., description="YouTube URL to audit")


class ComplianceIssueResponse(BaseModel):
    """Single compliance violation in response."""
    category: str
    severity: str
    description: str


class AuditResponse(BaseModel):
    """Complete audit response returned to client."""
    session_id: str
    video_id: str
    status: str
    final_report: str
    compliance_results: List[ComplianceIssueResponse]


# =============================================================================
# API Endpoints
# =============================================================================


@app.post("/audit", response_model=AuditResponse)
async def trigger_audit(request: AuditRequest):
    """
    Trigger a compliance audit for the given video URL.

    The video is processed through a LangGraph workflow:
    1. Ingestion: Download and transcribe video content
    2. Analysis: RAG-based compliance checking against regulatory rules

    Returns detailed findings including violation categories and severity.
    """
    session_id = str(uuid.uuid4())
    video_id = f"vid_{session_id[:8]}"

    logger.info(f"Audit request received: {request.video_url} (session: {session_id})")

    try:
        # Execute compliance workflow
        result = workflow.invoke({
            "video_url": request.video_url,
            "video_id": video_id,
            "compliance_results": [],
            "errors": [],
        })

        return AuditResponse(
            session_id=session_id,
            video_id=result.get("video_id", video_id),
            status=result.get("final_status", "UNKNOWN"),
            final_report=result.get("final_report", "No report generated"),
            compliance_results=result.get("compliance_results", []),
        )

    except Exception as e:
        logger.error(f"Audit failed: {e}")
        raise HTTPException(status_code=500, detail=f"Workflow execution failed: {str(e)}")


@app.get("/health")
async def health_check():
    """Health check endpoint for monitoring and load balancers."""
    return {"status": "healthy", "service": "ai-brand-compliance-system"}


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "service": "AI Brand Compliance System",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health",
    }
