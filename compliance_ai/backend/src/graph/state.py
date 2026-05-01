"""
Legacy state module - kept for backward compatibility.

New code should import from backend.src.models.schemas instead.
"""

from backend.src.models.schemas import ComplianceIssue, VideoAuditState

__all__ = ["ComplianceIssue", "VideoAuditState"]
