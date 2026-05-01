"""
Azure Monitor OpenTelemetry integration for observability.

Configures automatic instrumentation for:
- HTTP requests/responses
- Database calls (Azure Search)
- LLM invocations (Azure OpenAI)
- Error tracking and performance metrics
"""

import os
import logging
from azure.monitor.opentelemetry import configure_azure_monitor

logger = logging.getLogger(__name__)


def setup_telemetry() -> None:
    """
    Initialize Azure Monitor with OpenTelemetry.

    Reads the connection string from APPLICATIONINSIGHTS_CONNECTION_STRING
    environment variable. If not found, telemetry is silently disabled.
    """
    connection_string = os.getenv("APPLICATIONINSIGHTS_CONNECTION_STRING")

    if not connection_string:
        logger.warning("APPLICATIONINSIGHTS_CONNECTION_STRING not set - telemetry disabled")
        return

    try:
        configure_azure_monitor(
            connection_string=connection_string,
            logger_name="compliance-ai-telemetry",
        )
        logger.info("Azure Monitor telemetry enabled")
    except Exception as e:
        logger.error(f"Failed to initialize Azure Monitor: {e}")
