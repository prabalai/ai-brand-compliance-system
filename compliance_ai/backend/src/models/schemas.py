"""
Data models and state definitions for the compliance audit pipeline.
"""
import operator
from typing import Annotated, List, Dict, Optional, Any
from pydantic import BaseModel, Field


class ComplianceIssue(BaseModel):
    """Represents a single compliance violation detected in video content."""
    category: str = Field(..., description="Violation category (e.g., 'FTC_DISCLOSURE')")
    description: str = Field(..., description="Detailed explanation of the violation")
    severity: str = Field(..., description="Severity level: 'CRITICAL' or 'WARNING'")
    timestamp: Optional[str] = Field(None, description="Timestamp in video where violation occurs")


class VideoAuditState(BaseModel):
    """
    State schema for the LangGraph workflow.

    This class defines the data structure that flows through each node
    in the compliance audit pipeline, from video ingestion to final report.
    """
    # Input parameters
    video_url: str
    video_id: str

    # Video processing results (populated by ingestion node)
    local_file_path: Optional[str] = None
    video_metadata: Dict[str, Any] = Field(default_factory=dict)
    transcript: Optional[str] = None
    ocr_text: List[str] = Field(default_factory=list)

    # Compliance analysis results
    compliance_results: Annotated[List[ComplianceIssue], operator.add] = Field(default_factory=list)

    # Final outputs
    final_status: str = "PENDING"  # PASS, FAIL, or PENDING
    final_report: str = ""

    # Error tracking
    errors: Annotated[List[str], operator.add] = Field(default_factory=list)
