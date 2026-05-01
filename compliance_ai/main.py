"""
CLI entry point for the AI Brand Compliance System.

Run video compliance audits directly from the terminal:
    uv run python main.py

For API server mode, use:
    uv run uvicorn backend.src.api.server:app --reload
"""

import uuid
import logging
from dotenv import load_dotenv

from backend.src.graph.workflow import app

# Load environment configuration
load_dotenv(override=True)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("compliance-ai")


def run_audit() -> None:
    """Execute a compliance audit workflow for a sample video."""
    session_id = str(uuid.uuid4())
    logger.info(f"Starting audit session: {session_id}")

    # Define audit input
    inputs = {
        "video_url": "https://youtu.be/dT7S75eYhcQ",
        "video_id": f"vid_{session_id[:8]}",
        "compliance_results": [],
        "errors": [],
    }

    print("\n" + "=" * 50)
    print("AI BRAND COMPLIANCE SYSTEM - AUDIT REPORT")
    print("=" * 50)

    try:
        # Execute the workflow
        result = app.invoke(inputs)

        # Display results
        print(f"\nVideo ID: {result.get('video_id')}")
        print(f"Status:   {result.get('final_status')}")

        print("\n--- Violations Detected ---")
        violations = result.get("compliance_results", [])
        if violations:
            for v in violations:
                print(f"  [{v.get('severity')}] {v.get('category')}: {v.get('description')}")
        else:
            print("  No violations found.")

        print(f"\n--- Summary ---\n{result.get('final_report')}")
        print("=" * 50)

    except Exception as e:
        logger.error(f"Audit failed: {e}")
        raise


if __name__ == "__main__":
    run_audit()
